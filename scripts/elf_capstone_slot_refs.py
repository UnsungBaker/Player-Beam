#!/usr/bin/env python3
"""Broad AArch64 ADRP-derived memory-reference scan for selected ELF data slots.

This is a static triage tool, not a proof of table semantics or hook safety.
It scans executable PT_LOAD segments and tracks simple address expressions
through short straight-line instruction windows. Branches/calls terminate the
window to avoid carrying guesses across control-flow edges.
"""
from __future__ import annotations
import argparse
import struct
from collections import defaultdict
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_MEM, ARM64_OP_REG

PAGE_MASK = ~0xFFF

def segments(data):
    if data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        raise ValueError("expected ELF64 little-endian")
    phoff = struct.unpack_from("<Q", data, 32)[0]
    entsz, count = struct.unpack_from("<HH", data, 54)
    for i in range(count):
        off = phoff + i * entsz
        p_type, flags = struct.unpack_from("<II", data, off)
        if p_type != 1 or not (flags & 1):
            continue
        fileoff, va, _, filesz = struct.unpack_from("<QQQQ", data, off + 8)
        yield va, data[fileoff:fileoff + filesz]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("elf")
    ap.add_argument("--page", type=lambda x:int(x,0), default=0x13ad0000)
    ap.add_argument("--slots", default="0x80,0x2e0")
    ap.add_argument("--window", type=int, default=96)
    args = ap.parse_args()
    targets = {args.page + int(x,0) for x in args.slots.split(",") if x}
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    md.detail = True
    hits = []
    adrp_count = 0

    for base, code in segments(open(args.elf, "rb").read()):
        tracked = {}
        age = {}
        for ins in md.disasm(code, base):
            mnem = ins.mnemonic.lower()
            ops = ins.operands
            reads, writes = ins.regs_access()
            read_names = {ins.reg_name(r) for r in reads}
            write_names = {ins.reg_name(r) for r in writes}
            handled = set()

            # ADRP Xd, #imm: Capstone exposes the absolute page VA.
            if mnem == "adrp" and len(ops) >= 2 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_IMM:
                dst = ins.reg_name(ops[0].reg)
                value = int(ops[1].imm) & PAGE_MASK
                if value == args.page:
                    adrp_count += 1
                    tracked[dst] = value
                    age[dst] = 0
                    handled.add(dst)

            # ADD/SUB Xd, Xn, #imm and MOV Xd, Xn.
            elif mnem in ("add", "sub") and len(ops) >= 3 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_REG and ops[2].type == ARM64_OP_IMM:
                dst, src = ins.reg_name(ops[0].reg), ins.reg_name(ops[1].reg)
                if src in tracked:
                    delta = int(ops[2].imm) * (1 if mnem == "add" else -1)
                    tracked[dst] = tracked[src] + delta
                    age[dst] = age[src]
                    handled.add(dst)
            elif mnem in ("mov", "orr") and len(ops) >= 2 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_REG:
                dst, src = ins.reg_name(ops[0].reg), ins.reg_name(ops[1].reg)
                if src in tracked:
                    tracked[dst] = tracked[src]
                    age[dst] = age[src]
                    handled.add(dst)

            # Resolve memory operands against any tracked base register.
            for op in ops:
                if op.type != ARM64_OP_MEM:
                    continue
                mem = op.mem
                if not mem.base:
                    continue
                base_reg = ins.reg_name(mem.base)
                if base_reg not in tracked:
                    continue
                address = tracked[base_reg] + int(mem.disp)
                if args.page <= address < args.page + 0x1000:
                    kind = "LOAD" if mnem.startswith(("ldr","ldur","ldp","ldtr")) else "STORE"
                    hits.append((ins.address, address, kind, ins.mnemonic, ins.op_str, address in targets))
            
            # Preserve only simple derived values; writes invalidate old values.
            for reg in write_names:
                if reg not in handled:
                    tracked.pop(reg, None)
                    age.pop(reg, None)
            for reg in list(age):
                age[reg] += 1
                if age[reg] > args.window:
                    tracked.pop(reg, None)
                    age.pop(reg, None)

            # Never propagate register guesses across control-flow transfers.
            if ins.group(1):  # generic jump group
                tracked.clear()
                age.clear()
            if mnem in ("bl", "blr", "br", "ret"):
                tracked.clear()
                age.clear()

    print(f"ADRP references to target page: {adrp_count}")
    print(f"Resolved memory accesses in page 0x{args.page:x}: {len(hits)}")
    print("Exact target slots: " + ", ".join(hex(x) for x in sorted(targets)))
    for pc, address, kind, mnemonic, operands, exact in hits:
        print(f"0x{pc:x}: {kind} 0x{address:x}{' TARGET' if exact else ''} | {mnemonic} {operands}")
    print("Limit: misses remain possible for indexed addressing, GOT indirection, aliases, or longer dataflow.")
    print("A hit proves only a memory access to an address, not vtable identity or safe hook placement.")

if __name__ == "__main__":
    main()
