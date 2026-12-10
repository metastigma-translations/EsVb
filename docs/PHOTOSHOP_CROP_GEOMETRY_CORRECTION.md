# Final Photoshop font-crop geometry — canonical 16×15 wide cells

**Canonical package:** `CP932_Russian_Font_Photoshop_Pack_FULLGRID_WIDE15.zip`

This document supersedes the earlier 16×16-wide and 15-pixel-row-pitch descriptions. The source-cell crop dimensions and the row-to-row pitch are separate values.

## Correct source grid

Both source charts are 168×256 pixels. Preserve the native 16-row × 7-column order.

| Region | Cell crop | Horizontal pitch | Vertical row pitch | Grid | Count per language |
|---|---:|---:|---:|---:|---:|
| Wide | **16×15** | 16 px | **16 px** | 7×16 | 112 |
| Narrow | 8×16 | 8 px | 16 px | 7×16 | 112 |

Wide formula: `x=16*c`, `y=16*r`, crop `(x,y,x+16,y+15)`.

Narrow formula: `x=112+8*c`, `y=16*r`, crop `(x,y,x+8,y+16)`.

The wide cell remains **16×15**. Only its vertical pitch is 16 px; the final scanline of each 16-pixel band is outside the crop. No rows or columns are omitted.

## Package validation

- 112 Russian wide + 112 English wide cells, all 16×15.
- 112 Russian narrow + 112 English narrow cells, all 8×16.
- 448 crop files total; ZIP has 2,770 entries.
- ZIP CRC check passed; saved crop dimensions were checked.
- Canonical package SHA-256: `b3562ead154805213b9a1d9ef66a240a48c51450950191d621a5184be491bb0b`.

Do not use `CP932_Russian_Font_Photoshop_Pack_WIDE15_PITCH15.zip`: its JSON manifest says row pitch 16 while its CSV/README/report and actual later-row crops use pitch 15. It is not a consistent source package.

## Insertion target is a different bitmap format

The source crop is not the ID5 glyph record. ID5 stores **12 pixels wide × 13 rows**, 1bpp, 26 bytes. The Photoshop target sheet is 176×120 with 66 destination cells of 12×13 at a 16×20 pitch and 2-pixel origin margin. The importer consumes an edited 24-bit BMP with white ink on black; it reads the 12×13 destination cell and packs 13 little-endian 16-bit rows. It does not resize source PNGs.

Therefore the correct workflow is: keep the original 16×15 crop untouched as the reference; redraw/adapt its ink into a separate 12×13 target cell; then insert that cell into the 176×120 BMP sheet. The importer handles only 1bpp packing and EPICA/ID5 repack verification. See section 15 of `RUSSIAN_FONT_SUPPORT.md` for the exact target coordinates and remaining verification boundary.

## Tool status

The current repository splitter at `tools/font/split_glyph_tables.py` still declares a wide vertical pitch of 15 px, as does its README. It is not the generator for the approved FULLGRID_WIDE15 package. This audit leaves the splitter and its existing crops untouched; do not rerun it to replace the canonical package.
