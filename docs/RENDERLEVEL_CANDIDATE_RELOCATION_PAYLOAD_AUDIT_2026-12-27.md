# RenderLevel candidate relocation payload audit — 2026-12-27

Target: `libminecraftpe.so`, release `binary-test3`
Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/52131166590

## Result

The exact relocation range `[0x13acfe00, 0x13ad0500)` contains **190 relocation records**:
- 189 `R_AARCH64_RELATIVE` records (type 1027)
- 1 type 257 record (`R_AARCH64_ABS64`) at `0x13ad04f0`

The two previously identified entries are confirmed directly from the dynamic relocation table:
- relocation destination `0x13ad0080` has addend `0x092acc8c`
- relocation destination `0x13ad02e0` has addend `0x092acfac`

Additional nearby entries include:
- `0x13ad0088 -> 0x092ad6ac`
- `0x13ad02d0 -> 0x092ab134`
- `0x13ad02d8 -> 0x092ab22c`

The addends are the relocated pointer values, not proof of the C++ type or the meaning of each function.

## Interpretation and limits

This confirms the low-offset relocation cluster really contains the RenderLevel wrapper and caller addresses. It is stronger evidence than the earlier page-wide ADRP count, which was unrelated to these low-offset entries.

However, the cluster's identity is still not established. A run of relative relocations and function addresses can belong to a vtable, callback array, dispatch structure, or another read-only pointer structure. We have not yet demonstrated:
- which object receives a pointer to this range;
- whether the range is one table or multiple adjacent tables;
- which exact slot is loaded at runtime before the indirect call;
- whether the call occurs on the Minecraft world-render thread.

The full executable ADRP scan found no immediate `ADRP + ADD` address construction targeting offsets `0x80..0x2e0` of page `0x13ad0000`. Therefore the table may be reached through another pointer/dataflow path; direct address construction has not been found by that pattern.

## Next step

Trace the exact pointer values and table boundaries through relocation-backed object construction and indirect-call dataflow. Keep the render hook and 1.26.71.1 runtime gate disabled until receiver ownership, call timing, and callback ABI are proven. No C++ hook or renderer changes were made and no package was installed.
