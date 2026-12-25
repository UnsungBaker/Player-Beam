# RenderMesh x3 Dispatch-Field Follow-up (2026-12-25)

## Exact target

- Release: `binary-test3`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- RenderMesh candidate: `0x0ad31764`
- Evidence: exact-build artifact from workflow run `51675110630`, artifact `render-result-consumer`; ELF report from run `50619493707`.

## Confirmed forwarding and dispatch behavior

The RenderMesh candidate saves incoming x3 in x20 and at `0x0ad317dc-0x0ad317e4` passes that same pointer as x5 to `0x11747590`.

At `0x11747590`:
- `0x11747600`: incoming x5 is copied to x6.
- `0x11747608`: calls `0x11747700`.

At `0x11747700`:
- `0x11747724`: x6 is saved in x24.
- `0x117478d4`: a 32-bit value is loaded from `[x24 + 0x18]`.
- `0x117478e8-0x11747914`: if the value is not -1, it is used as an index into a function-pointer table based at `0x13f9edc0`; the selected callback is invoked with x2 = x24 (the original x3 pointer).

This is stronger than merely observing a read: the +0x18 field is used as a callback-dispatch index, and the original x3 pointer is passed to the selected callback. The exact semantic name of the field and the callback's writes are still unknown.

The caller-side audit independently shows multiple RenderMesh callers initialize x3+0x18 to zero before the call and inspect the same field after return. This is consistent with a callback-dispatch field in caller-owned temporary/context data.

## What remains unknown

- Which callback-table entry is selected for each RenderMesh call path.
- Whether the selected callback mutates x3+0x18 or other fields.
- The complete structure layout, required size/alignment, initialization, ownership, and lifetime.
- Whether the current `char meshData[0x58]` happens to satisfy every path; observed offsets alone do not prove this.

## Runtime decision

Do not change the RenderMesh prototype, the x3 buffer, or the compatibility gate based on this partial contract. The next useful static step is to identify the callback table entries and trace the selected callback(s) for the RenderMesh call path. Runtime testing remains blocked by the unverified render thread/pass and other source-level ABI mismatches.

No C++ runtime source, function pointer, hook, or compatibility gate was changed.
