# Render Thread EGL False-Lead Correction (2026-12-25)

## Exact target

- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

## Correction: EGL/GL calls belong to FilePickerManager

The earlier graphics-import caller audit found `glFlush`, `eglCreateContext`, `eglMakeCurrent`, and EGL swap-related calls. The exact-build callsite disassembly now attributes these paths to the native FilePickerManager code, not the Bedrock world renderer.

Evidence:

- `glFlush` at `0x135f58d8`, inside FDE `0x135f1668..0x135f632c`, whose nearest ELF symbol label is `Java_com_mojang_minecraftpe_FilePickerManager_nativeDirectoryPickResult`.
- The same path binds a framebuffer, conditionally calls `glFlush`, then calls `glReadPixels` and processes the pixel buffer.
- `eglCreateContext` at `0x135f9ee0` and `0x135fa080` is inside FDE `0x135f9cc4..0x135fa1d8`, also labeled as FilePickerManager code.
- `eglMakeCurrent` at `0x135f9c08` and the nearby EGL surface/context cleanup are in the same FilePickerManager path.
- The EGL swap helper callsites are also reached from FilePickerManager functions.

These calls are therefore a false lead for identifying Minecraft's main world-render thread. Do not use them as evidence that `RenderLevel` runs on that thread.

## What is established for RenderLevel

- RenderLevel candidate: `0x0ad69980`.
- It has two direct callsites at `0x092ad0d8` and `0x092ad168`, both in FDE `0x092acfac..0x092ad68c`.
- That caller function has one direct caller at `0x092ace70`, inside FDE `0x092acc8c..0x092acfa8`.
- The containing function makes indirect calls through an object/vtable-like pointer (including a dispatch slot around `[x21 + 0x18]`); the object owner and its relationship to the Android render thread are not yet established.

## pthread_create findings

- Six direct `pthread_create` callsites were found.
- Five pass static start-routine addresses; the sixth uses a function pointer passed dynamically through a wrapper.
- The inspected static start-routine bodies are application, network, or file-management work; none directly calls the RenderLevel path or the identified FilePickerManager EGL/GL code.
- The dynamic wrapper caller at `0x11b66d3c` is in a function that sets up sockets, binds/listens, and then starts the thread. This is a network listener path, not the world-render thread.

This does not prove that no other render-thread creation path exists; it only rules out these inspected pthread entries as the evidence needed to identify it.

## Next investigation

Trace the dispatch object and caller chain around `0x092acc8c`, including the relocation/table neighborhood containing references to `0x092acc8c` and `0x092acfac`. The current evidence does not justify a render hook or an in-game test.

## Checklist impact

- Render thread: still unconfirmed; EGL/GL false lead discarded.
- Safe insertion point: still unconfirmed.
- Tessellator/RenderMesh arguments: separate follow-up evidence exists; still incomplete.
- `lineThickness`: still unused.
- In-game 1.26.71.1 test: not performed.

No runtime C++ source, hook, function pointer, or compatibility gate was changed.
