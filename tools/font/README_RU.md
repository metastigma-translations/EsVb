# CP932 Russian font source crops — exact grid

Two 168×256 source charts are used:

- HEBh5Ur00LdM6oFlftGuihz0y9WZ3nLgr6yX.webp — Russian/pirate table.
- HEBh4TpFOf1f6olVnh6VGjoar6S3nLA5U07.webp — English reference table.

## Required geometry

**The original orientation is 16 rows × 7 columns. Do not transpose it.**

| Region | Individual crop width × height | Vertical row pitch | Columns | Rows | Files per language |
|---|---:|---:|---:|---:|---:|
| Wide | **16×15 px** | 16 px | 7 | 16 | 112 |
| Narrow | **8×16 px** | 16 px | 7 | 16 | 112 |

Wide crop height is **15 pixels, not 16**. For source row r, it includes y=16*r through y=16*r+14. The next row starts at y=16*(r+1). The sixteenth pixel row in each wide pitch is excluded. Narrow crops include all 16 pixels.

Coordinates (r=0..15, c=0..6):

- Wide: x=16*c, y=16*r, crop 16×15.
- Narrow: x=112+8*c, y=16*r, crop 8×16.

Filenames preserve source coordinates: W_r00_c00.png through W_r15_c06.png and N_r00_c00.png through N_r15_c06.png. English references use matching ENG_W and ENG_N names. No rotation, scaling, filtering, interpolation, or index transposition is performed.

## Run

Python 3.9+ and Pillow are required:

```powershell
py -3 -m pip install Pillow
py -3 tools/font/split_glyph_tables.py --ru "HEBh5Ur00LdM6oFlftGuihz0y9WZ3nLgr6yX.webp" --english "HEBh4TpFOf1f6olVnh6VGjoar6S3nLA5U07.webp" --output "out\font_split"
```

The script recreates its output folder, writes 448 individual PNGs, four contact sheets in the original 16×7 orientation, and cell_manifest_16rows.csv. Each saved crop is reopened and checked for exact dimensions and pixel-for-pixel equality with the source rectangle.

- 112 Russian wide crops: 16×15.
- 112 Russian narrow crops: 8×16.
- 112 English wide references: 16×15.
- 112 English narrow references: 8×16.

Total: **448 files**.
