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

The dumper/inserter preserves each one-byte prefix and suffix. It rebuilds the complete BE16 table when a translation changes length. Text encoding is CP932; the codec itself supports all 66 Russian letters, but the original font table still needs the ID5 bitmap extension documented in `docs/RUSSIAN_FONT_SUPPORT.md`.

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

The meaning of the three-byte per-block prefix is not assigned. It is treated as opaque metadata and never altered. The 56-resource parser was validated in full; the dumper/inserter preserves record count and recalculates the BE16 block offsets after text expansion. The text encoder uses CP932 and accepts Cyrillic; display in the original executable requires the corresponding glyph bitmaps in resource ID5.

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

The complete editable source package is committed in Git at:

- `tools/Japanese_Text_Tools_0.4.0.zip` — source, Russian guide, regression tests and text fixture.
- Inside the archive: `tools/japanese/jp_text_tool.py`, `tools/japanese/README_RU.md`, `tools/japanese/tests/test_pointer_format.py`, `tools/japanese/tests/test_verified_formats.py`, and `tools/japanese/tests/fixtures/id0357.hex`.

The ZIP is a convenience package; it contains the editable Python source, not a compiled-only executable. Extract it at the repository root to recover the `tools/japanese/` tree. The outer EPICA unpacker source remains available in `tools/EPICA_Unpacker.zip`.

Supported commands:

- BE16 banks: `validate-be16`, `dump-be16-range`, `insert-be16-range`.
- Event banks: `validate-event-be16`, `dump-event-be16-range`, `insert-event-be16-range`.
- Nested banks: `validate-nested-le16`, `dump-nested-le16-range`, `insert-nested-le16-range`.
- Inventory: `scan`.

The tool uses CP932 and can encode the complete Russian alphabet, including Ё/ё. The exact mapping is covered by `tools/japanese/tests/test_cyrillic_cp932.py`. This text-byte support does not create bitmap glyphs; see `docs/RUSSIAN_FONT_SUPPORT.md`.

Each JSON dump includes the source resource SHA-256. Inserters reject stale dumps, preserve opaque fields, keep the pointer count fixed, recalculate the relevant pointer tables, and write into a new work directory rather than modifying the source work directory. Event records classified as `empty` or `locked` are retained without translation.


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

1. **CP932 already encodes Russian.** The 66 letters map to byte pairs `8440–8460`, `8470–847E` and `8480–8491`. The missing piece is the original ID5 glyph bitmap mapping; see `docs/RUSSIAN_FONT_SUPPORT.md`. Until ID5 is extended, the original renderer maps these characters to glyph 0. Do not use CP1251 or arbitrary byte substitutions.
2. Inserters A/B/C cover IDs357–408, 120–175, and the 26 original nested resources. D now additionally supports 192 inner-LZSS resources (4,220 nested pointer records) via the existing nested LE32/LE16 builder. Other confirmed text families remain outside these inserters.
3. Next executable research target: map pointer/index references to the static pools in `SLPS_014.65`, especially offsets `0x0ACC–0x0231C` and the glyph table around `0x4B0C8`.
4. Then inspect ID0–3 resource pointer/index tables and the mixed formats in IDs413–418/480.
5. Keep `STELLA.XA` outside the translation path until its XA sectors and any non-audio data channels are explicitly identified.

**Durable checkpoint:** this Markdown, the EPICA unpacker package and the Japanese v0.4.0 package are the saved baseline. Add new findings here; do not rely on chat-only summaries or temporary workspace files.


---

# Checkpoint 2026-12-10 — статические таблицы ID0–3 и адресация SLPS_014.65

Этот раздел добавлен после сверки текущих утверждений с локально извлечёнными оригиналами. Он сохраняет конкретные диапазоны, значения указателей и исправления предыдущих интерпретаций. Все смещения ресурсов ниже — **file offset внутри отдельного извлечённого EPICA resource**, если явно не указано иное.

## Проверенные входные данные

Исходный PS-X EXE:
- File: `SLPS_014.65`
- Size: `346,112 = 0x54800`
- SHA-256: `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`

