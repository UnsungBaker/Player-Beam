# Runtime source audit — 2026-12-18

## CI result

The package workflow for commit `d36c95a006abe4a0bb5e8f143af78434d3482f12`
completed successfully as workflow #208:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50191083410

The single build job passed geometry tests, signature-scanner tests, the
closed 1.26.71.1 runtime-gate regression test, Android SDK/build-tools setup,
package compilation, and artifact upload. The uploaded `player-beam` artifact
is ID `17179112646`, size 471,450 bytes, SHA-256
`323e4e8bf3625a7494cb594fea34592e7511d296115df4615fccda6fe9323047`.

This is a compile/test/package result only. It does not prove target runtime
compatibility or authorize installation/testing in Minecraft 1.26.71.1.

## Source-level tick snapshot finding

A fresh read of `src/mod/WorldRenderer.cpp` confirms that `tickDetour`
calls the original callback and then, whenever its argument passes
`g_actorIsPlayer`, reads that actor's state-vector position and overwrites
the single global `g_player` snapshot.

There is no comparison against a separately established local-player pointer,
no client-instance ownership check, and no proof that this callback is
dispatched only for the local player. If the callback is invoked for multiple
player actors, the snapshot can be replaced by whichever actor ran most
recently. The renderer then uses that snapshot actor as the origin for its
nearby-actor query and skips that same actor while drawing. Consequently,
the current logic cannot be considered local-player-safe for the 1.26.71.1
target.

This is a source-level control-flow finding, not proof of the target callback's
actual dispatch behavior. The exact target `NormalTick` identity and callback
prototype remain unapproved. Do not fix this by assuming callback order or
choosing the first player encountered; first establish a reliable
client-owned local-player reference or an independently verified local-only
callback contract.

## Additional blockers confirmed in source

The current renderer still uses the legacy signature set and the legacy
Build ID gate. The 1.26.71.1 fingerprints remain research-only. The renderer
also assumes unverified target contracts for nearby-actor container return
and deallocation, player classification, actor component/AABB pointers,
renderer/camera/material fields, tessellator methods, mesh submission, and
hook trampoline behavior.

No runtime code, signatures, offsets, hook targets, or Build ID gate were
changed in this audit. Keep the 1.26.71.1 gate closed and hooks disabled until
these contracts are established from the exact target ELF.
