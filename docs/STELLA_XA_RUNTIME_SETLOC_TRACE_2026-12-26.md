# STELLA.XA — runtime SetLoc caller trace

**Status:** source-level runtime call-chain confirmed for the three Resource ID 4 extents. Exact game-side stream termination / final physical LBA remains open pending capture or a complete caller-level proof of the read loop.

## Inputs and address mapping

- Original inputs are from the user-supplied `Epica Stella (Japan).zip`; hashes are recorded in `STELLA_XA_MDEC_STREAM_MANIFEST_2026-12-25.md`.
- Boot executable load base: `0x80010000`, file payload starts at `0x800`.
- `EPICA.BIN` Resource ID 4 extent table is at file offset `0x82800`, loaded to runtime address `0x80065B08`. It contains 292 8-byte records.
- Runtime global `0x80066428` is initialised from the disc location of the literal path `\\STELLA.XA;1`: EXE code at `0x800146F8–0x8001472C` loads Resource ID 4's table, resolves the disc file path through `0x8003FC80`, converts the resulting MSF using `0x8003E440`, and stores the LBA at `0x80066428`.
- The original raw XA sector timestamps begin at LBA `22713`, matching the runtime base LBA recovered from the original executable.

## Direct Resource-2 call sites

The two call sites below pass an extent ID to the same Resource-2 loader at `0x8006C6D0`.

| Runtime caller | Resource-2 payload offset | Extent ID in `a0` | `a1` | `a2` | Selection |
|---|---:|---:|---:|---:|---|
| `0x8006D234` | `+0x147C` | 5 | 1 | 575 | direct constant |
| `0x8006DF44` | `+0x218C` | 3 or 4 | 1 | 1372 | row 3 when `lh [s3+0x9A] != 1`; row 4 when it equals 1 |

Instruction-level confirmation:

- At `0x8006D228–0x8006D234`, the code loads `a0=5`, `a1=1`, `a2=575`, then calls `0x8006C6D0`.
- At `0x8006DF2C–0x8006DF44`, it reads the halfword at `s3+0x9A`, selects `a0=3` or `a0=4`, sets `a1=1`, `a2=1372`, then calls `0x8006C6D0`.
- `0x8006C6D0` saves `a0/a1/a2` into `s0/s2/s3` and passes them to `0x8006C244` at `0x8006C77C`.

## Loader-to-SetLoc chain

1. Resource-2 `0x8006C244` sign-extends the extent ID from `a0` and calls `0x800155A4` at `0x8006C274`, passing the ID and a stack output buffer.
2. `0x800155A4` reads the stored start unit from `0x80065B08 + 8*extent_id`, adds runtime base LBA `0x80066428`, subtracts one (the table uses 1-based units), and converts the resulting LBA to BCD MSF using `0x8003E33C`.
3. Resource-2 `0x8006C244` later sets `a0=2` and passes that MSF buffer to `0x8003E14C` at `0x8006C3A8`. In the pinned PSXRecomp CD-ROM command dispatcher, command `0x02` is `SetLoc`.
4. The same loader has a later path at `0x8006C5D0` that calls `0x800155A4` for the same object extent ID and then issues command `0x02` at `0x8006C5E4`. Its branch depends on asynchronous stream state; it is not a separate extent selector.

This proves the game executable's Resource-2 code issues SetLoc for each of Resource ID 4 rows 3, 4, and 5. The three start LBAs therefore are not inferred only from packet positions in the sidecar.

## Absolute starts and source extent lengths

The global base is `22713`. The table start unit is 1-based. The Resource ID 4 row values are:

| Extent row | Stored start unit | Length units | Absolute SetLoc start | Source-derived inclusive extent end |
|---:|---:|---:|---:|---:|
| 3 | 32697 | 13800 | 55409 | 69208 |
| 4 | 46497 | 13800 | 69209 | 83008 |
| 5 | 60297 | 5840 | 83009 | 88848 |

Formula: `absolute_start = 22713 + stored_start_unit - 1`; source extent end is `absolute_start + length_units - 1`.

These rows match the full A/V sector ranges and exact MDEC/audio counts in the source manifest.

