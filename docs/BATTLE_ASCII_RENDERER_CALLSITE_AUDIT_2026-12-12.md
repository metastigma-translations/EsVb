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


## Checkpoint 6: selection fields are record indices, not state numbers

### Executable address mapping used for this checkpoint

The original PS-X EXE header was read before disassembly: text destination is `0x80010000`, text size is `0x54000`, and the 0x800-byte PS-X EXE header precedes the loaded text. The file offset for a code VA is therefore `0x800 + (VA - 0x80010000)`. Resource 1 remains separately mapped at `0x8006BDB8`.

### Confirmed object allocation

The global pointer at `0x80066628` is written in the initialization path at `0x80017530`:
- `0x800175A4`–`0x800175B4`: request size `0x9B164`; call allocator `0x80013418` with descriptor/metadata pointer `0x80011174` in the delay slot.
- `0x800175B8`: move returned pointer to `a0`; `0x800175C0` sets `a1=0x9B164`.
- `0x800175C8`: call `0x800300F0`; this routine zero-fills the requested number of bytes and returns the original pointer.
- Delay slot `0x800175CC`: store the pointer into global `0x80066628`.

This establishes the source and initialization of the shared object used by Resource-1 functions in the renderer audit.

### The two fields represent selected-record indices

**Candidate/pending index — `object+0x178`:**
- In EXE routine `0x8001AF04`, `s0) is loaded from global `0x80066628`, and `s1) receives the return value of `0x80080F10`.
- At `0x8001B078`, the routine reads signed byte `s1+3` and compares it with the current `object+0x174`.
- On the changed-selection path, the same byte is read at `0x8001B0CC`, sign-extended at `0x8001B0D8`–`0x8001B0DC`, then written as a halfword to `object+0x178) at `0x8001B0E0`.
- The exact semantic label of the input structure's byte 3 remains open, but the code path makes it the candidate index stored in `+0x178`.

**Current/committed index — `object+0x174`:**
- In the EXE path beginning at `0x8001D4B8`, `s2) is the global object and `s0) begins at `object+0x1A2`.
- The routine scans at most 32 entries. For each entry it calculates `object + index*0x84` and inspects fields including offsets `0x1C6`, `0x1BE`, and `0x1C2`.
- On the selected-entry path, `0x8001D570` stores the chosen `s0) to `object+0x174`; `0x8001D574) immediately reads it and calls `0x80017C64` with that index. The delay slot at `0x8001D57C` stores the same chosen value back to `object+0x1A2`.

**Consumption and record stride:**
- Resource-1 function `0x8007915C` reads `object+0x174` and `object+0x178` at `0x80079194) and `0x80079198`. If they differ, it passes `object+0x178` as `a0` to `0x80017C64` at `0x800791B4`.
- In `0x80017C64`, the index is multiplied by `0x84` (`(index<<5)+index), then `<<2`); the resulting record base is used to read the pointer at object offset `0x1B8), then a field at `+0x10).
- Independent confirmation in Resource-1 function `0x8007C83C`: it reads `object+0x174` at `0x8007C88C` and `object+0x17A` at `0x8007C8A8`. Both values are independently multiplied by `0x84` and used to address two entries from the object array beginning at `+0x1A8).

**Confirmed:** `+0x174`, `+0x178`, and `+0x17A` are used as record indices into per-entry structures with stride `0x84` (132 bytes). `+0x174` is written by the selected-entry scan; `+0x178` is populated from the current input structure and used as a pending/candidate index by the update function. These are not screen-state numbers.  
**Inferred:** `+0x174` is the current selection and `+0x178` the newly requested selection; their exact UI labels and the record type still need confirmation.  
**Open:** identify the record structure semantics and trace the upstream owner of `0x80080F10`; map the true state/screen dispatcher separately.

No font, glyph, atlas, Resource 1/7, translated string, EXE, or EPICA payload was modified.


## Checkpoint 7: cursor cell record resolves to a unit-slot index

### Cell-address helper `0x80080F10`

Resource-1 helper `0x80080F10` is an accessor into the map-cell record array, not a state dispatcher:
- Reads signed halfword `object+0x18E` at `0x80080F1C`.
- Reads halfword `object+0x13BE` at `0x80080F20`.
- Multiplies these values, adds signed halfword `object+0x18C` at `0x80080F2C)–`0x80080F34`.
- Converts the resulting linear cell index to a byte offset of 10 bytes per cell, adds array base `object+0x469C`, and returns the pointer at `0x80080F44)–`0x80080F4C`.

