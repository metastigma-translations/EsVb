# Russian font support — CP932 Cyrillic path

**Checkpoint:** 2026-12-10  
**Evidence state:** CP932 byte mapping and ID5 lookup holes confirmed from the supplied original binaries. Font-resource layout change has passed structural and LZSS round-trip checks with placeholder bitmap payloads. Runtime rendering of completed glyph artwork has not yet been tested.

## 1. Main finding

The original text path already accepts the complete Russian alphabet through its existing two-byte Shift-JIS/CP932 path. The missing part is the bitmap mapping, not a new character encoding.

Python's \`cp932\` codec encodes and decodes all 66 Russian letters, including Ё/ё. The exact byte assignments are:

| Characters | CP932 byte pairs | Glyph lookup indices |
|---|---|---|
| А–Я (33) | \`84 40\`–\`84 60\` | 564–596 |
| а–н (15) | \`84 70\`–\`84 7E\` | 612–626 |
| о–я (18) | \`84 80\`–\`84 91\` | 627–644 |

The byte sequence for all 66 letters is 132 bytes and round-trips through Python \`cp932\` exactly.

## 2. Executable path

Confirmed from the PS-X EXE disassembly:

- \`0x8001F1CC\` is the text-stream parser.
- Lead byte \`0x84\` enters the existing two-byte path: the parser tests the high-byte group with \`(lead & 0xE0) == 0x80\`. It is not the special \`0x81 0x40\` case.
- The parser calls \`0x8001EDF4\` with the two bytes.
- For lead bytes below \`0x88\`, the glyph lookup index is:
  
  \`index = (lead - 0x81) * 188 + normalized_trail - 0x40\`

  where \`normalized_trail = trail - 1\` for trail bytes at or above \`0x80\`, otherwise it is the trail byte unchanged.

Examples:
- \`84 40\` → \`3 * 188 + 0 = 564\`
- \`84 60\` → 596
- \`84 70\` → \`564 + (0x70 - 0x40) = 612\`
- \`84 80\` → \`564 + (0x7F - 0x40) = 627\`
- \`84 91\` → 644

The resulting index selects an LE16 glyph ID from the primary table in resource ID5. The bitmap address is \`bitmap_base + glyph_id * 26\`. Thus no new byte parser or custom code page is required for these characters.

## 3. What the original font contains

Resource ID5 (\`SCSFONT\`) is the confirmed active font source for the traced text renderer.

| Field | Original value |
|---|---:|
| Compressed size in EPICA.BIN | \`0x8D20\` |
| Expanded size | \`0xE6B4\` (59,060 bytes) |
| Allocated output capacity | \`0xF000\` (61,440 bytes) |
| Primary lookup table | \`0x18\`, 7,168 LE16 entries |
| Primary glyph bitmap base | \`0x3818\` |
| Primary bitmap end | \`0xCD64\` |
| Primary glyphs | 1,470 IDs, 0–1,469 |
| Optional secondary map | \`0xCE7C\` |
| Optional secondary bitmap base | \`0xD27C\` |
| Original resource end | \`0xE6B4\` |

The source glyph is 26 bytes: 13 little-endian 16-bit rows, 12 one-bit pixels per row. The renderer expands each glyph to an 84-byte 4bpp runtime-cache slot: 12×13 pixels plus a cleared row. Immediately after the primary bitmap bank is a **280-byte per-index horizontal-advance table** at `0xCD64–0xCE7B`; the ID5 header word at `+0x08` points to this table. The optional secondary map begins at `0xCE7C`.

Direct inspection of the original ID5 primary lookup table found that **all 66 Russian character indices (564–596 and 612–644) currently contain glyph ID 0**. The cells are therefore present in the parser's table address space but point to the default/blank glyph. Resource ID6 has the same 66 zero entries, but ID6 is only known to be loaded and stored at \`0x80066598\`; a static consumer has not been established. Do not select ID6 as the translation font without new runtime evidence.

## 4. Safe ID5 extension layout

The primary bitmap bank has no unused glyph IDs: its 1,470 bitmap records cover IDs 0–1,469. Add 66 new records with IDs 1,470–1,535.

Each glyph bitmap is exactly 26 bytes (13 little-endian 16-bit rows, 12 used bits per row). Insert the 66 records immediately after the old primary bitmap bank at \`0xCD64\`. Their total size is:

\`66 * 26 = 1,716 = 0x6B4 bytes\`.

The old optional secondary section and all subsequent bytes move forward by \`0x6B4\`. Its contents are copied unchanged. Set the 66 primary-table entries as follows:

- \`lookup[564 + n] = 1470 + n\`, for uppercase А–Я, \`n = 0..32\`.
- \`lookup[612 + n] = 1503 + n\`, for lowercase а–я, \`n = 0..32\`.

Update the six LE32 header values at offsets \`0x00–0x14\` to:

| Header offset | Meaning | New value |
|---:|---|---:|
| \`+0x00\` | Primary map | \`0x18\` |
| \`+0x04\` | Primary bitmap base | \`0x3818\` |
| \`+0x08\` | Primary bitmap end | \`0xD418\` |
| \`+0x0C\` | Secondary map | \`0xD530\` |
| \`+0x10\` | Secondary bitmap base | \`0xD930\` |
| \`+0x14\` | Expanded resource end | \`0xED68\` |

The final expanded size is \`0xED68\`, below the existing \`0xF000\` allocation, with \`0x298\` (664) bytes remaining. This leaves the current executable allocation size unchanged. The secondary section remains byte-identical after relocation.

### Structural test performed

A local structural patch was built with 66 placeholder (blank) 26-byte glyph records. Checks passed:

- all 66 original lookup cells were zero before patching;
- all 66 cells point to IDs 1,470–1,535 afterward;
- existing primary bitmap bytes are unchanged;
- the full secondary map and bitmap/tail are byte-identical after the shift;
- all header offsets match the new boundaries;
- expanded size \`0xED68\` is within \`0xF000\`;
- game-compatible LZSS encode/decode round-trip reproduced the patched expanded resource byte-for-byte.

This proves the resource layout and capacity calculation, **not** the visual quality or in-game appearance of the final glyph artwork.

## 5. Original-game insertion sequence

1. Create a 66-glyph bitmap set at 12×13, 1bpp, using the exact row/bit orientation verified against existing ID5 glyphs.
2. Patch the ID5 table and append the new bitmap records using the layout above. Preserve the shifted secondary section exactly.
3. Recompress ID5 with the game's LZSS codec.
4. Replace resource ID5 in EPICA.BIN and rebuild the outer directory/offsets with the EPICA packer.
5. Insert Russian text into supported text banks using CP932. The existing text inserter already accepts the 66 Cyrillic letters; it does not need CP1251 or arbitrary byte substitutions.
6. Re-run container, LZSS, font-table, and text-pointer validators, then test in an emulator/on hardware.

Under the traced loader, ID5 is loaded into a `0xF000` buffer through resource ID5. No parser or glyph-lookup EXE patch is needed for CP932 `0x84xx` to resolve the 66 new bitmaps. The bitmap-only variant remains full-width at 12 pixels per Cyrillic character; matching original English proportional advances additionally requires the EXE threshold patch and expanded ID5 metric table described in section 17. Both variants still require emulator/runtime testing with real glyph artwork.

## 6. Native-port integration

The current EsVb Git tree is a research workspace: it contains documentation and tool archives, but no native renderer/runtime source tree or CMake project. Therefore no port-side renderer code has yet been modified or claimed as tested.

There are two viable implementation paths:

### Faithful bitmap-font path

- Keep the original CP932 text bytes and the original control-code parser.
- Load the extended ID5 resource.
- Use the existing CP932 pair-to-table-index rule, then the LE16 glyph ID and 26-byte bitmap record.
- Convert the 1bpp rows to the port's texture/atlas format. Preserve the original 12×13 cell and advance/line metrics when matching the PS1 look.

This makes the port and original game share the same 66 glyph bitmaps and table assignments.

### Unicode/native-font path

- Decode source CP932 text to Unicode. CP932 already decodes the Cyrillic bytes to the correct Unicode characters.
- Keep command/control bytes and formatting tokens separate from text decoding.
- Render Unicode through a TTF/OTF font with Cyrillic coverage, using the port's normal text renderer.
- Preserve the original line breaks, colour/delay commands, alignment, and text-box clipping independently of the chosen font.

This path does not require the original ID5 bitmap-resource extension in the port. It is the simpler route if the port has already replaced the PS1 font renderer with a Unicode-capable renderer.

The exact choice depends on the port's current text-rendering code, which is not present in the EsVb repository tree.

## 7. Remaining work and boundaries

- **Open:** create and visually review the 66 12×13 bitmap glyphs; confirm bit orientation, baseline, spacing and visual weight against the original font.
- **Open:** perform an emulator/runtime test with the modified ID5 resource.
- **Open:** determine whether the optional secondary ID5 map or the \`MFONT\` lead is used in any alternate renderer path.
- **Open:** resource ID6's runtime consumer; do not assume it is a battle or alternate font.
- **Open:** full static-text coverage. The current three text inserters cover only IDs357–408, 120–175 and 26 nested banks. ID0–3, IDs413–418/480 and the static text pools in SLPS_014.65 still need pointer/format work.
- **Open:** native port source/repository and its actual text-renderer implementation.

### CP932 tool correction

The earlier documentation sentence claiming that Cyrillic is not representable in CP932 was incorrect. The text tool uses Python's \`cp932\` codec and can already encode all 66 Russian letters. The unpatched ID5 lookup table is what currently prevents the original game from displaying them. A committed regression test at `tools/japanese/tests/test_cyrillic_cp932.py` verifies the exact 66-character mapping.

## 8. User-supplied English and pirate-Russian font charts

The first supplied 168×256 image is the pirate Russian chart; the second is the English original. The corrected archive preserves that order.

The actual chart geometry is **not** a 7+7 uniform grid. The two 16×16 / 8×16 assumptions used in the earlier crop were wrong: they treated two separator/margin strips as glyph columns and gave the wide region the wrong row pitch.

Correct source cells:

| Region | Origin | Columns | Rows | Cell | Total |
|---|---|---:|---:|---:|---:|
| Wide | x=16, y=0 | 6 | 16 | 16×15 | 96 |
| Narrow | x=120, y=0 | 6 | 16 | 8×16 | 96 |

Coordinate formulae:
- Wide cell (row r, column c): x = 16 + 16*c; y = 15*r; size 16×15.
- Narrow cell (row r, column c): x = 120 + 8*c; y = 16*r; size 8×16.
- x=0..15 and x=112..119 are margin/separator strips, not glyph columns. They are retained separately only as visual references.

Comparing the pirate image (first) against the English image (second), per-cell absolute grayscale difference >48 gives **45 changed wide cells + 42 changed narrow cells = 87 changed cells**, across the 192 actual glyph cells, with 3,192 pixels above the threshold.

The screenshots are antialiased visual references, not original 1bpp font records. The positional crop names W_rXX_cYY and N_rXX_cYY do not identify Unicode, CP1251 or CP932 values. Do not infer a letter assignment from the coordinate alone. The older 224-crop extraction and its contact sheets were invalid and are superseded by the fixed archive.

## 9. Original executable's single-byte and double-byte input paths

A fresh instruction-level read of the original PS-X EXE at file offset 0x0F9CC (runtime VA 0x8001F1CC) confirms two routes into the existing glyph decoder:

### Double-byte route — confirmed

- The parser tests input_byte & 0xE0.
- Values whose masked result is 0x80 (lead range 0x80–0x9F) or 0xE0 (lead range 0xE0–0xFF) enter the two-byte path.
- The pair 0x81 0x40 is specially handled; other pairs call 0x8001EDF4.
- Thus all 66 target CP932 pairs from section 2 (lead byte 0x84) already use the original two-byte path. No new parser branch is needed for them.

### Single-byte remapping route — confirmed

For non-lead bytes, the parser has a separate mapping path. Its generic mapped ranges from the tested branch conditions are:

- 0x28–0x7E: mapping index byte - 0x28 (indices 0–86).
- 0xA1–0xDF: mapping index byte - 0x48 (indices 89–151).

Bytes 0x20–0x27 are not mapped through this table; space and control characters are handled separately.

At 0x8001F2E8–0x8001F300, it forms a two-byte pair from the table at address `0x8005A8C8 + 2*index` (the instruction sequence forms odd address `0x8005A8C9`, then loads bytes at `-1` and `+0`), then calls the same 0x8001EDF4 renderer. The LUI/ADDIU arithmetic is `0x80060000 - 0x5737 = 0x8005A8C9`; the previously recorded `0x8006A8C9` was an effective-address error.

For the mapped ASCII range 0x28–0x7E, index = byte - 0x28. For 0xA1–0xDF, index = byte - 0x48. The actual used pair bytes span `0x8005A8C8–0x8005A9F7` (indices 0–151, with unused index gaps). The earlier claim that this table overlapped callback-table area `0x8006A928–0x8006A9B8` is withdrawn; the addresses are different and there is no such overlap.

### Consequence for CP1251

The original parser does **not** accept standard CP1251 as an unchanged single-byte stream:

- CP1251 uppercase 0xC0–0xDF lies inside the single-byte remapping range 0xA1–0xDF.
- CP1251 lowercase 0xE0–0xFF is classified as two-byte lead bytes by the original parser.
- CP1251 Ё/ё at 0xA8/0xB8 also depends on the single-byte remapping table.

Therefore, the pirate build must either patch the parser's lead-byte handling, use a custom mapping, or use the existing CP932 double-byte route. The screenshots do not prove which method was used.

## 10. Revised implementation choices

### Route A — direct CP932 Cyrillic pairs (ready for manual glyph art)

Keep the existing parser unchanged. Add the 66 Cyrillic bitmaps to resource ID5 and update primary lookup cells at indices 564–596 and 612–644. The translator emits the corresponding two-byte CP932 sequences. The structural extension and capacity test are documented in section 4. The manual Photoshop sheet and post-edit importer are documented in section 12.

### Route B — reproduce the pirate's single-byte mapping

Recover the pirate executable and font/resource data, then diff them against the English original. Establish:
1. whether its parser still has the same lead-byte tests at 0x8001F22C;
2. which one-byte values are mapped and what byte pairs the table at 0x8005A8C8 produces;
3. which ID5 bitmap records are replaced;
4. whether any code patch, font-table patch, or text-encoding converter accompanies the bitmaps.

Do not infer CP1251 from the visual glyph chart alone.

### Native port

For a modern Unicode renderer, decode the game's source encoding into Unicode and render Cyrillic from a TTF/OTF with Cyrillic coverage; keep control bytes/commands separate. If exact pirate parity is required, first reconstruct its byte-to-glyph map. The EsVb repository still has no native port source/runtime tree, so this is a design/analysis result, not a port-code change.

## 11. Remaining input needed for exact pirate reconstruction

The screenshots provide the visible 224 crop positions but not the pirate binary mapping or original raw bitmap records. The next decisive input is the pirate build's SLPS_014.65 and EPICA.BIN (or an ISO containing them). With those, compare:
- parser instructions around file offset 0x0F9CC / VA 0x8001F1CC;
- resource ID5 expanded data and all header/table entries;
- the one-byte mapping table's initializer and runtime address;
- actual glyph records corresponding to the changed source cells.

## 12. Photoshop assembly pack and exact CP932 insertion map

The fixed Photoshop pack is CP932_Russian_Font_Photoshop_Pack_FIXED.zip. It contains:

- decoded ID5 primary atlas (all 1,470 glyphs) and each exact 12×13 PNG;
- decoded ID5 secondary glyphs and ID6 reference glyphs;
- corrected pirate source crops: 96 wide cells (16×15) and 96 narrow cells (8×16), with English comparison crops;
- a corrected 192-cell manifest, contact sheets and overlay showing the real cell boundaries;
- the 66-letter CP932 target map, BMP template and target guide;
- apply_ru_glyphs.py and APPLY_RU_FONT.bat for post-Photoshop insertion.

The correct source folders are:
- Pirate_RU_Source/wide_16x15 — Russian W_rXX_cYY crops.
- Pirate_RU_Source/narrow_8x16 — Russian N_rXX_cYY crops.
- Pirate_RU_Source/english_reference/wide_16x15 — matching English crops.
- Pirate_RU_Source/english_reference/narrow_8x16 — matching English crops.

### Manual Photoshop workflow

1. Open Photoshop_Templates/RU_66_GLYPHS_BLANK_1X.bmp (176×120, 24-bit RGB) as the editable target sheet.
2. Keep RU_66_INSERT_MAP_GUIDE.png and RU_CP932_66_insert_map.csv open. Target order is row-major: А…Я, then а…я.
3. Pick glyph shapes only from the corrected Russian W_/N_ folders. The source crops are now geometrically aligned, but their coordinate names are not character-code labels. Use visual shape recognition; do not infer CP1251/CP932 from a filename.
4. Fit the selected shape into the target's 12×13 pixel drawing area. Use nearest-neighbor and avoid antialiasing.
5. Save as Photoshop_Templates/RU_66_GLYPHS_EDITED.bmp, exactly 176×120, uncompressed 24-bit RGB.

### Post-Photoshop import

The importer validates the source EPICA SHA-256, original ID5 SHA/header and all 66 target lookup cells. It appends glyph IDs 1470–1535, shifts the secondary ID5 data intact, updates the header, repacks EPICA and unpacks it again to verify ID5 byte-for-byte.

The structural layout after insertion remains:
- new ID5 primary bitmap end: 0xD418;
- secondary map: 0xD530;
- secondary bitmap: 0xD930;
- expanded resource end: 0xED68, below the existing 0xF000 allocation.

The pipeline was tested using 66 synthetic nonblank glyphs. Repack and re-unpack passed, ID5 matched byte-for-byte, and all 66 lookup entries pointed to IDs 1470–1535. The real Russian artwork still needs manual Photoshop work and has not been tested in-game.

**Fixed Photoshop ZIP SHA-256:** 65afbe4538a5c2867a547da2c6a43a4a9981d9345b2b86525d89f948a8c4bb1f.
The fixed ZIP contains 2,886 entries and passes ZIP CRC validation. This replaces the earlier wrongly gridded archive; do not use the 224-cell crops.

## 14. Latest correction: full 224-cell chart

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

## 2026-12-10 final geometry correction — wide crop is 16×15, row pitch is 16

The previous FULLGRID pack still used 16×16 for the wide crop. The actual wide glyph crop is **16×15**, while the row pitch is **16px**. The narrow crop is **8×16**, also with a 16px row pitch. Do not confuse crop height with vertical pitch.

Exact complete source grid (both screenshots are 168×256):
- Wide: 7 columns × 16 rows; crop 16×15; x=16*c, y=16*r; the last scanline of each 16px pitch is excluded from the wide crop.
- Narrow: 7 columns × 16 rows; crop 8×16; x=112+8*c, y=16*r.
- Total: 112 wide + 112 narrow = 224 cells. No rows or columns are omitted.

The new archive is CP932_Russian_Font_Photoshop_Pack_FULLGRID_WIDE15.zip.
- Wide crop count: 112; each PNG is exactly 16×15.
- Narrow crop count: 112; each PNG is exactly 8×16.
- Matching English reference crops: 224.
- All 448 saved Russian/English crops were compared pixel-for-pixel with their exact source coordinates.
- At absolute grayscale difference >48: 52 wide + 43 narrow = 95 changed cells; 3,140 differing pixels.
- ZIP: 2,770 entries; CRC validation passed.
- SHA-256: b3562ead154805213b9a1d9ef66a240a48c51450950191d621a5184be491bb0b.

This supersedes CP932_Russian_Font_Photoshop_Pack_FULLGRID.zip and every earlier geometry version. Only use the FULLGRID_WIDE15 archive. The CP932 66-letter target map and post-Photoshop importer are unchanged. Real Russian glyph artwork and in-game rendering are still pending.


## 15. 2026-12-10 audit — source 16×15 crops versus ID5 12×13 insertion cells

This audit checks the existing cutter, the approved crop package and the post-Photoshop importer. **The crop geometry is left unchanged.** The 16×15 source cell is a reference/source bitmap; the original Japanese ID5 target record is a different 12-pixel-wide by 13-row bitmap.

### 15.1 Canonical source crop package

Use only `CP932_Russian_Font_Photoshop_Pack_FULLGRID_WIDE15.zip` for the reviewed 168×256 source charts.

- Wide crops: 112 Russian + 112 English reference PNGs, each exactly **16×15**.
- Wide source row pitch: **16 px**; coordinates are `x=16*c, y=16*r`. The 15-pixel crop does not change to 16×16.
- Narrow reference crops: 112 Russian + 112 English PNGs, each 8×16; `x=112+8*c, y=16*r`.
- Archive: 2,770 entries; ZIP CRC test passed.
- SHA-256: `b3562ead154805213b9a1d9ef66a240a48c51450950191d621a5184be491bb0b`.

The later Library file named `CP932_Russian_Font_Photoshop_Pack_WIDE15_PITCH15.zip` is internally inconsistent and must not replace the canonical archive: its `manifest.json` says wide row pitch 16, but `cell_manifest_pitch15.csv`, README and split report specify y=15*r. Its row-1 and later wide crops differ from the canonical package. SHA-256 of that inconsistent archive: `24c4af59f82558ee98d69aba0ce696d233a39ea7020b96412fe0cae14c628dd5`.

### 15.2 Important: the repository splitter is not the final insertion tool

The committed `tools/font/split_glyph_tables.py` extracts source images; it does not create ID5 glyph records. Its current `WIDE` configuration uses `yp=15`, matching the obsolete `tools/font/README_RU.md` text. Do not rerun this older splitter to regenerate the approved source grid. The reviewed FULLGRID_WIDE15 archive already contains the correct 16×15 wide crops at a 16-pixel row pitch.

No code or crop files were changed in this audit.

### 15.3 What the ID5 importer actually accepts

The importer is `apply_ru_glyphs.py` inside the Photoshop ZIP; it is not currently a standalone file in the Git tree. `APPLY_RU_FONT.bat` calls it after the user edits the montage sheet.

The importer does **not** paste 16×15 PNGs directly. It accepts:
- `RU_66_GLYPHS_EDITED.bmp`, exactly 176×120, uncompressed 24-bit RGB;
- white glyph pixels on black background;
- an 11-column × 6-row destination sheet;
- each destination glyph cell exactly 12×13, with pitch 16×20 and origin (2,2).

For target column c and row r, it reads:
`x0 = 16*c + 2`, `y0 = 20*r + 2`, then exactly 12×13 pixels.

Each destination pixel whose maximum RGB component is at least 128 becomes an ink bit. The importer writes 13 little-endian 16-bit row words; only 12 bits per row are used. The result is exactly 26 bytes per ID5 glyph. The output IDs are 1470–1535, mapped by the CSV to CP932 lookup indices 564–596 and 612–644.

The transparent 176×120 PNG and individual 12×13 PNGs are templates/reference assets. The existing BAT importer reads the edited **BMP**, not a 16×15 source PNG and not the transparent PNG template.

### 15.4 Correct adaptation path from 16×15 to 12×13

Keep every approved 16×15 source crop untouched. For each of the 66 Cyrillic characters:
1. Visually identify the matching Russian source crop. The names `W_rXX_cYY` are coordinates only; neither the crop filenames nor the CP932 CSV automatically identify which source cell represents which letter.
2. Adapt the glyph artwork into a **new 12×13 one-bit target cell**. Do not paste the 16×15 crop at native size, because it would exceed the ID5 target by 4 columns and 2 rows.
3. Preserve the glyph's proportions and baseline while fitting its actual ink bounds into the 12×13 target. Use nearest-neighbour/pixel editing and a hard black/white result; do not use bilinear antialiasing. A proportional fit may leave one or two blank rows for baseline/diacritic placement. Stretching 16×15 independently to 12×13 is possible but changes aspect ratio, so it should only be used after visual comparison.
4. Place the resulting 12×13 bitmap in the mapped cell of the 176×120 BMP sheet. The importer then performs only thresholding and 1bpp packing; it does no scaling or resizing.

A separate 16×15-to-12×13 adapter can be added later without changing the source splitter. It must take an explicit per-character source-crop map and preserve manual baseline corrections. That map does not exist in the current CSV; it maps characters to destination CP932 indices and new glyph IDs only.

### 15.5 Verification boundary

The package's importer passed the documented synthetic 66-glyph repack/re-unpack test. The actual Russian artwork has not yet been assembled into the 12×13 cells, the real edited sheet has not been imported, and no in-game rendering test has been performed. The successful synthetic test is structural validation only.


### 15.6 Independent synthetic insertion test against the original container (2026-12-10)

The archived importer was executed against the supplied original archive, not just inspected statically.

- Original `EPICA.BIN` SHA-256 matched the importer's required source: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- Its unpacked ID5 matched the required original SHA-256: `2be5c49f3f1be533aa1739197365db0f6ac1f4ee0798b9e4636cf808f4ad072d`.
- A temporary 176×120 BMP containing 66 distinct nonblank synthetic 12×13 patterns was passed to `apply_ru_glyphs.py`.
- The importer accepted all 66 target cells and enlarged ID5 from `0xE6B4` (59,060 bytes) to `0xED68` (60,776 bytes), within the existing `0xF000` allocation.
- The repacked outer EPICA remained 46,120,960 bytes. The tool unpacked the rebuilt file again; all 702 resources matched their patched work-directory versions.
- Comparing the expanded resource directories showed that **only `resources/0005.bin` changed**. ID5 after re-unpack was byte-identical to the patched ID5; no re-unpack mismatches were found.
- Synthetic output container SHA-256: `a48a1a2d028cf3aee960cbca905e7570e975b6d18882c640d1df0f7fc3fa01c4`.
- The original `EPICA.BIN` and original unpacked work directory were not modified.

This proves the 12×13-to-26-byte ID5 insertion, outer repack and re-unpack validation on the actual original container. It does **not** validate the visual quality of the 16×15-to-12×13 reduction or in-game glyph appearance; the synthetic patterns were used only to test the insertion pipeline.


## 16. 2026-12-10 runtime rendering audit — Cyrillic pen advance

The original `SLPS_014.65` was disassembled directly. The Cyrillic path does **not** use zero-valued per-character metrics and does **not** overprint the letters. The relevant branch in `0x8001EDF4` assigns a fixed 12-pixel advance to all 66 target CP932 indices.

### Confirmed instruction path

1. `0x8001F1CC` reads the CP932 lead/trail pair and calls `0x8001EDF4`. For lead byte `0x84`, the resulting lookup index is 564–596 or 612–644.
2. `0x8001EDF4` expands the 12×13 1bpp bitmap and writes the current pen coordinates into the next draw record:
   - `0x8001EFF0–0x8001EFF8`: descriptor current X (`+0x18`) → draw record `+0`.
   - `0x8001F000–0x8001F008`: descriptor current Y (`+0x1A`) → draw record `+2`.
3. Advance selection is at `0x8001F00C–0x8001F074`. The branch-delay slots are material and must be read as MIPS delay slots:
   - If descriptor `+0x20` is nonzero **and** lookup index is below 462, the delay slot at `0x8001F020` supplies advance 8.
   - Otherwise, the code checks `index < 752` and, in the delay slot at `0x8001F02C`, checks `index < 280`.
   - Only indices **below 280** branch to `0x8001F040` and read a variable advance byte from the relocated pointer at font header `+8`, indexed by the character index.
   - Indices 280 and above take the fixed-width path at `0x8001F038–0x8001F03C`, whose delay slot sets `$t2 = 12`. Indices 752 and above also take this 12-pixel path.
4. Descriptor `+0x2A` is then added to the chosen advance at `0x8001F074–0x8001F080`. In the unpatched original EXE, the two base ID5 initializers set this field to zero:
   - `0x800166D8`: `sh $zero, 42($a0)`.
   - `0x800194B0`: `sh $zero, 42($a0)`; this is the initializer for the shared `global+0x142C` descriptor used by Resource-1 battle-map text. The Russian-font EXE patch described in §20 changes only this second store to `sh $a2,42($a0)`, where `$a2` is already `1` for the shadow pass.

### Result for Russian

All target indices are in the range 564–644. They are therefore above the variable-width threshold 279 and below 752. The selected advance is **12 + 0 = 12 pixels per Russian character**.

This applies whether descriptor `+0x20` is zero or nonzero: the optional fixed-8 branch only applies below index 462, while every Russian target index is at least 564. Both observed ID5 renderer instances set `+0x20=0` in any case.

The draw-record templates are initialized with width 12 and height 14 at `0x8001E784–0x8001E790`. Thus the sprite cell is 12 pixels wide and the pen advances exactly 12 pixels. Russian letters are **full-width/monospaced at the Japanese 12-pixel cell width**, not separated by an additional renderer-added gap. The line-wrap check at `0x8001F08C–0x8001F0BC` compares the new pen X plus 12 against the right edge at descriptor `+0x26`; on overflow it restores the line origin from `+0x24` and increments Y by the line pitch at `+0x28`. Both initializers set that line pitch to 16 and set the right edge to the supplied start X plus 320 (`0x800166A8–0x800166D0`, `0x80019480–0x800194A8`). This gives 26 complete 12-pixel cells in each 320-pixel line, with 8 pixels unused at the end.

### Consequence for the existing importer

The bitmap-only importer is sufficient only for a full-width 12-pixel Cyrillic layout. It must preserve the relocated original 280-byte advance table at `0xD418–0xD52F` (old `0xCD64–0xCE7B`). For proportional Cyrillic matching the original English font, follow the metric-table extension and EXE threshold patch in section 17; do not write advances into the optional secondary map.

The earlier possible interpretation that indices 564–644 read zero width bytes was a branch-direction error. The `index < 280` condition is evaluated in the delay slot of the preceding branch; it is the **only** condition that enters the original variable-width load. Do not patch the zero bytes in the optional secondary map to solve spacing. Section 17 documents how to extend the active advance table for Cyrillic.

### Verification boundary

This is an instruction-level result from the supplied original executable and direct resource bytes. The synthetic EPICA repack test proves container/resource structure only; actual Cyrillic bitmap appearance, baseline, kerning-by-artwork, and line wrapping still require a game/emulator test once real glyph pixels are inserted. A proportional Russian font requires the small renderer threshold change and extended ID5 advance table documented in section 17; the current bitmap-only patch gives these CP932 indices a 12-pixel full-width advance.


## 17. 2026-12-10 correction — original English is proportional; Cyrillic needs advances too

The previous section 16 correctly established that the current CP932 Cyrillic block (lookup indices 564–644) receives a fixed 12-pixel advance, but the earlier conclusion that this is visually equivalent to the original English font was incomplete. The original ASCII path first remaps single-byte Latin into CP932 full-width Latin entries, and those entries use the 280-byte variable-width table. English lowercase `i` therefore does **not** advance 12 pixels.

### Direct binary proof for ASCII `i`

The original parser at `0x8001F1CC` maps ASCII byte `0x69` as follows:

- Its one-byte map index is `0x69 - 0x28 = 0x41` (65).
- The remap pair is read from `0x8005A8C8 + 2*65`.
- The original `SLPS_014.65` bytes at file offset `0x4B14A` are `82 89`, CP932 full-width lowercase `ｉ`.
- Pair `82 89` produces primary glyph lookup index 260.
- The original ID5 primary map entry 260 selects glyph ID 93.
- The ID5 width byte at `0xCD64 + 260 = 0xCE68` is `0x04`.

Therefore the original renderer advances lowercase English `i` by **4 pixels**, not 12. This is measured from the supplied original executable and expanded original ID5 resource, not estimated from the screenshot.

Additional original ID5 checks:
- `I`: CP932 `82 68`, index 228, glyph ID 67, advance 8.
- `A`: CP932 `82 60`, index 220, glyph ID 59, advance 10.
- `a`: CP932 `82 81`, index 252, glyph ID 85, advance 8.
- `m`: CP932 `82 8D`, index 264, glyph ID 97, advance 12.

The 280-byte advance table occupies `0xCD64–0xCE7B` in original ID5. The renderer reads it only when the CP932 lookup index is below 280. For indices 280–751, it currently uses a fixed 12-pixel advance. Consequently, the current bitmap-only Russian plan would produce full-width 12-pixel Cyrillic advances beside proportional English letters. **Do not treat the current 12-pixel Russian spacing as equivalent to the English original.**

### Proposed proportional Cyrillic extension (not yet implemented)

A compatible approach is to extend the existing width-table mechanism rather than change the CP932 parser or invent a second text path:

1. Keep the existing 280 advance bytes unchanged.
2. Extend the table to 752 bytes (`0x2F0`). Fill indices 280–751 with 12 by default, preserving the original fixed-width behavior for all existing characters in that range. Set the Russian entries 564–644 to per-letter advance values chosen from the finished 12×13 glyph artwork.
3. Patch the immediate at PS-X EXE VA `0x8001F02C`, currently `slti $v0,$t3,0x118`, to compare against `0x2F0` instead. The expected little-endian instruction bytes change from `18 01 62 29` to `F0 02 62 29`. The existing upper bound at `0x8001F024` is already 752, so this makes the advance-table load apply to all indices below 752; indices 752 and above retain fixed advance 12.
4. Insert the extended table after the 66 new bitmaps, before the secondary ID5 section. The 752-byte table starts at `0xD418`; secondary map moves to `0xD708`; secondary bitmap to `0xDB08`; expanded resource end becomes `0xEF40`.
5. Update header words `+0x0C=0xD708`, `+0x10=0xDB08`, `+0x14=0xEF40`; header `+0x08` remains `0xD418`, the advance-table start. Final expanded size `0xEF40` remains below the existing `0xF000` allocation, with `0xC0` (192) bytes free.

This method preserves all existing behavior outside the 66 Russian widths: indices 280–751 already advanced by 12, and their new table entries are explicitly set to 12. The original 280 English width values remain byte-identical. Both observed ID5 renderer initializers set descriptor `+0x20=0`; if an alternate descriptor enables the secondary-map branch, Russian indices 564–644 are above its 462-index special range and still reach the primary advance logic.

### Remaining work / guardrails

- The 66 Russian advance values have **not** been chosen yet. Derive them from reviewed glyph ink bounds and desired side-bearing; do not blindly set all to 12 and do not assume the source 16×15 crop width defines advance.
- Extend the importer to write the 66 advances into the new table and the EPICA patcher to rebuild the larger ID5 layout. The existing synthetic test covered bitmap insertion only, not this metric-table extension.
- Apply and validate the one-instruction EXE patch, resource header/offset changes, LZSS round-trip, and 0xF000 buffer bound together before emulator testing.
- Preserve the original English metric bytes and test mixed strings such as `iiiiiiii`, `minimum`, and Latin/Cyrillic combinations in-game.

### 17.1 Structural dry run of the proportional-width layout (2026-12-10)

A local synthetic test was run against the exact original EPICA container and original ID5. It tests the proposed resource layout and instruction-byte target; it does not use finished Russian artwork or run the game.

- Created 66 distinct nonblank synthetic 12×13 bitmap records and appended them at the verified primary bitmap end.
- Preserved the original 280-byte Latin advance table byte-for-byte, then extended it to 752 bytes. Indices 280–751 defaulted to 12; the 66 Russian slots received temporary test values only (not approved letter metrics).
- The secondary section was moved intact. New header: `(0x18, 0x3818, 0xD418, 0xD708, 0xDB08, 0xEF40)`. Its relocated bytes compared equal to the original secondary section. Expanded size `0xEF40` leaves `0xC0` bytes under the existing `0xF000` allocation.
- The EXE patch target was checked in the original executable: VA `0x8001F02C` maps to file offset `0xF82C`; original instruction bytes are `18 01 62 29`. A separate test copy was changed to `F0 02 62 29`. The original `SLPS_014.65` was not modified.
- `epica_tool.py pack` rebuilt the outer container; unpack succeeded. Exactly resource ID5 differed from the original across all 702 resources. Re-unpacked ID5 matched the patched ID5 byte-for-byte; outer container size remained 46,120,960 bytes.
- Test output EPICA SHA-256: `97eb0e054f39529f9f31bb252aff543598d219c5e86cdac59e194987c9826eee`.
- Re-unpacked ID5 SHA-256: `401eadde37da32d68ca65ed431744473a2f6c2ebc9fbd2bfdf70fcbb38fd04bb`.

**What this proves:** the proposed 752-entry metric table and shifted secondary section fit the original allocation and survive the real EPICA pack/unpack pipeline.

**What it does not prove:** the temporary per-letter widths are visually correct; the patched EXE has not been run with this resource; no emulator result exists. The 66 final Russian advance values still need to be chosen from the reviewed glyph artwork.


## 17.2 Proportional Cyrillic renderer patcher implemented and structurally verified (2026-12-10)

The proposed width-path change is now implemented in the repository as a guarded build tool. The artwork/crop-to-letter mapping is deliberately outside this tool: it consumes the 66-cell target BMP and a separate explicit metric CSV.

### Renderer behavior changed

- The glyph bitmap and draw record remain 12×13 / 12 pixels wide. This patch does not resize the glyph sprite.
- The horizontal advance is the X distance from the current glyph origin to the next glyph origin. It is read from ID5 at header+0x08, using the CP932 lookup index, not the glyph ID.
- Original EXE file offset 0xF824 already contains F0 02 62 29 (index < 752). File offset 0xF82C, VA 0x8001F02C, contained 18 01 62 29 (index < 280). The patch changes that one instruction to F0 02 62 29 (index < 752); the existing upper guard therefore remains consistent.
- Original SLPS_014.65 SHA-256: c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a, size 346,112 bytes. The patcher refuses a different EXE, checks both instructions, and writes a separate output. The tested patched EXE differs in exactly two bytes at 0xF82C; the original is untouched.

### ID5 layout generated by the patcher

tools/font/apply_ru_font.py creates the following ID5 order: old primary bitmap bank, 66 new 26-byte bitmap records, a 752-byte advance table, then the original secondary section.

| Field | Value |
|---|---:|
| Advance table start (header+0x08) | 0xD418 |
| Advance table length | 752 (0x2F0) bytes |
| Secondary map | 0xD708 |
| Secondary bitmap | 0xDB08 |
| Expanded ID5 end | 0xEF40 |
| Existing output allocation | 0xF000 |
| Remaining allocation | 0xC0 bytes |

The first 280 advance bytes are copied from original ID5 unchanged. Entries 280–751 are initialized to 12, preserving the original fixed-12 behavior for those indices; the 66 Russian CP932 indices 564–596 and 612–644 are then overwritten with the supplied per-letter values. The relocated secondary section is checked byte-identical to the original.

### Tool inputs and width semantics

Committed files:
- tools/font/apply_ru_font.py — resource + EXE patcher, repack and verification.
- tools/font/RU_CP932_66_metrics.csv — 66-row template keyed by character and CP932 lookup index. Its advance_px cells are intentionally blank until final values are chosen.
- tools/font/README_PROPORTIONAL_RU.md — build instructions and format.

The existing tools/font/RU_CP932_66_insert_map.csv remains the glyph destination map. The metrics tool requires an explicit positive unsigned-byte value 1–255 for every Russian letter; it refuses blank, duplicate/mismatched, or out-of-range values. The renderer loads one unsigned byte and does not clamp it to 12. advance_px is pen movement, not the ink bounding-box width or the 12-pixel sprite width. The artwork must leave suitable transparent columns when advances are narrower than 12; this renderer path has no independent per-glyph X-bearing field.

### End-to-end synthetic structural test

The new committed patcher was run against the exact original EPICA, original ID5, and original EXE. The BMP contained 66 nonblank synthetic cells. Temporary test metrics were 4, 8, 10 and 12 for the first four uppercase lookup indices (564–567), with 12 for the other test entries; these are test fixtures, not approved Russian letter widths.

Confirmed:
- ID5 changed from 0xE6B4 to 0xEF40; its new header is (0x18, 0x3818, 0xD418, 0xD708, 0xDB08, 0xEF40).
- Original 280 English metric bytes compare byte-for-byte equal after relocation.
- Original secondary ID5 data compares byte-for-byte equal after relocation.
- The synthetic values were present at their exact CP932 lookup-index positions in the 752-byte table.
- ID5 fits the original 0xF000 allocation with 0xC0 bytes remaining.
- The EXE patch changed only two bytes: file offset 0xF82C, 18 01 62 29 → F0 02 62 29.
- EPICA pack and unpack succeeded. All 702 active expanded resources and the resource-10 one-byte sidecar tail matched the patched working directory; re-unpacked ID5 was byte-identical to the patched ID5. Outer EPICA size remained 46,120,960 bytes.

Synthetic output hashes:
- EPICA: 4f52204553aa6315c41c8cfc8becefed104a9104e05fe93df03e0d55a2d86aed.
- ID5: d26a0ad719cc67ef74a1c80dc1764fa0b903b65aac418281cf0f731818b99a5c.
- Patched EXE: be8f9f20a97c46b5d1a1e51481acfca334e893a6c565b43b8e9b73c51a55b330.

**Validation boundary:** the renderer's proportional lookup path, resource layout, instruction patch and EPICA round-trip are structurally verified. The test did not use final Russian artwork or final widths, and no emulator/game rendering test has been performed. The next font step is simply to apply the completed 12×13 sheet and its 66 chosen advance values, then test mixed Latin/Russian strings and line wrapping. Do not restart the source crop/mapping investigation for this renderer task.


### 17.2.1 Wrap guard remains tied to the 12-pixel draw cell

The line-wrap check remains unchanged: after the pen has advanced, it checks whether another full 12-pixel draw quad fits before the right edge. This is separate from the per-letter advance. Keep the 12-pixel quad bound because the source bitmap and draw record remain 12 pixels wide; do not replace the wrap check with the current character's advance value.


## 17.3 Second audit — input integrity, prefix validation and regression coverage (2026-12-10)

A second audit hardened the committed patcher before treating it as ready for the user's finished glyph sheet.

### Checks added to the tool

- Verify that the unpacked work directory really belongs to the supplied original EPICA: all 702 resource IDs, all 702 original stored-payload SHA-256 values, all 702 decoded resource sizes/hashes, the 6,144-byte original directory prefix, and every stored sidecar tail are checked before any output is created.
- Verify that every map row's Unicode character encodes to its declared CP932 pair, recompute its lookup index from the pair, and validate all 66 target sheet coordinates. This prevents a CSV row from silently sending one Russian letter to another character's lookup slot.
- Reject truncated/overlapping BMP pixel arrays and invalid BMP headers before reading glyph pixels.
- Verify after repack that the rebuilt directory prefix agrees with the actual output EPICA bytes, the 702 resource IDs and filenames remain in the expected order, all decoded resources round-trip, and sidecar mappings/tails survive.
- Refuse output paths that collide or point inside the original work directory. On an error during pack/unpack, remove only the newly created temporary outputs; source inputs are not touched.

**Prefix-check correction:** the first hardened verification attempt incorrectly compared the post-pack directory prefix to the original prefix. That must fail because the compressed ID5 size and directory entry change. The final check correctly validates the original prefix before packing, then compares the unpacked prefix to the first 6,144 bytes of the newly built EPICA. The corrected end-to-end rerun passes.

### Re-run against the original binaries

The synthetic 176×120 BMP and a temporary 66-entry metric CSV were used again; these are structural fixtures, not the final Russian artwork or final letter widths.

- ID5: 0xE6B4 → 0xEF40, with header (0x18, 0x3818, 0xD418, 0xD708, 0xDB08, 0xEF40).
- Original 280 Latin advances and the complete original secondary ID5 section remain byte-identical.
- The rebuilt EPICA remains 46,120,960 bytes. The packer reports only resource 5 changed; the unpacked ID5 is byte-identical to the patched ID5; all 702 resources and the resource-10 tail byte (FF) match.
- Patched EXE differs from the original in exactly two bytes: file offsets 0xF82C–0xF82D, 18 01 → F0 02. The remainder of the 346,112-byte EXE is unchanged.
- Original input SHA-256 values remain unchanged: EPICA cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e; EXE c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a.
- Synthetic outputs: EPICA 4f52204553aa6315c41c8cfc8becefed104a9104e05fe93df03e0d55a2d86aed; ID5 d26a0ad719cc67ef74a1c80dc1764fa0b903b65aac418281cf0f731818b99a5c; EXE be8f9f20a97c46b5d1a1e51481acfca334e893a6c565b43b8e9b73c51a55b330.

### Regression suite

- Added tools/font/tests/test_apply_ru_font.py and .github/workflows/proportional-font-tests.yml.
- Seven tests cover the canonical 66-character CP932 map and target cells; explicit metric completeness/range; bitmap insertion and metric bytes; Latin metric and secondary-bank preservation; blank glyph rejection; exact EXE patch width; original work-directory tampering detection; and truncated BMP rejection.
- GitHub Actions run 1 completed successfully on 2026-12-10: Proportional Russian font patcher tests. The run used Python 3.11 and completed the unittest step successfully: https://github.com/metastigma-translations/EsVb/actions/runs/48618323485.
- A separate negative integration test changed resource 3 in a copied source work directory. The patcher stopped with “Resource 3: unpacked bytes do not match source manifest” before creating any output files.

### Advance range clarification

advance_px is stored/read as an unsigned byte; the renderer does not impose a 12-pixel maximum. The tool therefore accepts 1..255 and rejects zero. For the common case of an 8-pixel visible drawing at the cell's left edge plus one empty pixel to the right, use advance_px=9. If the drawing occupies all 12 columns and one trailing pixel is required, advance_px=13 is technically supported. The visible ink width and side bearings still need to be chosen from the finished 12×13 artwork.

**Still open:** final user-drawn 12×13 BMP, the 66 chosen advance values, and emulator/runtime tests with mixed Latin/Russian strings and line wrapping. The tool/renderer patch is ready for those inputs; synthetic test metrics must not be used as final letter widths.


## 17.4 End-to-end test of advance greater than 12

The tool was run once more with a synthetic metric of 13 at CP932 index 564 (А) and temporary values for the other 65 entries. This specifically confirms that the value is stored as a byte, not clamped to the 12-pixel sprite cell:

- New ID5 byte at 0xD418 + 564 is exactly 13 after repack and re-unpack.
- EPICA pack/unpack again verified all 702 resources; ID5 round-tripped byte-identically; outer size remained 46,120,960 bytes.
- Test EPICA SHA-256: 16a31a7247161c3856f9ba83c8eaafc92de9201e3b7004ac29e5a8ec7fb94846.
- Test ID5 SHA-256: 4de787aac4a1ee9added67c47b0d60200a375d881dfbd90e1687a9fe7a1408b9.
- Patched EXE SHA-256 is unchanged: be8f9f20a97c46b5d1a1e51481acfca334e893a6c565b43b8e9b73c51a55b330.

This is still a synthetic fixture, not a final Russian glyph/spacing choice.


## 17.5 Runtime-generated glyph shadow — original Japanese EXE evidence

The Japanese ID5 source glyphs are 1bpp and contain no gray values. However, the original renderer adds a second-color drop shadow while expanding each glyph into its 4bpp runtime cache. Therefore the absence of gray pixels in the raw Japanese ID5 atlas does not mean the renderer lacks a shadow pass.

### Confirmed instruction path

1. At 0x8001EF10–0x8001EF40, each source 1bpp row is unpacked into two 4bpp pixels per byte. A set source bit becomes palette index 1; an unset bit becomes transparent index 0.
2. At 0x8001EF9C, the routine tests bit 0 of descriptor field +0x1E. If set, it runs the secondary-pixel pass:
   - It masks the foreground bit in each 4bpp nibble with 0x1111.
   - It shifts the selected bits by 5, changing the pixel value from palette index 1 to index 2 and moving it one pixel to the right.
   - Its destination pointer starts at the source cache address +6 bytes; one 12-pixel row is 6 bytes, so this places the shadow one row lower as well.
   - The result is a one-pixel down/right shadow in palette index 2, stored in the cleared fourteenth row of the 84-byte cache slot.
3. Both actual font descriptor initializers enable the pass:
   - 0x8001669C loads value 1; store at 0x800166C8 is sh $a2,0x1E($a0).
   - 0x80019474 loads value 1; store at 0x800194A0 is sh $a2,0x1E($a0).
   Thus the shadow-generation flag is enabled in both observed renderer contexts of the original Japanese EXE.
4. The four font color blocks are sourced from RAM VA 0x8005A9FC, which maps to PS-X EXE file offset 0x4B1FC. The palette data begins:
   - set 0: 0000, 7BDE, 2529, 7BDE;
   - set 1: 0000, 4A52, 18A5, 4A52;
   - set 2: 0000, 0B5C, 010E, 0B5C;
   - set 3: 0000, 01DC, 00EE, 01DC.
   In PS1 RGB555, set 0 uses index 1 = (30,30,30) and index 2 = (9,9,9); set 1 uses index 1 = (18,18,18) and index 2 = (5,5,6). These are explicit light/dark grayscale pairs; the later sets provide darker tinted variants.

### Consequence for the Russian glyph artwork

- The proportional-width patch does not change descriptor +0x1E; the existing value 1 remains active. Newly inserted Russian glyphs pass through the same 1bpp-to-4bpp routine and receive the same generated index-2 shadow.
- Do not paint the gray shadow into the 176×120 BMP. Supply the solid foreground glyph only (white on black). The importer thresholds pixels to 1bpp, and the renderer creates the shadow at runtime.
- This is a one-pixel generated drop shadow, not a multi-pixel blur or antialias fringe. The exact tint depends on the selected font color block; the original Japanese EXE contains grayscale and tinted dark/light pairs.
- No separate shadow-specific EXE patch is required for the Russian glyphs.

Evidence boundary: the disassembly, enabled flags and source palette bytes are confirmed from the original Japanese SLPS_014.65. The resulting pixels have not yet been inspected in an emulator with the patched Russian glyph sheet; in-game visual confirmation remains part of the final runtime test.

## 9. CP932 insertion verified through the inner-LZSS pipeline

On the original EPICA.BIN, the structured D inserter was used to replace the first ID482 record with the test text `Регина\nДосадно вышло.`. The CP932 byte sequence was `8451847584738479847E84700A84448480848384708474847E8480208472848D848A847C84802E` (39 bytes versus 25 bytes for the original record). The existing nested builder recalculated the inner LE16 string pointers and outer LE32 segment boundaries; the inner LZSS packer recompressed the changed resource; outer unpack and inner decode then recovered the exact Russian string.

Full post-pack verification: 192 inner-LZSS resources, 4,220 structured records, one translated record verified. Only resource 482 changed. Test output container size is 46,120,960 bytes; SHA-256 `09c7248c6ac9dd6cc8b8763b023658d3d29cbc5d4ae750828ca012b80e34b4d2`.

Encoding limitation: CP932 encodes the 66 Cyrillic letters including Ё/ё, but not every typographic punctuation character. The trial with U+00AB `«` was correctly rejected by strict CP932 encoding; ASCII quotes/periods or already-supported game punctuation must be used unless another explicit mapping is implemented. Successful byte insertion does not mean Russian glyphs are rendered: the original ID5 lookup still maps these 66 indices to blank glyph 0 until the bitmap/lookup patch is applied.


## 18. 2026-12-12 correction — independent custom punctuation paths

The previous V15 EXE changed only the metric-threshold instruction at file offset `0xF82C`. It left the original ASCII single-byte remap table unchanged, so literal ASCII hyphen `-` continued to resolve through the original CP932 `81 7C` entry. The corrected EXE also changes table entry 5 at PS-X file offset `0x4B0D2` from `81 7C` to `84 B2`. This is a separate two-byte data edit; four EXE bytes changed in total at that stage, before the battle-map descriptor correction in §20.

The em dash is emitted by the text packer as `84 B4`. Its target lookup is 679 → GID 14, advance 6. The ASCII hyphen marker is lookup 677 → GID 35, advance 3.

The 88-row metrics file includes both 66 Cyrillic metrics and 22 custom marker aliases at indices 658–679. The full font builder writes those aliases/advances and clears the reserved ASCII-space bitmap at GID 437 using the designated blank BMP cell (U+3000 map row 6 / column 0). The custom marker mappings are `space → 437`, `! → 9` and `) → 21`. A separate `patch_epica_marker_slots.py` performs the same ID5 lookup/metric/bitmap repair on an already assembled extended EPICA, so it also requires the BMP and punctuation map. It preserves all other glyph bitmap records and EPICA resources.

A separate `patch_ru_exe.py` modifies only the original executable. The text packer has a separate compatibility patch that converts ordinary readable punctuation in editable translations into internal marker pairs at build time. The implementation layers are built independently to avoid input-tree collisions, then the final assembly merges the font's ID5 resource into the translated/textured EPICA container. The EXE lookup patch remains a separate required output; the packed text-bank bytes are produced by the text inserters.

Static regression tests cover marker values, custom lookup entries/advances, the two EXE byte ranges and the 22-character text encoder. Runtime game rendering still needs to be tested with the user's own assembled EPICA and the new EXE.


## 19. 2026-12-12 correction — GID 14 must come from BMP row 7 / column 10

The previous implementation did not import the BMP cell for the horizontal dash at row 7 / column 10. In `patch_punctuation()`, the U+2015 CP932 slot at lookup 28 was redirected to GID 14 but its bitmap was deliberately left untouched. That preserved the original Japanese long horizontal-bar glyph in GID 14. The custom U+2014 marker row in `RU_CP932_88_metrics.csv` also points to GID 14, so packed U+2014 text displayed the old, oversized Japanese bitmap instead of the artwork supplied in the Russian BMP.

The correction writes the row 7 / column 10 bitmap into primary glyph GID 14. The two dash paths are now explicitly distinct:

- ASCII hyphen `-`: EXE single-byte table → CP932 pair `84 B2` → lookup 677 → GID 35; advance 3; BMP row 7 / column 8.
- Em dash `—`: text packer → CP932 pair `84 B4` → lookup 679 → GID 14; advance 6; BMP row 7 / column 10.

The full BMP importer now writes GID 14 from the specified cell. The new `patch_dash_bitmap()` operation provides a repair path for an already assembled EPICA whose ID5 has the expanded header: it changes only the 26-byte bitmap record for GID 14, checks the exact source cell, and preserves every other ID5 byte. `patch_epica_dash_bitmap.py` runs this operation through EPICA unpack/pack/unpack and verifies all 702 resources. The original EPICA and BMP are never overwritten.

The regression suite now checks that GID 14's bitmap bytes equal the record extracted from the BMP's row 7 / column 10 cell and are not equal to the old GID 14 bytes. CI passes on Linux and Windows.


## 20. 2026-12-13 — battle-map ID5 advance bias normalized to match ordinary dialogue

The user verified in-game that an advance equal to the visible glyph width works in ordinary dialogue: the game synthesizes the one-pixel down/right shadow, then places the next glyph after it. In battle-map dialogue, the same configured advance left the first pixel of the next glyph over the previous glyph's shadow. This is a path-specific cursor-spacing difference, not a BMP or glyph-width defect.

### Confirmed descriptor path

- Resource-1 text-object initializer `0x800927B8` loads the shared game object pointer from `0x80066628` at `0x800927C4`.
- It forms the ID5 descriptor pointer `global+0x142C` at `0x800927FC` and stores that pointer into the text object at `0x80092818` (`object+4`).
- The common text routine `0x800201D4` reads that pointer from `object+4` at `0x80020200`.
- The descriptor is initialized by EXE helper `0x8001942C`. Its callers at `0x80017940` and `0x800188EC` both pass the same shared object base plus `0x142C`.
- In that initializer, `0x80019474` loads `$a2=1`; `0x800194A0` uses it to set descriptor `+0x1E`, enabling the generated glyph shadow. The original store at `0x800194B0` was `sh $zero,0x2A($a0)`, so the battle-map text pen advanced by the glyph metric plus zero.
- The common renderer adds descriptor `+0x2A` to the selected glyph advance before updating X. Ordinary Resource-0 text descriptors use a one-pixel bias; the Resource-1 shared descriptor was the differing path.

### Scoped EXE correction

- Patch the single instruction at PS-X file offset `0x9CB0` (runtime VA `0x800194B0`) from `A480002A` (`sh $zero,0x2A($a0)`) to `A486002A` (`sh $a2,0x2A($a0)`).
- `$a2` is still `1` at that instruction: its load at file offset `0x9C74` and the existing shadow store at `0x9CA0` are checked as preconditions by `apply_ru_font.py`.
- This sets only the shared Resource-1 `global+0x142C` descriptor's `+0x2A` to `1`, preserving the existing shadow pass and matching ordinary-dialogue placement.
- The separate ID5 initializer at `0x800166D8`, Resource-0 overlay descriptors, the glyph BMP, `RU_CP932_88_metrics.csv`, ID5 bitmap/lookup data and all advance values remain unchanged.
- The EXE patcher now changes three verified regions: the proportional-metric threshold, ASCII hyphen remap, and this one battle-map descriptor store. Five byte values differ across those regions (the new MIPS instruction changes one byte); all other EXE bytes are asserted unchanged.

### Validation boundary

- Static precondition and byte-difference checks are in `tools/font/tests/test_apply_ru_font.py`.
- The patch is included in both `apply_ru_font.py` and the standalone `patch_ru_exe.py` entry point.
- Final visual equivalence still requires the user to build with the patched EXE and compare ordinary dialogue against battle-map dialogue in-game; no emulator result is claimed here.
