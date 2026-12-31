import unittest

from bootstrap.hex1_reference import (
    MAX_OUTPUT,
    MAX_SOURCE,
    Hex1InputError,
    IncompleteHex1Input,
    decode,
)


class Hex1ReferenceTests(unittest.TestCase):
    def test_example_and_comments(self):
        self.assertEqual(decode(b"13 05 50 00 # instruction\n93 05 70 00\n.end\n"),
                         bytes.fromhex("13 05 50 00 93 05 70 00"))

    def test_tabs_lowercase_blank_lines_and_crlf(self):
        self.assertEqual(decode(b"\r\n# comment\r\na0\t0f # tail\r\n.end\r\n"),
                         bytes.fromhex("a0 0f"))

    def test_empty_and_ignores_bytes_after_terminator(self):
        self.assertEqual(decode(b"# empty\n.end\nnot parsed"), b"")

    def test_exact_output_limit(self):
        source = (b"00 " * (MAX_OUTPUT - 1)) + b"00\n.end\n"
        self.assertEqual(len(decode(source)), MAX_OUTPUT)

    def test_output_overflow(self):
        source = (b"00 " * MAX_OUTPUT) + b"00\n.end\n"
        with self.assertRaises(Hex1InputError):
            decode(source)

    def test_exact_source_limit(self):
        padding = b"#" + (b"x" * (MAX_SOURCE - 3)) + b"\n"
        self.assertEqual(decode(padding + b".end\n"), b"")

    def test_source_overflow(self):
        padding = b"#" + (b"x" * (MAX_SOURCE - 1)) + b"\n"
        with self.assertRaises(Hex1InputError):
            decode(padding + b".end\n")

    def test_leading_terminator_whitespace_counts_toward_source_limit(self):
        padding = b"#" + (b"x" * (MAX_SOURCE - 3)) + b"\n"
        self.assertEqual(decode(padding + b" .end\n"), b"")
        padding = b"#" + (b"x" * (MAX_SOURCE - 2)) + b"\n"
        with self.assertRaises(Hex1InputError):
            decode(padding + b" .end\n")

    def test_missing_terminator_is_incomplete(self):
        for source in (b"12 34\n", b".end"):
            with self.subTest(source=source):
                with self.assertRaises(IncompleteHex1Input):
                    decode(source)

    def test_rejects_bad_tokens(self):
        for source in (b"A\n.end\n", b"123\n.end\n", b"GG\n.end\n",
                       b"12!\n.end\n", b"12 34x\n.end\n"):
            with self.subTest(source=source):
                with self.assertRaises(Hex1InputError):
                    decode(source)

    def test_rejects_adjacent_tokens(self):
        with self.assertRaises(Hex1InputError):
            decode(b"1234\n.end\n")

    def test_rejects_controls(self):
        with self.assertRaises(Hex1InputError):
            decode(b"12\x01\n.end\n")

    def test_end_must_be_clean_line(self):
        for source in (b"12 .end\n", b".end # no\n", b".endX\n"):
            with self.subTest(source=source):
                with self.assertRaises(Hex1InputError):
                    decode(source + b".end\n")


if __name__ == "__main__":
    unittest.main()