Thus the calculated address is `object + 0x469C + ((object[0x18E] * object[0x13BE] + object[0x18C]) * 10)`. Interpreting the two halfwords as row/column and `+0x13BE` as row width is strongly supported by the linearization pattern, but their final field names are not yet proven from symbols.

### Meaning of byte 3

Two independent consumers establish that cell-record byte `+3` is a unit-slot index:
- EXE input handler `0x8001AF04` calls `0x80080F10` at `0x8001AF60`. It reads signed byte `cell+3` at `0x8001B078`, compares it to current selected-unit index `object+0x174`, and, on the changed-unit path, writes the sign-extended value to pending index `object+0x178` at `0x8001B0E0`. It separately tests `-1` at `0x8001B084` and avoids selecting an empty cell.
- Resource-1 routine `0x8007BEBC` calls the same accessor at `0x8007BEEC`, reads signed `cell+3` at `0x8007BEF8`, takes a no-unit branch for a negative value, and otherwise multiplies the value by `0x84` to address an entry in the shared unit array. It loads the per-unit pointer at entry offset `+0x1B8` and then reads the pointed-to record. This is the same 32-entry unit-record organization used by the selected-unit code.

The accessor is also used by Resource-1 routine `0x8007619C` at `0x800767C4` and `0x800768CC`; these callsites inspect other bytes in the same 10-byte cell record (`+0`, `+4`, `+5`) for cell rendering/status decisions.

### Important negative result: do not confuse other cell fields with byte 3

EXE routine `0x8001C950` iterates the cell array at a 10-byte stride and clears selected bytes using a base pointer of `object+0x46A1`. Its writes are to offsets relative to that shifted base (record bytes `+5`, `+7`, `+8`, `+9)); it does **not** write record byte `+3`. Likewise the map-neighbor routine `0x8001C688` writes cell metadata at bytes `+6` through `+9`. Neither is evidence for the producer of the occupant/unit index in byte `+3`.

**Confirmed:** `object+0x469C` is an array of 10-byte map-cell records; helper `0x80080F10` computes the cursor/current cell and returns its record pointer. Cell `+3` is a signed unit-slot index into the 32-entry, 132-byte-stride unit array; a negative value denotes no selectable unit. This value is used as the pending selection `object+0x178`, then reconciled with current selection `object+0x174`.  
**Open:** find the map/unit placement code that writes cell byte `+3`; identify the exact names/semantics of every other cell-record byte; confirm the semantic names for the row, column, and row-width fields.  
**Next:** trace the code that populates the 10-byte cell records during stage setup and the code that changes their occupant index after a unit moves. Keep this separate from the UI state/screen dispatch investigation.

No glyph, font, atlas, Resource 1/7, translated string, original EXE, or EPICA payload was modified.


## Checkpoint 8: map-cell occupancy initialization and placement writers

### The stage map template is loaded through the runtime LZSS path

The original stored Resource 16 is `resources/0016.bin`:
- Stored size: 49,357 bytes; SHA-256 `79100e32c8e317c65f467fa6e1212b0bcddda70871b4a2a1691b3808e6b6b8dd`.
- Runtime loader `0x800148FC` starts the decompressor through `0x80015388` and feeds the input to the bit/token decoder at `0x800153C8`; this is the LZSS-style window decoder (scratch window initialized at `0x1F800000)).
- Decoding the complete stored file with the existing research decoder consumes all 49,357 bytes and produces 57,132 bytes; decoded SHA-256 `a9deb4b595bba0b28c792d3a9b24e4d7c1b3a7cee1b15a830147973206f7dfcc`.
- Decoded header dwords at offsets `+8` and `+12` are `0x350E` and `0x2BD`. The stage loader at `0x80017D3C` uses these as word offset and word count for a copy to `object+0x4698): source `decoded + 0x350E*4 = decoded+0xD438`, length `0x2BD*4 = 0xAF4`.
- This copied block begins with dimensions `20 × 14`, followed by exactly 280 cell records of 10 bytes each (`4 + 20*14*10 = 2804`). In the decoded template all 280 cell-record byte-`+3` values are zero.

The current unpack manifest classifies Resource 16 as `raw` because its auto-classifier did not decode it. That is not how the game loads it: the executable's Resource-16 loader route enters the LZSS decoder above. Keep this as a tooling/classification discrepancy; no packer/manifest modification was made here.

### Stage setup overwrites the template occupancy field

EXE function `0x80019B7C` is called by setup routine `0x80029050`. It calls `0x80017530`, tests the stage/setup field at input structure `+0x38`, and both branches call `0x80083B88` followed by `0x8001A654`. One branch then calls `0x8001D48C`; the other calls `0x800951E0`, runs `0x8001A654`, and commits the selected unit through `0x80017C64`.

In `0x8001A654`:
1. It reads map width from `object+0x13BE` and height from `object+0x13C0`.
2. The nested loops visit every map cell. They compute `y*width+x`, multiply by the 10-byte cell stride, and store `0xFF` at `object + 0x469F + cellIndex*10` — exactly cell-record byte `+3`. Thus the template's zeroes in that byte are not used as final occupancy values.
3. It then loops over all 32 unit slots from `object+0x1A8`, stepping by `0x84` bytes. A slot passes the population predicate only when its byte at record `+0x1E` is less than 16.
4. For each passing slot it reads X from unit record `+0x30`, Y from `+0x31`, computes `y*width+x`, and writes the slot number (loop index 0–31) into that cell's byte `+3`.

**Confirmed:** after loading the map template, the game resets every cell's occupant byte to `-1` and rebuilds occupancy from qualifying unit records and their `(+0x30,+0x31)` coordinates. The zero byte in the original Resource-16 template is therefore only a pre-initialization value.  
**Not claimed:** the precise semantic name of unit-record byte `+0x1E); only the `<16` acceptance predicate is established.

