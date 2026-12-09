# Japanese text inventory and translation tooling

**Source:** Epica Stella (Japan)  
**Checkpoint:** 2026-12-10  
**Current tool:** `jp_text_tool.py 0.4.0`  
**Status:** three independent resource pointer families are validated and have tested dump/insert paths.

This file is the persistent research checkpoint. The EPICA container tool is stored in `tools/EPICA_Unpacker.zip`; the Japanese dumper/inserter, Russian guide, fixtures and tests are stored in `tools/Japanese_Text_Tools_0.4.0.zip`.

## 1. Original binaries scanned

| File | Size | SHA-256 | Finding |
|---|---:|---|---|
| `SLPS_014.65` | 346,112 (`0x54800`) | `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a` | Confirmed CP932 names, unit/faction labels, skills/items, shop and system messages. Pointer/index ownership remains to be mapped. |
| `EPICA.BIN` | 46,120,960 (`0x2BFC000`) | `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e` | Main resource container. 702 resources extracted and scanned. |
| `STELLA.XA` | 189,338,396 (`0x0B49131C`) | `ce5e6ee801a40b1fc9c38bc3a53f3d2e84467e49ec1a22f5554bab1fee583c19` | XA stream. Byte scans produce CP932-shaped candidates, but no coherent text table has been confirmed; do not treat these as translation targets. |

## 2. EPICA.BIN outer container and unpacker

- Directory size: `0x1800`; 768 entries of 8 bytes (`offset:u32le, size:u32le`).
- 702 active resource IDs `0..701`; zero-size EOF marker at ID `702`.
- Resource payloads are aligned to `0x800`.
- The unpacker recognizes 56 known outer LZSS resources: IDs `5,6`, `7–10`, `176–214`, even IDs `432–448` (step 2), and `476,477`.
- Remaining 646 resources are preserved as stored/raw at the outer-container layer. This does not imply they have no game-specific inner structure.

The source is in `tools/EPICA_Unpacker.zip`. It extracts all 702 resources, verifies the directory and can repack against the original container with `--base`.

### Inner audio layer (not Japanese text)

The 27 odd companion resources `423,425,…,475` contain PS1 SPU ADPCM frames after outer extraction. All 192,474 16-byte frames passed the checked header constraints (filter `<=4`, shift `<=12`, flags `<=7`). These are audio data, not text, and remain preserved as raw resource payloads.

## 3. Japanese text inventory across 702 extracted resources

The conservative CP932 scan, updated after confirming ID563's nested text table, classifies:

| Classification | Count | Meaning |
|---|---:|---|
| `confirmed` | 144 | Manually checked resources with coherent Japanese strings/text regions. |
| `fragmentary_candidate` | 193 | Japanese fragments mixed with event/control/custom bytes; parser needed before editing. |
| `low_confidence` | 358 | Sparse CP932-like sequences; likely includes binary false positives. |
| `none` | 7 | No Japanese candidates found by this scan. |

These are resource classifications, not counts of individual strings. The 144 confirmed resources include the three pointer-table families described below.

### Confirmed resource IDs

`0–3, 120–175, 357–408, 413, 415–418, 480, 488–489, 492, 494, 505, 509–510, 520, 527–528, 533–535, 537–539, 542–543, 551, 563, 565, 570, 573, 575, 580, 584`.

### Fragmentary candidates

`481–487, 490–491, 493, 495–504, 506–508, 511–519, 521–526, 529–532, 536, 540–541, 544–550, 552–562, 564, 566–569, 571–572, 574, 576–579, 581–583, 585–699`.

### Low-confidence IDs

`4, 6–119, 176–293, 295–307, 309–313, 315–356, 409–412, 414, 419–475, 479, 700–701`.

### No candidates

`5, 294, 308, 314, 476–478`.

## 4. Verified insertion format A: IDs357–408, BE16 prefixed-string banks

- BE16 pointer table begins at resource offset 0.
- The first pointer equals the table byte length.
- Pointers are absolute relative to the beginning of the resource and strictly increasing.
- Each record is one opaque prefix byte, a CP932 NUL-terminated string, then the original suffix/padding up to the next pointer.
- IDs357–406 have 68 pointers each; ID407 has 83; ID408 has 77.
- Total: **52 banks / 3,560 records**.

