# RenderLevel Nearby Object-Owner Audit — 2026-12-27

Target: Minecraft Bedrock Android ARM64 1.26.71.1 `libminecraftpe.so`
Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

Workflow run: https://github.com/UnsungBaker/Player-Beam/actions/runs/52122571696
Artifact: `renderlevel-nearby-object-owner` (17980773239)
Workflow commit: `2051ebbc2fd765b4bf9dde7eb1808e7cddd6d50f`

## Important correction: 0x0ad6984c is an accessor

The function at RVA `0x0ad6984c` is only two instructions:

```asm
ldr x0, [x0, #0x440]
ret
```

It returns the pointer stored at offset `+0x440` from its input object. It is not itself a rendering callback or a renderer function. Previous notes described it as a nearby helper returning an object; this report clarifies that the operation is specifically a field accessor.

At `0x092ace88..0x092ace98`, the caller:
- passes `x22` to this accessor;
- receives `x22->field_0x440`;
- loads that object's vtable;
- dispatches the virtual slot at byte offset `+0xC8`.

This confirms the receiver of the virtual call is the subobject/pointer stored at `x22 + 0x440`. It does not identify its C++ type, virtual method meaning, or execution thread.

## RenderLevel-like function and caller chain

The candidate function at `0x0ad69980` has an FDE spanning `0x0ad69980..0x0ad6a294`. The workflow found two direct calls, both in the same caller function at `0x092ad0d8` and `0x092ad168`.

At both callsites, arguments are prepared as:
- `x0 = x22`
- `x1 = x19`
- `x2 = x24`

Within `0x0ad69980`, the function saves incoming `x0` in `x19`, then reads:
- `[x19 + 0x3D8]` and dispatches a virtual method at vtable offset `+0x1D0`;
- `[x19 + 0x440]`, then reads several float fields from that pointed object (offsets `+0x61C` through `+0x630`, and `+0x5A8` later).

This is a concrete object-layout/dataflow relationship, but it still does not identify the owner class or prove that the function is called on the main world-render thread.

## Wrapper and registration/dispatch uncertainty

Function `0x092acc8c` has no direct BL callers in the scanned binary. Its only observed direct BL caller relationship in this chain is that it directly calls `0x092acfac` at `0x092ace70`. The latter calls `0x0ad69980` twice in separate branches.

The wrapper at `0x092acc8c` uses an object passed in `x0`, retains `x1` and `x2`, and makes virtual calls through fields at offsets `+0x180` and `+0x18`. The lack of direct callers means its entry may be indirect or otherwise established outside the direct-BL call graph. This audit does not resolve that dispatch source.

## What this establishes / does not establish

Established:
- Exact target ELF identity was verified by the workflow.
- `0x0ad6984c` is an accessor for offset `+0x440`.
- The virtual call at `0x092ace98` receives the object stored at `x22 + 0x440` and uses vtable byte offset `+0xC8`.
- `0x0ad69980` has two callsites in `0x092acfac`, with the same x0/x1/x2 argument provenance.

Not established:
- The C++ types or semantic names of these objects/methods.
- Whether this path executes on the main render thread, a worker thread, or more than one thread.
- Whether the `+0xC8` virtual call or `0x0ad69980` is a safe insertion point for custom drawing.
- A safe Tessellator/RenderMesh invocation contract.
- Any validated `lineThickness` implementation.

## Next investigation

Trace the source of the indirect entry into `0x092acc8c` and the owner/registration of its callback or dispatch object. Correlate that with thread creation/dispatch and the main world frame lifecycle before considering a hook. Keep the exact-build gate closed and do not install a test package yet.
