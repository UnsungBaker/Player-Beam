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
