# Japanese text inventory and translation tooling

**Source:** Epica Stella (Japan)  
**Checkpoint:** 2026-12-09  
**Scope:** original `SLPS_014.65`, `EPICA.BIN`, and `STELLA.XA`.

This is the persistent checkpoint for the Japanese text search and translation-tool work. The EPICA.BIN unpacker source and Russian usage notes are stored in the verified [EPICA unpacker package](../tools/EPICA_Unpacker.zip).

## Original binary inventory

| File | Size | SHA-256 | Finding |
|---|---:|---|---|
| `SLPS_014.65` | 346,112 (`0x54800`) | `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a` | Confirmed static CP932 names, unit/faction labels, skills/items, shop and system messages. Pointer/index ownership still needs tracing. |
| `EPICA.BIN` | 46,120,960 (`0x2BFC000`) | `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e` | Main resource container. 702 resources extracted and scanned. |
| `STELLA.XA` | 189,338,396 (`0x0B49131C`) | `ce5e6ee801a40b1fc9c38bc3a53f3d2e84467e49ec1a22f5554bab1fee583c19` | XA stream. CP932-shaped byte matches have not yielded a coherent text table; treat them as unconfirmed audio/binary matches. |

## EPICA.BIN layout and outer decompression

- Directory size: `0x1800`; 768 entries of 8 bytes (`offset:u32le, size:u32le`).
- 702 active resource IDs `0..701`; EOF marker at ID `702`; payloads aligned to `0x800`.
- 56 known outer LZSS resources: IDs `5,6`, `7–10`, `176–214`, even IDs `432–448` (step 2), and `476,477`.
- Remaining 646 resources are preserved as stored/raw at the container layer. This does not imply they have no format-specific inner encoding.

The 27 odd companion resources `423,425,…,475` contain PS1 SPU ADPCM audio. All 192,474 16-byte frames passed the basic header checks (filter <=4, shift <=12, flags <=7). They are audio, not Japanese text, and require a separate ADPCM decoder if PCM/WAV conversion is needed.

## Japanese text inventory

The conservative CP932 scan across all 702 extracted resources classified:

| Class | Count | Interpretation |
|---|---:|---|
| Confirmed text-bearing | 143 | Coherent Japanese text regions manually checked; not all have proven editable pointer structures. |
| Fragmentary candidates | 194 | Japanese fragments mixed with event/control/custom bytes; parser required. |
| Low confidence | 358 | Sparse CP932-like sequences; likely includes binary false positives. |
| No candidates | 7 | No Japanese candidate found by this scan. |

Confirmed resource IDs:

`0–3, 120–175, 357–408, 413, 415–418, 480, 488–489, 492, 494, 505, 509–510, 520, 527–528, 533–535, 537–539, 542–543, 551, 565, 570, 573, 575, 580, 584`.

Fragmentary candidates:

`481–487, 490–491, 493, 495–504, 506–508, 511–519, 521–526, 529–532, 536, 540–541, 544–550, 552–564, 566–569, 571–572, 574, 576–579, 581–583, 585–699`.

Low-confidence IDs:

`4, 6–119, 176–293, 295–307, 309–313, 315–356, 409–412, 414, 419–475, 479, 700–701`.

No candidates: `5, 294, 308, 314, 476–478`.

### Confirmed families

- **IDs 0–3:** static/UI/name pools (shop messages, settings, labels, item/skill names, terrain labels, kana chart). Pointer/index ownership is not yet fully mapped.
- **IDs 120–175:** coherent story/event dialogue and speaker/name changes. Internal event/pointer grammar remains open.
- **IDs 357–408:** verified BE16 pointer-table text banks; these are the first safe automated insertion target.
- **IDs 413, 415, 417:** mixed binary resources containing stage/title text.
- **ID 416:** tutorial/help text.
- **ID 418:** dialogue mixed with non-text data.
- **ID 480:** staff-roll labels/titles.
- **IDs 488 and 542:** story blocks with an LE32 count and file-relative block-offset directory; nested command grammar remains open.

### SLPS_014.65 static text regions

Confirmed CP932 content was found approximately at:

