# Source integration safety audit — 2026-12-24

## Scope

Static review of `src/mod/WorldRenderer.cpp`, `src/mod/PlayerBoxGeometry.h`, and `src/mod/GameSignatures_1_26_71_1.h` on branch `prototype/player-boxes`. Target ELF identity remains SHA-256 `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`, Build ID `fe42af0577971740c92ff18cd32978ef4287d824`.

## Findings

1. **The runtime renderer still resolves the legacy signature table.** `WorldRenderer.cpp` includes `mod/GameSignatures.h` and builds its eight-pattern array from `game_signatures::...`. It does not use `game_signatures::bedrock_1_26_71_1` from the exact-build profile. That exact profile currently contains six fingerprints and does not include the actor predicate or nearby-actor enumerator. Therefore simply switching headers would leave two required signatures unresolved and would not be a safe integration.

2. **The render detour invokes drawing after every RenderLevel invocation.** The exact-target caller analysis found two direct RenderLevel call sites in one caller path. Their pass meanings and thread relationship remain unknown. Drawing after the original function may therefore run more than once or after an unsuitable sub-pass. No once-per-frame suppression is justified until the call sequence is understood.

3. **The current RenderMesh temporary is not validated.** The source allocates `char meshData[0x58]`, while exact-target analysis only establishes that a 32-bit field at offset `+0x18` is read through the helper chain. The complete object size, alignment, other fields, and semantic contract remain unknown.

4. **The source has an apparent actor-bounds access hazard.** `readActorAabb` reads the pointer at actor offset `0x230 + 0x8`, then copies an AABB from that pointer. The same function separately reads the state-vector pointer at `0x230`. The component interpretation and lifetime of the second pointer are not fully proven; do not treat this as validated actor layout.

5. **`lineThickness` is not consumed.** `drawPlayerBoxes` generates 12 zero-width line segments and submits pairs of vertices. `PlayerBoxGeometry.h` adjusts box width, not stroke thickness. The exact target ELF audit found OpenGL ES imports but no direct `glLineWidth` import or `vkCmdSetLineWidth` reference. A mesh-based ribbon/quad implementation remains a design possibility, not yet implemented or validated.

6. **Thread and graphics-state assumptions remain open.** The source temporarily writes a shader color holder and a dirty flag at hard-coded offsets. Their exact ownership, lifetime, and safe mutation phase have not been established for this target.

## Checklist impact

- Render thread: not confirmed.
- Safe insertion point: not confirmed.
- Tessellator/RenderMesh arguments: partial ABI evidence only; full contract incomplete.
- `lineThickness`: not implemented.
- Minecraft 1.26.71.1 in-game test: not performed.

## Decision

No runtime code, hooks, function pointers, signatures, compatibility gate, or build artifacts were changed. Do not install/test this renderer until the exact-build signature set, actor layouts, render-thread/pass contract, and RenderMesh temporary contract are validated.
