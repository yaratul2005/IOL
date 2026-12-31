#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 1 ]]; then
    echo "usage: bash tests/run_hex0_qemu.sh bootstrap/hex0.bin" >&2
    exit 2
fi

hex0_bin=$(realpath "$1")
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT

run_case() {
    local name=$1
    local input=$2
    local expected_status=$3
    local expected_hex=$4
    local output="$scratch/$name.bin"

    set +e
    printf '%s' "$input" | timeout 10s qemu-system-riscv32 \
        -machine virt -m 128M -bios none \
        -device "loader,file=$hex0_bin,addr=0x80000000,cpu-num=0" \
        -display none -serial stdio -monitor none -no-reboot >"$output"
    local actual_status=${PIPESTATUS[1]}
    set -e

    if [[ $actual_status != "$expected_status" ]]; then
        echo "$name: expected exit $expected_status, got $actual_status" >&2
        return 1
    fi
    local actual_hex
    actual_hex=$(xxd -p "$output" | tr -d '\n')
    if [[ $actual_hex != "$expected_hex" ]]; then
        echo "$name: expected output $expected_hex, got $actual_hex" >&2
        return 1
    fi
    echo "$name: exit=$actual_status output=$actual_hex"
}

run_case valid $'13055000\n' 0 13055000
run_case empty $'\n' 0 ""
run_case lowercase $'a0\n' 1 ""
run_case odd_nibble $'A\n' 1 ""
run_case invalid_after_byte $'13G0\n' 1 13
