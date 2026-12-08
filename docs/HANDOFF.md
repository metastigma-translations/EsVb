# Research handoff — 2026-12-08

## Current baseline

Continue from `docs/RESEARCH_STATUS.md`. The user-provided archive was inspected directly. It contains the PS-X EXE, the main resource container, and system configuration. A separate XA media sidecar is referenced by the executable but absent from the archive.

## Confirmed resource loading

- Resource ID 5: offset `0x83800`, payload `0x8D20` bytes; allocated buffer size `0xF000`.
- Resource ID 6: offset `0x8C800`, payload `0x33D2` bytes; allocated buffer size `0x7800`.
- `0x80013418` is the heap allocator; `0x800148FC` reads an indexed payload by ID from the CD-ROM.
- ID 5 buffer pointer is stored at `0x80066590`; ID 6 pointer at `0x80066598`.

## Resource ID 5 path

- Callers at `0x80016654` and `0x8001942C` load global `0x80066590` and pass it as descriptor field `+0` to `0x8001E548`.
- Caller `0x80016654` sets descriptor counts `+4=128`, `+6=32`, `+8=288`; caller `0x8001942C` sets `+4=160`, `+6=32`, `+8=288`.
- Both callers set `+10=960`, `+12=256`, `+16=511`, `+18=320), and `+20=240`. The semantics of these numeric fields remain open.
- `0x8001E548` allocates a `0xC4`-byte object plus three arrays: count at descriptor `+4` × 84 bytes, count at `+6` × 64 bytes, and count at `+8` × 44 bytes.
- For both callers, descriptor `+6=32), producing a separate 32 × 64-byte (2,048-byte) heap array at descriptor `+0x38`.
- `0x8001E644` initializes that runtime array to `0xFF`; it is not proven to be a copy or direct view of the 36,128-byte raw resource.
- `0x8001E880` walks the runtime records. Offset `+0x16` is read as a signed sentinel/index; `-1` means unassigned. Offsets `+0x38` and `+0x3C` are used as callback pointer and callback argument when the pointer is nonzero.
- The resource pointer's first signed dword controls a 5-pointer relocation path. IDs 5 and 6 both start with negative values, so this path is skipped.

## Confirmed renderer call chain

- `0x80017940` calls `0x8001942C` with `a0 = state + 0x142C`; that initializer installs the resource ID 5 pointer and allocates the renderer's runtime arrays.
- `0x80019D2C` later calls `0x8001E880` with `a1 = state + 0x142C`. Its `a0` argument is derived from a separate input-data pointer stored at `input+4`, plus 8.
- This confirms that the persistent descriptor and its arrays participate in the text/graphics rendering path. The exact character encoding and raw-resource parser remain unknown.

## Important boundary

Do not claim that raw font data has 64-byte records. The 64-byte entries described above are generated runtime heap records. The raw payload's own structure is still unknown.

## Open tasks

1. Find the actual code that parses or uploads bytes from resource ID 5.
2. Decode the raw layouts of resource IDs 5 and 6.
3. Find the consumer of the ID 6 / `W_FONT` buffer; no direct absolute load from `0x80066598` was found in the current static cross-reference pass.
4. Establish or rule out BIOS B(51h) / `Krom2RawAdd` usage through full call-path analysis.
5. Trace the XA media sidecar's open/read/playback path without guessing a codec.

## Immediate next action

Search for the resource ID 5 pointer flowing out of the setup descriptor into downstream routines, then identify the first code that reads bytes beyond the first header dword. Separately search pointer tables/indirect calls for the ID 6 buffer.

## Public-repository wording

Keep README, commit messages, issue titles, and research notes generic. Do not add the original product name, publisher, disc serial, cover art, copyrighted media, or the original XA basename.
