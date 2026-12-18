# Renderer ABI audit — 2026-12-16

## Scope

Static review of the current Player Beam renderer source against the exact ARM64
Minecraft library supplied in release `binary-test2`. This is a source-level
risk audit, not a disassembly-backed ABI validation and not a runtime test.

Device library identity:
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Minecraft version cross-check: 1.26.71.1 (corroborative only).

## Confirmed blockers before enabling hooks

1. **Profile mismatch:** `src/mod/GameSignatureScanner.h` still accepts only
   Build ID `c49cfa3e05869104c8915406b8865945b9d9c8a7`. This is intentional:
   the supplied device binary is `fe42...`. Do not change the gate merely to
   make the mod start.
2. **Signatures are not ABI proof:** all eight current patterns have one byte
   match in executable segments, but they were sourced as reference patterns
   for an earlier Bedrock version. A unique match does not identify the
   function, validate its arguments/return value, or establish safe hook
   prologues.
3. **Actor component layout is unverified:** `readActorAabb` reads a pointer
   at actor + `0x230`, then separately reads actor + `0x238`; the first
   pointer is not used afterward. The meaning and lifetime of the second
   pointer, and the assumed two-Vec3 AABB layout, have not been verified for
   this exact binary.
4. **Renderer object offsets are unverified:** `0x440`, `0x61C`, `0x1090`,
   `0xB0`, `0x30`, and `0x10` are hardcoded assumptions. A pointer check
   alone does not prove that these offsets refer to the expected objects.
5. **Native container ownership is unverified:** the nearby-actor result is
   represented as a three-pointer vector and its `begin` pointer is released
   through `_ZdlPv`. The exact return ABI, allocator, and ownership contract
   must be established before this is safe.
6. **Render call ABI is unverified:** the local function-pointer declarations,
   argument order, enum values, mesh buffer size, and material argument have
   not been validated against the target binary. In particular, the code
   checks the pointer stored at the selection-material slot but passes the
   slot address itself; this needs confirmation rather than assumption.

## Safe current state

- Config defaults to `enabled=false`.
- Runtime startup rejects any Build ID other than the old profile.
- No profile for `fe42...` has been enabled.
- The static scanner reports one byte-level candidate for each of eight
  signatures; this is only a preliminary presence check.
- No runtime hooks were installed during this investigation.

## Required next evidence

Before adding a separate 1.26.71.1 profile, obtain and review disassembly around
each candidate and establish function boundaries, call sites, register/argument
usage, return conventions, relevant class/component layouts, renderer field
offsets, and allocation ownership. Then add isolated profile-specific tests.
Until then, keep the device build rejected and do not ask the user to test this
binary with renderer hooks enabled.


## First target-binary disassembly pass (2026-12-16)

Inspection workflow:
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/49940781038
- Artifact: `minecraft-elf-report` (successful; includes `elf-report.txt` and `disassembly-report.txt`)
- The artifact's ELF hash and Build ID match the device library listed above.

The 96-byte excerpts provide useful clues, but they are not enough to approve
any function pointer or hook:

- `TessellatorColor` begins with four scalar floating-point inputs being
  multiplied by 255 and converted to integer channels. This is consistent
  with a color-setting routine, but does not prove its complete prototype or
  object type.
- `TessellatorVertex` reads and updates counters at offsets `0x290` and
  `0x294`, consistent with a buffered vertex writer. The full state and
  argument contract remain unknown.
- `ActorFetchNearbyActorsSorted` uses register `x8` as an output address
  (`mov x19, x8`, followed by writes through that address). This is an
  important AArch64 indirect-result clue for the large vector-like return
  value. The C++ return type, hidden-result layout, allocator, and release
  contract still need confirmation.
- `ActorIsPlayer`'s excerpt performs a lookup-like sequence involving a
  value derived from the actor object. That could be compatible with a type
  predicate, but the excerpt does not prove it returns a boolean or accepts
  the assumed object.
- The other excerpts show plausible function prologues and internal work, but
  96 bytes do not establish complete function boundaries or calling
  conventions.

**Disassembler caveat:** the library is stripped. The labels printed by
`llvm-objdump` are nearest available symbol labels, not reliable names for
these candidate addresses. The address headings in the report identify the
byte-match locations; do not interpret the displayed symbol names as the
candidate functions' names.

### Next static checks

1. Extend disassembly windows and inspect branch targets and callers/callees
   to establish real function boundaries.
2. Compare each candidate's complete instruction sequence with the source
   signature and determine whether the match starts at the function entry.
3. Trace register use and call sites to validate every function prototype,
   especially the indirect vector return in `x8`.
4. Trace the vector's allocation and destruction path before using
   `_ZdlPv` on its storage.
5. Resolve actor component and renderer field accesses from the target
   binary before trusting any hardcoded offsets.

No source hooks, function pointer declarations, Build ID gates, or runtime
configuration were changed as a result of this first disassembly pass.
The 1.26.71.1 device profile remains **not approved for installation/testing**.


## Expanded target-binary disassembly pass (2026-12-17)

Inspection workflow:
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/49942333430
- Commit inspected: `5007534e06cd81e1b41c62021022d2be32840fcc`
- Artifact: `minecraft-elf-report` (successful; 512-byte window per candidate)
- Artifact ID: `17064833788`
- The report again matches the device library exactly:
  - SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
  - Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

### Additional observations

- `RenderLevel` at candidate address `0x0ad69980` has a substantial
  stack frame and reads through the object at `this + 0x440`, including
  floating-point values around `+0x61C` through `+0x630`. This is
  consistent with the source's renderer/camera assumptions, but does not
  prove the class identity, field meanings, or the candidate's entry point.
- `NormalTick` at `0x0a4f8d0c` begins with a substantial stack frame and
  uses many fields of its first object. The excerpt does not identify the
  object or validate the declared tick prototype.
- `TessellatorBegin` at `0x0a1ed7d0` has a conventional prologue, receives
  integer values in `w2`, `w3`, and `w4`, and updates state including
  offsets `0x290`, `0x298`, and `0x299`. This is consistent with a
  buffer-begin/state-setup routine, but its enum meanings and complete
  prototype are not established.
- `TessellatorColor` at `0x0a1edd84` is a short leaf-like sequence: it
  scales four FP inputs by 255, converts/clamps channel values, packs them,
  and stores a 32-bit value at object offset `0x1B0`. A return occurs
  within the excerpt. This is strong evidence for a color setter, but the
  exact object layout and calling convention still require call-site
  confirmation.
- `TessellatorVertex` at `0x0a1ee020` reads the counters at `0x290`
  and `0x294`, increments one, and performs floating-point transforms
  before writing buffered data. This strengthens the buffered-vertex-writer
  interpretation; it does not establish all three arguments or the object
  layout.
- `MeshHelpersRenderMeshImmediately2` at `0x0ad31764` has a conventional
  prologue, saves its four incoming general-purpose argument registers, and
  calls several helper routines. The excerpt is consistent with a mesh
  submission path, but does not validate the source declaration's argument
  types, mesh-data size, or material parameter.
- `ActorIsPlayer` at `0x0f5909e0` is followed by a compact sequence that
  returns a boolean-like result in `w0` and has explicit zero-return paths.
  The instructions perform handle/table lookups and comparisons. This
  supports a predicate-shaped prototype, but the semantic identity
  "is player" still needs call-site or type evidence.
- `ActorFetchNearbyActorsSorted` at `0x0f5b5c50` begins by moving
  `x8` into a saved register and initializing three pointer-sized fields
  through it. Under the AArch64 C++ ABI, this is consistent with a hidden
  indirect-result pointer for a large returned object. The excerpt also
  performs 16-byte element-count arithmetic and calls `_Znwm` (operator
  new) for storage growth. This confirms that the result is more complex
  than a simple borrowed pointer. The 512-byte window ends while the
  routine is still executing, so it does **not** establish the full element
  type, final return path, allocator pairing, or caller's destruction
  responsibility. Do not assume that releasing `begin` via `_ZdlPv`
  is correct.

### Updated interpretation

The longer excerpts materially strengthen the interpretations of the
Tessellator color and vertex candidates, and reveal an indirect-result
convention plus dynamic allocation in the nearby-actor candidate. They do
not close the safety blockers. In particular, no candidate has yet been
validated by complete call-site analysis, and the nearby-actor container's
allocation/deallocation contract remains unresolved.

### Remaining static work

1. Disassemble larger ranges around `ActorFetchNearbyActorsSorted` and
   follow its full epilogue, allocation, copy, and destruction paths.
2. Find call sites for each candidate and compare register setup with the
   C++ declarations in `WorldRenderer.cpp`.
3. Establish whether each signature match is the true function entry and
   whether any hook target has a safe, relocatable prologue.
4. Identify actor component types and prove the AABB pointer chain, including
   the unexplained `actor + 0x230` / `actor + 0x238` reads.
5. Validate renderer, camera, tessellator, material, shader, and mesh layouts
   before using the corresponding offsets.

No runtime hooks, function-pointer declarations, Build ID gates, or config
defaults were changed after this pass. The 1.26.71.1 device profile remains
**not approved for installation/testing**.


## Full nearby-actor window and direct-call scan (2026-12-17)

Inspection workflow:
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/49942857772
- Inspected commit: `2dcde59d047fd14b1df641ff0622dfc73161ef44`
- Artifact ID: `17066531853` (`minecraft-elf-report`)
- Artifact SHA-256: `57602f5e970a9f5b399a5317559f615f2c3b56f1c323df4b5f8594de2f58fd94`
- The embedded library identity still matches the exact device binary (same SHA-256 and Build ID above).
- The 4 KB disassembly window around `0x0f5b5c50` includes the full visible routine body and its cleanup/return paths.

### Nearby-actor candidate: stronger ownership evidence, still not a safe wrapper

The expanded body provides substantially more information than the earlier 512-byte excerpt:

- The candidate initializes a three-pointer output object through the saved `x8` address, consistent with an AArch64 C++ indirect-result object.
- It receives a collection through an indirect virtual call, then iterates actor-like pointers. The loop reads a three-float position-like value through each actor at `+0x230`, computes squared distance values, and writes 16-byte records into a temporary/result buffer.
- The growth path calls `_Znwm`, copies existing 16-byte records with `memcpy`, initializes additional storage with `memset`, and releases replaced storage through `_ZdlPv`.
- The function later calls a helper at `0x0f5b6c78` with the buffer bounds and ordering-related arguments, consistent with a sorting/finalization stage. Its precise type and contract still need separate analysis.
- The cleanup paths release temporary storage, while the returned three-pointer object is written through the hidden result address. This supports a value-returning dynamic container interpretation, not a borrowed pointer.

This is not yet enough to safely keep the current `NativeActorVector` wrapper. The exact element type, whether the output is a standard-library vector or a compatible custom container, the lifetime of the returned allocation, and the correct destructor/allocator pairing must be verified at callers. The current `BufferGuard` assumption remains unapproved.

### Direct branch-reference scan

The new ELF scanner found these direct AArch64 B/BL references to the candidate addresses:

| Candidate | Direct references |
|---|---:|
| `RenderLevel` | 2 |
| `NormalTick` | 0 |
| `TessellatorBegin` | 62 |
| `TessellatorColor` | 102 |
| `TessellatorVertex` | 162 |
| `MeshHelpersRenderMeshImmediately2` | 19 |
| `ActorIsPlayer` | 71 |
| `ActorFetchNearbyActorsSorted` | 7 |

The zero direct references for `NormalTick` is a warning: it may be called indirectly, or the matched address may not be the expected function entry. It must not be hooked based only on the current signature. The nonzero counts are useful leads, not proof of semantics or ABI. The scanner explicitly cannot see indirect calls, vtable dispatch, or function-pointer calls.

### Updated blockers and next work

1. Trace at least one relevant caller of the nearby-actor routine and identify the returned container's concrete type and destruction path before changing `BufferGuard`.
2. Inspect the helper at `0x0f5b6c78` and the nearby-actor callers to confirm sort semantics, element stride, and ownership.
3. Resolve why `NormalTick` has no direct branch references; inspect its signature match, entry boundary, and indirect-call possibilities.
4. Disassemble caller windows for the renderer/tessellator candidates and validate the register setup against the declarations in `WorldRenderer.cpp`.
5. Continue proving actor component layouts and renderer/material offsets independently.

No hook, function-pointer declaration, expected Build ID, or runtime default was changed. The target profile remains **not approved for installation/testing**.

Build workflow for this commit is still running at the time of this report:
https://github.com/UnsungBaker/Player-Beam/actions/runs/49942857785


## Caller/helper and extended tick inspection (2026-12-17)

Inspection workflow:
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/49943261048
- Inspected commit: `2771f24571fcaad1477522af366db93eb4a9355e`
- Artifact ID: `17065801704` (`minecraft-elf-report`)
- Artifact SHA-256: `1faf6f206a615818906a84d235483556c1089f0f6ff24f30fe12e5a59bdf9d2e`
- The embedded library still matches the device binary's SHA-256 and Build ID.

### Nearby-actor helper and callers

- The helper at `0x0f5b6c78` receives pointer-range-like inputs and computes element counts using a 16-byte stride. Its control flow branches on the range length and performs in-place record operations. This is consistent with a sorting/finalization helper for 16-byte records, but does not identify the record's C++ type or comparator semantics.
- The inspected caller at `0x080e2320` passes a stack address as the hidden-result destination to `ActorFetchNearbyActorsSorted`. Immediately afterward it loads two fields from that result object and compares them as begin/end pointers, then iterates records through the first pointer. This independently supports a three-pointer, vector-like result object returned indirectly.
- The workflow collected six other caller windows as well. Direct calls are real leads, but the excerpts do not yet prove the concrete container type, allocator traits, or which destructor owns the returned storage.
- Consequently, the existing `NativeActorVector` / `BufferGuard` wrapper and its `_ZdlPv` release assumption remain unapproved. Do not change the release path based only on these observations.

### NormalTick candidate

- The extended window at `0x0a4f8d0c` begins with a plausible AArch64 function prologue and then accesses numerous fields through its first object argument.
- The routine's object-oriented shape alone does not prove that it is the intended tick callback. The direct-branch scan still reports zero direct B/BL references to this candidate; indirect dispatch remains possible, but the signature could also identify the wrong routine.
- Do not install a hook at this address until the function identity and call path are independently established.

### Current result

The additional analysis strengthens the dynamic-container and 16-byte-record interpretation, but does not resolve ownership or renderer ABI. The inspection workflow succeeded. The package build for commit `2771f245...` was still running when this report was updated; its result must be checked separately.

No function pointers, hooks, offsets, Build ID gates, or runtime defaults were changed. The 1.26.71.1 profile remains **not approved for installation/testing**.


## Cross-check against an independent 1.26.71.1 profile (2026-12-17)

The release asset was rechecked directly in GitHub Releases:
- Release: `binary-test2`
- Asset: `libminecraftpe.so`
- Published size: 340,430,632 bytes
- Published SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- This digest exactly matches the device-library digest already recorded above.

An independent public project, pinned at
`TerserahGw/levimusic-android@e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`,
contains a 1.26.71.1 profile with the same Build ID and SHA-256:
- Profile: `src/NativeCandidate26711.hpp`
- Audit script: `scripts/audit_native_26711.py`
- The profile pins seven function bindings (tick, world render, three tessellator calls, mesh submission, and an actor predicate) and reuses selected object offsets from its 1.26.70.3 base profile.
- Its audit script checks the exact file digest, ELF identity, all 27 fingerprints declared by that profile, selected branch destinations, the material-group address, and additional renderer/camera code fingerprints.

This is useful independent corroboration, but it is not a drop-in compatibility approval for Player Beam:
1. The external profile does not provide the same nearby-actor vector binding currently used by Player Beam.
2. The external profile's seventh binding is `RenderMaterialGroupCommon`, not an actor predicate. Its seven bindings are tick, world render, tessellator begin/color/vertex, mesh submission, and material-group rendering. It therefore provides no independent ActorIsPlayer RVA and does not confirm or contradict Player Beam's actor-predicate candidate at `0x0f5909e0`.
3. The external profile explicitly inherits several object offsets from its 1.26.70.3 profile and separately checks selected layout/render paths. That does not validate Player Beam's AABB component pointer chain, nearby-actor container ownership, or every shader/material assumption.
4. The external audit is evidence from another project, not a substitute for running a reproducible audit against Player Beam's exact code and reviewing each relevant call site.

