# Resource120 block-2 selection correction — 2026-12-20

## Retraction of the incorrect record-5 conclusion

The previous version of this note incorrectly said that text-table index 2 selected event-state record 5. That was a byte-position error: the opcode interpreter advances the script pointer past opcode `0x0A` before dispatching handler `0x80092F98`. At handler entry, the pointer addresses argument byte 0, not the opcode byte. The incorrect record-5 conclusion is retracted.

## Correct opcode argument mapping

The interpreter `0x80092E5C` reads the opcode, advances the command pointer at `0x80092EA4`, and dispatches. Handler `0x80092F98` reads the three arguments:

- argument 0: actor selector;
- argument 1: Resource120 text-block index;
- argument 2: signed event-state-record index.

It passes argument 1 as resolver `a1` and argument 2 as resolver `a2` to `0x800942F8`.

The exact commands are:

| Resource120 location | Raw bytes | Actor selector | Text-block index | Event-state record |
|---:|---|---:|---:|---:|
| Scenario 0, `+0x4C` | `0A 01 02 00` | 1 | **2** | **0** |
| Script 3, `+0xAB` | `0A 02 05 00` | 2 | 5 | 0 |

The user kit's `seed/0120.json` entry `index: 2` resolves through the text-block pointer table to relative offset `0x00BC`, resource offset `0x01A2`. It is selected by the Scenario-0 command at `+0x4C`, and therefore uses **event-state record 0**, not record 5. The `+0xAB` command selects text block 5.

## Established packet-ring ownership

Event record 0 is based at `G+0x14AC`. Event120 setup `0x800927B8` resets `CTX+0x16` to zero, allocates a 70-packet child row at `0x80092814`, and stores the returned child-row ID into record0 `+0x08` at `0x80092820`. Its packet-record range is `[0,70)`; the second Event120 child row occupies `[70,140)`.

The 2026-12-19 targeted lifecycle disassembly established that the resolver's call to `0x800205A8` for record 0 preserves record0's child-row ID, clears that child's active count and Y displacement, restores its saved geometry, and places `-1` in record0 `+0x12`. On first use, parser `0x800201D4` initializes that cursor from child `+0x02`, i.e. packet base 0.

The full body of `0x800205A8–0x8002077C` remains outside the wider analysis scope; only the previously documented targeted helper evidence is retained. No need to re-open the closed range to establish the target mapping or 70-packet ownership.

## Why glyphs are still erased after the atomic-scroll change

Parser `0x800201D4` advances event record0 `+0x12` by the glyph count returned from CP932 parser `0x8001F1CC`. When the cursor reaches child base plus capacity, it wraps to the base. CR/LF does not reset or advance this cursor: LF resets pen X and advances pen Y by 16 pixels; CR/LF are not glyph packets.

With a 70-packet range, glyph 71 reuses the slot used by glyph 1, glyph 72 reuses slot 1, and so on. The renderer uses the same slot for the 44-byte draw record and atlas tile. Reuse therefore replaces both the old glyph's position and its bitmap; the next renderer refresh shows the new glyph in place of the old one.

The scroll threshold is 66. Explicit line origins are Y=19, 35, 51, and 67. The fourth row crosses the threshold and causes a 16-pixel layer shift. The shift does not change ring base, capacity, or cursor. The atomic-scroll patch changes only the animation cadence (eight 2-pixel steps to one 16-pixel step); it cannot prevent packet-slot reuse. The user's repeat test showing the same erasure is consistent with the patch's actual scope.

## Inputs that must not be conflated

- The archived three-row seed for text block 2 contains 82 glyph tokens (19 + 37 + 26); it wraps the 70-slot ring by 12 records. It is not the user's later manually wrapped four-row test.
- The separate short four-row example recorded in the earlier notes contains 81 tokens (19 + 22 + 14 + 26); its conditional ring arithmetic replaces 11 records.
- The user's full-width Russian lines were reported to average roughly 5–6 px advance (maximum 9–10 px); existing corpus analysis estimates around 40–42 tokens in a full row. Exact text/per-row token counts for the later four-row runtime test are not present in the archived kit, so retain formulas and do not substitute the 82- or 81-token fixtures as an exact runtime capture.

For four screen rows, the line-4 scroll moves the previous row 2 into the top visible position. But the 70-slot packet ring can already have reused that row's leading slots while row 3 is being emitted; row 4 continues the same reuse. This is the documented cause of progressive glyph loss in the upper visible line, not a missing or slow vertical-scroll animation.

## Correct next task

The target event and ring ownership are already established: event record 0, child range `[0,70)`, base 0. Do not spend another pass re-proving the command mapping or the closed helper range. Continue from the confirmed ring behavior and design a safe way to preserve the glyphs required by the visible rows while scrolling. Before changing allocation sizes, account for the 160-entry glyph-tile source storage, the second 70-entry Event120 row, the shared descriptor users, and the renderer's 288 draw-record pool. No capacity or game-code patch was made in this documentation correction.

## 2026-12-20 final implementation — visible-window ring extended to 160

The earlier “Correct next task” above is superseded: a guarded resource patch is now implemented and integrated into the two-BAT build workflow.

- The first Event120 allocator immediate at Resource-1 +0x26A30 changes from70 (0x24040046) to160 (0x240400A0).
- The first allocator JAL at +0x26A5C and second allocator JAL at +0x26AE4 are validated. The second row's capacity instruction at +0x26AD0 is explicitly required to stay70.
- The selected dialogue ring is now [0,160); the second Event120 row shifts to [160,230). Combined use is230 of the existing288 draw-record/atlas metadata slots. Auxiliary ranges [250,254) and [254,262) remain disjoint.
- Measured workload for this layout is about19 glyph tokens for the speaker prefix plus three Russian rows of about40–42 tokens each: roughly139–145 packet slots, leaving15–21 within the160-slot ring. Under that estimate the message completes without wrapping over its opening glyphs; the fourth-row scroll also moves the oldest line offscreen. The exact later test string is not archived, so longer custom lines can still exceed160.
- The existing atomic-scroll change remains separate and unchanged. It affects scroll timing, while this capacity change preserves the glyphs required by the visible rows.
- Local regression: ring patch5/5; packed-verifier4/4; complete EPICA36/36 and font18/18. Original-container smoke: 73 known LZSS profiles, all PASS; 702/702 post-pack resource round-trip PASS.
- Actions run 50559534181 all jobs green; latest 2-BAT artifact 17338297038, 76 files, ZIP CRC PASS, SHA-256 6d7379d8b1facd98fa486705f857a1fea8c36405362119c606626b7cb6741d7d.
- Gameplay still requires user-side rebuild/test of the same four-row text. No physical Windows runtime result is claimed.
- Full implementation/limits: docs/RESOURCE120_VISIBLE_WINDOW_RING_FIX_2026-12-20.md.
