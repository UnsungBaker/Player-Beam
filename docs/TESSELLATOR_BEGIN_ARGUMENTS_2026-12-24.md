# TessellatorBegin ABI behavior recheck — 2026-12-24

## Target identity

Exact target ELF from release `binary-test3`:

- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- TessellatorBegin candidate: `0x0a1ed7d0`
- FDE: `0x0a1ed7d0..0x0a1ed9d0`

## AArch64 argument behavior observed

The function saves these incoming registers:

- `x0`: Tessellator object pointer.
- `x1`: not read or saved in the inspected function body. Existing callers may pass null; this function body does not consume the register.
- `w2`: stored as a byte at Tessellator offset `+0x8`. Later branches distinguish values 1, 2, and 4; for value 4 the capacity calculation divides by 2. This is a selector/discriminator, but its exact public enum name is not established.
- `w3`: used as a signed requested-count/capacity value. Negative values skip the capacity-growth path; nonnegative values update the stored capacity bound.
- `w4`: only bit 0 is retained and stored in a flag byte at object offset `+0x299`; later capacity logic consults that flag. The higher bits are not used in the inspected body.

The implementation explicitly handles selector values 1, 2, and 4. Therefore the project's `w2=4` is a recognized branch, not an unknown value. The project's `w3=24` is a nonnegative requested count, and `w4=0` clears the observed flag bit.

The second pointer argument is not consumed by this candidate function body. Keep the ABI slot in the function-pointer declaration, but do not invent a semantic name for it.

## Other Tessellator calls

The exact-build ABI recheck also corroborates:

- Color candidate `0x0a1edd84`: object pointer in `x0`, four float channels in `s0-s3`.
- Vertex candidate `0x0a1ee020`: object pointer in `x0`, three float coordinates in `s0-s2`.

## Limits

This validates register-level behavior and the project's Begin selector/count/flag combination against the exact target body. It does not prove the semantic name of selector value 4, the complete Tessellator state model, the safe render thread/pass, or the complete RenderMesh result-object layout. No runtime hook or source behavior was changed.
