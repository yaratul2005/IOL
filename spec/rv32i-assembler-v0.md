# RV32I assembler specification, draft 0

This document describes a temporary Python assembler scaffold for a small fixed-width RV32I subset. It emits text hex bytes for the temporary hex loader; it is not the production `asm` stage.

## Source format

- One instruction may appear per line. Blank lines are ignored.
- `#` starts a comment through the end of the line.
- A label is an ASCII identifier followed by `:`. It may appear alone or before one instruction on the same line.
- Each supported instruction occupies exactly four bytes. There are no directives, pseudo-instructions, compressed instructions, or data declarations.
- Mnemonics and register names are case-insensitive. Registers accept `x0` through `x31` and the standard ABI names (`zero`, `ra`, `sp`, `gp`, `tp`, `t0`–`t6`, `s0`–`s11`, `a0`–`a7`, with `fp` as an alias for `s0`).
- Integer immediates accept signed decimal or `0x` hexadecimal notation.

## Supported instructions

```text
addi rd, rs1, immediate
add  rd, rs1, rs2
sub  rd, rs1, rs2
beq  rs1, rs2, label
bne  rs1, rs2, label
blt  rs1, rs2, label
bge  rs1, rs2, label
jal  rd, label
```

`addi` accepts signed 12-bit immediates from -2048 through 2047. `beq`, `bne`, `blt`, and `bge` use PC-relative B-type offsets from -4096 through 4094. `jal` uses a PC-relative J-type offset from -1048576 through 1048574. Offsets must be even. Since labels in this subset are instruction-aligned, label offsets are multiples of four.

## Assembly process and output

The assembler makes two passes. Pass one records each label's byte address; pass two encodes instructions and resolves branch/jump labels relative to the instruction's address. Duplicate labels, unknown labels, invalid operands, and out-of-range immediates are errors with a source line.

Instructions are emitted in source order as little-endian bytes. The command writes lowercase, space-separated two-digit byte tokens to the requested text output, which can be converted by the hex loader:

```text
python -m bootstrap.assembler INPUT.s OUTPUT.hex
python -m bootstrap.hex_loader OUTPUT.hex OUTPUT.bin
```

The initial subset is intended to match the GNU assembler with `-march=rv32i -mabi=ilp32` for these instructions. GNU assembler comparison is an external verification gate and must not be claimed until run.

## Binary source record

Every production binary must have an accompanying source listing. Each instruction in that listing must have a comment with its final address, meaning, and purpose. Comments are explanatory source records and do not change instruction encoding. Record the binary's SHA-256 and the predecessor stage used to build it. The temporary Python assembler does not yet create or verify this production record.
