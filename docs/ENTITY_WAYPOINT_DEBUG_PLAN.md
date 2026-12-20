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

The Player-Beam ELF audit identified a strong nearby-actor query candidate at
RVA 0x0f5b5c50. Its observed AArch64 calling convention is consistent with:
- x0: actor/world manager-like object;
- x1: a 3D bounds structure (the caller supplies a 10-by-10-by-10 box);
- x2: maximum result count (one caller supplies 319);
- x8: hidden return-storage pointer for a three-pointer container.

The callee initializes the returned container's begin/end/capacity pointers.
It stores records at 16-byte intervals. Each record contains an actor pointer
at offset 0 and a floating-point distance value at offset 8. The callee also
sorts the records using the distance field. This is substantially stronger
evidence than the earlier caller-only observation, but the semantic identity
of every input object and the exact query inclusion rules are not yet proven.

A representative caller at RVA 0x080e2320 iterates the returned records and
later releases the result's begin pointer. The cleanup thunk at RVA
0x0d9d4294 branches to _ZdlPv@plt. The query implementation itself allocates
replacement storage through _Znwm@plt and releases old storage through
_ZdlPv@plt. This supports the interpretation that the result is a
caller-owned C++ dynamic array and identifies the matching general-purpose
deallocator used by this implementation. It does not yet prove every edge
case or make it safe to call from an arbitrary hook/thread.

The current Player-Beam README deliberately keeps the 1.26.71.1 runtime gate
closed. A successful compile or unique signature match is not sufficient
evidence to enable hooks.

## Implementation sequence

1. Verify the query's actor/world manager object, AABB layout, range semantics,
   and which actor categories it returns.
2. Confirm record lifetime and empty-result behavior across representative
   callers; do not retain actor pointers beyond the frame without a lifetime
   guarantee.
3. Validate actor AABB access and feet-position calculation on this exact build.
4. Add a pure geometry helper for the pin/diamond marker and unit tests.
5. Confirm the world-render callback ABI, render thread, camera transform, and
   depth-state handling.
6. Add a bounded per-frame marker loop using validated AABBs and camera-relative
   coordinates.
7. Keep the runtime gate closed until all object layouts, function signatures,
   thread constraints, and cleanup behavior are verified.
8. Only then package an experimental build for in-game testing.

## Expected test result

In a local world, markers should remain attached to nearby mobs and players as
they move. If an entity disappears, its marker should disappear on the next
render update. The first diagnostic build should avoid persistent waypoint
storage, names, network actions, and through-wall rendering.
