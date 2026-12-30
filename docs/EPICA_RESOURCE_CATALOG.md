# EPICA resource catalog

## Source and verified inventory

Original Japanese `EPICA.BIN`: 46,120,960 bytes; SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`. The archive contains 702 active resource IDs (0–701).

| Classification | Count | Notes |
|---|---:|---|
| Active resources | **702** | Directory entries |
| External LZSS | **73** | Confirmed by runtime loader paths / verified codec profiles |
| Internal dynamic-header LZSS | **192** | Validated nested LE32/LE16 resources |
| IDs with at least one confirmed LZSS layer | **265** | 73 external + 192 internal |
| Raw CP932 dialogue resources | **56** | IDs 120–175; verified type-4 pointer-table format |
| Still open / unclassified | **379** | Not proven to be raw or compressed after classifying the 56 dialogue resources |
| Standard TIM resources | **213** | 211 8bpp, 2 4bpp |
| Custom image-set resources | **39** | IDs 176–214 |

The earlier external-LZSS count of 57 was superseded after identifying 18 additional pQES/pBAV streams (IDs 422–430 and 450–474, even). All 27 even pQES containers from 422 through 474 now pass full decode, pQES-signature, declared-size and full-input-consumption checks. The subsequent loader audit found that startup IDs 9 and 10 had been incorrectly counted as EOF-mode LZSS: both are read through raw loader `0x8001479C`, not compressed loader `0x800148FC`. The corrected count is therefore **73 external + 192 internal = 265 resource IDs with confirmed LZSS**.

IDs 9 and 10 are known raw custom startup-graphics descriptors, not part of the unclassified resources. Their call sites, loader evidence, descriptor fields and original payload offsets are documented in [EPICA_STARTUP_GRAPHICS_ID_9_10.md](EPICA_STARTUP_GRAPHICS_ID_9_10.md).

IDs 120–175 are 56 raw CP932 dialogue resources. They are not LZSS streams. Each resource has a type-4 header, a pointer-table offset, a table byte length encoded by its first pointer, and big-endian pointers relative to the table start. Each unique target begins with a three-byte control prefix followed by CP932 text; one final NUL terminator is removed from the preview only. Duplicate table pointers are retained as index-to-record references. The extractor preserves every original block in `raw_hex`, including control prefixes, CRLF, ideographic spaces and embedded NUL bytes.

## Resource and graphics inventory

| Graphics category | Count |
|---|---:|
| Standard TIM resources | 213 |
| Custom image-set resources (IDs 176–214) | 39 |
| Root CLUTs | 39 |
| Root tiles (4bpp) | 624 |
| P2 blocks after custom decompression | 1,092 |
| P0 records | 1,084 |
| P1 groups | 709 |
| P1 tuples | 2,934 |
| Expanded P1 tuple visits / P2 references | 4,510 / 1,318 |

The 39 custom image sets are parsed by the P0/P1/P2 implementation. Root CLUT and 4bpp tile edits are supported. P2 blocks are exported as decoded 288-byte raw blocks and can be re-encoded with the custom P2 codec; their colour depth, CBA and TPAGE provenance remain open. P0/P1 are read-only.

See [EPICA_GRAPHICS_IMAGE_SET_176_214.md](EPICA_GRAPHICS_IMAGE_SET_176_214.md) for the custom format grammar and [EPICA_COMPRESSION_AUDIT_2026-12-12.md](EPICA_COMPRESSION_AUDIT_2026-12-12.md) for the current compression audit.

## Tooling

- `tools/epica/epica_tool.py` v1.1.1 handles the EPICA container, the 73 verified outer LZSS profiles, raw-resource preservation and repacking.
- `tools/epica/epica_texture_tool.pyz` provides TIM and custom image-set export/import.
- `tools/epica/unpack_resource_lzss.py` and `tools/japanese/lzss_nested_text.py` handle the 192 internal LZSS resources and pointer-aware text workflow.
- `tools/epica/raw_dialogue_tool.py` extracts the separate raw CP932 dialogue family (IDs 120–175) without changing source bytes.
- `docs/EPICA_RAW_DIALOGUE_PREFIX_ANALYSIS.md` is the checkpoint for the unverified three-byte record prefix and the exact next runtime-tracing steps.

Typical extraction sequence:

```bat
py -3 tools\epica\epica_tool.py unpack EPICA.BIN -o EPICA_work
py -3 tools\epica\unpack_resource_lzss.py --workdir EPICA_work --epica-tool tools\epica\epica_tool.py
py -3 tools\epica\epica_texture_tool.pyz prepare --workdir EPICA_work --epica-tool tools\epica\epica_tool.py
py -3 tools\epica\raw_dialogue_tool.py extract EPICA.BIN -o RawDialogue --ids 120-175
```

The current regression suite includes the 73-profile check, raw classification of IDs 9/10, TIM parser/import tests, root-tile PNG round-trip, P2 codec/offset-rebuild tests, and synthetic tests for raw-dialogue pointer mapping, CP932 preservation, duplicate pointers and NUL handling.

## Original-file integrity

The analysis and tests were performed against copies of the supplied original archive. The original `EPICA.BIN`, font resources, glyphs, atlases and translation data were not modified.


### Special case: EPICA resource ID7 dual interpretation

Resource ID7 is a standard TIM for generic catalog/export purposes: its header flags are 0x09 (8bpp + CLUT), and its image RECT is 64 VRAM words ×200 rows, i.e. **128×200 pixels** under the TIM header. Its battle ASCII sprite bank later selects DR_TPAGE 0xE100022E (TPF=0 / 4bpp), interpreting the same uploaded 128-byte rows as **256 packed 4bpp texels**. See docs/BATTLE_HUD_ASCII_FONT_RESOURCE7_2026-12-11.md. Generic TIM export must retain 128×200; the separate runtime font atlas preview may show 256×200. No source bytes are transformed during LoadImage upload.


The ID7 generic export/import behavior is intentionally based on TIM mode flags, not the runtime HUD's later sampling TPAGE. For its flags=0x09, parse_tim reports 8bpp and 128×200; import_indices_png enforces those dimensions and keeps one byte per pixel. The battle HUD separately reinterprets the same VRAM row bytes as 4bpp (256×200) and uses CLUT CBA 0x3F38. Do not change standard TIM dumper geometry to match the runtime HUD view.


For ID7 specifically, do not use the generic 128×200 TIM indices PNG as a battle-font edit surface: the game samples the same bytes as two 4bpp nibbles per byte. The generic mode-1 importer writes whole 8-bit pixels; the dedicated hash-pinned font builder is nibble-aware and preserves the adjacent pixel.
