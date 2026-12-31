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
