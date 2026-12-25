# RenderMesh x3 Owner Accessor Follow-up (2026-12-25)

## Exact target

- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

## Getter bodies

Exact disassembly confirms:

- `0xa29ecf4`: `ldr x0, [x0, #0xa8]; ret`
- `0xa29ea40`: `ldr x0, [x0, #0x28]; ret`
- `0xa29e5e8`: loads `[x0 + 0x20]`, then invokes a virtual function through the nested object's vtable at slot offset `0x228`; it is not a simple field getter.

## RenderMesh caller path

The function beginning at `0xa09dbdc` has FDE range `0xa09dbdc..0xa09e208`.

- It saves incoming x1 as x20.
- It uses x20 with the +0x28 getter and the +0x20 virtual-call helper.
- At `0xa09dff0`, it calls the +0xA8 getter with x20.
- At `0xa09dff4`, the returned pointer is placed in x3.
- At `0xa09e004`, it calls the RenderMesh candidate `0x0ad31764`.

Thus, for this RenderMesh path, x3 is obtained from a field owned by the object passed as the caller's second argument. It is not a local stack buffer in this caller.

There are two direct callers of `0xa09dbdc` in the exact ELF, at `0xa0909c4` and `0xa09d8c0`. Both pass an object pointer in x1. The full constructor/type/ownership provenance of that object is still unresolved.

## Limits

A broad exact-build scan found 76 direct callers of the +0xA8 getter and 20,855 store instructions with an immediate offset of +0xA8 across the binary. The latter is too common to attribute any particular store to this owner object without tracing the base register and caller chain. No +0xA8 store has been attributed to this specific object yet.

The getter result is an object-owned pointer, but its complete type, construction, ownership, lifetime, and valid callback-selector values remain unknown. Do not model it as a raw byte buffer or invent a struct.

## Checklist impact

- Render thread and safe insertion point: still unconfirmed.
- Tessellator/RenderMesh argument contract: additional provenance established, still incomplete.
- `lineThickness`: still unused.
- In-game 1.26.71.1 test: not performed.

No runtime C++ source, hook, function pointer, or compatibility gate was changed.
