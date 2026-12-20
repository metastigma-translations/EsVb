# Resource482 record 38: text-count and allocation trace (2026-12-20)

## Scope and symptom

This checkpoint investigates the reported disappearance of the Russian speaker label **«Кам»** while the following dialogue line is being displayed. The source record under examination is Resource482, nested text-bank record 38:

```text
Japanese:
カモーシュ
「逆に私がいた方が
　また村が襲われる。

Russian translation supplied for the test:
Камош:
"Наоборот, если я останусь,
 на деревню снова нападут.
```

The reported symptom is that the prefix «Кам» is rendered and then disappears by/before completion of the second line. This is a user-observed runtime result, not a result reproduced by the static analysis in this checkpoint.

**Scope boundary:** this is a Resource482 text/buffer investigation. It is not the previously investigated Resource120/Event120 three-row glyph-ring case. No Resource120 capacity, scroll, or atomic-scroll patch is evidence for this record.

## Evidence inputs

The following files were used in the local analysis environment; the original game inputs and extracted resource payloads remain local and are not added to Git:

| Input | Size | SHA-256 |
|---|---:|---|
| Original main resource container `EPICA.BIN` | 46,120,960 | `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e` |
| Original executable `SLPS_014.65` | 346,112 | `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a` |
| Extracted Resource0 payload `0000.bin` | 147,336 | `d75fcaa72eba7ebed44565663aa4dc2a41d7d35ea65f911b080a81330a3a0424` |
| Extracted Resource482 payload `0482.bin` | 268,352 | `6de3dd3482fda8a59bc645ff795ba1a9fcdf1a576d996d99fef3163a638ee3da` |
| Nested dump `0482.json` | 18,317 | `699481344d536053878d7539dff0cebf96b63a8f114077eee018f6a33351c723` |

The nested-dump metadata identifies the format as `nested-le32-le16-text-bank`, with 9 outer segments, 16-bit little-endian inner pointers, 46 pointer entries, a 92-byte pointer table, and CP932 text. The 268,352-byte source payload hash matches the extracted Resource482 file.

## Confirmed: record identity and bytes

- Record index: **38** (zero-based).
- Record-relative offset: **1693 / 0x69D**.
- Original end: **1745**.
- Text payload length: **50 bytes**; the record suffix is **`00 00`**.
- The exact Japanese byte sequence from this record occurs once in the extracted Resource482 payload, at absolute file offset **`0x979`**, and was not found in the other extracted external resource payloads examined.
- The nested dump reports this same record as Resource482 record 38; it is not an Event120 record.

## Confirmed: executable helper 0x8002084C counts display tokens

Main-executable routine **`0x8002084C`** is a byte/token counter used by the text path. Its relevant logic, reconstructed from the MIPS instructions, is:

1. Start a count at zero and scan until the terminating zero byte.
2. For a byte in the tested two-byte lead ranges (the routine checks `(byte & 0xE0) == 0x80` or `0xE0`), consume the next byte and count the pair as one token.
3. The CP932 ideographic-space pair `81 40` is an explicit exception and is not counted.
4. For other single-byte values, count only the printable range `0x28..0x7E`.
5. Consequently, LF (`0A`), ASCII space (`20`), a double quote (`22`), and the ideographic-space pair do not increase the count.

Applying this helper's rules to the original Japanese text gives **23 counted tokens**. This is the helper's count, not the byte length and not a measurement of rendered pixel width.

For the Russian test string, if every Cyrillic glyph is encoded by the project's custom two-byte token family and the ASCII punctuation/whitespace remains in the same form assumed by the simulation, the helper's count is:

| Line | Counted tokens |
|---|---:|
| `Камош:` | 6 |
| `"Наоборот, если я останусь,` | 23 |
| ` на деревню снова нападут.` | 22 |
| **Total** | **51** |

The 51-token value is conditional on the actual importer's encoded bytes matching that token convention. The exact final encoded payload emitted for this specific translation still needs to be captured from the user's build before treating 51 as an end-to-end runtime measurement.

## Confirmed: Resource0 contains a count → allocate → parse path

Resource0 is mapped at runtime with overlay base **`0x8006BDB8`**. Within that overlay, function **`0x80082F30`** contains a per-string path with this order:

1. It resolves a string-set pointer using the global pointer at main-RAM address `0x8008FC8C` and the associated `+0xF764/+0xF765` offset arrays.
2. For each selected string pointer, it calls main-executable helper **`0x8002084C`**.
3. It stores the returned count in the relevant global field (the traced store is at the Resource0 routine's `+0xEAF6` field).
4. It passes that count to main-executable allocator **`0x8001FE88`**.
5. It then passes the same string pointer to main-executable parser/renderer **`0x80020028`**.

Thus, on this particular path, **the allocation count is computed from the current contents of the same pointer later passed to the parser**. If the Russian bytes are already present at that pointer when `0x8002084C` runs, this path should size the allocation from the Russian token count (conditionally 51), not from the original Japanese count (23).

Direct Resource0 call sites found for `0x80082F30` are **`0x80087504`** and **`0x800875E0`**. The static trace has not yet connected either call site to Resource482 record 38.

This is a critical constraint: the discovered counter/allocator sequence is real, but it does **not** by itself prove the root cause of the disappearing label. A Japanese-sized allocation followed by Russian rendering would require a late text substitution, a different pointer at allocation time, a different renderer path, or another buffer/slot limit. None of those alternatives is yet confirmed.

## Resource0 three-resource group path: corrected table address; Resource482 candidate disproved

The earlier address `0x8006AB28` was an instruction-decoding error and is withdrawn. Recomputing the effective address from the actual MIPS immediates gives a static EXE table at **`0x8005AB28`**:

- Main-EXE helper `0x800210C8` executes `lui v0,0x8006` at `0x800210CC`, followed by `addiu v0,v0,-21720` at `0x800210D0`. The signed immediate is `-0x54D8`; the effective address is therefore `0x80060000 - 0x54D8 = 0x8005AB28`, not `0x8006AB28`.
- The PS-X EXE loads at `0x80010000`; the corresponding file offset is `0x800 + (0x8005AB28 - 0x80010000) = 0x4B328`. The bytes at that offset are present in the original executable, so this is static initialized data, not a dynamically populated BSS table.
- The 32 consecutive LE16 entries at `0x8005AB28` are:
  `422, 424, 426, 428, 422, 422, 422, 430, 432, 434, 436, 438, 440, 442, 444, 446, 448, 450, 452, 454, 456, 458, 460, 462, 464, 466, 468, 470, 472, 474, 476, 477`.
  The first 31 entries select even resource IDs in the 422–476 range (with the three repeated 422 entries); the final entry is 477. The following halfword is zero and the subsequent bytes no longer follow this resource-ID sequence.
- `0x800210C8` sign-extends its A0 index, multiplies it by two, reads one LE16 value from this table, then stores that resource ID and the consecutive IDs +1 and +2 at `0x80066678`, `0x8006667A`, and `0x8006667C`.
- Resource0 caller `0x800882F8` loads context byte `EB65` into A0 and `EB66` into A1 before calling `0x80082630`. The callee saves A0 as S2 and passes S2 to `0x800210C8`; its prologue replaces A1 with a different value before the call. Thus **EB65**, not EB66, is the lookup index on this path.
- The only direct Resource0 caller of `0x80082630` found is `0x800882F8`. This path therefore selects from the static 422–477 group table; it has no entry for Resource482 and is **not** the loader path for record 38. The prior candidate connection to Resource482 is falsified.

This correction does not establish which path actually supplies record 38. It only closes the specific `0x882F8 → 0x82630 → 0x210C8` candidate and corrects the table address.

## What this says about the earlier Event120 patch

The Event120 first-child range of 70 entries (and the experimental 160-entry change) belongs to the separately traced Resource120/Event120 path. No code/data link has been established from Resource482 record 38 to that ring.

Even as a simple capacity comparison, the conditional 51-token Russian string is below 70. Therefore a claim that this exact record fails solely because “the Event120 70-entry ring is too small” is unsupported. A different smaller child allocation or shared-buffer limit remains possible, but it must be located in the actual Resource482 runtime path.

Do not reintroduce the removed `--event120-atomic-scroll` or `--event120-dialogue-ring-160` flags; they are unrelated to this trace and were explicitly rejected as non-working attempts.

## Evidence ledger

### Confirmed

- Resource482 record 38 identity, pointer-table metadata, relative offset, text length, suffix, and unique match at Resource482 payload offset `0x979`.
- Main-EXE helper `0x8002084C` token-count rules and 23-token count for the original Japanese record.
- Resource0 `0x80082F30` performs count → allocate → parse in that order, using the same string pointer for the counter and parser.
- Direct Resource0 call sites of `0x80082F30`: `0x80087504` and `0x800875E0`.
- Separate Resource0 route `0x800882F8 → 0x80082630 → 0x800210C8`, including the dynamically indexed three-resource group lookup.

### Inferred / conditional

- The Russian test string would count as 51 tokens **if** its encoded bytes use one two-byte custom token per Cyrillic glyph and retain the assumed ASCII punctuation/whitespace.
- Reuse of a small packet/draw buffer could explain a prefix disappearing during later line rendering, but no such buffer has been tied to this record yet.

### Open

- Which Resource0/other overlay caller actually selects Resource482 record 38 at runtime.
- Whether the text pointer already contains the Russian translation when the allocator counts it.
- Whether the actual translation encoder emits exactly the token sequence assumed by the 51-token simulation.
- The exact size/units and ownership of the buffer used by the renderer for this record.
- Whether the disappearing prefix is overwritten by a later glyph, reset by another state transition, or hidden by a separate rendering/layer operation.

## Next executable investigation

1. Trace both `0x80087504` and `0x800875E0` callers backward to the state/context and resolved resource/string-set index; determine whether either can select Resource482 record 38.
2. Trace the runtime initialization/population of lookup table `0x8006AB28`; map the relevant key to its three resource IDs and check whether 482 participates.
3. Capture the actual imported/encoded bytes for record 38 and run the exact `0x8002084C` rules on those bytes.
4. At the confirmed runtime caller, compare the pointer contents and allocation count at `0x8002084C`/`0x8001FE88` with the pointer consumed by `0x80020028`; only then decide whether a count/allocation patch is justified.
5. Reproduce the exact disappearance while monitoring the owning buffer/packet index and draw/atlas writes. Do not change font BMPs, glyph metrics, Resource120 capacity, or scroll cadence during this investigation.

## Change and test record

- This checkpoint is static disassembly/data analysis only.
- **No source files, resource payloads, executable bytes, font BMP, or runtime patch were changed.**
- No game binaries or extracted proprietary payloads are added to this repository.
- No build or in-game reproduction is claimed.

## Correction: earlier 58-token estimate withdrawn (2026-12-20)

An earlier conversational summary stated that the Russian rendering occupied 58 glyph packets. That value is not supported by the documented instruction-level counter and has not been reproduced from the actual imported byte stream; **withdraw 58 as an established measurement**.

The only current static estimate for the Russian string is **51 tokens, conditional** on the importer emitting one two-byte custom token per Cyrillic glyph and retaining the assumed ASCII punctuation/whitespace bytes. The Japanese source count of 23 is the confirmed result of applying helper `0x8002084C` to the source record. Neither 51 nor any other Russian count is an end-to-end runtime measurement until the exact bytes emitted by the user's current build are captured and passed through the helper's exact rules.

This correction does not change the main allocation conclusion: `0x80082F30` counts and allocates from the current contents of the same pointer later passed to `0x80020028`; the caller-to-Resource482-record38 connection and actual runtime buffer owner remain Open.

## Raw-byte search correction (2026-12-20)

The user-supplied `raw_text_hex` for record 38 is complete, including the `82 EA` pair near the end. The first local exact-search attempt accidentally omitted that pair while copying the search literal and returned no hit; that empty result was a malformed-query artifact and is withdrawn. Rechecking the complete source byte sequence confirms the single match at decoded Resource482 payload offset `0x979`, consistent with record-relative offset `0x69D`, text length 50 bytes, and suffix `00 00`.

## Corrected next investigation

1. Trace `0x80087504` and `0x800875E0` backward to the producer of their A0 selector (context `EB66`), the selected string-set index, and the actual runtime pointer held in `0x8008FC8C`.
2. Trace the five observed stores to `0x8008FC8C` (Resource0 PCs `0x80081234`, `0x800840D8`, `0x80086A1C`, `0x8008943C`, `0x8008D4D0`) through their `0x800300F0` call results and determine which initialization applies to the target scenario.
3. Recover the selected offset table read by `0x80082F30` at `s7 + 0xF764 + 2*EB66`, then trace the resulting string-set pointer to Resource482 record 38 or disprove that connection.
4. Capture the user's actual imported bytes at the input to `0x8002084C`; compare the pointer/count/allocation/parse values and the actual destination buffer before considering any code patch.

## Resource482 runtime resource selection identified (2026-12-20)

The Resource0 overlay contains a second lookup pair which is distinct from the 422–477 three-resource selector corrected above. This second pair selects the individual compressed/raw resource loaded into the Resource0 working context:

- Resource0 is mapped at `0x8006BDB8`. Its payload offset `0x231AC` maps to runtime VA **`0x8008EF64`**. The first LE16 entries there are `0x01E1` (481), `0x01E2` (482), `0x01E3` (483), `0x01E4` (484), etc. Therefore selector **index 1** resolves resource ID **482**.
- The adjacent mode-byte table at Resource0 offset `0x232AC`, runtime VA **`0x8008F064`**, has byte 0 = `01` and byte 1 = `01`. The loader uses the byte at `0x8008F064 + index` to choose between raw loader `0x8001479C` (zero) and compressed loader `0x800148FC` (nonzero).
- Resource0 routine **`0x8008173C`** receives the selector in A0/S2, obtains the resource ID from `0x8008EF64 + 2*index`, checks `0x8008F064 + index`, and loads it through the corresponding raw/compressed loader into a temporary resource buffer. For index 1, the values are ID 482 and mode byte 1, so it calls **`0x800148FC`**.
- Resource0 initializer **`0x800811E0`** passes its incoming A0 (saved as S5) to `0x8008173C`. Thus an invocation of `0x800811E0(1, ...)` is a confirmed route that loads Resource482 through the internal compressed loader.
- The loader then calls `0x80081854` to process/copy the loaded resource into the context buffers. The exact segment-to-context mapping and the caller that supplies selector 1 are not yet established.

This establishes that Resource482 participates in the Resource0 loading subsystem. It does **not yet** prove that this particular initialization path supplies record 38 to `0x80082F30`, nor does it identify the glyph-buffer owner that loses «Кам».

## Selector-1 caller found in the main-EXE scenario table (2026-12-20)

- Main EXE VA **`0x8005BB84`** maps to file offset **`0x4C384`**. The caller computes row address as `table_base + 7 * *(s0+8)`, then reads the relevant byte column.
- The first 56 rows form a 7-byte-per-row table. For row 0, the bytes are `00 FF FF 00 00 FF 01`; thus column 6 is selector **1**.
- At main-EXE **`0x80027A74`**, the code loads column 6 into A0 and calls Resource0 **`0x800811E0`** when the value is not `0xFF`. For row 0, A0 is 1, which selects Resource482 via the `0x8008EF64` ID table and compressed loader `0x800148FC` established above.
- This is a concrete static caller-to-selector chain: `row0/column6 = 1 → 0x80027A74 → 0x800811E0(1) → 0x8008173C → Resource ID 482 → 0x800148FC`. It proves the executable has a defined initialization path that loads Resource482; it does not yet prove that the user's live session is in row 0 or that this path feeds the particular draw operation which loses «Кам».
- The neighboring columns are also used by other calls to `0x800811E0` at `0x800276B4`, `0x80027748`, and `0x800278BC`; those paths select different columns/rows. The row/column selectors should not be conflated.

## Resource482 segment layout and exclusion of a direct 0x80082F30 record-38 path

The actual Resource482 segment copies were reconciled with the decoded payload:

- `0x80081854` obtains the active context pointer from `0x8008FC8C`.
- It copies the pre-segment header area `source+0x2C .. source+0x2DB` (length `0x2B0`) to `context+0xEB64`. This is the command/state segment used by the Resource0 state dispatcher.
- It copies `source+0x2DC .. source+0xABF` (length `0x7E4`) to `context+0xF764`. This is the nested text segment whose first LE16 pointer is `0x005C`, so it contains 46 two-byte LE16 pointers.
- Pointer entry 38 is `0x069D`; relative to the copied segment it resolves to `context+0xF764+0x069D`. The first bytes there are `83 4A 83 82...`, exactly the CP932 opening of the user's `カモーシュ` speaker label.
- Resource0 `0x80082F30` independently reads the LE16 pointer at `context+0xF764+2*A0`, but then treats the first byte at the target as a **count of subsequent NUL-terminated strings** (`lbu 0(s6)`, then starts the first text pointer at `s6+1`). If A0=38 while this Resource482 segment is active, it would read `0x83` as count 131 and begin at byte `0x4A`, in the middle of the first CP932 character.
- Therefore the direct hypothesis “Resource482 record38 is passed as A0=38 to this exact `0x80082F30` grouped-string parser while the Resource482 `+0xF764` segment is active” is structurally inconsistent with the original bytes. **Do not label 0x80082F30 as the confirmed record38 renderer.** Its callers `0x80087504` and `0x800875E0` remain proven callers of a grouped-string parser, but their association with record38 is Open.

This does not rule out a different Resource0/overlay routine reading the same LE16 table and passing a normal CP932 NUL-terminated string to `0x80020028` or another renderer. It narrows the next search: identify the consumer of the nested LE16 pointer table that does not consume a leading group-count byte.

## Resource482 command-segment entry state

- The copied command segment begins with bytes `4F 00 46 07 64 13...`. The command interpreter's dispatcher reads its current opcode from `context+0xEB64+script_cursor`.
- The first opcode `0x4F` (decimal 79) maps through the 100-entry handler table at Resource0 VA `0x8006CB50` to handler `0x800885A0`. That handler reads the next operand byte at `EB65`, calls `0x80020C50` (dynamic sound-bank mode selector), and advances the script cursor by two.
- The next opcode `0x46` (decimal 70) maps to handler `0x800882BC`. It reads operands `EB65=0x07`, `EB66=0x64`, calls `0x80082630`, then advances the cursor by three. This handler is the separate 422–477 resource-group selection path; its A0 selector is EB65 and its A1 value is EB66.
- These command-handler facts establish the initial script dispatch sequence, but do not yet identify the command which requests text record 38. The later cursor progression and exact text-table consumer remain Open.

## Script command directly selects Resource482 record 38

The active Resource482 command segment is copied to `context+0xEB64`. The command begins at segment-relative offset **`0x22D`**, corresponding to absolute decoded Resource482 offset **`0x259`**. The exact five bytes at this indexed slice are:

```text
01 01 00 26 00
```

The handler consumes five bytes and advances the next-command cursor to segment offset `0x232` (absolute decoded offset `0x25E`).

The command-dispatch table at Resource0 `0x8006CB50` maps opcode `0x01` to handler `0x800870F8`. Its behavior is established from the instructions:

- It reads command arguments from `context + script_cursor + EB65..EB68`.
- `EB65=1`; `EB66=0`; `EB67=0x26` (decimal 38); `EB68=0`.
- With EB66 zero, it calls EXE helper `0x800205A8` twice to reset/initialize the two child-row descriptors associated with EB65.
- It resolves the LE16 text pointer at `context+0xF764+(2*EB67)`, combines the two bytes as a little-endian offset, and adds that offset to `context+0xF764`.
- For EB67=38, the lookup yields offset `0x069D`, so the resulting pointer is **`context+0xF764+0x069D`**, beginning with `83 4A 83 82...` (the exact CP932 bytes of `カモーシュ`).
- It stores this resolved pointer into a per-context 24-byte record at a computed `context+0xEA80+24*n` address, field `+0x00` (the store is `sw v0,0x6A80(a0)` after the handler has formed the containing record base). The selected string therefore becomes part of the command's runtime object state.
- The command handler advances the script cursor by five bytes.

**Confirmed link:** Resource482 script offset `0x22D` → opcode `0x01` → handler `0x800870F8` → LE16 entry 38 → pointer `context+0xF764+0x69D` → Japanese speaker-label bytes.

This proves the scenario actively selects the user's record38. It does not yet prove which frame/update function consumes the stored pointer or the exact limit causing the Russian prefix to disappear.

## The actual Resource0 text-descriptor pool has a 54-glyph child ring

Static call-chain inspection established a concrete capacity for the `EA80` descriptor family:

- Resource0 initializer `0x80081EBC` initializes its parent allocator object, including a zero initial child-pool cursor at parent `+0x16`, a pointer to the 64-byte child-slot array at `+0x38`, and the child-allocation state pointer at `+0x30`.
- Resource0 initialization code at `0x8008085C..0x80080884` forms the `EA80` descriptor and calls main-EXE allocator `0x8001FE88` with **A0=54** and A1=the parent allocator object. The next `EA98` descriptor allocation at `0x8008091C..0x80080934` also passes A0=54, obtaining a distinct child-slot range.
- In `0x8001FE88`, A0 is stored in the allocated 64-byte child-slot record at **slot + 6**. The parent pool cursor at `+0x16) is advanced by A0; the new slot's start is the previous cursor (slot +2). Thus the first EA80 child range is a 54-slot range starting at the pool's current base, and EA98 gets the next distinct 54-slot range.
- Main-EXE parser `0x800201D4` addresses the selected 64-byte slot using descriptor `+8) as child-slot index, initializes its glyph cursor from slot `+2), and uses slot `+6) in its cursor bounds/wrap checks. This is the actual per-descriptor child glyph-packet capacity; it is not the Resource120 Event120 first-ring value 70/160.
- The Resource0 shared state/render tail `0x8007DA00) calls `0x800201D4` for `EA80` descriptors in the active `6AE0` slot and for `EAB0` descriptors in `6AE2`, with the alternate text path selected by `6B56). Handler `0x800870F8` sets `6B56` from its EB65 selector and stores the record pointer in an EA80 descriptor. This is the strongest currently identified path connecting the command's descriptor to the render loop, although the exact live value of the EAE0/EAE2 descriptor indices in the user's test still needs runtime/context-state confirmation.
- **Important limit on the conclusion:** the static Russian estimate is 51 tokens only under the documented custom-encoding assumptions. Since 51 is below 54, the capacity number alone does **not** explain disappearance of «Кам». The actual imported bytes, any extra slot consumption, the current descriptor cursor/start, and possible parallel descriptor writes must still be measured. No 54→larger patch is justified yet.

