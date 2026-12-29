#!/usr/bin/env python3
"""Read-only AArch64 call-site audit for the exact Minecraft 1.26.71.1 ELF."""
import argparse
import hashlib
import json
import mmap
import struct
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

EXPECTED_BUILD_ID = "fe42af0577971740c92ff18cd32978ef4287d824"
EXPECTED_SHA256 = "7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329"
TARGETS = {
    "RenderLevel": 0x0AD69980,
    "TessellatorBegin": 0x0A1ED7D0,
    "TessellatorColor": 0x0A1EDD84,
    "TessellatorVertex": 0x0A1EE020,
    "RenderMesh": 0x0AD31764,
    "RenderMeshMaterialBaseCaller": 0x0AD8FE34,
    "RenderMeshSubmitHelper": 0x11747590,
    "RenderMeshDispatchHelper": 0x11747700,
}
ENTRY_WINDOW_SIZES = {
    "RenderMesh": 0x300,
    "RenderMeshMaterialBaseCaller": 0x400,
    "RenderMeshSubmitHelper": 0x500,
    "RenderMeshDispatchHelper": 0x800,
}

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("elf", type=Path)
parser.add_argument("--output", type=Path, default=Path("renderer-abi-audit.json"))
args = parser.parse_args()

def build_id_from_notes(data, program_headers):
    for header in program_headers:
        p_type, _, p_offset, _, _, p_filesz, _, _ = header
        if p_type != 4:
            continue
        pos = p_offset
        end = p_offset + p_filesz
        while pos + 12 <= end:
            namesz, descsz, note_type = struct.unpack_from("<III", data, pos)
            pos += 12
            name_start = pos
            desc_start = name_start + ((namesz + 3) & ~3)
            next_note = desc_start + ((descsz + 3) & ~3)
            if next_note > end:
                break
            name = data[name_start:name_start + namesz]
            if note_type == 3 and name.rstrip(b"\0") == b"GNU":
                return data[desc_start:desc_start + descsz].hex()
            pos = next_note
    return None

def locate(rva, size, executable_segments):
    for segment in executable_segments:
        _, flags, offset, vaddr, _, filesz, _, _ = segment
        if flags & 1 and vaddr <= rva and rva + size <= vaddr + filesz:
            return offset + rva - vaddr
    raise ValueError("RVA outside executable file-backed segments: " + hex(rva))

def disassemble_window(data, rva, start, end, executable_segments, disassembler):
    file_offset = locate(start, end - start, executable_segments)
    raw = bytes(data[file_offset:file_offset + end - start])
    return [
        {
            "address": hex(insn.address),
            "bytes": insn.bytes.hex(),
            "mnemonic": insn.mnemonic,
            "operands": insn.op_str,
        }
        for insn in disassembler.disasm(raw, start)
    ]

with args.elf.open("rb") as stream:
    with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as data:
        if len(data) < 64 or data[:7] != b"\x7fELF\x02\x01\x01":
            raise SystemExit("FAIL: expected little-endian ELF64")
        elf_type, machine = struct.unpack_from("<HH", data, 16)
        if elf_type != 3 or machine != 183:
            raise SystemExit("FAIL: expected AArch64 ET_DYN")
        phoff = struct.unpack_from("<Q", data, 32)[0]
        phentsize, phnum = struct.unpack_from("<HH", data, 54)
        if phentsize < 56 or phoff + phentsize * phnum > len(data):
            raise SystemExit("FAIL: invalid program-header table")
        headers = [
            struct.unpack_from("<IIQQQQQQ", data, phoff + i * phentsize)
            for i in range(phnum)
        ]
        executable = [h for h in headers if h[0] == 1 and h[1] & 1]
        digest = hashlib.sha256(data).hexdigest()
        build_id = build_id_from_notes(data, headers)
        identity = {
            "bytes": len(data),
            "sha256": digest,
            "expected_sha256": EXPECTED_SHA256,
            "build_id": build_id,
            "expected_build_id": EXPECTED_BUILD_ID,
            "elf_machine": machine,
            "elf_type": elf_type,
        }
        if digest != EXPECTED_SHA256 or build_id != EXPECTED_BUILD_ID:
            raise SystemExit("FAIL: target ELF identity mismatch: " + json.dumps(identity))

        # AArch64 BL immediate: bits[31:26] == 100101; sign-extend imm26.
        callers = {name: [] for name in TARGETS}
        for segment in executable:
            _, _, file_offset, vaddr, _, filesz, _, _ = segment
            stop = file_offset + filesz - 3
            for pos in range(file_offset, stop, 4):
                word = struct.unpack_from("<I", data, pos)[0]
                if word & 0xFC000000 != 0x94000000:
                    continue
                imm26 = word & 0x03FFFFFF
                if imm26 & 0x02000000:
                    imm26 -= 0x04000000
                target = vaddr + (pos - file_offset) + imm26 * 4
                for name, target_rva in TARGETS.items():
                    if target == target_rva:
                        callers[name].append(vaddr + (pos - file_offset))

        disassembler = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
        disassembler.detail = False
        report = {
            "identity": identity,
            "method": "Read-only scan of executable PT_LOAD segments for direct AArch64 BL references; Capstone decodes call-site windows and candidate function entries.",
            "targets": {},
            "limitations": [
                "Direct BL references only; indirect BLR calls, jump tables, relocations, and runtime-generated pointers are not exhaustively resolved.",
                "Call-site windows are evidence for register setup, not an automatic C++ prototype proof.",
                "Function-entry windows are bounded disassemblies, not authoritative function boundaries.",
                "No Android runtime, EGL surface ownership, render-thread identity, or object lifetime is tested.",
            ],
        }
        for name, rva in TARGETS.items():
            refs = callers[name]
            target_info = {
                "rva": hex(rva),
                "direct_bl_call_count": len(refs),
                "direct_bl_callers": [hex(x) for x in refs],
                "entry_window": disassemble_window(
                    data, rva, rva,
                    rva + ENTRY_WINDOW_SIZES.get(name, 0x180),
                    executable, disassembler
                ),
                "caller_windows": [],
            }
            for callsite in refs:
                start = max(0, callsite - 0x30)
                end = callsite + 0x14
                try:
                    instructions = disassemble_window(
                        data, callsite, start, end, executable, disassembler
                    )
                except ValueError:
                    instructions = []
                target_info["caller_windows"].append({
                    "callsite": hex(callsite),
                    "instructions": instructions,
                })
                # The 0xad904f0 caller passes a base+0x1090 address as x2.
                # Capture a wider read-only window to trace that base register
                # and the temporary mesh-data object without assuming either ABI.
                if name == "RenderMesh" and callsite == 0x0AD904F0:
                    start = max(0, callsite - 0x800)
                    end = callsite + 0x20
                    try:
                        extended = disassemble_window(
                            data, callsite, start, end, executable, disassembler
                        )
                    except ValueError:
                        extended = []
                    target_info["extended_caller_windows"] = [{
                        "callsite": hex(callsite),
                        "context_bytes_before": 0x800,
                        "instructions": extended,
                    }]
            report["targets"][name] = target_info

        report["direct_call_scan_complete"] = True
        report["all_targets_have_direct_callers"] = all(callers[name] for name in TARGETS)
        args.output.write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps({
            "identity": identity,
            "direct_bl_call_counts": {name: len(refs) for name, refs in callers.items()},
            "report": str(args.output),
            "all_targets_have_direct_callers": report["all_targets_have_direct_callers"],
        }, indent=2)
        )
