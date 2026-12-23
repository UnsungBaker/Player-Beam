# Runtime gate and target-profile wiring recheck — 2026-12-22

## Scope

Re-read the current `prototype/player-boxes` renderer and signature scanner against the exact Minecraft Bedrock 1.26.71.1 ARM64 ELF supplied in release `binary-test3`.

Target ELF:
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

No runtime source, hook, signature, or compatibility gate was changed.

## Finding 1 — the current gate rejects the supplied target

`src/mod/GameSignatureScanner.h` still sets `kExpectedGameBuildId` to:

`c49cfa3e05869104c8915406b8865945b9d9c8a7`

This does not match the supplied 1.26.71.1 ELF Build ID above. `startWorldRenderer()` compares the loaded library ID against this constant and returns false on mismatch before resolving any function or installing hooks.

Therefore, on the supplied target, the current branch cannot activate the renderer. This is a confirmed source-level rejection, not a guess about runtime behavior.

## Finding 2 — exact-build signatures exist but are not consumed

`src/mod/GameSignatures_1_26_71_1.h` defines six target-specific patterns: RenderLevel, NormalTick, TessellatorBegin, TessellatorColor, TessellatorVertex, and MeshHelpersRenderMeshImmediately2.

However, `WorldRenderer.cpp` includes only `GameSignatures.h` and resolves all eight entries from the legacy `game_signatures` namespace. The legacy header explicitly describes those patterns as 1.26.70 candidates.

The exact-build header also lacks target-specific ActorIsPlayer and ActorFetchNearbyActorsSorted entries. The nearby-actor ABI and ownership analysis is not sufficient to safely replace these with guessed signatures.

One exact-build pattern, MaterialGroupCommon, is explicitly documented in the header as matching RVA `0x0902bccc` inside a caller, not at a function entry. It must not be bound as a callable function.

## Consequences

- The old Build ID constant independently prevents the renderer from starting on the supplied target.
- Merely changing the Build ID would be unsafe: the active scan list would still use legacy patterns.
- Merely switching the six known patterns would still leave actor classification and nearby-actor enumeration unresolved.
- The render-thread and safe-pass questions remain open; the existing RenderLevel candidate has two call sites in one containing caller, and no authoritative thread/pass contract has been established.
- `lineThickness` remains unused. No verified native line-width argument has been found; geometry-based thickness must wait until the rendering contract and camera basis are understood.

## Checklist impact

- Render thread: **not confirmed**.
- Safe draw insertion point: **not confirmed**.
- Tessellator/RenderMesh arguments: **partial** — Tessellator arguments are strongly corroborated; RenderMesh x2/x3 remain incomplete.
- `lineThickness`: **not implemented**.
- In-game test on 1.26.71.1: **not performed**.

## Decision

Keep the compatibility gate closed. Do not update the Build ID constant, wire the partial exact-build profile, or install the renderer hooks until all required target-specific entries and contracts are validated.