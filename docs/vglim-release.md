# oMLX VGLIM release maintenance

Base: upstream oMLX v0.8.4 (`bc55984ab090682c2ea90876f5e64afe5cfd67a4`). The fork's `pyproject.toml` replaces the upstream `mlx-vlm` distribution with a fixed `mlx-vglim` Git revision. `mlx_vlm` remains the runtime import namespace. Preserve the upstream Apache-2.0 license, and preserve the license files of dependencies bundled in the app.

## Build on an Apple Silicon Mac

1. Use a clean checkout. Install the requirements listed in the upstream [macOS packaging guide](../packaging/README.md), including an appropriate Xcode and its Metal toolchain. The build should resolve the `mlx-vglim` commit pinned by the fork's `pyproject.toml`, not a branch tip.
2. Use the upstream source pipeline: `make app` (or `apps/omlx-mac/Scripts/build.sh release --with-custom-kernel --rebuild-donor`). Do not set `OMLX_DONOR_APP` to your installed oMLX. Verify the exported Python layer contains one `mlx_vlm` package from `mlx-vglim` and no `mlx-vlm` distribution metadata. Check the pinned MLX ABI against the compiled custom kernels.
3. With the build complete, verify the staged app's ad-hoc signature (`codesign --verify --deep --strict`) and its bundle ID `dev.studiorizi.omlx-vglim`. Make the installer from that bundle with `bash apps/omlx-mac/Scripts/create-vglim-dmg.sh <signed-app> <empty-staging-directory> <output.dmg>`. Mount the result read-only and verify the app's signature again. Publish the SHA-256 file with the DMG. This process does **not** produce a Developer ID signature or Apple notarization.
4. Install a copy of the app from the DMG, point it at the separately downloaded checkpoint, and run `python3 apps/omlx-mac/Scripts/smoke-ling.py --port 11384`. If authentication is enabled, supply `OMLX_VGLIM_TEST_KEY` in the local process environment; never commit or log the value. Also check model discovery, a known upstream VLM, launch/relaunch, and the base directory. Record only actually tested hardware and macOS versions.
5. Publish release notes against the tested checkout and update the central Studio Rizi app page. The app does not run the upstream updater. Updates to the ad-hoc fork are manual via its own GitHub Releases page.

## Isolation and model limits

- Default API: `127.0.0.1:11384`. Default data directory: `~/.omlx-vglim`. Swift state and the bootstrap file live under `~/Library/Application Support/oMLX VGLIM`. The CLI shim used by upstream is not installed on app launch. Do not configure both apps with the same writable data root.
- Report the visible app release tag separately from the upstream implementation version (`0.8.4`).
- Ling requires the native `bailing_moe_v3_vl` processor from the bundled runtime. Keep the separate chat template with `image_url` support. Do not turn on trust in arbitrary checkpoint code to compensate for a missing processor.
- The tested support target is text and still images. Bundled MTP weights do not imply enabled MTP, and video support is out of scope for Ling.
