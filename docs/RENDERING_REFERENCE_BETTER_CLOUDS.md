# Better Clouds rendering architecture notes

Reference reviewed: [Qendolin/better-clouds](https://github.com/Qendolin/better-clouds), branch `development`, inspected source files:
- `LevelRendererMixin.java`
- `CloudRendererMixin.java`
- `CloudRenderCoordinator.java`
- `rendering/CloudRenderer.java`

## Useful architectural ideas

1. **Separate render scheduling from drawing.** The coordinator prepares state and schedules a render callback; the renderer performs the actual drawing later in the appropriate pass.
2. **Use explicit render-pass timing.** The LevelRenderer integration chooses a point after opaque geometry and before transparency, with fallback paths for alternate passes. This avoids drawing at an arbitrary point in the frame.
3. **Capture frame state once.** Camera position, frustum, matrices, and timing are captured before preparation and reused by the renderer.
4. **Replace vanilla output deliberately.** The mixins suppress the vanilla cloud path only when the replacement renderer reports that it can handle the frame.
5. **Fail closed and clean up.** Rendering exceptions disable the renderer and release resources rather than leaving a partially active path.

## Limits for Player-Beam

Better Clouds is a Java/Fabric-style mod using Mixin injection against Minecraft Java classes. Player-Beam is a native ARM64 mod for Bedrock through LeviLauncher. Its Java mixin classes, method names, and injection points are not reusable as Bedrock hooks.

The transferable part is the design discipline: identify a proven render callback, gather player/camera state in a stable phase, queue or draw the box in the correct render pass, and disable the feature if required state or compatibility checks fail.

## Current evidence boundary

The supplied Bedrock binary is still identified by SHA-256 `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329` and Build ID `fe42af0577971740c92ff18cd32978ef4287d824`. Static candidate addresses are not confirmed hooks. No render callback, player enumeration path, ABI, or object layout is considered validated by these Better Clouds notes.

## Source-level verification (2026-12-20)

The current Better Clouds development source was re-opened at:
- LevelRendererMixin.java;
- CloudRendererMixin.java;
- CloudRenderCoordinator.java.

The source confirms that it captures camera/frustum state at the beginning of the level render, prepares the replacement before the main pass, and schedules the actual draw through a callback that receives the selected RenderPass. For classic transparency it draws at the head of the transparency stage (after opaque geometry and before transparency); it has fallback paths after transparency/outline for other configurations. It suppresses vanilla clouds only when its replacement path reports that it can handle the frame. The coordinator catches render exceptions, closes the renderer, and disables the replacement path.

This makes the relevant comparison more specific: Player-Beam's current renderDetour invokes the original render function and then calls drawPlayerBoxes after it returns. That is not equivalent to Better Clouds' pass-aware scheduling and does not yet prove that the box is drawn while the intended depth buffer/render target is active. The next renderer investigation must identify a Bedrock pass boundary or a safe callback within the existing world pass before drawing. Do not copy Better Clouds' Java mixins or class names; only its render-phase discipline and fail-closed approach transfer.