## Command-offset correction (2026-12-20)

The record38 command start/cursor coordinates are explicitly corrected above: command start is segment offset `0x228) / decoded payload offset `0x254); after its five-byte length, the interpreter cursor is `0x22D) / decoded payload offset `0x259). The previous entry used the post-command cursor as though it were the opcode address. The command bytes, operands, handler identity, and resolved entry-38 pointer remain unchanged.

## Direct record-38 command → descriptor → renderer (2026-12-20)

### Command offset correction

The command bytes previously reported at absolute expanded Resource482 offset `0x259` are correct, but the prior wording called that a command-segment-relative offset. That was incorrect. The command segment starts at expanded Resource482 offset `0x2C`, so:

- Absolute expanded-resource offset: **`0x259`**.
- Command-segment-relative offset: **`0x259 - 0x2C = 0x22D`**.
- Bytes: `01 01 00 26 00 00`.

### Confirmed command dispatch and record pointer

- Resource0 handler **`0x800870F8`** handles opcode `0x01`. It reads `EB65` (actor), `EB66` (mode), `EB67` (text-record index), `EB68` (buffer/slot selector) and `EB69` (additional parameter) from the current command cursor.
- In this command: actor `1`, mode `0`, record index `0x26 = 38`, slot selector `0`, additional parameter `0`.
- Handler reads the LE16 pointer for index 38 from the context text table at `+0xF764`, obtains `0x069D`, adds the segment base and stores the resulting **direct CP932 string pointer** into the descriptor's first word at context offset `+0xEA80 + 24*(actor + EAE0[actor])`. For actor 1 and the command's selected slot state, the descriptor selected by the update path is the same `EA80 + 24*(actor + slot)` layout.
- This is not the count-prefixed grouped-string format used by `0x80082F30`. The command supplies an ordinary NUL-terminated pointer to record38.

