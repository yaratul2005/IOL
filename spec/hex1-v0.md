# `hex1` specification, draft 0

`hex1` is the second production bootstrap stage. `hex0` builds its binary from one line of uppercase hex digits. `hex1` then converts a more readable hex-byte source into raw bytes, allowing comments, whitespace, and multiple lines. It does not assemble RV32I mnemonics; that is the next `asm` stage.

## Target and input transport

- Target: RV32I, little-endian, machine mode, loaded at `0x80000000` on QEMU `virt` with `-bios none`.
- Input/output: the 16550 UART at `0x10000000`.
- `hex1` reads ASCII source through UART until it sees the exact terminator line `.end` followed by LF. The terminator is not part of the output.
- LF ends lines. CR immediately before LF is accepted, so LF and CRLF files work. Other control characters are invalid.
- If `.end` never arrives, the program waits for more UART input. UART has no end-of-file signal; disconnect detection is outside this stage's contract.

## Source format

- A byte token is exactly two ASCII hexadecimal digits, `0`–`9`, `A`–`F`, or `a`–`f`.
- Byte tokens must be separated by one or more spaces or tabs. Tokens are emitted in source order.
- `#` begins a comment that continues to LF. A comment may follow byte tokens.
- Blank lines and comment-only lines are allowed. No other directives or token forms are allowed.
- `.end` must be the only non-whitespace content on its line and must not be inside a comment.
- Maximum source length before `.end`: 16,384 bytes. Maximum decoded output: 4,096 bytes. Exceeding either limit is an error.
- Empty source followed by `.end` is valid and produces zero bytes.

Examples:

```text
13 05 50 00 # addi a0, zero, 5
93 05 70 00
.end
```

## Output and errors

`hex1` validates and buffers the complete source before sending any decoded bytes to UART. On success, it writes each decoded byte in order and exits through the QEMU test finisher success value `0x00005555`. On malformed input or a limit violation, it emits no decoded bytes and exits with failure value `0x00013333` (QEMU status 1). This all-or-nothing output rule applies because output is delayed until the terminator has been validated.

Bytes after the `.end` line are outside the input contract; the terminator ends the stream. The host runner must provide exactly one source stream and then wait for the finisher.

## Bootstrap and proof requirements

- `bootstrap/hex1.s` is the commented RV32I listing; each instruction has its final address, meaning, and purpose. `bootstrap/hex1.hex` is the one-line uppercase byte stream that `hex0` accepts, and `bootstrap/hex1.bin` is the resulting binary.
- Build `hex1.bin` with `bash tests/build_hex1_with_hex0.sh bootstrap/hex0.bin bootstrap/hex1.hex bootstrap/hex1.bin`. This uses QEMU to run the verified predecessor and captures its UART output. GNU tools may assemble `hex1.s` into a temporary reference for comparison, but are not required by the production build command.
- Record the commands, WSL/QEMU and checker versions, SHA-256, and test output in `LOG.md`; update `knowledge.md` and `SKILL.md` when the gate changes.
- Valid and invalid cases must run in QEMU, output must match expected bytes, and a rebuild through `hex0` must match the recorded `hex1.bin` byte for byte before starting `asm`.

## Test matrix

Valid: uppercase bytes; lowercase bytes; spaces/tabs; comments; blank lines; CRLF; empty source; exact source and output limits.

Invalid: one-digit or three-digit token; non-hex token; adjacent tokens without a separator; unsupported punctuation; control character; missing `.end` remains waiting (verified as a timeout, not a finisher failure); source overflow; output overflow; malformed content before `.end` produces no partial output.
