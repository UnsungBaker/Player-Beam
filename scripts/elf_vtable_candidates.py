#!/usr/bin/env python3
"""List contiguous AArch64 RELATIVE-relocation function-pointer clusters.

These are structural candidates (which may include vtables, callback arrays,
jump tables, or other dispatch tables), not class/vtable identification.
"""
import argparse
import struct
import sys
from collections import defaultdict

PT_LOAD = 1
PF_X = 1
SHT_RELA = 4
SHF_ALLOC = 2
R_AARCH64_RELATIVE = 1027
MASK64 = (1 << 64) - 1


def parse_elf(data):
    if len(data) < 64 or data[:4] != b"\\x7fELF" or data[4] != 2 or data[5] != 1:
        raise ValueError("expected ELF64 little-endian input")
    phoff = struct.unpack_from("<Q", data, 32)[0]
    shoff = struct.unpack_from("<Q", data, 40)[0]
    phentsize, phnum = struct.unpack_from("<HH", data, 54)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 58)

    executable = []
    for i in range(phnum):
        off = phoff + i * phentsize
        p_type, p_flags = struct.unpack_from("<II", data, off)
        if p_type != PT_LOAD or not (p_flags & PF_X):
            continue
        _, p_vaddr, _, _, p_memsz = struct.unpack_from("<QQQQQ", data, off + 8)
        executable.append((p_vaddr, p_vaddr + p_memsz))

    raw_sections = []
    for i in range(shnum):
        off = shoff + i * shentsize
        name, typ = struct.unpack_from("<II", data, off)
        flags, addr, fileoff, size = struct.unpack_from("<QQQQ", data, off + 8)
        link, info = struct.unpack_from("<II", data, off + 40)
        _, entsize = struct.unpack_from("<QQ", data, off + 48)
        raw_sections.append({
            "index": i, "nameoff": name, "type": typ, "flags": flags,
            "addr": addr, "offset": fileoff, "size": size,
            "link": link, "info": info, "entsize": entsize,
        })

    if shstrndx >= len(raw_sections):
        raise ValueError("invalid section-name string-table index")
    namesec = raw_sections[shstrndx]
    names = data[namesec["offset"]:namesec["offset"] + namesec["size"]]
    for sec in raw_sections:
        n = sec["nameoff"]
        end = names.find(b"\\0", n) if n < len(names) else -1
        sec["name"] = names[n:end].decode("utf-8", "replace") if end >= 0 else "<?>"

    sections_by_addr = [
        sec for sec in raw_sections
        if sec["flags"] & SHF_ALLOC and sec["size"]
    ]

    relocations = []
    for sec in raw_sections:
        if sec["type"] != SHT_RELA:
            continue
        entsize = sec["entsize"] or 24
        if entsize < 24:
            continue
        end = min(sec["offset"] + sec["size"], len(data))
        for off in range(sec["offset"], end - 23, entsize):
            r_offset, r_info, r_addend = struct.unpack_from("<QQq", data, off)
            if (r_info & 0xffffffff) != R_AARCH64_RELATIVE:
                continue
            target = r_addend & MASK64
            if not any(lo <= target < hi for lo, hi in executable):
                continue
            for candidate in sections_by_addr:
                if candidate["addr"] <= r_offset < candidate["addr"] + candidate["size"]:
                    relocations.append((candidate["index"], r_offset, target))
                    break
    return raw_sections, relocations


def clusters(sections, relocations, minimum):
    by_section = defaultdict(list)
    for owner, slot, target in relocations:
        by_section[owner].append((slot, target))

    results = []
    for owner, entries in by_section.items():
        if sections[owner]["name"] in {".init_array", ".fini_array", ".got", ".got.plt"}:
            continue
        entries.sort()
        run = []
        for entry in entries:
            if run and entry[0] != run[-1][0] + 8:
                if len(run) >= minimum:
                    results.append((owner, run[:]))
                run = []
            run.append(entry)
        if len(run) >= minimum:
            results.append((owner, run[:]))

    results.sort(key=lambda item: (-len(item[1]), item[1][0][0]))
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("elf")
    parser.add_argument("--minimum", type=int, default=6,
                        help="minimum consecutive 8-byte function-pointer relocations")
    parser.add_argument("--limit", type=int, default=250)
    args = parser.parse_args()
    if args.minimum < 3 or args.limit < 1:
        parser.error("--minimum must be >= 3 and --limit must be >= 1")

    with open(args.elf, "rb") as f:
        sections, relocs = parse_elf(f.read())
    found = clusters(sections, relocs, args.minimum)

    print("AArch64 RELATIVE-relocation clusters pointing into executable PT_LOAD segments.")
    print("Candidates may be vtables, callback arrays, jump tables, or other dispatch data.")
    print(f"Executable function-pointer relocations: {len(relocs)}")
    print(f"Clusters with >= {args.minimum} consecutive slots: {len(found)}")
    print("No class identity or vtable semantics are inferred.")
    for owner, entries in found[:args.limit]:
        sec = sections[owner]
        targets = ", ".join(f"{target:#x}" for _, target in entries[:16])
        suffix = f", ... (+{len(entries) - 16})" if len(entries) > 16 else ""
        print(f"{sec['name']}[{owner}] slot={entries[0][0]:#x} "
              f"count={len(entries)} targets=[{targets}{suffix}]")
    if len(found) > args.limit:
        print(f"... {len(found) - args.limit} additional clusters omitted")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, struct.error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
