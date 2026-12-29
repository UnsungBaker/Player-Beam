# Player Beam renderer source audit — 2026-12-28

## Scope

This is a source-level compatibility audit of `prototype/player-boxes` against the supplied Minecraft 1.26.71.1 profile. It is not a runtime test and does not authorize enabling hooks.

## Findings in Player Beam

### Runtime profile is not wired into the renderer

`src/mod/WorldRenderer.cpp` resolves the eight patterns from the legacy `GameSignatures.h`. `src/mod/GameSignatureScanner.h` still requires Build ID `c49cfa3e05869104c8915406b8865945b9d9c8a7`, while the supplied 1.26.71.1 ELF is `fe42af0577971740c92ff18cd32978ef4287d824`.

The 1.26.71.1 fingerprints in `GameSignatures_1_26_71_1.h` remain research-only. Replacing the Build ID or swapping in those byte patterns would not validate the callback ABI, object layouts, or actor enumeration.

### Tessellator calls remain assumptions

The current source declares:

- `TessellatorBeginFn = void (*)(void*, void*, int, int, int)`
- `TessellatorColorFn = void (*)(void*, float, float, float, float)`
- `TessellatorVertexFn = void (*)(void*, float, float, float)`

It invokes Begin with `(tessellator, nullptr, 4, 24, 0)` for each box, then submits 24 vertices. The exact-build fingerprints identify candidate function byte sequences, but do not by themselves prove these prototypes, the meaning of the mode/count parameters, or the validity of the tessellator object obtained from the screen context. No caller-based ABI proof was found in this pass.

### RenderMesh material argument is a high-priority discrepancy

Player Beam computes `materialAddress = rendererPlayer + 0x1090`, checks the pointer stored there with `readPointer(materialAddress, materialValue)`, but then passes `materialAddress` to RenderMesh. The loaded `materialValue` is not used.

A separate public 1.26.71.1 native-renderer implementation uses the same four-argument RenderMesh function-pointer shape and a 0x58-byte temporary mesh buffer, but its material value is a `std::shared_ptr<void>` (16 bytes) and it passes the address of that shared_ptr object to RenderMesh. Its 1.26.71.1 path also checks additional material lookup, key construction, map, use, deletion, and render-context fingerprints before accepting the profile.

This is useful comparative evidence, not proof that Player Beam must use the same material object. It does show that Player Beam's current eight-byte slot address cannot be assumed equivalent to a validated material smart-pointer object. Do not change the argument until the exact target RenderMesh callee and a matching caller establish the expected third-argument representation.

Reference profile:
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/NativeCandidate26711.hpp`
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/WorldLyrics3D.hpp`

### lineThickness is not implemented

The config value is loaded but not used by the box geometry or Tessellator calls. The current geometry emits line segments; a width parameter cannot be considered applied merely because it exists in config. The correct implementation depends on the verified primitive/material path and how the target renderer represents line width.

## Checklist status

- Render thread: **unconfirmed**. Static EGL callsites do not establish the world surface or thread identity.
- Safe drawing point: **unconfirmed**. A candidate RenderLevel entry is not enough without callback ABI, thread, state, and lifetime checks.
- Tessellator / RenderMesh arguments: **unconfirmed**. The material argument has a high-priority mismatch to investigate.
- `lineThickness`: **not implemented**.
- Minecraft 1.26.71.1 runtime test: **not performed**. Keep the runtime gate closed.

## Next evidence required

1. Disassemble exact-target callers of TessellatorBegin, Color, Vertex, and RenderMesh, tracking argument registers and object addresses into each call.
2. Disassemble the complete RenderMesh callee and validate the third-argument material representation and fourth-argument mesh-data layout.
3. Trace the selected render callback to the actual world-render surface/thread and verify safe hook entry/exit and cleanup.
4. Only after those contracts are proven, implement width using a supported geometry/material path and add tests.


## Exact-build reference corroboration — 2026-12-28 (continued)

The public `TerserahGw/levimusic-android` source was inspected at commit
`e1d6ea5cf2f01ce2d30ff804e066d99a1a873660`. Its 1.26.71.1 profile records
the same target identity:

- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- `RenderLevel`: RVA `0x0ad69980`
- `TessellatorBegin`: RVA `0x0a1ed7d0`
- `TessellatorColor`: RVA `0x0a1edd84`
- `TessellatorVertex`: RVA `0x0a1ee020`
- `MeshHelpersRenderMeshImmediately2`: RVA `0x0ad31764`

Its exact-build profile additionally checks render-coordinate and tessellator
context fingerprints, plus material-key construction, lookup, map, use,
pointee, and deletion paths before accepting the 1.26.71.1 renderer ABI.
This is materially stronger than merely matching the five drawing-function
byte patterns.

### RenderMesh material representation

In that source, `MaterialPtr` is `std::shared_ptr<void>` with a compile-time
size check of `0x10`. The native material lookup returns this type, and the
draw call passes `&material` as RenderMesh's third argument. The selected
material is resolved from the verified material group (including the
`selection_box` candidate).

Player Beam currently passes `rendererPlayer + 0x1090`, an address of an
eight-byte pointer slot, rather than the address of a 16-byte shared-pointer
object. Because both implementations bind the same exact-build RenderMesh
entry and use the same four-argument function-pointer shape, this is now a
high-confidence ABI discrepancy to resolve before any call is enabled.
It is still not a substitute for inspecting the exact callee and its
matching in-binary callers; do not simply change the argument or copy the
other project's material lookup implementation.

Reference files:
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/NativeCandidate26711.hpp`
- `https://github.com/TerserahGw/levimusic-android/blob/e1d6ea5cf2f01ce2d30ff804e066d99a1a873660/src/WorldLyrics3D.hpp`

### Tessellator primitive comparison

The same exact-build reference calls TessellatorBegin with mode `1` and
four vertices per quad, then emits four vertices for each quad. Player Beam
uses mode `4` and 24 vertices for twelve independent line segments. This
does not prove mode `4` is wrong—the intended primitive differs—but confirms
that the mode/count contract must be derived from the target function and
matching native callers, not inferred from the signature alone. No change to
Player Beam's mode or count is justified yet.

### Render callback comparison

The reference installs its render hook at the exact-build `RenderLevel`
candidate and draws after the original callback. It also validates renderer
and screen-context pointers, the renderer-player slot, tessellator slot, and
shader-color storage before drawing. This independently supports
`0x0ad69980` as a world-render callback candidate. It does not identify the
actual EGL surface/thread or prove Player Beam's own hook prototype and
lifetime behavior; those remain open.

### Updated next steps

1. Disassemble `0x0ad31764` and exact-build callers to establish the third
   argument's concrete object representation and the fourth argument's
   mesh-buffer contract.
2. Inspect callers of the three Tessellator methods to establish mode,
   vertex-count, and object-argument semantics for line primitives.
3. Trace `RenderLevel` through runtime surface ownership/thread identity;
   the external implementation is corroboration, not a runtime thread proof.
4. Keep `lineThickness` unimplemented until a validated line/material path
   is available.


## Exact-build TessellatorBegin caller found — 2026-12-28 (continued)

The 1.26.71.1 reference profile includes a verified call-site fingerprint at
RVA `0x8d431b4` and its audit script asserts that the branch at
`0x8d431c8` targets the exact `TessellatorBegin` entry at `0xa1ed7d0`.
Decoding the supplied instruction bytes immediately before that branch gives:

- `ldr x26, [x25, #0xb0]`
- `mov x0, x26`
- `mov w2, #5`
- `mov w3, #2`
- `mov w4, wzr`
- `bl 0xa1ed7d0`

This is direct exact-build evidence that one native caller obtains the
Tessellator from context offset `0xb0` and passes arguments in x0, x2, x3,
and x4 as shown. It does not establish x1's value, the semantic meaning of
mode `5`, or the correct mode for Player Beam's line segments. The external
renderer also uses mode `1` for quads; Player Beam's mode `4` is still
unverified. Do not change it based only on these examples.

## Read-only call-site audit automation

Added a research-only AArch64 scanner and GitHub Actions workflow:

- `scripts/audit_render_abi_26711.py`
- `.github/workflows/renderer-abi-audit.yml`

