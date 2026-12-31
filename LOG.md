# IOL work log

## 2026-12-31 — Phase 0 language draft

- Goal: define a small first-pass grammar, types, error rules, non-goals, and ten hand-parseable examples before implementation.
- Spec: `spec/language-v0.md`.
- Review: each example has a parse note tied to the grammar. The Phase 0 gate is a manual grammar check; there is no parser or automated test suite yet, so no executable test command applies.
- Status: draft complete; open decisions are listed at the end of the spec.

## 2026-12-31 — Phase 1 interpreter start

- Goal: execute all ten Phase 0 examples and reject ten invalid programs with located diagnostics.
- Implementation: `prototype/iol.py`; usage and simulation limits: `prototype/README.md`.
- Tests: `tests/test_iol.py` covers the ten examples, ten rejected programs, sensor fail-safe behavior, and bounds-trap motor stopping.
- Command: `python -m unittest discover -s tests -v`
- Output: 5 tests passed (`Ran 5 tests in 0.004s`, `OK`); `git diff --check` produced no output and exited successfully.
- Status: initial Phase 1 gate passes for the current example set; continue reviewing grammar edge cases before treating the prototype as complete.

## 2026-12-31 — Phase 2 hex loader

- Goal: establish the first byte-producing bootstrap utility with a strict, reviewable text format.
- Rule: `spec/hex-loader-v0.md` defines two-digit whitespace-separated byte tokens, exact byte order, and validation before output replacement.
- Implementation: `bootstrap/hex_loader.py`; command usage is in the spec.
- Tests: `tests/test_hex_loader.py` covers exact sample bytes, whitespace/case, empty input, malformed tokens, output preservation, and the CLI.
- Command: `python -m unittest discover -s tests -v`
- Output: 13 tests passed (`Ran 13 tests in 0.032s`, `OK`); the CLI test printed `Wrote 4 byte(s)`. `git diff --check` produced no output and exited successfully.
- Toolchain check: `qemu-system-riscv32`, `riscv64-unknown-elf-as`, `riscv32-unknown-elf-as`, and `llvm-mc` were not found on PATH. The assembler/QEMU comparison gate remains ahead.
- Status: hex-loader substep complete; Phase 2 continues with the RV32I assembler.

## 2026-12-31 — Phase 2 RV32I assembler

- Goal: add a two-pass assembler subset that resolves labels and produces the byte order expected by the hex loader.
- Rule: `spec/rv32i-assembler-v0.md` defines `addi`, `add`, `beq`, and `jal`, their ranges, label behavior, and hex-text output.
- Implementation: `bootstrap/assembler.py`.
- Tests: `tests/test_assembler.py` checks the three RISC-V words in the knowledge base, forward and backward labels, negative immediates, rejected inputs, and assembler-to-loader integration.
- Command: `python -m unittest discover -s tests -v`
- Output: 25 tests passed (`Ran 25 tests in 0.040s`, `OK`); the integration test printed `Assembled 1 instruction(s), 4 byte(s)` and `Wrote 4 byte(s)`. `git diff --check` produced no output and exited successfully.
- Status: subset implementation and known-sample encoding checks pass. GNU assembler byte-for-byte comparison and QEMU execution remain unverified because those tools are not installed; Phase 2 is not complete.

## 2026-12-31 — Phase 2 compiler slice

- Goal: lower typed scalar IOL programs into the implemented RV32I assembler subset.
- Rule: `spec/compiler-v0.md` defines a first slice of `i32` declarations, earlier-local references, addition, and constant folding.
- Implementation: `bootstrap/compiler.py`; output is assembly text for the assembler.
- Tests: `tests/test_compiler.py` checks constant and variable addition, empty programs, type rejection, unsupported constructs, and compiler-to-assembler integration.
- Command: `python -m unittest discover -s tests -v`
- Output: 33 tests passed (`Ran 33 tests in 0.032s`, `OK`); `git diff --check` produced no output and exited successfully.
- Status: the compiler slice passes its tests. It does not compile the full Phase 0 examples or produce a runnable QEMU image; control flow, arrays, devices, startup, and QEMU execution remain ahead.

## 2026-12-31 — Phase 2 mutable scalar slice

