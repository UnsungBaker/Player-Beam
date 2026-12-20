# Exact-build actor enumeration ABI audit — 2026-12-20

## Target
- Binary: user-supplied `binary-test3/libminecraftpe.so`
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- GNU Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
- Architecture: AArch64 Android, NDK r28c
- Evidence bundle: workflow run 50619493707, artifact `minecraft-elf-report` (ID 17363906837), downloaded and inspected locally.

## ActorFetchNearbyActorsSorted
Candidate entry: RVA `0x0f5b5c50`. The exact-build signature scan reports one aligned match, and the disassembly begins with a normal function prologue. There are seven direct references in the branch-reference report; the representative caller at `0x080e2320` provides useful ABI evidence.

At that call site:
- x0 is loaded from `[x20 + 0x28]` (the caller's actor-like object).
- x1 points to a stack-resident three-float vector.
- x2 is the integer 319.
- x8 points to stack storage for the non-trivial return object (AArch64 indirect-result convention).
- Immediately after the call, the caller loads the returned begin/end pointers from that storage and iterates entries at 16-byte strides.

The callee saves x8 as its output object pointer, initializes three pointer fields at offsets 0, 8, and 16, and grows a 16-byte-element allocation using `operator new`. The loop stores an actor pointer and a float distance value per entry, then sorts the resulting range. This supports a three-pointer vector-like return object whose elements are 16 bytes, consistent with the current `NativeActorEntry { void* actor; float distanceSquared; }` layout and `NativeActorVector { begin, end, capacityEnd; }` storage model.

The callee reads the caller actor's field at offset `0x238` and accesses six floats from the pointed-to bounds object. While processing each candidate actor, it reads the candidate's field at offset `0x230` and uses three floats from that pointed-to state/position object. This independently supports the current code's *candidate* interpretation of actor offsets `0x230` and `0x238`, but does not prove every actor class shares the same layout or that pointers remain valid outside this call's lifetime.

## What this validates in Player-Beam
- The 16-byte `NativeActorEntry` stride is supported by exact-target disassembly.
- The three-pointer vector return layout is supported by writes through the hidden x8 result pointer.
- The hidden-result ABI is compatible with a 24-byte aggregate returned by value on AArch64, subject to compiler ABI confirmation.
- The current candidate offsets `actor + 0x230` (state/position component pointer) and `actor + 0x238` (bounds component pointer) are corroborated by this function's own field reads.
- Calling the exported `_ZdlPv` allocator entry to release the vector's allocated storage is plausible: the callee allocates with `_Znwm` and the exact caller's cleanup path invokes `_ZdlPv`. This still needs direct confirmation of the matching cleanup for the specific call site and element lifetime rules before using it in a live hook.

## What remains unproven
- The exact semantic owner/type of x0 and whether it is always the local player actor.
- Whether all returned actor pointers are player actors; filtering still requires a separately validated predicate and safe object lifetime.
- The precise cleanup path corresponding to the representative call site and whether a direct `operator delete` is sufficient in all return paths.
- Thread affinity and whether this enumeration is safe to call from a render callback.
- The RenderLevel callback contract, pass boundary, render-thread guarantee, and graphics-state lifetime.

## Decision
Do not enable hooks or change the Build ID gate. The actor-enumeration ABI and two component offsets now have materially stronger static evidence, but this does not establish a safe render insertion point or make the current renderer safe to run. Continue with the exact caller's cleanup/lifetime proof and RenderLevel's dispatch/thread investigation.

Static analysis only; no in-game test was performed.
