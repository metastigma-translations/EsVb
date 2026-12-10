# Photoshop font crop geometry correction — full grid

## 2026-12-10 correction — full 224-cell font chart restored

The previous 192-cell extraction was wrong. It incorrectly dropped the first wide column (x=0..15), dropped the first narrow column (x=112..119), and used a 15-pixel vertical pitch in the wide block. Both first columns are real glyph cells. Both blocks have a 16-pixel row pitch.

The complete 168×256 image is tiled into two exact regions:
- Wide block: x=0..111, 7 columns × 16 rows, each 16×16. Crop x=16*c, y=16*r; c=0..6 and r=0..15. Total 112.
- Narrow block: x=112..167, 7 columns × 16 rows, each 8×16. Crop x=112+8*c, y=16*r; c=0..6 and r=0..15. Total 112.
- No rows or columns are excluded. Both first columns and all rows r00–r15 are present. Blank-looking cells remain in the manifest as reserved/empty positions.

Source attribution is unchanged: first uploaded image is pirate Russian; second is English original.

Per-cell absolute grayscale difference >48: 53 wide + 43 narrow = 96 changed cells, 3,279 pixels. Full extraction contains 224 Russian crops and 224 corresponding English reference crops.

Use only CP932_Russian_Font_Photoshop_Pack_FULLGRID.zip. SHA-256: a014cff7f890d1693e686431a66ba56d73ebf07f711d7f750309c616ad35f261. The archive has 2,770 entries and passed ZIP CRC validation. Every saved crop was checked pixel-for-pixel against the exact source image region.

The earlier 192-cell pack and all prior grids are superseded. The CP932 66-target Photoshop sheet and importer are unchanged. Screenshot crop coordinates are visual locations, not character-code assignments. Actual artwork and in-game rendering remain untested.