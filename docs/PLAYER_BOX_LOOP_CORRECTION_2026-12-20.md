# Player-only box loop correction — 2026-12-20

## Change made

Updated `src/mod/WorldRenderer.cpp` on `prototype/player-boxes`:

- The actor loop now calls the already-resolved `g_actorIsPlayer` predicate and skips non-player actors, as well as the local player.
- Replaced the temporary five-segment waypoint marker with the existing 12-edge box geometry.
- The box width now uses `g_config.boxWidth`; color continues to use `g_config.boxColor`.

Commit: `9deb97575f9a55a6185b646914cd8d18d743f036`.

## Why this correction was needed

The previous render loop queried nearby actors and skipped only the local actor. It did not call the player predicate, so it could attempt to draw markers around non-player entities. It also used the temporary diamond-and-stem marker even though the project goal is a box around other player models.

## Explicitly not changed

- No hook target, function prototype, offset, Build ID, or signature profile was changed.
- The 1.26.71.1 runtime gate remains closed.
- No installable `.levipack` was generated.

## Remaining blockers

1. The renderer still references the historical BedrockTools signature profile, while the exact 1.26.71.1 profile remains research-only.
2. The exact RenderLevel callback contract, caller dispatch owner, render thread, and safe render-pass insertion point are unproven.
3. Tessellator begin/color/vertex and RenderMeshImmediately argument contracts still need exact-build validation.
4. Actor enumeration pointer lifetime, query thread affinity, and local-player snapshot lifetime remain unproven.
5. `lineThickness` is still not applied; the available source does not yet establish a safe native line-width control.
6. The changed source has not yet been validated by a fresh Android build or an in-game test.

## Decision

This is a source-level correction to make the prototype loop match its intended target (other players only, box geometry). It is not evidence that rendering works. Keep the compatibility gate closed and do not install/test this build in-game until the exact-build ABI and render-pass work is complete.
