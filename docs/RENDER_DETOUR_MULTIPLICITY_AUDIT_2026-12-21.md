# Render detour multiplicity and source integration audit — 2026-12-21

## Scope

Reviewed the current `src/mod/WorldRenderer.cpp` against the exact-build
RenderLevel caller-chain findings already recorded for Bedrock 1.26.71.1.
This is a static source/binary-report comparison only. No runtime code was
changed.

## Hook placement consequence

The current source detours the candidate RenderLevel entry and calls
`drawPlayerBoxes(levelRenderer, screenContext)` immediately after the
original function returns.

The exact-build caller audit identified two direct call sites to the
RenderLevel candidate inside the same containing caller function:
`0x092ad0d8` and `0x092ad168`. Both pass the same saved x0/x1/x2 values.

A detour at the shared RenderLevel entry would therefore observe both
invocations unless runtime control flow proves one is unreachable in the
relevant frame or the calls have distinct guarded semantics. The current
evidence does not establish that. Drawing after each invocation could
duplicate the boxes or draw after an unsuitable sub-pass. Conversely,
adding a guessed once-per-frame guard would also be unsafe without a
verified frame identity and thread contract.

## Required evidence before approving the hook

- Identify the containing caller's owner and dispatch path.
- Establish which RenderLevel invocation corresponds to the intended
  completed world/entity pass.
- Confirm the Android render thread at runtime or through authoritative
  exact-build dispatch evidence.
- Confirm render state and framebuffer validity at the proposed insertion
  point.
- Only then decide whether a shared-entry detour is appropriate or whether
  a narrower pass callback is required.

## Checklist impact

- Render thread: not confirmed.
- Safe draw insertion point: not confirmed; two call sites make a shared
  entry detour potentially multi-invocation.
- Tessellator/RenderMesh: source-level signature shape only; exact-build
  runtime contract not confirmed.
- lineThickness: configuration exists but renderer does not consume it.
- In-game test on 1.26.71.1: not performed.

## Decision

Keep the runtime compatibility gate closed. Do not add a frame guard,
change hook placement, or wire the exact-build profile based on this
static evidence alone.