Извлечённые ресурсы:
- ID0: size `0x23F88`, SHA-256 `d75fcaa72eba7ebed44565663aa4dc2a41d7d35ea65f911b080a81330a3a0424`.
- ID1: size `0x2C648`, SHA-256 `75e138f35a9a7ba83654eb0fda7cec96b009fc9e3f1c5545878e01e6a45c20d2`.
- ID2: size `0x15C74`, SHA-256 `e6d10cd04cfa54ae4d960a9f81539991b39601ef4dcd88602aee8a333ce9b618`.
- ID3: size `0x1A438`, SHA-256 `ee7a8a03d5e09b1f3aad94a4379e11b41b391d872e915ced7ce85f3bf13dee5a`.

## 1. ID0 — 95 LE32 absolute RAM pointers

**Confirmed table field range:** `0xBD4–0xD4C`, inclusive; 95 LE32 fields (end-exclusive `0xD50`).

Observed first field:
- Field at resource offset `0xBD4`: value `0x80081B38`.
- Its target string starts at resource offset `0x2DC`.
- Difference `0x80081B38 - 0x2DC = 0x8008185C`.

Thus the candidate/observed address base for this table is `0x8008185C`, with resource offset = pointer − base. All 95 fields fall into **13 distinct pointer values / 13 distinct target offsets**.

Target offsets and basic content check:
- `0x2DC`: CP932 `火の封石レベル２`.
- `0x328`, `0x378`, `0x38C`: target begins with NUL/empty data in the inspected byte range; not confirmed translatable strings.
- `0x3B8`: CP932 `【騎士道が】身につく`.
- `0x3D0`: CP932 `【弾き返し】が身につく`.
- `0x3E8`: CP932 `【受け流し】が身につく`.
- `0x400`: CP932 `【後方威圧】が身につく`.
- `0x418`: CP932 `【前方威圧】が身につく`.
- `0x434`: begins at a suffix, `方位威圧】が身につく`; it is not the start of the full bracketed phrase.
- `0x494`: begins with a space; not yet classed as a standalone string.
- `0x4B4`: CP932 `ように素早くなる `.
- `0x4C8`: CP932 `周りがゆっくり見えてくる `.

Pointer frequency: target offset `0x4C8` is used by 83 of 95 fields; each of the other 12 targets is referenced once. These repeated entries are likely an index/dispatch table, not a flat list of unique translatable strings. Do not treat all 95 fields as independent string slots.

## 2. ID1 — two pointer arrays, mixed targets

### Array A

**Field range:** `0x2B8E8–0x2B954`, inclusive; 28 LE32 fields (end-exclusive `0x2B958`).

Observed:
- 22 fields point to addresses in `0x8006C14C–0x8006C1FC`. Interpreting this local address group with base `0x8006C000` maps them to resource offsets `0x14C–0x1FC`, where the inspected bytes contain debug/format strings such as `GRD_VTX`, `BLSB`, `BLDB_1`, `%03d/%03d`, `JCB=%d`, `JXB=%d`, `JSB=%d`, `JTB=%d`, `%3d`, and `%1d`.
- Six fields point to `0x800976B8`, `0x800976C4`, `0x800976D0`, `0x800976DC`, `0x800976E4`, `0x800976F0`. These do not resolve under the local `0x8006C000` resource base; classify them as external/other-region references until the target memory region is identified.
- The 28 fields contain 26 unique pointer values; `0x8006C1B8` and `0x8006C1B4` each occur twice.

This array is **mixed diagnostic/format metadata**, not a proven Japanese string table.

### Array B

**Field range:** `0x2BFC0–0x2C080`, inclusive; 49 LE32 fields (end-exclusive `0x2C084`).

Observed:
- 17 unique pointer values among the 49 fields.
- The value `0x8006C79C` occurs 33 times.
- Under local base `0x8006C000`, that target is resource offset `0x79C`. The bytes at that position start with the ASCII substring `R! NOT SALLY UNIT`, i.e. a pointer into the English diagnostic `ERROR! NOT SALLY UNIT`, not a standalone Japanese sentence.

