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
