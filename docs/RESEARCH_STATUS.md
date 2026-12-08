# Binary research status — 2026-12-08

## Scope and public naming

This repository is a native PlayStation binary-analysis and static-recompilation workspace. Public documentation intentionally uses neutral technical terminology and does not identify the original commercial title, publisher, or disc serial.

Original disc/firmware assets are supplied by the user and remain outside Git. No copyrighted game payload is committed here.

## Supplied input archive: verified inventory

The user-provided archive was inspected directly. It contains exactly three members:

| Role | Size |
|---|---:|
| Boot executable (PS-X EXE) | 346,112 bytes |
| Main resource container | 46,120,960 bytes |
| System configuration | 68 bytes |

A separate XA media sidecar is referenced by a path string embedded in the executable but is not present in the supplied archive. This is a confirmed missing input, not an assumed audio format. Its original filename is deliberately omitted from public documentation.

The system configuration selects the boot executable and declares `TCB = 4`, `EVENT = 16`, and `STACK = 801fff00`.

## Boot executable facts

The executable is recognized as a Sony PlayStation PS-X EXE.

| Field | Value |
|---|---:|
| Load address | `0x80010000` |
| Entry PC | `0x80042D24` |
| Text size | `0x00054000` |
| PS-X EXE stack field | `0x801FFFF0` |

The stack value in the PS-X EXE header differs from the `STACK` setting in the system configuration. Keep these as separate facts; do not silently normalize one to the other.

## Main resource-container index

The container begins with little-endian resource records. Each record is 8 bytes:

- +0: 32-bit resource data offset
- +4: 32-bit resource size

The first payload begins at offset `0x1800`. The table entries relevant to font initialization are:

| Zero-based resource ID | Data offset | Size (hex) | Size (decimal) |
|---:|---:|---:|---:|
| 5 | `0x83800` | `0x8D20` | 36,128 |
| 6 | `0x8C800` | `0x33D2` | 13,266 |

These values were read directly from the container index.

## Font-resource initialization and loader disassembly

The executable contains the labels `SCSFONT` and `W_FONT` at file offsets `0xA4C` and `0xA54`, respectively. Under the PS-X EXE load mapping, these correspond to addresses `0x8001024C` and `0x80010254`.

### Call site at `0x80016EC4`

The call-site sequence is directly confirmed by MIPS disassembly:

| Instruction address | Operation |
|---|---|
| `0x80016EC4` | `$a0 = 0xF000` |
| `0x80016EC8–0x80016ED0` | `$a1 = 0x8001024C`; call `0x80013418` |
| `0x80016ED4` | `$a0 = 5` |
| `0x80016ED8` | `$a1 = $v0` (allocated destination) |
| `0x80016EE0` | call `0x800148FC`; store destination pointer at `0x80066590` |
| `0x80016EE8` | `$a0 = 0x7800` |
| `0x80016EEC–0x80016EF4` | `$a1 = 0x80010254`; call `0x80013418` |
| `0x80016EF8` | `$a0 = 6` |
| `0x80016EFC` | `$a1 = $v0` (allocated destination) |
| `0x80016F04` | call `0x800148FC`; store destination pointer at `0x80066598` |

### Helper `0x80013418`: heap allocation

This helper is an allocator, not a resource reader.

Confirmed from its instructions:

- Input `$a0` is the requested byte count.
- The count is rounded up to a 4-byte boundary.
- The allocator adds `0x18` bytes of block metadata/overhead.
- It operates on the heap descriptor rooted at global `0x80063A40`, checks the current block and follows the free-block link when necessary.
- It calls `0x80030280` while setting up the selected block.
- The returned `$v0` points to the usable allocation at the block address plus `0x18`.
- The call site passes the label address in `$a1`, but this function body does not read `$a1`; do not treat that label as a proven allocator feature.

Thus `0xF000` and `0x7800` are allocation sizes, not the sizes of the font payloads.

### Helper `0x800148FC`: resource read by index

The helper accepts:

- `$a0`: zero-based resource ID.
- `$a1`: destination buffer.

Its disassembly shows the following path:

1. Saves the ID and destination pointer.
2. Calls `0x80015388` with the destination pointer. That helper clears the 0x400-byte scratchpad region at `0x1F800000` and initializes the shared CD-transfer state, including the destination pointer stored at `0x80066450`.
3. Computes the resource record address as `0x80063AF8 + resource_id * 8`.
4. Reads the record's first word as the byte offset and its second word as the resource size.
5. Reads the base disc LBA from `0x80065AF8`.
6. Computes the resource's starting LBA as `base_LBA + (resource_offset >> 11)`; the shift is consistent with the 0x800-byte PS1 CD data-sector size.
7. Converts the LBA to the three-byte CD position format through helper `0x8003E33C`.
8. Issues CD-ROM Setloc (`0x02`) and ReadN (`0x06`) commands, waits for completion, and transfers the data into the supplied buffer. The routine also handles a final non-full-sector remainder.

The table data used by this helper matches the offset/size records at the start of the supplied resource container. The loader therefore reads indexed payloads from the container's disc sectors; it does not decompress or interpret font glyphs in this routine.

### Resource records and loaded buffers

The resource table uses 8-byte little-endian records: 32-bit byte offset followed by 32-bit payload size.

| Resource ID | Container offset | Payload size |
|---:|---:|---:|
| 5 | `0x83800` | `0x8D20` (36,128 bytes) |
| 6 | `0x8C800` | `0x33D2` (13,266 bytes) |

The two allocated buffers are larger than their corresponding payloads. Keep allocation sizes and resource sizes as separate values.

### Runtime object created from the SCSFONT buffer

The global at `0x80066590` is written with the resource-5 buffer at `0x80016EE4`. Two later setup paths load that global at `0x800166B4` and `0x8001948C`, place it at offset `+0` of a stack descriptor, and call `0x8001E548`.

The two callers initialize the descriptor with these confirmed values:

| Descriptor offset | Caller `0x80016654` | Caller `0x8001942C` |
|---:|---:|---:|
| `+0` | pointer to resource ID 5 buffer | pointer to resource ID 5 buffer |
| `+4` | 128 | 160 |
| `+6` | 32 | 32 |
| `+8` | 288 | 288 |
| `+10` | 960 | 960 |
| `+12` | 256 | 256 |
| `+16` | 511 | 511 |
| `+18` | 320 | 320 |
| `+20` | 240 | 240 |

The meaning of the numeric fields is not yet fully established.

### Helper `0x8001E548`: runtime object and array allocation

The constructor allocates a `0xC4`-byte object and stores its pointer at descriptor offset `+0x30`. It also allocates three arrays based on the descriptor counts:

| Descriptor count | Formula from instructions | Stored pointer |
|---|---:|---:|
| `+4` | count × 84 bytes | descriptor `+0x3C` |
| `+6` | count × 64 bytes | descriptor `+0x38` |
| `+8` | count × 44 bytes | descriptor `+0x34` |

For the first caller this gives 10,752 bytes, 2,048 bytes, and 12,672 bytes respectively. For the second caller, only the first allocation changes, to 13,440 bytes.

It then calls `0x8001E644` with the original descriptor.

### Helper `0x8001E644`: initializes the allocated runtime object

The 64-byte-stride array at descriptor `+0x38` is a heap allocation, not a byte range proven to be embedded in the font payload. The function initializes every byte of each of the `descriptor+6` records to `0xFF`. With the observed caller value 32, this is a 2,048-byte runtime array.

The function also:
- clears object state fields at offsets `+0`, `+0x10`, and `+0x14`;
- clears a 64-entry short array beginning at object offset `+0x18`;
- stores pointers derived from the descriptor's `+0x34` and `+0x3C` arrays into the new object;
- prepares two drawing/page descriptors through `0x80033D40` and `0x80033ED0`;
- initializes the `descriptor+8`-count array of 44-byte draw records through `0x80033E90`;
- calls `0x80031E60` to initialize two rectangle/viewport-like structures.

The 64-byte records are later indexed by `0x8001E880`. That routine reads the signed halfword at record offset `+0x16`; value `-1` is treated as an unassigned/sentinel index. For a selected record it reads fields at offsets `+0x02`, `+0x04`, `+0x10`, `+0x12`, and `+0x14`. If the dword at offset `+0x38` is nonzero, it calls it indirectly as a function pointer with the dword at `+0x3C` as its argument.

This establishes the layout of several runtime fields, but not the complete semantic meaning of each record.

### Resource-pointer relocation guard

At the end of `0x8001E644`, the function reads the first signed dword from the resource pointer in descriptor offset `+0`. If it is non-negative, it adds the resource base to the first five 32-bit words at offsets `0, 4, 8, 12, 16`. If it is negative, it skips this pointer-relocation path.

