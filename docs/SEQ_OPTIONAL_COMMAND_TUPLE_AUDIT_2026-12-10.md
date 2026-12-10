# Resource-1 optional command-family audit — 2026-12-10

## Scope and input

This audit extends the two-slot command tuple scan from the 34 static main-descriptor code-byte families to the union of those families and the 19 optional-template code indexes documented in `XA_SELECTOR_MANIFEST.md`.

The optional six-byte templates resolve to these 19 keys (all observed templates have Q[0] == Q[1]):

`00, 02, 03, 04, 07, 0A, 0B, 10, 11, 13, 17, 19, 1A, 1B, 1C, 20, 22, 2A, 2D`.

Four keys were not in the 34 main values: `00, 02, 03, 2A`. They add raw resource pairs `109/10A`, `10D/10E`, `10F/110`, and `15D/15E`. The resulting union contains **38 distinct code bytes**, not 53.

Input is the original `EPICA.BIN`, SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.

## Validation method

For each companion resource `n+1`, the scanner:
1. Resolves the resource payload from the EPICA directory and checks the directory/EOF structure.
2. Resolves the 64-entry block table from `u32(resource+8) * 4`.
3. Checks that all 64 block offsets are strictly increasing and remain within the payload.
4. Reads each block's record count, verifies the `0x40)-byte header and `count × 32)-byte record range against the next block boundary.
5. Checks both three-byte command tuples per record, at `+0x1A` and `+0x1D`. Opcode bytes must fit the 36-entry dispatch table; opcode-3 operands are signed and must fit the 57-entry selector table.

The corpus scanner is `tools/japanese/scan_seq_command_tuples.py`; synthetic regression tests are in `tools/japanese/tests/test_seq_command_tuples.py`.

## Aggregate result

| Measure | Result |
|---|---:|
| Unique code-byte families | 38 |
| Companion resources parsed | 38 |
| Blocks checked | 2,432 |
| Command records | 18,828 |
| Three-byte command tuples | 37,656 |
| Opcode 1 tuples | 3,224 |
| Opcode 1, slot 0 / slot 1 | 2,808 / 416 |
| Opcode 1 parameter value `0x1C` | **0** |
| Opcode 3 tuples | 525 |
| Opcode 3, slot 0 / slot 1 | 305 / 220 |

All 525 opcode-3 operands are valid signed indexes in `0..56`. The 24 selector IDs observed, with tuple counts, are:

`0:3, 3:36, 11:1, 14:59, 15:86, 16:2, 19:2, 23:27, 25:27, 26:1, 27:1, 30:54, 32:28, 33:6, 35:1, 37:1, 38:1, 41:60, 42:27, 44:74, 48:25, 49:1, 50:1, 56:1`.

No opcode-3 operand `0x1C` occurs in this corpus either. Do not equate opcode-1's DSE event-index byte with opcode-3's XA selector operand: they are different command handlers and consumers.

## Per-family census

| Code byte | Raw pair n/n+1 | Records | Opcode 1 | Opcode 3 | Opcode-3 selector IDs |
|---:|---:|---:|---:|---:|---|
| 00 | 109/10A | 550 | 100 | 13 | 3, 14, 15, 19, 33, 35, 38, 41, 44 |
| 01 | 10B/10C | 487 | 91 | 11 | 0, 3, 14, 15, 19, 41, 44, 49, 50, 56 |
| 02 | 10D/10E | 462 | 84 | 11 | 3, 14, 15, 25, 26, 27, 30, 41, 42, 44 |
| 03 | 10F/110 | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 04 | 111/112 | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 05 | 113/114 | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 06 | 115/116 | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 07 | 117/118 | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 08 | 119/11A | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 09 | 11B/11C | 453 | 88 | 7 | 0, 3, 23, 44, 48 |
| 0A | 11D/11E | 465 | 86 | 8 | 0, 3, 30, 32, 33, 41, 44 |
| 0B | 11F/120 | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 0C | 121/122 | 321 | 59 | 2 | 33, 44 |
| 0D | 123/124 | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 0F | 127/128 | 514 | 85 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44 |
| 10 | 129/12A | 464 | 85 | 9 | 3, 14, 15, 25, 30, 41, 42, 44 |
| 11 | 12B/12C | 527 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 12 | 12D/12E | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 13 | 12F/130 | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 14 | 131/132 | 463 | 83 | 10 | 3, 14, 15, 16, 41, 44 |
| 16 | 135/136 | 526 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 17 | 137/138 | 360 | 61 | 6 | 11, 30, 32, 41, 44 |
| 19 | 13B/13C | 465 | 83 | 10 | 3, 14, 15, 16, 41, 44 |
| 1A | 13D/13E | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 1B | 13F/140 | 620 | 86 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 1C | 141/142 | 466 | 86 | 9 | 3, 14, 15, 23, 33, 41, 44, 48 |
| 1D | 143/144 | 526 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 1E | 145/146 | 344 | 67 | 2 | 32, 37 |
| 1F | 147/148 | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 20 | 149/14A | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 21 | 14B/14C | 526 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 22 | 14D/14E | 528 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 25 | 153/154 | 526 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 26 | 155/156 | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 2A | 15D/15E | 514 | 85 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44 |
| 2B | 15F/160 | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |
| 2C | 161/162 | 321 | 59 | 2 | 33, 44 |
| 2D | 163/164 | 525 | 88 | 17 | 3, 14, 15, 23, 25, 30, 32, 41, 42, 44, 48 |

## Corrections and limits

- The earlier 34-family aggregate was limited to main descriptors and omitted optional-only pairs 109/10A, 10D/10E, 10F/110, 15D/15E. Those four are now included.
- The previous `272` opcode-3 count was the first tuple slot only across the 34 main families. The full two-slot main-family count was 467; adding the four optional-only pairs raises the union to 525.
- Code families 0C and 2C have two opcode-3 tuples each in the second slot, although their first-slot opcode-3 count is zero.
- Zero occurrences of DSE event index `0x1C` are now confirmed across the 38 observed static main/optional families. This still does not prove global unreachability: dynamic command construction or a family not represented by these callsite-derived templates remains possible.
- A stored tuple is not proof of execution. Opcode-3's resource-1 handler also skips its XA call when the parent object's halfword `+0x3A == 2`. Runtime block reachability and execution conditions remain separate questions.
- No song, voice, or scene labels are inferred from numeric selector values.

## Additional block-selector check — opcode 20

The interpreter's one-based dispatch subtracts one from the stored opcode and indexes 36 pointers at resource-1 VA `0x8006BE7C`. Dispatch entry 19 (stored opcode 20) targets handler `0x8006FF48`. That handler loads the signed second byte of the current three-byte tuple and passes it to `0x8006F338` as a command-table block ID, with A2=1.

The scanner was extended to retain opcode-20 tuples and validate their operands as signed block IDs in 0..63. The full 38-family scan finds **zero opcode-20 tuples** across 37,656 tuple positions. Therefore this explicit arbitrary-block command does not occur in the current static main/optional resource corpus. This does not exclude other dynamic sources or unenumerated overlays.

Related state-driven path: header byte +2 = 1/2 selects current-slot mode 5/6; a per-slot descriptor halfword can add 36, producing mode 41/42. The lookup at `0x800975A8 + object+0x14B2` maps these relevant indices as 5→0, 6→0, 41→32, 42→0 for the opposite slot. Exact call sites and transition-array write limits are documented in `SEQ_BLOCK_REACHABILITY_2026-12-10.md`.
