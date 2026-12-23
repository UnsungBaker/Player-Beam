# RenderMesh x2/x3 Exact-Build Follow-up — 2026-12-22

Target: Minecraft Bedrock 1.26.71.1 ARM64
ELF Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`
ELF SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`

## Scope

This note records additional static evidence from the exact target ELF around the candidate `MeshHelpers::renderMeshImmediately` entry at RVA `0x0ad31764`. It does not authorize runtime hooks or drawing.

## x2 observations

At `0x0ad31790`, the candidate preserves incoming x2 in x21. It later forwards that value as x2 to wrapper `0x11747590` at `0x0ad317d0`.

The wrapper forwards x2 as x2 to helper `0x11747700`. At helper entry, x2 is preserved in x20. The helper then:
- reads a pointer from `[x20]` at `0x11747748`;
- checks that pointer for null;
- reads another pointer from `[loaded_pointer + 0x40]` at `0x11747750`;
- checks that second pointer for null before continuing.

This demonstrates that x2 is consumed as a pointer to an object/reference whose first pointer-sized field leads to another object with a field at +0x40. It does **not** establish the C++ type, ownership, whether this is specifically a material object, or whether the field is a vtable/function table. The source-level BedrockTools call site labels the corresponding argument as a material, but that label is not independently proven by this binary evidence.

## x3 observations

At `0x0ad3178c`, incoming x3 is preserved in x20 and forwarded as x5 to `0x11747590`. The wrapper forwards it as x6 to `0x11747700`, where it is preserved in x24.

Observed accesses include:
- 32-bit read at `[x24 + 0x18]` (`0x117478d4`);
- 32-bit read at `[x3 + 0x20]` in a secondary wrapper (`0x11747cbc`);
- 32-bit write at `[x24 + 0x20]` (`0x11747ebc`).

The primary helper also passes x24 into a downstream call at `0x11747910`, and other internal paths forward or reuse the context. Thus x3 is not merely an opaque unused padding pointer; it participates in internal mesh-preparation state.

The existing `alignas(8) char meshData[0x58]{ }` has sufficient byte capacity to cover the observed offsets, but this is not proof of correct initialization, full structure size, field semantics, required alignment beyond the observed path, ownership, or lifetime. In particular, the secondary wrapper's read at +0x20 suggests the context may need a valid initialized state before entry; zero-initialization cannot be assumed correct solely from the observed accesses.

## Current verdict

- x2: partially corroborated as a required object/reference pointer; exact type and ownership unresolved.
- x3: partially corroborated as a mutable context/data structure; exact layout, full size, initialization, ownership and lifetime unresolved.
- Full RenderMesh ABI: **not validated**.
- No source/runtime code or compatibility gate changed.
- Do not check off checklist item 3 yet.
