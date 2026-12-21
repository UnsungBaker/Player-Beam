# Exact-build profile completeness audit — 2026-12-20

## Scope

Compared `src/mod/GameSignatures_1_26_71_1.h` with every signature
consumed by `startWorldRenderer()` in `src/mod/WorldRenderer.cpp`
on branch `prototype/player-boxes`.

## Finding: the 1.26.71.1 profile is incomplete for the renderer

The runtime renderer resolves eight functions:

1. `RenderLevel`
2. `NormalTick`
3. `TessellatorBegin`
4. `TessellatorColor`
5. `TessellatorVertex`
6. `MeshHelpersRenderMeshImmediately2`
7. `ActorIsPlayer`
8. `ActorFetchNearbyActorsSorted`

The exact-build header currently defines only the first six. It has no
1.26.71.1 entries for `ActorIsPlayer` or
`ActorFetchNearbyActorsSorted`.

The renderer currently includes only `GameSignatures.h` and resolves all
eight names from the legacy `game_signatures` namespace. Those legacy
patterns are explicitly documented as 1.26.70 candidates. Therefore, simply
changing the six rendering signatures to the 1.26.71.1 profile would still
leave actor classification and nearby-actor enumeration dependent on
unvalidated 1.26.70 patterns.

This is a separate blocker from the Build ID gate and from the render-thread
question.

## Safety decision

Do not wire the exact-build profile into runtime yet. First identify and
validate exact 1.26.71.1 function entries and prototypes for both actor
helpers, including the hidden structure-return ABI and returned-buffer
ownership for nearby-actor enumeration. A unique byte-pattern match alone
is not sufficient evidence.

## Checklist impact

- Render thread: not confirmed.
- Safe draw insertion point: not confirmed.
- Tessellator/RenderMesh: source-level argument order matches the reference,
  but exact-target ABI/runtime contract is not confirmed.
- `lineThickness`: not consumed by the renderer.
- In-game test: not performed.

No runtime source was changed by this audit. Keep the compatibility gate
closed and do not install the compile-only artifact as a working build.
