    .option norvc
    .section .text
    .globl _start
_start:
    # 0x80000000: lui t0, 0x100 -- form 0x00100000; select the QEMU virt test finisher.
    lui t0, 0x100
    # 0x80000004: lui t1, 0x5 -- form the upper part of success value 0x5555.
    lui t1, 0x5
    # 0x80000008: addi t1, t1, 0x555 -- complete success value 0x5555.
    addi t1, t1, 0x555
    # 0x8000000c: sw t1, 0(t0) -- ask QEMU to exit successfully and prove guest execution.
    sw t1, 0(t0)
