#!/usr/bin/env python3
"""Find direct AArch64 B/BL references to known candidate addresses in executable ELF segments."""
import argparse
import struct
import sys

CANDIDATES = {
    # Nearby result cleanup is inspected alongside the returned-container callers.
    # This candidate helps trace the result's destruction path.
    "RenderLevel": 0x0AD69980,
    "NormalTick": 0x0A4F8D0C,
    "TessellatorBegin": 0x0A1ED7D0,
    "TessellatorColor": 0x0A1EDD84,
    "TessellatorVertex": 0x0A1EE020,
    "MeshHelpersRenderMeshImmediately2": 0x0AD31764,
    "ActorIsPlayer": 0x0F5909E0,
    "ClientInstanceGetLocalPlayer": 0x090D801C,
    "ActorFetchNearbyActorsSorted": 0x0F5B5C50,
    "NearbyActorResultCleanup": 0x0D9D4294,
}

def sign_extend(value, bits):
    sign = 1 << (bits - 1)
    return (value ^ sign) - sign

def executable_segments(data):
    if data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        raise ValueError("expected ELF64 little-endian input")
    phoff = struct.unpack_from("<Q", data, 32)[0]
    phentsize, phnum = struct.unpack_from("<HH", data, 54)
    for i in range(phnum):
        off = phoff + i * phentsize
        p_type, p_flags = struct.unpack_from("<II", data, off)
        if p_type != 1 or not (p_flags & 1):
            continue
        p_offset, p_vaddr, _, p_filesz = struct.unpack_from("<QQQQ", data, off + 8)
        yield p_vaddr, data[p_offset:p_offset + p_filesz]

def scan(data):
    refs = {address: [] for address in CANDIDATES.values()}
    for base, segment in executable_segments(data):
        limit = len(segment) - (len(segment) % 4)
        for offset in range(0, limit, 4):
            insn = struct.unpack_from("<I", segment, offset)[0]
            opcode = insn & 0xFC000000
            if opcode not in (0x14000000, 0x94000000):
                continue
            displacement = sign_extend(insn & 0x03FFFFFF, 26) << 2
            target = base + offset + displacement
            if target in refs:
                refs[target].append((base + offset, "BL" if opcode == 0x94000000 else "B"))
    return refs

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("elf")
    args = parser.parse_args()
    with open(args.elf, "rb") as f:
        refs = scan(f.read())
    print("Direct AArch64 B/BL references only; absence does not rule out indirect calls.")
    for name, target in CANDIDATES.items():
        hits = refs[target]
        print(f"{name} 0x{target:08x}: {len(hits)} direct reference(s)")
        for source, kind in hits[:80]:
            print(f"  {kind} from 0x{source:08x}")
        if len(hits) > 80:
            print(f"  ... {len(hits) - 80} more omitted")

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, struct.error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
