# Tessellator ABI Recheck Note — 2026-12-21

Target:
- Minecraft Bedrock 1.26.71.1 ARM64
- ELF Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Source release: `binary-test3`

## What the completed inspection established

GitHub Actions run #90 completed successfully and verified the exact target ELF identity. Its new `tessellator-candidate-recheck.txt` output is not valid evidence for FDE absence or zero direct calls: the Python raw regular expressions in that workflow step were double-escaped. They searched for literal backslashes rather than whitespace / regex tokens.

Therefore:
- Do not interpret the recheck's "No containing FDE found" as proof that a candidate lacks unwind metadata.
- Do not interpret its "0 direct branch references" as proof that there are no callers.
- The earlier FDE-bounded disassembly in `focused-function-followup.txt` remains the evidence to review for the candidates already covered there.

## Candidate interpretation retained

- `0x0a1ed7d0`: not validated as TessellatorBegin; discard as an unproven semantic match.
- `0x0a1edd84`: color-setter-like behavior (float channels converted and packed into a 32-bit value stored at object offset `+0x1b0`), but still not fully confirmed.
- `0x0a1ee020`: large function; TessellatorVertex identity and ABI remain unconfirmed.
- `0x0ad31764`: RenderMesh-like candidate. It calls `0x0a1efd2c` after preparing arguments resembling a begin/setup operation, but the target's semantic identity and prototype remain unproven.
- `0x0a1efd2c`: new lead only. Do not wire it into runtime until corrected FDE and call-site inspection corroborates its role and ABI.

## Corrective action

A separate workflow, `.github/workflows/inspect-tessellator-abi.yml`, was added in commit `2f8d2cb7e9566dd555a6fac4374edab315ac4efa`. It uses corrected regular expressions and rechecks FDE containment and direct BL/B references against the exact ELF hash and Build ID.

At the time this note was written, no Actions run was returned for that new workflow commit. Its corrected report is therefore pending; no result is claimed.

## Safety decision

No runtime hook, function pointer prototype, compatibility gate, draw path, or line-width implementation is changed by this investigation. Keep the 1.26.71.1 compatibility gate closed until:
1. render-thread execution is proven,
2. a safe draw insertion point and render-state contract are proven,
3. Tessellator and RenderMesh argument contracts are validated,
4. lineThickness has a verified implementation,
5. an actual in-game test is completed.
