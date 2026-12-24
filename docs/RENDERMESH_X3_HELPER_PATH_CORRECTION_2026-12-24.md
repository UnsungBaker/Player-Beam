# RenderMesh x3 Follow-up: Corrected Helper Path (2026-12-24)

## Exact binary
- Release: `binary-test3`
- Build ID and SHA-256 were verified by the workflow before disassembly.
- Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/51675110630
- Commit analyzed: `61af7655085a835508bd1efcefe3352bf8804bcc`

## Important correction
The additional target `0x1174474c` is **not** the RenderMesh x3 result writer. Its FDE is a separate function body whose instructions operate on an application-exit-info object:
- It saves x0..x5 as its own arguments.
- It reads `[x20]`, initializes fields at offsets `+0x30`, `+0x38`, `+0x39`, `+0x40`, and other offsets in `x19`.
- The report finds a direct caller at `0x0a1eff04`, in an application-exit cleanup/serialization path.
- No evidence links this function to the RenderMesh helper chain.

Therefore, the earlier hypothesis that the RenderMesh x3 pointer was forwarded to `0x1174474c` and written there is withdrawn. Do not use that target as proof of the RenderMesh result structure.

## Confirmed forwarding path
From the exact-build disassembly:
1. RenderMesh candidate `0x0ad31764` saves incoming x3 in x20.
2. At its call to `0x11747590` (`0x0ad317e4`), it passes that original x3 pointer as x5.
3. `0x11747590` moves incoming x5 to x6 at `0x11747600`, then calls `0x11747700`.
4. `0x11747700` saves x6 in x24 at `0x11747724`.
5. `0x11747700` later reads a 32-bit value from `[x24 + 0x18]` at `0x117478d4` and uses it in a dispatch/table lookup path.

This confirms forwarding and a read of the +0x18 field, but **does not identify a write** to that field or establish the complete type, initialization, ownership, or lifetime of the x3 structure.

## Status
- x3 is still best described as a caller-provided context/data pointer forwarded through helper calls.
- The +0x18 member is observed being read as a 32-bit value in `0x11747700`; its semantic meaning is unresolved.
- The earlier “output/result status field” interpretation is not sufficiently proven and must remain provisional.
- x2 remains an object/reference pointer with nested pointer access and a read at nested-object offset +0x40; exact type/ownership remain unresolved.
- Do not change the runtime RenderMesh call, x3 structure definition, or compatibility gate on this evidence alone.

## Next reverse-engineering target
Trace every producer of the object passed as x3 into `0x0ad31764`, then identify all stores to its +0x18 member before and during the helper chain. Correlate those stores with all post-call consumers in the exact target binary. Keep the render-thread and safe-insertion-point questions separate.