## Explicitly unresolved: `a2` and the runtime close LBA

The call-site `a2` constants are 1372 for rows 3/4 and 575 for row 5. The loader stores that argument in object field `+8`. Later, at `0x8006C5A8`, it calls `0x800410AC`; the latter returns field `+8` from the current asynchronous stream record and also derives an MSF from that record's field at `+28`. The loader compares the caller's object field `+8` with that returned record field before choosing either the original extent start or the current record's next-LBA position.

The meaning of the two compared `+8` values has **not** been established. Do not label `1372/575` as frame counts, sector counts, or stream lengths. Their numerical relationship to the XA frame totals is not proof of their semantics.

The Resource ID 4 length units establish the full source extent intervals, but this SetLoc call chain alone does not prove that the game consumes every physical sector up to the inclusive extent end before issuing Stop/another SetLoc. For gameplay acceptance, record actual last-read LBA and stream generation for each movie. The no-EOF recorder remains fail-closed: it writes only when the runtime close LBA and exact colour-frame count match the source-verified full extent.

## Next trace

Trace the asynchronous record producer consumed by `0x80041020 / 0x800410AC`, identify the semantics of record fields `+8` and `+28`, then follow the Resource-2 state machine to the exact Stop/next-SetLoc trigger. Do not substitute XA file length for the actual runtime last-read LBA.

## Repeated SetLoc retry semantics — verified 2026-12-26

Resource-2 does not issue one SetLoc and then leave the CD path. In loader `0x8006C244`, the first SetLoc is at `0x8006C3A8`; if the asynchronous poll at `0x80040E90` has not reached state 1, control loops back and reissues the same SetLoc at `0x8006C408`. The second retry loop polls `0x8006C9F8` and can re-enter the same SetLoc/Sync sequence. Separately, the EXE command wrapper at `0x8003E14C` retries the underlying CD command up to three times when its lower-level command submit returns zero.

The pinned CD controller's `read_continues_current_stream()` also makes the distinction explicit: `ReadN/ReadS` can reuse the active read producer when its next LBA matches the pending SetLoc target; otherwise `start_read_stream()` starts a new producer. A repeated same-target SetLoc by itself is therefore not a sufficient stream-boundary signal.

The FMV patch now advances the presentation generation and closes the previous capture only when a SetLoc changes the absolute target LBA. Repeated same-target SetLoc retries preserve the generation. A real Stop closes the old generation and increments it immediately, so a later SetLoc to the same target still starts in a fresh generation. SeekL/SeekP already close and increment. Pause does not close the logical FMV stream.

A CD FIFO regression now exercises: first SetLoc, repeated same-target SetLoc (no close/no generation change), different-target SetLoc (one close and one generation change), Stop (close and generation advance), and same-target SetLoc after Stop (retains the post-Stop generation). This is a controller-unit regression; it does not replace runtime capture from the actual game.

## Async 32-byte record queue — source traced, fields still open (2026-12-26)

The original archive was re-opened and verified before this trace: Epica Stella (Japan).zip SHA-256 d9dd8a422f411a844f804a22f1857d5a95df1f1dc2445dc40f146e82475dd00b; EPICA.BIN SHA-256 cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e; SLPS_014.65 SHA-256 c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a. No source archive or game binary was changed.

### Confirmed allocation and registration path

