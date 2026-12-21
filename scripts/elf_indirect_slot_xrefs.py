#!/usr/bin/env python3
"""AArch64 static xref triage for relocation-backed function-pointer slots.

Tracks simple ADRP/ADD/MOV/LDR expressions within straight-line windows,
including values loaded from R_AARCH64_RELATIVE relocation slots. Reports
indirect BLR uses of known relocated targets. This is not a CFG proof and
cannot establish class identity, render-thread identity, or hook safety.
"""
from __future__ import annotations
import argparse
import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_MEM, ARM64_OP_REG

PT_LOAD, PF_X, SHT_RELA, R_AARCH64_RELATIVE = 1, 1, 4, 1027
MASK64 = (1 << 64) - 1

def elf_layout(data):
    if data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        raise ValueError("expected ELF64 little-endian")
    phoff = struct.unpack_from("<Q", data, 32)[0]
    phentsz, phnum = struct.unpack_from("<HH", data, 54)
    shoff = struct.unpack_from("<Q", data, 40)[0]
    shentsz, shnum = struct.unpack_from("<HH", data, 58)
    executable = []
    for i in range(phnum):
        o = phoff + i * phentsz
        typ, flags = struct.unpack_from("<II", data, o)
        if typ == PT_LOAD and flags & PF_X:
            fileoff, va, _, filesz = struct.unpack_from("<QQQQ", data, o + 8)
            executable.append((va, data[fileoff:fileoff + filesz]))
    relocs = {}
    for i in range(shnum):
        o = shoff + i * shentsz
        typ = struct.unpack_from("<I", data, o + 4)[0]
        if typ != SHT_RELA:
            continue
        fileoff, size = struct.unpack_from("<QQ", data, o + 24)
        entsz = struct.unpack_from("<Q", data, o + 56)[0] or 24
        for p in range(fileoff, min(fileoff + size, len(data)) - 23, entsz):
            slot, info, addend = struct.unpack_from("<QQq", data, p)
            if (info & 0xffffffff) == R_AARCH64_RELATIVE:
                relocs[slot] = addend & MASK64
    return executable, relocs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("elf")
    ap.add_argument("--slots", default="0x13ad0080,0x13ad02e0")
    ap.add_argument("--window", type=int, default=128)
    args = ap.parse_args()
    targets = {int(x, 0) for x in args.slots.split(",") if x}
    data = open(args.elf, "rb").read()
    segments, relocations = elf_layout(data)
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    md.detail = True
    page_refs, slot_loads, indirect_calls = [], [], []
    for base, code in segments:
        tracked = {}
        age = {}
        for ins in md.disasm(code, base):
            mnem, ops = ins.mnemonic.lower(), ins.operands
            try:
                reads, writes = ins.regs_access()
            except Exception:
                reads, writes = (), ()
            write_names = {ins.reg_name(r) for r in writes}
            handled = set()

            if mnem == "adrp" and len(ops) >= 2 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_IMM:
                dst, value = ins.reg_name(ops[0].reg), int(ops[1].imm) & MASK64
                tracked[dst], age[dst] = value, 0
                page_refs.append((ins.address, value))
                handled.add(dst)
            elif mnem in ("add", "sub") and len(ops) >= 3 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_REG and ops[2].type == ARM64_OP_IMM:
                dst, src = ins.reg_name(ops[0].reg), ins.reg_name(ops[1].reg)
                if src in tracked:
                    tracked[dst] = (tracked[src] + (int(ops[2].imm) if mnem == "add" else -int(ops[2].imm))) & MASK64
                    age[dst] = age[src]
                    handled.add(dst)
            elif mnem in ("mov", "orr") and len(ops) >= 2 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_REG:
                dst, src = ins.reg_name(ops[0].reg), ins.reg_name(ops[1].reg)
                if src in tracked:
                    tracked[dst], age[dst] = tracked[src], age[src]
                    handled.add(dst)

            for op in ops:
                if op.type != ARM64_OP_MEM or not op.mem.base:
                    continue
                b = ins.reg_name(op.mem.base)
                if b not in tracked:
                    continue
                address = (tracked[b] + int(op.mem.disp)) & MASK64
                if op.mem.index:
                    idx = ins.reg_name(op.mem.index)
                    if idx in tracked:
                        address = (address + tracked[idx] * max(1, int(op.mem.scale))) & MASK64
                    else:
                        continue
                if mnem.startswith(("ldr", "ldur", "ldtr")) and op is ops[-1] and ops[0].type == ARM64_OP_REG:
                    dst = ins.reg_name(ops[0].reg)
                    if address in relocations:
                        tracked[dst] = relocations[address]
                        age[dst] = age.get(b, 0)
                        handled.add(dst)
                    if address in targets:
                        slot_loads.append((ins.address, address, dst, relocations.get(address)))
                elif address in targets:
                    slot_loads.append((ins.address, address, "", relocations.get(address)))

            if mnem == "blr" and ops and ops[0].type == ARM64_OP_REG:
                reg = ins.reg_name(ops[0].reg)
                if reg in tracked and tracked[reg] in relocations.values():
                    indirect_calls.append((ins.address, reg, tracked[reg]))
            for reg in write_names:
                if reg not in handled:
                    tracked.pop(reg, None)
                    age.pop(reg, None)
            for reg in list(age):
                age[reg] += 1
                if age[reg] > args.window:
                    tracked.pop(reg, None)
                    age.pop(reg, None)
            if mnem in ("b", "br", "blr", "ret", "cbz", "cbnz", "tbz", "tbnz"):
                tracked.clear()
                age.clear()

    print("Static AArch64 xref triage; no hook-safety or thread claims.")
    print("Target slots:", ", ".join(hex(x) for x in sorted(targets)))
    print(f"ADRP instructions scanned: {len(page_refs)}")
    for pc, page in page_refs:
        if page & ~0xfff in {x & ~0xfff for x in targets}:
            print(f"ADRP relevant page at {pc:#x} -> {page:#x}")
    print(f"Exact target-slot loads: {len(slot_loads)}")
    for pc, slot, reg, value in slot_loads:
        print(f"  {pc:#x}: load {slot:#x} into {reg or '?'}; relocation addend={value!r}")
    print(f"Indirect calls through relocation-derived values: {len(indirect_calls)}")
    for pc, reg, target in indirect_calls:
        print(f"  {pc:#x}: BLR {reg}, target={target:#x}")
    print("Limit: straight-line dataflow only; aliases, CFG joins, GOT chains and indexed expressions may be missed.")
    print("A hit is a candidate xref, not proof of dispatch semantics or a safe render callback.")

if __name__ == "__main__":
    main()
