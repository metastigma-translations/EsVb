# Resource 120 message-block evidence — 2026-12-13

## Confirmed source identity

The source was re-extracted from the Library copy of `Epica Stella (Japan).zip` (108,967,751 bytes). Its extracted files were independently hash-checked:

- `EPICA.BIN`: 46,120,960 bytes; SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- `SLPS_014.65`: 346,112 bytes; SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.

The EPICA directory consists of 8-byte little-endian pairs `(offset,size)`. For resource ID 120, the entry is at directory offset `0x3C0` and contains:

- payload offset: `0x4B9000`;
- stored size: `0x586` = 1,414 bytes;
- SHA-256 of the exact 1,414-byte payload: `e9e2b0105e6580b24b5a543668489c0b814ba86c484cff42880757642dfcaae0`.

This also agrees with the repository extractor's directory parser (`tools/epica/epica_tool.py::EpicaContainer`, `struct.unpack_from("<II", ...)`). ID120 has no outer LZSS preset in `BUILTIN_SPECS`, so the outer unpacker preserves its stored payload byte-for-byte. This is only an outer-container classification; it does not assert that the resource has no internal command/event structure.

## Confirmed event-bank layout and first records

The parser source `jp_text_tool.py::parse_event_be16_bank()` was inspected and applied read-only to the exact original ID120 payload. It checks the header marker, pointer-table bounds, monotonic relative offsets, record bounds, three-byte per-block prefixes, NUL-terminated CP932 text, and retains malformed records as locked raw blocks.

For original ID120, the raw bytes and parser output agree:

- Header bytes: `00 04 00 E6`.
- BE16 header marker: `0x0004`.
- Pointer-table base: resource-relative `0x00E6`.
- BE16 table-size word at `+0xE6`: `0x0080` = 128 bytes.
- Pointer count: 64 BE16 entries at `+0xE8..+0x167`; values are relative to the pointer-table base and nondecreasing. Equal trailing values `0x049F` represent empty records.
- Record area begins at `+0x166` (table base `0xE6` + relative offset `0x80`).
- Parsed block totals: 20 editable CP932 blocks, 42 empty blocks, 2 locked anomalies. The locked blocks are index 9 (`+0x33A..+0x35F), unterminated) and index 63 (`+0x585..+0x586), one-byte NUL anomaly.
- A no-op call to `build_event_be16_bank()` followed by the same parser returns the complete original 1,414-byte resource **byte-for-byte identical**. This confirms that the event-bank model accounts for the complete ID120 byte layout without altering it.

First records (all offsets resource-relative):

| Block | Range | 3-byte prefix | CP932 text |
|---:|---:|---|---|
| 0 | `0x166..0x17E` | `01 01 01` | `ランディ\\r\\n「やめろ！` |
| 1 | `0x17E..0x1A2` | `00 01 01` | `帝国兵１\\r\\n「ようやく出て来たか。` |
| 2 | `0x1A2..0x1DE` | `00 00 01` | `帝国兵２\\r\\n「この村に想機は\\r\\n　この２機しか無いようです。` |
| 3 | `0x1DE..0x20C` | `00 01 01` | `帝国兵１\\r\\n「そうか、あれが目的の奴らだな。` |

**Correction to the previous observation:** the CP932 bytes at resource-relative `+0x1B1` are not the start of the first message or even the start of block 2. Block 2 begins at `+0x1A2`; its three-byte prefix occupies `+0x1A2..+0x1A4`, and its text begins at `+0x1A5`. The string fragment at `+0x1B1` starts after the speaker and opening quote (`帝国兵２\\r\\n「`). The earlier offset and 44-byte substring measurement remain correct; only the label “first message” is withdrawn.

## Evidence boundary

**Confirmed:** ID120's exact EPICA range, stored size/hash, first message offset, exact 44-byte payload, NUL terminator, and CP932 decoding.

**Not established yet:** the meaning of the binary region before `+0x1B1`; whether `00 00 01 01` is a terminator, command, speaker change, delay, or other event; the complete message list; which runtime function submits these bytes to a renderer; and the X/pen-advance operation used for this particular combat message.

Do not infer the renderer from its Japanese dialogue content or from the visual context. Next action: map the ID120 preamble/offsets and inter-string control bytes against the exact payload, then trace the executable/overlay consumer and locate the instruction that advances the text pen. This remains analysis-only.

No EXE, EPICA, translation, font, glyph BMP, atlas, or metrics CSV was modified.

## 2026-12-13 confirmed EXE fact — generic CP932 text parser and glyph-helper calls

Original PS-X EXE SHA-256: `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.

Static MIPS disassembly confirms a generic CP932 text-processing routine at VA `0x8001F1CC`:

- Entry `0x8001F1CC` saves input pointer from `a0` in `s0` and context pointer from `a1` in `s1`; it reads successive bytes from the NUL-terminated input string.
- It recognizes CP932 lead-byte ranges `0x80–0x9F` and `0xE0–0xEF` at `0x8001F22C–0x8001F240`, consumes the following byte at `0x8001F244), and calls helper `0x8001EDF4` at `0x8001F294` for the two-byte path.
- Its single-byte path maps the character through a table rooted at `0x8005A8C9` (`0x8001F2E8–0x8001F2FC`) and calls the same helper `0x8001EDF4` at `0x8001F300`.
- ASCII space (`0x20`) is dispatched separately at `0x8001F310–0x8001F378`; line feed (`0x0A`) is dispatched separately at `0x8001F328–0x8001F364`. It does not send those control bytes through the ordinary glyph lookup branch.
- The parse loop repeats at `0x8001F9FC–0x8001FA08` and exits when the next byte is NUL.

Direct callsites in the base executable:
- `0x800200EC → 0x8001F1CC` (delay slot stores caller state field at `+0x14`);
- `0x8002048C → 0x8001F1CC` (delay slot stores a halfword at `+0x98`).

**Evidence limit:** this proves the base executable has a shared CP932 text parser that resolves ordinary characters through `0x8001EDF4` and handles space/newline separately. It does not yet prove that Resource 120's event-bank strings are passed to either caller; neither caller has been connected to the ID120 loader or record selection. Do not assign ID120 to this renderer until the source-pointer path is traced. The exact X-advance instruction for the ordinary character path also remains to be isolated.

No resource, EXE, translation string, BMP, font metrics or atlas was changed by this analysis.

## 2026-12-13 confirmed helper — 0x8001FE3C is a 12-pixel line-wrap guard, not glyph advance

Static disassembly of original PS-X EXE confirms the helper at `0x8001FE3C` receives the text context in `a0` and checks the current pen against the right boundary:

- `0x8001FE40`: reads signed halfword `context+0x26` as the right-boundary/limit field.
- If the field is zero, it returns without changing the context.
- `0x8001FE50–0x8001FE5C`: reads current X from `context+0x18`, adds `0x0C` (12 pixels), and compares that value with the limit.
- If the next full 12-pixel draw cell would exceed the limit, `0x8001FE68–0x8001FE7C` adds `context+0x28` to Y (`context+0x1A`) and resets X to `context+0x24` (left margin).
- Otherwise it returns without changing X/Y.

The CP932 parser calls this helper only from its ASCII-space branch at `0x8001F37C`; the delay slot at `0x8001F380` has already stored the updated X. That branch adds 10 to current X at `0x8001F374` before invoking the wrap guard.

**Evidence boundary:** `0x8001FE3C` determines whether to wrap based on a 12-pixel full cell. It is not the normal-glyph advance source. The observed 10-pixel increment in the space branch is a separate, explicitly confirmed spacing operation for this parser. The ordinary-glyph X increment after `0x8001EDF4` remains to be isolated. Resource 120 is not yet linked to this parser.

No binary, resource, metrics, glyph art, or translation was changed.

## 2026-12-13 confirmed operation — ID5 ordinary-glyph X advance is a metric-table lookup plus descriptor bias

The original PS-X EXE glyph routine at `0x8001EDF4` contains the actual pen-X update. The instruction path is independent of the line-wrap helper `0x8001FE3C`:

1. The glyph lookup/index is in `$11`; the active font descriptor pointer is in `$13`; the text context pointer is in `$6`.
2. The normal proportional-metric branch checks the lookup against the configured threshold:
   - `0x8001F024` checks `lookup < 0x2F0` (752), as an upper safety bound.
   - `0x8001F02C` is the lower threshold instruction. In the unmodified original EXE it is `slti $2,$11,0x118` (280); the existing patcher changes only this immediate to `0x2F0` so lookups 0–751 use metrics.
   - If the lookup is below the lower threshold, `0x8001F040–0x8001F04C` loads one unsigned-byte metric from `byte[*(font_descriptor+8) + lookup]` into `$10`.
   - If it is not below the lower threshold, or is outside the upper limit, the original code uses fallback advance 12 at `0x8001F038`.
3. `0x8001F078` loads the signed per-text-object bias from `context+0x2A`; `0x8001F080` adds it to the glyph metric; `0x8001F084` adds that result to the current pen X from `context+0x18`; `0x8001F08C` stores the new X.
4. If right-boundary field `context+0x26` is active, the following code checks the full 12-pixel draw cell and performs a line wrap if necessary. That check does not replace the calculated metric advance.

Thus the normal branch's pen update is:

`new_X = old_X + advance_table[lookup] + context_bias_0x2A`

The advance table pointer comes from the active font descriptor at `+0x08); for the extended ID5 resource the tracked build places the 752-byte table at ID5 offset `0xD418`. The current EXE patch raises the metric lookup threshold from 280 to 752; it does not change any value in the user metrics CSV at runtime by itself.

**Important boundary:** this confirms how the ID5 text renderer advances ordinary glyphs. It still does not prove that Resource 120 is submitted to this path. The Resource-120 event-bank block-selection/dataflow chain remains open. Do not use this discovery to claim the combat-message spacing bug is solved until that edge is confirmed.

Source: exact original executable SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`; instructions `0x8001F024`, `0x8001F02C`, `0x8001F038`, `0x8001F040–0x8001F04C`, and `0x8001F078–0x8001F08C`.

## 2026-12-13 confirmed runtime edge — stage/data selector table loads raw resources 120–175

Original PS-X EXE SHA-256: `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.

### Table and selection calculation

- A fixed table begins at base-EXE VA `0x80057DAC` (file offset `0x485AC`).
- The routine `0x80017D3C` gets the active state pointer from global `0x80066628` into `$s7`.
- At `0x80017D7C` it reads a pointer from `state+0x1380`; at `0x80017D98` it reads the first word through that pointer as the selected table index.
- Instructions `0x80017DA0–0x80017DB8` calculate `$s19 = 0x80057DAC + index*0x1C` (the `index*28` record stride).
- Directly re-read the complete table in the original executable: it contains **56 records**, stride `0x1C`. In every record, the halfword at `+0x0A` is exactly the consecutive resource ID `120 + record_index`, covering IDs **120 through 175** with no gaps or exceptions.

### Raw-loader callsite for the selected row

- `0x80017EF0–0x80017EF4` materialize destination offset `0x963B4`.
- `0x80017EF8` loads the selected record's halfword at `$s19+0x0A` into `$a0`.
- `0x80017EFC` calls raw resource loader `0x8001479C`.
- Delay slot `0x80017F00` sets `$a1 = state + 0x963B4`.
- Therefore, when the selected index is 0, the loader call is concretely `0x8001479C(resource_id=120, destination=state+0x963B4)`. For selected indices 1–55, the same code loads resource IDs 121–175 respectively.

This is a proved runtime link from the stage/data selector table to the raw EPICA resource loader for ID120. It is not inferred from the message bytes or the parser's resource classification.

### Evidence boundary / next

**Confirmed:** table VA/file offset, 56-record count and 0x1C stride, field +0x0A values 120–175, selected-index calculation, raw-loader call, destination address, and the index-0 → ID120 mapping.

**Open:** which upstream stage/script selection writes the index at `*(state+0x1380)`; what loader continuation interprets the 1,414-byte buffer at `state+0x963B4`; whether/how a selected event block's CP932 pointer reaches `0x8001F1CC`; and the actual event-message draw path. This checkpoint does not yet prove the selected table row for the user's reported combat scene or that ID120 uses the ID5 parser.

Next: trace writers/readers of the selected-index pointer/value at `state+0x1380`, then follow the newly loaded buffer at `state+0x963B4` through the same stage routine and any downstream interpreter. Keep message selection, event-prefix bytes, and renderer advance as separate questions.

No executable, EPICA, text, glyph, atlas, BMP, metrics or translation data changed.

## 2026-12-13 confirmed Resource-1 consumer — event-block pointer resolution from loaded ID120 buffer

The Resource-1 overlay contains a runtime reader for the exact destination populated by the base-EXE loader call at `0x80017EFC`.

### Shared buffer address

The base-EXE call builds `a1 = state + 0x963B4` in the delay slot at `0x80017F00` and requests the row's resource ID from `u16[row+0x0A]`. For row index 0, that ID is 120.

### Resource-1 helper at 0x8009430C

Original Resource-1 overlay instructions:

- `0x8009430C`: forms the same constant offset `0x963B4`.
- `0x80094318`: loads the global state pointer from `0x80066628`.
- `0x8009433C`: adds the offset, giving `data_base = state + 0x963B4`.
- `0x80094340–0x80094360`: reads the BE16 table-base word from `data_base+2` and byte-swaps/sign-extends it.
- `0x80094364–0x80094368`: adds the selected low-byte block index times two to the table base and reads its BE16 relative block offset.
- `0x80094380–0x80094398`: byte-swaps/sign-extends that BE16 value and computes the resulting block pointer from the same table-base-relative address.
- `0x800943A0`: calls helper `0x800205A8` with the selected block-derived values; its full text-processing semantics are not assigned here.
- `0x800943B8–0x800943C0`: reads the first byte of the resolved block and passes it to Resource-1 routine `0x800775CC`.
- `0x800943C8`: reads the second byte of the resolved block.
- `0x800943F4`: reads the third byte of the resolved block.

This is a runtime consumer of the Resource-120 event-bank layout: the overlay does not merely receive the resource ID; it dereferences the loaded buffer, uses the header's BE16 base and the indexed BE16 block offset, and reads all three prefix bytes from the selected block.

### Scope correction / remaining unknowns

**Confirmed:** Resource-120 raw-load destination `state+0x963B4` is read by Resource-1 helper `0x8009430C`; the helper resolves a BE16 block offset using the table-base field and reads bytes 0, 1, and 2 at that block.

**Not yet confirmed:** whether the caller's block index is the CP932 dumper's pointer slot index without any transformation; exact semantics of the 3-byte prefix; whether `0x800205A8` receives the text pointer at block+3 or a descriptor derived from it; the downstream draw path and X-advance routine.

Next: disassemble `0x800205A8`, `0x800775CC`, and the caller(s) of `0x8009430C`; prove how block+3 is passed into the text processor and which renderer handles it.

No binary, resource, translation, font, glyph BMP, atlas, or metrics CSV changed.


## 2026-12-13 confirmed end-to-end event text path — ID120 block text reaches CP932/ID5 parser

### Correction to previous entry-point label

The earlier wording that called 0x8009430C a separate helper entry is corrected. The function entry is 0x800942F8; 0x8009430C is an instruction inside its prologue/body (ori $7,$7,0x963B4). The resolver code and dataflow recorded below remain valid; only the function boundary label is corrected.

### Event script dispatcher to event block

- Resource-1 function 0x80092E5C reads the current event-command byte from state+0x122C, stores the sign-extended value at interpreter-state +0x4, and dispatches values 0–40 via the 41-entry handler table at resource-1 VA 0x8006C46C (resource-relative offset 0x6B4).
- The table entries were read directly from the original Resource-1 payload. Entry 3 points to 0x80092FAC; entry 4 points to 0x80093030.
- Handler entry 3 (0x80092FAC) and handler entry 4 (0x80093030) each parse an event command's actor/unit selector and then call 0x800942F8:
  - Handler 3: jal 0x800942F8 at 0x80093008; delay-slot move a0,s0; a1 was loaded from command byte +1 at 0x80093000; signed a2 from command byte +2 at 0x80093004.
  - Handler 4: jal 0x800942F8 at 0x80093080; delay-slot move a0,s0; a1 from command byte +1 at 0x80093078; signed a2 from command byte +2 at 0x8009307C.
- Resolver 0x800942F8 reads the loaded Resource-120-family buffer rooted at state+0x963B4, resolves the BE16 block-table base and selected BE16 relative block offset, and computes block+3 as the CP932 text pointer.
- It stores that pointer into per-event state slot state + slot_index*24 + 0x14AC at 0x800943A4 (the sw s21,0x14AC(s20) delay slot, with s21=block+3).
- 0x800943A0 calls 0x800205A8 to initialize/update the descriptor associated with that slot. It then processes the 3 opaque prefix bytes for graphics/state metadata; no semantic meaning is assigned to those prefix bytes here.

### Stored CP932 text pointer to parser invocation

- Resource-1 routine 0x80093E5C computes a0 = state + slot_index*24 + 0x14AC and calls base-EXE function 0x800201D4 at 0x80093E60 (delay slot 0x80093E64 supplies the slot pointer).
- In 0x800201D4, s0=a0; it obtains the text context pointer from word[s0+4] into s18, uses the selected slot data at word[s0+0], and builds a temporary normalized text byte buffer while preserving CP932 double-byte sequences and selected single-byte/control cases.
- At 0x80020480, it sets a0=sp+0x10; at 0x80020488, it sets a1=s18; 0x8002048C calls the generic CP932 parser 0x8001F1CC. The delay slot writes lh s0+8 into context-associated slot field +0x98.
- 0x8001F1CC is the previously traced glyph parser: ordinary characters call 0x8001EDF4; ASCII space and LF use separate paths. The ordinary-glyph X update within 0x8001EDF4 is new_X = old_X + advance_table[lookup] + context_bias_0x2A.
- The normal per-event text render/update loop therefore uses the ID5/CP932 glyph path for the string pointer selected from the ID120–175 event-bank. This distinguishes it from the separate Resource-7 fixed-six-pixel ASCII HUD renderer at 0x80081060.

### Evidence boundary / next

**Confirmed end-to-end static dataflow:** event command → event-bank resolver 0x800942F8 → selected block+3 CP932 pointer → per-slot state +0x14AC → 0x800201D4 → 0x8001F1CC → ordinary glyph helper 0x8001EDF4.

**Still open:** the exact runtime initialization/value of this text context's +0x2A bias; whether it is zero, one, or otherwise for the combat-message path; its context-specific line width and wrap settings; and which actual scene selects resource ID120/index 0 in the 56-row table. No emulator capture was used, so this is static source proof of the route, not a visual reproduction of the reported symptom.

Next: trace how word[slot+4] obtains its text context pointer, how that context's +0x2A field is initialized, and whether any later writer modifies it before the parser call. Analyze only.

No game binary, EPICA payload, text bank, translations, font BMP, glyph map, atlas, or user metrics CSV was modified.

## 2026-12-13 confirmed text-context ownership — both event slots share state+0x142C

Resource-1 setup function begins at `0x800927B8` and uses the state pointer loaded from global `0x80066628` into `$s17`.

- At `0x800927F8`, it forms slot 0 at `state+0x14AC`.
- At `0x800927FC`, it forms the render-context descriptor at `state+0x142C).
- `0x80092810` stores the slot owner/descriptor pointer at slot0+0.
- The delay slot of `jal 0x8001FE88` at `0x80092818` writes the context pointer to slot0+4.
- The second event slot is formed at `0x80092878` as `state+0x14C4`.
- `0x80092898` stores the same owner pointer in slot1+0.
- The delay slot at `0x800928A0` writes the same `$s0=state+0x142C` pointer to slot1+4.

Thus both event slots (24-byte stride) share one render context descriptor. The setup separately initializes the descriptor's X at +0x18 to 0 and Y at +0x1A (slot0 to 0x13, slot1 update later to 0xB4) before initializing their associated drawing records. The slot-specific text pointer remains at slot+0; the shared context pointer is at slot+4.

This directly proves that the CP932 event string pointer stored by resolver `0x800942F8` in one of these slots is consumed with the common descriptor `state+0x142C`, not an unrelated font/UI context.

**Still open:** the exact effective contents of descriptor `state+0x1456` (= context+0x2A) at the moment of each parser call, including any later writes after the two initializers `0x80017940 → 0x8001942C` and `0x800188EC → 0x8001942C`. The current tracked EXE patch changes the initializer's original zero store at `0x800194B0` to store the already loaded value 1, but the post-initialization write scan is still in progress.

No game binary, resource, text, glyph, atlas, BMP, metrics or translation data changed.

## 2026-12-13 confirmed later writer — glyph-bias field is copied from state+0x14D4

The prior checkpoint established that the shared event text context is `state+0x142C`; the glyph bias field is therefore `state+0x1456` (`context+0x2A`).

A Resource-1 overlay code path later writes this exact field:

- `0x8006F93C`: `lhu $6,0x14D4($17)` (unsigned halfword load from the state block).
- `0x8006FA04`: `sh $6,0x1456($17)` (store the loaded halfword into the shared text context's +0x2A bias).
- No instruction between these two addresses writes register `$6`; the value used by the store is the halfword previously read from `state+0x14D4`.
- The store is reached through the common continuation at `0x8006F92C). The conditional branch at `0x8006F848` may skip the preceding transform loop and jump directly to that continuation, but it does not skip the read at `0x8006F93C` or the store at `0x8006FA04`.

**Confirmed conclusion:** the later effective glyph-bias candidate is copied from `state+0x14D4`; it is not intrinsically fixed at 1 by the earlier `0x8001942C` initializer. The earlier initializer sets the initial context field, but this Resource-1 routine can overwrite it with the current state halfword.

**Open:** who writes `state+0x14D4`, whether its value is 0/1/other for the event-message path, and when this Resource-1 calculation runs relative to `0x800201D4 → 0x8001F1CC`. Do not claim the effective combat-message bias is known yet.

No game/resource/font/translation files changed.

## 2026-12-13 correction — 0x8006FA04 is NOT a writer to the shared event text context

The immediately preceding checkpoint incorrectly identified Resource-1 store `0x8006FA04` as a later write to the event text context field `state+0x142C+0x2A = state+0x1456`. That identification is **withdrawn**.

The Resource-1 function containing `0x8006FA04` begins at `0x8006F53C`. Its prologue/dataflow establishes a different base for register `$17`:

- `0x8006F54C–0x8006F55C` computes `index*0x23E0` from input `$a0` (saved in `$fp`).
- `0x8006F564` loads `$s20 = *(0x80098398)`.
- `0x8006F568` adds per-record base offset `0x288`.
- `0x8006F590` sets `$s17 = $s20 + 0x288 + index*0x23E0`.

By contrast, event text setup function `0x800927B8` gets its state base from global pointer slot `0x80066628` and stores the shared text context pointer as `state+0x142C`. The two register bases are not shown to be the same object. Therefore the matching numeric offset `+0x1456` is only an offset collision between distinct structures; it is not proof of aliasing.

**What remains confirmed:** within the separate indexed Resource-1 object at `$s17`, instruction `0x8006F93C` loads `u16[$s17+0x14D4]` into `$6`, and `0x8006FA04` stores it to `[$s17+0x1456]`. The same function later calculates and writes `[$s17+0x14D4]` at `0x80070A3C). This is an object-geometry/state calculation; its semantic field names remain unassigned.

**Withdrawn conclusion:** no later overwrite of the event text context's `+0x2A` bias has been established from `0x8006FA04`. The effective bias for event messages is still open; the known setup initializer `0x8001942C` stores its prepared `$a2` value to the event context's `+0x2A`, but a separate alias-aware writer scan is still required.

Next: perform that writer scan against the actual event-context pointer `state+0x142C` (or its pointer aliases), not merely against other structures which also use offset `+0x1456`. No code/game/font data changed.

## 2026-12-13 event-context writer scan — direct lifecycle paths and indirect callback boundary

The event context address is `CTX = *(0x80066628) + 0x142C`; its glyph-bias halfword is `CTX+0x2A`.

### Confirmed lifecycle callsites that receive CTX

- `0x80017880` calls `0x8001E5F0` with `a0=CTX` in the delay slot at `0x80017884`. The callee only reads context pointers at +0x30, +0x34, +0x38 and +0x3C and passes those allocations to the deallocator `0x800134F8`. It performs no direct store to CTX+0x2A.
- `0x80017940` and `0x800188EC` call the initializer `0x8001942C` with `a0=CTX`. This remains the confirmed direct writer to the bias field in the event-context lifecycle. With the current EXE patch, its store at `0x800194B0` is `sh $a2,0x2A($a0)`, and `$a2` was set to 1 at `0x80019474`.
- Those setup paths subsequently call `0x800193C0` with `a0=CTX`. The routine forms the same CTX pointer from `*(0x80066628)+0x142C` and directly resets X/Y and associated per-layer fields; the disassembly has no store to CTX+0x2A.
- `0x80019D28` passes `a1=CTX` to `0x8001E880` (delay slot `0x80019D2C` adjusts a0 from the active descriptor). The callee reads CTX's pointer fields +0x30/+0x34/+0x38/+0x3C and updates/iterates the referenced child-record arrays. It has no direct store to CTX+0x2A.
- Inside `0x8001E880`, however, the code checks each child record's function pointer at record+0x38 and can call it indirectly at `0x8001EA90` with record+0x3C as a0. The callback identity is runtime data and has not yet been resolved. This is the remaining indirect path to inspect before claiming that no later write to CTX+0x2A is possible.

### Writer-scan conclusion at this checkpoint

**Confirmed:** the direct lifecycle paths we traced contain one direct CTX+0x2A initializer (0x8001942C), one destructor (0x8001E5F0) that only releases allocated buffers, a position resetter (0x800193C0) that does not write +0x2A, and a descriptor refresh routine (0x8001E880) with no direct +0x2A store.

**Open:** identify the nonzero per-child callbacks reachable from `0x8001E880 → jalr 0x8001EA90` and verify whether any can write CTX+0x2A. Until then, the current patched initializer's value 1 is the only confirmed direct value, but an indirect later write is not excluded.

No executable or game resource was changed in this analysis.

## 2026-12-13 confirmed indirect callback registration on the shared event text context

The writer scan found that Resource-1 function `0x8007F4EC` registers a nonzero callback in the child-record array owned by the shared event text context.

### Exact context setup

- `0x8007F4F8`: loads global state pointer `state = *(0x80066628)` into `$s22`.
- `0x8007F528`: forms `CTX = state + 0x142C` in `$t4`.
- `0x8007F54C`: calls `0x8001FE88` to initialize a child record on CTX, with a0=0x64 and a1=CTX.
- `0x8007F558`: forms callback address `0x8008F40C` in a0.
- `0x8007F55C`: sets callback user-data argument a1=`$s20=0`.
- `0x8007F564`: places the returned child-record index into a2 (after sign-extension at the delay slot `0x8007F570)).
- `0x8007F568`: reloads CTX into a3.
- `0x8007F56C`: calls base-EXE helper `0x800206C0`.
- Setter `0x800206C0` computes `child_record = word[CTX+0x38] + child_index*0x40`, stores callback pointer at `child_record+0x38` and user data at `child_record+0x3C`.

Therefore the shared event context created from `*(0x80066628)+0x142C` owns at least one child record with callback pointer `0x8008F40C` and user data 0. This is a confirmed, nonzero indirect callback reachable from the `0x80019D28 → 0x8001E880 → jalr` callback-dispatch path.

### Evidence boundary

**Confirmed:** callback registration is performed against the same global event text CTX, by direct Resource-1 code; target pointer and callback data are both proven from call-site setup.

**Open:** `0x8008F40C` is a continuation address inside a larger Resource-1 routine, not yet established as a standalone C-style function boundary. Its execution contract through `0x8001E880` and its downstream calls/writes remain to be traced. No claim is made that it writes CTX+0x2A. Also unresolved are the other four direct setter callsites and whether their context pointers alias the event CTX.

Next: trace the callback target from `0x8008F40C` through its full control-flow region; identify the caller-preserved register contract at the `jalr` site in `0x8001E880`; and audit each call/store reached before callback return for CTX+0x2A or X writes.

No game binary, resource, text, translation, font, glyph BMP, atlas or metrics data changed.

## 2026-12-13 callback target inspection — registered event-CTX continuation does not directly write glyph bias

Callback `0x8008F40C` is confirmed registered on the shared event CTX by Resource-1 function `0x8007F4EC` (see previous section). The target is an internal continuation label in a larger Resource-1 event/state routine, so this finding is deliberately limited to the inspected branch rather than treating it as a standalone function.

### Callback-dispatch calling contract

The base-EXE refresh loop `0x8001E880` loads callback from child-record +0x38 and user data from +0x3C, then executes `jalr callback` at `0x8001EA90`. For this registration, a0 = 0. The callback target also depends on callee-saved state carried through the outer call; its control-flow context is not equivalent to a normal one-argument C function.

### Inspected target path

- At `0x8008F40C`, execution continues a unit-array scan which indexes 32 entries rooted at `state+0x1A8`, stride `0x84`.
- The scan tests each record's byte at +0x1E and, on the alternate branch, follows a pointer at record+0x10 to inspect its first byte. It then rejoins the state checks beginning at `0x8008F41C`.
- Direct calls from the inspected continuation path target `0x80087518). That helper scans the same 32-entry unit array and returns a matching index (or -1); it contains no stores.
- The state updates visible in this callback continuation write flag bits at global `state+0x1258` (for example `0x8008F4A4`, `0x8008F524`, `0x8008F5C8`, and corresponding later cases). The block does not form `CTX = state+0x142C`, does not use a pointer to CTX, and contains no direct store to `CTX+0x2A`.
- In the disassembled continuation from `0x8008F40C` through the immediately subsequent command-state cases, the only direct JAL target is the unit-selection helper `0x80087518`; no call from this branch directly enters the text-context initializer, glyph parser, or a setter for context fields.

