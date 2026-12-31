    .option norvc
    .section .text
    .globl _start
_start:
    # 0x80000000: lui s0, 0x10000 -- form the QEMU virt UART base for serial input and output.
    lui s0, 0x10000
    # 0x80000004: lui s1, 0x80010 -- point at the reserved RAM buffer at 0x80010000.
    lui s1, 0x80010
    # 0x80000008: addi s9, zero, 0 -- initialize the number of decoded bytes buffered.
    addi s9, zero, 0
    # 0x8000000c: addi s3, zero, 0 -- initialize the number of source bytes before .end.
    addi s3, zero, 0
    # 0x80000010: addi s4, zero, 0 -- expect the first hex digit of a byte token.
    addi s4, zero, 0
    # 0x80000014: addi s5, zero, 0 -- start outside a comment.
    addi s5, zero, 0
    # 0x80000018: addi s6, zero, 1 -- mark the beginning of the first source line.
    addi s6, zero, 1
    # 0x8000001c: addi s7, zero, 0 -- start outside the .end terminator parser.
    addi s7, zero, 0
    # 0x80000020: addi s8, zero, 0 -- mark that no CR is awaiting LF.
    addi s8, zero, 0
rx_wait:
    # 0x80000024: lbu t0, 5(s0) -- read UART status to poll for serial input.
    lbu t0, 5(s0)
    # 0x80000028: andi t0, t0, 1 -- isolate the UART receive-ready bit.
    andi t0, t0, 1
    # 0x8000002c: beq t0, zero, rx_wait -- wait until a source byte is available.
    beq t0, zero, rx_wait
    # 0x80000030: lbu t0, 0(s0) -- read one source byte from the UART.
    lbu t0, 0(s0)
    # 0x80000034: bne s8, zero, after_cr -- require LF after a received CR.
    bne s8, zero, after_cr
    # 0x80000038: addi t1, zero, 13 -- load ASCII CR to recognize CRLF input.
    addi t1, zero, 13
    # 0x8000003c: beq t0, t1, got_cr -- route CR through the CRLF check.
    beq t0, t1, got_cr
    # 0x80000040: jal zero, no_cr -- continue ordinary parsing when the byte is not CR.
    jal zero, no_cr
after_cr:
    # 0x80000044: addi t1, zero, 10 -- load LF to verify the byte after CR.
    addi t1, zero, 10
    # 0x80000048: bne t0, t1, fail -- reject CR not immediately followed by LF.
    bne t0, t1, fail
    # 0x8000004c: addi s8, zero, 0 -- clear the pending CR state before line handling.
    addi s8, zero, 0
    # 0x80000050: jal zero, line_end -- finish the CRLF line exactly as an LF line.
    jal zero, line_end
got_cr:
    # 0x80000054: addi t1, zero, 1 -- record that LF must immediately follow this CR.
    addi t1, zero, 1
    # 0x80000058: addi s8, t1, 0 -- store the pending CR state.
    addi s8, t1, 0
    # 0x8000005c: bne s7, zero, cr_in_terminator -- allow CR only after .end text.
    bne s7, zero, cr_in_terminator
    # 0x80000060: beq s5, zero, cr_not_comment -- inspect token state outside comments.
    beq s5, zero, cr_not_comment
    # 0x80000064: jal zero, count_source -- CR ends a comment line; count it as source.
    jal zero, count_source
cr_not_comment:
    # 0x80000068: addi t1, zero, 1 -- load the incomplete-token state value.
    addi t1, zero, 1
    # 0x8000006c: beq s4, t1, fail -- reject CR after only one hex digit.
    beq s4, t1, fail
    # 0x80000070: addi s4, zero, 0 -- reset the byte-token separator state.
    addi s4, zero, 0
    # 0x80000074: jal zero, count_source -- count the accepted CR source byte.
    jal zero, count_source
cr_in_terminator:
    # 0x80000078: addi t1, zero, 4 -- require the complete .end word before CR.
    addi t1, zero, 4
    # 0x8000007c: bne s7, t1, fail -- reject CR inside an incomplete terminator.
    bne s7, t1, fail
    # 0x80000080: jal zero, rx_wait -- wait for the required LF after terminator CR.
    jal zero, rx_wait
