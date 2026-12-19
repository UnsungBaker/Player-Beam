#!/usr/bin/env python3
"""Find direct AArch64 instruction references to selected relocated data slots.

This is a conservative static scan. It tracks simple ADRP/ADD/MOV address
construction and reports loads/stores whose effective address falls in the
requested .data.rel.ro interval. It does not infer table type or semantics.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys

LINE_RE = re.compile(
    r"^\s*([0-9a-fA-F]+):\s+(?:[0-9a-fA-F]{8}\s+)+([a-zA-Z0-9.]+)\s*(.*?)\s*$"
)
ADRP_RE = re.compile(r"^x(\d+),\s*(0x[0-9a-fA-F]+)")
ADD_RE = re.compile(r"^x(\d+),\s*x(\d+),\s*#(0x[0-9a-fA-F]+|[0-9]+)")
MOV_RE = re.compile(r"^x(\d+),\s*x(\d+)$")
MEM_RE = re.compile(r"^x(\d+),\s*\[x(\d+)(?:,\s*#(0x[0-9a-fA-F]+|[0-9]+))?\]")
PAIR_MEM_RE = re.compile(r"^x(\d+),\s*x(\d+),\s*\[x(\d+)(?:,\s*#(0x[0-9a-fA-F]+|[0-9]+))?\]")

def number(value: str | None) -> int:
    return int(value, 0) if value else 0

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("binary")
    parser.add_argument("--page", type=lambda x: int(x, 0), default=0x13ad0000)
    parser.add_argument("--start", type=lambda x: int(x, 0), default=0x13ad0000)
    parser.add_argument("--end", type=lambda x: int(x, 0), default=0x13ad0400)
    parser.add_argument("--targets", default="0x13ad0080,0x13ad02e0")
    args = parser.parse_args()
    targets = {int(x.strip(), 0) for x in args.targets.split(",") if x.strip()}
    proc = subprocess.run(
        ["llvm-objdump", "-d", "--print-imm-hex", args.binary],
        check=True, text=True, stdout=subprocess.PIPE
    )

    lines = proc.stdout.splitlines()
    hits: list[tuple[int, int, str, str]] = []
    regs: dict[int, int] = {}
    remaining = 0

    for raw in lines:
        match = LINE_RE.match(raw)
        if not match:
            continue
        pc = int(match.group(1), 16)
        mnemonic = match.group(2).lower()
        operands = match.group(3).split(";", 1)[0].strip()

        if mnemonic == "adrp":
            m = ADRP_RE.match(operands)
            if m:
                reg, value = int(m.group(1)), int(m.group(2), 16)
                regs[reg] = value
                remaining = 20 if value == args.page else max(remaining - 1, 0)
            continue

        # Stop tracking a short ADRP-derived sequence after a modest window.
        if remaining:
            remaining -= 1
        elif not regs:
            continue

        m = ADD_RE.match(operands) if mnemonic == "add" else None
        if m:
            dst, src, imm = int(m.group(1)), int(m.group(2)), number(m.group(3))
            if src in regs:
                regs[dst] = regs[src] + imm
            else:
                regs.pop(dst, None)
            continue

        m = MOV_RE.match(operands) if mnemonic == "mov" else None
        if m:
            dst, src = int(m.group(1)), int(m.group(2))
            if src in regs:
                regs[dst] = regs[src]
            else:
                regs.pop(dst, None)
            continue

        m = MEM_RE.match(operands) if mnemonic.startswith(("ldr", "str", "ldur", "stur")) else None
        if m:
            value_reg, base_reg = int(m.group(1)), int(m.group(2))
            address = regs.get(base_reg)
            if address is not None:
                address += number(m.group(3))
                if args.start <= address < args.end:
                    kind = "LOAD" if mnemonic.startswith(("ldr", "ldur")) else "STORE"
                    mark = " TARGET" if address in targets else ""
                    hits.append((pc, address, kind + mark, raw.strip()))
            if mnemonic.startswith(("ldr", "ldur")):
                regs.pop(value_reg, None)
            continue

        m = PAIR_MEM_RE.match(operands) if mnemonic.startswith(("ldp", "stp")) else None
        if m:
            r1, r2, base = int(m.group(1)), int(m.group(2)), int(m.group(3))
            address = regs.get(base)
            if address is not None:
                address += number(m.group(4))
                kind = "LOAD_PAIR" if mnemonic.startswith("ldp") else "STORE_PAIR"
                for slot in (address, address + 8):
                    if args.start <= slot < args.end:
                        mark = " TARGET" if slot in targets else ""
                        hits.append((pc, slot, kind + mark, raw.strip()))
            if mnemonic.startswith("ldp"):
                regs.pop(r1, None)
                regs.pop(r2, None)
            continue

        # Clear simple destination registers when an instruction overwrites them.
        dest = re.match(r"^x(\d+),", operands)
        if dest and mnemonic not in {"cmp", "cmn", "tst", "cbz", "cbnz", "tbz", "tbnz"}:
            regs.pop(int(dest.group(1)), None)

    print(f"Scanned binary: {args.binary}")
    print(f"Tracked ADRP page: 0x{args.page:x}; inspected VA range: 0x{args.start:x}..0x{args.end:x}")
    print("Exact target slots: " + ", ".join(f"0x{x:x}" for x in sorted(targets)))
    print()
    if not hits:
        print("No direct load/store references were resolved by the simple ADRP/ADD/MOV tracker.")
        print("This does not rule out indexed addressing, GOT indirection, aliases, or other computed references.")
        return 0
    for pc, address, kind, line in hits:
        print(f"PC 0x{pc:08x} -> VA 0x{address:08x} [{kind}] | {line}")
    print()
    print("Note: address matches identify memory accesses only; they do not establish table type or function semantics.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
