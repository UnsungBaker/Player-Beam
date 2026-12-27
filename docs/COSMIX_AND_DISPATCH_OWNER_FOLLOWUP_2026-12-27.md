# Cosmix reference and dispatch-owner follow-up — 2026-12-27

## Scope and exact inputs

This is a static-reference audit only. No Player-Beam runtime code was changed and no package was installed or tested in Minecraft.

- Target Bedrock ELF: release `binary-test3`
- Target SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Target Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- Reference package: `ReachVisualization 1.5.16`
- Reference package: `Cosmix 1.1.2`

## Reference package findings

### ReachVisualization 1.5.16

The ARM64 native library imports `eglGetCurrentContext`, resolves `eglSwapBuffers` dynamically, and uses the Levi preloader hook/unhook API. This corroborates the previously inspected generic EGL pre-swap callback architecture.

It does not establish that a callback is exclusive to the Minecraft world surface or that it executes on the desired world-render thread. The existence of a current EGL context is not a world-surface identity check.

### Cosmix 1.1.2

The ARM64 native library imports the Levi preloader hook/unhook API and does not import EGL or GLES entry points. Its embedded diagnostics and labels explicitly reference:

- `renderLevel` and `DebugRenderer::renderEnd`;
- `Tessellator::begin/color/vertex` and a Tessellator getter;
- `render mesh` and a material-list path;
- world-render readiness gated on stable local ticks and frames;
- diagnostics for ambiguous `renderLevel` matches, failed world-mesh hooks, missing world mappings, and camera/tessellator validation.

This is useful evidence that a Bedrock-native render hook with explicit world-readiness and argument validation is a viable architecture for this class of mod. It is not proof that Cosmix's internal addresses, signatures, callback ABI, or object layouts match Player-Beam's target build. No function addresses or hook code were copied from the stripped Cosmix binary.

## Exact dispatch-slot audit

Workflow run: https://github.com/UnsungBaker/Player-Beam/actions/runs/52098118488

The workflow verified the exact target SHA-256 and Build ID, then scanned 81,940,948 executable instructions.

Results:
- 24 ADRP instructions referenced page `0x13bc8000`.
- Four ADRP+ADD materializations were found in the wider page neighborhood.
- Two code locations, `0x0a4f5770` and `0x0a4f7624`, materialize `0x13bc81f0` and store that pointer at object offset zero (`str x8, [x19]` / `str x8, [x0]`).
- These are constructor-like vptr/table-base stores. They strengthen the hypothesis that `0x13bc81f0` is the base of an object dispatch structure.
- The candidate slot `0x13bc82b8` is +0xc8 from that base and remains associated with candidate target `0x0a4f8d0c` by the previously observed relative relocation.

Limits:
- The scan did not find an exact code materialization of `0x13bc82b8`.
- The base-pointer stores do not identify the owning class, prove the structure is a C++ vtable rather than another dispatch structure, or show which object/call site selects entry +0xc8.
- This does not establish the render thread, callback phase, or a safe insertion point.

Artifact: workflow run #1, artifact `exact-dispatch-slot`.

## Follow-up scan added

A broader audit workflow was added to dump all instruction windows that reference page `0x13bc8000` and the relocation entries surrounding the candidate table:

- Workflow source: `.github/workflows/audit-dispatch-owner-dataflow.yml`
- Commit: `11e6d11d13687686d4e968831264cf30eed70488`
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/52098298744

This workflow must verify the same exact target identity before analyzing the binary. Its output is pending at the time of this report.

## Decision and checklist

No runtime hook or source change is justified yet. The exact-build compatibility gate remains closed.

- Render thread: unconfirmed.
- Safe world-render insertion point: unconfirmed.
- Tessellator and RenderMesh argument contracts: incomplete; in particular, the RenderMesh x3 payload remains unproven.
- `lineThickness`: not implemented.
- Minecraft 1.26.71.1 in-game test: not performed.

The next step is to inspect the full page-reference windows and relocation entries, then correlate the candidate dispatch structure with constructor/type information and exact indirect-call dataflow. Continue to avoid changing runtime C++ until ownership, thread, callback phase, and payload contracts are proven.
