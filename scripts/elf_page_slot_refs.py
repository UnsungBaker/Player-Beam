#!/usr/bin/env python3
"""Find AArch64 code references to selected slots in an ELF data page.

This is a narrow static triage helper. It reports instruction windows only;
it does not assign class/vtable identity or approve a hook.
"""
import argparse
import struct
import sys


def parse_text_section(data):
    if data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        raise SystemExit("Expected ELF64 little-endian input")
    shoff = struct.unpack_from("<Q", data, 40)[0]
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 58)
    if shentsize < 64 or shstrndx >= shnum:
        raise SystemExit("Invalid ELF section-header table")
    headers = []
    for i in range(shnum):
        off = shoff + i * shentsize
        headers.append(struct.unpack_from("<IIQQQQIIQQ", data, off))
    names_hdr = headers[shstrndx]
    names = data[names_hdr[4]:names_hdr[4] + names_hdr[5]]
    for hdr in headers:
        name_off = hdr[0]
        end = names.find(b"\0", name_off)
        name = names[name_off:end].decode("ascii", "replace") if end >= 0 else ""
        if name == ".text":
            return hdr[4], hdr[5], hdr[3]
    raise SystemExit("No .text section found")


def sign_extend(value, bits):
    sign = 1 << (bits - 1)
    return (value ^ sign) - sign


def adrp_target(insn, pc):
    if (insn & 0x9F000000) != 0x90000000:
        return None
    immlo = (insn >> 29) & 0x3
    immhi = (insn >> 5) & 0x7FFFF
    imm21 = sign_extend((immhi << 2) | immlo, 21)
    return ((pc & ~0xFFF) + (imm21 << 12), insn & 0x1F)


def add_imm(insn):
    if (insn & 0xFF000000) != 0x91000000:
        return None
    rd, rn = insn & 31, (insn >> 5) & 31
    imm = (insn >> 10) & 0xFFF
    if (insn >> 22) & 1:
        imm <<= 12
    return rd, rn, imm


def ldr_x_imm(insn):
    if (insn & 0xFFC00000) != 0xF9400000:
        return None
    rt, rn = insn & 31, (insn >> 5) & 31
    imm = ((insn >> 10) & 0xFFF) * 8
    return rt, rn, imm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("elf")
    ap.add_argument("--page", type=lambda x: int(x, 0), default=0x13AD0000)
    ap.add_argument("--slots", default="0x80,0x2e0")
    ap.add_argument("--window", type=int, default=20)
    args = ap.parse_args()
    slots = {int(x, 0) for x in args.slots.split(",") if x}
    data = open(args.elf, "rb").read()
    off, size, va = parse_text_section(data)
    if size % 4:
        raise SystemExit(".text size is not instruction-aligned")
    words = struct.unpack_from("<" + "I" * (size // 4), data, off)
    hits = []
    for i, insn in enumerate(words):
        pc = va + i * 4
        decoded = adrp_target(insn, pc)
        if decoded and decoded[0] == args.page:
            base_reg = decoded[1]
            tracked = {base_reg: args.page}
            accesses = []
            for j in range(i + 1, min(i + 1 + args.window, len(words))):
                w = words[j]
                p = va + j * 4
                add = add_imm(w)
                load = ldr_x_imm(w)
                if add:
                    rd, rn, imm = add
                    if rn in tracked:
                        tracked[rd] = tracked[rn] + imm
                elif load:
                    rt, rn, imm = load
                    if rn in tracked:
                        address = tracked[rn] + imm
                        if (address & ~0xFFF) == args.page:
                            accesses.append((p, address, rt, rn, imm, address - args.page in slots))
                if accesses and any(x[-1] for x in accesses):
                    break
            if accesses:
                hits.append((pc, base_reg, accesses, i, words))
    print(f"ELF .text: VA=0x{va:x}, file+0x{off:x}, size=0x{size:x}")
    print(f"Target page: 0x{args.page:x}; slots: " +
          ", ".join(f"+0x{x:x}" for x in sorted(slots)))
    print(f"ADRP hits with nearby loads from page: {len(hits)}")
    for pc, reg, accesses, idx, words in hits:
        print(f"\nADRP at 0x{pc:x}, base=x{reg}")
        for at, address, rt, rn, imm, exact in accesses:
            mark = "TARGET SLOT" if exact else "same page"
            print(f"  LDR x{rt}, [x{rn}, #0x{imm:x}] at 0x{at:x} -> "
                  f"0x{address:x} ({mark})")
        start = max(0, idx - 3)
        stop = min(len(words), idx + args.window)
        for j in range(start, stop):
            print(f"    0x{va + j*4:08x}: {words[j]:08x}")
    if not hits:
        print("No ADRP-to-page followed by an in-window LDR was decoded.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
