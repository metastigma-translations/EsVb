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

The source glyph is 26 bytes: 13 little-endian 16-bit rows, 12 one-bit pixels per row. The renderer expands each glyph to an 84-byte 4bpp runtime-cache slot: 12×13 pixels plus a cleared row.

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

Under the traced loader, ID5 is loaded into a \`0xF000\` buffer through resource ID5. Because the extended resource remains below that capacity and all header offsets are updated, **no PS-X EXE code patch is currently indicated for the 66-letter path**. This remains subject to a runtime test after the actual bitmaps are supplied.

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

## 8. English-original vs pirate-Russian source chart

The two user-supplied screenshots are both **168×256 pixels**. Their actual pixel geometry is a pair of different-width zones, not a uniform 14×16 grid:

- **Wide zone:** 7 columns × 16 rows, each cell 16×16, at x = 0, 16, 32, 48, 64, 80, 96; y = 0, 16, ..., 240. Total: 112 wide cells.
- **Narrow zone:** 7 columns × 16 rows, each cell 8×16, at x = 112, 120, 128, 136, 144, 152, 160; the same 16-pixel row pitch. Total: 112 narrow cells.
- Total source crops: **224** (112 wide + 112 narrow).

The original English chart and pirate-Russian chart were compared cell by cell. With absolute grayscale difference threshold **greater than 48**, the pirate image has **53 changed wide cells + 43 changed narrow cells = 96 changed cells**, containing 3,279 differing pixels above that threshold. This identifies the visibly modified source cells; it does not, by itself, label each crop with a Russian character or code point.

The screenshots are rendered references, not original 1bpp glyph data. The pack therefore keeps every source cell identified by geometry (W_rXX_cYY / N_rXX_cYY) and provides the English-original crop next to it. Do not assign CP1251/CP932 characters to source coordinates without the pirate binary or a reliable legend.

## 9. Original executable's single-byte and double-byte input paths

A fresh instruction-level read of the original PS-X EXE at file offset 0x0F9CC (runtime VA 0x8001F1CC) confirms two routes into the existing glyph decoder:

### Double-byte route — confirmed

- The parser tests input_byte & 0xE0.
- Values whose masked result is 0x80 (lead range 0x80–0x9F) or 0xE0 (lead range 0xE0–0xFF) enter the two-byte path.
- The pair 0x81 0x40 is specially handled; other pairs call 0x8001EDF4.
- Thus all 66 target CP932 pairs from section 2 (lead byte 0x84) already use the original two-byte path. No new parser branch is needed for them.

### Single-byte remapping route — confirmed

For non-lead bytes, the parser has a separate mapping path. Its generic mapped ranges from the tested branch conditions are:

- 0x20–0x56: mapping index byte - 0x28 (indices -8–46; bytes 0x20–0x27 address the eight entries immediately before index 0).
- 0xA1–0xDF: mapping index byte - 0x48 (indices 89–151).

At 0x8001F2E8–0x8001F300, it forms a two-byte pair from the table at address 0x8006A8C8 + 2*index (the code constructs the odd address 0x8006A8C9 and loads the two adjacent bytes), then calls the same 0x8001EDF4 renderer.

The effective table byte span is 0x8006A8B8–0x8006A9F7. This overlaps the separately documented runtime callback-table area 0x8006A928–0x8006A9B8; resolve a RAM lifetime/overlay alias or an earlier table-owner error before anyone patches the single-byte table.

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
2. which one-byte values are mapped and what byte pairs the table at 0x8006A8C8 produces;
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

## 12. Photoshop assembly pack and exact insertion map

The Photoshop pack is built from the researched original ID5 and the two user-provided screenshots. It contains:

- decoded ID5 primary atlas (all 1,470 glyphs) and each glyph as a separate exact 12×13 PNG;
- decoded ID5 secondary glyphs and ID6 reference glyphs, with the usage caveats above;
- all 224 pirate source cells cropped separately, both original and pirate versions, wide and narrow contact sheets, transparent variants, and a cell manifest;
- a target map for all 66 Russian letters showing character, CP932 bytes, lookup index, new glyph ID and sheet coordinates;
- a 176×120 BMP template for Photoshop and an enlarged target-map guide;
- apply_ru_glyphs.py and APPLY_RU_FONT.bat for packaging the edited sheet back into ID5 and EPICA.BIN.

### Manual Photoshop workflow

1. Open Photoshop_Templates/RU_66_GLYPHS_BLANK_1X.bmp (176×120, 24-bit RGB) as the **editable sheet**. PNG templates are previews/reference only.
2. Keep RU_66_INSERT_MAP_GUIDE.png and RU_CP932_66_insert_map.csv open as the placement reference. The target order is row-major, left to right, top to bottom: А…Я, then а…я.
3. Choose matching letter shapes from Pirate_RU_Source/wide_16x16/ and narrow_8x16/. Source filenames are coordinate IDs only; the images do not expose a dependable codepoint legend.
4. Fit each chosen source glyph into its target's **12×13-pixel** drawing area. A 16×16 wide source can be reduced to the target cell; an 8×16 narrow source can keep its narrow width and be centered. Use nearest-neighbor and correct pixels manually; do not anti-alias.
5. The importer treats white/light pixels with an RGB component ≥128 as ink and black/dark pixels as background. Gray guide borders are below the threshold.
6. Save the finished image as Photoshop_Templates/RU_66_GLYPHS_EDITED.bmp, exactly 176×120, uncompressed 24-bit RGB (BI_RGB). Do not resize or change canvas geometry.

### Post-Photoshop import

The importer validates the source EPICA SHA-256, the original ID5 SHA/header and all 66 target map cells (they must still point to glyph 0). It adds new glyph records 1470–1535, updates the resource header, shifts the secondary ID5 data intact, repacks EPICA with the existing LZSS packer and unpacks the result again to verify ID5 byte-for-byte.

The structural layout after insertion is:
- new ID5 primary bitmap end: 0xD418;
- secondary map: 0xD530;
- secondary bitmap: 0xD930;
- expanded resource end: 0xED68, below the existing 0xF000 allocation.

The pipeline was tested using 66 **synthetic nonblank glyphs**: the repacked EPICA unpacked successfully, ID5 matched the patched resource byte-for-byte and all 66 lookup entries pointed to IDs 1470–1535. This is a pipeline test only. The actual Russian artwork still needs manual Photoshop work; the finished art has **not** been tested in-game.

**Photoshop ZIP SHA-256:** 32c0e07fe7f8e1683743d58073417d640dff1972a52c9c8cd26e3bee4ce40aef. The ZIP was checked with testzip(); all 3,187 entries passed.


## 13. Source-order correction — 2026-12-10

The user corrected the screenshot attribution. **The first uploaded image, `HEBh5Ur00LdM6oFlftGuihz0y9WZ3nLgr6yX.webp`, is the PIRATE RUSSIAN chart. The second uploaded image, `HEBh4TpFOf1f6olVnh6VGjoar6S3nLA5U07.webp`, is the ENGLISH ORIGINAL.** The previous Photoshop archive had those two roles reversed: its `W_*/N_*` crops were accidentally from the English image and its `ENG_*` crops were from the pirate Russian image.

The corrected archive is `CP932_Russian_Font_Photoshop_Pack_CORRECTED.zip`. In this archive:
- `Pirate_RU_Source/wide_16x16/W_*.png` and `narrow_8x16/N_*.png` are now cut from the first, Russian image.
- `ENG_W_*.png` and `ENG_N_*.png` are now cut from the second, English image.
- Contact sheets labelled `pirate_*` show the first image; `english_*` sheets show the second.
- `SOURCE_ORDER_CORRECTION.txt` records this explicitly.

All **224 pairs** were verified against their assigned original image by exact pixel comparison after grayscale conversion. At absolute grayscale difference >48 there are **96 changed cells** (53 wide + 43 narrow) and **3,279 differing pixels**. The corrected ZIP contains 3,512 entries, passes ZIP CRC validation, and has SHA-256 `531f6e43e9f454d769dfc1b346f5b6036e3c0325f91535904339e6e5a2f42cdb`. Discard the previous wrongly labelled archive; use only the corrected filename above.

The 66 target CP932 positions in the blank Photoshop assembly sheet remain unchanged. The source-cell coordinates still do not identify letter/codepoint labels by themselves; select the correct Russian shapes from the corrected `W_*/N_*` source crops.
