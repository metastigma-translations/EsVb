# Resource120 visible-window glyph ring fix — 2026-12-20

## Problem and already-confirmed mechanism

The user's Scenario-0 text-table index 2 is selected by Resource120 command `+0x4C = 0A 01 02 00`: actor selector 1, text block 2, event-state record 0. The parser receives event record 0 at `G+0x14AC`.

Event120 originally allocated two adjacent child packet rings with capacity 70 each. The first allocation at Resource-1 VA `0x80092814` used packet range `[0,70)`; the second at `0x8009289C` used `[70,140)`. The first allocation immediate is the instruction at Resource-1 VA `0x800927E8`, Resource-1-relative offset `0x26A30`.

Parser `0x800201D4` advances the packet cursor by each glyph count returned from `0x8001F1CC`. CR/LF does not reset this packet cursor. When the cursor reaches the selected child's base plus capacity it wraps to the base. The packet slot is shared by the 44-byte draw record and the matching glyph-atlas tile, so reuse replaces both the prior glyph's position and bitmap. The fourth dialogue row independently crosses the vertical-scroll threshold (pen Y 67 > threshold 66) and moves the text layer up by 16 pixels; scrolling does not change the ring cursor or capacity.

The prior atomic-scroll edit (step 2 to 16, count 8 to 1) only changed animation cadence. It could not stop the 70-slot packet ring from replacing glyphs.

## Implemented resource change

The build now changes only the first Event120 allocation immediate:

| Item | Resource-1 VA | Resource-1 offset | Old instruction | New instruction |
|---|---:|---:|---|---|
| Event record 0 first child capacity | `0x800927E8` | `0x26A30` | `0x24040046` (70) | `0x240400A0` (160) |
| First child allocator call | `0x80092814` | `0x26A5C` | `0x0C007FA2` | unchanged guard |
| Event record 1 second child capacity | `0x80092888` | `0x26AD0` | `0x24040046` (70) | unchanged |
| Second child allocator call | `0x8009289C` | `0x26AE4` | `0x0C007FA2` | unchanged guard |

The resulting Event120 ranges are:

- Event record 0: `[0,160)`.
- Event record 1: `[160,230)`.
- Combined Event120 packet slots: 230 of the existing 288-entry draw-record/atlas metadata pool.

This stays disjoint from the previously documented auxiliary ranges `[250,254)` and `[254,262)`; the known actor-text allocations start at index 262. The source-glyph staging allocation (`160 * 84` bytes) is a separate transient upload buffer, not the live draw-record/atlas slot pool. The glyph upload path drains staged glyph bitmaps through the renderer between text-parser ticks; increasing a child's live ring length does not reserve 160 glyph bitmaps in that transient staging buffer at once.

Measured layout estimate: the speaker prefix is about 19 glyph tokens, followed by three full Russian rows at about 40–42 tokens each. That is approximately 139–145 packet slots in total, leaving 15–21 slots within the 160-entry first ring. Under those measured line lengths, the four-row message completes without wrapping over its opening glyphs; row 4 also triggers the existing vertical shift that moves the oldest line offscreen. The user's exact later four-row test string is not archived, so this remains a bounded estimate, not an exact runtime token count. Longer custom lines can still exceed160; this is not an unbounded text buffer.

## Build integration

No third BAT was added. The existing root `02_BUILD_PATCH_REPACK.bat` continues to use `workflow_two_bat.py build`. Its EPICA pack command now includes:

`--event120-atomic-scroll --event120-dialogue-ring-160`

The packer is idempotent and guarded:

- accepts only the researched original first capacity 70 or the already-patched capacity 160;
- checks both exact allocator JAL callsites;
- checks that the second child capacity remains 70;
- refuses unknown bytes or shifted/mismatched callsites;
- verifies the resulting ranges and combined capacity.

The two separate verifiers are run after packing and again after the full 702-resource unpack. `merge_ru_font.py verify-packed` explicitly allows these two Resource-1 instruction changes and still compares all other unpacked resource bytes.

`BUILD_REPORT_RU.json` records event-state record 0, the two packet ranges, 230 combined slots, the 288-entry draw-record pool, and both instruction values.

## Verification

- Original `EPICA.BIN` SHA-256: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- Original Resource-1 directory entry: file offset `0x25800`, size `0x2C648`.
- The tested pack changed exactly one byte for the capacity instruction (70 to 160), in addition to the two already-established atomic-scroll instruction bytes. The second allocation remains 70.
- Original container unpack: 702 active resources; 73 outer LZSS resources.
- `epica_tool.py selftest`: all 73 known outer-LZSS profiles passed.
- Round-trip verification after repack: `702/702` resources passed byte comparison, with only the explicitly enabled Resource-1 patch instructions accounted for.
- Focused ring-patcher tests: 5/5 passed.
- Packed-resource verification-model tests: 4/4 passed.
- Complete EPICA test suite: 36/36 passed after the prescribed texture-tool build step.
- Complete font test suite: 18/18 passed.
- Python syntax compilation passed for `epica_tool.py`, `workflow_two_bat.py`, `merge_ru_font.py` and both new test files.
- GitHub Actions: Japanese inner-resource LZSS workflow passed; Proportional Russian font patcher workflow passed (run `50559333325`); final complete build-kit package workflow passed (run `50559534181`, both Windows smoke and package jobs successful).
- Build-kit artifact: `EsVb_RU_FULL_BUILD_KIT`, artifact ID `17338297038`, 76 files, exactly the two required root BAT files, ZIP CRC verified. SHA-256: `6d7379d8b1facd98fa486705f857a1fea8c36405362119c606626b7cb6741d7d`.

## Runtime boundary

This is a verified static resource/build-pipeline fix, not a claim that the user's Windows gameplay test has already passed. The test container is the original EPICA input repacked with the Event120 patches and no Russian text/font/texture edits. The user's full translation should be rebuilt with `02_BUILD_PATCH_REPACK.bat`; then the same long four-row battle text must be checked in-game. No glyph BMP, font metrics, translated seed, Resource120 text payload, main EXE code or additional resource was changed by this patch.
