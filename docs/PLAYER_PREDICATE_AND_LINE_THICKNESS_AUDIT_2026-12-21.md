# Player predicate and line-thickness source audit — 2026-12-21

## Scope

Static review of `src/mod/WorldRenderer.cpp`, `src/mod/Config.h`,
`src/mod/GameSignatures.h`, and the exact-build research notes for
Minecraft Bedrock 1.26.71.1 (Build ID
`fe42af0577971740c92ff18cd32978ef4287d824`). No runtime code was changed.

## Player predicate has two critical call sites

The current renderer binds the legacy `game_signatures::ActorIsPlayer`
candidate to `g_actorIsPlayer`. The pointer is called in two places:

1. `tickDetour` rejects the tick actor unless
   `g_actorIsPlayer(actor)` returns true. This is how the local-player
   snapshot is populated.
2. `drawPlayerBoxes` uses the same function to decide which nearby actors
   receive boxes.

The exact-build semantic audit for candidate RVA `0x0f5909e0` found
handle/runtime-ID validation behavior, not a verified actor-type/player
predicate. Therefore this is not merely a cosmetic filtering risk: the
local-player snapshot path is also dependent on an unverified semantic
assumption. Depending on the helper's actual input contract, the snapshot
may be rejected or may be updated from an unintended actor.

Do not use this candidate in either call site. A replacement must be
identified and semantically validated against known player and non-player
actors before runtime wiring.

## lineThickness status

`ModConfig` exposes `lineThickness = 2.5f` and describes it as visual
line thickness. However, the current `WorldRenderer.cpp` drawing path
only calls Tessellator begin/color/vertex and RenderMesh; it never reads
`g_config.lineThickness`.

The BedrockTools source audit found a line primitive path but did not
establish a width parameter for Tessellator or RenderMesh. Do not append
an assumed width argument to either function. A valid implementation
requires an exact-build-supported method (for example, a documented
material/shader state or a geometry expansion strategy) and visual
validation. Until then, the config field is present but has no rendering
effect.

## Checklist impact

- Render thread: still not confirmed.
- Safe draw insertion point: still not confirmed.
- Tessellator/RenderMesh: source-level argument shapes only; exact-build
  runtime ABI and state contract still not confirmed.
- lineThickness: **not implemented**; config field is currently unused.
- In-game test on 1.26.71.1: not performed.

## Decision

Keep the runtime compatibility gate closed. Do not wire the research-only
1.26.71.1 signatures or the unverified player predicate into runtime.
No hook, ABI, object-layout, or drawing behavior was changed by this audit.