- Goal: extend straight-line code generation with mutable `i32` assignment and dynamic subtraction.
- Rules: the assembler adds RV32I `sub`; the compiler supports top-level assignments and non-constant subtraction in `spec/rv32i-assembler-v0.md` and `spec/compiler-v0.md`.
- Tests: assembler encoding and compiler output tests cover `sub`, assignment, subtraction, and type rejection.
- Command: `python -m unittest discover -s tests -v`
- Output: 36 tests passed (`Ran 36 tests in 0.033s`, `OK`); `git diff --check` produced no output and exited successfully.
- Status: this compiler slice passes. Control flow, arrays, devices, and runnable QEMU output remain ahead.

## 2026-12-31 — Skill progress and troubleshooting notes

- Goal: make `SKILL.md` reflect completed phases, current Phase 2 limits, verified commands, and fixes from implementation/test failures.
- Updated `SKILL.md` with the Phase 0/1 status, Phase 2 status, current supported instruction/compiler slices, toolchain verification limits, and solutions for the result-register and stale-test issues.
- Verification: documentation-only change; `git diff --check` passed. No source tests were rerun.

## 2026-12-31 — Phase 2 control-flow compiler slice

- Goal: lower scalar `if`/`else` and `while` statements with assignments to existing top-level locals.
- Rules: `spec/compiler-v0.md` documents boolean and comparison conditions, branch assignments, and the current nested-declaration limit. `spec/rv32i-assembler-v0.md` adds `bne`, `blt`, and `bge`.
- Implementation: `bootstrap/compiler.py` emits labels and conditional branches; assignments write back to stable local registers so loops can re-check updated values.
- Tests: `tests/test_assembler.py` checks the new branch encodings; `tests/test_compiler.py` checks if/else, while back-edges, all six comparison operators, and rejected branch-local declarations.
- Command: `python -m unittest discover -s tests -v`
- Output: 41 tests passed (`Ran 41 tests in 0.034s`, `OK`); `git diff --check` produced no output and exited successfully.
- Status: compiler control-flow slice passes. Phase 2 still needs full example coverage, GNU assembler comparison, and QEMU execution.

## 2026-12-31 — Align project guidance with RULES.md

- Goal: resolve the conflict between the previous Phase 2 plan and the repository bootstrap rules.
- Authority: `RULES.md` defines the production sequence `hex0` → `hex1` → `asm` → `iolc0` → `iolc`, requires a hand-encoded `hex0`, annotated source for every binary, rebuild fingerprints, and a trust list.
- Changes: updated `SKILL.md` and `knowledge.md` to use that sequence; marked the Python loader, assembler, compiler, and interpreter as temporary scaffolding; added production binary source-record requirements to the assembler/compiler specs; recorded missing seed/toolchain trust facts.
- Clarification: earlier log entries describe tested Python utilities, not production bootstrap stages. The production bootstrap chain has not started.
- Commit checklist: code/bytes N/A (documentation only); rebuild N/A (no tool changed); valid/invalid tests N/A (no executable behavior changed); spec and log updated. `git diff --check` is the applicable documentation check.

## 2026-12-31 — README and repository branding

- Goal: use the creator-provided IOL monogram to brand the repository README with a clear project banner.
- Changes: copied the original logo into `assets/`, created a transparent mark and a 1600 × 520 dark/cyan banner, and wrote `README.md` with the bootstrap status and repository map. `assets/README.md` records the image source and composition.
- Review: visually inspected the banner and confirmed it renders as 1600 × 520. README links use repository-relative asset paths.
- Commit checklist: no IOL code or bootstrap bytes changed; image assets are explained in `assets/README.md`; rebuilding IOL is not affected; source tests are N/A for this documentation/artwork-only change.

## 2026-12-31 — Hand-encoded `hex0` seed