### Result boundary

**Confirmed for this callback branch:** it scans unit records and updates global state flag bits; its direct helper is a read-only unit-index lookup. No direct CTX+0x2A write is present in the inspected branch.

**Not proven:** that every path reachable from the continuation has now been exhaustively bounded; other child callbacks (if any) on the same CTX; or that no helper with opaque side effects exists beyond the inspected branch. Therefore this is not yet a global proof that the effective glyph bias cannot be changed after initialization.

Next: finish callback continuation bounds and list every child callback attached to the event CTX; then trace event context state across the render call to establish the value actually read at `0x8001F078`. No source/game/font files changed.

## 2026-12-13 additional confirmed child callbacks on the same global event CTX

A wider scan of every direct Resource-1 call to base-EXE callback setter 0x800206C0 finds additional registrations which explicitly pass the same global CTX = *(0x80066628)+0x142C. The earlier callback-only conclusion for 0x8008F40C was incomplete.

### Confirmed shared-CTX registrations

1. **Resource-1 callsite 0x800786BC**
   - State pointer was loaded from global 0x80066628 into $s23 at 0x800785B4.
   - At 0x8007868C, $fp = $s23+0x142C = CTX.
   - Child initializer 0x8001FE88 is called at 0x80078698 with a1=CTX and a0=0x40; delay slot stores the same type halfword to CTX+0x16.
   - Callback target is built as 0x80087B68 at 0x800786A0–0x800786A4.
   - User data a1 is the stack buffer pointer sp+0xD18 at 0x800786A8.
   - Child index is copied into a2 at 0x800786B0–0x800786B8; a3=CTX in the delay slot at 0x800786C0.
   - Setter call: 0x800786BC → 0x800206C0.

2. **Resource-1 callsite 0x8007DD8C**
   - Function prologue loaded global state into $s20 at 0x8007DCAC.
   - At 0x8007DCE8 (delay slot of the initial conditional branch), $s21=$s20+0x142C=CTX.
   - Child initializer 0x8001FE88 at 0x8007DD6C uses a1=CTX; the delay slot writes child type 0x64 to CTX+0x16.
   - Callback target is built as 0x8008D69C at 0x8007DD74–0x8007DD78.
   - User data a1=0 at 0x8007DD7C.
   - Child index becomes a2 at 0x8007DD84–0x8007DD88; a3=CTX in the delay slot at 0x8007DD90.
   - Setter call: 0x8007DD8C → 0x800206C0.

3. **Resource-1 callsite 0x8007EB88**
   - The function's global state pointer is in $s20; at 0x8007EB48, $s21=$s20+0x142C=CTX.
   - Child initializer 0x8001FE88 at 0x8007EB68 uses a1=CTX; delay slot writes child type 0x64 to CTX+0x16.
   - Callback target is 0x8008D69C at 0x8007EB70–0x8007EB74.
   - User data a1=0 at 0x8007EB78.
   - Child index becomes a2 at 0x8007EB80–0x8007EB84; a3=CTX in delay slot 0x8007EB8C.
   - Setter call: 0x8007EB88 → 0x800206C0.

4. **Previously confirmed callsite 0x8007F56C**
   - Installs callback 0x8008F40C on global CTX with user data 0 (full evidence in the earlier callback subsection).

The setter 0x800206C0 stores function pointer at child-record +0x38 and user data at +0x3C in the 0x40-stride child array rooted at CTX+0x38. Therefore the three callsites above and the previous 0x8007F56C registration are all explicitly attached to the same event text context.

### Important remaining scope

- Callback target 0x80087B68 receives a stack-buffer pointer as user data. Its body and lifetime need tracing.
- Callback target 0x8008D69C is registered twice with user data zero. Its body needs tracing.
- The separate callsite 0x80077284 also calls 0x800206C0, but its context is formed from $s17+0x142C; the available excerpt has not yet proved that $s17 is the global state pointer. Do not include it in the confirmed shared-CTX set until that is proven.
- The effective event-text glyph bias remains open until all callbacks on this CTX have been traced sufficiently to bound their writes.

Next: inspect callback continuations 0x8008D69C and 0x80087B68, including indirect descendants and user-data lifetime; then prove whether they can alter CTX+0x2A. No binary/font/resource data changed.

## 2026-12-13 confirmed callback → event-update → slot-setup route; no bias-reset inference

The callback target `0x8008D69C` (registered twice on shared CTX by `0x8007DD8C` and `0x8007EB88`) has two confirmed paths into the event-update routine:

- `0x8008D8C8`: `jal 0x800926C8`; delay slot sets `a0=1`.
- `0x8008DB28`: `jal 0x800926C8`; `a0) is the result prepared in the immediately preceding branch path (the value in `$4` is sign-extended at `0x8008DB18`).

Function `0x800926C8`:
- Receives its selector in `a0`; at entry it sign-extends/copies this to a1, clears a0 for call `0x8009428C` at `0x800926F0`, and obtains the selected structure pointer in v0.
- Loads the old state halfword at `state+0x16C) and calls `0x800927B8` unconditionally at `0x80092704`; the delay slot stores literal `0x32` to `state+0x16C`.
- It then forms the event interpreter object at `state+0x122C`, sets its bounds from state fields `+0x18C/+0x18E), and enters a loop calling `0x80076AFC`, `0x800929A0`, `0x80019C74`, `0x80019D6C`, and the event command interpreter `0x80092E5C`. On nonterminal return it follows with `0x80019DAC`, `0x80093CE4), and `0x80076AFC`, then repeats.
- The call at `0x80092704) is a direct, unconditional call to the previously traced event-slot setup function `0x800927B8`.

**Important limitation:** `0x800927B8` initializes both 24-byte event slots and their shared context/child-record structure; its disassembly does **not** call `0x8001942C`. Therefore the callback→`0x800926C8`→`0x800927B8` path proves event-slot/context re-setup, but it does not by itself prove a second store to CTX+0x2A or a reset of the glyph bias. Keep the known `0x8001942C` descriptor initializer separate until its caller's pointer identity and ordering are proven.

This confirms that callback `0x8008D69C` can re-enter the event interpreter/setup path, not that it changes the metric bias. The callback's own direct state writes remain in global event flags `state+0x1258); no direct CTX+0x2A write was found in the inspected branch.

Next: finish callback `0x80087B68` continuation and trace whether it calls the same event-update path; separately verify the actual caller/context pointer for `0x8001942C` and identify every call to the bias initializer. No executable/resource/font data changed.

## 2026-12-13 callback CFG bounds and exact shared-context initializer identity

### Event-context initializer callers verified

The two direct callers of EXE initializer `0x8001942C` are `0x80017940` and `0x800188EC`.

- In the caller containing `0x80017940`, prologue instruction `0x800178B0` loads `$17 = *(0x80066628)`. At `0x80017938`, it forms `a0=$17+0x142C); `0x80017940` calls `0x8001942C`. The delay slot `0x80017944` sets `a2=0) (the function itself loads its shadow parameter into a2 at 0x80019474 before the bias store).
- In the caller containing `0x800188EC`, prologue `0x80018788` loads `$17 = *(0x80066628)`. At `0x800188E4`, it forms `a0=$17+0x142C); `0x800188EC` calls the same initializer. Its delay slot `0x800188F0` sets `a2=0).
- Thus both callers pass the actual shared global event context `CTX=*(0x80066628)+0x142C`, not an unrelated object with the same offset.
- In `0x8001942C`, its own instruction at `0x80019474` sets `$a2=1` for the shadow flag; store at `0x800194B0` is the documented metric bias write. In the currently patched EXE the store is `sh $a2,0x2A($a0)`, so this context gets bias 1 at each of these two setup callsites.

### Callback CFG closure — exact direct side effects

The callback targets are internal continuation addresses. Their connected direct-control-flow ranges were bounded by scanning every direct branch/jump target from each range; all direct branch/jump targets remain inside the stated ranges, and each exits with the shown return. Direct calls are listed separately.

1. `0x8008D69C` callback:
   - Connected continuation region: `0x8008D3B0..0x8008DB44` (all direct branch/jump destinations remain inside this region).
   - Direct stores in this region: eight writes to `0x1258($16)` (global event flag word under the state base carried by the callback).
   - Direct calls: `0x8008D8C8 → 0x800926C8` (a0=1) and `0x8008DB28 → 0x800926C8` (a0 from preceding branch result).
   - Return: `0x8008DB44: jr $ra`.
   - No direct store to context offset +0x2A or any store at displacement 0x1456 is present in the complete connected region.

2. `0x80087B68` callback:
   - Connected continuation region: `0x80087ABC..0x8008A14C` (all direct branch/jump destinations remain inside this region; the requested callback entry 0x80087B68 is inside it).
   - Direct stores in this region: state/callback fields at displacements `0x1258`, `0x1550`, `0x154A`, `0x153C`, and `0x1536). No store uses displacement `0x2A` or `0x1456`.
   - Direct call: `0x8008A13C → 0x800926C8`.
   - Return: `0x8008A14C: jr $ra`.
   - There is no `jalr` or other indirect call in this connected region.

Both callbacks can therefore re-enter `0x800926C8`; that function unconditionally calls event-slot setup `0x800927B8` and then runs the event interpreter/update loop. Crucially, `0x800927B8` has no call to `0x8001942C`, so this re-entry is not itself a second metric-bias write. The direct callback code regions themselves do not directly write CTX+0x2A.

**Current conclusion:** the direct initializers are conclusively attached to shared event CTX and set its bias to 1 in the two setup paths. The two additional registered callbacks have bounded direct CFGs and do not directly write CTX+0x2A; their only direct callee is event updater `0x800926C8`, whose slot setup does not re-run the bias initializer. This closes those callback bodies' direct writer paths, not every possible indirect alias in every overlay.

Next: inspect other child records on CTX, verify the remaining callback `0x8008F40C` direct CFG similarly, and audit Resource-1 stores with a proven base alias to CTX. Then establish whether any of these updates can run between `0x8001942C` and a particular `0x8001EDF4` glyph call. No EXE, EPICA, user font or translation file changed.

## 2026-12-13 callback 0x8008F40C boundary correction — internal entry in larger function 0x8008DB4C

A full-range disassembly check shows that the callback pointer `0x8008F40C` is an **internal continuation address**, not a standalone function entry with its own local prologue/epilogue.

- The containing Resource-1 function begins at `0x8008DB4C`.
- Prologue at `0x8008DB4C–0x8008DB78` allocates `0x30) bytes of stack, saves `$ra` at `sp+0x2C), and saves `$s0–$s6` in the same frame.
- The function loads the event/stage selector from `*( *(0x80066628)+0x1380 )` into `$s20` at `0x8008DB7C–0x8008DB84`.
- The registered callback address `0x8008F40C` lies inside this function's later state-selection code. It does not execute the `0x8008DB4C` prologue when entered directly.
- The shared epilogue at `0x800924EC–0x80092514` restores the saved `$ra`, `$s0–$s6`, pops the 0x30-byte frame, and returns with `jr $ra` at `0x80092510`.

**Correction to scope:** prior callback scans which stopped around `0x8008F800` inspected only part of the containing function. They are not a complete direct-control-flow proof for callback `0x8008F40C`. The current callback's complete containing function must be analyzed through the common epilogue `0x80092510`, while accounting for the internal-entry register/stack contract. Do not treat the prologue at `0x8008DB4C` as executed by the callback itself.

Next: reconstruct the full direct-flow graph from callback entry `0x8008F40C` through the common exit `0x80092510`; classify every call, direct store, and state-dependent branch reachable from this internal entry. Only then bound its possible effects on shared event CTX. No binaries or user assets modified.

## 2026-12-13 direct-effects scan — callback 0x8008F40C connected continuation suffix

Starting from registered internal entry `0x8008F40C`, its direct branch paths can reach the preceding shared tail at `0x8008F3A8` and then continue through the state-selector cases to the common epilogue at `0x80092510`. The relevant inspected suffix is `0x8008F3A8..0x80092514`.

A complete instruction scan of this suffix records:

- **74 direct store instructions** (SW/SH/SB/SWL/SWR). All 74 are stores to displacement `+0x1258` from state-base registers `$18` or `$21`. No direct store in this suffix targets displacement `+0x2A`, `+0x1456`, or any field of the event text context descriptor at `state+0x142C).
- **141 direct JAL instructions**: 140 call `0x80087518`, the previously verified read-only unit-index search helper; one call at `0x800924E0` targets `0x800926C8`.
- **No JALR** occurs in this suffix. The only JR is the containing function's common epilogue at `0x80092510`.
- Direct state stores in this suffix are therefore limited to global `state+0x1258` flag bits. The code performs repeated unit/selector comparisons using state fields such as `+0x1540` and `+0x1554`; those are reads in the inspected suffix.

### What this does and does not establish

**Confirmed for the direct suffix:** no direct write to the event context's glyph bias `CTX+0x2A`; 74 stores are all `state+0x1258); 140 unit-index helper calls and one event-update call are the only direct callees.

**Still open:** the one call to `0x800926C8` enters a separately traced event-update routine which processes commands and can run other event operations. Also unresolved is the stack/register contract that makes internal entry `0x8008F40C` valid when invoked from the base callback dispatcher; do not treat the containing function's prologue as executed by the internal entry. The current result bounds direct suffix writes but is not a whole-program alias proof for every nested path.

Next: prove the 0x926C8 descendant call/order relative to rendering and check the remaining CTX callback registrations/aliases, especially setter site `0x80077284`. Keep actual effective bias conclusions restricted to proven execution order and writers. No binary or font assets changed.

## 2026-12-13 fifth confirmed callback registration on the global event CTX

The previously unresolved setter site at Resource-1 VA `0x80077284` is confirmed to use the same event context pointer, not a local object.

### Caller/context identity

Function entry `0x80077170`:
- `0x80077198` loads `$s17 = *(0x80066628)`.
- The function computes a per-record object pointer in `$s19 = state + 0x21E8 + record_index*0x3E00` (the arithmetic is performed at `0x8007719C–0x800771B4`).
- At `0x80077258`, it forms `$s16 = $s17 + 0x142C = CTX`.

### Child record + callback registration

- `0x80077264` calls child initializer `0x8001FE88` with `a0=record+0x10` and `a1=CTX); delay slot `0x80077268` stores the record's type halfword to global state +0x1442.
- `0x8007726C` forms callback target `0x80076FD4`.
- `0x80077280` loads signed halfword `record+8` into `a1` (callback user data).
- `0x80077278–0x8007727C` sign-extends the child index returned by `0x8001FE88` into `a2`.
- `0x80077284` calls setter `0x800206C0`; delay slot `0x80077288` supplies `a3=CTX`.
- The setter stores callback pointer at child-record +0x38 and user data at +0x3C.

Therefore this is a fifth callback registration on the same global event CTX:
- target: `0x80076FD4`;
- user data: signed halfword from caller's per-record `+0x08);
- child index: returned by `0x8001FE88);
- context: `*(0x80066628)+0x142C).

The registration path is conditional on the containing record/selector state (the caller's branches at `0x800771C0` and `0x800771D0–0x80077220`), so this record is not asserted to exist in every runtime state.

### Updated callback inventory

Confirmed shared-CTX registrations now include:
1. `0x8007F56C → 0x8008F40C`, data 0;
2. `0x8007DD8C → 0x8008D69C`, data 0;
3. `0x8007EB88 → 0x8008D69C`, data 0;
4. `0x800786BC → 0x80087B68`, data pointer `sp+0xD18`;
5. `0x80077284 → 0x80076FD4`, data `s16[record+8]`.

The list is a set of confirmed registration callsites; it does not assert all five child records are simultaneously active. Callback `0x80076FD4` body and user-data interpretation remain open.

Next: disassemble the callback target and its exact function boundaries; determine whether it uses or mutates shared CTX fields. Continue checking nested update ordering before finalizing runtime glyph bias. No EXE/resource/font/user data changed.
## 2026-12-13 callback 0x80076FD4 — graphics-record updater, no direct event-CTX write

Callback target 0x80076FD4, installed by setter site 0x80077284, is a standalone function with its own frame:

- Entry 0x80076FD4 allocates a 0x30-byte stack frame.
- 0x80076FFC loads global state into $s17 = *(0x80066628).
- Input a0 (callback user-data value) is used as a record index. The routine computes an object/record root at state + 0x21E8 + index*0x3E00; this is not the event text context state+0x142C.
- It prepares six draw records in the indexed object region, advancing the local descriptor and companion data pointers by 0x2C8 per iteration. The individual records use fields at offsets +0x08..+0x25; the routine sets packet fields and rectangle coordinates and writes them into the per-object draw records.
- Direct callees: 0x80033ED0 (draw-mode/packet initializer), 0x80033DA0 (image/DMA descriptor submission, called twice), and 0x80016448 (rectangle/texture descriptor update from the indexed object and its associated data).
- The routine returns at 0x80077168 after restoring its own 0x30-byte frame.

A complete store scan of 0x80076FD4..0x80077168 finds stack-save stores in the prologue and packet/rectangle-field writes through the computed per-object draw-record pointer $16. It finds no direct store to CTX+0x2A, state+0x1456, or any field formed from state+0x142C.

The callback and its three callees do not receive CTX as an argument. 0x80016448 receives the per-object rectangle/texture descriptor (a0=$20) and the selected data pointer from the object's resource slot; its inspected direct stores target computed descriptor records and its calls are the standard image/descriptor helpers. This is a graphics-record update path, not a direct text-context metric update.

Confirmed callback inventory effect: the fifth shared-CTX callback target 0x80076FD4 has no direct write to the event text context's glyph bias. Its user-data halfword selects an indexed object record for updating six draw packets.

Boundary: this does not prove that the graphics callback cannot change global state used elsewhere by some unrelated routine; it proves the callback's direct write targets and immediate call arguments are the indexed graphics records, not CTX. Other callbacks and nested update paths remain as listed above.

Next: inspect 0x8008F40C internal-entry stack/register contract and the nested 0x800926C8 call path; complete the alias-aware write scan for the event text context. No source, executable, EPICA, text, glyph, atlas, BMP or metrics data changed.

## 2026-12-13 independent delay-slot-aware CFG validation — callback 0x8008F40C

A second control-flow walk was run from the exact registered callback address `0x8008F40C` against the original Resource-1 disassembly. It models MIPS delay slots explicitly: conditional branches take both outcomes after the delay slot; direct J-type targets are reconstructed with the upper PC nibble; JAL returns to the instruction after its delay slot without following the callee; JR $ra executes its delay slot and then terminates; an indirect JR/JALR is recorded as an unresolved transfer rather than falling through.

Results:

- **3,153 reachable instruction addresses** from callback entry; minimum reached address `0x8008F3A8` due to the loop-back into the shared selector tail; maximum `0x80092514` (the return delay slot).
- Exactly one reachable return: `0x80092510: jr $ra`. No indirect `jr $reg` and no `jalr` is reachable from this callback entry.
- **141 direct JAL sites**: 140 call the already classified read-only unit-index helper `0x80087518`; one calls event updater `0x800926C8) at `0x800924E0`.
- The call at `0x800924E0` passes the sign-extended selector held in `$19` as `a0` (the sign-extension is completed in the JAL delay slot `0x800924E4`).
- **74 reachable direct stores**, all `sw 0x1258($18)` (70) or `sw 0x1258($21)` (4). No other store displacement occurs in the reachable set.

### Corrected control-flow boundary

An earlier exploratory walk incorrectly continued past the delay slot of `jr $ra` and also failed to restore the upper PC nibble for short-form J targets. That produced an inflated 8,101-node walk and made the separate event dispatcher at `0x80092E5C–0x80092EE0` appear reachable from this callback. Those numbers and that direct-reachability interpretation are withdrawn.

With correct delay-slot and J-target handling, the callback's own direct CFG terminates at `0x80092510`. The table-dispatch instruction `0x80092EE0: jr $2` belongs to the separate command interpreter `0x80092E5C`; it is not inside this callback CFG. The callback has one direct call to `0x800926C8`, whose separately traced callee path performs the event update/command processing. Keep the caller's direct CFG and its callee's control flow separate.

**Conclusion boundary:** this validates the direct callback body and confirms its sole event-update handoff. It does not replace the already documented analysis of `0x800926C8` descendants, nor does static CFG alone prove runtime scheduling order against a specific glyph draw. No executable, EPICA data, text, translation, font, atlas, BMP or metrics file was modified.

## 2026-12-13 callback dispatch contract discrepancy — 0x8008F40C

This compares only two already-mapped paths: the shared-context child callback dispatcher in the original EXE and the registered internal continuation in Resource 1.

### What the dispatcher supplies

Inside EXE function `0x8001E880`:

- Prologue at `0x8001E880` allocates `0x458` bytes. It saves caller `$ra` at `sp+0x454` and caller `$s21` at `sp+0x444`.
- At `0x8001E944`, it loads `$s21 = lh[outer_record+0x16]`.
- `0x8001E950` shifts this value left six; `0x8001E95C` adds the child-record-array base, using `$s21` as the index for a 0x40-byte child record.
- It gets the callback address from `[child_record+0x38]` at `0x8001EA7C` and user data from `[child_record+0x3C]` into `$a0` at `0x8001EA8C`.
- It calls the nonzero callback pointer via `jalr $2` at `0x8001EA90`. There is no intervening reassignment of `$s21`; it still holds the record index when control reaches the callback.

The registration at Resource-1 `0x8007F56C` stores callback pointer `0x8008F40C` with user data zero in this shared CTX child table.

### What the internal continuation assumes/uses

At callback entry `0x8008F40C`, the reachable path does not assign `$s21` before its first memory use:

- `0x8008F470`: `lw $3,0x1258($21)`.
- `0x8008F48C`: `sw $2,0x1258($21)`.
- The same base register is used again at `0x80091C20/`0x80091C3C`, `0x80091D34/`0x80091D50`, and `0x80091E40/`0x80091E5C`.
- The only write to `$s21` in the connected callback region is the restore at `0x800924F4`, `lw $21,0x24($sp)`. It occurs in the epilogue, after all four state-word accesses using `$s21`.

Thus the callback body treats the incoming `$s21` as an address base, whereas the dispatcher has just set it to a child-record index. The values have different roles and are not reconciled by an instruction in the callback's entry path before those accesses.

### Stack-frame/return-address mismatch

- Dispatcher frame: `sp -= 0x458`; saved RA at `sp+0x454`, saved S21 at `sp+0x444`.
- At `0x8001EA90`, the dispatcher makes the `jalr` with that frame still active; there is no stack-pointer rebase before the call.
- Callback common epilogue: loads RA from `sp+0x2C` at `0x800924EC`, S21 from `sp+0x24` at `0x800924F4`, then adds `0x30` to SP at `0x8009250C` and executes `jr $ra` at `0x80092510`.
- In the dispatcher path from prologue to `jalr`, no store establishes callback-style saved RA/S21 values at `sp+0x2C/sp+0x24`; its own saves are at `+0x454/+0x444`.

### Evidence boundary

**Confirmed static discrepancy:** if this nonzero callback record is traversed by the `0x8001E880` dispatcher, the callback is entered with `$s21` as a child-record index and the dispatcher's 0x458-byte frame still active; the callback's reachable body uses `$s21` as an address base and its epilogue expects a 0x30-byte frame with RA/S21 saved at different offsets.

**Not concluded:** this does not establish that the callback record is active/reached in the user's specific scene, that the call necessarily executes in the observed runtime state, or whether another untraced setup/dispatch route supplies a compatible stack/register context. Do not call this a confirmed game defect or infer that the callback corrupts memory until its active-state/dispatch condition is resolved.

Next: prove when the shared-CTX child table is traversed after registration `0x8007F56C`, identify whether this specific record is included in the `0x8001E880` iteration, and establish the actual dynamic entry path (including any state gate outside the callback body). Keep this separate from the already completed 0x205A8–0x2077C and 0x1456 audits. No EXE, EPICA, text, glyph, atlas, BMP, metrics or translation data changed.

## 2026-12-13 registration routine reachability — base-EXE callers of Resource-1 0x8007F4EC

The callback-registration routine previously examined at Resource-1 VA `0x8007F4EC` has two direct JAL callers in the original base EXE:

1. `0x8001B018 → 0x8007F4EC`
2. `0x8001E454 → 0x8007F4EC`

### First caller: selected state-handler case

- The base-EXE state dispatcher at `0x8001C480` reads the current state from `state+0x16C), indexes its 42-entry table at `0x8001D1F4), and dispatches table entry 0 to handler `0x8001AF04` via `jal 0x8001AF04` at `0x8001C4C4`.
- Handler `0x8001AF04` contains the direct call to `0x8007F4EC` at `0x8001B018`.
- The callsite is conditional. The static path reaching `0x8001B018` requires:
  - state halfword `state+0x16E` bit `0x0002` clear (branch at `0x8001AF74`);
  - global halfword `0x80063AA8` bit `0x0010` set (test at `0x8001AF88–0x8001AF8C`);
  - global halfword `0x80063AB6` bit `0x1000` clear (test at `0x8001AF9C–0x8001AFA0`);
  - the same `0x80063AB6` bit `0x4000` clear, then bit `0x2000` set (test/branch at `0x8001AFD0–0x8001AFF4`).
- Before calling the registration routine, this path calls `0x80077370` with `a0 = lh[state+0x170]` and `a1=1` at `0x8001B010`. The call to `0x8007F4EC` itself has no special arguments in its delay slot; the routine reads the shared state/context global internally.

This proves that the 0x7F4EC registration routine is connected to an executable base-EXE state-dispatch path, not merely an unreferenced block of Resource-1 code. Activation still depends on the state/flag condition above.

### Second caller

The second direct call is at `0x8001E454`, inside base-EXE helper entry `0x8001E438`. That helper first calls `0x80077370` with `a0=lh[state+0x170]`, `a1=1`, then calls `0x8007F4EC`. A direct JAL xref to entry `0x8001E438` was not found in the supplied base EXE; the reachability of this second caller is therefore left open.

### Relevance to callback-dispatch contract

The first route proves conditional registration of callback `0x8008F40C` on the shared event CTX. It does **not** by itself prove the callback is later traversed by dispatcher `0x8001E880` after that registration, nor resolve the previously documented S21/stack-layout mismatch. The next check is the order and call graph between state case `0x8001AF04`, the shared-context refresh at `0x80019CE8 → 0x8001E880`, and the later event update/glyph-render path.

No executable, Resource-1 bytes, EPICA resources, event text, font, atlas, BMP, metrics or translation data changed.

## 2026-12-13 update-loop ordering — state dispatch precedes shared-CTX callback refresh

Original base-EXE function entry `0x80019B7C` provides the relevant loop:

- Setup path reaches `0x80019BEC`, which calls `0x80012D80` once before the repeated section.
- Repeated section begins at `0x80019BF4`.
- Within each iteration it calls, in order:
  1. `0x80019C74` at `0x80019BF4`;
  2. `0x80019D6C` at `0x80019BFC`;
  3. `0x8001E094` at `0x80019C04`;
  4. state dispatcher `0x8001C480` at `0x80019C0C`;
  5. `0x80076AFC` at `0x80019C14`;
  6. `0x80019DAC` at `0x80019C1C`;
  7. `0x800763E0` at `0x80019C24`.
- It then reads signed halfword `state+0x19E` at `0x80019C2C) and compares it with 1 at `0x80019C34`.
- If equal, it exits the repeat loop via `0x80019C4C`.
- If not equal, it calls `0x80019CE8` at `0x80019C3C`, then jumps back to `0x80019BF4` at `0x80019C44`.

Inside `0x80019CE8`, the shared CTX is passed to callback dispatcher:

- `0x80019D24` loads the associated descriptor pointer from `[record+4]` into `a0`.
- `0x80019D28` forms `a1 = state+0x142C`.
- `0x80019D2C` calls `0x8001E880` (delay slot at `0x80019D30` adjusts a0 by +8).

### Ordering consequence

The state dispatcher `0x8001C480` runs before the CTX callback refresh `0x80019CE8 → 0x8001E880` inside the same outer iteration. State handler 0 is `0x8001AF04`; on its documented flag-gated path it calls `0x8007F4EC` at `0x8001B018`, registering callback `0x8008F40C` on the same global CTX.

Therefore, **if** handler 0 takes that registration branch and **if** `state+0x19E != 1` at the subsequent test, the outer loop reaches `0x80019CE8` and runs the shared-context callback dispatcher after registration, in that same iteration. This is a statically confirmed ordering path.

### Remaining activation condition

This still does not prove that the callback pointer is invoked on every such pass: the outer condition `state+0x19E != 1` and the child-record iteration/list membership must both hold. Nor does it resolve the already recorded callback register/stack contract discrepancy. Do not equate “registered before dispatcher call” with “callback executed” until the state gate and record membership are confirmed.

Next: use the already researched meaning/writers of `state+0x19E` and the child-list count/index fields to evaluate this exact branch; avoid repeating unrelated context/slot/prefix or 0x1456 scans. No game/user assets changed.

## 2026-12-13 confirmed state-base identity — update-loop completion gate and event CTX are in the same allocation

Original EXE function `0x80019B7C`:

- Entry receives an object/list pointer in `a0), saves it in `s16` at `0x80019B84`, and calls setup `0x80017530` at `0x80019B8C`.
- At `0x80019B98`, it reads the incoming object's field `+0x38) via that saved pointer, for the pre-loop object test.
- At `0x80019B9C`, it replaces `s16` with the global state pointer `*(0x80066628)`.
- The repeated update loop uses this global-state `s16` for the state dispatcher and tests `lh[state+0x19E]` at `0x80019C2C`; if the value is not 1, it calls `0x80019CE8` and repeats.