### Confirmed descriptor consumer

- Main-EXE function **`0x800201D4`** receives the descriptor pointer in A0. It loads the string pointer from descriptor `+0`, owner/context from `+4`, and the 64-byte child-state slot index from `+8`.
- Resource0 scheduler **`0x80081B38`** selects the active descriptor from actor index plus the context's `EAE0[actor]` slot value, forms `context + 0xEA80 + 24*descriptor_index`, and calls **`0x800201D4`**. This links the command-populated descriptor to the real rendering/update function.
- `0x800201D4` parses the descriptor's live CP932/custom token stream. For each visible token it calls `0x8001F1CC`; that helper handles glyph decode/metrics and special control tokens. The renderer writes resulting glyph/draw state into the owner-managed pools. Thus the proven path for this record is:

  `Resource482 command @ expanded +0x259 (command-relative +0x22D) → 0x800870F8 → descriptor[0]=context+0xF764+0x69D → 0x80081B38 → 0x800201D4 → 0x8001F1CC / glyph draw path`.

### Correction: LF is one byte; the three-byte operand belongs to '#'

The previous interpretation of the branch at `0x80020388–0x800203C8` as LF handling was incorrect. Re-reading the branch delay slots and comparison values establishes:

- The parser at `0x80020370` compares the current byte against **`0x0A`**. When equal, it jumps directly to `0x800203CC`, with the one-byte-token flag set in the delay slot. It does not read any following source bytes.
- The helper `0x8001F1CC` recognizes `0x0A` at `0x8001F34C`, resets horizontal pen to the configured X origin and advances vertical pen by the configured line step.
- The path at `0x80020380` compares against **`0x23` ('#')**. Only this special marker falls through to `0x80020388–0x800203C8`, where the parser copies three following bytes as the marker's operands and advances over them.
- Therefore the Russian ASCII quote `22` and space `20` immediately after LF are parsed normally; they are not swallowed by newline handling. The prior assertion that the first Cyrillic byte after LF is consumed is **withdrawn**.
- Original Japanese bytes `81 75` and `81 40` after the LFs are ordinary following tokens, not operands of LF.

