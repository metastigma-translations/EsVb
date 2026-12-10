# CP932 Russian Font — full-grid Photoshop package

Use only CP932_Russian_Font_Photoshop_Pack_FULLGRID.zip. Previous packs dropped the first wide and first narrow columns and used an incorrect row pitch.

Source order: first uploaded image = pirate Russian; second = English original.

## Full 224-cell grid

The source image is 168×256 and is completely tiled into:

| Block | Cell | Columns | Rows | Total |
|---|---:|---:|---:|---:|
| Wide, x=0..111 | 16×16 | 7 | 16 | 112 |
| Narrow, x=112..167 | 8×16 | 7 | 16 | 112 |
| Total | | 14 | 16 | 224 |

Wide coordinates: x=16*c, y=16*r, c=0..6, r=0..15.

Narrow coordinates: x=112+8*c, y=16*r, c=0..6, r=0..15.

No rows or columns are excluded. Both first columns and all rows r00–r15 are included. A blank cell remains a cell; it is not a missing crop.

Folders:
- Pirate_RU_Source/wide_16x16: 112 Russian wide cells.
- Pirate_RU_Source/narrow_8x16: 112 Russian narrow cells.
- Pirate_RU_Source/english_reference: matching English original crops.
- Pirate_RU_Source/cell_manifest.csv: exact coordinates and differences for all 224 pairs.
- Pirate_RU_Source/corrected_cell_grid_overlay_4x.png: full grid; red = changed, yellow = unchanged.

Difference threshold >48: 53 wide + 43 narrow = 96 changed cells and 3,279 differing pixels.

## CP932 insertion target

ID5 contains 1,470 original glyphs at 12×13, 1bpp. Russian targets:
- А–Я: CP932 8440–8460, lookup 564–596, new IDs 1470–1502.
- а–н: CP932 8470–847E, lookup 612–626, new IDs 1503–1517.
- о–я: CP932 8480–8491, lookup 627–644, new IDs 1518–1535.

Open Photoshop_Templates/RU_66_GLYPHS_BLANK_1X.bmp (176×120, BMP24). Use RU_66_INSERT_MAP_GUIDE.png and RU_CP932_66_insert_map.csv. Fill 12×13 white-on-black target cells without antialiasing. Save as RU_66_GLYPHS_EDITED.bmp, then run APPLY_RU_FONT.bat.

The importer passed a synthetic 66-glyph repack/re-unpack test. Real art and in-game rendering remain untested.

FULLGRID ZIP SHA-256: a014cff7f890d1693e686431a66ba56d73ebf07f711d7f750309c616ad35f261.