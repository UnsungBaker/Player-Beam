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


## Follow-up package audit — workflow #209

The documentation commit `9f6340869bdcc1ed500f0885a5492d6ec5c8d59e`
also completed workflow #209 successfully:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50192350505

All nine active steps passed, including geometry tests, signature scanner tests,
the closed 1.26.71.1 runtime-gate regression test, Android toolchain setup,
both ABI package builds, and artifact upload. Release publishing was skipped
because this was a branch push, not a version tag.

Artifact `player-beam` is ID `17180661202`, 471,502 bytes,
SHA-256 `7ee073e2aa1a08d6e65294e02f7abb521f9c5facc5ab771396b31f27cb734476`.

The ZIP was downloaded and inspected. It contains both ARM64 and ARMv7
`.levipack` packages. The ARM64 package contains a 934,360-byte
`libplayer_beam.so` with SHA-256
`291284aa3d8d566b8ca3e6a7f86c2302fcc4fd3876d948305090a015720c3adf`;
the ARMv7 library is 505,328 bytes. Both packages retain the expected
defaults: disabled, red `#FF2020`, and box width 1.2.

This confirms package contents and reproducible ARM64 library identity with
the prior audited build. It does not establish that the hooks or renderer are
safe or compatible with the supplied Minecraft 1.26.71.1 binary. Runtime
compatibility remains blocked by the unverified target ABI and local-player
identity described above.


## Follow-up package audit — workflow #210

The documentation commit `4a8d54a36ff6747725e2f72eed00df209fdab1a7`
completed workflow #210 successfully:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50193299076

The build job passed geometry tests, signature-scanner tests, the closed
1.26.71.1 runtime-gate regression test, Android toolchain setup, both ABI
package builds, and artifact upload. Release publishing was skipped because
the workflow was triggered by a branch push.

Artifact `player-beam` is ID `17179568910`, 471,495 bytes,
SHA-256 `c2f1be903819887e71fa89973392fd92d438c0b1d3447f58d966d5ccbd476422`.
The downloaded ZIP was inspected: ARM64 and ARMv7 packages are present.
Their embedded native libraries have the same SHA-256 values as workflow #209:
ARM64 `291284aa3d8d566b8ca3e6a7f86c2302fcc4fd3876d948305090a015720c3adf`,
ARMv7 `943eeb9b5f749f0af418416a64acf393d334d1c0164268f89e3b0bca3c915703`.
The package archive hashes differ, but the native library binaries are
byte-identical to the previously audited package.

This remains a build/package verification only. The 1.26.71.1 runtime gate
stays closed; no hook, signature, offset, or ABI was approved by this build.



## Follow-up local-player API research — workflow #211

A read-only review of the public LeviLamina client headers found a useful
architectural lead: `IClientInstance` declares a virtual
`getLocalPlayer() const` returning `LocalPlayer*`, and
`ClientInstance` implements that interface. The camera adapter also exposes
a `getLocalPlayer()` method through its client reference.

This supports the general design direction of obtaining the local player from
a client-owned interface instead of treating an arbitrary player actor tick as
the local player. It does **not** provide a usable target offset, vtable slot,
function address, or ABI for this project: those headers are from a public
LeviLamina source snapshot and have not been proven to match the supplied
Minecraft 1.26.71.1 ELF. No method is being called and no offset is being
copied into the mod.

The next target-specific task is to identify the actual client-instance
object and verify the exact 1.26.71.1 implementation/dispatch for its local
player accessor, including object lifetime and null/loading transitions.
Until then, the tick-snapshot design remains unsafe and the runtime gate stays
closed.

The documentation-only commit `2b238fa6acf5cb7add3bc4d8ebfd0cbdf6f456e0`
completed workflow #211 successfully:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50194541206

The build job passed geometry tests, signature-scanner tests, the closed
1.26.71.1 runtime-gate regression test, Android toolchain setup, package
compilation, and artifact upload. Artifact `player-beam` is ID
`17180673399`, size 471,500 bytes, SHA-256
`2f28295993a0512477cdb37ea244647d9381688fc668ab0e36383e0e8fd1a698`.
Release publishing was skipped because this was a branch push.

As with earlier runs, this is compile/test/package verification only. It does
not establish target runtime compatibility or authorize installation/testing.
No runtime code, signatures, offsets, hook targets, or Build ID gate changed.


## Follow-up package audit — workflow #212

The documentation commit `766b7bbf44ba22d2096c71a08b40c2c1a9206fa7`
completed workflow #212 successfully:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50195324025

The build job passed geometry tests, signature-scanner tests, the regression
test that keeps the 1.26.71.1 runtime gate closed, Android SDK/build-tools
setup, package compilation, and artifact upload. Release publishing was
skipped because this was a branch push.

