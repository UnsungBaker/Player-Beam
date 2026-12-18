# Player Beam

A native LeviLauncher mod for Minecraft Bedrock on Android.

## Target and defaults

- Minecraft Bedrock target: **1.26.71.1**
- Package ID: `player_beam`
- Author: `UnsungBaker5387`
- Build: Android NDK 28.2.13676358, CMake 3.22+, Ninja
- Loader SDK: Preloader Android 0.2.2
- Box footprint: **1.2 × 1.2 blocks**
- Default color: **#FF2020**
- Default state: **disabled**; enabling is an explicit configuration choice.
- Through-wall rendering: not implemented; the intended first version uses ordinary world depth testing.

## Current implementation status

The branch contains the configuration model, package pipeline, tested box-edge
geometry, a renderer prototype, and runtime signature scanning.

The supplied device binary has GNU Build ID
`fe42af0577971740c92ff18cd32978ef4287d824`. The runtime currently accepts
only the older Build ID
`c49cfa3e05869104c8915406b8865945b9d9c8a7`, so the 1.26.71.1 device build
is deliberately rejected before signature scanning or hook installation.
The package can load, but player boxes will not appear on that build.

Do not change the expected Build ID just to bypass this check. The target
function identities, calling conventions, actor/client ownership, object
layouts, renderer offsets, and native allocation ownership must first be
verified against the exact game binary. Unique byte-pattern matches and a
successful package build are not proof of runtime compatibility.

The config file and schema are packaged, but a dedicated in-game settings
screen has not been implemented. The `lineThickness` setting is currently
stored in the config model but is not yet applied by the renderer.

## Binary compatibility evidence

The supplied `libminecraftpe.so` release asset and its SHA-256 / GNU Build ID
are recorded in [docs/BINARY_COMPATIBILITY.md](docs/BINARY_COMPATIBILITY.md).
That report includes static signature scan results and the remaining ABI
blockers. The binary identity is known; runtime compatibility is not yet
established.

## Safety and performance

- Player Beam is disabled by default.
- Unknown game builds are rejected before pattern scanning.
- The 1.26.71.1 device build remains rejected until its runtime ABI is verified.
- No through-wall rendering is included.
- The renderer remains experimental and is not ready for in-game testing.

## Build

GitHub Actions runs geometry and signature-scanner tests, then builds both
Android ABIs and uploads the resulting `.levipack` files.

To build locally:

```powershell
./scripts/package.ps1 -Abi arm64-v8a
```

Import a generated `.levipack` into LeviLauncher only after the target game
build is explicitly marked compatible.
