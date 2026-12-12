# Resource 16 — embedded TIM and stage map records — 2026-12-12

## Result

Decoded EPICA resource ID 16 is a stage graphics + map-layout resource. It is not a dialogue/script or audio resource. Its decoded payload has three concrete parts:

1. A standard PlayStation TIM image with an embedded CLUT, stored at resource offset `0x18`.
2. The map dimensions and 280 per-cell records, copied by the executable into the live map object.

The game loads Resource 16 through the common EPICA LZSS resource loader, then uses the TIM descriptor to upload its graphics blocks to VRAM and separately copies the map-cell block into its runtime map structure.

## Source and decode

- Stored Resource 16 size: 49,357 bytes.
- Stored Resource 16 SHA-256: `79100e32c8e317c65f467fa6e1212b0bcddda70871b4a2a1691b3808e6b6b8dd`.
- Full decoded size: 57,132 bytes (`0xDF2C`).
- Full decoded SHA-256: `a9deb4b595bba0b28c792d3a9b24e4d7c1b3a7cee1b15a830147973206f7dfcc`.
- The full stream decode consumes all 49,357 stored bytes.
- Runtime load route is through `0x800148FC` and the LZSS decoder beginning at `0x80015388` / `0x800153C8`.
- The current offline unpack manifest classifies ID16 as `raw`/unclassified. That is a mismatch with the executable's runtime loader path, not evidence that the game treats this resource as raw. Do not silently alter the manifest/tooling without auditing the entire loader family.

## Part A — embedded TIM at offset 0x18

The image header is byte-for-byte consistent with a standard little-endian PS1 TIM:
- TIM magic: `0x00000010` at resource offset `0x18`.
- Flags: `0x00000009` at `0x1C`: 8bpp indexed mode (mode 1) with an embedded CLUT (bit 3).
- CLUT block size: `0x2A0C` at `0x20`.
- Image block size: `0xAA0C` at `0x2A2C`.

### CLUT block

| Field | Value |
|---|---:|
| VRAM X | 448 |
| VRAM Y | 0 |
| Width | 64 16-bit words |
| Height | 84 rows |
| Data begins | Resource offset `0x2C` |
| Data length | 10,752 bytes (`0x2A00`) |

The CLUT occupies 64×84 = 5,376 16-bit color entries, i.e. 21 groups of 256 entries by total size. The exact palette grouping/layout used by each texture/material is not yet mapped.

### Pixel/image block

| Field | Value |
|---|---:|
| VRAM X | 320 |
| VRAM Y | 0 |
| Width | 128 16-bit words |
| Height | 170 rows |
| Data begins | Resource offset `0x2A38` |
| Data length | 43,520 bytes (`0xAA00`) |

Because the TIM mode is 8bpp, the image rectangle is 256 indexed pixels wide ×170 pixels high (the TIM width is measured in 16-bit VRAM words; each word holds two 8-bit indices).

The CLUT block size matches `12 + 64*84*2 = 0x2A0C`; the image block size matches `12 + 128*170*2 = 0xAA0C`. The two blocks are contiguous in the TIM stream:
- TIM starts: `0x18`.
- CLUT data starts: `0x2C`.
- Image block header starts: `0x2A2C`.
- Pixel data starts: `0x2A38`.
- Pixel data ends / map block starts: `0xD438`.

### Loader proof

- Stage loader function `0x80017D3C` loads resource ID16 from the stage descriptor table.
- It calls `0x80013560` at `0x80017E08` with a pointer to resource offset `0x18`.
- `0x80013560` calls TIM/image descriptor parser `0x80035330`, then calls GPU upload wrapper `0x80031348` for the CLUT block. Since flags contain bit 3, it performs the second upload for the pixel block as well.
- Parser `0x80035330` reads the exact coordinates and dimensions listed above. These are VRAM destination rectangles, not arbitrary fields inferred from the image appearance.

Reference for the standard TIM block and flag layout: [psx-spx — Textures, 2D and 3D Graphics](https://psx-spx.consoledev.net/dev/ps1/cdr/cdromfileformats/graphics/); [PSX Wiki — TIM format](https://psx.wiki/formats/tim/).

## Part B — map-cell table at offset 0xD438

The first four bytes are two little-endian 16-bit dimensions:
- Width = 20.
- Height = 14.
- Cell count = 20×14 = 280.

They are followed by 280 records of exactly 10 bytes each:
- Records begin at `0xD43C`.
- Record stride = 10 bytes.
- Table length = 2,800 bytes.
- Full block copied by the executable begins at `0xD438` and is `0xAF4` bytes: 4-byte dimensions + 280×10-byte records.
- Block end = resource offset `0xDF2C`, exactly the decoded resource end.

The executable copies this block to runtime object offset `+0x4698` using header fields at decoded resource offsets `+0x08` and `+0x0C`: source word offset `0x350E` and word count `0x2BD`.

### Confirmed cell fields

- Byte `cell+3` is the signed occupant/unit-slot index. The template's value is zero in all 280 records, but stage initialization at EXE `0x8001A654` resets it to `-1` for every cell and rebuilds occupancy from qualifying unit slots. A later placement/movement path writes the unit slot ID there.
- Byte `cell+0` is an additional placement-eligibility condition: the placement helper `0x80094C14` requires both `cell+0 == -1` and `cell+3 == -1`. Its precise semantic name remains open.
- Byte `cell+1` has mostly zero values and a small set of nonzero values.
- Byte `cell+2` contains small values (primarily 1–15).
- Bytes `cell+4` through `cell+9` are zero throughout this decoded template. Runtime writers/readers may populate/use them; do not conclude they are unused globally.

For Resource-16 template cell byte `+0), the decoded 280-cell histogram is: `0xFF: 90`, `0x00: 118`, `0x08: 56`, `0x04: 16`. Its semantics are still open.

## Whole-resource layout

| Resource offsets | Size | Contents |
|---|---:|---|
| `0x00–0x17` | 24 bytes | Resource header/offset metadata |
| `0x18–0x2B` | 20 bytes | TIM magic, flags, CLUT block header |
| `0x2C–0x2A2B` | 10,752 bytes | CLUT data |
| `0x2A2C–0x2A37` | 12 bytes | TIM pixel/image block header |
| `0x2A38–0xD437` | 43,520 bytes | 8bpp indexed image data |
| `0xD438–0xDF2B` | 2,804 bytes | 20×14 map dimensions and 280 ten-byte cell records |

No Resource-16 bytes, original EXE, other resource, font, glyph, atlas, or translated strings were modified during this analysis.
