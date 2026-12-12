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


## Checkpoint 3: resolve the two `%s` sources to a six-label stat table

The runtime table base used by both `%s` callsites is inside Resource 1:

- Runtime VA: `0x8009763C`.
- Resource-1-relative offset: `0x2B884` (base `0x8006BDB8`).
- At callsite `0x8007A064`, code forms `0x8009763C + stack-derived offset`, loads the dword at that address into a1, and invokes the renderer with format `%s`.
- At callsite `0x8007B97C`, the same base-plus-stack-offset pattern loads a1 for another `%s` call.

The first six dwords at the table base are pointers to these exact Resource-1 strings:

| Table offset | Pointer value | Resolved string |
|---:|---:|---|
| +0x00 | `0x8006BFCC` | `BAS` |
| +0x04 | `0x8006BFC8` | `POW` |
| +0x08 | `0x8006BFC4` | `DEX` |
| +0x0C | `0x8006BFC0` | `AGL` |
| +0x10 | `0x8006BFBC` | `DEF` |
| +0x14 | `0x8006BFB8` | `WEP` |

This establishes the dynamic `%s` content as a six-entry stat-label table, not a character-name table. The dynamic selector values and exact display order in each screen still depend on caller stack fields, but the complete set of values is now confirmed.

### Updated inventory boundary

- Add `BAS`, `POW`, `DEX`, `AGL`, `DEF`, and `WEP` to the renderer's text inventory.
- These are currently Japanese/English source abbreviations; their Russian equivalents are not selected here. The final glyph set must be based on the approved Russian abbreviations, not on the original Latin labels.
- The second indirect source at `0x8007C5E0` remains unresolved.


## Checkpoint 4: indirect three-label cycle and escaped percent are resolved

### Three-label pointer array at 0x80097738

The call at 0x8007C5E0 is inside the loop beginning at 0x8007C54C. The caller sets s2=0x80097738; after each renderer call, the delay slot increments s2 by four bytes; the loop counter stops after three iterations.

The exact pointer array is:

| Runtime address | Pointer value | String |
|---:|---:|---|
| 0x80097738 | 0x8006C03C | AP |
| 0x8009773C | 0x8006C040 | TP |
| 0x80097740 | 0x8006C044 | HP |

This establishes that the indirect loop submits exactly three labels: AP, TP, HP. It is not a unit-name or arbitrary string list.

### %% produces a visible percent character

In renderer 0x80081060:
- 0x800810CC compares the current input byte to ASCII % (0x25).
- At 0x800810D8, it reads the next byte. If that byte is also %, the branch at 0x800810E0 reaches the ordinary-character copy at 0x80081220; the byte value retained in a2 is 0x25 and is appended to the output buffer.
- Therefore format %2d%% emits the formatted number followed by one literal %. The standalone format %% at 0x8007C6D4 also emits one visible percent.

The source ID7 tile for ASCII % is the codepoint 0x25 cell at UV (U=40,V=184); the palette-applied raw preview shows a nonblank percent glyph there. **That original tile must be preserved**, not assigned to a Cyrillic character.

### Newly confirmed labels and current scope

- The indirect label set at 0x8007C5E0 is exactly AP / TP / HP.
- Literal percent is part of the visible glyph set due to the renderer's explicit %% behavior.
- NOW LOADING remains a separate static renderer string at 0x80079BF0; its relationship to the battle state still needs parent-function/state tracing.


## Checkpoint 5: all 52 direct renderer calls grouped by owning Resource-1 function

Source revalidation:
- The supplied original archive passed ZIP CRC validation.
- Original EPICA.BIN: 46,120,960 bytes, SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- Original SLPS_014.65: 346,112 bytes, SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- Resource 1 was decoded to 181,832 bytes and mapped at runtime VA base `0x8006BDB8`.

### Method and limits

For each of the 52 already-confirmed direct JALs to `0x80081060`, its containing code function was assigned from the nearest preceding MIPS stack-frame prologue. The prologue evidence is `addiu sp,sp,-N` plus a save of `ra` at `N-4(sp)`; the function entry is the first instruction after the preceding function's return (two functions have one or two entry setup instructions before the stack allocation). This groups callers by code owner; it does not, by itself, name the UI screen or prove the route by which a state dispatcher invokes the function.

