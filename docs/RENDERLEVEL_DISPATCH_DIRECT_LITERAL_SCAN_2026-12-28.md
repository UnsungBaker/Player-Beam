# RenderLevel dispatch direct-literal reference scan — 2026-12-28

## Target verification

The workflow downloaded the exact Minecraft 1.26.71.1 target ELF from release `binary-test3` and verified:
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

## Scan

Workflow run: https://github.com/UnsungBaker/Player-Beam/actions/runs/52325894645

- Executable 32-bit words scanned: 58,342,818.
- Direct AArch64 ADR instructions targeting `0x13acfe00..0x13ad0500`: 0.
- Integer LDR-literal instructions targeting `0x13acfe00..0x13ad0500`: 0.

This adds two narrow negative results to the earlier scan:
- No bounded ADRP + short-window memory access was identified into the candidate region.
- No direct ADR or integer LDR-literal instruction targets the candidate region.

## Interpretation

The current static evidence does not reveal a direct code reference to the candidate relocation cluster through these instruction forms. The 190 RELA destinations inside the region remain consistent with a data structure containing relocated function pointers, but they do not identify who reads that structure.

The likely remaining static paths to investigate are indirect: an object field or global pointer loaded elsewhere, a GOT or relocation-backed pointer outside this region, register-propagated address construction, or a runtime-created/registered dispatch object. These possibilities are not established facts.

## Limits and safety

This scan does not perform full interprocedural register dataflow, resolve arbitrary pointer chains, emulate runtime initialization, identify the owning C++ type, or establish which thread accesses the structure.

It does not confirm the render thread or a safe hook point. It does not validate the Tessellator/RenderMesh payload and does not justify enabling the runtime hook.

No runtime hook, Tessellator call, RenderMesh payload, or installable package was changed by this analysis.
