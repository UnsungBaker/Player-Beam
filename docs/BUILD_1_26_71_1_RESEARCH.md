# Minecraft 1.26.71.1 ARM64 compatibility investigation

Target runtime reported by the test device:

- GNU Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- Candidate version: Minecraft Bedrock Android ARM64 **1.26.71.1**
- Candidate `libminecraftpe.so` SHA-256 published by the reference profile:
  `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

## Public reference profile

The exact Build ID and SHA-256 are listed in
[TerserahGw/levimusic-android NativeCandidate26711.hpp](https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/NativeCandidate26711.hpp).

That profile is an Android ARM64 hotfix and inherits renderer/object layout constants from
its 1.26.70.3 candidate. Its own source explicitly says shared-object layouts must be
verified separately from relocated function entries before installing the world renderer.

The profile supplies seven function bindings with RVAs and byte signatures. It does not,
by itself, establish that Player Beam's current actor-query ABI, AABB component layout,
material pointer, shader-color holder, mesh buffer, and allocator assumptions are valid
for this binary.

## Player Beam status

**Not enabled.** Player Beam continues to reject this Build ID. Do not add it to
`kExpectedGameBuildId` and do not install hooks based only on the published profile.

Before enabling this target, obtain the actual `libminecraftpe.so` from the test device
and verify:

1. GNU Build ID and SHA-256 against the values above.
2. Every required function entry and its AArch64 signature in the exact ELF.
3. Actor/player predicate and nearby-actor enumeration ABI and ownership.
4. State-vector and AABB component layouts, including the AABB pointer slot.
5. Renderer player, camera, tessellator, selection material, shader-color, and mesh
   submission layouts against code paths in this exact binary.
6. Hook callback prototypes and cleanup behavior.

A matching Build ID alone is necessary but not sufficient. CI compilation and signature
pattern parsing are not runtime validation. Until the checks above are complete, the
existing unknown-build gate remains intentional and no player-box hooks should be installed.


## Work resumed using the supplied target ELF

The maintainer explicitly authorized using the already supplied
`libminecraftpe.so` from the `binary-test2` release as the test target and
asked that no further provenance/reliability check be spent on that file.
Accordingly, the remaining work is focused on technical compatibility rather
than searching for another copy of the binary.

A target-specific fingerprint header,
`src/mod/GameSignatures_1_26_71_1.h`, now records the six renderer/tick
function byte sequences and the seventh primary binding from the public
1.26.71.1 profile. The seventh binding is `MaterialGroupCommon`, following the public profile's
symbol naming. Its semantic identity in the supplied target ELF still requires
independent disassembly review; it is not treated as an actor predicate or
actor-list function.

The ELF scan script now scans both the legacy candidate signatures and the
new exact-build fingerprints. It also includes a clearly labeled
cross-version `LevelGetRuntimeActorList` candidate from BedrockTools, so the
actual target ELF can show whether that older pattern survives this update. The inspection workflow also disassembles the
seventh binding with surrounding context and saves that report as an artifact.
These changes improve the static evidence collection; they do not enable the
runtime hooks.

The exact-build actor predicate, full player enumeration, actor-query
container ownership, and remaining render/object ABI contracts are still open.
The runtime Build ID gate and disabled-by-default config remain unchanged.


## Inspection workflow guardrails

The inspection workflow now runs when the target-specific signature header
changes. Before scanning, it asserts both the expected GNU Build ID and SHA-256
for the supplied 1.26.71.1 ELF. This is a target-selection guard, not a
provenance investigation. The workflow still reports static candidates only;
it does not authorize runtime hooks.
