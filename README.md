# Player Beam

A native LeviLauncher mod for Minecraft Bedrock on Android.

## Target

- Minecraft Bedrock: **1.26.70**
- Package: `player_beam`
- Author: `UnsungBaker5387`
- Build: Android NDK 28.2.13676358, CMake 3.22+, Ninja
- Loader SDK: Preloader Android 0.2.2

## Planned first version

- Draw a bright red 3D outline box around nearby players.
- Default color: **#FF2020** (fully opaque, vivid red).
- Default line-thickness setting: **2.5** for a more visible outline.
- Set the box width and depth to **1.2 blocks** by default.
- Use ordinary world depth testing; through-wall rendering is not part of the first version.
- Keep the implementation small, then add configuration options in later iterations.

## Current branch status

The `prototype/player-boxes` branch has the project identity, configuration model, and Android packaging pipeline. A standalone geometry helper now calculates the 12 edges of a player box, centers its 1.2-block footprint on supplied actor bounds, and preserves the actor's actual vertical bounds. CI runs focused geometry checks before packaging.

The world-render hook and live player enumeration are **not integrated yet**. The helper is a tested geometry component, not a working in-game renderer. The rendering approach is based on the open-source BedrockTools Hitbox module; its signatures and offsets are version-sensitive and still need a careful 1.26.70 port.

## Build

GitHub Actions builds the `.levipack` package when this branch is updated. The workflow runs geometry checks, installs the current Android SDK command-line packages (without the removed legacy `tools` package), and supports manual dispatch and pull requests.

To build locally, use:

```powershell
./scripts/package.ps1 -Abi arm64-v8a
```

Import the generated `.levipack` into LeviLauncher to test it.
