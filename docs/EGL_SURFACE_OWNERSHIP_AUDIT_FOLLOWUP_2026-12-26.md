# EGL Surface Ownership Audit — Exact Build Follow-up (2026-12-26)

Target binary:
- Release: `binary-test3`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

Workflow:
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/51934245618
- Build verification: https://github.com/UnsungBaker/Player-Beam/actions/runs/51934245420
- Commit: `a1ca74a674e696529c5b93cf9f4511371021c115`

## Findings

The exact ELF download passed both SHA-256 and Build ID checks.

Relevant dynamic imports include:
- `eglCreateContext`
- `eglDestroyContext`
- `eglCreateWindowSurface`
- `eglSwapBuffers`
- `eglDestroySurface`
- `eglMakeCurrent`
- `ANativeWindow_fromSurface`, acquire/release, and setBuffersGeometry
- Swappy's `JavaChoreographerThread`, `SwappyGL::setWindow`, and related symbols

The direct callsites found for EGL context/surface APIs cluster in FDE ranges around:
- `0x135f9bxx–0x135f9cxx`
- `0x135fa0xx–0x135fa4xx`
- `0x135fb6xx–0x135fb9xx`

In particular, `eglSwapBuffers` has two direct callers:
- `0x135fb8b8`, FDE `0x135fb7dc..0x135fb898`
- `0x135fb9f8`, FDE `0x135fb9d8..0x135fbb04`

These addresses overlap the previously identified FilePickerManager auxiliary EGL/Swappy path. The audit does not establish a separate main-world swap caller or identify the world surface.

## Interpretation

- Import presence, strings, relocations, and static callsites prove that EGL/Swappy APIs are present, but do not prove runtime surface ownership.
- A generic `eglSwapBuffers` hook or a non-null `eglGetCurrentContext()` check is insufficient to distinguish the Bedrock world surface from FilePicker or other auxiliary surfaces.
- No render-thread identity has been established.
- No hook or runtime rendering change is justified by this result.

## Checklist impact

All user checklist items remain incomplete:
1. Render thread: not confirmed.
2. Safe draw insertion point: not established.
3. Tessellator and RenderMesh arguments: partially reverse-engineered, but not fully validated.
4. `lineThickness`: not implemented.
5. Minecraft 1.26.71.1 runtime test: not performed.

## Next investigation

Trace the owner functions and their JNI/native-window inputs around the EGL callsites, then compare them against the Bedrock world-render path. Require a positive ownership discriminator before considering a pre-swap callback. Keep runtime hooks and test packages disabled until the exact target path and RenderMesh payload contract are validated.
