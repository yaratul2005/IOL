# `asm` specification, draft 0

`asm` is the third production bootstrap stage. It reads a small assembly source stream and emits RV32I machine code. `hex1` builds the `asm` binary from its tracked uppercase byte stream. The existing `spec/rv32i-assembler-v0.md` describes temporary Python scaffolding and is a reference for encoding behavior, not the production interface.

## Target and transport

- ISA: RV32I, little-endian, machine mode.
- Run on QEMU `virt` with `-bios none`; load at `0x80000000`.
- Read source and write the resulting binary through the 16550 UART at `0x10000000`.
- Input ends at a line whose only non-whitespace text is `.end`, followed by LF. Spaces or tabs may surround `.end`; the terminator is not assembled.
- LF and CRLF line endings are accepted. Other control bytes, including controls in comments, are invalid. If `.end` never arrives, the program waits; UART provides no end-of-file indication.
- QEMU test finisher success is `0x00005555`; failure is `0x00013333` (QEMU exit status 1).

## Source and labels

- ASCII source, at most 16,384 bytes before the `.end` marker.
- One instruction per line; blank lines and `#` comments are allowed. A label may be alone or precede one instruction on the same line.
- Labels use `[A-Za-z_][A-Za-z0-9_]*`, are case-sensitive, and may be defined once. Maximum 256 labels and 1,024 instructions.
- Mnemonics and register names are case-insensitive. Registers are `x0`–`x31` or the standard RV32I ABI names, with `fp` aliasing `s0`.
- Integer immediates are signed decimal or signed `0x` hexadecimal.
- No directives, pseudo-instructions, compressed instructions, data declarations, strings, or expressions.
- The assembler makes two passes. The first records labels at byte offsets from the first instruction; the second encodes instructions and resolves branch/jump offsets from the address of each instruction.
- Duplicate or unknown labels, malformed operands, unsupported instructions, invalid registers, and out-of-range immediates fail the whole assembly. Labels at the end of source are allowed.

## Instruction subset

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

Each instruction is four bytes. `addi` accepts -2048 through 2047. Branch offsets are PC-relative, even, and from -4096 through 4094. `jal` offsets are PC-relative, even, and from -1,048,576 through 1,048,574. Instructions are emitted in source order as little-endian words.

## Output and failure behavior

The stage buffers and validates source and machine code before transmitting any output bytes. Successful input emits the complete binary, then writes the QEMU success value. Invalid input or a capacity violation emits no machine-code bytes, then writes the QEMU failure value. This contract prevents a failed assembly from being mistaken for a usable partial binary.

An empty assembly followed by `.end` is valid and emits no bytes. Bytes after `.end` are outside the input contract; the host sends one stream and waits for the finisher.

## Build and proof

- `bootstrap/asm.s` is the annotated RV32I implementation; every instruction has a comment with its final address, meaning, and purpose.
- `bootstrap/asm.hex` is the byte stream for `hex1`; `bootstrap/asm.bin` is the production binary.
- Build `asm.bin` by running `hex1` on `asm.hex` and capturing its UART output. GNU assembler may create a temporary comparison reference, but it is not a production builder.
- Record the predecessor build, tool versions, SHA-256, valid/invalid tests, and output in `LOG.md`. The gate must include label resolution, each instruction encoding, error rejection, capacity boundaries, no partial output, GNU byte comparison, QEMU execution, and an identical rebuild through `hex1`.
- Do not begin `iolc0` until these checks pass.
