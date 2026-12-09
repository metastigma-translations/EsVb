# Photoshop font source-crop correction

Date: 2026-12-10

The previous extraction was wrong and must not be used. It treated x=0..15 and x=112..119 as glyph columns, and cut the wide table at 16px vertical steps. The resulting crops sliced character strokes and sometimes combined adjacent line fragments.

Correct source attribution:
- First uploaded image HEBh5... = pirate Russian.
- Second uploaded image HEBh4... = English original.

Correct source-cell geometry:
- Wide block: x=16+16*c, y=15*r, c=0..5, r=0..15, cell 16×15; 96 cells.
- Narrow block: x=120+8*c, y=16*r, c=0..5, r=0..15, cell 8×16; 96 cells.
- x=0..15 and x=112..119 are gutter/separator strips, not glyph columns.
- Total actual source cells: 192.

Comparison rule: convert each crop to grayscale and count pixels where absolute RU-vs-EN difference is greater than 48. Results: 45 changed wide cells + 42 changed narrow cells = 87 changed cells; 3,192 pixels above threshold.

The corrected Photoshop pack is CP932_Russian_Font_Photoshop_Pack_FIXED.zip. It includes corrected Russian/English crops, a 192-row manifest, contact sheets, a corrected grid overlay, the original ID5 atlas, CP932 insertion map, blank 176×120 BMP and post-Photoshop importer.

ZIP SHA-256: 65afbe4538a5c2867a547da2c6a43a4a9981d9345b2b86525d89f948a8c4bb1f.
CRC validation passed; archive contains 2,886 entries.

Important limits:
- Crop coordinates are visual positions, not CP1251/CP932 code points.
- The screenshots are antialiased display references, not original 1bpp bitmap records.
- The 66 CP932 insertion targets and importer have not changed.
- The importer was tested with synthetic glyphs; final artwork and in-game rendering are not yet tested.
