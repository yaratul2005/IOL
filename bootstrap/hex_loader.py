"""Convert whitespace-separated hexadecimal byte tokens to a binary file."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Sequence


class HexLoaderError(Exception):
    """An input or file error that should be shown without a traceback."""


def decode_hex(text: str) -> bytes:
    output = bytearray()
    for line_number, line in enumerate(text.splitlines(), start=1):
        for match in re.finditer(r"\S+", line):
            token = match.group(0)
            column = match.start() + 1
            if len(token) != 2 or re.fullmatch(r"[0-9a-fA-F]{2}", token) is None:
                raise HexLoaderError(
                    f"line {line_number}, column {column}: invalid byte token {token!r}; "
                    "expected exactly two hexadecimal digits"
                )
            output.append(int(token, 16))
    return bytes(output)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert spaced hexadecimal bytes to a binary file")
    parser.add_argument("input", type=Path, help="text file containing two-digit hex byte tokens")
    parser.add_argument("output", type=Path, help="binary output file")
    args = parser.parse_args(argv)

    if args.input.resolve() == args.output.resolve():
        raise HexLoaderError("input and output paths must be different")

    try:
        text = args.input.read_text(encoding="ascii")
    except (OSError, UnicodeError) as exc:
        raise HexLoaderError(f"cannot read input file: {exc}") from exc

    data = decode_hex(text)
    try:
        args.output.write_bytes(data)
    except OSError as exc:
        raise HexLoaderError(f"cannot write output file: {exc}") from exc

    print(f"Wrote {len(data)} byte(s)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except HexLoaderError as exc:
        print(exc, file=sys.stderr)
        raise SystemExit(1)
