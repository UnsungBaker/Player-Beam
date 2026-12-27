# Vulkan Presentation Path Audit — 2026-12-26

## Scope and exact binary

Audited the `libminecraftpe.so` from release `binary-test3`.

- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- Workflow run: https://github.com/UnsungBaker/Player-Beam/actions/runs/52025076779
- Artifact: `vulkan-present-path` (artifact ID `17942600308`)

The workflow completed successfully and verified the exact binary identity before analysis.

## Findings

No Vulkan instance/device/swapchain/presentation imports, relocations, or direct PLT callers were found for the audited Vulkan API set.

The binary does import and relocate the following presentation-related APIs:

- `eglCreateWindowSurface`
- `eglSwapBuffers`
- `eglMakeCurrent`
- `ANativeWindow_*`
- Swappy GL window functions

The direct `eglSwapBuffers` callers are:

- `0x135fb8b8`, FDE `0x135fb7dc..0x135fb898`
- `0x135fb9f8`, FDE `0x135fb9d8..0x135fbb04`

These remain in the same auxiliary EGL/Swappy code region previously attributed to the FilePickerManager path. The audit does not establish a separate main-world swap caller.

## Interpretation

This result supports continuing the EGL-side investigation rather than pursuing a Vulkan presentation hook for this exact binary. It does **not** establish that the observed EGL surface is the main world surface, nor does it identify the runtime render thread. Imports, relocations, and static callsites cannot prove runtime surface ownership.

A generic `eglSwapBuffers` hook or a non-null `eglGetCurrentContext()` check remains insufficient to distinguish the world surface from auxiliary surfaces.

## Checklist status

All items remain incomplete:

1. Confirm the correct render thread.
2. Find a safe point to draw boxes.
3. Fully validate Tessellator and RenderMesh arguments.
4. Apply `lineThickness`.
5. Test on Minecraft 1.26.71.1.

No runtime C++ hook, function pointer, signature gate, or render behavior was changed. No installable package was produced or recommended.

## Next investigation

Continue static tracing of the RenderLevel caller chain and the owner object/vtable around the existing RenderLevel helper. Seek a path from a known main-world render owner to the caller, and correlate it with lifecycle/thread setup. Do not infer thread ownership from the presence of EGL/Swappy imports alone. Revisit the auxiliary EGL callsites only if their owning Java/native path can be separated from FilePickerManager.
