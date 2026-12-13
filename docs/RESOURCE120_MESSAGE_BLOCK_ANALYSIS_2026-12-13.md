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

## Confirmed event-bank layout and first records

The parser source `jp_text_tool.py::parse_event_be16_bank()` was inspected and applied read-only to the exact original ID120 payload. It checks the header marker, pointer-table bounds, monotonic relative offsets, record bounds, three-byte per-block prefixes, NUL-terminated CP932 text, and retains malformed records as locked raw blocks.

For original ID120, the raw bytes and parser output agree:

- Header bytes: `00 04 00 E6`.
- BE16 header marker: `0x0004`.
- Pointer-table base: resource-relative `0x00E6`.
- BE16 table-size word at `+0xE6`: `0x0080` = 128 bytes.
- Pointer count: 64 BE16 entries at `+0xE8..+0x167`; values are relative to the pointer-table base and nondecreasing. Equal trailing values `0x049F` represent empty records.
- Record area begins at `+0x166` (table base `0xE6` + relative offset `0x80`).
- Parsed block totals: 20 editable CP932 blocks, 42 empty blocks, 2 locked anomalies. The locked blocks are index 9 (`+0x33A..+0x35F), unterminated) and index 63 (`+0x585..+0x586), one-byte NUL anomaly.
- A no-op call to `build_event_be16_bank()` followed by the same parser returns the complete original 1,414-byte resource **byte-for-byte identical**. This confirms that the event-bank model accounts for the complete ID120 byte layout without altering it.

First records (all offsets resource-relative):

| Block | Range | 3-byte prefix | CP932 text |
|---:|---:|---|---|
| 0 | `0x166..0x17E` | `01 01 01` | `ランディ\\r\\n「やめろ！` |
| 1 | `0x17E..0x1A2` | `00 01 01` | `帝国兵１\\r\\n「ようやく出て来たか。` |
| 2 | `0x1A2..0x1DE` | `00 00 01` | `帝国兵２\\r\\n「この村に想機は\\r\\n　この２機しか無いようです。` |
| 3 | `0x1DE..0x20C` | `00 01 01` | `帝国兵１\\r\\n「そうか、あれが目的の奴らだな。` |

**Correction to the previous observation:** the CP932 bytes at resource-relative `+0x1B1` are not the start of the first message or even the start of block 2. Block 2 begins at `+0x1A2`; its three-byte prefix occupies `+0x1A2..+0x1A4`, and its text begins at `+0x1A5`. The string fragment at `+0x1B1` starts after the speaker and opening quote (`帝国兵２\\r\\n「`). The earlier offset and 44-byte substring measurement remain correct; only the label “first message” is withdrawn.

## Evidence boundary

**Confirmed:** ID120's exact EPICA range, stored size/hash, first message offset, exact 44-byte payload, NUL terminator, and CP932 decoding.

**Not established yet:** the meaning of the binary region before `+0x1B1`; whether `00 00 01 01` is a terminator, command, speaker change, delay, or other event; the complete message list; which runtime function submits these bytes to a renderer; and the X/pen-advance operation used for this particular combat message.

Do not infer the renderer from its Japanese dialogue content or from the visual context. Next action: map the ID120 preamble/offsets and inter-string control bytes against the exact payload, then trace the executable/overlay consumer and locate the instruction that advances the text pen. This remains analysis-only.

No EXE, EPICA, translation, font, glyph BMP, atlas, or metrics CSV was modified.
