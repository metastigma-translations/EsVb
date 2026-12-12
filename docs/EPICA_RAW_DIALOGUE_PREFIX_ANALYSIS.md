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


## 7. Runtime trace checkpoint 2 — prefix field effects (2026-12-12)

This section supersedes earlier guesses about the three prefix bytes. The pointer-table parser body has been reconstructed, but its active caller is still not established.

### 7.1 Parser-like routine at 0x80094300 — body verified, reachability unproven

Overlay ID1 is loaded with .text at 0x8006BDC0. Its routine at 0x80094300 performs the following operations:

1. Loads the context pointer from global 0x80066628.
2. Uses the dialogue-bank base context + 0x963B4.
3. Reads the BE u16 at bank +2 (pointer-table offset).
4. Selects a BE u16 pointer entry using argument a1 (index multiplied by 2).
5. Adds the signed BE pointer to the table base to obtain the record base.
6. Sets text pointer to record +3.
7. Stores that pointer at the selected display-slot field context + slot*0x38 + 0x14AC.
8. Calls main-EXE helper 0x800205A8 to initialize the associated text/display structure.
9. Reads prefix bytes 0, 1, 2 separately and applies the effects described below.

For ID120, this code's pointer arithmetic is consistent with the previously parsed resource layout: the pointer table is at resource+0xE6, and the target record starts at resource+0x1A2; the text body follows the prefix at +3.

**Reachability warning:** no direct JAL to 0x80094300 and no literal absolute pointer 0x80094300 was found in the main EXE, ID1 code, or scanned raw/decoded resource payloads. ID1 itself contains no jalr instruction. Thus the routine body is valid parser-like code, but its active caller has not been found. Do not yet claim this is the routine used by normal gameplay; it may be an unreferenced/legacy path or be reached through a runtime registration mechanism not yet identified.

### 7.2 Prefix byte 0 — passed to a no-op return stub

At 0x800943C4, the first byte is loaded from record+0 into a1, then jal 0x800775CC is executed.

0x800775CC is the instruction jr $ra at the end of another function, with a nop delay slot. Entering there immediately returns to the caller. No state or memory is modified, and the first-byte argument is not consumed.

Therefore, **on this routine path, prefix byte 0 currently has no demonstrated runtime effect**. Earlier text-based correlations (exclamation, pause, surprise, etc.) remain unproven and must not be used as translation metadata.

### 7.3 Prefix byte 1 — selects a horizontal layout variant

At 0x800943D0, byte 1 is compared with 1:
- when byte 1 is 1, a0 = 0x14;
- otherwise, a0 = 0x3C.

0x80020734 stores this value at +0x10 in a 0x40-byte display/actor subrecord selected by the halfword index at context-slot + 0x14B4; it stores zero at +0x12. The exact meaning of this +0x10 field remains unidentified.

The same byte controls bit 1 of a per-slot word at context + slot*2 + 0x123A:
- byte 1 = 0 -> bit 1 is set;
- byte 1 = 1 -> bit 1 is clear.

The bit-1 readers in ID1 are 0x80092C0C and 0x80092CD8. Both write textured GPU quad vertices. The values prove a 40-pixel horizontal layout shift:

| byte 1 | bit 1 | small quad X | large quad X bounds |
|---:|---:|---:|---:|
| 1 | clear | 0x11E (286) | 0x38..0x130 (56..304) |
| 0 | set | 0xF6 (246) | 0x10..0x108 (16..264) |

The small quad's X origin and the large quad's left/right bounds all move left by exactly 40 pixels when byte 1 changes from 1 to 0. This supports describing byte 1 as a **horizontal layout selector for these graphics primitives**. It does not yet prove which speaker portrait, arrow, or UI object the small quad represents. Avoid assigning left/right speaker semantics until the texture and caller context are identified.

### 7.4 Prefix byte 2 — sets bit 0, reader not found

At 0x800943FC, byte 2 is tested:
- byte 2 = 0 -> bit 0 of context + slot*2 + 0x123A is set;
- byte 2 != 0 -> bit 0 remains clear.

The other writer, at 0x800943F8, first clears the word. The only confirmed readers of 0x123A inside ID1 are the two operations in section 7.3, and both mask only bit 1 (andi ..., 2). The main EXE also has no confirmed access to the context field at this offset. A whole-payload scan found an isolated instruction-shaped byte pattern in raw ID100, but no valid surrounding code or data-flow to the dialogue context; it is not evidence of a bit-0 reader.

