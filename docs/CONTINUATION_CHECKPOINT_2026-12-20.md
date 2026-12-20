# Player-Beam continuation checkpoint — 2026-12-20

## Target confirmation

The `binary-test3` release is titled `Minecraft v1.26.71.1 – Player Beam`.
Its `libminecraftpe.so` asset is 340,430,632 bytes and GitHub reports SHA-256:

`7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

The ELF inspection workflow pins this digest and Build ID
`fe42af0577971740c92ff18cd32978ef4287d824`. The latest inspection run
(#78, run ID `50619493707`) completed successfully against that pinned file.

## Latest static-analysis result

The repaired unwind parser read 821,484 FDE ranges and mapped 71 direct
`BL` references to the boolean-like candidate at RVA `0x0f5909e0`.
Eight representative caller windows were inspected. Their varied argument
sources do not establish a single shared high-level purpose.

This is evidence of a frequently called candidate, not proof that it is
`ActorIsPlayer`, nor proof of a complete function ABI or a safe hook point.
The separate local-player getter candidate at `0x090d801c` still has no
direct `BL` references; indirect dispatch remains possible but unproven.

## Source review findings

The current `WorldRenderer.cpp` resolves an actor-player predicate but the
current draw loop does not invoke it. It skips only null actors and the
captured local actor. Therefore the current waypoint prototype is not
restricted to other players; if the query returns non-player actors, they
may also be marked.

The renderer still depends on unverified exact-build assumptions: actor
component access, render callback ABI/thread, camera/material fields,
tessellator calls, and actor-list lifetime. The nearby-query cleanup audit
supports `operator delete(void*)` for one observed caller, but does not
prove all call paths or the full returned container contract.

## Decision

- Keep the 1.26.71.1 runtime Build ID gate closed.
- Do not produce or install a new renderer package from this evidence.
- Do not enable hooks based solely on the 71 caller references.
- Do not treat the candidate's label or the current actor-list record shape
  as a fully proven public API.

## Next investigation

1. Inspect selected nearby-actor caller groups and determine whether the
   query returns all actors or only player actors for the same argument
   pattern Player-Beam intends to use.
2. Confirm the predicate candidate's boolean semantics from several caller
   contexts before relying on it as a player filter.
3. Continue tracing the RenderLevel-containing routine's upstream dispatch
   and determine render-thread ownership.
4. Only after those checks, validate callback ABI, object lifetime, and the
   drawing-state contract for the exact ELF.

Static analysis only. No in-game behavior was tested and no installable
1.26.71.1 renderer build was produced.