Independent confirmation in `0x80019CE8`:

- `0x80019CF4` loads the same global `state=*(0x80066628)` into `s16`.
- `0x80019D28` constructs `a1=state+0x142C), the shared event text context CTX.
- `0x80019D2C` calls callback refresh `0x8001E880` with that CTX.

**Confirmed conclusion:** the `state+0x19E` loop-exit gate and the shared event text CTX at `state+0x142C) belong to the same global state allocation. The `+0x19E` tested after the state handler is not an offset from the original `a0) argument to `0x80019B7C`; that argument is replaced by the global state pointer before the loop.

**Boundary:** this identifies the common base only. It does not by itself prove the callback registration record is linked into the active descriptor iteration or prove the callback executes. Continue with the existing `0x8001FE88` record-link fields and `0x8001E880` iteration, without repeating context, slot, prefix, 0x205A8–0x2077C or 0x1456 analysis.

No binary, EPICA, text, glyph, atlas, BMP, metrics or translation data changed.

## 2026-12-13 confirmed callback-list insertion and dispatch lookup

This traces the three base-EXE helpers that share CTX child-array storage: initializer `0x8001E644`, child-slot allocator/linker `0x8001FE88`, callback setter `0x800206C0`, and callback refresher `0x8001E880`.

### Initial state of the 32-slot array

- Context initializer `0x8001942C` sets `CTX+6 = 0x20`, defining 32 fixed-size entries.
- The allocation initializer `0x8001E548` allocates the callback/child array of `CTX+6 * 0x40` bytes at `CTX+0x38`.
- `0x8001E644` loops over all `CTX+6` entries. For each 0x40-byte record it writes `0xFF` to **all 64 bytes** (the inner byte loop at `0x8001E6A4–0x8001E6B4)). Thus an unused record has the halfword link field at +0x16 equal to `0xFFFF`, and its free-slot marker at +0 equals `0xFFFF`.

### New record and its callback-slot link

In `0x8001FE88`:

- It obtains the active-record metadata pointer from `CTX+0x30` and the 32-slot storage base from `CTX+0x38`.
- It selects the next free callback slot index from metadata `[CTX+0x30]` and initializes the corresponding 0x40-byte slot. It clears that slot's free marker at +0.
- It appends the allocated slot index to the active-record list: the index is written to `[CTX+0x38 + 0x40*active_count + 0x16]` at `0x8001FF38); the active count at `[CTX+0x30+0x10]` is incremented at `0x8001FF64`.
- It scans up to the 32 entries for the next record whose halfword at +0 is `-1`, saves that free index back to the metadata, and returns the just-allocated slot index in `v0) (delay slot at `0x8001FFB4)).

Then `0x800206C0` uses that returned index and the same base `CTX+0x38` to write the callback pointer at selected slot +0x38 and callback user data at +0x3C (the latter in the return delay slot at `0x800206D8)).

For Resource-1 registration `0x8007F56C`, the target address is `0x8008F40C), user data is zero, and the returned allocator index is passed to the setter. Consequently the registration is not merely stored in an unrelated row: it is installed in the slot index that `0x8001FE88` has just linked into the active list.

### Refresher iteration and callback dispatch

In `0x8001E880`:

- It loads the array base from `CTX+0x38).
- It sets the loop bound from `CTX+6` (32) at `0x8001E918–0x8001E924` and visits entries from index 31 down to 0.
- For each outer entry, it reads the halfword link at record +0x16 at `0x8001E944`. Link `-1` is skipped at `0x8001E94C).
- Otherwise it resolves the linked slot as `array_base + link*0x40`, loads callback pointer from slot +0x38, and skips if that pointer is zero (`0x8001EA7C–0x8001EA84)).
- For a nonzero pointer it loads user data from slot +0x3C and executes `jalr callback` at `0x8001EA90).

**Confirmed conclusion:** the registration at `0x8007F56C` uses the index returned by `0x8001FE88`; that index is linked into the exact list traversed by `0x8001E880); the callback pointer/user data are stored in the indexed slot read by that traversal. Once the list is refreshed, this is a real eligible callback entry, not simply an unreferenced callback pointer.

**Remaining activation/order condition:** the actual refresher is reached from `0x80019CE8` after the outer state-dispatch pass, provided `state+0x19E != 1). The state-base identity has been confirmed in the previous checkpoint. Still check whether any of the intervening post-state helpers removes/replaces this record before the refresh, and resolve the separately documented callback ABI/frame mismatch before claiming the observed run necessarily completes the callback.

No user asset or game binary was modified.

## 2026-12-13 post-state helper audit — 0x80019DAC cannot unlink or replace event callbacks

Original PS-X EXE SHA-256: `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.

The complete straight-line/branch body of helper `0x80019DAC` was disassembled from the original executable through its return at `0x8001A158` (delay slot `0x8001A15C`).

### Direct effects

The base pointer is loaded from `*(0x80066628)` into `$a1`. Every direct store in this function writes only these global-state offsets:

- `+0x190` (two conditional halfword stores);
- `+0x70` and `+0x72` (coordinate/extent halfword updates);
- `+0x1254` (one word store);
- `+0x5C`, `+0x186`, `+0x188`;
- `+0x16A`;
- `+0x74`;
- `+0x68` (one word store at the return tail).

The complete function contains **no JAL/JALR** and returns at `0x8001A158`.

### Relevance to the callback active-list question

Shared event context is `CTX=*(0x80066628)+0x142C`; its child-list metadata is rooted at `CTX+0x30`, its 32×0x40 callback/child records at `CTX+0x38), link halfwords at child-record +0x16, and callback/user-data fields at +0x38/+0x3C.

The observed `0x80019DAC` store offsets do not overlap any of those locations, and the function makes no indirect or direct calls which could mutate them. Therefore this post-state helper cannot directly or transitively unlink, free, or replace a callback record during the interval between state dispatch and the later `0x8001E880` refresh.

This finding is strictly limited to `0x80019DAC`; it does not claim that every post-state helper has been audited. `0x80076AFC` and `0x800763E0` remain separate callsites, and the `0x80076AFC → 0x800205E0` context-related operation is not reinterpreted here because the `0x800205A8–0x8002077C` range has already been separately inspected.

**Next:** classify the remaining post-state helpers `0x80076AFC` and `0x800763E0` only for writes/calls that can affect CTX allocation, list metadata, active links, or callback pointers. Do not redo the callback allocator/dispatcher disassembly. Keep the `0x8008F40C` internal-entry ABI mismatch as a separate issue.

No game binary, EPICA payload, text, font, glyph BMP, atlas, metrics CSV or translation data changed.


## 2026-12-13 post-state helper — 0x80076AFC submits conditional CTX-list removal

Original Resource-1 overlay is loaded at runtime base 0x8006BDB8.

The helper at Resource-1 VA 0x80076AFC was disassembled from its entry through its body (return at 0x80076FCC).

### State/record addressing

- 0x80076B08: loads global state G=*(0x80066628).
- 0x80076B34: forms the first record base R=G+0x21F0.
- 0x80076B38: forms the shared event text context CTX=G+0x142C.
- The outer loop advances R by 0x348 at 0x80076D54 and runs six iterations (loop bound check at 0x80076D5C).

### Conditional removal call

For a record whose state halfword R+0x2B8 equals 3 (branch at 0x80076C94–0x80076CA0), the function performs the associated geometry/extent checks. When those checks take the removal branch:

- 0x80076D3C: loads signed halfword R+0x2C0 into a0.
- 0x80076D40: calls the already separately analyzed base helper 0x800205E0.
- Delay slot 0x80076D44: supplies a1=CTX=G+0x142C.

The call is reached only on this state-3/extent condition; it is not unconditional for all six records. The helper's previously documented contract is a list-entry removal/compaction operation with an active-count decrement. Its 0x205A8–0x2077C implementation is not re-disassembled here.

### What this proves / does not prove

**Confirmed:** before the later 0x8001E880 callback refresh in the surrounding outer loop, 0x80076AFC can request removal of a selected CTX-associated list entry, with the selected index taken from one of six state records at G+0x21F0 + i*0x348 + 0x2C0.

**Not yet proved:** that this per-record index is the same index namespace as the callback slot index returned by 0x8001FE88; that any of these six records stores the index of callback 0x8008F40C; or that the condition is true in the user's combat-message scene. Therefore this is a real intervening list-removal path, but not yet proof that it removes the specific registered callback.

Next: trace producers/writers of the six R+0x2C0 fields and compare their values/ownership to child indices returned by 0x8001FE88. Separately screen 0x800763E0 for direct writes or calls affecting the same CTX/list. Do not revisit the allocator/dispatcher or re-disassemble 0x800205E0.

No base EXE, Resource-1 bytes, EPICA resources, text, translations, font BMP, atlas, or metrics CSV changed.


## 2026-12-13 index identity resolved — 0x80076AFC removes the per-slot 0x80076FD4 callback, not the 0x8008F40C event callback

This resolves the ambiguity left by the preceding post-state helper checkpoint. The address arithmetic and producer/consumer fields identify the exact index namespace.

### Per-slot callback producer: Resource-1 0x80077170

- It loads G=*(0x80066628) and computes a per-slot record pointer:
  R = G + 0x21E8 + index*0x348
  (the multiply sequence at 0x8007719C–0x800771B4).
- The child slot is allocated by calling base helper 0x8001FE88 at 0x80077264 with a1=CTX (delay slot 0x80077268 writes a separate state halfword).
- The returned child-slot index is stored at R+0x2C8 by instruction 0x80077274.
- The same returned index is passed to callback setter 0x800206C0 at 0x80077284; its callback target argument is 0x80076FD4 (formed at 0x8007726C), its user-data argument comes from the source record halfword +0x08, and a3=CTX is supplied in the delay slot 0x80077288.

Therefore R+0x2C8 is specifically the active CTX child-slot index allocated for the per-slot callback 0x80076FD4.

### Per-slot callback cleanup state

- Resource-1 helper 0x80077370 recomputes the same record base R = G+0x21E8+index*0x348.
- It processes any additional indices recorded at R+0x2CA, passing them with CTX to the already-analyzed 0x800205E0.
- It restores the saved state/selection fields R+0x2C4 and R+0x2C6, then writes state value 3 to R+0x2C0 at 0x80077414.
- Resource-1 helper 0x80076AFC starts at G+0x21F0 = (G+0x21E8)+8 and advances by 0x348. For each of its six rows, its R-loop pointer is therefore exactly the corresponding per-slot record base +8.
- Accordingly, its state test at R-loop+0x2B8 reads per-slot-record+0x2C0. Its cleanup argument at R-loop+0x2C0 reads per-slot-record+0x2C8 — the child-slot index stored by 0x80077170.
- When that record is in state 3 and the geometry/extent checks pass, 0x80076AFC calls 0x800205E0(child_slot_index, CTX), removing the child slot allocated for callback 0x80076FD4.

### Distinction from the Resource-120 event callback

The 0x8008F40C callback is separately registered by Resource-1 0x8007F4EC:
- its own 0x8001FE88 allocation result is temporarily saved at the caller's stack+0x238;
- that result is passed to 0x800206C0 with callback target 0x8008F40C at 0x8007F56C;
- it is not the per-slot record field R+0x2C8 consumed by 0x80076AFC.

**Confirmed conclusion:** the previously identified pre-refresh removal path at 0x80076AFC targets the per-slot 0x80076FD4 registration whose child index is stored at per-slot-record+0x2C8. It does not target the separately allocated 0x8008F40C event callback. This is an identity proof from the allocation result, setter call, stored index, record-base arithmetic and cleanup read—not merely an inference from the callback names.

**Boundary:** this proves what index 0x80076AFC removes. It does not by itself prove whether any other cleanup path removes/replaces the 0x8008F40C callback, nor whether the separate callback is dynamically dispatched in the user's specific scene. Continue with 0x800763E0 and any remaining pre-refresh helpers, without repeating 0x8001FE88 or 0x800205E0.

No base EXE, Resource-1 bytes, EPICA resources, text, translations, font BMP, atlas, or metrics CSV changed.


## 2026-12-13 post-state helper audit — Resource-1 0x800763E0 has no direct callback-list mutation

Original Resource-1 helper entry: 0x800763E0. It loads the global state G=*(0x80066628) and iterates the 32 object records O=G+0x1A8+0x84*i (the object stride and P0 consumer path are already documented elsewhere).

### Direct state/object writes and calls

- Direct stores in the inspected function update the selected object's fields (including O+0x08 and the O+0x1390..0x13D8 working fields), bytes in the selected P0-derived object record, and global state fields used for display bookkeeping such as G+0x1228 and G+0x144C.
- There is no direct store to CTX=G+0x142C + 0x30 metadata pointer, CTX+0x38 child-array pointer, any child-list link field at record+0x16, callback pointer at record+0x38, or callback user-data at record+0x3C.
- Its direct call list contains no calls to child-slot allocator 0x8001FE88, callback setter 0x800206C0, or list-removal helper 0x800205E0.

### Context-bearing text calls

This routine does pass the shared CTX to text helpers:

- At 0x800767F8–0x80076804, it forms a0 from a string pointer selected through the object's lookup, a1 from signed halfword G+0x146C, and a2=CTX, then calls 0x80020028.
- At 0x80020028, the wrapper forwards to 0x80020050 with a3=0. The inner helper addresses the CTX child storage at CTX+0x38 using child index*0x40, prepares the selected text record, and calls the generic CP932 parser 0x8001F1CC. Because a3=0, it restores the prior context X/Y at the end of the call.
- A second analogous text path at 0x800769C0 uses a string pointer from a second lookup, a1=G+0x146E, and the same CTX. It also calls 0x80020028.
- The function additionally calls 0x80020734 / 0x800206DC with the CTX and the same child-index fields; those callees lie in the previously user-reviewed 0x800205A8–0x8002077C range and are not re-disassembled in this checkpoint.

**Confirmed scope:** 0x800763E0 itself does not directly allocate, unlink, or replace callback-list entries. Its explicit CTX operations are text-record setup/rendering calls using child indices from G+0x146C and G+0x146E; 0x80020028 reaches the CP932 parser and restores the context cursor position.

**Not concluded:** the two text child indices G+0x146C/G+0x146E are not proven to be, or not to be, the 0x8008F40C callback slot index. Also, because the two other text-descriptor helpers were already analyzed separately, this checkpoint does not re-characterize their internal effects. No claim is made that every indirect descendant of every graphics helper is globally callback-list neutral.

This screens the direct 0x800763E0 path for callback membership changes without repeating the earlier P0/texture census or the user's 0x205A8–0x2077C analysis.

No game binary, EPICA resource, text, translation, font BMP, atlas, or user metrics CSV changed.


## 2026-12-13 critical address correction — registration at 0x8007F56C targets 0x8007F40C, not 0x8008F40C

The prior section titled “callback dispatch contract discrepancy — 0x8008F40C” is **withdrawn for the callback installed by Resource-1 callsite 0x8007F56C**. The registration target was miscomputed by 0x10000. The exact original Resource-1 instructions resolve it unambiguously:

- 0x8007F554: LUI a0, 0x8008 -> a0 = 0x80080000.
- 0x8007F558: ADDIU a0, a0, 0xF40C. The immediate is sign-extended (-0x0BF4), so the effective value is 0x80080000 - 0x0BF4 = **0x8007F40C**.
- 0x8007F56C then passes this a0 to callback setter 0x800206C0. The setter therefore stores callback pointer 0x8007F40C, not 0x8008F40C.

### Actual callback function at 0x8007F40C

Original Resource-1 disassembly establishes a standalone function beginning exactly at 0x8007F40C:

- 0x8007F40C: allocates its own 0x20-byte stack frame.
- 0x8007F414–0x8007F428: saves s0, ra, s2 and s1 in that frame.
- 0x8007F418: loads global state pointer from 0x80066628 into s0.
- 0x8007F42C: loads state halfword +0x3854 into s1.
- 0x8007F430: loads the object pointer from state+0x1384 into s2.
- The branch at 0x8007F434 selects an optional record/packet update path when s1 == 4; both paths rejoin at 0x8007F4C0.
- The common tail calls 0x80016448, restores ra/s2/s1/s0 at 0x8007F4D0–0x8007F4DC, releases its own 0x20-byte frame at 0x8007F4E0 and returns at 0x8007F4E4 (delay slot 0x8007F4E8).
- The incoming a0/user-data value is not read before being overwritten for the helper call; the function does not consume incoming s21 and does not rely on a caller-provided 0x30-byte frame.

This is compatible with the generic callback calling contract at the level inspected: it establishes its own frame, saves/restores the callee-saved registers it uses, uses the global state base it explicitly loads, and ignores the supplied user-data value 0. No S21/stack-layout mismatch is present for the actual callback installed at 0x8007F56C.

### What 0x8008F40C is — and is not

0x8008F40C remains an internal continuation inside the separate Resource-1 function beginning at 0x8008DB4C. Its earlier CFG and S21/frame observations describe that code address, but they do **not** describe the registered callback from 0x8007F56C. The original Resource-1 image and base EXE were scanned for direct J/JAL targets, literal pointer words and adjacent LUI+ADDIU/ORI constructions of 0x8008F40C; no registration reference to that address was found. The only matching callback-address construction at 0x8007F554/0x8007F558 builds 0x8007F40C.

**Corrected conclusion:** the previously asserted ABI mismatch between dispatcher 0x8001E880 and callback 0x8008F40C is not applicable to the registration at 0x8007F56C. The actual registered target is the standalone function 0x8007F40C and it has a conventional 0x20-byte prologue/epilogue. Do not describe this callback registration as a call into the 0x8008DB4C continuation.

No game binary, EPICA resource, text, translations, font BMP, atlas, metrics CSV or executable was modified; this is a documentation correction based on original bytes.


## 2026-12-13 actual callback 0x8007F40C — bounded effects do not touch the CP932 event context

The correctly resolved callback target from registration 0x8007F56C is the standalone function 0x8007F40C. Its full body through the common return at 0x8007F4E8 was inspected.

### State selection and direct writes

- 0x8007F418 loads G = *(0x80066628) into s0.
- 0x8007F42C reads halfword G+0x3854 into s1; 0x8007F430 loads the object pointer from G+0x1384 into s2.
- If s1 == 4, the body writes halfwords into the object/packet region based on s2+0x8000 (for example offsets +0x28A4, +0x28A6, +0x28AC, +0x28AE, +0x28B4, +0x28B6, +0x28BC and +0x28BE relative to that derived base) and uses the paired-record helper at 0x80033DA0.
- Both the state-4 branch and the alternate branch reach the common tail at 0x8007F4C0. The callback passes a pointer based on G+0x3598 as a0 and a pointer based on the object descriptor (word[s2+4]+8) as a1 to base helper 0x80016448 at 0x8007F4C8.
- It then restores ra, s2, s1 and s0 and returns after releasing its own 0x20-byte frame.

### Context boundary

The callback does not form CTX = G+0x142C, does not read or write CTX+0x2A, and has no direct call to the CP932 parser or its text-context helpers. Its direct state/object accesses and its explicit helper arguments are the graphics/object region derived from G+0x3598 and the object pointer at G+0x1384. The helper 0x80033DA0 only swaps the masked 24-bit portions of the two caller-supplied words and returns; it does not access global state. The helper 0x80016448 builds a rectangle/record sequence using the supplied record base and object pointer; no text-context pointer is passed to it by this callback.

**Confirmed bounded conclusion:** callback 0x8007F40C is a standalone state-4-gated object/packet update. Its direct body is unrelated to the Resource120 CP932 text context and does not directly set or overwrite event-glyph bias. This is the actual callback installed at 0x8007F56C.

**Boundary:** this does not assert that every possible indirect effect of 0x80016448 is globally context-neutral; it establishes the arguments and direct call path from this callback. It also does not assign a semantic name to state+0x3854 or the object packet fields.

No game binary, EPICA resource, text, translations, font BMP, atlas, metrics CSV or executable was modified.


## 2026-12-13 full callback-address audit — signed ADDIU changes three previously reported targets

The five known Resource-1 callback-setter callsites were checked directly against the original overlay instruction words. Every address below is computed using the MIPS signed 16-bit ADDIU immediate; the upper half produced by LUI must be adjusted when the low immediate has bit 15 set.

| Setter callsite | Address construction | Exact effective callback target |
|---|---|---|
| 0x800786BC | LUI a0,0x8007 at 0x800786A0; ADDIU a0,a0,0x7B68 at 0x800786A4 | **0x80077B68** |
| 0x8007DD8C | LUI a0,0x8008 at 0x8007DD74; ADDIU a0,a0,0xD69C (signed -0x2964) at 0x8007DD78 | **0x8007D69C** |
| 0x8007EB88 | LUI a0,0x8008 at 0x8007EB70; ADDIU a0,a0,0xD69C (signed -0x2964) at 0x8007EB74 | **0x8007D69C** |
| 0x8007F56C | LUI a0,0x8008 at 0x8007F554; ADDIU a0,a0,0xF40C (signed -0x0BF4) at 0x8007F558 | **0x8007F40C** |
| 0x80077284 | LUI a0,0x8007 at 0x8007726C; ADDIU a0,a0,0x6FD4 at 0x80077270 | **0x80076FD4** |

The full Resource-1 instruction scan found exactly these five adjacent LUI+ADDIU constructions for the four effective callback targets. It found no literal pointer words or direct J/JAL target references for the previously reported 0x8008F40C, 0x8008D69C or 0x80087B68 addresses in the original Resource-1 image or base EXE.

### Function-boundary verification for corrected targets

- 0x80077B68 begins immediately after the previous function's return at 0x80077B60/0x80077B64. It allocates its own 0x30-byte frame, saves its return address and callee-saved registers, consumes the supplied a0 user-data pointer, and has a common epilogue/return at 0x80077D28–0x80077D2C.
- 0x8007D69C begins immediately after the previous function's return at 0x8007D694/0x8007D698. It allocates its own 0x20-byte frame, saves ra/s0/s1, loads global state itself and returns at 0x8007D780 (delay slot 0x8007D784).
- 0x8007F40C has its own 0x20-byte frame and returns at 0x8007F4E4 (delay slot 0x8007F4E8), as recorded above.
- 0x80076FD4 has its own 0x30-byte function prologue and remains the verified per-slot callback previously linked to the +0x2C8 child index.

### Explicit retractions

For the five setter callsites above, the following earlier callback identifications are withdrawn:

- 0x8007F56C does **not** register internal continuation 0x8008F40C; it registers standalone function 0x8007F40C.
- 0x8007DD8C and 0x8007EB88 do **not** register internal continuation 0x8008D69C; both register standalone function 0x8007D69C.
- 0x800786BC does **not** register internal continuation 0x80087B68; it registers standalone function 0x80077B68.

Therefore the prior CFG/effect/ABI analyses of 0x8008F40C, 0x8008D69C and 0x80087B68 describe real code addresses but are **not analyses of the callback targets installed at these setter callsites**. In particular, the prior claim of an S21/0x30-vs-0x458 frame mismatch for the registered callback at 0x8007F56C is withdrawn. The actual registered target 0x8007F40C has a standalone prologue/epilogue and is compatible with the generic callback entry contract at the level inspected.

The callback-address map is now corrected at the source. This does not re-audit the already user-reviewed callback-list allocator/dispatcher or activation gates; it corrects only the callback pointer values produced by the five setter callsites.

No game binary, EPICA resource, text, translations, font BMP, atlas, metrics CSV or executable was modified.


## 2026-12-13 corrected callback 0x80077B68 — user-data callback invokes the Resource-7 ASCII renderer

The actual target produced by setter site 0x800786BC is 0x80077B68 (LUI 0x8007 + ADDIU +0x7B68), not the internal continuation at 0x80087B68.

The corrected target has a normal function entry and return:

- 0x80077B68 allocates a 0x30-byte frame, saves ra and the callee-saved registers it uses, and loads global state G from 0x80066628.
- It reads state halfword G+0x3854 and object pointer G+0x1384. Its branch at 0x80077B9C selects the object/packet preparation path when the state value is 4; the delay slot moves incoming a0 to s20, preserving the registered user-data pointer.
- In the loop, it uses the caller-supplied user-data buffer (the value registered from sp+0xD18 at 0x800786A8) and calls the known Resource-1 routine 0x80081060 at 0x80077CB0. It then calls 0x80081670 at 0x80077CC8 and reaches the common object-record tail, including 0x80016448.
- The function restores its saved registers, releases its own 0x30-byte frame and returns through 0x80077D2C.

The call at 0x80077CB0 reaches the already documented Resource-7 ASCII rendering path at 0x80081060. That path uses the Resource-7 ASCII atlas and fixed six-pixel pen step; it is not the CP932 event-message parser 0x8001F1CC used by Resource120 strings.

Within this callback body, no CTX = G+0x142C pointer is formed, no direct call to 0x8001F1CC is made, and no direct store to the event text context glyph-bias field is present. The callback is a separate user-data-driven Resource-7 ASCII/object update path attached as a child callback to the shared context; its execution does not change the already proved Resource120 → ID5 CP932 message path.

**Evidence boundary:** this confirms the callback's entry, user-data use, direct Resource-7 renderer call and return frame. It does not assign semantic names to its user-data buffer or object-record fields, and it does not claim all indirect effects of 0x80081670/0x80016448 are globally inert.

No game binary, EPICA payload, text, translation, font BMP, atlas, metrics CSV or executable was modified.


## 2026-12-13 corrected callback callgraph summary — no registered callback directly re-enters the Resource120 event interpreter

This supersedes earlier conclusions which attributed the old high-address continuations 0x8008F40C, 0x8008D69C and 0x80087B68 to the five setter sites. Those pointers were miscomputed from signed ADDIU instructions. The actual registered target map is the corrected table above.

### Direct call lists of the actual callbacks

- **0x8007F40C** (setter 0x8007F56C): direct calls are 0x80033DA0 (twice) and 0x80016448 (once). No direct call to 0x800926C8, 0x800201D4, 0x8001F1CC, or 0x80020028. It updates object/packet fields using G+0x1384 and G+0x3598.
- **0x8007D69C** (setters 0x8007DD8C and 0x8007EB88): direct calls are 0x80033DA0 (twice) and 0x80016448 (twice). No direct call to 0x800926C8 or the CP932 text helpers. It updates object/packet fields through the pointer loaded from G+0x1384 and record roots G+0x3598/G+0x40B8.
- **0x80077B68** (setter 0x800786BC): direct calls are 0x80033DA0, 0x80081410, 0x80081060, 0x80081670, and 0x80016448. The only direct renderer call is Resource-7 ASCII renderer 0x80081060. It does not directly call 0x8001F1CC / 0x800201D4 / 0x80020028 or 0x800926C8. Important boundary: the following function begins at 0x80077D34 after this callback returns at 0x80077D2C; that later function does call 0x80020028, but is not part of callback 0x80077B68.
- **0x80076FD4** (setter 0x80077284): direct calls are 0x80033ED0, 0x80033DA0, 0x80033DE0, 0x80016448 and 0x800774AC. No direct call to the CP932 parser, text-building wrapper or 0x800926C8. It updates per-object graphics records; its optional 0x774AC branch is the previously traced per-slot descriptor update.

### Retraction of incorrect callback re-entry conclusions

- Earlier statement that callback target 0x8008D69C re-enters 0x800926C8 at 0x8008D8C8/0x8008DB28 does not describe the callbacks installed at 0x8007DD8C/0x8007EB88. Both register 0x8007D69C. Retract its use as evidence that those registered callbacks re-enter the event interpreter.
- Earlier CFG and event-command effects described under callback target 0x8008F40C do not describe the callback installed at 0x8007F56C. The actual target is 0x8007F40C.
- Earlier callback/user-data and ABI conclusions for 0x80087B68 do not describe the callback installed at 0x800786BC. The actual target is 0x80077B68, which calls ID7 ASCII renderer 0x80081060 and returns before the later function at 0x80077D34.

**Confirmed bounded conclusion:** none of the five actually registered callback targets has a direct call to the Resource120 event interpreter 0x800926C8 or the CP932 message parser 0x8001F1CC. The callback at 0x80077B68 does invoke the separate ID7 ASCII path. The Resource120 message route to ID5/CP932 remains the separately proven `0x800942F8 → 0x80093E5C → 0x800201D4 → 0x8001F1CC` chain.

**Boundary:** this is a direct-callgraph result for the registered target bodies. It does not claim that none of their lower-level callees can affect shared state indirectly; only that the registered callback bodies themselves do not directly re-enter the event command interpreter or CP932 text parser. Their calls to the standard graphics/object helpers remain separately bounded.

No game binary, EPICA resources, text, translations, font BMP, atlas, metrics CSV or executable was modified.


## 2026-12-13 callback-order correction — registered callbacks do not re-enter the Resource120 event-command interpreter

The direct-callgraph comparison of the five effective callback targets corrects a prior event-loop ordering conclusion:

- The two setter sites previously believed to install callback 0x8008D69C actually install standalone callback 0x8007D69C. Its direct callees are 0x80033DA0 and 0x80016448 only. It has no call to 0x800926C8.
- The setter previously believed to install 0x8008F40C actually installs standalone callback 0x8007F40C. Its direct callees are 0x80033DA0 and 0x80016448 only. It has no call to 0x800926C8.
- The setter previously believed to install 0x80087B68 actually installs standalone callback 0x80077B68. It calls 0x80081060 (Resource-7 ASCII renderer), 0x80081670 and graphics helpers; it has no call to 0x800926C8. The later function beginning at 0x80077D34 is separate and is not included in this callback's callgraph.
- The fifth target 0x80076FD4 calls 0x800774AC conditionally, plus graphics/object helpers 0x80033ED0, 0x80033DA0, 0x80033DE0 and 0x80016448. It has no direct call to 0x800926C8. The 0x774AC route is the already-known per-slot descriptor update, not proof of event-command dispatch.

**Retraction:** the earlier claim that callback 0x8008D69C, installed by 0x8007DD8C/0x8007EB88, calls 0x800926C8 and thereby re-enters the event interpreter is invalid for those registrations. The registered target is 0x8007D69C, whose direct callgraph contains no such edge. Likewise, the old 0x8008F40C CFG is not the callback registered at 0x8007F56C.

**Corrected ordering conclusion:** the previously documented base-EXE outer loop still conditionally refreshes the CTX callback list through 0x8001E880 after state dispatch. But the five corrected callback targets do not themselves directly re-enter 0x800926C8. Therefore remove the earlier inference that these registered callbacks re-enter event interpreter/setup as a callback side effect. Event-command processing remains on the separate explicit updater path through 0x800926C8; this callgraph audit does not prove which event command schedules a particular message relative to a particular render pass.

**Boundary:** this is a direct-callgraph conclusion. It does not claim that none of the graphics/object helper descendants can affect global state indirectly. It does prove that no corrected registered callback body has a direct 0x800926C8 edge, and that ID7 ASCII rendering is distinct from the ID5 CP932 route.

No game binary, EPICA resources, text, translations, font BMP, atlas, metrics CSV or executable was modified.


## 2026-12-13 callback 0x80077B68 descendant boundary — 0x80081670 is a graphics-record builder, not the adjacent CP932 wrapper

The Resource-1 helper called by the corrected callback 0x80077B68 is function 0x80081670. Its complete function boundary is now checked against the original overlay:

- Entry 0x80081670 allocates its own 0x38-byte frame and saves RA/S16–S23.
- It takes its three incoming arguments into S20 (A0), S19 (A1), and S22 (A2), calls helper 0x80034450 at 0x800816A0 for an index/count value, and constructs per-item geometry/packet records relative to the supplied descriptor and data pointers.
- Its remaining direct calls are 0x80033DA0 at 0x8008174C, 0x800817D8 and 0x800818C0. These receive the generated packet/geometry pointers.
- It restores its saved registers, releases its 0x38-byte frame at 0x800818F8 and returns at 0x800818FC (delay slot 0x80081900).
- There is no direct CP932 parser call, 0x80020028 wrapper call, or construction/use of event text CTX=G+0x142C within this function.

**Adjacent-function boundary:** a separate function begins at 0x80081904, allocates a new 0x18-byte frame, loads global state, and calls 0x80020028 at 0x80081920 with the state+0x146C child index and CTX=state+0x142C. That function starts only after 0x80081670 has returned at 0x800818FC; its CP932 text call is not a descendant of 0x80081670 and is not part of callback 0x80077B68's direct call path.

This removes a possible false edge caused by viewing adjacent overlay code in one disassembly slice. The corrected 0x80077B68 callback directly calls 0x80081060 (ID7 ASCII renderer) and 0x80081670 (graphics-record builder); neither direct function is the Resource120 CP932 wrapper.

No game binary, EPICA resources, text, translations, font BMP, atlas, metrics CSV or executable was modified.


## 2026-12-13 event-glyph bias status after correcting callback targets

The shared Resource120 CP932 text context is CTX = G+0x142C; its glyph-bias halfword is CTX+0x2A (G+0x1456). The original executable's descriptor initializer 0x8001942C is the documented direct writer for this field; the current Russian EXE patch changes its store at 0x800194B0 to store the value 1 prepared at 0x80019474.

The callback map has now been corrected using signed ADDIU, and the actual callback target bodies/direct descendants have been checked for this specific field:

- 0x8007F40C: object/packet path; calls 0x80033DA0 and 0x80016448. No CTX+0x2A write.
- 0x8007D69C (two registrations): object/packet path; calls 0x80033DA0 and 0x80016448. No CTX+0x2A write.
- 0x80077B68: calls the Resource-7 ASCII renderer 0x80081060 and geometry builder 0x80081670. The latter returns at 0x800818FC; the adjacent 0x80081904 → 0x80020028 text wrapper is a separate function. No CTX+0x2A write in the callback path.
- 0x80076FD4: per-slot graphics path; its only known CTX-related descendant is 0x800774AC. The previously user-analyzed 0x774AC/0x20814 contract writes a halfword to a selected child record at array-record+0x14, not to the context descriptor's own +0x2A glyph-bias field.

**Current bounded conclusion:** after the patched initializer writes 1, none of the five correctly resolved callback target bodies, nor the identified callback descendants relevant to text/graphics records, has a proven write to CTX+0x2A. The earlier proposed overwrites and event-loop re-entry paths attached to 0x8008F40C/0x8008D69C/0x80087B68 were false callback-address associations and are withdrawn.

**Not claimed:** this does not prove a dynamic runtime value for every frame or exclude every possible write through an unexamined pointer alias in unrelated code. The static result is that the verified initializer sets 1 and the corrected registered callback set does not provide a later glyph-bias writer. To prove the exact value at a particular combat glyph call would require a runtime trace or a complete global alias-aware store proof; no such runtime trace is available here.

No EXE, Resource-1, EPICA, text, translation, font BMP, atlas or metrics data changed.


## 2026-12-13 function-boundary correction — 0x800774AC belongs to 0x80077170, not callback 0x80076FD4

The previous callback summary incorrectly included the call to 0x800774AC in the body of callback 0x80076FD4. A callback-only disassembly and the full adjacent slice establish the exact boundary:

- Callback 0x80076FD4 begins with its 0x30-byte prologue and executes through its common epilogue.
- It restores RA and callee-saved registers, adds 0x30 to SP at 0x80077164, and returns with `jr $ra` at 0x80077168 (delay slot 0x8007716C).
- Its complete direct JAL target list before that return is: 0x80033ED0 (callsite 0x80077038), 0x80033DA0 (0x80077048), 0x80033DE0 (0x800770F4), 0x80033DA0 (0x80077130), and 0x80016448 (0x80077140).
- A separate function begins at 0x80077170 with a new 0x28-byte stack prologue. The call to 0x800774AC is at 0x80077214, inside this following function, not inside callback 0x80076FD4.

**Retractions:** withdraw both statements that callback 0x80076FD4 conditionally calls 0x800774AC and that its only CTX-related descendant is 0x800774AC. Those statements crossed the 0x80077168/0x80077170 function boundary. The 0x800774AC path belongs to the subsequent per-slot setup/producer function 0x80077170.

**Corrected callback conclusion:** the actual 0x80076FD4 callback's direct calls are graphics/object helpers only. It has no direct call to 0x800774AC, the CP932 parser, the event-text wrapper, or the event-command updater; no direct CTX+0x2A write is present in its bounded body. The separate 0x80077170 routine remains the previously studied per-slot producer and is not part of callback execution.

This also corrects the earlier callback-callgraph summary: 0x80076FD4 direct list is 33ED0, 33DA0, 33DE0, 33DA0, 16448 — without 774AC.

No game binary, EPICA resources, text, translations, font BMP, atlas, metrics CSV or executable was modified.


## 2026-12-14 static advance resolution — Resource120 CP932 messages versus the ID7 callback

### Confirmed: the actual per-glyph X step

The already-proven Resource120 dataflow and the ID5 cursor update now join at one concrete field:

- Event-bank resolver `0x800942F8` stores the selected block+3 CP932 pointer in event slot+0.
- Setup `0x800927B8` stores the same shared descriptor pointer `CTX = *(0x80066628)+0x142C` in event slot+4. Both event slots use this descriptor.
- Resource-1 text update `0x80093E5C → 0x800201D4 → 0x8001F1CC` passes that string and descriptor to the CP932 parser. Ordinary characters reach `0x8001EDF4`.
- At `0x8001EDF4`, `0x8001F078` reads signed halfword `CTX+0x2A`; `0x8001F080` adds it to the selected metric; `0x8001F084` adds that sum to current X at `CTX+0x18`; `0x8001F08C` stores the new X.

For an ordinary glyph, therefore:

`new_X = old_X + ID5_metric[lookup] + s16[CTX+0x2A]`

The metric is the unsigned byte addressed by the active ID5 descriptor's +0x08 table pointer plus the glyph lookup index. In the current Russian build, the table is at ID5 offset `0xD418`; the EXE threshold patch makes indices 0–751 use this table. Russian custom lookup ranges 564–596 and 612–644, and the custom punctuation marker range 658–679, are inside that range. Their configured metric byte is selected from the ID5 table populated from the metrics CSV.

### Confirmed: what the battle descriptor patch contributes

The two direct callers of `0x8001942C`, at `0x80017940` and `0x800188EC`, pass the actual shared descriptor `CTX = global_state+0x142C`. Within the initializer, `0x80019474` sets `$a2=1`; the current patch changes the store at `0x800194B0` from `sh $zero,0x2A($a0)` to `sh $a2,0x2A($a0)`.

Consequently, after this initializer in the current patched executable, the ordinary CP932 glyph step is:

`new_X = old_X + ID5_metric[lookup] + 1`

That is exactly one additional X pixel per ordinary glyph. It does not change `advance_px` in the user's CSV, the glyph bitmap, or the ID5 metric byte. It adds a descriptor-level cursor bias after the table lookup. In the unmodified executable the same initializer stored zero, so the step was just the metric byte.

The parser's ASCII space and line-feed branches remain special cases and do not use this ordinary-glyph formula. The 12-pixel line-wrap/draw-cell guard is also separate from the pen increment.

### Confirmed: corrected callback is not an input to this ID5 advance

The setter at `0x800786BC` constructs callback target `0x80077B68`, not `0x80087B68` (the low `ADDIU` immediate is sign-extended). The actual callback consumes the registered user-data buffer from the caller's stack and calls Resource-7 renderer `0x80081060` at `0x80077CB0`. That renderer emits ID7 ASCII sprites and advances its own cursor by six pixels per visible character.

This is a distinct rendering path:
- callback `0x80077B68 → 0x80081060`: ID7 ASCII sprite rendering, fixed six-pixel cursor step;
- event message `0x800942F8 → 0x800201D4 → 0x8001F1CC → 0x8001EDF4`: ID5 proportional CP932 rendering, metric-table byte plus descriptor bias.

The registered callback body does not call the ID5 parser/glyph helper and has no direct store to the shared descriptor bias or its X field. Its six-pixel ASCII step is therefore not added to, nor substituted for, the Resource120 CP932 glyph step. The previous analysis of `0x80087B68` is not applicable to this registered callback; the actual target and the signed-immediate correction above supersede it.

### Evidence boundary

**Confirmed statically:** the Resource120 string uses the shared ID5 descriptor; the per-character cursor update adds the metric-table byte and descriptor bias; the current initializer writes bias 1; and the corrected registered ID7 callback is a separate fixed-six-pixel route.

**Not claimed:** no emulator/runtime register capture was available, so this does not report a live `CTX+0x2A` sample from a particular combat frame. The result is the exact static mechanism and the value installed by the verified initializer, not a claim that every possible unexamined pointer alias in the whole program has been dynamically excluded.

No executable, EPICA resource, text bank, translation, font BMP, glyph map, atlas, or user metrics CSV was modified.


## 2026-12-14 event-slot cursor isolation — shared CTX does not imply a shared continuing X/Y

A separate base-EXE caller audit of `0x800201D4` establishes how the two Resource-1 event objects use the common render descriptor:

- Resource-1 setup `0x800927B8` stores the same `CTX=global_state+0x142C` pointer in both event objects at `0x80092818` and `0x800928A0`. It calls `0x8001FE88` separately for the two objects; each returned child index is stored in that object's `+0x08` field at `0x80092820` and `0x800928AC`.
- At base-EXE entry `0x800201D4`, `0x80020200` loads CTX from object+4, `0x80020208` loads the child-record-array pointer from CTX+0x38, and `0x80020214–0x80020210` use the selected object+8 index shifted by six to form the 0x40-byte child record.
- Before parsing, `0x80020428` and `0x8002042C` save the current shared-descriptor X/Y (CTX+0x18/+0x1A) in callee-saved registers. `0x80020430` loads the selected child record's halfword +0x0C into CTX+0x18; `0x8002043C` loads child +0x0E into CTX+0x1A.
- The normalized text is passed to `0x8001F1CC` at `0x8002048C`. On return, `0x80020530` and `0x80020534` restore the caller's original CTX+0x18/+0x1A values. The routine does not copy the resulting parser X/Y back into the child record's +0x0C/+0x0E fields in this path.
- Thus the glyph helper's per-character metric+bias updates accumulate in the descriptor only during this parser invocation. The wrapper brackets that scratch coordinate state with the selected child record's stored origin and restores the shared descriptor afterward. One event object's cursor does not remain in the shared CTX for the other object merely because both point to the same descriptor.

### Parser return value is glyph-count progress, not pixel advance

- `0x8001F1CC` initializes `$s4=0` at `0x8001F1E4`; the ordinary two-byte glyph path increments it at `0x8001F29C`, and the ordinary single-byte path increments it at `0x8001F304`. At `0x8001FA0C` it returns `$s4` in `$v0`.
- The ASCII-space and LF branches are handled separately and do not increment `$s4` at their branch sites. This count is therefore not the pixel width and must not be used as a substitute for the metric+bias X update.
- `0x800201D4` treats the returned value as progress/count: it appends it to the count list rooted at CTX+0x30, increments that list's count, and adds it to child-record +0x04 and event-object +0x12 (`0x80020498–0x800204AC`, `0x800204B4–0x800204BC`, and `0x800204E4–0x800204E8`). The pixel X movement remains the writes made by `0x8001EDF4` to CTX+0x18.

### Consequence and remaining question

**Confirmed:** two event objects share the descriptor pointer but have separately allocated child indices; each `0x800201D4` call selects the object's own child record, loads its +0x0C/+0x0E coordinate pair, parses using the shared descriptor, and restores the prior shared X/Y. The parser return is a glyph-count/progress value, not width.

**Not yet concluded:** whether another state/command path updates a selected child's +0x0C/+0x0E between successive parser batches, or whether the base coordinate deliberately remains fixed for the lifetime of that child. Do not infer this from the shared CTX pointer or from the object progress counter. Next trace only producers/writers of those two selected child-record fields as they relate to the repeated `0x93CE4` update paths; do not redo the prior slot/context setup or the excluded `0x205A8–0x2077C` and `0x1456` investigations.

No EXE, Resource-1, EPICA, text, translation, font BMP, atlas, or user metrics file was modified.


## 2026-12-14 critical correction — event-update routine 0x800201D4 commits the continuing child cursor

**Retraction of the immediately preceding cursor-isolation checkpoint:** the sentence stating that `0x800201D4` does not copy the resulting X/Y back into child-record `+0x0C/+0x0E` was incorrect. The earlier disassembly used the wrong PS-X EXE file-to-VA base for that specific pass. Rechecking the original EXE with its header load address `0x80010000` and file payload offset `0x800` confirms the following exact path.

### Confirmed instruction sequence in 0x800201D4

- The routine selects the child record using the event object's signed halfword index at object+8, scaled by the 0x40-byte child-record stride; the array base comes from CTX+0x38 (`0x800201FC–0x80020210`).
- Before parsing, it loads the selected child record's current X/Y from `+0x0C/+0x0E` into the shared descriptor CTX+0x18/+0x1A (`0x80020424–0x8002043C`).
- It invokes the CP932 parser at `0x8002048C`. The parser's returned ordinary-glyph count is received at `0x80020498` and used for progress accounting; it is not the final pixel width.
- After parser completion, it copies the resulting shared-descriptor X to selected child-record +0x0C at `0x8002051C`, and resulting Y to +0x0E at `0x80020528`.
- Only after those two child-record stores does it restore the prior shared-descriptor X/Y at `0x80020530` and `0x80020534`.

**Correct conclusion:** `0x800201D4` is a continuing-cursor update path. Each call resumes from the selected child record's saved +0x0C/+0x0E, processes the next text batch, and persists the resulting cursor back to the same fields. Restoring CTX afterwards only restores the shared scratch descriptor; it does not undo the child-record cursor update.

### Related fresh-text wrapper 0x80020028 → 0x80020050

A separate base-EXE wrapper establishes the initial coordinate/commit contract:

- `0x80020028` calls `0x80020050` and sets a3=0 in the JAL delay slot.
- `0x80020050` selects a child record with the same CTX+0x38 array and 0x40 stride. It loads the record's initial X/Y from +0x08/+0x0A into CTX+0x18/+0x1A (`0x80020090–0x800200A4`), then calls `0x8001F1CC` at `0x800200EC`.
- It stores final CTX X/Y into child +0x0C/+0x0E at `0x80020134`/`0x80020140`; because wrapper a3=0, it then restores the previous CTX X/Y at `0x80020144)/`0x80020148`.

