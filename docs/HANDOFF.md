# Research handoff — 2026-12-08

## Current baseline

Continue from `docs/RESEARCH_STATUS.md`. The user-provided archive contains a PS-X EXE, a main resource container, and system configuration. A separate XA sidecar referenced by the executable is absent. Public documentation must remain neutral: do not identify the original title, publisher, disc serial, or media basename. Original disc/firmware assets remain outside Git.

## Confirmed resource loading and decompression

- Resource ID 5: on-disc offset `0x83800`, compressed size `0x8D20`, allocated output capacity `0xF000`, expanded size `0xE6B4`.
- Resource ID 6: on-disc offset `0x8C800`, compressed size `0x33D2`, allocated output capacity `0x7800`, expanded size `0x6FF4`.
- `0x80013418` is the heap allocator.
- `0x800148FC` reads an indexed CD resource and feeds it to `0x800153C8`.
- `0x80015388` initializes the 1 KiB dictionary at `0x1F800000`, write cursor 958, output pointer, and decoder state.
- `0x800153C8` is a streaming LZSS-style decoder: flag bit clear = literal; set = two-byte back-reference; source index = low byte | ((second & 0xC0) << 2); length = (second & 0x3F) + 3.
- The offline decoder with a modulo 1 KiB read window produces expanded headers whose terminal offsets match the exact expanded lengths. Reconcile the game's read-index behaviour at the window boundary before using the offline decoder as production code.

## Decoded font-resource layout

Expanded resource ID 5 header:
`[0x18, 0x3818, 0xCD64, 0xCE7C, 0xD27C, 0xE6B4]`

Expanded resource ID 6 header:
`[0x18, 0x3818, 0x6FF4, 0x6FF4, 0x6FF4, 0x6FF4]`

- Primary map begins at offset `0x18`, 7,168 little-endian 16-bit entries.
- Primary glyph data begins at `0x3818`.
- Each source glyph is 26 bytes: 13 little-endian 16-bit rows, 12 one-bit pixels per row.
- `0x8001EDF4` converts each 26-byte source glyph into 78 bytes (12×13, 4-bit pixel values), clears the 6-byte remainder, and advances by an 84-byte runtime glyph slot.
- The cache slot therefore represents a 12×14 4bpp tile: 12×13 glyph pixels plus one cleared row.
- Resource 5 has 1,470 primary glyphs; resource 6 has 550.
- Resource 5 also has a secondary map at `0xCE7C` and glyph data at `0xD27C`: 512 map entries, 199 distinct glyph IDs. The 2 trailing bytes at the end of that section remain unexplained.
- Both observed text-renderer descriptor initializers set descriptor `+0x20=0`, so their primary map path is selected.

## Text parser and mapping

- `0x8001F1CC` parses the input string and calls `0x8001EDF4` for two-byte glyphs.
- `0x8001EDF4` uses 188 positions per lead-byte row plus trail-byte normalization, consistent with a Shift-JIS-like mapping.
- Cross-check: pair `0x82A0` maps to lookup index 283, resource-5 glyph ID 112, and produces the expected known Japanese bitmap shape.

## Runtime cache and draw records

- Resource ID 5 pointer stored at `0x80066590`; resource ID 6 at `0x80066598`.
- Descriptor field `+0` carries resource ID 5 into `0x8001E548`.
- Descriptor `+4` allocates an 84-byte-per-glyph cache; `+6` allocates 64-byte runtime records; `+8` allocates 44-byte draw records.
- The 64-byte records are a separate heap array initialized to `0xFF`; do not confuse them with raw font data.
- `0x80017940` initializes persistent descriptor `state+0x142C`; `0x80019D2C` later passes it to `0x8001E880`.
- `0x8001E880` builds 44-byte draw records and queues a callback through `0x80012F94`.

## Confirmed glyph-atlas upload

