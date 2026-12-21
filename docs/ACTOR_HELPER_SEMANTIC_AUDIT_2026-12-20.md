# Actor helper semantic audit — 2026-12-20

## Scope

Reviewed the exact 1.26.71.1 ELF report for the two actor-helper candidates
used by the Player-Beam renderer. ELF identity in the report:
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

## Finding 1: the legacy ActorIsPlayer label is not supported

Candidate RVA: `0x0f5909e0`.

Its body reads fields at actor-like object offsets `+0x10` and `+0x18`,
then validates a handle/runtime-ID-like value against a registry/table:
- obtains a slot from a table based on the value at `+0x18`;
- checks a generation/index component;
- returns true when the lookup resolves, false otherwise.

The inspected body does not show a player-type test, player vtable comparison,
or player-specific class check. The old name `ActorIsPlayer` is therefore
not validated and is likely misleading. It must not be used as a player
filter until a separate exact-build player-type predicate is identified.

This is a stronger blocker than merely missing the exact-build signature:
the candidate's apparent semantics do not match the renderer's intended use.

## Finding 2: nearby-actor function ABI evidence

Candidate RVA: `0x0f5b5c50`.

The exact-build body:
- receives the output object address in x8 (AArch64 indirect structure return);
- initializes three pointers at offsets 0, 8, and 16;
- receives the actor-like object in x0, a 3-float vector in x1, and integer
  limit in w2;
- iterates nearby actors and appends 16-byte entries;
- each entry contains an actor pointer followed by a float distance-squared;
- grows storage with `operator new`, copies existing entries, and releases
  the old storage with `_ZdlPv`.

A direct caller at `0x080e2320` places an output buffer address in x8,
passes a 3-float vector and limit 319, then reads begin/end pointers from the
returned three-pointer object. This corroborates the hidden-sret ABI and
16-byte entry layout for this call path.

## Ownership limitation

The callee's internal reallocation behavior is visible, but the report does
not yet establish a safe standalone destruction contract for an external
caller, including all empty/error/exception paths and the exact destructor
helper semantics. Player-Beam's current practice of calling `_ZdlPv` on
`begin` is plausible for the observed vector allocation, but is not approved
until the caller's full cleanup/destructor path is proven.

## Checklist impact

- Exact-build ActorIsPlayer: **not validated**; candidate does not visibly
  test player type.
- Exact-build nearby enumeration: hidden-sret ABI and entry layout are
  corroborated, but ownership/destruction contract remains incomplete.
- Render thread and safe draw point: still unconfirmed.
- Tessellator/RenderMesh: source-level call shape only; exact runtime contract
  still unconfirmed.
- `lineThickness`: not implemented.
- In-game test: not performed.

## Decision

Do not wire these helpers into runtime. Identify a real exact-build
player-type predicate and prove the returned vector's destruction contract
before using nearby enumeration. Keep the compatibility gate closed.
