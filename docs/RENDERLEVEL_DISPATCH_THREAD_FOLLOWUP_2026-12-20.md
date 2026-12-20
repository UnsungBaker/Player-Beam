# RenderLevel dispatch-chain follow-up — 2026-12-20

## Scope

Follow-up static inspection of the supplied Minecraft Bedrock 1.26.71.1
ARM64 ELF (Build ID
`fe42af0577971740c92ff18cd32978ef4287d824`). This does not execute the
game and cannot identify a live Android thread by itself.

## Additional caller-chain evidence

The RenderLevel candidate at RVA `0x0ad69980` has two direct call sites
inside the same caller function range `0x092acfac..0x092ad68c`:

- `0x092ad0d8`
- `0x092ad168`

The caller is reached from `0x092ace70`, inside the preceding function
range `0x092acc8c..0x092acfa8`. The preceding function passes three
register values (x0, x1, x2) to the RenderLevel caller. Inside the caller,
the two RenderLevel calls use the same saved values (x22, x19, x24) for
x0, x1, and x2.

The caller also performs several indirect virtual calls through an object
reached from `[x21 + 0x18]`. This is evidence of an object-oriented
orchestrator around the render call, but the object type and its ownership
are not established.

## Thread and pass conclusion

This additional chain does not prove:

- that the outer object is a ClientInstance, MinecraftGame, or a renderer;
- that the caller is invoked on the Android render thread;
- that both RenderLevel call sites run on the same thread;
- that the calls occur at a safe opaque/translucent or entity-render pass
  boundary;
- that hooking RenderLevel after the original call preserves the required
  render state.

The binary contains nearby RTTI/source-path strings for
`ClientInstance`, `MinecraftGame::updateGraphics`, and
`LevelRendererCamera::render`, but those strings alone do not link this
specific caller chain to those methods. No thread identity can be inferred
from TLS stack-canary accesses.

The current exact-target analysis therefore still cannot approve the
RenderLevel detour or identify a safe overlay insertion point.

## Checklist impact

- Render thread: **not confirmed**.
- Safe draw insertion point: **not confirmed**.
- Tessellator/RenderMesh: source calling convention matches BedrockTools,
  but exact-target runtime contract remains unconfirmed.
- Line thickness: still not implemented; the reference line path has no
  verified width parameter.
- In-game test: not performed.

## Decision

Keep the 1.26.71.1 compatibility gate closed. Do not wire the research-only
signature profile into runtime and do not install the renderer hooks.
The next useful evidence would be an exact mapping from the outer caller
object to a known game/render owner, plus a proven render-thread/pass
contract from its dispatch path or an authoritative runtime callback API.