**Correction to previous chat note:** the 33 references at `0x8006C79C` do **not** point to `ランディを助ける`. That earlier identification was wrong and must not be used by a dumper or translation map. This array is presently classified as a repeated reference/diagnostic table; its exact runtime purpose remains open.

## 3. ID2 — five segment starts and six pointers into MIPS code

### Initial LE32 table

**Field range:** `0x34–0x44`, five LE32 values.

All five resolve using RAM base `0x8006D000`:
- `0x8006D000` → resource offset `0x0000`.
- `0x8006D0D8` → `0x00D8`.
- `0x8006D1B0` → `0x01B0`.
- `0x8006D1E8` → `0x01E8`.
- `0x8006D228` → `0x0228`.

These are internal segment/section starts. Their semantic names and exact lengths still need to be tied to the consumers.

### Code-target table

**Field range:** `0x17C–0x190`, six LE32 values:
- `0x8006E044` → offset `0x1044`.
- `0x8006E048` → `0x1048`.
- `0x8006DFC4` → `0x0FC4`.
- `0x8006DFD0` → `0x0FD0`.
- `0x8006E030` → `0x1030`.
- `0x8006E044` → `0x1044` again.

These targets are aligned MIPS instruction addresses, not text-string starts. Byte/word checks:
- ID2+`0x0FC4`: bytes `03 00 40 10`, little-endian word `0x10400003` (MIPS `beq` form).
- ID2+`0x0FD0`: `ff ff 05 24`, word `0x2405FFFF` (`addiu a1,zero,-1`).
- ID2+`0x1030`: `b2 00 12 24`, word `0x241200B2` (`addiu s2,zero,0xB2`).
- ID2+`0x1044`: `3f 00 02 24`, word `0x2402003F` (`addiu v0,zero,0x3F`).
- ID2+`0x1048`: `10 00 02 a6`, word `0xA6020010` (`sh v0,0x10(s0)`).

**Implication:** ID2 combines pointer-bearing data with executable overlay code. It is unsafe to assume all pointers in ID0–3 target strings. Any ID2 size-changing translation would need a format-aware relocation pass for both data pointers and instruction-embedded addresses, after the consumer/loader has been traced.

## 4. ID3 — pointer-array aggregate, exact map still pending

The previous scan identified **596 valid pointer fields across the arrays mapped in ID3**, resolving to 16 distinct target addresses classified as strings or string fragments. The first directly rechecked array fragment is at `0x1CC–0x1E0`:
- `0x1CC`: `0x8006EE4C`
- `0x1D0`: `0x8006EE6C`
- `0x1D4`, `0x1D8`, `0x1DC`: `0x8006EF74`
- `0x1E0`: `0x8006EF58`

The common RAM base and the complete list of array ranges/target offsets have not been transcribed into this checkpoint yet. Therefore 596/16 is retained as a previous scan result, not a final relocation map. ID3 remains read-only in the translation tool until that exact map is restored and revalidated.

## 5. SLPS_014.65 — correct file-offset / RAM / JAL mapping

The PS-X EXE header was parsed directly:
- Signature: `PS-X EXE`.
- Header `text_addr` at file `0x10`: `0x80042D24`.
- Header `text_size` at `0x14`: `0`.
- Header `data_addr` at `0x18`: `0x80010000`.
- Header `data_size` at `0x1C`: `0x54000`.
- Executable file length: `0x54800`.

The loaded body is the file range `0x800–0x547FF`. The correct conversion is:

```text
RAM address = 0x80010000 + (file_offset - 0x800)
file_offset = 0x800 + (RAM address - 0x80010000)
```

Example: virtual address `0x8001ED68` maps to EXE file offset `0xF568`, **not** file offset `0x1ED68` and not `0xED68`.

### MIPS J/JAL address rule

For a MIPS J/JAL instruction at PC:
```text
target = ((PC + 4) & 0xF0000000) | ((instruction & 0x03FFFFFF) << 2)
```