no_cr:
    # 0x80000084: sltiu t1, t0, 128 -- check that the input byte is ASCII.
    sltiu t1, t0, 128
    # 0x80000088: beq t1, zero, fail -- reject non-ASCII source bytes.
    beq t1, zero, fail
    # 0x8000008c: addi t1, zero, 10 -- load LF before checking other control bytes.
    addi t1, zero, 10
    # 0x80000090: beq t0, t1, line_end -- handle LF before generic control validation.
    beq t0, t1, line_end
    # 0x80000094: addi t1, zero, 32 -- load the first printable ASCII value.
    addi t1, zero, 32
    # 0x80000098: blt t0, t1, check_tab -- allow only horizontal tab below printable ASCII.
    blt t0, t1, check_tab
    # 0x8000009c: addi t1, zero, 127 -- load ASCII DEL, which is not printable.
    addi t1, zero, 127
    # 0x800000a0: bge t0, t1, fail -- reject ASCII DEL and other control bytes.
    bge t0, t1, fail
    # 0x800000a4: jal zero, printable_char -- skip the tab-only check for printable source.
    jal zero, printable_char
check_tab:
    # 0x800000a8: addi t1, zero, 9 -- load the only allowed control byte, horizontal tab.
    addi t1, zero, 9
    # 0x800000ac: bne t0, t1, fail -- reject controls other than tab, CR, and LF.
    bne t0, t1, fail
printable_char:
    # 0x800000b0: bne s7, zero, terminator_char -- parse the .end word after its dot.
    bne s7, zero, terminator_char
    # 0x800000b4: beq s5, zero, not_comment -- skip token parsing while in a comment.
    beq s5, zero, not_comment
    # 0x800000b8: jal zero, count_source -- ignore this comment byte and count it.
    jal zero, count_source
not_comment:
    # 0x800000bc: beq s6, zero, no_terminator_start -- only line-leading dot can begin .end.
    beq s6, zero, no_terminator_start
    # 0x800000c0: addi t1, zero, 46 -- load ASCII dot for the terminator prefix.
    addi t1, zero, 46
    # 0x800000c4: bne t0, t1, no_terminator_start -- continue parsing if this is not dot.
    bne t0, t1, no_terminator_start
    # 0x800000c8: addi s7, zero, 1 -- begin matching the exact .end terminator.
    addi s7, zero, 1
    # 0x800000cc: jal zero, rx_wait -- read the first letter after dot.
    jal zero, rx_wait
no_terminator_start:
    # 0x800000d0: addi t1, zero, 32 -- load ASCII space for token separation.
    addi t1, zero, 32
    # 0x800000d4: beq t0, t1, space_char -- handle horizontal space.
    beq t0, t1, space_char
    # 0x800000d8: addi t1, zero, 9 -- load horizontal tab for token separation.
    addi t1, zero, 9
    # 0x800000dc: beq t0, t1, space_char -- handle horizontal tab.
    beq t0, t1, space_char
    # 0x800000e0: addi t1, zero, 35 -- load ASCII # for comment recognition.
    addi t1, zero, 35
    # 0x800000e4: beq t0, t1, comment_start -- begin comment when not inside a nibble pair.
    beq t0, t1, comment_start
    # 0x800000e8: addi s6, zero, 0 -- mark this line as containing a non-whitespace token.
    addi s6, zero, 0
    # 0x800000ec: addi t1, zero, 2 -- load the complete-token state value.
    addi t1, zero, 2
    # 0x800000f0: beq s4, t1, fail -- reject adjacent byte tokens without a separator.
    beq s4, t1, fail
    # 0x800000f4: addi t1, zero, 48 -- load ASCII zero for decimal digit recognition.
    addi t1, zero, 48
    # 0x800000f8: blt t0, t1, check_upper -- characters below zero are not decimal digits.
    blt t0, t1, check_upper
    # 0x800000fc: addi t1, zero, 58 -- load the exclusive upper bound after digit nine.
    addi t1, zero, 58
    # 0x80000100: blt t0, t1, decimal_digit -- accept ASCII digits zero through nine.
    blt t0, t1, decimal_digit
