# Boot callback queues and stack-pattern initialization — 2026-12-19

## Scope and input identity

All guest instruction words and data values below come from the original Japanese EXE `SLPS_014.65`, SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`. The findings continue the boot trace in [BOOT_SP_TRACE_2026-12-19.md](BOOT_SP_TRACE_2026-12-19.md).

## Confirmed BIOS gateways in BootInitializationSequence

The function at `0x80012B14` is called by BootEntry immediately after `InitHeap`. Its first calls include two BIOS vector thunks:

| Guest thunk | Instructions | BIOS operation | Arguments in this boot |
|---|---|---|---|
| `0x8002FBD0` | `T2=0xA0; JR T2; delay T1=0x9F` | `A0:9F SetMem(megabytes)` | `A0=2` |
| `0x8002FBF0` | `T2=0xB0; JR T2; delay T1=0x5B` | `B0:5B ChangeClearPAD(int)` | `A0=0` |

The external PS1 BIOS function table identifies A0:9F as SetMem(megabytes) and B0:5B as ChangeClearPAD(int). This independently matches the raw thunk instructions. The game therefore explicitly tells the BIOS to use a 2 MB memory configuration during early startup.

The leaf at `0x8002FC00` is also confirmed: `jr ra` with delay-slot `addu v0,sp,zero`, which returns the live guest stack pointer in `v0`. The call sequence saves the value in global `0x8006398C` before calling A0:9F. At that point the BootEntry stack has already been changed to `0x801FFFF8`.

## Callback queue data structures

The EXE contains two adjacent callback tables:

| Queue | Base | Entry count | Entry stride | Total size |
|---|---:|---:|---:|---:|
| A | `0x800639E0` | 4 | `0x0C` | `0x30` |
| B | `0x80063A10` | 4 | `0x0C` | `0x30` |

Every entry has three 32-bit fields, established by the code that inserts, removes and dispatches entries:

| Offset | Observed use |
|---:|---|
| `+0x00` | callback function pointer; used as identity by removal and called with JALR |
| `+0x04` | callback argument; copied into `a0` immediately before JALR |
| `+0x08` | state/flags word; zero means free |

### Registering callbacks

- `0x80012F1C` scans the four entries in Queue A for a zero state word, then writes callback, argument and state.
- `0x80012F94` performs the same operation on Queue B.
- The registration routines write state `1` when `a2 != 1`, or state `3` when `a2 == 1`. Both values have bit 0 set, so both are dispatchable; state 3 additionally has bit 1 set.
- If all four entries are occupied, the routine returns a failure value rather than writing past the table.

### Dispatching and removing callbacks

- `0x80012E94` is a generic four-entry dispatcher; the table base is passed in `a0`. It walks exactly four entries. For an entry with `state & 1`, it calls the function pointer at `+0` with the value at `+4` as `a0`.
- After the call, if `state & 2` is clear, the state word is zeroed. State 3 therefore persists across dispatch; state 1 is consumed after one dispatch. This lifetime interpretation follows directly from the bit tests and state values written by the registration functions.
- A nonzero global byte at `0x80063AA0` suppresses dispatch.
- `0x8001300C` removes a Queue-A entry by callback pointer identity; `0x80013048` does the same for Queue B. Both clear the matching state word at `+8`.

### Pump thunk and setup

`0x80013AE4` is a small callback-pump entry. It passes the fixed Queue-A base `0x800639E0` to `0x80012E94`, then increments the dispatch counter at `0x8005354C`.

`0x80013088`, called from `0x80012B14`, performs the initial setup:

1. Clears the state word at `+8` in all four Queue-A entries and all four Queue-B entries.
2. Calls an indirect method through the object pointer at `0x80062EA4`, passing `0x80013AE4` as `a0`. The method-table pointer initially names `0x80062E84`; its `+0x14` entry is populated earlier by the method at `0x800422C4` (which itself is reached through the table's `+0x0C` slot).
3. Reads the current stack pointer via `0x8002FC00`.
4. Fills the RAM interval `[0x801F8000, $sp-8)` with the four-byte ASCII pattern `53 4E 45 4F` (`"SNEO"`), advancing in four-byte increments.

At the point of this fill, `$sp=0x801FFFF8`, so the fill interval is exactly `[0x801F8000,0x801FFFF0)`: `0x7FF0` bytes, or 8,188 repeated four-byte words (the 8-byte top margin is excluded). This proves that the upper 32 KiB of RAM is deliberately left out of the heap and used by the game as an initialized high-memory stack region. The pattern's purpose (stack-overrun detection, high-water measurement, or another diagnostic) is **Inferred/Open** until its later readers are traced.

## Indirect method-table path

The initial object pointer at `0x80062EA4` contains `0x80062E84`. The table's words include:

- `+0x0C` = `0x800422C4`; reached through helper `0x80042130` from BootInitializationSequence.
- `+0x10` = `0x800426B4`; reached through helper `0x80042224`.
- `+0x14` is initially zero in the file. The `0x800422C4` method stores the return value of `0x800429E0` into that slot. Later `0x800421C0` calls the populated slot with `a0=0x80013AE4`, registering/invoking the callback pump path.

Within `0x800422C4`, the code dereferences the stored hardware-register pointers:
`0x80062EA8 -> 0x1F801070` (I_STAT),
`0x80062EAC -> 0x1F801074` (I_MASK),
`0x80062EB0 -> 0x1F8010F0` (DPCR).
It clears I_MASK and acknowledges I_STAT, writes `0x33333333` to DPCR, and constructs the callback method at table slot `+0x14`. The exact high-level name of this object subsystem remains **Open**.

## Evidence status

- **Confirmed:** two four-entry callback tables; 12-byte entry layout; registration/removal/dispatch logic; bit 0 active and bit 1 persistence behavior; BIOS A0:9F SetMem(2); BIOS B0:5B ChangeClearPAD(0); saved live SP; repeating SNEO fill range; method-table slot population and its MMIO targets.
- **Inferred/Open:** high-level purpose of the SNEO fill and the method-table object; semantic names of most other `0x80012B14` callees; precise lifecycle/polling frequency of the callback pump.

## Next action

Trace where Queue A and Queue B registrations originate, then identify the method-table owner's lifecycle and the meaning of the SNEO marker's later readers. Continue after that into the first EPICA resource load at the candidate overlay floor `0x8006BDB8`.


## Queue registration sites and the text renderer

The queue origins were found by tracing the actual registration call sites, rather than only the queue helpers.

### Queue B: deferred glyph-atlas upload

At `0x8001EB2C`, inside the glyph-rendering path, the caller executes:

```asm
8001EB20  lui    a0,0x8002
8001EB24  addiu  a0,a0,-0x1424       ; a0 = 0x8001EBDC
8001EB28  lw     a1,0x45C(sp)        ; callback argument/context
8001EB2C  jal    0x80012F94          ; register Queue B entry
8001EB30  addu   a2,zero,zero        ; one-shot state (1, not 3)
```

The target callback `0x8001EBDC` is the already identified glyph-atlas upload routine (`UploadGlyphAtlasRanges`). Since the registration state input `a2=0`, `0x80012F94` stores state 1, which Queue A/B dispatch semantics consume after one execution. Thus the original renderer explicitly schedules the glyph-atlas upload as a **deferred, one-shot Queue-B callback**, with the dynamic value from `0x45C(sp)` passed as its argument.

### Queue B: dispatch from the update/pump routine

The routine at `0x80012D80` directly calls the generic dispatcher `0x80012E94` with `a0=0x80063A10` (Queue B), behind a state check involving `0x80063ABC`. The routine has **17 direct JAL call sites** in the main EXE. Several of them immediately follow a call to `0x8001E880` (`RefreshTextChildSprites`), including call sites at:

`0x80019D3C`, `0x8002A22C`, `0x8002A9E0`, `0x8002B540`, `0x8002B5CC`, `0x8002D588`, `0x8002DBD8`, `0x8002DCC0`, `0x8002E24C`, `0x8002EB2C`, `0x8002EC30`.

This establishes the concrete pipeline link:

1. Text child-sprite descriptors are refreshed.
2. The caller enters the common update/pump routine.
3. When the Queue-B dispatch gate is active, it walks the four Queue-B records.
4. The queued one-shot `UploadGlyphAtlasRanges` callback runs with the recorded argument.

This is a confirmed scheduling path. It does **not** by itself prove that every text refresh queues an upload, or that every pump call dispatches immediately; the registration condition and the pump's `0x80063ABC` gate still control that.

### Queue A: persistent callback registration

Two Queue-A registration call sites were found at `0x80014404` and `0x800144C0`. Both pass callback `0x80013F88`, argument zero, and `a2=1`, so the registration helper stores state 3 (active + persistent). The high-level role of `0x80013F88` remains open; its body is the next callback to reverse.

The Queue-A pump thunk `0x80013AE4` passes base `0x800639E0` to the same generic `0x80012E94` routine and increments the counter at `0x8005354C`.

## Corrected dispatcher naming

`0x80012E94` is not Queue-A-specific. It is a generic four-entry dispatcher whose table base is supplied in `a0`. Queue A is `0x800639E0`; Queue B is `0x80063A10`. The symbol label has been corrected accordingly.


## Text-to-atlas run-list production and upload geometry

The deferred Queue-B callback's input was traced back through the two text-processing paths. The queue callback does not derive glyph runs itself; those runs are explicitly produced while text is parsed.

### Descriptor allocations

The constructor `0x8001E548` allocates four related blocks and stores their pointers in the descriptor:

| Descriptor offset | Allocation | Size rule | Contents |
|---:|---|---|---|
| `+0x30` | context | fixed `0xC4` (196 bytes) | cursors, run-list, state, GPU child objects |
| `+0x34` | child-entry array | `44 × lh(desc+8)` | one 44-byte entry per child |
| `+0x38` | glyph-record array | `64 × lh(desc+6)` | one 64-byte record per glyph/placement slot |
| `+0x3C` | source glyph buffer | `84 × lh(desc+4)` | decoded glyph tiles |

The context fields confirmed by the constructor, initializer, decoder and uploader are:

| Context offset | Meaning |
|---:|---|
| `+0x04` | current output cursor into the descriptor's 44-byte child-entry array; assigned before parsing and advanced by 44 for each decoded glyph |
| `+0x08` | current output cursor in the 84-byte-per-glyph source buffer |
| `+0x0C` | end pointer of that source buffer |
| `+0x10` | glyph/placement state count used by the record-building helpers |
| `+0x14` | number of 16-bit elements currently stored in the upload run-list; always incremented by two for a completed pair |
| `+0x18` | array of up to 32 pairs of 16-bit values: starting glyph index, then glyph count |

The initializer `0x8001E644` clears the 64 halfword run-list slots at `+0x18..+0x97`, sets the element count at `+0x14` to zero, initializes the source cursor/end pointers, and marks each 64-byte glyph record invalid.

**Important count correction:** `context+0x14` is not a count of pairs. It is the number of 16-bit elements. The uploader advances this count by two per pair, so the number of pending upload runs is `count / 2`. The 64 cleared halfwords provide a maximum of 32 pairs.

### Pair construction by the text paths

Two confirmed paths append pairs to the same list.

1. `0x80020050` receives the current 64-byte glyph-record index and the text descriptor. It reads the record's starting glyph index from `record+0x02`, writes that value at `context+0x18 + 2*N`, reserves the first halfword by incrementing the context element count, sets the context child-entry cursor to `descriptor+0x34`, then calls `0x8001F1CC`. That parser returns the number of glyphs decoded. The caller writes the returned glyph count to the next halfword and increments the count again. Thus one completed operation appends the pair `(startIndex, glyphCount)`.
2. `0x800201D4` is the second path. It writes the current text-record glyph index as the first halfword, increments the element count, calls the same parser, then appends the parser's returned glyph count as the second halfword and increments the count again.

Both stores use the context's 16-bit pair list, not the 44-byte child-entry array. The decoder `0x8001EDF4` separately fills each 84-byte tile and writes its 44-byte child metadata record through the context+4 cursor.

### Deferred atlas upload

The callback `0x8001EBDC` consumes the list:

- It reads `N = *(context+0x14)`.
- For `i = 0; i < N; i += 2`, it reads `startIndex = *(u16*)(context+0x18+2*i)` and `glyphCount = *(u16*)(context+0x1A+2*i)`.
- It computes the first column as `startIndex % 18`, the row as `floor(startIndex / 18)`, and available slots in that row as `18 - column`.
- The upload run is split to `min(glyphCount, 18-column)`; the source cursor advances by `84 × runLength`. The loop repeats until all glyphs in the pair have been uploaded.
- The GPU rectangle is **3 VRAM words wide** and **14 rows per glyph**. Three 16-bit VRAM words are 12 pixels, so each glyph tile is 12×14 pixels at 4 bpp: `3 words × 2 bytes × 14 rows = 84 bytes`. A run uploads a rectangle 3 words wide by `14 × runLength` rows through `0x80031348` (LoadImage).

This yields a complete, instruction-backed relationship:

`text parser → (startIndex,glyphCount) pairs → split at 18-glyph atlas-row boundary → 84-byte source tiles → LoadImage`.

The parser/producer pair count, not the callback queue's one-shot lifetime, determines how many rectangles the atlas uploader submits.

## Confirmed / Open

- **Confirmed:** descriptor allocation sizes and offsets; context cursors; 32-pair maximum; pair element-count semantics; both producers; glyph parser return value as the glyph count; 18-slot row splitting; 12×14 4bpp, 84-byte tile geometry.
- **Open:** exact higher-level meaning of every 44-byte child metadata field and which custom text controls intentionally force separate upload pairs.
