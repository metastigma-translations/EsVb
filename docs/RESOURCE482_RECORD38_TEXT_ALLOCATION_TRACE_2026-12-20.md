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

The active Resource482 command segment is copied to `context+0xEB64`. The command begins at segment-relative offset **`0x228`**, corresponding to absolute decoded Resource482 offset **`0x254`**. Its exact five bytes are:

```text
01 01 00 26 00
```

The handler advances the script cursor by five bytes, so the resulting next-command cursor is `0x22D` (absolute decoded offset `0x259`). The earlier wording incorrectly labelled this post-command cursor as the command's starting offset.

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
