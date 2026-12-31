# IOL temporary Python hex loader specification, draft 0

This document describes temporary Python scaffolding that converts a text file of hexadecimal bytes into a binary file. It is not the production `hex0` or `hex1` stage. Python tools may check results but must not be required to build the IOL bootstrap chain.

## Input format

- Input is ASCII text containing one or more byte tokens separated by whitespace.
- A byte token is exactly two hexadecimal digits (`0`–`9`, `a`–`f`, or `A`–`F`).
- Empty input is valid and produces an empty binary file.
- No prefixes, commas, comments, or implicit grouping are accepted. In particular, `0x13` is not a byte token.
- Input is validated completely before the output file is created or replaced.
- An invalid token reports its one-based line and column and does not alter the destination file.
- Input and output paths must refer to different files.

## Byte order

Tokens become bytes in the order written. The loader does not interpret instructions or change endianness. For example, `13 05 50 00` becomes bytes `13 05 50 00`, matching the byte sequence for the sample instruction in `knowledge.md`.

## Command

```text
python -m bootstrap.hex_loader INPUT.hex OUTPUT.bin
```

The command exits with status zero on success and nonzero on invalid input or file errors. On success it prints the number of bytes written.
