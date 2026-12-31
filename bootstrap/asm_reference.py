"""Temporary stream-level reference checks for spec/asm-v0.md."""

from __future__ import annotations

import re

from bootstrap.assembler import AssemblyError, assemble, assemble_words


MAX_SOURCE = 16_384
MAX_LABELS = 256
MAX_INSTRUCTIONS = 1_024
_LABEL = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*:")


class AsmInputError(ValueError):
    """The complete source stream violates the production asm draft."""


class IncompleteAsmInput(AsmInputError):
    """The UART stream has not supplied an .end LF terminator yet."""


def assemble_stream(source: bytes) -> bytes:
    """Validate framing/capacities and assemble the source before .end."""
    body = bytearray()
    source_count = 0
    terminated = False

    for raw_line in source.splitlines(keepends=True):
        has_lf = raw_line.endswith(b"\n")
        line = raw_line[:-1] if has_lf else raw_line
        if has_lf and line.endswith(b"\r"):
            line = line[:-1]
        if any((byte < 0x20 and byte not in (0x09,)) or byte == 0x7F or byte > 0x7F
               for byte in line):
            raise AsmInputError("unsupported control or non-ASCII byte")

        stripped = line.strip(b" \t")
        if has_lf and stripped == b".end":
            leading = len(line) - len(line.lstrip(b" \t"))
            source_count += leading
            if source_count > MAX_SOURCE:
                raise AsmInputError("source exceeds 16384 bytes before .end")
            terminated = True
            break
        if not has_lf and stripped == b".end":
            raise IncompleteAsmInput("waiting for .end LF terminator")

        source_count += len(raw_line)
        if source_count > MAX_SOURCE:
            raise AsmInputError("source exceeds 16384 bytes before .end")
        body.extend(raw_line)

    if not terminated:
        raise IncompleteAsmInput("waiting for .end LF terminator")

    try:
        text = body.decode("ascii")
        label_count = 0
        for line in text.splitlines():
            code = line.split("#", 1)[0].strip()
            match = _LABEL.match(code)
            if match:
                label_count += 1
        if label_count > MAX_LABELS:
            raise AsmInputError("source exceeds 256 labels")
        words = assemble_words(text)
        if len(words) > MAX_INSTRUCTIONS:
            raise AsmInputError("source exceeds 1024 instructions")
        return assemble(text)
    except (UnicodeError, AssemblyError) as exc:
        raise AsmInputError(str(exc)) from exc
