# CP932 Russian font source splitter

The font table sources are two 168×256 pixel images:

- `HEBh5Ur00LdM6oFlftGuihz0y9WZ3nLgr6yX.webp` — Russian/pirate chart.
- `HEBh4TpFOf1f6olVnh6VGjoar6S3nLA5U07.webp` — English reference chart.

The splitter keeps source coordinates intact, then lays the extracted fragments out as **7 rows × 16 columns** for inspection and selection.

## Exact geometry

| Region | Crop width × height | Source row pitch | Source grid | Delivery grid | Count per language |
|---|---:|---:|---:|---:|---:|
| Wide | **16×15 px** | 16 px | 7 × 16 | **7 × 16** | 112 |
| Narrow | **8×16 px** | 16 px | 7 × 16 | **7 × 16** | 112 |

Source coordinates (`source_column = 0..6`, `source_row = 0..15`):

- Wide: `x = 16 * source_column`, `y = 16 * source_row`, crop `(16, 15)`.
- Narrow: `x = 112 + 8 * source_column`, `y = 16 * source_row`, crop `(8, 16)`.

Delivery ordering is deliberately transposed for a 7-row sheet:

- `display_row = source_column` (0..6)
- `display_column = source_row` (0..15)

This changes only ordering and filenames. It does **not** rotate, scale, filter, threshold, or otherwise modify pixels. Blank cells are retained. The next wide crop starts 16 pixels below the preceding crop even though the wide crop is only 15 pixels high.

## Run

Python 3.9+ and Pillow are required:

```powershell
py -3 -m pip install Pillow
py -3 tools/font/split_glyph_tables.py --ru "path\to\HEBh5Ur00LdM6oFlftGuihz0y9WZ3nLgr6yX.webp" --english "path\to\HEBh4TpFOf1f6olVnh6VGjoar6S3nLA5U07.webp" --output "out\font_split"
```

The script rejects source images that are not exactly 168×256. Output includes 448 individual PNGs (224 Russian + 224 English), four contact sheets arranged 7×16, source-grid overlays, `cell_manifest_7rows.csv`, and `SPLIT_REPORT_7ROWS.txt` with input SHA-256 values.

## Validation

Each saved PNG is reopened and checked for exact dimensions and pixel-for-pixel equality with its source rectangle.

- 112 Russian wide crops, each 16×15.
- 112 Russian narrow crops, each 8×16.
- 112 English wide references, each 16×15.
- 112 English narrow references, each 8×16.

Total: **448 individually sliced files**.
