# 3D Rendering Research

Target: Minecraft Bedrock 1.26.70 on Android / LeviLauncher.

## Findings

The Preloader Android 0.2.2 SDK does not expose a ready-made 3D world-render callback, but it does expose the low-level hook/unhook API. Player Beam now contains a guarded first renderer implementation that uses that API and the reference BedrockTools render path. The code is build-tested separately from in-game behavior; actual Minecraft 1.26.70 runtime validation is still required.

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

## Renderer implementation added

`src/mod/WorldRenderer.cpp` now implements the first guarded integration:

1. Resolves all eight required signatures and refuses to install if any are missing or ambiguous.
2. Installs the local-player tick hook and the `RenderLevel` hook; the render detour always calls the original renderer before drawing.
3. Captures the local player, queries nearby actors, filters to other players, and rejects invalid/non-finite AABBs.
4. Uses `PlayerBoxGeometry.h` to build 12 edges with the configured 1.2-block horizontal footprint and the actor's real vertical bounds.
5. Draws the edges in the configured hex color using the reference selection-box material and restores the shader-color holder with an RAII guard.
6. Releases the native nearby-actor result buffer and removes both hooks when the mod is disabled or unloaded.
7. Does not install hooks partially: if the second hook fails, the first is removed.

The renderer does not enable a through-wall/x-ray path. It uses the game's selection-box material in the ordinary world render pass. The `lineThickness` setting is not yet applied because the reference tessellator path used here does not expose a verified line-width control.

## Remaining validation

1. Confirm the eight signatures resolve uniquely in the actual 1.26.70 process.
2. Install the `.levipack` in LeviLauncher and verify the callback, nearby-player query, material state, and AABB access in a real world/server.
3. Confirm ordinary depth behavior and check for crashes or rendering artifacts before calling the feature complete.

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

The signature unit test checks that every catalog entry parses. This validates pattern syntax only. At runtime, the diagnostics scan the installed Minecraft binary, and the renderer independently resolves every required signature again before installing hooks. The renderer refuses to install if any signature is missing or ambiguous.

## Runtime signature diagnostics

`src/mod/GameSignatureDiagnostics.cpp` performs a one-shot, read-only scan of the eight candidate signatures when the mod is enabled. It reports aggregate counts for unique, missing, ambiguous, and invalid patterns in the Levi/Preloader log. Resolved addresses are not stored or called by the diagnostic pass itself. If all eight are unique, `WorldRenderer.cpp` performs a second resolution pass and attempts the two guarded hooks.

The diagnostic scan is not proof that function prototypes, offsets, or render state are correct. A unique byte-pattern match is necessary but not sufficient for safe hooking; the callback and native data layouts still require in-game validation.

## Current status

- [x] Android build and .levipack packaging pipeline previously succeeded.
- [x] Red color and 1.2-block width defaults are represented in configuration.
- [x] Pure box geometry helper implemented.
- [x] Geometry tests added to CI.
- [x] Candidate render/player signature patterns catalogued and syntax-tested (runtime match counts are now logged).
- [x] Read-only runtime signature diagnostics added; guarded hooks are installed only when every required signature resolves uniquely.
- [x] Guarded render and local-player tick hooks integrated.
- [x] Nearby player filtering and 3D line drawing integrated in code.
- [ ] In-game validation on 1.26.70.

The generated package is now a renderer prototype. Its native hooks and drawing path compile only after CI confirmation; successful compilation does not prove that runtime signatures, object offsets, or visuals behave correctly in the game.

## Render-hook API and callback requirements verified

The Preloader Android 0.2.2 header `include/pl/memory/Hook.hpp` confirms the public API:

- `pl::memory::hook(target, detour, original, priority)` returns zero on success.
- `pl::memory::unhook(target, detour)` removes the detour.
- `pl::memory::HookHandle` provides move-only RAII cleanup.

The BedrockTools reference wrapper uses the same API. Its world-render detour has the exact shape `void(void* levelRenderer, void* screenContext, void* view)`: it invokes the original render function and then dispatches registered after-render callbacks. The callback itself receives `(levelRenderer, screenContext)`.

The overlay path is more than a tessellator call. The reference first obtains the player-renderer object and its selection-box material, then temporarily sets the screen-context shader color to white and restores the previous color afterward. It also uses a fixed-size render-mesh data buffer (`0x58` bytes) for mesh submission. These state-management details are part of the rendering contract and must not be omitted.

The reference nearby-actor wrapper returns a native vector of 16-byte entries and releases the vector's allocated buffer with the game's `operator delete` symbol in its destructor. Any local port must preserve that ownership rule on every exit path. The reference `GameHooks.cpp` uses the `NormalTick` signature with a `void(*)(void*)` callback and publishes that actor as its `LocalPlayerTickEvent`. Player Beam uses the same candidate ABI to snapshot the local actor after calling the original tick function; this still needs confirmation in the target game build.

## Updated integration checkpoint

- [x] Confirmed the Preloader 0.2.2 hook and unhook API from its public header.
- [x] Confirmed the reference after-render callback ABI and original-function call order.
- [x] Confirmed the overlay material, shader-color restoration, mesh-buffer, and nearby-actor ownership requirements.
- [x] Added guarded tick/render hooks with rollback if the second hook fails.
- [x] Added local-player snapshotting, nearby-player filtering, AABB validation, and 12-edge drawing.
- [x] Added hook cleanup on disable/unload while retaining callback pointers for any callback already in flight.
- [ ] Confirm the eight signatures and object offsets against the running Minecraft 1.26.70 process.
- [ ] Validate visuals, depth behavior, and stability in-game.

The current CI run is checking the renderer implementation and Android package. A successful build will confirm compilation and packaging only, not in-game rendering.
