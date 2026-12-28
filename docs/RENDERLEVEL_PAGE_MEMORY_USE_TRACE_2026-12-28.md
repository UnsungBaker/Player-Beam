# RenderLevel candidate page memory-use trace — 2026-12-28

## Purpose

Run the bounded static scan in `.github/workflows/trace-renderlevel-page-memory-uses.yml` against the exact Minecraft 1.26.71.1 target ELF from release `binary-test3`.

The workflow verifies the target SHA-256 and ELF Build ID before scanning executable AArch64 sections. It uses NumPy to identify ADRP instruction candidates targeting pages `0x13acf000` and `0x13ad0000`, then disassembles only short instruction windows to look for memory accesses into `0x13acfe00..0x13ad0500`.

## Previous attempt

The previous attempt downloaded and verified the target ELF, but the scanner step was cancelled before producing a report. The scanner was then corrected to use explicit ELF magic and NUL bytes and to use a vectorized AArch64 word scan.

## Interpretation limits

A positive result identifies candidate static references only; it does not prove runtime use, object type, ownership, or render-thread identity. A zero result does not rule out pointer chains, literal loads, GOT indirection, copied registers, or dynamically produced pointers.

No runtime hook, Tessellator call, RenderMesh payload, or package is changed by this analysis.
