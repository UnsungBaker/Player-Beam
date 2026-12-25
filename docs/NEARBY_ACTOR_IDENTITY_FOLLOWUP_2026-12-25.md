# Nearby Actor Identity Follow-up (2026-12-25)

## Exact target
- Release: `binary-test3`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Nearby enumeration candidate: `0x0f5b5c50`
- Legacy `ActorIsPlayer` candidate: `0x0f5909e0`

## Caller-side evidence for nearby enumeration
The exact-build caller windows show that `0x0f5b5c50` is used as a general spatial-nearby query, not as a player-only enumerator.

Representative caller `0x080e2320`:
- passes a position-like vector and radius/count argument 319;
- iterates the returned 16-byte records;
- loads each record's actor pointer;
- calls the same helper `0x0f589db8` first for a reference actor and then for each returned actor;
- computes a distance from the two returned 3D vectors.

Other callers include `0x0857ca34`, which uses the nearby result in a generic spatial-processing routine, and `0x0f23e44c`, which queries nearby actors with a different extent and iterates the results.

This supports treating the nearby result as a collection of nearby actor candidates. It does not support assuming every result is a player.

## Why the old ActorIsPlayer name is unsafe
The candidate at `0x0f5909e0`:
- reads a packed handle from actor offsets `+0x10` and `+0x18`;
- searches a registry-like structure using a masked index;
- validates a generation/handle value;
- returns a boolean based on that registry validation.

It does not inspect a player-class identifier or establish a player-type predicate. The symbol/name previously assigned to it is therefore misleading and must not be used as proof that an actor is a player.

## Engineering consequence
A replacement player-identity check is still missing. Do not bind the old candidate as `ActorIsPlayerFn`, and do not draw boxes around every nearby actor. The next useful route is to identify a verified actor type/component discriminator or a known player-only call path in the exact target, then validate its object lifetime and ABI.

## Checklist impact
- Render thread: not confirmed.
- Safe draw insertion point: not confirmed.
- Tessellator/RenderMesh: Tessellator behavior is substantially supported; RenderMesh x3 remains incomplete.
- `lineThickness`: not implemented.
- In-game test: not performed.

No runtime source, hook, function pointer, signature, compatibility gate, or package was changed.