### What this proves and what remains open

- **Confirmed:** command `0x01` in Resource482 selects text record 38 and writes its direct pointer to the actor text descriptor.
- **Confirmed:** the active descriptor is consumed by `0x800201D4`, not by `0x80082F30`.
- **Confirmed:** LF is a one-byte control token; the separate three-byte operand path belongs to '#'.
- **Retracted:** there is no evidence for a translation defect caused by ASCII punctuation/space after LF. The supplied translation's line breaks do not, by themselves, trigger the parser's three-byte special-marker branch.
- **Still Open:** why the already-rendered speaker prefix «Кам» is overwritten by the end of line two. Continue with owner-managed draw records, glyph scratch/atlas uploads and any packet index reuse. Do not conflate this with Event120's independent 70/160 child ring.

## Corrected next steps

1. Trace owner pointer at descriptor `+4`, its `+0x30/+0x34/+0x38/+0x3C` manager/draw/child/scratch fields, and the manager cursor at `+0x14`.
2. Establish the exact capacities initialized for the Resource482 actor text owner, and determine whether any glyph write exceeds them or reuses a still-visible draw/atlas slot.
3. Reproduce the «Кам» disappearance while monitoring descriptor slot, manager cursor, draw-record address and atlas destination. Only then identify a bounded code patch.

