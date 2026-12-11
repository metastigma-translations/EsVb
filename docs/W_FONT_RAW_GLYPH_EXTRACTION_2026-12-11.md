# W_FONT and SCSFONT raw glyph-bank extraction — 2026-12-11

## Scope and provenance

This checkpoint records extraction of the two font resources from the original user-supplied game archive. The executable is the loader/renderer reference; the bitmap payloads are stored in the external EPICA resource container, not as a standalone font file in the executable.

Input archive: `Epica Stella (Japan).zip`
- Archive SHA-256: `d9dd8a422f411a844f804a22f1857d5a95df1f1dc2445dc40f146e82475dd00b`
- `SLPS_014.65`: 346,112 bytes; SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`
- `EPICA.BIN`: 46,120,960 bytes; SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`

The source ZIP passed its CRC test. EPICA was unpacked using the repository's EPICA 1.0.1 tool. The resource directory contains 702 payload entries; 56 known LZSS entries were decoded, and the two font resources were taken from those decoded payloads. Original files were not modified.

## Confirmed EXE loader references

The boot EXE contains the labels `SCSFONT` and `W_FONT` at file offsets `0xA4C` and `0xA54` (VAs `0x8001024C` and `0x80010254`).

- Startup routine `0x80016E6C` loads EPICA resource ID 5 into a `0xF000)-byte SCSFONT buffer and stores its address at `0x80066590`.
- Startup routine `0x80016E6C` also loads resource ID 6 into a `0x7800)-byte W_FONT buffer and stores its address at `0x80066598`.

This separates code and payload unambiguously: the EXE supplies the loading/rendering logic; the corresponding glyph bitmaps are EPICA resources 5 and 6.

## Resource ID 6 — W_FONT

Decoded file: `W_FONT_ID6/full.bin`
- Expanded size: 28,660 bytes (`0x6FF4`)
- SHA-256: `a89563368059102fe8edd29567121afe7e3f0aa847f91512b1624902a24e7ba8`
- Header: 24 bytes; first offsets: lookup table `0x18`, bitmap base `0x3818`, expanded end `0x6FF4`.
- Lookup table: 7,168 little-endian 16-bit entries, 14,336 bytes.
- Primary glyph bank: 550 records × 26 bytes = 14,300 bytes at `0x3818`; glyph IDs 0–549 are represented, with 549 nonzero IDs and glyph 0 as default/blank.

The existing Resource-1 disassembly audit proves the runtime transform:
1. The glyph decoder reads a 26-byte source glyph as 13 little-endian halfwords.
2. Each halfword emits eight packed 4bpp bytes using the game's low-bit-pair expansion; 13 rows produce 104 bytes.
3. Eight cleared bytes complete a 112-byte cache cell: 16×14 pixels at 4bpp.
4. The atlas uploader places 18 glyph slots vertically per column: `column = slot // 18`, `row = slot % 18`.
5. With 550 glyph slots, this yields 31 columns × 18 rows, 496×252 pixels. Each pixel is represented by a 4-bit palette index; the linear packed atlas is 62,496 bytes.

The export includes the exact decoded resource, header, complete lookup table, bitmap bytes, one-bit diagnostic pixel expansion, per-glyph runtime cells, linear packed runtime atlas, PNG previews, and a 7,168-row lookup-index-to-glyph-ID CSV.

## Resource ID 5 — SCSFONT

Decoded file: `SCSFONT_ID5/full.bin`
- Expanded size: 59,060 bytes (`0xE6B4`)
- SHA-256: `2be5c49f3f1be533aa1739197365db0f6ac1f4ee0798b9e4636cf808f4ad072d`
- Header: 24 bytes; lookup table at `0x18`, primary bitmap base at `0x3818`, primary bitmap end at `0xCD64`, secondary lookup at `0xCE7C`, secondary bitmap base at `0xD27C`, expanded end at `0xE6B4`.
- Primary lookup: 7,168 LE16 entries (14,336 bytes).
- Primary glyph bank: 1,470 × 26 = 38,220 bytes.
- The separate EXE/Resource-5 text path expands each 12×13 source glyph to an 84-byte 12×14 4bpp cache cell.
- The secondary lookup (1,024 bytes) and remaining 5,176-byte tail are preserved verbatim; their full semantics are not reinterpreted in this extraction.

The SCSFONT export is kept separate from W_FONT. Its PNG is an inspection grid only; the native atlas layout for this distinct renderer is not claimed here.

## Extraction package

Generated archive: `EsVb_Font_Texture_Extract.zip`
- Size: 333,560 bytes
- SHA-256: `f01b5f3e958d06126fca029392a4f709207ba91d5d705402f5ed8c1aed20d902`
- ZIP integrity test: passed; 24 files.

It contains the raw resource binaries, exact source lookup tables and bitmap banks, derived pixel/cache/atlas binaries, CSV mappings, PNG previews, README and SHA-256 manifest. The extraction does not modify the source executable or EPICA container and does not include any game binary replacement.

## Confirmed / inferred / open

**Confirmed**
- EXE loader labels and resource IDs 5/6.
- Resource 5/6 expanded sizes, offsets, lookup dimensions, bitmap record counts and hashes.
- W_FONT glyph conversion and its 18-row upload layout, independently matching the existing Resource-1 code audit.
- SCSFONT's distinct 12×13 → 84-byte cache path.
- Both extracted resources match the exact decoded EPICA resource bytes.

**Inferred**
- W_FONT is the likely bank relevant to the user's observed battle English font because it is a separate overlay-driven text renderer and its glyph bank contains mixed character classes. This identification is not yet a proven screen/callsite label.

**Open**
- Exact mapping from the five W_FONT string-wrapper callers (`0x8006C840`, `0x8006C850`, `0x8006EC98`, `0x8006EDD8`, `0x8006F054`) to named screens, specifically the battle screen.
- Which W_FONT lookup indices are used by the battle strings, and the exact code-to-glyph sequence for ASCII/English.
- The applicable CLUT/palette and live VRAM coordinates for the particular battle presentation.

Next action: trace the W_FONT string callsites and their parent screen/update routines to prove the battle mapping; then extract only the glyphs/codepoints actually referenced there as a separate index-preserving subset.