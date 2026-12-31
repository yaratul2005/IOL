import tempfile
import unittest
from pathlib import Path

from bootstrap.hex_loader import HexLoaderError, decode_hex, main


class HexLoaderTests(unittest.TestCase):
    def test_sample_riscv_bytes_keep_written_order(self):
        self.assertEqual(decode_hex("13 05 50 00"), bytes.fromhex("13 05 50 00"))

    def test_case_and_whitespace_are_accepted(self):
        self.assertEqual(decode_hex("\t0a\r\nFf  00\n"), bytes((10, 255, 0)))

    def test_empty_input_produces_empty_bytes(self):
        self.assertEqual(decode_hex(" \n\t"), b"")

    def test_non_hex_token_reports_location(self):
        with self.assertRaisesRegex(HexLoaderError, r"line 2, column 1: invalid byte token 'GG'"):
            decode_hex("13\nGG")

    def test_wrong_token_width_is_rejected(self):
        with self.assertRaisesRegex(HexLoaderError, "exactly two hexadecimal digits"):
            decode_hex("123")

    def test_invalid_input_does_not_replace_existing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, "input.hex")
            output = Path(folder, "output.bin")
            source.write_text("13 GG", encoding="ascii")
            output.write_bytes(b"previous")
            with self.assertRaises(HexLoaderError):
                main([str(source), str(output)])
            self.assertEqual(output.read_bytes(), b"previous")

    def test_command_writes_binary_output(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, "input.hex")
            output = Path(folder, "output.bin")
            source.write_text("13 05 50 00\n", encoding="ascii")
            self.assertEqual(main([str(source), str(output)]), 0)
            self.assertEqual(output.read_bytes(), bytes.fromhex("13 05 50 00"))

    def test_same_input_and_output_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "same.hex")
            path.write_text("13", encoding="ascii")
            with self.assertRaisesRegex(HexLoaderError, "must be different"):
                main([str(path), str(path)])


if __name__ == "__main__":
    unittest.main()