### New priority

Resolve the actor-predicate discrepancy first, then identify a safe nearby-player enumeration path whose exact return type and destruction contract are known. Keep the existing Build ID rejection and all hooks disabled for the device profile until those issues and the remaining renderer/AABB contracts are independently closed.

No runtime code, hook target, function-pointer declaration, offset, Build ID gate, or configuration default was changed by this cross-check. The 1.26.71.1 profile remains **not approved for installation/testing**.


## Package build verification (2026-12-17)

The documentation-only commit `f61b92a32843aaaa781c689ba93e3bda66709bf4` completed its GitHub Actions package build successfully:
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/49945085036
- Geometry tests: passed.
- Signature scanner tests: passed.
- Android package builds: passed for ARM64 and ARMv7.
- Artifact: `player-beam`, ID `17066947210`, SHA-256 `e1d74f2f48b214988885a533723a107ca4b8cb9228b4f11e11350249d21b76da`.
- The artifact contains both `.levipack` packages. Their embedded configuration retains `boxColor: #FF2020`, `boxWidth: 1.2`, and `enabled: false`.
- Release publishing was skipped; the packages are available as the workflow artifact, not as a new GitHub Release.

This build does not change the runtime implementation or resolve any native ABI/layout blocker. The exact 1.26.71.1 profile remains rejected by the existing Build ID gate and is not approved for installation/testing.


## Independent exact-fingerprint cross-check (2026-12-17)

A second pass inspected the pinned external 1.26.71.1 profile at
`TerserahGw/levimusic-android@e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`,
including `src/NativeCandidate26711.hpp` and
`scripts/audit_native_26711.py`.

The external profile independently pins these same RVAs in the exact
device-matching ELF:

| Player-Beam candidate | RVA | External profile evidence |
|---|---:|---|
| NormalTick | `0x0a4f8d0c` | 48-byte exact fingerprint |
| RenderLevel | `0x0ad69980` | 48-byte exact fingerprint |
| TessellatorBegin | `0x0a1ed7d0` | 48-byte exact fingerprint |
| TessellatorColor | `0x0a1edd84` | 48-byte exact fingerprint |
| TessellatorVertex | `0x0a1ee020` | 48-byte exact fingerprint |
| MeshHelpersRenderMeshImmediately2 | `0x0ad31764` | 48-byte exact fingerprint |

Its audit script checks those fingerprints as part of 27 total fingerprints,
checks selected direct branch destinations, and verifies the material-group
global resolves to `0x141bece8`. This is stronger evidence that the six
addresses are intentional function/code locations in the exact 1.26.71.1
binary, rather than accidental matches from the older masked patterns.

Important limitations:

- The external project explicitly says its shared object layouts are verified
  separately from relocated function entries. Its source uses assembly probes
  to preserve native arguments for some hooks rather than relying on guessed
  C++ prototypes. Therefore its RVA/fingerprint evidence does **not** validate
  Player-Beam's C++ function-pointer declarations or hook ABI.
- Its seventh binding at `0x0902bccc` is a material-group function, not
  `ActorIsPlayer`. It provides no independent confirmation of
  Player-Beam's `0x0f5909e0` actor-predicate candidate.
- It does not provide Player-Beam's nearby-actor vector function at
  `0x0f5b5c50`, nor prove that the returned allocation can be released by
  the current `BufferGuard`.
- Its inherited renderer offsets are not sufficient proof for Player-Beam's
  actor AABB chain, shader-color holder, mesh-data structure, or material
  argument.

### Revised confidence and next actions

The six shared code RVAs now have independent exact-fingerprint corroboration.
This closes part of the *address identity* question, but not the ABI,
prototypes, hook prologue safety, or object-layout questions. In particular,
the direct-reference warning for NormalTick remains: the independent profile
pins its code bytes, but this alone does not establish how the game dispatches
it or whether Player-Beam's detour prototype is correct.

Next:
1. Compare the external project's audited caller/argument handling for the
   shared render and tessellator routines, without copying unverified
   prototypes.
2. Resolve the actor predicate using its callers and the actual player-type
   discriminator; do not assume the current candidate means "is player".
3. Trace the nearby-actor result through a complete caller cleanup path and
   establish its concrete container/destructor before using it.
4. Verify the actor AABB component and renderer/material fields independently.

No runtime source, hook, pointer declaration, expected Build ID, or default
configuration was changed by this cross-check. The 1.26.71.1 profile remains
**not approved for installation/testing**.


## Comparison with the independent 1.26.71.1 renderer implementation (2026-12-17)

A further source-level comparison was made against
`TerserahGw/levimusic-android@e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`,
specifically `src/WorldLyrics3D.hpp`, `src/NativeProbeGuard.hpp`,
`src/NativeCandidate26711.hpp`, and `scripts/audit_native_26711.py`.

### What the comparison confirms

- The independent project declares the same broad C++ function-pointer shapes
  currently used here for tick, world render, tessellator begin/color/vertex,
  and immediate mesh submission.
- Its 1.26.71.1 selection path does more than compare the six shared function
  fingerprints. It also checks renderer-coordinate, tessellator-context,
  actor-layout and water-layout fingerprints, plus a set of constructor,
  material lookup/map, and destructor-related fingerprints.
- Its runtime guard refreshes `/proc/self/maps` and checks that memory ranges
  are readable, executable, or writable before selected native accesses.
  The guard's own comment correctly says mapped memory does not prove C++
  object type or lifetime.
- Its exact 1.26.71.1 path resolves the material-group global and rejects the
  profile if the extra material/layout checks fail. It does not silently
  treat the function-address fingerprints alone as complete ABI approval.

### What this does not prove for Player-Beam

The repeated C++ typedefs are corroboration of another implementation's
assumptions, not independent proof of the actual calling convention or safe
hook prologues. The external audit script fingerprints code and selected
branches; it does not audit Player-Beam's detour implementation.

The external source does not supply Player-Beam's
`ActorFetchNearbyActorsSorted` binding or its returned-container ownership
contract. Its `actorLayout` check is not a substitute for tracing this mod's
AABB component chain, and its material checks do not prove the current
`rendererPlayer + 0x1090` material argument is correct.

### Result and next work

This narrows the next investigation: compare the external renderer/tessellator
context checks against Player-Beam's field reads, then independently establish
the actor predicate, AABB source, nearby-actor result ownership, and material
argument. A read-only mapped-memory guard may prevent obvious invalid reads,
but it cannot make an incorrect offset or native type safe.

No runtime code, hook, function-pointer declaration, Build ID gate, or default
configuration was changed. The device's exact Build ID remains
`fe42af0577971740c92ff18cd32978ef4287d824`, while Player-Beam's current
gate still expects `c49cfa3e05869104c8915406b8865945b9d9c8a7`.
The 1.26.71.1 profile remains **not approved for installation/testing**.


## Corrected Build ID lineage for the device binary (2026-12-17)

A final comparison of the independent project's two version profiles resolves
the apparent Build ID discrepancy:

- `NativeCandidate26703.hpp` identifies Build ID
  `c49cfa3e05869104c8915406b8865945b9d9c8a7` as its **1.26.70.3** profile.
- `NativeCandidate26711.hpp` identifies Build ID
  `fe42af0577971740c92ff18cd32978ef4287d824` as its **1.26.71.1** profile.
- The latter is an exact match for the device library identity recorded in
  `docs/BINARY_COMPATIBILITY.md`. Its audit script checks the expected ELF
  identity, 27 fingerprint entries, selected branch targets, and the
  material-group global.
- The 1.26.71.1 profile inherits some renderer layout constants from the
  earlier layout namespace (including renderer-player, camera, and
  tessellator offsets). This is useful corroboration for those specific
  offsets, but is not a substitute for checking each access and object
  lifetime in Player-Beam.

This means Player-Beam's current `kExpectedGameBuildId` is stale for the
recorded 1.26.71.1 device binary: it still names the independent project's
1.26.70.3 profile. **Do not fix this by changing only the string.** The
current implementation also lacks the full 1.26.71.1 profile checks and still
has unresolved native contracts for actor identification, AABB access,
nearby-actor result ownership, material selection, shader-color state, and
detour ABI.

The safe next implementation step is to build a dedicated 1.26.71.1 profile
gate that requires the exact Build ID plus the relevant independent
fingerprints/layout checks, while keeping rendering hooks disabled until the
remaining Player-Beam-specific contracts are established. The old profile
must not be treated as a fallback for the 1.26.71.1 binary.

No runtime code or gate was changed in this documentation update.


## Details of the independent 1.26.71.1 runtime gate (2026-12-17)

A focused read of the independent implementation's profile-selection and
renderer-preparation path adds several concrete requirements to the porting
audit:

- It selects the 1.26.71.1 profile from the loaded ELF GNU Build ID, rather
  than treating a set of matching wildcard signatures as version identity.
- Before comparing each profile fingerprint, it verifies that the full byte
  range lies inside a readable/executable PT_LOAD segment of the loaded
  library. The Player-Beam scanner currently resolves unique patterns but
  does not provide this same exact-RVA profile gate.
- After selecting the profile, it checks additional exact-RVA fingerprints
  for renderer coordinates, tessellator context, actor layout (RVA
  `0x0f5b2d18`), water layout, material construction/lookup/use, and related
  dispatch/destruction paths. It also checks that the material-group pointer
  equals the expected global. A failed check rejects the renderer binding.
- The actor-layout fingerprint is evidence that a specific code region is
  expected for that build; it does not, by itself, identify Player-Beam's
  actor predicate, prove the AABB pointer chain, or establish ownership of
  the nearby-actor vector returned at `0x0f5b5c50`.

This comparison is a validation checklist, not permission to copy the other
project's function pointers or enable hooks. Player-Beam still needs its own
proof for each native read, call, and allocation lifetime. No runtime code,
Build ID constant, hook, or default setting was changed by this note.


## Reassessment of the actor-predicate candidate (2026-12-17)

A direct read of the saved exact-device disassembly artifact
(`minecraft-elf-report`, artifact `17065801704`) shows that the current
`ActorIsPlayer` label is not justified by the evidence.

At RVA `0x0f5909e0`, the first routine:
- reads fields at offsets `+0x10` and `+0x18` from its first argument;
- walks an indexed/hash-like table using those fields and values loaded through
  a secondary object;
- returns a boolean-like result in `w0`;
- reaches its return at `0x0f590a80`, after which a separate prologue begins
  at `0x0f590a84`.

The current wildcard pattern continues across that following prologue. The
routine's boolean return and table lookup do not establish that its argument
is an Actor or that the result means “is player”. The 71 direct references
show that it is widely called, not what its semantics are.

This materially weakens the current actor-filter path: `g_actorIsPlayer`
must not be treated as a verified player predicate. Before using it, inspect
representative callers and establish the argument's concrete type and the
meaning of the lookup key/result. A safer alternative is to find an explicit
player-list source with a verified owner and lifetime, rather than trying to
infer player identity from this boolean helper.

No runtime code, signature, hook, offset, Build ID gate, or default setting
was changed. The exact 1.26.71.1 profile remains rejected and is not approved
for installation/testing.


## CI result for the actor-predicate reassessment (2026-12-17)

The documentation-only commit `b1f89c834e18d6cdc02bc5d5b5a0fc11d05170f7`
completed its GitHub Actions run successfully:
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/50020280379
- Geometry tests: passed.
- Signature scanner tests: passed.
- Android ARM64 and ARMv7 package builds: passed.
- Artifact: `player-beam` (ID `17099619817`).

This validates that the current source still passes its existing tests and
packages for both ABIs. It does **not** validate the unresolved native runtime
contracts, and the commit changed documentation only. In particular, the
1.26.71.1 Build ID gate and actor identification remain unresolved; the
artifact is not approved for installation/testing on the recorded device.


## CI result for the follow-up audit record (2026-12-17)

The documentation commit `d589a3eea3800c0de4c2e582ee80de74219c961b`
completed GitHub Actions run `50021289757` successfully:
- Geometry tests: passed.
- Signature scanner tests: passed.
- Android ARM64 and ARMv7 package builds: passed.
- Artifact: `player-beam` (ID `17100920327`, SHA-256
  `b59d239af3ae4bfaebe70e3e35a61d0b0acc1d860841eabad59d6e16285af16d`).

This is a successful compile/package result, not runtime validation. The
artifact remains **not approved for installation/testing** on the recorded
1.26.71.1 device because the current Build ID gate is stale and the
actor-identification, AABB, allocation ownership, material, shader-color,
and detour contracts remain unresolved. No runtime hook was enabled by
this documentation update.


## BedrockTools source cross-check for renderer and actor offsets (2026-12-17)

A source-level comparison was made against the pinned BedrockTools revision
`4e44324d215987e1bef5cbe249151c844b678d1d`:

- `include/bedrocktools/sdk/offsets/Render.hpp` declares
  `LevelRendererPlayer::mCamPos = 0x61C`,
  `mSelectionBoxMaterial = 0x1090`,
  `ScreenContext::mColorHolder = 0x30`,
  `ScreenContext::mTessellator = 0xB0`,
  `ShaderColor::mDirty = 0x10`,
  `LevelRenderer::mLevelRendererPlayer = 0x440`, and
  `OverlayMesh::RenderMeshDataSize = 0x58`. These values match the
  corresponding constants currently used by Player Beam.
- `src/core/RenderState.hpp` confirms that the selection material argument
  is the address of the material field (not the pointer value stored there),
  and that shader color is saved/restored through the color-holder pointer
  with its dirty byte marked at +0x10.
- `include/bedrocktools/sdk/offsets/World.hpp` declares
  `Actor::mStateVectorComponent = 0x230`,
  `BuiltInActorComponents::mAABBShapeComponent = 8`, and
  `AABBShapeComponent::mAABB = 0`. This matches the current actor+0x230 /
  actor+0x238 pointer chain and the AABB copy from the second pointer.
- `src/modules/visual/hitbox.cpp` uses that same pointer chain, reads the
  AABB at component offset zero, uses the same renderer/camera/material/
  tessellator/shader offsets, and submits a 0x58-byte mesh-data buffer.

This closes the *source-reference consistency* question for these particular
fields and corrects the earlier uncertainty about why the material slot
address is passed. It does not independently prove those layouts in the
user's exact 1.26.71.1 binary: the cited BedrockTools revision is an earlier
reference baseline. Nor does it validate the Player Beam detour ABI, actor
predicate, nearby-actor container ownership, or the lifetime/readability of
native objects. The exact device profile must remain rejected until those
target-specific contracts are checked.

Pinned references:
- `https://github.com/QYCottage/BedrockTools/blob/4e44324d215987e1bef5cbe249151c844b678d1d/include/bedrocktools/sdk/offsets/Render.hpp`
- `https://github.com/QYCottage/BedrockTools/blob/4e44324d215987e1bef5cbe249151c844b678d1d/include/bedrocktools/sdk/offsets/World.hpp`
- `https://github.com/QYCottage/BedrockTools/blob/4e44324d215987e1bef5cbe249151c844b678d1d/src/core/RenderState.hpp`
- `https://github.com/QYCottage/BedrockTools/blob/4e44324d215987e1bef5cbe249151c844b678d1d/src/modules/visual/hitbox.cpp`

No runtime source, hook, function pointer, Build ID gate, or default setting
was changed by this cross-check.


## Latest package artifact verification (2026-12-17)

The package workflow for commit `d61e6efd2a3404fea93a6dc5360abe81527d2ae2`
completed successfully:
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/50040087104
- Geometry tests: passed.
- Signature scanner tests: passed.
- Android ARM64 and ARMv7 builds: passed.
- Artifact: `player-beam`, ID `17107579028`, SHA-256
  `6d22f64e6a8d917f97e1dc5a975289454cc1caf65fbd621abcd7bef7db893d71`.
