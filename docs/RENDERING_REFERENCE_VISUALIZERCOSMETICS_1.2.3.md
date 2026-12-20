# VisualizerCosmetics 1.2.3 — rendering reference for Player-Beam

Date: 2026-12-20  
Source inspected: user-provided `VisualizerCosmetics_1.2.3_src.zip`.

## Scope and compatibility

The supplied source identifies itself as VisualizerCosmetics 1.2.3, an ARM64 LeviLauncher native mod. Its `release.json` names Minecraft 1.26.70.3 as the target build; `docs/COMPATIBILITY.md` identifies the supplied game binary with SHA-256 `0ce861be6f1cee8b7d401c858bdbe5c76b0a35c72f1186d2e794e6c4b5cbae3d` and GNU Build ID `c49cfa3e05869104c8915406b8865945b9d9c8a7`.

Player-Beam currently investigates Minecraft 1.26.71.1, whose supplied binary is Build ID `fe42af0577971740c92ff18cd32978ef4287d824` and SHA-256 `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`. These identities differ. Therefore none of VisualizerCosmetics' game RVAs, object offsets, hook signatures, or layout assumptions are transferable to Player-Beam without fresh verification against 1.26.71.1.

The source is MIT-licensed (copyright 2026 VisualizerCosmetics Contributors). If substantial code is ever adapted, retain the required copyright and license notice.

## Useful architecture and rendering techniques

The 1.2.3 source provides a substantially developed GLES 3.0 rendering pipeline:

- `AndroidGlHooks.cpp` observes GL/EGL calls including `glUseProgram`, `glUniformMatrix4fv`, `glBindFramebuffer`, `glViewport`, `glLinkProgram`, `eglSwapBuffers`, and `glClear`.
- `GlInterceptor.cpp` classifies shader programs by active uniforms, records perspective view-projection matrices, tracks framebuffer/viewport state, and determines when the world pass is ending.
- It gathers non-terrain entity transform samples from `u_model` and `u_modelViewProj` uploads (bounded to 768 samples per frame).
- `CosmeticRenderer.cpp` uses GLES instanced drawing (`glDrawArraysInstanced`) and per-instance transform/color data.
- The architecture includes explicit GL state preservation, bounded frame data, and fallback render injection modes.
- `GameHooks.cpp` verifies the expected game Build ID and a set of code words before installing its game-camera hook. This fail-closed compatibility pattern is useful, but its 1.26.70.3 addresses and checks are not valid evidence for 1.26.71.1.

## Important limitation: local-player anchor is not multiplayer enumeration

The source's `PlayerTracker.cpp` uses the game-memory snapshot when available to anchor cosmetics to the local player. Its fallback scans the collected GL entity transforms and selects the best candidate close to the camera's centre ray, with distance and lateral thresholds plus hysteresis. That is a local-player / first-person-versus-third-person tracking strategy.

The interceptor's entity samples are generic non-terrain model-matrix uploads. They are not, by themselves, a verified list of remote player actors. The code inspected does not establish a reliable way to enumerate all other players or distinguish player models from mobs and other rendered entities. Thus this project does not solve Player-Beam's central multiplayer actor-identification problem.

## Validation claims and limits

The included compatibility and test documents report host tests, a Mesa GLES simulation, GUI tests, Android ARM64 compilation/linking, and packaging audits. They explicitly state that live on-device validation in LeviLauncher and Minecraft 1.26.70.3 was not executed. These test claims should be treated as source-reported, not independently reproduced in this review.

## Consequences for Player-Beam

1. Reuse the architectural ideas, not the game-specific addresses: isolate game-state acquisition, GL observation, frame snapshots, and drawing.
2. A GL-side candidate list could potentially provide transforms for rendered entities, but Player-Beam still needs a separately verified player discriminator and safe lifetime/thread model.
3. Preserve the fail-closed rule: no native game hook or rendering path should be enabled from a signature match alone.
4. Continue exact-build analysis against 1.26.71.1. The supplied 1.26.70.3 source cannot validate any of our current candidate RVAs or ABIs.

## Files examined

- `README.md`
- `release.json`
- `docs/COMPATIBILITY.md`
- `docs/ARCHITECTURE.md`
- `docs/TEST_REPORT.md`
- `src/platform/GameHooks.cpp`
- `src/platform/AndroidGlHooks.cpp`
- `src/render/GlInterceptor.cpp`
- `src/render/GlInterceptor.hpp`
- `src/render/PlayerTracker.cpp`
- `src/render/CosmeticRenderer.cpp`
