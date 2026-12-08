# Binary research status — 2026-12-08

## Scope and public naming

This repository is a native PlayStation binary-analysis and static-recompilation workspace. Public documentation intentionally uses neutral technical terminology and does not identify the original commercial title, publisher, disc serial, or original media basename.

Original disc and firmware inputs are supplied separately and are not stored in Git. No copyrighted game payload is committed here.

## Supplied input archive

The user-provided archive was inspected directly. It contains exactly three files:

| Role | Size |
|---|---:|
| Boot executable (PS-X EXE) | 346,112 bytes |
| Main resource container | 46,120,960 bytes |
| System configuration | 68 bytes |

A separate XA media sidecar is referenced by a path string embedded in the executable but is absent from the archive. This is a confirmed missing input. No codec or playback format is inferred from the extension.

The system configuration selects the boot executable and declares `TCB = 4`, `EVENT = 16`, and `STACK = 801fff00`.

## Boot executable facts

| Field | Value |
|---|---:|
| Load address | `0x80010000` |
| Entry PC | `0x80042D24` |
| Text size | `0x00054000` |
| PS-X EXE stack field | `0x801FFFF0` |

The PS-X EXE stack field differs from the `STACK` setting in the system configuration. Keep them as separate values.

## Main resource-container index

The container begins with little-endian resource records. Each record is 8 bytes: 32-bit data offset followed by 32-bit compressed size. The first payload begins at offset `0x1800`.

| Zero-based resource ID | Container offset | Compressed size |
|---:|---:|---:|
| 5 | `0x83800` | `0x8D20` (36,128 bytes) |
| 6 | `0x8C800` | `0x33D2` (13,266 bytes) |

These are on-disc compressed payload sizes, not the sizes of the expanded resources.

## Resource loading and decompression

### Call site and allocation

The executable contains labels `SCSFONT` and `W_FONT` at file offsets `0xA4C` and `0xA54`, corresponding to VAs `0x8001024C` and `0x80010254`.

At `0x80016EC4`, the code:
1. Requests a `0xF000`-byte heap buffer through `0x80013418`, passing the `SCSFONT` label in `$a1`.
2. Calls `0x800148FC` with resource ID 5 and the allocated destination.
3. Stores the destination pointer at `0x80066590`.

At `0x80016EE8`, the code similarly:
1. Requests a `0x7800`-byte buffer through `0x80013418`, passing the `W_FONT` label in `$a1`.
2. Calls `0x800148FC` with resource ID 6.
3. Stores the destination pointer at `0x80066598`.

### Helper `0x80013418`: heap allocation

Confirmed from the instructions:
- `$a0` is the requested size.
- The size is rounded to a 4-byte boundary.
- The allocator adds `0x18` bytes of block overhead and returns the usable pointer at block+0x18.
- It operates on the heap descriptor rooted at `0x80063A40`.
- The call-site `$a1` label is not read by this helper.

Therefore `0xF000` and `0x7800` are expanded-buffer capacities, not the compressed sizes in the resource index.

### Helper `0x800148FC`: indexed CD resource loader

Arguments:
- `$a0`: zero-based resource ID.
- `$a1`: destination buffer.

Confirmed flow:
1. Calls `0x80015388` to initialize the transfer/decompression state and destination pointer.
2. Looks up the resource record at `0x80063AF8 + resource_id * 8`.
3. Reads the compressed byte offset and compressed byte size.
4. Uses base disc LBA `0x80065AF8` and computes the starting LBA using `base_LBA + (resource_offset >> 11)`.
5. Converts LBA to CD position via `0x8003E33C`, then issues CD-ROM Setloc (`0x02`) and ReadN (`0x06`) operations.
6. Feeds the returned data through `0x800153C8`; this is not a plain copy. It expands the compressed stream into the supplied destination buffer, preserving decoder state across input chunks.

### Helper `0x80015388` / `0x800153C8`: LZSS-style streaming decoder

The instructions at `0x80015388` clear the 0x400-byte scratchpad window at `0x1F800000`, set the initial dictionary write cursor to `958` (`0x3BE`), store the output pointer at `0x80066450`, and reset the decoder state.

