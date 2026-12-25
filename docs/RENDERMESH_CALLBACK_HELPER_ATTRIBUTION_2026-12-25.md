# RenderMesh Callback Helper Attribution Correction (2026-12-25)

## Exact target identity

- Release: `binary-test3`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- RenderMesh candidate: `0x0ad31764`
- Helper entry: `0x11747590`
- Dispatch routine: `0x11747700`
- Evidence artifact: workflow run `51675110630`, artifact `render-result-consumer`.

## Important attribution correction

The disassembler labels the region containing `0x11747590` and `0x11747700` with the nearest ELF symbol name `Java_com_mojang_minecraftpe_AppExitInfoHelper_nativeSendApplicationExitInfo`. That label is not proof that the internal helper at `0x11747590` has AppExitInfo semantics.

The exact FDE for `0x11747590` is a distinct function range `(292844944, 292845312)`; `0x11747700` begins the next FDE `(292845312, 292846732)`. The RenderMesh candidate calls `0x11747590` directly at `0x0ad317e4`. The helper is also referenced by multiple other call sites in the binary. Treat it as a shared/internal helper with unknown semantic name, not as a JNI API call.

## Confirmed argument flow

At RenderMesh candidate `0x0ad31764`:
- x3 is saved in x20.
- At `0x0ad317dc`, the original x3 pointer is moved into x5.
- At `0x0ad317e4`, the candidate calls `0x11747590`.

At helper `0x11747590`:
- At `0x11747600`, incoming x5 is moved to x6.
- At `0x11747608`, it calls `0x11747700`.

At dispatch routine `0x11747700`:
- At `0x11747724`, x6 is saved in x24.
- At `0x117478d4`, a 32-bit value is read from `[x24 + 0x18]`.
- At `0x117478f8-0x11747914`, a non-`-1` value indexes an eight-byte callback table based at `0x13f9edc0`; the selected callback is invoked with x2 = x24, i.e. the original RenderMesh x3 pointer.

This confirms that the x3+0x18 field is used as a callback-dispatch index on this path and that the selected callback receives the original x3 context pointer.

## Remaining unknowns

- The actual relocated callback pointer values for the relevant table indices have not yet been dumped from the exact ELF.
- The callback selected by the RenderMesh call path is not identified.
- No write to x3+0x18 has been proven in this trace; caller-side initialization and post-call reads do not establish who mutates it.
- The complete x3 structure layout, size, alignment, initialization contract, ownership, and lifetime remain unknown.
- The existing `char meshData[0x58]` remains unvalidated.

## Engineering decision

Do not change the RenderMesh function-pointer type, x3 buffer definition, hook, or compatibility gate based on this partial result. Next static step: dump the exact relocation-backed callback table entries at `0x13f9edc0`, then trace only callback targets reachable for the relevant initialized index.

No runtime source or build artifact was changed.