- EPICA.BIN Resource ID 2 is stored at file offset 0x52000, stored size 0x15C74. The Resource-2 payload contains an internal absolute pointer table: payload offsets +0x34/+0x38/+0x3C/+0x40/+0x44 hold 0x8006D000/0x8006D0D8/0x8006D1B0/0x8006D1E8/0x8006D228, which resolve to table bytes at payload offsets 0x5000/0x50D8/0x51B0/0x51E8/0x5228. This anchors the flat payload-to-runtime address calculation at base 0x80068000. The temporary ELF used earlier in this investigation was incorrectly based at 0x8006C000 for the initial payload range; addresses derived from offsets below 0x4000 were consequently 0x4000 too high.
- The setup routine at corrected address 0x8006848C allocates a 0x50-byte context and stores its pointer in global 0x80081A18. It allocates a 0x14000-byte buffer and stores that returned pointer at context offset +0x0C (store at 0x80068510, following allocator call at 0x8006850C). This routine's direct runtime entry/caller has not yet been resolved; treat the body as a confirmed setup path in the Resource-2 payload, not yet as proof that this exact entry is reached in every cutscene.
- At 0x800685B4–0x800685C4, this setup routine sets a1=0x20, loads a0=[context+0x0C], and calls EXE function 0x8003DBF0.
- 0x8003DBF0 stores a0 as the queue base at global 0x800684A8 and a1 as the queue element count at 0x800684AC, then calls the queue initializer 0x80040F40.
- The EXE consumer at 0x80041020 computes the selected entry as base + (index << 5), writes status halfword 2 at entry +0x00, then copies entry +0x1C to scratch global 0x8006A8E8 and entry +0x08 to 0x8006A8EC before optional callback 0x8006A8F8. This independently confirms a 0x20-byte entry stride and the offsets consumed by the callback path. The registered element count is 0x20 (32 entries); do not conflate this with the larger allocator size 0x14000.

### Confirmed writer for entry +0x1C

- Main EXE code at 0x80041624 writes one 32-bit value into the current entry at +0x1C using the unaligned swl/swr pair.
- The source value is assembled from stack bytes at sp+0x28..0x2B. Those four bytes were copied at 0x8004151C–0x80041530 from the MMIO address held in the fixed EXE pointer-table entry at 0x80061D5C (initialized value 0x1F801802, CD-ROM RDDATA).
- This confirms the byte provenance: +0x1C receives four bytes read from CD-ROM RDDATA. The corrected interpretation below identifies them as the raw XA sector header (BCD MSF + mode), not a direct integer LBA.

### Still open

- Find where entry +0x08 is written/populated and establish its type/units. Current consumers compare it with the overlay object field +0x08; that comparison alone is not semantic proof.
- The MMIO pointer table is static. Continue by tracing how the DMA/source buffer populates entry +0x08 and capturing the final RDDATA sector consumed at runtime Stop.
- Follow the same entry through 0x800410AC and the Resource-2 state machine to the precise stream transition/Stop condition. Keep runtime last-read LBA and MDEC final-scanout evidence separate from static source extents.

No FMV runtime patch semantics were changed in this checkpoint.


## Correction and confirmed XA sector-header interpretation (2026-12-26)

- The effective MIPS address at 0x80041520/0x80041548 is `lui 0x8006; lw 0x1D5C($reg)` = **0x80061D5C**, not 0x80065D5C. The prior 0x80065D5C label was an address-arithmetic error and is superseded here. In the original PS-X EXE, file offset 0x5255C contains little-endian word 0x1F801802.
- 0x1F801802 is the PlayStation CD-ROM **RDDATA / sector data FIFO** on reads. The command response FIFO is 0x1F801801. The 4 bytes copied to stack at 0x80041528–0x80041538 therefore come from sector data, not a command response and not a RAM buffer. The following loop at 0x80041550–0x8004155C reads and discards eight more bytes from the same FIFO.
- The saved 4 bytes are written into the current 0x20-byte record at +0x1C by the `swl/swr` pair at 0x80041624/0x80041628. In CD-XA raw-sector layout this is the 4-byte sector header after the 12-byte sync field: BCD minute, second, frame, and mode. The next eight bytes are the XA subheader. Thus +0x1C is a sector-header MSF+mode value, **not an absolute numeric LBA**. It can be converted to an absolute LBA using the CD MSF convention (75 frames/s and the 150-sector offset), but must not be treated as a direct integer LBA.

### Direct correlation against the original STELLA.XA