The encoded 26-bit field is not itself a file offset. Convert the fully reconstructed runtime target back through the PS-X EXE formula above. If a disassembler omits the `0x80000000` segment prefix, restore it using the actual PC+4 high nibble before calculating an EXE file location.

### Disassembler limitation recorded

The installed LLVM 17 build lists a MIPS target, but `llvm-objdump -D` does not accept the raw PS-X EXE or arbitrary extracted `.bin` resources as object files; the system GNU `objdump` build has no MIPS backend. Therefore the exact EXE code xrefs from/to the ID0–3 tables are **not yet closed**. The J/JAL formula and file/RAM conversion are documented; do not mark a particular function as owner until instructions are decoded from a correctly wrapped/loaded body and the references are verified.

## 6. Consequences for translation tool / current read-only boundary

- **Writable and tested:** IDs357–408 (BE16 bank), IDs120–175 (event block bank), and the 26 nested LE32/LE16 resources listed in section 6 of this document.
- **Not writable yet:** ID0–3 and SLPS_014.65 pools. They contain absolute RAM pointers, mixed string/data/code targets, repeated pointers and possible substring targets. A generic dumper/inserter that merely moves the text bytes would corrupt these structures.
- For ID0, the 95-field table is a repeated string/index dispatch table; do not emit 95 independent editable records.
- For ID1, keep its two arrays separate and do not classify the 33 references to `0x8006C79C` as Japanese text.
- For ID2, mark code targets at offsets `0xFC4`, `0xFD0`, `0x1030`, `0x1044`, `0x1048`; a relocator is required if any segment moves.
- For ID3, restore the 596 field locations and base before implementation.
- No changes to original resources or EXE have been written; this checkpoint is documentation/analysis only.

**Next exact actions:** (1) reconstruct a MIPS-capable disassembly of the PS-X EXE body using `data_addr=0x80010000`; (2) map every code xref to the ID0/1/2/3 table addresses; (3) trace the resource loader and overlay base/relocation rules; (4) only then design an EXE/resource inserter with pointer and instruction fixups.

## 11. Recovery and verification checkpoint — 2026-12-10

The Japanese text dumper/inserter has been restored as an editable v0.4.0 source package and committed to `main` at `tools/Japanese_Text_Tools_0.4.0.zip`. This replaces the earlier state where the document described v0.4.0 but the Git tree only contained the outer EPICA unpacker archive.

