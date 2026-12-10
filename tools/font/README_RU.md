# CP932 Russian font source crops — correct region-specific pitches

Native source orientation: **16 rows × 7 columns**. Do not transpose.

| Region | Crop width × height | Horizontal pitch | Vertical pitch | Row starts (1-based) |
|---|---:|---:|---:|---|
| Wide | **16×15 px** | 16 px | **15 px** | **1, 16, 31, 46, …** |
| Narrow | **8×16 px** | 8 px | 16 px | 1, 17, 33, 49, … |

Wide coordinates (zero-based): x = column × 16; y = row × 15; crop = (x, y, x+16, y+15). Thus wide row 1 starts at source pixel 1, row 2 at pixel 16, and row 3 at pixel 31. There is no 16-pixel vertical stride for wide glyphs.

Narrow coordinates: x = 112 + column × 8; y = row × 16; crop = (x, y, x+8, y+16).

Russian source: HEBh5Ur00LdM6oFlftGuihz0y9WZ3nLgr6yX.webp.
English reference: HEBh4TpFOf1f6olVnh6VGjoar6S3nLA5U07.webp.

Run with Python 3.9+ and Pillow:
```powershell
py -3 -m pip install Pillow
py -3 tools/font/split_glyph_tables.py --ru HEBh5Ur00LdM6oFlftGuihz0y9WZ3nLgr6yX.webp --english HEBh4TpFOf1f6olVnh6VGjoar6S3nLA5U07.webp --output out\font_split
```

The script generates 448 exact PNG crops, four contact sheets in native 16×7 order, region-pitch overlays, a coordinate manifest, and a verification report. It checks every saved PNG for exact dimensions and pixel-for-pixel equality with the source rectangle.

- Russian wide: 112 × 16×15.
- Russian narrow: 112 × 8×16.
- English wide: 112 × 16×15.
- English narrow: 112 × 8×16.
