# RenderLevel page memory-use trace — 2026-12-28

This report records the corrected scanner setup before the next run.

Target binary:
- Release: https://github.com/UnsungBaker/Player-Beam/releases/tag/binary-test3
- SHA-256: `7ae9279191234d091f3c987ecb08014c45ee220e2bd735f3a63bae28c0e8d329`
- Build ID: `fe42af0577971740c92ff18cd32978ef4287d824`

The first workflow attempt downloaded and verified the exact binary, then failed at the ELF magic check because the Python byte literal was double-escaped in the YAML heredoc. That attempt produced no memory-reference findings.

The workflow was corrected to use the actual ELF magic bytes and NUL byte in section-name parsing. The disassembly scan was also changed to stream executable instructions and decode only a short look-ahead after matching ADRP instructions, avoiding a full in-memory instruction list.

The next workflow run must still establish its own result. No conclusion about references into the candidate range is drawn from the failed attempt.

Even a successful static scan is limited: it cannot prove runtime execution, exact object type, ownership, or render-thread identity.
