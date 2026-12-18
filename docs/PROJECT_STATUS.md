# Player Beam — project status

Last consolidated: 2026-12-18  
Working branch: `prototype/player-boxes`  
Target: Minecraft Bedrock Android ARM64 1.26.71.1  
Target ELF Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`  
Target ELF SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

## Goal and intended behavior

Draw red (`#FF2020`) boxes around other player models, with a width of about 1.2 blocks. Through-wall rendering is out of scope for now. The mod must identify the local player reliably and must not draw a box around the local player.

## Confirmed completed work

- Levi mod manifest, config, icon, geometry helper, and packaging pipeline exist.
- ARM64 and ARMv7 `.levipack` packages compile in CI.
- Geometry and signature-scanner tests pass.
- The 1.26.71.1 compatibility regression test confirms the runtime gate stays closed.
- The supplied target ELF identity has been recorded and matched in the inspection workflow.
- Nearby-actor query investigation found a caller that iterates 16-byte records with an actor pointer at offset zero.
- A specific caller was shown to release the nearby-query result's first pointer through global C++ `operator delete(void*)`.
- These findings are documented in `NEARBY_ACTOR_RETURN_AUDIT_2026-12-18.md` and `nearby-result-cleanup-audit-1.26.71.1.md`.

## Known unresolved blockers

1. **Local-player identity:** the current tick snapshot can be overwritten by any player-like actor; no exact-build proof shows the callback is local-player-only. The candidate at RVA `0x90d801c` is not a verified getter and its signature crosses function boundaries.
2. **Callback ABI and dispatch:** the exact target tick/render callback prototypes and dispatch semantics remain unverified.
3. **Renderer ABI/layout:** actor classification, actor/AABB component layout, camera/renderer/material fields, tessellator/mesh submission, and hook trampoline behavior still need exact-build validation.
4. **Runtime gate:** the code still targets the older verified Build ID. Do not replace it with the 1.26.71.1 Build ID until the required contracts above are proven.

## Latest package result

Build workflow #228 passed:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50265249941

The artifact contains ARM64 and ARMv7 packages. The ARM64 native library SHA-256 is `291284aa3d8d566b8ca3e6a7f86c2302fcc4fd3876d948305090a015720c3adf`; ARMv7 is `943eeb9b5f749f0af418416a64acf393d1c0164268f89e3b0bca3c915703`. These native binaries are unchanged from the earlier audited package. Workflow #228 therefore confirms packaging/tests, not new runtime functionality.

## Rules for the next work

- Do not repeat package builds just to re-document unchanged code.
- Do not change runtime signatures, offsets, hook targets, callback types, or the Build ID gate based on byte-pattern matches alone.
- Next technical focus: exact-build static analysis to identify the client-instance object and trace a client-owned local-player accessor or independently prove a local-only callback.
- Only after that, validate the remaining renderer ABI and make a runtime code change.
- If a new investigation produces no new evidence, record that briefly and move to a different hypothesis rather than repeating the same audit.
- Keep the mod disabled for target 1.26.71.1 until compatibility is established.
