# Binary compatibility investigation

## Findings (2026-12-16)

The GitHub Actions workflow `Inspect Minecraft ELF` successfully inspected the repository release asset:

- Release asset: `binary-test/libminecraftpe.so`
- SHA-256: `6f23ff8db3be140f5db037a4bd9f2c13cf8ad20564d8047175ebd450cbe086c4`
- ELF: 64-bit little-endian shared object, AArch64
- Android target: API 26
- Toolchain marker: NDK r28c
- GNU Build ID: `c49cfa3e05869104c8915406b8865945b9d9c8a7`

The inspected release asset's Build ID equals `kExpectedGameBuildId` in `src/mod/GameSignatureScanner.h`. This proves that the current release asset matches the profile the code currently accepts. It does **not** prove that the asset is the same binary installed on the user's device.

## Device mismatch

The test device previously reported this loaded-game Build ID:

`fe42af0577971740c92ff18cd32978ef4287d824`

That differs from the release asset and the currently accepted ID. Therefore, the current profile must remain unchanged and the runtime compatibility gate must continue rejecting this device build. Do not copy the device ID into `kExpectedGameBuildId` until the exact binary's function signatures, object layouts, and offsets have been independently verified.

## Next validation required

1. Obtain an ELF inspection report from the exact `libminecraftpe.so` installed on the target device, not from the repository's older release asset.
2. Match that binary to the exact Minecraft version/build.
3. Verify function signatures and relevant object layouts against that exact binary.
4. Only then prepare a separate compatibility profile and add tests for its Build ID and signature resolution.

## CI runs

- [Inspect Minecraft ELF #2](https://github.com/UnsungBaker/Player-Beam/actions/runs/49847431580) — successful; report artifact uploaded.
- [Build #73](https://github.com/UnsungBaker/Player-Beam/actions/runs/49847430909) — successful.

The workflow currently validates the repository release asset. It does not inspect the game binary installed on a phone.

## Independent version cross-check

A public Levi-related Android ARM64 source also associates the device Build ID
`fe42af0577971740c92ff18cd32978ef4287d824` with Minecraft 1.26.71.1:

- [TerserahGw/levimusic-android — NativeCandidate26711.hpp](https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/NativeCandidate26711.hpp)

This is useful corroboration of the version label, not proof that its function bindings
or object layouts are compatible with Player Beam. The upstream file explicitly notes
that shared object layouts must be verified separately before renderer installation.
No offsets or bindings from that profile have been imported into Player Beam.

A second public project labels the same Build ID as 1.26.71.1, but it is likewise
treated only as a version cross-check:

- [LeviTunes — WorldTables.inc](https://github.com/dip-playzzz/LeviTunes/blob/cdac03f59abc51560af7b4d88ff423682e17057f/src/WorldTables.inc)

## Current decision

Keep the 1.26.70 profile unchanged. The 1.26.71.1 Build ID is identified, but
renderer compatibility remains unverified. Do not enable hooks for that binary
based only on a matching Build ID or third-party signature table.
## Device binary confirmed (2026-12-16)

The user supplied a second release asset extracted from the ARM64 split APK:

- Release asset: [binary-test2/libminecraftpe.so](https://github.com/UnsungBaker/Player-Beam/releases/download/binary-test2/libminecraftpe.so)
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- ELF: 64-bit little-endian shared object, AArch64, Android API 26, NDK r28c, stripped
- GNU Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- Inspection workflow: [run 49889267872](https://github.com/UnsungBaker/Player-Beam/actions/runs/49889267872) — successful; artifact `minecraft-elf-report` (ID `17042320702`).

This exactly matches the Build ID previously reported by Levi on the user's phone. The device binary identity is now confirmed. This does not validate renderer offsets, function signatures, object layouts, or hook safety. Keep `kExpectedGameBuildId` and the existing 1.26.70 profile unchanged until those items are independently checked for this exact 1.26.71.1 binary. Do not enable the renderer for this profile yet.
## Static signature presence scan — device binary (2026-12-16)

Workflow: [run 49891917350](https://github.com/UnsungBaker/Player-Beam/actions/runs/49891917350), successful.

The static scanner checked the eight existing byte patterns against executable PT_LOAD segments in the device's ARM64 library (Build ID `fe42af0577971740c92ff18cd32978ef4287d824`). Each pattern produced exactly one byte-level match:

| Pattern | Result |
|---|---|
| `RenderLevel` | 1 candidate |
| `NormalTick` | 1 candidate |
| `TessellatorBegin` | 1 candidate |
| `TessellatorColor` | 1 candidate |
| `TessellatorVertex` | 1 candidate |
| `MeshHelpersRenderMeshImmediately2` | 1 candidate |
| `ActorIsPlayer` | 1 candidate |
| `ActorFetchNearbyActorsSorted` | 1 candidate |

Interpretation: all eight patterns are present exactly once in executable segments. This is only a byte-pattern presence result; it does not prove that any match is the intended function, that its calling convention or arguments are unchanged, or that object layouts and renderer offsets remain valid. No runtime hooks were installed and no compatibility profile was enabled. Further semantic/ABI validation is required before use.