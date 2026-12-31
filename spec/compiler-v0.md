# IOL to RV32I compiler specification, draft 0

This document describes a temporary Python compiler scaffold that lowers a deliberately small pure subset of IOL into the RV32I assembly subset in `rv32i-assembler-v0.md`. It is not the production `iolc0` or `iolc` stage and must not be required to build them.

## Supported IOL subset

- A program has no device permissions and contains top-level `i32` or `bool` declarations, assignments to those locals, and `if`/`else` or `while` blocks. Branch and loop blocks may contain assignments and nested control-flow statements, but not declarations.
- Expressions may use integer literals, earlier local names, unary negation, and the arithmetic operators in the IOL draft.
- Any expression made entirely from integer literals is constant-folded using signed `i32` semantics. A folded result must fit an `addi` immediate (-2048 through 2047).
- A non-constant expression may use `+` and `-` over supported operands. Other non-constant operators are rejected until the target lowering supports them.
- `if` and `while` conditions support boolean literals, boolean locals, unary `!` of a supported boolean condition, and comparisons between supported `i32` operands. Comparisons lower directly to branches.
- Local values and expression temporaries use a fixed set of caller-saved or temporary registers. More values than the available registers are rejected; there is no spilling in this draft.
- Assignments inside control-flow blocks update the same register assigned to their top-level local, so branch paths share the variable location.
- The final top-level local value is placed in `a0`. An empty block produces zero in `a0`.

## Output

The compiler emits assembly text. Pass it to the RV32I assembler, then to the hex loader. The emitted sequence is not yet a QEMU program: startup, exit, and ELF/linker support are later Phase 2 work.

For each production binary, keep a companion listing with an address, meaning, and purpose comment on every instruction, and record its SHA-256. The temporary Python compiler does not yet emit or validate this production record.

```text
python -m bootstrap.compiler INPUT.iol OUTPUT.s
python -m bootstrap.assembler OUTPUT.s OUTPUT.hex
python -m bootstrap.hex_loader OUTPUT.hex OUTPUT.bin
```

Unsupported statements or expressions must fail with a source line and a clear message. The compiler must type-check source with the Phase 1 checker before lowering it.
