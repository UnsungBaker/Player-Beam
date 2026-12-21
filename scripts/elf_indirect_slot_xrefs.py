#!/usr/bin/env python3
"""Static AArch64 xref triage for selected relocation-backed function slots."""
from __future__ import annotations
import argparse
import struct
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
from capstone.arm64 import ARM64_OP_IMM, ARM64_OP_MEM, ARM64_OP_REG

PT_LOAD, PF_X, SHT_RELA, R_AARCH64_RELATIVE = 1, 1, 4, 1027
MASK64 = (1 << 64) - 1

def parse_elf(data):
    if data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        raise ValueError("expected ELF64 little-endian")
    phoff = struct.unpack_from("<Q", data, 32)[0]
    phentsz, phnum = struct.unpack_from("<HH", data, 54)
    shoff = struct.unpack_from("<Q", data, 40)[0]
    shentsz, shnum = struct.unpack_from("<HH", data, 58)
    executable, relocations = [], {}
    for i in range(phnum):
        off = phoff + i * phentsz
        typ, flags = struct.unpack_from("<II", data, off)
        if typ == PT_LOAD and flags & PF_X:
            fileoff, va, _, filesz = struct.unpack_from("<QQQQ", data, off + 8)
            executable.append((va, data[fileoff:fileoff + filesz]))
    for i in range(shnum):
        off = shoff + i * shentsz
        if struct.unpack_from("<I", data, off + 4)[0] != SHT_RELA:
            continue
        fileoff, size = struct.unpack_from("<QQ", data, off + 24)
        entsz = struct.unpack_from("<Q", data, off + 56)[0] or 24
        for p in range(fileoff, min(fileoff + size, len(data)) - 23, entsz):
            slot, info, addend = struct.unpack_from("<QQq", data, p)
            if (info & 0xffffffff) == R_AARCH64_RELATIVE:
                relocations[slot] = addend & MASK64
    return executable, relocations

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("elf")
    ap.add_argument("--slots", default="0x13ad0080,0x13ad02e0")
    ap.add_argument("--window", type=int, default=128)
    args = ap.parse_args()
    targets = {int(x, 0) for x in args.slots.split(",") if x}
    data = open(args.elf, "rb").read()
    segments, relocations = parse_elf(data)
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    md.detail = True
    page_refs, slot_loads, indirect_calls = [], [], []
    for base, code in segments:
        # Register state: register -> (known value, relocation-slot provenance).
        tracked, age = {}, {}
        for ins in md.disasm(code, base):
            mnem, ops = ins.mnemonic.lower(), ins.operands
            try:
                _, writes = ins.regs_access()
            except Exception:
                writes = ()
            written = {ins.reg_name(r) for r in writes}
            handled = set()
            if mnem == "adrp" and len(ops) >= 2 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_IMM:
                dst, value = ins.reg_name(ops[0].reg), int(ops[1].imm) & MASK64
                tracked[dst], age[dst] = (value, None), 0
                page_refs.append((ins.address, value))
                handled.add(dst)
            elif mnem in ("add", "sub") and len(ops) >= 3 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_REG and ops[2].type == ARM64_OP_IMM:
                dst, src = ins.reg_name(ops[0].reg), ins.reg_name(ops[1].reg)
                if src in tracked:
                    value, origin = tracked[src]
                    delta = int(ops[2].imm) * (1 if mnem == "add" else -1)
                    tracked[dst], age[dst] = ((value + delta) & MASK64, origin), age[src]
                    handled.add(dst)
            elif mnem in ("mov", "orr") and len(ops) >= 2 and ops[0].type == ARM64_OP_REG and ops[1].type == ARM64_OP_REG:
                dst, src = ins.reg_name(ops[0].reg), ins.reg_name(ops[1].reg)
                if src in tracked:
                    tracked[dst], age[dst] = tracked[src], age[src]
                    handled.add(dst)
            for op in ops:
                if op.type != ARM64_OP_MEM or not op.mem.base:
                    continue
                base_reg = ins.reg_name(op.mem.base)
                if base_reg not in tracked:
                    continue
                base_value, _ = tracked[base_reg]
                address = (base_value + int(op.mem.disp)) & MASK64
                if op.mem.index:
                    index_reg = ins.reg_name(op.mem.index)
                    if index_reg not in tracked:
                        continue
                    index_value, _ = tracked[index_reg]
                    address = (address + index_value * max(1, int(op.mem.scale))) & MASK64
                if mnem.startswith(("ldr", "ldur", "ldtr")) and op is ops[-1] and ops[0].type == ARM64_OP_REG:
                    dst = ins.reg_name(ops[0].reg)
                    if address in relocations:
                        tracked[dst] = (relocations[address], address)
                        age[dst] = age.get(base_reg, 0)
                        handled.add(dst)
                    if address in targets:
                        slot_loads.append((ins.address, address, dst, relocations.get(address)))
                elif address in targets:
                    slot_loads.append((ins.address, address, "?", relocations.get(address)))
            if mnem == "blr" and ops and ops[0].type == ARM64_OP_REG:
                reg = ins.reg_name(ops[0].reg)
                if reg in tracked and tracked[reg][1] in targets:
                    indirect_calls.append((ins.address, reg, tracked[reg][0], tracked[reg][1]))
            for reg in written:
                if reg not in handled:
                    tracked.pop(reg, None)
                    age.pop(reg, None)
            for reg in list(age):
                age[reg] += 1
                if age[reg] > args.window:
                    tracked.pop(reg, None)
                    age.pop(reg, None)
            if mnem in ("b", "bl", "br", "blr", "ret", "cbz", "cbnz", "tbz", "tbnz"):
                tracked.clear()
                age.clear()
    print("Static AArch64 triage only; not proof of vtable identity or hook safety.")
    print("Target slots:", ", ".join(hex(x) for x in sorted(targets)))
    print(f"ADRP instructions scanned: {len(page_refs)}")
    for pc, page in page_refs:
        if any((page & ~0xfff) == (slot & ~0xfff) for slot in targets):
            print(f"  ADRP {pc:#x} -> page {page:#x}")
    print(f"Exact target-slot loads: {len(slot_loads)}")
    for pc, slot, reg, value in slot_loads:
        print(f"  {pc:#x}: {slot:#x} -> {reg}, relocation addend={value!r}")
    print(f"Indirect calls loaded from target slots: {len(indirect_calls)}")
    for pc, reg, target, slot in indirect_calls:
        print(f"  {pc:#x}: BLR {reg}, target={target:#x}, source-slot={slot:#x}")
    print("Limit: straight-line tracking only; indexed addressing, aliases, CFG joins and GOT chains may be missed.")

if __name__ == "__main__":
    main()
