start:
    addi a0, zero, 5
    addi a1, zero, -2048
    add a0, a0, a1
    sub a2, a0, a1
    beq a0, a1, forward
    bne a0, a1, start
    blt a1, a0, forward
back:
    bge a0, a1, back
    jal ra, forward
forward:
    addi x0, x0, 0
