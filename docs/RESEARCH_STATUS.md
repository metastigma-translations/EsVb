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

## Font-resource initialization: confirmed instruction flow

The executable contains the labels `SCSFONT` and `W_FONT` at file offsets `0xA4C` and `0xA54`, respectively. Under the PS-X EXE load mapping, these correspond to addresses `0x8001024C` and `0x80010254`.

At virtual address `0x80016EC4`, the code begins the first font-resource setup:

1. Requests a `0xF000)-byte buffer through helper `0x80013418`, passing the `SCSFONT` label pointer.
2. Passes resource ID 5 and the returned buffer to helper `0x800148FC`.
3. Stores the resulting pointer at `0x80066590`.

At `0x80016EE8`, the second setup follows:

1. Requests a `0x7800)-byte buffer through helper `0x80013418`, passing the `W_FONT` label pointer.
2. Passes resource ID 6 and the returned buffer to helper `0x800148FC`.
3. Stores the resulting pointer at `0x80066598`.

The instruction sequence and resource-index arithmetic in helper `0x800148FC` support identifying it as the resource-container loading path: it indexes records using `resource_id * 8`, reads offset and size, and uses the container base. The helper's complete semantic contract and all callers still need to be documented.

Important distinction: `0xF000` and `0x7800` are requested buffer sizes; they are not the resource payload sizes. The indexed payload sizes are 36,128 and 13,266 bytes respectively.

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
