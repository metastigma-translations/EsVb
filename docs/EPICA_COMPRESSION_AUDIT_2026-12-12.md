undefined

## 2026-12-12 update — custom image-set codec integrated

- `prepare` includes the 39 image sets plus P0/P1 geometry and graphics counts.
- `graphics-export` writes 39 CLUTs, 624 root 4bpp tiles and 1,092 P2 decoded raw blocks. P2 stays raw 288-byte data while its colour depth/CBA/TPAGE is unresolved.
- `graphics-import` checks resource identity; allows fixed-size root CLUT/root tile changes and decoded P2 block changes; custom-encodes P2 and rebuilds all 29 relative offsets, auxiliary size and total word count. P0/P1 remain read-only.
- All 1,092 original P2 intervals re-encode byte-identically. Ten regression tests include golden ID176, P2 width growth and offset rebuild.
- Full original EPICA test changed one root tile, one CLUT word and one P2 decoded block in ID176. After pack/unpack/inner decode all 702 resources matched the expected workdir; only ID176 changed. Original EPICA.BIN unchanged.
