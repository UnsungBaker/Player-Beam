#!/usr/bin/env python3
"""Static wildcard-signature presence check for an ELF64 AArch64 library.

This reports candidate byte-pattern matches only. It does not validate function
semantics, ABI types, object layouts, offsets, or hook safety.
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

HEADER = Path("src/mod/GameSignatures.h")
ELF_HEADER = struct.Struct("<16sHHIQQQIHHHHHH")
PROGRAM_HEADER = struct.Struct("<IIQQQQQQ")


def load_patterns() -> list[tuple[str, list[int | None]]]:
    source = HEADER.read_text(encoding="utf-8")
    found = re.findall(
        r"inline constexpr std::string_view (\w+)\s*=\s*\n?\s*\"([^\"]+)\"\s*;",
        source,
    )
    patterns = []
    for name, raw in found:
        tokens = raw.split()
        parsed: list[int | None] = []
        for token in tokens:
            if token == "?":
                parsed.append(None)
            elif re.fullmatch(r"[0-9A-Fa-f]{2}", token):
                parsed.append(int(token, 16))
            else:
                raise ValueError(f"Unsupported token {token!r} in {name}")
        if parsed:
            patterns.append((name, parsed))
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


def count_matches(blob: bytes, pattern: list[int | None]) -> int:
    width = len(pattern)
    if width > len(blob):
        return 0
    fixed = [(i, value) for i, value in enumerate(pattern) if value is not None]
    if not fixed:
        return max(0, len(blob) - width + 1)
    first_index, first_value = fixed[0]
    total = 0
    start = 0
    while True:
        hit = blob.find(bytes((first_value,)), start + first_index)
        if hit < 0:
            break
        candidate = hit - first_index
        if candidate >= 0 and candidate + width <= len(blob):
            if all(blob[candidate + i] == value for i, value in fixed):
                total += 1
        start = candidate + 1
    return total


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: elf_pattern_scan.py /path/to/libminecraftpe.so", file=sys.stderr)
        return 2
    binary = Path(sys.argv[1]).read_bytes()
    segments = executable_segments(binary)
    patterns = load_patterns()
    if not patterns:
        raise ValueError(f"No signature patterns found in {HEADER}")

    print("Static signature presence report")
    print(f"ELF executable segments: {len(segments)}")
    print("Counts are across executable PT_LOAD segments; no runtime hooks are installed.")
    for name, pattern in patterns:
        count = sum(count_matches(blob, pattern) for _, _, blob in segments)
        status = "UNIQUE CANDIDATE" if count == 1 else "MISSING" if count == 0 else "AMBIGUOUS"
        print(f"{name}: {status} (matches={count}, bytes={len(pattern)})")
    print("WARNING: a unique byte match is not proof of the function identity or ABI.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
