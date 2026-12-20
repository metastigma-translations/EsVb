# Resource120 block-2 event selection correction — 2026-12-20

## Confirmed source record

The archived user build kit `EsVb_RU_FULL_BUILD_KIT_ID120_SEED_IMPORT_FIXED.zip` was retrieved from the Library and its SHA-256 verified as:

`1532c1a045ed5a1dd121cb8e4a50338e49800738415956be050e36664c205e87`

Its `seed/0120.json` record with `index: 2` is the exact battle message under investigation:

- pointer-table relative offset: `188` (`0xBC`);
- original resource offset: `418` (`0x1A2`);
- Japanese source: `帝国兵２\r\n「この村に想機は\r\n　この２機しか無いようです。`;
- Russian translation: `Имперский солдат 2:\r\nПохоже, в этой деревне из Нейро-мехов\r\nесть только эти две машины`;
- `raw_text_hex` length: 56 bytes (26 two-byte source characters plus two CRLF pairs); the translated Russian seed contains 82 visible characters excluding CRLF and its packet count is 82 as recorded by the existing encoder analysis.

## Correct command-to-record mapping

The command at Resource120 offset `0x00AB` is:

`0A 02 05 00`

Opcode handler `0x80092F98` passes command byte `+1` as the text-table index and sign-extends byte `+2` as the event-state index. It then stores byte `+2` in interpreter state `+0x06`; per-frame updater `0x80093CE4` later uses that same index to select the event record passed to `0x800201D4`.

Therefore this exact message is **text-table index 2 / event-state record 5**, with event record base `G+0x14AC+24*5 = G+0x1524`. Its child-row field is record `+0x08` (`G+0x152C`); packet cursor is record `+0x12` (`G+0x1536`).

The separate command at offset `0x004C`, `0A 01 02 00`, selects text-table index 1 / event-state record 2. It is not the index-2 message. The earlier late-2026-12-20 notes that reclassified the target as event record 0 by treating the command's byte positions as a single index are incorrect and are superseded by this correction.

## What is and is not established about capacity 70

Event120 setup `0x800927B8` creates two initialized event objects and calls child allocator `0x8001FE88` twice with `A0=70` at `0x80092814` and `0x8009289C`. Those calls create packet-slot ranges `[0,70)` and `[70,140)` for the setup's event records 0 and 1.

They do **not** by themselves establish which child-row index event record 5 uses at parse time. The parser reads record 5 `+0x08`, and the selected child's `+0x06` is the effective ring capacity. The current evidence still does not prove that record 5 points at either 70-entry child descriptor, or what cursor/base is active at the first parse. Do not change either allocation immediate until that caller-side ownership is proven.

The parser's wrap behavior is nevertheless confirmed: `0x800201D4` advances the event packet cursor by the glyph count returned from `0x8001F1CC`; LF/CR controls do not reset that cursor; when the cursor reaches selected-child base plus capacity, it wraps to the child base. A reused packet index is reused for both its draw record and atlas tile, so a later glyph replaces the previous glyph's position and image.

Consequently, **if** event record 5 is using a 70-entry child range from base zero for this exact 82-glyph seed, packets 70–81 reuse slots 0–11 and replace the first twelve speaker-label glyphs. The conditional must remain explicit until record 5's child ID, initial cursor and actual child capacity are confirmed.

## Why the previous scroll change did not fix the visible loss

The integrated Event120 atomic-scroll patch changes only the animation loop parameters:

- Resource-1 VA `0x80092828`: step `2 -> 16`;
- Resource-1 VA `0x80092838`: iteration count `8 -> 1`.

This collapses the existing eight 2-pixel scroll steps into one 16-pixel step. It does not change the child ring capacity, event record 5's child ID, packet cursor, or the cursor-wrap condition. It therefore cannot prevent a glyph packet from reusing an earlier atlas/draw slot. The user's repeat test showing the same glyph erasure is consistent with the actual scope of that patch.

## Evidence boundary / next action

- **Confirmed:** exact seed record and translation; command `0A 02 05 00` selects event record 5; parser uses event-record `+0x08` and `+0x12`; glyph packets wrap at selected child capacity; scroll timing patch is unrelated to that wrap.
- **Open:** event record 5 child-row identity, parse-time cursor/base, and effective capacity.
- **Not changed:** no executable, generated C, EPICA payload, Resource120 data, translation, font, or user texture.
- Keep the existing scope boundary `0x800205A8–0x8002077C` closed. Continue only with caller-side stores, allocation ownership and runtime state evidence outside that range. No 70-capacity patch is justified yet.