- ARM64 package: `player_beam-v1.0.0-arm64-v8a.levipack` (272,675 bytes).
- ARMv7 package: `player_beam-v1.0.0-armeabi-v7a.levipack` (203,086 bytes).
- Both archives contain `libplayer_beam.so`, `manifest.json`, and the
  config/schema files. Their embedded configuration retains red
  `#FF2020`, width `1.2`, and `enabled: false`.
- Release publishing was skipped; these files are available as a workflow
  artifact, not a new GitHub Release.

The archive structure and ELF machine types were inspected after downloading
the artifact. This verifies packaging for AArch64 and ARMv7 only. It does not
verify runtime compatibility with the device's 1.26.71.1 binary. The current
profile gate and unresolved native ABI/object-lifetime issues remain blockers;
neither package is approved for installation/testing on that device.

No runtime code, hook, Build ID gate, or default configuration was changed
by this package verification.


## 1.26.71.1 actor-side cross-reference review (2026-12-17)

Reviewed the pinned public 1.26.71.1 ARM64 profile in
`TerserahGw/levimusic-android` at
`e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`, specifically
`src/NativeCandidate26711.hpp` and `scripts/audit_native_26711.py`.
The profile independently records the same exact target Build ID and SHA-256
as the user's device. Its static audit checks 27 exact instruction
fingerprints and selected branch/material references. In addition to the
renderer/tessellator fingerprints already noted above, it records these
actor-adjacent candidates:
- `isGliding` at RVA `0xf2d45d0` (the profile's audited entry is
  `0xf2d45d0`; the inherited 1.26.70.3 entry is different).
- `onGround` query at RVA `0xfaf4b70`.
- an actor-layout instruction fingerprint at RVA `0xf5b2d18`.
- water and solid-block query candidates at `0xf58f438` and
  `0xfcc7ea0` respectively.

This gives additional exact-build locations worth disassembling for actor
state and world-query context. It does **not** establish that the actor-layout
fingerprint is an actor identity predicate, does not prove that either query
returns a player classification, and does not document a nearby-actor vector's
C++ type/destructor/ownership. The 1.26.71.1 profile also inherits several
object offsets from its 1.26.70.3 base profile, so those inherited offsets
must not be treated as independently proven by this review.

Decision: no Player-Beam runtime code was changed. The expected Build ID,
hook enablement, and disabled-by-default config remain unchanged. Next
investigation is to trace callers and data flow around the actor-side
candidates and to establish a target-specific player enumeration and
container lifetime contract before any native hook can be enabled.

Pinned references reviewed:
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/NativeCandidate26711.hpp`
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/scripts/audit_native_26711.py`


## Player-Beam runtime source audit (2026-12-17)

Reviewed the current implementations in `src/mod/WorldRenderer.cpp`,
`src/mod/MyMod.cpp`, `src/mod/GameSignatureScanner.cpp`, and
`src/mod/GameSignatures.h` after the 1.26.71.1 reference review.

Concrete blockers confirmed in the checked-in source:

- `kExpectedGameBuildId` still names the older
  `c49cfa3e05869104c8915406b8865945b9d9c8a7` binary. The user's
  1.26.71.1 Build ID is different, so the existing gate correctly refuses
  to install hooks. This must not be bypassed by changing only the string.
- `NormalTick` is currently cast to `void (*)(void*)` and treated as an
  actor-specific tick in `tickDetour`. The candidate address/fingerprint
  does not yet prove that this function receives an Actor pointer or that
  its callback ABI matches this typedef. Installing this hook before
  call-site/virtual-dispatch analysis would risk invalid object reads.
- `ActorIsPlayer` is called through `bool (*)(void*)`, but the candidate's
  semantic meaning and exact return contract are still unresolved. A unique
  byte-pattern match proves uniqueness of bytes, not the meaning or ABI of
  the function.
- `ActorFetchNearbyActorsSorted` is represented as a three-pointer vector
  of `{actor, distanceSquared}` records. The source then releases
  `actors.begin` through the dynamically resolved `_ZdlPv`. The exact
  target's element layout, allocator/deallocator pairing, and ownership
  transfer/destruction contract have not been proven. This release must
  remain disabled until those facts are established.
- `readActorAabb` reads both actor+0x230 and actor+0x238, but only uses the
  second pointer. The source-reference comparison supports a plausible
  component chain, yet the first read does not currently validate the
  relationship between the state-vector component and the AABB component.
  The exact 1.26.71.1 object layout and safe-read behavior still need proof.
- Renderer/tessellator function pointer typedefs and the detour callback
  prototypes are assigned from candidate addresses without target-specific
  call-site proof. Matching instruction fingerprints do not establish
  parameter order, hidden return parameters, register usage, or safe
  trampoline relocation.

The source audit found no basis for safely enabling the renderer on the
recorded device. No runtime code, signatures, Build ID gate, or config
defaults were changed. The red box appearance settings remain
`#FF2020` and width `1.2`, with `enabled: false`.

### CI result for the preceding documentation commit

Commit `8bd4957fb71e0827c18d4e5e463cf6dc080e72f5` completed workflow
run `50041641098` successfully. Its geometry tests, signature scanner
tests, Android build/package step, and artifact upload all passed. The
release-publishing step was skipped. This is a compile/package result only,
not evidence of in-game runtime compatibility.

Next work: obtain and inspect the exact target ELF, trace the candidate
functions' callers and register/data flow, identify the real player
enumeration source, and establish the vector's exact destruction contract
before creating a dedicated 1.26.71.1 profile.


## Additional BedrockTools source-contract cross-check (2026-12-17)

Reviewed the pinned BedrockTools revision
`4e44324d215987e1bef5cbe249151c844b678d1d` more deeply, including
`src/core/GameHooks.cpp`, `src/modules/visual/hitbox.cpp`,
`src/modules/hud/tablist.cpp`, and the nearby-actor wrapper.

This narrows several source-level questions:

- `GameHooks.cpp` declares `NormalTickFn = void(*)(void*)`; its
  `tickDetour(void* actor)` calls the original and publishes a
  `LocalPlayerTickEvent` containing that same pointer. This is a direct
  precedent for the Player-Beam tick callback shape and intended local-player
  use, rather than merely a matching function fingerprint.
- `ActorIsPlayer` is declared as `bool(*)(void*)` and used consistently
  in the tablist, hitbox, and skin-stealer modules. This supports the
  predicate's source-level meaning and calling convention in that reference
  project.
- `NearbyActors.hpp` defines a three-pointer native vector and a
  16-byte `{Actor*, float distanceSquared}` entry. The wrapper disables
  copying, exposes a span over `[begin,end)`, and its destructor releases
  `begin` through the function resolved from `_ZdlPv`. The hitbox module
  scopes this wrapper around its iteration, so the allocation is released
  once after use in that implementation.

These references make the current Player-Beam typedefs and vector model
plausible and internally consistent with BedrockTools; they are stronger
than the earlier fingerprint-only evidence. They still do not prove that
the same function bodies, object contracts, or allocator behavior are
unchanged in the user's exact 1.26.71.1 binary. The reference revision is
not a target-specific 1.26.71.1 audit, and Player-Beam's own hooks still
need their target call sites/prologues and lifetime behavior checked before
activation. In particular, do not update the Build ID gate or enable hooks
based on this cross-reference alone.

Pinned references:
- `https://github.com/QYCottage/BedrockTools/blob/4e44324d215987e1bef5cbe249151c844b678d1d/src/core/GameHooks.cpp`
- `https://github.com/QYCottage/BedrockTools/blob/4e44324d215987e1bef5cbe249151c844b678d1d/src/modules/visual/hitbox.cpp`
- `https://github.com/QYCottage/BedrockTools/blob/4e44324d215987e1bef5cbe249151c844b678d1d/src/modules/hud/tablist.cpp`
- `https://github.com/QYCottage/BedrockTools/blob/4e44324d215987e1bef5cbe249151c844b678d1d/src/sdk/world/NearbyActors.hpp`
- `https://github.com/QYCottage/BedrockTools/blob/4e44324d215987e1bef5cbe249151c844b678d1d/src/sdk/world/NearbyActors.cpp`

No runtime code, signatures, Build ID gate, or default configuration
was changed by this source-contract cross-check.



## Nearby-actor query argument cross-check (2026-12-17)

A focused reread of the pinned BedrockTools hitbox implementation and its
nearby-actor wrapper confirms that Player-Beam's query arguments were copied
from an established source-level usage pattern:

- BedrockTools declares `kMobActorType = 0x100` and calls
  `NearbyActors{localPlayer, {30.0f, 30.0f, 30.0f}, kMobActorType}`.
  Player-Beam uses the same actor-type value, extent, and argument order.
- BedrockTools iterates the returned 16-byte actor/distance records, skips
  null/self entries, and calls its `Actor_isPlayer` predicate to separate
  players from other entities. This confirms that the query is intended to
  provide a broader nearby-actor set, with player classification applied
  afterward; `0x100` should not be reinterpreted as a player-only filter.
- Its AABB helper checks the state-vector component and AABB component before
  reading the AABB, matching the component-chain shape used by Player-Beam.
  The pinned source also confirms that the first component pointer is a
  validity prerequisite, not an unused value.

This closes a source-reference question about the query's third argument and
the intended filtering sequence. It does not establish that the exact
1.26.71.1 implementation preserves the same argument semantics, record
layout, component offsets, or allocator behavior. The native vector's
ownership/destructor contract and all target-specific ABI checks remain open.
No runtime source, signature, hook, Build ID gate, or config default changed.

Pinned references:
- `https://github.com/QYCottage/BedrockTools/blob/4e44324d215987e1bef5cbe249151c844b678d1d/src/modules/visual/hitbox.cpp`
- `https://github.com/QYCottage/BedrockTools/blob/4e44324d215987e1bef5cbe249151c844b678d1d/src/sdk/world/NearbyActors.hpp`
- `https://github.com/QYCottage/BedrockTools/blob/4e44324d215987e1bef5cbe249151c844b678d1d/src/sdk/world/NearbyActors.cpp`



## Exact-build actor-layout reference trace (2026-12-17)

A further review of the pinned Aurelis Lyra 1.26.71.1 profile
(`TerserahGw/levimusic-android`, commit
`e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`) traced how its
actor-adjacent fingerprint is actually used, rather than treating the
fingerprint as a player predicate.

Findings:

- `NativeCandidate26711.hpp` binds the exact device Build ID and SHA-256,
  and contains seven primary bindings. Six correspond to the renderer/tick/
  tessellator/mesh candidate addresses already audited for Player-Beam.
  Its seventh binding is at RVA `0x902bccc`, not the Player-Beam
  `ClientInstanceGetLocalPlayer` candidate at `0x090d801c`.
- The same profile separately defines `actorLayout` at RVA
  `0xf5b2d18`, with an exact instruction fingerprint. In
  `WorldLyrics3D.hpp`, the 1.26.71.1 preflight requires that fingerprint,
  along with render-coordinate, tessellator-context, water-layout and
  material ABI checks, before proceeding to install its tick/render hooks.
- This shows that another native project treats this exact-build
  actor-adjacent code site as a necessary compatibility guard. It does not
  identify that site as `ActorIsPlayer`, prove a player enumeration API,
  or establish the nearby-actor result's element type or destruction path.
- The reference profile's 1.26.71.1 profile inherits renderer/player,
  camera, tessellator, rotation and level offsets from its 1.26.70.3 base.
  The source explicitly verifies some additional 1.26.71.1-specific
  actor/world/material sites, but inheritance is not independent proof of
  every inherited field offset.

This trace is useful for narrowing the exact-build comparison, but it does
not close Player-Beam's runtime blockers. In particular, do not substitute
RVA `0xf5b2d18` or `0x902bccc` for the unresolved player predicate or
local-player accessor without tracing their full callers and data flow.
No runtime code, signature, Build ID gate, hook, or config default was
changed.

Pinned references:
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/NativeCandidate26711.hpp`
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/WorldLyrics3D.hpp`



## Scope audit of the independent 1.26.71.1 profile (2026-12-17)

Reopened the exact external profile and its audit script at
`TerserahGw/levimusic-android@e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`,
rather than relying on the earlier summary.

The 1.26.71.1 header contains seven primary bindings: the six shared
renderer/tessellator candidates plus `0x902bccc`. The audit script derives
the material-group address `0x141bece8` from that seventh binding and
checks its data-segment placement. It is therefore a material-group
reference, not an actor/player predicate. The additional actor-adjacent
fingerprints (`isGliding`, `onGround`, and `actorLayout`) are separate
observations; none is identified by the script as an actor-is-player
function, nor does the script validate a nearby-actor result container.

The 1.26.71.1 header explicitly imports the renderer-player, camera,
tessellator, rotation, and level offsets from the 1.26.70.3 header. The base
header lists actor state-vector and other world offsets, but those inherited
constants are not re-derived by the 1.26.71.1 script. This means the exact
Build ID/hash and the target's renderer instruction fingerprints are
well-supported, while inherited object layouts and actor-side semantics
remain a separate evidence gap.

A second check against Player-Beam's own source confirms the current
`GameSignatureScanner.h` still gates on the 1.26.70.3 Build ID
`c49cfa3e05869104c8915406b8865945b9d9c8a7`, while the device's 1.26.71.1
identity is `fe42af0577971740c92ff18cd32978ef4287d824`. The mismatch is
intentional fail-closed behavior. Do not change the expected ID until a
complete target profile and runtime ABI checks exist.

Decision: no runtime code, signatures, hooks, Build ID gate, or configuration
defaults changed. In particular, the 1.26.71.1 profile is not sufficient
evidence to enable Player-Beam. Remaining blockers include exact player
identification/enumeration, actor/component layouts, nearby-vector ownership
and deallocation, and the callback/trampoline ABI for every hook.

Pinned files reviewed:
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/NativeCandidate26711.hpp`
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/NativeCandidate26703.hpp`
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/scripts/audit_native_26711.py`
- `https://github.com/UnsungBaker/Player-Beam/blob/prototype/player-boxes/src/mod/GameSignatureScanner.h`



## CI rebuild after profile-scope audit (2026-12-17)

Workflow run `50045997534` for commit
`d83ab7ddc1fa6bf7c1d19124926bf692c0e922f5` completed successfully.
The job log confirms both native test executables ran before the Android
build: `PlayerBoxGeometryTests.cpp` and `SignatureScannerTests.cpp`.
The ARM package build and `.levipack` artifact upload also completed.

Artifact:
- ID: `17111865789`
- Name: `player-beam`
- SHA-256: `b033d7e24db3baaf08a6e51d457c3c9e9aa0c64ac2cfa69a2f9640dda3f3f7df`
- Workflow: `https://github.com/UnsungBaker/Player-Beam/actions/runs/50045997534`

This verifies that the current source compiles, the existing geometry and
signature-scanner tests pass, and the package artifact is produced. It does
not establish compatibility with the device's 1.26.71.1 binary: the scanner
still expects the 1.26.70.3 Build ID and therefore continues to fail closed
on the user's target version. Artifact generation is not a recommendation
to install or test this build on that target.



## Independent 1.26.71.1 profile inheritance review (2026-12-17)

Reviewed the public reference profile at
`TerserahGw/levimusic-android`, commit
`e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`:

- `src/NativeCandidate26711.hpp` declares the same target Build ID and
  SHA-256 as the supplied device library.
- Its six shared renderer/tick/tessellator/mesh candidate RVAs match the
  addresses already identified in this audit. The seventh primary binding is
  a different material-related function; it is not an `ActorIsPlayer`
  binding.
- The 1.26.71.1 profile imports `rendererPlayer`, `camera`,
  `tessellator`, `rotation`, `level`, and the other object offsets from
  `NativeCandidate26703.hpp` (the 1.26.70.3 profile). That inherited header
  documents its layout offsets as cross-checked against a 1.26.66.1 code path,
  rather than presenting fresh 1.26.71.1 field-access evidence for every
  offset.
- The 1.26.71.1 header adds fingerprints for `isGliding`, `onGround`,
  camera basis, water/solid queries, and an `actorLayout` candidate. These
  are useful independent code-location clues, but the header does not identify
  the candidate at `0xf5909e0` as an is-player predicate or establish the
  nearby-actor result's concrete C++ type and destruction contract.

