# Rendering reference: VisualizerCosmetics 1.0.0

Source inspected: user-provided `VisualizerCosmetics_1.0.0_src.zip`.

This document records reusable architectural ideas only. It does not claim that VisualizerCosmetics is compatible with Player-Beam or that its game offsets can be reused.

## What it actually renders

VisualizerCosmetics is a native LeviLauncher Android mod that emits procedural 3D effects around the **local player**. Its shape set includes Cube, Octa, Ico, Tetra, Diamond and billboard Glow primitives. The renderer builds meshes and draws many instances with GLES 3.0 instanced rendering (`glDrawArraysInstanced`).

So yes: it creates 3D-looking models, but they are procedural GPU geometry, not imported Minecraft entity models or custom player skins. The source describes 236 cosmetic definitions; many combine one to three layers.

## Useful ideas for Player-Beam

- **GPU-side instancing:** send a compact per-instance record (position, scale, rotation, color/material) and draw repeated geometry in batches. A simple wireframe/edge box could use the same general batching idea, with its own mesh and depth behavior.
- **Keep geometry generation separate from drawing:** the cosmetic engine emits shape instances; the renderer owns shaders, buffers and draw calls. Player-Beam should similarly separate player/box data from the GLES drawing layer.
- **Capture and restore GL state:** the source has a dedicated state guard around injected rendering. This is important when adding our own draw calls to a game-owned GL context.
- **Render at a deliberate world-pass boundary:** the source observes GL camera uniforms/framebuffer changes and chooses an injection point before hand/HUD passes. This is a useful design reference, not a confirmed hook for our target build.
- **Fail closed on unknown game builds:** its game hook validates a list of instruction words before installing the hook. Player-Beam should retain this principle and must not use offsets from a different binary.

## Important limitations

1. **Different target build.** The inspected source documents Minecraft Bedrock **1.26.70.3 arm64**, Build ID `c49cfa3e05869104c8915406b8865945b9d9c8a7`. Player-Beam's supplied `binary-test3` is for **1.26.71.1** (Build ID `fe42af0577971740c92ff18cd32978ef4287d824`). Its hard-coded RVAs, object offsets and instruction signatures must not be copied into Player-Beam.
2. **Different player problem.** VisualizerCosmetics anchors effects to the local player and detects the local player's third-person position. It does not provide a demonstrated list/iterator of other network players. Player-Beam still needs a safe way to enumerate and validate other player actors.
3. **Different rendering goal.** Its renderer draws filled/transparent cosmetic primitives and glow effects. A red outline box around other players needs a deliberate depth-tested line/edge or thin-box implementation and must avoid drawing through walls unless that behavior is explicitly reintroduced.
4. **Device validation is absent.** The source's test report says its Android device/emulator tests were not run. Host tests and simulated GLES tests do not prove it works in a live LeviLauncher session.

## Licensing and reuse

The supplied source archive includes an MIT license. If code is copied or adapted, preserve the required copyright and license notice and record the exact files/changes. For now, this is an architecture reference; no source code has been copied into Player-Beam.

## Effect on the Player-Beam plan

- Reuse as design guidance: instanced mesh rendering, compact instance data, GL-state guard, explicit render-pass timing, and build-signature gates.
- Do not reuse: 1.26.70.3 game RVAs/offsets/signatures, local-player tracking as if it were multiplayer enumeration, or claims of on-device validation.
- Next technical blocker remains proving a safe source of **other player actors** and a verified render injection point for 1.26.71.1 before enabling native drawing.
