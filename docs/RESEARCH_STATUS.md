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

### First downstream use found for `SCSFONT`

The pointer stored at `0x80066590` is read at `0x800166B4` and `0x8001948C`. In both sites it is placed into the first field of a graphics/object descriptor before calling helper `0x8001E548`.

This confirms that the loaded `SCSFONT` buffer is passed into a graphics-object initialization path. It does not yet reveal whether the payload is a glyph atlas, a code-to-glyph map, or a more complex packed font object.

A direct absolute load from `0x80066598` for the `W_FONT` pointer was not found in the current static cross-reference pass; its consumer remains unresolved. This is not proof that the resource is unused, because indirect references or pointer-table access remain possible.

### Font-object initialization: additional cross-reference

The `SCSFONT` pointer stored at `0x80066590` is read by two sites, `0x800166B4` and `0x8001948C`. Both sites write it into offset `+0` of a graphics/object descriptor and call `0x8001E548`.

Disassembly of `0x8001E548` shows it:

- allocates a `0xC4`-byte object;
- reads 16-bit descriptor fields at offsets `+4`, `+6`, and `+8`;
- allocates additional arrays sized from those fields;
- stores pointers to the allocations at descriptor offsets `+0x30`, `+0x34`, `+0x38`, and `+0x3C`;
- calls `0x8001E644` for initialization.

Within `0x8001E644`, the code obtains the resource base from descriptor offset `+0` and tests the signed first 32-bit word of that resource. If the word is non-negative, it rebases the first five 32-bit entries at offsets `0, 4, 8, 12, 16` by adding the resource base. If the first word is negative, it skips this pointer-rebase step.

The first dwords observed in both font payloads are `0xC1BB1802` and `0xC1BB1882`, respectively; both are negative as signed 32-bit values. Thus this conditional relocation path is skipped for both currently inspected resources. This does not yet identify the meaning of the first dword or the internal record format.

The later code in `0x8001E644` and `0x8001E880` initializes and processes per-entry records using the object arrays. Their complete semantics and relationship to character codes have not yet been established.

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

1. Trace all references and callers for `0x80013418` and `0x800148FC`; document input/output contracts.
2. Determine the internal layout of resource IDs 5 and 6: glyph map, code-page mapping, dimensions, bit depth, and bitmap payload.
3. Trace `MFONT` to its owning resource and runtime consumer.
4. Search the complete executable for BIOS B(51h) dispatch patterns, including indirect calls and wrappers.
5. Trace the XA path from the embedded filename through file open, stream setup, and playback.
6. Keep the missing XA sidecar as an explicit external-input blocker; do not generate or rename a substitute.

## Evidence discipline

Use three labels in future updates:
- **Confirmed** — directly read from archive bytes or supported by executable instructions.
- **Inferred** — supported by control/data flow but not yet fully named or validated.
- **Open** — not established.

No gameplay-completeness percentage is assigned at this stage. This is binary/resource research progress, not a playable-build percentage.