## Resource482 actor text owner: initialized capacities and flush behavior

Static initialization of the actor text owner is now mapped:

- Resource0 `0x800807D8` calls `0x80081EBC` with A0 = `context+0xE9C0`, A1/A2/A3 = `0x40/0xB0/0`, and stack arguments `8, 4, 0xD8`.
- `0x80081EBC` writes `owner+0x04 = arg4+1 = 9`, `owner+0x06 = arg5+1 = 5`, and `owner+0x08 = arg6+1 = 217`. These are three distinct owner configuration values; do not treat them as one glyph limit.
- `0x8001E5F0` consumes those fields independently:
  - `owner+0x06` is the count of **64-byte child state slots**; it loops five times and initializes each slot's first byte to `0xFF` (free sentinel).
  - `owner+0x08` is the count of **44-byte draw records**; it loops 217 times and initializes each record in the array at `owner+0x34`.
  - `owner+0x30` is the draw manager; `owner+0x38` is the child-slot array; `owner+0x3C` is the glyph scratch/upload buffer.
- Resource0 `0x80080700` then creates actor descriptors at `context+0xEA80) and `+0xEA98`, both referencing the owner at `context+0xE9C0`. It calls `0x8001FE88` with A0 = `0x36` (54) to obtain child-slot indices. The 54 value is copied to child-slot `+0x06` and is a horizontal bound used by `0x800201D4), not the number of draw records.
- In `0x800201D4`, each parsed token calls `0x8001F1CC`; successful glyph creation advances the manager's draw cursor at `+0x14) and records per-token metrics. The manager counter is not the Event120 packet cursor.
- At the end of the descriptor update, `0x800201D4` calls `0x8001EBDC` when `owner+0x22 == 1`. The flush reads the queued count from manager `+0x14), divides the work into slices bounded by 18 cells per row, issues upload calls through `0x80031348`, then clears manager `+0x14) and resets its scratch pointer at `+0x08) to `owner+0x3C`.
- **Capacity implication:** the owner's initialized draw-record array has 217 entries, while the Russian text was previously estimated at 51 tokens only conditionally. A one-message overflow of that 217-entry array is therefore not supported by the current count estimate. The 18-cell value is a batch/row boundary handled by a loop, not a hard maximum of 18 glyphs. This does not exclude an index-reuse/overlap bug elsewhere in draw/atlas ownership, especially across updates or descriptors.

## Confirmed cause: actual encoded string is 58 glyph packets, exceeding the 54-slot EA80 ring

The earlier 51-token count was incorrect because it treated spaces as if they were ASCII byte `0x20`. The current project encoder in `tools/japanese/jp_text_tool.py` maps an ordinary Russian space to the custom two-byte game token **`84 9F`** (`CUSTOM_GAME_TEXT_BYTES[" "]`). This token is not ignored by the PS1 renderer:

- Parser `0x8001F1CC` routes lead-byte pairs in the `0x80..0x9F` / `0xE0..0xFF` ranges to `0x8001EDF4`, except the special `81 40` path. `84 9F` therefore performs one glyph draw and increments the parser's glyph counter exactly once.
- Counter `0x8002084C` likewise counts the `84 9F` pair as one token. It only excludes pair `81 40`; it does not exclude custom game-space `84 9F`.
- Re-encoding the exact translation with the current `jp_text_tool.py` mapping yields **119 bytes**, SHA-256 `2bfa667fc35b48b430dc4239002649a9857d2b4108d1f0f842f83566731012c1`, and the engine's exact counter yields **58 glyph packets**:
  - speaker `Камош:` = 6;
  - first dialogue line (leading ASCII quote is not a glyph, but the comma and two custom spaces are glyph packets) = 26;
  - second dialogue line (four custom spaces, including the leading one, are packets) = 26.
- Therefore the previous 51 estimate omitted all seven `84 9F` spaces. The earlier conversational withdrawal of 58 as unsupported is now superseded by this direct encoder+counter reproduction; **58 is confirmed for the current tool's exact encoding**.

### Why the first four speaker glyphs disappear

- The Resource0 parent allocator at `context+0xE9C0` is initialized with packet draw-record array capacity **217** entries (`desc+8=217`), and child-descriptor metadata capacity five records (`desc+6=5`).
- At Resource0 initialization addresses `0x80080880` / `0x80080930`, allocator `0x8001FE88` creates EA80 and EA98 child rings, each with A0=54. It writes the incoming capacity to child metadata `+6`, the ring's starting packet index to `+2`, and advances the parent's packet start cursor (`+22`) by the incoming capacity. EA80 therefore starts at packet index 0 with limit 54; EA98 starts at 54.
- A second initialization path at `0x80086288` / `0x80086338` creates the same 54+54 layout. A third path at `0x8008C980) and its second loop iteration `0x8008CA38` reserves two further 54-packet EA80 ranges; its parent draw-record array was sized to 109 entries (`desc+8=109`), exactly 54+54 plus one.
- Renderer `0x800201D4` starts the first-use cursor at the child slot's `+2) base and increments it by the number returned from `0x8001F1CC`. When the cursor reaches `base + capacity` (child slot `+6`), it wraps back to the base. This confirms ring reuse rather than a speed/scroll-cadence effect.
- For the exact 58-packet translation, EA80 writes packets 1–54 to slots 0–53. Packets 55–58 wrap to slots 0–3 and replace the first four speaker glyphs `К`, `а`, `м`, `о` with the final four second-line glyphs `д`, `у`, `т`, `.`. This exactly matches the reported loss of the speaker label by the end of line two.
- The 54-slot value appears at six Resource0 instruction addresses: `0x8008085C`, `0x8008091C`, `0x80086264`, `0x80086324`, `0x8008C960`, and `0x8008CA38`. These are three two-ring initialization paths, not the earlier Resource120/Event120 ring.
- **Pool-bound safety for a 64-slot correction:** the two 54-slot ranges are allocated sequentially by `0x8001FE88` from the parent's draw-record backing array, which is `44 * desc+8` bytes (`0x8001E548`). Changing each ring to 64 reserves 128 packet records. The first two initialization paths already allocate 217 draw records, so 128 fits. The third path currently allocates 109; its `0x80081EBC` caller argument at `0x8008C910` is 0x6C and becomes parent `desc+8=109`. It must be raised to 0x7F (parent capacity 128) together with the two 54→64 immediates at `0x8008C960` and `0x8008CA38`. This yields exactly two disjoint ranges [0,64) and [64,128) in the 128-entry backing array. Parent child-descriptor metadata remains five records; only two are allocated. Do not patch only the ring immediate without the 109→128 backing allocation adjustment.
- This is the first evidence-backed fix candidate. It is not yet applied to the user's game build and has not been in-game tested. The next step is a guarded, idempotent Resource0 decoded-overlay patcher with exact instruction and allocation-size preconditions, unit tests, standard EPICA repack/round-trip verification, and then the user's gameplay test.