Thus the two routines have complementary meanings: `0x20050` starts from the child's configured origin +0x08/+0x0A and commits the resulting cursor, while `0x201D4` resumes from the saved cursor +0x0C/+0x0E and commits the next batch. Both preserve the shared descriptor's caller X/Y after committing to the selected child.

### Confirmed caller-side repeated-update behavior

Resource-1 updater `0x80093CE4` directly invokes `0x800201D4` for the event slot selected by interpreter state+6:

- State 3 branch: if global flag word `0x80063AA8` bit `0x40` is clear, one call occurs at `0x80093E60`. If set, it clears the slot progress halfword at `0x80093E8C`, then calls the same slot repeatedly at `0x80093EA8`; the loop stops when the wrapper returns 1 or after four calls (`0x80093EB4–0x80093EC4)).
- State 4 branch: one call occurs at `0x80093F4C`; when flag bit `0x40` is set, three further calls to the same event object occur at `0x80093F84`, `0x80093FA4), and `0x80093FC4` (up to four calls in this update pass). The final wrapper result is checked against -1 at `0x80093FD0–0x80093FD4`.
- These are calls to the coordinate-committing `0x800201D4`, not directly to `0x8001F1CC`. Each completed parser batch commits its final cursor before the next call begins.

The parser's count returned from `0x8001F1CC` is consumed inside `0x800201D4` for queue/progress accounting (for example, child +0x04 and event-object +0x12); `0x800201D4` has its own continuation/completion return paths. Do not equate its caller-visible return status with the parser's glyph-count return or with a pixel width.

### Consequence for the advance investigation

**Confirmed:** Resource120 event text has persistent per-child cursor state across calls. For each ordinary glyph, `0x8001EDF4` adds the selected ID5 metric byte plus the current descriptor bias to CTX X; `0x800201D4` then saves the resulting X/Y back to the selected child record. Subsequent batches for that same event object resume from the saved coordinates. The one-pixel bias in the current Russian EXE patch therefore accumulates once per ordinary glyph across batch boundaries; it is not discarded when the shared descriptor is restored.

**Retraction:** withdraw the previous claim that `0x800201D4` only reads child +0x0C/+0x0E and does not update them. Its stores at `0x8002051C` and `0x80020528` prove the opposite.

No executable, Resource-1 overlay, EPICA resource, text, translation, font BMP, atlas, or user metrics file was modified during this correction.


## 2026-12-14 same child identity confirmed across repeated 0x93CE4 parser batches

The repeated calls discussed above do not merely reuse a common context pointer; they resolve the same event object and the same child-record index throughout each bounded batch loop.

- `0x80093CE4` keeps the event interpreter object at `state+0x122C`. The selected event-slot number is read from halfword `interpreter+0x06`; for each parser call, the routine recomputes `event_object = state + slot_index*0x18 + 0x14AC` and passes that same object pointer to `0x800201D4`.
- In state 3's repeated branch, the event-object address is recalculated from the same `interpreter+0x06` value at `0x80093E98–0x80093EA8` on each iteration. In state 4's repeated branch, it is recalculated at `0x80093F74–0x80093F84`, `0x80093F94–0x80093FA4), and `0x80093FB4–0x80093FC4`.
- `0x800201D4` reads the child index from `event_object+0x08` at `0x800201FC`, scales it by `0x40), and selects the child record under CTX+0x38.
- A complete direct store screen of `0x800201D4–0x800205A4` finds no store to `event_object+0x08` through its object base register `$s0`. The updater `0x80093CE4` also contains no direct store to its interpreter's selected-slot field `+0x06). There is no intervening call between the repeated `0x201D4` invocations that could replace either selector.

**Confirmed within these call loops:** each iteration selects the same event object and the same child record. Combined with the corrected writeback at `0x8002051C/0x80020528`, this proves the next batch resumes from the cursor committed by the previous batch for that same child. This is bounded to the repeated paths in `0x80093CE4`; it is not a global alias-aware proof that no unrelated code can replace a slot selector outside those loops.

No executable, Resource-1 overlay, EPICA, text, translation, font BMP, atlas, or user metrics data was modified.


## 2026-12-14 CP932 batch return values separated from glyph count and pixel width

The corrected `0x800201D4` body exposes two independent return domains that must not be conflated.

### Inner parser result

- `0x8001F1CC` returns the ordinary-glyph count in `$v0`. The update wrapper receives this at `0x8002048C/0x80020498`.
- `0x800201D4` uses that count for progress/queue bookkeeping and for advancing the object's processed-text counters; the pen-X movement is performed separately by `0x8001EDF4` through the metric+bias update. The parser result is not pixel width.

### Outer wrapper status

The caller-visible return from `0x800201D4` is not that parser count:

- **0:** the common path returns `$s4`, initialized to zero at `0x80020248), when the normalized source still has remaining bytes.
- **-1:** an already-empty source takes the direct return at `0x8002024C–0x80020250`; otherwise the post-normalization terminator check at `0x80020410–0x80020420` sets `$s4=-1`, which is returned through `0x80020578).
- **1:** the special branch at `0x800202A0–0x800202B8` decrements event-object halfword +0x16. If the decremented value remains nonzero, control exits through `0x8002057C` with `$v0=1` supplied in the branch delay slot. The exact higher-level semantic name of this +0x16 counter remains open; record only the proved condition.

### How Resource-1 uses the outer status

- In state 3 of `0x80093CE4`, the bit-`0x40` branch at `0x80093E70–0x80093EC4` repeats the same event-object update until its return is exactly 1 or the loop has made four calls. Thus 0 and -1 are not mistaken for the special early-stop status.
- In state 4, `0x80093F4C` performs an initial update. If bit-`0x40` is set, the routine makes three additional calls at `0x80093F84), `0x80093FA4), and `0x80093FC4`; after the last call it tests the wrapper result for -1 at `0x80093FD0–0x80093FD4`.
- These are decisions on the outer wrapper status. The glyph count is consumed inside `0x800201D4`; neither loop compares a pixel-width value.

**Confirmed distinction:** ordinary-glyph count (inner parser result), X/Y advance (metric byte + descriptor bias per ordinary glyph), and event-update status (outer `0x201D4` return) are three separate quantities.

**Open:** semantic name/purpose of event-object halfword +0x16 beyond its exact decrement/nonzero return-1 condition. Do not assign it a meaning such as “line”, “page”, or “batch length” without further producer/consumer evidence.


## 2026-12-14 event-object +0x16 counter — exact local contract, producer still open

The special return status 1 from `0x800201D4` is controlled by a halfword in the event-object itself, not by the child-record cursor or the parser's glyph count.

- The routine tests event-object halfword `+0x16` at `0x8002027C` and again at `0x800202A0`.
- If it is nonzero, `0x800202A8` decrements it and `0x800202AC` stores the decremented value back to the same event-object+0x16 field.
- If the decremented value is still nonzero, the branch at `0x800202B4` exits through `0x8002057C` with return value 1 provided in the delay slot at `0x800202B8`.
- If the decrement reaches zero, the routine clears event-object+0x14 at `0x800202BC` and continues through the normal update path.
- Separately, when event-object+0x12 equals -1, the initialization branch at `0x8002021C–0x80020230` clears event-object+0x14 and +0x16 before proceeding. Resource-1 setup also explicitly clears +0x16 for the first event slot at `0x80092804`.

**Confirmed local contract:** +0x16 behaves as a decrementing nonzero counter for this branch; it causes status 1 only when its post-decrement value remains nonzero. When the object's +0x12 sentinel indicates initialization, +0x14/+0x16 are reset to zero.

**Open:** the positive-value producer for Resource120 event-object+0x16 has not been identified, and the field's higher-level semantic name is not assigned. The checked direct caller loop `0x80093CE4` does not write the event object's +0x16; it only calls `0x800201D4`. Do not infer this is a line count, page count, frame delay, or message length until a producer is traced. Preserve the exact instruction-level condition above.

No executable, Resource-1 overlay, EPICA, text, translation, font BMP, atlas, or user metrics data was modified.


## 2026-12-14 bounded Resource-1 store-candidate audit — 0x14C4 offset collision excluded

The direct-store candidate scan for the unresolved Resource120 event-object halfword +0x16 found two instructions with immediate +0x14C4, but their base pointer provenance is a different indexed object family.

### Actual event-object addresses

Resource-1 setup/resolver evidence defines the two event objects as:
- object 0: `G + 0x14AC`, with `G = *(0x80066628)`;
- object 1: `G + 0x14C4`.

Their respective +0x16 fields are therefore `G+0x14C2` and `G+0x14DA`. The event updater passes these event-object pointers to `0x800201D4`; that routine's direct +0x16 decrement/clear behavior remains the only confirmed mutation contract so far, in addition to the explicit slot-0 zero initialization at `0x80092804`.

### Candidate stores 0x80070444 and 0x80070500 — different object base

Both stores are in Resource-1's large indexed-object command processor beginning at `0x8006F53C`. Its prologue and address construction establish:

- `0x8006F544`: incoming object index is retained in `$fp`.
- `0x8006F564`: `$s4 = *(0x800A8398)`, a different global pointer slot from the event updater's `*(0x80066628)`.
- `0x8006F54C–0x8006F590`: computes the indexed object base as `$s1 = $s4 + index*0x23E0 + 0x288`.
- In the command branches around `0x80070414–0x80070444` and `0x80070450–0x80070500`, the code selects one of two object indices from `$fp` and the command operand, recomputes `$s4 + selected_index*0x23E0 + 0x288`, and stores at that calculated object base +0x14C4. The adjacent stores at +0x14C0 and the paired +0x14C4 value are part of the same indexed-object record.
- This is not the event-object address formula `G + event_slot*0x18 + 0x14AC`. Matching +0x14C4 as a numeric displacement does not establish pointer aliasing. The computed root, slot stride, and fixed object sub-offset are different.

Related loads at `0x80070CD0`, `0x80070CE0`, `0x80070D10), `0x80070D6C–0x80070DA8` also use this indexed-object base, so they do not supply a Resource120 event-object +0x16 producer either.

### Other direct +0x16 store candidates screened by base construction

The remaining Resource-1 immediate-`+0x16` stores examined in the same aligned scan resolve to other bases:
- `0x8007A794`, `0x8007AE04`, `0x8007BFAC`, `0x8007C8E4`, `0x8007DD70`, `0x8007EB6C), and `0x8007F550` form the generic shared rendering descriptor at `state+0x142C`; those are descriptor fields, not event-object+0x16.
- `0x800770C8` writes into a per-item graphics/draw record in callback `0x80076FD4`.
- `0x8007BBF8` writes a graphics record at the computed `$s0) base.
- `0x8007C364` writes a descriptor/packet record rooted at `$s1 = $s4+0x42D0`.
- `0x800860F0` writes a 0x2C-stride draw record; its base is computed from the Resource-1 W_FONT/cache path.
- `0x800869A8` is in the generic descriptor child-record helper `0x8008690C`; its `a3) is copied from incoming `a1), and the caller xrefs at `0x8006D2D8/0x8006D2F0` pass descriptor `s1 = state+0x240`, not either Resource120 event object.
- `0x80086C28` compacts 0x40-stride child records through the descriptor child-array pointer at argument `a1+0x38); it is a child-array link-field operation, not a write to event-object+0x16.

**Bounded result:** the aligned Resource-1 stores with immediate +0x16 that were identified do not establish a positive-value write to the Resource120 event-object halfword. The +0x14C4 stores are proven different indexed-object fields; the context/graphics/cache stores have separately established bases. The only confirmed Resource120 event-object +0x16 mutations remain the local decrement/reset in `0x800201D4` and slot-0 setup zero at `0x80092804`.

**Remaining open boundary:** this is a bounded direct-instruction/base-provenance audit of Resource-1 candidates. It does not exclude a write through a pointer alias in another overlay or an indirect helper not yet traced. Do not convert the negative scan into a whole-program no-writer claim.

