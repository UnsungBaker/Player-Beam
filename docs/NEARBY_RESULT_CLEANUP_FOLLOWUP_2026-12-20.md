# Nearby actor result cleanup follow-up — 2026-12-20

## Scope

This note follows the exact-build ELF report for Minecraft Bedrock 1.26.71.1 (Build ID `fe42af0577971740c92ff18cd32978ef4287d824`). It examines the caller-side cleanup evidence for the result of `ActorFetchNearbyActorsSorted` at RVA `0x0f5b5c50`.

## New caller-side evidence

The captured caller at `0x080e2300..0x080e2858` invokes the nearby-actor helper at `0x080e2320` with the hidden result address in x8 (stack address `sp+0x1a0`). The normal path later reaches cleanup code that calls `0x08084564` with x0 set to that same stack address (`sp+0x1a0`) at `0x080e27f4`.

The exception-cleanup path around `0x080e2784..0x080e27d0` also passes the result object's storage or its first pointer field to cleanup routines. This is consistent with compiler-generated destruction/cleanup for a local aggregate, but the report does not include the body of `0x08084564`; therefore its exact semantics are not established.

A second caller at `0x0857ca00` calls the helper with output storage at `sp+0x20`, then reads the returned begin/end pointers. It later destroys a separate local container at `sp+0x8`. That is useful corroboration of stack-based result handling, but it is not by itself proof of the returned container's allocator contract.

## What this does and does not prove

- Supports: the returned three-pointer aggregate is materialized in caller-owned stack storage using the AArch64 hidden structure-return convention.
- Supports: at least one normal caller has an explicit cleanup call associated with that local result object.
- Does not prove: the body of `0x08084564` frees `begin`, whether it checks `capacityEnd`, which allocator/deallocator it uses, or whether a plain `_ZdlPv` call is the complete destructor contract.
- Does not prove: that Player-Beam may safely call the helper from its render callback, or that the returned actor pointers remain valid for the full drawing pass.

## Decision

Do not wire this helper or its cleanup into Player-Beam yet. Keep the runtime compatibility gate closed. The next required evidence is the exact disassembly and caller context for `0x08084564`, plus confirmation of the allocator/deallocator pair and result lifetime. The player-type predicate and render-thread/pass safety remain unresolved.
