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