check_upper:
    # 0x80000104: addi t1, zero, 65 -- load ASCII A for uppercase hex recognition.
    addi t1, zero, 65
    # 0x80000108: blt t0, t1, check_lower -- check lowercase range if below uppercase A.
    blt t0, t1, check_lower
    # 0x8000010c: addi t1, zero, 71 -- load the exclusive bound after uppercase F.
    addi t1, zero, 71
    # 0x80000110: blt t0, t1, uppercase_digit -- accept uppercase A through F.
    blt t0, t1, uppercase_digit
check_lower:
    # 0x80000114: addi t1, zero, 97 -- load ASCII a for lowercase hex recognition.
    addi t1, zero, 97
    # 0x80000118: blt t0, t1, fail -- reject characters below lowercase a after digit checks.
    blt t0, t1, fail
    # 0x8000011c: addi t1, zero, 103 -- load the exclusive bound after lowercase f.
    addi t1, zero, 103
    # 0x80000120: blt t0, t1, lowercase_digit -- accept lowercase a through f.
    blt t0, t1, lowercase_digit
    # 0x80000124: jal zero, fail -- reject any character outside the hexadecimal ranges.
    jal zero, fail
decimal_digit:
    # 0x80000128: addi t2, t0, -48 -- convert ASCII digit to nibble zero through nine.
    addi t2, t0, -48
    # 0x8000012c: jal zero, have_nibble -- share nibble storage with alphabetic hex digits.
    jal zero, have_nibble
uppercase_digit:
    # 0x80000130: addi t2, t0, -55 -- convert uppercase A through F to nibble ten through fifteen.
    addi t2, t0, -55
    # 0x80000134: jal zero, have_nibble -- share nibble storage with other hex digits.
    jal zero, have_nibble
lowercase_digit:
    # 0x80000138: addi t2, t0, -87 -- convert lowercase a through f to nibble ten through fifteen.
    addi t2, t0, -87
have_nibble:
    # 0x8000013c: beq s4, zero, save_high -- store the first digit if no nibble is pending.
    beq s4, zero, save_high
    # 0x80000140: slli t3, t3, 4 -- move the saved high nibble into the upper four bits.
    slli t3, t3, 4
    # 0x80000144: or t3, t3, t2 -- combine the current low nibble into one output byte.
    or t3, t3, t2
    # 0x80000148: lui t1, 1 -- load output capacity 4096 for the overflow check.
    lui t1, 1
    # 0x8000014c: blt s9, t1, store_byte -- store only while current output count is below capacity.
    blt s9, t1, store_byte
    # 0x80000150: jal zero, fail -- reject output that would exceed the 4096-byte buffer.
    jal zero, fail
store_byte:
    # 0x80000154: sb t3, 0(s1) -- append the validated byte to the output buffer.
    sb t3, 0(s1)
    # 0x80000158: addi s1, s1, 1 -- advance the output buffer pointer by one byte.
    addi s1, s1, 1
    # 0x8000015c: addi s9, s9, 1 -- count the newly buffered output byte.
    addi s9, s9, 1
    # 0x80000160: addi s4, zero, 2 -- require whitespace or comment before another byte token.
    addi s4, zero, 2
    # 0x80000164: jal zero, count_source -- count this valid source character.
    jal zero, count_source
save_high:
    # 0x80000168: addi t3, t2, 0 -- save the first nibble while awaiting the second.
    addi t3, t2, 0
    # 0x8000016c: addi s4, zero, 1 -- mark that exactly one nibble is pending.
    addi s4, zero, 1
    # 0x80000170: jal zero, count_source -- count this valid source character.
    jal zero, count_source
space_char:
    # 0x80000174: addi t1, zero, 1 -- load the incomplete-token state value.
    addi t1, zero, 1
    # 0x80000178: beq s4, t1, fail -- reject whitespace after only one hex digit.
    beq s4, t1, fail
    # 0x8000017c: addi s4, zero, 0 -- reset token state after a valid separator.
    addi s4, zero, 0
    # 0x80000180: jal zero, count_source -- count this whitespace source byte.
    jal zero, count_source
