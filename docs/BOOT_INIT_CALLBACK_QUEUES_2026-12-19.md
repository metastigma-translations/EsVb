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

The shared four-entry dispatcher is `0x80012E94`. It accepts a table base in `a0`, checks the global suppression byte at `0x80063AA0), then walks exactly four 12-byte records. For each record with `state & 1`, it calls the function pointer at `+0` with the stored argument at `+4`. After return, if `state & 2` is clear, the state word at `+8` is cleared. State 3 therefore persists; state 1 is one-shot. Address `0x80012EC0` is an internal `andi` instruction inside this function, not a separate entry point.

- `0x80013AE4` is the Queue-A pump. It calls `0x80012E94` with `a0=0x800639E0`, then increments the dispatch counter at `0x8005354C`.
- `0x80012D80` is the Queue-B pump. After timing/input helper calls, it calls `0x80012E94` with `a0=0x80063A10` at `0x80012DF0`.
- `0x80013B18` is a separate latch helper: if `0x80063ABC == 1`, it calls `0x800345F0`; it then calls `0x80043064` and clears `0x80063ABC` in the delay slot.

The whole-queue suppression byte and per-record state bits are distinct: a nonzero `0x80063AA0` suppresses the complete pass; state bit 0 enables an individual callback; state bit 1 preserves it after a call.

### Queue setup and second-level callback registry

`0x80013088`, called from `0x80012B14`, clears the state word at `+8` in all four Queue-A entries and all four Queue-B entries, then passes `0x80013AE4` through the object's callback-registration method. It later reads the live stack pointer and fills `[0x801F8000,$sp-8)` with ASCII `SNEO`.

The callback-registration method belongs to a **separate eight-slot registry**, not the four-entry Queue A/B tables:

- Eight callback pointers live at `0x80062EC4..0x80062EE3`.
- `0x800428C0` initializes/clears the eight slots, resets the registry counter at `0x80062EE4`, and returns the setter address `0x80042984`.
- `0x80042984` stores A1 to slot `0x80062EC4 + 4*A0`.
- `0x800421C0` calls the object method in vtable slot `+0x14), supplying slot index 4 in the delay slot and the caller's callback pointer as A1.
- Boot initialization calls `0x800421C0` with A0=`0x80013AE4`; the setter therefore installs the Queue-A pump in registry slot 4.
- `0x80042918` increments `0x80062EE4` and iterates eight slots, calling each non-null pointer. It is installed into the separate top-level callback table at `0x80061E20[0]` through the object's `+8` method.

The exact BIOS/IRQ/event that drives top-level `0x80061E20` callbacks still needs to be followed. The registry chain above is confirmed; its triggering schedule remains **Open**.

`0x80013088` also reads the current stack pointer via `0x8002FC00` and fills the RAM interval `[0x801F8000,$sp-8)` with four-byte ASCII `SNEO`. With `$sp=0x801FFFF8`, the interval is `[0x801F8000,0x801FFFF0)`, or `0x7FF0` bytes.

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

### Queue B: dispatch after text refresh

Queue B is dispatched by `0x80012D80`. It has 17 direct JAL callers in the main EXE:

`0x80015F9C`, `0x80019BEC`, `0x80019D3C`, `0x8002A22C`, `0x8002A360`, `0x8002A854`, `0x8002A9E0`, `0x8002B540`, `0x8002B5CC`, `0x8002D41C`, `0x8002D588`, `0x8002DBD8`, `0x8002DCC0`, `0x8002E0D8`, `0x8002E24C`, `0x8002EB2C`, and `0x8002EC30`.

Several callers enter immediately after `0x8001E880` (`RefreshTextChildSprites`). A clear example at `0x80019CE8` is:
1. `0x8001E880` rebuilds child-sprite/primitive copies;
2. `0x80014A98` runs the preceding helper;
3. `0x80012D80` enters the update/Queue-B pump;
4. `0x80012D80` calls the generic dispatcher `0x80012E94` at `0x80012DF0` with `a0=0x80063A10`;
5. the MIPS delay-slot instruction at `0x80012DF4` clears the transient halfword `0x80063ABC` **before the dispatcher starts**.

Therefore the one-shot `UploadGlyphAtlasRanges` callback registered at `0x8001EB2C` is serviced by this Queue-B pass on the ordinary path, subject to the global suppression byte `0x80063AA0` and the callback's own state bit.

The separate `0x80063ABC` value controls whether `0x800345F0` is called earlier in the update path. It is not the Queue-B dispatch gate and is cleared by the dispatch JAL's delay slot.

### Queue A: persistent callback registration

Two Queue-A registration call sites were found at `0x80014404` and `0x800144C0`. Both pass callback `0x80013F88`, argument zero, and `a2=1`, so the registration helper stores state 3 (active + persistent). The high-level role of `0x80013F88` remains open; its body is the next callback to reverse.

The Queue-A pump `0x80013AE4` passes base `0x800639E0` to the generic `0x80012E94` dispatcher and increments the counter at `0x8005354C`.

## Corrected dispatcher naming

`0x80012EC0` is the generic four-entry callback dispatcher. `0x80012E94` is the shared frame-exit epilogue. Queue A is `0x800639E0`; Queue B is `0x80063A10`. The dispatcher body is confirmed, but its runtime caller remains open.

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


## Priority-1 interrupt node interaction — corrected

A separate BIOS priority-1 interrupt node is built at `0x80066730` by `0x8002FDB4`. Per the documented BIOS 16-byte node layout, `+0x08=0x8003FECC` is the first handler; `+0x04=0x8003FE64` is the conditional second handler, called only when the first returns nonzero in V0. The remove wrapper `0x80041ED4` is called from boot-initialization addresses `0x80012BC4`, `0x80012C50`, and `0x80012D58`. It is **not** called by Queue-B pump `0x80012D80`; the earlier Queue-B coupling claim is withdrawn. Full node and BIOS semantics: [BIOS_INTERRUPT_CHAIN_2026-12-19.md](BIOS_INTERRUPT_CHAIN_2026-12-19.md).


## VBlank-associated callback fanout

The object vtable slot +8 uses `0x8004256C) to populate top-level callback table `0x80061E20). Index 0 is configured through C0:0A timer 3 (VBlank); indices 4,5,6 map to root counters 0,1,2. A distinct eight-entry subcallback table `0x80062EC4) is cleared by `0x800428C0`; that initializer registers fanout `0x80042918` in top-level slot 0. Boot initialization registers Queue-A pump `0x80013AE4` into subcallback slot 4. The full proven chain and remaining open invoker are in [VBLANK_CALLBACK_CHAIN_2026-12-19.md](VBLANK_CALLBACK_CHAIN_2026-12-19.md).
