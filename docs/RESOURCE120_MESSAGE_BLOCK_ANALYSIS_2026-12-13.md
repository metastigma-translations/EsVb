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

## 2026-12-13 confirmed EXE fact — generic CP932 text parser and glyph-helper calls

Original PS-X EXE SHA-256: `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.

Static MIPS disassembly confirms a generic CP932 text-processing routine at VA `0x8001F1CC`:

- Entry `0x8001F1CC` saves input pointer from `a0` in `s0` and context pointer from `a1` in `s1`; it reads successive bytes from the NUL-terminated input string.
- It recognizes CP932 lead-byte ranges `0x80–0x9F` and `0xE0–0xEF` at `0x8001F22C–0x8001F240`, consumes the following byte at `0x8001F244), and calls helper `0x8001EDF4` at `0x8001F294` for the two-byte path.
- Its single-byte path maps the character through a table rooted at `0x8005A8C9` (`0x8001F2E8–0x8001F2FC`) and calls the same helper `0x8001EDF4` at `0x8001F300`.
- ASCII space (`0x20`) is dispatched separately at `0x8001F310–0x8001F378`; line feed (`0x0A`) is dispatched separately at `0x8001F328–0x8001F364`. It does not send those control bytes through the ordinary glyph lookup branch.
- The parse loop repeats at `0x8001F9FC–0x8001FA08` and exits when the next byte is NUL.

Direct callsites in the base executable:
- `0x800200EC → 0x8001F1CC` (delay slot stores caller state field at `+0x14`);
- `0x8002048C → 0x8001F1CC` (delay slot stores a halfword at `+0x98`).

**Evidence limit:** this proves the base executable has a shared CP932 text parser that resolves ordinary characters through `0x8001EDF4` and handles space/newline separately. It does not yet prove that Resource 120's event-bank strings are passed to either caller; neither caller has been connected to the ID120 loader or record selection. Do not assign ID120 to this renderer until the source-pointer path is traced. The exact X-advance instruction for the ordinary character path also remains to be isolated.

No resource, EXE, translation string, BMP, font metrics or atlas was changed by this analysis.

## 2026-12-13 confirmed helper — 0x8001FE3C is a 12-pixel line-wrap guard, not glyph advance

Static disassembly of original PS-X EXE confirms the helper at `0x8001FE3C` receives the text context in `a0` and checks the current pen against the right boundary:

- `0x8001FE40`: reads signed halfword `context+0x26` as the right-boundary/limit field.
- If the field is zero, it returns without changing the context.
- `0x8001FE50–0x8001FE5C`: reads current X from `context+0x18`, adds `0x0C` (12 pixels), and compares that value with the limit.
- If the next full 12-pixel draw cell would exceed the limit, `0x8001FE68–0x8001FE7C` adds `context+0x28` to Y (`context+0x1A`) and resets X to `context+0x24` (left margin).
- Otherwise it returns without changing X/Y.

The CP932 parser calls this helper only from its ASCII-space branch at `0x8001F37C`; the delay slot at `0x8001F380` has already stored the updated X. That branch adds 10 to current X at `0x8001F374` before invoking the wrap guard.

**Evidence boundary:** `0x8001FE3C` determines whether to wrap based on a 12-pixel full cell. It is not the normal-glyph advance source. The observed 10-pixel increment in the space branch is a separate, explicitly confirmed spacing operation for this parser. The ordinary-glyph X increment after `0x8001EDF4` remains to be isolated. Resource 120 is not yet linked to this parser.

No binary, resource, metrics, glyph art, or translation was changed.

## 2026-12-13 confirmed operation — ID5 ordinary-glyph X advance is a metric-table lookup plus descriptor bias

The original PS-X EXE glyph routine at `0x8001EDF4` contains the actual pen-X update. The instruction path is independent of the line-wrap helper `0x8001FE3C`:

1. The glyph lookup/index is in `$11`; the active font descriptor pointer is in `$13`; the text context pointer is in `$6`.
2. The normal proportional-metric branch checks the lookup against the configured threshold:
   - `0x8001F024` checks `lookup < 0x2F0` (752), as an upper safety bound.
   - `0x8001F02C` is the lower threshold instruction. In the unmodified original EXE it is `slti $2,$11,0x118` (280); the existing patcher changes only this immediate to `0x2F0` so lookups 0–751 use metrics.
   - If the lookup is below the lower threshold, `0x8001F040–0x8001F04C` loads one unsigned-byte metric from `byte[*(font_descriptor+8) + lookup]` into `$10`.
   - If it is not below the lower threshold, or is outside the upper limit, the original code uses fallback advance 12 at `0x8001F038`.
3. `0x8001F078` loads the signed per-text-object bias from `context+0x2A`; `0x8001F080` adds it to the glyph metric; `0x8001F084` adds that result to the current pen X from `context+0x18`; `0x8001F08C` stores the new X.
4. If right-boundary field `context+0x26` is active, the following code checks the full 12-pixel draw cell and performs a line wrap if necessary. That check does not replace the calculated metric advance.

Thus the normal branch's pen update is:

`new_X = old_X + advance_table[lookup] + context_bias_0x2A`

The advance table pointer comes from the active font descriptor at `+0x08); for the extended ID5 resource the tracked build places the 752-byte table at ID5 offset `0xD418`. The current EXE patch raises the metric lookup threshold from 280 to 752; it does not change any value in the user metrics CSV at runtime by itself.

**Important boundary:** this confirms how the ID5 text renderer advances ordinary glyphs. It still does not prove that Resource 120 is submitted to this path. The Resource-120 event-bank block-selection/dataflow chain remains open. Do not use this discovery to claim the combat-message spacing bug is solved until that edge is confirmed.

Source: exact original executable SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`; instructions `0x8001F024`, `0x8001F02C`, `0x8001F038`, `0x8001F040–0x8001F04C`, and `0x8001F078–0x8001F08C`.