The recovered source was run against the original `EPICA.BIN` with SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`:

- Format A: **52/52** BE16 banks and **3,560** records validated. Parsing and rebuilding without edits was byte-identical for every bank.
- Format B: **56/56** event banks and **3,238** pointer slots validated: **3,194 editable**, **42 empty**, **2 locked**. No-op rebuilds were byte-identical.
- Format C: **26/26** nested LE32/LE16 banks and **1,166** strings validated. No-op rebuilds were byte-identical; all later opaque segments were preserved.
- Length-change regression: ID172 event record expansion moved subsequent block pointers. ID488 nested-bank expansion changed size from **229,580** to **229,588** bytes, moved the next inner pointer from `0x5D` to `0x65`, updated following outer segment offsets by eight bytes, and left all nine later segments byte-identical.
- End-to-end no-op repack was run independently for A, B and C. All three rebuilt `EPICA.BIN` files had the same SHA-256 as the original.
- Python regression suite: **8/8 tests passed**.

The tool's default codec is CP932. It does not encode Cyrillic; Russian insertion remains blocked until the game's actual glyph/character mapping is identified. Do not write CP1251 or substitute arbitrary bytes.

**Handoff rule:** preserve `tools/Japanese_Text_Tools_0.4.0.zip` in Git. Its Python sources, README, tests and fixture are editable after extraction. Do not replace it with an incomplete archive or treat the chat history as the only copy. Continue documenting new pointer formats in this file and add corresponding regression fixtures/tests before enabling another inserter.

## 12. Windows BAT workflow — 2026-12-10

Ready-to-run Windows scripts and Russian instructions are committed under `tools/windows/`. From a Git clone, run `PREPARE_TOOLS.bat` first to extract the two committed tool archives into their working source folders:

- `00_CHECK_PYTHON.bat` — verify Python 3.9+.
- `01_TEST_ORIGINAL_EPICA.bat` — test the original container's known LZSS resources.
- `02_UNPACK_EPICA.bat` — unpack the 702-resource EPICA container.
- `03_SCAN_JAPANESE.bat` — create the Japanese text inventory.
- `04_DUMP_ALL_TEXT.bat` — validate and dump all three supported text families.
- `05_INSERT_ALL_AND_PACK.bat` — apply A, B and C in sequence and build `EPICA_TRANSLATED.BIN`.
- `06_VERIFY_TRANSLATED.bat` — self-test, unpack the result again and revalidate all pointer families.
- `07_RUN_TESTS.bat` — run the Python regression tests.
- `README_RU.md` — Russian usage guide.

All scripts run relative to the repository root and expect the original `EPICA.BIN` there. They refuse to overwrite existing work/output directories. The Windows workflow was exercised end-to-end on a copy of the original container: 52 + 56 + 26 dumps, chained no-op insertion, container repack, second unpack, all three validators, and 8/8 regression tests passed. The no-op output SHA-256 matched the original.

The inserter still uses CP932. Cyrillic output is not supported until the game's glyph mapping is established; do not use CP1251 or manually substitute bytes.


## 12. Russian font mapping checkpoint

The full CP932 Cyrillic path and ID5 resource-extension layout are recorded in `docs/RUSSIAN_FONT_SUPPORT.md`. This supersedes the earlier incorrect statement that CP932 cannot encode Russian: the existing text encoder already supports all 66 letters. The original ID5 lookup table currently maps those 66 code positions to glyph 0. The proposed extension adds 66 12×13 1bpp glyphs with IDs 1470–1535 and fits in the existing 0xF000 font buffer. Runtime rendering remains untested until actual glyph artwork is inserted.

## 13. Corrected Photoshop source extraction and CP932 Russian insertion

The first supplied image is the pirate Russian chart; the second is the English original. Both are 168×256. The earlier 224-cell 7-wide + 7-narrow grid was wrong: it included margin/separator strips and used the wrong vertical pitch for the wide region.

Correct geometry:
- Wide: six columns, 16×15 cells, x=16+16*c, y=15*r; 96 total.
- Narrow: six columns, 8×16 cells, x=120+8*c, y=16*r; 96 total.
- x=0..15 and x=112..119 are not glyph columns.

A grayscale absolute-difference threshold >48 finds 45 changed wide + 42 changed narrow = 87 changed cells among 192, with 3,192 pixels above threshold. The fixed archive contains these 192 aligned crops, English reference pairs, 66-letter CP932 target mapping, blank 176×120 BMP and post-Photoshop importer. Old crops and their 224-cell contact sheets are superseded.

The original ID5 primary font has 1,470 12×13 1bpp glyphs. The 66 CP932 Cyrillic entries (lookup 564–596 and 612–644) remain blank and are assigned new glyph IDs 1470–1535 by the post-Photoshop tool. The importer passed a synthetic-glyph repack/re-unpack test; the real hand-edited glyph art and runtime display remain untested.

Fixed archive: CP932_Russian_Font_Photoshop_Pack_FIXED.zip. SHA-256: 65afbe4538a5c2867a547da2c6a43a4a9981d9345b2b86525d89f948a8c4bb1f.
Detailed coordinates and procedure are in docs/RUSSIAN_FONT_SUPPORT.md, sections 8 and 12, and tools/font/README_RU.md.

## 15. Latest correction: full 224-cell chart

## 2026-12-10 correction — full 224-cell font chart restored

The previous 192-cell extraction was wrong. It incorrectly dropped the first wide column (x=0..15), dropped the first narrow column (x=112..119), and used a 15-pixel vertical pitch in the wide block. Both first columns are real glyph cells. Both blocks have a 16-pixel row pitch.

The complete 168×256 image is tiled into two exact regions:
- Wide block: x=0..111, 7 columns × 16 rows, each 16×16. Crop x=16*c, y=16*r; c=0..6 and r=0..15. Total 112.
- Narrow block: x=112..167, 7 columns × 16 rows, each 8×16. Crop x=112+8*c, y=16*r; c=0..6 and r=0..15. Total 112.
- No rows or columns are excluded. Both first columns and all rows r00–r15 are present. Blank-looking cells remain in the manifest as reserved/empty positions.

Source attribution is unchanged: first uploaded image is pirate Russian; second is English original.

Per-cell absolute grayscale difference >48: 53 wide + 43 narrow = 96 changed cells, 3,279 pixels. Full extraction contains 224 Russian crops and 224 corresponding English reference crops.

Use only CP932_Russian_Font_Photoshop_Pack_FULLGRID.zip. SHA-256: a014cff7f890d1693e686431a66ba56d73ebf07f711d7f750309c616ad35f261. The archive has 2,770 entries and passed ZIP CRC validation. Every saved crop was checked pixel-for-pixel against the exact source image region.

The earlier 192-cell pack and all prior grids are superseded. The CP932 66-target Photoshop sheet and importer are unchanged. Screenshot crop coordinates are visual locations, not character-code assignments. Actual artwork and in-game rendering remain untested.

## 2026-12-10 final geometry correction — wide crop is 16×15, row pitch is 16

The previous FULLGRID pack still used 16×16 for the wide crop. The actual wide glyph crop is **16×15**, while the row pitch is **16px**. The narrow crop is **8×16**, also with a 16px row pitch. Do not confuse crop height with vertical pitch.

Exact complete source grid (both screenshots are 168×256):
- Wide: 7 columns × 16 rows; crop 16×15; x=16*c, y=16*r; the last scanline of each 16px pitch is excluded from the wide crop.
- Narrow: 7 columns × 16 rows; crop 8×16; x=112+8*c, y=16*r.
- Total: 112 wide + 112 narrow = 224 cells. No rows or columns are omitted.

The new archive is CP932_Russian_Font_Photoshop_Pack_FULLGRID_WIDE15.zip.
- Wide crop count: 112; each PNG is exactly 16×15.
- Narrow crop count: 112; each PNG is exactly 8×16.
- Matching English reference crops: 224.
- All 448 saved Russian/English crops were compared pixel-for-pixel with their exact source coordinates.
- At absolute grayscale difference >48: 52 wide + 43 narrow = 95 changed cells; 3,140 differing pixels.
- ZIP: 2,770 entries; CRC validation passed.
- SHA-256: b3562ead154805213b9a1d9ef66a240a48c51450950191d621a5184be491bb0b.

This supersedes CP932_Russian_Font_Photoshop_Pack_FULLGRID.zip and every earlier geometry version. Only use the FULLGRID_WIDE15 archive. The CP932 66-letter target map and post-Photoshop importer are unchanged. Real Russian glyph artwork and in-game rendering are still pending.
## 13. Corrected checkpoint 2026-12-11 — resources 481–487 have inner LZSS

### Correction of the previous raw classification

The earlier conclusion that IDs481–487 were uncompressed raw resources was wrong. The EPICA container manifest's raw label only meant the outer container extractor had no matching outer codec preset. The payload itself contains a second, resource-level LZSS stream. The previous CP932 fragment scan was therefore operating on compressed LZSS tokens; its output was not a dialogue dump and is withdrawn.

ID482 confirms the missed layer directly. Its compressed payload begins:

    02 2C BB C0 DC 02 00 00 C0 0A 00 00 00 8C 27 00 ...

Decoding the first four output bytes gives a dynamic header size of 0x2C. The decoded header contains ten ascending LE32 segment boundaries, with final boundary 0x41840. Decoding exactly to 0x41840 consumes the complete 176,823-byte compressed resource. The first Japanese text then appears at decoded offset 0x338.

### Corrected resource LZSS detection

Added tools/epica/unpack_resource_lzss.py. It does not depend on the initial compressed token bytes or a magic signature. It accepts a resource only if the decoded dynamic header is sane and self-consistent, all segment boundaries are strictly increasing, the last boundary is within a size limit, a full decode matches the header-only decode, and the LZSS decoder consumes every compressed byte exactly.

On the supplied original Japanese EPICA.BIN, this strict test identifies **192 inner-LZSS resources**. The resource ID set is pinned in the helper as a regression guard. Their aggregate payload sizes are 22,493,242 compressed bytes and 30,603,556 decoded bytes.

### Actual decoded output for 481–487

| ID | Compressed bytes | Decoded bytes | Header | Segments | Japanese text runs | First decoded text |
|---:|---:|---:|---:|---:|---:|---|
| 481 | 174,533 | 201,792 | 0x28 | 9 | 95 | ランディ @ 0x266 |
| 482 | 176,823 | 268,352 | 0x2C | 10 | 177 | レジーナ @ 0x338 |
| 483 | 129,670 | 189,432 | 0x20 | 7 | 41 | フォークナー @ 0x1C2 |
| 484 | 146,987 | 178,724 | 0x30 | 11 | 146 | ジュリエ @ 0x476 |
| 485 | 244,880 | 376,012 | 0x40 | 15 | 253 | ランディ @ 0x770 |
| 486 | 134,453 | 220,656 | 0x20 | 7 | 59 | フォークナー @ 0x1BE |
| 487 | 171,109 | 306,016 | 0x30 | 11 | 121 | カモーシュ @ 0x18C |
| **Total** | **1,178,456** | **1,632,220** | — | — | **892** | — |

ID482 first decoded dialogue:

    レジーナ
    「災難だったね。
    ジュリエ
    「私はアバロン公国軍の
    　ジュリエと申します。
    レジーナ
    「私はレジーナ。よろしくね！
    ランディ
    「アバロンって言うと王国と
    　同盟を結んで帝国と戦ってる

ID481 first decoded dialogue:

    ランディ
    「いつまでたってもけいこばかり！
    「俺も強くなった事だし
    　もういいじゃないか！

### Japanese dumper correction

Added tools/japanese/dump_lzss_dialogue.py. It requires the postprocessed manifest and extracts CP932 strings only from fully decoded segments. It writes JSON/TXT and summary.csv. For the 481–487 set the output contains 892 Japanese strings. Running the option --all-resource-lzss on all 192 validated resources yields 16,349 Japanese text runs; all 192 resources contain at least one Japanese text run.

The штатный flow is now:

1. tools/windows/02_UNPACK_EPICA.bat runs the outer EPICA unpacker and then the new resource-level LZSS decoder.
2. tools/windows/04_DUMP_ALL_TEXT.bat rechecks the second stage, runs the unchanged A/B/C pointer-bank workflows, and writes the actual dialogue dump to dumps_D_lzss_dialogue.

The previous dump_jp_fragments.py / dumps_D_fragments route was removed. It must not be used or cited as a fix.

### Verification

- Dynamic-header detection on the original EPICA work directory: 192 resources.
- Decoded Japanese text output for IDs481–487: 892 strings.
- All-192 text pass: 16,349 strings.
- No-op pack of the full EPICA work directory: packer detected no changes and copied the original EPICA.BIN byte-for-byte; source and rebuilt SHA-256 both `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- New local tests: 2 resource-LZSS tests and 3 Japanese dialogue-dumper tests passed; the existing A/B/C Japanese pointer-bank tests also pass.
- GitHub Actions workflow for Linux and Windows added for the new LZSS and dialogue-dump tests.