- The original STELLA.XA is a RIFF/CDXA wrapper with a 44-byte header; the `data` chunk begins at file offset 0x2C and has size 0x0B4912F0 = 80,501 × 2,352 bytes, with no remainder. Using the already verified file base LBA 22,713, the source sector index is `physical_LBA - 22,713`.
- The sector header at `data_offset + relative_sector*2352 + 12` matches the BCD MSF+mode encoding of the corresponding physical LBA at every checked cutscene boundary:
  - row 3 start LBA 55,409, relative sector 32,696: `12 20 59 02`;
  - row 3 end LBA 69,208, relative sector 46,495: `15 24 58 02`;
  - row 4 start LBA 69,209, relative sector 46,496: `15 24 59 02`;
  - row 4 end LBA 83,008, relative sector 60,295: `18 28 58 02`;
  - row 5 start LBA 83,009, relative sector 60,296: `18 28 59 02`;
  - row 5 end LBA 88,848, relative sector 66,135: `19 46 48 02`.
- All six headers equal the independently computed MSF values for those absolute LBAs, including mode byte 0x02. This validates the LBA-to-STELLA.XA sector mapping at the confirmed starts and source extent ends. It does **not** prove which was the last sector actually consumed at runtime before Stop.

### Remaining open point

- The meaning and writer of entry +0x08 remain unresolved. The current consumer compares its halfword with the overlay object field +0x08; that comparison alone is not enough to assign units or semantics. Continue from the DMA/source buffer copied into the 0x20-byte record, and separately capture the actual final RDDATA sector at runtime Stop.

No runtime patch behaviour was changed.


## DMA3 record fill: confirmed origin of record +0x08 (2026-12-26)

- In the default path at 0x800415A4–0x800415C4, the EXE calls 0x80041CB8 with DMA channel `a0=3`, destination `a1=current_record`, BCR parameters `a2=0,a3=8`, and CHCR `0x11000000`. The helper writes MADR=current_record, BCR=8, then starts channel 3. This transfers one 8-word (32-byte) block from CD-ROM RDDATA directly into the 0x20-byte queue record. (There is an alternate path that copies the corresponding 32-byte slot from the prebuffer instead.)
- Before that DMA, the PIO path reads four bytes from RDDATA into `sp+0x28..0x2B`, then consumes eight further bytes. RDDATA exposes the 2,340-byte sector data area after the 12-byte sync. Those 12 PIO bytes are therefore the 4-byte sector header (BCD MSF + mode) and the 8-byte XA subheader. DMA3 then receives the following 32 bytes from the sector user-data area into the record. The saved four-byte header overwrites record `+0x1C` after DMA.
- The main queue consumer at 0x80041064 loads the full word at record +0x08 with `lw`; the Resource-2 frame poll at 0x800687F8 (load), followed by signed comparison at 0x80068800 compares that full 32-bit value against object +0x08 with a signed `slt`. A separate branch at 0x80041674 uses `lhu` on the lower halfword for an auxiliary callback check. Thus +0x08 is a 32-bit little-endian word at user-data byte offset +8 in the first 32-byte XA payload block. It is not, by itself, a frame count or an LBA.
- Resource-2 call paths supply the comparison values `0x023F` (575) and `0x055C` (1372) as the object `+0x08` key. A direct scan of the original STELLA.XA payloads finds these exact little-endian halfwords at user-data offset +8 within the three FMV source ranges:
  - `0x023F` / 575: row 3 LBAs 61,149–61,151 and 61,153–61,158; row 4 74,949–74,951 and 74,953–74,958; row 5 88,749–88,751 and 88,753–88,758.
  - `0x055C` / 1372: row 3 LBAs 69,119 and 69,121–69,127; row 4 82,919 and 82,921–82,927.
- This proves the source and compare role of +0x08 as a 16-bit payload marker/key used by the overlay. Its higher-level meaning inside the movie/MDEC stream (what object or frame structure the key identifies) remains open.

Do not rename the +0x08 field as frame count, packet count, or sector number until its format-level semantics are traced. Actual runtime final sector consumed before Stop also remains open.


## +0x08 width and comparison correction (2026-12-26)

The primary consumer at 0x80041064 uses `lw` for the whole 32-bit word at record +0x08, and Resource-2 code at 0x800687F8 loads the target frame and 0x80068800 compares that 32-bit return value with object +0x08 using signed `slt`. The `lhu` at 0x80041674 belongs to a separate auxiliary branch and does not define the primary field width. In the source sectors matching the overlay keys, the four bytes are `3F 02 00 00` (0x0000023F) and `5C 05 00 00` (0x0000055C); the top halfword happens to be zero. Accordingly, describe +0x08 as a 32-bit little-endian payload word, not a 16-bit field. Its higher-level MDEC/movie meaning remains unknown.