The dumper/inserter preserves each one-byte prefix and suffix. It rebuilds the complete BE16 table when a translation changes length.

## 5. Verified insertion format B: IDs120–175, story/event block banks

All **56 resources** share a validated header and block-pointer layout:

1. Resource offset `0x00`: BE16 marker `0x0004`.
2. Resource offset `0x02`: BE16 pointer-table base.
3. At the table base, the first BE16 pointer equals the pointer table's byte length (`count × 2`).
4. All BE16 block pointers are relative to the table base. They are nondecreasing; repeated offsets represent empty blocks.
5. The ordinary non-empty block layout is three opaque bytes followed by a CP932 string and a NUL terminator. The original suffix beginning at the first NUL is retained.

Corpus results:

| Measure | Count |
|---|---:|
| Pointer-addressed block slots | 3,238 |
| Editable CP932 records | 3,194 |
| Empty blocks | 42 |
| Locked opaque/anomalous blocks | 2 |

The two locked cases are in ID120: one block is unterminated and ends with CR/LF; one one-byte block contains only NUL. The inserter preserves both byte-for-byte. An unusual suffix after the first NUL in ID172 is also preserved rather than normalized.

The meaning of the three-byte per-block prefix is not assigned. It is treated as opaque metadata and never altered. The 56-resource parser was validated in full; the dumper/inserter preserves record count and recalculates the BE16 block offsets after text expansion.

## 6. Verified insertion format C: 26 nested LE32/LE16 text banks

The following 26 resources contain the same nested pointer structure:

`488, 489, 492, 494, 505, 509, 510, 520, 527, 528, 533, 534, 535, 537, 538, 539, 542, 543, 551, 563, 565, 570, 573, 575, 580, 584`.

### Outer directory

- `u32le directory_bytes` at resource offset 0; this byte count includes the size field and the offset array.
- The following `u32le` entries are resource-relative segment starts.
- The final directory entry equals resource EOF; all segment starts are strictly increasing.
- Segment 0 is the inner text bank. Later segments are opaque data for this inserter.

### Inner text bank in segment 0

- An LE16 pointer table begins at segment offset 0.
- Its first pointer equals the table byte length.
- Pointers are relative to the start of segment 0 and are strictly increasing.
- Each target is a CP932 NUL-terminated string followed by the original suffix/padding. There is no one-byte prefix in this format.

Record counts:

| Resource ID | Records | Resource ID | Records |
|---:|---:|---:|---:|
| 488 | 29 | 489 | 13 |
| 492 | 21 | 494 | 55 |
| 505 | 18 | 509 | 8 |
| 510 | 22 | 520 | 15 |
| 527 | 56 | 528 | 33 |
| 533 | 40 | 534 | 35 |
| 535 | 44 | 537 | 40 |
| 538 | 35 | 539 | 44 |
| 542 | 114 | 543 | 121 |
| 551 | 93 | 563 | 9 |
| 565 | 102 | 570 | 59 |
| 573 | 20 | 575 | 67 |
| 580 | 41 | 584 | 32 |

Total: **26 banks / 1,166 records**. The dumper/inserter rebuilds the inner LE16 table, then rebuilds the outer LE32 segment directory. All later segment contents are copied unchanged.

## 7. Other confirmed text regions (not yet writable)

### IDs0–3: static/UI/name pools

- ID000: shop/item/message strings; CP932 NUL-separated strings.
- ID001: system/UI/debug labels; also contains pointer-like/runtime-address-looking fields.
- ID002: sound/settings UI, speed labels and track titles.
- ID003: terrain/map labels and kana chart; BE16-looking offset structures are present.

Examples include shop messages, `サウンドモード`, `はやい / ふつう / おそい`, terrain labels and the kana chart. Pointer/index ownership has not yet been established, so these resources remain read-only in the translation tool.

### IDs413–418 and 480

