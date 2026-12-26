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

- EPICA.BIN Resource ID 2 is stored at file offset 0x52000, stored size 0x15C74. It is the Resource-2 overlay mapped at runtime around 0x8006C000 for the code discussed below.
- Overlay function 0x8006C48C allocates a 0x50-byte context and stores its pointer in global 0x80081A18. It allocates a 0x14000-byte buffer and stores that returned pointer at context offset +0x0C (store at 0x8006C510, following allocator call at 0x8006C50C).
- At 0x8006C5B4–0x8006C5C4, the overlay sets a1=0x20, loads a0=[context+0x0C], and calls EXE function 0x8003DBF0.
- 0x8003DBF0 stores a0 as the queue base at global 0x800684A8 and a1 as the queue element count at 0x800684AC, then calls the queue initializer 0x80040F40.
- The EXE consumer at 0x80041020 computes the selected entry as base + (index << 5), writes status halfword 2 at entry +0x00, then copies entry +0x1C to scratch global 0x8006A8E8 and entry +0x08 to 0x8006A8EC before optional callback 0x8006A8F8. This independently confirms a 0x20-byte entry stride and the offsets consumed by the callback path. The registered element count is 0x20 (32 entries); do not conflate this with the larger allocator size 0x14000.

### Confirmed writer for entry +0x1C

- Main EXE code at 0x80041624 writes one 32-bit value into the current entry at +0x1C using the unaligned swl/swr pair.
- The source value is assembled from stack bytes at sp+0x28..0x2B. Those four bytes were copied at 0x8004151C–0x80041530 from the address held in global pointer 0x80065D5C.
- This confirms the producer path and byte provenance for +0x1C; it does not yet establish whether those four bytes encode MSF, LBA, a descriptor, or another value. Do not label the field before tracing the writer of 0x80065D5C and the format of its pointed-to buffer.

### Still open

- Find where entry +0x08 is written/populated and establish its type/units. Current consumers compare it with the overlay object field +0x08; that comparison alone is not semantic proof.
- Trace the producer of global pointer 0x80065D5C and inspect the pointed-to bytes at the moment this queue path consumes them.
- Follow the same entry through 0x800410AC and the Resource-2 state machine to the precise stream transition/Stop condition. Keep runtime last-read LBA and MDEC final-scanout evidence separate from static source extents.

No FMV runtime patch semantics were changed in this checkpoint.
