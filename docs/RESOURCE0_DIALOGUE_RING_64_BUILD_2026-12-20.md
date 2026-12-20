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

The Resource0 EA80/EA98 descriptor rings were initialized with 54 slots. The parser wraps its glyph cursor at the ring end. Packets 55–58 therefore reuse slots 0–3 and replace the first four speaker glyphs (Камо) with the last four second-line glyphs (дут.). This is a packet-ring overwrite, not a font bitmap or text-speed problem.

## What the build patch changes

The guarded patcher is tools/epica/resource0_text_ring.py. It modifies decoded EPICA Resource 0 only:

- Six addiu a0,zero,54 capacity instructions become addiu a0,zero,64.
- In the third constructor, the 44-byte draw-record backing array grows from 109 to 128 entries so the two adjacent 64-slot ranges both fit.
- Six exact MIPS call-site guards must match before a patch is allowed.
- Partial/unknown patch states are rejected. The patch writes atomically, is idempotent, and has a separate verify mode.

The six capacity sites correspond to Resource0 runtime addresses 0x8008085C, 0x8008091C, 0x80086264, 0x80086324, 0x8008C960, and 0x8008CA38. The backing-array count instruction is at 0x8008C910.

This build changes Resource0 ID0 only. No special capacity patch is applied to Resource1 (the Resource120/Event120 data path), so its original instructions and scroll cadence are left unchanged.

## How to build

Use the two root BAT files as usual:

1. Run 01_UNPACK_AND_DUMP.bat for the standard unpack and editable dumps.
2. Edit the existing translation and texture files as usual.
3. Run 02_BUILD_PATCH_REPACK.bat.

The second BAT invokes workflow_two_bat.py build. That workflow automatically applies the Resource0 ring patch after translated text/font merge and before EPICA packing. It then unpacks the finished EPICA, re-decodes inner resources, and verifies that all six Resource0 capacities are 64 and the third backing pool is 128 entries. No separate patch command is required.

The build report records only the Resource0 dialogue-ring patch; there is no Resource1/Event120 capacity-patch entry.

## Validation boundary

The patcher and its 11 regression tests pass. It was also applied to a temporary copy of the exact original decoded Resource0 payload; only the seven intended immediate bytes changed, the independent verifier passed, and a second patch invocation reported no change.

The complete user build still needs to pass its standard 702-resource EPICA round-trip on the user's actual working directory. Then test the exact Resource482 record 38 translation in-game: the Камош: label must remain visible after the final period on line two, and the next dialogue message must render normally. A successful static patch or CI test is not a claim that gameplay has already been tested.


## Build isolation update — 2026-12-20

The previous build kit also changed Resource1 instruction `+0x26A30` from the 70-slot immediate (`0x24040046`) to 160 (`0x240400A0`). That separate experiment had no successful in-game validation. The user reported that the combined build hung at the first dialogue file, then explicitly requested that the Resource1/Event120 experiment be removed.

The current build therefore does **not** call an Event120 patcher, does not verify a modified Resource1 capacity, and does not include that patcher or its standalone experiment note. The Resource0 64-slot patch remains a separate change. Removing the Resource1 experiment is a controlled isolation step; it does not, by itself, prove that the Resource1 patch was the cause of the reported hang.

Runtime validation is still required: verify the two-BAT build on the user's working directory, then test the first dialogue file, Resource482 record 38, and the next dialogue message.


## Replacement package and original-input validation — 2026-12-20

- Event120/Resource1 capacity experiment was removed from the two-BAT workflow and package. Resource1 receives no special capacity modification; the original instruction at Resource1 `+0x26A30` remains `0x24040046` (70).
- Packaging CI run `50635387961` completed successfully. Artifact `EsVb_RU_FULL_BUILD_KIT_64_NO_EVENT120` (ID `17369422801`) is 261,509 bytes, 60 files, SHA-256 `d24a1cc015def1ba318e150ef63a5151c280d0006d1f94d3b2b440a308f97dac`. ZIP integrity PASS.
- Archive audit: exactly two root BAT entry points; no Event120 patcher, test, experiment note, or `event120` reference in packaged `workflow_two_bat.py`. Resource0 patch/verify remains wired.
- Original EPICA validation: source SHA matches the recorded original. Outer EPICA self-test PASS; unpacked 702 resources; inner-LZSS decoder found 192 resources. Resource0 patch and independent verify both PASS. Resource1 `+0x26A30` is unchanged at `0x24040046`. Resource482 payload SHA remains the original `6de3dd3482fda8a59bc645ff795ba1a9fcdf1a576d996d99fef3163a638ee3da`.
- These checks validate packaging and the isolated Resource0 patch on original input. They do not validate the user's merged translated build or in-game behavior.