- `0x80020050` parses text via `0x8001F1CC`; when descriptor halfword `+0x22 == 1`, it calls `0x8001EBDC` to flush newly generated glyphs.
- `0x8001EBDC` reads the pending glyph count at runtime-object offset `+0x14` and pending entries as two halfwords per item from `+0x18`.
- Glyph slot index `g` maps to column `floor(g/18)` and row `g%18`.
- Upload rectangle: x = descriptor `+10 + column*3`; y = descriptor `+12 + row*14`; width = 3; height = 14 × the contiguous run length (clamped to the remaining slots in the 18-entry column).
- The source pointer addresses the 84-byte-per-glyph cache and advances by 84 bytes per glyph in a run.
- `0x80031348` is the wrapper used for the upload. It logs the exact string `LoadImage` (at executable VA `0x80011E68`), then dispatches to graphics-backend method at interface offset `+8` with the rectangle, operation argument `8`, and source pointer.
- PSY-Q docs define LoadImage rectangle coordinates in 16-bit framebuffer pixels; for 4bpp, the rectangle width is divided by four. Width 3 therefore means 12 pixels. Height 14 per glyph matches 84 bytes at 4bpp.
- Both observed initializers set upload base X=960, base Y=256. Actual wrapping and texture-page interpretation at the VRAM boundary remain open.

## Confirmed deferred glyph upload and ordering-table submission

- `0x8001E880` registers callback `0x8001EBDC` through `0x80012F94`, passing the renderer descriptor as callback argument.
- The effective callback address is confirmed by `lui a0,0x8002` followed by `addiu a0,a0,-0x1424`: `0x8001EBDC`, not `0x8002EBDC`.
- The callback queue is at `0x80063A10`: four entries, 12 bytes each, with callback pointer, argument, and state flags.
- `0x80012D80` invokes dispatcher `0x80012E94`, which invokes active callback entries through their stored function pointer.
- The queued callback `0x8001EBDC` is the glyph-atlas uploader: it batches pending glyphs into `LoadImage` rectangles and calls `0x80031348`.
- At `0x8002EA70`, call order is `0x8001E880` (build records and enqueue callback) → `0x80012D80` (dispatch callback, including LoadImage) → `0x80035250` (submit display ordering table).
- `0x80035250` reads the ordering-table pointer at display-object offset `+0x10` and calls `0x80031690`.
- `0x80031690` logs `DrawOTag(%08x)...` at executable VA `0x80011EBC`, then dispatches the ordering-table pointer to graphics-backend method `+24` through interface method pointer `+8`.
- The exact primitive type and packet layout represented by the text renderer's 44-byte draw records remain open.

### Separate FT4 graphics path

- Separate routine `0x80016708` allocates two banks of 40-byte packet entries and initializes them through `0x80033E30`: DMA tag length 9 words, GP0 command byte `0x2C`.
- GP0 `0x2C` is `POLY_FT4`, a textured quadrilateral. This confirms FT4 packets in a separate graphics path; no link from the text path to `0x80016708` has been established.
- The eight-record geometry/state path through `0x80016448` also remains distinct; it does not call `0x80033E30`.

## Immediate next action

Label the structures built by `0x80016448`, including texture-page and CLUT fields, and validate the atlas coordinate wrap at base X=960. Then trace the independent ID-6 consumer.

## Still open

1. Exact primitive types and draw-record field meanings in `0x80016448`.
2. Glyph-atlas horizontal VRAM wrapping and texture-page mapping.
3. Resource ID 6 / `W_FONT` consumer.
4. `MFONT` and the secondary resource-5 section semantics.
5. LZSS read-index wrap/boundary semantics at the 1 KiB dictionary edge.
6. BIOS B(51h) / `Krom2RawAdd` call-path status.
7. XA sidecar read/playback chain and its actual audio format.

## Public-repository wording

Keep README, commit messages, issue titles, and research notes generic. Do not add the original product name, publisher, disc serial, cover art, copyrighted media, or the original media basename.
