# Tessellator primitive-mode audit — 2026-12-22

Target
- Minecraft Bedrock 1.26.71.1 ARM64
- Build ID: fe42af0577971740c92ff18cd32978ef4287d824
- ELF SHA-256: 7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329
- Evidence artifact from Actions run 51077200522: `tessellator-candidate-recheck.txt` and `focused-function-followup.txt`.

## Primitive mode evidence

Candidate function at RVA 0x0a1ed7d0:
- Receives object in x0, mode in w2, vertex count in w3, and an additional integer in w4.
- Saves mode from w2 and count from w3.
- Stores mode as a byte at object+0x8.
- Dispatches on mode:
  - mode 1: divides vertex count by 4.
  - mode 4: divides vertex count by 2.
  - mode 2: divides vertex count by 3.
- The resulting primitive count is used to size/maintain the vertex storage.

This is strong internal evidence that mode 1 is a four-vertex primitive, mode 2 is a three-vertex primitive, and mode 4 is a two-vertex primitive. For the Player-Beam edge list, where each edge contributes two vertices, mode 4 is consistent with line primitives. The source's current Begin argument of 4 therefore appears consistent with this exact-build Tessellator implementation; the unrelated caller using mode 1 is using a four-vertex primitive and does not establish that Player-Beam should use mode 1.

## Remaining limits

- This establishes the primitive grouping behavior, not the full C++ API name or every semantic detail of the enum.
- It does not validate the debug callback argument, fourth integer argument, color/vertex calls, mesh submission contract, render thread, or safe draw insertion point.
- It does not establish a line-width parameter. No runtime code was changed.