### Consequence for Player-Beam

This reference profile strengthens confidence that the six shared RVAs are
real code locations in the exact target binary. It does not close the
Player-Beam-specific ABI gaps: function prototypes and hook prologues,
player identification, actor/AABB component semantics, or nearby-actor
container ownership. In particular, copying the inherited layout constants
or treating `actorLayout` as proof of the current `ActorIsPlayer` candidate
would overstate the evidence.

No runtime source, Build ID gate, hook, or config default was changed. The
1.26.71.1 profile remains blocked from installation/testing until those
contracts are independently established.



## Recheck of exact-build reference preflight and successful CI (2026-12-17)

The latest Player-Beam build workflow, run `50047632048` for commit
`947596c2b5fada0add0c515306aaa022d48c6949`, completed successfully.
Its single build job reports successful geometry tests, signature-scanner
tests, Android build-tools setup, package build, and artifact upload.
Artifact ID: `17114125392`; SHA-256:
`5c362aee77faf859340e9f4bb7465e871c287a98d85a06b65013636f198ffb23`.
This is build/test evidence only, not a runtime compatibility result.

A final targeted read of `WorldLyrics3D.hpp` in the independent
`TerserahGw/levimusic-android` reference at commit
`e1d6ea5cf2f01ce2d30ff804e066d99a1a873660` clarifies the role of its
1.26.71.1 `actorLayout` fingerprint:

- The exact-build preflight checks `actorLayout` together with render,
  tessellator, water-layout, constructor, material lookup/map/use, and
  deletion fingerprints before installing hooks.
- The profile then installs its tick and render hooks. The inspected
  `tickHook(void* player)` treats the hook argument as the player candidate
  and reads position, rotation, world and ECS-related fields; it does not
  enumerate nearby actors or call an `ActorIsPlayer` predicate.
- Therefore, this reference demonstrates a separate exact-build guard and
  a tick-argument-based player observation strategy. It does not prove that
  Player-Beam's `0xf5909e0` candidate is a player predicate, that the
  nearby-actor API returns the assumed vector, or that its result can be
  freed with the currently selected deallocator.
- Its exact-build profile also reuses inherited object offsets from the
  1.26.70.3 header, so this does not independently validate all those fields
  for 1.26.71.1.

No runtime code, signature, Build ID gate, hook, or config default changed.
The target remains deliberately fail-closed: the local scanner expects the
1.26.70.3 Build ID, and the unresolved 1.26.71.1 actor identification,
container ownership, component layout, and hook ABI contracts remain
blocking issues.

References:
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/WorldLyrics3D.hpp`
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/NativeCandidate26711.hpp`
- `https://github.com/UnsungBaker/Player-Beam/actions/runs/50047632048`


## Source-level guard review and CI rebuild #128 (2026-12-17)

Reviewed the active implementation files on `prototype/player-boxes`:
- `src/mod/GameSignatureScanner.h`
- `src/mod/GameSignatures.h`
- `src/mod/GameSignatureScanner.cpp`
- `src/mod/WorldRenderer.cpp`
- `src/mod/MyMod.cpp`
- `src/mod/Config.h`

The source review confirms the fail-closed behavior is still intact:
- `kExpectedGameBuildId` remains the 1.26.70.3 value
  `c49cfa3e05869104c8915406b8865945b9d9c8a7`; it does not match the
  supplied 1.26.71.1 device library.
- `startWorldRenderer` refuses to scan or install hooks unless the loaded
  library Build ID equals that expected value.
- The config default remains `enabled=false`.
- The eight signatures in `GameSignatures.h` are still explicitly described
  as reference patterns for the earlier 1.26.70 build; they have not been
  promoted to a 1.26.71.1 profile.
- The current source still contains the unapproved assumptions previously
  recorded: actor predicate, nearby-actor result wrapper/deallocator,
  renderer/component offsets, function-pointer prototypes, and hook targets.
  No code change was made to bypass those checks.

The newer reference profile was also re-read directly. Its 1.26.71.1
`NormalTick` binding shares the same candidate RVA, but its tick callback
uses the callback argument as the player candidate. It does not validate
Player-Beam's separate nearby-actor enumeration and filtering path. This is
a useful alternative research lead, not enough evidence to change the current
hook or its ABI.

### CI run #128

Workflow run `50048737404`, for commit
`dd1e517966f847d2d1035706af8b4c6285310ee0`, completed successfully:
- Geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK/build-tools setup: passed.
- ARM package build: passed.
- Artifact upload: passed.
- Release publishing: skipped (not a release run).

Artifact:
- ID: `17112946932`
- Name: `player-beam`
- SHA-256: `fde148f2c431e51a5c7d7bf288ccd03425b0639e8c81ac420356b0ffe0b957ee`
- Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50048737404

This confirms compilation, existing automated tests, and packaging only. It
does not demonstrate runtime compatibility with 1.26.71.1. Do not install
or test with hooks enabled on that target yet.

### Next checks

1. Trace the tick candidate's exact call/virtual-dispatch path and establish
   its callback ABI and whether it can safely publish the local player.
2. Identify a target-specific, reliable player enumeration/identity source;
   compare a tick-argument strategy against the current nearby-actor path.
3. Finish the nearby-actor function's caller-side lifetime/destructor trace.
4. Validate actor/AABB and renderer/tessellator/material layouts at the exact
   target, then check hook prologue relocation before creating a separate
   1.26.71.1 profile.

No runtime code, signatures, Build ID gate, hook, or config default changed.


## CI rebuild #129 and actor-layout cross-reference (2026-12-17)

Workflow run `50050154140` for commit
`4be2495eafd7297d06846eccc38eda375f420f60` completed successfully.
The build job reports:
- Player-box geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK and build-tools setup: passed.
- ARM package build: passed.
- Artifact upload: passed.
- Release publishing: skipped (not a release run).

Artifact:
- ID: `17115226218`
- Name: `player-beam`
- SHA-256: `4358ed7370baa3a5a8e3503f8cca1458476c9e2654d853dbbead01281c591337`
- Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50050154140

This is a successful compile/test/package result only. It is not runtime
compatibility evidence for Minecraft 1.26.71.1.

### Additional public-source cross-reference

A repository-wide GitHub code search found the same 1.26.71.1
`actorLayout` fingerprint at RVA `0xf5b2d18` in the pinned
`TerserahGw/levimusic-android` profile and in
`dip-playzzz/LeviTunes` at commit
`97c341a6a1150be4405989440f881553a1eba0e0` (`src/WorldTables.inc`).
This adds evidence that the fingerprint is intentionally reused as an
exact-build preflight check by more than one public project. Neither source
assigns it the semantics of an is-player predicate, and neither establishes
the nearby-actor result's concrete C++ type or destruction contract.
A targeted search for the Player-Beam candidate RVA `0xf5909e0` together
with `ActorIsPlayer` returned no public code matches; absence from search
results is not proof that no such implementation exists.

No runtime code, signatures, Build ID gate, hook, or config default changed.
The 1.26.71.1 profile remains blocked until player identification,
container ownership, component layouts, and hook ABI/prologue checks are
independently established.


## CI rebuild #130 and tick-argument strategy comparison (2026-12-17)

Workflow run `50051585513` tested the current branch-head commit
`05f65e61c39c760140e9cea2da9e344798d8f92c` and completed successfully.
The build job reports:
- Player-box geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK/build-tools setup: passed.
- ARM package build: passed.
- Artifact upload: passed.
- Release publishing: skipped (not a release run).

Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50051585513

This confirms source compilation, the existing automated tests, and package
generation. It does not establish runtime compatibility with the target
1.26.71.1 binary.

### Recheck of the independent tick-hook reference

At pinned commit
`TerserahGw/levimusic-android@e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`,
`src/WorldLyrics3D.hpp` declares a `TickFn = void(*)(void*)` and a
`tickHook(void* player)` that calls the original function with the same
argument, then reads player-related state from that argument. Its 1.26.71.1
profile selects the same tick candidate RVA already recorded in this audit.

This is additional source-level precedent for a one-pointer tick callback and
for treating that callback argument as a local-player candidate in that
separate project. It is not proof of Player-Beam's exact detour ABI, hook
relocatability, or player identity semantics in the target binary. It also
does not solve Player-Beam's requirement to draw boxes around *other* players:
the reference tick path observes the callback argument and does not establish
a complete nearby-player enumeration contract.

The same reference performs separate exact-build checks for its
`actorLayout`, renderer, tessellator, material, and deletion bindings before
enabling its renderer path. That strengthens the case for independent
preflight checks, but does not validate Player-Beam's current
`ActorIsPlayer` candidate or its nearby-actor result ownership.

### Current implementation risks confirmed by source review

The active `WorldRenderer.cpp` still:
- calls the nearby-actor candidate and interprets its return as a
  three-pointer vector of `{actor, distanceSquared}` entries;
- filters entries through the unverified `ActorIsPlayer` candidate;
- releases the returned buffer through the resolved `_ZdlPv` symbol;
- reads actor state/AABB data using the currently unverified component chain;
- installs tick and render hooks using function-pointer prototypes that have
  not yet been independently proven against the exact target call sites.

No runtime source, signature, Build ID gate, hook, or config default changed.
The 1.26.71.1 profile remains fail-closed and is not ready for installation or
device testing.

### Next checks

1. Trace the nearby-actor function's exact target caller and identify the
   concrete result layout and ownership/destructor path.
2. Resolve the target-specific player predicate or another complete
   multiplayer actor enumeration path.
3. Validate actor state/AABB component access and renderer/tessellator
   arguments against exact target call sites.
4. Inspect hook prologues and detour relocation requirements before enabling
   any 1.26.71.1 runtime hook.


## CI rebuild #131 and exact binary provenance check (2026-12-17)

Workflow run `50052431609` tested commit
`47dea7c8397f490a0c1902c9a542a7fe9b80e919` and completed successfully.
The build job reports:
- Player-box geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK setup: passed.
- Android build-tools installation: passed.
- ARM package build: passed.
- Artifact upload: passed.
- Release publishing: skipped (not a release run).

Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50052431609

Artifact:
- ID: `17116910271`
- Name: `player-beam`
- Size: 471,497 bytes
- SHA-256: `dee3f0743caf99990b7d1a30c735f6e86c735fe1759f9a42b97024edfafa6f87`

The repository's `binary-test2` release still contains the supplied
`libminecraftpe.so` asset (340,430,632 bytes), with SHA-256
`7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`.
This matches the exact 1.26.71.1 device binary fingerprint already recorded
in this audit. The asset is available as release provenance, but this check
did not disassemble or independently validate its native call sites.

A fresh source check of `GameSignatures.h`, `GameSignatureScanner.h`,
`WorldRenderer.cpp`, and `MyMod.cpp` confirms:
- the active Build ID gate still expects the older
  `c49cfa3e05869104c8915406b8865945b9d9c8a7`;
- the signature comments still identify the patterns as 1.26.70-era
  candidates;
- the config remains disabled by default;
- no 1.26.71.1 profile or runtime hook was enabled by this CI result.

The successful build proves compilation, the current automated tests, and
package generation only. It does not prove runtime compatibility with
1.26.71.1. Keep the exact-build gate and disabled default unchanged until
the actor identity/enumeration, nearby-result ownership, component layouts,
renderer arguments, and detour ABI/prologue contracts are verified.

No runtime source, signature, Build ID gate, hook, or config default changed.



## CI rebuild #132 and independent 1.26.71.1 actor-layout cross-check (2026-12-17)

Workflow run `50054466155` tested branch-head commit
`a6698d8abcaf544a80f4598bc15ea898858713c4` and completed successfully.
The build job reports:
- Player-box geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK/build-tools setup: passed.
- ARM package build: passed.
- Artifact upload: passed.
- Release publishing: skipped (not a release run).

Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50054466155

Artifact:
- ID: `17118225663`
- Name: `player-beam`
- Size: 471,496 bytes
- SHA-256: `f341f8f1e024f272a8cdf091506bcb1b1d7801e05f6304d707fc1e61c9a3722b`

### Pinned public profile review

Reviewed
`TerserahGw/levimusic-android@e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`,
specifically `src/NativeCandidate26711.hpp`,
`src/NativeCandidate26703.hpp`, and `src/WorldLyrics3D.hpp`.

The 1.26.71.1 profile declares the same target Build ID
`fe42af0577971740c92ff18cd32978ef4287d824` and SHA-256
`7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`.
It includes a dedicated `actorLayout` byte-pattern preflight at RVA
`0xf5b2d18`, checked alongside renderer, material, and other bindings.
This is useful independent evidence for that exact-build fingerprint, but
the pattern is not labeled or used as an is-player predicate.

The 1.26.71.1 profile imports shared object offsets from its 1.26.70.3
base profile, including renderer-player, camera, tessellator, state-vector,
rotation, and level offsets. The newer profile therefore does not
independently establish all those object layouts for 1.26.71.1.

Its tick callback is declared as `void(*)(void*)`; the callback invokes
the original with the same argument and reads local-player state from that
argument. This remains source-level precedent from a separate project,
not proof of Player-Beam's target detour ABI or hook-prologue safety, and it
does not enumerate remote players.

The reference review therefore does not resolve Player-Beam's key blockers:
the semantics of the `ActorIsPlayer` candidate, complete remote-player
enumeration, nearby-result concrete type and ownership, or target-specific
actor component/AABB layout.

No runtime source, signature, Build ID gate, hook, or config default changed.
Keep the 1.26.71.1 path fail-closed and disabled until those contracts are
independently established. CI success proves compilation, existing tests,
and artifact packaging only; it is not runtime compatibility evidence.


## CI rebuild #133 and focused active-source review (2026-12-17)

Workflow run `50055299147` tested commit
`f9eeef1ea57ba38e69cb5e92c3a0052ac42e4605` and completed successfully.
The build job reports:
- Player-box geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK/build-tools setup: passed.
- ARM package build: passed.
- Artifact upload: passed.
- Release publishing: skipped (not a release run).

Artifact:
- ID: `17117862032`
- Name: `player-beam`
- Size: 471,452 bytes
- SHA-256: `9bbd1e407946f8a668b3f3c112b2b453fd453e9eb176175f7a3f0dc4d073ddd6`
- Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50055299147

This confirms the current branch compiles, passes its existing automated tests, and
packages successfully. It does not establish runtime compatibility with Minecraft
1.26.71.1.

### Additional active-source review

Re-read the current `WorldRenderer.cpp`, `GameSignatures.h`,
`GameSignatureScanner.cpp`, and `GameSignatureDiagnostics.cpp`.

The review confirms these unresolved assumptions are active implementation
contracts, not merely documentation concerns:

- `tickDetour(void* actor)` treats any callback argument accepted by the
  unresolved `ActorIsPlayer` candidate as the local-player snapshot. The
  source does not independently establish that this tick target is invoked
  only for the local player. If it is invoked for multiple player actors,
  the snapshot can be overwritten by another player. A target-specific local
  player identity source or verified callback contract is required.
- The nearby-actor return is interpreted as a three-pointer vector of
  `{actor, distanceSquared}` entries, and `BufferGuard` releases
  `begin` through `_ZdlPv`. The exact target's returned container,
  allocation provenance, and ownership transfer remain unproven.
- The actor identity candidate is called as `bool(void*)`, and the AABB
  path reads a pointer at actor offset `0x238`; neither semantic nor
  component layout has been proven against exact 1.26.71.1 call sites.
- Renderer/tessellator/material/shader-color layouts and hook callback
  prototypes remain source-reference-derived rather than fully verified
  against the target ELF.

The scanner still expects the 1.26.70.3 Build ID
`c49cfa3e05869104c8915406b8865945b9d9c8a7`. The config remains disabled
by default. No runtime code, signatures, Build ID gate, hook, or config
default was changed.

### Next blocking checks

1. Prove whether the tick target receives only the local player or identify
   a reliable local-player pointer source.
2. Establish the exact nearby-result C++ layout, allocator, and destructor
   contract in the 1.26.71.1 ELF.
3. Resolve player identity and actor/AABB component semantics from exact
   target callers and data access.