### Later placement into an empty cell

Resource-1 helper `0x80094C14` has a direct caller at `0x8009353C`. The caller passes:
- `a0`: unit-slot ID;
- `a1`: base X from the placement/event record byte `+1`;
- `a2`: base Y from the same record byte `+2`.

The helper tests up to 85 candidate offsets, rejects cells outside the map dimensions, and accepts a candidate only if both cell byte `+3` and byte `+0` are `-1`. On success it sets unit-record byte `+0x1C6` to 16, writes unit coordinates to `+0x1D8/+0x1D9`, and writes the unit-slot ID to the chosen map cell's byte `+3` (store at `0x80094CEC`).

A separate movement/update path at `0x80093750` also calculates a cell from the unit's coordinates and writes the active slot ID into cell byte `+3` at `0x800937A4). The reset/repopulation path and later movement/placement path are therefore distinct writers of the same occupant-index byte.

### Result and next

The previously open writer question for map-cell byte `+3` is closed:
- Stage initialization writer: `0x8001A654` (clear all to `-1`, then populate from the 32 unit records).
- Empty-cell placement writer: `0x80094C14` (85-cell candidate search, with unit coords and record flag updates).
- Movement/update writer: `0x800937A4` (writes the moving unit slot to the computed target cell).

Next, map the byte-`+0` availability predicate and identify which state/action routes enter the placement/movement helpers. Separately continue the state/screen ownership mapping for the 11 ASCII-renderer owner functions. Do not edit the manifest or decoder merely because Resource 16's current auto-classification says `raw`; first audit every resource using this runtime loader family.

No original game file, Resource 1/7/16, EXE, translated string, font, glyph, atlas, or EPICA container was modified.


## Checkpoint 9: stage occupancy population is tied to the setup routine

The stage/setup call chain is now established:
- Main setup routine `0x80029050` calls `0x80019B7C`.
- `0x80019B7C` first calls `0x80017530`, then branches on its input structure field `+0x38`.
- Both branches call `0x80083B88` and then call `0x8001A654`.
- In the zero-`+0x38` branch, `0x8001D48C` follows occupancy reconstruction. In the nonzero branch, `0x800951E0` precedes `0x8001A654), after which the current selected-unit index is passed to `0x80017C64`.

This confirms that `0x8001A654` is part of the stage/setup path, rather than a helper called only by a later cursor or movement event.

### Additional data observation: cell byte +0

In the decoded Resource-16 20×14 map template, cell byte `+0` has the following distribution: `0xFF: 90`, `0x00: 118`, `0x08: 56`, `0x04: 16`. Placement helper `0x80094C14` only accepts a candidate when both byte `+0` and byte `+3` are `-1`. The placement gate therefore filters by two independent conditions: occupancy is empty (`+3 == -1)) and the cell's first byte is the `-1` sentinel. This is strong evidence that byte `+0` is an additional placement-eligibility marker, but its exact semantics (terrain, spawn mask, or another cell property) remain unassigned.

No new semantic labels are inferred for the `+0` byte or unit-record `+0x1E` predicate. All prior technical conclusions remain as stated in Checkpoint 8.