### Remaining open work

The inner LZSS layer and Japanese dialogue extraction are decoded. Structured text banks in all 192 validated inner-LZSS resources are now editable through the existing nested LE32/LE16 parser/builder: its string pointers and segment directory are rebuilt before LZSS recompression. This path does not reinterpret opaque segments or require a complete script-opcode grammar. Other command-stream families outside these validated nested banks remain open for research.
### Standard workflow coverage update

The final Windows `04_DUMP_ALL_TEXT.bat` now invokes `dump_lzss_dialogue.py --all-resource-lzss`; its `dumps_D_lzss_dialogue` output therefore covers all 192 resources passing the inner-LZSS checks. The measured result on the original Japanese image is 16,349 Japanese text runs. For a focused dump of 481–487 only, use `--start 481 --end 487`; that selection yields 892 runs.

### 2026-12-11 — обратное сжатие динамических LZSS-ресурсов

В tools/epica/epica_tool.py добавлена обратная ветка для decode_mode=dynamic-header-final-boundary. После изменения decoded-файла packer валидирует размер динамического заголовка, все LE32 границы сегментов (строго возрастают; последняя равна длине файла), выполняет LZSS-сжатие и контрольное полное декодирование. Исходные сжатые payload неизменённых ресурсов переиспользуются побайтно.

