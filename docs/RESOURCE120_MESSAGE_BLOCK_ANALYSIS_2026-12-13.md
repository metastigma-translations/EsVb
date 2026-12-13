# Resource 120 message-block evidence — 2026-12-13

## Confirmed source identity

The source was re-extracted from the Library copy of `Epica Stella (Japan).zip` (108,967,751 bytes). Its extracted files were independently hash-checked:

- `EPICA.BIN`: 46,120,960 bytes; SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- `SLPS_014.65`: 346,112 bytes; SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.

The EPICA directory consists of 8-byte little-endian pairs `(offset,size)`. For resource ID 120, the entry is at directory offset `0x3C0` and contains:

- payload offset: `0x4B9000`;
- stored size: `0x586` = 1,414 bytes;
- SHA-256 of the exact 1,414-byte payload: `e9e2b0105e6580b24b5a543668489c0b814ba86c484cff42880757642dfcaae0`.

This also agrees with the repository extractor's directory parser (`tools/epica/epica_tool.py::EpicaContainer`, `struct.unpack_from("<II", ...)`). ID120 has no outer LZSS preset in `BUILTIN_SPECS`, so the outer unpacker preserves its stored payload byte-for-byte. This is only an outer-container classification; it does not assert that the resource has no internal command/event structure.

## First exact message bytes

At resource-relative offset `+0x1B1` (absolute EPICA file offset `0x4B91B1`) the payload contains this 44-byte NUL-terminated CP932 string:

- bytes: `82 B1 82 CC 91 BA 82 C9 91 7A 8B 40 82 CD 0D 0A 81 40 82 B1 82 CC 82 51 8B 40 82 B5 82 A9 96 B3 82 A2 82 E6 82 A4 82 C5 82 B7 81 42`;
- CP932 decode: `この村に想機は\r\n　この２機しか無いようです。`;
- terminator at resource-relative `0x1DD` (absolute `0x4B91DD`); the next bytes are `00 00 01 01 ...`.

The source bytes were decoded with Python's CP932 codec after the byte range and NUL boundary were established. No text was written back to the archive.

## Evidence boundary

**Confirmed:** ID120's exact EPICA range, stored size/hash, first message offset, exact 44-byte payload, NUL terminator, and CP932 decoding.

**Not established yet:** the meaning of the binary region before `+0x1B1`; whether `00 00 01 01` is a terminator, command, speaker change, delay, or other event; the complete message list; which runtime function submits these bytes to a renderer; and the X/pen-advance operation used for this particular combat message.

Do not infer the renderer from its Japanese dialogue content or from the visual context. Next action: map the ID120 preamble/offsets and inter-string control bytes against the exact payload, then trace the executable/overlay consumer and locate the instruction that advances the text pen. This remains analysis-only.

No EXE, EPICA, translation, font, glyph BMP, atlas, or metrics CSV was modified.
