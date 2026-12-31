"""Small Phase 1 interpreter for the IOL draft language."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any


@dataclass(frozen=True)
class Token:
    text: str
    line: int
    column: int


class IOLException(Exception):
    pass


class IOLDiagnostic(IOLException):
    def __init__(self, token: Token, message: str):
        super().__init__(f"line {token.line}, column {token.column}: {message}")
        self.token = token
        self.message = message


class IOLTrap(IOLException):
    pass


def lex(source: str) -> list[Token]:
    result: list[Token] = []
    i = 0
    line = 1
    col = 1
    while i < len(source):
        ch = source[i]
        if ch.isspace():
            if ch == "\n":
                line += 1
                col = 1
            else:
                col += 1
            i += 1
            continue
        if source.startswith("//", i):
            while i < len(source) and source[i] != "\n":
                i += 1
                col += 1
            continue
        start_line, start_col = line, col
        if ch.isascii() and (ch.isalpha() or ch == "_"):
            j = i + 1
            while j < len(source) and source[j].isascii() and (source[j].isalnum() or source[j] == "_"):
                j += 1
        elif ch.isascii() and ch.isdigit():
            j = i + 1
            while j < len(source) and source[j].isascii() and source[j].isdigit():
                j += 1
        elif source[i:i + 2] in ("==", "!=", "<=", ">="):
            j = i + 2
        elif ch in "{}[]():;,.+-*/%!=<> ":
            j = i + 1
        else:
            raise IOLDiagnostic(Token(ch, line, col), f"unexpected character {ch!r}")
        text = source[i:j]
        if text != " ":
            result.append(Token(text, start_line, start_col))
        col += j - i
        i = j
    result.append(Token("<eof>", line, col))
    return result


@dataclass
class Expr:
    kind: str
    token: Token
    value: Any = None
    children: list[Expr] | None = None


@dataclass
class Stmt:
    kind: str
    token: Token
    value: Any = None
    expr: Expr | None = None
    body: list[Stmt] | None = None
    other: list[Stmt] | None = None


@dataclass
class Program:
    permissions: set[str]
    body: list[Stmt]


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.index = 0

    @property
    def current(self) -> Token:
        return self.tokens[self.index]

    def take(self, text: str | None = None) -> Token:
        token = self.current
        if text is not None and token.text != text:
            raise IOLDiagnostic(token, f"expected {text!r}, found {token.text!r}")
        self.index += 1
        return token

    def accept(self, text: str) -> Token | None:
        if self.current.text == text:
            return self.take()
        return None

    def identifier(self) -> Token:
        token = self.current
        if not token.text or not (token.text[0].isalpha() or token.text[0] == "_") or not token.text.isascii():
            raise IOLDiagnostic(token, f"expected identifier, found {token.text!r}")
        return self.take()

    def parse(self) -> Program:
        permissions: set[str] = set()
        while self.current.text == "uses":
            tok = self.take()
            name = self.identifier()
            if name.text in permissions:
                raise IOLDiagnostic(name, f"duplicate permission {name.text!r}")
            self.take(";")
            permissions.add(name.text)
        body = self.block()
        if self.current.text != "<eof>":
            raise IOLDiagnostic(self.current, f"unexpected token {self.current.text!r} after program")
        return Program(permissions, body)

    def block(self) -> list[Stmt]:
        self.take("{")
        result = []
        while self.current.text not in ("}", "<eof>"):
            result.append(self.statement())
        self.take("}")
        return result

    def parse_type(self) -> Any:
        if self.accept("i32"):
            return "i32"
        if self.accept("bool"):
            return "bool"
        start = self.take("[")
        inner = self.parse_type()
        self.take(";")
        size = self.take()
        if not size.text.isascii() or not size.text.isdigit():
            raise IOLDiagnostic(size, "array size must be a positive integer literal")
        n = int(size.text)
        self.take("]")
        if n <= 0:
            raise IOLDiagnostic(size, "array size must be greater than zero")
        return ("array", inner, n)

    def statement(self) -> Stmt:
        tok = self.current
        if self.accept("let"):
            name = self.identifier()
            self.take(":")
            typ = self.parse_type()
            self.take("=")
            expr = self.expression()
            self.take(";")
            return Stmt("let", tok, (name.text, typ), expr)
        if self.accept("if"):
            cond = self.expression()
            body = self.block()
            other = self.block() if self.accept("else") else None
            return Stmt("if", tok, expr=cond, body=body, other=other)
        if self.accept("while"):
            cond = self.expression()
            body = self.block()
            return Stmt("while", tok, expr=cond, body=body)
        if self.accept("loop"):
            self.take("every")
            period = self.take()
            if not period.text.isascii() or not period.text.isdigit() or int(period.text) <= 0:
                raise IOLDiagnostic(period, "loop period must be a positive integer literal")
            self.take("ms")
            return Stmt("timed", tok, int(period.text), body=self.block())
        expr = self.expression()
        if expr.kind == "name" and self.accept("="):
            value = self.expression()
            self.take(";")
            return Stmt("assign", expr.token, expr.value, value)
        if expr.kind == "index" and self.accept("="):
            value = self.expression()
            self.take(";")
            return Stmt("array_assign", expr.token, expr.value, value, body=[expr.children[0]])
        self.take(";")
        return Stmt("expr", tok, expr=expr)

    def expression(self) -> Expr:
        return self.comparison()

    def comparison(self) -> Expr:
        left = self.sum()
        if self.current.text in ("==", "!=", "<", "<=", ">", ">="):
            op = self.take()
            right = self.sum()
            left = Expr("binary", op, op.text, [left, right])
            if self.current.text in ("==", "!=", "<", "<=", ">", ">="):
                raise IOLDiagnostic(self.current, "comparisons cannot be chained")
        return left

    def sum(self) -> Expr:
        left = self.product()
        while self.current.text in ("+", "-"):
            op = self.take()
            left = Expr("binary", op, op.text, [left, self.product()])
        return left

    def product(self) -> Expr:
        left = self.unary()
        while self.current.text in ("*", "/", "%"):
            op = self.take()
            left = Expr("binary", op, op.text, [left, self.unary()])
        return left

    def unary(self) -> Expr:
        if self.current.text in ("!", "-"):
            op = self.take()
            return Expr("unary", op, op.text, [self.unary()])
        return self.primary()

    def primary(self) -> Expr:
        tok = self.current
        if tok.text.isascii() and tok.text.isdigit():
            self.take()
            value = int(tok.text)
            if value > 2**31 - 1:
                raise IOLDiagnostic(tok, "integer literal is outside the i32 range")
            return Expr("int", tok, value)
        if tok.text in ("true", "false"):
            self.take()
            return Expr("bool", tok, tok.text == "true")
        if self.accept("("):
            expr = self.expression()
            self.take(")")
            return expr
        if self.accept("["):
            values = []
            if self.current.text != "]":
                values.append(self.expression())
                while self.accept(","):
                    values.append(self.expression())
            self.take("]")
            return Expr("array", tok, children=values)
        name = self.identifier()
        if self.accept("["):
            index = self.expression()
            self.take("]")
            return Expr("index", name, name.text, [index])
        if self.accept("."):
            method = self.identifier()
            self.take("(")
            args = []
            if self.current.text != ")":
                args.append(self.expression())
                while self.accept(","):
                    args.append(self.expression())
            self.take(")")
            return Expr("call", name, (name.text, method.text), args)
        return Expr("name", name, name.text)


UNIT = "unit"


class Checker:
    API = {
        ("distance", "is_near"): ([], "bool"),
        ("motor", "stop"): ([], UNIT),
        ("motor", "forward"): (["i32"], UNIT),
    }

    def __init__(self, program: Program):
        self.program = program
        self.scopes: list[dict[str, Any]] = []

    def lookup(self, name: str, token: Token) -> Any:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        raise IOLDiagnostic(token, f"unknown local name {name!r}")

    def expression(self, e: Expr) -> Any:
        if e.kind == "int": return "i32"
        if e.kind == "bool": return "bool"
        if e.kind == "name": return self.lookup(e.value, e.token)
        if e.kind == "array":
            if not e.children: raise IOLDiagnostic(e.token, "array literal must contain at least one value")
            types = [self.expression(x) for x in e.children]
            if any(t != types[0] for t in types[1:]):
                raise IOLDiagnostic(e.token, "array literal values must all have the same type")
            return ("array", types[0], len(types))
        if e.kind == "index":
            array_type = self.lookup(e.value, e.token)
            index_type = self.expression(e.children[0])
            if index_type != "i32": raise IOLDiagnostic(e.children[0].token, "array index must have type i32")
            if not (isinstance(array_type, tuple) and array_type[0] == "array"):
                raise IOLDiagnostic(e.token, f"{e.value!r} is not an array")
            return array_type[1]
        if e.kind == "call":
            device, method = e.value
            key = (device, method)
            if device not in self.program.permissions:
                raise IOLDiagnostic(e.token, f"device {device!r} is not permitted; add 'uses {device};'")
            if key not in self.API: raise IOLDiagnostic(e.token, f"unknown device call {device}.{method}")
            param_types, result_type = self.API[key]
            if len(e.children or []) != len(param_types):
                raise IOLDiagnostic(e.token, f"{device}.{method} expects {len(param_types)} argument(s)")
            for arg, wanted in zip(e.children or [], param_types):
                got = self.expression(arg)
                if got != wanted: raise IOLDiagnostic(arg.token, f"{device}.{method} argument must have type {wanted}")
            return result_type
        if e.kind == "unary":
            got = self.expression(e.children[0])
            wanted = "bool" if e.value == "!" else "i32"
            if got != wanted: raise IOLDiagnostic(e.token, f"operator {e.value!r} expects {wanted}")
            return wanted
        if e.kind == "binary":
            left, right = [self.expression(x) for x in e.children]
            op = e.value
            if op in ("+", "-", "*", "/", "%"):
                if left != "i32" or right != "i32": raise IOLDiagnostic(e.token, f"operator {op!r} expects two i32 values")
                return "i32"
            if op in ("<", "<=", ">", ">="):
                if left != "i32" or right != "i32": raise IOLDiagnostic(e.token, f"operator {op!r} expects two i32 values")
                return "bool"
            if left != right or left not in ("i32", "bool"):
                raise IOLDiagnostic(e.token, f"operator {op!r} expects matching i32 or bool values")
            return "bool"
        raise AssertionError(e.kind)

    def block(self, body: list[Stmt]) -> None:
        self.scopes.append({})
        try:
            for s in body:
                if s.kind == "let":
                    name, declared = s.value
                    scope = self.scopes[-1]
                    if name in scope: raise IOLDiagnostic(s.token, f"duplicate local declaration {name!r}")
                    got = self.expression(s.expr)
                    if got != declared: raise IOLDiagnostic(s.token, f"initializer for {name!r} has type {got}, expected {declared}")
                    scope[name] = declared
                elif s.kind == "assign":
                    wanted = self.lookup(s.value, s.token)
                    got = self.expression(s.expr)
                    if got != wanted: raise IOLDiagnostic(s.token, f"assignment to {s.value!r} expects type {wanted}, got {got}")
                elif s.kind == "array_assign":
                    wanted = self.lookup(s.value, s.token)
                    if not (isinstance(wanted, tuple) and wanted[0] == "array"):
                        raise IOLDiagnostic(s.token, f"{s.value!r} is not an array")
                    ix = s.body[0]
                    if self.expression(ix) != "i32": raise IOLDiagnostic(ix.token, "array index must have type i32")
                    if self.expression(s.expr) != wanted[1]: raise IOLDiagnostic(s.token, f"array element assignment expects type {wanted[1]}")
                elif s.kind == "if":
                    if self.expression(s.expr) != "bool": raise IOLDiagnostic(s.expr.token, "if condition must have type bool")
                    self.block(s.body)
                    if s.other is not None: self.block(s.other)
                elif s.kind == "while":
                    if self.expression(s.expr) != "bool": raise IOLDiagnostic(s.expr.token, "while condition must have type bool")
                    self.block(s.body)
                elif s.kind == "timed": self.block(s.body)
                elif s.kind == "expr":
                    typ = self.expression(s.expr)
                    if typ != UNIT: raise IOLDiagnostic(s.expr.token, "only a unit-returning device call may be used as a statement")
        finally:
            self.scopes.pop()

    def check(self) -> None:
        unknown = self.program.permissions - {"motor", "distance"}
        if unknown:
            name = sorted(unknown)[0]
            raise IOLDiagnostic(Token(name, 1, 1), f"unknown device permission {name!r}")
        self.block(self.program.body)


class Interpreter:
    def __init__(self, program: Program, near: bool = True, max_steps: int = 10000):
        self.program = program
        self.near = near
        self.max_steps = max_steps
        self.steps = 0
        self.scopes: list[dict[str, Any]] = []
        self.events: list[tuple[str, Any]] = []

    def tick(self) -> None:
        self.steps += 1
        if self.steps > self.max_steps: raise IOLTrap("execution step limit exceeded; stopping motors")

    def get(self, name: str) -> Any:
        for scope in reversed(self.scopes):
            if name in scope: return scope[name]
        raise IOLTrap(f"unknown local name {name!r}")

    def eval(self, e: Expr) -> Any:
        self.tick()
        if e.kind in ("int", "bool"): return e.value
        if e.kind == "name": return self.get(e.value)
        if e.kind == "array": return [self.eval(x) for x in e.children]
        if e.kind == "index":
            arr = self.get(e.value)
            ix = self.eval(e.children[0])
            if ix < 0 or ix >= len(arr): raise IOLTrap("array index out of bounds; stopping motors")
            return arr[ix]
        if e.kind == "call":
            device, method = e.value
            args = [self.eval(x) for x in (e.children or [])]
            if (device, method) == ("distance", "is_near"): return self.near
            if (device, method) == ("motor", "stop"):
                self.events.append(("motor.stop", None)); return None
            if (device, method) == ("motor", "forward"):
                if not 0 <= args[0] <= 100: raise IOLTrap("motor.forward speed must be from 0 through 100; stopping motors")
                self.events.append(("motor.forward", args[0])); return None
        if e.kind == "unary":
            x = self.eval(e.children[0]); return not x if e.value == "!" else self.checked(-x)
        if e.kind == "binary":
            a = self.eval(e.children[0]); b = self.eval(e.children[1]); op = e.value
            if op == "+": return self.checked(a + b)
            if op == "-": return self.checked(a - b)
            if op == "*": return self.checked(a * b)
            if op == "/":
                if b == 0: raise IOLTrap("division by zero; stopping motors")
                quotient = abs(a) // abs(b)
                return self.checked(-quotient if (a < 0) != (b < 0) else quotient)
            if op == "%":
                if b == 0: raise IOLTrap("remainder by zero; stopping motors")
                quotient = abs(a) // abs(b)
                quotient = -quotient if (a < 0) != (b < 0) else quotient
                return a - quotient * b
            return {"==": a == b, "!=": a != b, "<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]
        raise AssertionError(e.kind)

    @staticmethod
    def checked(value: int) -> int:
        if not -(2**31) <= value <= 2**31 - 1: raise IOLTrap("i32 arithmetic overflow; stopping motors")
        return value

    def block(self, body: list[Stmt]) -> None:
        self.scopes.append({})
        try:
            for s in body:
                self.tick()
                if s.kind == "let": self.scopes[-1][s.value[0]] = self.eval(s.expr)
                elif s.kind == "assign":
                    for scope in reversed(self.scopes):
                        if s.value in scope: scope[s.value] = self.eval(s.expr); break
                elif s.kind == "array_assign":
                    arr = self.get(s.value); ix = self.eval(s.body[0])
                    if ix < 0 or ix >= len(arr): raise IOLTrap("array index out of bounds; stopping motors")
                    arr[ix] = self.eval(s.expr)
                elif s.kind == "if": self.block(s.body if self.eval(s.expr) else (s.other or []))
                elif s.kind == "while":
                    count = 0
                    while self.eval(s.expr):
                        self.block(s.body); count += 1
                        if count > self.max_steps: raise IOLTrap("loop step limit exceeded; stopping motors")
                elif s.kind == "timed": self.block(s.body)  # One simulated tick per timed loop.
                elif s.kind == "expr": self.eval(s.expr)
        finally:
            self.scopes.pop()

    def run(self) -> list[tuple[str, Any]]:
        Checker(self.program).check()
        try:
            self.block(self.program.body)
        except IOLTrap:
            if "motor" in self.program.permissions:
                self.events.append(("motor.stop", None))
            raise
        return self.events


def compile_source(source: str) -> Program:
    return Parser(lex(source)).parse()


def run_source(source: str, *, near: bool = True, max_steps: int = 10000) -> list[tuple[str, Any]]:
    program = compile_source(source)
    return Interpreter(program, near=near, max_steps=max_steps).run()


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    cli = argparse.ArgumentParser(description="Run an IOL Phase 1 prototype program")
    cli.add_argument("file", type=Path)
    cli.add_argument("--sensor-near", action="store_true", help="simulate a near or invalid sensor reading")
    args = cli.parse_args()
    try:
        events = run_source(args.file.read_text(encoding="utf-8"), near=args.sensor_near)
        for event in events: print(f"{event[0]} {event[1] if event[1] is not None else ''}".rstrip())
    except IOLException as exc:
        print(exc)
        raise SystemExit(1)
