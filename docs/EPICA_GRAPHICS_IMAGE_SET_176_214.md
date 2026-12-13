# EPICA graphics/image-set resources 176–214 — format journal

Date: 2026-12-12. This document consolidates the earlier verified P0/P1/P2 analysis from docs/XA_SELECTOR_MANIFEST.md into the EPICA resource catalogue. It does not replace that instruction-level research record.

## Source and outer codec

- Resource IDs: 176–214 inclusive (39 resources).
- All 39 are outer/resource-level LZSS with mode u32x4@0x08.
- After outer decompression, all payloads have the same six-halfword root descriptor and a three-root auxiliary descriptor.
- Every resource passed bounds checks against its declared word lengths and the parsed P0/P1/P2 subranges. The file ends exactly at the declared total length.
- This family is not standard TIM. It contains custom graphics and geometry records.

## Root six-halfword header

At resource offset zero:

| Halfword offset | Field | Proven use |
|---:|---|---|
| +0x00 | image-section start in 32-bit words | Added to resource base after multiplying by four |
| +0x02 | image-section size in 32-bit words | Exact section length |
| +0x04 | auxiliary-section start in 32-bit words | Auxiliary P0/P1/P2 base |
| +0x06 | auxiliary-section size in 32-bit words | Exact auxiliary length |
| +0x08 | total decoded resource size in 32-bit words | Equals decoded file size / 4 |
| +0x0A | reserved | Zero in the 39-resource corpus |

All 39 resources have:
- Image section at +0x0C, length 0x1220 bytes.
- Auxiliary section immediately after image section, beginning at its declared word offset and running to the end of the resource.
- The auxiliary section starts with three LE16 relative byte offsets p0_rel,p1_rel,p2_rel; roots are relative to the beginning of that auxiliary section.

## Root image section: one CLUT and sixteen tiles per resource

The section at resource offset 0x0C consists of:

| Relative offset | Size | Meaning |
|---:|---:|---|
| +0x00 | 0x20 | 16 × 16-bit CLUT words |
| +0x20 | 16 × 0x120 | Sixteen 6×24 VRAM-word image blocks |

### CLUT confirmation

The 16×1 strip is proven to be the per-resource 16-entry 4bpp CLUT:
- Resource-1 FT4 packet builder computes CBA from the unique secondary-resource ordinal N.
- The CBA-derived CLUT location exactly equals the LoadImage rectangle used for the root 16×1 strip: x=0x2C0+16*(N mod 12), y=0xF0+floor(N/12), w=16,h=1.
- The renderer sets TPAGE TPF=0 and the calculated TBX, which is the PS1 4bpp mode. The root image blocks are therefore 24×24 logical 4bpp indexed tiles, with 16 colour entries from that resource's CLUT.
- There are 39 root CLUTs (1,248 palette bytes total) and 624 root image tiles (179,712 bytes total).

### Root upload atlas

For unique-resource ordinal N:
- CLUT RECT: (0x2C0 + 16*(N mod 12), 0xF0 + floor(N/12), 16, 1).
- Root tile k (0..15): q=floor(N/6), r=N-6*q, z=16*r+k, column=z mod10, row=floor(z/10).
- Tile RECT: (0x2C0 + 64*q + 6*column, 24*row, 6, 24).
- Source: image_section+0x20+0x120*k.

The atlas ordinal is assigned once per unique secondary resource during the initialization pass, not necessarily every object slot. It differs from the P2 directory index and the per-object index.

## Auxiliary P0/P1/P2 pointers

Three LE16 roots in the auxiliary header locate:
- P0: a four-entry relative-offset directory.
- P1: a directory of 4-byte geometry-group descriptors and their 4-byte tuples.
- P2: a 28-entry relative-offset directory of compressed 6×24 image blocks.

Five P0/P1/P2 root-layout variants occur across 39 resources:
- 33 resources: (0x08,0x68,0x1D0).
- IDs 0xBC, 0xC9, 0xD5: (0x08,0x68,0x260).
- ID 0xC5: (0x08,0x4C,0x1B4).
- ID 0xC8: (0x08,0x74,0x240).
- ID 0xCB: (0x08,0x64,0x1CC).

