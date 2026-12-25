# Player-Beam Source Safety Audit (2026-12-25)

## Exact target
- Release: `binary-test3`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Branch reviewed: `prototype/player-boxes`

## Confirmed source blockers

### 1. Runtime build-ID gate does not match the supplied target
- `src/mod/GameSignatureScanner.h` expects `c49cfa3e05869104c8915406b8865945b9d9c8a7`.
- The exact supplied target has Build ID `fe42af0577971740c92ff18cd32978ef4287d824`.
- Therefore `startWorldRenderer` returns false before resolving any signature for this supplied binary.
- This gate must not simply be changed until the exact profile and runtime ABI are verified.

### 2. WorldRenderer uses the wrong signature namespace
- `src/mod/WorldRenderer.cpp` includes `mod/GameSignatures.h`.
- Its patterns explicitly document themselves as candidates copied from Bedrock 1.26.70 and not runtime-verified.
- The exact-build fingerprints are in `mod/GameSignatures_1_26_71_1.h`, under namespace `player_beam::game_signatures::bedrock_1_26_71_1`.
- The exact header is not included or referenced by the current renderer.
- It also does not provide exact-build verified entries for ActorIsPlayer or ActorFetchNearbyActorsSorted. Their old patterns cannot be treated as exact-build matches.

### 3. Package metadata still targets 1.26.70
- `CMakeLists.txt` defaults `MOD_MINECRAFT_VERSIONS` to `["1.26.70"]`.
- The requested runtime target is 1.26.71.1.
- This is a packaging mismatch, not proof of binary incompatibility by itself; it should be corrected before producing a candidate package.

### 4. RenderMesh caller data remains an unsafe guessed buffer
- The renderer passes `char meshData[0x58]` as x3.
- Exact-build caller audits show x3 points to caller-owned temporary data with a meaningful 32-bit field at +0x18, initialized before the call and read afterward for callback dispatch.
- Callee forwarding confirms a read of +0x18, but not the complete structure, writer, ownership, lifetime, or field semantics.
- Do not replace this buffer with a guessed struct or change the RenderMesh call until the full contract is established.

### 5. Render insertion/thread remains unproven
- Current `renderDetour` calls the original RenderLevel function and then draws boxes.
- Static caller/FDE and EGL/GL import evidence has not tied RenderLevel execution to the Android render thread or established which render pass is safe.
- The existing hook is therefore not validated for runtime use.

### 6. lineThickness is configured but unused
- `ModConfig` exposes `lineThickness` with default 2.5.
- `drawPlayerBoxes` generates 12 zero-width line segments and never reads `g_config.lineThickness`.
- No imported `glLineWidth` API was found in the exact target. Geometry-based ribbons/quads remain a possible approach, but their render-state and vertex contract are not yet validated.

### 7. Additional source-level risk observations
- `readActorAabb` obtains and validates a state-vector pointer, but then reads the AABB from a separate hard-coded component slot. The current static evidence does not fully validate that object layout for all player actors.
- `drawPlayerBoxes` uses `g_actorIsPlayer` and nearby actor enumeration signatures from the legacy header, neither proven exact-build.
- `ScopedShaderColor` mutates a presumed screen-context color holder at hard-coded offsets. The current audit has not established the complete object layout or render-state ownership.
- The current C++ renderer is not a safe basis for an in-game test.

## Deep-callsite workflow repair
- Workflow: `.github/workflows/audit-render-thread-deep-callsites.yml`
- Fixed Python regex escaping and newline formatting.
- Commit: `5f90d08ee1a2fe4c4bd79daf7a7baaf31b27e946`
- The workflow has not been run. The available GitHub connection does not expose a workflow-dispatch action, and API-created commits do not trigger push workflows in this repository integration. Do not claim the artifact was produced.

## Checklist status
- Render thread: not confirmed.
- Safe insertion point: not confirmed.
- Tessellator/RenderMesh: Tessellator argument behavior is substantially supported, but the combined contract is not complete because RenderMesh x3 remains unresolved.
- lineThickness: not implemented.
- In-game test on 1.26.71.1: not performed.

## Safety decision
No runtime source, function pointer, hook, signature, or compatibility gate was changed. Do not install or test the current native build on the game. The next safe engineering step is to finish exact-build signature/ABI research and define a render-state-safe drawing strategy before enabling the gate.
