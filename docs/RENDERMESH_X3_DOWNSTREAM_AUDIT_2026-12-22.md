# RenderMesh x3 downstream audit — 2026-12-22

Target
- Minecraft Bedrock 1.26.71.1 ARM64
- Supplied ELF SHA-256: 7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329
- Build ID: fe42af0577971740c92ff18cd32978ef4287d824
- GitHub Actions run: https://github.com/UnsungBaker/Player-Beam/actions/runs/51077200522
- Artifact: minecraft-elf-report (17554464062)

## New static evidence

At candidate caller RVA 0x0ad31764:
- x3 is saved in x20.
- The call at 0x0ad317e4 passes that value as x5 to 0x11747590.
- 0x11747590 forwards x5 as x6 to 0x11747700 (0x11747600: mov x6,x5; 0x11747608: bl 0x11747700).
- 0x11747700 preserves x6 in x24 (0x11747724: mov x24,x6).
- In the helper body, x24 is read at offset +0x18 as a 32-bit value (0x117478d4: ldr w19,[x24,#0x18]).
- On a later path, the same helper writes a 32-bit value at +0x20 (0x11747ebc: str w25,[x24,#0x20]).
- A second wrapper beginning at 0x11747c8c reads a 32-bit field from its x3 argument at +0x20 (0x11747cbc: ldr w19,[x3,#0x20]) and forwards the pointer as x6 into 0x11747700 (0x11747ce8, 0x11747d3c).

This corroborates that the forwarded x3 pointer is a structured in/out context with at least a readable 32-bit field at +0x18 and a readable/writable 32-bit field at +0x20 on the observed paths. The observed minimum accessible span is therefore at least 0x24 bytes. The current source's 0x58-byte local storage is large enough in raw byte count and has 8-byte alignment, but this does NOT validate its semantic layout, initialization requirements, all fields, ownership, lifetime, or whether it is the correct object for every call path.

## Important limits

- The static trace does not identify a C++ type or field names.
- It does not establish that +0x18 is a status enum or that +0x20 has any particular semantic meaning.
- It does not establish the complete object size or alignment contract.
- It does not establish x2's formal type/ownership.
- It does not validate the current call site's material/tessellator arguments as a whole.
- It does not resolve the primitive-mode discrepancy: an exact-build caller uses integer mode 1 while the source reference path uses 4. No change should be made until enum semantics and the exact call contract are independently established.
- No runtime hooks, function pointers, compatibility gates, or drawing code were changed by this audit.

## Checklist impact

RenderMesh ABI validation remains PARTIAL. The x3 pointer's minimum accessed offsets are better corroborated, but the full object contract is still unknown. No user checklist item is complete based on this report.
