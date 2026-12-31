---
name: iol-builder
description: Guides the design, building and verification of IOL, a small language bootstrapped on RISC-V for AI-written, human-checked robot programs. Use for any work on its spec, assembler, compiler, safety rules, robot tests or AI support, even if the language is not named.
---

# IOL builder

**Language:** IOL · **Creator:** Yaser Ahmmed Ratul · **Country:** Bangladesh

Read `knowledge.md` for the technical facts and references.

## Aim
A small language that AI and humans can write, humans can read and check, and that runs robots safely. There is no deadline. A phase ends only when its gate passes.

## Fixed rules
1. People stay in control: every robot has a physical power cut-off, and programs get only the device permissions a person grants.
2. No feature exists to evade monitoring, shutdown or permissions.
3. Every byte must be explained; every tool must be rebuildable from the earlier tool.
4. Only `hex0` is hand-encoded. Python, C, and GNU tools may check results but are not required to build IOL; current Python tools are temporary scaffolding.
5. Keep source with every binary, with each instruction commented by address, meaning, and purpose.
6. Build in this order: `hex0` → `hex1` → `asm` → `iolc0` → `iolc`.
7. The spec comes before the code. If they disagree, fix one in the same commit.
8. Every feature has a passing test and a failing test (input that must be rejected).
9. Never claim something works until it has been run. Record the command and output.
10. Record SHA-256 fingerprints and list the trusted chip, firmware, emulator, and seed-creation tools.

## Work loop
State the goal, write the spec rule, write the tests, implement, run all tests, review, commit, update the log.

## Phases and gates
| Phase | Work | Gate (all must pass) |
|---|---|---|
| 0 Define | 10 example programs, grammar, types, error rules, list of non-goals | Every example can be parsed by hand with the grammar |
| 1 Prototype | Throwaway interpreter in a language you know | All examples run; 10 bad programs give clear errors |
| 2 Bootstrap | Hand-encoded `hex0` → `hex1` → `asm` → `iolc0` → `iolc` on the declared target/emulator | Each stage rebuilds from the previous one, passes valid/invalid tests, matches expected bytes, and has a recorded SHA-256; a clean rebuild reproduces every fingerprint |
| 3 Safety | Types, bounds checks, permissions, stack and time limits | Every unsafe test is rejected or stops safely |
| 4 Robot | ESP32-C3, distance sensor, motors | 100 obstacle trials with no collision; sensor unplugged and program crash both stop the motors |
| 5 Self-host | Verify the `iolc` self-hosting compiler | Rebuilding the compiler from its IOL source produces an identical binary |
| 6 AI | Manual for AI, tensors, a tiny model | AI writes 20 tasks from the manual alone; record pass rate; no unsafe program gets through |
| 7 Release | Docs, license, security policy, versions | A new person builds and runs it from the README only |

## Skills to learn, in order
| Skill | Proof you have it | Needed by |
|---|---|---|
| Git and GitHub | Commit, branch, undo a change | Phase 0 |
| Binary, hex, memory | Convert by hand, explain addresses | Phase 0 |
| Grammar and parsing | Write a recursive descent parser | Phase 1 |
| Testing and debugging | Find a bug with a small test and GDB | Phase 1 |
| RV32I assembly | Encode `addi` and a branch by hand | Phase 2 |
| Compilers | Explain tokens, syntax tree, registers, stack | Phase 2 |
| Types and safety | Reject a wrong program with a reason | Phase 3 |
| Electronics and embedded | Blink an LED, read a sensor, drive a motor | Phase 4 |
| Linear algebra and ML basics | Compute a matrix product and a gradient by hand | Phase 6 |

## How an AI assistant should help
Explain in simple English, make one small step at a time, show how to verify it, say when unsure, and do not add features outside the current phase.

## Project progress and verified knowledge

Last checked: 2026-12-31. Treat `LOG.md` as the detailed chronological record and update this snapshot when a phase gate changes.