The streaming routine at `0x800153C8` maintains:
- a 1 KiB dictionary window;
- a dictionary write cursor masked to 10 bits;
- a control-bit register;
- a resumable state for literal and two-byte back-reference tokens.

The decoded token structure from the instruction flow is:
- control bit clear: copy one literal byte;
- control bit set: read a two-byte match token;
- match source index: `low_byte | ((second_byte & 0xC0) << 2)`;
- match length: `(second_byte & 0x3F) + 3` (3–66 bytes).

The source index is masked to 10 bits when the match begins. The write cursor wraps at 1 KiB. The disassembly increments the read index during a match without an evident per-byte wrap; the emulator used for the structural cross-check wraps the read index as a 1 KiB dictionary index. This read-boundary detail remains to be reconciled against hardware behaviour before using the emulator as a definitive replacement for the game's decoder.

### Expanded resource validation

A byte-accurate offline decoder using the 1 KiB dictionary model reconstructs these resource layouts:

| Resource ID | Compressed input | Expanded output | Allocated capacity |
|---:|---:|---:|---:|
| 5 | 36,128 bytes | 59,060 bytes (`0xE6B4`) | 61,440 bytes (`0xF000`) |
| 6 | 13,266 bytes | 28,660 bytes (`0x6FF4`) | 30,720 bytes (`0x7800`) |

The expanded sizes equal the terminal offsets stored in the decoded resource headers. This is a strong cross-check of the decompressed layout.

The first 16 bytes on disc are compressed-stream bytes, not the runtime font header:
- ID 5: `02 18 BB C1 38 00 00 64 CD 00 08 00 7C CE C8 C0`
- ID 6: `82 18 BB C1 38 00 00 F4 6F C4 CB 80 00 00 01 00`

After expansion, the first six 32-bit header words are:

| Resource ID | Header words (offsets are relative to expanded buffer) |
|---:|---|
| 5 | `0x18, 0x3818, 0xCD64, 0xCE7C, 0xD27C, 0xE6B4` |
| 6 | `0x18, 0x3818, 0x6FF4, 0x6FF4, 0x6FF4, 0x6FF4` |

The first word is positive (`0x18`) after expansion, so the relocation path in `0x8001E644` **does execute**: it adds the expanded resource base to the first five 32-bit offsets. The earlier conclusion based on the compressed on-disc prefix was incorrect and is superseded by this expanded-data check.

## Font table and bitmap layout

### Primary table and glyph data

For both expanded resources:
- the primary 16-bit lookup table begins at offset `0x18`;
- the primary bitmap data begins at offset `0x3818`;
- the primary table occupies `0x3800` bytes = 7,168 little-endian 16-bit entries.

Resource ID 5:
- primary bitmap region: `0x3818–0xCD64`;
- length: 38,220 bytes = 1,470 × 26 bytes;
- primary lookup table maps to 1,470 distinct glyph IDs, from 0 through 1,469.

Resource ID 6:
- primary bitmap region: `0x3818–0x6FF4`;
- length: 14,300 bytes = 550 × 26 bytes;
- primary lookup table maps to 550 distinct glyph IDs, from 0 through 549.

### Optional secondary section in resource ID 5

The decoded resource-5 header also provides:
- secondary lookup-table offset `0xCE7C`;
- secondary bitmap-base offset `0xD27C`;
- terminal offset `0xE6B4`.

The secondary lookup table occupies `0x400` bytes (512 halfword entries). It maps to 199 distinct glyph IDs, from 0 through 198. The secondary bitmap region contains 5,176 bytes: 199 × 26 bytes plus 2 trailing bytes whose role is not yet established.

In `0x8001EDF4`, the secondary table is selected only when descriptor field `+0x20` is nonzero and the computed character index is below 462. Both currently observed setup callers initialize descriptor field `+0x20` to zero, so their normal path uses the primary table. The other selector states remain possible in other callers.

### Glyph index calculation and bitmap expansion

`0x8001F1CC` parses the input text stream. It handles ASCII bytes, two-byte high-bit sequences, a special `0x8140` case, and a single-byte mapping lookup at `0x8006A8C9`.

