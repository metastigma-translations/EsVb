# Raw dialogue prefix analysis — checkpoint 2026-12-12

Status: **resource format and extraction are verified; runtime meaning of the 3-byte record prefix is not yet proven.**

This is the durable research checkpoint for the next reverse-engineering session. Continue from the exact state below; do not repeat the resource scan or treat the rejected code locations as open candidates unless new cross-reference evidence appears.

## 1. Resource family and extraction format — verified

The raw CP932 dialogue family is resources **ID120–ID175** in the supplied original Japanese EPICA.BIN (56 resources).

Each resource uses this layout:

| Relative offset | Field | Interpretation |
|---|---|---|
| +0x00 | BE u16 | Resource type; value is 4 |
| +0x02 | BE u16 | Offset of the pointer table, relative to resource start |
| table+0x00 | BE u16 | Byte length of the pointer table; also the first record pointer |
| table+0x02... | BE u16[] | Record pointers, relative to the beginning of the table |

The first table value must be even. pointer_count = table_size / 2. Pointers are nondecreasing. Equal pointers are valid aliases and must retain their individual table indices.

Validation across IDs 120–175:

- 56/56 resources match the type-4 layout.
- 3,238 pointer-table entries.
- 3,196 unique target offsets.
- 42 repeated pointer entries (aliases).
- 3,195 targets contain a 3-byte prefix; one target is the single-byte terminal marker 00.
- 3,007 unique targets contain printable CP932 text.
- The other 189 unique targets are blank, service/control-only or terminal records; do not export them as ordinary dialogue lines without checking their raw bytes.

The record target is resource_start + pointer_table_offset + pointer_value.

### ID120 worked example

- Resource stored at EPICA.BIN+0x4B9000, stored size 0x586.
- Pointer table at resource +0xE6.
- First table value 0x0080, so there are 64 u16 pointer entries.
- Pointer 0x00BC targets resource offset 0xE6 + 0xBC = 0x1A2.
- The three prefix bytes are at resource +0x1A2..+0x1A4; the speaker text starts at +0x1A5.
- Speaker 帝国兵２ starts at absolute EPICA.BIN+0x4B91A5.
- Opening quote starts at +0x1AF (absolute 0x4B91AF).
- Dialogue text starts at +0x1B1 (absolute 0x4B91B1).
- Second line starts at resource +0x1C3 (absolute 0x4B91C3).
- The prefix for this record is 00 00 01.

Original CP932 text (CRLF and the leading full-width space are significant):

~~~text
帝国兵２\r\n「この村に想機は\r\n　この２機しか無いようです。
~~~

The bytes 0D 0A are real CRLF. The leading ideographic space is 81 40; full-width ２ is CP932 82 51.

## 2. Extraction implementation and preservation guarantees

Implementation: tools/epica/raw_dialogue_tool.py

Tests: tools/epica/tests/test_raw_dialogue_tool.py

Documentation/catalog: docs/EPICA_RESOURCE_CATALOG.md

Command:

~~~bat
py -3 tools\epica\raw_dialogue_tool.py extract EPICA.BIN -o RawDialogue --ids 120-175
~~~

For each resource the tool emits:
- raw_dialogue_NNN.json: header, pointer table, each table index, unique target mapping, original raw_hex, three-byte prefix, CP932 text preview and absolute file offset.
- raw_dialogue_NNN.txt: readable UTF-8 preview; original line breaks and full-width spaces are retained.
- raw_dialogue_manifest.json: selected/extracted IDs and skipped-resource reasons.

The JSON raw_hex is authoritative. The preview removes **exactly one final 00 byte** from a record before CP932 decoding. It does not trim internal NUL bytes, CRLF, ideographic spaces or punctuation. Equal pointers are represented as separate pointer-table entries referring to the same unique record; they are not discarded.

Validation recorded for the original supplied file: all 56 resources parsed; reconstructed target/data regions matched the original bytes. Six synthetic regression tests cover CP932/CRLF/ideographic-space preservation, duplicate pointers, embedded NUL handling, the single-00 terminal marker, malformed type/pointer ordering and invalid CP932.

## 3. Three-byte prefix — observations, not yet semantic decoding

The prefix is stored immediately before the text/speaker body. Do not remove it or treat it as CP932.

Observed value domains across the 3,195 prefixed targets:
- byte 0: values 0 through 5;
- byte 1: values 0 or 1;
- byte 2: values 0 or 1;
- 23 of the 24 combinations in those domains occur; 03 00 00 was not observed.

For the 3,007 printable-text records, observed counts of bytes 1 and 2:

