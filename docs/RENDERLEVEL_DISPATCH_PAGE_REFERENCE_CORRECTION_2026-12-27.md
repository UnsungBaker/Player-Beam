# RenderLevel dispatch-page reference correction — 2026-12-27

Target binary: `libminecraftpe.so` from Player-Beam release `binary-test3`
Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

## Full executable scan result

Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/52130413852

The corrected Capstone scan completed across all executable `SHF_EXECINSTR` sections after verifying the exact target ELF:
- 58,342,818 decoded AArch64 entries, including skip-data words
- 58,335,104 valid decoded instructions
- 7,714 skipped 4-byte data/invalid words
- 165 `ADRP` instructions targeting page `0x13ad0000`

The scan therefore passed its completeness guard. This replaces the earlier incomplete attempts whose low instruction counts were invalid.

## Important correction: the 165 ADRP hits do not reference the earlier relocation cluster

The earlier candidate relocation cluster was at `0x13acfe00..0x13ad0500`, with notable entries:
- `0x13ad0080 -> 0x092acc8c`
- `0x13ad02e0 -> 0x092acfac`

For every one of the 165 `ADRP xN, #0x13ad0000` hits, the following instructions were inspected to identify the page-relative `ADD` immediate. The observed resulting offsets range from `0x348` through `0xff8`; **none of the 165 hits forms an address in the earlier cluster range `0x80..0x2e0`**.

The references instead form addresses in the upper portion of the same 4-KiB page, including offsets such as `0x348`, `0x368`, `0x788`, `0x808`, `0x818`, `0x8d0`, and continuing through `0xff8`. Several of these are constructor-like stores of addresses into objects; others include indexed indirect dispatch. They are not evidence that the earlier low-offset relocation run is the RenderLevel owner table.

The workflow's wrapper-address scan also emitted no instruction explicitly mentioning the literal address `0x092acc8c`. That does not exclude references through relocations, register construction, or indirect dataflow.

## What this establishes

- The full executable scan is now reliable enough to use as a negative/positive static reference audit for the patterns it actually scans.
- The previous interpretation that 165 references to page `0x13ad0000` might illuminate the low-offset candidate cluster must be withdrawn.
- The low-offset relocation cluster remains unattributed.
- The owner of the RenderLevel wrapper, its dispatch entry, and the render thread remain unconfirmed.
- No hook, function pointer, runtime gate, or C++ renderer was changed. No package was installed.

## Next investigation

Do not continue treating all references to page `0x13ad0000` as evidence about the low-offset cluster. The next useful pass must target the exact low-offset entries themselves: inspect relocation types and relocation destinations, search executable code for the resolved pointer values/relocation-backed loads, and trace object/vptr construction into indirect calls. Keep the 1.26.71.1 runtime gate closed until ownership and callback ABI are established.
