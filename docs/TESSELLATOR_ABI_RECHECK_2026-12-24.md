# Exact-build Tessellator ABI recheck — 2026-12-24

Target binary:
- Release: `binary-test3`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

The two GitHub Actions inspections completed successfully against the exact target ELF:
- ABI scan run: https://github.com/UnsungBaker/Player-Beam/actions/runs/51581760521
- Caller scan run: https://github.com/UnsungBaker/Player-Beam/actions/runs/51581764360
- The associated build runs also completed successfully: 348 and 349.

## Tessellator candidates

### Begin — RVA 0x0a1ed7d0
- Has a containing FDE beginning exactly at the candidate address.
- The body reads and writes fields through x0, consistent with an object pointer.
- It consumes x2, x3, and x4 as integer arguments (saved into callee-saved registers and used in byte/word fields and count/capacity logic).
- Representative call sites pass x0 as an object, x2 values such as 1 or 2, x3 values such as 24 or 48, and x4 = 0.
- This corroborates the broad ABI shape `(object, x1, int, int, int)`, but does not establish the semantic type of x1 or the meaning/validity of every mode value.
- In particular, the project's use of mode 4 is NOT validated by these observations.

### Color — RVA 0x0a1edd84
- Has a containing FDE beginning exactly at the candidate address.
- Reads x0 as an object and consumes s0-s3 as four floating-point values.
- This strongly corroborates `(object, float, float, float, float)`.

### Vertex — RVA 0x0a1ee020
- Has a containing FDE beginning exactly at the candidate address.
- Reads/writes the object through x0 and consumes s0-s2 as floating-point coordinates.
- The body updates internal count/state and appends coordinate data; this strongly corroborates `(object, float, float, float)`.

These observations improve confidence in the argument-register layouts, but do not prove the correct render pass, thread, object lifetime, state prerequisites, or mode semantics.

## RenderMesh candidate — RVA 0x0ad31764

A strong matching caller was found at RVA 0x0ad904f0:
- Immediately beforehand, RVA 0x0ad904b4 calls the Vertex candidate with x0 = x21 and s0-s2 loaded from the caller's stack.
- The next call sets x0 = x20 and x1 = x21, preserving the context/Tessellator pairing.
- It sets x2 = x19 + 0x1090 (the address of a material-like field inside the object, not a value loaded from that field).
- It sets x3 = sp - 0x50 (a stack-backed temporary structure/buffer).
- It then calls 0x0ad31764.
- This strongly supports the candidate's identity as the render-mesh helper and the argument ordering `(context, tessellator, address-of-material-field, temporary-data)`.
- It also supports the project's practice of passing the material field address. The existing non-null check of the field contents is a separate guard; it does not change what is passed.

Remaining unknowns:
- Exact C++ type and ownership contract of x2.
- Exact layout, required initialization, size, and lifetime of x3. The caller's stack local does not by itself prove the project's 0x58-byte zero-initialized buffer is correct.
- Full helper/state prerequisites and whether this caller is in the world-render pass relevant to Player-Beam.
- The broad disassembly symbol annotation is not trustworthy for semantic naming in this stripped ELF; identify the candidate from behavior and callers, not that label.

## Consequences for Player-Beam

- Tessellator argument register layouts are strongly corroborated; do not yet mark the combined Tessellator/RenderMesh checklist item complete.
- RenderMesh argument order is now strongly supported, but the scratch-data contract remains open.
- Do not change hooks or open the compatibility gate based on this report.
- Do not apply `lineThickness` by guessing a width parameter.
- Render thread and safe insertion point remain unconfirmed.
- In-game testing on Minecraft 1.26.71.1 remains outstanding.

## Next investigation
Follow the helper calls inside 0x0ad31764 and inspect additional callers to identify the exact x3 data structure and its initialization contract. Then trace the world-rendering dispatch owner/thread and distinguish the two RenderLevel invocations before considering any drawing hook.
