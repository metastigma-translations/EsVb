# Resource120: exact 70-packet overflow in the three-line combat message — 2026-12-16

## Finding

**Confirmed static explanation for the disappearing prefix `Имперский со`: the selected Resource120 event child has a 70-entry glyph-SPRT packet ring, while the exact translated block contains 82 glyph-producing characters. The final 12 characters reuse packet slots 0–11 and replace the first 12 characters of the same string.**

This is a packet-buffer overwrite, not a proportional-font width limit and not the separate gradual whole-row Y-scroll.

## Exact source text and count

The supplied build-kit file `seed/0120.json`, record `index: 2`, contains:

- `Имперский солдат 2:`
- `Похоже, в этой деревне из Нейро-мехов`
- `есть только эти две машины`

Counts include every ordinary glyph-producing character, including punctuation and spaces:

| Line | Glyph-producing characters |
|---|---:|
| Speaker | 19 |
| Dialogue row 1 | 37 |
| Dialogue row 2 | 26 |
| **Total** | **82** |

The exact game-text encoder in `tools/japanese/patch_ascii_compat.py` maps ordinary space to the custom two-byte marker `84 9F`. This is not the parser's ASCII-space pen-only branch: it is consumed through the two-byte glyph path and generates a glyph packet. The other translated letters and punctuation also resolve as glyphs. CR is ignored and LF moves the pen to the next line; neither creates a glyph packet.

Encoding this exact record with the kit's `encode_game_text` produces 167 bytes. Parsing the encoded stream using the confirmed CP932 path gives 82 glyph packets and four CR/LF control bytes.

## Fixed packet capacity and overwrite order

The original Resource-1 Event120 setup at `0x800927B8`:

- resets the shared packet allocator cursor `CTX+0x16` to zero at `0x80092804`;
- makes two child allocations of `0x46` records (70): calls at `0x80092814` and `0x8009289C`;
- therefore assigns slot 0 `[0,70)` and slot 1 `[70,140)`.

The allocator `0x8001FE88` stores the current cursor in child+0x02 and the requested count in child+0x06, then advances the context cursor. During parsing, `0x800201D4` increments the active count and clamps it to child+0x06. The packet cursor wraps inside that same child range. Text pen X/Y is stored separately, so wrapping the packet cursor does not restart the text at the beginning.

For this 82-glyph string:

- packets 0–69 initially occupy the 70 allocated records;
- packet 70 wraps to record 0; packets 71–81 reuse records 1–11;
- the reused packets are the final 12 characters **`и две машины`**;
- records 0–11 previously held **`Имперский со`**.

Thus the first twelve speaker-line glyphs are replaced by the last twelve glyphs on the third row. The surviving speaker suffix is `лдат 2:`. This is an exact count match for the reported visual symptom.

## Why this is not the separate vertical-scroll animation

The Event120 context uses a 320-pixel right boundary (`CTX+0x26=0x140`) and a 16-pixel line pitch (`CTX+0x28=0x10`). The 82-character count is a packet count, not a measure of width. The translated rows fit within the 320-pixel line width; in particular the two dialogue rows are well below that boundary with the current proportional metrics.

The distinct vertical-scroll condition in `0x800201D4` compares saved pen Y plus child Y displacement against the per-slot threshold. The slot-0 initial Y is 19, its threshold is 66, and two LF controls place the third row at Y=51. This three-row block does not reach the fourth-line Y=67 trigger. Accordingly, the established 2-pixel × 8 whole-child scroll is not needed to explain this screenshot. That mechanism remains real for later lines/overflow, but it is independent from the 70-packet ring overwrite described here.

## Capacity implication (not patched here)

The renderer descriptor has 288 draw records. Raising each of the two Event120 child allocations from 70 to 96 would reserve 192 records total, within that 288-record pool, and would hold this 82-glyph message without wrapping. This is a candidate correction only; verify all descriptor users and both child call paths before changing the immediate values. A shorter translation of at most 70 glyph-producing characters is a content workaround, not a renderer fix.

The current integrated Event120 atomic-scroll parameter patch changes scroll timing (2 px × 8 to 16 px × 1); it does not change the child packet capacity and therefore cannot fix this overflow.

## Evidence boundary

**Confirmed statically:** the exact seed text; encoder's space marker; exact 82-glyph count; 70-record per-child allocation; parser count clamp and cyclic packet cursor; 12-packet overwrite arithmetic.

**Not claimed:** a live emulator frame or console capture. The visual mapping follows directly from the packet arithmetic and matches the reported removed prefix, but an emulator capture is still the final runtime confirmation.

No game binary, EXE, seed, font bitmap, metrics CSV or runtime patch was changed for this investigation.
