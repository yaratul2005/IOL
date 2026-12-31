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
- Seed: `hex0` has not been created yet.
- Target: RV32I is the first instruction-set target. ESP32-C3 board-specific output remains separate.
- Physical chip: none selected for the seed. The ESP32-C3 is the planned robot board, distinct from the first RV32I/QEMU bootstrap target.
- Emulator: QEMU `virt` is the planned first execution environment, but QEMU was not found on PATH in the last check.
- Firmware and seed-creation tools: none selected or used yet. The seed is required to be encoded by hand; record the exact method before creating it.