Therefore bit 0's purpose remains unknown. Do not label it as speaker visibility, portrait enablement, voice, or text mode.

### 7.5 The interpreter calls to 0x800942F8 are not proof of dialogue parsing

The bytecode interpreter starts at 0x80092E64 and dispatches opcodes through table 0x8006C46C. Five sites call 0x800942F8:

- 0x80093010
- 0x80093088
- 0x80093900
- 0x80093978
- 0x80093C80

These are calls to the final two instructions of a pointer-arithmetic helper beginning at 0x80094294. The tail computes a return value in v0, but at each call site the following instructions overwrite v0 with the script-cursor pointer before using the result. The tail has no memory side effects. These calls therefore do **not** establish an active path from the interpreter to a dialogue record or to 0x80094300.

Keep the interpreter (0x80092E64) and the parser-like routine (0x80094300) as separate subsystems until a real call/data-flow edge is found.

## 8. Next tracing target after checkpoint 2

1. Establish whether 0x80094300 is reached dynamically at all. Search initialization/registration paths for a computed overlay-relative entry (ID1 base + 0x28540) and inspect any callback tables populated at runtime. If no such path exists, classify it as unreferenced/legacy code rather than the live parser.
2. Trace the text/display slot field written at context + slot*0x38 + 0x14AC, starting with consumers of that field and the established helper 0x800205A8, then follow into the CP932 renderer 0x80020050 / 0x8001F1CC.
3. Continue searching for a true bit-0 reader outside ID1, but only accept instructions with a demonstrated base/context pointer and data flow from the 0x123A slot word.
4. Do not repeat the raw resource scan, pointer-table checks, prefix frequency counts, or the already rejected addresses in section 4. Do not promote the text-only byte-0 emotion hypothesis.

## 9. Runtime trace checkpoint 3 — reachability corrections and false callback path (2026-12-12)

This section corrects the earlier tentative description of the scene interpreter wrapper and closes the main-EXE task scheduler as an unrelated graphics path. Treat this section as the current control-flow status.

### 9.1 Critical correction: wrapper 0x800926D4 does not invoke interpreter 0x80092E64

The previous interpretation that wrapper 0x800926D4 obtains an event-cursor result from helper 0x80094294 and then enters the interpreter at 0x80092E64 was incorrect.

Exact instruction behavior:

- At 0x800926F8, the wrapper executes JAL 0x8009428C. But 0x8009428C is the jr $ra epilogue instruction of the preceding lookup function. The preceding instruction at 0x80094288 (move v0,$7) is skipped by a call to 0x8009428C. The delay slot at 0x80094290 restores the stack pointer. Thus this call does not return the lookup result expected by the previous interpretation.
- At 0x8009274C, the wrapper executes JAL 0x80092E5C. But 0x80092E5C is also only jr $ra; its delay slot at 0x80092E60 is nop. This returns directly to the wrapper. It does not enter the interpreter prologue at 0x80092E64.
- Consequently, the current evidence does not show wrapper 0x800926D4 invoking 0x80092E64, nor does it provide a valid event cursor to that interpreter.

The interpreter body at 0x80092E64 and its 41-entry opcode table at 0x8006C46C still exist in ID1, but their live entry path remains unknown. Do not describe the wrapper as their caller.

### 9.2 Pointer resolver 0x80094294 and parser-like routine 0x80094300 remain unreferenced candidates

- 0x80094294 is a real two-level BE pointer resolver using the bank at context + 0x963B4.
- Calls to 0x800942F8 enter only its final jr $ra plus delay-slot addu v0,a2,v0. At the five observed opcode call sites (0x80093010, 0x80093088, 0x80093900, 0x80093978, 0x80093C80), the returned v0 is overwritten before being used as a record pointer. These calls therefore do not establish an active bank lookup.
- 0x80094300 has no found direct JAL/J caller, no found absolute function-pointer entry, and no jalr dispatcher within ID1 that targets it. Its body parses the type-4 bank correctly, but it is not proven to be called in normal gameplay.
- A scan of the main EXE and available raw/expanded EPICA resources found no direct J/JAL target or obvious LUI+ORI/ADDIU construction for 0x80094300, 0x80094294, 0x800926D4 or 0x80092E64. This is a bounded static scan, not proof that no runtime-generated callback can exist.

Keep the status as: parser-like code body verified; runtime reachability not established.