## Guarded Resource0 text-ring patch implemented (2026-12-20)

### Patch contract

New tool: `tools/epica/resource0_text_ring.py`.

- Resource ID 0, decoded payload base VA `0x8006BDB8).
- Six immediate sites are changed from `addiu a0,zero,54` (`0x24040036`) to `addiu a0,zero,64` (`0x24040040`), at Resource0-relative offsets:
  `0x14AA4, 0x14B64, 0x1A4AC, 0x1A56C, 0x20BA8, 0x20C80`.
- Third constructor's draw-record backing count is changed from `addiu v0,zero,108` (`0x2402006C), allocator capacity 109) to `addiu v0,zero,127` (`0x2402007F), allocator capacity 128) at relative offset `0x20B58`.
- Six call-site guards validate the exact JAL instructions to allocator `0x8001FE88` and parent initializer `0x80081EBC`. The patcher refuses unknown or mixed states and verifies the whole seven-word state before writing.
- Only seven byte positions change (the low immediate byte of each of the seven words). The file is replaced atomically. Repeated patch invocation is idempotent.
- `verify` independently checks all six 64-slot sites, the 128-entry backing count and all six call guards.

### Build integration

- `workflow_two_bat.py` applies the Resource0 patch to the final decoded work tree immediately after the separate Event120 patch and before the normal EPICA pack.
- After packing and unpacking the final EPICA, the workflow runs `resource0_text_ring.py verify` on the re-decoded Resource0, alongside the 702-resource round-trip, font, and text-bank verifiers.
- `BUILD_REPORT_RU.json` records Resource0's original/built capacities, six VA sites and third backing-array growth; the completion message distinguishes Event120's 160 from Resource0's 64.
- CI path filters now include the new patcher and test. The Japanese LZSS workflow's former attempt to extract `jp_text_tool.py` from the absent `tools/Japanese_Text_Tools_0.4.0.zip` was replaced with a presence check for the tracked `tools/japanese/jp_text_tool.py` (and its tracked no-op patch dependency is in the trigger filter).

### Verification performed locally

- Original extracted Resource0 `0000.bin`: 147,336 bytes, SHA-256 `d75fcaa72eba7ebed44565663aa4dc2a41d7d35ea65f911b080a81330a3a0424`.
- The new patcher was run against a temporary copy of this exact original payload with a 702-entry manifest. It changed exactly:
  `0x14AA4, 0x14B64, 0x1A4AC, 0x1A56C, 0x20B58, 0x20BA8, 0x20C80`.
- Patched Resource0 SHA-256: `890e598936b7f50fa56798db57e03aba59c8b5da861994953abd4090b488cf8e`. Independent `verify` returned PASS; a second patch call returned `changed=false`.
- The 11-test `test_resource0_text_ring.py` suite passed locally, including exact patch footprint, idempotency, mixed/partial-state rejection, insufficient backing-pool rejection, wrong-call guards, short payload and unsafe-manifest tests.
- Encoder/counter reproduction: current `jp_text_tool.py` mapping produced 119 bytes with SHA-256 `2bfa667fc35b48b430dc4239002649a9857d2b4108d1f0f842f83566731012c1`; exact token count remains 58.
- **Not yet performed:** complete two-BAT build against the full user work directory, outer EPICA pack/unpack verification of all 702 resources, and in-game reproduction of record38. CI run 50591756654 initially failed before reaching unit tests because of the missing archived inserter; this workflow defect was corrected in the subsequent commit. A fresh CI run for the corrected workflow is required before marking CI PASS.

### Runtime test requirement

This patch is designed to keep the 58 packets for record38 within the 64-slot EA80 ring, while preserving the adjacent second ring and the third path's draw-array bounds. It is not yet a claim of in-game success. On the user's build, test the exact 0482 record38 translation through both dialogue lines and confirm the speaker prefix remains visible after the period at the end of line two. Also run a following dialogue message to catch cross-message slot reuse.

## Final CI and packaged-kit verification (2026-12-20)

- Corrected EPICA CI run **50592132428** passed on both Ubuntu/Python 3.11 and Windows/Python 3.11. Each platform ran the EPICA test discovery suite (**57 tests**, including all 11 Resource0 text-ring tests), plus Japanese dialogue dump tests (3), CP932 Cyrillic tests (3), and nested-text insertion pipeline tests (9); all succeeded.
- The two previously failing texture-state tests were corrected to match the checked-in importer contract: preview.png and indices.png are display-only; image_data.bin, clut_data.bin and decoded_data.bin are the importable raw sources. The test fixtures now contain the raw CLUT/hash metadata required by the production validator. No texture importer behavior was changed.
- Build-kit packaging workflow run **50592263581** passed. Its verification checks the exact two root BATs, requires tools/epica/resource0_text_ring.py and docs/RESOURCE0_DIALOGUE_RING_64_BUILD_2026-12-20.md, and confirms that workflow_two_bat.py contains both Resource0 patch and verify stages.
- Uploaded artifact: `EsVb_RU_FULL_BUILD_KIT_160.zip`, 62 files, SHA-256 `a06ab4194b113e3843c4331d7322ad8fcef1b643a811f7638f35cd6d2dbbc834`. Direct ZIP inspection confirmed exactly two root BAT files; the Resource0 patcher, build note and updated workflow are included; no test folders, Python bytecode, original EPICA.BIN, original PS-X EXE, translated output binaries, or other original game binary inputs are included.
- Workflow run page: https://github.com/metastigma-translations/EsVb/actions/runs/50592263581 . The artifact retention period is 30 days from upload.
- **Still not claimed:** a full 702-resource two-BAT build against the user's private/local work directory, or in-game verification of the exact 0482 record38 dialogue and following message. The package is ready to run with the user's local input files, but gameplay success remains a required test.



## Correction — the previous 64-slot patch underallocated two Resource0 backing pools (2026-12-20)

The earlier statement that the first two paths' 217-record pools were large enough was wrong. It counted only one EA80/EA98 pair per constructor and missed each constructor's second loop iteration.

Direct disassembly establishes:
- Path 1 loop 0x800809B0–0x800809B4 executes twice. Each trip allocates EA80 at 0x80080880 and EA98 at 0x80080930: four rings total.
- Path 2 loop 0x800863B8–0x800863BC executes twice. Each trip allocates EA80 at 0x80086288 and EA98 at 0x80086338: four rings total.
- Four 64-slot rings reserve 256 records. The previous patch left the parent pool at 217, so the final 39 reservations point beyond the allocated array.
- 0x80081EBC stores caller_arg+1 in owner+8. Main-EXE 0x8001E548 allocates 44×owner+8 bytes; 0x8001E644 initializes that many records; 0x8001FE88 advances the shared parent cursor by each ring capacity.
- Correct arguments are 216→256 at 0x800807D0 and 0x800861D8, and 108→128 at 0x8008C910. Stored owner+8 counts become 257/257/129.

The previous 64-slot patch is withdrawn as unsafe. The corrected patch now expands all six ring capacities and all three parent backing pools together. In-game verification is still outstanding.


## Story-dialogue length audit and 128-packet Resource0 capacity (2026-12-20)

A Russian translation seed snapshot was measured using the current checked-in tools/japanese/jp_text_tool.py encoder. The exact encoder output was tokenized as CP932/custom game packets, so each two-byte Cyrillic/punctuation token and each two-byte custom space counts as one renderer packet.

- Resource481: 21 records, maximum 57 packets; none above 64.
- Resource482: 46 records, maximum 91 packets; 8 records above 64.
- Resource483: 15 records, maximum 90 packets; 4 records above 64.
- Resource647: 9 records, maximum 42 packets; none above 64.
- 12 of 61 story records in Resource482/483 exceed the previous 64-packet capacity. The current longest known record is 91 packets.

Allocator boundary:
- 0x8001FE88 applies andi a0,0x00FF at EXE 0x8001FF10. Thus 128 is preserved, while 256 would become zero.
- It stores the capacity in child descriptor +6; the active renderer reads that field as a halfword and compares it with its halfword cursor.
- Parent owner+8 holds the backing record count; draw records are 44 bytes. New counts are 513/513/257 for 4/4/2 ring instances.

The three backing pools therefore grow by 28,160 bytes total compared with the pool-safe 64-slot patch. The EXE initializes a 0x148000-byte general heap arena; the added allocation is about 2.1% of that arena. This is not a runtime measurement of free heap.

The 128-slot patch modifies only Resource0. Original-EPICA patch/repack/unpack checks: 702 outer resources, 73 external LZSS resources and 192 internal LZSS resources all verified; Resource1 and Resource482 remained byte-identical. The exact downloaded 128-slot patcher is separately guarded by all 8 parent/child call sites and 3 loop back-edges.
