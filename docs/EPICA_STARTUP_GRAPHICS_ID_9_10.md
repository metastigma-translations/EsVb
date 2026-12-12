# Startup graphics resources 9 and 10

## Runtime loader evidence

The startup routine at `0x80016F94–0x80017000` loads resource IDs 7, 8, 9 and 10 into the same destination buffer, but it does not use one common loader:

| Resource ID | Call site | Loader | Runtime treatment |
|---:|---:|---:|---|
| 7 | `0x80016F9C` | `0x800148FC` | LZSS |
| 8 | `0x80016FB8` | `0x800148FC` | LZSS |
| 9 | `0x80016FD4` | `0x8001479C` | Raw read |
| 10 | `0x80016FF0` | `0x8001479C` | Raw read |

The compressed loader `0x800148FC` resets the LZSS state through `0x80015388` and calls the decoder `0x800153C8`.

The loader `0x8001479C` follows a different path. It reads the resource offset and stored length from the runtime directory table at `0x80063AF8 + ID * 8`, derives the CD sector from the offset and base sector at `0x80065AF8`, and copies the requested bytes through the CD read helper (`0x8003E2B8` → `0x8003F950`). There is no LZSS reset/decode call in this path. The startup call sites therefore establish that IDs 9 and 10 are not externally LZSS-decoded by the game.

All four resources are then passed to `0x80013560`. That routine advances the input pointer by four bytes and calls `0x80035330`, which parses a graphics descriptor. This explains why IDs 9 and 10 are custom startup graphics rather than ordinary TIM files.

## Descriptor fields parsed by 0x80035330

For the raw ID9/ID10 data, the parser reads:

1. A leading dword at resource offset `+0x00` (both values are `0x10`).
2. A flags/type dword at `+0x04`; the parser tests bit 3.
3. When bit 3 is set, a relative offset dword at `+0x08`. The referenced table address is the address of this dword plus the offset rounded down to a four-byte boundary.
4. Four 16-bit values at `+0x0C..+0x13`.
5. Four more 16-bit values at the referenced table.

The parser's field access and relative addressing are established; the higher-level semantic meaning of these values is not yet proven. Do not label them as coordinates, dimensions, CLUT data, or pixel counts until the downstream renderer path is fully traced.

## Values in the original EPICA.BIN

All offsets and sizes below come from the original container directory, not from trial decompression.

| Field | ID9 | ID10 |
|---|---:|---:|
| Container payload offset | `0x96000` | `0x96800` |
| Stored length | `0x640` (1,600) | `0xA20` (2,592) |
| Dword at `+0x00` | `0x10` | `0x10` |
| Flags dword at `+0x04` | `0x08` | `0x09` |
| Relative offset dword at `+0x08` | `0x2C` | `0x20C` |
| Four u16 values at `+0x0C` | `(0x0040, 0x01FF, 0x0010, 0x0001)` | `(0x0000, 0x01F2, 0x0100, 0x0001)` |
| Referenced table offset | `0x34` | `0x214` |
| Four u16 values in table | `(0x060C, 0, 0x03F4, 0x0100)` | `(0x080C, 0, 0x0380, 0x0060)` |

The exact input lengths are read by the raw loader. In particular, ID10's final `0xFF` byte is part of the stored raw resource; it is not an LZSS tail merely because an offline EOF-mode trial happened to stop one byte before the end.

## Why the old LZSS profile was a false positive

EOF-mode decoding has no expected output size or signature to validate. It can interpret many arbitrary byte sequences as literals/back-references and return after consuming their input. That does not establish that the game's runtime uses LZSS for that resource.

The previous profile list assigned IDs 9 and 10 the same EOF-mode preset as IDs 7 and 8. Runtime evidence contradicts that assumption: only IDs 7 and 8 go through `0x800148FC`; IDs 9 and 10 go through `0x8001479C` and are passed to the graphics descriptor parser as raw bytes.

The tool now records IDs 9 and 10 as known raw custom graphics resources. They remain preserved byte-for-byte when unchanged. The external LZSS inventory is reduced by these two entries, from 75 to 73. The 192 internal dynamic-header LZSS resources are unchanged, giving 265 resource IDs with at least one confirmed LZSS layer. The 435 still-open resources remain unclassified; they are not presumed raw.

## Next questions

- Trace the downstream callback reached by `0x80031348` and identify the consumer of the two u16 groups.
- Establish what the relative table points to in each resource and map all referenced data ranges.
- Compare IDs 9 and 10 with other resources that use the same raw loader, to determine whether they share one descriptor grammar.
