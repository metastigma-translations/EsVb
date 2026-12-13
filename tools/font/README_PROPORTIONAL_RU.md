# Proportional CP932 Russian font patch

The ID5 draw cell stays **12×13**. The patch changes only the horizontal pen advance: how far the renderer moves before drawing the next character.

## Renderer change

In the original glyph routine at VA `0x8001EDF4`, the advance table base comes from ID5 header `+0x08`. The original executable reads that table only for CP932 lookup indices below 280. Russian letters use indices 564–596 and 612–644, so they currently take the fixed advance of 12.

The original executable already has an upper-bound check for 752 at file offset `0xF824`. The patch changes the lower metric threshold at file offset `0xF82C` / VA `0x8001F02C` from `0x0118` (280) to `0x02F0` (752). It also redirects ASCII `-` through the single-byte remap table at `0x4B0D2`, replacing `81 7C` with `84 B2` (lookup 677 → GID 35). The em dash is packed as `84 B4` (lookup 679 → GID 14). The 2026-12-13 battle-map correction also changes the ID5 descriptor store at file offset `0x9CB0` / VA `0x800194B0` from `sh $zero,0x2A($a0)` to `sh $a2,0x2A($a0)`. `$a2` is already `1` for the shadow pass, so this gives the Resource-1 battle-map text path the same one-pixel extra pen advance as ordinary dialogue. Five byte values change across these three EXE patch regions; no user CSV width or glyph bitmap is modified by this correction.

## ID5 extension

The patcher preserves the original 280 English metric bytes, extends the table to 752 entries, defaults untouched indices 280–751 to 12, and writes the configured character widths by CP932 lookup index. The 66 Cyrillic characters and 22 custom marker aliases take their values from `RU_CP932_88_metrics.csv`; the separate standard punctuation/spacing entries take their values from `RU_CP932_punctuation_map.csv`. Neither table's configured widths are replaced with fixed per-character values. The bitmap sheet contains the 66 Russian glyph cells in rows 1–6 and punctuation/space cells in rows 7–8.

| ID5 field | New value |
|---|---:|
| Advance table start | `0xD418` |
| Advance table length | 752 bytes |
| Secondary map | `0xD708` |
| Secondary bitmap | `0xDB08` |
| Expanded ID5 end | `0xEF40` |
| Existing allocation limit | `0xF000` |

The relocated secondary block is copied byte-for-byte. The expanded resource fits with `0xC0` bytes remaining.

## Set per-character widths

`RU_CP932_88_metrics.csv` is the editable width table for all 66 Cyrillic characters and 22 custom marker aliases. Edit its `advance_px` cells to tune the horizontal width/step of each character. The patcher reads each configured value and writes it unchanged to that character's ID5 metric entry; it does not prescribe a particular width for the ASCII space, punctuation, hyphen, em dash, or Cyrillic letters. Values must fit the ID5 unsigned-byte field (1–255). The values tracked in the repository are only starting settings and may be changed without modifying the code or tests.

A draw record remains 12 pixels wide even when advance is smaller. Therefore transparent right-side pixels in the artwork matter. There is no separate per-glyph X-bearing field in this renderer path; choose the advance together with the placement of ink inside the 12-pixel cell.

## Font overlay command for the unified build

The parallel build uses the original `EPICA.BIN`, original `SLPS_014.65`, the original unpacked `EPICA_work`, the edited 176×160 24-bit BMP and the CSV maps:

```powershell
python tools/font/apply_ru_font.py `
  --workdir EPICA_work `
  --base EPICA.BIN `
  --exe SLPS_014.65 `
  --sheet tools/font/RU_88_GLYPHS_EDITED.bmp `
  --metrics tools/font/RU_CP932_88_metrics.csv `
  --punctuation-map tools/font/RU_CP932_punctuation_map.csv `
  --epica-tool tools/epica/epica_tool.py `
  --map tools/font/RU_CP932_66_insert_map.csv `
  --outdir EPICA_work_RU `
  --out-exe SLPS_014.65_RU `
  --overlay-only