## Final identification of queue +0x08: PlayStation STR frame number (2026-12-26)

The provisional description of +0x08 as an unidentified payload key is now superseded. Both the original sector bytes and the published PlayStation STR frame-sector layout identify it as the 32-bit little-endian video frame number.

- The DMA3 payload block begins at raw sector offset 0x18, i.e. after the 12-byte CD sync and the 4-byte sector header + 8-byte XA subheader read by PIO. The standard STR chunk header begins at this payload offset.
- JPSXdec's PlayStation1_STR_format.txt specifies: +0x00 dword magic (usually 0x80010160), +0x04 u16 multiplexed chunk number, +0x06 u16 chunk count, +0x08 u32 frame number (starts at 1), +0x0C u32 demultiplexed frame-data byte length, +0x10/+0x12 u16 width/height, +0x14 u16 MDEC code count, +0x16 u16 constant 0x3800, +0x18 quantization scale, +0x1A version, +0x1C reserved zero. Source: https://github.com/m35/jpsxdec/blob/readme/jpsxdec/PlayStation1_STR_format.txt (lines 2651–2714).
- FFmpeg's psxstr demuxer independently recognises the 0x80010160 STR magic and the RIFF/CDXA wrapper (0x2C header) and parses the video-chunk fields. Source: https://github.com/FFmpeg/FFmpeg/blob/master/libavformat/psxstr.c (STR_MAGIC and STR demuxer).
- Direct byte checks in the original STELLA.XA confirm the complete header, not just the dword match. At physical LBA 61,149, the 32-byte payload header is `60010180000009003f020000b80500003001d000c00700380100030000000000`: magic 0x80010160; chunk 0 of 9; frame number 575; frame-data length 1464; dimensions 304×208; MDEC code count 0x07C0; marker 0x3800; quantization scale 1; version 3.
- At physical LBA 69,119, the header begins `60010180000008005c0500006c0300003001d000e00500380100030000000000`: magic 0x80010160; chunk 0 of 8; frame number 1372; frame-data length 876; dimensions 304×208; MDEC code count 0x05E0; marker 0x3800; quantization scale 1; version 3.
- Additional matching frame-575 headers were checked at row4 LBA 74,949 and row5 LBA 88,749; frame-1372 headers at row4 LBA 82,919. Their per-sector chunk indices advance while their frame number remains stable across the chunks, exactly as the STR header definition specifies.
- Therefore EXE `lw record+0x08` reads the STR video frame number. Resource-2 constants 575 and 1372 are specific frame identifiers used to test a decoded/read sector against the target frame while polling the async queue. This is now a confirmed semantic label, not a guess.

Remaining open: capture the last actual RDDATA sector consumed by the running game before Stop/next SetLoc. Static source extent end LBAs and the MDEC-final-scanout close point do not alone prove that the controller consumed the inclusive final source sector. No runtime patch behaviour was changed.


## Resource-2 address-map correction (2026-12-26)

The internal pointer table at payload offsets +0x34..+0x44 establishes the flat payload base at 0x80068000: e.g. payload pointer 0x8006D000 resolves to payload offset 0x5000. The earlier temporary ELF mapping at 0x8006C000 was therefore wrong for payload offsets below 0x4000. Correct addresses for the queue setup bytes in that initial range are 0x8006848C (setup body), 0x80068510 (store of buffer at context +0x0C), and 0x800685C4 (call to EXE 0x8003DBF0). The related frame-poll code at payload offset 0x760 is 0x80068760; it loads the 32-bit target at 0x800687F8 and compares it with the frame returned by 0x800410AC at 0x80068800. The direct entry/caller for 0x8006848C remains unresolved. Do not carry forward the earlier shifted labels 0x8006C48C/0x8006C5B4/0x8006C5C4/0x8006C7F8 for these payload offsets. Addresses mapped from payload offsets >=0x4000 (for example 0x8006C244 at payload offset 0x4244) retain their values under this base calculation.
