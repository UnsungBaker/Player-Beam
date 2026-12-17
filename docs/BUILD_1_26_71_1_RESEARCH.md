# Minecraft 1.26.71.1 ARM64 compatibility investigation

Target runtime reported by the test device:

- GNU Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- Candidate version: Minecraft Bedrock Android ARM64 **1.26.71.1**
- Candidate `libminecraftpe.so` SHA-256 published by the reference profile:
  `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

## Public reference profile

The exact Build ID and SHA-256 are listed in
[TerserahGw/levimusic-android NativeCandidate26711.hpp](https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/NativeCandidate26711.hpp).

That profile is an Android ARM64 hotfix and inherits renderer/object layout constants from
its 1.26.70.3 candidate. Its own source explicitly says shared-object layouts must be
verified separately from relocated function entries before installing the world renderer.

The profile supplies seven function bindings with RVAs and byte signatures. It does not,
by itself, establish that Player Beam's current actor-query ABI, AABB component layout,
material pointer, shader-color holder, mesh buffer, and allocator assumptions are valid
for this binary.

## Player Beam status

**Not enabled.** Player Beam continues to reject this Build ID. Do not add it to
`kExpectedGameBuildId` and do not install hooks based only on the published profile.

Before enabling this target, obtain the actual `libminecraftpe.so` from the test device
and verify:

1. GNU Build ID and SHA-256 against the values above.
2. Every required function entry and its AArch64 signature in the exact ELF.
3. Actor/player predicate and nearby-actor enumeration ABI and ownership.
4. State-vector and AABB component layouts, including the AABB pointer slot.
5. Renderer player, camera, tessellator, selection material, shader-color, and mesh
   submission layouts against code paths in this exact binary.
6. Hook callback prototypes and cleanup behavior.

A matching Build ID alone is necessary but not sufficient. CI compilation and signature
pattern parsing are not runtime validation. Until the checks above are complete, the
existing unknown-build gate remains intentional and no player-box hooks should be installed.


## Work resumed using the supplied target ELF

The maintainer explicitly authorized using the already supplied
`libminecraftpe.so` from the `binary-test2` release as the test target and
asked that no further provenance/reliability check be spent on that file.
Accordingly, the remaining work is focused on technical compatibility rather
than searching for another copy of the binary.

A target-specific fingerprint header,
`src/mod/GameSignatures_1_26_71_1.h`, now records the six renderer/tick
function byte sequences and the seventh primary binding from the public
1.26.71.1 profile. The seventh binding is `MaterialGroupCommon`, following the public profile's
symbol naming. Its semantic identity in the supplied target ELF still requires
independent disassembly review; it is not treated as an actor predicate or
actor-list function.

The ELF scan script now scans both the legacy candidate signatures and the
new exact-build fingerprints. It also includes a clearly labeled
cross-version `LevelGetRuntimeActorList` candidate from BedrockTools, so the
actual target ELF can show whether that older pattern survives this update. The inspection workflow also disassembles the
seventh binding with surrounding context and saves that report as an artifact.
These changes improve the static evidence collection; they do not enable the
runtime hooks.

The exact-build actor predicate, full player enumeration, actor-query
container ownership, and remaining render/object ABI contracts are still open.
The runtime Build ID gate and disabled-by-default config remain unchanged.


## Inspection workflow guardrails

The inspection workflow now runs when the target-specific signature header
changes. Before scanning, it asserts both the expected GNU Build ID and SHA-256
for the supplied 1.26.71.1 ELF. This is a target-selection guard, not a
provenance investigation. The workflow still reports static candidates only;
it does not authorize runtime hooks.


## Supplied target ELF inspection results (2026-12-17)

The inspection workflow completed successfully on the supplied binary. Its
SHA-256 and GNU Build ID matched the expected target values above. The static
scanner reported one aligned byte match for each of the six exact-profile
renderer/tick fingerprints and for the MaterialGroupCommon binding.

The legacy candidate scan also reported unique aligned matches for
ActorIsPlayer at RVA `0x0f5909e0`, ClientInstanceGetLocalPlayer at
`0x090d801c`, and ActorFetchNearbyActorsSorted at `0x0f5b5c50`.
The cross-version LevelGetRuntimeActorList pattern also matched once at
`0x0fc5dd54`. These are byte-pattern results only. In particular, the
cross-version match is not yet identified as the target method, and the
legacy actor-predicate label is not yet independently established by its
call-site semantics.

The static branch scan found 71 direct calls to the ActorIsPlayer candidate
and seven direct references to the nearby-actor candidate. It found two
direct calls to RenderLevel, 62 to TessellatorBegin, 102 to
TessellatorColor, 162 to TessellatorVertex, and 19 to
MeshHelpersRenderMeshImmediately2. No direct B/BL references to NormalTick
were found; indirect calls remain possible. The local-player candidate and
material binding still require function-boundary and call-site interpretation.

The nearby-actor routine's disassembly uses an AArch64 indirect-result
register (`x8`) and builds 16-byte records containing an actor pointer and a
floating-point distance value. This is consistent with a vector-like return,
but the precise C++ type, allocator/deallocator contract, and ownership at
all call sites remain unproven. Do not adopt the old-build std::vector
declaration or release its storage manually until that contract is confirmed.

A follow-up CI pass now disassembles the cross-version actor-list candidate
and gathers its direct callers. The candidate remains explicitly marked
cross-version; its match alone must not be used to enable full-world player
enumeration.

Inspection artifact: [workflow run 50086849820](https://github.com/UnsungBaker/Player-Beam/actions/runs/50086849820).



## Follow-up inspection results (2026-12-17, workflow run 28)

The cross-version actor-list pattern match at RVA `0x0fc5dd54` was a
false lead for function discovery. The disassembly shows that this address
lands inside an existing routine rather than at a demonstrated function
entry. The branch-reference scan found **zero direct AArch64 B/BL references**
to that address. The surrounding code does not establish the expected
Level actor-list behavior or its C++ return ABI.

The candidate was therefore removed from the target-specific signature header,
the direct-branch scanner, and the inspection workflow. It must not be used
for actor enumeration or runtime binding. This does not prove that the target
has no Level actor-list method; it means this older fingerprint did not locate
it reliably.

The inspection workflow completed successfully:
[workflow run 50088669657](https://github.com/UnsungBaker/Player-Beam/actions/runs/50088669657).
Its artifact is `minecraft-elf-report` (artifact ID `17132631787`).

The concurrent Android package workflow
[run 50088669563](https://github.com/UnsungBaker/Player-Beam/actions/runs/50088669563)
was cancelled during Android build-tools installation. Geometry and signature
scanner tests had passed, but package compilation and artifact upload were
skipped. No new installable package was produced by that run.

The exact-build actor enumeration and ABI questions remain unresolved.
The runtime Build ID gate remains unchanged and hooks remain disabled.


## Additional reference link and CI recovery (2026-12-17)

The additional release URL supplied for reference points to the
`1.26.70.3_arm64.so.i64` asset in the
`1503Dev/minecraft-ida-database` release. The asset is an IDA database
(`.i64`), approximately 918 MB, for Minecraft 1.26.70.3; it is not a raw
`libminecraftpe.so` ELF and is one version older than the 1.26.71.1 target.
It may be useful as an older-version reverse-engineering reference, but it
cannot replace the already supplied target ELF or establish target ABI facts.

The previously reported build run #165 (run ID `50088669563`) is now confirmed
as **successful**: geometry tests, signature scanner tests, Android SDK/build
setup, package compilation, and artifact upload all completed. Its
`player-beam` artifact is ID `17135117629` (SHA-256
`117171eef7794a544b0dcb5e75dca588b1563e7e5dfd0b535dc256a2a9fdbbc2`).
This package was built from commit `357973eb`, before the subsequent false-positive
cleanup commits, so it is a successful packaging check, not a current-target
runtime validation.

The build workflow's concurrency policy was changed from
`cancel-in-progress: true` to `false` so rapid commits no longer cancel an
in-progress build in the same ref group. The first build for this change is
being tracked separately; no result is assumed until the workflow completes.


## Runtime wiring audit (2026-12-17)

A source-level audit confirms that the new
`GameSignatures_1_26_71_1.h` header is currently **research data only** and is
not included by the runtime renderer. `WorldRenderer.cpp` still resolves the
eight legacy patterns from `GameSignatures.h` (including the unverified
actor predicate and nearby-actor function), while `GameSignatureScanner.h`
continues to require the older Build ID
`c49cfa3e05869104c8915406b8865945b9d9c8a7`. The runtime therefore rejects
the 1.26.71.1 target before installing hooks. This is intentional protection,
not a missing one-line version update.

The renderer also assumes a by-value three-pointer nearby-actor container,
releases its storage through `_ZdlPv`, and reads actor component pointers at
fixed offsets. These assumptions have not been established for the target ELF.
The exact-build header must not be wired into the hook path until function
entry boundaries, callback prototypes, container ownership, actor filtering,
and object layouts have been independently checked. No runtime compatibility
claim is made by the successful packaging workflow.


## Actor predicate candidate re-evaluation (2026-12-17)

The legacy `ActorIsPlayer` byte pattern also matches at target RVA
`0x0f5909e0`, but the target disassembly does not support retaining that
semantic label. The candidate body reads an ECS/entity-context-related
structure, performs registry/handle-style bounds and generation checks, and
returns a boolean. The inspected callers include network/status and other
non-obvious contexts; the call-site evidence does not show a player-class
comparison. The byte match therefore does **not** establish an actor-is-player
predicate in 1.26.71.1 and may instead be a generic entity validity helper.

This candidate must not be bound to `ActorIsPlayerFn` for the target. The
legacy pattern remains only in the old-build research/signature inventory
until separately revalidated against its original build. A target-specific
player predicate still needs to be found from a verified function boundary
and caller semantics, or replaced with another independently validated player
identification mechanism. The existing runtime Build ID gate remains closed.

The successful package workflow [run 50094578322](https://github.com/UnsungBaker/Player-Beam/actions/runs/50094578322)
produced artifact `player-beam` (ID `17136085971`, SHA-256
`123f0a9859456db675017728d2e218b83dfab671a1c91bbb4e1b0b810c390c2c`).
This confirms packaging and CI tests only; it does not establish runtime ABI
compatibility.


## Latest package CI confirmation (2026-12-17, workflow run #174)

The build workflow was rerun for commit `55f4efce238a69cb040417fdea8091d557d30227`
(`research: reclassify target actor predicate candidate`) and completed
successfully: [workflow run 50095769869](https://github.com/UnsungBaker/Player-Beam/actions/runs/50095769869).
The geometry tests, signature-scanner tests, Android build setup, package
build, and artifact upload all passed. The uploaded `player-beam` artifact is
ID `17134754144`, SHA-256
`7577daa315f2cdefe012ad539cb34748e91bb00437aee30c5e17cdd602fd97bd`.

This is the latest successful package artifact for the current branch head at
the time of this audit. It still proves compilation, tests, and packaging only;
it does not validate the 1.26.71.1 runtime ABI, actor enumeration, hook
prototypes, or renderer object layouts. The runtime Build ID gate remains
closed and no device test should be attempted with this build.


## Deeper target call-site review (2026-12-17, inspection workflow run 31)

The next inspection pass revisited the old `ClientInstanceGetLocalPlayer`
candidate at RVA `0x090d801c`, the `NormalTick` candidate at
`0x0a4f8d0c`, and the nearby-actor query's callers.

The bytes at `0x090d801c` begin with a stack-frame setup, preserve the
incoming object pointer, and pass an address at object offset `0x258` into
helper calls. The local disassembly window does not show a direct return of a
player pointer, nor does it establish the expected ClientInstance method
identity. The legacy label and old `void* (*)(void*)`-style assumption are
therefore not accepted as a target binding. More function-boundary and
caller evidence is required.

The `NormalTick` candidate has a substantial body with many indirect
virtual calls and accesses to object fields (including offsets `0xe78`,
`0xcc8`, and `0xcc0`). The direct branch scan still finds zero B/BL
references to its entry. This is consistent with a dispatch-driven callback,
but does not by itself prove the method's semantic identity, callback timing,
or that its `x0` argument is the local player. The old tick-hook prototype
must remain unapproved for this target.

The nearby-actor routine is called from multiple call sites. In the inspected
callers, `x8` points to caller-owned stack storage for the returned
three-pointer container, while `x0`, `x1`, and `w2` carry query
arguments. One caller supplies a 3D extent and the integer `319`, then
iterates 16-byte records and compares actor positions. This strengthens the
evidence for a nearby-actor spatial query and a hidden-result container, but
does not establish that it enumerates only players, that `319` means the
old `kMobActorType` constant, or who owns/releases the returned allocation.
Other callers use different query parameters, so the function cannot be
treated as a full-world player list.

**Result:** no new target function is approved for runtime use. In particular,
do not bind the local-player candidate, assume the tick argument is the local
player, or use the nearby-actor routine as a player-only list. The 1.26.71.1
runtime gate remains closed until a reliable local-player source, player
filter, query ABI/ownership, and renderer object contracts are independently
established.

Inspection artifact: [workflow run 31](https://github.com/UnsungBaker/Player-Beam/actions/runs/50093666847).


## Package CI confirmation after documentation update (2026-12-17, workflow run #175)

The follow-up package workflow for commit
`fa998f4ffd2957393e021ee96d59dd537af2df0c` completed successfully:
[workflow run 50143060239](https://github.com/UnsungBaker/Player-Beam/actions/runs/50143060239).
All build steps passed, including geometry tests, signature-scanner tests,
Android build-tools setup, package compilation, and artifact upload.

The resulting `player-beam` artifact is ID `17157842318`, with SHA-256
`58d48e500543a8cd0195b0f1e39a39f7e856780663c3ed66b44c224add5ce30c`.
This is a newer packaged artifact than run #174 and confirms the current
documentation commit still builds. It remains a compile/test/package result
only: no 1.26.71.1 in-game ABI compatibility has been established, and the
unknown-build runtime gate remains closed.


## Package CI confirmation after latest research report (2026-12-17, workflow run #177)

The package workflow for the research-report commit
`8d568aae8f7746ae647300e9e2bf87306d043dab` completed successfully:
[workflow run 50144427506](https://github.com/UnsungBaker/Player-Beam/actions/runs/50144427506).
Geometry tests, signature-scanner tests, Android SDK/build-tools setup,
package compilation, and artifact upload all passed. The uploaded
`player-beam` artifact is ID `17157607606`, SHA-256
`2791059010f4e30b0bebb3c476e482e3130ae62972bac6322ac40fbfc773fbb1`.
The artifact is available until 2027-03-17.

This is a successful package build, not a runtime compatibility result.
The target-specific actor enumeration, function prototypes, container
ownership, and renderer/object layout checks remain unresolved. The
1.26.71.1 unknown-build gate remains closed; do not attempt an in-game test
with this artifact yet.


## Runtime source stop-check (2026-12-17)

A fresh read of the current runtime source confirms the safety boundary is
still intact and also identifies the exact legacy assumptions that block the
target. `WorldRenderer.cpp` resolves the eight patterns from the legacy
`GameSignatures.h`; it does not consume the target-specific research header.
`GameSignatureScanner.h` still pins the legacy Build ID
`c49cfa3e05869104c8915406b8865945b9d9c8a7`, so the supplied 1.26.71.1
binary is rejected before hooks are installed.

The current renderer path still assumes all of the following: the tick
callback receives an actor that can be tested by the legacy player predicate;
the nearby query returns a three-pointer container by value; its buffer can
be released with `_ZdlPv`; nearby-query results can be filtered with that
same predicate; and the actor component/AABB and renderer/tessellator object
layouts match the older source references. The target analysis has not
validated those contracts. These are not safe to fix by changing only the
Build ID or swapping in the seven exact-build byte patterns.

No runtime code was changed in this pass. The next implementation milestone
is to establish a target-specific local-player source and player identity
mechanism, then prove the target query/container ABI and object layouts before
rewiring hooks. The current fail-closed gate is retained intentionally.



## Package CI confirmation after runtime stop-check (2026-12-17)

Both package workflows triggered by the latest research/documentation commits
completed successfully:

- Workflow #178, commit `a312aa8ba0edb00642ef5fa89973687e4e20d170`:
  [run 50145340375](https://github.com/UnsungBaker/Player-Beam/actions/runs/50145340375).
  Geometry tests, signature-scanner tests, Android SDK/build-tools setup,
  package compilation, and artifact upload all succeeded. Artifact
  `player-beam` ID `17158766576`, size 471,500 bytes, SHA-256
  `1f82dba43903683e77422578f0bb4b67f4ba21ad404fad875748e68dd5640e9f`.

- Workflow #179, commit `30afed0521ccecc067d29de4e36861e8e665c7e3`:
  [run 50145409965](https://github.com/UnsungBaker/Player-Beam/actions/runs/50145409965).
  Geometry tests, signature-scanner tests, Android SDK/build-tools setup,
  package compilation, and artifact upload all succeeded. Artifact
  `player-beam` ID `17158547104`, size 471,452 bytes, SHA-256
  `1f1057e52e81d27a76d4329c40a50b0badc4920f1a1ad287f0d31e666aa58485`.

These results confirm CI tests and package generation only. They do not
validate the 1.26.71.1 runtime ABI. The source audit still shows that
`WorldRenderer.cpp` resolves the legacy signatures and that the loaded-build
gate expects the older Build ID. The target-specific fingerprint header
remains research-only. No runtime code was enabled or changed in this pass;
the safety gate remains closed until the player-identification, actor-query
ownership, hook callback, and renderer/object-layout contracts are proven.


## Package workflow #180 and fail-closed regression test (2026-12-17)

The package workflow for the research update completed successfully on its
second attempt:
[workflow run #180](https://github.com/UnsungBaker/Player-Beam/actions/runs/50146735819).
The initial attempt failed during Android build-tools installation; the
rerun completed all steps, including geometry tests, signature-scanner tests,
Android SDK/build-tools setup, package compilation, and artifact upload.

The resulting `player-beam` artifact is ID `17160886362`, size 471,451
bytes, SHA-256
`ac41cefad52dbefc1a95657b3dc6a1fb9d50f47eaabf1690a284e56734ab5056`.
This is a successful build/package result only, not proof of in-game runtime
compatibility.

A new `RuntimeCompatibilityGateTests.cpp` regression test was added. It
asserts at compile time that the expected runtime Build ID has not been
changed to the unverified 1.26.71.1 Build ID, while checking that the
target-specific research fingerprints remain present. The build workflow
runs this test before Android packaging. This makes accidental opening of
the target gate fail CI until the test is deliberately revised after the
ABI audit is complete.

## Runtime-source review after workflow #180

The current `WorldRenderer.cpp` still depends on unverified target contracts:
the tick detour treats its argument as a player, the nearby-query result is
interpreted as a three-pointer vector and released with `_ZdlPv`, and the
renderer path dereferences fixed actor, camera, material, tessellator, and
shader-color offsets. The source also resolves the legacy signature set,
not the target-specific research header. The exact-build fingerprints are
therefore not sufficient to activate the renderer.

The source review also found that the build manifest still advertises
Minecraft `1.26.70`; this metadata has intentionally not been changed to
`1.26.71.1` while runtime support remains unverified. No runtime hooks,
actor enumeration, offsets, or version gate were changed in this pass.

The next implementation work remains target-specific ABI validation:
identify a reliable local-player source and player classification mechanism,
prove actor-query return ownership, validate hook callback prototypes and
relocation safety, and verify renderer/object layouts in the exact target ELF.


## Latest CI and runtime-gate regression result (2026-12-17)

The updated workflow completed successfully on run #183:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50148992107

The run executed, in order, the player-box geometry tests, signature-scanner
tests, and the new `RuntimeCompatibilityGateTests.cpp` regression test.
All three completed successfully before Android packaging. The Android
package build and artifact upload also completed successfully.

- Artifact ID: `17160389460`
- Artifact name: `player-beam`
- Uploaded size: `471497` bytes
- Workflow job: `154643178889`

This confirms that the regression test is now part of CI and that the package
still builds. It deliberately confirms that the 1.26.71.1 runtime gate remains
closed; it does not establish in-game compatibility.

The preceding run #181 also completed successfully, but it did not include
the workflow YAML change that added the new gate-test step. Run #182 was
cancelled before creating any jobs. Run #183 is therefore the first confirmed
successful execution of the new gate-test step.

No runtime hook, function prototype, target Build ID allowlist, or default
configuration was changed by this CI recovery.


## Package CI confirmation after gate-test documentation (2026-12-17, workflow run #184)

The package workflow for commit `850ea916a4747fb66e79ccc635bc5d516aff0262` completed successfully:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50150578823

The run executed the player-box geometry tests, signature-scanner tests, and
`RuntimeCompatibilityGateTests.cpp` fail-closed regression test. Android SDK
and build-tools setup, package compilation, and artifact upload also passed.
The uploaded `player-beam` artifact is ID `17161249366`, size 471,501 bytes,
SHA-256 `c25762dc1b4152319c3cbecc48d70d5f21ba737131f3144aa7ffab39af4682c0`.

This confirms the latest branch head still passes the automated checks and
produces a package. It does not validate the target 1.26.71.1 runtime ABI;
the unknown-build gate remains closed and the artifact is not approved for
in-game testing.



## Package CI confirmation after research-log update (2026-12-17, workflow run #185)

The package workflow for commit
`c91ba3fa5fb55927c2f5a17a0f2178a2d0848318` completed successfully:
[workflow run 50151750164](https://github.com/UnsungBaker/Player-Beam/actions/runs/50151750164).
Geometry tests, signature scanner tests, the regression check that the
1.26.71.1 runtime gate remains closed, Android build setup, package compilation,
and artifact upload all passed.

The uploaded `player-beam` artifact is ID `17160837694`, size 471,498 bytes,
SHA-256
`cedf55b318376ab1c234645d4f82d11f2fd545a8c28591b826ceb7f660768f76`.
This confirms the branch still compiles and packages with the safety gate
intact. It does not validate runtime hooks or make the artifact suitable for
in-game testing on 1.26.71.1.

## Source audit after workflow run #185

A fresh review of `src/mod/WorldRenderer.cpp` confirms that the runtime still
resolves the legacy eight-pattern set and requires the old Build ID
`c49cfa3e05869104c8915406b8865945b9d9c8a7`. The target-specific 1.26.71.1
fingerprints remain separate research data and are not wired into hook setup.

The review also reconfirms unresolved target assumptions in the renderer:
the nearby-actor result is declared as a three-pointer container and manually
released through `_ZdlPv`; the candidate player predicate is called as a
boolean actor test; the tick detour assumes a one-pointer callback; and the
AABB, material, shader-color, tessellator, and mesh layouts are consumed using
fixed offsets/prototypes. None of these contracts has yet been established
end-to-end for the exact target ELF. In particular, the material slot is
checked for a non-null pointer but the address of the slot, rather than the
loaded pointer value, is passed onward; this remains an audit question, not a
confirmed bug or a safe change without the callee ABI.

No runtime code was changed in this pass. The unknown-build gate remains
closed, and the package must not be treated as ready for device testing.


## Package CI confirmation after renderer audit (2026-12-17, workflow run #186)

The package workflow for commit
`3838ee5b8098379ceb02f65a6277bb8275ade6f1` completed successfully:
[workflow run #186](https://github.com/UnsungBaker/Player-Beam/actions/runs/50152632794).

The geometry tests, signature-scanner tests, and
`RuntimeCompatibilityGateTests.cpp` check all passed. Android SDK/build-tools
setup, package compilation, and artifact upload also completed successfully.
The uploaded `player-beam` artifact is ID `17163020236`, size 471,451 bytes,
SHA-256
`e05ac8ca8d18b5643a04b6e042e676fb2ea6591204548af442afcd20bb787b17`.

This run confirms the renderer audit documentation commit still builds and
that CI continues to enforce the closed 1.26.71.1 runtime gate. It does not
validate target runtime compatibility. The exact target actor/player
identification, local-player source, nearby-query container ownership,
callback prototypes, and renderer/object layouts remain unresolved. No
runtime hook or target Build ID allowlist was changed.


## Package CI confirmation after workflow #186 documentation (2026-12-17, workflow run #187)

The package workflow for commit
`5f7b27bb668ee837e5647532977f16a84ad90024` completed successfully:
[workflow run #187](https://github.com/UnsungBaker/Player-Beam/actions/runs/50153391891).

The player-box geometry tests, signature-scanner tests, and
`RuntimeCompatibilityGateTests.cpp` fail-closed regression test all passed.
Android SDK/build-tools setup, package compilation, and artifact upload also
passed. The uploaded `player-beam` artifact is ID `17163046033`, size
471,496 bytes, SHA-256
`c61523978b7c2f471c280019d942cc5c0246e1809680fef77bf910117bb675af`.

This is another successful CI/package result only. It does not prove
compatibility with Minecraft 1.26.71.1 and does not make the package ready
for in-game testing. The target runtime gate remains closed while player
identification, actor-query ownership, hook callback/relocation safety, and
renderer/object ABI contracts remain unproven. No runtime code or version
gate was changed for this run.

## Build pipeline confirmation (2026-12-17, workflow run #187)

The Android package workflow completed successfully for commit
`5f7b27bb668ee837e5647532977f16a84ad90024`:

- Workflow: [run #187](https://github.com/UnsungBaker/Player-Beam/actions/runs/50153391891)
- Geometry tests: passed.
- Signature scanner tests: passed.
- Regression check that the 1.26.71.1 runtime gate remains closed: passed.
- Android package compilation and artifact upload: passed.
- Artifact ID: `17163046033`, name `player-beam`, size 471,496 bytes.
- Artifact SHA-256: `c61523978b7c2f471c280019d942cc5c0246e1809680fef77bf910117bb675af`.

This is another successful build/package check only. It does not validate runtime
function prototypes, object layouts, hook relocation, or in-game rendering.
The 1.26.71.1 runtime profile remains unapproved and the compatibility gate
must remain closed until those target-specific ABI questions are resolved.


## Subsequent package CI runs #188 and #189 (2026-12-17)

Two additional package workflow runs completed successfully:

- [Run #188](https://github.com/UnsungBaker/Player-Beam/actions/runs/50155465115), commit `c233294cd33959b3dee9878085ad39e2f7b32965`: geometry tests, signature scanner tests, fail-closed runtime-gate regression, Android build setup, package compilation, and artifact upload passed. Artifact ID `17164066413`, size 471,451 bytes, SHA-256 `8d80dc6830f8c516e3daa3082452e0dc910e77c8f1601c4bb87ad7f03b8fbf35`.
- [Run #189](https://github.com/UnsungBaker/Player-Beam/actions/runs/50155474881), commit `a7c08ba7c94e5fd5fab9c74efb670feaa77cf132`: the same checks and package steps passed. Artifact ID `17163862421`, size 471,497 bytes, SHA-256 `f132e7497f00ef542011346acadc51e959d9b8f0df68f936110fbc13d7963159`.

Both runs validate compilation, tests, and packaging only. They do not validate the Minecraft 1.26.71.1 runtime ABI. The exact-build actor identity mechanism, safe player enumeration, query-result ownership, hook ABI/relocation, and renderer object layouts remain unresolved. No runtime hooks were enabled and the target Build ID gate remains closed.
