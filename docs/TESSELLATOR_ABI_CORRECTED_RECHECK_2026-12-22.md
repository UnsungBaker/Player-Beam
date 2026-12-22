# Tessellator ABI corrected recheck — 2026-12-22

Target ELF:
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Workflow: [Inspect Tessellator ABI run 1](https://github.com/UnsungBaker/Player-Beam/actions/runs/50950260210)
- Artifact: `tessellator-abi-recheck`, artifact ID `17502795802`
- Workflow commit: `2f8d2cb7e9566dd555a6fac4374edab315ac4efa`

## Correction to the previous report

The earlier `tessellator-candidate-recheck.txt` from run `50947670346` used double-escaped regex expressions. Its FDE splitting and direct-reference count were invalid. The separate corrected workflow now uses actual whitespace/hex patterns, completed successfully, and verified the exact target ELF identity before scanning. The results below come from that corrected artifact.

## Candidate findings

### `0x0a1ed7d0` — Tessellator begin/configuration candidate (stronger, still not final)

FDE: `0x0a1ed7d0..0x0a1ed9d0`.

The function:
- Receives an object in x0.
- Stores w2 into the byte at object offset `+0x8`, consistent with a primitive/mode selector.
- Stores w3 as the active count at object offset `+0x170`.
- Uses w4 as a flag (saved in w22 and tested later).
- Resets multiple state flags/counters and prepares/grows the object's vertex storage.
- Does not appear to consume x1 in the inspected body.
- Has 62 direct BL/B references in the corrected scan, including calls from several rendering-related code regions.

This behavior is substantially more consistent with a Tessellator begin/configuration method than the prior interpretation suggested. The likely source-level argument shape is compatible with `(tessellator, optional/debug pointer, mode, vertexCount, flag)`, but the semantic name and exact meaning of each integer still require call-site corroboration. Do not wire it into runtime yet.

### `0x0a1edd84` — color setter candidate (strong)

FDE: `0x0a1edd84..0x0a1ede30`.

The function consumes s0-s3, scales them by 255, converts/clamps channel values, packs the channels into a 32-bit value, and stores that value at object offset `+0x1b0`. It also updates state flags and may call a helper. This is strongly consistent with an RGBA color setter with a this pointer in x0. The exact object layout and call-site identity still need corroboration before runtime use.

### `0x0a1ee020` — vertex/buffer operation candidate (unresolved)

FDE: `0x0a1ee020..0x0a1ef114`.

The function consumes s0-s2 and an object in x0, updates object counters, reads transform-like float fields, and performs dynamic vertex-buffer capacity/allocation/copy operations. Its 162 direct BL/B references include multiple renderer-related regions. The function is large and appears to do more than a minimal three-float store, so the exact TessellatorVertex identity and ABI remain unconfirmed.

### `0x0ad31764` — RenderMesh candidate (unresolved)

FDE: `0x0ad31764..0x0ad31848`.

The function preserves x0-x3, performs helper calls, passes its original x1 object into `0x0a1efd2c` with additional arguments, constructs a local object, and calls further helpers. The four-register entry shape is compatible with the source-level RenderMesh prototype, but the body/call graph has not established that semantic identity or the exact four-argument ABI. Do not wire it into runtime.

### `0x0a1efd2c` — helper called by RenderMesh candidate (unresolved)

FDE: `0x0a1efd2c..0x0a1f00ac`. It accesses numerous state fields and internal storage on x0, and is called from the RenderMesh candidate with x0 equal to the original x1. Its role is not established; do not treat it as a confirmed Begin method.

## Checklist impact

- Render thread: still unconfirmed.
- Safe draw insertion point: still unconfirmed.
- Tessellator/RenderMesh arguments: improved evidence for Begin/configuration and Color; Vertex and RenderMesh remain unresolved. Overall item is not complete.
- `lineThickness`: still not implemented/consumed by the renderer.
- In-game 1.26.71.1 test: not performed.

No runtime source, hook, signature gate, or compatibility gate was changed. Keep the runtime gate closed.
