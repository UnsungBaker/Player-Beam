# ClientInstance local-player accessor research — 2026-12-18

## New upstream interface lead

The LeviLamina client interface at commit
`f77f0159e1b104022b2ccdc8b6143557149fe412` declares:

```cpp
virtual ::BlockSource* getRegion() = 0;
virtual ::LocalPlayer* getLocalPlayer() const = 0;
virtual void setupPrimaryClientEditorManager() = 0;
```

Source:
https://github.com/LiteLDev/LeviLamina/blob/f77f0159e1b104022b2ccdc8b6143557149fe412/src/client/common/mc/client/game/IClientInstance.h

The interface places `getLocalPlayer()` after the frame/update/setup methods and before editor-manager methods. Counting the virtual declarations in the interface source, including the virtual destructor, it is the 32nd declaration (zero-based ordinal 31). This is only a source-order clue, **not** a proven vtable slot: ABI destructor entries, inherited virtuals, compiler ABI details, and exact Bedrock-version drift must be accounted for.

The concrete `ClientInstance` header declares the matching override in the same position:
https://github.com/LiteLDev/LeviLamina/blob/f77f0159e1b104022b2ccdc8b6143557149fe412/src/client/common/mc/client/game/ClientInstance.h

## Relevance to the supplied 1.26.71.1 ELF

The old byte-pattern candidate at RVA `0x090d801c` is still invalid as a function entry. The target disassembly shows it lies inside another routine; a separate routine begins at `0x090d8094`. Do not bind the candidate directly.

The interface discovery suggests a better next investigation: identify the concrete `ClientInstance` vtable in the exact target ELF, then trace the vtable entry corresponding to the `getLocalPlayer()` override using surrounding neighboring methods and call-site semantics. The source ordinal must not be converted directly into an offset or used as a hook until the target vtable is independently identified.

## Current decision

- No runtime offsets or hooks changed.
- The 1.26.71.1 Build ID gate remains closed.
- No package is declared installable.
- Next evidence required: target ELF vtable identification and validation of the local-player return contract.

## Exact-target RTTI/vtable scan — 1.26.71.1

Workflow run:
https://github.com/UnsungBaker/Player-Beam/actions/runs/50376912197

The scan verified the same target identity:
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

The ELF is stripped. The scan found plain `ClientInstance` strings and references to source paths / method names in the string table, but found no Itanium-mangled RTTI/vtable names:
- `_ZTV14ClientInstance`: not found
- `_ZTI14ClientInstance`: not found
- `_ZTS14ClientInstance`: not found
- `_ZTV15IClientInstance`, `_ZTI15IClientInstance`, `_ZTS15IClientInstance`: not found

The dynamic symbol table and relocation-symbol scan also yielded no ClientInstance-named entries. Therefore, this RTTI-name route is inconclusive; absence of these names does not prove that no vtable exists, only that it cannot be identified by these expected names in this stripped binary.

The signature scan still reports a unique byte-pattern match at `0x090d801c`, but uniqueness is not function-identity proof. The disassembly finding above remains decisive: this address is not a verified function entry. Do not use it as the local-player getter.

## Updated decision / next investigation

- Keep the 1.26.71.1 runtime gate closed and leave hooks/offsets unchanged.
- Do not infer a vtable slot from the upstream source ordinal.
- Next useful route: inspect relocation clusters and read-only data around candidate vtable regions, then correlate candidate function pointers with independently recognizable ClientInstance methods and call-site behavior.
- No installable `.levipack` is produced until local-player identity, callback ABI, and rendering ABI are validated.
