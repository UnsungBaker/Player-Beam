# RenderLevel candidate page memory-use trace — 2026-12-28

## Target verification

The workflow downloaded the exact Minecraft 1.26.71.1 target ELF from release `binary-test3` and verified:
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

## Results

Successful workflow run: https://github.com/UnsungBaker/Player-Beam/actions/runs/52323971534

- Executable 32-bit words scanned: 58,342,818.
- ADRP candidates targeting pages `0x13acf000` and `0x13ad0000`: 390.
- Direct memory accesses identified in `0x13acfe00..0x13ad0500` by the bounded ADRP + short-window scan: 0.
- RELA relocation destinations inside the candidate region: 190.
- RELA addends pointing into the candidate region: 0.
- RELR relocation destinations inside the candidate region: 0.
- RELR stored pointers pointing into the candidate region: 0.

The 190 RELA records show that the candidate region contains relocation destinations. Their addends do not point back into the same candidate region. This is consistent with the previously observed function-pointer-like values stored there, but does not identify the owning type or prove the structure's runtime purpose.

## Interpretation limits

The scan does not resolve arbitrary pointer chains, GOT indirection, runtime-generated pointers, all register dataflow, or runtime execution. The relocation audit identifies static relocation-backed values only; it does not establish which code reads the slots or on which thread.

Therefore, these results do not confirm the render thread, a safe render callback, or a hook point. They do not validate Tessellator/RenderMesh arguments and do not justify enabling the current runtime hook.

No runtime hook, Tessellator call, RenderMesh payload, or package was changed by this analysis.
