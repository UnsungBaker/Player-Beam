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
