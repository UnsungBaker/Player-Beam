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

This candidate remains unresolved.
- It has an FDE beginning at the candidate address and receives values in x0-x3.
- Its body forwards/reorders these values and calls several helpers, including the separate candidate at 0x0a1efd2c.
- The inspected call-site report does not establish that this is the engine's RenderMesh entry point or prove the current C++ prototype `(screenContext, tessellator, material, meshData)`.
- The broad disassembly symbol annotation is not trustworthy for semantic naming in this stripped ELF; the candidate must be identified from behavior and callers, not from that label.
- The current material-pointer handling and raw `meshData[0x58]` therefore remain unvalidated.

## Consequences for Player-Beam

- Do not change hooks or open the compatibility gate based on this report.
- Do not claim the Tessellator/RenderMesh checklist item complete yet.
- Do not apply `lineThickness` by guessing a width parameter.
- Render thread and safe insertion point remain unconfirmed.
- In-game testing on Minecraft 1.26.71.1 remains outstanding.

## Next investigation
Trace callers of the Begin/Color/Vertex candidates to isolate a world-rendering caller that also invokes the RenderMesh candidate, then follow the candidate's argument provenance and helper contracts. Separately identify the render dispatch owner/thread and distinguish the two RenderLevel invocations before considering any drawing hook.