No executable, Resource-1, EPICA, text, translation, font BMP, atlas, or user metrics data was modified.


## 2026-12-14 critical base-identity corrections — apparent +0x16 writes are not Resource120 event-object writes

This checkpoint corrects three earlier candidate classifications. The decisive distinction is the base register, not the numeric displacement.

### Retraction 1: 0x80092804 is CTX+0x16, not event-object+0x16

In Resource-1 setup function `0x800927B8`:
- `0x800927F8` forms event object 0 at `s6 = G+0x14AC), where `G=*(0x80066628)`.
- `0x800927FC` independently forms shared render descriptor `s0 = CTX = G+0x142C`.
- `0x80092804` executes `sh zero,0x16(s0)`; this is `CTX+0x16 = G+0x1442`, not event object 0 +0x16 (`G+0x14C2`).
- Event object 0 is passed to the child initializer at `0x80092814); child index is stored at object+8 at `0x80092820). The `+0x16` field of that event object is not explicitly written by this instruction.
- The second event object is formed as `G+0x14C4` at `0x80092878`; the same CTX is passed in its object+4 at `0x800928A0`.

**Retraction:** withdraw the previous statement that Resource-1 setup explicitly zeroes event-slot 0's object+0x16 at `0x80092804`. It zeroes the shared descriptor's +0x16 field.

### Retraction 2: 0x8009333C and 0x800933F8 write the event interpreter, not an event object

Resource-1 dispatcher `0x80092E5C` loads `G=*(0x80066628)` into `$s2` at `0x80092E68), then sets `$s1=G+0x122C` at `0x80092E80`. This is the event-command interpreter state.

- `0x8009333C` is `sh v1,0x16($s1)` and therefore writes `G+0x1242`.
- `0x800933F8` writes the same `$s1+0x16` field from a later branch.
- The selected Resource120 event objects are separately `G+0x14AC` and `G+0x14C4); their +0x16 fields are `G+0x14C2` and `G+0x14DA`. The interpreter stores are not aliases of either event-object field.

### Other cross-overlay candidate bases

- Resource-3 stores at `0x800818E0`, `0x800818F0), and `0x80081ACC` use a table rooted at Resource-3 global `0x80086148`. Its initializer stores the return from heap allocator wrapper `0x80015FCC` at `0x8007FC90`; that wrapper allocates through `0x80013418`. The callers of `0x80081830` pass an index; the function computes a separate indexed-table address from this allocated root using `0x40D48 + index*0x5C00`. No pointer alias from this allocation to `G) or either Resource120 event object is established. Do not treat matching +0x14C2/+0x14C4/+0x14DA offsets as an event-object write.
- Resource-0 records updated at `0x80079910` and `0x80079AB8` are addressed through `t0 = *(0x8009FC8C) + index*0x28`. The pointer at `0x8009FC8C` is initialized from the heap allocator wrapper `0x80081F78 → 0x80013418` at `0x80081234`; it is a separate 0x28-stride allocated record pool. The calls to `0x8007983C` come from `0x80077B20` and `0x8007A0E4`, which pass a record index, not a Resource120 event-object pointer. The +0x16 fields in this pool do not prove an event-object write.
- Resource-1 descriptor writes around `0x80092AE4`, `0x80092B90), and `0x80092D54` are based on draw/rectangle records derived from `state+0x1384), not the event-object addresses. Resource-1 writes at `0x80095594` and `0x800965C8` are based on `CTX=G+0x142C), so they target CTX+0x16. These are not object+0x16.
- Resource-2 immediate-`+0x16` stores inspected in this pass target local geometry/draw descriptors or a separately initialized child descriptor; no event-object pointer provenance was established.

### Corrected bounded result

The exact Resource120 event-object fields remain `G+0x14C2` and `G+0x14DA`. The candidate stores above have now been assigned different bases and are explicitly excluded from the event-object producer list.

**Retract:** the previous handoff/status reference to `0x80092804` as an explicit zero of event-object+0x16 is wrong; it is CTX+0x16. This also means the positive-value producer/initial value of each event object's +0x16 remains open. The only event-object+0x16 mutation directly confirmed in the earlier wrapper audit is the conditional decrement/clear inside `0x800201D4`; do not infer an initial value or semantic name from it.

**Next:** continue only through dataflow paths that actually carry either event-object pointer (from `0x800942F8` / `0x80093CE4`) into a writer or indirect helper. Do not resume generic +0x16 offset matching or revisit the already closed context/slot/prefix, `0x800205A8–0x8002077C), or `0x1456` passes.

No EXE, Resource-1/2/3/0 overlay, EPICA, text, translation, font BMP, atlas, or user metrics data was modified.


## 2026-12-14 direct-call census — generic 0x800201D4 clients outside Resource-1

An aligned JAL-target scan of the decoded fixed-window overlay payloads `resource0.bin` through `resource3.bin` was followed by caller-side argument reconstruction for the direct references to base-EXE wrapper `0x800201D4`.

### Confirmed Resource-1 event-object callers

The only direct JAL sites to `0x800201D4` in Resource-1 are:
`0x80093E60`, `0x80093EA8`, `0x80093F4C`, `0x80093F84`, `0x80093FA4), and `0x80093FC4`.

Each uses the same pointer construction in its delay slot:
`a0 = G + (u16[interpreter+6] * 0x18) + 0x14AC`, with `G=*(0x80066628)`.
This is the already-established selected Resource120 event-object array. No other direct JAL caller of `0x800201D4` was found in the Resource-1 payload.

### Resource-0 callers — different pointer sources in the inspected callsites

Resource-0 contains 12 direct JAL callsites:
`0x8006F364`, `0x80071440`, `0x80077238`, `0x800772E8`, `0x80077304`, `0x800774D4`, `0x8007DAB8`, `0x8007DB40`, `0x8007DB78`, `0x80081B68`, `0x80084AA8), and `0x8008A388`.

Exact arguments established for the first three caller families:
- `0x8006F364`: delay slot passes `a0=s5+0x5C). In the containing Resource-0 function `0x8006DCD0`, `0x8006DCE0` loads `s5=*(0x8009FC50)`.
- `0x80071440`: delay slot passes `a0=s4+0x5C). Function entry `0x8007138C` loads `s4=*(0x8009FC5C)` at `0x80071398`.
- `0x80077238`, `0x800772E8), and `0x80077304`: each passes `a0=s2+0x58). Their containing function `0x80076FE4` loads `s2=*(0x8009FC68)` at `0x80076FF0`. The adjacent `0x800774D4` lies in the same Resource-0 text-update region and uses the same `s2+0x58) object.

These caller-side roots are distinct global pointer slots from Resource120's `*(0x80066628)`; the corresponding callsites do not construct the Resource120 event-object expression `G + slot*0x18 + 0x14AC`. This is pointer-provenance evidence, **not** a whole-program proof that values loaded from the different global slots can never alias the same allocation.

The remaining Resource-0 callsites use computed pointers based on their local `s2`/`s0` structures and indexed subranges (including 0x18-byte index scaling with constants `0xEA80/0xEAB0)); their complete root/alias chains are not yet closed. They must not be reclassified as Resource120 event objects from the numeric stride or the common callee alone.

### Resource-2 / Resource-3 direct-call result

The aligned direct-JAL scan found no call to `0x800201D4` in the decoded Resource-2 or Resource-3 payloads. These overlays do contain direct callers of the fresh-text wrapper `0x80020028`, but those are not direct references to the cursor-update wrapper and do not by themselves establish any write to Resource120 event-object+0x16.

### Scope and next action

**Confirmed:** all six direct Resource-1 callers of `0x800201D4` are the selected Resource120 event-object path; the other 12 direct callers reside in Resource-0 and use different caller-side object expressions in the families above; no direct callers were found in Resource-2 or Resource-3.

**Open:** resolve the roots/alias chains for the remaining computed Resource-0 callers only if they can carry the actual Resource120 event-object pointer. The next useful test is whether any caller receives/stores a pointer derived from `G+0x14AC` or `G+0x14C4`; do not infer alias from `+0x5C`, `+0x58`, `0xEA80), or a 0x18 stride alone. No binary or user asset was modified.


## 2026-12-14 Resource-0 direct-call roots closed — all 12 callers use separate overlay-owned records

The remaining computed Resource-0 call arguments to `0x800201D4` are now traced to their containing functions and global roots. They do not construct the Resource120 expression `G + slot*0x18 + 0x14AC`; the root allocations are separately initialized by Resource-0 code.

### Heap-backed pool at global 0x8009FC8C

Resource-0 initializer at `0x8008409C` requests `0x18BBC` bytes through allocator wrapper `0x80081F78` (call at `0x800840BC)); the returned pointer is initialized and stored to global `0x8009FC8C` at `0x800840D8`.

The following direct cursor-update callers use this pool:
- `0x8007DAB8`, `0x8007DB40), `0x8007DB78`: containing function `0x8007CBCC` loads `s2=*(0x8009FC8C)` at `0x8007CBE0`; the callers form object addresses under this root using indexed 0x18-byte records and offsets `0xEA80/0xEAB0`.
- `0x80081B68`: containing function `0x80081AE4` loads `s0=*(0x8009FC8C)` at `0x80081B04`; the call delay slot adds the computed indexed offset to this root.
- `0x80084AA8`: containing function `0x800842EC` loads `s2=*(0x8009FC8C)` at `0x800842FC`; its delay slot passes the indexed object under this root.
- `0x8008A388`: containing function `0x80089CD4` loads `s2=*(0x8009FC8C)` at `0x80089CE4`; its delay slot likewise passes the indexed object under this root.

These are six of the twelve Resource-0 direct calls; they all consume the same overlay-owned heap pool. The indexed 0x18 stride alone is not evidence that these are the two Resource120 event objects.

### Three separate Resource-0 pointer pools

The other six Resource-0 calls resolve to three separately initialized roots:

- **Global 0x8009FC50:** allocator call at `0x8006F63C` requests `0x490` bytes via `0x80015FCC` and stores the result at `0x8006F640`. Function `0x8006DCD0` loads this pointer into `s5` at `0x8006DCE0`; caller `0x8006F364` passes `s5+0x5C`.
- **Global 0x8009FC5C:** allocator call at `0x80070AD4` requests `0x8A0` bytes via `0x80015FCC` and stores the result at `0x80070AD8`. Function `0x8007138C` loads it into `s4` at `0x80071398`; caller `0x80071440` passes `s4+0x5C`.
- **Global 0x8009FC68:** allocator call at `0x80075A14` requests `0x1B50` bytes via `0x80015FCC` and stores the result at `0x80075A18`. Function `0x80076FE4` loads it into `s2` at `0x80076FF0`; calls `0x80077238`, `0x800772E8`, `0x80077304), and `0x800774D4` pass `s2+0x58`.

All 12 Resource-0 direct caller arguments are therefore assigned to Resource-0's own heap-backed object roots (FC50, FC5C, FC68, or the FC8C indexed pool). None of these callsites explicitly derives its argument from `G=*(0x80066628)` or from the Resource120 event-object formulas `G+0x14AC)/`G+0x14C4`.

### Corrected bounded caller census

- Resource-1: six direct calls; all pass the selected Resource120 event object `G + slot*0x18 + 0x14AC`.
- Resource-0: twelve direct calls; all arguments trace to the four Resource-0 heap-backed roots above.
- Resource-2 and Resource-3: no direct JAL caller of `0x800201D4` found in the aligned scan.

**Conclusion:** the generic wrapper has 18 direct overlay callsites in the scanned payloads, but only the six Resource-1 calls are confirmed as Resource120 event-object operations. The 12 Resource-0 calls are a separate family of Resource-0-owned text objects. This classifies direct caller provenance; it does not prove that no indirect alias or externally shared pointer could ever cross these subsystems.

**Next:** the positive/initial writer for Resource120 event-object+0x16 remains open. Do not spend another pass on Resource-0's separate object pools unless an exact pointer transfer to `G+0x14AC)/`G+0x14C4` is found. Preserve the existing exclusion of `0x800205A8–0x8002077C` and `0x1456`.

No executable, Resource-0/1/2/3 payload, EPICA, text, translation, font BMP, atlas, or user metrics data was modified.


## 2026-12-14 correction — positive event-object +0x16 value is produced inside 0x800201D4

**Retract the preceding open conclusion** that the positive/initial value producer for Resource120 event-object+0x16 was not found. The full correctly mapped base-EXE body of `0x800201D4` contains both the positive-value assignment and the later decrement.

### Exact producer and condition

After selecting child record
`child = *(CTX+0x38) + (u16[event_object+0x08] << 6)`,
the routine executes:

- `0x80020254`: loads signed halfword `child+0x0E`.
- `0x80020258`: loads signed halfword `child+0x12`.
- `0x8002025C`: loads signed halfword `event_object+0x0C`.
- `0x80020260–0x80020264`: computes `sum = child[+0x0E] + child[+0x12]` and tests whether `event_object[+0x0C] < sum) using signed `slt`.
- If that condition is true, `0x80020270` loads unsigned halfword `event_object+0x10`; delay-slot instruction `0x80020278` stores it to `event_object+0x16`.

This is a direct write through the exact event-object pointer in `$s0), not a same-offset candidate on another structure.

### Follow-on countdown and child progress update

When event-object+0x16 is nonzero:
- `0x8002028C–0x8002029C` loads child+0x12, subtracts child+0x0E, and stores the remainder back to child+0x12.
- `0x800202A0–0x800202AC` reads event-object+0x16, decrements it, and stores it back.
- If the post-decrement value remains nonzero, `0x800202B4` exits with wrapper status 1 (`$v0=1` in delay slot `0x800202B8`).
- If it reaches zero, `0x800202BC` clears event-object+0x14 and control continues through the normal update path.

Thus +0x16 is loaded from event-object+0x10 when a signed child-progress threshold is crossed, then consumed as a decrementing per-object counter across subsequent wrapper invocations. The Resource-1 setup observed earlier writes 8 to event-object+0x10 for both event slots (`0x80092840)); that is the value copied into +0x16 whenever the threshold branch is taken. Do not assign a semantic label such as “line count”, “page count”, or “delay” without tracing the meaning/producers of child+0x0E/+0x12 and event+0x0C/+0x10.

### Initialization branch

Separately, when event-object+0x12 is -1:
- `0x80020224` clears event-object+0x14.
- `0x8002022C` clears event-object+0x16.
- `0x80020230` initializes event-object+0x12 from the selected child record's +0x02 field.

This branch is the exact reset path; the earlier retractions remain in force:
- `0x80092804` writes CTX+0x16, not event-object+0x16.
- `0x8009333C/0x800933F8` write interpreter+0x16, not event-object+0x16.
- The Resource-0/2/3 same-offset candidate stores remain separately rooted and are not aliases of either event object.

**Corrected conclusion:** event-object+0x16 has an in-function producer in `0x800201D4`: conditional copy from event-object+0x10 under the signed child-progress comparison. The field is subsequently decremented and can cause status 1 while nonzero. Its semantic role still depends on the meanings and producers of child+0x0E/+0x12 and event+0x0C/+0x10.

### Next

Trace only the data producers for the exact fields used by this comparison and initialization:
- event-object+0x0C and +0x10 (currently setup writes 0x42/0xE3 and 8);
- selected child-record +0x02 (initial value copied to event-object+0x12);
- selected child-record +0x0E and +0x12 (signed threshold/progress inputs).

Use the already established selected child-record pointer and caller dataflow; do not redo context/slot creation, `0x800205A8–0x8002077C), or `0x1456` scans.

No executable, Resource-1, EPICA, text, translation, font BMP, atlas, or user metrics file was modified.


## 2026-12-14 event-object +0x12 progress cursor — parser glyph count is accumulated and bounded to a child range

The corrected `0x800201D4` continuation after `jal 0x8001F1CC` gives the exact update rule for event-object+0x12.

- `0x80020494–0x80020498`: loads the current event-object+0x12 into `$v0) and receives the inner parser's ordinary-glyph count in `$v0) from the call result; the count is moved to `$a1).
- `0x8002049C–0x800204A8`: increments the context-associated count-list index at CTX+0x30 and records the parser glyph count in that list.
- `0x800204B0–0x800204BC`: increments selected child-record+0x04 by the parser glyph count; clamps it to child-record+0x06 if the accumulated value exceeds that bound.
- `0x800204DC–0x800204E8`: reads event-object+0x12, adds the ordinary-glyph count, and stores the result back to event-object+0x12.
- `0x800204F0–0x80020510`: computes the upper bound `child+0x06 + child+0x02). If the new event-object+0x12 is not below this bound, delay-slot store `0x80020510` resets event-object+0x12 to child+0x02.

The same function's first-use path at `0x80020214–0x80020230` initializes event-object+0x12 from child+0x02 when the field is -1. Thus the event-object field is maintained within the half-open range beginning at child+0x02 and ending at child+0x02+child+0x06; parser glyph-count progress advances it, and reaching the upper bound resets it to the range start.

**Confirmed arithmetic, semantic limit:** this is a bounded progress/index cursor updated by the number of ordinary glyphs processed. Do not equate it with pixel X advance or assign a higher-level name (animation frame, page, or line) without tracing the string/child-table producer.

This cursor is separate from the event-object+0x16 countdown:
- +0x12: initialized from child+0x02, incremented by parser glyph count, wrapped to child+0x02 at child+0x02+child+0x06.
- +0x16: conditionally loaded from event-object+0x10 when signed `child+0x0E + child+0x12 > event+0x0C`, then decremented while nonzero.

The latter comparison uses **child-record+0x12**, not event-object+0x12; those are different bases and different fields. Preserve that distinction.

No executable or game/user asset was modified.


## 2026-12-14 effect of event-object+0x16 on actual text output — parser is skipped during the countdown

The control-flow position of the event-object+0x16 branch determines its effect on visible text progression:

- `0x8002027C` reads event-object+0x16 after the optional threshold-triggered load from event+0x10.
- If the value is nonzero, `0x8002028C–0x800202AC` updates the selected child progress field and decrements event-object+0x16.
- If the post-decrement value remains nonzero, `0x800202B4` branches directly to the wrapper epilogue path at `0x8002057C`, returning status 1. This path is **before** the normal text-normalization loop at `0x800202D8) and before the parser call at `0x8002048C). No new glyph batch is submitted on that invocation.
- If the countdown reaches zero, `0x800202BC` clears event-object+0x14 and control falls through to `0x800202C0) and then the normal text-processing path beginning at `0x800202D8).

**Confirmed rendering consequence:** event-object+0x16 is a parser-update gate/countdown, not an X-advance term. While its post-decrement value remains nonzero, the wrapper returns early and does not call `0x8001F1CC`; therefore there is no new per-glyph advance in that update. Once the counter reaches zero, parsing resumes and ordinary glyph X movement is still governed only by the ID5 metric byte plus the shared descriptor bias inside `0x8001EDF4`.

This separates three effects:
1. Per-glyph cursor movement: `ID5_metric[lookup] + signed CTX+0x2A`.
2. Parser progress/index: event-object+0x12, advanced by parser glyph count and wrapped to the child range.
3. Update pacing: event-object+0x16, conditionally loaded from event+0x10 and decremented; nonzero post-decrement skips parser execution for that invocation.

The counter's exact high-level semantic name remains open; “pause/cooldown” is a behavioural description of the early-return effect, not an assigned game variable name. No executable, overlay, EPICA, text, translation, font BMP, atlas, or user metrics data changed.


## 2026-12-14 child-record +0x12 writer candidate 0x8008690C excluded by descriptor-root identity

A real writer of a child-record +0x12 field was inspected as a candidate for the selected Resource120 child record. It is not a proven writer to that event child.

- Helper `0x8008690C` receives a descriptor pointer in `a1), copies it to `a3) at entry, and selects a 0x40-stride child record using the index in halfword `descriptor+0x00` and the child-array pointer at `descriptor+0x38`.
- At `0x80086958–0x8008695C`, it writes zero to selected child-record+0x10 and +0x12. It also initializes selected child fields +0x08/+0x0A/+0x1C/+0x1E and other descriptor metadata.
- Its only two direct JAL callers are `0x8006D2D8` and `0x8006D2F0`. In their containing Resource-1 setup function, `0x8006CD00` sets `s1=a0); the caller entry at `0x8006D1A0` computes `s1 = *(0x800A8398) + 0x240` at `0x8006D1E0`, then both calls pass `a1=s1`.
- The Resource120 event text context is separately `CTX=*(0x80066628)+0x142C`; its selected child array is `CTX+0x38`. The two `0x8690C` callers pass descriptor `state+0x240`, not the Resource120 CTX. No pointer transfer alias between these descriptors is established.

**Bounded exclusion:** `0x8008690C` is a real initializer of child-record+0x12, but for the descriptor-rooted child array at `state+0x240). It does not explain the value of child+0x12 for the selected Resource120 event object.

This confirms only those two direct callers. It is not a global alias proof for every dynamic/indirect call to the helper; no such Resource120 call was identified in the current direct-call graph.

**Next boundary:** the direct Resource120-specific producer of child+0x12 has not been independently identified outside the already user-reviewed `0x800205A8–0x8002077C` range. Do not re-disassemble that range or infer that the different descriptor's zero store applies to Resource120. Preserve the exact comparison and field-base distinction.

No executable or game/user asset was modified.


## 2026-12-14 global-state allocation confirms initial zero baseline for both Resource120 event-object +0x16 fields

The base-EXE global state block has a direct, instruction-level allocation and zero-fill path.

### Constructor and caller chain

- Base-EXE routine `0x80019B7C` directly calls state constructor `0x80017530` at `0x80019B8C).
- A full aligned direct-JAL xref scan of the PS-X EXE finds one direct caller of `0x80019B7C`: `0x80029050). At that callsite, `a0=sp+0x10) is supplied in the delay slot at `0x80029054`.
- Thus the confirmed direct chain is `0x80029050 → 0x80019B7C → 0x80017530`. This is a direct-call reachability statement; it does not attempt to name the higher-level owner of the outer routine.

### Allocation and zero-fill

Inside `0x80017530`:
- `0x800175A4–0x800175AC` prepares allocation size `0x9B164).
- `0x800175B0` calls allocator `0x80013418`; delay-slot instruction `0x800175B4` supplies the allocator's alignment/owner argument.
- `0x800175B8` moves the returned base pointer into `a0); `0x800175BC–0x800175C0` prepares `a1=0x9B164).
- `0x800175C8` calls helper `0x800300F0); its delay slot at `0x800175CC` stores the same allocated base into global pointer slot `0x80066628`.
- The helper `0x800300F0` returns the input base in `v0) and loops from `0x80030108): `sb zero,0(a0)`, decrement remaining byte count at `0x8003010C`, advance pointer at `0x80030114`, and repeat while the count remains positive. This is an exact bytewise zero-fill of `0x9B164` bytes, not merely an initialization of a few header fields.

### Event-object field baseline

The two Resource120 event objects are:
- object 0: `G+0x14AC`; its +0x16 halfword is `G+0x14C2`;
- object 1: `G+0x14C4`; its +0x16 halfword is `G+0x14DA).

Both offsets lie inside the freshly allocated `0x9B164)-byte state block. Therefore, immediately after the `0x800300F0` zero-fill completes, both event-object+0x16 halfwords are zero. This supplies a confirmed allocation-time initial baseline without re-opening the previously reviewed text/context/slot setup or any user-excluded instruction range.

### Evidence boundary

**Confirmed:** the direct constructor call chain, allocation size, global-base assignment, complete byte-zero loop, and zero baseline of both event-object+0x16 fields immediately after allocation.

**Not claimed:** this does not assert that these fields remain zero through every subsequent initialization/update function. The already-established `0x800201D4` threshold branch can later copy event-object+0x10 into +0x16; any other later alias write is not ruled out merely by the allocation baseline. Treat this finding as an initial-state proof only.

No executable, Resource-1/2/3/0 overlay, EPICA, text, translation, font BMP, atlas, or user metrics data was modified.


## 2026-12-14 vertical-coordinate interpretation of the event+0x0C threshold

The existing, user-reviewed wrapper evidence assigns a precise role to child-record +0x0E without reopening the excluded implementation range:

- Fresh-text wrapper `0x80020050` loads child+0x0A into descriptor Y (CTX+0x1A) at `0x800200A4), then stores the parser's resulting CTX Y back to child+0x0E at `0x80020140`.
- Continuing-text wrapper `0x800201D4` resumes by loading child+0x0E into CTX+0x1A at `0x8002043C`, and commits the resulting Y back to the same child+0x0E field at `0x80020528`.

**Confirmed field role:** for the text child records used by these wrappers, child+0x0E is the saved Y coordinate of the text pen. This is supported by its explicit transfer to/from CTX+0x1A, the descriptor's Y field.

The separate event-object+0x16 threshold therefore has the structural form:

`saved_text_Y + child[+0x12] > event[+0x0C]`

with signed halfword comparison. This is not a glyph-X-advance comparison.

### Matched initial vertical offsets

The existing Resource-1 setup findings provide these per-slot values:
- Event slot 0: descriptor initial Y = `0x13`; event-object+0x0C = `0x42`.
- Event slot 1: descriptor initial Y = `0xB4`; event-object+0x0C = `0xE3`.

Both differences are identical:
- `0x42 - 0x13 = 0x2F` (47);
- `0xE3 - 0xB4 = 0x2F` (47).

**Inferred, not Confirmed:** event-object+0x0C is likely a per-slot Y threshold/boundary offset 47 pixels below the corresponding initial text Y. The exact stored constants and arithmetic are confirmed; assigning the semantic label “bottom edge”, “line limit”, or “box height” requires tracing the producer/consumer meaning of child+0x12 and the event layout. Keep the label open.

### Consequence

The +0x16 gate is tied to vertical text-progress state, not the ordinary glyph advance:
- ordinary character advance changes CTX X by ID5 metric + CTX bias;
- child+0x0E stores the continuing text Y coordinate;
- child+0x12 supplies an additional signed halfword in the vertical threshold comparison;
- event+0x16 loads the event's configured +0x10 value (8) when that threshold is crossed, then gates subsequent parser invocations through early return.

No attempt was made to identify the producer of child+0x12 inside the user-excluded `0x800205A8–0x8002077C` range. The known zeroing helper `0x8008690C` belongs to the different descriptor root `state+0x240` and is not used as evidence for Resource120.

No executable, overlay, EPICA, text, translation, font BMP, atlas, or user metrics data was modified.


## 2026-12-14 event-object+0x14 local gate distinguished from +0x16 vertical-threshold counter

The same `0x800201D4` body contains a second, independent event-object countdown gate after the +0x16 branch:

- If event-object+0x16 reaches zero, `0x800202BC` clears event-object+0x14.
- At `0x800202C0–0x800202C8`, the routine reads signed event-object+0x14. If it is zero, it proceeds to normalize the input string at `0x800202D8).
- If it is nonzero, the delay-slot instruction `0x800202CC` computes the decremented value, `0x800202D4` stores it back to event-object+0x14, and control returns through `0x80020578) without entering the parser path.
- Unlike the +0x16 branch, this local +0x14 decrement path returns the current `$s4` value (0 on the common path or -1 if source exhaustion was already detected); it does not force status 1.

**Confirmed local control-flow distinction:** +0x16 gates parser execution with the special wrapper status 1 while its post-decrement value remains nonzero. After +0x16 reaches zero, +0x14 is cleared; if +0x14 is nonzero on entry to the following check, it is decremented and the wrapper returns without parsing, but does not report status 1. The two halfwords are distinct gates with different return semantics.

**Open:** the positive-value producer(s) and higher-level meaning of event-object+0x14 have not been independently established in this checkpoint. The local clear/decrement contract is not enough to call it a frame delay, line delay, or animation timer. Do not combine it with +0x16 in the advance formula.

No executable or game/user asset was modified.


## 2026-12-14 first event-block prefix consumer 0x800775CC excluded as event-object countdown writer

The first byte of the three-byte Resource120 block prefix is passed from resolver `0x800943B8–0x800943C0` to Resource-1 helper `0x800775CC`. A bounded direct-body inspection shows this consumer handles graphics upload data, not event-object+0x14/+0x16 state.

