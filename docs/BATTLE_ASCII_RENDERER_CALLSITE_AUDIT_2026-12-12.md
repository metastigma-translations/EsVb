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


## Checkpoint 2: recovered format-string inputs and dynamic-string sites

MIPS argument recovery must include each JAL delay-slot instruction, because the delay slot executes before control reaches the callee. Using the full delay slot, the following additional inputs are confirmed:

| Renderer callsite | Exact format string | Argument evidence |
|---|---|---|
| `0x80074214`, `0x800742D8` | `%1d` | a0 points to Resource-1 VA `0x8006BF8C`; a1 is a halfword from the caller's object. |
| `0x800760C0`, `0x800760E0` | `%3d` | a0 receives a pointer prepared in s0; a1 is a halfword from an object. |
| `0x80076830` | `%2dH` | a0 points to `0x8006BF98`; a1 is a dynamic halfword. |
| `0x80076860` | `%2d%%` | a0 points to `0x8006BFA0`; a1 is a dynamic byte. |
| `0x80076A70` | `HP` | a0 points to `0x8006BFA8`. |
| `0x80076AAC`, `0x80077CB0` | `%3d/%3d` | a0 points to `0x8006BFAC` or `0x8006BFE8`; numeric values come from caller objects. |
| `0x80079BF0` | `NOW LOADING` | Literal string; do not classify as a battle label without separate screen-path evidence. |
| `0x8007A064` | `%s` | a1 is loaded from `[0x8009763C + caller stack-derived offset]`; this is a runtime string pointer, not a literal. |
| `0x8007A08C` | `%2d` | a0 points to `0x8006C148`; a1 is derived from the caller's object. |
| `0x8007B97C` | `%s` | a1 is loaded from the same `0x8009763C`-based pointer-table region using a stack-derived offset. |
| `0x8007B998` | `%2d` | a0 points to `0x8006C148`; the call's numeric input is dynamic. |

The pointer-table expressions are confirmed by the caller instructions, but the records and their displayed text have not yet been decoded. These are potential dynamic names/labels and must remain in the audit until their producer and data format are identified.

A third indirect text source is confirmed at `0x8007C5E0`: the delay-slot-independent instruction `lw a0,0(s2)` passes the first pointer in an array to the renderer. The array's initialization and members remain open.

### Current interpretation boundary

- **Confirmed:** two `%s` callsites read their string pointers from a runtime table rooted at `0x8009763C`; one callsite passes an element of a pointer array; additional numeric/percent/HP formats above.
- **Open:** exact contents of the dynamic strings, full pointer-array membership at `0x8007C5E0`, and which caller groups belong to the battle screen versus general UI.
- Do not use the literal string `NOW LOADING` as evidence for a battle label. Do not count formatter tokens such as `%d` or `%s` as visible glyphs; inspect escaped percent behaviour separately.
