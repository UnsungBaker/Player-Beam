# Renderer ABI audit — 2026-12-16

## Scope

Static review of the current Player Beam renderer source against the exact ARM64
Minecraft library supplied in release `binary-test2`. This is a source-level
risk audit, not a disassembly-backed ABI validation and not a runtime test.

Device library identity:
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Minecraft version cross-check: 1.26.71.1 (corroborative only).

## Confirmed blockers before enabling hooks

1. **Profile mismatch:** `src/mod/GameSignatureScanner.h` still accepts only
   Build ID `c49cfa3e05869104c8915406b8865945b9d9c8a7`. This is intentional:
   the supplied device binary is `fe42...`. Do not change the gate merely to
   make the mod start.
2. **Signatures are not ABI proof:** all eight current patterns have one byte
   match in executable segments, but they were sourced as reference patterns
   for an earlier Bedrock version. A unique match does not identify the
   function, validate its arguments/return value, or establish safe hook
   prologues.
3. **Actor component layout is unverified:** `readActorAabb` reads a pointer
   at actor + `0x230`, then separately reads actor + `0x238`; the first
   pointer is not used afterward. The meaning and lifetime of the second
   pointer, and the assumed two-Vec3 AABB layout, have not been verified for
   this exact binary.
4. **Renderer object offsets are unverified:** `0x440`, `0x61C`, `0x1090`,
   `0xB0`, `0x30`, and `0x10` are hardcoded assumptions. A pointer check
   alone does not prove that these offsets refer to the expected objects.
5. **Native container ownership is unverified:** the nearby-actor result is
   represented as a three-pointer vector and its `begin` pointer is released
   through `_ZdlPv`. The exact return ABI, allocator, and ownership contract
   must be established before this is safe.
6. **Render call ABI is unverified:** the local function-pointer declarations,
   argument order, enum values, mesh buffer size, and material argument have
   not been validated against the target binary. In particular, the code
   checks the pointer stored at the selection-material slot but passes the
   slot address itself; this needs confirmation rather than assumption.

## Safe current state

- Config defaults to `enabled=false`.
- Runtime startup rejects any Build ID other than the old profile.
- No profile for `fe42...` has been enabled.
- The static scanner reports one byte-level candidate for each of eight
  signatures; this is only a preliminary presence check.
- No runtime hooks were installed during this investigation.

## Required next evidence

Before adding a separate 1.26.71.1 profile, obtain and review disassembly around
each candidate and establish function boundaries, call sites, register/argument
usage, return conventions, relevant class/component layouts, renderer field
offsets, and allocation ownership. Then add isolated profile-specific tests.
Until then, keep the device build rejected and do not ask the user to test this
binary with renderer hooks enabled.


## First target-binary disassembly pass (2026-12-16)

Inspection workflow:
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/49940781038
- Artifact: `minecraft-elf-report` (successful; includes `elf-report.txt` and `disassembly-report.txt`)
- The artifact's ELF hash and Build ID match the device library listed above.

The 96-byte excerpts provide useful clues, but they are not enough to approve
any function pointer or hook:

- `TessellatorColor` begins with four scalar floating-point inputs being
  multiplied by 255 and converted to integer channels. This is consistent
  with a color-setting routine, but does not prove its complete prototype or
  object type.
- `TessellatorVertex` reads and updates counters at offsets `0x290` and
  `0x294`, consistent with a buffered vertex writer. The full state and
  argument contract remain unknown.
- `ActorFetchNearbyActorsSorted` uses register `x8` as an output address
  (`mov x19, x8`, followed by writes through that address). This is an
  important AArch64 indirect-result clue for the large vector-like return
  value. The C++ return type, hidden-result layout, allocator, and release
  contract still need confirmation.
- `ActorIsPlayer`'s excerpt performs a lookup-like sequence involving a
  value derived from the actor object. That could be compatible with a type
  predicate, but the excerpt does not prove it returns a boolean or accepts
  the assumed object.
- The other excerpts show plausible function prologues and internal work, but
  96 bytes do not establish complete function boundaries or calling
  conventions.

**Disassembler caveat:** the library is stripped. The labels printed by
`llvm-objdump` are nearest available symbol labels, not reliable names for
these candidate addresses. The address headings in the report identify the
byte-match locations; do not interpret the displayed symbol names as the
candidate functions' names.

### Next static checks

1. Extend disassembly windows and inspect branch targets and callers/callees
   to establish real function boundaries.
2. Compare each candidate's complete instruction sequence with the source
   signature and determine whether the match starts at the function entry.
3. Trace register use and call sites to validate every function prototype,
   especially the indirect vector return in `x8`.
4. Trace the vector's allocation and destruction path before using
   `_ZdlPv` on its storage.
5. Resolve actor component and renderer field accesses from the target
   binary before trusting any hardcoded offsets.

No source hooks, function pointer declarations, Build ID gates, or runtime
configuration were changed as a result of this first disassembly pass.
The 1.26.71.1 device profile remains **not approved for installation/testing**.