- `0x800775D4` preserves incoming a0 as `s1` (the block-data base); incoming a2 is retained as `s3`.
- `0x800775E4–0x8007761C` loads global state `G=*(0x80066628)`, reads the upload-bank selector at `0x80097638`, and forms a source buffer under `G+0x530B4` with an optional `0x780` bank offset.
- `0x80077624–0x8007762C` uses the caller-supplied block index to read a BE16 entry from the block data and passes the resulting source address to `0x80015770`.
- `0x80077630–0x80077634` toggles global selector `0x80097638`.
- `0x80077640–0x80077670` prepares an image RECT and calls `0x80031348` (LoadImage). The rectangle dimensions are 20×200; destination X is selected between 904 and 924 from incoming `s3`.
- `0x80077678–0x800776AC` prepares a second, 32×1 rectangle and calls `0x80031348` again, with destination X selected between 896 and 928 and Y=248. This is a separate palette/CLUT-like upload rectangle.
- The function returns at `0x800776C8`. Its direct stores are stack RECT fields and the global upload selector `0x80097638); it does not form either Resource120 event-object pointer and has no direct store to event-object+0x14/+0x16.

**Bounded exclusion:** the first prefix byte's known consumer is an image/palette upload path. It is not a direct producer of the second event-object countdown field +0x14 (nor +0x16). This does not classify the other two prefix bytes or claim that all descendants of the upload helper are globally state-neutral.

The semantic roles of event-object+0x14 and the remaining prefix bytes remain open. No re-analysis was performed inside `0x800205A8–0x8002077C` or the previously excluded context/slot/prefix paths.

No executable, Resource-1, EPICA, text, translation, font BMP, atlas, or user metrics data was modified.


## 2026-12-14 Resource120 child-record+0x12 is zeroed by the correctly rooted allocator

The Resource120-specific initial value of the selected child-record +0x12 is now confirmed. This is distinct from the earlier `0x8008690C` candidate, whose callers pass a different descriptor rooted at `state+0x240`.

### Exact Resource120 caller roots

Resource-1 setup `0x800927B8` constructs both event objects against the same text context:

- `G = *(0x80066628)`.
- `CTX = G + 0x142C` is formed at `0x800927FC`.
- Event object 0 is `G+0x14AC`. Setup passes `a1=CTX` at `0x80092800`, calls base-EXE allocator `0x8001FE88` at `0x80092814`, and stores `CTX` into event-object+0x04 in the JAL delay slot at `0x80092818`. The allocator's returned child index is stored in event-object+0x08 at `0x80092824`.
- Event object 1 is `G+0x14C4`. Setup again passes the same `CTX` in `a1` at `0x8009288C`, calls `0x8001FE88` at `0x8009289C`, stores `CTX` into event-object+0x04 in the delay slot at `0x800928A0`, and stores the returned child index at event-object+0x08 at `0x800928AC`.

This directly ties both returned child indices to the same Resource120 context whose child-array pointer is at `CTX+0x38`.

### Allocator's exact child-record selection and reset

At base-EXE entry `0x8001FE88`:

- `0x8001FE88` copies incoming `a1` (the Resource120 `CTX`) to `a3`.
- `0x8001FE8C` loads the active child index from `CTX+0x30`.
- `0x8001FE98` loads the child-array base from `CTX+0x38`.
- `0x8001FE9C–0x8001FEA0` shifts the index left by six and adds it to the child-array base, forming the selected 0x40-byte child record.
- `0x8001FED4` stores zero to selected child+0x10.
- **`0x8001FED8` stores zero to selected child+0x12.**

Because Resource-1 setup passes the exact `CTX=G+0x142C` used by the Resource120 event objects, this is a confirmed initialization write to the real Resource120 child array, not merely an offset collision or a different descriptor's child record.

### Conclusion boundary

**Confirmed:** each of the two event-slot child records is selected from the Resource120 `CTX+0x38` array and has `child+0x12` explicitly initialized to zero by `0x8001FE88` when allocated. The returned index is saved in that event object's +0x08 selector.

**Already confirmed separate runtime mutator:** inside `0x800201D4`, the +0x16 countdown path subtracts child+0x0E from child+0x12 and stores the remainder at `0x8002029C`. That is a conditional decrement/update, not evidence of the missing positive-value writer.

**Still open:** a later producer that makes Resource120 child+0x12 positive (or otherwise assigns it a new nonzero value) has not been identified. Do not equate event-object+0x12, the separate parser-progress cursor, with this child-record field. Do not reopen `0x800205A8–0x8002077C` or the previously excluded `0x1456` work.

The unrelated `0x8008690C` finding remains excluded: its direct callers pass descriptor `state+0x240`, not Resource120 `CTX=G+0x142C`.

No executable, overlay, EPICA, text, translation, font BMP, atlas, or user metrics data was modified.


## 2026-12-14 Event120 event-object+0x14 producer resolved

The direct producer of the independent event-object+0x14 field is in base-EXE function `0x800201D4`. Its source is the same event object's +0x0A field; no external callback is needed to explain the assignment.

### Exact branch and store in 0x800201D4

In this function, `$16` is the event-object pointer and `$17` is the selected Resource120 child-record pointer. This distinction matters because the child record and event object both have fields at offset +0x12/+0x14.

- `0x800202C0`: signed load of event-object+0x14.
- `0x800202C4`: unsigned load of the same field for decrement.
- If event-object+0x14 is nonzero, `0x800202CC` computes value minus one; the branch at `0x800202D0` reaches the return/continuation path, and its delay slot `0x800202D4` stores the decremented value back to event-object+0x14.
- If event-object+0x14 is zero, execution falls through:
  - `0x800202D8` loads event-object+0x00.
  - `0x800202DC` loads event-object+0x0A.
  - `0x800202E4` stores that +0x0A value to event-object+0x14.

Therefore the observed transition is exactly: when +0x14 is zero, copy +0x0A into +0x14; when +0x14 is nonzero, decrement it by one. This is separate from the event+0x16 status/countdown logic and from the child-record cursor fields.

### Where event-object+0x0A is initialized

Resource-1 setup function `0x800927B8` initializes both Event120 slots using the same global word:

- Slot 0: `0x80092834` loads `u16[0x800665A0]`; `0x80092844` computes `2 - value`; the call to `0x800205A8` is followed by delay-slot store `0x8009284C`, which writes the result to slot-0 event-object+0x0A.
- Slot 1: `0x800928A4` loads the same global halfword; `0x800928C0` computes `2 - value`; the subtraction is at `0x800928C0`; the `JAL 0x800205A8` is at `0x800928C4`; its delay-slot store at `0x800928C8` writes the result to slot-1 event-object+0x0A.

The analysis uses only the visible call arguments and the delay-slot writes; the body of the user-excluded `0x800205A8–0x8002077C` range was not reopened.

### Runtime refresh and four-pass path in Resource-1 0x80093CE4

The Resource-1 update function `0x80093CE4` uses the selected slot index from its scheduler/event state record and derives the event object as `G + 0x14AC + index*0x18`, where `G = *(0x80066628)`.

Two paths are visible:

- Without global flag bit `0x40` at `0x80063AA8`, it makes one call to `0x800201D4` for the selected event object (`0x80093E60`).
- With bit `0x40` set, it enters the repeated-update path:
  - `0x80093E8C` clears the selected event object's +0x0A.
  - `0x80093EA8` calls `0x800201D4` for that same selected event object.
  - The loop counter is capped at four calls; it can also exit early when the updater returns status 1.
  - `0x80093EF4` then writes `2 - u16[0x800665A0]` back to the selected event object's +0x0A.

This ties the per-slot +0x0A source to both initial setup and the live dispatcher refresh. Since `0x800201D4` copies +0x0A into +0x14 when +0x14 is zero, this is a confirmed producer chain for event-object+0x14.

### Upstream value at 0x800665A0 remains unresolved

An aligned static scan of direct stores to the fixed global address in the base EXE and overlay Resources 0–3 identified these code sites:

- Base EXE `0x80027638`: stores the byte loaded from an object at +0x12.
- Base EXE `0x80029B0C`: stores literal 1.
- Resource-1 `0x8007AAF8`: stores the signed byte loaded from the current input/object at +0x04.
- Resource-2 `0x8006D880`: stores the signed halfword loaded from the current object at +0x90.

These direct stores prove that `0x800665A0` is not a fixed compile-time constant. Their higher-level semantic meaning and which producer is active in a particular Event120 scenario remain open; do not assign a name or interpretation to this global without tracing its owning callers/state.

### Conclusion boundary

**Confirmed:** event-object+0x14 is loaded/decremented when nonzero and is reloaded from event-object+0x0A when zero. Resource-1 setup and the flagged four-pass update path both supply event-object+0x0A as `2 - u16[0x800665A0]`.

**Still open:** the semantic owner/value selection of global `0x800665A0`; the later positive-value producer for the distinct Resource120 child-record+0x12; and the exact semantics of the 47-pixel vertical threshold at event-object+0x0C.

The child-record+0x12 allocation-time zero at `0x8001FED8` and its conditional decrement at `0x8002029C` remain separate findings. Do not confuse event-object+0x12 parser progress with child-record+0x12. No excluded range or `0x1456` work was repeated. No executable, overlay, EPICA, text, translation, font BMP, atlas, or user metrics data was modified.


## 2026-12-14 Resource120 CTX child-array construction and free-row baseline

The generic child-array initializer is now connected directly to the Resource120 context; this closes the provenance gap between the zeroed global state allocation and the later per-row allocator.

### Resource120 CTX setup call chain

Let G = *(0x80066628) and CTX = G + 0x142C.

Two base-EXE setup paths pass exactly this CTX to the same initializer:

- 0x80017938 forms a0=G+0x142C; 0x80017940 calls 0x8001942C, with a1=0 and a2=0.
- 0x800188E4 forms the same a0=G+0x142C; 0x800188EC calls 0x8001942C, also with a1=0 and a2=0.

Inside 0x8001942C, the context dimensions/parameters include:

- CTX+0x04 = 0x00A0 at 0x80019438.
- CTX+0x06 = 0x0020 at 0x80019440 — the child-record count used by the array initializer (32 rows).
- CTX+0x08 = 0x0120 at 0x80019448.
- CTX+0x0A = 0x03C0 at 0x80019450.
- CTX+0x0C = 0x0100 at 0x80019458.
- CTX+0x10 = 0x01FF at 0x80019460.
- CTX+0x12 = 0x0140 at 0x80019468.
- The passed zero values are written to CTX+0x18 and CTX+0x1A (0x80019478 and 0x80019470); other context parameters are initialized in the same routine.
- 0x800194BC calls 0x8001E548 with a0=CTX; the delay slot at 0x800194C0 stores the loaded value from global 0x80066590 into CTX+0x00.

### Array allocation and fill

0x8001E548 allocates the generic context-owned arrays:

- A 0xC4-byte allocator/index metadata block and stores its pointer at CTX+0x30 (0x8001E560/0x8001E574).
- Other per-context arrays at CTX+0x3C and CTX+0x34.
- The child array allocation size is CTX+0x06 << 6: CTX+0x06 is 32 and each row is 0x40 bytes, so the allocated child array is 0x800 bytes.
- The resulting child-array pointer is stored at CTX+0x38 in the delay slot at 0x8001E5D8, while the call to 0x8001E644 initializes the context.

Inside 0x8001E644:

- 0x8001E674 loads the metadata pointer from CTX+0x30; 0x8001E678 loads the child-array base from CTX+0x38.
- 0x8001E67C zeroes the first halfword of the allocator metadata; 0x8001E680 zeroes metadata+0x10.
- The loop from 0x8001E698 through 0x8001E6B4 iterates CTX+0x06 times. For each row it computes child_array + row_index*0x40 and writes 0xFF to all 0x40 bytes.
- Thus immediately after generic child-array initialization all 32 rows have child+0x12 = 0xFFFF as part of the 64-byte 0xFF fill. This is a free/uninitialized-row baseline, not a positive progress value.

### Selected-row allocation changes that baseline

Base setup helper 0x800193C0 calls allocator 0x8001FE88 twice with the same CTX (calls at 0x800193F0 and 0x80019408); it saves the returned child selectors in the enclosing state at G+0x146C and G+0x146E.

Resource-1 Event120 setup later calls 0x8001FE88 for both event objects, again with the same CTX=G+0x142C (slot 0 call at 0x80092814, slot 1 call at 0x8009289C; returned selectors saved at event-object+0x08).

The allocator 0x8001FE88 chooses the next free row from the shared CTX+0x38 array. For the selected row it explicitly clears fields including child+0x10 (0x8001FED4) and child+0x12 (0x8001FED8), and changes the row's +0 marker from 0xFFFF to zero (0x8001FEF0). It then scans row+0 across the 32 rows in 0x40-byte steps and stores the next free index in the allocator metadata (0x8001FF84–0x8001FFAC).

This means the correct lifecycle is:

1. 0x80017530 allocates/zeroes the enclosing large state block.
2. The later Resource120 context initializer 0x8001942C allocates its CTX-owned arrays.
3. 0x8001E644 marks all 32 child rows free with 0xFF.
4. Each 0x8001FE88 allocation converts the selected free row to an active row and resets its child+0x12 to zero.

Do not state that the complete child array remains zero merely because the enclosing G allocation was initially zeroed. The context's own later array allocation/fill supersedes that baseline.

### Parser path exclusion remains scoped

The CP932/control parser 0x8001F1CC also derives a selected child pointer from CTX+0x38 and the selected index. In the inspected parser function the selected-row field store is at 0x8001F4D8 to child+0x14; no child+0x12 store appears in that parser path. This makes that parser path an excluded candidate for the missing positive child+0x12 producer, without asserting that all runtime writers have been found.

### Conclusion boundary

**Confirmed:** Resource120 CTX G+0x142C is initialized through 0x8001942C; its 32-row, 0x40-byte child array is allocated via 0x8001E548 and initialized to all-FF rows by 0x8001E644; selected rows are then allocated/reset by 0x8001FE88, including child+0x12 = 0.

**Still open:** a later writer that makes an already allocated Resource120 child+0x12 positive has not been located. The direct conditional subtract at 0x8002029C is known, but it does not identify the positive-value source. Event-object+0x12 parser progress remains a distinct field. No executable, overlay, EPICA, text, translation, font BMP, atlas, or user metrics data was modified.


## 2026-12-14 direct +0x12-store candidate audit — Resource-1 graphics records excluded

A follow-up scan of direct MIPS halfword stores to displacement +0x12 across the base EXE and overlay Resources 0–3 identified three additional Resource-1 candidates near the event setup code: 0x80092AC0, 0x80092C30, and 0x80092D38. Their pointer provenance was traced; none targets the Resource120 child array.

### Candidate function and pointer provenance

The stores are inside the Resource-1 routine beginning at 0x80092C10:

- The routine loads G = *(0x80066628) at 0x80092C20.
- It obtains a separate pointer from G+0x1384 at 0x80092C60.
- The per-entry base is formed from that pointer plus 0x9E70 and the current loop offset (0x80092C88–0x80092CAC).
- The loop advances the entry offset by 0xA0 bytes (0x80092D74 and 0x80092D84).
- The selected entry is held in $16. The stores at 0x80092AC0, 0x80092C30, and 0x80092D38 all write through $16+0x12.

This is a distinct 0xA0-stride table under the separate G+0x1384 pointer. Resource120 child rows instead come from CTX=G+0x142C, load the child-array base from CTX+0x38, and use 0x40-byte rows. No pointer transfer from this graphics/object table to the Resource120 child-array base was found. These three sites are therefore excluded as false positives for the Resource120 child+0x12 question.

### Other same-offset stores already separated

- 0x80020230, 0x800204E8, and 0x80020510 in the message updater write event-object fields through $16; they are not writes through selected child-record pointer $17.
- 0x8001FED8 is the confirmed allocator reset of the selected Resource120 child+0x12 to zero.
- 0x8002029C is the confirmed conditional runtime subtraction/store through the selected child pointer $17.
- The parser's selected-row write at 0x8001F4D8 targets child+0x14, not +0x12.
- The unrelated Resource-1 site 0x8008695C uses the descriptor rooted at state+0x240, not Resource120 CTX=G+0x142C.
- User-excluded 0x800205A8–0x8002077C was not reopened or analyzed.

### Current conclusion boundary

This candidate audit does not establish the later positive producer. Among the inspected direct +0x12-store sites, the Resource120-proven writes remain the allocation-time zero at 0x8001FED8 and the conditional subtract at 0x8002029C. No other direct +0x12 store has yet been proven to receive the allocated Resource120 child-row pointer. The positive-value source remains open; do not infer it from matching field displacement alone.


## 2026-12-14 generic CTX row initializer 0x80020050 audited; Resource120 caller not proven

The generic row-initialization function was inspected, but a precise scope correction is required: its instruction-level behaviour is confirmed; its call path has not yet been tied to the exact Resource120 context CTX=G+0x142C.

### Generic wrapper and row-pointer derivation

- Wrapper 0x8001FFB8 receives a context pointer in a1, saves it in $16, invokes allocator 0x8001FE88 with that context at 0x8001FFE8, then passes the returned row index and same context to 0x80020050 at 0x80020004.
- Inside 0x80020050, $18 is the incoming context, CTX+0x38 is loaded at 0x8002007C, and $17 is computed as CTX+0x38+(index*0x40) at 0x8002005C–0x8002008C. This proves the function's selected-row pointer derivation for contexts using this common layout.
- Writes through $17 in 0x80020050 include row+0x04 (0x80020128), row+0x0C (0x80020134), row+0x0E (0x80020140) and conditional row+0x10 (0x80020190). No store through $17 at row+0x12 occurs in this function.

### Resource120 call-site limitation

The known calls to wrapper 0x8001FFB8 are at 0x80019CE4 and 0x8001B0C4. The first caller loads its context argument from the pointer table at 0x8006BFD4; the exact table entry identity has not been established as CTX=G+0x142C. The second caller passes a pointer selected from its own context/static-pointer path (including 0x8001163C/0x80011644/0x8001164C); it has not been linked to Resource120 CTX either.

The Resource120-specific allocation sites already proven are direct calls to 0x8001FE88 from base helper 0x800193C0 and Resource-1 setup 0x80092814/0x8009289C. No post-call edge from those exact Resource120 callsites to 0x80020050 has been established. Therefore do not state that 0x80020050 is the confirmed post-allocation initializer for the two Resource120 event rows.

### Conclusion boundary

**Confirmed generic behaviour:** if 0x80020050 is called with a context of this layout, it forms the selected 0x40-byte row pointer and does not store to row+0x12.

**Not confirmed:** that the known wrapper callers pass Resource120 CTX=G+0x142C, or that the two Event120 allocation callsites invoke this generic row initializer afterwards.

**Resource120-proven child+0x12 writes remain:** allocator reset to zero at 0x8001FED8 and conditional subtraction at 0x8002029C. The later positive-value producer remains unresolved. No excluded range or user asset was touched.

## 2026-12-14 additional child+0x12 reader and layout-array write separation

A fresh bounded read of base-EXE function `0x8001E880` confirms a further consumer of the selected Resource120 row, but does not reveal the missing positive producer.

- The routine obtains the child-array base from `CTX+0x38` at `0x8001E904`, selects a 0x40-byte row using the active-list index at `0x8001E93C–0x8001E95C`, and reads the selected row's halfword `+0x12` at `0x8001E970`. This is a confirmed reader, not a writer.
- The apparent store `sh $fp,0x12($8)` at `0x8001EA3C` uses a different pointer. The base for that destination was loaded from `CTX+0x34` at `0x8001E990`; the per-item pointer is formed from that layout-array base at `0x8001E9D8–0x8001E9E0`. It is not the selected child row computed from `CTX+0x38`. Treat this as a same-offset collision across two arrays owned by the same context.
- The actual selected child-row pointer is recomputed at `0x8001EA74–0x8001EA78`; its callback pointer is read from row+0x38 at `0x8001EA7C`, and, if non-null, row+0x3C is passed to the indirect call at `0x8001EA90`. This establishes the callback dispatch edge for that selected row, but no callback has yet been proven to write row+0x12.

### Current boundary

**Confirmed:** Resource120 selected child+0x12 is read by `0x8001E880` at `0x8001E970`; the write at `0x8001EA3C` targets the separate CTX+0x34 layout array; callback dispatch uses the actual CTX+0x38 row's +0x38/+0x3C fields.

**Still open:** the positive-value producer for Resource120 child+0x12. Existing confirmed writes remain allocator reset `0x8001FED8` and conditional subtraction `0x8002029C`. The user-excluded `0x800205A8–0x8002077C` range remains excluded. Do not treat the matching displacement at `0x8001EA3C` as evidence for the producer.

No game binary, overlay, resource, translation, font, glyph BMP, atlas, or user metrics data was modified.

## 2026-12-14 CP932 glyph-atlas upload geometry and line-feed coordinates

The renderer path was re-read from the original base EXE (EXE payload load VA `0x80010000`, file payload offset `0x800`). This checkpoint separates text-pen coordinates from glyph-atlas VRAM upload geometry.

### CP932 line feed and automatic wrap

- The LF branch in `0x8001F1CC` is at `0x8001F34C–0x8001F364`. It reads current Y from `CTX+0x1A`, adds `CTX+0x28`, resets X to `CTX+0x24), and writes the new Y. The exact effects are `X := CTX+0x24` and `Y := old_Y + CTX+0x28`.
- Ordinary-glyph output in `0x8001EDF4` separately reads the right-boundary field `CTX+0x26). When nonzero, after updating X it compares `X+12` to that limit; if the next 12-pixel cell crosses the limit, it also sets `X := CTX+0x24` and `Y := old_Y + CTX+0x28` (`0x8001F074–0x8001F0BC`). This is automatic wrapping, distinct from an explicit LF.
- These branches move the pen only. They do not themselves establish the visible screen clipping or the reason the upper speaker line is erased.

### Glyph bitmap staging and atlas upload

- `0x8001EDF4` selects the glyph bitmap source from the active font descriptor, then expands it into a temporary 4bpp buffer. The conversion loop emits 13 rows of 6 bytes each (`0x8001EF04–0x8001EF3C)); it appends another 6 zero bytes (`0x8001EF40–0x8001EF4C)). The staging-buffer cursor therefore advances by 84 bytes per glyph at `0x8001EF50`.
- The context's upload helper is `0x8001EBDC). Its caller is `0x80020050) at `0x800201A4), guarded by `CTX+0x22 == 1` (`0x80020194–0x800201A8`).
- `0x8001EBDC` reads the dirty glyph-range list from the manager at `CTX+0x30), obtains the source buffer through `CTX+0x3C), and calls `0x80031348` (LoadImage) for each calculated strip (`0x8001EC64–0x8001ECE8`).
- The strip calculation divides the glyph index by 18: the quotient selects the atlas column and the remainder selects the position within that column. Each strip rectangle is 3 VRAM words wide (12 pixels) and 14 pixels high per glyph; it is capped so a single upload does not cross the 18-position column boundary. The source pointer advances by 84 bytes per glyph. Thus the staging cell (12×14 pixels) and the atlas upload rectangle dimensions agree.
- This is a glyph-atlas/VRAM upload path, not proof of a draw into the visible framebuffer. The atlas layout by itself does not explain the progressive disappearance of the upper speaker/name line.

### Renderer investigation still open

The screenshot symptom remains: a long lower text line progressively erases or overwrites the upper name line. The next step is to identify the screen-facing textured-quad/display-packet path that consumes the per-glyph records, then compare the destination rectangles and clipping/scissor behaviour for the name and message rows. Do not equate the atlas LoadImage rectangles with screen-space text rectangles.

No executable, Resource-1 overlay, EPICA data, text, translations, font BMP, glyph map, atlas source, or user metrics CSV was modified.

## 2026-12-14 screen-space glyph packet preparation — child+0x10/+0x12 offsets

A renewed read of base-EXE function `0x8001E880` connects the previously unresolved Resource120 child-row fields to the actual per-glyph packet array. This does not identify their positive producers, but it establishes their use in screen-space packet preparation.

- The routine selects the active child row from the array rooted at `CTX+0x38`, using the active-list link and 0x40-byte row stride (`0x8001E93C–0x8001E95C`).
- It reads child-row `+0x02`, `+0x04), `+0x10), `+0x12), and `+0x14` at `0x8001E960–0x8001E974`. The row's `+0x02` value is converted to a 0x2C-byte packet-array offset; the packet-array base is loaded from `CTX+0x34) at `0x8001E990`.
- For each active packet, it reads the first two halfwords from the selected 0x2C-byte record and adds child-row `+0x10` to the first coordinate and child-row `+0x12` to the second. It stores the results into packet offsets `+0x08` and `+0x0A` at `0x8001E9D8–0x8001E9F8`. These are the textured-quad XY fields; therefore child+0x10 is an X displacement and child+0x12 is a Y displacement in this pass.
- A separate store at `0x8001EA3C` writes child+0x14 to packet/layout field +0x12. This is not a write to the child row and must remain distinct from the child+0x12 Y displacement.
- After packet updates, the routine recomputes the selected child row and handles its callback at `0x8001EA74–0x8001EA90`; its later rectangle helper call is separate from the per-glyph XY writes.

### Relevance to the screenshot symptom

The lower message can affect the upper name only if the two text rows share/overlap packet ranges, their per-row offsets are changed incorrectly, or a later clipping/ordering operation reaches the upper row. The static path proves that child+0x12 participates in each selected row's Y placement; it does not yet prove which runtime producer assigns the offset or whether the name/message rows' packet ranges overlap.

**Still open:** positive producers and actual values for the Resource120 child-row +0x10/+0x12 fields; per-event child+0x02/+0x04 packet-range assignment; and the display-list/ordering-table consumer that submits the prepared textured quads. Do not reopen the user-excluded `0x800205A8–0x8002077C` range.

No executable, overlay, resource, translation, font BMP, atlas source, or user graphics data changed.

## 2026-12-14 Event120 per-slot glyph-packet ranges are allocated sequentially and do not overlap

The Resource120 setup and allocator were read together to test whether a long lower dialogue can overwrite the upper speaker-name packets by sharing the same packet-array indices.

### Allocator contract at 0x8001FE88

For the selected child row pointer `child = *(CTX+0x38) + row_index*0x40`:

- `0x8001FF14` stores the current packet cursor `u16[CTX+0x16]` into `child+0x02`.
- `0x8001FF24` updates `CTX+0x16 := CTX+0x16 + (a0 & 0xFF)`.
- `0x8001FF40` stores the same low-byte allocation count into `child+0x06`.
- Therefore each allocation reserves the half-open packet-index interval `[child+0x02, child+0x02+child+0x06)`; consecutive calls against the same CTX advance the start cursor instead of reusing the previous interval.

### Event120 setup values

Resource-1 setup `0x800927B8` provides the concrete two-slot case:

- `0x80092804` resets `CTX+0x16` to zero before allocating the two Event120 text rows.
- First slot call: `0x800927E8` loads `a0=0x46` (70); `0x80092814` calls `0x8001FE88` with `a1=CTX`. Its returned row selector is stored at event-object `G+0x14AC+0x08` (`0x80092820`). The allocated interval is `[0,70)`.
- Second slot call: `0x80092888` again loads `a0=0x46`; `0x8009289C` calls the same allocator with the same CTX. Its selector is stored at event-object `G+0x14C4+0x08` (`0x800928AC`). Since the first call advanced CTX+0x16 to 70, the second interval is `[70,140)`.
- Setup initializes slot 0's text origin Y to `0x13` and slot 1's to `0xB4`; the two packet allocations therefore correspond to the two separately positioned Event120 slots, not to one shared range.

The preceding base helper `0x800193C0` does reserve two earlier rows with counts 4 and 8, but Resource-1 explicitly resets the packet cursor at `0x80092804` before the two Event120 slot allocations. They do not shift these Event120 intervals.

### Consequence and remaining test

**Confirmed:** the upper/name slot and lower/message slot receive separate, consecutive, non-overlapping 70-record packet ranges: `[0,70)` and `[70,140)`. Simple static packet-range aliasing between those two slots is therefore excluded for this setup.

**Still open:** whether one invocation of `0x800201D4` can emit more glyph packets than the selected row's 70-record capacity before the post-parse cursor-bound check at `0x800204EC–0x80020510` wraps the event-object progress cursor. Also open are the true rendering/submission path and actual clipping/visible rectangle. A possible over-capacity write must be demonstrated by the input length/loop bound and packet-pointer increment, not inferred from the screenshot alone.

No executable, Resource-1 overlay, EPICA, text, translations, font BMP, atlas, or user graphics were modified.

## 2026-12-14 confirmed per-glyph batch / 70-packet ring reuse mechanism

The Resource120 path now connects the text normalizer, glyph packet writer, cursor writeback, and the 70-entry per-row packet allocation. This is the first concrete mechanism that matches a lower text line progressively replacing the upper name in the same event string.

### Normalizer splits ordinary text into short parser batches

In `0x800201D4`, source bytes are normalized into a stack buffer at `sp+0x10` before the CP932 parser call:

- The normalizer's batch flag `$8` starts at zero (`0x800202E0–0x800202F4`).
- For a two-byte CP932 character, `0x80020328–0x8002033C` sets the batch flag to 1 unless the exact byte pair is `0x81 0x40). The two bytes are copied as one character; the flag causes the normalizer to stop this batch after that character at `0x800203DC–0x80020400`.
- For single-byte input, printable byte ranges and LF also set the flag through `0x80020358–0x8002037C`. LF (`0x0A`) is copied, and the batch ends after it. The special `#` control sequence has a separate multi-byte copy path and is not generalized here.
- The normalized batch is terminated at `0x80020400`; the parser is called at `0x8002048C`. There is no comparison against child+0x06 / the 70-packet capacity before this parser call in the inspected `0x800201D4` path.

For ordinary CP932 two-byte glyphs other than the special `0x8140` pair, this means one glyph is normally passed per invocation. LF ends the current batch after the line-feed byte.

### One glyph writes one 0x2C-byte packet

- `0x8001F1CC` increments its returned glyph count once for each ordinary one- or two-byte glyph; LF and ASCII space use their separate paths.
- `0x8001EDF4` writes the current text X/Y into the packet selected by the manager pointer at `CTX+0x30` (`0x8001EFF0–0x8001F008`), generates the glyph's staging pixels, and advances that packet pointer by `0x2C` bytes (`0x8001F0C0–0x8001F0D0`). Thus each ordinary glyph consumes one record from the shared `CTX+0x34` packet array.
- The continuing wrapper sets the manager's current packet pointer from `event_object+0x12` as `CTX+0x34 + event_object+0x12*0x2C` before calling the parser (`0x80020444–0x8002046C)).