Artifact `player-beam` is ID `17181427404`, size 471,498 bytes,
SHA-256
`2052f5f60744ebfefdb48ee4d042ada0380bb4640731532ad0c95b200366c12e`.
The downloaded ZIP was inspected. It contains ARM64 and ARMv7 `.levipack`
packages. The embedded native libraries are unchanged from workflows #209
and #210: ARM64 SHA-256
`291284aa3d8d566b8ca3e6a7f86c2302fcc4fd3876d948305090a015720c3adf`;
ARMv7 SHA-256
`943eeb9b5f749f0af418416a64acf393d334d1c0164268f89e3b0bca3c915703`.
The package archives have new hashes, but the compiled native code is
byte-identical to the earlier audited builds.

The supplied `binary-test2` release currently exposes
`libminecraftpe.so` as a 340,430,632-byte asset with SHA-256
`7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`.
This confirms the release asset metadata and gives an exact binary identity
for future target-specific analysis; it does not by itself validate any
signature, function prototype, object layout, or hook ABI.

No runtime code, signatures, offsets, hook targets, or Build ID gate changed
in workflow #212. The 1.26.71.1 runtime gate remains closed.


## Follow-up CI verification — workflow #213

The documentation commit `cb54f1cc212aff2944fa15f0e5e6dddf2a228a7c`
completed workflow #213 successfully:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50196095509

The build job passed geometry tests, signature scanner tests, the regression
test that keeps the 1.26.71.1 runtime gate closed, Android SDK/build-tools
setup, both package builds, and artifact upload. Release publishing was
skipped because this was a branch push.

This verifies the repository state and packaging pipeline only. It does not
validate the 1.26.71.1 function identities, calling conventions, object
layouts, local-player identity, or memory ownership. No runtime code,
signatures, offsets, hook targets, or Build ID gate were changed. Do not
install/test this build in Minecraft yet.


## Follow-up package audit — workflows #214 and #215

The documentation commits for workflows #214 and #215 both completed their
GitHub Actions build jobs successfully:

- Workflow #214: https://github.com/UnsungBaker/Player-Beam/actions/runs/50196763339
- Workflow #215: https://github.com/UnsungBaker/Player-Beam/actions/runs/50196768427

Both runs passed geometry tests, signature-scanner tests, the regression test
that keeps the 1.26.71.1 runtime gate closed, Android toolchain setup, ARM64
and ARMv7 package builds, and artifact upload. Release publishing was skipped
because both runs were branch pushes.

The uploaded ZIP artifacts were downloaded and inspected. Workflow #214
artifact ID is `17183075812` (471,501 bytes; SHA-256
`484bcdd3eef6193747c1753f0ea24f4cf7431a3ee21fe3dd997775c494f160b7`).
Workflow #215 artifact ID is `17182637946` (471,500 bytes; SHA-256
`1af2e6c16694c8e6c979f586aa38c74ca8e55a5b2d227b591e76af09ee4b523d`).

Both archives contain ARM64 and ARMv7 `.levipack` packages with the expected
manifest, icon, config, and native libraries. The embedded ARM64 library is
934,360 bytes with SHA-256
`291284aa3d8d566b8ca3e6a7f86c2302fcc4fd3876d948305090a015720c3adf`; the
ARMv7 library is 505,328 bytes with SHA-256
`943eeb9b5f749f0af418416a64acf393d334d1c0164268f89e3b0bca3c915703`.
These are byte-identical to the native libraries inspected in earlier
workflows. The package ZIP hashes differ, but the compiled native code does not.

This is repeatable build/package evidence only. It does not validate the
target function identities, calling conventions, object layouts, local-player
identity, memory ownership, or hook trampoline behavior. No runtime code,
signatures, offsets, hook targets, or Build ID gate were changed by these
verification runs. Keep the 1.26.71.1 runtime gate closed and do not install
or test this build in Minecraft yet.


## Follow-up package audit — workflow #216

The documentation commit `2afffa19b3fe8b2d7b49005a9cc60218de566f0c`
completed workflow #216 successfully:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50198082873

The build job passed geometry tests, signature-scanner tests, the regression
test that keeps the 1.26.71.1 runtime gate closed, Android toolchain setup,
both ABI package builds, and artifact upload. Release publishing was skipped
because this was a branch push.

Artifact `player-beam` is ID `17181758636`, 471,500 bytes, SHA-256
`702c7ff5540cb0666ac7311d397a2e876576cd44db5a2ec621b5ae42a4a849b8`.
The downloaded ZIP was inspected and contains both ARM64 and ARMv7
`.levipack` packages. The embedded native libraries are byte-identical to
the previous inspected builds: ARM64 SHA-256
`291284aa3d8d566b8ca3e6a7f86c2302fcc4fd3876d948305090a015720c3adf`;
ARMv7 SHA-256
`943eeb9b5f749f0af418416a64acf393d334d1c0164268f89e3b0bca3c915703`.

