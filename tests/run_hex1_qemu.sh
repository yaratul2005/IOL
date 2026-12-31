#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 1 ]]; then
    echo "usage: bash tests/run_hex1_qemu.sh bootstrap/hex1.bin" >&2
    exit 2
fi

hex1_bin=$(realpath "$1")
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT

run_case() {
    local name=$1
    local input=$2
    local expected_status=$3
    local expected_hex=$4
    local output="$scratch/$name.out"

    set +e
    cat "$input" | timeout 10s qemu-system-riscv32 \
        -machine virt -m 128M -bios none \
        -device "loader,file=$hex1_bin,addr=0x80000000,cpu-num=0" \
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
    echo "$name: exit=$actual_status output_bytes=$((${#actual_hex} / 2))"
}

printf '13 05 50 00\n.end\n' >"$scratch/uppercase.in"
printf 'a0 0f\n.end\n' >"$scratch/lowercase.in"
printf '\t13 05  # comment\n\n50 00\n.end\r\n' >"$scratch/whitespace_comment.in"
printf '13 05\r\n.end\r\n' >"$scratch/crlf.in"
printf '.end\n' >"$scratch/empty.in"
printf 'A\n.end\n' >"$scratch/one_digit.in"
printf '123\n.end\n' >"$scratch/three_digits.in"
printf 'GG\n.end\n' >"$scratch/non_hex.in"
printf '1305\n.end\n' >"$scratch/adjacent.in"
printf '13!\n.end\n' >"$scratch/punctuation.in"
printf '13\001\n.end\n' >"$scratch/control.in"
printf '13 05\nGG\n.end\n' >"$scratch/late_invalid.in"
printf '13 05\n' >"$scratch/missing_end.in"

for ((i = 0; i < 4096; i++)); do printf '00 '; done >"$scratch/output_limit.in"
printf '\n.end\n' >>"$scratch/output_limit.in"
for ((i = 0; i < 4097; i++)); do printf '00 '; done >"$scratch/output_overflow.in"
printf '\n.end\n' >>"$scratch/output_overflow.in"

printf '#' >"$scratch/source_limit.in"
head -c 16381 /dev/zero | tr '\0' 'a' >>"$scratch/source_limit.in"
printf '\n .end\n' >>"$scratch/source_limit.in"
printf '#' >"$scratch/source_overflow.in"
head -c 16382 /dev/zero | tr '\0' 'a' >>"$scratch/source_overflow.in"
printf '\n .end\n' >>"$scratch/source_overflow.in"

run_case uppercase "$scratch/uppercase.in" 0 13055000
run_case lowercase "$scratch/lowercase.in" 0 a00f
run_case whitespace_comment "$scratch/whitespace_comment.in" 0 13055000
run_case crlf "$scratch/crlf.in" 0 1305
run_case empty "$scratch/empty.in" 0 ""
run_case one_digit "$scratch/one_digit.in" 1 ""
run_case three_digits "$scratch/three_digits.in" 1 ""
run_case non_hex "$scratch/non_hex.in" 1 ""
run_case adjacent "$scratch/adjacent.in" 1 ""
run_case punctuation "$scratch/punctuation.in" 1 ""
run_case control "$scratch/control.in" 1 ""
run_case late_invalid "$scratch/late_invalid.in" 1 ""
run_case missing_end "$scratch/missing_end.in" 124 ""
run_case output_limit "$scratch/output_limit.in" 0 "$(head -c 4096 /dev/zero | xxd -p | tr -d '\n')"
run_case output_overflow "$scratch/output_overflow.in" 1 ""
run_case source_limit "$scratch/source_limit.in" 0 ""
run_case source_overflow "$scratch/source_overflow.in" 1 ""
