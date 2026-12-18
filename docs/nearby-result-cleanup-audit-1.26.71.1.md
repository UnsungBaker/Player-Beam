# Player-Beam: nearby-result cleanup audit (Bedrock 1.26.71.1)

Target binary identity:
- GNU Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- ABI: AArch64 Android, API 26, NDK r28c

## Finding

The candidate address `0x0d9d4294` is not an ordinary game routine. In the target ELF's PLT area it is a branch stub to:

```
_ZdlPv@plt
```

That is the global C++ `operator delete(void*)` entry point.

The nearby-query caller at RVA `0x0857ca00` contains this sequence:
- loads the result's first pointer from `[sp, #0x20]` into `x0`;
- checks that pointer for null;
- if non-null, saves it and calls `0x0d9d4294`.

This is direct evidence that this caller releases the returned begin pointer with global `operator delete(void*)`. It supports the current use of the `_ZdlPv` symbol for this particular result buffer, and removes the earlier uncertainty about the deallocator at this call site.

## Limits

- This does not prove every nearby-query caller has identical ownership semantics.
- It does not prove the third field of the returned vector or the full container ABI.
- It does not identify the local player.
- It does not validate render callback ABI, actor component lifetimes, or hook trampoline relocation.
- The runtime compatibility gate must remain closed until local-player identity and the remaining exact-build ABI requirements are verified.

## Evidence artifact

GitHub Actions workflow run #38, artifact `minecraft-elf-report`, file `nearby-result-cleanup.txt` and `actor-fetch-caller-lifetimes.txt`.

## Follow-up package CI — workflow #228

The documentation commit `fb1874c633ae89f8085297b0882328a4fbec6226` completed workflow #228 successfully:

- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/50265249941
- Geometry tests: passed.
- Signature scanner tests: passed.
- Regression test confirming the 1.26.71.1 runtime gate remains closed: passed.
- Android SDK/build tools and ARM64/ARMv7 package builds: passed.
- Artifact: `player-beam`, ID `17212905940`, SHA-256 `b9e99801fc77dd26b1a7a7ad1789074ccac9e20cddfe368f5d91fbccb1177aef`.

The downloaded package was inspected. Both `.levipack` archives are present. Their embedded native libraries are byte-identical to the previous package build:
- ARM64 `libplayer_beam.so`: 934,360 bytes, SHA-256 `291284aa3d8d566b8ca3e6a7f86c2302fcc4fd3876d948305090a015720c3adf`.
- ARMv7 `libplayer_beam.so`: 505,328 bytes, SHA-256 `943eeb9b5f749f0af418416a64acf393d334d1c0164268f89e3b0bca3c915703`.

This confirms successful compilation, tests, and packaging. Because the native libraries are unchanged, it adds no new runtime compatibility evidence and does not make the 1.26.71.1 package safe to install. No runtime source, signatures, offsets, hook targets, or Build ID gate were changed.