### 9.3 Task dispatcher 0x8001EA90 is a graphics-object update path, not a proven dialogue callback registry

Main EXE function 0x8001E880 iterates 0x40-byte render/object records. It reads a callback pointer from each record +0x38 and, when nonzero, calls it with the argument at +0x3C via jalr at 0x8001EA90. The same routine builds/submits textured GPU geometry for each object.

There are 11 direct calls to 0x8001E880 from the main EXE:
- 0x80019D2C
- 0x8002A224
- 0x8002A9D8
- 0x8002B538
- 0x8002B5C4
- 0x8002D580
- 0x8002DBD0
- 0x8002DCB8
- 0x8002E244
- 0x8002EB24
- 0x8002EC28

Call-site arguments point to the engine's object/render lists (including context + 0x142C in the 0x80019D2C path and global display-list structures in the other paths). No call site or callback record has been connected to the type-4 bank or parser-like routine 0x80094300. This dispatcher is therefore closed as a false lead for the present dialogue-parser search; do not revisit it unless a concrete callback record or function-pointer data-flow link emerges.

### 9.4 Confirmed resource-bank preload remains separate from the missing runtime consumer

Stage setup function 0x80017D3C selects a row from the 56-entry table at 0x80057DAC. The row is 0x1C bytes; field +0x0A carries the raw-dialogue resource ID 120–175. At 0x80017EF0–0x80017F00 the code:
- forms destination context + 0x963B4;
- reads the resource ID from row + 0x0A;
- calls raw loader 0x8001479C with that ID and destination.

This is direct proof that the raw dialogue bank is loaded without the outer LZSS loader. It does not identify the later consumer of the bank.

Other row fields:
- +0x0C is a count used to build a temporary list of object descriptors from the pointer at +0x10 (records have 12-byte stride).
- +0x14 is a second count used with the pointer at +0x18 to build a separate placement/descriptor list.
These loops sort/prepare stage object data and should not be mistaken for dialogue-record traversal.

### 9.5 Current investigation state and exact continuation

Confirmed:
1. Raw dialogue resources 120–175 are loaded to context + 0x963B4 by stage setup.
2. Candidate ID1 routine 0x80094300 uses that bank, resolves the two-level BE pointer table, sets text pointer to record +3, and reads all three prefix bytes.
3. If this candidate routine executes, byte 1 controls a 40-pixel horizontal layout shift through bit 1 of the slot word at context + slot*2 + 0x123A; exact left/right speaker semantics are not yet established.
4. In that same candidate path, byte 2 sets bit 0 of that slot word, but no reader of bit 0 is known.
5. Byte 0 is passed to 0x800775CC, which is an immediate return stub; no effect is demonstrated on this path.

Not confirmed:
- Whether 0x80094300 executes at all in normal gameplay.
- Which live function obtains dialogue record indices from event/scenario data.
- Any runtime consumer for bit 0 at context + slot*2 + 0x123A.
- The semantic meaning of byte 0.

Next steps:
1. Trace writes to and reads from the text pointer slots at context + slot*0x38 + 0x14AC across main EXE and all candidate code modules; distinguish static UI text assignments from raw-bank-derived pointers.
2. Trace the consumer path through main text updater 0x800201D4 and CP932 renderer 0x8001F1CC backward to find who assigns its text pointer.
3. Search for references to dialogue bank data using the already established global context base and 0x963B4, but do not assume the parser-like routine is active.
4. If no caller/data-flow to 0x80094300 is found after the above, classify it as orphaned/legacy parser code and continue to locate the active consumer independently.
5. Do not repeat the already completed raw-resource scan, pointer-table validation, prefix statistics, the rejected addresses from sections 4 and 7, or the graphics-object task-dispatcher branch in this section.


## 10. Inline hash commands in the text updater — verified against the original data (2026-12-12)

