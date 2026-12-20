# Better Clouds 26.70 levipack binary audit — 2026-12-20

## Input artifact
- User-supplied file: `BetterClouds 26.70.levipack`
- Container entry: `libBetterCloudsNative.so`
- Manifest: `preload-native`, name `Better Clouds`, version `1.0.0`
- ELF: 64-bit little-endian AArch64 shared object, Android 28, NDK r28c
- ELF size: 1,302,040 bytes
- SHA-256: `0ddaa92da9f525750b8f7381b32ed358412fc91e266f14da431060f7b2d0b3bd`
- Embedded target string: `Loaded {} v{} (target: Minecraft Bedrock 26.70 arm64-v8a)`
- The inspected ELF did not expose a GNU Build ID in its note output.

## Render-related evidence from embedded strings
The native library contains diagnostics around these points:
- `before renderFrame` / `after renderFrame`
- `before renderMeshImmediately` / `after renderMeshImmediately`
- `after render hook call`
- `shared render entry: joining preloader hook chain`
- `pl::memory::hook failed for RenderEntitiesPass (0x{:x})`

It also contains optional-hook failure messages for `LevelRenderer::~LevelRenderer` and `LevelRenderer::onBlockChanged`, plus build-identity diagnostics including `Unsupported libminecraftpe build ID, refusing hooks`.

## Interpretation and limits
1. This is a native Bedrock mod, not just a resource pack. Its binary imports Levi's `pl::memory::hook` and `pl::memory::unhook` functions.
2. The explicit `RenderEntitiesPass` failure string proves the mod has a failure path for attempting that hook. It does **not** prove that the hook succeeded on any run, nor identify the exact target address or ABI.
3. The before/after strings show that the binary instruments or logs around `renderFrame` and `renderMeshImmediately`; strings alone do not prove which hook installation succeeded in the supplied build or the exact callback signatures.
4. Embedded target text identifies this build as intended for Bedrock 26.70 ARM64. It is not evidence that its offsets or hooks apply to the user's 1.26.71.1 binary.
5. The binary contains mixed legacy/status strings (including a success message naming Bedrock 26.60 and a failure message naming 26.70). Treat these as diagnostics, not as a trustworthy runtime report.
6. No addresses, signatures, object layouts, or callback types are copied into Player-Beam from this binary.

## Consequence for Player-Beam
- Keep the 1.26.71.1 Build ID gate closed.
- Do not switch Player-Beam to `RenderEntitiesPass` based on this artifact; this exact hook has an explicit failure path.
- `renderMeshImmediately` and `renderFrame` are candidates for further static investigation only, not validated insertion points.
- Continue by locating the actual call sites and caller context in the exact user-supplied 1.26.71.1 `libminecraftpe.so`, then prove render-thread ownership, argument ABI, and safe graphics-state lifetime before any hook is enabled.
- This is static binary inspection only; no in-game behavior was tested.