### Complete caller grouping

| Function entry | Stack frame | Direct renderer callsites | Recovered text family |
|---|---:|---|---|
| `0x80073F74` | 128 | `0x80074214`, `0x800742D8` | `%1d` |
| `0x800751EC` | 176 | `0x800760C0`, `0x800760E0` | `%3d` |
| `0x8007619C` | 88 | `0x80076830`, `0x80076860`, `0x80076A70`, `0x80076AAC` | `%2dH`, `%2d%%`, `HP`, `%3d/%3d` |
| `0x8007791C` | 24 | `0x80077CB0` | `%3d/%3d` |
| `0x8007858C` | 4,096 | `0x80078E70`, `0x80078ED0`, `0x80078EE8`, `0x80078F00`, `0x80078F20`, `0x80078F38`, `0x80078F58` | battle HUD: ratio, AP/TP/HP, percentages |
| `0x8007915C` | 2,432 | `0x80079BF0`, `0x8007A064`, `0x8007A08C`, `0x8007A258`, `0x8007A270`, `0x8007A288`, `0x8007A2BC`, `0x8007A2DC`, `0x8007A300` | `NOW LOADING`, dynamic stat labels, AP/TP/HP and numeric values |
| `0x8007B02C` | 2,224 | `0x8007B97C`, `0x8007B998` | second use of dynamic stat-label table; `%2d` |
| `0x8007BEBC` | 144 | `0x8007C230`, `0x8007C248`, `0x8007C264`, `0x8007C280`, `0x8007C29C`, `0x8007C2C0`, `0x8007C2E0`, `0x8007C300` | LV/ST, AP/TP/HP and numeric values |
| `0x8007C54C` | 56 | `0x8007C5E0`, `0x8007C63C`, `0x8007C65C`, `0x8007C684`, `0x8007C6AC`, `0x8007C6D4` | AP/TP/HP pointer loop, numeric values, LV and literal percent |
| `0x8007DC90` | 144 | `0x8007E474`, `0x8007E498`, `0x8007E4B0`, `0x8007E4C8`, `0x8007E4E0`, `0x8007E4F8` | attack-list header and ATTACK/RANGE/HIT/TYPE details |
| `0x8007EAE0` | 152 | `0x8007F270`, `0x8007F294`, `0x8007F2AC`, `0x8007F2C4`, `0x8007F2DC` | skill-list header and ABILITY/RANGE/TYPE details |

The groups sum to all 52 direct callsites; no direct callsite is left unassigned.

### Specific result: NOW LOADING is not an isolated battle-only caller

The call at `0x80079BF0` is inside function entry `0x8007915C`:
- `0x80079154` is the preceding function's `jr ra`; `0x80079158` is its delay-slot NOP.
- The next function starts at `0x8007915C` (`lui v0,0x8006`), loads the shared object pointer from `0x80066628` at `0x80079160`, allocates a `0x980`-byte frame at `0x80079164`, and saves RA at `0x80079168`.
- The string argument for the renderer call is VA `0x8006C138`: `lui a0,0x8007` at `0x80079BEC`, followed by `addiu a0,a0,-0x3EC8` in the JAL delay slot at `0x80079BF4`.
- The same function contains the dynamic `%s` stat-label call at `0x8007A064` (the six-entry table at `0x8009763C)), plus AP/TP/HP calls at `0x8007A258`, `0x8007A270`, and `0x8007A288`, followed by value formats through `0x8007A300`.
- The function restores RA at `0x8007A718`, restores the frame at `0x8007A740`, and returns at `0x8007A744`.

**Confirmed:** `NOW LOADING` and the listed stat/status text are emitted by the same containing function.  
**Inferred only:** the loading label belongs to a shared loading/status phase; the enclosing function's exact screen identity is not yet established.  
**Open:** the state-table/indirect-dispatch route that invokes `0x8007915C`, and the screen ownership of the remaining ten function groups. The known state-table entry `0x8007858C` must not be used to assume that the following function is state entry 8 without dispatch evidence.

No Resource 1, Resource 7, original glyph, font, atlas, EXE, translated string, or EPICA container was modified in this checkpoint.