4. Verify renderer arguments and hook prologue relocation before creating
   and enabling a dedicated 1.26.71.1 profile.

Until then, keep the current fail-closed Build ID gate and disabled default.
Do not install or device-test with hooks enabled on 1.26.71.1.


## CI rebuild #134 and confirmation of fail-closed target gate (2026-12-17)

Workflow run `50056292733` tested commit
`9619a37a538c05c27925f97eddaf687a69ac3cd1` and completed successfully.
The build job reports:
- Player-box geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK/build-tools setup: passed.
- ARM package build: passed.
- Artifact upload: passed.
- Release publishing: skipped (not a release run).

Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50056292733

The run confirms the documentation-only audit commit did trigger CI and that
the current source still compiles, passes the existing tests, and packages.
It does not provide runtime compatibility evidence.

### Exact-build gate recheck

Re-read the active `GameSignatureScanner.h`, `GameSignatures.h`,
`WorldRenderer.cpp`, and `GameSignatureDiagnostics.cpp` at the tested
branch head. The active gate still expects
`c49cfa3e05869104c8915406b8865945b9d9c8a7`, while the supplied
1.26.71.1 binary is identified by
`fe42af0577971740c92ff18cd32978ef4287d824` and SHA-256
`7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`.

The signatures remain explicitly sourced from the 1.26.70-era
BedrockTools reference. They are not a dedicated 1.26.71.1 profile.
The separate public 1.26.71.1 profile reviewed earlier supplies useful
fingerprints for several shared code locations, but it does not establish
Player-Beam's actor predicate, nearby-result ownership, or complete
multiplayer actor enumeration.

No runtime source, signature, Build ID gate, hook, or config default changed.
The 1.26.71.1 path remains blocked and fail-closed. Do not install or
device-test with runtime hooks enabled until the native contracts listed
above are verified.


## CI rebuild #134 and renewed exact-profile cross-check (2026-12-17)

Workflow run `50056292733` tested the documentation update at branch head
`9619a37a538c05c27925f97eddaf687a69ac3cd1` and completed successfully.
The build job reports:
- Player-box geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK/build-tools setup: passed.
- ARM package build: passed.
- Artifact upload: passed.
- Release publishing: skipped (not a release run).

Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50056292733

This confirms compilation, the existing automated tests, and package generation
for the current branch. It is not runtime compatibility evidence.

### Additional inspection of the independent 1.26.71.1 profile

Re-read the pinned `NativeCandidate26711.hpp`,
`NativeCandidate26703.hpp`, and `WorldLyrics3D.hpp` from
`TerserahGw/levimusic-android@e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`.

The 1.26.71.1 profile confirms the exact target Build ID and SHA-256 already
recorded above. Its seven primary bindings include the relocated tick,
render, tessellator, mesh-submission, and an additional function at RVA
`0x902bccc`. That seventh binding is not labeled as Player-Beam's
`ActorIsPlayer` predicate and cannot be substituted for it.

The profile also contains an `actorLayout` fingerprint at RVA
`0xf5b2d18`. This is a useful exact-build preflight fingerprint, but the
profile does not identify it as an is-player function, nor does the
fingerprint alone establish Player-Beam's actor/AABB pointer chain or
container ownership. The shared state-vector offset `0x230` is inherited
from the 1.26.70.3 base profile, rather than independently re-derived in
that 1.26.71.1 header.

### Further source-level concern

In the active `readActorAabb` implementation, the pointer read from
`actor + 0x230` is stored as `componentBase` and only checked for
plausibility; the AABB read then uses a separate pointer from
`actor + 0x238`. This may match an engine layout, but the current audit
does not yet have exact 1.26.71.1 caller/data-flow evidence proving that
interpretation. Keep both accesses disabled behind the existing
fail-closed runtime gate until the actual component lookup path is traced.

No runtime source, signatures, Build ID gate, hook, or config default changed.
The active signature table still describes 1.26.70-era candidates and the
scanner still expects the 1.26.70.3 Build ID. Do not install or device-test
with hooks enabled on 1.26.71.1.

### Remaining blocking work

1. Disassemble the exact target callers/data flow for actor identity and
   component/AABB retrieval.
2. Establish the nearby-actor return type, allocation provenance, and
   destruction contract from the target ELF.
3. Verify the render callback arguments and both hook prologues/relocation
   requirements.
4. Only then add an exact 1.26.71.1 profile with independent fingerprints
   and enable a runtime test path.


## AABB component-chain cross-check (2026-12-17)

Re-inspected the pinned BedrockTools reference implementation at
`QYCottage/BedrockTools@4e44324d215987e1bef5cbe249151c844b678d1d`:
- `Actor::mStateVectorComponent = 0x230`.
- `BuiltInActorComponents::mAABBShapeComponent = 8`.
- `AABBShapeComponent::mAABB = 0`.
- Its `Actor::bounds()` and hitbox module read the component pointer at
  `actor + 0x230 + 8`, then read the AABB at component plus zero.
- Its hitbox callback records the tick-hook argument as the local player;
  its higher-level event is explicitly named `LocalPlayerTickEvent`.

This cross-check means the current Player-Beam chain
`actor + 0x230` (built-in component base plausibility check), then
`actor + 0x238` (AABB component pointer), then AABB bytes at offset zero,
is consistent with this pinned source reference. The apparently unused
`componentBase` check is redundant but is not evidence of a wrong AABB
offset. No code change is justified from this comparison alone.

The same limitation remains: BedrockTools is a source-reference baseline,
not a proof that all these offsets and callback semantics are unchanged in
the exact 1.26.71.1 binary. The external 1.26.71.1 profile's inherited
layout fields do not independently prove this complete component chain.
Keep the exact-build runtime gate closed pending target-specific data-flow
confirmation.


## CI rebuild #137 and external tick-hook scope check (2026-12-17)

The documentation-only AABB audit update at commit
`a0bdf8ae83e95af5d532ed63985f21c63b003202` triggered workflow
`50061833997` and completed successfully.

Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50061833997

The build job reports:
- Player-box geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK/build-tools setup: passed.
- ARM package build: passed.
- Artifact upload: passed.
- Release publishing: skipped (not a release run).

Artifact:
- ID: `17120012432`
- Name: `player-beam`
- Size: 471,451 bytes
- SHA-256: `e8f7462636394ba95e1adc0069e07f37c5a278c2995946a7fe22095696eab75e`
- Expires: 2027-03-17
- Download: https://github.com/UnsungBaker/Player-Beam/actions/runs/50061833997/artifacts/17120012432

This verifies the branch still compiles, passes its existing tests, and
packages. It does not verify in-game hook behavior or exact-build ABI.

### Recheck of the independent 1.26.71.1 tick-hook implementation

At the pinned external commit
`TerserahGw/levimusic-android@e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`,
the 1.26.71.1 profile uses the same generic `TickFn=void(*)(void*)`
and a `tickHook(void* player)` that calls the original function before
reading the supplied object's rotation, state vector, world, and ECS
fields. Its exact-profile preflight also checks the `actorLayout`
fingerprint at RVA `0xf5b2d18`.

This is useful independent evidence that another project treats its
tick-hook argument as a player-like object on this build. It still does
not establish that the callback is exclusive to the local player, does
not identify an `ActorIsPlayer` predicate, and does not provide
multi-player enumeration. That project's 1.26.71.1 implementation
therefore cannot close Player-Beam's local-player identity or
all-player enumeration blockers.

No runtime source, signature, Build ID gate, hook, or config default
was changed. Keep the 1.26.71.1 runtime path fail-closed and disabled
until target-specific actor identity, nearby-result ownership, and
renderer/hook ABI contracts are independently established.


## CI #138 and current renderer source re-review (2026-12-17)

