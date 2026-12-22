# Tessellator and RenderMesh caller ABI evidence — 2026-12-22

Target ELF:
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Caller-inspection workflow: [run 1](https://github.com/UnsungBaker/Player-Beam/actions/runs/51020344870)
- Artifact: `tessellator-caller-context`, artifact ID `17529164571`
- Workflow source: `.github/workflows/inspect-tessellator-callers.yml`

The workflow downloaded the release ELF and verified both SHA-256 and Build ID before disassembly. Findings below are from direct call-site contexts in that exact binary.

## Tessellator caller corroboration

### Begin/configuration candidate: `0x0a1ed7d0`

A caller at `0x0a0698a0..0x0a0698c8` uses:
- `x0 = x22` (same Tessellator-like object subsequently passed to Color)
- `w2 = 1`
- `w3 = 24`
- `w4 = 0`

It immediately calls Color candidate `0x0a1edd84` with `x0 = x22` and float channels in `s0..s3`. The inspected body stores w2 at object +0x8 and w3 at +0x170. This supports the candidate's x0 object and integer-register argument positions. The exact enum meaning of mode 1 and semantic meaning of w4 are not independently named. **Important source mismatch:** current Player-Beam calls this candidate with mode 4, while this exact-build caller uses 1 for its corresponding begin/configuration sequence. Do not carry the old literal 4 into an exact-build profile; resolve primitive-mode semantics before runtime wiring.

Other callers use the same register positions with varying counts (for example w3=48). x1 is not consumed in the candidate body; callers do not show that it is semantically required.

### Color candidate: `0x0a1edd84`

The same caller sequence passes the same object in x0 and four float values in s0-s3. Other call sites also load four float values before calling the candidate. Combined with the function body scaling/clamping four channels and packing them into a 32-bit color, this corroborates:
`(object, float, float, float, float)`.

### Vertex/buffer candidate: `0x0a1ee020`

At caller `0x0a03105c`, x0 is the object held in x19 and s0-s2 contain three computed coordinates. The caller repeats this pattern for additional vertices. A renderer-related caller at `0x0ad904b0` also loads s0-s2 and calls the candidate. This corroborates:
`(object, float, float, float)`.

The target body is a larger buffer/vertex operation, not a trivial store. The exact semantic method name and all object invariants remain inferred rather than proven from symbols.

## RenderMesh candidate: `0x0ad31764`

### Register layout

The renderer-related caller at `0x0ad904e8..0x0ad904f0` sets:
- x0 = x20 (render-context-like object)
- x1 = x21 (Tessellator-like object)
- x2 = x19 + 0x1090 (material-like object)
- x3 = address of a stack-local temporary

It calls `0x0ad31764` directly. Other callers also pass four pointer-shaped arguments. This corroborates the four-register layout, but does not by itself prove the semantic types of every argument.

### New x3 status-output evidence

The caller contexts show that x3 is not simply an opaque mesh-data pointer:

- At `0x0a08c464..0x0a08c480`, the caller zeroes `[sp + 0x58]`, passes `x3 = sp + 0x40`, calls RenderMesh, then reads `w8 = [sp + 0x58]` and compares it with `-1`.
- At `0x0a097d14..0x0a097d34`, the caller zeroes `[sp + 0x1f0]`, passes `x3 = sp + 0x1d8`, calls RenderMesh, then reads `w8 = [sp + 0x1f0]` and compares it with `-1`.
- At `0x0acfb178..0x0acfb194`, the caller zeroes `[sp + 0x30]`, passes `x3 = sp + 0x18`, calls RenderMesh, then reads `w8 = [sp + 0x30]` and compares it with `-1`.
- At `0x0ad904d8..0x0ad904f8`, the caller zeroes `[x29 - 0x38]`, passes `x3 = x29 - 0x50`, calls RenderMesh, then reads `w8 = [x29 - 0x38]` and compares it with `-1`.
- At `0x0adb5aac..0x0adb5ac8`, the caller repeats the same pattern: zero a stack status slot, pass a nearby stack address in x3, then read and compare the status slot after the call.

In all five examples, the status slot is exactly `0x18` bytes after the pointer passed in x3. The consistent post-call read and `-1` comparison strongly support x3 pointing to an output/result structure with a 32-bit status field at offset `+0x18`. This is stronger than merely identifying x3 as an arbitrary output pointer, but the other fields, full structure size, and ownership are not proven from these call sites alone.

The x2 argument is a pointer to caller-owned object storage at different offsets in different contexts (including +0x168, +0x208, +0x1090, and +0x2f0). In the renderer-related call at `0x0ad904f0`, +0x1090 is consistent with the material-like member used by Player-Beam, but its formal type is still not established.

### Consequence for current Player-Beam source

Current `WorldRenderer.cpp` declares the fourth parameter as `char*` and passes a zeroed, 8-byte-aligned `char meshData[0x58]`. The pointer-sized register ABI is compatible at the machine level, and the allocation is large enough to contain the observed status field at `+0x18`; however, treating it as an ordinary mesh byte buffer is not supported. The exact output structure layout, required size/alignment, and callee write behavior are still unknown. Do not rename it to a guessed structure or wire a new call until those details are established.

## Checklist impact

- Tessellator Begin/Color/Vertex register layout: corroborated from exact-build callers; primitive-mode semantics and object invariants still need confirmation.
- RenderMesh x0-x3 register layout: corroborated; x3 is now strongly indicated to be a status-output pointer/structure, not mesh data. Exact output layout and x2 type remain unresolved.
- Overall Tessellator/RenderMesh argument validation: **not complete**; register positions are known, but key semantic contracts remain unresolved.
- Render thread: not confirmed.
- Safe draw insertion point: not confirmed; the RenderLevel candidate has two call sites in one caller function.
- `lineThickness`: still not consumed by the renderer; no supported width argument has been found. Do not invent one.
- In-game Minecraft 1.26.71.1 test: not performed.

No runtime hooks, function pointers, signature gate, or compatibility gate were changed. Keep the runtime gate closed until render-thread and insertion-point safety, plus the remaining call contracts, are established.