- Goal: create and verify the first production bootstrap stage, following `RULES.md` and `spec/hex0-v0.md`.
- Source and bytes: `bootstrap/hex0.s` contains 43 RV32I instructions, each with its address, meaning, and purpose. `bootstrap/hex0.hex` is the manually entered little-endian byte listing; `bootstrap/hex0.bin` is the 172-byte seed. `xxd -r -p bootstrap/hex0.hex bootstrap/hex0.bin` materializes the listing. The committed bytes were entered manually; `xxd` was used only to materialize the seed listing.
- Reference check: in WSL Ubuntu, GNU binutils `riscv64-unknown-elf` 2.45.50.20251209-1ubuntu1+7build1 assembled/objcopied a temporary reference. `cmp bootstrap/hex0.bin .qemu-check/hex0-reference.bin` exited 0. The checker reference is ignored and is not a production dependency.
- Emulator: WSL Ubuntu 26.04, QEMU `qemu-system-riscv32` 10.2.1 (`1:10.2.1+ds-1ubuntu3.4`), `-machine virt -m 128M -bios none`, raw loader at `0x80000000`, UART on stdio. No firmware or physical chip is used.
- Tests: `wsl -d Ubuntu -- bash /mnt/d/IOL/tests/run_hex0_qemu.sh /mnt/d/IOL/bootstrap/hex0.bin` printed `valid: exit=0 output=13055000`, `empty: exit=0 output=`, `lowercase: exit=1 output=`, `odd_nibble: exit=1 output=`, and `invalid_after_byte: exit=1 output=13`.
- Correction during testing: QEMU finisher write `0x3333` returned status 0. The invalid path now writes `0x00013333`, and malformed-input cases return status 1. The spec records this value.
- Input limit: UART has no end-of-file signal. If LF never arrives, `hex0` waits for more bytes; it cannot identify a disconnected sender without a timeout or framing change. The spec states this explicitly.
- Fingerprint: `sha256sum bootstrap/hex0.bin` → `5b44d009a348c181cc8daffa9040d47c5cb664e13c7afee0a47eecb8390bed12`.
- Trust/tools: seed target is RV32I in QEMU `virt`; no firmware/chip. `xxd` 2025-11-26 was used to materialize the manually written listing. GNU binutils is a checker only. Exact tool and environment details are in `knowledge.md`.
- Commit checklist: byte explanations and annotated source present; rebuild from prior stage is N/A because this is the first seed, and the recorded listing can be re-materialized; valid and invalid QEMU tests pass; spec and log updated. `hex1` may start after this seed commit.

## 2026-12-31 — Specify `hex1` input contract

- Goal: define the next bootstrap stage before implementation, following the spec-first rule.
- Contract: `spec/hex1-v0.md` defines a UART byte-source reader with hex tokens, whitespace, comments, `.end` termination, fixed input/output limits, all-or-nothing output, and QEMU success/failure behavior.
- Scope decision: `hex1` converts readable byte listings; RV32I mnemonic assembly remains the following `asm` stage. This keeps the bootstrap boundary explicit.
- Verification: documentation-only change; no executable behavior changed, so runtime tests and binary fingerprints are not applicable. `git diff --check` is the applicable repository check.
- Status: contract specified; `hex1` implementation and its valid/invalid QEMU gate remain pending.

## 2026-12-31 — Add a `hex1` reference checker

- Goal: exercise the `hex1` text contract before implementing it in RV32I.
- Implementation: `bootstrap/hex1_reference.py` is explicitly temporary reference scaffolding. It decodes bytes, enforces source/output limits, and reports an unterminated source as incomplete. It is not a production stage and is not used to build one.
- Tests: `tests/test_hex1_reference.py` covers valid syntax, comments, whitespace, CRLF, both exact limits, overflow, malformed tokens, controls, terminator rules, and missing terminator.
- Command: `python -m unittest tests.test_hex1_reference -v`
- Output: 12 tests passed (`Ran 12 tests in 0.069s`, `OK`); `git diff --check` passed.
- Status: reference semantics are checked. Production `hex1.s`/`.bin`, build through `hex0`, GNU byte comparison, QEMU stage tests, and fingerprint remain pending; do not advance to `asm`.

## 2026-12-31 — Build and verify production `hex1`

