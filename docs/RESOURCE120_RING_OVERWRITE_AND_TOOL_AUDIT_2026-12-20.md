# Resource120 ring overwrite and current tooling audit — 2026-12-20

## Baseline and scope

Rechecked the repository after the tools re-upload. Pre-cleanup baseline: `main` HEAD `6eb3b55ff9c4b5efef74750655b3a74c30fcd6ca`. The confirmed glyph ownership analysis below is retained; the obsolete Event120 build integration and its false success claims have since been removed from the current build path.

The exact glyph-write chain is already reconstructed in [RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md](RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md), especially its consolidated state and the instruction-level record/atlas mapping at lines 2388–2497. This note records the current conclusion and corrects the implementation/tooling status against the re-uploaded `main`.

## Confirmed cause of progressive glyph loss

The relevant command in the original Resource120 is at resource offset `0x4C`:

- Bytes: `0A 01 02 00`.
- Text pointer-table index: 2.
- Event-state record: 0.
- The parser uses event record `G+0x14AC` and its first Event120 child packet range, originally `[0,70)`.

The two counters are different fields and must not be conflated:

- `event+0x12` is the glyph packet cursor.
- `child+0x12` is the child text layer's screen-Y translation.

On the normal parser path, `0x800201D4` advances the event packet cursor by the glyph count returned from `0x8001F1CC`. CR/LF changes the pen/row position but does not reset this packet cursor. At the selected child's range end, the cursor wraps to the child base. In the original resource, that means it returns to packet slot 0 after 70 glyph packets.

The overwrite is not a separate “clear first line” operation. One packet index owns both:

1. a 44-byte draw record at `CTX+0x34 + 44*packetIndex`;
2. the corresponding glyph image tile in the atlas.

Instruction-level chain:

- `0x80020444–0x8002047C`: `0x800201D4` uses `event+0x12` to select the draw-record pointer and the start index of the pending atlas upload.
- `0x8001EDF4`: reads the new glyph bitmap, stages 84 bytes, and writes the current pen X/Y into the selected draw record.
- `0x8001EBDC`: maps the same start index to atlas VRAM and uploads the new glyph bitmap into that slot's tile.
- `0x8001E880`: the renderer reads that draw record and emits the sprite using the overwritten coordinates and matching atlas cell.

Therefore, when the packet cursor wraps, later glyphs replace earlier glyphs in-place: both the earlier glyph's bitmap and its old position are overwritten. The next renderer refresh draws the replacement glyph at its new position. No per-glyph fade/clear is involved.

For the previously measured layout estimate (speaker prefix about 19 glyphs; first Russian row about 40–42; second Russian row about 40–42), the first Russian row begins losing slots during the second Russian row, at approximately its glyph 29–31. About 10–14 slots from that first Russian row are already reused by the end of the second Russian row; the next row continues replacing the remainder. These are corpus-based estimates only: the exact four-row text from the user's latest test is not present in the archived kit.

## Why the existing scroll does not prevent this

The four explicit row origins are Y=19/35/51/67. Row 4 crosses the Event120 vertical threshold 66 and causes a `-16px` translation of the child text layer. That movement is separate from the event packet cursor: the scroll changes the child's Y translation, not `event+0x12`, and does not release or remap packet slots.

So the existing routine moves the text layer; it does not implement a three-row record-retention algorithm that removes the oldest row, compacts the remaining two rows, and reuses only the freed third row. The `atomic-scroll` edit changes the cadence of the vertical movement (small repeated steps versus one larger step); it does not change packet ownership. Increasing a child ring from 70 to 160 only postpones the same overwrite until slot 160. Neither change is the requested scrolling/retention fix.

## Separate 43-entry atlas-upload list — not the observed cause

The allocator/glyph-upload manager has a 43-entry dirty-range list. The append path in `0x800201D4` does not test that list's capacity before appending. However, the consolidated Resource120 trace identifies an Event120 same-context one-shot flush path before backend submission and explicitly retracts this queue as the cause of the observed progressive row loss.

Keep these as separate mechanisms:

- possible dirty-list overrun on an unflushed call sequence: a distinct risk, not the confirmed explanation for the visible row loss;
- 70-entry child packet-ring reuse: the confirmed mechanism that replaces the old glyph's position and atlas image in the tested Event120 path.

## Obsolete Event120 build wiring removed

The pre-cleanup `main` tree at `6eb3b55ff9c4b5efef74750655b3a74c30fcd6ca` had a workflow/tool mismatch:

- `epica_tool.py pack` supported only its ordinary `--base` / `--force` options; it did not implement either Event120 flag or the `verify-event120-*` commands.
- `merge_ru_font.py verify-packed` accepted only `--workdir`, `--checkdir` and `--container`.
- `workflow_two_bat.py` nevertheless passed the obsolete atomic-scroll option and the obsolete 160-slot option, called the nonexistent verifiers, and wrote unsupported PASS/capacity claims into the build report.
- the orphan atomic-scroll test imported a patcher module absent from the tree. The standalone document `RESOURCE120_VISIBLE_WINDOW_RING_FIX_2026-12-20.md` incorrectly presented a 160-slot capacity change as completed retention behavior.

