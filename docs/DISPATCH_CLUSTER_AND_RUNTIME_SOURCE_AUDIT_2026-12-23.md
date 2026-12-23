# Dispatch-cluster and runtime-source audit — 2026-12-23

## Scope

Static follow-up against the supplied Minecraft Bedrock 1.26.71.1 ARM64 ELF
(Build ID `fe42af0577971740c92ff18cd32978ef4287d824`, SHA-256
`7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`).
No game execution or runtime instrumentation was performed.

## Relocation-cluster follow-up

The candidate NormalTick pointer slot is `0x13bc82b8`, targeting
`0x0a4f8d0c`. Its seven adjacent RELATIVE relocations occupy
`0x13bc82a0..0x13bc82d0` and point to:

- `0x0a4fb77c`
- `0x0f59ddf0`
- `0x0fc3d694`
- `0x0a4f8d0c`
- `0x0f2d0884`
- `0x0fc3b20c`
- `0x0a501578`

The same slot lies at offset `0xc8` (entry 25) inside a much larger
247-entry contiguous relocation cluster beginning at `0x13bc81f0`
in `.data.rel.ro`. The cluster generator explicitly classifies these
only as possible vtables, callback arrays, jump tables, or other dispatch
data; it does not infer a class or table identity.

A conservative code-reference pass did not resolve an exact load from
`0x13bc82b8` followed by an indirect call. Page-level ADRP references are
not enough to establish that relationship. The candidate function has an
FDE range `0x0a4f8d0c..0x0a4f9e44`, but an FDE proves only a code boundary.
Its large-object field accesses and indirect calls do not independently
identify the owner class or prove that it is a NormalTick callback.

**Conclusion:** this is a stronger structural dispatch-table lead, not a
confirmed vtable, owner class, NormalTick callback, or thread entry.

## Current runtime-source audit

The current `src/mod/WorldRenderer.cpp` still includes
`mod/GameSignatures.h` and resolves the legacy `game_signatures::...`
patterns. The exact-build header
`GameSignatures_1_26_71_1.h` exists but is not included or selected by
`startWorldRenderer`. Thus the exact-build profile remains research-only
and is not wired into runtime.

The source also still:
- uses the unvalidated `ActorIsPlayer` candidate to capture the local
  actor in `tickDetour` and filter nearby actors;
- draws after the original `RenderLevel` on every observed invocation,
  despite two calls being present in one caller chain;
- allocates zero-initialized raw `meshData[0x58]` without a proven full
  RenderMesh data-structure contract;
- declares `lineThickness` in configuration but does not consume it in
  the renderer.

These are source-level blockers in addition to the missing render-thread,
safe-pass, and complete RenderMesh ABI evidence.

## Checklist impact

- Render thread: **not confirmed**.
- Safe box-draw insertion point: **not confirmed**.
- Tessellator/RenderMesh arguments: Tessellator register positions remain
  strongly corroborated, but object/state prerequisites and the complete
  RenderMesh ABI are not validated.
- `lineThickness`: **not implemented**.
- In-game test on 1.26.71.1: **not performed**.

No checklist item is complete. No runtime code, hook, signature selection,
or compatibility gate was changed. Keep the 1.26.71.1 gate closed and do
not install an unvalidated build.

## Next useful investigation

Identify the owner of the 247-entry relocation run by correlating its
constructor-time vptr stores and exact slot loads with independently
recognized methods. In parallel, trace the RenderLevel caller's owner
object and dispatch path to an authoritative render-thread/pass contract.
The current static report does not yet contain the exact slot access needed
to complete either chain.
