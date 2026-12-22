# RenderMesh callee x3 forwarding audit — 2026-12-22

Target ELF:
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Source artifact: `tessellator-abi-recheck`, inspected from the exact-build disassembly report.

## RenderMesh candidate entry: RVA 0x0ad31764

The entry saves the four incoming pointer-shaped arguments as follows:
- x0 -> x22
- x1 -> x19
- x2 -> x21
- x3 -> x20

It calls helper candidate `0x0a1edc88` with the original x1 in x0. On the inspected path, it later calls `0x0a1efd2c` with:
- x0 = local stack object at sp+8
- x1 = original x0 + 0x10
- x2 = original x2
- x3 = 0
- x4 = 0
- x5 = original x3
- x6 = 0

This establishes that the fourth RenderMesh argument is forwarded deeper into the implementation as a sixth argument to `0x0a1efd2c`; it is not used as a direct vertex-data pointer in the visible entry sequence.

## Intermediate helper: RVA 0x0a1efd2c

On the relevant path, this helper:
- saves incoming x3 into x21;
- saves incoming x2 into x22;
- later sets x5 = x21;
- calls `0x1174474c` with x5 carrying the original RenderMesh x3 value.

Therefore the original x3 pointer is forwarded again to a deeper helper at `0x1174474c`. The available disassembly does not include that deeper callee body, so it does not yet show which instruction writes the caller-observed status field at x3+0x18, nor the full structure layout.

## Interpretation

Combined with five independent callers that initialize a 32-bit stack slot and read it at x3+0x18 after RenderMesh returns, this further supports that x3 is an output/result/context pointer whose contents are consumed by downstream implementation code. It does **not** yet prove:
- the formal C++ type or exact structure name;
- the complete structure size, alignment, or other fields;
- whether the status slot is written directly by `0x1174474c` or by a later function it invokes;
- the ownership or lifetime contract of the pointed-to object.

The current Player-Beam `char meshData[0x58]` allocation may cover the observed +0x18 field in raw memory, but its semantics as a correctly initialized output structure remain unproven. Do not wire a guessed structure or change the runtime call yet.

## Next static inspection target

Inspect `0x1174474c` and its relevant callees/callers, then trace writes to the address passed in x5 and determine the status-field contract. Keep the compatibility gate closed while this remains unresolved.

## Checklist impact

- RenderMesh register positions: corroborated.
- RenderMesh x3 semantic role: stronger evidence for a forwarded output/result pointer, exact structure still unresolved.
- Tessellator primitive-mode semantics: unresolved; exact-build callers use mode 1 where current source uses 4.
- Render thread: not confirmed.
- Safe draw insertion point: not confirmed.
- `lineThickness`: not implemented; no supported width parameter found.
- In-game test on Minecraft 1.26.71.1: not performed.

No runtime hooks, function pointers, signatures, or compatibility gates were changed.