- Goal: implement the specified readable-byte parser as the next production RV32I stage.
- Source and build input: `bootstrap/hex1.s` contains 164 instructions, each annotated with final address, meaning, and purpose. `bootstrap/hex1.hex` is the one-line uppercase byte stream accepted by `hex0`. `bootstrap/hex1.bin` is 656 bytes.
- Build-input provenance: the initial `hex1.hex` stream was exported from the temporary GNU assembler reference with `xxd -p -c 4096 -u`. The committed production rebuild command consumes this tracked stream through `hex0`; it does not run GNU tools or Python.
- Predecessor build: `bash tests/build_hex1_with_hex0.sh bootstrap/hex0.bin bootstrap/hex1.hex .qemu-check/hex1-rebuilt.bin`; `cmp bootstrap/hex1.bin .qemu-check/hex1-rebuilt.bin` exited 0. This rebuild uses QEMU to run `hex0`; no GNU assembler or Python builder is needed.
- Reference check: GNU binutils `riscv64-unknown-elf` 2.45.50.20251209-1ubuntu1+7build1 assembled `hex1.s` to a temporary reference. `cmp` against `hex1.bin` exited 0.
- QEMU tests: `bash tests/run_hex1_qemu.sh bootstrap/hex1.bin` passed 17 cases: uppercase, lowercase, whitespace/comments, CRLF, empty input, malformed token widths, non-hex, adjacent tokens, punctuation, control bytes, late invalid input with no partial output, missing-terminator timeout, exact and overflowing output limits, and exact and overflowing source limits.
- Reference tests: `python -m unittest tests.test_hex1_reference -v` passed 13 tests. `python -m unittest discover -s tests -v` passed 54 tests (`Ran 54 tests in 0.048s`, `OK`). `git diff --check` passed.
- Fingerprint: `sha256sum bootstrap/hex1.bin` → `5dc066ae1425e9cb91b5e1bea33113a68f9aa6b5989991becf30b3a74c55ad95`.
- Fixes found: direct output-loop testing caught LF falling through the tab-only control check; LF now branches to line handling before other control validation. The first overflow fixture accidentally placed its extra byte after `.end`; it now places it before the terminator. The source limit counts leading spaces before `.end`.
- Commit checklist: code and bytes are explained; `hex1` rebuilds from `hex0` and matches GNU reference bytes; valid/invalid QEMU cases pass; spec and log reflect the verified stage. `asm` is the next stage.

## 2026-12-31 — Specify production `asm`

- Goal: define the third production bootstrap stage before implementation.
- Authority: `RULES.md` requires `hex0` → `hex1` → `asm` → `iolc0` → `iolc`. `spec/rv32i-assembler-v0.md` is explicitly the temporary Python scaffold contract, so it remains a checker reference.
- Contract: `spec/asm-v0.md` specifies the production UART interface, `.end` framing, source/label limits, two-pass resolution, the existing eight-instruction RV32I subset, output buffering, error behavior, and predecessor build/proof gates.
- Verification: documentation-only change; executable tests and binary fingerprints are not applicable. `git diff --check` is the applicable check.
- Status: production contract specified; `asm.s`/`.bin`, build through `hex1`, GNU byte comparison, QEMU cases, and fingerprint remain pending.

## 2026-12-31 — Add production `asm` reference checks

- Goal: validate the stream framing, instruction limits, label limits, and existing RV32I encoding contract before implementing the production stage.
- Implementation: `bootstrap/asm_reference.py` is temporary checker scaffolding. It validates the `.end` UART stream and delegates instruction encoding to `bootstrap/assembler.py`; it is not used to build a production binary.
- Tests: `tests/test_asm_reference.py` covers all eight supported instructions, forward/backward labels, little-endian output, comments/CRLF, malformed instructions and labels, controls, missing terminator, and exact/overflowing source/instruction/label limits.
- Command: `python -m unittest tests.test_asm_reference -v`
- Output: 12 tests passed (`Ran 12 tests in 0.038s`, `OK`); `git diff --check` passed.
- Status: contract reference checks pass. The production `asm.s`/`.bin`, predecessor build through `hex1`, QEMU tests, GNU byte comparison, and SHA-256 remain pending.

## 2026-12-31 — Add GNU assembler encoding oracle

- Goal: make an independent byte oracle for all eight instruction forms and forward/backward label relocations.
- Fixture: `tests/fixtures/asm-encoding-reference.s` includes `addi` positive/minimum immediates, `add`, `sub`, each branch mnemonic with both label directions, and `jal` to a forward label.
- Command: `bash tests/check_asm_gnu_reference.sh` under WSL Ubuntu using GNU binutils 2.45.50.20251209-1ubuntu1+7build1.
- Output: GNU `as`/`ld`/`objcopy` reference matched `bootstrap/assembler.py` output byte for byte (40 bytes). GNU ld printed its expected no-entry-symbol warning because the fixture is a raw encoding test, not a runnable program.
- Additional check: `python -m unittest tests.test_asm_reference -v` passed 12 tests; `git diff --check` passed.
- Scope: this validates the temporary reference and fixture only. It does not pass the production `asm` stage gate; `asm.s`/`.bin` and QEMU tests remain pending.
