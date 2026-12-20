#!/usr/bin/env python3
"""Map direct references to candidate functions onto containing AArch64 unwind FDEs."""
import re
import subprocess
import sys

sys.path.insert(0, "scripts")
import elf_branch_refs

TARGETS = {
    "ActorIsPlayer": elf_branch_refs.CANDIDATES["ActorIsPlayer"],
    "ClientInstanceGetLocalPlayer": elf_branch_refs.CANDIDATES["ClientInstanceGetLocalPlayer"],
}

def read_fdes(binary):
    output = subprocess.run(
        ["readelf", "--debug-dump=frames", binary],
        check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    ).stdout
    # GNU readelf emits each FDE and its PC range on one line. Parse lines
    # directly rather than splitting whole frame blocks (which can fail when
    # whitespace/newline handling differs between tool versions).
    ranges = []
    for line in output.splitlines():
        if "FDE" not in line:
            continue
        match = re.search(r"\\bpc=([0-9a-fA-F]+)\\.\\.([0-9a-fA-F]+)", line)
        if match:
            start, end = (int(value, 16) for value in match.groups())
            if start < end:
                ranges.append((start, end))
    return ranges

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: elf_candidate_caller_fdes.py <libminecraftpe.so>")
    binary = sys.argv[1]
    with open(binary, "rb") as stream:
        refs = elf_branch_refs.scan(stream.read())
    fdes = read_fdes(binary)
    print(f"Parsed {len(fdes)} unwind FDE ranges.")
    for name, target in TARGETS.items():
        hits = refs.get(target, [])
        print(f"\\n=== {name} candidate 0x{target:08x}: {len(hits)} direct reference(s) ===")
        grouped = {}
        for source, kind in hits:
            containing = [(start, end) for start, end in fdes if start <= source < end]
            if containing:
                start, end = min(containing, key=lambda pair: pair[1] - pair[0])
                key = (start, end)
                grouped.setdefault(key, []).append((source, kind))
                print(f"{kind} 0x{source:08x} in FDE 0x{start:08x}..0x{end:08x}")
            else:
                print(f"{kind} 0x{source:08x} has no containing FDE found")
        print("Caller-FDE groups:")
        if not grouped:
            print("  none resolved")
        for (start, end), sites in sorted(grouped.items()):
            joined = ", ".join(f"{kind}@0x{site:08x}" for site, kind in sites)
            print(f"  0x{start:08x}..0x{end:08x}: {len(sites)} site(s): {joined}")
        print("Note: direct-call and unwind grouping do not prove candidate semantics or hook safety.")

if __name__ == "__main__":
    main()
