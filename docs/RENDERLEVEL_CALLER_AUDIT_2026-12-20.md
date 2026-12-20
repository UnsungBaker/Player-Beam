# RenderLevel caller audit — 2026-12-20

## Target identity

The inspected release asset is `binary-test3/libminecraftpe.so`.
GitHub release metadata reports SHA-256
`7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`,
matching the pinned target ELF Build ID
`fe42af0577971740c92ff18cd32978ef4287d824`.

Inspection artifact: workflow run
https://github.com/UnsungBaker/Player-Beam/actions/runs/50619493707
Artifact: `minecraft-elf-report`, ID `17363906837`.

## RenderLevel candidate and call sites

Candidate entry: RVA `0x0ad69980`.

The candidate has a complete FDE range
`0x0ad69980..0x0ad6a294`. Its opening instructions preserve x0, x1,
and x2 in separate callee-saved registers. The body then:

- reads a renderer-owned pointer at `x0 + 0x3d8` and dispatches through it;
- reads a renderer field at `x0 + 0x440`;
- loads six float values from that renderer-related object at offsets
  `0x61c, 0x620, 0x624, 0x628, 0x62c, 0x630`;
- performs camera-relative vector calculations and continues through
  render-related object and context operations.

This is consistent with a world-render routine and with the candidate's
existing RenderLevel label. It is stronger semantic evidence than a
byte-pattern match alone, but it does not establish every parameter type,
the full callback contract, or a safe detour prologue.

Two direct calls to the candidate were found in one containing FDE:
- call site `0x092ad0d8`;
- call site `0x092ad168`.

Both call sites set x0, x1, and x2 from the same saved values
(`x22`, `x19`, `x24`) before branching to the candidate. This supports
a stable three-register argument shape at those call sites. The containing
FDE is `0x092acfac..0x092ad68c`; its own caller chain and dispatch
semantics are not yet established.

## Render-pass / thread conclusion

The current report does **not** identify a distinct opaque/translucent pass
callback, nor does it prove the thread on which the candidate or its callers
run. The table-slot and code-reference scans in this artifact were explicitly
deferred, so there is no verified vtable slot or callback registration point.

The Better Clouds comparison remains architectural guidance only: schedule
drawing at a known pass boundary rather than assuming that drawing after a
large render function returns is always correct. The native Bedrock pass
boundary still needs exact-target evidence.

## Decision

- Keep the current 1.26.71.1 Build ID gate closed.
- Do not change the hook target, callback type, or renderer offsets from this
  caller evidence alone.
- Next investigation: trace the containing FDE's incoming indirect dispatch
  and identify the owner/thread that invokes it; then inspect the render
  function's internal pass transitions for a safe overlay insertion point.

This is static analysis of the supplied ELF, not an in-game test.
