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
3. The spec comes before the code. If they disagree, fix one in the same commit.
4. Every feature has a passing test and a failing test (input that must be rejected).
5. Never claim something works until it has been run. Record the command and output.

## Work loop
State the goal, write the spec rule, write the tests, implement, run all tests, review, commit, update the log.

## Phases and gates
| Phase | Work | Gate (all must pass) |
|---|---|---|
| 0 Define | 10 example programs, grammar, types, error rules, list of non-goals | Every example can be parsed by hand with the grammar |
| 1 Prototype | Throwaway interpreter in a language you know | All examples run; 10 bad programs give clear errors |
| 2 Bootstrap | Hex loader, assembler, small compiler, in QEMU | Output matches the GNU assembler byte for byte; examples run |
| 3 Safety | Types, bounds checks, permissions, stack and time limits | Every unsafe test is rejected or stops safely |
| 4 Robot | ESP32-C3, distance sensor, motors | 100 obstacle trials with no collision; sensor unplugged and program crash both stop the motors |
| 5 Self-host | Compiler written in IOL | Stage 2 and stage 3 binaries are identical |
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