### P0 record stream

P0 starts with four strictly increasing LE16 offsets, relative to P0. Each of the four sections is:
[count:u8][count × {p1_group:u8, packed_hold:u8, xor_modifier:u8}][optional zero padding].

Across all 39 resources:
- 156 P0 subregions.
- 1,084 complete three-byte P0 records.
- 154 subregions end immediately after the final triplet; two contain exactly two trailing zero bytes: ID 0xC5 subregion 3 (count4) and ID 0xCB subregion 3 (count7).
- P0 byte0 selects the P1 group (all group IDs 0–24 occur).
- P0 byte1 stores the P1-helper pass count in its upper bits: byte1 >> 1. Observed bytes/counts: 0x02:34, 0x04:432, 0x06:516, 0x08:18, 0x0A:84, corresponding to 1–5 helper passes. It is not labelled frame delay or animation timing.
- P0 byte2 is XORed with object flag O+0x49 by the P1 helper. All 1,084 values are zero in this corpus. Its higher-level meaning remains unnamed.

### P1 geometry directory and tuples

The P1 descriptor array begins at **P1+0**; there is no separate two-byte length prefix before it. Every descriptor is `{offset_in_halfwords:u16, tuple_count:u16}`, followed by four-byte tuples at the descriptor's target.

The first descriptor is also the directory-boundary marker: its first field is the byte-size of the descriptor array expressed in 16-bit halfwords. Therefore `descriptor_count = first_descriptor.offset_in_halfwords / 2`. For example, `0x24 / 2 = 18` descriptors; resource ID200 (`0xC8`) has `0x32 / 2 = 25`. The first descriptor is included in that count and is the valid P1 group 0, not a standalone header. This is confirmed against the original boot loader and the Resource-1 consumer; see [the P1 directory correction and byte-level validation](EPICA_P1_DIRECTORY_FORMAT_2026-12-13.md) for the exact MIPS addresses, source offsets and 39-resource census.

- 38 resources have 18 P1 group descriptors; ID 0xC8 has 25.
- Across all resources: 709 group descriptors and 2,934 source tuples.
- A confirmed Resource-1 consumer at 0x8007809C reads P1 records as signed X/Y offsets plus two flag/selector bytes, then constructs textured FT4 four-corner primitive packets. The exact visual/object names and the meanings of all tuple bytes are not assigned.
- The resource P0 records select P1 group IDs. Expanding by all P0 records, retaining repeats, yields 4,510 tuple visits.
- Tuple byte3 0–15 selects one of the 16 root 4bpp tiles. Tuple byte3 16–39 selects P2 directory index byte3-16.
- In the complete static corpus, 1,318 expanded tuple visits take the P2 branch. All 24 P2 indices 0–23 are referenced. P2 indices 24–27 are not referenced by any currently parsed P1 tuple; this is a corpus result, not a proof of global unreachability.

## P2: custom LZW-like codec, 28 blocks per resource

P2 contains 29 increasing LE16 relative offsets: 28 interval starts and a terminal end offset. First offset is 0x3C; final offset equals the end of the P2 subregion. All 28 intervals are in-bounds.

### Decoder grammar

The base executable decoder is at 0x80015604; it is different from the EPICA resource LZSS decoder at 0x800153C8.

- Input is read as little-endian 32-bit words, with bits consumed MSB-first.
- Initial code width is 9 bits.
- Codes 0x000–0x0FF: literal bytes.
- 0x100: end of stream.
- 0x101: increase code width by one.
- 0x102: reset dictionary and restore 9-bit width / next code 0x103.
- First free dictionary code: 0x103.
- Dictionary phrases follow an LZW-style prefix/suffix representation; the standard next-code special case is handled.

### Full 1,092-block validation

