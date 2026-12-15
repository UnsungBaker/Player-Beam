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

## Implemented geometry component

`src/mod/PlayerBoxGeometry.h` now contains a small, dependency-free helper that:

1. Validates finite actor bounds and a positive width.
2. Centers a square footprint on the supplied actor bounds.
3. Uses the requested width for both horizontal dimensions (1.2 blocks by default at the call site).
4. Preserves the actor's supplied minimum and maximum Y values.
5. Produces the 12 line segments that form the box edges.

`tests/PlayerBoxGeometryTests.cpp` checks the footprint, vertical bounds, and invalid-input handling. GitHub Actions runs this test before the Android packaging job. This validates the geometry math only; it does not validate Minecraft memory access or drawing.

## Remaining implementation plan

1. Port only the small set of signature resolution and render-hook pieces required by Player Beam, rather than importing the entire reference mod.
2. Track the local player and query nearby actors.
3. Keep only other player actors and reject invalid or non-finite bounds.
4. Pass each player's actual AABB to the geometry helper.
5. Draw the 12 box edges in vivid red (`#FF2020`) during the normal world render pass.
6. Keep ordinary depth testing; do not add through-wall rendering in this first version.
7. Verify against Minecraft 1.26.70 in-game before describing the renderer as working.

## Compatibility and safety notes

Signatures, offsets, and native function signatures are version-sensitive. The fact that the reference project supports 1.26.70 does not automatically prove that a partial port is compatible. Every copied or adapted piece must be checked against the exact upstream revision and compiled before use.

BedrockTools is MIT-licensed. The required license notice is included at `THIRD_PARTY_NOTICES/BedrockTools-LICENSE.txt`.


## 1.26.70 integration details verified against the reference

The reference code was inspected at its current `main` revision. The Preloader Android 0.2.2 SDK exposes `pl::memory::hook` / `unhook`, but it does not provide the BedrockTools signature resolver, world-render subscription, actor query wrapper, or render offsets. Those pieces must be ported or replaced; simply including the reference callback would not compile.

The minimum reference signature set for this feature is:

- `RenderLevel` for the after-world-render callback.
- `NormalTick` to capture the local player pointer.
- `TessellatorBegin`, `TessellatorColor`, and `TessellatorVertex` for line vertices.
- `MeshHelpersRenderMeshImmediately2` to submit the line mesh.
- `ActorIsPlayer` to filter the nearby-actor results.
- `ActorFetchNearbyActorsSorted` to enumerate nearby actors.

Relevant 1.26.70 reference offsets used by that implementation include:

| Field | Offset |
| --- | ---: |
| Actor state-vector component | `0x230` |
| Actor rotation component | `0x240` |
| Actor AABB shape component pointer slot | `0x238` |
| LevelRenderer player-renderer pointer | `0x440` |
| Camera position in LevelRendererPlayer | `0x61C` |
| Selection-box material in LevelRendererPlayer | `0x1090` |
| Tessellator pointer in ScreenContext | `0xB0` |

These are reference-build values, not yet runtime-validated by Player Beam. The AABB shape component contains the min/max bounds used for the requested real player height. The reference nearby-actor wrapper also owns and releases the native result buffer; that ownership behavior must be preserved if ported.

The reference signature scanner scans executable/readable segments of `libminecraftpe.so` with `dl_iterate_phdr`, and rejects ambiguous duplicate matches. The implementation should preserve that ambiguity check rather than accepting the first match. The render callback also depends on the reference renderer's material and shader-color state handling, so copying only the tessellator calls is insufficient.

## Corrected reference paths

The offset definitions are split across:
- `include/bedrocktools/sdk/offsets/World.hpp` (actor and AABB fields)
- `include/bedrocktools/sdk/offsets/Render.hpp` (camera, renderer, screen-context and mesh fields)

The actor wrapper is `include/bedrocktools/sdk/world/Actor.hpp`; it is not an offsets header.

## Signature catalog added

