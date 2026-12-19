# Glyph-atlas run-list production — 2026-12-19

This note is a detailed supplement to [BOOT_INIT_CALLBACK_QUEUES_2026-12-19.md](BOOT_INIT_CALLBACK_QUEUES_2026-12-19.md). All addresses and values below were decoded from the verified original Japanese EXE `SLPS_014.65`, SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.

## Descriptor and context layout

Constructor `0x8001E548` allocates the text-glyph descriptor's buffers:

| Offset | Allocation | Size |
|---:|---|---:|
| `+0x30` | 196-byte working context | `0xC4` |
| `+0x34` | child metadata records, stride 44 | `44 × lh(desc+8)` |
| `+0x38` | glyph placement records, stride 64 | `64 × lh(desc+6)` |
| `+0x3C` | decoded glyph source buffer | `84 × lh(desc+4)` |

The context at descriptor+0x30:

| Offset | Field |
|---:|---|
| `+0x04` | current destination cursor in 44-byte child metadata records |
| `+0x08` | current destination cursor in 84-byte glyph-source tiles |
| `+0x0C` | glyph-source buffer end |
| `+0x10` | glyph/placement state count |
| `+0x14` | number of halfword elements in the upload run-list |
| `+0x18` | up to 32 pairs of halfwords: start glyph index, glyph count |

Initializer `0x8001E644` zeroes the pair element count, clears the 64 halfwords for 32 pairs, sets the initial source cursor and end pointer, and fills all 64-byte placement records with 0xFF.

## Producers

Two confirmed functions append run pairs:

- `0x80020050`: computes the starting glyph index from the current 64-byte placement record (`lh record+2`), appends it to the next free halfword, invokes parser `0x8001F1CC`, and appends the parser's returned glyph count.
- `0x800201D4`: appends the current text-record glyph index, invokes the same parser, and appends its returned glyph count.

Each successful append increases `context+0x14` by two. Therefore the field is a halfword count; the pending run-pair count is `context+0x14 / 2`.

The parser's return is the number of ordinary glyphs decoded (register `s4` starts at zero and increments after calls to `0x8001EDF4`; the epilogue returns `s4` in `v0`).

## Consumer and row splitting

The Queue-B callback `0x8001EBDC` consumes pairs as above. It computes:

```
column = startIndex % 18
row = startIndex / 18
run = min(glyphCount, 18 - column)
```

It creates a `LoadImage` rectangle with width three 16-bit VRAM words (=12 pixels) and height `14 × run`. Each source tile is 84 bytes, so each glyph is 12×14 pixels, 4 bpp. The callback advances the source pointer by `84 × run`, then processes the remaining count in the next atlas row if necessary.

This is why a long sequence can be emitted as multiple LoadImage transfers without crossing the 18-glyph vertical atlas strip boundary.

## Confirmed / Open

- **Confirmed:** producer pair layout; halfword-count semantics; 32-pair capacity; parser return is decoded glyph count; 84-byte tile; 12×14 4bpp; row split at 18.
- **Open:** which special text controls create separate pairs versus extending a prior glyph sequence; semantics of every child metadata field.


## Queue-B service point — confirmed

The one-shot Queue-B upload callback is serviced by the Queue-B pump:
`0x80019CE8 → 0x8001E880 (RefreshTextChildSprites) → 0x80014A98 → 0x80012D80`.
Inside `0x80012D80`, `0x80012DF0` calls the shared dispatcher `0x80012E94` with `A0=0x80063A10`; the delay slot at `0x80012DF4` clears `0x80063ABC` before dispatch. The global suppression byte `0x80063AA0` is the whole-queue gate.