- Commit: `b4b393a7050b481aae087aa6b39a77f710943f8b`.
- Workflow run: [CI #138](https://github.com/UnsungBaker/Player-Beam/actions/runs/50062588676), completed successfully.
- Geometry tests, signature-scanner tests, Android SDK/build-tools setup, ARM package builds, and artifact upload all passed. Release publishing was skipped.
- Artifact: [player-beam](https://github.com/UnsungBaker/Player-Beam/actions/runs/50062588676/artifacts/17121193901), 471,452 bytes, SHA-256 `6aa21a80b8b7e44a61510dad40d550cb40a38a19150149abbf19f628d7653446`, expires 2027-03-17.
- This CI run validates compilation, unit tests, and packaging only. It does not execute the mod in Minecraft or validate native ABI assumptions.

A fresh source review of `src/mod/WorldRenderer.cpp`, `src/mod/GameSignatures.h`, and `src/mod/MyMod.cpp` confirms the runtime gate is still intentionally pinned to Build ID `c49cfa3e05869104c8915406b8865945b9d9c8a7`. The 1.26.71.1 device Build ID `fe42af0577971740c92ff18cd32978ef4287d824` is still rejected before hooks are installed.

The renderer still depends on unresolved target-specific contracts: the `NormalTick` callback argument, `ActorIsPlayer` identity/prototype, nearby-actor vector return and allocator ownership, actor state/AABB component slots, and renderer/tessellator/material/shader-color/mesh layouts. The current source declares these assumptions explicitly in native function-pointer types and constants, but the successful build does not prove them.

**Decision:** no runtime code or Build ID gate was changed. Do not install hooks or ask the user to test this build on 1.26.71.1 until the exact binary contracts are verified.



## CI #139 and exact-profile audit-script cross-check (2026-12-17)

Workflow run `50063404973` tested commit
`6e86339fb0d2f6075fc34f7ba0cec3f6a78d82e0` and completed successfully.

- Geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK/build-tools setup: passed.
- ARM package builds: passed.
- Artifact upload: passed; release publishing was skipped.
- Artifact ID: `17121676908`, name `player-beam`, 471,451 bytes.
- SHA-256: `a3f450fc1ecf625f9c44d17aa483247a2308786ac2576beba482ac0361ca1f9c`.
- Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50063404973
- Artifact: https://github.com/UnsungBaker/Player-Beam/actions/runs/50063404973/artifacts/17121676908

A further read of the independent pinned
`TerserahGw/levimusic-android@e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`
profile and its `scripts/audit_native_26711.py` confirms the scope of its
exact-build verification:

- The script checks the ELF SHA-256 and Build ID, ARM64 ELF identity, all
  27 declared fingerprints in `NativeCandidate26711.hpp`, eight direct
  branch destinations, and the material-group address derivation.
- The profile's seven primary bindings cover tick, render, tessellator
  begin/color/vertex, mesh submission, and the additional function at
  `0x902bccc`. They do not establish Player-Beam's
  `ActorIsPlayer` candidate or nearby-actor container contract.
- The `actorLayout` fingerprint at `0xf5b2d18` is included in the
  script's 27 checks. However, the profile inherits its actor component
  offsets from the 1.26.70.3 base header; this is not an independent
  proof of the complete actor/AABB chain on 1.26.71.1.
- The external script's additional branch checks and renderer/material
  checks are useful cross-validation, but they do not validate
  Player-Beam's C++ detour prototypes, hook relocation safety, actor
  enumeration ownership, or multiplayer filtering.

This strengthens confidence in several renderer code locations and
preflight fingerprints, but it does not close the runtime blockers.
No runtime source, signature table, Build ID gate, hook, or config default
was changed. The 1.26.71.1 path remains fail-closed; do not install or
device-test it with hooks enabled yet.


## CI #140 and active runtime-gate/source audit (2026-12-17)

Workflow run `50066062394` tested commit
`02bfe63318788602d56ae6a98b6bdafa857caf61` and completed successfully.

- Geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK/build-tools setup: passed.
- ARM package builds: passed.
- Artifact upload: passed; release publishing was skipped.
- Artifact ID: `17122134705`, name `player-beam`, 471,452 bytes.
- SHA-256: `2341291e79887805d2aec1ff5a92c49941f06f9bca6a5c2872990c4aa99ee736`.
- Expires: 2027-03-17.
- Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50066062394
- Artifact: https://github.com/UnsungBaker/Player-Beam/actions/runs/50066062394/artifacts/17122134705

This verifies compilation, the existing automated tests, and package generation.
It does not execute the mod in Minecraft or prove native ABI compatibility.

### Fresh active-source inspection

Re-read the current `MyMod.cpp`, `WorldRenderer.cpp`,
`GameSignatureScanner.h`, `GameSignatures.h`,
`GameSignatureScanner.cpp`, and `GameSignatureDiagnostics.cpp`.

The source confirms the following:

- `kExpectedGameBuildId` remains
  `c49cfa3e05869104c8915406b8865945b9d9c8a7`, the 1.26.70.3 binary.
  The supplied 1.26.71.1 binary remains rejected before signature scans
  and hook installation.
- The active signature comments explicitly identify the patterns as
  1.26.70-era BedrockTools candidates, not a 1.26.71.1 profile.
- The current tick detour still stores its callback argument as the
  local-player snapshot after applying the unresolved player predicate.
  The exact target callback's local-player exclusivity remains unproven.
- The nearby-actor result is still interpreted as a three-pointer vector
  of actor/distance records and released through `_ZdlPv`; target-specific
  return layout and allocation ownership remain unproven.
- The actor predicate, component/AABB data flow, render callback ABI,
  tessellator/material/shader-color layouts, and hook-prologue relocation
  still need exact-target validation.

No runtime source, signature, Build ID gate, hook, or config default was
changed. The 1.26.71.1 path remains fail-closed. Do not install or
device-test this build with runtime hooks enabled until the remaining
native contracts are established.


## Alternative world-actor enumeration research (2026-12-17)

A fresh search of public Bedrock mod sources found a possible alternative
to the current nearby-actor query: `LevelGetRuntimeActorList`.

At pinned BedrockTools revision
`QYCottage/BedrockTools@4e44324d215987e1bef5cbe249151c844b678d1d`:

- `TablistModule::onLocalPlayerTick` obtains the current Level from the
  local Player, calls `LevelGetRuntimeActorList`, and filters the
  returned actors with `ActorIsPlayer`. It explicitly adds the local
  player separately.
- The Tablist source declares the function as
  `std::vector<void*> (*)(const Level*)`, i.e. a vector returned by value.
- The same repository's hitbox module uses `NearbyActors` for spatial
  rendering, so the actor-list approach is a distinct world-enumeration
  path rather than proof that the nearby-query result has different
  ownership.
- BedrockTools' signature table includes a
  `LevelGetRuntimeActorList` byte pattern, but this is from the pinned
  1.26.70-era source baseline, not the exact 1.26.71.1 ELF.

A separate public Bedrock client source search showed a materially
different declaration for a similarly named method:
`void(Level*, std::vector<void*>&)`. This is not target evidence, but it
highlights why the function's C++ ABI cannot be guessed from its name or
copied across platform/version boundaries.

**Assessment:** a verified Level actor list could be a better basis for
enumerating all players than a radius-limited nearby query. It may also
avoid the current nearby-result allocator-release assumption. However,
the exact 1.26.71.1 method address, return/parameter ABI, vector ownership,
and Level acquisition path have not been established. The
`ActorIsPlayer` predicate still requires exact-target confirmation.
Do not replace the current implementation or enable hooks based on this
source comparison alone.

No runtime code, signature, Build ID gate, hook, or config default changed.


## CI #142 and world-enumeration audit checkpoint (2026-12-17)

Workflow run `50068500934` tested commit
`3c0a79beb1f5c3798e6a670db3cfc678fd59e28c` and completed successfully.

- Geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK/build-tools setup: passed.
- ARM package builds: passed.
- Artifact upload: passed; release publishing was skipped.
- Artifact ID: `17123512084`, name `player-beam`, 471,451 bytes.
- SHA-256: `184bf6072ea9ca0adb01a1e4e95c347d7dc43d91b4ad981cd01502dd1eb24fee`.
- Expires: 2027-03-17.
- Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50068500934
- Artifact: https://github.com/UnsungBaker/Player-Beam/actions/runs/50068500934/artifacts/17123512084

This confirms the CI test suite and package generation for the research checkpoint.
It does not prove that the native hooks or data layouts are compatible with
Minecraft 1.26.71.1.

### Exact target binary provenance rechecked

The repository's `binary-test2` release contains the supplied
`libminecraftpe.so` asset (340,430,632 bytes) with SHA-256
`7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`,
matching the target binary hash recorded earlier. The release metadata
therefore confirms that the exact target binary asset is present in the
repository. The current GitHub file connector returns text resources only
and cannot provide this binary asset for local disassembly in this session;
no new target disassembly or ABI conclusion is claimed here.

**Decision:** keep the 1.26.71.1 Build ID gate fail-closed. The
`LevelGetRuntimeActorList` route remains a research candidate, not an
implementation change. Exact target ABI, vector ownership, player predicate,
renderer/tessellator contracts, and hook relocation safety remain open.
Do not install or device-test this package with runtime hooks enabled yet.


## Exact-build actor-enumeration search and profile cross-check (2026-12-17)

A further pass searched public GitHub code for these exact-build combinations:
- `LevelGetRuntimeActorList` with Minecraft 1.26.71.1 and the target Build ID.
- `ActorIsPlayer` with the target Build ID.
- `NearbyActors` with Android 1.26.71.1.
- `LevelForEachPlayer` with Minecraft 1.26.71.1.

No indexed code result exposed a target-specific actor-list/player-predicate binding. This is a bounded search result, not proof that no private or unindexed implementation exists.

### Cross-check of the copied 1.26.71.1 renderer profile

Inspected the pinned `dip-playzzz/LeviTunes` copy at
`97c341a6a1150be4405989440f881553a1eba0e0`, file
`src/WorldTables.inc`, and compared its target table with the
`TerserahGw/levimusic-android` profile pinned at
`e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`.

The copied table explicitly labels seven primary target bindings:
Tick, Render, Begin, Color, Vertex, Mesh, and MaterialGroup. Its
additional target checks cover renderer coordinates, tessellation context,
actor-layout access, water-layout access, material construction/lookup/use,
mesh return, and deletion-related code. These are renderer/material checks;
neither table declares a target-specific `LevelGetRuntimeActorList`
or `ActorIsPlayer` binding.

This cross-check supports treating the copied profile as useful evidence
for renderer-side locations only. It does not establish a player iterator,
actor predicate, Level acquisition, container ABI, or ownership contract.
No Player-Beam runtime code or signature gate was changed.

**Current decision:** retain the fail-closed 1.26.71.1 gate. The next
meaningful step is exact-target ELF analysis of actor enumeration and
player identity, not enabling the existing nearby-actor path by assumption.



## CI #144 and latest branch verification (2026-12-17)

Workflow run `50070213129` tested the exact branch-head commit
`cd5e38b8229947aa0a99b042f2bd33e2491fdbf6` and completed successfully.

- Geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK/build-tools setup: passed.
- ARM package builds: passed.
- Artifact upload: passed; release publishing was skipped.
- Artifact ID: `17124212690`, name: `player-beam`, size: 471,452 bytes.
- Artifact SHA-256: `34db79db2fde56e17b864a04b1a658d7c3439c72bc9de262af889e12cb9eecf1`.
- Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50070213129
- Artifact: https://github.com/UnsungBaker/Player-Beam/actions/runs/50070213129/artifacts/17124212690

This verifies compilation, existing unit tests, and package generation for the
latest branch head. It does not verify runtime behavior or close any native ABI,
actor-enumeration, ownership, layout, or hook-relocation blocker.

A fresh source read confirms the target gate remains fail-closed: the active
scanner still expects the 1.26.70.3 Build ID, so the supplied 1.26.71.1 binary
is rejected before signature scans and hooks. No runtime code or gate was
changed by this CI verification. Do not install or device-test this package
on the target build yet.


## 1.26.71.1 profile cross-check and CI #145 (2026-12-17)

A second public copy of the target profile was inspected in
`dip-playzzz/LeviTunes/src/WorldTables.inc` at commit
`97c341a6a1150be4405989440f881553a1eba0e0`. It independently labels the
ARM64 Build ID as `fe42af0577971740c92ff18cd32978ef4287d824`, matching the
target binary metadata previously supplied. Its seven primary bindings cover
Tick, Render, Begin, Color, Vertex, Mesh, and MaterialGroup. Its additional
target checks cover renderer coordinates, tessellation context, actor layout,
water layout, material construction/layout, key dispatch, mesh return,
material lookup/pointee/map/use, and deletion paths.

This is useful renderer-side evidence, but it still does **not** provide
Player-Beam's required `ActorIsPlayer` predicate, a target-specific
Level/player enumeration binding, or proof of the ownership/ABI of the
enumerated actor collection. The exact-target profile therefore does not
justify enabling the player-list or render hooks. The runtime gate remains
fail-closed for 1.26.71.1.

The public 1.26.60.4 Dobby reference was also checked for
`LevelGetRuntimeActorList`, `LevelForEachPlayer`, and
`LevelGetPrimaryLocalPlayer`. It explicitly leaves the first two offsets
unmapped for that build and validates Level vtable slots before use. This
supports the general strategy of validating a client-owned player registry,
but is not address/ABI evidence for 1.26.71.1 and is not copied into runtime
code.

CI #145 tested this documentation checkpoint at commit
`f081517810ee0085fe78517751f815b3c38b4254`:
- Run: `50071320296` (completed successfully).
- Geometry tests, signature scanner tests, Android setup, ARM package builds,
  and artifact upload all passed; release publishing was skipped.
- Artifact: `17124198683`, 471,451 bytes, SHA-256
  `7b113c7ab19e3f092c85597c68e4000048d2367d36c2b00535577a5dfc2afe3d`.
- Run URL: https://github.com/UnsungBaker/Player-Beam/actions/runs/50071320296
- Artifact URL: https://github.com/UnsungBaker/Player-Beam/actions/runs/50071320296/artifacts/17124198683

This confirms packaging and static checks only. It does not validate runtime
compatibility or make the package ready for device testing.



## CI #146 and target-gate recheck (2026-12-17)

CI #146 tested the current branch head
`d3dc05c9e0987643d0282e47724c4b48ad863d7d` and completed successfully.

- Geometry tests: passed.
- Signature scanner tests: passed.
- Android SDK/build-tools setup: passed.
- ARM package builds: passed.
- Artifact upload: passed; release publishing was skipped.
- Artifact ID: `17126618761`, name: `player-beam`, size 471,500 bytes.
- Artifact SHA-256: `f02ba7335eb88f0df77bbcdf95fb9045ed91c8c6b4a8d384dd1404b72528a0dc`.
- Workflow: https://github.com/UnsungBaker/Player-Beam/actions/runs/50077680793
- Artifact: https://github.com/UnsungBaker/Player-Beam/actions/runs/50077680793/artifacts/17126618761

The CI run confirms that the current source still compiles, its geometry and
signature-scanner tests pass, and both Android package variants are generated.
It does not establish that the hooks are safe on the target game binary.

The active `GameSignatureScanner.h` still expects Build ID
`c49cfa3e05869104c8915406b8865945b9d9c8a7` (1.26.70.3), while the target
1.26.71.1 Build ID is
`fe42af0577971740c92ff18cd32978ef4287d824`. The 1.26.71.1 renderer table
found in the public LeviTunes source is a separate audited reference table;
it has not been integrated into Player-Beam's runtime scanner. Its seven
primary entries and fifteen auxiliary checks remain renderer/material
evidence only, with no target-specific ActorIsPlayer or Level actor-list
binding.

**Decision:** do not change the expected Build ID merely to allow loading.
Keep the fail-closed gate and do not install/device-test this package on
1.26.71.1 until exact-target actor enumeration, player identity, container
ownership, call prototypes, and hook relocation safety are independently
validated.


## CI #146 and independent 1.26.71.1 candidate review (2026-12-17)

CI #146 tested the current branch head `d3dc05c9e0987643d0282e47724c4b48ad863d7d` and completed successfully:
- Run: `50077680793` (completed successfully).
- Geometry tests, signature scanner tests, Android SDK/build-tools setup, ARM package builds, and artifact upload passed; release publishing was skipped.
- Artifact: `17126618761`, 471,500 bytes, SHA-256 `f02ba7335eb88f0df77bbcdf95fb9045ed91c8c6b4a8d384dd1404b72528a0dc`.
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/50077680793
- Artifact: https://github.com/UnsungBaker/Player-Beam/actions/runs/50077680793/artifacts/17126618761

Reviewed the independent exact-build candidate in
`TerserahGw/levimusic-android/src/NativeCandidate26711.hpp` at commit
`e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`. It records the same 1.26.71.1
Build ID and SHA-256 as the supplied target binary and contains seven relocated
renderer bindings plus renderer/material/layout checks. The profile explicitly
reuses several object-layout constants from its 1.26.70.3 candidate header
(renderer player, camera, tessellator, rotation, Level, state vector, and
related offsets), while its comments say shared layouts are checked separately
from relocated function entries.

This is useful independent evidence for a 1.26.71.1 renderer candidate, but
it is not a Player-Beam-ready actor enumeration contract. The corresponding
world-renderer tick hook receives one player pointer and samples that player's
pose; the inspected candidate does not expose a target-specific
`ActorIsPlayer` predicate or a Level-wide player iterator. It therefore does
not solve drawing boxes around all players. Nor does it validate Player-Beam's
own hook prologue relocation, callback ABI, or the ownership contract of a
player/actor collection.

**Decision unchanged:** do not copy the candidate offsets into runtime code,
do not relax the current fail-closed gate, and do not ask for device testing.
The exact target ELF is still needed for direct call-site/prototype and
prologue analysis; a separately validated player enumeration/predicate is
still required for the all-player feature.


## External IDA database release located (2026-12-17)

Correction to the binary-retrieval investigation: the user pointed to
`1503Dev/minecraft-ida-database` release `1.26.70.3`. The release exists
and contains `1.26.70.3_arm64.so.i64` (918,167,422 bytes), an IDA database,
not a raw `libminecraftpe.so`. The release metadata identifies its source
binary SHA-256 as
`4058988bd6af48371201d46ef54795a495f44d33b9bc87a00223654f89072c26`.
The database's own SHA-256 is
`9eaab5573feda403ed5cf6df3c8a299f2607cd21fe05607a2dc2f8ffae99bcf6`.
The repository README says release .i64 databases generally require IDA 9.1+
(minimum 9.0; maximum analyzed version 9.3).

This is a useful reverse-engineering reference for the nearby 1.26.70.3 build,
but it is not the user's 1.26.71.1 binary. The source SHA-256 does not match
the user's target binary SHA-256
`7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`.
The public releases API currently lists 1.26.70.3 as the newest 1.26 Android
IDA database release; no 1.26.71.1 release was listed in the inspected set.
The .i64 is also a large proprietary IDA database and is not directly
inspectable as ELF by the existing source/CI workflow. Do not treat its
addresses or analysis as exact-build proof for 1.26.71.1.

Next useful comparison, if the IDA database can be opened in a compatible IDA
installation, is to extract symbol/function names and semantic anchors for
actor enumeration, player predicates, renderer calls, and hook prologues in
1.26.70.3, then independently re-identify them in the exact 1.26.71.1 ELF.
No runtime signatures or offsets are changed by this finding.


## User-supplied target binary provenance clarification (2026-12-17)

The user clarified that the `libminecraftpe.so` used as the target input was
obtained from their own Minecraft installation through the Levi launcher.
It is therefore the actual installed game binary for the user's target
environment, not a binary inferred from a public version label or substituted
from another release. The copy published in this project's
`binary-test2` release has SHA-256
`7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
and Build ID
`fe42af0577971740c92ff18cd32978ef4287d824`.

This clarification strengthens the provenance of the exact target ELF already
recorded above; it does not change the analysis status. The 1.26.70.3 IDA
database remains a nearby-build reference only because its recorded source
binary hash differs. The exact 1.26.71.1 ELF from the user's Levi installation
remains the authoritative binary for disassembly and ABI verification. The
current runtime gate still rejects it safely, and no runtime code or signatures
are changed by this documentation update.



## Target nearby-result caller lifetime trace (2026-12-17)

Inspection workflow:
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/50158203089
- Commit: `ee90a24e557a6eadaf05d92d3d35acfc093d4e6a`
- Artifact ID: `17164826517`, `minecraft-elf-report`
- Artifact SHA-256: `1d9ff90778da93808833b69749de90f537f59b2145c59f8f943ace0f3a17545e`
- Target ELF identity remains SHA-256 `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`,
  Build ID `fe42af0577971740c92ff18cd32978ef4287d824`.

### What the wider caller windows establish

The call at `0x0f23e44c` provides a particularly useful ownership trace:

- It prepares an output address in `x8` and calls the nearby-query candidate
  at `0x0f5b5c50`.
- It loads begin/end pointers from the returned 24-byte object.
- Its iteration advances the record pointer by `0x10` bytes and loads the
  actor pointer from the first eight bytes of each record.
- On the normal completion path, it loads the returned begin pointer and
  calls `_ZdlPv` at `0x0f23e6f8`. An exception/cleanup path also releases
  the same allocation through `_ZdlPv` at `0x0f23e774`.
- The nearby-query routine itself allocates/grows its record storage through
  `_Znwm` and writes 16-byte records. Together, these are direct target-build
  evidence for the returned storage's new/delete pairing and caller-owned
  lifetime.

This substantially closes the earlier uncertainty about whether freeing the
returned `begin` allocation with `_ZdlPv` is consistent with the target's
own caller. The 16-byte stride and actor pointer at record offset zero are
also independently visible in the caller. The second 4-byte field is still
interpreted as squared distance based on the producer's floating-point
calculation; its exact declared C++ type and padding remain inferred.

### What this does not establish

- The full C++ type and allocator traits of the 24-byte result object.
- Whether every call-site uses the same result contract.
- The meaning of the third query argument and the complete filtering rules.
- Whether the returned collection is limited by radius/type or contains only
  players. It must not be treated as a player-only list.
- The identity and semantics of the current `ActorIsPlayer` candidate.
- Any renderer/tessellator callback ABI, object layout, or hook-prologue safety.

**Implementation decision:** the target evidence now supports the current
three-pointer result shape, 16-byte record stride, and `_ZdlPv` storage
release much more strongly. Do not remove the player predicate or enable the
target profile: actor identity, local-player acquisition, render ABI, layouts,
and hook relocation remain independent blockers. No runtime source or Build
ID gate was changed by this analysis.

The companion build workflow #191 also completed successfully:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50158203001
This confirms compilation/package checks only, not runtime compatibility.


## Reassessment of the ActorIsPlayer candidate (2026-12-17)

The wider exact-target disassembly and call-site contexts show that the
candidate at `0x0f5909e0` should **not** be treated as a proven player
predicate. Its earlier label, `ActorIsPlayer`, was only a working name.

### What the routine actually demonstrates

The routine:
- reads the object fields at `actor + 0x10` and `actor + 0x18`;
- follows a registry/table structure, including bucket/index calculations;
- validates a stored handle/generation against an entry in that table; and
- returns a boolean-like result, with false paths for failed/null/stale
  lookups.

The inspected callers apply it to objects obtained from generic actor/entity
collections before continuing with further object-specific operations. The
body does not show a player-type comparison or another clear player identity
test. This is more consistent with an entity/actor-handle validity check than
with `isPlayer`.

### Implementation consequence

- Do not use `0x0f5909e0` to filter player boxes.
- Keep the player predicate unresolved until an exact-target type/identity
  check is found.
- A boolean return and one-argument object shape are not enough to establish
  the semantic contract.
- The nearby-result ownership finding above remains valid and independent;
  it does not turn the nearby actor collection into a player-only list.

No runtime source, signature, hook, or Build ID gate was changed. The
1.26.71.1 profile remains fail-closed.


## Local-player signature candidate boundary review (2026-12-17)

The target scan reports the legacy `ClientInstanceGetLocalPlayer` byte pattern
as a unique match at `0x090d801c`. The corresponding 2 KB disassembly does
not establish that this is a local-player accessor:

- The matched bytes begin with a stack-frame setup and execute calls through
  helper addresses; the visible body does not clearly return a player object
  or perform an identifiable ClientInstance-to-local-player lookup.
- A separate function-like prologue begins at `0x090d8094`, only 0x78 bytes
  after the candidate. The 128-byte signature therefore spans beyond the
  first visible return and into subsequent code, so uniqueness of the byte
  match is not evidence that the full signature identifies one function.
- The disassembler's nearest symbol label is unrelated and cannot be used as
  proof of identity in this stripped binary.

Conclusion: `0x090d801c` is an unvalidated byte-pattern location, not an
approved `ClientInstanceGetLocalPlayer` binding. Do not call it or use it to
obtain the local player. The existing tick candidate also remains unapproved:
its zero direct B/BL references and indirect-dispatch possibility have not
been resolved. The mod still has no proven safe local-player source or
player-only enumeration path for this target.

No runtime source, function pointer, signature profile, hook, or Build ID gate
was changed. This review is documentation-only; keep the 1.26.71.1 runtime gate
closed and do not install/test the renderer hooks.


## User correction: nearby IDA reference version (2026-12-17)

The user corrected the version associated with the supplied IDA reference: the
intended Minecraft build is **1.26.70.1**, not 1.26.70.3. The URL supplied
in the message still contains the release-tag path `1.26.70.3`; therefore
the tag/asset naming and the user's correction are recorded separately rather
than silently treating the URL label as proof of the binary's source version.
Until the asset's embedded metadata/source hash is independently reconciled,
use the user's correction as the intended reference version, but do not use
its addresses as exact-build evidence for 1.26.71.1.

The authoritative runtime target for Player-Beam remains the exact
1.26.71.1 ELF extracted from the user's Levi installation. No runtime
signature, offset, Build ID gate, or hook was changed by this clarification.

## NormalTick candidate disassembly review (2026-12-17)

The exact-target byte scan still finds the legacy `NormalTick` pattern once
at `0x0a4f8d0c`, and the wider disassembly confirms an AArch64 function-like
entry sequence at that location. However, this does not yet establish that
the routine is the per-player tick callback required by Player-Beam:

- The candidate has zero direct `B`/`BL` references in the inspected
  executable text. An indirect/vtable dispatch remains possible, but no
  dispatch slot or caller has been tied to this address.
- The disassembled body is very large and contains many unrelated-looking
  subsystem calls and state transitions. The nearby symbol label is not
  reliable identity evidence in this stripped binary.
- The initial instructions form a plausible stack-frame prologue, but the
  candidate's semantic role and exact callback ABI are still unconfirmed.
- A one-time byte-pattern match establishes only that the bytes occur at this
  address; it does not prove the routine is a player tick, nor that a detour
  can safely relocate its prologue.

**Decision:** keep this address unapproved as a tick hook. Do not use its
argument as the local player and do not enable the target profile until an
indirect dispatch/caller or equivalent semantic evidence establishes the
function identity, callback ABI, and hook relocation safety.

## Build #194 result (2026-12-17)

Build workflow #194 completed successfully:
- Run: https://github.com/UnsungBaker/Player-Beam/actions/runs/50160419815
- Commit: `54dec5872fbce79af7002e4e352198dbe6a86b57`
- Job: `build` — success.
- Artifact: `player-beam`, ID `17164008841`, 471,451 bytes.

This is a successful compile/package workflow result only. It does not validate
runtime compatibility, hook safety, player enumeration, or in-game rendering.


## Initial renderer/tessellator entry-window review (2026-12-17)

The exact-target disassembly provides useful but still incomplete evidence for
the rendering candidates:

- `RenderLevel` at `0x0ad69980` begins with a plausible AArch64 stack-frame
  prologue, preserves the three incoming general-purpose argument registers
  (`x0`, `x1`, `x2`) for later use, accesses the renderer-player pointer
  at `this + 0x440`, and reads camera-related floats at offsets beginning
  `0x61c`. Two direct `BL` call sites were found. This is consistent with
  the intended render entry, but does not by itself prove the C++ class type,
  return type, or full callback ABI.
- `TessellatorBegin` at `0x0a1ed7d0` begins with a conventional frame
  prologue and preserves incoming `w2`, `w3`, and `w4` as separate
  values, consistent with the current five-argument candidate.
- `TessellatorColor` at `0x0a1edd84` consumes four floating-point
  arguments (`s0` through `s3`) and writes a packed color into the object
  addressed by `x0`, consistent with the current four-float candidate.
- `TessellatorVertex` at `0x0a1ee020` consumes `s0`, `s1`, and
  `s2` and uses them in vertex-coordinate calculations, consistent with
  the current three-float candidate.
- `MeshHelpersRenderMeshImmediately2` at `0x0ad31764` preserves four
  incoming arguments (`x0` through `x3`) and forwards the second argument
  into a helper before building/rendering mesh data. This is consistent with
  a four-argument render helper, but does not prove the pointee types or
  ownership rules.

These observations improve confidence in the *shapes* of the renderer and
tessellator call signatures. They are not a complete ABI audit: object types,
return contracts, material representation, thread constraints, and the
detour library's instruction relocation behavior remain unverified. The
disassembly windows also do not prove that every candidate is safe to hook.

### Material pointer question remains open

The current implementation checks the pointer stored at
`rendererPlayer + 0x1090` but passes the address of that slot to the mesh
helper rather than the loaded pointer value. The disassembly reviewed so far
does not establish whether the helper expects a material object pointer, a
pointer-to-material slot, or another wrapper. Do not change this argument
until the callee's actual dereference pattern and the corresponding source
contract are confirmed.

**Decision:** keep all target hooks disabled and the Build ID gate closed.
The render/tessellator candidates are better characterized, but this is not
yet enough to approve a 1.26.71.1 runtime profile.



## Detour backend source review (2026-12-17)

The current build obtains `pl::memory::hook` from LiteLDev/preloader-android
tag `0.2.2`. The public wrapper implementation in
`src/pl/memory/Hook.cpp` delegates first-time inline-hook installation to
`GlossHook` from the preloader's bundled ARM64 static library
`lib/ARM64/libGlossHook.a`. It stores the returned original/trampoline
function pointer and uses `GlossHookDelete` during unhook.

The public `src/pl/Gloss.h` API describes `GlossHook` as an inline hook at
the function head. It documents ARM64 absolute jump encodings, the use of
register x18 for the jump sequence, and APIs to inspect fixed/backed-up
instructions. However, the actual ARM64 hook engine is shipped as a prebuilt
static archive; the inspected public source does not expose its instruction
decoder/relocator implementation or a guarantee that every PC-relative
instruction class is relocated correctly.

### Consequence for Player-Beam

- Calling `pl::memory::hook` does create a trampoline through GlossHook, but
  that fact alone is not proof that the first instructions at either target
  entry can be relocated safely.
- The target's `RenderLevel` and `NormalTick` entry windows still need
  instruction-by-instruction classification, including ADR/ADRP, literal
  loads, conditional/unconditional branches, and instructions whose semantics
  depend on the original PC.
- The detour must also preserve the target callback's complete ABI, including
  general-purpose and SIMD argument registers, stack alignment, and any
  hidden arguments. The current source typedefs are not independently proven.
- The hook wrapper's successful return code would only mean that GlossHook
  accepted and installed the patch; it would not establish semantic ABI
  correctness or absence of runtime crashes.

**Decision:** do not approve either target hook based on the wrapper API alone.
Keep the 1.26.71.1 Build ID gate closed. A safe next step is to inspect the
exact target entry instructions and, if possible, obtain the matching GlossHook
implementation/source or a documented relocation test suite before considering
a runtime hook experiment. No runtime source, signature, or gate was changed
by this review.

References:
- LiteLDev/preloader-android tag 0.2.2:
  `include/pl/memory/Hook.hpp`, `src/pl/memory/Hook.cpp`,
  `src/pl/Gloss.h`, and the bundled `lib/ARM64/libGlossHook.a`.
- Player-Beam build dependency: `FetchContent` pins preloader-android to
  `0.2.2` in `CMakeLists.txt`.



## Exact hook-entry instruction classification (2026-12-17)

The 4 KB target report was revisited specifically for the first instructions
at the two current hook candidates. This is a narrow instruction classification,
not a proof that GlossHook's trampoline is correct.

Target ELF identity:
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

### RenderLevel candidate at `0x0ad69980`

The first 16 bytes decode as:
- `sub sp, sp, #0x1e0`
- `str d14, [sp, #0x150]`
- `stp d13, d12, [sp, #0x158]`
- `stp d11, d10, [sp, #0x168]`

These are stack/SIMD-register save instructions. None of these four
instructions is an ADR/ADRP, literal load, direct branch, or other
obviously PC-relative instruction. The next instructions continue saving
SIMD and general-purpose callee-saved registers.

### NormalTick candidate at `0x0a4f8d0c`

The first 16 bytes decode as:
- `str d8, [sp, #-0x70]!`
- `stp x29, x30, [sp, #0x10]`
- `stp x28, x27, [sp, #0x20]`
- `stp x26, x25, [sp, #0x30]`

These are also stack/register-save instructions, with no obvious
PC-relative instruction in this initial 16-byte window.

### What this narrows down—and what it does not

The initial windows do not immediately expose an ADR/ADRP, literal-load, or
branch-relocation hazard if a detour were to overwrite exactly these bytes.
However, the patch length and alignment used by the bundled GlossHook engine
have not been verified, and later instructions may be part of its displaced
instruction window. The implementation of the ARM64 relocator remains hidden
inside the prebuilt archive. In addition, the candidate identities and callback
ABIs are still unproven (especially NormalTick, which has zero direct B/BL
references). A clean-looking first 16 bytes cannot establish safe installation.

**Decision:** record this as a reduced, not eliminated, detour risk. Do not
approve either hook or open the 1.26.71.1 Build ID gate. Next evidence needed
is the exact GlossHook patch/displaced-instruction length and relocator behavior,
plus a proven call path and ABI for each hook target.

No runtime source, function pointers, signature profile, hook, or Build ID
gate were changed by this inspection.


## GlossHook public contract cross-check (2026-12-17)

A direct read of the pinned preloader-android 0.2.2 sources confirms:

- pl::memory::hook calls GlossInit(true) once, then invokes GlossHook for the
  first hook at a target. The returned old_func is stored as the original or
  trampoline pointer. Additional hooks on the same target are chained by
  replacing the previous callback's next-function pointer.
- GlossHook is documented as an inline hook at the function head. Its API
  notes that a relative B patch may be selected when the function is too
  small for the normal jump encoding, and that trampoline placement can fail
  when suitable nearby space is unavailable.
- The public API exposes instruction-inspection helpers and a hook handle,
  but the inspected wrapper/API source does not specify the exact number of
  displaced bytes for the normal ARM64 path or document the complete set of
  relocated PC-relative instruction forms.
- The actual ARM64 implementation is supplied as the prebuilt
  lib/ARM64/libGlossHook.a; the source wrapper does not reveal its decoder
  or relocation algorithm.

This confirms that the backend is a function-head inline detour with a
trampoline, but it still does not establish the displaced instruction count
or relocator correctness for the exact target prologues. The first 16 bytes
classified above remain only a partial check; do not infer that GlossHook
overwrites exactly 16 bytes.

The hook-chain implementation also means the returned callback pointer is
the next function in the chain, not necessarily the pristine original if
another hook already exists on the same target. Player-Beam currently assumes
the callback pointer is safe to call as its continuation; that assumption
must be revisited if other mods hook either same function.

**Decision:** no target hook is approved. Keep the 1.26.71.1 Build ID gate
closed until the ARM64 archive's displaced-instruction behavior and the
target callback ABIs are independently established.

No runtime source, signature, function pointer, hook, or Build ID gate was
changed by this source cross-check.



## Rejection of the MaterialGroupCommon candidate address (2026-12-17)

A closer control-flow inspection of the exact-target report's seventh primary
binding candidate at `0x0902bccc` finds that this address is **not established
as a function entry**:

- The preceding instructions at `0x0902bc4c` are already executing within an
  established stack frame: they use callee-saved registers such as `x19`,
  `x20`, and `x29`, access locals through `sp`/`x29`, and perform object
  cleanup and virtual dispatch.
- At `0x0902bcbc` the existing block loads a vtable entry and invokes it with
  `blr x9`. The candidate address `0x0902bccc` is simply the instruction
  immediately after that indirect call, beginning with an `adrp` that
  continues the same caller's work.
- There is no new function prologue or independent entry setup at
  `0x0902bccc`; the code continues using the caller's live frame and values.

Therefore the unique byte-pattern match at `0x0902bccc` is a location inside
an existing function/block, not evidence of a callable `MaterialGroupCommon`
routine. Do not bind or call this address as a function, and do not use its
signature as a validated renderer/material API. The profile label was only a
candidate label; this control-flow evidence rejects the function-entry
interpretation.

This does not identify the correct material function or resolve the
`rendererPlayer + 0x1090` argument question. Continue tracing the actual
callee contract from the renderer's material access/call sites. No runtime
source, signature, hook, or Build ID gate was changed. The 1.26.71.1 runtime
profile remains fail-closed.


## Post-audit package build and runtime-profile wiring check (2026-12-17)

The documentation-only material-candidate rejection commit
`6c3303c9b12da31822449c30849357d1b0ee7ceb` was followed by successful
package workflow run #200:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50166603546

The geometry tests, signature-scanner tests, and the explicit
`1.26.71.1 runtime gate remains closed` test all passed. Android package
compilation and artifact upload also passed. Artifact ID:
`17166718644`; SHA-256:
`e07542b3784d4257b789137409f7d5894a488d98ab5f224e92994a4fe1980b42`.
This is a package/CI result only, not a runtime test.

A source wiring check confirms that `src/mod/GameSignatures_1_26_71_1.h`
contains target-specific fingerprints but is not included by the current
`WorldRenderer.cpp`. The active runtime path still includes the legacy
`GameSignatures.h`, resolves its eight legacy patterns, and is guarded by
the legacy Build ID in `GameSignatureScanner.h`. Therefore the target
fingerprints remain research-only; they are not accidentally active, and
the exact 1.26.71.1 binary continues to fail closed before hook installation.

**Decision:** do not switch the runtime include, Build ID, or hook bindings
as a mechanical follow-up. The target still lacks a proven local-player
source and player predicate, and the render/tick callback ABI and material
argument contract remain unresolved. No runtime code or compatibility gate
was changed by this check.


## Follow-up source-safety pass (2026-12-17)

The active renderer source was re-read after the target-profile wiring audit.
The 1.26.71.1 profile is still not included by `WorldRenderer.cpp`, and the
legacy Build ID guard still runs before signature resolution or hook install.
No target hook is reachable through the current startup path.

A small source-level hardening change was made in
`src/mod/GameSignatures_1_26_71_1.h`: the historical
`MaterialGroupCommon` byte pattern now carries an explicit warning that its
unique match at `0x0902bccc` is inside an existing caller immediately after
an indirect call, not a function entry. It must not be called or used as a
validated material API. This is a comment-only change; the byte pattern and
runtime behavior are unchanged.

The pass also rechecked the remaining unproven assumptions in
`WorldRenderer.cpp`: the nearby query's third argument (`0x100`) has not been
shown to mean a player-only category; `ActorIsPlayer` must not be treated as
a player predicate for the exact target; the tick hook's actor argument is
not yet proven to be the local player; and the material slot/address contract
is unresolved. These are blockers, not reasons to guess at replacements.

**Decision:** keep the target runtime disabled. Do not substitute the
research-only target fingerprints into the active resolver until exact-build
player identity, local-player acquisition, render/tick ABI, material handling,
and ARM64 hook relocation are independently established.


## Independent 1.26.71.1 tick-callback and actor-layout cross-check (2026-12-17)

A focused review was made of the exact-build profile and callback path in
`TerserahGw/levimusic-android` at commit
`e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`, specifically
`src/NativeCandidate26711.hpp` and `src/WorldLyrics3D.hpp`.

### New corroborating evidence

- The independent project pins the same exact 1.26.71.1 Build ID and SHA-256
  as the supplied device library.
- Its 1.26.71.1 profile includes the same `NormalTick` RVA
  `0x0a4f8d0c` and 48-byte entry fingerprint used by Player-Beam.
- The project installs a hook at that binding with a callback shaped as
  `tickHook(void* player)`. In that callback it treats the incoming pointer
  as a player-like object and reads the rotation component through
  `player + 0x240`, state-vector component through `player + 0x230`,
  world pointer through `player + 0x1f0`, and an ECS-related pointer
  through `player + 0x10`. It rejects unreadable or implausible pointers,
  non-finite pose values, and unstable actor/world identity before publishing
  a pose.
- The exact 1.26.71.1 profile also verifies an additional actor-layout
  fingerprint at RVA `0x0f5b2d18`, alongside renderer, tessellator,
  water-layout, material-construction, lookup, map, and destruction checks.
- This provides independent implementation evidence that the tick candidate
  is being used as a player-object callback in another mod for this exact ELF,
  and that the inherited actor component offsets are not arbitrary guesses.

### Limits: local-player acquisition is not fully closed

This is stronger than the previous byte-pattern-only evidence, but it is
still not a complete call-site/dispatch proof for Player-Beam:

1. The external project demonstrates a working interpretation in its own
   code path; it does not expose the exact indirect caller or vtable slot
   that dispatches the tick candidate.
2. Its stable callback argument is treated as the active player pose, but the
   inspected code does not establish whether this callback runs only for the
   local player or for every player actor.
3. The actor-layout fingerprint is a code fingerprint, not a complete
   declaration of the actor's C++ type, AABB component ownership, or lifetime.
4. It does not provide a player-only nearby-actor collection or validate the
   current `ActorIsPlayer` candidate at `0x0f5909e0`. That candidate
   remains rejected as a player predicate.
5. The external project uses additional runtime checks and material ABI
   verification. Its successful use of the tick callback does not make
   Player-Beam's current detour backend, render ABI, material argument, or
   mesh-buffer contract automatically safe.

### Updated next step

The tick candidate can now be treated as a high-priority, independently
corroborated player-object callback candidate for further exact-target
call-path review. Before using it as Player-Beam's local-player source, inspect
its indirect dispatch/caller and establish whether the callback is local-only
or actor-wide. In parallel, find a separately validated player collection
for drawing boxes around other players. Do not revive the unverified
`ActorIsPlayer` helper or nearby-vector release assumption.

No runtime source, hook, function-pointer declaration, offset, Build ID gate,
or configuration default was changed by this cross-check. The exact
1.26.71.1 runtime profile remains fail-closed and is not approved for
installation/testing.


## Cross-project semantic review of actor filtering and nearby query (2026-12-17)

The earlier conclusion that the `ActorIsPlayer` candidate was likely only an
actor-handle validity helper was too strong. A further source review of
`QYCottage/BedrockTools` at commit
`4e44324d215987e1bef5cbe249151c844b678d1d` found direct semantic use of
the same legacy signature definitions:

- Its hitbox module resolves `SignatureId::ActorIsPlayer` and calls the
  resulting `bool(void*)` predicate on nearby actor pointers to distinguish
  players from other entities.
- Its skin-stealer module calls the same predicate on an attack target before
  treating that target as a player.
- Its tablist module iterates a runtime actor list and uses the predicate to
  filter player entries.
- Its hitbox module uses `kMobActorType = 0x100` for the nearby query, matching
  Player-Beam's current third argument. This supports interpreting `0x100`
  as the nearby query's mob/actor category selector, not as proof of a
  player-only list.
- Its `NearbyActors` wrapper represents the result as a three-pointer
  container of 16-byte `{Actor*, float distanceSquared}` entries and releases
  the returned `begin` allocation through `_ZdlPv`. This matches the
  structure observed in Player-Beam's exact-target disassembly. In addition,
  the exact-target caller at `0x0f23e44c` loads the returned begin pointer
  and passes it to `_ZdlPv` on both the normal and cleanup paths.

### Corrected interpretation

This is meaningful independent semantic corroboration for the legacy
`ActorIsPlayer` and nearby-query API names, and it strengthens the
three-pointer/16-byte-entry/`_ZdlPv` ownership interpretation. The earlier
handle-table analysis does not by itself disprove player classification: a
player predicate may use a registry/table lookup internally.

However, BedrockTools' call sites and source are not a same-build ABI proof
for the exact 1.26.71.1 library. The exact-target candidate's long wildcard
pattern includes bytes after its boolean-returning routine, including the
next function's prologue; that can be a deliberate uniqueness suffix, but
the signature must still be split and its entry boundary checked before use.
The target's table lookup must be traced far enough to identify what key or
registry it checks. Therefore:

- Do not describe `ActorIsPlayer` as disproven; classify its semantics as
  **plausible and independently corroborated, but not yet exact-build
  approved**.
- The nearby query's `0x100` argument is corroborated as the mob/actor
  category selector, not a player-only filter. Keep an explicit
  `ActorIsPlayer`-style predicate in the eventual filtering design, after
  its target entry and semantics are confirmed.
- The returned storage release through `_ZdlPv` now has exact-target caller
  evidence as well as independent wrapper precedent. Still verify the
  container's complete lifetime and guard against duplicate/free paths before
  reusing the current RAII wrapper.
- The independent hitbox source also corroborates the conceptual AABB
  component chain: state-vector component at actor + `0x230`, with the AABB
  component slot immediately after it. The target's actual AABB payload
  offset/layout and lifetime still need exact-build confirmation.

### Revised next checks

1. Reclassify and inspect the `ActorIsPlayer` candidate's function boundary
   and table key semantics using its target call sites; do not rely on the
   old function label alone.
2. Finish the nearby-query caller audit, including all early exits and
   destructor paths, before approving `BufferGuard`.
3. Inspect the exact target AABB payload load path and confirm the component
   slot and payload offset, rather than copying offsets from another version.
4. Keep the local-player question separate: a local-player tick callback can
   identify the origin actor, while the nearby query plus a validated player
   predicate is the candidate path for other players.

No runtime source, hook, signature, offset, Build ID gate, or configuration
default was changed by this source comparison. The 1.26.71.1 profile remains
fail-closed.


## BedrockTools source comparison: local-player event, actor predicate, and AABB chain (2026-12-17)

A second independent source comparison was made against
`QYCottage/BedrockTools` at commit
`4e44324d215987e1bef5cbe249151c844b678d1d`. Its README describes a native
Android/LeviLauncher mod, and its Hitbox module is structurally close to the
original Player-Beam design.

Relevant source observations:

- `LocalPlayerTickEvent` explicitly carries an `sdk::Player* player`.
  The Hitbox module subscribes to this event, stores the callback pointer as
  its local-player pointer, and reads the state-vector component at actor
  offset `0x230`. This is a useful independent design precedent for
  acquiring the local player from a local-player tick event rather than
  guessing a ClientInstance accessor.
- The same Hitbox module calls the nearby query with
  `kMobActorType = 0x100`, then applies `ActorIsPlayer` to each returned
  actor to distinguish players from non-player entities.
- The BedrockTools wildcard definition for `ActorIsPlayer` is textually
  identical to Player-Beam's legacy wildcard signature. Its call sites use
  the function as a player predicate in hitbox filtering, attack-target
  validation, and tablist filtering.
- Its actor offsets define the state-vector component at `+0x230`, rotation
  component at `+0x240`, and level at `+0x1F0`. Its AABB accessor reads the
  AABB component pointer from `actor + 0x230 + 8`, then reads the AABB
  payload at offset zero inside that component. This matches the pointer
  chain currently assumed by Player-Beam's `readActorAabb`.
- Its nearby-actor wrapper uses 16-byte entries and a three-pointer result
  object, and releases the returned allocation through `_ZdlPv`.

### What this changes

Together with the exact-target caller cleanup evidence recorded above, this
makes the current nearby-query representation and release path substantially
better supported. The `0x100` argument is consistently used as the mob/actor
query category; it is not a player-only selector. The intended filtering
shape is therefore: enumerate nearby actors, exclude the local actor, then
apply a validated player predicate.

The same-signature call sites also mean the `ActorIsPlayer` candidate should
not be dismissed merely because its implementation performs a registry/table
lookup. That lookup may be how the engine identifies player-backed actors.
Its exact-target semantics remain unapproved because the BedrockTools source
does not establish the exact version of its binary profile, and its wildcard
signature includes a uniqueness suffix beyond the candidate's return. The
target's own callers and key comparison still need to be inspected.

The local-player path is now a more focused question: the independent
1.26.71.1 implementation hooks the exact same tick RVA and treats its
callback argument as a player object, while BedrockTools exposes that
concept through an explicit `LocalPlayerTickEvent`. This is strong
cross-project corroboration, but Player-Beam must still prove the target
callback dispatch and whether it is strictly local-player-only before
publishing that pointer.

The AABB pointer chain is also strongly corroborated across source projects,
but exact-target payload layout/lifetime still needs a direct target check.
No runtime code, function pointer, signature, offset, Build ID gate, or
configuration default was changed. The 1.26.71.1 runtime profile remains
fail-closed.


## Follow-up: CI confirmation and evidence classification (2026-12-17)

The previously pending package workflows have now completed:

- Run #204: https://github.com/UnsungBaker/Player-Beam/actions/runs/50170125093
  - Geometry tests, signature scanner tests, the closed 1.26.71.1 runtime-gate test, Android toolchain setup, package build, and artifact upload all succeeded.
- Run #206: https://github.com/UnsungBaker/Player-Beam/actions/runs/50170350872
  - The same test/build/upload steps all succeeded.
  - Artifact: `player-beam`, ID `17169956734`, 471,449 bytes.
- Release publishing was skipped in both runs. These are CI artifacts, not new GitHub Releases.

These results establish that the current source still compiles and that its geometry/scanner tests pass while the target profile remains fail-closed. They do not establish in-game behavior or native ABI safety.

### Reconciled evidence status

The two independent source comparisons and the exact-target disassembly should be read together:

| Area | Current evidence | Status |
|---|---|---|
| Local-player callback | Exact 1.26.71.1 external profile uses the same tick RVA with a player-like argument; BedrockTools has an explicit local-player tick event | Strong corroboration; local-only dispatch still unproven |
| Player predicate | BedrockTools uses the same wildcard signature as a player filter in hitbox, tablist, and attack-target code | Plausible and independently corroborated; exact target table-key semantics and function boundary still need confirmation |
| Nearby query category | Both implementations use `0x100` as a mob/actor category, then filter actors with the player predicate | Not player-only; preserve explicit player filtering |
| Nearby result storage | Exact target returns a three-pointer object with 16-byte records; an exact-target caller frees the begin pointer through `_ZdlPv` on normal and cleanup paths; BedrockTools uses the same wrapper shape | Substantially corroborated; finish caller/destructor audit before approving the RAII wrapper |
| AABB pointer chain | BedrockTools reads state component at `+0x230`, AABB component slot at `+0x238`, payload at component offset zero | Strong source corroboration; exact target payload layout and lifetime still unverified |
| Render/tessellator addresses | Six code locations have exact-build fingerprint corroboration from the independent 1.26.71.1 profile | Address identity strengthened; Player-Beam ABI, object layouts, and hook relocation remain separate blockers |

### Important source-level hazard retained

The current `readActorAabb` reads both `actor + 0x230` and `actor + 0x238`, but only uses the second pointer. The independent source explains this as a component layout (state-vector component followed by the AABB component slot); it does not make arbitrary pointer dereferences safe. The first read should remain a validation step only if its required semantics and lifetime are established for this exact build. Do not remove it or replace it with an unchecked read as a cosmetic cleanup.

The current `tickDetour` still stores whichever actor reaches the callback after the player predicate. Until local-only dispatch is proven, this could overwrite the local snapshot with another player. This is a concrete reason not to enable the hook yet.

### Next exact-build work

1. Trace the tick callback's indirect dispatch/registration path and establish whether the argument is always the local player.
2. Split the actor-predicate signature at the actual function boundary, then inspect callers and the registry/table key comparison to establish exact semantics.
3. Finish all nearby-query caller cleanup paths and confirm there is no double-free or alternate destructor path.
4. Verify the target AABB payload fields and lifetime, then inspect material/shader/tessellator object accesses.
5. Validate the ARM64 hook trampoline's displaced-instruction relocation behavior before detouring either render or tick.

No runtime implementation, function pointer, signature, offset, Build ID gate, or config default was changed. The 1.26.71.1 profile remains fail-closed and is not approved for installation/testing.



## Follow-up: run #207 package artifact inspection (2026-12-17)

Run #207 completed successfully:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50190244496

The uploaded `player-beam` artifact (ID `17177549927`, 471,496 bytes)
was downloaded and inspected as a package, not installed into Minecraft.

Package inventory:

- `player_beam-v1.0.0-arm64-v8a.levipack` — ARM64 package.
- `player_beam-v1.0.0-armeabi-v7a.levipack` — ARMv7 package.
- The ARM64 package contains `libplayer_beam.so`, manifest, icon, and config.
- The ARM64 native library is ELF64/AArch64, Android API 28, NDK r28c.
- The ARMv7 native library is ELF32/ARM EABI5, Android API 28, NDK r28c.
- Manifest entry is `libplayer_beam.so`; package version is `v1.0.0`.
- Packaged config retains `enabled: false`, `boxColor: "#FF2020"`,
  and `boxWidth: 1.2000000476837158`.

Hashes from the inspected ARM64 package:

- Package ZIP:
  `3b1032c302097c06bec025c3b64937a72157703c780328eb264a919c8c51a670`
- `libplayer_beam.so`:
  `291284aa3d8d566b8ca3e6a7f86c2302fcc4fd3876d948305090a015720c3adf`

This verifies that CI produced both architecture packages and that the default
configuration remains disabled. It does not verify installation, game loading,
rendering, or compatibility with the supplied 1.26.71.1 library.

No runtime code, signatures, offsets, hook targets, or Build ID gate were
changed. The target 1.26.71.1 profile remains fail-closed and is not approved
for in-game testing.


## Callback semantics and nearby-container RAII cross-check (2026-12-18)

A focused source-level inspection was made at the pinned BedrockTools commit
`4e44324d215987e1bef5cbe249151c844b678d1d`, following the earlier
cross-project comparison.

### What the independent hook actually establishes

In `src/core/GameHooks.cpp`, BedrockTools installs its detour on the
`NormalTick` signature. Its detour:

1. casts the incoming `actor` pointer to `sdk::Player*`;
2. publishes `LocalPlayerPreTickEvent{player}`;
3. calls the original tick function with the same pointer; and
4. publishes `LocalPlayerTickEvent{player}`.

The event declaration contains only a `Player*`; the detour shown does not
check actor identity, compare against a ClientInstance local-player pointer,
or filter invocations. The name `LocalPlayerTickEvent` therefore documents
how BedrockTools treats this callback, but the source alone does **not** prove
that the underlying `NormalTick` entry is dispatched exclusively for the
local player. This is an important limit on the previous corroboration.

The independent implementation does confirm that the same signature is
used as a player-shaped tick callback and that its consumers treat the
event's pointer as their local player. It does not close the exact-build
dispatch question for Player-Beam. Do not remove the local-player identity
guard from the investigation or enable the current snapshot logic on this
evidence alone.

### Nearby result wrapper details

The same pinned source defines a 16-byte
`DistanceSortedActor { Actor*, float distanceSquared }` record and a
three-pointer `NativeVector` result. Its `NearbyActors` wrapper:

- invokes the nearby query as a value-returning function;
- exposes the range as a span;
- deletes copy construction and copy assignment; and
- releases `result.begin` through the `_ZdlPv` function in its destructor.

This gives useful RAII and non-copyability precedent for Player-Beam's
`BufferGuard`. Combined with the exact-target caller already identified at
RVA `0x0f23e44c`, which passes the returned begin pointer to `_ZdlPv`,
the allocator pairing is now strongly corroborated. The remaining check is
the complete exact-target lifetime/cleanup path for the same call behavior,
including whether the returned begin pointer can be null and whether any
caller path transfers or destroys ownership differently. The external wrapper
is corroboration, not a substitute for that target-binary audit.

### Decision

No runtime code, function signature, hook, offset, or Build ID gate was
changed. Keep the 1.26.71.1 profile fail-closed until the tick dispatch/local
identity, render ABI/material contract, object layouts, and hook trampoline
behavior are proven for the exact target.