The workflow downloads the exact `binary-test3/libminecraftpe.so`, checks
its SHA-256 and GNU Build ID, scans executable segments for direct `BL`
references to the five candidate renderer functions, and stores bounded
Capstone disassembly windows around each caller and function entry as an
artifact. It does not install hooks or modify runtime code.

The workflow has been committed and its first execution is recorded
below. A corrected-checksum run is still needed to produce the disassembly
report. Even a successful static report will not prove indirect calls, EGL
surface ownership, runtime thread identity, or live object lifetime.


## Workflow run #1 — target checksum pin corrected

The first run of the new audit workflow was
[run 52432361434](https://github.com/UnsungBaker/Player-Beam/actions/runs/52432361434).
The binary download succeeded and reported:

- File size: `340430632` bytes
- Actual SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- GNU Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

The Build ID and downloaded SHA match the public 1.26.71.1 reference profile.
The scan stopped because the newly added script was initially pinned to a
stale SHA from earlier notes. The script's expected checksum has now been
corrected to the SHA actually returned by the current `binary-test3` asset
in commit `682387b8ea4c77d3351e4d945137e4e72a9e8168`.

Run #1 produced no disassembly artifact because identity validation correctly
failed closed before scanning. The corrected script has not yet produced a
new report; no RenderMesh or Tessellator call-site conclusion is drawn from
that failed run.


## Corrected exact-build call-site audit — 2026-12-29

The corrected-checksum workflow completed successfully in
[run #3](https://github.com/UnsungBaker/Player-Beam/actions/runs/52432501211),
using the exact ELF identity recorded above. It found direct AArch64 BL callers:

| Target | Direct callers |
|---|---:|
| RenderLevel | 2 |
| TessellatorBegin | 61 |
| TessellatorColor | 102 |
| TessellatorVertex | 153 |
| RenderMesh | 19 |

### RenderLevel callback arguments

The two exact-build callers at 0x92ad0d8 and 0x92ad168 explicitly set
x0, x1, and x2 before calling 0x0ad69980. The candidate function
entry stores x0, x1, and x2 into separate saved registers. This strongly
corroborates the three-pointer callback shape used by Player Beam. It does not
identify the EGL surface, prove render-thread ownership, or validate object
lifetime during unload.

### Tessellator primitive and argument evidence

The exact-build TessellatorBegin entry at 0x0a1ed7d0 stores w2 as the
primitive selector and w3 as the requested capacity. Its internal capacity
checks divide the vertex count by:

- 4 when the selector is 1;
- 2 when the selector is 4;
- 3 when the selector is 2.

This is consistent with selectors 1, 4, and 2 representing four-,
two-, and three-vertex primitives respectively. In particular, Player Beam's
selector 4 is consistent with independent line segments, and a capacity of
24 is consistent with 12 two-vertex edges. The source call
Begin(tessellator, nullptr, 4, 24, 0) therefore has strong exact-build
support for its primitive selector and vertex count.

The exact-build TessellatorColor body consumes four floating-point values
from s0–s3 and scales them by 255 before integer conversion. The
TessellatorVertex body consumes three coordinates from s0–s2. These
observations corroborate the current color and vertex argument shapes.
The audit remains static and does not prove the live tessellator object's
lifetime or the full meaning of every parameter.

### RenderMesh material argument — previous warning corrected

The exact-build RenderMesh candidate has 19 direct callers. At caller
0x0ad904f0, the instructions set:

- x2 = x19 + 0x1090;
- x3 = x29 - 0x50 (a stack-local address);
- x0 = x20;
- x1 = x21;

immediately before calling 0x0ad31764.

This is an important native precedent for a third argument at offset
+0x1090. The caller's base register x19 still needs to be traced back to
its object identity before equating it conclusively with Player Beam's
rendererPlayer. The callee saves the original third argument in x21 and
fourth argument in x20, then forwards them to its downstream helper;
this confirms the argument positions but not their C++ object types.

Correction to the earlier warning: Player Beam's readPointer reads only the
first machine word at rendererPlayer + 0x1090; that does not establish
that the whole object is only eight bytes. The address passed to RenderMesh
could still refer to a larger object such as the 16-byte shared_ptr<void>
used by the independent reference implementation. Therefore the earlier
claim that Player Beam necessarily passed an eight-byte pointer-slot object
was too strong and is withdrawn. The material representation remains open
until the extended caller context and object-base provenance are checked.

The fourth argument at 0xad904f0 is a stack-local address, but its complete
size/layout is not established by the short callsite window. The independent
reference's 0x58-byte temporary is corroborating evidence only, not proof
that this exact caller uses the same layout.

### Updated checklist

- Render thread: **unconfirmed**. RenderLevel is corroborated as a callback
  candidate, but EGL surface/thread ownership remains unproven.
- Safe drawing point: **partially corroborated**. The exact-build RenderLevel
  callback shape and Tessellator context use are supported; object lifetime,
  surface identity, and safe cleanup are still open.
- Tessellator / RenderMesh arguments: **partially validated**. Tessellator
  selector 4, 24 vertices, color floats, and vertex floats have strong
  exact-build support. RenderMesh argument positions are supported, but
  material-base identity and mesh-buffer layout still need wider caller
  tracing.
- lineThickness: **not implemented**. The line primitive evidence does not
  establish a native line-width parameter.
- Minecraft 1.26.71.1 runtime test: **not performed**. Keep runtime hooks
  disabled until the remaining contracts and thread/surface checks are safe.

A follow-up audit run (#4) expands the 0xad904f0 caller window by 0x800
bytes to trace the base register and stack-local object. Its result is pending
at the time of this update.


### Actor state-vector versus AABB slot

The exact-build reference profile reuses the 1.26.70.3 actor layout and
explicitly records stateVector at offset 0x230. This corroborates Player
Beam's actor state-vector offset at +0x230 for the pose read in tickDetour.

It does not validate the separate AABB pointer assumed at actor+0x238.
In readActorAabb, the pointer loaded from actor+0x230 is assigned to
componentBase but never used; the AABB is read through the pointer loaded
from actor+0x238. No exact-build caller/layout evidence currently proves
that +0x238 is an AABB component pointer or that the pointed memory begins
with two Vec3 values. Keep player-box drawing disabled until that slot and
the bounds structure are independently validated.


### Extended RenderMesh caller window — run #5

The follow-up [run #5](https://github.com/UnsungBaker/Player-Beam/actions/runs/52503249900)
completed successfully and emitted the expanded context around 0xad904f0.
The earlier run #4 did not contain this context because the scanner's
extended-window block was outside the caller loop; that scope error was
corrected before run #5.

The expanded disassembly shows a function beginning at 0xad8fe34 with
x19 = x0, x22 = x1, x24 = x2, x21 = x3, and x23 = x4. The RenderMesh
call later uses x2 = x19 + 0x1090 and x3 = x29 - 0x50. The function also
reads fields at x19 + 0x628 and x19 + 0x630, and obtains a Tessellator
from a context derived from its second argument at offset +0xb0.

This is stronger evidence that +0x1090 is a material-bearing field on
the first argument object of this native rendering function. However,
the first argument's identity is not yet established as the exact
rendererPlayer object used by Player Beam. The stack-local object passed
as x3 also needs its complete size and layout established. Run #6 adds
the containing function and its two downstream RenderMesh helpers as
additional scan targets so their direct callers and entry code can be
compared.

### Follow-up audit status

- Run #4: scanner succeeded but its extended-window field was absent due
  to the loop-scope bug described above; do not use it for base-register
  provenance.
- Run #5: scanner succeeded and produced the extended caller context.
- Run #6: currently running with added targets at 0xad8fe34, 0x11747590,
  and 0x11747700. Its output is still pending.


### RenderMesh helper chain — run #6

The exact-build [run #6](https://github.com/UnsungBaker/Player-Beam/actions/runs/52503428211)
completed successfully. It found:

- 0 direct BL callers for the function at 0xad8fe34;
- 17 direct BL callers for the submit helper at 0x11747590;
- 7 direct BL callers for the dispatch helper at 0x11747700.

The RenderMesh callee at 0xad31764 preserves its original third argument
and forwards it as x2 to 0x11747590, while forwarding the original fourth
argument as x5. The submit helper preserves x2 and forwards x5 as x6 to
0x11747700. At the dispatch-helper entry, x20 is assigned from x2, then
the code loads the first pointer-sized field from [x20] and accesses
[x8 + 0x40] through that pointer.

This makes the third argument's representation more consistent with an
address of a pointer-owning object (for example, the shared_ptr object used
by the independent reference), rather than a direct material pointer.
Combined with the native caller passing x19+0x1090, this substantially
supports Player Beam's choice to pass the address of the +0x1090 field.
However, the C++ type is not proven by this disassembly alone.

The function at 0xad8fe34 has no direct BL callers in the executable scan,
so its first argument's identity is still unresolved. It reads fields at
+0x628 and +0x630 and uses +0x1090 as the third RenderMesh argument. The
RenderLevel entry independently loads rendererPlayer from levelRenderer
+0x440 and reads camera coordinates at rendererPlayer offsets +0x61c
through +0x630. This is strong structural corroboration that the object
used by the 0xad8fe34 path may be rendererPlayer, but without its indirect
dispatch/vtable reference this remains a hypothesis, not a completed proof.

### Updated follow-up

Run #7 expands the entry windows for RenderMesh and both helpers to inspect
how the fourth argument is consumed. It also retains the caller-base
function as a scan target. Run #7 is in progress; no result is claimed yet.


### RenderMesh fourth-argument field access — run #7

The exact-build [run #7](https://github.com/UnsungBaker/Player-Beam/actions/runs/52503675464)
completed successfully. In the dispatch helper, the original fourth
RenderMesh argument arrives in x6 and is preserved in x24. The helper then
loads a 32-bit field from [x24 + 0x18]. This proves that the fourth argument
points to data with an accessed field at offset +0x18; it does not prove the
complete structure size or layout. The fourth-argument contract therefore
remains only partially validated.

### Indirect-owner reference scan — run #8

The follow-up [run #8](https://github.com/UnsungBaker/Player-Beam/actions/runs/52505565577)
verified the exact target ELF and scanned RELA entries plus relative
32-bit references for the candidate function at 0xad8fe34.

Results:
- No RELA entry had an addend equal to the candidate function.
- One relative 32-bit match was found in section .eh_frame at slot
  0x50ce7a8, with displacement +0x5cc168c resolving to 0xad8fe34.
- No relative reference in this result identifies a vtable slot or a
  runtime object owner. The .eh_frame match is unwind metadata, not
  evidence of a virtual dispatch entry.

Consequently, the first-argument object's identity in the function at
0xad8fe34 remains unresolved. This scan does not establish render-thread
ownership, callback registration, or a safe hook point. The next useful
static route is to inspect the function's unwind/FDE record only as a
function-boundary aid, then continue tracing its indirect callers through
nearby code/data references and candidate vtable/type metadata. Do not
treat the .eh_frame match as a vtable reference.

### Current checklist after run #8

- Render thread: **unconfirmed**.
- Safe drawing point: **partially corroborated, not approved**.
- Tessellator / RenderMesh arguments: **partially validated**. The
  Tessellator mode/count/color/vertex call shapes are strongly supported.
  RenderMesh argument forwarding and the fourth-argument +0x18 field access
  are established, but the material owner's identity and full mesh-data
  layout remain open.
- lineThickness: **not implemented**.
- Minecraft 1.26.71.1 runtime test: **not performed**. Keep runtime
  drawing disabled.


### Indirect-owner reference scan — run #9

The follow-up [run #9](https://github.com/UnsungBaker/Player-Beam/actions/runs/52506755685)
completed successfully on commit
`960cd9f14c3bb9a8b99139feffa857c05f647880`. It verified the same
1.26.71.1 ELF identity and repeated the RELA, relative-pointer, and
ADRP+ADD executable-reference scan with the candidate function address
included directly as a destination.

Results:
- No RELA entry had an addend equal to `0xad8fe34`.
- The only relative 32-bit match remained the `.eh_frame` slot at
  `0x50ce7a8`.
- No executable ADRP+ADD reference to the candidate function or that
  relative slot was reported.

This does not prove that the function has no indirect callers: the scan
covers only the address-materialization patterns implemented in this
workflow and can miss other instruction sequences, pointer encodings,
or runtime-generated dispatch. It does mean this scan added no owner,
vtable, or render-thread evidence. Do not treat the unwind metadata match
as an indirect-dispatch reference.

The next static investigation should avoid repeating the same narrow
pattern scan. A useful follow-up is to decode the FDE associated with
`0xad8fe34` for function-boundary context, then inspect nearby read-only
and relocation-backed data for candidate vtable/type metadata and trace
references using more than ADRP+ADD (including literal loads and
MOVZ/MOVK address construction). Even a match would need caller/register
provenance before identifying the object owner.

### Current checklist after run #9

- Render thread: **unconfirmed**.
- Safe drawing point: **partially corroborated, not approved**.
- Tessellator / RenderMesh arguments: **partially validated**. The
  Tessellator mode/count/color/vertex call shapes are strongly supported.
  RenderMesh argument forwarding and the fourth-argument +0x18 field access
  are established, but material-owner identity and full mesh-data layout
  remain open.
- `lineThickness`: **not implemented**.
- Minecraft 1.26.71.1 runtime test: **not performed**. Keep runtime
  drawing disabled.


## RenderLevel caller-chain follow-up — 2026-12-29

The exact-build caller-chain workflow completed successfully:

- [RenderLevel caller-chain run](https://github.com/UnsungBaker/Player-Beam/actions/runs/52520635052)
- Artifact: `renderlevel-caller-chain`, ID `18143363253`
- [Upstream-dispatch follow-up run](https://github.com/UnsungBaker/Player-Beam/actions/runs/52522374612)
- Artifact: `renderlevel-upstream-dispatch`, ID `18145650774`
- [Independent ancestor-chain run](https://github.com/UnsungBaker/Player-Beam/actions/runs/52522299430)
- Artifact: `renderlevel-ancestor-chain`, ID `18145386783`

All three workflows verified the exact target ELF SHA-256 and GNU Build ID before scanning.

### What the new call-chain trace establishes

The two calls to RenderLevel at `0x0ad69980` are inside the same function range:
`0x092acfac..0x092ad68c`. Both callsites prepare x0, x1, and x2 from
saved registers before the call. The containing function itself is called
from `0x092acc8c..0x092acfa8` at callsite `0x092ace70`, with x0, x1,
and x2 passed through.

This confirms a two-level direct-call relationship around the RenderLevel
candidate, but it does not identify the top-level owner or thread.

### Important negative result

The exact-build executable scan found **zero direct BL callers** of
`0x092acc8c`. A separate ancestor-chain workflow independently reported
the same result. This means the current direct-call scan cannot trace above
that function. It does **not** prove the function is unused: it may be
entered through an indirect call, a virtual dispatch/table, a function
pointer, or another address-materialization pattern not covered by this
direct-BL scan.

The next useful investigation is therefore an exact-build search for
references to `0x092acc8c` in relocation-backed data and executable code,
including ADRP/ADD, literal loads, MOVZ/MOVK construction, and likely
dispatch tables. Any candidate reference must be traced back to its object
and caller before assigning a class or thread.

### Thread evidence correction

The prologue in both functions reads `TPIDR_EL0 + 0x28` and later compares
the saved value in the epilogue. This pattern is consistent with a stack
protector canary. It is **not** evidence that the function belongs to a
particular render thread. The imported `pthread_self` symbol is also not
thread-identity proof without a relevant callsite and runtime context.

### Current checklist after this follow-up

- Render thread: **unconfirmed**. The top-level owner of `0x092acc8c`
  and runtime thread identity remain unresolved.
- Safe drawing point: **partially corroborated, not approved**. RenderLevel
  remains a world-render candidate, but the dispatch owner, pass boundary,
  surface, and lifetime checks are still open.
- Tessellator / RenderMesh arguments: **partially validated**. The
  Tessellator mode-4 / 24-vertex substep remains strongly supported.
  RenderMesh third-argument forwarding and fourth-argument field access
  are known, but the full mesh-data layout and owner provenance remain open.
- `lineThickness`: **not implemented**.
- Minecraft 1.26.71.1 runtime test: **not performed**. Keep runtime drawing
  disabled.


## RenderLevel indirect-dispatch and relocation follow-up — 2026-12-29

Additional exact-build workflows were added and completed:

- [Indirect-dispatch scan](https://github.com/UnsungBaker/Player-Beam/actions/runs/52522664353), artifact `18145995464`.
- [Relocation-owner scan](https://github.com/UnsungBaker/Player-Beam/actions/runs/52522992744), artifact `18145258101`.
- [Table-usage scan](https://github.com/UnsungBaker/Player-Beam/actions/runs/52523325659), artifact `18144433597`.
- [Table-relocation-user scan](https://github.com/UnsungBaker/Player-Beam/actions/runs/52523687723), artifact `18144613280`.

Every run verified the pinned target SHA-256 and Build ID before analysis.

### Confirmed relocation slots

The corrected relocation parser found two `R_AARCH64_RELATIVE` entries in
`.rela.dyn` whose addends point to the two RenderLevel-chain functions:

- relocation storage slot `0x13ad0080` in `.data.rel.ro` points to
  `0x092acc8c`;
- relocation storage slot `0x13ad02e0` in `.data.rel.ro` points to
  `0x092acfac`.

The surrounding `.data.rel.ro` region contains a dense sequence of other
function-pointer relocations. This is evidence that both functions are
represented in a static function-pointer region. It is **not enough to call
the region a vtable** or to identify its owning class: no executable
ADRP/ADD/LDR sequence was found that directly loads either exact slot, and
the follow-up found no relocation whose addend points back into the table
range.

The previous broad raw-data scan reported apparent matches inside
`.rela.dyn` and `.eh_frame_hdr`; these were relocation/unwind metadata,
not independent code references. They must not be interpreted as vtable
xrefs.

### Current dispatch conclusion

- `0x092acfac..0x092ad68c` contains both direct calls to RenderLevel.
- `0x092acc8c..0x092acfa8` calls that containing function at
  `0x092ace70`.
- Direct-BL scans found zero callers of `0x092acc8c`.
- The relocation at `0x13ad0080` proves a static pointer slot targets
  `0x092acc8c`, but no code/object provenance has yet connected that slot
  to the runtime caller.

The next useful route is to trace how the `.data.rel.ro` pointer region
is referenced indirectly (for example through an object vptr, registration
table, or constructor path), rather than repeat direct-BL or direct
ADRP/ADD scans.

### Thread-marker correction

The `TPIDR_EL0 + 0x28` value saved in the two function prologues is checked
again in their epilogues. This is consistent with the platform stack
protector canary and is not evidence of render-thread identity. The
`pthread_self` import likewise does not prove that these functions call
it or identify a render thread.

### Checklist after the relocation follow-up

- Render thread: **unconfirmed**.
- Safe drawing point: **partially corroborated, not approved**.
- Tessellator / RenderMesh arguments: **partially validated**. The
  Tessellator mode-4 / 24-vertex substep remains the only completed
  substep; the full RenderMesh contract is still open.
- `lineThickness`: **not implemented**.
- Minecraft 1.26.71.1 runtime test: **not performed**. Runtime drawing
  remains disabled.


## RenderLevel relocation-neighborhood and wrapper-disassembly follow-up — 2026-12-29

Two more read-only exact-build audits completed:

- [Relocation-neighborhood audit](https://github.com/UnsungBaker/Player-Beam/actions/runs/52532659309), artifact `18147699833`.
- [Wrapper indirect-call audit](https://github.com/UnsungBaker/Player-Beam/actions/runs/52532742107), artifact `18147923815`.

Both verified the pinned SHA-256 and GNU Build ID before disassembly.

### Relocation cluster clarification

The neighborhood audit reports 189 `R_AARCH64_RELATIVE` entries in the requested range; the earlier broader relocation report counted 190 total entries because it also included one `R_AARCH64_ABS64` entry. This is a large pointer-rich region, not proof that every entry belongs to one vtable.

The two important relative relocations remain:

- `0x13ad0080 -> 0x092acc8c`
- `0x13ad02e0 -> 0x092acfac`

Other nearby entries include `0x13ad02d8 -> 0x092ab22c`. Their adjacency is compatible with a method-pointer region, but does not identify the table boundary, address point, object class, or runtime reader.

### Correction to the previous bounded register-dataflow interpretation

The earlier bounded scan reported two memory accesses resolving to page `0x13ad0000`. Manual disassembly of those FDEs shows that the relevant ADRP/ADD sequences materialize other addresses in the same page:

- `0x92c8b9c` materializes `0x13ad0cd8` and stores it into an object field.
- `0x92ec3e8` materializes `0x13ad07a8` and stores it into an object field.

Those are not references to the specific RenderLevel relocation slots at `0x13ad0080` or `0x13ad02e0`. The bounded scanner's two reported effective memory accesses therefore cannot be used as evidence that either RenderLevel slot is read. Treat them as page-level false positives for this ownership question.

### What the wrapper disassembly adds

The function ranges are confirmed by FDEs:

- `0x092acc8c..0x092acfa8`
- `0x092acfac..0x092ad68c`
- RenderLevel candidate: `0x0ad69980..0x0ad6a294`

The first function uses a pointer from `x21 + 0x180` as a polymorphic receiver and dispatches through several vtable offsets, including `+0x478`, `+0x70`, `+0x1b8`, `+0x510`, and `+0xa0`. It also calls the accessor at `0x0ad6984c`, then dispatches through `+0xc8` on the returned object. It directly calls `0x092acfac` at `0x092ace70`.

The second function similarly uses the receiver at `x20 + 0x180`, with multiple virtual dispatches. It calls the RenderLevel candidate at `0x0ad69980` from two callsites, `0x092ad0d8` and `0x092ad168`, preparing x0/x1/x2 from x22/x19/x24. At the first call path, x22 was returned by a virtual call on the `x20 + 0x180` receiver.

This is useful object/register provenance for the immediate caller chain. It does not identify the receiver's C++ class or prove the OS thread, EGL context, main world surface, or exact frame phase. The nearby disassembler symbol label `_ZdlPvSt11align_val_t` is merely the closest displayed symbol label for these addresses; it is not proof that these FDEs are the global aligned-delete implementation.

### Current conclusion

- RenderLevel has a real, structured caller path with repeated virtual dispatch on an object at offset `+0x180`.
- The relocation slots prove static pointers to the wrapper and its immediate caller.
- The exact code/object path that loads those slots remains unresolved.
- The bounded ADRP page scan did not resolve the owner; its two candidate loads are not valid slot xrefs.

### Checklist

- Render thread: **unconfirmed**.
- Safe drawing point: **not approved**; RenderLevel remains a candidate, but receiver identity, surface, frame phase, and callback lifetime are open.
- Tessellator / RenderMesh: **partially validated**; the Tessellator mode-4 / 24-vertex substep remains complete, while the full RenderMesh payload and material-owner provenance remain open.
- `lineThickness`: **not implemented**.
- Minecraft 1.26.71.1 runtime test: **not performed**. Runtime drawing remains disabled.


### Runtime integration gate recheck

A source-tree check on this branch confirms the exact-build research has not been integrated into the runtime:

- `src/mod/GameSignatureScanner.h` still expects the older Build ID
  `c49cfa3e05869104c8915406b8865945b9d9c8a7`.
- The target 1.26.71.1 Build ID is
  `fe42af0577971740c92ff18cd32978ef4287d824`.
- `src/mod/GameSignatures_1_26_71_1.h` contains research fingerprints, but
  `src/mod/WorldRenderer.cpp` is not wired to that namespace/profile.
- The runtime renderer still resolves the legacy signature set and installs
  tick/render detours using those addresses.

This is an additional hard gate: do not test or enable the current runtime
renderer against 1.26.71.1 by changing only the Build ID string. The target
callback ABI, owner/player identity, actor/AABB layout, Tessellator/RenderMesh
payload, render-thread/surface lifetime, and safe detour/unhook behavior must
be validated and integrated as a complete profile first.

No runtime C++ source was changed by the 2026-12-29 audits; only research
workflow files and this audit document were changed.