| Byte 1 | Byte 2 | Count |
|---:|---:|---:|
| 01 | 00 | 1,289 |
| 00 | 01 | 1,249 |
| 01 | 01 | 455 |
| 00 | 00 | 14 |

Exactly one of the two flags is set in 2,538/3,007 (84.4%) text records. The flag pair is not equivalent to “speaker name present/absent”; speaker names occur in all four pairings. It is also not a simple marker for an opening 「 or a punctuation category.

Same/similar text can occur with different prefixes, so the prefix is not an intrinsic property of the text string. In multi-speaker passages the pair sometimes changes between speakers and may persist over following unnamed lines. This supports a per-record scene/presentation context, but does not prove a left/right portrait, channel, actor slot or any other specific display meaning.

### Tentative correlation for byte 0 — hypothesis only

The following correlations were observed in the text, but no runtime branch has yet confirmed their effect:

| Byte 0 | Textual tendency observed |
|---:|---|
| 1 | exclamations |
| 2 | pauses, hesitation, ellipses |
| 3 | approval, taunt, battle challenge |
| 4 | surprise or confusion |
| 5 | alarm, anxiety or defeat |
| 0 | common/default-looking lines |

Do not label these values as emotions, face IDs, voice IDs or portrait IDs in the extractor or translation data yet. They may instead be animation, expression, line mode, scene state or another per-record parameter.

Named examples observed in the current data review:
- In resource ID127 many support/reassurance lines use 01 01 in the flag pair.
- In resource ID150, some guard/Latta lines use 00 01 while Russell/Sharon lines use 01 00; this is an observed correlation, not proof of speaker-slot semantics.
- Thomson was observed frequently with 00 01, Richard with 01 00; again, not a proven character constant.
- Same text by Randy (including an exclamation and a long ellipsis line) appears with more than one prefix combination.

For the exact ID120 target above, prefix = 00 00 01.

## 4. Runtime locations already checked — do not repeat without new evidence

These were inspected and rejected as the raw type-4 record parser:

| Address | What it actually does / why it is not the parser |
|---|---|
| 0x8003F370 | Separate command/UI polling path. It uses global buffers around 0x80061C24–0x80061C38; adjacent logic checks a 0x07 state mask. No demonstrated link to the raw dialogue pointer table. |
| 0x80019A8C | Iterates nine static triples at 0x80058D3C, checks object availability and builds an allowed-options list. Not dialogue parsing. |
| 0x8001DC18 | Handles a six-state range and updates a battle structure of size 0x84, including fields around +0x30/+0x31. No demonstrated connection to raw resource records. |
| 0x8001F1CC | CP932 text rendering/decoding path. It receives a ready text pointer; it has not been shown to read the three prefix bytes or resolve type-4 pointers. It may be downstream of the eventual parser, but is not the parser evidence needed here. |

Important: the fact that a function handles a six-state range or a structure with byte-sized fields does not link it to the type-4 dialogue prefix. Require a call/data-flow chain from resource 120–175 pointer resolution before making that link.

## 5. Exact next steps — resume here

1. Start from the resource loader used by the game for IDs 120–175. Identify the call site that requests one of these IDs, then follow the returned resource base pointer.
2. Find code that reads the BE u16 at resource +0 (type 4) and the BE u16 at +2 (pointer-table offset), or otherwise prove the resource is passed to a generic type-4 parser.
3. Follow one actual ID120 pointer from the table at resource+0xE6, including the arithmetic yielding resource+0x1A2.
4. Prove the three reads at record+0, record+1, record+2. Follow where each byte is stored and which subsequent functions consume it.
5. Separately prove why the text body is record+3 and how its terminator is handled. The existing CP932 renderer at 0x8001F1CC is a possible downstream consumer to inspect once the caller chain establishes it.
6. Cross-check at least two records with different prefixes and one with a repeated pointer before assigning meanings.
7. Only then update the prefix semantics in this document and add decoded semantic fields to the extractor. Until then keep the prefix as opaque raw bytes.

Do not re-run the exhaustive scan of IDs 120–175, the pointer-table validation, or the three-byte frequency analysis unless the original binary, parser, or evidence changes. The extraction format and raw byte preservation are already covered by the tool and tests.

## 6. Repository state at checkpoint

- Work is on branch research/raw-dialogue-id120-175.
- PR #1 targets main: Add extractor for raw dialogue resources 120–175.
- This checkpoint is intended to be added to that branch; it does not claim that PR #1 is merged.
- No changes were made to the original EPICA.BIN, SLPS_014.65, fonts, glyphs, atlases, or translation content during the prefix analysis.
- Do not silently fold the separate pending outer-LZSS inventory audit into this raw-dialogue change.