- All 39 × 28 = 1,092 P2 intervals decode successfully.
- Every decoded block is exactly 0x120 (288) bytes; each compressed interval is fully consumed.
- Compressed lengths range from 0x20 (32) to 0xD4 (212) bytes.
- No malformed codeword, premature input exhaustion, or output-length mismatch occurred.
- All source corpus streams remain at 9-bit code width; none uses width-increase or reset controls. The general decoder still supports those controls.
- The 288-byte output matches the caller's 6×24 LoadImage rectangle and the per-upload staging stride 0x120.
- The P2 upload atlas uses a distinct global counter G+0x13D8, guarded to 0–20: x=0x1C0+6*(counter mod6), y=0x100+24*floor(counter/6), w=6,h=24. It is separate from the root image atlas.

### Important format boundary: P2 colour depth is still Open

The root P1/FT4 path establishes 4bpp and CBA for root tile selectors 0–15. The P2 selector branch (tuple byte3 >=16) bypasses the root CBA and TPAGE stores. The P2 packet's CBA/TPAGE source is still unresolved. Therefore:
- P2 decoded blocks are confirmed 288-byte 6×24 VRAM transfer payloads.
- P2 must not be catalogued as 4bpp merely because root blocks are 4bpp or because the transfer size is the same.
- Export P2 blocks as raw fixed-size decoded bytes until its own draw-packet state is established.

## Byte-level cross-comparison

- Root blocks: 624 total, 512 unique byte sequences.
- P2 blocks: 1,092 total, 716 unique byte sequences.
- One unique P2 payload also occurs among root tiles: ID 0xC8 root tile13 and P2 indices21,23,26,27. SHA-256 0ec9d0b0be6020eb2eb68df77a895341ee89e72d3f9ff89812aaf4f37b9385cb.
- This exact match does not imply the two atlas/selection paths are identical.

## Safe import/repack implications

- Root image section contains fixed-offset CLUT/root-tile data; same-size raw/indexed imports do not move P0/P1/P2.
- P2 streams are variable-length compressed intervals in a relative-offset directory. An edited decoded P2 tile must be re-encoded with this custom codec; then rebuild all 29 P2 offsets and the resource total/auxiliary word-count fields. Do not overwrite a compressed interval with 288 decoded bytes.
- P0/P1 geometry records are catalogued/read-only in the initial graphics workflow. Editing their geometry needs a separate reviewed path.

## Still open

1. Determine P2 colour depth, CBA/TPAGE and final draw-packet field provenance.
2. Identify the semantic purpose of P0 byte1 pass count and P0 byte2 XOR modifier beyond observed operations.
3. Identify the meaning of P1 tuple byte2 and byte3 selectors at a higher-level asset/material context.
4. Correlate individual tile payloads with rendered game objects/scenes; do not invent asset names from IDs.


## 2026-12-12 implementation checkpoint — parser/export/import and round-trip complete

The P0/P1/P2 format is now handled by `epica_texture_tool.pyz`, not only documented:
- `prepare`: all 702 resources and 213 TIMs plus 39 image-set details, 1,755 root/CLUT/P2 graphics records, 1,084 P0 rows, 2,934 P1 tuples and 709 P1 groups.
- `graphics-export`: 39 CLUTs, 624 root 4bpp tiles (raw + index PNG + same-resource CLUT preview) and 1,092 P2 blocks decoded to raw 288-byte files. P2 intentionally has no PNG preview until bpp/CLUT/TPAGE is proven.
- `graphics-import`: allows fixed-size root CLUT/root-tile data and decoded P2 data, then P2 custom LZW re-encode, 29 offset table rebuild, auxiliary size and total word count update. P0/P1 geometry remains read-only.
- All 1,092 original P2 compressed intervals are exact encoder round-trips. Golden fixture ID176 is hash-pinned; CI runs 10 tests including P2 codec width changes and variable length rebuild.
- Real original-container test edited one root tile, one CLUT word and one P2 tile in ID176. Repack + re-unpack + inner decode preserved all 702 resources except expected ID176; only that outer directory entry changed.

Still open: P2 bpp/CBA/TPAGE, semantic labels of P0/P1 fields and visual asset names, startup custom graphics IDs9/10, and any additional formats/compression among 435 Open resources.
