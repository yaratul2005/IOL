"""Temporary reference checker for spec/hex1-v0.md; never builds IOL stages."""

from __future__ import annotations

import re


MAX_SOURCE = 16_384
MAX_OUTPUT = 4_096
_HEX = re.compile(rb"[0-9A-Fa-f]{2}\Z")


class Hex1InputError(ValueError):
    """The supplied complete source violates the hex1 draft contract."""


class IncompleteHex1Input(Hex1InputError):
    """No .end line was received; a UART implementation would keep waiting."""


def decode(source: bytes) -> bytes:
    """Decode through the first .end line, matching the hex1 draft contract."""
    output = bytearray()
    source_count = 0

    for raw_line in source.splitlines(keepends=True):
        has_lf = raw_line.endswith(b"\n")
        line = raw_line[:-1] if has_lf else raw_line
        if line.endswith(b"\r") and has_lf:
            line = line[:-1]

        if any((byte < 0x20 and byte != 0x09) or byte == 0x7F for byte in line):
            raise Hex1InputError("unsupported control character")

        stripped = line.strip(b" \t")
        if has_lf and stripped == b".end":
            leading_space = len(line) - len(line.lstrip(b" \t"))
            source_count += leading_space
            if source_count > MAX_SOURCE:
                raise Hex1InputError("source exceeds 16384 bytes before .end")
            return bytes(output)
        if not has_lf and stripped == b".end":
            raise IncompleteHex1Input("waiting for .end LF terminator")

        source_count += len(raw_line)
        if source_count > MAX_SOURCE:
            raise Hex1InputError("source exceeds 16384 bytes before .end")

        content = line.split(b"#", 1)[0]
        for token in re.split(rb"[ \t]+", content.strip(b" \t")):
            if not token:
                continue
            if not _HEX.fullmatch(token):
                raise Hex1InputError(f"invalid byte token: {token!r}")
            if len(output) == MAX_OUTPUT:
                raise Hex1InputError("decoded output exceeds 4096 bytes")
            output.append(int(token, 16))

    raise IncompleteHex1Input("waiting for .end LF terminator")
