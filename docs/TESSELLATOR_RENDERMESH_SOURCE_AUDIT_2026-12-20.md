# Tessellator and RenderMesh source-contract audit — 2026-12-20

## Scope

Compared Player-Beam's native declarations and calls against the public
QYCottage/BedrockTools reference implementation at its current main
revision. This is a source-to-source API comparison, not proof that the
1.26.71.1 target ELF uses unchanged prototypes or that the hook is safe.

Reference files inspected:
- src/modules/visual/hitbox.cpp
- src/core/WorldRenderPass.cpp
- src/core/RenderState.hpp
- src/sdk/memory/Signatures.cpp

## Function argument shapes

The reference hitbox.cpp declares the same function-pointer shapes as
Player-Beam currently uses:

- Tessellator begin:
  void(void* tessellator, void* debugCallback, int primitiveMode, int vertexCount, int noIndices)
- Tessellator color:
  void(void* tessellator, float r, float g, float b, float a)
- Tessellator vertex:
  void(void* tessellator, float x, float y, float z)
- Mesh submit:
  void(void* screenContext, void* tessellator, void* material, char* pad)

The reference calls begin with (tessellator, nullptr, 4, lineCount * 2, 0),
sets normalized RGBA color, emits two XYZ vertices per line, then submits
with (screenContext, tessellator, material, meshData). Player-Beam uses
the same argument order and call pattern.

The reference allocates its mesh-data buffer using
OverlayMesh::RenderMeshDataSize; Player-Beam currently uses a local
0x58-byte buffer. The reference render-state helper validates the
selection-box material's embedded pointer and passes the address of the
material field itself. Player-Beam follows that same address-vs-pointee
convention.

## What this confirms

- [x] Player-Beam's Tessellator and MeshHelpers argument order matches the
  inspected BedrockTools reference source.
- [x] Primitive mode, vertex count convention, RGBA normalization, and
  mesh-submit argument order match that reference.
- [x] The shader-color save/restore approach and selection-box material
  address convention match the reference implementation.

## What this does not confirm

- [ ] That the exact 1.26.71.1 ELF preserves these C++ prototypes.
- [ ] That the current byte patterns resolve to the intended function entry
  points in the 1.26.71.1 binary.
- [ ] That the 0x58 mesh-data size and all render-object offsets are valid
  for this exact build.
- [ ] That calling the functions from Player-Beam's current RenderLevel
  detour is safe on the current render thread and pass.
- [ ] That the tessellator's primitive mode 4 has identical runtime semantics
  in the target build.

## Line thickness

The inspected reference line path emits line primitives and exposes no
verified line-width parameter. Player-Beam's lineThickness config field
therefore remains unused. Do not invent a Tessellator line-width argument.
A future implementation would need to construct actual thick geometry (for
example, camera-facing quads) and first validate camera basis, depth state,
and pass ordering on the exact target.

## Render callback and thread

The reference WorldRenderPass.cpp invokes Before callbacks, calls the
original RenderLevel function, then invokes After callbacks. This confirms
the intended relative ordering of the reference overlay callback, but the
source itself does not establish the Android thread identity or prove that
all target-build RenderLevel callers share the same render thread.

The exact-target caller audit remains the limiting evidence: no verified
indirect dispatch owner, render-thread identity, vtable slot, or dedicated
opaque/translucent pass boundary has been established. Keep the 1.26.71.1
runtime gate closed.

## CI

Workflow #299 succeeded for commit
9deb97575f9a55a6185b646914cd8d18d743f036. Geometry tests, signature
scanner tests, closed-runtime-gate test, Android build, and artifact upload
passed. This is compile/test evidence only; it is not an in-game rendering
test.

## Decision

The source-level Tessellator/RenderMesh calling convention is now checked
against the reference and can be marked as reference-confirmed, but the
user-facing checklist item "validate Tessellator and RenderMesh arguments"
is not fully complete for 1.26.71.1 until the exact target ELF call sites
and runtime behavior are confirmed. Do not open the compatibility gate or
install the prototype based on this source comparison alone.
