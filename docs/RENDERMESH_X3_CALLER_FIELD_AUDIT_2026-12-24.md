# RenderMesh x3 Caller Field Audit (2026-12-24)

## Exact target
- Release: `binary-test3`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Source artifact: workflow run https://github.com/UnsungBaker/Player-Beam/actions/runs/51675110630
- Target RenderMesh candidate: `0x0ad31764`

## Caller-side evidence
The exact-build disassembly contains 19 direct BL references to `0x0ad31764`.

Representative callsites show a repeatable caller pattern:
1. Caller reserves a local data area and passes its address in x3.
2. A 32-bit word at x3+0x18 is initialized to zero immediately before the call.
3. After the call, the same 32-bit word is read and compared against -1.
4. When it is not -1, the caller uses it as an index into a function-pointer table and invokes the selected callback.

Examples:
- `0x8ccb96c`: x3 = sp+0x8; word at sp+0x20 is zeroed, then read after RenderMesh.
- `0x8ccbaa4`: same layout and post-call test.
- `0x8ccbc00`: same layout and post-call test.
- `0x8ccbd88`: same layout and post-call test.
- `0x8d43230`: x3 = x29-0x80; word at x29-0x68 (x3+0x18) is zeroed and read after the call.
- `0xad904f0`: x3 = x29-0x50; word at x29-0x38 (x3+0x18) is zeroed and read after the call.
- `0xadb5ac0`: same x3/x3+0x18 layout as the preceding example.
- `0xacfb18c` and `0xacfb30c`: x3 = sp+0x18; word at sp+0x30 (x3+0x18) is zeroed and read after the call.

This is strong evidence that x3 points to caller-owned temporary data containing a 32-bit field at +0x18 which participates in a post-call callback dispatch. It is not proof of the complete structure layout or of the field's semantic name.

## Cal​​lee-side evidence and limits
- RenderMesh candidate `0x0ad31764` forwards its incoming x3 through `0x11747590` as x5.
- `0x11747590` forwards that pointer in x6 to `0x11747700`.
- `0x11747700` reads a 32-bit value from [x6+0x18] and uses it in a dispatch/table lookup.
- No direct store to the caller's x3+0x18 field has been identified in this trace.
- The caller's initialization and post-call read show that the field is not simply an uninitialized output slot. It appears to be an in/out dispatch field, but that label remains an inference.
- The previous attribution of `0x1174474c` as a RenderMesh result writer remains withdrawn; it is a separate JNI/application-exit-info path.

## Runtime implications
Do not change the runtime RenderMesh call or replace `meshData[0x58]` with a guessed C++ structure based on this audit. The exact type, all fields, alignment, ownership, lifetime, and whether the callee or a nested callback mutates +0x18 remain unresolved.

## Status
- This narrows the x3 contract substantially: caller-owned temporary data, at least 0x1c bytes addressable, with a meaningful 32-bit field at +0x18 used for callback dispatch.
- It does not complete full RenderMesh ABI validation.
- No hook, function pointer, signature, compatibility gate, or runtime source was changed.
