# Runtime signature wiring audit — 2026-12-20

## Scope

Static source audit of branch `prototype/player-boxes` after the exact
1.26.71.1 ELF inspection. No runtime hooks or signatures were changed.

## Finding: the 1.26.71.1 profile is not wired into the renderer

`src/mod/GameSignatures.h` defines the namespace
`player_beam::game_signatures`. Its comments explicitly describe its
patterns as Bedrock 1.26.70 candidates copied from BedrockTools.

`src/mod/GameSignatures_1_26_71_1.h` separately defines
`player_beam::game_signatures::bedrock_1_26_71_1` patterns, but
`src/mod/WorldRenderer.cpp` includes only `GameSignatures.h` and builds
its eight-pattern scan list using the unqualified legacy names:

- RenderLevel
- NormalTick
- TessellatorBegin
- TessellatorColor
- TessellatorVertex
- MeshHelpersRenderMeshImmediately2
- ActorIsPlayer
- ActorFetchNearbyActorsSorted

Therefore, the exact-build 1.26.71.1 profile is research-only and is not
currently used by `startWorldRenderer`. The source-level 1.26.70 pattern
set cannot be treated as validated for the supplied 1.26.71.1 binary.
This is a separate blocker from the closed Build ID compatibility gate.

## Finding: lineThickness is configured but not consumed

`ModConfig` defines `lineThickness = 2.5f` and exposes it in the config
schema. In `WorldRenderer.cpp`, box edges are submitted as Tessellator
line primitives, but no code reads `g_config.lineThickness`. The
Tessellator function-pointer declarations and calls also have no verified
width parameter. The setting currently has no visual effect.

A correct implementation likely needs wider line geometry rather than
assuming an undocumented Tessellator width argument. That work must wait
until the camera basis, render pass, depth behavior, and render-thread
contract are established.

## Safety decision

Do not simply switch the scan list to the 1.26.71.1 namespace. Matching
bytes alone do not validate prototypes, object layouts, hook safety, or
thread affinity. Keep the runtime gate closed and do not enable renderer
hooks.

## Checklist impact

- Render thread: not confirmed.
- Safe draw insertion point: not confirmed.
- Tessellator/RenderMesh: reference-source shape only; exact-target runtime
  contract remains unconfirmed, and the current runtime scan still uses
  legacy 1.26.70 candidate patterns.
- lineThickness: config field exists, but implementation is missing.
- In-game test on 1.26.71.1: not performed.

## Next technical step

Audit each 1.26.71.1 pattern against the supplied ELF at its exact match
address, classify whether it is a true function entry, and recover the
argument/register contract before considering any runtime wiring. In
parallel, identify the render dispatch owner and its thread/pass contract.
