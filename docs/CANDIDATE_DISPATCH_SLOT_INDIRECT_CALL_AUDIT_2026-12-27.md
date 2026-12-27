# Candidate dispatch-slot indirect-call audit — 2026-12-27

## Scope
Static audit only against the exact Bedrock ELF from release `binary-test3`.
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

No Player-Beam runtime code was changed, no package was produced for installation, and no in-game test was performed.

## Workflow
- Workflow: `audit-candidate-dispatch-callers.yml`
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/52098496600
- Result: success; exact target SHA-256 and Build ID verified.
- Scan: 81,940,948 executable instructions.
- Pattern count: 37,235 `LDR X,[base,#0xc8]` instructions.
- Heuristic candidates with a BLR of the loaded register within 12 instructions: 5,785.

## Important correction
The scan is intentionally broad and does **not** prove that a load from `[object_vptr + 0xc8]` uses the specific candidate table at `0x13bc81f0`. The output contains many unrelated virtual-dispatch sites.

Examples of clearly unrelated contexts:
- `0x5c56e14` inside `cohtml::dom::CanvasRenderingContext2D::Transform`.
- `0x5c60c74` inside `cohtml::dsp::Box::DrawBackgroundGradient`.
- `0x5c60eb8` inside `cohtml::dsp::Box::PrepareCommandsForGradient`.
- `0x5c6171c` inside `cohtml::dsp::Box::DrawInlineBackgroundGradient`.
- `0x13710878` inside `Java_com_mojang_minecraftpe_MainActivity_nativeRunNativeCallbackOnUiThread`, an explicitly UI-thread callback path.
- `0x1369c1bc`, `0x1369cfdc`, and `0x136e14ec` are in a large deallocation/cleanup region and do not establish world rendering.

These examples demonstrate why the +0xc8 offset alone is not a useful class or thread identifier. In particular, the UI-thread hit is not evidence for the world-render thread.

## Interpretation
The prior candidate relocation at `0x13bc82b8 -> 0x0a4f8d0c` remains an unproven dispatch-table hypothesis. The new scan did not tie any of the generic +0xc8 virtual calls to that exact vptr/table base. The two constructor-like stores of `0x13bc81f0` also do not identify the owner or prove that the structure is the relevant render dispatcher.

Therefore:
- Render thread remains unconfirmed.
- Safe world-render insertion point remains unconfirmed.
- This scan does not validate Tessellator or RenderMesh arguments.
- `lineThickness` remains unimplemented.
- Minecraft 1.26.71.1 runtime testing remains not performed.

## Next investigation
Do not expand another global scan of every +0xc8 virtual call. Instead, trace the exact candidate table base `0x13bc81f0` through its constructor stores and object lifetime, then identify a callsite whose loaded vptr is proven to equal that exact address (or a legitimate address-point adjustment within that table). Correlate that object owner with RenderLevel's caller chain and thread lifecycle. Keep the exact-build compatibility gate closed until then.
