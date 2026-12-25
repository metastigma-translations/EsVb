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
