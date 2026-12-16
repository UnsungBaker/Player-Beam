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
