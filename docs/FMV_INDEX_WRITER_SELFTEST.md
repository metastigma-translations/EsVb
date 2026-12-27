# FMV index-writer Windows self-test

## Purpose

This tool tests the FMVHD003 index writer and its finalization gates without launching the game. It runs the production-linked regression test from the pinned PSXRecomp runtime against three synthetic tagged source streams.

Run `TEST_FMV_INDEX_WRITER.bat`. A successful run exits with code 0 and prints:

`PASS FMV bounds, lifecycle and guest timeline`

The regression covers the configured original-disc source ranges:

| SetLoc | Frames | Inclusive final LBA |
|---:|---:|---:|
| 55409 | 1380 | 69208 |
| 69209 | 1380 | 83008 |
| 83009 | 584 | 88848 |

It verifies FMVHD003 output headers, frame counts, index lookup LBAs, final-frame drain, and rejection of incomplete/ambiguous streams.

## What this does not do

- It does not launch EsVb or play a cutscene.
- It does not create authentic indexes from the original disc. All generated files use synthetic pixels and LBAs and are deleted by the test.
- It does not prove that the real Windows CD → DMA → MDEC → scanout path feeds valid source tags.
- It does not provide a command to jump the game to SetLoc 83009. That event is initiated by the game's endgame logic.

Use the separate `CAPTURE_FMV_INDEXES.bat` only when you need authentic signatures from an original gameplay cutscene. A real early cutscene is sufficient for the first Windows integration check. An authentic 83009 capture needs an endgame save/state or reaching that in-game event.