- IDs413, 415, 417: mixed binary resources with coherent stage/title strings.
- ID416: tutorial/help text.
- ID418: dialogue mixed with non-text data.
- ID480: staff-roll labels/titles.

These require separate format and pointer tracing; do not use the three existing inserters on them.

### SLPS_014.65 executable static text

Confirmed approximate file-offset regions:

| Offset range | Contents |
|---|---|
| `0x0ACC–0x0DBC` | Unit/faction labels |
| `0x0F0C–0x10A8` | Character/unit names |
| `0x01204–0x01580` | Skill, equipment and item names |
| `0x01804–0x019A6` | Shopkeeper dialogue and shop prompts |
| `0x01924–0x0231C` | Map labels and memory-card/save/load/system messages |
| `0x01D64` | Game title |
| `0x4B0C8–0x4B1F8` | CP932/full-width glyph/character table |

These are confirmed text locations, not confirmed pointer-table formats. Code/data references must be mapped before an EXE inserter is implemented.

### STELLA.XA

No coherent Japanese text bank or pointer structure has been confirmed. Keep the XA file out of the translation path until its sector/channel structure is parsed.

## 8. Japanese tool v0.4.0

The complete editable source, Russian guide, regression tests and fixture are stored in `tools/Japanese_Text_Tools_0.4.0.zip`.

Supported commands include:

- BE16 banks: `validate-be16`, `dump-be16-range`, `insert-be16-range`.
- Event banks: `validate-event-be16`, `dump-event-be16-range`, `insert-event-be16-range`.
- Nested banks: `validate-nested-le16`, `dump-nested-le16-range`, `insert-nested-le16-range`.
- Inventory: `scan`.

Each JSON dump includes the source resource SHA-256. Inserters reject stale dumps, preserve opaque fields, keep the pointer count fixed and write into a new work directory rather than modifying the source work directory.

## 9. Reproducible verification results

Original `EPICA.BIN` SHA-256: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.

- Outer LZSS self-test: **56/56** known profiles passed.
- Full extraction: **702/702** resources extracted.
- Original no-op `pack --base`: byte-identical to the original EPICA container.
- Format A: **52/52** BE16 banks validated; no-op dump/insert matched byte-for-byte on all 52.
- Format B: **56/56** event banks validated; no-op dump/insert matched byte-for-byte on all 56.
- Format C: **26/26** nested banks validated; no-op dump/insert matched byte-for-byte on all 26.
- Nested ID488 expansion test: resource size `229,580 → 229,588`; next inner pointer `0x5D → 0x65`; all nine later segments remained byte-identical and every outer offset was updated by 8.
- Event ID123 expansion test: resource size `5,148 → 5,166`; next block pointer `0xE2 → 0xF4`; all other 89 blocks retained text, prefix and suffix.
- Both modified test containers passed EPICA directory validation after repacking; the 702-resource directory and EOF marker remained valid.
- Python unit tests: **9/9 passed** (all three pointer formats, no-op rebuilds, longer strings, stale-dump rejection and locked-record preservation).

The combined three supported families contain **7,920 editable CP932 records** (3,560 + 3,194 + 1,166). This count is format-based; it does not include static pools, mixed script streams or text-like XA candidates.

## 10. Limits and next research steps

1. **CP932 is not a Russian output codec.** Cyrillic letters cannot be represented in CP932. Before a Russian translation build, map the game's font/glyph indices and create an explicit, verified byte-to-glyph codec. Do not insert CP1251 or arbitrary bytes.
2. The three inserters support only IDs357–408, 120–175, and the 26 nested resources listed above. Other confirmed text families remain read-only.
3. Next executable research target: map pointer/index references to the static pools in `SLPS_014.65`, especially offsets `0x0ACC–0x0231C` and the glyph table around `0x4B0C8`.
4. Then inspect ID0–3 resource pointer/index tables and the mixed formats in IDs413–418/480.
5. Keep `STELLA.XA` outside the translation path until its XA sectors and any non-audio data channels are explicitly identified.

**Durable checkpoint:** this Markdown, the EPICA unpacker package and the Japanese v0.4.0 package are the saved baseline. Add new findings here; do not rely on chat-only summaries or temporary workspace files.
