# EPICA resource content catalogue

Date: 2026-12-12

## Original container

- `EPICA.BIN`: 46,120,960 bytes
- SHA-256: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`
- 768 directory slots, 702 active resource IDs (0–701), EOF marker 702.

## Verified counts

| Category | Count |
|---|---:|
| EPICA resources | 702 |
| Outer/resource-level LZSS | 75 |
| Inner dynamic-header LZSS | 192 |
| Resource IDs with at least one LZSS layer | 267 |
| Resources still unclassified | 435 |
| Standard TIM images | 213 |
| TIM 8bpp | 211 |
| TIM 4bpp | 2 |

The 435 unclassified entries are not proven uncompressed. The unpacker preserves them as stored and does not infer a codec from a permissive EOF-only probe.

## Resource families

| Resource IDs | Content | Status |
|---|---|---|
| 0 | not yet classified | Open |
| 1–3 | code/data overlays | Family confirmed; detailed internals in research log |
| 4 | CD-XA extent/index metadata | Confirmed |
| 5–6 | SCSFONT / W_FONT | Confirmed; outer LZSS |
| 7–8 | startup graphics TIMs | Confirmed; outer LZSS |
| 9–10 | startup graphics descriptors/data | Loader-confirmed, custom format Open; outer LZSS |
| 11–14 | VAB sound-bank header/body | Confirmed from loader path |
| 16 | stage TIM and map grid | Confirmed; outer LZSS; TIM at +0x18 |
| 176–214 | 39 graphics/image-set entries | Outer LZSS; custom inner format Open |
| odd 265–355 | TIM textures | Confirmed; TIM at offset 0 |
| 420–421 | alternate DSE VAB pair | Confirmed |
| even 422–474 | 27 pQES/pBAV sequence containers | Outer LZSS and decoded signatures confirmed |
| odd 423–475 | paired body resources | PS1 SPU ADPCM-like 16-byte bodies; detailed mapping Open |
| 476–477 | event/state resources | Outer LZSS; inner format Open |
| 478 | small 4bpp TIM | Confirmed |
| 481–590, 647–699 | nested LZSS resources, including TIMs | Inner dynamic-header LZSS; remaining segment semantics Open |

The ranges identify families, not a claim that every resource has identical inner content. Per-ID results are generated in CSV/JSON.

## Per-resource catalogue files

After `02_UNPACK_EPICA.bat`:
- `EPICA_work/catalog/resource_catalog.csv/json`: all 702 IDs, offsets, stored/decoded lengths, outer/inner codec layer, family, confidence and TIM ranges.
- `EPICA_work/catalog/texture_catalog.csv/json`: 213 TIMs with exact image/CLUT offsets and sizes, bpp, geometry, VRAM rectangles and containing resource hash.

## Tools and commands

- `epica_tool.py` v1.1.0: outer EPICA directory, 75 codec profiles, repack preserving unchanged stored payloads.
- `unpack_resource_lzss.py`: inner 192-resource LZSS pass.
- `epica_texture_tool.pyz`: full inventory, TIM export and safe same-size import.
- `02_UNPACK_EPICA.bat`: outer+inner decode and catalogue.
- `08_BUILD_TEXTURE_CATALOG.bat`: exports all 213 standard TIMs.

```bat
py -3 tools\epica\epica_tool.py unpack EPICA.BIN -o EPICA_work
py -3 tools\epica\unpack_resource_lzss.py --workdir EPICA_work --epica-tool tools\epica\epica_tool.py
py -3 tools\epica\epica_texture_tool.pyz prepare --workdir EPICA_work --epica-tool tools\epica\epica_tool.py
py -3 tools\epica\epica_texture_tool.pyz export --workdir EPICA_work --outdir EPICA_TEXTURES
py -3 tools\epica\epica_texture_tool.pyz import --workdir EPICA_work --texture-dir EPICA_TEXTURES --output-workdir EPICA_work_TEXTURED
py -3 tools\epica\epica_tool.py pack EPICA_work_TEXTURED -o EPICA_TEXTURED.BIN --base EPICA.BIN
```

Import validates original hashes/offsets/TIM geometry and refuses length changes; it writes a separate workdir. The packer recompresses edited resources and reuses untouched original stored payloads.

## Verified original-container texture round-trip

One 4bpp TIM in ID8 and one embedded 8bpp TIM in inner-LZSS ID481 were modified in a temporary workdir. After pack, re-unpack and inner decode, all 702 decoded resource payloads matched the edited workdir; only outer entries 8 and481 changed. The original EPICA.BIN was not modified.

## Remaining work

1. Parse custom graphics/image-set resources 176–214 and startup descriptors/data 9/10.
2. Trace mapping from textures/material records to actual CLUT selection at runtime.
3. Identify Resource16 cell bytes +0/+1/+2 and their connection to map graphics.
4. Audit the remaining 435 Open resources for other compression/container formats using loader/callsite evidence, size fields, signatures and strict boundaries.
5. Keep unproven format classifications Open; do not treat lack of TIM or LZSS signature as proof of plain raw data.

Fonts, glyphs, font atlases and translated strings were not changed.


## Update: IDs176–214 custom graphics format decoded

The earlier catalogue row “custom inner format Open” is superseded. These 39 outer-LZSS resources have validated P0/P1/P2 structures:
- Root image: 16-entry 4bpp CLUT + sixteen 24×24 4bpp tiles.
- P0: 1,084 three-byte records across156 subregions.
- P1: 709 group entries, 2,934 geometry tuples; P0 expansion visits4,510 tuples.
- P2: 28 custom LZW-like compressed images per resource; 1,092 total. Each decodes to288 bytes (6×24 VRAM words), full compressed interval consumed.
- 1,318 expanded P1 tuple visits use P2; unique selected indexes0–23;24–27 not selected by this corpus.
- P2 colour depth/CBA/TPAGE remains Open. Do not treat P2 as 4bpp based solely on root path.
See docs/EPICA_GRAPHICS_IMAGE_SET_176_214.md. Tool integration (parser/export/import/round-trip) is the next task.