Проверен end-to-end настоящий EPICA.BIN: в ID482 заменены два байта первого CP932-глифа (レ → ユ) без изменения длины; pack собрал контейнер, после повторной внешней распаковки и декодирования внутреннего LZSS ID482 совпал с изменённым decoded-файлом побайтно. Изменился только ресурс 482; размер контейнера остался 46,120,960 байт.

Добавлены тесты на повторное сжатие после правки равной длины, после изменения длины с обновлённой конечной границей и на отказ при устаревшей границе. Командная грамматика, перестройка сегментов при переводах другой длины и релокация внутренних указателей остаются отдельной незакрытой задачей; один лишь pack не делает text dumper inserter-ом.


### 2026-12-11 — применён существующий nested LE32/LE16 inserter к 192 внутренним LZSS-ресурсам

Предыдущая пометка read-only была ошибочной. После декомпрессии внутреннего LZSS все 192 ресурса проходят существующий jp_text_tool.py nested parser; всего найдено 4 220 реальных NUL-terminated pointer-записей. Каждый no-op вызов build_nested_le32_le16_bank возвращает исходный decoded-файл байт-в-байт.

Добавлен адаптер tools/japanese/lzss_nested_text.py: он создаёт редакторские JSON, делегирует пересборку jp_text_tool.py, проверяет SHA/metadata до вставки, сравнивает восстановленные строки, сохраняет остальные сегменты и выдаёт отчёт. В штатный Windows pipeline D добавлен после существующих A/B/C inserter и перед epica_tool.py pack.