The parser calls `0x8001EDF4` for two-byte glyphs. That routine:
1. Converts the two input bytes to a row/column index using 188 positions per lead-byte row and a trail-byte adjustment around `0x7F`. For extended lead-byte ranges it applies an additional row offset of 594.
2. Reads a 16-bit glyph ID from the selected resource lookup table.
3. Locates the source glyph at `bitmap_base + glyph_id * 26`.
4. Reads 13 little-endian 16-bit source rows (26 bytes total).
5. Extracts 12 one-bit pixels per row and expands them to 6 bytes per row, with the two source bits stored as low/high 4-bit pixel values.
6. Writes 78 bytes of expanded bitmap data, clears the following 6 bytes, and advances the destination cursor by an 84-byte glyph slot.

Thus the source glyph representation is 12 × 13 pixels, 1 bit per pixel; the runtime cache representation is 12 × 13 pixels expanded to 4-bit pixel values in 84-byte slots (78 bitmap bytes plus 6 cleared bytes).

A concrete cross-check: input pair `0x82A0` calculates lookup index 283; resource ID 5 maps that entry to glyph ID 112. Decoding the 26-byte source at `0x3818 + 112*26` produces the expected bitmap shape for that known Japanese character. This supports the Shift-JIS-like interpretation of the character mapping. The complete encoding contract still needs tests across the full supported ranges.

## Runtime glyph cache and draw records

The global at `0x80066590` is the expanded resource-5 buffer. Setup paths at `0x80016654` and `0x8001942C` load it, place it at descriptor offset `+0`, and call `0x8001E548`.

| Descriptor field | Caller `0x80016654` | Caller `0x8001942C` |
|---:|---:|---:|
| `+0` | resource ID 5 buffer | resource ID 5 buffer |
| `+4` | 128 | 160 |
| `+6` | 32 | 32 |
| `+8` | 288 | 288 |
| `+10` | 960 | 960 |
| `+12` | 256 | 256 |
| `+16` | 511 | 511 |
| `+18` | 320 | 320 |
| `+20` | 240 | 240 |
| `+0x20` | 0 | 0 |

The meanings of the numeric geometry/count fields other than their allocation use are not fully established.

`0x8001E548` allocates:
- a `0xC4`-byte runtime object at descriptor `+0x30`;
- a glyph cache of count `descriptor+4` × 84 bytes at descriptor `+0x3C`;
- a 64-byte-stride runtime record array of count `descriptor+6` at descriptor `+0x38`;
- a draw-record array of count `descriptor+8` × 44 bytes at descriptor `+0x34`.

`0x8001E644` initializes the 64-byte-stride runtime record array to `0xFF`, sets up the draw structures, and relocates the first five resource-header offsets after expansion. These 64-byte runtime records are separate heap objects; they are not the raw glyph payload records.

`0x8001E880` walks the runtime records and fills 44-byte draw records. It reads a signed halfword at runtime-record offset `+0x16`; `-1` is an unassigned sentinel. It also reads fields at `+0x02`, `+0x04`, `+0x10`, `+0x12` and `+0x14`. If the dword at `+0x38` is nonzero, it calls it indirectly with the dword at `+0x3C` as its argument.

### Confirmed renderer call chain

- `0x80017940` calls `0x8001942C` with `a0 = state + 0x142C`.
- `0x80019D2C` later calls `0x8001E880` with `a1 = state + 0x142C`. Its `a0` argument is derived from an input-data pointer stored at `input+4`, plus 8.
- Other calls to `0x8001E880` include `0x8002A224`, `0x8002A9D8`, `0x8002B538`, and `0x8002B5C4`.

This connects the text parser, glyph decoder, runtime cache, and draw-record path.

## Confirmed glyph-atlas upload to the graphics backend

### Dirty-glyph trigger

The text-layout helper `0x80020050` calls `0x8001F1CC` to parse a string and populate the runtime glyph cache. If descriptor halfword `+0x22` equals 1, it then calls `0x8001EBDC` with the descriptor. This is the cache-to-image update path.

### Upload batching and rectangle construction

`0x8001EBDC` reads the runtime object at descriptor `+0x30` and processes its pending-glyph count at object offset `+0x14`. Pending upload entries are stored as pairs of halfwords beginning at object offset `+0x18`. The first halfword supplies the starting glyph slot; the second supplies the remaining run length used by the batching loop.

For each run, the routine groups adjacent glyph slots only until the end of the current group of 18. For glyph slot index `g`:

- column = `floor(g / 18)`;
- row = `g % 18`;
- destination X = descriptor `+10` + column × 3;
- destination Y = descriptor `+12` + row × 14;
- rectangle width = 3;
- rectangle height = 14 × number of glyphs in this run.

The routine clamps each run to the remaining rows in the 18-slot column. It passes a source pointer into the 84-byte-per-glyph runtime cache and advances that pointer by 84 bytes for each glyph included in the run.

For both observed initializers, descriptor `+10=960` and `+12=256`. Those are the actual base coordinates passed into the upload rectangle calculation. Horizontal coordinate wrapping at the VRAM boundary has not yet been validated from the runtime/backend path.

### The upload call is explicitly named LoadImage

`0x80031348` is the wrapper used by `0x8001EBDC`. Its instructions:
1. pass the debug/API label pointer at `0x80011E68) to the graphics logging helper `0x80031104);
2. load the graphics-backend interface pointer from global `0x8006C26C`;
3. load the backend method at interface offset `+8`;
4. call that method with the rectangle descriptor, operation value `8`, and the glyph-cache source pointer.

The string at virtual address `0x80011E68` is exactly `LoadImage`. The rectangle is four 16-bit fields (x, y, width, height), and the source pointer is advanced in 84-byte glyph slots. This identifies the game's glyph-cache flush as a LoadImage operation to the graphics backend, rather than only construction of abstract draw records.

### Cross-check against the PSY-Q LoadImage coordinate convention

The PSY-Q graphics documentation specifies that LoadImage rectangles use framebuffer coordinates measured in 16-bit pixels; for a 4-bit texture, rectangle width is the pixel width divided by four. Thus rectangle width `3` represents 12 texels at 4bpp. The rectangle height of 14 per glyph matches the runtime 84-byte slot: 12 × 14 pixels × 4 bits = 84 bytes.

This independently confirms the earlier resource-level result: each source glyph is 12 × 13 pixels at 1bpp, expanded into a 12 × 14 tile at 4bpp with the fourteenth row cleared.

References:
- PSY-Q Run-Time Library Overview, LoadImage rectangle coordinates: https://psx.arthus.net/sdk/Psy-Q/DOCS/LibOver47.pdf#page=106
- PlayStation VRAM and texture packing: https://psx.wiki/hardware/gpu/vram/



## Other font leads and unresolved items

- The string `MFONT` occurs at main-container offset `0x1E64`. Nearby strings include `SPSB`, `SPDB_0`, `SPDB_1`, and `LOADBUF`. Its role is open.
- Resource ID 6 is loaded into global `0x80066598`. Its expanded structure matches the same 7,168-entry map / 26-byte glyph format, with 550 glyphs. Its independent runtime consumer is not yet identified.
- This confirms an in-game Japanese glyph source for the traced two-byte text path. It does not prove that no separate text path uses BIOS functions.
- BIOS function B(51h) / `Krom2RawAdd` has not been confirmed in the executable's call paths. Continue checking direct, indirect, and wrapper dispatches rather than claiming it is absent.
- The separate XA media sidecar remains absent from the supplied archive. Do not infer the codec from the extension or substitute another format.

## Next research tasks

1. Trace how the 44-byte draw records produced by `0x8001E880` are consumed, including texture-page/CLUT state and final primitive submission.
2. Validate horizontal VRAM address wrapping for the glyph atlas at base X 960, and confirm the actual displayed atlas coordinates.
3. Trace the independent consumer of resource ID 6 / `W_FONT`.
4. Identify the role of `MFONT` and the optional secondary section in resource ID 5.
5. Reconcile the LZSS decoder's read-index boundary behaviour at the 1 KiB window edge before treating the offline decoder as a drop-in replacement.
6. Continue the BIOS B(51h) call-path search.
7. Trace the XA open/read/playback path; keep the missing sidecar as an explicit external-input blocker.

## Evidence discipline

Use three labels:
- **Confirmed** — directly read from archive bytes or supported by executable instructions.
- **Inferred** — supported by control/data flow but not fully validated.
- **Open** — not established.

No gameplay-completeness percentage is assigned at this stage. This is binary/resource research progress, not a playable-build percentage.
