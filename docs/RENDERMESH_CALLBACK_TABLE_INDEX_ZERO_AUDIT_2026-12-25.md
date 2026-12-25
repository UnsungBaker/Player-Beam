# RenderMesh callback table result — 2026-12-25

## Exact target

The workflow verified the supplied `binary-test3` ELF before analysis:

- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

Workflow run: [51808735082](https://github.com/UnsungBaker/Player-Beam/actions/runs/51808735082)

Artifact: `rendermesh-callback-table` (artifact ID `17858095694`).

## Confirmed dispatch path

The exact-build disassembly establishes this path:

1. RenderMesh candidate `0x0ad31764` saves incoming `x3` and forwards it as `x5` to `0x11747590`.
2. `0x11747590` moves incoming `x5` to `x6`, then calls `0x11747700`.
3. `0x11747700` saves `x6` as `x24`.
4. At `0x117478d4`, it reads a 32-bit selector from `[x24 + 0x18]`.
5. If the selector is not `-1`, it indexes an eight-byte callback table based at `0x13f9edc0`, then calls the selected target with `x2 = x24` (the original RenderMesh `x3` pointer).

This is direct evidence that `x3 + 0x18` is used as a callback-dispatch selector in this helper path. It is not evidence of the complete structure layout or a semantic C++ type name.

## Index zero

The callback table has a relocation at slot `0x13f9edc0` (index 0), targeting `0x09f159e4`.

Exact disassembly at `0x09f159e4` is a single `ret`. Thus, when the selector is zero, this helper's callback dispatch selects a no-op stub and does not write to the supplied `x3` object.

The RenderMesh caller at `0x0ad904f0` initializes its stack field at `x3 + 0x18` to zero immediately before the call, then reads that field after RenderMesh and uses it as an index into a separate caller-side callback table at `0x13c0dfa0`. This corroborates the selector/dispatch role, while the caller-side callback's semantic purpose remains unresolved.

Several other direct callers show the same initialization-and-post-call-read pattern. Do not generalize index zero to all callers without checking each caller's actual initialized value.

## What this does not prove

- The complete size, layout, ownership, and lifetime of the object passed as RenderMesh `x3`.
- The semantic type or contract of RenderMesh `x2`.
- Whether any nonzero selector path mutates the caller object.
- That the RenderMesh function pointer prototype in the mod is fully correct.
- That calling RenderMesh from the current hook is safe.

Do not change the runtime RenderMesh call, guessed structure definition, render hook, or compatibility gate based on this result alone.

## Status

This closes an important uncertainty about the observed `x3 + 0x18` field's role, but checklist item 3 remains incomplete because the full RenderMesh argument contract and all Tessellator invariants are not yet validated.
