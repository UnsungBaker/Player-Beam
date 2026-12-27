# RenderLevel Dispatch Reference Scan — Full Executable Image (2026-12-27)

## Target identity

The scan downloaded `libminecraftpe.so` from the user's `binary-test3` release and verified both:
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- ELF Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

## Scan coverage and result

The scanner used ELF section headers and scanned all executable `SHF_EXECINSTR` sections:
- `.text`: 232,611,640 bytes
- `malloc_hook`: 768 bytes
- `.plt`: 758,864 bytes

Capstone decoded 58,342,818 AArch64 entries, including 7,714 4-byte skipped data/invalid words, and 58,335,104 valid instructions. The full-image guard passed.

It found 165 ADRP instructions targeting page `0x13ad0000`. This exactly matches the earlier partial/legacy scan count of 165, now confirmed by a complete executable-section scan. No instruction's disassembly operand explicitly mentioned wrapper address `0x092acc8c`.

Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/52130413852
Artifact: https://github.com/UnsungBaker/Player-Beam/actions/runs/52130413852/artifacts/17984831531
Scanner commit: `71005c89487f6162ad24ec7b52882d11d89300d0`

## RenderLevel-neighborhood observations

Within the previously identified caller region:
- `0x092ac9b4` forms address `0x13ad0368` and passes it in x6 to helper `0x0da0355c`; other arguments include an object-relative address `x23 + 0x170`, a flag value 1, and constants.
- `0x092acf20` forms address `0x13ad0348` and passes it in x6 to the same helper `0x0da0355c`; other arguments include `x22 + 0x48`, a flag value 1, and constants.
- These are references to nearby data/metadata passed as an ordinary argument to a helper. They are not, by themselves, evidence of an indirect virtual dispatch, a vtable owner, or the render thread.
- The scan still shows no direct instruction operand naming `0x092acc8c`. This does not rule out indirect dispatch or a pointer stored in data.

## Interpretation and limits

This completes the **static full executable-section reference scan**, not the render-thread investigation. The page `0x13ad0000` contains many distinct offsets and the 165 references are not one proven vtable. The two references in the RenderLevel neighborhood point at offsets `+0x348` and `+0x368`, but their data structure and semantic roles remain unidentified.

No C++ runtime hook, function pointer, compatibility gate, or package was changed as part of this audit. No in-game test was performed.

## Checklist status

Still not complete:
1. Confirm the actual Minecraft world-render thread.
2. Identify a safe, correctly scoped draw point for player boxes.
3. Fully validate Tessellator and RenderMesh arguments/payload.
4. Implement and validate `lineThickness`.
5. Test safely in Minecraft 1.26.71.1.

Do not install the current package. The exact-build runtime gate remains closed.
