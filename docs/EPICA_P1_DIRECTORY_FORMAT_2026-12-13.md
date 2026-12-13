# EPICA P1 directory: descriptor base and first-entry boundary marker

Date: 2026-12-13. This note corrects and makes explicit the P1 on-disk layout for the 39 custom graphics resources, IDs 176–214 (0xB0–0xD6). It uses the original Japanese disc archive, not reconstructed sample data.

## Source integrity

- Source archive: `Epica Stella (Japan).zip`.
- Original `EPICA.BIN`: 46,120,960 bytes.
- SHA-256: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- The hash matches the original EPICA source recorded in the repository's resource inventory.

## Confirmed runtime pointer provenance

The boot EXE stage/resource setup path computes an object slot:

`O = G + 0x1A8 + 0x84*object_index`.

At boot EXE runtime addresses:

- `0x800182FC`: stores the object ordinal at `O+0x14`.
- `0x80018300–0x8001830C`: reads the first auxiliary-root halfword and stores `O+0` = auxiliary base + P0 relative offset.
- `0x80018310–0x8001831C`: reads the second auxiliary-root halfword and stores `O+4` = auxiliary base + P1 relative offset.
- `0x80018320–0x80018330`: reads the third auxiliary-root halfword and stores `O+8` = auxiliary base + P2 relative offset.

There is no adjustment of the P1 pointer after the auxiliary-relative offset is added. Thus the runtime pointer in `O+4` is exactly the on-disk P1 root.

Resource-1 runtime helper `0x80073F74` (Resource-1 raw offset `0x81BC`) proves how that pointer is consumed:

1. `0x80073FB4` reads the group index from `O+0x47`.
2. `0x80073FB8–0x80073FC4` computes the descriptor address `P1 + 4*group_index`.
3. `0x80073FCC` reads descriptor halfword +2 (tuple count).
4. `0x80073FD8` reads descriptor halfword +0 (offset in halfwords).
5. `0x80073FEC–0x80073FF0` computes tuple address `P1 + 2*offset_in_halfwords`.

Therefore the descriptor table starts at **P1+0**, not P1+2 or P1+4. Each descriptor is little-endian `{offset_in_halfwords:u16, tuple_count:u16}`; each tuple is four bytes.

## First descriptor doubles as the table boundary marker

The first descriptor's offset is also the size of the descriptor directory in 16-bit halfwords. Since each descriptor is four bytes, the number of descriptors is:

`descriptor_count = first_descriptor.offset_in_halfwords / 2`.

This first descriptor is included in the directory and is the valid group-0 entry. There is no separate length field to skip.

Examples from the original resources:

| Resource ID | First descriptor | Derived descriptor count |
|---:|---:|---:|
| 176 (0xB0) | offset 0x24, count 4 | 18 |
| 188 (0xBC) | offset 0x24, count 6 | 18 |
| 200 (0xC8) | offset 0x32, count 5 | 25 |

The first descriptor census across all 39 resources:

| First descriptor | Resources |
|---|---:|
| offset 0x24, count 4 | 35 |
| offset 0x24, count 6 | 3 |
| offset 0x32, count 5 | 1 |

## Full original-corpus validation

All 39 resources were independently outer-LZSS-decoded from `EPICA.BIN` using each resource's declared output word count. P1 descriptors were parsed from P1+0 using the executable-proven field order and address formula.

- 39 resources checked (IDs 176–214).
- 709 descriptors total: 38 resources ×18 descriptors and ID200 ×25.
- 2,934 source tuples total.
- P0 selects every group index from 0 through 24; every reference is within the resource's descriptor count.
- Every descriptor offset is monotonic and points beyond the descriptor table.
- Every tuple span ends before the resource's P2 root.
- P0-expanded traversal, retaining repeated group selection but not multiplying the per-record helper-pass countdown, remains 4,510 tuple visits; 1,318 visits select the P2 branch.
- No invalid P0 group, descriptor overlap, tuple-range overflow, or source-boundary error was found.

ID176 example:

- P1 root = resource offset `0x1294`.
- Group 0 descriptor at P1+0 = `{0x24, 4}`.
- Tuple data begins at P1 + 2×0x24 = resource offset `0x12DC`.
- Four group-0 tuples are:
  `FC E6 00 03`, `F6 DE 00 00`, `F6 F0 00 04`, `EF E2 00 02`.

## Confidence boundaries

**Confirmed:** P1 pointer provenance, descriptor-table base, descriptor field order, tuple address formula, first-entry boundary relation, all 39 directory counts and all P0 references.

**Open:** semantic labels for tuple bytes 2/3 and high-level names for individual visual objects. This correction does not establish P2 colour depth, CBA, or TPAGE; those remain a separate draw-packet-state question.

No original EPICA resource, PS-X EXE, tool, font, glyph, atlas, or translated string was modified.
