# Battle ASCII renderer direct-call audit — 2026-12-12

## Checkpoint 1: complete direct-JAL xref inventory

Source: original decoded EPICA resource ID 1 (Resource-1 overlay), 181,832 bytes, mapped at runtime VA base `0x8006BDB8`. The renderer entry `0x80081060` is at overlay offset `0x152A8`.

A fresh aligned little-endian MIPS instruction scan of the complete Resource-1 overlay found **52 direct JAL instructions** whose decoded target is exactly `0x80081060`. This expands the previous manually documented 24 callsite entries; the old list is incomplete and must not be used as the final atlas inventory.

All direct caller addresses (runtime VA, ascending):

- `0x80074214`
- `0x800742D8`
- `0x800760C0`
- `0x800760E0`
- `0x80076830`
- `0x80076860`
- `0x80076A70`
- `0x80076AAC`
- `0x80077CB0`
- `0x80078E70`
- `0x80078ED0`
- `0x80078EE8`
- `0x80078F00`
- `0x80078F20`
- `0x80078F38`
- `0x80078F58`
- `0x80079BF0`
- `0x8007A064`
- `0x8007A08C`
- `0x8007A258`
- `0x8007A270`
- `0x8007A288`
- `0x8007A2BC`
- `0x8007A2DC`
- `0x8007A300`
- `0x8007B97C`
- `0x8007B998`
- `0x8007C230`
- `0x8007C248`
- `0x8007C264`
- `0x8007C280`
- `0x8007C29C`
- `0x8007C2C0`
- `0x8007C2E0`
- `0x8007C300`
- `0x8007C5E0`
- `0x8007C63C`
- `0x8007C65C`
- `0x8007C684`
- `0x8007C6AC`
- `0x8007C6D4`
- `0x8007E474`
- `0x8007E498`
- `0x8007E4B0`
- `0x8007E4C8`
- `0x8007E4E0`
- `0x8007E4F8`
- `0x8007F270`
- `0x8007F294`
- `0x8007F2AC`
- `0x8007F2C4`
- `0x8007F2DC`

### Confirmed scope

- The scan covered every 4-byte-aligned instruction word in the complete decoded Resource-1 image.
- The match is the MIPS J-type opcode 3 with reconstructed target `0x80081060`.
- Resource-1 runtime base and renderer offset are `0x8006BDB8` and `0x152A8`, respectively.
- This list establishes direct static callsites only. It does not by itself identify each screen, prove every function is reachable in ordinary play, capture indirect/JALR calls, or enumerate strings passed through variables.
- The renderer's formatting behavior (`%d`, `%x`, `%s`) means each callsite's argument setup and string/data source must be inspected before counting visible characters.

### Next audit action

Disassemble the argument setup around all 52 callsites, recover each literal format string or dynamic source pointer, then trace caller functions to their parent screen/state handlers. Classify labels and variable strings separately. Only after the translation text is fixed should the Russian glyph map be reduced to the actually required uppercase glyph set.

No resource bytes, original glyphs, atlas pixels, EXE, or EPICA container were modified by this checkpoint.
