# Tessellator exact-build argument audit — 2026-12-22

Target: Minecraft Bedrock 1.26.71.1 ARM64
Build ID: fe42af0577971740c92ff18cd32978ef4287d824
ELF SHA-256: 7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329
Evidence: Actions run 51077200522, artifact 17554464062.

## Begin candidate — RVA 0x0a1ed7d0

Observed behavior:
- x0 is the Tessellator-like object; fields are read/written relative to it.
- w2 is stored as the primitive mode at object+0x8.
- w3 is stored/used as the vertex count.
- w4 is saved and used as a flag controlling whether the storage path is active.
- w1 is not used in this body.
- Primitive mode grouping: 1 -> groups of 4 vertices, 2 -> groups of 3, 4 -> groups of 2.

For the current Player-Beam edge list, mode 4 is consistent with two vertices per line. The current source literal 4 should not be changed to 1.

## Color candidate — RVA 0x0a1edd84

Observed behavior:
- x0 is the Tessellator-like object.
- s0-s3 are converted to 8-bit channels and combined into a packed color value.
- The packed value is written at object+0x1b0; related dirty/state bytes at +0x1b4 are read or updated.
This supports the four-float RGBA argument shape at this candidate.

## Vertex candidate — RVA 0x0a1ee020

Observed behavior:
- x0 is the Tessellator-like object.
- s0-s2 are consumed as floating-point inputs.
- The body checks current vertex count/capacity at object+0x290/+0x294 and increments the count at +0x290.
- The coordinates are transformed/processed and written into the Tessellator's vertex storage.
This supports three float coordinate arguments at this candidate, but the long transform path and all state prerequisites have not been fully audited.

## Limits and status

The three candidate bodies strongly corroborate the source-level Begin/Color/Vertex shapes:
- Begin: object, callback-like x1 (unused in this body), mode, vertex count, flag.
- Color: object, four float channels.
- Vertex: object, three float coordinates.

This does not validate RenderMesh's complete x2/x3 contracts, material ownership, the callback/flag semantics, render-thread affinity, or the safe insertion point. It also does not establish a line-width control. No runtime code or compatibility gate was changed.

Overall checklist item "Validar os argumentos do Tessellator e do RenderMesh" remains PARTIAL because RenderMesh is unresolved, even though the Tessellator portion is now strongly corroborated.
