"""Lower a small typed IOL subset to RV32I assembly text."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from prototype.iol import Checker, Expr, IOLDiagnostic, Program, compile_source


class CompilationError(Exception):
    """An IOL construct that is valid but outside this compiler slice."""


REGISTER_POOL = [5, 6, 7, 28, 29, 30, 31, 9, *range(18, 28), *range(11, 18)]
I32_MIN = -(2**31)
I32_MAX = 2**31 - 1


class Lowerer:
    def __init__(self, program: Program):
        self.program = program
        self.lines: list[str] = []
        self.locals: dict[str, int] = {}
        self.next_register = 0
        self.last_register: int | None = None

    def fail(self, expr: Expr, message: str) -> CompilationError:
        return CompilationError(f"line {expr.token.line}, column {expr.token.column}: {message}")

    def allocate(self, expr: Expr) -> int:
        if self.next_register >= len(REGISTER_POOL):
            raise self.fail(expr, "prototype register limit reached; spilling is not implemented")
        result = REGISTER_POOL[self.next_register]
        self.next_register += 1
        return result

    def constant(self, expr: Expr) -> tuple[bool, int | None]:
        if expr.kind == "int":
            return True, expr.value
        if expr.kind == "unary" and expr.value == "-":
            ok, value = self.constant(expr.children[0])
            if ok:
                return True, self.check_i32(-value, expr)
            return False, None
        if expr.kind == "binary" and expr.value in ("+", "-", "*", "/", "%"):
            left_ok, left = self.constant(expr.children[0])
            right_ok, right = self.constant(expr.children[1])
            if not left_ok or not right_ok:
                return False, None
            if expr.value == "+": result = left + right
            elif expr.value == "-": result = left - right
            elif expr.value == "*": result = left * right
            elif right == 0: raise self.fail(expr, "constant division or remainder by zero")
            elif expr.value == "/":
                magnitude = abs(left) // abs(right)
                result = -magnitude if (left < 0) != (right < 0) else magnitude
            else:
                magnitude = abs(left) // abs(right)
                quotient = -magnitude if (left < 0) != (right < 0) else magnitude
                result = left - quotient * right
            return True, self.check_i32(result, expr)
        return False, None

    def check_i32(self, value: int, expr: Expr) -> int:
        if not I32_MIN <= value <= I32_MAX:
            raise self.fail(expr, "constant arithmetic overflows i32")
        return value

    def emit_constant(self, value: int, expr: Expr) -> int:
        if not -2048 <= value <= 2047:
            raise self.fail(expr, "constant does not fit addi immediate range -2048..2047")
        destination = self.allocate(expr)
        self.lines.append(f"addi x{destination}, zero, {value}")
        return destination

    def expression(self, expr: Expr) -> int:
        is_constant, value = self.constant(expr)
        if is_constant:
            return self.emit_constant(value, expr)
        if expr.kind == "name":
            if expr.value not in self.locals:
                raise self.fail(expr, f"unknown local name {expr.value!r}")
            return self.locals[expr.value]
        if expr.kind == "binary" and expr.value in ("+", "-"):
            left = self.expression(expr.children[0])
            right = self.expression(expr.children[1])
            destination = self.allocate(expr)
            mnemonic = "add" if expr.value == "+" else "sub"
            self.lines.append(f"{mnemonic} x{destination}, x{left}, x{right}")
            return destination
        if expr.kind == "binary":
            raise self.fail(expr, f"non-constant operator {expr.value!r} is not supported yet")
        raise self.fail(expr, f"expression form {expr.kind!r} is not supported yet")

    def lower(self) -> str:
        if self.program.permissions:
            name = sorted(self.program.permissions)[0]
            raise CompilationError(f"device permission {name!r} is not supported by this compiler slice")
        for statement in self.program.body:
            if statement.kind == "assign":
                if statement.value not in self.locals:
                    raise CompilationError(f"line {statement.token.line}, column {statement.token.column}: assignment target must be a top-level i32 local")
                self.locals[statement.value] = self.expression(statement.expr)
                self.last_register = self.locals[statement.value]
                continue
            if statement.kind != "let":
                raise CompilationError(f"line {statement.token.line}, column {statement.token.column}: unsupported statement {statement.kind!r}")
            name, typ = statement.value
            if typ != "i32":
                raise CompilationError(f"line {statement.token.line}, column {statement.token.column}: only i32 local declarations are supported")
            self.locals[name] = self.expression(statement.expr)
            self.last_register = self.locals[name]
        if self.last_register is None:
            self.lines.append("addi a0, zero, 0")
        else:
            self.lines.append(f"addi a0, x{self.last_register}, 0")
        return "\n".join(self.lines) + "\n"


def compile_iol(source: str) -> str:
    program = compile_source(source)
    Checker(program).check()
    return Lowerer(program).lower()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile a small IOL subset to RV32I assembly")
    parser.add_argument("input", type=Path, help="IOL source file")
    parser.add_argument("output", type=Path, help="assembly output file")
    args = parser.parse_args(argv)
    if args.input.resolve() == args.output.resolve():
        raise CompilationError("input and output paths must be different")
    try:
        source = args.input.read_text(encoding="utf-8")
    except OSError as exc:
        raise CompilationError(f"cannot read input file: {exc}") from exc
    assembly = compile_iol(source)
    try:
        args.output.write_text(assembly, encoding="ascii")
    except OSError as exc:
        raise CompilationError(f"cannot write output file: {exc}") from exc
    print(f"Compiled to {len(assembly.splitlines())} instruction(s)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (CompilationError, IOLDiagnostic) as exc:
        print(exc, file=sys.stderr)
        raise SystemExit(1)
