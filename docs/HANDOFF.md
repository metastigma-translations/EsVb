# Research handoff — 2026-12-08

## Current baseline

Continue from `docs/RESEARCH_STATUS.md`. The supplied archive has been inspected directly and contains the boot executable, the main resource container, and the system configuration. The separately referenced XA media sidecar is missing.

## Confirmed font initialization

- Font label `SCSFONT`: executable file offset `0xA4C`, virtual address `0x8001024C`.
- Font label `W_FONT`: executable file offset `0xA54`, virtual address `0x80010254`.
- First setup begins at `0x80016EC4`: buffer request `0xF000`, resource ID 5, result pointer stored at `0x80066590`.
- Second setup begins at `0x80016EE8`: buffer request `0x7800`, resource ID 6, result pointer stored at `0x80066598`.
- Resource table records are little-endian 8-byte `{offset,size}` pairs.
- ID 5: offset `0x83800`, size `0x8D20` (36,128 bytes).
- ID 6: offset `0x8C800`, size `0x33D2` (13,266 bytes).
- Helper `0x80013418` supplies the buffers; helper `0x800148FC` consumes the ID and destination buffer in the resource-loading path.

## Still open

- Full structures and glyph mapping of resources 5 and 6.
- Runtime role of `MFONT` at container offset `0x1E64`.
- Whether BIOS B(51h) / `Krom2RawAdd` is actually used.
- Complete XA file open and playback chain.
- Required XA sidecar is not in the supplied archive.

## Immediate next action

The call-site setup is now mapped. Next disassemble helpers `0x80013418` and `0x800148FC` in full, document their exact input/output contracts, and trace their callers and the resource lookup table. Next parse resources 5 and 6 structurally. Do not begin by inventing a font container or audio decoder.

## Public-repository wording

Keep README, commit messages, issue titles, and research notes generic. Do not add the original product name, publisher, disc serial, cover art, copyrighted media, or the original XA basename.