comment_start:
    # 0x80000184: addi t1, zero, 1 -- load the incomplete-token state value.
    addi t1, zero, 1
    # 0x80000188: beq s4, t1, fail -- reject a comment after a single unmatched nibble.
    beq s4, t1, fail
    # 0x8000018c: addi s4, zero, 0 -- end the token before entering comment mode.
    addi s4, zero, 0
    # 0x80000190: addi s5, zero, 1 -- ignore ordinary source until the next line ending.
    addi s5, zero, 1
    # 0x80000194: addi s6, zero, 0 -- a comment means this line is no longer line-leading.
    addi s6, zero, 0
    # 0x80000198: jal zero, count_source -- count the comment marker itself.
    jal zero, count_source
terminator_char:
    # 0x8000019c: addi t1, zero, 1 -- load state one, expecting e after the dot.
    addi t1, zero, 1
    # 0x800001a0: bne s7, t1, term_n -- branch if the expected letter is not e.
    bne s7, t1, term_n
    # 0x800001a4: addi t1, zero, 101 -- load ASCII e.
    addi t1, zero, 101
    # 0x800001a8: bne t0, t1, fail -- reject a terminator not beginning with .e.
    bne t0, t1, fail
    # 0x800001ac: addi s7, zero, 2 -- advance to the state expecting n.
    addi s7, zero, 2
    # 0x800001b0: jal zero, rx_wait -- read the next terminator character.
    jal zero, rx_wait
term_n:
    # 0x800001b4: addi t1, zero, 2 -- load state two, expecting n after .e.
    addi t1, zero, 2
    # 0x800001b8: bne s7, t1, term_d -- branch if the expected letter is not n.
    bne s7, t1, term_d
    # 0x800001bc: addi t1, zero, 110 -- load ASCII n.
    addi t1, zero, 110
    # 0x800001c0: bne t0, t1, fail -- reject a terminator not continuing with .en.
    bne t0, t1, fail
    # 0x800001c4: addi s7, zero, 3 -- advance to the state expecting d.
    addi s7, zero, 3
    # 0x800001c8: jal zero, rx_wait -- read the final terminator character.
    jal zero, rx_wait
term_d:
    # 0x800001cc: addi t1, zero, 3 -- load state three, expecting d after .en.
    addi t1, zero, 3
    # 0x800001d0: bne s7, t1, term_tail -- branch after the complete .end word.
    bne s7, t1, term_tail
    # 0x800001d4: addi t1, zero, 100 -- load ASCII d.
    addi t1, zero, 100
    # 0x800001d8: bne t0, t1, fail -- reject a terminator not ending with .end.
    bne t0, t1, fail
    # 0x800001dc: addi s7, zero, 4 -- mark the complete .end word and allow trailing whitespace.
    addi s7, zero, 4
    # 0x800001e0: jal zero, rx_wait -- read LF or allowed trailing terminator whitespace.
    jal zero, rx_wait
term_tail:
    # 0x800001e4: addi t1, zero, 4 -- load completed terminator state.
    addi t1, zero, 4
    # 0x800001e8: bne s7, t1, fail -- reject any impossible terminator parser state.
    bne s7, t1, fail
    # 0x800001ec: addi t1, zero, 32 -- load ASCII space.
    addi t1, zero, 32
    # 0x800001f0: beq t0, t1, rx_wait -- accept trailing spaces after .end.
    beq t0, t1, rx_wait
    # 0x800001f4: addi t1, zero, 9 -- load horizontal tab.
    addi t1, zero, 9
    # 0x800001f8: beq t0, t1, rx_wait -- accept trailing tabs after .end.
    beq t0, t1, rx_wait
    # 0x800001fc: jal zero, fail -- reject any other character after the .end word.
    jal zero, fail
