# Binary compatibility investigation

## Exact device binary (2026-12-16)

The user supplied the ARM64 library extracted from the device's split APK:

- Release asset: [binary-test2/libminecraftpe.so](https://github.com/UnsungBaker/Player-Beam/releases/download/binary-test2/libminecraftpe.so)
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- ELF: 64-bit little-endian shared object, AArch64, Android API 26, NDK r28c, stripped
- GNU Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- Inspection workflow: [run 49889267872](https://github.com/UnsungBaker/Player-Beam/actions/runs/49889267872) — successful.
- Static signature scan: [run 49891917350](https://github.com/UnsungBaker/Player-Beam/actions/runs/49891917350) — successful.

The Build ID exactly matches the value previously reported by Levi on the user's
phone. Independent public project references associate it with Minecraft
1.26.71.1, but those references are corroboration of the version label only;
their offsets and bindings are not imported.

## Static signature presence scan

All eight existing patterns produced exactly one byte-level match in executable
PT_LOAD segments of the device library:

| Pattern | Matches |
|---|---:|
| `RenderLevel` | 1 |
| `NormalTick` | 1 |
| `TessellatorBegin` | 1 |
| `TessellatorColor` | 1 |
| `TessellatorVertex` | 1 |
| `MeshHelpersRenderMeshImmediately2` | 1 |
| `ActorIsPlayer` | 1 |
| `ActorFetchNearbyActorsSorted` | 1 |

A unique byte match is not proof of function identity, function boundaries,
calling convention, parameter/return types, object layout, offsets, ownership,
or safe hookability.

## Previous binary mismatch

The earlier `binary-test` release asset had Build ID
`c49cfa3e05869104c8915406b8865945b9d9c8a7` and SHA-256
`6f23ff8db3be140f5db037a4bd9f2c13cf8ad20564d8047175ebd450cbe086c4`.
That is the binary currently accepted by `src/mod/GameSignatureScanner.h`,
not the user's device binary.

## Current compatibility decision

Keep `kExpectedGameBuildId` unchanged. The 1.26.71.1 device binary is
identified and the eight patterns are present, but the renderer's ABI,
component layouts, renderer offsets, and native allocation ownership are not
validated. Do not enable hooks for this binary yet.

See [RENDERER_ABI_AUDIT.md](RENDERER_ABI_AUDIT.md) for the source-level blockers.
## Source-level safety review (2026-12-16)

A review of the current renderer source found that the static byte scan is only
the first gate. The following assumptions are still unverified for the device
binary (fe42af0577971740c92ff18cd32978ef4287d824):

- The eight patterns in GameSignatures.h are documented as candidates copied
  from a 1.26.70 reference. A unique match in 1.26.71.1 does not establish that
  the matched code still implements the same function.
- The native function pointer declarations in WorldRenderer.cpp (including
  FetchNearbyFn, which returns NativeActorVector by value) have not been
  checked against the target binary's AArch64 ABI and actual C++ types.
- Actor, renderer, camera, tessellator, material, shader-color, and mesh-data
  offsets/sizes are hardcoded assumptions. They have not been confirmed against
  1.26.71.1 type layouts or disassembly.
- The actor AABB component pointer chain and the nearby-actor vector ownership /
  release behavior are not independently verified.
- The current runtime scanner requires 4-byte-aligned matches. The first static
  scanner report counted byte matches without checking that alignment. The
  updated scanner now reports candidate virtual addresses and 4-byte-aligned
  counts separately; its next CI run must be reviewed.

Consequently, the device profile remains disabled. Do not change
kExpectedGameBuildId, install hooks, or ask the user to test this build until
the function identities, signatures, ABI, object layouts, offsets, and memory
ownership have been validated. The geometry unit test only checks the intended
1.2-block box dimensions; it does not test interaction with Minecraft memory
or the renderer.
## Aligned candidate addresses (2026-12-16)

The updated scanner workflow completed successfully for the device-matching
binary. All eight patterns have one byte match and that match is 4-byte aligned:

| Pattern | Candidate virtual address |
|---|---:|
| RenderLevel | `0x0ad69980` |
| NormalTick | `0x0a4f8d0c` |
| TessellatorBegin | `0x0a1ed7d0` |
| TessellatorColor | `0x0a1edd84` |
| TessellatorVertex | `0x0a1ee020` |
| MeshHelpersRenderMeshImmediately2 | `0x0ad31764` |
| ActorIsPlayer | `0x0f5909e0` |
| ActorFetchNearbyActorsSorted | `0x0f5b5c50` |

These are ELF virtual addresses reported by a byte-pattern scan, not validated
function entry points. In particular, the signatures were sourced from a
1.26.70 reference and the target is the 1.26.71.1 device binary. Address
alignment and uniqueness do not prove semantic identity or ABI compatibility.
Do not use these addresses as hook targets until disassembly and function
prototypes have been independently verified.
