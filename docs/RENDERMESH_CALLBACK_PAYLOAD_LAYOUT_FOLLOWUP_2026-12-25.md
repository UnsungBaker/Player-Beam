# RenderMesh Callback Payload Layout Follow-up (2026-12-25)

## Exact target

- Release: `binary-test3`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Selector read: `0x117478d4`, `ldr w19, [x24, #0x18]`
- Callback table: `0x13f9edc0` (64 slots; 49 relocated entries)

## Additional exact-build callback evidence

The table-target audit maps the following entries:

- Index 0 -> `0x09f159e4`: single `ret` (no-op).
- Index 1 -> `0x09f159e8`: forwards to `0x11730410`.
- Index 2 -> `0x09f159f4`: reads the first 24 bytes from its third argument and copies them into the destination, including shared-reference handling.
- Index 38 -> `0x1174d368`: forwards to `0x1364d54c`.

The branch follow-up establishes:

### Index 1

At `0x11730410`:
- The callback's x3-state pointer arrives as x1 after the index-1 thunk.
- It reads a pointer from `[x1]`.
- It allocates a 32-byte object, copies two pointer-sized fields plus a 16-byte field from the pointed-to object, and performs shared-reference retention/release operations.

This is incompatible with treating the argument as an arbitrary, uninitialized byte buffer. It expects structured pointer state and ownership semantics.

### Index 38

At `0x1364d54c`:
- The callback receives the original x3-state pointer as x1.
- It reads a 32-bit selector from `[x1 + 0x20]` and dispatches through another table at `0x14075900`.
- It then clears/moves fields at offsets including `+0x00`, `+0x08`, and `+0x28`.

The nearest disassembler symbol label is a FilePickerManager JNI function. This is evidence about the target code path, not enough to assign the entire callback table to that class.

## What this means for x3

The `+0x18` field is used as a callback selector. The selected callback can interpret the rest of x3 as structured state, including pointers and nested selector fields. The callbacks inspected here demonstrate nontrivial copy/move and reference-count behavior.

The current C++ source passes `char meshData[0x58]{}` as x3. Zero initialization means the selector at `+0x18` begins at index 0; index 0 is a no-op callback. This is a significant warning that the current buffer does not represent a populated callback payload. It does **not** prove every RenderMesh execution path takes this callback route, so it is not yet a complete runtime diagnosis.

## Runtime decision

- Do not replace the buffer with a guessed C++ struct.
- Do not change the RenderMesh function pointer signature or compatibility gate.
- Do not install/test the current candidate package.
- Continue identifying the concrete x3 producer, valid selector values, object constructor, and lifetime/ownership contract.

## Checklist impact

- Render thread: still unconfirmed.
- Safe insertion point: still unconfirmed.
- Tessellator/RenderMesh argument contract: materially improved, still incomplete.
- `lineThickness`: still unused.
- In-game 1.26.71.1 test: not performed.

No runtime C++ source, hook, function pointer, or compatibility gate was changed.
