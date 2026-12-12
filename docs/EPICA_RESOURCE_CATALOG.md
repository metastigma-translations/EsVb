undefined

## Update: P0/P1/P2 graphics export/import is implemented

The custom format integration is complete:
- `epica_texture_tool.pyz` now parses/exports/imports the 39 P0/P1/P2 image sets.
- `graphics-export` emits 39 CLUT strips, 624 root 4bpp tiles and 1,092 decoded P2 blocks as raw 288-byte files. P2 is not assigned a colour format or PNG preview while CBA/TPAGE provenance remains open.
- `graphics-import` permits fixed-size root CLUT/root tile edits and decoded P2 edits; P2 blocks are custom-encoded and the 29 relative offsets plus resource size fields are rebuilt. P0/P1 remain read-only.
- All 1,092 original P2 streams re-encode byte-identically. The golden fixture and 10 tests pin the parser, encoder and offset rebuild.
- Real original-container test modified one root tile, one CLUT word and one P2 block in ID176. After pack/unpack/inner decode, all 702 resources matched the prepared workdir; only ID176 changed. Original archive unchanged.

Still Open: P2 colour depth/CBA/TPAGE; higher semantics of P0/P1; startup descriptors/data IDs9/10; the remaining435 unclassified entries.