This confirms the CI and package contents for workflow #216, not runtime
compatibility. No target ABI, local-player identity, memory ownership, or
hook-trampoline issue was resolved; no runtime code, signatures, offsets,
hook targets, or Build ID gate changed. Keep the 1.26.71.1 runtime gate closed.


## Follow-up package audit — workflow #217

The documentation commit `6eb98e49eea098148b9a73c7ba0502d4c9725a57`
completed workflow #217 successfully:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50199142669

The build job passed geometry tests, signature-scanner tests, the regression
test that keeps the 1.26.71.1 runtime gate closed, Android toolchain setup,
ARM64 and ARMv7 package builds, and artifact upload. Release publishing was
skipped because this was a branch push.

Artifact ID `17183054981` is 471,502 bytes with SHA-256
`580b482918c317ad339fcdec922a1f1a4b6bf8175b491a3f35d7d70aa9f8b558`.
The downloaded ZIP was inspected. It contains both ARM64 and ARMv7
`.levipack` packages with the expected manifest, icon, config, and native
library. The embedded ARM64 library is 934,360 bytes with SHA-256
`291284aa3d8d566b8ca3e6a7f86c2302fcc4fd3876d948305090a015720c3adf`;
the ARMv7 library is 505,328 bytes with SHA-256
`943eeb9b5f749f0af418416a64acf393d334d1c0164268f89e3b0bca3c915703`.
Both native libraries are byte-identical to the previously inspected
workflows #209–#216. The package archives differ, but the compiled native
code does not.

This is CI and package-integrity evidence only. It does not validate
1.26.71.1 function identities, calling conventions, object layouts,
local-player identity, memory ownership, or hook-trampoline behavior.
No runtime code, signatures, offsets, hook targets, or Build ID gate changed.
Keep the 1.26.71.1 runtime gate closed and do not install/test this build
in Minecraft yet.


## Follow-up package audit — workflow #218

The documentation commit `2a9c4991365899197f08a654e64b1b2b487557d3`
completed workflow #218 successfully:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50199778564

The build job passed geometry tests, signature-scanner tests, the regression
test that keeps the 1.26.71.1 runtime gate closed, Android toolchain setup,
ARM64 and ARMv7 package builds, and artifact upload. Release publishing was
skipped because this was a branch push.

Artifact ID `17183557839` is 471,450 bytes with SHA-256
`903ae54f17bdecb25e85516a7ec349a7046ce5bd203b08058d2baef9b2543fed`.
The ZIP was downloaded and inspected. It contains both ARM64 and ARMv7
`.levipack` packages. The embedded ARM64 library is 934,360 bytes with
SHA-256 `291284aa3d8d566b8ca3e6a7f86c2302fcc4fd3876d948305090a015720c3adf`;
the ARMv7 library is 505,328 bytes with SHA-256
`943eeb9b5f749f0af418416a64acf393d334d1c0164268f89e3b0bca3c915703`.
Both native libraries are byte-identical to workflows #209–#217. The package
archives changed, but the compiled native code did not.

This is build and package-integrity evidence only. It does not validate the
1.26.71.1 function identities, calling conventions, object layouts,
local-player identity, memory ownership, or hook-trampoline behavior. No
runtime code, signatures, offsets, hook targets, or Build ID gate changed.
Keep the 1.26.71.1 runtime gate closed and do not install/test this build in
Minecraft yet.


## Follow-up disassembly review — local-player candidate boundary

A closer read of the supplied target ELF disassembly shows that the
128-byte pattern currently labelled
`ClientInstanceGetLocalPlayer` at `0x90d801c` is not sufficient evidence
of a local-player accessor. The first short routine reaches its return path
around `0x90d8088`; after a return/padding instruction at `0x90d8090`, a
different routine begins at `0x90d8094`. The candidate signature therefore
extends across adjacent routine boundaries rather than identifying one
verified getter body.

The following routine uses an indirect virtual call at vtable offset
`0x70`, then dispatches through another object's vtable offset `0x7a8`.
That shape alone does not identify either method as a local-player getter,
and it does not establish the receiver type, returned object's type, or
lifetime. The candidate must not be used as a callable function or as a
source of a vtable slot.

This narrows the earlier research lead: the current candidate is a byte-pattern
match, not a verified `ClientInstance::getLocalPlayer` implementation.
The public LeviLamina interface remains architectural context only. Further
work must identify the target object's concrete vtable and trace a
client-owned local-player accessor from exact-build call sites before any
runtime integration.

No runtime source, signature set, offsets, hook targets, or Build ID gate
were changed by this review. Keep the target runtime gate closed.