| Phase | Status | Verified work |
|---|---|---|
| 0 Define | Gate passed as a draft | `spec/language-v0.md` has the grammar, types, error rules, non-goals, and ten examples with parse notes. |
| 1 Prototype | Gate passed for the current examples | `prototype/iol.py` runs all ten examples and rejects ten bad programs with line/column diagnostics. Device behavior is simulated; timed loops run one iteration. |
| 2 Bootstrap | In progress; `hex0` and `hex1` passed, `asm` reference checked | `hex1` is a 164-instruction annotated RV32I stage built through `hex0`, byte-matched against GNU reference output, run against 17 QEMU cases, and fingerprinted. `spec/asm-v0.md` defines production assembly; `bootstrap/asm_reference.py` is temporary checker scaffolding with 12 passing tests, and all eight supported encodings match a GNU fixture. The production `asm` binary and its QEMU gate remain open. |

Run the current test suite from the repository root with:

```powershell
python -m unittest discover -s tests -v
```

The current temporary-scaffolding suite and `hex1` reference tests pass. `hex1` builds with `bash tests/build_hex1_with_hex0.sh bootstrap/hex0.bin bootstrap/hex1.hex bootstrap/hex1.bin` under WSL Ubuntu's QEMU `virt` 10.2.1. `bash tests/run_hex1_qemu.sh bootstrap/hex1.bin` covers valid and invalid syntax plus exact/overflow limits. Both production stage fingerprints are recorded in `knowledge.md` and `LOG.md`.

## Implemented slices and their limits

- The temporary Python hex loader accepts two-digit hexadecimal byte tokens separated by whitespace. It preserves input order and validates the full input before writing output. It is not `hex0` or `hex1`.
- The assembler currently supports `addi`, `add`, `sub`, `beq`, `bne`, `blt`, `bge`, and `jal`. It uses two passes for labels, resolves branches and jumps relative to the instruction address, and emits little-endian bytes as hex text.
- The compiler calls the Phase 1 parser and type checker. It currently handles scalar `i32`/`bool` declarations, assignments, references to earlier locals, addition, subtraction, constant-folded arithmetic, and `if`/`else`/`while` with assignments to top-level locals. Assignments keep the local's register stable so loop conditions see each updated value. It puts the last top-level local value in `a0`. It has no spilling, nested declarations, arrays, device calls, startup, or executable image generation.
- The Phase 1 prototype models a failed distance reading as `distance.is_near() == true`, which takes the motor-stop branch. A runtime trap appends a simulated motor stop when the program has motor permission. Neither behavior accesses physical hardware.

## Problems found and fixes

- When assignments were first added, result emission assumed the last statement was a declaration and looked up the assignment's target as though it were a declaration tuple. Track the last result register as each declaration or assignment is lowered.
- Control-flow assignments must write back into each local's stable register. Allocating a new local register on every loop iteration would make the loop condition keep reading its original value.
- A test that expected `sub` to be unsupported became stale when `sub` was added to the assembler. Keep rejection tests pointed at a mnemonic that remains unsupported, such as `mul` in the RV32I base-only assembler.
- For encoding tests, compare complete little-endian byte sequences. For example, `addi x5, zero, 14` encodes as `0x00E00293`, bytes `93 02 E0 00`.
- Keep toolchain checks separate from self-authored encoding tests. Known sample encodings passing does not establish GNU assembler equivalence or QEMU execution.
- The earlier Phase 2 plan skipped `hex0` and `hex1` and treated the Python utilities as bootstrap stages. Keep them only as checkers/scaffolding and build the production chain in the order required by `RULES.md`.
- QEMU package names differ: `qemu-system-misc` did not install a RISC-V executable. On this WSL Ubuntu distro, the package that supplies `qemu-system-riscv32` is `qemu-system-riscv`.
- The QEMU SiFive test finisher's failure value must include the desired exit status in its upper 16 bits: writing `0x3333` exits with status 0, while `0x00013333` requests status 1. Confirmed with the malformed-input QEMU cases; keep the encoding in sync with `spec/hex0-v0.md`.
