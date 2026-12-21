# Render-level dispatch slot relocation follow-up — 2026-12-21

## Target identity

The uploaded `libminecraftpe.so` matches the intended Minecraft Bedrock 1.26.71.1 target:
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

Source artifact: Inspect Minecraft ELF workflow run #83, commit `7d400749a715fbfb60cc0ea695c68c31f3887f9c`.

## New relocation evidence

The report `render-level-relocation-fde-map.txt` parsed 117 AArch64 relative relocations in the interval `0x13ad0000..0x13ad0400`. Both previously selected slots are present and their relocation addends match parsed FDE starts:

- `0x13ad0080 -> 0x092acc8c`, FDE `0x092acc8c..0x092acfa8`.
- `0x13ad02e0 -> 0x092acfac`, FDE `0x092acfac..` (the next function's FDE range is available in the report's parsed set).

Neighboring relocation records confirm these are `R_AARCH64_RELATIVE` entries. The slot +0x80 is adjacent to entries resolving to `0x092aada0` and `0x092ad6ac`; slot +0x2e0 is adjacent to entries resolving to `0x092acfa8` and `0x092ad68c`.

This strengthens the association of both candidate code addresses with entries in the same relocation-backed data region. It does **not** prove the region is a vtable/dispatch table, identify the owning class/object, or show which call site selects either entry.

## Limits of the instruction scan

The new `render-level-page-slot-refs.txt` scanner found 34 ADRP instruction windows loading addresses elsewhere on page `0x13ad0000`. It did not find a direct LDR resolving to either exact candidate slot (+0x80 or +0x2e0). The separate code-reference reports remain deferred placeholders. Therefore there is not yet a direct code xref from a call site to either relocation slot.

FDE correlation means only that the relocation addend equals a function start recorded in unwind metadata. It does not establish semantic identity or hook safety.

## Decision

No runtime code, signature binding, hook, or compatibility-gate change is justified by this evidence alone. Keep the gate closed.

Still unproven:
- exact owning data structure and class identity for the relocation region;
- direct code reference and dispatch path for either slot;
- render-thread identity and callback multiplicity/phase;
- safe render-state lifetime at the proposed insertion point.

The next static-analysis step is a proper full-binary code-reference analysis for the exact addresses `0x13ad0080` and `0x13ad02e0`, including register/dataflow tracking beyond a short ADRP window and checking all relocation forms. Only after the owner and call chain are established should runtime-thread confirmation be considered.
