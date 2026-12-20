# Current implementation audit — 2026-12-20

## Scope

This audit checks the current `prototype/player-boxes` source against the
supplied Minecraft 1.26.71.1 binary and the Better Clouds rendering reference.
It is source/static analysis only; no in-game runtime test was performed.

## Current code behavior

- `WorldRenderer.cpp` captures a local-player pointer from the tick hook.
- The render detour calls the original RenderLevel candidate and then attempts
  to draw markers.
- The marker geometry is a four-edge diamond plus a vertical stem, with fixed
  dimensions (radius 0.18 blocks, stem 0.36 blocks).
- The draw loop calls the nearby-actor query with a 30-block extent and
  maximum count 319, skips the captured local actor, reads each returned
  actor's AABB, and draws camera-relative tessellator lines.
- The current draw loop does not filter to players. It attempts to mark every
  actor returned by the query, subject to successful AABB reads.
- The original 12-edge player-box geometry remains in the geometry header,
  but the current render loop uses the 5-segment waypoint marker instead.

## Compatibility gate and signature profile

The source confirms that the runtime gate is intentionally closed for the
provided 1.26.71.1 binary:

- `GameSignatureScanner.h` still expects Build ID
  `c49cfa3e05869104c8915406b8865945b9d9c8a7`.
- The supplied `binary-test3` asset has Build ID
  `fe42af0577971740c92ff18cd32978ef4287d824`.
- `MyMod.cpp` rejects a different Build ID before starting signature scans
  or installing hooks.
- `WorldRenderer.cpp` currently includes `GameSignatures.h`; that header
  labels its patterns as candidates copied from BedrockTools for 1.26.70.
- A separate `GameSignatures_1_26_71_1.h` contains exact-target byte patterns,
  but the runtime renderer does not include or use that header. Its tests
  explicitly keep the 1.26.71.1 profile research-only.

This separation is deliberate. Do not change the expected Build ID or switch
the renderer to the 1.26.71.1 patterns until the target ABI and hook sites are
proven. A byte pattern match is not a function-prototype or thread-safety
proof.

## Configuration versus current prototype

The config model still exposes `boxWidth`, `boxColor`, and
`lineThickness`. The current waypoint renderer uses `boxColor`, but its
marker geometry is fixed-size and does not use `boxWidth` or
`lineThickness`. The README also confirms that a dedicated in-game settings
screen has not been implemented. These are unfinished UI/configuration
details, not runtime blockers to solve before the ABI audit.

## Better Clouds comparison

The inspected Better Clouds source schedules its draw callback with a
`RenderPass` supplied later by the level renderer. In its classic
transparency path it renders after opaque geometry and before transparency;
it also has fallback calls after transparency/outline for other cases.
It captures camera/frustum state before preparing the replacement render.

This is a useful architectural reference for pass-aware scheduling. Its Java
mixins and renderer API are not directly portable to native Bedrock. The
Player-Beam audit still has not identified an equivalent exact-target Bedrock
pass callback or proven the render thread.

## Current blockers

1. The 1.26.71.1 runtime gate remains closed.
2. The exact RenderLevel caller/dispatch owner and render thread are not
   established.
3. A safe world-pass insertion point has not been identified.
4. The nearby-actor query's use from the selected render callback is not
   validated; its actor pointer lifetimes and query inclusion rules remain
   incomplete.
5. The local-player snapshot's lifetime/thread contract is not proven.
6. AABB reads, tessellator/material contracts, and render-state restoration
   still need exact-build runtime validation.

## CI result

Workflow #292 completed successfully: geometry tests, signature scanner tests,
the closed-gate test, and Android package build all passed. This verifies the
automated build/test pipeline only; it does not validate the mod in-game.

## Decision

Keep the compatibility gate closed and do not produce an installable
1.26.71.1 test build yet. Continue by tracing the RenderLevel containing
function's incoming indirect dispatch and identifying a native Bedrock
render-pass boundary before changing hook behavior.