Task: trace byte 0x23 (#) in 0x800201D4 and check the original text resources. The result is that # is a formatting-command introducer, but it does not occur in the raw story-dialogue family IDs 120–175.

### 10.1 Behavior in text updater 0x800201D4

At 0x80020380 the updater compares the current source byte with 0x23. On a match:
- 0x80020388 copies the literal # byte into the temporary text buffer.
- 0x80020390–0x800203C8 copies the next three source bytes into that buffer and advances the source cursor over them.
- The updater continues collecting the current display chunk, then calls CP932/text renderer 0x8001F1CC at 0x8002048C.

Thus the updater treats # plus its following three bytes as a grouped inline-control prefix; # is not sent to the CP932 glyph decoder as ordinary punctuation. The renderer interprets the group.

### 10.2 Command parser in renderer 0x8001F1CC

At 0x8001F38C the renderer reads the command letter after # and accepts the range c through y (0x63–0x79). It indexes the handler table at 0x8001131C. The table contains active handlers only for c, k, p, s, x and y; the other letters in the range go to the common no-handler path at 0x8001F9FC.

The numeric parser accepts an optional leading minus sign and one, two or three decimal digits followed by a comma. The p handler parses two comma-terminated numbers.

| Command | Handler | Verified behavior |
|---|---:|---|
| #cN, | 0x8001F3C4 | Sets the palette/CLUT selection used for the glyph. The code adds N*16 to the glyph's CLUT X coordinate, then forms the PS1 CLUT ID as (Y << 6) | (X >> 4) and stores it in the glyph entry at +0x14. |
| #kN, | 0x8001F90C | Stores N at text context +0x20. The renderer tests this field for CP932 full-width space 81 40: nonzero gives an 8-pixel advance; zero gives 12 pixels. |
| #pX,Y, | 0x8001F6E4 | Sets the text cursor's X and Y coordinates in fields +0x18 and +0x1A. |
| #sN, | 0x8001F8C0 | Stores a style bitmask at text context +0x1E. The glyph builder 0x8001EDF4 tests bits 1 and 0 and runs separate pixel post-processing passes. The precise visual names of those two effects are not established. |
| #xN, | 0x8001F4DC | Adds a signed X offset N to the current glyph's X coordinate (+0x18). |
| #yN, | 0x8001F5E0 | Adds a signed Y offset N to the current glyph's Y coordinate (+0x1A). |

The c command's CLUT formula is direct PS1 texture-palette addressing, not a guess based solely on the letter name. The k behavior is also directly confirmed by the 81 40 branch at 0x8001F264–0x8001F274.

### 10.3 Exact occurrences in original EPICA.BIN

A search of all 702 stored resource payloads for the renderer's numeric command syntax found 20 occurrences, all in two raw resources:

| Resource | Count | Offsets | Commands and context |
|---|---:|---|---|
| ID1 | 16 | +0x328, +0x32F, +0x335, +0x33B, +0x344, +0x34B, +0x351, +0x357, +0x360, +0x367, +0x36D, +0x373, +0x453, +0x45A, +0x467, +0x46E | 12 x commands in the menu labels 攻撃特殊技 / 支援特殊技 / 潜在特殊技; 4 k commands surrounding numeric format fields in 経験値 and 軍資金. |
| ID3 | 4 | +0x204, +0x212, +0x220, +0x95E | Three p commands positioning the labels 編集：, 効果：, 形状：, 高度：; one c command in いろかえ～#c2,かんりょう. |

Representative original byte strings:

~~~text
ID1: #x16,攻#x8,撃#x8,特#x8,技
ID1: 経験値 #k1,%5d#k0,
ID3: 編集：#p8,188,効果：#p8,202,形状：#p8,216,高度：
ID3: いろかえ～#c2,かんりょう
~~~

The ID3 strings are editor/debug-style UI labels (the same area contains DB0, DB1 and ATT EDIT), not story dialogue.

### 10.4 Cross-check against original dialogue and compressed text resources

- IDs 120–175: all 56 resources parsed; 3,007 printable-text records checked; zero literal # characters in their CP932 text bodies.
- Outer LZSS: all 269 verified candidate profiles decoded successfully; zero matches for the command syntax # + [c-y] + 1–3 decimal digits + comma.
- Inner dynamic-header LZSS: all 192 resources decoded and fully consumed (30,603,556 expanded bytes); zero matches for the same command syntax.
- All 702 stored resources were also checked before decompression; the only stored-byte matches were the 16 in ID1 and 4 in ID3 listed above.

Therefore do not insert or preserve # commands as if they were present in the raw dialogue bank by default. They belong to the separate renderer markup used by UI/editor strings. The raw dialogue extractor remains unchanged; no glyph, atlas, translation or binary asset was edited.

### 10.5 Continuation

The # control syntax is now understood sufficiently for the currently observed uses. Remaining open detail: identify the visible effect of the two #s bit flags. Do not name them as bold, outline or shadow without visual/runtime confirmation. No further scan of IDs 120–175 is needed for #; their checked count is zero.