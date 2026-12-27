# Correction: candidate dispatch base is not established as a render vtable — 2026-12-27

## Exact-build verification
All findings refer to the `binary-test3` ELF:
- SHA-256 `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID `fe42af0577971740c92ff18cd32978ef4287d824`

## Correction to the earlier interpretation
The two stores of `0x13bc81f0` at `0xa4f5778` and `0xa4f7634` were previously described as constructor-like vptr stores. That wording was too strong and is withdrawn.

The disassembly labels both locations under the `_ZdlPvSt11align_val_t` symbol range, and their surrounding code contains object cleanup/deallocation behavior (including iteration over owned pointer ranges and destruction dispatch). These stores may be vptr transitions during destruction/cleanup, not construction. Their object type and exact role are not identified.

A third nearby family initializes related-looking pointers at offsets such as `+0xc08`, but those are separate subobject/table addresses and do not establish that `0x13bc81f0` is a world-render dispatcher.

## Why the broad +0xc8 scan is not evidence of ownership
The scan in workflow run https://github.com/UnsungBaker/Player-Beam/actions/runs/52098496600 finds 37,235 generic `LDR X,[base,#0xc8]` instructions and 5,785 heuristic LDR-to-BLR candidates. Many are unrelated UI/cohtml calls, cleanup code, and an explicitly named `MainActivity_nativeRunNativeCallbackOnUiThread` path. The scan does not prove that their base register contains `0x13bc81f0`.

## Conclusion
The candidate table/slot hypothesis is weaker than previously stated. No exact object was shown to load `0x13bc81f0` as its vptr and then dispatch through slot `+0xc8` in a world-render path. Do not use `0x0a4f8d0c` as a hook target based on this evidence.

## Checklist
- Render thread: unconfirmed.
- Safe world-render insertion point: unconfirmed.
- Tessellator and RenderMesh contracts: incomplete.
- `lineThickness`: not implemented.
- Minecraft 1.26.71.1 test: not performed.

## Next step
Trace the ownership and lifecycle of the object whose vptr is written at `0xa4f5778` / `0xa4f7634`, but only as a way to identify what that table actually belongs to. If it proves unrelated to world rendering, discard this candidate and return to the RenderLevel call chain. Do not change runtime hooks or produce a test package yet.
