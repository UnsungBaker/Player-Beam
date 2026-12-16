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
