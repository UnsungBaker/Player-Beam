#!/usr/bin/env python3
"""Map relocated pointers in a data interval to DWARF FDE boundaries.

This reports structural correlation only. An FDE boundary match does not prove
that a relocation is a vtable entry or that the referenced code is a safe hook.
"""
from __future__ import annotations
import argparse
import re
import subprocess

def run(*args: str) -> str:
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL).stdout

def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("binary")
    p.add_argument("--start", type=lambda x: int(x, 0), default=0x13ad0000)
    p.add_argument("--end", type=lambda x: int(x, 0), default=0x13ad0400)
    p.add_argument("--targets", default="0x13ad0080,0x13ad02e0")
    a = p.parse_args()
    targets = {int(x.strip(), 0) for x in a.targets.split(",") if x.strip()}

    frames = run("readelf", "--debug-dump=frames", a.binary)
    fdes: list[tuple[int, int]] = []
    for block in re.split(r"(?=^\\s*[0-9a-fA-F]+ .*?FDE )", frames, flags=re.M):
        m = re.search(r"pc=([0-9a-fA-F]+)\\.\\.([0-9a-fA-F]+)", block)
        if m:
            fdes.append((int(m.group(1), 16), int(m.group(2), 16)))

    relocs = run("readelf", "-rW", a.binary)
    rows = []
    for line in relocs.splitlines():
        m = re.match(r"\\s*([0-9a-fA-F]{8,16})\\s+\\S+\\s+(R_AARCH64_RELATIVE)\\s+([0-9a-fA-F]{6,16})\\s*$", line)
        if not m:
            continue
        slot, kind, addend = int(m.group(1), 16), m.group(2), int(m.group(3), 16)
        if not a.start <= slot < a.end:
            continue
        starts = [lo for lo, hi in fdes if lo == addend]
        ends = [hi for lo, hi in fdes if hi == addend]
        inside = [(lo, hi) for lo, hi in fdes if lo <= addend < hi]
        if starts:
            classification = "FDE_START"
        elif ends:
            classification = "FDE_END"
        elif inside:
            classification = "INSIDE_FDE"
        else:
            classification = "NO_FDE_MATCH"
        rows.append((slot, addend, classification, starts, ends, inside))

    print(f"Binary: {a.binary}")
    print(f"Relocation destination interval: 0x{a.start:x}..0x{a.end:x}")
    print(f"Parsed FDE ranges: {len(fdes)}")
    print("Classification is correlation only, not proof of data-structure type.")
    print()
    for slot, addend, cls, starts, ends, inside in rows:
        mark = " TARGET" if slot in targets else ""
        detail = ""
        if starts:
            detail = " starts=" + ",".join(f"0x{x:x}" for x in starts[:4])
        elif ends:
            detail = " ends=" + ",".join(f"0x{x:x}" for x in ends[:4])
        elif inside:
            detail = " containing=" + ",".join(f"0x{lo:x}..0x{hi:x}" for lo, hi in inside[:4])
        print(f"slot=0x{slot:016x} addend=0x{addend:08x} {cls}{mark}{detail}")
    print()
    print(f"Relative relocations in interval: {len(rows)}")
    print(f"Candidate slots present: {sum(1 for row in rows if row[0] in targets)}/{len(targets)}")
    print("Do not infer vtable identity, function semantics, or hook safety from FDE matches.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
