# EntityOutline Reference Audit — 2026-12-27

## Source inspected

- Repository: https://github.com/fangkuaichaoge/EntityOutline
- Release tag: `v1.11.0`
- Release display name: `v1.11.1`
- Asset: `EntityOutline-1.11.1.levipack`
- Asset size: 167,735 bytes
- SHA-256 published by GitHub: `a6b3674e8589f2fcae133c3971939c6645a36ddf5a6b5bbe32115f010766b180`
- Release notes state the author's tested range was 26.40–26.52. The user reports that the supplied EntityOutline mod also works on Minecraft 1.26.71.1; record this as user-observed compatibility evidence, not an independently reproduced test.
- Repository contains README files only; no source code is published in the repository. The release asset is a compiled package and was not unpacked/inspected in this audit.

## Confirmed behavior from README

EntityOutline describes itself as an Android ARM64 Bedrock native mod that draws cartoon outlines around entities and models, with optional glow.

Documented controls:
- Master switch for outlining all models.
- Outline Width (at 1 block), default 0.20, range 0.05–16.0.
- Face Grow (in-plane), default 1.0, range 0–4.
- Normal Push (per-face), default 0.0, range 0–1.
- Optional additive glow with spread, layers, and brightness.
- Config stored in `<mod dir>/config/entityoutline.json`.

The README explains width as a ratio relative to model extent, not a pixel count. It recommends increasing Face Grow to close corner gaps and using Normal Push for models whose parts lie close to the center.

The README also states that each outlined draw runs twice; enabling glow adds further passes (`layers + 1`). This is a performance cost and suggests a multi-pass model-outline technique, but the exact implementation is not disclosed.

## Relevance to Player-Beam

1. **Strong conceptual reference for entity/model outline rendering.** This is closer to the desired visual result than drawing a simple world-space wireframe box.
2. **Not a direct implementation reference yet.** No source is published in the repository, and the compiled `.levipack` was not unpacked or disassembled here. No hook address, render callback, thread, ABI, or Bedrock function signature can be attributed to it.
3. **Different geometry and thickness semantics.** EntityOutline's width is a model-relative outline expansion ratio, not equivalent to Player-Beam's `lineThickness` setting. It cannot be copied as a direct line-width solution.
4. **Performance needs care.** The documented double draw and optional extra glow passes may be expensive on Android. Player-Beam should not copy the multipass approach without measuring cost.
5. **Version compatibility is unproven.** The release notes mention testing only 26.40–26.52. The target binary for Player-Beam is Minecraft 1.26.71.1 (Build ID `fe42af0577971740c92ff18cd32978ef4287d824`); no compatibility claim should be made.

## Consequence for current investigation

Use EntityOutline as a **behavioral/design reference only**:
- Model-relative expansion and face-normal push are useful concepts if Player-Beam later moves from wireframe boxes to model silhouettes.
- Its existence does not confirm the correct render thread or safe insertion point.
- It does not validate the current Tessellator or RenderMesh argument contracts.
- It does not implement Player-Beam's `lineThickness` semantics.
- Do not change the runtime hook or recommend installing this build for the target version based on the README alone.

## Checklist status

- Confirm correct render thread: NOT COMPLETE.
- Find safe box-drawing insertion point: NOT COMPLETE.
- Fully validate Tessellator and RenderMesh arguments: NOT COMPLETE.
- Apply `lineThickness`: NOT COMPLETE.
- Test Player-Beam in Minecraft 1.26.71.1: NOT COMPLETE. (The user reports EntityOutline itself works on this version.)
