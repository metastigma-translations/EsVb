# STELLA.XA — MDEC video packet stream manifest

**Status:** source-derived disc inventory. This is not a runtime capture, not an FMVHD003 index, and not proof that the three sequences have been captured or played successfully by EsVb.

## Source and reproducibility

Original user-supplied library archive: `Epica Stella (Japan).zip`.

| Source | Size | SHA-256 |
|---|---:|---|
| `Epica Stella (Japan).zip` | 108,967,751 bytes | `d9dd8a422f411a844f804a22f1857d5a95df1f1dc2445dc40f146e82475dd00b` |
| `STELLA.XA` | 189,338,396 bytes | `ce5e6ee801a40b1fc9c38bc3a53f3d2e84467e49ec1a22f5554bab1fee583c19` |
| `SLPS_014.65` | 346,112 bytes | `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a` |
| `EPICA.BIN` | 46,120,960 bytes | `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e` |

No original media or extracted game binaries are added to this repository.

## Container validation

`STELLA.XA` is a RIFF/CDXA container. Its 44-byte wrapper precedes a `data` chunk of 189,338,352 bytes, exactly 80,501 raw CD sectors × 2,352 bytes. All 80,501 sectors have a valid sync pattern and matching duplicated XA subheaders. The BCD sector timestamps are strictly sequential from LBA 22,713 through LBA 103,213.

The MDEC video packets are selected by XA subheader `file=1, channel=1, submode=0x48, coding=0`. The user-data area starts at raw-sector byte offset 24. Every selected sector has packet magic `0x80010160` and dimensions 304×208.

Observed little-endian packet header, relative to the user-data start (raw sector offset 24):

| Offset | Type | Observed field |
|---:|---|---|
| `+0x00` | u32 | packet magic `0x80010160` |
| `+0x04` | u16 | fragment index |
| `+0x06` | u16 | fragment count for this frame (8 or 9) |
| `+0x08` | u32 | frame ordinal; resets at sequence boundaries |
| `+0x0C` | u32 | opaque per-frame value; semantics not established |
| `+0x10` | u16 | width, always 304 |
| `+0x12` | u16 | height, always 208 |
| `+0x14` | u32 | MDEC command/header word; not interpreted here |

Do not treat the opaque value at `+0x0C` as a timestamp or PTS.

## Three MDEC packet sequences

The frame ordinal resets from 1,380 to 1 twice. Grouping by those observed resets gives exactly three sequences:

| Sequence | First MDEC LBA | Last MDEC LBA | MDEC sectors | Frames | Frame ordinals | 9-fragment frames | 8-fragment frames |
|---:|---:|---:|---:|---:|---|---:|---:|
| 1 | 55,409 | 69,207 | 12,075 | 1,380 | 1–1,380 | 1,035 | 345 |
| 2 | 69,209 | 83,007 | 12,075 | 1,380 | 1–1,380 | 1,035 | 345 |
| 3 | 83,009 | 88,847 | 5,110 | 584 | 1–584 | 438 | 146 |
| **Total** | — | — | **29,260** | **3,344** | — | **2,508** | **836** |

For every frame in all three groups:
- The number of MDEC sectors equals the fragment count declared in the first sector.
- Fragment indexes appear in exact order `0…fragment_count−1`.
- All fragments agree on the declared fragment count.
- Frame ordinals are complete and consecutive; there are no missing ordinals or malformed fragment groups.

The one-sector gaps between the MDEC extents are real non-MDEC sectors, not missing MDEC fragments:
- LBA 69,208 is XA audio: `file=1, channel=1, submode=0x64, coding=1`.
- LBA 83,008 is XA audio with the same subheader tuple.

## How to use these findings

These are **MDEC packet-bearing LBA extents** found in the original XA image. They are useful for checking the real streams and validating the provenance carried through CD FIFO → DMA3 → RAM → DMA0 → MDEC. They are not yet proven to be the exact `SetLoc` start/end ranges used by the game. The runtime capture must record the actual SetLoc LBA and stream generation; compare those values to these packet extents instead of assuming they are identical.

The three packet groups must not be assigned scene names from their order alone. The manifest also does not establish frame rate, presentation timestamps, or audio/video synchronisation. Audio sectors are interleaved separately.

**Acceptance still required:** enable `PSX_FMV_HD_CAPTURE_DIR` before emulator memory initialisation, run the original game through each of the three movie sequences, and verify that each completed capture creates one valid `FMVHD003` index with ordered frame-LBA entries and the correct old-generation drain/final-scanout boundary. Then check each user-supplied MP4/AAC replacement in gameplay. No real-stream runtime capture has been confirmed by this source inventory.

