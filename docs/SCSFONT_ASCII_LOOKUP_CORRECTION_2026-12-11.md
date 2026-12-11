# SCSFONT vs W_FONT: verified ASCII lookup comparison — 2026-12-11

## Correction to the previous battle-font hypothesis

The earlier handoff described Resource 6 / W_FONT as the likely candidate for the English battle font because Resource 1 has a complete W_FONT text renderer. That was only an inference and is now disproved for English Latin glyphs by a direct lookup-table comparison against the original EXE and original EPICA resources.

**Confirmed result:** the English Latin glyphs are present in Resource 5 / SCSFONT. In Resource 6 / W_FONT, all 52 A–Z/a–z entries resolve to glyph ID 0 (the default/blank glyph). In SCSFONT, all 52 letters resolve to nonzero glyph IDs.

## Method and exact evidence

Inputs:
- Original `SLPS_014.65`, SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- Original decoded EPICA resource 5 / SCSFONT, SHA-256 `2be5c49f3f1be533aa1739197365db0f6ac1f4ee0798b9e4636cf808f4ad072d`.
- Original decoded EPICA resource 6 / W_FONT, SHA-256 `a89563368059102fe8edd29567121afe7e3f0aa847f91512b1624902a24e7ba8`.

The one-byte text route in the original executable obtains a CP932 pair from the in-EXE remapping table at VA `0x8005A8C8`, file offset `0x4B0C8`. This is the corrected address; old `0x8006A8C8/0x8006A8C9` references are erroneous and must not be reused.

For printable ASCII bytes `0x28–0x7E`, the remap index is `byte - 0x28`. The two bytes at `0x8005A8C8 + 2*index` form a CP932 code pair. For the lead-byte range encountered here (below `0x88`), the font lookup index is:
```text
lookup_index = (lead - 0x81) * 188
             + trail
             - (0x41 if trail >= 0x80 else 0x40)
```
The glyph ID is the LE16 entry at resource offset `0x18 + 2*lookup_index`.

The calculation was performed for all 87 printable ASCII positions `0x28–0x7E`, then cross-applied to the exact lookup tables in resources 5 and 6:
- SCSFONT: 87 / 87 map to nonzero glyph IDs.
- W_FONT: 7 / 87 map to nonzero glyph IDs.
- Latin letters: SCSFONT 52 / 52 nonzero; W_FONT 0 / 52 nonzero.
- For each uppercase A–Z, the remap pairs are `82 60–82 79`, lookup indices 220–245, SCSFONT glyph IDs 59–84, W_FONT glyph ID 0.
- For lowercase a–z, the remap pairs are `82 81–82 9A`, lookup indices 252–277, SCSFONT glyph IDs 85–110, W_FONT glyph ID 0.
- Specific cross-check: lowercase `i` maps to CP932 `82 89`, lookup index 260, SCSFONT glyph ID 93, W_FONT glyph ID 0. Its SCSFONT advance metric is 4 pixels at resource offset `0xCE68`, as independently recorded in `RUSSIAN_FONT_SUPPORT.md`.

The full per-character data is exported in `ascii_font_lookup_comparison.csv` (ASCII byte, CP932 pair, lookup index, both glyph IDs and blank flags). CSV SHA-256: `8506c728c14bf596f64b4d0e1ff9e2426f8ed2c8d51666027e2dce08d1074c85`.

## Interpretation boundary

**Confirmed:** SCSFONT is the font bank that contains the game's mapped English Latin letters. W_FONT is not the source of the English Latin glyph shapes through the standard ASCII remap route.

**Not yet confirmed:** which SCSFONT rendering callsites correspond specifically to the battle screen. Do not equate “contains English letters” with “used by battle” until parent-screen callsites and actual strings are traced.

Next: trace SCSFONT draw-record calls and their parents; map battle labels/status strings (e.g. HP/AP/TP and WEP/DEF/AGL/DEX/POW/BAS, if their callsites use this renderer) to the exact parser and glyph IDs. Keep W_FONT and SCSFONT renderers separate.
