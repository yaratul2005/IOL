    .option norvc
    .section .text
    .globl _start
_start:
    # 0x80000000: lui t0, 0x10000 -- form UART base 0x10000000 for byte input/output.
    lui t0, 0x10000
    # 0x80000004: addi t2, zero, 0 -- start expecting the high nibble of a byte.
    addi t2, zero, 0
rx_wait:
    # 0x80000008: lbu t1, 5(t0) -- read UART line status to poll for input.
    lbu t1, 5(t0)
    # 0x8000000c: andi t1, t1, 1 -- keep the UART data-ready bit.
    andi t1, t1, 1
    # 0x80000010: beq t1, zero, rx_wait -- wait until an input byte is ready.
    beq t1, zero, rx_wait
    # 0x80000014: lbu t1, 0(t0) -- read the next ASCII input character.
    lbu t1, 0(t0)
    # 0x80000018: addi t5, zero, 10 -- load LF to detect the end of the input line.
    addi t5, zero, 10
    # 0x8000001c: beq t1, t5, end_line -- finish only on the required LF byte.
    beq t1, t5, end_line
    # 0x80000020: addi t5, zero, 48 -- load ASCII '0' for decimal digit checking.
    addi t5, zero, 48
    # 0x80000024: blt t1, t5, check_alpha -- characters below '0' are not decimal digits.
    blt t1, t5, check_alpha
    # 0x80000028: addi t5, zero, 58 -- load the exclusive upper bound after ASCII '9'.
    addi t5, zero, 58
    # 0x8000002c: blt t1, t5, digit -- characters '0' through '9' are valid digits.
    blt t1, t5, digit
check_alpha:
    # 0x80000030: addi t5, zero, 65 -- load ASCII 'A' for uppercase hex checking.
    addi t5, zero, 65
    # 0x80000034: blt t1, t5, fail -- reject characters below uppercase 'A'.
    blt t1, t5, fail
    # 0x80000038: addi t5, zero, 71 -- load the exclusive upper bound after 'F'.
    addi t5, zero, 71
    # 0x8000003c: blt t1, t5, alpha -- accept uppercase characters 'A' through 'F'.
    blt t1, t5, alpha
    # 0x80000040: jal zero, fail -- reject unsupported input characters.
    jal zero, fail
digit:
    # 0x80000044: addi t1, t1, -48 -- convert ASCII '0' through '9' to a nibble.
    addi t1, t1, -48
    # 0x80000048: jal zero, have_nibble -- share nibble packing logic with A through F.
    jal zero, have_nibble
alpha:
    # 0x8000004c: addi t1, t1, -55 -- convert ASCII 'A' through 'F' to nibbles 10 through 15.
    addi t1, t1, -55
have_nibble:
    # 0x80000050: beq t2, zero, save_hi -- save the first nibble when no high nibble is pending.
    beq t2, zero, save_hi
    # 0x80000054: slli t3, t3, 4 -- move the saved high nibble into the upper half of a byte.
    slli t3, t3, 4
    # 0x80000058: or t3, t3, t1 -- combine the current low nibble into the output byte.
    or t3, t3, t1
tx_wait:
    # 0x8000005c: lbu t4, 5(t0) -- read UART line status before transmitting a byte.
    lbu t4, 5(t0)
    # 0x80000060: andi t4, t4, 32 -- keep the UART transmit-ready bit.
    andi t4, t4, 32
    # 0x80000064: beq t4, zero, tx_wait -- wait until the UART can transmit.
    beq t4, zero, tx_wait
    # 0x80000068: sb t3, 0(t0) -- transmit the decoded byte through the UART.
    sb t3, 0(t0)
    # 0x8000006c: addi t2, zero, 0 -- clear nibble state after a complete byte.
    addi t2, zero, 0
    # 0x80000070: jal zero, rx_wait -- read the next input character.
    jal zero, rx_wait
save_hi:
    # 0x80000074: addi t3, t1, 0 -- save the first nibble for the next character.
    addi t3, t1, 0
    # 0x80000078: addi t2, zero, 1 -- mark that the high nibble is pending.
    addi t2, zero, 1
    # 0x8000007c: jal zero, rx_wait -- read the low nibble.
    jal zero, rx_wait
end_line:
    # 0x80000080: bne t2, zero, fail -- reject LF if a byte has only one nibble.
    bne t2, zero, fail
    # 0x80000084: lui t6, 0x100 -- form QEMU test finisher address 0x00100000.
    lui t6, 0x100
    # 0x80000088: lui t5, 0x5 -- form upper part of QEMU success value 0x5555.
    lui t5, 0x5
    # 0x8000008c: addi t5, t5, 0x555 -- complete QEMU success value 0x5555.
    addi t5, t5, 0x555
    # 0x80000090: sw t5, 0(t6) -- exit QEMU successfully after a valid input line.
    sw t5, 0(t6)
halt:
    # 0x80000094: jal zero, halt -- stay stopped if the finisher does not exit QEMU.
    jal zero, halt
fail:
    # 0x80000098: lui t6, 0x100 -- form QEMU test finisher address 0x00100000.
    lui t6, 0x100
    # 0x8000009c: lui t5, 0x13 -- form upper part of QEMU failure value 0x00013333.
    lui t5, 0x13
    # 0x800000a0: addi t5, t5, 0x333 -- request QEMU failure exit status 1.
    addi t5, t5, 0x333
    # 0x800000a4: sw t5, 0(t6) -- signal invalid input to the QEMU test finisher.
    sw t5, 0(t6)
error_halt:
    # 0x800000a8: jal zero, error_halt -- stay stopped if the finisher does not exit QEMU.
    jal zero, error_halt
