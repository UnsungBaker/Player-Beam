# ReachVisualization reference audit (2026-12-25)

## Input

User supplied `ReachVisualization.mcmod`, manifest:
- type: `preload-native`
- name: `ReachVisualization`
- author: `C2G`
- version: `1.5.16`
- declared Minecraft range: `1.26.7x.x`
- entry: `libReachVisualization.so`

The native library is a stripped AArch64 Android ELF (Android API 21; NDK r28c), 706,552 bytes. SHA-256:
`24de594713366b19c8dd5cbda676baa6cfd0ee587ec1413fdf1bed4a4dfdff47`.

## Confirmed implementation clues

The library imports:
- `pl::memory::hook` / `pl::memory::unhook`
- `bedrocktools::memory::resolve`
- `dlopen`, `dlsym`, `eglGetCurrentContext`
- pthread primitives

Its initialization routine resolves many BedrockTools signature IDs and installs multiple hooks. It separately opens `libEGL.so`, resolves the symbol `eglSwapBuffers` with `dlsym`, and hooks that function.

The hook callback at library RVA `0x51acc`:
1. saves the original EGL arguments;
2. calls `eglGetCurrentContext()`;
3. if a current context exists, dispatches an event through the BedrockTools event bus;
4. invokes the stored original `eglSwapBuffers` function with the saved arguments and returns its result.

This is strong evidence that this mod uses a pre-swap callback as a graphics-event integration point. It is a useful architecture reference for Player-Beam, but it does **not** prove that this callback is exclusively the Minecraft world-render thread: it only checks for a current EGL context, and EGL swap calls can belong to auxiliary surfaces too. It also does not prove that Player-Beam can safely call its current Tessellator/RenderMesh path from this callback.

The library does not import GLES drawing functions directly in its dynamic symbol table. Do not assume it draws the overlay with direct GLES calls based on this binary alone.

## Cross-check against our exact Minecraft ELF

The exact-target Swappy PLT audit completed successfully:
- `SwappyGL_setWindow` callsite `0x135fa420`
- `SwappyGL_setAutoSwapInterval` callsite `0x135fa428`
- `SwappyGL_swap` callsite `0x135fb9c4`

These callsites are in `Java_com_mojang_minecraftpe_FilePickerManager_nativeDirectoryPickResult`, the same auxiliary FilePicker path already identified as a false lead. No direct callers were found for `SwappyGL_init` or `SwappyGL_destroy`. Therefore, these Swappy references do not establish the main world-render loop.

The optimized exact-target ADRP scan completed:
- 5,123,076 direct BL instructions scanned.
- No direct BL callers of `0x092acc8c` (the RenderLevel wrapper).
- One direct BL caller of `0x092acfac`, at `0x092ace70`.
- 165 ADRP instructions reference page `0x13ad0000`; references in the relevant region occur inside several large FDEs, including the RenderLevel-related functions. This does not establish that the page is one vtable or identify its owner.

## What this changes for Player-Beam

- New promising candidate: investigate a hook around the global `eglSwapBuffers` entry, with a strict current-context check and explicit filtering/validation of the EGL context/surface before treating it as the Minecraft world renderer.
- Do not copy the third-party hook blindly. Its callback ABI, hook framework, event-bus semantics, and context ownership are not established as compatible with our code.
- The current RenderLevel call chain is still not tied to a proven render thread.
- No runtime C++ code, hooks, function pointers, or package were changed by this audit.

## Checklist status

All five user checklist items remain incomplete:
1. Confirm the correct render thread — incomplete. The third-party mod provides a useful pre-swap pattern, not proof of our target thread.
2. Find a safe box-drawing insertion point — incomplete.
3. Fully validate Tessellator and RenderMesh arguments — incomplete. Tessellator Begin/Color/Vertex are partly corroborated, but RenderMesh's x3 payload ownership/layout remains unresolved.
4. Apply `lineThickness` — incomplete.
5. Test in Minecraft 1.26.71.1 — not tested. Do not install a build yet.
