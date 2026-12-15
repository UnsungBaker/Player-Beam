# 3D Rendering Research

Target: Minecraft Bedrock 1.26.70 on Android / LeviLauncher.

## Findings

The current project template builds and packages successfully, but its public Preloader-facing code does not expose a ready-made 3D world-render callback. The existing configuration values (`boxWidth`, `boxColor`, and `lineThickness`) are therefore settings only; they do not draw anything yet.

The public BedrockTools project provides a working reference implementation for world overlays:

- `RenderLevel` is hooked and callbacks run after the normal world render.
- The overlay obtains the screen-context tessellator and camera position.
- Lines are emitted with the Tessellator begin/color/vertex functions and submitted using MeshHelpers.
- Nearby actors are queried around the local player; the actor-player predicate filters players.
- Actor AABBs are read from the actor's AABB shape component.
- The reference repository recently added Minecraft 26.70 support.

Reference repository: https://github.com/QYCottage/BedrockTools

Relevant reference files:
- `src/modules/visual/hitbox.cpp`
- `src/core/WorldRenderPass.cpp`
- `src/core/RenderState.hpp`
- `src/sdk/world/NearbyActors.cpp`
- `src/sdk/world/NearbyActors.hpp`
- `src/sdk/memory/Signatures.cpp`
- `include/bedrocktools/sdk/offsets/Render.hpp`
- `include/bedrocktools/sdk/offsets/Actor.hpp`

## Planned Player Beam implementation

1. Port only the small set of signature resolution and render-hook pieces required by Player Beam, rather than importing the entire reference mod.
2. Track the local player and query nearby actors.
3. Keep only other player actors and reject invalid or non-finite bounds.
4. Preserve each actor's actual vertical AABB bounds, while centering a 1.2 × 1.2 block footprint on the actor.
5. Draw the 12 box edges in vivid red (`#FF2020`) during the normal world render pass.
6. Keep ordinary depth testing; do not add through-wall rendering in this first version.
7. Verify against Minecraft 1.26.70 in-game before describing the renderer as working.

## Compatibility and safety notes

Signatures, offsets, and native function signatures are version-sensitive. The fact that the reference project supports 1.26.70 does not automatically prove that a partial port is compatible. Every copied or adapted piece must be checked against the exact upstream revision and compiled before use.

BedrockTools is MIT-licensed. If code is adapted from it, retain the required copyright and license notice in the repository.

## Current status

- [x] Android build and .levipack packaging pipeline succeeds.
- [x] Red color and 1.2-block width defaults are represented in configuration.
- [ ] Render hook and 3D line drawing integrated.
- [ ] Nearby player filtering integrated.
- [ ] In-game validation on 1.26.70.

The generated package at this stage is a buildable prototype shell, not yet a functioning player-box renderer.
