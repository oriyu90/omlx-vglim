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
/usr/bin/ditto "$app" "$stage/oMLX VGLIM.app"
/bin/ln -s /Applications "$stage/Applications"
/usr/bin/hdiutil create -volname 'oMLX VGLIM' -srcfolder "$stage" -format UDZO -ov "$output"
/usr/bin/hdiutil verify "$output"
(cd "$(dirname "$output")"; /usr/bin/shasum -a 256 "$(basename "$output")" > "$(basename "$output").sha256")
