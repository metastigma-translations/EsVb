# Resource0 dialogue glyph-ring fix — 64 slots (2026-12-20)

## Symptom and confirmed cause

The Russian translation of Resource482 nested text-bank record 38 made the speaker label Камош: disappear by the end of the second dialogue line.

The current game-text encoder maps an ordinary space to the custom byte pair 84 9F. The renderer treats this pair as one drawable glyph packet. Re-encoding the exact test text with the checked-in tools/japanese/jp_text_tool.py mappings produces 119 bytes and 58 glyph packets:

| Part | Glyph packets |
|---|---:|
| Камош: | 6 |
| First dialogue line | 26 |
| Second dialogue line | 26 |
| **Total** | **58** |

The Resource0 EA80/EA98 descriptor rings were initialized with 54 slots. The parser wraps its glyph cursor at the ring end. Packets 55–58 therefore reuse slots 0–3 and replace the first four speaker glyphs (Камо) with the last four second-line glyphs (дут.). This is a packet-ring overwrite, not a font bitmap, text-speed, or Event120 animation problem.

## What the build patch changes

The guarded patcher is tools/epica/resource0_text_ring.py. It modifies decoded EPICA Resource 0 only:

- Six addiu a0,zero,54 capacity instructions become addiu a0,zero,64.
- In the third constructor, the 44-byte draw-record backing array grows from 109 to 128 entries so the two adjacent 64-slot ranges both fit.
- Six exact MIPS call-site guards must match before a patch is allowed.
- Partial/unknown patch states are rejected. The patch writes atomically, is idempotent, and has a separate verify mode.

The six capacity sites correspond to Resource0 runtime addresses 0x8008085C, 0x8008091C, 0x80086264, 0x80086324, 0x8008C960, and 0x8008CA38. The backing-array count instruction is at 0x8008C910.

This is independent of the Resource120/Event120 change. The existing Event120 first-ring setting remains 160 with its separate second ring at 70; this new Resource0 dialogue fix uses 64 slots and does not change scroll cadence.

## How to build

Use the two root BAT files as usual:

1. Run 01_UNPACK_AND_DUMP.bat for the standard unpack and editable dumps.
2. Edit the existing translation and texture files as usual.
3. Run 02_BUILD_PATCH_REPACK.bat.

The second BAT invokes workflow_two_bat.py build. That workflow automatically applies the Resource0 ring patch after translated text/font merge and before EPICA packing. It then unpacks the finished EPICA, re-decodes inner resources, and verifies that all six Resource0 capacities are 64 and the third backing pool is 128 entries. No separate patch command is required.

The build report records resource0_text_ring separately from event120_first_ring.

## Validation boundary

The patcher and its 11 regression tests pass. It was also applied to a temporary copy of the exact original decoded Resource0 payload; only the seven intended immediate bytes changed, the independent verifier passed, and a second patch invocation reported no change.

The complete user build still needs to pass its standard 702-resource EPICA round-trip on the user's actual working directory. Then test the exact Resource482 record 38 translation in-game: the Камош: label must remain visible after the final period on line two, and the next dialogue message must render normally. A successful static patch or CI test is not a claim that gameplay has already been tested.
