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

## 8. User-supplied comparison: English original vs pirate Russian font chart

Two comparison images were supplied in chat, in this order:
1. English original.
2. Pirate Russian version, with modifications over the original.

Both images are exactly 168×256 pixels. Their geometry is consistent with a 14-column × 16-row byte-character chart: 12 pixels per column and 16 pixels per row. A plausible conventional layout is high-nibble columns `0x2–0xF` and low-nibble rows `0x0–0xF`, covering byte values `0x20–0xFF`. This layout is a **visual inference** from the dimensions and visible sequences (the `0x30` column visibly begins `0,1,2,…,9,:…)); the screenshot alone does not prove which runtime table generated it.

A thresholded image comparison finds 3,101 differing foreground/background pixels across 173 of the 224 12×16 chart cells. Many cells remain visually the same, while several glyphs are substantially changed. This is consistent with the pirate build reusing/altering slots in an existing character chart rather than merely appending a separate 66-character sheet. It does **not** by itself establish the pirate's text encoding, character-to-byte assignments, or whether the parser executable was also patched. The uploaded screenshots are visual references, not raw 1bpp glyph data; do not copy their anti-aliased pixels directly into the 26-byte resource records.

## 9. Original executable's single-byte and double-byte input paths

A fresh instruction-level read of the original PS-X EXE at file offset `0x0FA2C` (runtime VA `0x8001F22C`) clarifies the parser's two routes.

### Double-byte route — confirmed

- The parser tests `input_byte & 0xE0`.
- Values whose masked result is `0x80` (lead range `0x80–0x9F`) or `0xE0` (lead range `0xE0–0xFF`) enter the two-byte path.
- It reads the next byte. The pair `0x81 0x40` is a special control/space-like case; other pairs call `0x8001EDF4`.
- Therefore the CP932 pairs for Russian found in section 2 (`84 40–84 60`, `84 70–84 7E`, `84 80–84 91`) already take the existing two-byte route. No new parser branch is needed for them.

### Single-byte remapping route — confirmed

For non-lead bytes, the parser has a separate mapping path. After handling special/control values, its generic mapped ranges are:

- `0x20–0x56`: mapping index `byte - 0x28` (indices -8–46; bytes `0x20–0x27` address the eight entries immediately preceding index 0).
- `0xA1–0xDF`: mapping index `byte - 0x48` (indices 89–151).

At `0x8001F2E8–0x8001F300`, it forms a two-byte pair from the table at address `0x8006A8C8 + 2*index` (the code constructs the odd address `0x8006A8C9` and loads the two adjacent bytes), then calls the same `0x8001EDF4` renderer. The owner/initializer and lifetime of this RAM table still need to be identified.

This gives the original game a built-in single-byte-to-double-byte remapping route, with 118 candidate byte values across the two ranges before accounting for control bytes and characters that must be preserved. The computed table byte span is `0x8006A8B8–0x8006A9F7`; it overlaps the separately documented runtime callback-table area `0x8006A928–0x8006A9B8`. That apparent RAM-range overlap is unresolved and must be reconciled as an overlay/lifetime alias or a prior table-owner error before anyone patches the single-byte map. A pirate patch may have used this route to put Russian glyphs into otherwise repurposed single-byte positions. That is a plausible explanation for the supplied chart, **not yet a confirmed reconstruction of the pirate patch**.

### Consequence for CP1251

The original parser does **not** accept standard CP1251 as an unchanged single-byte stream:

- CP1251 uppercase `0xC0–0xDF` lies inside the game's accepted single-byte remapping range `0xA1–0xDF`.
- CP1251 lowercase `0xE0–0xFF` is classified by the original parser as two-byte lead bytes, not single-byte characters.
- CP1251 `Ё/ё` at `0xA8/0xB8` falls inside the single-byte range, but still depends on that remapping table.

Therefore, if the pirate version feeds ordinary CP1251 lowercase bytes directly to this parser, it must patch the parser's lead-byte handling. Otherwise it must use a custom byte assignment/remapping rather than vanilla CP1251. The screenshot cannot decide which route was used.

## 10. Revised implementation choices

### Route A — direct CP932 Cyrillic pairs (already established)

Keep the existing parser unchanged. Add the 66 Cyrillic glyph bitmaps to resource ID5 and update its primary lookup cells at indices 564–596 and 612–644. The translator emits the corresponding two-byte CP932 sequences. This route avoids the single-byte table and avoids patching the PS-X EXE parser. The structural extension and capacity test are already documented in section 4; final glyph art and runtime test remain open.

### Route B — reproduce the pirate's single-byte mapping

Recover the pirate executable and font/resource data, then diff them against the English original. Establish:
1. whether its parser still has the same lead-byte tests at `0x8001F22C`;
2. which one-byte values are mapped and what byte pairs the table at `0x8006A8C8) produces;
3. which ID5 bitmap records are replaced, and whether the pirate uses the existing 0x84 CP932 holes or another glyph subset;
4. whether any code patch, font-table patch, or text-encoding converter accompanies the bitmaps.

Do not infer CP1251 from the visual glyph chart alone.

### Native port

For a modern Unicode renderer, decode the game's source encoding into Unicode and render Cyrillic from a TTF/OTF with Cyrillic coverage; keep control bytes/commands separate. If the goal is pixel-faithful parity with the pirate patch, first reconstruct its exact byte-to-glyph map and bitmap assignments, then implement that map in the port. The EsVb repository still has no native port source/runtime tree, so this is a design/analysis result, not a port-code change.

## 11. Remaining input needed for exact pirate reconstruction

The two screenshots are enough to compare the visible glyph chart but not the executable mapping or the raw bitmap bytes. The next decisive input is the pirate build's `SLPS_014.65` and `EPICA.BIN` (or an ISO containing them). With those, compare:
- parser instructions around original file offset `0x0FA2C);
- resource ID5 expanded data and all header/table entries;
- the one-byte mapping table's initializer and runtime address;
- the actual glyph records corresponding to the changed chart cells.

Until those binaries are available, keep Route A (direct CP932) as the independently grounded original-game path, and treat Route B as the likely historical-patch reconstruction path.
