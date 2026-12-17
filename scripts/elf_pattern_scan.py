#!/usr/bin/env python3
"""Static wildcard-signature presence check for ELF64 AArch64 libraries.

Matches are candidate byte sequences only; they do not validate function
semantics, ABI types, object layouts, offsets, or hook safety.
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

HEADERS = (
    Path("src/mod/GameSignatures.h"),
    Path("src/mod/GameSignatures_1_26_71_1.h"),
)
ELF_HEADER = struct.Struct("<16sHHIQQQIHHHHHH")
PROGRAM_HEADER = struct.Struct("<IIQQQQQQ")


def load_patterns() -> list[tuple[str, list[int | None]]]:
    patterns: list[tuple[str, list[int | None]]] = []
    for header in HEADERS:
        source = header.read_text(encoding="utf-8")
        found = re.findall(
            r'inline constexpr std::string_view (\w+)\s*=\s*\n?\s*"([^"]+)"\s*;',
            source,
        )
        for name, raw in found:
            tokens = raw.split()
            parsed: list[int | None] = []
            for token in tokens:
                if token == "?":
                    parsed.append(None)
                elif re.fullmatch(r"[0-9A-Fa-f]{2}", token):
                    parsed.append(int(token, 16))
                else:
                    raise ValueError(f"Unsupported token {token!r} in {header}:{name}")
            if parsed:
                patterns.append((f"{header.stem}::{name}", parsed))
    return patterns


def executable_segments(data: bytes) -> list[tuple[int, int, bytes]]:
    if len(data) < ELF_HEADER.size:
        raise ValueError("File is too small to be an ELF header")
    header = ELF_HEADER.unpack_from(data)
    ident = header[0]
    if ident[:4] != b"\x7fELF" or ident[4] != 2 or ident[5] != 1:
        raise ValueError("Expected ELF64 little-endian input")
    if header[2] != 183:
        raise ValueError(f"Expected AArch64 (machine 183), got {header[2]}")
    phoff, phentsize, phnum = header[5], header[9], header[10]
    if phentsize < PROGRAM_HEADER.size:
        raise ValueError("Unexpected program-header entry size")

    segments = []
    for index in range(phnum):
        offset = phoff + index * phentsize
        if offset + PROGRAM_HEADER.size > len(data):
            raise ValueError("Program-header table extends beyond file")
        p_type, flags, file_offset, vaddr, _, filesz, _, _ = PROGRAM_HEADER.unpack_from(data, offset)
        if p_type == 1 and flags & 1 and filesz:
            end = file_offset + filesz
            if end > len(data):
                raise ValueError("Executable segment extends beyond file")
            segments.append((file_offset, vaddr, data[file_offset:end]))
    if not segments:
        raise ValueError("No executable PT_LOAD segments found")
    return segments


def find_matches(blob: bytes, pattern: list[int | None]) -> list[int]:
    expression = re.compile(
        b"(?=" + b"".join(
            b"." if value is None else re.escape(bytes((value,)))
            for value in pattern
        ) + b")",
        re.DOTALL,
    )
    return [match.start() for match in expression.finditer(blob)]


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: elf_pattern_scan.py /path/to/libminecraftpe.so", file=sys.stderr)
        return 2
    binary = Path(sys.argv[1]).read_bytes()
    segments = executable_segments(binary)
    patterns = load_patterns()
    if not patterns:
        raise ValueError(f"No signature patterns found in {HEADERS}")

    print("Static signature presence report")
    print(f"ELF executable segments: {len(segments)}")
    print("Counts are across executable PT_LOAD segments; no runtime hooks are installed.")
    for name, pattern in patterns:
        candidates = [
            virtual_address + offset
            for _, virtual_address, blob in segments
            for offset in find_matches(blob, pattern)
        ]
        aligned = [address for address in candidates if address % 4 == 0]
        status = "UNIQUE CANDIDATE" if len(candidates) == 1 else "MISSING" if not candidates else "AMBIGUOUS"
        aligned_status = "unique" if len(aligned) == 1 else "none" if not aligned else "ambiguous"
        addresses = ", ".join(f"0x{address:x}" for address in candidates) or "none"
        print(
            f"{name}: {status} (matches={len(candidates)}, "
            f"4-byte-aligned={len(aligned)} [{aligned_status}], "
            f"vaddr={addresses}, bytes={len(pattern)})"
        )
    print("WARNING: unique/aligned byte matches are not proof of function identity, ABI,")
    print("object layout, offsets, or hook safety.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
