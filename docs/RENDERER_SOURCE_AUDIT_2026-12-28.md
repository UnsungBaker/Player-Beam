# Player Beam renderer source audit — 2026-12-28

## Scope

This is a source-level compatibility audit of `prototype/player-boxes` against the supplied Minecraft 1.26.71.1 profile. It is not a runtime test and does not authorize enabling hooks.

## Findings in Player Beam

### Runtime profile is not wired into the renderer

`src/mod/WorldRenderer.cpp` resolves the eight patterns from the legacy `GameSignatures.h`. `src/mod/GameSignatureScanner.h` still requires Build ID `c49cfa3e05869104c8915406b8865945b9d9c8a7`, while the supplied 1.26.71.1 ELF is `fe42af0577971740c92ff18cd32978ef4287d824`.

The 1.26.71.1 fingerprints in `GameSignatures_1_26_71_1.h` remain research-only. Replacing the Build ID or swapping in those byte patterns would not validate the callback ABI, object layouts, or actor enumeration.

### Tessellator calls remain assumptions

The current source declares:

- `TessellatorBeginFn = void (*)(void*, void*, int, int, int)`
- `TessellatorColorFn = void (*)(void*, float, float, float, float)`
- `TessellatorVertexFn = void (*)(void*, float, float, float)`

It invokes Begin with `(tessellator, nullptr, 4, 24, 0)` for each box, then submits 24 vertices. The exact-build fingerprints identify candidate function byte sequences, but do not by themselves prove these prototypes, the meaning of the mode/count parameters, or the validity of the tessellator object obtained from the screen context. No caller-based ABI proof was found in this pass.

### RenderMesh material argument is a high-priority discrepancy

Player Beam computes `materialAddress = rendererPlayer + 0x1090`, checks the pointer stored there with `readPointer(materialAddress, materialValue)`, but then passes `materialAddress` to RenderMesh. The loaded `materialValue` is not used.

A separate public 1.26.71.1 native-renderer implementation uses the same four-argument RenderMesh function-pointer shape and a 0x58-byte temporary mesh buffer, but its material value is a `std::shared_ptr<void>` (16 bytes) and it passes the address of that shared_ptr object to RenderMesh. Its 1.26.71.1 path also checks additional material lookup, key construction, map, use, deletion, and render-context fingerprints before accepting the profile.

This is useful comparative evidence, not proof that Player Beam must use the same material object. It does show that Player Beam's current eight-byte slot address cannot be assumed equivalent to a validated material smart-pointer object. Do not change the argument until the exact target RenderMesh callee and a matching caller establish the expected third-argument representation.

Reference profile:
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/NativeCandidate26711.hpp`
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/WorldLyrics3D.hpp`

### lineThickness is not implemented

The config value is loaded but not used by the box geometry or Tessellator calls. The current geometry emits line segments; a width parameter cannot be considered applied merely because it exists in config. The correct implementation depends on the verified primitive/material path and how the target renderer represents line width.

## Checklist status

- Render thread: **unconfirmed**. Static EGL callsites do not establish the world surface or thread identity.
- Safe drawing point: **unconfirmed**. A candidate RenderLevel entry is not enough without callback ABI, thread, state, and lifetime checks.
- Tessellator / RenderMesh arguments: **unconfirmed**. The material argument has a high-priority mismatch to investigate.
- `lineThickness`: **not implemented**.
- Minecraft 1.26.71.1 runtime test: **not performed**. Keep the runtime gate closed.

## Next evidence required

1. Disassemble exact-target callers of TessellatorBegin, Color, Vertex, and RenderMesh, tracking argument registers and object addresses into each call.
2. Disassemble the complete RenderMesh callee and validate the third-argument material representation and fourth-argument mesh-data layout.
3. Trace the selected render callback to the actual world-render surface/thread and verify safe hook entry/exit and cleanup.
4. Only after those contracts are proven, implement width using a supported geometry/material path and add tests.
