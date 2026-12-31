#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd "$(dirname "$0")/.." && pwd)
cd "$repo_root"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT

riscv64-unknown-elf-as -march=rv32i -mabi=ilp32 \
    -o "$scratch/reference.o" "$repo_root/tests/fixtures/asm-encoding-reference.s"
riscv64-unknown-elf-ld -m elf32lriscv -Ttext=0 \
    -o "$scratch/reference.elf" "$scratch/reference.o"
riscv64-unknown-elf-objcopy -O binary \
    "$scratch/reference.elf" "$scratch/reference.bin"

python3 -c 'from pathlib import Path; from bootstrap.assembler import assemble; root=Path("."); src=(root/"tests/fixtures/asm-encoding-reference.s").read_text(encoding="ascii"); (Path(__import__("sys").argv[1])).write_bytes(assemble(src))' \
    "$scratch/python.bin"
cmp "$scratch/reference.bin" "$scratch/python.bin"
echo "GNU reference matches the temporary Python assembler ($(wc -c < "$scratch/python.bin") bytes)."
