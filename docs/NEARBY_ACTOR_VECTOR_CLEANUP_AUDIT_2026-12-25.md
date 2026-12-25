# Nearby Actor Vector Allocation and Cleanup Follow-up (2026-12-25)

## Exact target

- Release: `binary-test3`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Candidate: `ActorFetchNearbyActorsSorted` at RVA `0x0f5b5c50`
- Evidence: exact-build ELF report artifact from workflow run `50619493707`, files `actor-fetch-extended.txt`, `actor-fetch-callers.txt`, `actor-fetch-caller-lifetimes.txt`, and `nearby-result-cleanup.txt`.

## New allocation evidence

Inside `0x0f5b5c50`:

1. The function receives the result-object address in `x8` and initializes three pointer fields at offsets `0x0`, `0x8`, and `0x10`.
2. When capacity must grow, it computes an allocation size using a 16-byte element stride.
3. At `0x0f5b5e40`, it calls `_Znwm@plt` with the computed byte size.
4. It copies the existing elements, writes the new begin/end/capacity-end pointers into the result object, then calls `_ZdlPv@plt` on the old begin pointer at `0x0f5b5e88`.

This directly supports the allocator family used for the vector's backing storage: global `operator new(size_t)` and global `operator delete(void*)`.

## New caller cleanup evidence

A direct caller at `0x0b78a7d8`:

- passes the result-object address in `x8`;
- receives begin/end pointers in the caller's stack result object;
- iterates records with a 16-byte stride;
- reloads the begin pointer at `0x0b78a830`;
- skips cleanup if it is null;
- otherwise calls `0x0d9d4294` at `0x0b78a83c`.

The exact thunk at `0x0d9d4294` branches to `_ZdlPv@plt` at `0x137da4d0`. This is direct evidence that at least one ordinary caller destroys the returned nearby-actor backing allocation by passing its begin pointer to global `operator delete(void*)`.

## Impact on Player-Beam

The current `BufferGuard` calls the same `_ZdlPv` entry on `actors.begin`. The allocator/deallocator pairing is now corroborated by the exact target's allocation path and a direct caller cleanup path. The earlier statement that this deallocator choice was merely plausible is superseded for this normal caller path.

This does **not** validate the full external-call contract:
- exception and all early-exit paths are not exhaustively proven;
- the exact semantic type of all three vector fields remains inferred from their use;
- actor pointer validity beyond the synchronous caller's iteration is not established;
- thread affinity and safety from a render callback remain unproven;
- the function does not establish that returned entries are all players.

The separate legacy `ActorIsPlayer` candidate remains invalid as a player-type filter: its observed behavior is handle/runtime-ID validation, not a player-class test.

## Decision

This follow-up closes one narrow sub-question: `_ZdlPv(actors.begin)` is supported for the normal cleanup path shown above. It does not close any of the five user checklist items and does not authorize runtime wiring, a hook change, or an in-game test. No C++ source, signature, function pointer, hook, or compatibility gate was changed.
