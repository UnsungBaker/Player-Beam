# ActorIsPlayer caller audit — 2026-12-20

## Input and build identity

This audit uses the ELF inspection artifact from GitHub Actions run [50619493707](https://github.com/UnsungBaker/Player-Beam/actions/runs/50619493707), commit `52bbad23688736e6cbd59e8b8a4d2c925b9a40bc`.

The workflow downloaded the repository's `binary-test3/libminecraftpe.so` and checked its SHA-256 and Build ID against the pinned target profile:
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

This proves which supplied file was inspected; it does not prove that the file is byte-identical to the currently installed game library unless a fresh extraction from the device is compared.

## New result: caller FDE mapping works

The repaired parser successfully read **821,484 unwind FDE ranges** from the ELF. It mapped all **71 direct BL references** to the candidate address `0x0f5909e0` into containing FDE ranges. This replaces the earlier failed result where zero ranges were parsed.

The eight representative caller windows were disassembled to keep the workflow bounded. They show varied contexts and object sources; the call sites are not enough to assign one common higher-level purpose to every caller. Some examples pass values held in `x19`, `x20`, `x24`, or `x4` as `x0`, then branch on the returned boolean in `w0`.

**Interpretation boundary:** this supports that `0x0f5909e0` is a frequently called boolean-like candidate. It does not independently prove the semantic identity “ActorIsPlayer”, its full ABI, or that it is a safe hook point. The remaining 63 call sites have addresses in the complete call-site list but were not individually disassembled in this bounded run.

## Local-player candidate

The candidate `ClientInstanceGetLocalPlayer` at `0x090d801c` still has **zero direct BL references** in the static scan. Its disassembly looks code-like and includes indirect virtual calls nearby, so the lack of direct calls does not rule out indirect dispatch. However, the candidate's identity and ABI remain unproven.

## Render-path status

The render-level relocation-slot scan remains deferred because a full-binary disassembly pass exceeded the inspection window. The artifact still contains the prior caller/xref evidence, but no exact read of the suspected relocation slots was confirmed. The relocation cluster must not be labeled a vtable or used as a hook target on that basis alone.

## Better Clouds reference

The separate [Better Clouds architecture note](RENDERING_REFERENCE_BETTER_CLOUDS.md) records the transferable design patterns: separate scheduling from drawing, choose an explicit render-pass boundary, capture frame state once, replace vanilla output only when the replacement renderer is ready, and fail closed on errors.

Better Clouds is a Java/Fabric mixin project. Its classes and injection points do not provide Bedrock native hook addresses.

## Next safe steps

1. Inspect selected caller groups around the most promising actor-list/nearby-actor paths, not all 71 call sites indiscriminately.
2. Verify whether the candidate's boolean result and input object semantics really match an actor-is-player predicate.
3. Find a proven source of other player actors and validate object lifetime/thread requirements.
4. Resolve a verified render callback and ABI for the exact 1.26.71.1 binary.
5. Keep the native runtime gate closed until all compatibility checks pass.

No player-box rendering hook is validated by this audit, and no installable native library is produced.
