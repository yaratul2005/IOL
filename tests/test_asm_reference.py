import unittest

from bootstrap.asm_reference import (
    MAX_INSTRUCTIONS,
    MAX_LABELS,
    MAX_SOURCE,
    AsmInputError,
    IncompleteAsmInput,
    assemble_stream,
)


class AsmReferenceTests(unittest.TestCase):
    def test_addi_little_endian_and_end_framing(self):
        self.assertEqual(assemble_stream(b"addi a0, zero, 5\n.end\n"),
                         bytes.fromhex("13 05 50 00"))

    def test_all_supported_mnemonics(self):
        source = (b"start: addi x5, x0, -1\nadd x6, x5, x5\n"
                  b"sub x7, x6, x5\nbeq x5, x6, done\n"
                  b"bne x5, x6, start\nblt x5, x6, done\n"
                  b"bge x6, x5, done\njal x1, start\ndone:\n.end\n")
        result = assemble_stream(source)
        self.assertEqual(len(result), 8 * 4)

    def test_forward_and_backward_labels(self):
        result = assemble_stream(b"loop: addi x5, x5, -1\nbne x5, x0, loop\n.end\n")
        self.assertEqual(result, bytes.fromhex("93 82 f2 ff e3 9e 02 fe"))

    def test_same_line_label_and_instruction(self):
        self.assertEqual(assemble_stream(b"entry: addi x5, x0, 1\n.end\n"),
                         bytes.fromhex("93 02 10 00"))

    def test_empty_assembly_and_trailing_bytes(self):
        self.assertEqual(assemble_stream(b"# comment\n.end\nignored"), b"")

    def test_crlf_and_comments(self):
        self.assertEqual(assemble_stream(b"\taddi a0, zero, 5 # c\r\n.end\r\n"),
                         bytes.fromhex("13 05 50 00"))

    def test_missing_end_is_incomplete(self):
        for source in (b"addi x5, x0, 1\n", b".end"):
            with self.subTest(source=source):
                with self.assertRaises(IncompleteAsmInput):
                    assemble_stream(source)

    def test_invalid_assembly_is_rejected(self):
        cases = (
            b"mul x5, x5, x6\n.end\n",
            b"addi x32, x0, 1\n.end\n",
            b"addi x5, x0, 2048\n.end\n",
            b"loop: addi x5, x0, 1\nloop: addi x6, x0, 2\n.end\n",
            b"bne x5, x0, missing\n.end\n",
            b"addi x5 x0 1\n.end\n",
            b".word 0\n.end\n",
        )
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaises(AsmInputError):
                    assemble_stream(source)

    def test_control_bytes_rejected_even_in_comments(self):
        with self.assertRaises(AsmInputError):
            assemble_stream(b"# bad\x01\n.end\n")

    def test_exact_instruction_limit_and_overflow(self):
        line = b"add x0, x0, x0\n"
        self.assertEqual(len(assemble_stream(line * MAX_INSTRUCTIONS + b".end\n")),
                         MAX_INSTRUCTIONS * 4)
        with self.assertRaises(AsmInputError):
            assemble_stream(line * (MAX_INSTRUCTIONS + 1) + b".end\n")

    def test_label_limit_and_overflow(self):
        source = b"".join(f"L{i}:\n".encode("ascii") for i in range(MAX_LABELS))
        self.assertEqual(assemble_stream(source + b".end\n"), b"")
        source += f"L{MAX_LABELS}:\n".encode("ascii")
        with self.assertRaises(AsmInputError):
            assemble_stream(source + b".end\n")

    def test_source_limit_and_overflow(self):
        prefix = b"#" + b"x" * (MAX_SOURCE - 2) + b"\n"
        self.assertEqual(assemble_stream(prefix + b".end\n"), b"")
        prefix = b"#" + b"x" * (MAX_SOURCE - 1) + b"\n"
        with self.assertRaises(AsmInputError):
            assemble_stream(prefix + b".end\n")


if __name__ == "__main__":
    unittest.main()
