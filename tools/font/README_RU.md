# CP932 Russian Font — Photoshop assembly (wide crop 16×15)

**Use only CP932_Russian_Font_Photoshop_Pack_FULLGRID_WIDE15.zip.** Previous packages incorrectly used a 16×16 wide crop.

## Source images
- First uploaded image: pirate Russian.
- Second uploaded image: English original.

## Correct geometry — crop size is not row pitch

Both source images are 168×256. Each region has 7 columns and 16 rows.

| Region | Crop size | Row pitch | Columns | Rows | Count |
|---|---:|---:|---:|---:|---:|
| Wide | **16×15** | 16 px | 7 | 16 | 112 |
| Narrow | **8×16** | 16 px | 7 | 16 | 112 |
| Total | | | 14 | 16 | 224 |

Coordinates:
- Wide: x=16*c, y=16*r, crop 16×15, c=0..6, r=0..15. The 16th scanline of each 16px row pitch is not part of the wide crop.
- Narrow: x=112+8*c, y=16*r, crop 8×16, c=0..6, r=0..15.

No rows or columns are omitted. Wide crop height is 15, but its row pitch is 16. Narrow crop height and row pitch are both 16.

## Folders
- Pirate_RU_Source/wide_16x15/: 112 Russian wide crops.
- Pirate_RU_Source/narrow_8x16/: 112 Russian narrow crops.
- Pirate_RU_Source/english_reference/: matching English originals.
- cell_manifest.csv: exact coordinates, crop dimensions, row pitch and pixel differences.
- corrected_cell_grid_overlay_4x.png: complete grid over the Russian image.
- pirate_* and english_* contact sheets: all 16 rows.

At absolute grayscale difference >48: 52 wide + 43 narrow = 95 changed cells; 3,140 differing pixels. Crop positions are not character-code labels.

## CP932 target map
- Original ID5 has 1,470 decoded 12×13 1bpp glyphs.
- А–Я: CP932 8440–8460, lookup 564–596, new IDs 1470–1502.
- а–н: CP932 8470–847E, lookup 612–626, new IDs 1503–1517.
- о–я: CP932 8480–8491, lookup 627–644, new IDs 1518–1535.

## Photoshop and import
Open Photoshop_Templates/RU_66_GLYPHS_BLANK_1X.bmp (176×120, BMP24). Use RU_66_INSERT_MAP_GUIDE.png and RU_CP932_66_insert_map.csv. Fill 12×13 target cells in white on black, without antialiasing. Save as RU_66_GLYPHS_EDITED.bmp, then run APPLY_RU_FONT.bat.

The importer passed a synthetic 66-glyph repack/re-unpack test. Actual hand-edited glyph art and in-game rendering remain untested.

FULLGRID_WIDE15 ZIP SHA-256: b3562ead154805213b9a1d9ef66a240a48c51450950191d621a5184be491bb0b.