- `0x0ACC–0x0DBC`: unit/faction labels;
- `0x0F0C–0x10A8`: character/unit names;
- `0x01204–0x01580`: skills, equipment and item names;
- `0x01804–0x019A6`: shopkeeper dialogue/prompts;
- `0x01924–0x0231C`: map labels and memory-card/save/load/system messages;
- `0x01D64`: game title string;
- `0x4B0C8–0x4B1F8`: CP932/full-width glyph/character table.

These are confirmed text locations, not yet a proven pointer-table specification. Do not build an EXE inserter until code/data references to these pools are mapped.

## Verified BE16 text-bank format: IDs 357–408

- BE16 pointer table begins at resource offset 0.
- First pointer equals the table byte length.
- Pointers are absolute relative to the beginning of the resource and strictly increasing.
- Each target record is one opaque prefix byte, a CP932 NUL-terminated string, then the original suffix/padding up to the next pointer.
- IDs 357–406: 68 pointers each; ID 407: 83; ID 408: 77.
- Total: 52 banks and 3,560 records.

The inserter updates all BE16 pointers when translated text changes length. It preserves the opaque prefix and original record suffix. Each JSON dump contains the original resource SHA-256; stale dumps are rejected.

## Tools and tested workflow

### EPICA.BIN unpacker (committed)

The repository package `tools/EPICA_Unpacker.zip` contains the editable source `tools/epica/epica_tool.py` and its Russian usage guide. It uses Python 3.9+ and the standard library only.

### Japanese text scanner and BE16 dumper/inserter

`jp_text_tool.py` version 0.3.0 was prepared and tested as a separate working artifact. It is not included in the EPICA unpacker archive: keep its source/readme/tests together when preparing the dedicated Japanese-text tool commit.

Typical EPICA workflow after extracting `tools/EPICA_Unpacker.zip` at the repository root:

```bat
python tools\epica\epica_tool.py selftest EPICA.BIN
python tools\epica\epica_tool.py unpack EPICA.BIN -o EPICA_work
python tools\japanese\jp_text_tool.py validate-be16 --workdir EPICA_work --start 357 --end 408
python tools\japanese\jp_text_tool.py dump-be16-range --workdir EPICA_work --output-dir dumps --start 357 --end 408
rem Edit the translation fields in dumps\NNNN.json
python tools\japanese\jp_text_tool.py insert-be16-range --workdir EPICA_work --dump-dir dumps --output-workdir EPICA_translated --start 357 --end 408
python tools\epica\epica_tool.py pack EPICA_translated -o EPICA_TRANSLATED.BIN --base EPICA.BIN
```

## Verification results

- 56/56 known outer LZSS resources passed decode/encoder round-trip self-test.
- 702/702 EPICA resources extracted.
- No-op `pack --base` output was byte-identical to original `EPICA.BIN` (same SHA-256).
- 52/52 BE16 banks validated and dumped/inserted without edits.
- No-op text insertion followed by full EPICA repack remained byte-identical to the original.
- Longer-string test on ID357: resource size `1,082 → 1,104`; next-record pointer `0x91 → 0xA7`; last pointer `0x437 → 0x44D`; pointer count stayed 68 and the rebuilt resource parsed successfully.
- Unit tests: 3/3 passed.

## Limitations and next work

1. Current text codec is CP932. Russian Cyrillic cannot be represented in CP932. Before inserting Russian translations, identify the game's font/glyph indexing and actual byte mapping, then implement an explicit mapping. Do not inject CP1251/arbitrary bytes.
2. Automated insertion is currently supported **only** for IDs357–408. Other confirmed families are documented targets, not yet safe write formats.
3. Next: map the EXE string-pool references; reverse the event grammar for IDs120–175; parse the LE32/command format in IDs488/542; map ID0–3 pointer/index tables.
4. Keep `STELLA.XA` out of the translation path until its XA sector/channel structure is parsed and text-bearing data is proven.

**Durable checkpoint:** this Markdown and `tools/EPICA_Unpacker.zip` are committed in Git. The EPICA unpacker is editable source, not a compiled-only binary. Add new findings here; do not rely on chat-only summaries or temporary workspace files.
