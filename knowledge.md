# IOL knowledge base

**Language:** IOL · **Creator:** Yaser Ahmmed Ratul · **Country:** Bangladesh

## 1. Pipeline
Source text → tokens → syntax tree → type and permission checks → assembly or intermediate form → machine code → run.

## 2. RISC-V basics (target: RV32I first)
- 32 registers, `x0` is always zero. Base instructions are 32 bits, little-endian.
- I-type layout, high to low: `imm[11:0] | rs1 | funct3 | rd | opcode`.

| Assembly | Word | Bytes in memory |
|---|---|---|
| `addi a0, zero, 5` | `0x00500513` | `13 05 50 00` |
| `addi a1, zero, 7` | `0x00700593` | `93 05 70 00` |
| `add a0, a0, a1` | `0x00B50533` | `33 05 B5 00` |

- QEMU `virt` machine: RAM at `0x80000000`, serial port (UART) at `0x10000000`. Writing `0x5555` to `0x100000` exits QEMU.
- ESP32-C3 has a different memory map and boot image format. Keep board-specific code separate. Use `esptool` to flash it.

## 3. Bootstrap stages
1. `hex0`: the only hand-encoded seed; keep it very small.
2. `hex1`: built by `hex0`.
3. `asm`: built by `hex1`; labels need two passes.
4. `iolc0`: the first IOL compiler, built by `asm`.
5. `iolc`: built by `iolc0`; self-hosted rebuilds must match byte for byte.

Python loader, assembler, compiler, and interpreter files are temporary scaffolding. They may check expected results but must not be required to build the production chain. Keep an annotated source listing with every binary; each instruction comment records its address, meaning, and purpose. Record each binary's SHA-256 and the trusted chip, firmware, emulator, and seed-creation method.

`hex1` draft 0 is specified in `spec/hex1-v0.md`: it accepts separated hex-byte tokens, comments, blank lines, and an `.end` terminator; it validates and buffers before emitting output. It is a readable byte-source stage, not the RV32I mnemonic assembler. `bootstrap/hex1_reference.py` checks the text contract only; it is temporary scaffolding and is not the production stage. The RV32I implementation and runtime behavior are not yet verified.

## 4. Starting language decisions (change them through the spec)
- Static types: `i32`, `bool`, fixed-size arrays. No pointers in ordinary code.
- No hidden memory allocation. Array access is bounds-checked.
- One way to write each construct. Blocks use `{ }`.
- Device access needs a declared permission: `uses motor, distance`.
- Unknown or failed sensor reading means stop.

Draft example:

    uses motor, distance

    loop every 20 ms {
        match distance.read_cm() {
            ok(d) if d > 25 => motor.forward(40)
            _ => motor.stop()
        }
    }

## 5. Safety
- Watchdog timer resets the board if the loop hangs.
- Motors must be off at reset. Add pull-down resistors on driver inputs.
- Physical switch cuts motor power without software.
- Test with wheels off the ground first.
- Permissions and checks reduce risk; they do not prove a program is safe.

## 6. Hardware
ESP32-C3 board, TB6612FNG motor driver, two DC motors, distance sensor, separate motor supply with common ground.
Warning: an HC-SR04 sensor's echo pin outputs 5 V. Use a voltage divider or level shifter before the 3.3 V board.

## 7. AI support
A short manual, a formal grammar, many tested examples, and error messages that say what, where and how to fix. Always compile and test AI-written code before running it on a robot.

## 8. Suggested repository
`spec/ examples/ prototype/ asm/ compiler/ tests/ robot/ docs/`, plus `SKILL.md`, `knowledge.md`, `LOG.md`.

## 9. References
- RISC-V specifications: https://riscv.org
- QEMU documentation: https://www.qemu.org/docs/master/
- Book: *Crafting Interpreters* by Robert Nystrom
- Book: *Writing a C Compiler* by Nora Sandler
- Book: *Computer Organization and Design, RISC-V Edition* by Patterson and Hennessy
- Project: `stage0` and `GNU Mes` (bootstrapping from very small binaries)
- ESP32-C3 datasheet and technical reference manual from Espressif

## 10. Open questions
File extension, license, memory model beyond fixed arrays, concurrency, timing guarantees, tensor design.

## 11. Bootstrap trust status
- Seed: `bootstrap/hex0.bin` is a 172-byte manually encoded RV32I `hex0` seed. SHA-256: `5b44d009a348c181cc8daffa9040d47c5cb664e13c7afee0a47eecb8390bed12`. Its source and hand-entered byte listing are `bootstrap/hex0.s` and `bootstrap/hex0.hex`.
- Target: RV32I is the first instruction-set target. ESP32-C3 board-specific output remains separate.
- Physical chip: none selected for the seed. The ESP32-C3 is the planned robot board, distinct from the first RV32I/QEMU bootstrap target.
- Emulator: QEMU `virt` 10.2.1 (Debian package `1:10.2.1+ds-1ubuntu3.4`) is installed in WSL Ubuntu 26.04. `hex0` ran with `-bios none`; the five serial input cases in `tests/run_hex0_qemu.sh` passed.
- Firmware: none is used for the seed; QEMU is started with `-bios none`.
- Reference checker: GNU binutils `riscv64-unknown-elf` 2.45.50.20251209-1ubuntu1+7build1 is installed in WSL. GNU `as`/`objcopy` assembled a temporary reference and `cmp` confirmed it matches the hand-authored seed; they did not create the committed seed.
- Seed-creation method: instruction words were encoded and entered by hand in `bootstrap/hex0.hex`; `xxd` 2025-11-26 (`xxd -r -p`) materialized that listing into the committed binary. `xxd` was used as a one-time seed materializer, not as a required IOL builder. The source-to-byte comparison and materialization commands are recorded in `LOG.md`.
- `hex1`: `bootstrap/hex1.s` has 164 annotated RV32I instructions; `bootstrap/hex1.hex` is its uppercase byte stream for `hex0`; `bootstrap/hex1.bin` is 656 bytes. SHA-256: `5dc066ae1425e9cb91b5e1bea33113a68f9aa6b5989991becf30b3a74c55ad95`. Rebuild with `bash tests/build_hex1_with_hex0.sh bootstrap/hex0.bin bootstrap/hex1.hex bootstrap/hex1.bin`; compare the result with the committed binary. GNU assembler/objcopy are checkers only in this rebuild path.
- `hex1` verification: GNU reference bytes match; the QEMU harness passes 17 valid/invalid and boundary cases. The missing-`.end` timeout is expected because UART input has no end-of-file signal.
- `asm` draft 0 is in `spec/asm-v0.md`. `bootstrap/asm_reference.py` applies the `.end` UART framing and limits, then uses the temporary Python assembler to check the eight-instruction encoding contract. It is not a production stage; 12 tests pass, and no `asm.bin` exists yet.
- `tests/fixtures/asm-encoding-reference.s` and `tests/check_asm_gnu_reference.sh` compare all eight supported encodings and label directions against GNU binutils. This is checker evidence only; it does not build the production `asm` tool.