The cleanup removes those calls, report fields, orphan test and false-fix document. The build workflow now performs the supported plain EPICA pack, `selftest`, full unpack and `merge_ru_font.py verify-packed` comparison. No packet-capacity or scroll-cadence patch is part of the ordinary build.

This is a tooling cleanup, not a gameplay fix. The 70-packet cursor-overwrite mechanism remains the confirmed static explanation for glyph replacement; visible-row packet retention/recycling is still unimplemented and requires a real in-game test.

## The open text-extraction PR and existing editor tool

PR [#1 — “Add extractor for raw dialogue resources 120–175”](https://github.com/metastigma-translations/EsVb/pull/1) is still open and is based on `main` parent `272e1255000ae1c4522423274cf7a1a8a8f5987e`. Its complete changed-file list has four entries:

- added `tools/epica/raw_dialogue_tool.py` (294 lines);
- added `tools/epica/tests/test_raw_dialogue_tool.py` (94 lines);
- added `docs/EPICA_RAW_DIALOGUE_PREFIX_ANALYSIS.md` (382 lines);
- updated `docs/EPICA_RESOURCE_CATALOG.md`.

The new `raw_dialogue_tool.py` is a read-only extractor for the type-4 resources 120–175. It preserves exact record `raw_hex`, three-byte prefix, CP932 text preview, terminal marker, source offsets and pointer-table mapping. It deduplicates physical target offsets while retaining every table index as an alias to the same record; it does not implement translation insertion/repacking.

The existing `tools/japanese/jp_text_tool.py` already exposes the editable workflow for the same ID120–175 family:

- `validate-event-be16`;
- `dump-event-be16-range`;
- `insert-event-be16-range`.

Its `parse_event_be16_bank` also reads the same BE16 pointer table and three-byte prefix, producing per-table-index editable JSON records consumed by the insertion builder. However, when two adjacent table entries point to the same target, this parser represents the second zero-length interval as an empty block; it does not retain the alias relationship the raw extractor records. Its builder then serializes per-index records rather than preserving physical pointer aliases as aliases.

Conclusion: the PR extractor is **not required for ordinary Russian text dump/edit/import** because the current `jp_text_tool.py` already provides that workflow. It is a complementary forensic/export tool for exact raw bytes and duplicate-pointer relationships, useful for auditing but not a replacement for the editor pipeline. The PR is not documentation-only; the previous checkpoint statement saying it added no extractor/tests was incorrect.

The extractor is absent from current `main` because PR #1 remains open. This current-main absence must not be confused with the PR branch's actual contents.

## Next technical action

Do not change the font, translation, or line speed. For a real fix, the next analysis must design and prove visible-row packet retention/recycling: when the oldest row leaves the visible window, its packet records and atlas cells must become reusable without reassigning slots that still back the two retained rows. Preserve the existing renderer/atlas ownership invariants and test the exact Event120 command path. Do not substitute another ring-size increase for that mechanism.


## 2026-12-20 correction — PR #1 contains a real raw extractor

A complete re-read of `GET /pulls/1/files` corrected the prior checkpoint: PR #1 changes four files, not only the analysis document. It adds `tools/epica/raw_dialogue_tool.py` and `tools/epica/tests/test_raw_dialogue_tool.py`, updates `docs/EPICA_RESOURCE_CATALOG.md`, and adds `docs/EPICA_RAW_DIALOGUE_PREFIX_ANALYSIS.md`.

The raw extractor is read-only. It preserves unique physical record targets and all pointer-table indices that alias them, exact raw bytes, prefix bytes, and decoded CP932 preview. The already-merged `tools/japanese/jp_text_tool.py` remains the editing path for those same ID120–175 resources: `dump-event-be16-range` / `insert-event-be16-range`. Its per-index representation treats a repeated adjacent pointer as an empty interval rather than recording an alias edge.

Correct conclusion: the new PR is unnecessary for ordinary translation import/export, but it adds a distinct forensic raw/alias-preservation export. It is complementary rather than a full duplicate. PR #1 is still open and its source is not part of current `main`. This correction supersedes the earlier inaccurate statement that the PR adds no extractor or tests.


## 2026-12-20 — New Git-based 160-slot build experiment

The prior unsupported Event120 flags remain removed. A new, separate guarded implementation now changes only Resource-1 +0x26A30 from 0x24040046 (70) to 0x240400A0 (160). It validates the two allocator call instructions at +0x26A5C and +0x26AE4, and requires the second child capacity at +0x26AD0 to remain 70.

The new two-BAT workflow applies the patch to unpacked Resource 1, runs the normal pack command, then verifies 160/70 after re-unpack. Scroll cadence remains the original eight 2px steps. This is a bounded capacity experiment; it does not claim that a real visible-row recycling algorithm or an in-game fix exists.