import unittest
import tempfile
from pathlib import Path

from bootstrap.assembler import AssemblyError, assemble, assemble_words, main
from bootstrap.hex_loader import decode_hex


class AssemblerTests(unittest.TestCase):
    def test_knowledge_base_sample_encodings(self):
        source = """\
addi a0, zero, 5
addi a1, zero, 7
add a0, a0, a1
"""
        self.assertEqual(assemble_words(source), [0x00500513, 0x00700593, 0x00B50533])
        self.assertEqual(assemble(source), bytes.fromhex("13 05 50 00 93 05 70 00 33 05 B5 00"))

    def test_forward_branch_label_is_pc_relative(self):
        source = "beq zero, zero, done\naddi a0, zero, 1\ndone: addi a0, zero, 2\n"
        self.assertEqual(assemble_words(source), [0x00000463, 0x00100513, 0x00200513])

    def test_backward_jump_label_is_pc_relative(self):
        source = "start: addi t0, zero, 1\njal zero, start\n"
        self.assertEqual(assemble_words(source), [0x00100293, 0xFFDFF06F])

    def test_register_aliases_and_hex_immediate(self):
        self.assertEqual(assemble_words("ADDI X10, X0, 0x7\n"), [0x00700513])

    def test_negative_addi_immediate_is_sign_extended(self):
        self.assertEqual(assemble_words("addi a0, zero, -1"), [0xFFF00513])

    def test_sub_encoding(self):
        self.assertEqual(assemble_words("sub a0, a1, a2"), [0x40C58533])

    def test_conditional_branch_encodings(self):
        pad = "addi zero, zero, 0\ntarget: addi zero, zero, 0"
        self.assertEqual(assemble_words("beq zero, zero, target\n" + pad)[0], 0x00000463)
        self.assertEqual(assemble_words("bne zero, zero, target\n" + pad)[0], 0x00001463)
        self.assertEqual(assemble_words("blt a0, a1, target\n" + pad)[0], 0x00B54463)
        self.assertEqual(assemble_words("bge a0, a1, target\n" + pad)[0], 0x00B55463)

    def test_command_output_round_trips_through_hex_loader(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, "sample.s")
            output = Path(folder, "sample.hex")
            source.write_text("addi a0, zero, 5\n", encoding="ascii")
            self.assertEqual(main([str(source), str(output)]), 0)
            self.assertEqual(decode_hex(output.read_text(encoding="ascii")), bytes.fromhex("13 05 50 00"))

    def test_duplicate_label_is_rejected(self):
        with self.assertRaisesRegex(AssemblyError, "line 2: duplicate label 'again'"):
            assemble_words("again: addi a0, zero, 1\nagain: addi a0, zero, 2")

    def test_unknown_label_is_rejected(self):
        with self.assertRaisesRegex(AssemblyError, "line 1: unknown label 'missing'"):
            assemble_words("jal zero, missing")

    def test_addi_immediate_range_is_checked(self):
        with self.assertRaisesRegex(AssemblyError, "line 1: addi immediate must be in -2048..2047"):
            assemble_words("addi a0, zero, 2048")

    def test_branch_range_is_checked(self):
        padding = "addi zero, zero, 0\n" * 1024
        with self.assertRaisesRegex(AssemblyError, "beq offset must be even and in -4096..4094"):
            assemble_words("beq zero, zero, far\n" + padding + "far: addi zero, zero, 0\n")

    def test_invalid_register_is_rejected(self):
        with self.assertRaisesRegex(AssemblyError, "unknown register 'a8'"):
            assemble_words("add a0, a8, a1")

    def test_unknown_instruction_is_rejected(self):
        with self.assertRaisesRegex(AssemblyError, "unsupported instruction 'mul'"):
            assemble_words("mul a0, a1, a2")


if __name__ == "__main__":
    unittest.main()
