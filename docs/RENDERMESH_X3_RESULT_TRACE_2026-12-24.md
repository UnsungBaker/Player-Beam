# RenderMesh x3 result-pointer trace — 2026-12-24

## Target identity

All observations below were produced against the exact `libminecraftpe.so` from release `binary-test3`.

- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- ABI: ELF64 little-endian AArch64
- RenderMesh candidate: RVA `0x0ad31764`
- Caller examined: RVA `0x0ad904f0`

## Confirmed argument flow

The direct caller at `0x0ad904f0` prepares the call as follows:

- `x0`: screen/render context
- `x1`: Tessellator object
- `x2`: address of the material-like field at context/player offset `0x1090` (the address is passed, not the field value)
- `x3`: pointer to caller-owned temporary/result storage

The RenderMesh candidate at `0x0ad31764` preserves these roles. It saves the original `x3` in `x20`, then forwards it as `x5` to helper `0x11747590`. That helper moves `x5` into `x6` before calling `0x11747700`. The latter retains `x6` and reads a 32-bit value from `[x6 + 0x18]`.

This establishes the pointer-provenance chain:

```
RenderMesh x3
  -> RenderMesh x5
  -> helper 0x11747590 x6
  -> helper 0x11747700 reads uint32 at x6 + 0x18
```

The caller at `0x0ad904f0` supplies a stack object based at `sp - 0x50`, initializes the 32-bit field at `sp - 0x38` (exactly `x3 + 0x18`), and reads that field after RenderMesh returns. Other direct callers show the same `x3 + 0x18` initialization/consumption pattern.

## What this validates

At the AArch64 ABI level, the RenderMesh candidate's four leading arguments are pointer arguments with these roles: context, Tessellator, material-field address, and caller-owned result storage. The existing function-pointer shape `void (*)(void*, void*, void*, char*)` is ABI-compatible with those four pointer registers.

The `x3` object contains at least a 32-bit field at byte offset `0x18`. The field behaves as a result/dispatch value: the helper reads it and uses it in a subsequent dispatch-table lookup. It should not be named a simple boolean status without further semantic proof.

## Still unresolved

- The complete C++ type, total size, alignment, and ownership semantics of the `x3` object.
- Whether any other fields in that object are consumed through paths not covered by this helper chain.
- The semantic meaning and valid value range of the 32-bit field at offset `0x18`.
- Whether the project's `meshData[0x58]` allocation matches the complete required object contract. The observed `+0x18` access alone does not validate `0x58` as the required size.
- Tessellator Begin's full argument semantics, especially the second argument and the project's mode value `4`.

## Safety decision

No source hooks, signatures, function pointers, or compatibility gates were changed. The render-thread and safe-pass questions remain open. Do not install or test a build until those gates and the exact-build signature integration are validated.