Подтверждён variable-length end-to-end тест на оригинальном EPICA.BIN: первая запись ID482 удлинена на 10 байт. Existing builder пересчитал последующее LE16-relative offset и все последующие LE32 segment ends; непрозрачные сегменты сохранились. epica_tool.py pack пересжал изменённый payload; повторные outer unpack + inner LZSS decode + verify подтвердили resource_count=192, record_count=4220, verified_translated_records=1. Изменён только ресурс 482.

CP932-fragment dumper с 16 349 runs оставлен диагностическим. Редактировать нужно dumps_D_lzss_nested — 4 220 записей из действующих LE16 pointer-таблиц. Это устраняет ошибочную предыдущую инструкцию, будто 481–487 остаются read-only.

Windows steps 04_DUMP_ALL_TEXT.bat, 05_INSERT_ALL_AND_PACK.bat, 06_VERIFY_TRANSLATED.bat и CI workflow подключены к этому порядку. Новые tests проверяют variable-length insert, inner pointer shift, preserved opaque segment, no-op byte equality и verification after simulated fresh manifest.


### Current implementation checkpoint — commits and CI

Implementation commit: 0ccd89ed46be7e90f42dfbe1f2fa86874d280dcf (adapter, tests, Windows dump/insert/verify BATs and CI integration). Documentation/handoff cleanup commit: 3dafe8175fb7210288e7977deb78660bc6ceeed2.

GitHub Actions run 48690774546 completed successfully on ubuntu-latest and windows-latest. Each runner extracted jp_text_tool.py from the bundled Japanese tools archive, then passed the inner LZSS decoder tests, dialogue dump tests and nested inserter pipeline tests.

Local full-original integration was also rerun: one variable-length ID482 string edit was inserted; the existing builder recalculated LE16 pointer and LE32 segment tables; the inner LZSS packer and outer EPICA pack completed; a fresh outer unpack + all-192 inner decode + verify reported resource_count=192, record_count=4220, verified_translated_records=1.
