"""Two-pass assembler for a small RV32I instruction subset."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


class AssemblyError(Exception):
    """A source error with its assembly line number."""


@dataclass(frozen=True)
class Instruction:
    line: int
    address: int
    text: str


REGISTERS = {
    "zero": 0, "ra": 1, "sp": 2, "gp": 3, "tp": 4,
    "t0": 5, "t1": 6, "t2": 7, "s0": 8, "fp": 8, "s1": 9,
    "a0": 10, "a1": 11, "a2": 12, "a3": 13, "a4": 14, "a5": 15, "a6": 16, "a7": 17,
    "s2": 18, "s3": 19, "s4": 20, "s5": 21, "s6": 22, "s7": 23,
    "s8": 24, "s9": 25, "s10": 26, "s11": 27,
    "t3": 28, "t4": 29, "t5": 30, "t6": 31,
}


def fail(line: int, message: str) -> AssemblyError:
    return AssemblyError(f"line {line}: {message}")


def register(text: str, line: int) -> int:
    name = text.strip().lower()
    if name in REGISTERS:
        return REGISTERS[name]
    match = re.fullmatch(r"x([0-9]|[12][0-9]|3[01])", name)
    if match:
        return int(match.group(1))
    raise fail(line, f"unknown register {text.strip()!r}")


def immediate(text: str, line: int) -> int:
    value = text.strip()
    try:
        if re.fullmatch(r"[+-]?0[xX][0-9a-fA-F]+", value):
            sign = -1 if value.startswith("-") else 1
            digits = value[1:] if value[:1] in "+-" else value
            return sign * int(digits, 16)
        if re.fullmatch(r"[+-]?[0-9]+", value):
            return int(value, 10)
    except ValueError:
        pass
    raise fail(line, f"invalid integer immediate {value!r}")


def operands(text: str, count: int, line: int) -> list[str]:
    values = [part.strip() for part in text.split(",")]
    if len(values) != count or any(not part for part in values):
        raise fail(line, f"expected {count} comma-separated operand(s)")
    return values


def encode_instruction(instruction: Instruction, labels: dict[str, int]) -> int:
    parts = instruction.text.split(None, 1)
    mnemonic = parts[0].lower()
    args_text = parts[1] if len(parts) > 1 else ""
    if mnemonic == "addi":
        rd_text, rs1_text, imm_text = operands(args_text, 3, instruction.line)
        rd, rs1 = register(rd_text, instruction.line), register(rs1_text, instruction.line)
        imm = immediate(imm_text, instruction.line)
        if not -2048 <= imm <= 2047:
            raise fail(instruction.line, "addi immediate must be in -2048..2047")
        return ((imm & 0xFFF) << 20) | (rs1 << 15) | (rd << 7) | 0x13
    if mnemonic == "add":
        rd_text, rs1_text, rs2_text = operands(args_text, 3, instruction.line)
        rd = register(rd_text, instruction.line)
        rs1 = register(rs1_text, instruction.line)
        rs2 = register(rs2_text, instruction.line)
        return (rs2 << 20) | (rs1 << 15) | (rd << 7) | 0x33
    if mnemonic == "sub":
        rd_text, rs1_text, rs2_text = operands(args_text, 3, instruction.line)
        rd = register(rd_text, instruction.line)
        rs1 = register(rs1_text, instruction.line)
        rs2 = register(rs2_text, instruction.line)
        return (0x20 << 25) | (rs2 << 20) | (rs1 << 15) | (rd << 7) | 0x33
    branch_funct3 = {"beq": 0, "bne": 1, "blt": 4, "bge": 5}
    if mnemonic in branch_funct3:
        rs1_text, rs2_text, label = operands(args_text, 3, instruction.line)
        rs1, rs2 = register(rs1_text, instruction.line), register(rs2_text, instruction.line)
        if label not in labels:
            raise fail(instruction.line, f"unknown label {label!r}")
        offset = labels[label] - instruction.address
        if offset % 2 or not -4096 <= offset <= 4094:
            raise fail(instruction.line, f"{mnemonic} offset must be even and in -4096..4094")
        bits = offset & 0x1FFF
        return (((bits >> 12) & 1) << 31) | (((bits >> 5) & 0x3F) << 25) | (rs2 << 20) | (rs1 << 15) | (branch_funct3[mnemonic] << 12) | (((bits >> 1) & 0xF) << 8) | (((bits >> 11) & 1) << 7) | 0x63
    if mnemonic == "jal":
        rd_text, label = operands(args_text, 2, instruction.line)
        rd = register(rd_text, instruction.line)
        if label not in labels:
            raise fail(instruction.line, f"unknown label {label!r}")
        offset = labels[label] - instruction.address
        if offset % 2 or not -1048576 <= offset <= 1048574:
            raise fail(instruction.line, "jal offset must be even and in -1048576..1048574")
        bits = offset & 0x1FFFFF
        return (((bits >> 20) & 1) << 31) | (((bits >> 1) & 0x3FF) << 21) | (((bits >> 11) & 1) << 20) | (((bits >> 12) & 0xFF) << 12) | (rd << 7) | 0x6F
    raise fail(instruction.line, f"unsupported instruction {mnemonic!r}")


def assemble_words(source: str) -> list[int]:
    labels: dict[str, int] = {}
    instructions: list[Instruction] = []
    address = 0
    label_pattern = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*):")

    for line_number, raw_line in enumerate(source.splitlines(), start=1):
        text = raw_line.split("#", 1)[0].strip()
        if not text:
            continue
        match = label_pattern.match(text)
        if match:
            name = match.group(1)
            if name in labels:
                raise fail(line_number, f"duplicate label {name!r}")
            labels[name] = address
            text = text[match.end():].strip()
            if not text:
                continue
        elif ":" in text:
            raise fail(line_number, "invalid label syntax")
        instructions.append(Instruction(line_number, address, text))
        address += 4

    words = []
    for instruction in instructions:
        words.append(encode_instruction(instruction, labels))
    return words


def assemble(source: str) -> bytes:
    return b"".join(word.to_bytes(4, "little") for word in assemble_words(source))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Assemble a small RV32I subset to hex byte text")
    parser.add_argument("input", type=Path, help="assembly source")
    parser.add_argument("output", type=Path, help="text output for the IOL hex loader")
    args = parser.parse_args(argv)
    if args.input.resolve() == args.output.resolve():
        raise AssemblyError("input and output paths must be different")
    try:
        source = args.input.read_text(encoding="ascii")
    except (OSError, UnicodeError) as exc:
        raise AssemblyError(f"cannot read input file: {exc}") from exc
    data = assemble(source)
    output = data.hex(" ") + ("\n" if data else "")
    try:
        args.output.write_text(output, encoding="ascii")
    except OSError as exc:
        raise AssemblyError(f"cannot write output file: {exc}") from exc
    print(f"Assembled {len(data) // 4} instruction(s), {len(data)} byte(s)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssemblyError as exc:
        print(exc, file=sys.stderr)
        raise SystemExit(1)