`src/mod/GameSignatures.h` now stores the eight reference patterns needed for the first render path: RenderLevel, NormalTick, the three tessellator calls, MeshHelpersRenderMeshImmediately2, ActorIsPlayer, and ActorFetchNearbyActorsSorted. The patterns were copied from `QYCottage/BedrockTools` `main`, `src/sdk/memory/Signatures.cpp`, as inspected on 2026-12-15.

The signature unit test now checks that every catalog entry parses. This only validates pattern syntax; it does not prove a unique match exists in the installed Minecraft binary. The catalog is deliberately not wired into hooks yet. Before installing any hook, the exact target build must produce one unique match for each required signature and the function calling conventions must be independently confirmed.

## Runtime signature diagnostics

`src/mod/GameSignatureDiagnostics.cpp` performs a one-shot, read-only scan of the eight candidate signatures when the mod is enabled. It reports aggregate counts for unique, missing, ambiguous, and invalid patterns in the Levi/Preloader log. Resolved addresses are not stored or called, and no hooks are installed. This is an intentional checkpoint: the exact 1.26.70 process can now report whether the reference patterns match before any native callback is attempted.

The diagnostic scan is not proof that the function prototypes, offsets, or render state are correct. A unique byte-pattern match is necessary but not sufficient for safe hooking.

## Current status

- [x] Android build and .levipack packaging pipeline previously succeeded.
- [x] Red color and 1.2-block width defaults are represented in configuration.
- [x] Pure box geometry helper implemented.
- [x] Geometry tests added to CI.
- [x] Candidate render/player signature patterns catalogued and syntax-tested (runtime match counts are now logged).
- [x] Read-only runtime signature diagnostics added; no hooks are installed.
- [ ] Render hook and 3D line drawing integrated.
- [ ] Nearby player filtering integrated.
- [ ] In-game validation on 1.26.70.

The generated package is still a prototype shell, not yet a functioning player-box renderer.

## Render-hook API and callback requirements verified

The Preloader Android 0.2.2 header `include/pl/memory/Hook.hpp` confirms the public API:

- `pl::memory::hook(target, detour, original, priority)` returns zero on success.
- `pl::memory::unhook(target, detour)` removes the detour.
- `pl::memory::HookHandle` provides move-only RAII cleanup.

The BedrockTools reference wrapper uses the same API. Its world-render detour has the exact shape `void(void* levelRenderer, void* screenContext, void* view)`: it invokes the original render function and then dispatches registered after-render callbacks. The callback itself receives `(levelRenderer, screenContext)`.

The overlay path is more than a tessellator call. The reference first obtains the player-renderer object and its selection-box material, then temporarily sets the screen-context shader color to white and restores the previous color afterward. It also uses a fixed-size render-mesh data buffer (`0x58` bytes) for mesh submission. These state-management details are part of the rendering contract and must not be omitted.

The reference nearby-actor wrapper returns a native vector of 16-byte entries and releases the vector's allocated buffer with the game's `operator delete` symbol in its destructor. Any local port must preserve that ownership rule on every exit path. The reference player-tick callback also comes from its event system; it is not safe to assume that a generic tick function's `this` pointer is always a LocalPlayer without verifying the exact hooked function ABI.

## Updated integration checkpoint

- [x] Confirmed the Preloader 0.2.2 hook and unhook API from its public header.
- [x] Confirmed the reference after-render callback ABI and original-function call order.
- [x] Confirmed the overlay's material, shader-color restoration, mesh-buffer, and nearby-actor ownership requirements.
- [ ] Port the hook with an owned handle and verified enable/disable cleanup.
- [ ] Capture the local player using a verified 1.26.70 callback/event path.
- [ ] Port the overlay only after the required signatures and object layouts are validated in the target process.
- [ ] Draw the configured red 1.2-block boxes with ordinary depth testing.
- [ ] Validate in-game on Minecraft 1.26.70.

The latest CI run for commit `156ba0f91756b7f3fbeba91a929664792d9e641d` completed successfully, including both test suites and Android package generation. This confirms compilation and packaging of the current prototype, not in-game rendering.