line_end:
    # 0x80000200: bne s7, zero, terminator_line_end -- distinguish .end LF from ordinary LF.
    bne s7, zero, terminator_line_end
    # 0x80000204: addi t1, zero, 1 -- load the unmatched-nibble token state.
    addi t1, zero, 1
    # 0x80000208: beq s4, t1, fail -- reject a byte token that ends after one digit.
    beq s4, t1, fail
    # 0x8000020c: addi s4, zero, 0 -- reset token state at the end of a valid line.
    addi s4, zero, 0
    # 0x80000210: addi s5, zero, 0 -- end comment mode at LF.
    addi s5, zero, 0
    # 0x80000214: addi s6, zero, 1 -- mark the beginning of the next source line.
    addi s6, zero, 1
    # 0x80000218: jal zero, count_source -- count the ordinary LF source byte.
    jal zero, count_source
terminator_line_end:
    # 0x8000021c: addi t1, zero, 4 -- load the completed .end word state.
    addi t1, zero, 4
    # 0x80000220: bne s7, t1, fail -- reject LF before the complete .end terminator.
    bne s7, t1, fail
    # 0x80000224: addi t1, zero, 1 -- load unmatched-nibble token state.
    addi t1, zero, 1
    # 0x80000228: beq s4, t1, fail -- reject incomplete byte token before .end.
    beq s4, t1, fail
    # 0x8000022c: jal zero, emit_start -- validation succeeded; now emit buffered output.
    jal zero, emit_start
count_source:
    # 0x80000230: addi s3, s3, 1 -- count one byte before the .end terminator.
    addi s3, s3, 1
    # 0x80000234: lui t1, 4 -- load the 16384-byte source limit.
    lui t1, 4
    # 0x80000238: blt t1, s3, fail -- reject source length greater than 16384 bytes.
    blt t1, s3, fail
    # 0x8000023c: jal zero, rx_wait -- continue reading and validating source.
    jal zero, rx_wait
emit_start:
    # 0x80000240: lui s1, 0x80010 -- reset pointer to the start of the decoded output buffer.
    lui s1, 0x80010
emit_next:
    # 0x80000244: beq s9, zero, success -- finish after all buffered bytes are transmitted.
    beq s9, zero, success
    # 0x80000248: lbu t1, 0(s1) -- load the next validated output byte from RAM.
    lbu t1, 0(s1)
tx_wait:
    # 0x8000024c: lbu t2, 5(s0) -- read UART status to poll for transmit readiness.
    lbu t2, 5(s0)
    # 0x80000250: andi t2, t2, 32 -- isolate the UART transmit-ready bit.
    andi t2, t2, 32
    # 0x80000254: beq t2, zero, tx_wait -- wait until UART can accept the output byte.
    beq t2, zero, tx_wait
    # 0x80000258: sb t1, 0(s0) -- transmit one validated decoded byte.
    sb t1, 0(s0)
    # 0x8000025c: addi s1, s1, 1 -- advance to the next buffered output byte.
    addi s1, s1, 1
    # 0x80000260: addi s9, s9, -1 -- decrement the number of bytes left to transmit.
    addi s9, s9, -1
    # 0x80000264: jal zero, emit_next -- transmit remaining validated output bytes.
    jal zero, emit_next
success:
    # 0x80000268: lui t1, 0x100 -- form QEMU test finisher address 0x00100000.
    lui t1, 0x100
    # 0x8000026c: lui t2, 0x5 -- form upper part of success value 0x5555.
    lui t2, 0x5
    # 0x80000270: addi t2, t2, 0x555 -- complete QEMU success value 0x00005555.
    addi t2, t2, 0x555
    # 0x80000274: sw t2, 0(t1) -- report successful input and output to QEMU.
    sw t2, 0(t1)
success_halt:
    # 0x80000278: jal zero, success_halt -- remain stopped if the finisher did not exit.
    jal zero, success_halt
fail:
    # 0x8000027c: lui t1, 0x100 -- form QEMU test finisher address 0x00100000.
    lui t1, 0x100
    # 0x80000280: lui t2, 0x13 -- form upper part of failure value 0x00013333.
    lui t2, 0x13
    # 0x80000284: addi t2, t2, 0x333 -- complete QEMU failure value with exit status 1.
    addi t2, t2, 0x333
    # 0x80000288: sw t2, 0(t1) -- report invalid source to QEMU without output bytes.
    sw t2, 0(t1)
fail_halt:
    # 0x8000028c: jal zero, fail_halt -- remain stopped if the finisher did not exit.
    jal zero, fail_halt

