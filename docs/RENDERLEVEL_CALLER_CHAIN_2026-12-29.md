# RenderLevel caller-chain audit — 2026-12-29

## Target identity

The read-only GitHub Actions audit downloaded the supplied `binary-test3/libminecraftpe.so` and verified:

- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- GNU Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

Workflow run: https://github.com/UnsungBaker/Player-Beam/actions/runs/52520635052

## Direct RenderLevel callers

The exact-build candidate at RVA `0x0ad69980` has two direct BL callsites:

- `0x92ad0d8`
- `0x92ad168`

Both callsites belong to the same FDE/function candidate:
`0x92acfac..0x92ad68c`.

The enclosing function sets x0, x1, and x2 from saved registers immediately before both calls. This is consistent with the previously observed three-pointer callback shape.

## Immediate caller above that function

The function candidate `0x92acfac` has one direct BL caller at `0x92ace70`, inside the function candidate:

- `0x92acc8c..0x92acfa8`

That caller prepares x0, x1, and x2 before calling `0x92acfac`. This gives a clearer static chain:

`0x92acc8c` → `0x92acfac` → `0x0ad69980`

The caller at `0x92acc8c` contains synchronization/guard handling and several indirect virtual calls, but the audit did not identify its own caller or establish that it is entered from a dedicated render thread. The current script follows only one direct-call ancestor level above the RenderLevel wrapper.

## Interpretation and limits

This is stronger evidence that RenderLevel is reached through a structured engine rendering path rather than an isolated arbitrary call. It is **not** proof of:

- the OS thread identity;
- the current EGL context or main world surface;
- callback object lifetime during unload;
- safe insertion point for custom drawing.

The nearby string scan includes Android window and FilePicker symbols, but string presence alone does not associate this call chain with the FilePicker or with the world surface.

No runtime code was changed and no drawing was enabled.

## Next audit

A separate read-only workflow, `.github/workflows/audit-renderlevel-ancestor-chain.yml`, has been added to recursively trace direct BL callers above `0x92acc8c` through up to four ancestor levels. Its output is required before making any stronger claim about the render loop or thread.

## Checklist

- Render thread: **unconfirmed**.
- Safe drawing point: **partially corroborated, not approved**.
- Tessellator / RenderMesh arguments: **partially validated**; the Tessellator mode 4 / 24-vertex substep remains confirmed, but RenderMesh fourth-argument layout and material-owner identity remain open.
- `lineThickness`: **not implemented**.
- Runtime test on Minecraft 1.26.71.1: **not performed**.
