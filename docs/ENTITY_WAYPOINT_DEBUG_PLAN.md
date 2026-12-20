# Entity waypoint debug overlay — design

## Goal

Add a temporary world-space marker that follows each nearby actor every frame.
This is a diagnostic overlay for validating actor enumeration and world
coordinates; it is not a persistent saved-waypoint system.

## Visual behavior

- Draw a small pin/diamond marker at each actor's feet position, derived from
  the actor's validated AABB.
- Keep the marker attached to the actor by refreshing its position during the
  world-render pass.
- Include every actor returned by the nearby-actor query for the current
  dimension/range; do not apply the player-only filter.
- Keep the local player optional and exclude it by default to reduce clutter.
- Use ordinary world depth testing; do not draw through walls.
- Bound the number of markers and reject non-finite or implausible AABBs.

## BedrockTools reference

The BedrockTools Hitbox module demonstrates the relevant high-level path:
NearbyActors query -> actor AABB -> camera-relative tessellator lines ->
world-render callback. Its current Hitbox module also distinguishes players
from entities and uses category filtering. The marker overlay can reuse this
approach conceptually, but its offsets and signatures must be validated
against the exact Player-Beam target binary.

## Current target evidence and blockers

Target: Minecraft Bedrock 1.26.71.1 ARM64, supplied Build ID
fe42af0577971740c92ff18cd32978ef4287d824.

The Player-Beam ELF audit found a candidate nearby-actor routine at RVA
0x0f5b5c50. One caller iterates returned records in 16-byte increments and
reads a pointer from the first field. This is consistent with an actor pointer
in each record, but it does not prove the complete ABI or allocation contract.

The observed cleanup path calls an internal routine at RVA 0x0d9d4294.
That does not validate freeing the returned buffer with the global
_ZdlPv symbol currently assumed by the prototype. The allocator,
ownership, and empty-result behavior must be verified before runtime use.

The current Player-Beam README deliberately keeps the 1.26.71.1 runtime gate
closed. A successful compile or unique signature match is not sufficient
evidence to enable hooks.

## Implementation sequence

1. Verify the nearby-actor return ABI, record layout, ownership, and matching
   cleanup function on the exact target binary.
2. Confirm the query's actor-type argument and range semantics, then determine
   which actor categories it actually returns.
3. Add a pure geometry helper for the pin/diamond marker and unit tests.
4. Add a bounded per-frame marker loop using validated AABBs and camera-relative
   coordinates.
5. Keep the runtime gate closed until the render callback, function signatures,
   object layouts, and deallocation contract are all verified.
6. Only then package an experimental build for in-game testing.

## Expected test result

In a local world, markers should remain attached to nearby mobs and players as
they move. If an entity disappears, its marker should disappear on the next
render update. The first diagnostic build should avoid persistent waypoint
storage, names, network actions, and through-wall rendering.
