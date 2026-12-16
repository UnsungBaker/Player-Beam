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
