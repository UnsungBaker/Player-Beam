# Nearby actor result cleanup follow-up — 2026-12-20

## Scope

This note follows the exact-build ELF report for Minecraft Bedrock 1.26.71.1 (Build ID `fe42af0577971740c92ff18cd32978ef4287d824`). It examines caller-side cleanup for `ActorFetchNearbyActorsSorted` at RVA `0x0f5b5c50`.

## Caller-side evidence

The caller at `0x080e2300..0x080e2858` invokes the helper at `0x080e2320`. x8 points to caller-owned result storage at `sp+0x1a0`, consistent with the AArch64 hidden structure-return convention. The caller then reads the first two pointers from that storage as begin/end.

On the normal path, `0x080e27f0` places `sp+0x1a0` in x0 and `0x080e27f4` calls `0x08084564`. This is a cleanup call associated with the result object's storage, but the report does not include the body of `0x08084564`, so its exact destructor behavior remains unknown.

The exception path is separate. At `0x080e278c..0x080e2790`, it passes the result storage to `0x07fe02e4`. A later branch at `0x080e27b8..0x080e27cc` loads the first pointer stored at `sp+0x1a0` and passes that pointer to `0x0d9d4294`.

The report identifies `0x0d9d4294` as a thunk to `_ZdlPv@plt` (ordinary operator delete). It is therefore a deallocation entry point, not the result object's complete destructor. Its use on the first pointer in the exception path is evidence that this path can release an allocation, but it does not establish the full normal-path cleanup contract or prove that deleting `begin` alone is sufficient.

A second caller at `0x0857ca00` invokes the helper with output storage at `sp+0x20`, then reads the returned begin/end pointers. It later cleans up a separate local container at `sp+0x8`; this corroborates stack-based result handling but does not identify the returned container's destructor.

## What this does and does not prove

- Supports: the result is materialized in caller-owned stack storage using the AArch64 hidden structure-return convention.
- Supports: the normal path calls a cleanup routine with the result object's address.
- Supports: an exception path separately calls a cleanup routine with the result object's address and can pass its first pointer to the `_ZdlPv` thunk.
- Does not prove: the bodies/semantics of `0x08084564` or `0x07fe02e4`, whether cleanup checks `capacityEnd`, the exact allocator/deallocator contract, or whether a plain `_ZdlPv` call is sufficient.
- Does not prove: that Player-Beam may call this helper from its render callback, or that returned actor pointers remain valid for the full drawing pass.

## Decision

Do not wire this helper or its cleanup into Player-Beam yet. Keep the runtime compatibility gate closed. The next required evidence is the exact disassembly and caller context for `0x08084564` and `0x07fe02e4`, plus confirmation of the allocator/deallocator pair and result lifetime. The player-type predicate and render-thread/pass safety remain unresolved.