### The cursor wraps at the 70-packet row boundary after parsing

The Event120 allocator facts in the preceding checkpoint establish that a selected slot owns 70 records. In `0x800201D4`:

- After the parser returns, `0x800204E4–0x800204E8` adds its glyph count to event-object+0x12.
- Only after that parser call, `0x800204EC–0x80020510` compares the updated index with `child+0x02 + child+0x06`; when it reaches or exceeds the exclusive end, it resets event-object+0x12 to child+0x02.
- The parser's writes therefore happen before the ring-wrap check. The same row's first packet index is reused after the total progress reaches 70.
- The wrapper separately writes the resulting text X/Y back to child+0x0C/+0x0E at `0x8002051C` and `0x80020528`. The current pen position is not reset when event-object+0x12 wraps.

### Why this matches the reported visual effect

**Confirmed static mechanism:** a single event string has one 70-packet ring; successive ordinary CP932 glyph batches advance through it; LF ends a batch but does not reset the packet index; after the 70th glyph the next batch resumes at the first packet while the saved text pen retains its later/lower Y.

**Inferred visual consequence:** if the upper speaker/name and lower dialogue are successive lines in the same Event120 text string, once their cumulative ordinary-glyph count exceeds 70, later lower-line glyphs reuse packet slots that previously held the upper name. Those slots now carry the lower line's X/Y and glyph data, so the upper name is progressively replaced/disappears as subsequent glyphs arrive. This is a much stronger match to the user's symptom than the excluded hypothesis of overlap between the two separate Event120 slot ranges; those ranges are disjoint.

The screenshot alone does not establish the exact runtime block ID or count, so do not claim a live capture or the precise glyph at which the first overwrite occurs. The next verification is to map the displayed string's actual encoded glyph count and line boundaries, and then follow the packet records through the screen-facing draw/ordering path. No code change is proposed in this analysis checkpoint.

No executable, Resource-1 overlay, EPICA data, text, translation, font BMP, atlas, or user graphics were modified.


## 2026-12-14 screenshot/source-block correspondence and packet-count boundary

The screenshot's upper speaker label plus two lower Russian dialogue lines closely matches original Resource120 block index 2:

- Resource ID120 payload is at EPICA offset `0x4B9000`, stored size `0x586`.
- Block 2 occupies resource-relative `0x1A2..0x1DE`; its prefix is `00 00 01`.
- Original CP932 text: `帝国兵２\r\n「この村に想機は\r\n　この２機しか無いようです。` — speaker “Imperial soldier 2”, followed by the two-line statement that only two machines remain in the village.
- Screenshot's speaker/message layout is semantically consistent with that source block. **Status: Inferred correspondence**, not a runtime-confirmed record selector. Exact Russian translation bytes were not located in the accessible repository/library material during this pass.

### Count correction for the 70-packet ring

Visible character count must not be equated directly with glyph-packet count:

- ASCII space `0x20` is a pen-only step of +10 and does not call the ordinary glyph helper (`0x8001F368–0x8001F380`).
- LF `0x0A` resets X and advances Y by `CTX+0x28`, without calling the ordinary glyph helper (`0x8001F34C–0x8001F364`).
- CR `0x0D` is a non-rendering control byte in this parser path and does not consume an ordinary glyph packet.
- CP932 fullwidth space `0x8140` is a two-byte character path and is not equivalent to ASCII space.
- Ordinary mapped characters create packets and increment parser glyph count.

**Consequence:** ring reuse after 70 ordinary glyphs remains a confirmed static mechanism, but the screenshot alone does not prove that this specific message crosses the boundary. The exact translated bytes/marker encoding or a runtime counter sample is needed before claiming that it does.

No executable, overlay, resource, translation, font BMP, atlas, or user graphics were modified.


## 2026-12-14 corrected SPRT packet offsets — child+0x12 drives the actual screen Y coordinate

A pointer-base correction to the previous packet-coordinate description is required. The stores in `0x8001E880` use `$7 = packet_base + 4`, not `packet_base`; therefore the final screen-space coordinates are at packet offsets `+0x0C/+0x0E`, not `+0x08/+0x0A`.

### Confirmed packet layout from initialization and update

- `0x8001E644` initializes each 0x2C-byte record by calling `0x80033E90` with `a0 = record + 4` (`0x8001E764–0x8001E76C`). The helper writes tag length 4 at record+7 and GP0 command byte `0x64` at record+0x0B.
- The same initializer sets `u16[record+0x14] = 12` and `u16[record+0x16] = 14` (`0x8001E784–0x8001E790`).
- The record therefore embeds a PlayStation GPU variable-size sprite (`SPRT`, GP0 `0x64`) beginning at record+4: the four-byte ordering tag occupies +4..+7; command/color +8..+0x0B; XY +0x0C/+0x0E; UV/CLUT +0x10..+0x13; width/height +0x14/+0x16. The remaining bytes in the 0x2C-byte record are part of the engine's larger per-glyph record; their full semantics are not assigned here.
- In `0x8001E880`, `$8` is the record base and `$7 = $8+4` (`0x8001E9D8–0x8001E9E0`). It reads the packet-local X/Y halfwords at record+0/+2, adds selected child-row +0x10/+0x12 respectively, and stores the sums at `$7+8/$7+0xA`, i.e. final GPU sprite X/Y at record+0x0C/+0x0E (`0x8001E9E4–0x8001E9F8`).
- The same update stores selected child-row +0x14 to record+0x12 (`0x8001EA3C`): this is the sprite CLUT halfword, not a child-row+0x12 write.

### Consequences and retractions

**Confirmed:** child-row +0x10 and +0x12 are per-row X/Y offsets applied directly to each SPRT's screen-space coordinates. Child-row +0x14 supplies the per-sprite CLUT value. This proves that the `child+0x12` field participates in the visible sprite Y placement.

**Correction:** withdraw the previous statement that `0x8001E880` stores final XY at packet+0x08/+0x0A. The actual destination fields are +0x0C/+0x0E because `$7` already equals packet+4. The false-store classification for `0x8001EA3C` remains valid, but its destination is now identified as sprite CLUT at record+0x12.

**Still open:** which routine adds these SPRT records to an ordering table / submits them to the GPU; the positive producer and runtime values of child+0x10/+0x12; and whether the two Event120 slots are the upper name and lower message in the reported scene. No runtime frame trace is available.

No executable, Resource-1 overlay, EPICA, text, translations, font BMP, atlas, or user graphics were modified.


## 2026-12-14 Resource120 helper 0x80020814 writes CLUT, not child+0x12

A follow-up from the exact-context setup function `0x800774AC` was checked. This caller does pass the Resource120 context and a selected child index into `0x80020814`, but the helper is not the missing positive child+0x12 writer.

### Confirmed caller edge

- Resource-1 function `0x800774AC` obtains `G = *(0x80066628)` and loops over an object descriptor selected through the current object index. For each per-object entry it loads a halfword from `record+0x24B2+i*2` and calls `0x80020814` at `0x80077544`; the delay slot at `0x80077548` passes `a2 = G+0x142C = CTX`.
- The same function writes an object-level value 0x40 or 0x80 to `record+0x21F0`; this is separate from the child-row fields.

### Exact pointer and destination in 0x80020814

- `0x80020824` loads `child_array = *(CTX+0x38)`; `0x80020830` adds `a1*0x40`. Thus the pointer in `$a3` is the exact selected Resource120 child row.
- `0x80020828` loads signed `CTX+0x0E`; `0x8002082C` loads unsigned `CTX+0x10`. It combines these context values with the `a0` argument, then stores the result at selected row+0x14 in the delay slot at `0x80020848`.
- There is no store through `$a3` at row+0x12 anywhere in this helper. The confirmed target is row+0x14.
- This matches the packet-preparation path: `0x8001E880` copies child-row +0x14 into the GPU SPRT packet's CLUT halfword at packet-record +0x12. It does not feed the sprite screen Y coordinate; that comes from child-row +0x12 and is written to packet-record +0x0E.

### Result

**Confirmed false candidate:** `0x800774AC → 0x80020814` passes the exact Resource120 CTX and a row index, but sets the selected row's CLUT value at +0x14. It does not write child+0x12. This is a useful exact-pointer exclusion, not evidence that the positive Y-offset producer has been found.

**Open:** the positive producer for Resource120 child+0x12; the function that inserts the prepared SPRT packets into the GPU ordering table; and the runtime offset values for the screenshot's two text rows.

No executable, Resource-1 overlay, EPICA, text, translations, font BMP, atlas, or user graphics were modified.


## 2026-12-14 screen-facing OT insertion confirmed for Resource120 SPRT and per-child DR_AREA

The Resource120 refresh call is now connected to the base executable's GPU ordering-table packet linker.

### Exact Resource120 caller and OT root

- Base function `0x80019CE8` obtains `G = *(0x80066628)` and the object/renderer pointer from `G+0x1384`. At `0x80019D24` it loads the renderer's OT pointer from `word[renderer+0x04]`; at `0x80019D28` it passes `CTX=G+0x142C`; the delay slot at `0x80019D30` supplies `a0 = OT+0x08`. This exact call reaches `0x8001E880`.
- This places Resource120 child/packet refresh into the current renderer OT, not only into an off-screen staging structure.

### 0x80033DA0 is the packet-link insertion primitive

The helper at `0x80033DA0` reads the first dword at both pointers. It preserves each dword's high tag-length byte and exchanges the low 24-bit link fields: destination `[a1] := ([a1] & 0xFF000000) | ([a0] & 0x00FFFFFF)` and `[a0] := ([a0] & 0xFF000000) | ([a1] & 0x00FFFFFF)`. This is the standard PS1 ordering-table insertion operation for a packet/tag pair.

Inside `0x8001E880`, after final SPRT X/Y and CLUT fields are written, it calls `0x80033DA0` at `0x8001EA44` with `a0` reloaded from the caller's OT pointer and `a1 = packet_record+4` (`0x8001E9D8–0x8001E9E0`). Thus each active glyph SPRT is inserted into the current OT.

### Per-child draw-area packet is also inserted

- `0x8001E880` obtains the active buffer index from `0x80034450`; the helper returns the halfword at global `0x8006819C`.
- It reads the child row's 8-byte rectangle at `child+0x18/+0x1C`, prepares a DR_AREA packet at `child+0x20 + buffer_index*0x0C`, calls `0x80031E60`, then calls `0x80033DA0` to insert that area packet into the same OT (`0x8001EA98–0x8001EAF4`).
- `0x80031E60` sets tag length 2 and forms the GPU draw-area top-left and bottom-right commands through helpers `0x8003244C` (GP0 `0xE3`) and `0x800324E4` (GP0 `0xE4`). The child rectangle is therefore a real per-child GPU drawing-area/scissor state packet, not just metadata.
- When the active buffer index is zero, `0x8001E880` adds `0xF0` to the rectangle's Y origin before building the DR_AREA packet (`0x8001EAB8–0x8001EACC`). The meaning of the two buffer positions is not named here.

### Active packet count is capped at the allocated capacity

The continuing text updater `0x800201D4` adds the current parser glyph count to selected child+0x04 (`0x800204B0–0x800204BC`). It then compares the result with child+0x06 and clamps child+0x04 to child+0x06 when the increment would exceed it (`0x800204C0–0x800204D8`). Since Event120 setup allocated child+0x06 = 70, the displayed/active packet count saturates at 70.

The same updater advances event-object+0x12 by the parser glyph count and wraps it to child+0x02 when it reaches `child+0x02+child+0x06` (`0x800204DC–0x80020510`). It then saves the continuing text X/Y to child+0x0C/+0x0E. Therefore, after the 70-slot ring fills, the engine keeps exactly 70 active sprites in the OT while each subsequent glyph replaces one of those records at the preserved later text cursor.

### Renderer-symptom boundary

**Confirmed:** Resource120 glyph SPRTs and per-child DR_AREA packets are inserted into the current OT; child+0x04 saturates at the 70-record capacity; event+0x12 wraps to the same child's packet start; the saved pen X/Y is not reset when this packet ring wraps.

**Inferred visual mechanism:** once a single event string exceeds 70 ordinary glyphs, later lower-line glyphs overwrite earlier SPRT records (which may have displayed the speaker/name), and the OT then draws those same packet slots with the newer lower-line coordinates and glyph data. This can make the upper name disappear progressively while text is being revealed.

**Still open:** the exact runtime translated block byte count in the screenshot; the two Event120 child rows' `+0x18/+0x1C` DR_AREA rectangle values; and proof that the screenshot uses those exact two text rows. Do not claim the screenshot crosses 70 solely from its visible character count. No runtime frame trace is available.

No executable, Resource-1 overlay, EPICA, text, translations, font BMP, atlas, or user graphics were modified.


## 2026-12-14 Resource120 per-child DR_AREA defaults are full-frame 320×240

The clipping rectangle passed by `0x8001E880` was traced to the selected-row allocator and context initializer.

- Event context initializer `0x8001942C` writes `CTX+0x12 = 0x0140` at `0x80019468` and `CTX+0x14 = 0x00F0` at `0x80019484`.
- Selected-row allocator `0x8001FE88` forms `child = *(CTX+0x38) + index*0x40` (`0x8001FE94–0x8001FEA0`), then initializes `child+0x18 = 0`, `child+0x1A = 0`, `child+0x1C = CTX+0x12 = 0x140`, `child+0x1E = CTX+0x14 = 0xF0` (`0x8001FEA4–0x8001FEC0`).
- `0x80031E60` converts this rectangle to GPU draw-area commands: GP0 E3 top-left from `(x,y)` and GP0 E4 bottom-right from `(x+w-1,y+h-1)` (`0x80031E7C–0x80031EAC`). Thus the default area is `(0,0)` through `(319,239)`, i.e. 320×240 pixels.
- In `0x8001E880`, when the active draw-buffer index returned by `0x80034450` is zero, the routine adds `0x00F0` to the DR_AREA Y origin before constructing E3/E4 (`0x8001EAB8–0x8001EACC`). Width and height remain 320×240. This is a 240-pixel page offset in the DR_AREA packet for buffer index zero.
- The same selected child row's `+0x10/+0x12` are added to each SPRT's local X/Y to form packet screen coordinates at record `+0x0C/+0x0E`. The relationship between the draw-buffer page offset and child Y displacement remains open; this code does not prove that child+0x12 is updated to 0xF0 when buffer index is zero.

### Consequence boundary

**Confirmed:** newly allocated Resource120 child rows start with a full-frame 320×240 DR_AREA, and buffer index zero shifts that area's origin down by 240 pixels. This is not a narrow clip assigned separately to the speaker-name and lower-message rows.

**Open:** whether child+0x12 is synchronized with the 240-pixel draw-buffer page offset; exact runtime values of child+0x10/+0x12; and whether the screenshot's two text rows are assigned different child offsets. Do not equate the DR_AREA shift with a sprite shift unless the row-offset writer is proven.

No executable, overlay, EPICA, text, translations, font BMP, atlas, or user graphics were modified.


## 2026-12-14 completed static render submission path and per-child draw-area packets

The Resource120 refresh has now been connected to the base-EXE ordering-table helper, the frame submission wrapper, the asynchronous GPU queue, and the GPU DMA2 register writes. One pointer-offset qualification is preserved below.

### Ordering-table insertion from the Resource120 refresh

- `0x80033DA0` is an OT-tag link helper. Given `a0=head` and `a1=packet_tag`, it copies the old low-24-bit link from `*head` into `*packet_tag`, preserving the tag-length high byte, then stores the low 24 bits of `packet_tag` into `*head`, preserving the head tag-length byte.
- Main render/update function `0x80019CE8` loads `G=*(0x80066628)` and `render_obj=*(G+0x1384)`. It calls `0x80033DA0` with `a0=*(render_obj+4)+4` and `a1=render_obj+0xA754` (`0x80019D14–0x80019D20`), then calls `0x8001E880` with `a0=*(render_obj+4)+8` and `a1=G+0x142C` (`0x80019D24–0x80019D30`). Thus the Resource120 row refresh inserts its prepared records into an OT bucket supplied by the main renderer.
- Inside `0x8001E880`, the per-record OT insertion call to `0x80033DA0` occurs at `0x8001EA44`. Its `a1` pointer is derived from the selected child row's start index, the 0x2C record stride, the current record iteration, and a selector-dependent offset `0xB0 + 20*sign16[0x8006819C]` (`0x8001E928–0x8001E9D0`). The selector is maintained as a two-state 0/1 value by the graphics setup/toggle path. The fact of OT insertion is confirmed; the exact subpacket role at this selected offset is not assigned yet.

### Per-child drawing-area (clip) packet

- `0x8001E880` also reads the selected child row's fields at `+0x18/+0x1C`, builds an 8-byte rectangle descriptor, and calls `0x80031E60` with output storage at `child+0x20 + 20*selector` (`0x8001EA98–0x8001EAE0`).
- `0x80031E60` writes a GP0 drawing-area command pair: it stores packet tag length 2 at packet+3, creates a top-left command through `0x8003244C` (GP0 `E3h`) at packet+4, and a bottom-right command through `0x800324E4` (GP0 `E4h`) at packet+8. The right/bottom endpoints are calculated as origin + extent - 1. This is the GPU drawing-area/scissor state packet, not a glyph bitmap or an ordinary sprite.
- Immediately after construction, `0x8001E880` inserts this draw-area packet into the same OT head through `0x80033DA0` at `0x8001EAF0`. It does this per active child row, after processing that row's record list.
- Therefore each active text child has both a set of positioned packet records and a per-child GPU drawing-area packet in the same OT pass. The rectangle is stateful GPU clipping for the subsequent drawing commands in OT order.

### Main OT to GPU DMA2 submission

- After the `0x8001E880` call, main function `0x80019CE8` calls `0x80035250(render_obj)` at `0x80019D44`.
- `0x80035250` loads `*(render_obj+0x10)` and passes it to `0x80031690` (`0x80035258–0x8003525C`).
- `0x80031690` dispatches through the backend method table at global `0x8005C26C`: method +0x18 is `0x80032E74`, and method +0x08 is `0x80032F10`. The latter manages a 64-slot callback ring at `0x800668E0`, with 0x60-byte records and read/write cursors at `0x8005C39C/0x8005C3A0`; `0x800331C0` drains queued callback records and invokes their saved function pointer.
- Backend callback `0x80032E74` writes GP1 DMA-direction command `0x04000002`, writes incoming display-list address to GPU DMA2 MADR, clears BCR, and writes CHCR `0x00000401` to start channel 2 (`0x1F8010A0/0x1F8010A4/0x1F8010A8`). This confirms the frame output reaches the PS1 GPU through DMA2. The exact timing/number of callback invocations per queued request is not assigned in this static note.

### Important pointer-offset correction and symptom investigation boundary

- `0x8001E880` applies child+0x10/+0x12 to local X/Y halfwords read from the selected `CTX+0x34` record, then writes the adjusted values through a destination pointer that includes `0xAC + 20*selector` before the `+4` packet-data base. Do **not** describe that destination unconditionally as the same record's fixed `+0x0C/+0x0E` fields; the selector-dependent offset must first be mapped to the exact subpacket in the buffer.
- The selected child+0x12 value is therefore confirmed as a Y displacement in the draw-packet preparation calculation. Its positive producer remains Open.
- `CTX+0x28` is initialized to 16 by `0x8001942C`; explicit LF therefore advances the text pen by 16 pixels (with X reset to CTX+0x24). This is separate from the per-child GPU draw-area rectangle.
- The 70-packet ring-reuse mechanism remains confirmed for an individual event object whose ordinary glyph count exceeds its 70-record range. However, the two Event120 objects receive disjoint ranges `[0,70)` and `[70,140)`. It can explain one text object's own earlier glyphs being replaced after wrap, but it does not by itself prove cross-slot erasure of a separate speaker label. The screenshot-to-Resource120 block-2 association and the exact slot used for its speaker/message remain inferred until a runtime or exact translated-byte trace is available.
- The direct possible cause to test next is the per-child draw-area packet: identify writers and runtime values of row+0x18/+0x1C, determine which clip rectangle is installed before each child’s packets in OT order, and compare it with the upper-name and lower-message screen bounds. Also map the selector-dependent output subpacket within the `CTX+0x34` buffer before making any more exact SPRT field claims.

No executable, Resource-1 overlay, EPICA data, text/translation, font BMP, atlas, or user graphics were modified.


## 2026-12-14 Resource120 OT refresh reaches the renderer backend interface

The Resource120 packet builder is now connected to the next dispatch stage in the base executable. The exact GPU/backend method target remains runtime-indirect.

### Confirmed caller-side sequence

- Base function `0x80019CE8` loads `G = *(0x80066628)` and `renderer = word[G+0x1384]` (`0x80019CF4–0x80019D00`). It calls `0x8001E880` with `a0 = word[renderer+0x04]+8` and `a1 = G+0x142C` (`0x80019D14–0x80019D30`).
- After the child SPRT and DR_AREA packets are prepared/linked, the same function calls `0x80014A98`, then `0x80012D80`, then `0x80035250(renderer)` (`0x80019D34–0x80019D48`), followed by `0x80013AC4(0)`.
- `0x80035250` is a thin wrapper: it loads `renderer+0x10` and calls `0x80031690` with that pointer (`0x80035250–0x8003526C`).
- `0x80031690` first checks the byte at `0x8006C276`. When the value is at least 2, it loads the function pointer at `0x8006C270` and calls it with `(0x8001EBDC, renderer+0x10)` (`0x80031694–0x800316C8`). This optional path is a queued glyph-atlas/update callback; it is not the identified SPRT consumer.
- The main dispatch then loads the interface object pointer from global `0x8006C26C`, reads the method pointer at object+8, and calls it with `(a0=object+0x18, a1=renderer+0x10, a2=0, a3=0)` (`0x800316CC–0x800316EC`).

### Evidence boundary

**Confirmed:** the Resource120 path links per-child SPRT and DR_AREA packets into the renderer's OT, then invokes a backend/interface method through the object at `0x8006C26C` using the active renderer data at `renderer+0x10`.

**Open:** the runtime value of object+8 (the actual backend method address), the method's exact semantics, and the low-level GPU/OT transfer call. No static direct store to global `0x8006C26C` was located in the base-EXE disassembly, so its runtime constructor/registration path remains to be identified. Do not label `0x80031690` itself as `DrawOTag` or claim it directly submits DMA.

No executable, Resource-1 overlay, EPICA, text, translations, font BMP, atlas, or user graphics were modified.


## 2026-12-14 correction — child+0x12 scroll step is read from event-object+0x0E

The previous interpretation of `0x8002029C` as subtracting the selected child row's own +0x0E was incorrect. The actual register base in the load at `0x80020290` is `$16`, the event-object pointer; `$17` is the selected Resource120 child row.

### Exact instructions and setup values

- `0x80020254` loads selected child `+0x0E` into `$2` (saved text-pen Y). `0x80020258` loads selected child `+0x12` into `$4` (Y displacement). `0x8002025C–0x80020264` compares their sum against signed `event_object+0x0C`.
- If `child+0x0E + child+0x12` is greater than `event_object+0x0C`, `0x80020270–0x80020278` loads `event_object+0x10` and stores it in `event_object+0x16`.
- When event-object+0x16 is nonzero, `0x8002028C` loads selected child `+0x12` into `$2`, but `0x80020290` loads the decrement step from **`event_object+0x0E`** into `$3`. `0x80020298` computes `child+0x12 - event_object+0x0E`; `0x8002029C` stores the result back to selected child+0x12.
- Resource-1 setup `0x800927B8` explicitly initializes event-object+0x0E to 2 for both slots: slot 0 at `0x8009283C`, slot 1 at `0x800928B8`. Thus this branch changes child+0x12 by exactly -2 per qualifying updater invocation.
- `0x800202A0–0x800202AC` then decrements event-object+0x16. If the resulting count remains nonzero, `0x800202B4–0x800202B8` returns status 1 before text normalization and parser submission.

### Corrected interpretation

**Confirmed:** `child+0x12` is a per-child screen-Y displacement consumed by `0x8001E880` for every SPRT. When the saved pen Y plus this displacement crosses the event object's vertical threshold, Event120 sets/refreshes a countdown (`event+0x16`) and subtracts the event object's fixed 2-pixel step from the child's Y displacement. The updater returns early while the countdown remains nonzero; normal CP932 parsing is deferred during those scroll ticks.

**Inferred:** this is a vertical scroll animation for the whole child text layer. Because each active SPRT receives the same child+0x12 displacement, the previously drawn speaker/name sprites and the lower dialogue sprites are shifted together. This gives a second plausible mechanism for the observed progressive disappearance: the upper name can move upward while the lower line remains in the lower part of the text area, potentially being covered by a subsequently drawn dialog/background layer. The static code alone does not prove which overlay covers it.

### Retraction and remaining evidence

Withdraw all earlier wording that says `0x8002029C` subtracts child+0x0E. It subtracts event-object+0x0E, which is 2 in both initialized Event120 slots. Do not call child+0x12 a missing positive parameter: the proven runtime transition is allocation zero followed by repeated negative 2-pixel updates on the scroll path.

Next: trace which Resource-1/graphics layer is redrawn over the speaker-name region during these scroll ticks, and establish whether the two Event120 child records are updated/drawn in the same or separate passes. Keep runtime visual causality marked Inferred until the covering packet/order is proven. No executable, overlay, EPICA, text, translation, font, or user graphics changed.


## 2026-12-14 confirmed 47-pixel Event120 scroll threshold and 2-pixel smooth scroll

The child+0x12 correction above now allows the scroll geometry to be resolved numerically for both Event120 slots.

### Slot initialization and threshold relation

- Slot 0 object is `G+0x14AC`. Resource-1 setup at `0x800927B8` sets event+0x0C = `0x42` (66) at `0x80092830`, event+0x0E = 2 at `0x8009283C`, and event+0x10 = 8 at `0x80092840`. Its initial text-pen Y is set through `CTX+0x1A = 0x13` (19) at `0x8009280C`.
- Slot 1 object is `G+0x14C4`. Setup sets event+0x0C = `0xE3` (227) at `0x800928B0`, event+0x0E = 2 at `0x800928B8`, and event+0x10 = 8 at `0x800928BC`. Its initial text-pen Y is set to `0xB4` (180) at `0x80092894`.
- Both slot thresholds are exactly 47 pixels below their respective initial Y: `66 - 19 = 47`; `227 - 180 = 47`.

### Scroll trigger, displacement, and parser gate

- `0x800201D4` compares `child+0x0E + child+0x12` with `event+0x0C` (`0x80020254–0x80020264`). Child+0x0E is the saved pen Y; child+0x12 is the signed screen-Y displacement added to every active SPRT by `0x8001E880`.
- When the threshold is exceeded, event+0x10 is copied to event+0x16 (`0x80020270–0x80020278`). While event+0x16 remains nonzero, the updater performs `child+0x12 -= event+0x0E`; both slots set event+0x0E=2, so the Y displacement changes by -2 pixels per updater invocation (`0x8002028C–0x8002029C`).
- The same path decrements event+0x16 and returns status 1 before text normalization and parser call when the countdown remains nonzero (`0x800202A0–0x800202B8`). Thus the visible motion is produced by repeated renderer refreshes while new text glyphs are temporarily not parsed.
- Since `0x8001E880` adds the child+0x12 displacement to every active glyph SPRT's screen Y, the scroll moves the entire accumulated text layer (including earlier speaker/name glyphs), not just the current pen or the next character.

### Confirmed mechanism and visual inference

**Confirmed:** each Event120 slot has a 47-pixel vertical threshold relative to its initial line origin; when the current pen plus scroll offset exceeds that threshold, the selected text layer is shifted upward in 2-pixel steps, and parsing is held while the scroll countdown is active.

**Inferred visual explanation:** when a long lower dialogue line wraps or advances far enough to push the pen beyond the 47-pixel threshold, the entire text layer scrolls upward smoothly. The earlier speaker/name glyphs are shifted with it; the first line can move out of the dialogue's visible panel while the lower line remains visible. This directly matches the user's “gradually erases the upper name” description. Exact frame-by-frame screenshot causality and the visible panel's masking edge are still not captured dynamically.

The 70-packet ring reuse remains a separate confirmed static mechanism that may matter for exceptionally long translated strings; it should not be used as the primary explanation unless the actual encoded glyph count reaches 70.

Next: locate the message-panel/background sprite and establish its visible upper/lower bounds and OT order relative to the scrolling text. No executable, overlay, EPICA, text, translations, font BMP, atlas, or user graphics were modified.


## 2026-12-14 exact double-buffer SPRT layout and screenshot glyph-count correction

### Two SPRT copies per 0x2C glyph record

The initializer 0x8001E644 creates two distinct 20-byte GPU sprite packets inside each 0x2C-byte glyph record:

- First packet starts at record+0x04: OT tag +0x04..+0x07, color/command +0x08..+0x0B, screen XY +0x0C/+0x0E, UV/CLUT +0x10/+0x12, and size +0x14/+0x16.
- Second packet starts at record+0x18: matching fields are at +0x18..+0x2B, with XY at +0x20/+0x22, CLUT at +0x26, and size at +0x28/+0x2A.
- Evidence: the two-iteration loop at 0x8001E724–0x8001E7B8; $fp advances by 0x14 for the second sprite copy, and $22 advances by eight for its companion DR_AREA record. Both sprite copies receive GP0 command 0x64 through 0x80033E90 and dimensions 12×14.

### Active copy selection and exact XY/CLUT destinations

