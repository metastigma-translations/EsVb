# EPICA compression audit — 2026-12-12

## Confirmed inventory after loader-path review

| Category | Count |
|---|---:|
| Active resources | 702 |
| External LZSS profiles | 73 |
| Internal dynamic-header LZSS resources | 192 |
| Resource IDs with at least one confirmed LZSS layer | 265 |
| Still-open / unclassified records | 435 |

The earlier 75 external-profile total included IDs 9 and 10. Review of the executable startup path shows that those two entries are read through raw loader `0x8001479C`, not compressed loader `0x800148FC`. Their graphics descriptor is parsed by `0x80013560` / `0x80035330`. They are now represented as known raw custom startup graphics, not LZSS. See [EPICA_STARTUP_GRAPHICS_ID_9_10.md](EPICA_STARTUP_GRAPHICS_ID_9_10.md).

The 192 internal resources remain confirmed by the dynamic-header parser: 4,220 pointer records were checked. The 435 open records are not asserted to be uncompressed.

## Full outer-LZSS corpus check

The original `EPICA.BIN` was rechecked with the current 73-entry profile set. All **73/73** resources decoded successfully and passed decode → re-encode → decode verification. For every fixed-size profile the decoder consumed the complete stored payload.

All 27 even IDs from 422 through 474 produced a decoded `pQES` signature at offset `0x0C`; for each, the dword at `+0x08` multiplied by four exactly equals the decoded resource size, and the compressed input is fully consumed. This includes 18 additional profiles not present in the earlier 57-profile inventory: IDs 422, 424, 426, 428, 430, and 450–474 (even IDs).

The 73-profile total includes 5/6, 7/8, 16, 176–214, 422–474 (even), and 476/477. IDs 9/10 are deliberately absent because the executable startup path reads them as raw custom graphics.

## Custom image-set integration

- `prepare` includes the 39 image sets plus P0/P1 geometry and graphics counts.
- `graphics-export` writes 39 CLUTs, 624 root 4bpp tiles and 1,092 P2 decoded raw blocks. P2 stays raw 288-byte data while its colour depth/CBA/TPAGE is unresolved.
- `graphics-import` checks resource identity; allows fixed-size root CLUT/root tile changes and decoded P2 block changes; custom-encodes P2 and rebuilds all 29 relative offsets, auxiliary size and total word count. P0/P1 remain read-only.
- All 1,092 original P2 intervals re-encode byte-identically. Regression tests include golden ID176, P2 width growth, offset rebuild and root-tile PNG round-trip.
- Full original EPICA test changed one root tile, one CLUT word and one decoded P2 block in ID176. After pack/unpack/inner decode all 702 resources matched the expected workdir; only ID176 changed. Original EPICA.BIN unchanged.