The first dwords of resource IDs 5 and 6 are `0xC1BB1802` and `0xC1BB1882`; both are negative as signed 32-bit values. Therefore, the relocation path is skipped for both resources. This guard does not identify their header format.

### Relationship to the font payloads: what is and is not proven

- Confirmed: resource ID 5 is stored globally, supplied as descriptor field `+0` to the runtime-object constructor, and examined by the relocation guard.
- Confirmed: the constructor builds separate heap arrays, including a 32 × 64-byte runtime record table for the observed callers.
- Not confirmed: the 64-byte runtime records are copies of, or have a one-to-one relationship with, 64-byte records in the raw font payload. The current disassembly instead shows that the runtime table is separately allocated and initialized to `0xFF`.
- Open: the exact parser or upload path that consumes the actual bytes of resource ID 5.
- Open: the consumer of the resource ID 6 buffer. A static absolute-address scan found its write at `0x80016F08`, but no direct load from global `0x80066598`.

### Rendering-path evidence

The persistent descriptor at `state + 0x142C` is initialized by `0x8001942C`. A confirmed caller at `0x80017940` passes `a0 = state + 0x142C`, `a1 = 0), and `a2 = 0` to that initializer.

A later routine at `0x80019D2C` passes `a1 = state + 0x142C` to `0x8001E880`. Its first argument is derived from a separate input-data structure: it loads the pointer at `input+4` and passes `input+8` to the renderer. The same renderer is called from other UI paths, including `0x8002A224`, `0x8002A9D8`, `0x8002B538`, and `0x8002B5C4`.

This links the initialized descriptor and its runtime arrays to a text/graphics rendering path. `0x8001E880` walks the 64-byte runtime table and fills 44-byte draw records; exact text encoding, character lookup, and the point where raw font bytes are converted into glyph/texture data remain open.

### Raw resource prefixes: observed, not decoded

The first 16 bytes of the extracted payloads are:

- ID 5: `02 18 BB C1 38 00 00 64 CD 00 08 00 7C CE C8 C0`
- ID 6: `82 18 BB C1 38 00 00 F4 6F C4 CB 80 00 00 01 00`

The common byte sequence is a useful format-identification lead, but no header fields, compression scheme, glyph dimensions, or character-map layout have been established from it yet.

## Additional font lead

The string `MFONT` occurs at offset `0x1E64` in the main resource container. Nearby strings include `SPSB`, `SPDB_0`, `SPDB_1`, and `LOADBUF`.

Its role has not yet been established. Do not equate `MFONT` with either indexed font resource until its references and containing resource are traced.

## BIOS-font hypothesis

The possibility of BIOS-assisted glyph retrieval remains open. The current static pass has not established that the game calls BIOS function B(51h) / `Krom2RawAdd`, directly or through a wrapper.

The presence of the two game-managed font resources is confirmed; it does not by itself prove that every Japanese glyph comes exclusively from those resources. The next pass must distinguish:
- game-resident glyph data and lookup tables;
- BIOS-provided glyphs, if any;
- rendering/upload code that converts glyph bitmaps into GPU textures or primitives.

Do not mark BIOS font usage as confirmed until an actual call path or equivalent function-pointer dispatch is demonstrated.

## XA dependency

The executable contains an embedded CD-ROM path to a separate XA media file. The corresponding sidecar is absent from the user-provided archive. No codec or playback format has been inferred from the extension alone.

The XA open/read/playback path remains to be traced from the executable's string references and file-I/O callers. Do not substitute OGG, WAV, or another format by assumption.

## Next research tasks

1. Trace the actual byte-consumer path for resource ID 5; do not assume the runtime 64-byte heap records mirror the raw payload.
2. Decode the internal layout of resource ID 5 and determine its character/glyph mapping and bitmap representation.
3. Find the consumer of resource ID 6 / `W_FONT`, including indirect references.
4. Trace all paths that could invoke BIOS B(51h), including wrappers and indirect calls.
5. Trace the XA open/read/playback path. Do not infer the codec from the file extension.
6. Keep the missing XA sidecar as an explicit external-input blocker; do not generate or rename a substitute.

## Evidence discipline

Use three labels in future updates:
- **Confirmed** — directly read from archive bytes or supported by executable instructions.
- **Inferred** — supported by control/data flow but not yet fully named or validated.
- **Open** — not established.

No gameplay-completeness percentage is assigned at this stage. This is binary/resource research progress, not a playable-build percentage.
