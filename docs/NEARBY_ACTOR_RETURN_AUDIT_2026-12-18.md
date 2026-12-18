# Nearby-actor return audit — 2026-12-18

## Scope

This note records a focused cross-reference of the exact 1.26.71.1 ELF
identified by Build ID `fe42af0577971740c92ff18cd32978ef4287d824` and SHA-256
`7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`.

The candidate nearby-actor routine is at RVA `0x0f5b5c50`. This is a
call-site observation, not a declaration of the routine's C++ type or ABI.

## Evidence for a 16-byte iteration record

At caller RVA `0x0b78a7d8`, the binary calls the candidate routine with an
out-result address in `x8`, a bounds/vector argument in `x1`, and a third
argument in `w2`. Immediately after the call:

- `ldp x20, x23, [sp, #0x8]` loads the first two words of the returned
  begin/end pair.
- The loop compares those pointers.
- The loop advances the current pointer by `0x10` at RVA `0x0b78a7ec`.
- It reads the first pointer-sized field of each record at RVA
  `0x0b78a7fc` (`ldr x1, [x20]`).

This is positive evidence that at least this call site iterates 16-byte
records whose first field is a pointer. It is consistent with the current
`NativeActorEntry` size and actor-pointer-at-offset-zero assumption.

It does not establish that every invocation of the candidate routine uses the
same record type, that the second field is a float distance, or that the
current mod's call arguments select the same specialization/behavior.

## Deallocation remains unverified

After the loop, this caller reloads the begin pointer and passes it to the
routine at RVA `0x0d9d4294` (call at `0x0b78a838`). The observed caller does
not call the global `_ZdlPv` symbol at this cleanup point.

The current mod resolves `_ZdlPv` and uses it to release the returned
`begin` pointer. The call-site evidence above therefore does **not** validate
that deallocation choice. The allocator/deallocator contract, ownership,
empty-result behavior, and whether the third pointer is capacity/end metadata
still require exact-target confirmation.

## Runtime decision

No runtime code, signature, offset, hook, or Build ID gate was changed.
Keep the 1.26.71.1 runtime gate closed. Do not install or test the package
until the return ABI and matching deallocator are verified for the exact
arguments used by Player-Beam.
