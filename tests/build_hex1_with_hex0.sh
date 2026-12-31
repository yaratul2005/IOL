#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 3 ]]; then
    echo "usage: bash tests/build_hex1_with_hex0.sh bootstrap/hex0.bin bootstrap/hex1.hex output.bin" >&2
    exit 2
fi

hex0_bin=$(realpath "$1")
hex1_hex=$(realpath "$2")
output_bin=$3

timeout 10s qemu-system-riscv32 \
    -machine virt -m 128M -bios none \
    -device "loader,file=$hex0_bin,addr=0x80000000,cpu-num=0" \
    -display none -serial stdio -monitor none -no-reboot \
    <"$hex1_hex" >"$output_bin"