## Full audiovisual stream boundaries — verified 2026-12-26

The three MDEC-only extents above are part of larger, contiguous XA audiovisual ranges. I re-read each physical raw sector in these full intervals from the original archive (44-byte RIFF/CDXA wrapper, 2,352 bytes per sector) and counted its duplicated XA subheader tuple:

| Stream | Full A/V LBA interval (inclusive) | Physical sectors | MDEC sectors (file=1/ch=1/sub=0x48/coding=0) | XA audio sectors (file=1/ch=1/sub=0x64/coding=1) | Complete colour frames |
|---:|---:|---:|---:|---:|---:|
| 1 | 55409–69208 | 13,800 | 12,075 | 1,725 | 1,380 |
| 2 | 69209–83008 | 13,800 | 12,075 | 1,725 | 1,380 |
| 3 | 83009–88848 | 5,840 | 5,110 | 730 | 584 |
| **Total** | — | **33,440** | **29,260** | **4,180** | **3,344** |

Every physical sector in those intervals belongs to one of the two tuples shown. No sector in any of the three intervals has XA submode EOF bit 0x80 set. Thus the original movies do not provide an XA EOF interrupt as a reliable close signal. The one-sector gaps between the MDEC-only extents are ordinary audio sectors inside the same A/V sequence, not stream terminators.

The three exact inclusive ranges are the source contract for the opt-in recorder: accept a no-EOF close only when the runtime old-SetLoc start and last physical LBA read match one of these exact ranges, and require exactly the listed number of colour-MDEC scanouts before writing the FMVHD003 index. An early Stop/seek, partial interval, unknown start, or frame-count mismatch must not write an index.

This establishes the source-side ranges and their exact packet/frame counts. It does not yet establish that the game issues those exact SetLoc values at runtime; the recorder must be run in gameplay to verify that final linkage.

## Cross-check against EPICA.BIN Resource ID 4 — 2026-12-26

The same three full physical A/V intervals independently map to Resource ID 4's extent-table records 3, 4, and 5. The 292-record table is at file offset `0x82800`; each record is 8 bytes (`start_unit`, `unknown`, `length_unit`, `unknown`). The first sidecar extent base LBA is `22713` (from the raw XA sector timestamp sequence). The runtime helper at `0x80015578` loads the record's 1-based stored start and computes `base_lba + start_unit - 1`.

| Resource ID 4 row | Stored start unit | Length units | Zero-based sidecar start | Absolute first LBA | Inclusive last LBA |
|---:|---:|---:|---:|---:|---:|
| 3 | 32697 | 13800 | 32696 | 55409 | 69208 |
| 4 | 46497 | 13800 | 46496 | 69209 | 83008 |
| 5 | 60297 | 5840 | 60296 | 83009 | 88848 |

Formula: `sidecar_start = stored_start_unit - 1`; `absolute_start_lba = 22713 + sidecar_start`; `inclusive_end_lba = absolute_start_lba + length_units - 1`. These rows exactly reproduce the three raw-sector A/V intervals above.

The helper's address and table lookup are confirmed by the executable, and the row values are confirmed by `EPICA.BIN`. However, the caller chain that selects Resource ID 4 rows 3/4/5 for the actual movie playback path is not yet fully established. This cross-check verifies the source extent mapping, not the game's runtime SetLoc calls.

## Runtime SetLoc caller trace — verified 2026-12-26

Static tracing of the original executable and Resource-2 overlay now confirms the actual game SetLoc starts for all three full STELLA.XA A/V extents:
- Resource-2 `0x8006D234` passes extent row 5 to loader `0x8006C6D0`, producing SetLoc LBA 83009.
- Resource-2 `0x8006DF44` selects row 3 or row 4 based on halfword `[s3+0x9A]`, producing SetLoc LBA 55409 or 69209.
- The common loader `0x8006C244` calls `0x800155A4` for the row start, then calls `0x8003E14C` with command ID `0x02` (SetLoc).
- Runtime base LBA `0x80066428` is loaded from the disc location of the boot executable's `\\STELLA.XA;1` path and matches raw XA base LBA 22713.

The Resource ID 4 extent lengths derive the source end LBAs, but they do not prove the actual last sector read at Stop. The `a2` caller constants 1372/575 are stored in object `+8` and compared against async-record `+8`; that field's semantics remain unresolved. Do not treat those values as frame/sector counts without further proof. See `docs/STELLA_XA_RUNTIME_SETLOC_TRACE_2026-12-26.md`.
