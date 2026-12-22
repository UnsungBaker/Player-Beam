# Tessellator and RenderMesh caller ABI evidence — 2026-12-22

Target ELF:
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Caller-inspection workflow: [run 1](https://github.com/UnsungBaker/Player-Beam/actions/runs/51020344870)
- Artifact: `tessellator-caller-context`, artifact ID `17529164571`
- Workflow source: `.github/workflows/inspect-tessellator-callers.yml`

The workflow downloaded the release ELF and verified both SHA-256 and Build ID before disassembly. The findings below are from direct call-site contexts in that exact binary.

## Caller corroboration

### Begin/configuration candidate: `0x0a1ed7d0`

A caller at `0x0a0698a0..0x0a0698c8` uses:
- `x0 = x22` (same Tessellator-like object subsequently passed to the color candidate)
- `w2 = 1`
- `w3 = 24`
- `w4 = 0`

It immediately calls the color candidate `0x0a1edd84` with `x0 = x22` and float channels in `s0..s3`. This supports the candidate's x0 object and integer-register argument positions. The inspected body stores w2 at object +0x8 and w3 at +0x170. The exact enum meaning of mode 1 and the semantic meaning of w4 are not independently named, but the call ABI shape is corroborated. **Important source mismatch:** the current Player-Beam renderer calls this candidate with mode value 4, while this exact-build caller uses 1 for its corresponding begin/configuration sequence. Do not carry the old literal 4 into an exact-build profile; resolve the primitive-mode mapping before any runtime wiring.

Other call sites use the same register positions with varying counts (for example w3=48). x1 is not consumed in the candidate body; callers do not provide evidence that it is semantically required.

### Color candidate: `0x0a1edd84`

The same caller sequence passes the same object in x0 and four float values in s0-s3. Other call sites also load four float constants/values into s0-s3 before calling the candidate. Combined with the function body scaling/clamping four channels and packing them into a 32-bit color, this confirms the practical ABI shape:
`(object, float, float, float, float)`.

### Vertex/buffer candidate: `0x0a1ee020`

At caller `0x0a03105c`, the sequence sets:
- x0 to the same object held in x19;
- s0, s1, s2 to three computed coordinates;
- then calls `0x0a1ee020`.

The caller repeats this pattern for additional vertices. A renderer-related caller at `0x0ad904b0` also loads s0-s2 and calls the candidate. This corroborates the three-float argument shape:
`(object, float, float, float)`.

The target body is still a large buffer/vertex operation, not a trivial store. The exact semantic method name and all object invariants remain inferred rather than proven from symbols.

### RenderMesh candidate: `0x0ad31764`

The renderer-related caller at `0x0ad904e8..0x0ad904f0` sets:
- x0 = x20 (render-context-like object);
- x1 = x21 (Tessellator-like object);
- x2 = x19 + 0x1090 (material-like object);
- x3 = address of a stack-local temporary/result area.

It calls `0x0ad31764` directly. The same caller had just emitted a three-float vertex through `0x0a1ee020`. Other callers also pass four pointer-shaped arguments, including a material-like pointer and stack-local output storage. This corroborates the four-register argument layout and supports the source-level order:
`(screenContext, tessellator, material, meshData/output)`.

The candidate's full semantic identity, exact ownership/lifetime of x3, and render-state requirements are not fully proven. Do not treat this as authorization to hook or call it from an unverified point.

## Checklist impact

- Tessellator/RenderMesh argument register layout: **validated from direct call sites** for Begin/configuration, Color, Vertex, and RenderMesh candidates. This completes the argument-layout research item, but does not prove hook safety or all object-layout invariants.
- Render thread: not confirmed.
- Safe draw insertion point: not confirmed.
- `lineThickness`: still not consumed by the renderer; no supported width argument has been found. Do not invent one.
- In-game Minecraft 1.26.71.1 test: not performed.

No runtime hooks, function pointers, signature gate, or compatibility gate were changed. Keep the runtime gate closed until render-thread and insertion-point safety are established.
