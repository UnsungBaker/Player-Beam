# Exact-build Tessellator ABI recheck — 2026-12-24

Target binary:
- Release: `binary-test3`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

The two GitHub Actions inspections completed successfully against the exact target ELF:
- ABI scan run: https://github.com/UnsungBaker/Player-Beam/actions/runs/51581760521
- Caller scan run: https://github.com/UnsungBaker/Player-Beam/actions/runs/51581764360
- The associated build runs also completed successfully: 348 and 349.

## Tessellator candidates

### Begin — RVA 0x0a1ed7d0
- Has a containing FDE beginning exactly at the candidate address.
- The body reads and writes fields through x0, consistent with an object pointer.
- It consumes x2, x3, and x4 as integer arguments (saved into callee-saved registers and used in byte/word fields and count/capacity logic).
- Representative call sites pass x0 as an object, x2 values such as 1 or 2, x3 values such as 24 or 48, and x4 = 0.
- This corroborates the broad ABI shape `(object, x1, int, int, int)`, but does not establish the semantic type of x1 or the meaning/validity of every mode value.
- In particular, the project's use of mode 4 is NOT validated by these observations.

### Color — RVA 0x0a1edd84
- Has a containing FDE beginning exactly at the candidate address.
- Reads x0 as an object and consumes s0-s3 as four floating-point values.
- This strongly corroborates `(object, float, float, float, float)`.

### Vertex — RVA 0x0a1ee020
- Has a containing FDE beginning exactly at the candidate address.
- Reads/writes the object through x0 and consumes s0-s2 as floating-point coordinates.
- The body updates internal count/state and appends coordinate data; this strongly corroborates `(object, float, float, float)`.

These observations improve confidence in the argument-register layouts, but do not prove the correct render pass, thread, object lifetime, state prerequisites, or mode semantics.

## RenderMesh candidate — RVA 0x0ad31764

A strong matching caller was found at RVA 0x0ad904f0:
- Immediately beforehand, RVA 0x0ad904b4 calls the Vertex candidate with x0 = x21 and s0-s2 loaded from the caller's stack.
- The next call sets x0 = x20 and x1 = x21, preserving the context/Tessellator pairing.
- It sets x2 = x19 + 0x1090 (the address of a material-like field inside the object, not a value loaded from that field).
- It sets x3 = sp - 0x50 (a stack-backed temporary structure/buffer).
- It then calls 0x0ad31764.
- This strongly supports the candidate's identity as the render-mesh helper and the argument ordering `(context, tessellator, address-of-material-field, temporary-data)`.
- It also supports the project's practice of passing the material field address. The existing non-null check of the field contents is a separate guard; it does not change what is passed.

Remaining unknowns:
- Exact C++ type and ownership contract of x2.
- Exact layout, required initialization, size, and lifetime of x3. The caller's stack local does not by itself prove the project's 0x58-byte zero-initialized buffer is correct.
- Full helper/state prerequisites and whether this caller is in the world-render pass relevant to Player-Beam.
- The broad disassembly symbol annotation is not trustworthy for semantic naming in this stripped ELF; identify the candidate from behavior and callers, not that label.

## Consequences for Player-Beam

- Tessellator argument register layouts are strongly corroborated; do not yet mark the combined Tessellator/RenderMesh checklist item complete.
- RenderMesh argument order is now strongly supported, but the scratch-data contract remains open.
- Do not change hooks or open the compatibility gate based on this report.
- Do not apply `lineThickness` by guessing a width parameter.
- Render thread and safe insertion point remain unconfirmed.
- In-game testing on Minecraft 1.26.71.1 remains outstanding.

## Next investigation
Follow the helper calls inside 0x0ad31764 and inspect additional callers to identify the exact x3 data structure and its initialization contract. Then trace the world-rendering dispatch owner/thread and distinguish the two RenderLevel invocations before considering any drawing hook.


## RenderMesh follow-up — stack argument x3

A successful exact-build audit completed on 2026-12-24:
- Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/51586301603
- Artifact: https://github.com/UnsungBaker/Player-Beam/actions/runs/51586301603/artifacts/17767188665
- Exact target SHA-256 and Build ID were rechecked before disassembly.

The caller pattern is now clearer than the initial audit suggested. Across the inspected direct call sites (including 0x0ad904f0, 0x0adb5ac0, 0x0acfb18c, and 0x0acfb30c):
- x3 points to a stack-backed temporary structure.
- Each caller initializes a 32-bit field at x3 + 0x18 to zero before calling 0x0ad31764.
- Each caller reads that same 32-bit field at x3 + 0x18 after the call.
- In the 0x0ad904f0 caller, the corresponding instructions are `stur wzr, [x29, #-0x38]`, then `sub x3, x29, #0x50`, followed by a post-call load from `[x29, #-0x38]`. The offset difference is exactly +0x18.
- The other inspected callers show the same initialize/call/read pattern, using their own stack frames.

This strongly indicates that x3 is not simply a raw vertex byte array: at minimum, it is an output/result structure with a 32-bit status/result field at offset +0x18. The RenderMesh candidate forwards x3 into an internal helper, so the exact full structure contract still requires tracing that helper and any nested consumers. Do not assume that a zero-initialized 0x58-byte array is a valid substitute just because it is large enough to contain this field.

Updated confidence:
- x0/x1/x2/x3 argument ordering remains strongly supported.
- The exact meaning and full size/layout of x3 remain unresolved.
- Existing Player-Beam `meshData[0x58]{ }` is NOT validated and should not be treated as a correct ABI structure.
- No C++ runtime hook or compatibility gate was changed by this audit.


### Expanded direct-caller check

The completed report found 19 direct BL call sites to 0x0ad31764 in the exact target ELF. Eighteen caller windows explicitly show a local result field initialized before the call and read afterward; in these, the field is consistently at x3 + 0x18. The remaining call site passes x3 from x0 and needs its upstream pointer provenance traced separately.

Examples:
- 0x08ccb96c: x3 = sp + 0x8; zero at sp + 0x20; read sp + 0x20 after call.
- 0x08d43230: x3 = x29 - 0x80; zero at x29 - 0x68; read x29 - 0x68 after call.
- 0x0a08c478: x3 = sp + 0x40; zero/read at sp + 0x58.
- 0x0a097d28: x3 = sp + 0x1d8; zero/read at sp + 0x1f0.
- 0x0a099e8c: x3 = sp + 0x50; zero/read at sp + 0x68.
- 0x0acfb18c, 0x0acfb30c, 0x0ad904f0, and 0x0adb5ac0 show the same +0x18 relationship.

Inside the RenderMesh candidate, the original x3 is forwarded to an internal helper as x5. That helper then forwards the same pointer as x6 to another routine at 0x11747700. This gives a concrete next target for tracing the output structure's consumers/writers.

This is strong evidence that x3 is an output/result-parameter structure, with a 32-bit field at +0x18 used as a status/result. It still does not reveal the complete structure size or all other fields. The project's byte array should not be considered validated.
