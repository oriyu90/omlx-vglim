#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail

if [ "$#" -ne 3 ]; then
    echo 'Usage: create-vglim-dmg.sh SIGNED_APP EMPTY_STAGING_DIR OUTPUT_DMG' >&2
    exit 2
fi
app="$(cd "$1" && pwd -P)"
stage="$(cd "$2" && pwd -P)"
output="$(cd "$(dirname "$3")" && pwd -P)/$(basename "$3")"
[ "${output##*.}" = dmg ] && [ ! -e "$output" ] && [ ! -e "$output.sha256" ] || {
    echo 'Output must be a new .dmg with no existing checksum.' >&2
    exit 2
}
[[ "$output" != "$stage/"* ]] && [[ "$app/" != "$stage/"* ]] || {
    echo 'Keep the inputs, output, and scratch directory separate.' >&2
    exit 2
}
[ -z "$(ls -A "$stage")" ] || { echo 'Scratch directory must be empty.' >&2; exit 2; }
plist="$app/Contents/Info.plist"
[ "$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$plist")" = dev.studiorizi.omlx-vglim ]
codesign --verify --deep --strict "$app"
codesign -dv "$app" 2>&1 | grep -q '^Signature=adhoc$'
published_app="$stage/oMLX VGLIM.app"
/usr/bin/ditto "$app" "$published_app"
# The bundled MLX build may require a newer macOS than the Swift shell.
mlx="$published_app/Contents/Resources/Python/framework-mlx-base/lib/python3.11/site-packages/mlx/lib/libmlx.dylib"
mlx_min="$(xcrun vtool -show-build "$mlx" | awk '$1=="minos" {print $2; exit}')"
app_min="$(/usr/libexec/PlistBuddy -c 'Print :LSMinimumSystemVersion' "$plist")"
min_os="$(python3 - "$app_min" "$mlx_min" <<'PY'
import re,sys
versions=sys.argv[1:]
assert all(re.fullmatch(r'\d+(?:\.\d+)+',v) for v in versions)
print(max(versions,key=lambda v:tuple(map(int,v.split('.')))))
PY
)"
if [ "$min_os" != "$app_min" ]; then
    /usr/libexec/PlistBuddy -c "Set :LSMinimumSystemVersion $min_os" "$published_app/Contents/Info.plist"
    codesign --force --sign - "$published_app"
fi
codesign --verify --deep --strict "$published_app"
printf 'Packaged minimum macOS version: %s\n' "$min_os"
/bin/ln -s /Applications "$stage/Applications"
/usr/bin/hdiutil create -volname 'oMLX VGLIM' -srcfolder "$stage" -format UDZO -ov "$output"
/usr/bin/hdiutil verify "$output"
(cd "$(dirname "$output")"; /usr/bin/shasum -a 256 "$(basename "$output")" > "$(basename "$output").sha256")
