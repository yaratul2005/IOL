# `hex0` seed specification, draft 0

This is the contract for the first production bootstrap stage. `hex0` will be the only hand-encoded stage. The source listing and expected bytes must be reviewed before the binary is written.

## Target and trust boundary

- ISA: RV32I, little-endian, machine mode.
- Initial address: `0x80000000`.
- Emulator: QEMU `virt`, started with `-bios none`; no firmware is loaded.
- Serial input/output: the `virt` 16550 UART at `0x10000000`.
- QEMU test finisher: `0x00100000`; `0x00005555` requests success. `0x00013333` requests failure with exit status 1. The failure result must be confirmed in the invalid-input test before the stage passes.
- The physical robot chip and firmware are not part of this seed. The ESP32-C3 remains a later, board-specific target.

## Input and output

`hex0` reads one line from the UART. The line contains an even number of uppercase hexadecimal digits (`0`–`9`, `A`–`F`) with no spaces or prefixes, followed by LF (`0x0A`). Each pair becomes one output byte, in written order. `hex0` sends raw output bytes through the UART without echoing the input.

An empty line is valid and produces zero output bytes. Lowercase letters, whitespace, non-hex characters, and a line with an unmatched final nibble are invalid. On invalid input, `hex0` writes the failure value to the QEMU test finisher and stops. Bytes already emitted before the error are not rolled back. Because UART input is a byte stream with no end-of-file signal, if LF never arrives the loader keeps waiting; detecting a disconnected sender would require a timeout or a different framing protocol and is outside this seed's contract.

## Hand-encoded seed record

The seed source is `bootstrap/hex0.s`. Every instruction line must have a comment giving its final address, instruction meaning, and purpose. The handwritten byte listing is `bootstrap/hex0.hex`; the binary is `bootstrap/hex0.bin`.

GNU assembler and Python may check the hand-encoded words, but neither may create `hex0.bin` in the documented production process. The seed-creation method and each checker version must be recorded in `knowledge.md` and `LOG.md`. Record the seed SHA-256.

## Run and gate

The production run command and the valid/invalid input harness must be documented after the seed is built. The gate requires: manually explained bytes, an annotated source listing, matching reference words, successful QEMU runs for valid and invalid input, a recorded SHA-256, and a clean rebuild record. Since `hex0` is the first seed, rebuilding from an earlier stage is not applicable; its byte listing is manually authored and can be re-materialized byte-for-byte. Do not start `hex1` until all of these pass.
