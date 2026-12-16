# Player Beam

A native LeviLauncher mod for Minecraft Bedrock on Android.

## Target and defaults

- Minecraft Bedrock target: **1.26.70**
- Package ID: `player_beam`
- Author: `UnsungBaker5387`
- Build: Android NDK 28.2.13676358, CMake 3.22+, Ninja
- Loader SDK: Preloader Android 0.2.2
- Box footprint: **1.2 × 1.2 blocks**
- Default color: **#FF2020**
- Default state: **disabled**; enabling is an explicit configuration choice.
- Through-wall rendering: not implemented; the intended first version uses ordinary world depth testing.

## Current implementation status

The branch contains the configuration model, package pipeline, tested box-edge geometry, a renderer implementation, and runtime signature scanning. The renderer is deliberately gated by the loaded `libminecraftpe.so` GNU Build ID: it installs no hooks unless the ID exactly matches the one recorded in `GameSignatureScanner.h`.

The Build ID reported by one test device was `fe42af0577971740c92ff18cd32978ef4287d824`, while the currently allowed ID is `c49cfa3e05869104c8915406b8865945b9d9c8a7`. That device build is therefore **not supported yet**. On an unrecognized build, Player Beam logs the mismatch and skips signature scans and hook installation. The package can load, but player boxes will not appear.

Do not change the expected Build ID just to bypass this check. The renderer's function signatures, actor layouts, and offsets must first be verified against the exact game binary. Candidate signatures and offsets are not proof of compatibility.

The config file and schema are packaged, but a dedicated in-game settings screen has not been implemented. The `lineThickness` setting is currently stored in the config model but is not yet applied by the renderer.

## Binary compatibility evidence

The repository release asset was inspected by CI on 2026-12-16. Its SHA-256 and GNU Build ID, plus the mismatch against the test device, are recorded in [docs/BINARY_COMPATIBILITY.md](docs/BINARY_COMPATIBILITY.md). The CI report validates the release asset only; it does not identify the binary installed on the phone.

## Safety and performance

- Player Beam is disabled by default.
- Unknown game builds are rejected before pattern scanning.
- Signature resolution is only attempted after the exact Build ID check succeeds.
- No through-wall rendering is included.
- The current renderer remains experimental until tested on a matching, verified game binary.

## Build

GitHub Actions runs geometry and signature-scanner tests, then builds both Android ABIs and uploads the resulting `.levipack` files.

To build locally:

```powershell
./scripts/package.ps1 -Abi arm64-v8a
```

Import the generated `.levipack` into LeviLauncher only for testing on a compatible build.