```

In `--overlay-only` mode the patcher writes a separate font work tree containing the completed ID5 and a SHA-256 completion manifest; it also writes `SLPS_014.65_RU`. It deliberately does **not** pack a separate `EPICA_RU.BIN`. The text/texture build later merges only ID5 from this overlay into the final translated work tree.

## Validation boundary

The synthetic structural test passed against the supplied original binaries. It does not choose the final 66 widths or prove visual rendering. Test mixed Latin/Cyrillic text and line wrapping in an emulator after the edited glyph sheet and actual advances are supplied.


The line-wrap guard still checks whether a full 12-pixel draw quad fits at the new pen position. That is intentional: it protects the unchanged 12-pixel sprite cell. Do not change the wrap guard to the per-letter advance; only the pen increment is proportional.


## Width examples and regression checks

The advance includes both side bearings. For example, an 8-pixel visible glyph starting at the left edge with one empty pixel on the right uses **advance 9**. If the same 8-pixel drawing starts one pixel inside the cell and also needs one blank pixel at the right, use **advance 10**:

`advance_px = left_bearing + visible_ink_width + right_bearing`

The 12×13 bitmap/draw cell itself never changes. If advance is less than 12, transparent parts of adjacent 12-pixel draw quads overlap; that is expected. If advance is greater than 12, the next glyph begins after the previous draw cell, leaving extra spacing. The wrap guard still checks the full 12-pixel quad, independently of the pen advance.

Run the self-contained regression suite with:

```powershell
python -m unittest discover -s tools/font/tests -v
```

The tests cover all 66 CP932 character/index pairs and sheet slots, verify that user-edited width values are passed through unchanged (including non-default marker and punctuation values), check the ID5 table insertion and secondary-bank preservation, exact EXE changes, truncated BMP rejection, and detection of a modified/mixed source work directory. The end-to-end pack/unpack test is run separately against the supplied original EPICA/EXE files; the original commercial binaries are not stored in the repository.


## Windows BAT workflow

The font patcher requires the edited 176×160 `RU_88_GLYPHS_EDITED.bmp` in `tools/font/`. `PREPARE_RU_FONT.bat` checks for it and does not overwrite or replace an existing BMP. The patcher also reads `RU_CP932_punctuation_map.csv` for the configured U+3000-space and punctuation widths and the corresponding bitmap cells.

Place the original `EPICA.BIN` and `SLPS_014.65` in the repository root. Save your edited 176×160 BMP as:

`tools/font/RU_88_GLYPHS_EDITED.bmp`

Fill all 66 values in:

`tools/font/RU_CP932_88_metrics.csv`

Then use these scripts:

1. `PREPARE_RU_FONT.bat` — verify Python 3.9+, check the original EPICA using the source tool in `tools/epica/`, and create `EPICA_work` if it does not exist. It does not extract any EPICA ZIP and never removes an existing work folder.
2. For the unified game build, start `APPLY_RU_FONT.bat` in one CMD window, then start `tools/windows/05_INSERT_ALL_AND_PACK.bat` in a second CMD window. They run in parallel. APPLY prepares `EPICA_work_RU` as a font-only ID5 overlay and `SLPS_014.65_RU`; 05 merges any imported TIM/P0/P1/P2 changes, inserts the text, waits for the overlay, merges ID5 and packs one `EPICA_TRANSLATED.BIN`.

The font workflow intentionally has exactly these two BAT files. Run regression tests with `python -m unittest discover -s tools/font/tests -v`.

The final outputs are `EPICA_TRANSLATED.BIN` and `SLPS_014.65_RU`. `EPICA_work_RU` is an intermediate overlay, not a separately playable EPICA. Existing outputs are never overwritten; rename previous results before rebuilding.

Optional: pass a custom BMP and/or metrics CSV as the first and second arguments:

```bat
tools\font\APPLY_RU_FONT.bat "D:\Art\RU_88_GLYPHS_EDITED.bmp" "D:\Art\RU_CP932_88_metrics.csv"
```

All BAT files resolve repository paths from their own location, so they can be launched by double-click from Explorer or from a terminal.


## ASCII space alias and punctuation marker glyphs

The ordinary ASCII space is encoded by the text tools as custom CP932 alias `84 9F` (lookup 658). It maps to **GID 437**. Its width is read from the ASCII-space row in `RU_CP932_88_metrics.csv` and written as configured; no fixed pixel width is required by the patcher. The accepted range is 1–255, like the other marker widths. The patcher copies the all-zero 12×13 bitmap from the explicitly designated blank cell in `RU_88_GLYPHS_EDITED.bmp`: the U+3000 row in `RU_CP932_punctuation_map.csv`, **row 6 / column 0**. It validates that the marked cell is empty before clearing GID 437.

Do not redirect ASCII space to GID 0: GID 0 contains visible artwork. The original GID 437 bitmap is deliberately replaced with the blank cell because the marker table already reserves GID 437 for ASCII space. This does not append another glyph or move the ID5 metric/secondary sections; ID5 remains `0xEF40`, with the existing header offsets unchanged.

The marker aliases for punctuation must match the regular punctuation map: **`!` → GID 9** and **`)` → GID 21**. Their custom lookup indices are 665 and 669. The existing punctuation pass writes the corresponding BMP artwork to those two GIDs; the custom marker pass only installs aliases/advances and clears the reserved space bitmap at GID 437.

The ideographic space U+3000 (`81 40`, lookup 0) remains a separate CP932 path and keeps its existing 4 px advance. Its blank BMP cell is shared as the source for clearing the custom ASCII-space GID 437.

## Glyph shadow

Do not draw a gray shadow into the edited BMP. The original Japanese EXE creates the drop shadow at runtime while expanding each 1bpp glyph into its 4bpp cache. Both font descriptor initializers set the shadow flag at descriptor +0x1E to 1. The renderer adds a second-color pixel one position right and one row down; the font palettes contain light/dark grayscale pairs (and tinted pairs for other text colors). The Russian glyphs automatically use this existing path. Draw only the solid foreground glyph on black. This is a one-pixel generated shadow, not a blur or antialias fringe. See docs/RUSSIAN_FONT_SUPPORT.md §17.5 for addresses and byte evidence.


## Separate build layers, one final EPICA

The font, text and texture tools work on separate intermediate trees so that they can run without overwriting each other's inputs. The final assembly is not separate: `05_INSERT_ALL_AND_PACK.bat` merges the edited textures, inserted text and ID5 into one `EPICA_TRANSLATED.BIN`. The EXE patch remains a separate required output, `SLPS_014.65_RU`.

- ASCII hyphen `-`: EXE single-byte remap → `84 B2` → lookup 677 → GID 35; width comes from its row in `RU_CP932_88_metrics.csv`.
- Em dash `—`: text packer emits `84 B4` → lookup 679 → GID 14; width comes from its row in `RU_CP932_88_metrics.csv`.

Do not ship or use `EPICA_RU.BIN` as a substitute for the unified build: it would omit the translated text and separately imported textures.


## 2026-12-12 dash artwork correction

The BMP contains two different short horizontal glyphs in separate cells:

- ASCII hyphen marker `-`: custom slot 677 → GID 35; width is read from its metrics CSV row; artwork is BMP row 7 / column 8.
- Em-dash marker `—`: custom slot 679 → GID 14; width is read from its metrics CSV row; its artwork is BMP row 7 / column 10.

The previous `patch_punctuation()` implementation aliased CP932 lookup 28 to GID 14 but skipped writing the BMP cell for that glyph. This left the original Japanese long horizontal-bar bitmap in GID 14. The importer now writes the actual row 7 / column 10 cell into GID 14. The unit test verifies that its 26-byte glyph record comes from that BMP cell and differs from the original GID 14.

For a previously assembled EPICA, the same bitmap/lookup repair functions are available as Python modules (`patch_epica_dash_bitmap.py` and `patch_epica_marker_slots.py`) for scripted maintenance. The marker-slot helper also reads the designated blank cell from the BMP; they have no additional BAT wrappers. The supported end-user full build remains the two-file PREPARE/APPLY sequence above.


## Battle-map dialogue spacing normalization (2026-12-13)

Ordinary dialogue and battle-map text use different ID5 descriptor settings. The Resource-1 battle-map text object points at the shared descriptor `global+0x142C`, whose original `+0x2A` cursor bias was zero. The ordinary dialogue path already has a one-pixel bias to place the next glyph after the generated down/right shadow.

The patcher now changes one instruction at PS-X file offset `0x9CB0` / VA `0x800194B0`, reusing `$a2=1` from the existing shadow setup. This affects the battle-map descriptor only. It does not change `RU_CP932_88_metrics.csv`, the source BMP, ID5 glyph records, or the ordinary dialogue descriptor. The EXE patcher checks the original instruction plus the `$a2=1` and shadow-store preconditions before writing.