- 0x80034450 returns the halfword selector at global 0x8007019C.
- The OT refresh 0x8001E880 saves that selector in $22. For each glyph record, it computes selected packet base = record_base + 0x14*selector, sets $7 = selected_packet_base + 4, then writes adjusted X to $7+8 and adjusted Y to $7+0xA (0x8001E9D8–0x8001E9F8). Thus selector 0 targets XY at record+0x0C/+0x0E; selector 1 targets record+0x20/+0x22.
- The same selected packet pointer is used for the CLUT store at $8+0x12 (0x8001EA3C): selector 0 targets record+0x12; selector 1 targets record+0x26.
- OT insertion at 0x8001EA44 uses the selected sprite's tag at record+0x04+0x14*selector. The two copies are per-buffer SPRT alternatives, not adjacent independent glyphs.

### Buffer flip and drawing-page selection

- 0x800345F0 is the buffer-flip/update routine. It toggles global selector 0x8007019C at 0x80034670–0x80034678 using sltiu old_selector,1, then calls 0x80034570 to update draw environment and 0x80034460 to update display environment.
- 0x80034570 reads the current selector at 0x80034578 and chooses the corresponding drawing-environment origin/extent table entries. 0x8001E880 also uses the selector for the per-glyph SPRT copy and per-child DR_AREA packet. When selector is zero, it adds 0x00F0 to the DR_AREA Y origin before emitting E3/E4 at 0x8001EAB8–0x8001EACC.
- Consequently, the current-frame text pass must keep three things aligned: selected SPRT copy, draw-environment page, and the per-child Y displacement applied to each sprite. The child+0x12 input is read at 0x8001E970 and added to each local glyph Y before the selected SPRT XY store. Its positive writer/value relationship to the 0xF0 page shift is still Open.

### Screenshot glyph count and ring-wrap boundary

A manual count of the supplied screenshot text gives approximately 60 ordinary packet-producing glyphs: ПУТЬ 2: = 6, the first lower line = 32, and the second lower line = 22. Ordinary spaces and LF do not create glyph packets in this parser; punctuation, digits and letters do. This is a visual/manual count, not a byte-level capture of the encoded translation.

**Correction to the symptom hypothesis:** the 70-entry packet-ring wrap is a confirmed mechanism for text objects whose cumulative ordinary-glyph count exceeds 70, but the supplied screenshot appears to remain below that threshold. It should not be presented as the cause of the overwrite visible in this particular frame unless the actual encoded text contains additional packet-producing bytes not visible in the screenshot.

### Next proof target

Find the exact Resource120 child-row writer(s) for child+0x12 and establish whether the value is toggled/synchronized with selector 0x8007019C and the 0xF0 draw-page origin. Use only a proven CTX+0x38 row pointer and index/0x40 stride. Do not reopen the user-excluded 0x800205A8–0x8002077C region or previously excluded false candidates. No game binary, overlay, EPICA data, translation, font BMP, atlas, or user graphics changed.


## 2026-12-14 correction — renderer backend vtable resolves statically to GPU DMA2 queue

The preceding checkpoint used incorrect global addresses for the renderer backend because it did not sign-extend the MIPS `ADDIU` displacement. The actual interface globals and the backend method are now resolved from the original EXE.

### Correct static object/table addresses

- In `0x80031690`, `lui $2,0x8006; lw $2,-0x3D94($2)` resolves to global `0x8005C26C`, not `0x8006C26C`. Its initialized word in the original executable is `0x8005C22C`.
- The static table at `0x8005C22C` contains method pointers. At offset +0x08 it contains `0x80032F10`; at offset +0x18 it contains `0x80032E74`.
- `0x80031690` loads the table pointer from `0x8005C26C`, obtains `method = word[0x8005C22C+0x08]` and `callback = word[0x8005C22C+0x18]`, then invokes the method as `(a0=callback, a1=renderer+0x10, a2=0, a3=0)` (`0x800316D0–0x800316EC`). Thus neither pointer is unresolved runtime registration data.
- The separate globals are `0x8005C270 = 0x80030310` (optional diagnostic/formatting callback) and status byte `0x8005C276`; the previous references to `0x8006C270/0x8006C276` are withdrawn.

### Backend method 0x80032F10 and DMA callback 0x80032E74

- `0x80032F10` accepts the callback pointer, renderer/OT data pointer, optional word count and extra argument. It tracks a 64-slot ring using globals `0x8005C39C` (write index) and `0x8005C3A0` (read index); indices wrap with `& 0x3F` (`0x80032F5C–0x80032F78`).
- It queues callback/source/extra-argument fields in records with 0x60-byte stride under `0x800668E0` (`0x8003305C–0x80033158`), then advances the ring index and invokes queue service `0x800331C0` (`0x8003315C–0x80033184`). If the queue is full, it enters the wait/flush path through `0x800336E0` and `0x800331C0`.
- The callback pointer supplied by the static table is `0x80032E74`. This routine writes GP1 DMA-direction command `0x40000002` to the register address stored at `0x8005C37C` (initialized to hardware address `0x1F801814`), writes the renderer OT/list pointer to the DMA2 MADR address stored at `0x8005C380` (`0x1F8010A0`), clears BCR through `0x8005C384` (`0x1F8010A4`), and writes control value `0x00000100` through `0x8005C388` (`0x1F8010A8`).
- Queue service `0x800331C0` checks/dispatches queued entries and invokes the stored callback with its stored pointer/argument. Therefore the Resource120 handoff is not merely a generic software renderer call: the static backend method queues the prepared OT/list and the supplied callback programs the PS1 GPU DMA2 path.

### Resource120 end-to-end rendering chain (static)

`0x80019CE8` → `0x8001E880` (prepare/link Resource120 child SPRTs and DR_AREA) → `0x80035250` → `0x80031690` → static method `0x80032F10` → queue service `0x800331C0` → callback `0x80032E74` → GPU/DMA2 registers `0x1F801814` and `0x1F8010A0/0x1F8010A4/0x1F8010A8`.

**Correction:** withdraw the earlier claim that the object+8 backend method target and its global address were unresolved runtime data; the signed-offset correction and original static pointer table resolve them. Keep the hardware interpretation limited to the exact register writes above; do not infer a runtime emulator capture.

No executable, Resource-1 overlay, EPICA, text, translations, font BMP, atlas, or user graphics were modified.


## 2026-12-14 confirmed cause of progressive speaker-name disappearance — whole Event120 text layer scrolls

The renderer evidence now joins the Event120 scroll state machine to the selected double-buffered SPRT records. This is the primary static explanation of the reported symptom; it is distinct from the 70-packet ring wrap.

### Trigger and exact scroll amount

- In `0x800201D4`, `$17` is the selected Resource120 child row and `$16` is the selected event object. At `0x80020254–0x80020264`, it compares `s16[child+0x0E] + s16[child+0x12]` against `s16[event+0x0C]`.
- Slot 0 starts with pen Y `0x13` and threshold `0x42`; slot 1 starts with pen Y `0xB4` and threshold `0xE3`. Both thresholds are exactly 0x2F (47) pixels below their respective initial pen Y. The line step is 16 pixels.
- If the current pen plus the scroll displacement exceeds the threshold, the routine copies `event+0x10` to `event+0x16` at `0x80020270–0x80020278`. Event setup configures `event+0x10 = 8` and `event+0x0E = 2` for both slots.
- While `event+0x16` is nonzero, `0x8002028C–0x8002029C` performs `child+0x12 := child+0x12 - event+0x0E`, i.e. a 2-pixel upward shift per `0x800201D4` invocation. It then decrements `event+0x16` at `0x800202A0–0x800202AC`.
- When the countdown remains nonzero, `0x800201D4` returns status 1 through `0x8002057C` at `0x800202B4–0x800202B8`, before its normalizer and CP932 parser call. A full eight-step scroll therefore shifts the selected child layer upward by 16 pixels (one text line) while temporarily pausing new glyph parsing.

### Why the speaker name moves with the lower dialogue

- The glyph helper `0x8001EDF4` stores each glyph's local X/Y in its packet record. The OT refresh `0x8001E880` iterates all active records of the selected child and adds that child's `+0x10/+0x12` to every glyph's local X/Y before writing the selected buffer's SPRT coordinates.
- Thus changing child+0x12 does not move only the next glyph or the current lower line. It shifts **every active glyph packet owned by that child row**, including glyphs already rendered earlier in the same string.
- Original Resource120 block 2 contains speaker name and dialogue as one CP932 string: `帝国兵２\r\n「この村に想機は\r\n　この２機しか無いようです。`. The screenshot-to-block identity is still Inferred, but the speaker and message being in the same source string is confirmed for this block. Consequently, when scrolling is triggered for that child, the speaker glyphs and lower dialogue glyphs share the same displacement.
- The two per-buffer SPRT copies do not prevent this: `0x8001E880` updates whichever copy is currently selected by `0x8007019C`, using the same updated child+0x12 value. The next buffer pass uses its alternate copy and the same logical scroll displacement.

### Conclusion and distinction from glyph-ring overwrite

**Confirmed mechanism:** after the pen reaches the 47-pixel vertical threshold, Event120 reduces the child row's Y displacement by 2 pixels on each scroll step, for eight steps (16 pixels total); the renderer applies that displacement to every active glyph SPRT in the child.

**Inferred visual consequence:** the speaker/name line moves upward together with the lower dialogue and can leave the dialogue panel's visible area as more lower lines are added. It appears to be erased, but the static code path shows a whole-layer scroll, not a write-over of the name's glyph packets.

The 70-packet ring wrap is a separate mechanism. The supplied screenshot has about 60 visible ordinary glyphs, below the 70-record limit, so ring reuse is not the primary explanation for the described gradual movement. The ring may still matter for very long strings whose ordinary glyph count exceeds 70.

### Remaining renderer task

The per-child DR_AREA defaults to full 320×240, so it is not the 47-pixel dialogue-window clip. Next identify the message-panel/background sprite and establish its visible top/bottom bounds and OT order relative to the scrolling text. That will show exactly where the upward-moving name is covered or leaves the panel. No executable, overlay, EPICA, text, translations, font BMP, atlas, or user graphics changed.


## 2026-12-14 CP932 line pitch and 320-pixel wrap boundary complete the scroll geometry

The context initializer `0x8001942C` provides the two remaining constants needed to relate the scroll trigger to normal text wrapping.

### Exact context fields

- Resource120 calls the initializer with `a1=0`, `a2=0` at base call sites `0x80017940` and `0x800188EC`.
- `0x80019478` stores incoming `a1` into `CTX+0x24`, so the left text margin is 0.
- `0x80019480` adds `0x140` to the same incoming `a1`; `0x80019484` stores it to `CTX+0x14`, and `0x800194A8` stores it to `CTX+0x26`. Thus the right wrap boundary `CTX+0x26` is 320 pixels.
- `0x800194AC` loads literal `0x10`; `0x800194B0` stores it to `CTX+0x28`. The explicit LF and automatic-wrap paths both add this field to Y, so line pitch is 16 pixels.
- The same initializer sets `CTX+0x12=0x140` (320-pixel width) and `CTX+0x14=0xF0` (240-pixel height), matching the 320×240 DR_AREA dimensions copied into each selected child row.

### Numeric relation to the Event120 scroll threshold

- Slot 0 starts at Y=19 and has threshold 66. With 16-pixel line pitch its row positions are 19, 35, 51, 67; the fourth line crosses the threshold because 67 > 66.
- Slot 1 starts at Y=180 and has threshold 227. Its positions are 180, 196, 212, 228; again the fourth line crosses because 228 > 227.
- Therefore both slots allow three 16-pixel lines before the fourth line triggers the 47-pixel scroll threshold.
- A long line also triggers the same transition if its X coordinate crosses the 320-pixel boundary and the `0x8001EDF4` automatic-wrap guard advances Y by another 16 pixels.
- Each scroll cycle applies eight 2-pixel reductions to child+0x12, for 16 pixels of upward movement in total, while parser execution is gated by event+0x16.

### Stronger visual explanation

**Confirmed static geometry:** 320-pixel line boundary; 16-pixel line pitch; three initial text lines fit before the fourth line crosses the 47-pixel threshold; each scroll countdown shifts every active sprite in the child by 16 pixels upward.

**Inferred screenshot behavior:** when the lower line is long enough to auto-wrap to a fourth line (or the dialogue otherwise reaches the fourth row), the text layer scrolls upward. The speaker name moves with the lower dialogue: from Y=19 to Y=3 after one scroll cycle, then to Y=-13 after a second. At that point its SPRTs lie above the visible frame and are clipped, while later dialogue remains near the bottom of the text area. This is a direct geometric explanation for the progressive disappearance; no per-character erase operation is needed.

This is static code/dataflow proof of the layout and scroll mechanism, not a runtime emulator trace. The exact Russian encoded block and exact screenshot event slot remain unverified. The independent 70-packet ring reuse remains a separate secondary mechanism.

No executable, Resource-1 overlay, EPICA, text, translations, font BMP, atlas, or user graphics were modified.


## 2026-12-14 event-block auxiliary image upload and unrelated full-screen reveal routine

### Confirmed prefix-0 image/CLUT upload at 0x800775CC

For the selected block resolved by 0x800942F8, the first opaque prefix byte is passed to 0x800775CC at 0x800943C0. The call arguments are:
- a0 = *(G + object_index*0x84 + 0x1B4), a1 = block[0], a2 = selected event-slot index; G = *(0x80066628).
- 0x800775CC indexes a halfword offset table with a1*2, forms a source pointer within the event object's graphics data, and calls 0x80015770 to prepare/copy that image data.
- It submits a LoadImage rectangle at VRAM (x=0x388 or 0x39C, y=0x30, w=20, h=200). The X choice is based on a2: slot 0 uses 0x388, slot 1 uses 0x39C.
- It then submits a second LoadImage rectangle for a 32×1 CLUT at (x=0x380 or 0x3A0, y=0xF8, w=32, h=1), again chosen by slot 0/1.
- The image-source bank is double-buffered through global 0x80097638: the helper selects source base G+0x530B4 or G+0x53834, then toggles the selector.

For Resource120 block 2, the already documented prefix is 00 00 01, so its prefix-0 image selector passed to this loader is zero.

**Evidence boundary:** this confirms an event-block-keyed 20×200 image and a 32-color CLUT upload associated with each event slot. It does not yet identify the image's semantic role (dialogue panel, portrait, border, or another event graphic), nor which screen-space SPRT uses the uploaded UV/CLUT. Do not label it as the dialogue window until that packet-to-texture link is proven.

### 0x800776D0 is a full-screen reveal/wipe pass, not the persistent text panel

Two Resource-1 dialogue/event state functions call 0x800776D0 at 0x80094F28 and 0x80095154 after their display setup calls.

Static geometry inside 0x800776D0:
- It calls 0x80019C74 to select/reset the render environment, then 0x80076AFC, 0x80019DAC and 0x800763E0 as the per-step renderer update.
- A ten-iteration loop changes a DR_AREA rectangle from the centre outward: first effective rectangle 32×24 at the centre, then expands by 32 pixels horizontally and 24 vertically while moving the origin 16 pixels left and 12 pixels up each step; the tenth rectangle is 320×240.
- It builds the DR_AREA E3/E4 packet with 0x80031E60 and inserts it into the renderer OT.
- It separately builds a GP0 0x28 flat-shaded four-point polygon at render-object +0xAA3C with vertices (0,0), (320,0), (0,240), (320,240), RGB (16,16,16), and the semi-transparency bit set.
- It builds an associated draw-mode packet at render-object +0xAA54 and submits a complete frame after each of the ten iterations through 0x80035250.

**Confirmed bounded interpretation:** this routine performs a ten-frame expanding full-screen reveal under a semi-transparent dark overlay. Its geometry is a screen transition/wipe, not a persistent dialogue-panel rectangle and not the repeated per-message 2-pixel scroll. Do not attribute the screenshot's lower-line effect to this one-time transition pass.

### Next proof target

Find the SPRT whose UV/CLUT resolves to the event image uploaded by 0x800775CC; compare its screen position and OT insertion order with the scrolling text. This should identify whether the loaded 20×200 resource is the dialogue-window border/background or another event graphic. Do not reopen 0x800205A8–0x8002077C or any previously excluded candidate. No executable, overlay, resource, translation, font BMP, atlas, or user graphics changed.


## 2026-12-14 scroll displacement sequence explains the progressive clipping of the speaker row

Combining the confirmed 16-pixel line pitch, 2-pixel scroll step, eight-count countdown, and 14-pixel SPRT height gives the exact per-cycle displacement of the first line.

- Every scroll trigger seeds `event+0x16=8`; each updater tick subtracts 2 from child+0x12 and decrements the countdown. Eight refreshes therefore move every active glyph SPRT in the child upward by 16 pixels.
- The first speaker glyphs are variable-size SPRTs with 12×14 dimensions. The initial speaker baseline is Y=19 (slot0) or Y=180 (slot1).
- For slot0, successive completed scroll cycles move the speaker baseline 19 → 3 → -13 → -29. With a 14-pixel-high sprite, baseline -13 leaves at most the final pixel row at screen Y=0; baseline -29 places the entire glyph above the 0..239 draw area. For slot1 the same relative values apply after subtracting its initial Y=180.
- At the same time, a line that crossed the threshold at Y=67 is shifted to Y=51 by one scroll cycle; new dialogue can continue from this lower baseline after the countdown releases parser execution.
- `0x8001E880` recomputes every active SPRT's screen Y from its local Y plus child+0x12 each refresh, and inserts the updated packet in the OT. The movement affects previously drawn speaker glyphs and newer dialogue glyphs together.

**Inferred visual result:** the name is not explicitly erased character by character. The whole text layer is shifted upward in visible 2-pixel increments; its 14-pixel name glyphs progressively cross the top edge and become clipped, while the current lower line remains near the text window's bottom. Three full 16-pixel cycles are enough to move a glyph starting at Y=19 entirely above the frame.

This exact sequence is statically implied by the confirmed instruction/dataflow values; it is not an emulator frame capture. No game data or user graphic was modified.

## 2026-12-14 actor render-object viewport separated from Event120 text clip

A second draw-area packet was found in the Resource-1 actor/event renderer function beginning at 0x8007915C. It is not the per-child rectangle generated by the Event120 text refresher.

### Exact owner and rectangle

- The function obtains the selected actor/unit record from G + 0x1A8 + unit_index*0x84 (unit index from the input object+0x178) and sets CTX = G+0x142C.
- It allocates a separate render object at stack local +0x908 and initializes its OT-list pointer at object+4. The rectangle packet target is an indexed per-actor record: render_object + 0x8028 + index*0x38 (index is saved at stack +0x918).
- At 0x8007A3F4–0x8007A470, the function builds a DR_AREA rectangle with X = a selected coordinate base + 0x0B, Y = 0x10 when buffer selector is 1, or Y = 0x100 when selector is 0; width=0x74 (116), height=0x90 (144). It calls 0x80031E60 with a0 pointing to that per-actor record.
- It links that DR_AREA packet into the per-actor OT list at render_object+4+0x3FFC via 0x80033DA0 at 0x8007A48C–0x8007A498.
- Immediately afterwards it builds a second full-page DR_AREA: origin (0,0) for selector 1 and (0,0xF0) for selector 0, extent 0x140×0xF0 (320×240), and links it at the render object's base OT head (0x8007A4BC–0x8007A4F8).
- The Y coordinate of the 116×144 rectangle is thus 16 pixels below the top of the selected framebuffer page: selector 1 uses 16; selector 0 uses 0x100 = 240+16. The full-page rectangle is the corresponding page origin.

### Boundary: not the Event120 dialogue-panel clip

The Event120 child refresher 0x8001E880 independently emits per-child draw-area state from the selected child row+0x18/+0x1C. Its rows currently initialize to full-screen 320×240 in 0x8001FE88. The 116×144 rectangle above is instead stored in the separate render object's indexed records and linked at its own OT list head/bucket.

Confirmed: the 116×144 packet belongs to an indexable actor render object and tracks the double-buffer page origin. It is not the 47-pixel Event120 scroll threshold and is not the Event120 child draw-area record.

Not assigned: the exact visible element clipped by this actor viewport (actor sprite, portrait/model, or another actor-associated graphic). Its semantic use and relation to the text panel remain Open. Do not call it the dialogue box or use it as evidence of the dialogue's clipping edge.

### The prefix image loader also remains a separate actor graphic path

- 0x8007915C selects the actor/unit record and calls 0x800775CC using a0=*(unit+0x0C), a1 returned from 0x80081938(unit,...), and a2=0 for slot 0 (0x8007924C–0x80079268).
- The loader indexes a per-unit halfword offset table and uploads a 20×200 image to VRAM X=0x388/Y=0x30, plus its 32×1 CLUT at X=0x380/Y=0xF8. For the other text slot it uses X=0x39C and CLUT X=0x3A0.
- This proves the uploaded data is selected through actor/unit data and the event-block prefix. It still does not identify the image's actual screen-space SPRT or semantic role. Keep it separate from the text glyph atlas and from the 116×144 DR_AREA until a matching UV/CLUT consumer is found.

No game binary, overlay, resource, translation, font BMP, atlas, or user graphics changed.


## 2026-12-14 confirmed Event120 OT order and candidate for atomic oldest-line removal

### Confirmed packet order

- In `0x8001E880`, each active glyph SPRT is inserted into the caller's OT head through `0x80033DA0` at `0x8001EA44`.
- `0x80033DA0` makes the supplied packet the new head: it copies the previous head's low-24-bit link into the packet tag and stores the packet tag pointer in the head.
- After processing the selected child's glyph records, `0x8001E880` inserts that child's DR_AREA packet into the same OT head through `0x80033DA0` at `0x8001EAF0`. Because this is a head insertion performed after the glyph insertions, the DR_AREA is encountered before those glyph SPRTs during OT traversal. Its GP0 E3/E4 state therefore clips that child's following glyph packets.
- The current child rectangle is initialized as x=0, y=0, width=320, height=240. The GPU clip is functional, but its present top edge does not protect the speaker row from the shared upward scroll.

### Candidate renderer correction — proposed, not patched

A line-discrete version can use the existing per-child DR_AREA instead of deleting glyph packets individually:

- Give each Event120 child a fixed clip top equal to its initial first-row Y, keeping the right/bottom frame edges: slot 0 top Y=19 and height=221; slot 1 top Y=180 and height=60; X=0 and width=320. These are proposed logical screen-space values; apply the normal 0xF0 page adjustment for the inactive/alternate draw-buffer path.
- Change the current 8 updates × 2 px scroll into one update × 16 px: slot 0 setup currently writes step 2/count 8 at 0x8009283C/0x80092840; slot 1 at 0x800928B8/0x800928BC. The exact instruction encoding and safe patch site still need to be established.
- Expected logical result: slot 0 speaker SPRTs move Y=19→3, below the clip top Y=19, while the first dialogue row moves Y=35→19 and remains visible. Slot 1 behaves as 180→164 and 196→180. The oldest row is therefore removed at once instead of being clipped progressively.

### Remaining proof before a binary patch

- The selected SPRT copy's screen-Y page mapping must be matched to the DR_AREA's +0xF0 adjustment when buffer selector 0 is active. The current static note proves the area-page adjustment and selector-specific SPRT copy, but not their exact Y-coordinate synchronization.
- The per-row clip values must be applied only to the two Event120 child rows, not globally in the shared allocator.
- No EXE, Resource-1 overlay, EPICA, text, font, atlas, BMP, metrics or user graphics were changed. This is a patch design, not a tested binary patch.


## 2026-12-14 Resource120 smooth-scroll parameters located in Resource-1 setup

The original archive was re-opened and Resource-1 was extracted from EPICA ID 1 (stored raw at EPICA offset 0x25800; runtime base 0x8006BDB8). The two Event120 slots share these setup constants:

- `0x80092828` is `addiu s2,zero,2`; `0x8009283C` stores that value as slot-0 event-object+0x0E, and `0x800928B8` stores the same value as slot-1 event-object+0x0E.
- `0x80092838` is `addiu s5,zero,8`; `0x80092840` and `0x800928BC` store that value as event-object+0x10 for slots 0 and 1.
- The updater `0x800201D4` subtracts event-object+0x0E from child+0x12 and decrements event-object+0x16. If the post-decrement count remains nonzero, it returns before parsing. With parameters 2/8, the established result is eight 2-pixel refreshes. Proposed values 16/1 would produce one 16-pixel displacement; because the countdown reaches zero on that invocation, parser work can resume in the same updater call.
- Static patch mapping in the original EPICA file: Resource-1 runtime VA `0x80092828` maps to resource-relative `0x26A70` / EPICA absolute `0x4C270` (word `0x24120002`); VA `0x80092838` maps to resource-relative `0x26A80` / EPICA absolute `0x4C280` (word `0x24150008`). Proposed replacement words are `0x24120010` and `0x24150001` respectively. No bytes were changed.

### Important visual boundary

One atomic 16-pixel shift gives these logical baselines: slot 0 `19,35,51,67 → 3,19,35,51`; slot 1 `180,196,212,228 → 164,180,196,212`. This is the requested row movement (row 2 occupies row 1; row 3 occupies row 2). However, the current confirmed Event120 GPU DR_AREA defaults still begin at Y=0, so the former first row at Y=3 is not removed by that full-screen clip alone.

**Still required for the complete fix:** a slot-local, persistent top boundary at the original first-row baseline (slot 0 Y=19; slot 1 Y=180), or another independently proven mask/erase pass. Do not treat the two immediate changes as a complete patch. The Resource-1 callsites at `0x80092880` and `0x800928F8` pass rectangle-like values `(0,19,320,221)` and `(0,180,320,60)` to `0x8002077C`, but their effect is not reinterpreted here because the user-excluded `0x800205A8–0x8002077C` range must remain closed. No EXE, overlay, EPICA, text, font, atlas, BMP, metrics or user graphics changed.


## 2026-12-14 correction — Event120 row compaction is preserved; only scroll cadence is patched

The user's clarified target is the existing game's row-compaction behaviour: after a one-line scroll, the previous second line takes the first line's position, the third takes the second's, and so on. The extra proposal to redesign the Event120 DR_AREA rectangle is withdrawn as unnecessary/unverified for this change. Preserve the existing text layout, line pitch and clipping setup; do not introduce new line-coordinate logic.

- Resource-1 setup currently supplies the same scroll step `2` and countdown seed `8` to both slots: `0x80092828` / `0x80092838`, stored at `0x8009283C` / `0x80092840` for slot 0 and `0x800928B8` / `0x800928BC` for slot 1.
- The narrow patch is `step=16`, `count=1`. The existing updater performs the same net -16px row shift in one update rather than eight visible -2px updates. The 16px line pitch and parser's existing row advancement remain untouched.
- In original EPICA, Resource-1 is raw resource ID 1 at file offset `0x25800`; its runtime VA `0x80092828` maps to resource-relative `0x26A70` / EPICA `0x4C270` (`0x24120002` → `0x24120010`), and VA `0x80092838` maps to resource-relative `0x26A80` / EPICA `0x4C280` (`0x24150008` → `0x24150001`). Exactly two immediate bytes change.
- Added `tools/epica/patch_event120_atomic_scroll.py`; it locates Resource-1 through the EPICA directory, checks both expected instruction words, writes to a separate output file, preserves every other byte, and safely accepts an already-patched input. Four unit tests cover minimal diff, idempotency, invalid instructions and truncated resources.
- Static verification against the original 46,120,960-byte EPICA container found only byte offsets `0x4C270` and `0x4C280` changed. No emulator/runtime screenshot test has yet been run; this is the tested binary-data patcher, not a claim of in-game visual verification.


## 2026-12-14 — Event120 patch integrated into EPICA pack

The atomic Event120 row-scroll patch is now integrated in `tools/epica/epica_tool.py` rather than kept as a standalone patch script. The regular `pack` command accepts `--event120-atomic-scroll`; the full build BAT passes this option, and the verify BAT checks the final EPICA container with `verify-event120-scroll`. It still changes only the two researched Resource-1 instruction words at payload offsets `0x26A70` and `0x26A80` (step 2→16, count 8→1). The game's existing row compaction is unchanged. Five focused unit tests now target the integrated helper. In-game verification has not yet been performed.


## 2026-12-16 correction — exact 82-glyph string reaches the 70-record Event120 ring

See `docs/RESOURCE120_PACKET_RING_OVERFLOW_2026-12-16.md` for the complete byte/count calculation.

- The exact build-kit `seed/0120.json` block 2 contains 19 speaker glyphs, 37 glyphs on dialogue row 1 and 26 on dialogue row 2: 82 in total.
- The encoder `patch_ascii_compat.py::CUSTOM_GAME_TEXT_BYTES` maps normal spaces to `84 9F`. Because this is a two-byte marker, every space takes the ordinary glyph packet path, rather than the parser's one-byte ASCII-space pen-only path.
- The 70-entry per-child packet limit therefore overflows by 12. The final `и две машины` reuses child packet entries 0–11, replacing the first 12 speaker characters `Имперский со`.
- This supersedes the earlier approximate ~60-glyph count and the conclusion that the supplied screenshot could not cross the 70-record ring.
- This is independent of the vertical scroll countdown. This block has two LF controls, reaches baseline Y=51 from Y=19, and does not reach the slot-0 threshold66 fourth-line trigger.
- Static arithmetic is confirmed; no live emulator capture is claimed. No binary/asset was changed.
