# RenderMesh x2/x3 Follow-up — Exact Build (2026-12-25)

Target binary verification: the audit workflow verified the supplied 1.26.71.1 ELF SHA-256 and Build ID before disassembly.

## New evidence

### RenderMesh call and forwarding

At candidate entry `0x0ad31764`:
- incoming `x2` is saved in `x21`;
- incoming `x3` is saved in `x20`;
- at `0x0ad317d0`, saved `x2` is restored to argument `x2`;
- at `0x0ad317dc`, saved `x3` is forwarded as argument `x5` to `0x11747590`.

This confirms the argument forwarding at this callsite, not the C++ type names or ownership contracts.

### x2 nested-object path

In `0x11747700`, the saved x2 value is checked through:
- load pointer from `[x2]`;
- if non-null, load another pointer from `[loaded_pointer + 0x40]`;
- if that is non-null, call `0x1174427c`.

This establishes that x2 is used as a pointer to a pointer-bearing object/reference with a nested pointer at offset `+0x40`. The concrete type, lifetime, ownership, and material semantics are not established.

### x3 source and callback selector

At caller `0x0a09e004`:
- `0x0a29ecf4` is called with an object pointer in x0;
- `0x0a29ecf4` consists of `ldr x0, [x0, #0xa8]` followed by `ret`;
- the returned pointer is passed as RenderMesh x3.

In the forwarding path:
- RenderMesh forwards that x3 pointer through x5 to `0x11747590`;
- `0x11747590` moves x5 into x6 before calling `0x11747700`;
- `0x11747700` saves x6 and reads a 32-bit value at `[x3 + 0x18]`;
- that value is used as an index into the callback table at `0x13f9edc0`, with `-1` treated as a sentinel.

The caller at `0x0a09e004` obtains x3 from an object field at `+0xa8`; this is stronger provenance than the earlier stack-buffer-only examples. It still does not reveal the complete pointed-to structure, its constructor/invariants, ownership, lifetime, or the writer/mutator of the selector field.

### Callback table

The exact-build table audit found 52 relocation entries in the 64-slot window. Slot 0 resolves to `0x09f159e4`, a `ret` stub. For the observed caller `0x0ad904f0`, the selector is initialized to zero before the call and read after return. This does not prove that every caller uses selector zero or that all callback slots have the same semantics.

## What this does not prove

- It does not establish the complete ABI or semantic C++ types for x2 or x3.
- It does not validate a guessed `char[0x58]` buffer as a substitute for x3.
- It does not establish x3 ownership/lifetime or prove who writes its `+0x18` field.
- It does not prove the RenderMesh candidate is safe to call from Player-Beam's proposed render hook.
- It does not validate the render thread or insertion point.

## Project decision

Do not change the runtime RenderMesh call, guessed x3 storage, hook, or compatibility gate based on this evidence alone. Keep the 1.26.71.1 runtime gate closed. Continue static analysis of x2/x3 provenance and the render-thread/pass before any in-game test.
