# EPICA compression inventory — 2026-12-12

## Source identity and scan scope

- Original archive: supplied `Epica Stella (Japan).zip`; ZIP CRC verification passes.
- Original EPICA.BIN size: 46,120,960 bytes.
- Original EPICA.BIN SHA-256: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- Container geometry: 768 directory slots, 0x1800-byte directory, 702 active payloads (IDs 0–701), EOF marker ID 702.
- The analysis used the original extracted payloads; no resource or container was modified.
- Scan methods were intentionally layered: existing executable-derived outer LZSS presets, strict dynamic-header inner-LZSS validation, and separate experimental probes. A generic EOF-only LZSS decode is not accepted as proof because arbitrary data frequently decodes into bytes without an output-format signature.

## Confirmed EPICA outer-resource LZSS profiles

There are now **75 confirmed resource-level (outer EPICA entry) LZSS payloads**, not 56.

| Group | IDs | Count | Decode mode / evidence |
|---|---|---:|---|
| Font banks | 5, 6 | 2 | `u32@0x14`, `u32@0x08` |
| Startup image and descriptor resources | 7–10 | 4 | EOF/concatenated stream; image uploader consumes these |
| Stage TIM + map resource | 16 | 1 | EOF stream; full 49,357-byte input produces 57,132 bytes and contains a standard TIM followed by the map grid |
| Compressed graphics/image-set family | 176–214 | 39 | `u32x4@0x08`; established resource-loader family, internal non-TIM layout still to be parsed |
| pQES/pBAV sequence containers | 422, 424, 426, 428, 430, 432, 434, 436, 438, 440, 442, 444, 446, 448, 450, 452, 454, 456, 458, 460, 462, 464, 466, 468, 470, 472, 474 | 27 | `u32x4@0x08); every listed resource decodes to a pQES structure at offset 0x0C and contains a pBAV body marker |
| Fixed event/state resources | 476, 477 | 2 | `u32x4@0x08` |

The previous committed profile covered only nine pQES/pBAV resources (432–448, even IDs). A strict scan of the remaining entries found **18 additional compressed members** in this same 27-resource family: IDs 422, 424, 426, 428, 430, and 450–474 (even IDs).

### Evidence for the 18 newly recovered pQES/pBAV LZSS streams

For every candidate:
1. Decode the first 12 bytes with the game's LZSS decoder.
2. Read the LE32 output-length dword at decoded offset +8 and multiply by four.
3. Decode exactly that output length.
4. Require the decoder to consume the entire stored resource, with no tail.
5. Require the decoded `pQES` signature at offset 0x0C and a `pBAV` marker later in the decoded body.

All 18 passed every check. This is much stronger than a permissive EOF probe. The resource table below records the exact input/output sizes and pBAV location:

| ID | Stored bytes | Decoded bytes | pBAV offset |
|---:|---:|---:|---:|
| 422 | 3,896 | 12,468 | 0x1C94 |
| 424 | 6,139 | 16,156 | 0x26FC |
| 426 | 5,784 | 16,076 | 0x28AC |
| 428 | 7,004 | 20,040 | 0x3828 |
| 430 | 7,604 | 20,292 | 0x3724 |
| 450 | 4,040 | 12,652 | 0x194C |
| 452 | 3,840 | 13,164 | 0x194C |
| 454 | 8,085 | 18,736 | 0x2F10 |
| 456 | 3,905 | 11,416 | 0x1878 |
| 458 | 7,806 | 18,908 | 0x31BC |
| 460 | 4,967 | 14,592 | 0x20E0 |
| 462 | 6,896 | 18,372 | 0x31A4 |
| 464 | 2,014 | 12,684 | 0x1F6C |
| 466 | 4,448 | 19,944 | 0x33C8 |
| 468 | 4,052 | 11,068 | 0x171C |
| 470 | 7,084 | 17,176 | 0x2CF8 |
| 472 | 3,235 | 10,476 | 0x10CC |
| 474 | 5,830 | 16,788 | 0x2774 |

The prior analysis described these 18 resources as raw because a `pQES` literal is visible in the stored input at offset 0x0D. That visible marker alone does not establish that the surrounding entry is uncompressed: the LZSS stream preserves the signature in its decoded form at 0x0C and passes exact output-size/full-input-consumption checks. The old raw classification is therefore superseded for the container tool profile. Keep the older runtime-loader claim separately marked until the EXE path for these 18 IDs is fully cross-referenced; the compression evidence itself is confirmed by the strict decode and output structure.

### Updated counts

- Confirmed outer LZSS resource entries: **75**.
- Confirmed inner dynamic-header LZSS resources (the second layer): **192**; IDs are pinned in `tools/epica/unpack_resource_lzss.py`.
- Total resource IDs known to contain at least one LZSS layer: **267**, with the outer and inner groups disjoint in this archive.
- After classifying 75 outer LZSS entries, 627 entries remain outer-raw/stored in the container. Of those, 192 have a separately proven inner LZSS stream. The remaining 435 are **not yet declared globally uncompressed**: they still need format/loader review.

## TIM image inventory discovered in resource payloads

A structurally validated TIM scan found **213 TIM images in 213 resource IDs**:
- 211 are 8bpp indexed TIMs.
- 2 are 4bpp indexed TIMs.
- Each currently recognized TIM entry contains one valid TIM block pair; the TIM may be at the start of a resource or embedded at a nonzero offset inside a larger decoded resource.

Resource families containing standard TIMs:
- IDs 7 and 8: startup TIMs at offset 0.
- ID 16: stage graphics TIM at offset 0x18; CLUT and pixel blocks are followed by its map-cell table.
- Odd IDs 265–355 (46 resources): TIM at offset 0.
- ID 478: small 4bpp TIM at offset 0.
- IDs 481–590: 110 embedded TIMs in inner-LZSS decoded resources.
- IDs 647–699: 53 embedded TIMs in inner-LZSS decoded resources.

No TIM was found in startup resources 9/10 or the 39-resource compressed image-set family 176–214. These resources must remain separately classified as image descriptors / graphics-set payloads pending their own parser; do not mark them as containing no image data simply because the standard TIM signature is absent.

The TIM inventory proves that the resource archive contains far more graphics than the previously handled startup and stage resources. The texture catalogue/export/import tooling is a separate next deliverable; this document records the initial verified inventory and compression correction, not completion of the full texture format audit.

## False-positive boundary

A test that simply decodes arbitrary entries in EOF mode returned hundreds of outputs, including large expansions of ordinary raw resources. These are not accepted as compressed-resource findings. A resource is only promoted to a codec profile when there is executable/runtime evidence or a strict output structure, a declared size/boundary, full input consumption, and a reproducible round-trip. Unknown resources remain "unclassified" rather than being relabelled raw-by-assumption.

## Next actions

1. Add the missing ID16 and 18 pQES/pBAV entries to the official outer codec presets, regenerate an extraction manifest and verify the 75-entry profile.
2. Extend the unpacker tools with a resource-wide TIM catalogue, indexed pixel/CLUT exports and safe same-size reimport, including TIMs embedded inside inner-LZSS resources.
3. Parse the 39-resource image-set family 176–214 and startup descriptors 9/10.
4. Continue searching the remaining 435 unclassified payloads using loader/callsite evidence and strict signature/boundary tests; do not accept EOF decode alone.


## 2026-12-12 tooling checkpoint — 75 outer-LZSS profiles and TIM texture pipeline

The first catalogue/export/import deliverable is now implemented and verified:
- Outer EPICA LZSS tool profile: 75 resources, including Resource16 and all 27 even-ID pQES/pBAV members 422–474.
- The second-stage scanner validates the pinned 192 dynamic-header inner-LZSS resources.
- `epica_texture_tool.pyz prepare` produces machine-readable inventory for all 702 resource IDs and all 213 standard TIMs; `export` writes exact image/CLUT blocks and PNG index/previews; `import` makes same-size changes to a new workdir only.
- Real original-container test edited one 4bpp TIM in ID8 and one embedded 8bpp TIM in ID481. After pack, outer unpack and inner decode, all 702 resource payload files matched the prepared workdir; only entries 8 and 481 changed. Original EPICA.BIN stayed unchanged.
- Windows BAT and CI regression tests now cover the catalogue, all 75 profiles, strict inner LZSS, 4bpp packing, TIM offsets and truncated blocks.

Remaining research:
1. Parse the custom graphics/image-set format in IDs176–214 and startup descriptors/data 9/10 (not standard TIM).
2. Map runtime texture/material records to TIM IDs and identify the actually selected CLUT for each draw.
3. Identify cell bytes +0/+1/+2 in Resource16 and their connection to map materials.
4. Continue auditing all 435 resources without a proven codec/format. Preserve Open status until a loader path, exact size/boundary and reproducible decode/parse are demonstrated.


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

P1 starts with a halfword value directory_halfwords; the number of 4-byte directory descriptors is directory_halfwords / 2. Every descriptor is {offset_in_halfwords:u16, tuple_count:u16}; each tuple is four bytes.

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
