# Research handoff — 2026-12-08

## Current baseline

Continue from `docs/RESEARCH_STATUS.md`. The user-provided archive was inspected directly. It contains the PS-X EXE, the main resource container, and system configuration. A separate XA media sidecar is referenced by the executable but absent from the archive.

## Confirmed loader functions

- `0x80013418` is a heap allocator. `$a0` is the requested size; it rounds to 4 bytes, adds `0x18` bytes of block overhead, and returns a user pointer at block+0x18. The call site's `$a1` label argument is not read by this function.
- `0x800148FC` takes `$a0=resource_id`, `$a1=destination`. It reads an 8-byte {offset,size} entry from `0x80063AF8 + id*8`, adds `offset >> 11` to base LBA `0x80065AF8`, converts LBA to CD MSF using `0x8003E33C`, then issues Setloc (0x02) and ReadN (0x06) and transfers the resource to the destination buffer.
- The resource table's ID 5 record is offset `0x83800`, size `0x8D20`; ID 6 is offset `0x8C800`, size `0x33D2`.
- Font buffers requested by the call site: ID 5 gets `0xF000` bytes; ID 6 gets `0x7800` bytes. These allocation sizes are not the payload sizes.

## Font-object usage trace

- `SCSFONT` label is at executable VA `0x8001024C`; `W_FONT` at `0x80010254`.
- Resource ID 5 pointer is stored at `0x80066590`; resource ID 6 pointer at `0x80066598`.
- `SCSFONT` pointer is loaded at `0x800166B4` and `0x8001948C`, inserted into a graphics/object descriptor, then passed through `0x8001E548` and `0x8001E644`.
- `0x8001E548` allocates an object and related arrays based on 16-bit descriptor fields.
- `0x8001E644` checks the signed first dword of the resource before optionally rebasing five initial 32-bit entries. The first dwords of resources 5 and 6 are both negative, so this conditional relocation path is skipped for both.
- Direct absolute reads from global `0x80066598` were not found in the present pass; indirect consumption of `W_FONT` remains possible.

## Still open

1. Decode the internal structure of resource IDs 5 and 6: header, glyph/index records, code mapping, dimensions, and pixel format.
2. Complete the record-processing trace in `0x8001E644` and `0x8001E880`, including helpers `0x80033D40`, `0x80033ED0`, `0x80033E90`, and `0x80033DA0`.
3. Find the consumer of the `W_FONT` pointer, including indirect references.
4. Trace all paths that could invoke BIOS B(51h) / `Krom2RawAdd`; usage is not confirmed.
5. Trace the XA open/read/playback path. Do not infer the codec from the file extension.

## Immediate next action

Start from the graphics-object path `0x8001E644` / `0x8001E880` and map its descriptor and 64-byte per-entry records against the raw payloads for resource IDs 5 and 6. Build a parser only after record boundaries and fields are supported by the instructions.

## Public-repository wording

Keep README, commit messages, issue titles, and research notes generic. Do not add the original product name, publisher, disc serial, cover art, copyrighted media, or the original XA basename.
