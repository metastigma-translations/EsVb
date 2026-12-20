# Event120 glyph pipeline: reference validation and queue lifecycle

**Date:** 2026-12-18  
**Scope:** static reverse engineering only. No executable, overlay, EPICA resource, translation, font, or build-kit file was modified.

## Reference baseline — Library ZIP, not current Git main

The authoritative working package for this investigation is the Library file:

- `EsVb_RU_FULL_BUILD_KIT_ID120_SEED_IMPORT_FIXED.zip`
- Size: 605,268 bytes.
- Its `02_BUILD_PATCH_REPACK.bat` invokes `workflow_two_bat.py build`.
- Its `workflow_two_bat.py` invokes `tools/epica/epica_tool.py pack ... --base epica`. Neither this file nor the included `epica_tool.py` contains `--event120-atomic-scroll`, `verify-event120-scroll`, or replacement words `0x24120010 / 0x24150001`. The standard build in this ZIP therefore does **not** apply the separate Event120 scroll-cadence patch. Do not substitute current Git workflow for this tested reference.

Original Library disc archive extracted locally for read-only inspection:

| File | Size | SHA-256 |
|---|---:|---|
| `EPICA.BIN` | 46,120,960 | `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e` |
| `SLPS_014.65` | 346,112 | `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a` |

Using the unpacker from that same ZIP:

- EPICA directory: 768 slots, 702 active resources (IDs 0–701), EOF marker 702.
- Built-in outer LZSS profiles: **73**; `epica_tool.py selftest` passed all 73.
- Unpack completed: 73 decoded LZSS resources and 629 resources preserved raw/stored.
- Resource 1 is raw at EPICA offset `0x25800`, stored/unpacked size 181,832 bytes, SHA-256 `75e138f35a9a7ba83654eb0fda7cec96b009fc9e3f1c5545878e01e6a45c20d2`. Resource-1 runtime base used by this audit is `0x8006BDB8`.

The ZIP's `seed/0120.json` record `index=2` contains the three-line Russian draft `Имперский солдат 2:\r\nПохоже, в этой деревне из Нейро-мехов\r\nесть только эти две машины`. It encodes to 167 bytes and has 82 non-CR/LF characters. The user's later four-line test text is not contained in this reference ZIP; that variant has 81 non-CR/LF characters, three CRLF pairs, and also encodes to 167 bytes. Keep those two test inputs distinct.

## Confirmed base-EXE allocations

Base PS-X EXE payload mapping is load VA `0x80010000`, file payload offset `0x800`. Relevant original functions were disassembled directly from the extracted `SLPS_014.65`.

Function `0x8001E548` allocates four distinct CTX-owned blocks:

- `0xC4` bytes → `CTX+0x30` (allocator / glyph-upload manager).
- `CTX+0x04 * 84` bytes → `CTX+0x3C` (84-byte-per-glyph 4bpp staging area).
- `CTX+0x08 * 44` bytes → `CTX+0x34` (44-byte draw-record/layout area).
- `CTX+0x06 * 0x40` bytes → `CTX+0x38` (child/callback rows).

The `0xC4` manager layout includes the dirty-glyph upload list: dword count at manager+`0x14`, followed by 4-byte `{start_glyph_index:u16, glyph_count:u16}` entries at manager+`0x18`. Since `0xC4 - 0x18 = 0xAC`, the allocation physically holds **43 entries**. This 43-entry capacity is real; it is not a standalone, separately allocated queue.

## Confirmed queue producer and consumer

### Producer: `0x800201D4`

On the normal parse path, after preparing one normalized text fragment and before updating the child packet count, `0x800201D4` appends one dirty-range pair to the manager:

- `0x80020440–0x8002047C`: obtains/increments manager+`0x14`, sets the current staging/draw-buffer pointer through manager+`0x04`, and writes the current event packet cursor (`event+0x12`) as the range start at manager+`0x18 + old_count*2`.
- `0x80020480–0x80020490`: calls CP932 parser `0x8001F1CC`; return value is glyph count for this normalized fragment.
- `0x80020494–0x800204AC`: appends that glyph count as the second halfword and increments manager+`0x14` again.

Therefore each normal `0x800201D4` parser invocation adds one `{start,count}` pair (two halfwords), not one queue item per raw byte. For the custom CP932 glyph-marker family `84 xx`, the normalizer ends the fragment after the two-byte character; LF/control input follows its own path. The exact number of producer invocations for the user's four-line string must be established from the full command/cadence path, not assumed solely from encoded byte count.

**No capacity check is present in the append sequence `0x80020440–0x800204AC` before writing the next pair.** The count is advanced without comparing it to the 43-entry physical capacity.

### Consumer: `0x8001EBDC`

- `0x8001EC0C–0x8001EC1C`: obtains manager from `CTX+0x30` and exits immediately when manager+`0x14` is zero.
- `0x8001EC44–0x8001ED20`: walks the list two halfwords at a time (one start/count pair), splits the range at 18-glyph atlas-column boundaries, and submits each strip with `0x80031348` (`LoadImage`). The source pointer advances by 84 bytes per glyph.
- `0x8001ED24–0x8001ED30`: clears manager+`0x14` to zero and resets manager+`0x08` to the current `CTX+0x3C` staging pointer.

Thus the 43-entry list is drained and reset by `0x8001EBDC`.

## Newly confirmed flush path inside the Event120 repeat loop

The prior inference that the 43-entry queue may only be flushed once before the Event120 loop was incomplete. A per-actor updater inside the repeating loop can call the generic parser wrapper that conditionally flushes the same context.

### Context flag

The Resource120 context initializer `0x8001942C` is called for Event120 with `a1=0, a2=0`. It writes:

- `CTX+0x22 = 1` at `0x800194B8` (`sh a2,0x22(a0)` in the initializer's register state, where the preceding instruction sets a2=1).
- Other relevant context fields include `CTX+0x24=0`, `CTX+0x26=320`, `CTX+0x28=16`.

Generic wrapper `0x80020028` calls `0x80020050` with `a3=0`. At the end of `0x80020050`, `0x80020194–0x800201A8` checks `CTX+0x22`; when it equals 1, it calls `0x8001EBDC`. Hence a `0x80020028` invocation with the Event120 context can immediately drain the accumulated glyph-upload ranges after appending its own range.

### Event120 calls the per-actor updater twice per loop

Resource-1 runner `0x800926C8` has the repeating loop at `0x8009272C–0x80092778`. It calls:

- `0x80076AFC` at `0x80092724` before entering the loop body / before the first state update;
- `0x80076AFC` again at `0x80092764` after `0x80093CE4` and before `0x800929C8` in each repeat.

Inside `0x80076AFC`, six records are visited at `G+0x21F0 + i*0x348`. When a record's halfword `R+0x2B8 == 1`:

- It obtains the record-owned text pointer table from `R+0x0C`.
- It loops over `R+0x0A` entries.
- At `0x80076C44`, it calls `0x80020028` with `a0 = text_pointer_table[i]`, `a1 = s16[record_cursor+0x2CA]`, and `a2 = CTX = G+0x142C`.
- At `0x80076C68`, it calls `0x800206DC` to update the corresponding child state.

This is a confirmed route from the Event120 repeat loop to `0x80020028` using the same `G+0x142C` context. It can therefore cause `0x8001EBDC` to run and clear the 43-entry range list **if at least one of the six actor records has state 1 and reaches the loop**.

### Consequence and open runtime condition

The queue is not proven to overflow merely because one Event120 text string has many CP932 fragments. Actor-updater state 1 may cause intermediate flushes. Conversely, if all six records are not state 1 (or have zero text-entry count), this path does not flush. Current static evidence does not yet establish those six state values for the user's scene.

**Do not claim either guaranteed overflow or guaranteed per-frame drain.** The accurate result is conditional: Event120 has an in-loop same-context flush path, gated by six actor-record states and per-record text-entry counts. Trace the producers/initializers of `R+0x2B8`, `R+0x0A`, `R+0x0C`, and `R+0x2CA`, then determine whether any are active in the opening combat message.

## Independent 70-SPRT child ring — keep separate

The two Event120 child allocations are still 70 records each, initialized at `0x80092814` and `0x8009289C`. In `0x800201D4`, active SPRT count at child+`0x04` saturates at child+`0x06`; the event packet cursor at event+`0x12` advances by parser glyph count and wraps to child+`0x02` when it reaches the allocated range end (`0x800204B0–0x80020510`). This is independent of the dirty-glyph upload list at CTX+`0x30`.

For the four-line user test (81 glyph-producing characters by character count), the 70-record range is crossed by 11 glyphs, but that arithmetic alone does not identify which *visible* row loses its packet after the scroll displacement. The existing 2026-12-16 Git note proves the 82-glyph archive seed's 70-ring arithmetic; it does not prove that this is the cause of the user's specific “upper visible row” symptom. Preserve that distinction.

## Immediate next actions — reverse only, no patch

1. Trace the initialization and state transitions for the six actor records at `G+0x21F0 + i*0x348`, especially writers of `+0x2B8`, `+0x0A`, `+0x0C`, and `+0x2CA`.
2. Determine which of those records is populated/active during the opening combat message and whether its `0x80076C44 → 0x80020028` call actually executes.
3. Reconstruct the exact sequence of `0x800201D4` and `0x80020028` calls for the four-line sample, including early-return/status paths and the 4-call loop in `0x80093CE4`.
4. Trace heap allocation adjacency for the `0xC4` manager and the write destination after the 43rd pair, but only after determining whether an in-loop flush drains it first.
5. Correlate each packet cursor value, scroll Y displacement, selected child, and atlas upload before assigning the visible-row symptom.

No game patch or asset modification is authorized during this reverse-engineering phase.


## Confirmed actor-text record lifecycle and in-loop producer routes (2026-12-18)

The state-1 predicate in `0x80076AFC` is not an unowned flag. It is written by constructor `0x80077170`, and the constructor has real call paths from the base EXE and an indirect callback table.

### Exact record-base relationship

Let `G = *(0x80066628)`, actor index `i`, and constructor descriptor `D`:

- `0x80077170` reads signed `i = s16[D+0x08]` and computes `S = G + 0x21E8 + i*0x348`.
- The Event120 per-actor updater `0x80076AFC` iterates `R = G + 0x21F0 + i*0x348 = S+8`, six entries, stride `0x348`.
- Constructor `0x80077170` stores `D) at `S+0x2BC = R+0x2B4` (instruction `0x80077314`).
- It sets `S+0x2C0 = R+0x2B8` to state **1** (instruction `0x80077318`). It exits without reinitializing if this field is already nonzero (`0x800771B8–0x800771C0`).
- For each `j < s16[D+0x0A]`, it reads a text pointer from `D+0x0C + j*4`, calls `0x8002084C`, allocates a text child through `0x8001FE88`, and stores the returned child index at `S+0x2CA + j*2 = R+0x2C2 + j*2` (`0x800772BC–0x80077308)).
- It also stores another allocated child index at `S+0x2C8 = R+0x2C0` (`0x8007725C–0x80077274)); semantic name for that field remains unassigned.

### Why this is the Event120 queue-flush route

In `0x80076AFC`, the state-1 branch reads `D = lw[R+0x2B4]`, gets the entry count from `s16[D+0x0A]`, and the text pointer table from `lw[D+0x0C]`. For each entry it obtains the corresponding child index from `lh[S+0x2CA+j*2]` and calls:

- `0x80020028(a0 = D.text[j], a1 = child_index, a2 = G+0x142C)` at `0x80076C44`;
- then `0x800206DC(..., a2 = child_index, a3 = G+0x142C)` at `0x80076C68`.

At the end of the state-1 loop, it sets `R+0x2B8 = 2` at `0x80076C88`. Since Event120 calls `0x80076AFC` twice per repeat iteration (`0x80092724`, `0x80092764`), this state-1 branch is a real same-context text producer/flush route, but it typically transitions the record to state 2 after processing. It is not a permanent per-character flush loop.

The Event120 context initializer `0x8001942C` sets `CTX+0x22=1`; wrapper `0x80020028 → 0x80020050` then invokes `0x8001EBDC` after its parse operation (`0x80020194–0x800201A8)). Thus an active state-1 actor record can add its own text to the same manager and cause the dirty-range list to be uploaded/reset while Event120 is running.

### Confirmed producer callsites in the base EXE

An aligned scan for MIPS `jal 0x80077170` in the original `SLPS_014.65` found **eight** sites. There are no direct JAL references in Resource-1; they originate in the base EXE:

| Callsite | Descriptor argument | Context |
|---|---|---|
| `0x8001AFA8` | `0x80069CC0` | state-0 handler `0x8001AF04`; gated by global flags at `0x80063AA8` / `0x80063AB6` |
| `0x8001AFDC` | `0x80069CC0` | same state-0 handler, alternate flag branch |
| `0x8001AFFC` | `0x80069CC0` | same state-0 handler, alternate flag branch |
| `0x8001B034` | `0x80069CC0` | same state-0 handler, alternate flag branch |
| `0x8001B0F0` | `0x80069CC0` | same state-0 handler, alternate flag branch |
| `0x8001DBF8` | `0x80069CAC` | unit/actor status branch; descriptor fields are filled immediately before the call |
| `0x8001E40C` | `0x80069D10` | callback `0x8001E3E4` |
| `0x8001E414` | `0x80069D24` | callback `0x8001E3E4` |

Main dispatcher `0x8001C480` indexes the 42-entry handler table at `0x800111F4): state 0 selects `0x8001C4C4 → 0x8001AF04`, and state 8 selects `0x8001C4F4 → 0x8001AC3C`. Event120 temporarily sets `G+0x16C=50`, so these ordinary state handlers are not called *inside* the Event120 loop; any actor records they created beforehand may nevertheless remain active for the Event120 manual updater calls.

### Callback-table route that constructs two text records

- `0x8001AC3C` is the state-8 handler. It obtains the actor descriptor through the current actor record's `+0x2B4), uses `D+0x12` to select a function-table pointer from `0x8005A7B4), then uses the actor cursor at `S+0x2C2` as the index within that function table and calls the selected function indirectly at `0x8001ACF4).
- The first outer table pointer, `[0x8005A7B4]`, is `0x8005A724). Its entry 5 at `0x8005A738` is `0x8001E3E4`.
- Therefore, when this dispatcher selects outer type 0 and actor cursor 5, it invokes `0x8001E3E4`; the call is indirect, explaining why a direct-JAL search did not find it.
- `0x8001E3E4` first calls `0x80077370` for the current actor index, constructs records from descriptors `0x80069D10` and `0x80069D24`, then calls `0x8001AEB4(1)`. The helper `0x8001AEB4` writes the current actor cursor at `S+0x2C2) only when `G+0x16C == 8` (`0x8001AEF0–0x8001AEFC)).

### Important evidence boundary

**Confirmed:** the state-1 records consumed by Event120 are created through real base-EXE routes; those records hold a descriptor pointer and a per-entry child-index array; their updater parses the descriptor's strings through the same Event120 context and can trigger the context's glyph-upload flush.

**Still Open:** which descriptor(s) are populated and in state 1 when the user's opening Resource120 scene begins. The global gates at `0x80063AA8/0x80063AB6`, the unit/status conditions leading to `0x80069CAC`, and the callback-table cursor/type values for `0x80069D10/0x80069D24` have not yet been tied to the opening scene's actual state. Do not claim that any of these producers definitely runs in the screenshot scene without that link.

## Next actions — continue reverse only

1. Trace writers and lifetime of global flags `0x80063AA8` and `0x80063AB6`; determine when the five state-0 constructor branches are taken.
2. Close caller/state conditions for the unit/status constructor path that fills `0x80069CAC` and calls `0x80077170`.
3. Trace callback-table outer index, actor cursor, and producer for descriptors `0x80069D10/0x80069D24`; establish whether the state-8 callback can run immediately before Event120 entry.
4. Determine the actual six actor records' states and descriptor counts at Event120 entry, then reconstruct exact per-loop calls to `0x80020028` and `0x8001EBDC`.
5. Only after these paths are closed, correlate their packet indices and VRAM atlas writes with the still-visible first dialogue row.

No game patch or asset modification is authorized during this reverse-engineering phase.


## Global actor-constructor flags: Resource3 write-site audit (2026-12-18)

The global halfwords at `0x80063AA8` and `0x80063AB6` gate several actor-text constructor paths (e.g. `0x8001AF80–0x8001B034`). A direct aligned instruction scan was performed over the original EXE and extracted Resource0–3 for immediates `0x3AA8` and `0x3AB6`.

### Confirmed writes

- Base EXE startup function `0x80012C00` clears `0x80063AB6` at `0x80012C9C` and clears `0x80063AA8` in the delay slot at `0x80012CA8`.
- Resource3 contains two stores to `0x80063AA8` in function `0x80071A64`:
  - `0x80071A6C`: `lui s2,0x8006` establishes base `0x80060000`.
  - `0x80071A74`: reads the original halfword into `s0`.
  - `0x80071A80`: masks a temporary value with `0x0FFF`.
  - `0x80071A84`: stores the masked value to `0x80063AA8`.
  - `0x80071A90`: calls `0x80070DBC`.
  - `0x80071A98`: restores the exact original halfword from `s0` to `0x80063AA8`.

This is a **temporary mask/restore critical section**, not a persistent setter. It temporarily hides bits `0xF000` while `0x80070DBC` runs, then restores them unchanged. Do not treat either store as a change in the long-lived flag value.

### Negative result within scanned modules

- No non-initialization write to `0x80063AB6` was found in the aligned instruction scan of the original EXE and Resource0–3.
- No other persistent write to `0x80063AA8` was found in those scanned modules; Resource3's two stores are the temporary mask/restore above.
- The EXE and Resource0–2 contain reads at many sites; these are not setters.

### Evidence boundary / next

This is a bounded scan of the original base EXE and the four fixed-window overlays Resource0–3. It does **not** exclude writes through computed pointers, DMA/controller input buffers, callbacks, or code in other dynamically loaded resources. The actual producer/lifetime of the high bits used by the actor constructor gates remains **Open**. Next inspect the input/service path that populates the associated global state and trace any pointer-based writers. No actor state is yet asserted for the opening Resource120 scene.

No game binary, overlay, resource, seed, translation, font, atlas, BMP, metrics or build-kit file was changed.


## Resource120 script opcode 0x02 — explicit empty-text wrapper occurs after the four-message run (2026-12-18)

The raw original Resource120 bytes and original Resource-1 command table were rechecked locally from the Library disc archive; this resolves one concrete possible queue-flush point.

### Scenario 0 byte sequence

Resource120 has its scenario-command pointer table at resource offset `0x04), with scenario 0 beginning at offset `0x24`. The byte range is:

| Resource offset | Four bytes | Dispatch meaning |
|---:|---|---|
| `0x48` | `0A 00 01 00` | opcode `0x0A`, text index 1 |
| `0x4C` | `0A 01 02 00` | opcode `0x0A`, text index 2 |
| `0x50` | `0A 00 03 00` | opcode `0x0A`, text index 3 |
| `0x54` | `0A 00 04 00` | opcode `0x0A`, text index 4 |
| `0x58` | `02 00 00 0E` | opcode `0x02`; next command follows |

The handler table at Resource-1 VA `0x8006C46C` maps opcode 2 to `0x80092F24` and opcode 10 to `0x80092F98). The opcode-2 handler contains a direct JAL at `0x80092F7C` to helper `0x80094458). The four contiguous opcode-0x0A commands at `0x48–0x57` have no opcode-0x02 command between text indices 2 and 3.

### What opcode 0x02 does to the glyph pipeline

Resource-1 helper `0x80094458` was disassembled from the original Resource-1 payload (runtime base `0x8006BDB8`):

- It replaces the incoming text pointer with `0x8006C468` (VA = Resource-1 base + offset `0x6B0`), whose four bytes are all zero in the original overlay. This is an empty NUL string immediately preceding the handler-pointer table at `0x8006C46C`.
- It computes the selected child index by reading halfword `+0x14B4` from the selected 24-byte event object.
- At `0x80094490`, it calls generic wrapper `0x80020028`; the delay slot passes `a2 = G+0x142C`, the shared Event120 text context.
- It then writes `-1` to the selected event object's field `+0x123A) at `0x800944A0`.

Since the Event120 context initializer sets `CTX+0x22=1`, this `0x80020028 → 0x80020050` route performs the generic empty-text update and reaches the conditional `0x8001EBDC` upload/reset path at `0x800201A4`. Therefore opcode 2 is a confirmed script-level empty-text/child-reset path that can drain the dirty-glyph list.

### Timing conclusion for the opening scenario

**Confirmed:** in scenario 0, the opcode-2 empty-text wrapper is positioned after the four opcode-0x0A commands for text indices 1, 2, 3, and 4. It is not between the index-2 message and index-3 message. This specific opcode-2 path therefore does not flush the glyph-upload queue between those two adjacent text commands.

**Not claimed:** this does not exclude the conditional in-loop actor path `0x80076AFC → 0x80020028`; it also does not prove exact timing between individual fragments of one message while the scheduler advances. Those remain separate questions. The raw scenario bytes establish command order, not an emulator trace.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.


## Expanded direct-store audit across all 702 extracted resources (2026-12-18)

The initial global-flag writer search was expanded from the base EXE + fixed-window overlays Resource0–3 to every extracted EPICA resource (all 702 resource files after the reference ZIP's unpacker completed).

### Correct executable address mapping

For the PS-X EXE, the load VA is `0x80010000` and the file payload begins at file offset `0x800`. The corrected aligned scan of executable payload words with halfword displacement `0x3AA8` or `0x3AB6` finds only these direct store sites in the base EXE:

- `0x80012C9C`: `sh r0,0x3AB6(r2)`, where `r2=0x80060000` from the immediately preceding `lui`. This clears absolute halfword `0x80063AB6`.
- `0x80012CA8`: `sh r0,0x3AA8(r2)`, where `r2=0x80060000`. This clears absolute halfword `0x80063AA8`.

All other aligned base-EXE direct-immediate references at these displacements are loads, not stores. This corrects the executable file-offset interpretation: address labels must account for the 0x800-byte PS-X EXE header.

### All-resource candidates and classification boundary

The all-resource scan found these additional instruction-shaped halfword-store words:

- Resource3 offsets `0x5CCC` and `0x5CE0`: `0x80071A84` and `0x80071A98`. These are the already traced temporary `0x80063AA8` mask/restore sequence in function `0x80071A64`; they do not persistently change the flag.
- Resource28 offset `0xA910`: instruction-shaped word `A7403AA8` (`sh r0,0x3AA8(r26)`). Its base-register provenance has not been shown to equal `0x80060000`; Resource28 is a 70,655-byte raw data resource with no established overlay runtime base/control-flow map. This is **not** accepted as a global-flag setter.
- Resources505, 539 and 543 contain words with opcode pattern `sh ...,0x3AB6(r1)` at offsets `0x2A96C`, `0x55758`, and `0x598D0`. These resources are raw data banks (not mapped executable overlays); no executable base-register provenance or control-flow edge exists for these words. Do not treat them as flag writes.

### Bounded conclusion

Across the correctly mapped base EXE and known code overlays Resource0–3, the only persistent direct-immediate stores to the absolute globals `0x80063AA8/0x80063AB6` are the two startup clears at `0x80012C9C/0x80012CA8`. Resource3 only masks/restores `0x80063AA8` around `0x80070DBC`. The other raw-resource byte patterns are unclassified data coincidences, not confirmed code.

This still does not exclude a bulk copy/indirect write through a computed destination, hardware/input update, callback, or an executable payload loaded from an unclassified resource. The producer for the high flag bits remains Open. Next trace the global initialization/copy helpers called by the startup routine around `0x80012C00`, then test whether the Event120 scenario or state dispatch writes these flags through generic state/variable helpers.

No game binary, overlay, resource, seed, translation, font, atlas, BMP, metrics or build-kit file was changed.


## Correction — the Event120 render/dispatch wrapper runs on every repeat iteration

A complete instruction-level re-read of Resource-1 runner `0x800926C8` corrects the earlier statement that `0x80019CE8` is only called once before the repeating loop.

### Exact repeat-loop call order

Resource-1 code, runtime base `0x8006BDB8`:

- `0x8009272C`: `jal 0x800929A0` — this instruction is inside the loop body, before the state update and command interpreter.
- `0x800929A0` calls `0x800763E0` at `0x800929A8`, then calls base-EXE `0x80019CE8` at `0x800929B0`.
- The Event120 loop returns to `0x8009272C` through the jump at `0x80092774`; therefore `0x800929A0 → 0x80019CE8` is reached on **every repeat iteration**, not only once at startup.

Base EXE `0x80019CE8` (PS-X EXE load VA `0x80010000), direct sequence:

| Address | Callee / action |
|---|---|
| `0x80019D2C` | `0x8001E880(a0=renderer+4+8, a1=G+0x142C)` — rebuild/refresh selected CTX child packets and callbacks |
| `0x80019D34` | `0x80014A98` |
| `0x80019D3C` | `0x80012D80` |
| `0x80019D44` | `0x80035250(renderer)` |
| `0x80019D4C` | `0x80013AC4(0)` |

### Conditional glyph-upload callback from the same per-iteration path

- `0x80035250` calls `0x80031690` at `0x8003525C` with `renderer+0x10`.
- `0x80031690` reads byte `0x8006C276` at `0x80031694`. If it is at least 2, the function loads a callback pointer from `0x8006C270` at `0x800316BC` and invokes it at `0x800316C4` with `a0=0x8001EBDC` and `a1=renderer+0x10`.
- Thus, **if** the mode byte is >=2 and the pointer slot is a valid callback, Event120's per-iteration render pass reaches the glyph-upload consumer `0x8001EBDC`. This is a stronger flush candidate than the actor-only or script-opcode paths because its caller is unconditional in each Event120 iteration and only the callback dispatch itself is conditional.
- Separately, `0x80012D80` also runs each iteration and invokes the four-slot callback dispatcher `0x80012E94` at `0x80012DF0`; its registrations/arguments remain a separate callback family.

### Critical ownership/mapping issue remains Open

Resource-1's established runtime code base is `0x8006BDB8`. Under a simple linear file-to-memory mapping, global addresses `0x8006C270) and `0x8006C276` fall at Resource-1 file offsets `0x4B8) and `0x4BE`, where the original extracted bytes are part of the text sequence `83 43 83 93 83 67 00 00 49 4E 44 45 58...` (“...INDEX...”). Those bytes would decode as `0x00006783` for the callback pointer and `0x44` for the mode byte, which is not a plausible callable function pointer. This is an unresolved memory ownership / overlay mapping collision, not proof that the callback runs or fails. The actual runtime owner, relocation, overlay lifetime, or overwritten state for C270/C276 must be established before treating the indirect call as active.

**Retract:** the previous note's statement that the `0x80019CE8` render path is reached only once before the Event120 repeat loop is wrong. The correct path is `0x800926C8 loop → 0x800929A0 → 0x80019CE8` on each iteration. However, the conditional EBDC callback's runtime activation remains Open until C270/C276 ownership/value is resolved.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.


## Confirmed per-render one-shot flush of the glyph-upload range list

The open question about how the 43-entry dirty-glyph list is drained during Event120 is now closed by a direct, same-path callback registration/dispatch chain. This is separate from the conditional callback pointer at `0x8006C270); no C270/C276 interpretation is needed for this path.

### `0x8001E880` registers `0x8001EBDC` after rebuilding the child SPRTs

At the tail of base-EXE function `0x8001E880`:

- `0x8001EB20`: `lui a0,0x8002`.
- `0x8001EB24`: `addiu a0,a0,0xEBDC`, so `a0=0x8001EBDC` (glyph dirty-range upload consumer).
- `0x8001EB28`: loads the saved second incoming argument from `sp+0x45C`. The prologue saved incoming `a1` there at `0x8001E8B0); in Event120 this argument is `CTX=G+0x142C`.
- `0x8001EB2C`: calls registration helper `0x80012F94`.
- Delay slot `0x8001EB30`: sets `a2=0`.

The helper `0x80012F94` uses the 4-entry queue at `0x80063A10), stride `0x0C). It finds a free descriptor (status at +8 equals zero), stores callback pointer at +0, data argument at +4, and status **1** because the supplied mode/flags argument `a2=0`. The nonzero status is the one-shot/active bit.

This registration is at the common tail of `0x8001E880`, after it has traversed the active child records and generated their selected-buffer SPRT/DR_AREA packets. It is not a per-glyph producer; it schedules one atlas upload for the current text context after the child refresh.

### Event120 dispatches that one-shot entry immediately

The base EXE function `0x80019CE8` receives Event120's shared context and performs:

1. `0x80019D2C`: `jal 0x8001E880`, with `a1=G+0x142C` in the delay slot.
2. `0x80019D34`: `jal 0x80014A98`.
3. `0x80019D3C`: `jal 0x80012D80`.
4. `0x80019D44`: `jal 0x80035250` (renderer/backend submission).

Inside `0x80012D80`, `0x80012DEC` loads `a0=0x80063A10`; `0x80012DF0` calls dispatcher `0x80012E94). The dispatcher iterates four descriptors at 0x0C-byte stride:

- If descriptor status bit 0 is set, it loads the function pointer at +0 and data at +4 and invokes the function through `jalr` (`0x80012ECC–0x80012ED8`).
- It then tests status bit 1. If bit 1 is clear, it writes zero to descriptor+8 (`0x80012EDC–0x80012EF0`), removing the one-shot entry.

For the registration made by `0x8001E880`, status is 1, so the dispatcher calls `0x8001EBDC(CTX)` exactly once and then clears the descriptor. This occurs before `0x80035250` submits the renderer work.

### Event120 repeats this path every script-loop iteration

Resource-1 runner `0x800926C8` calls `0x800929A0` at `0x8009272C` inside the repeat loop. `0x800929A0` calls base `0x80019CE8` at `0x800929B0`. Therefore the sequence above runs on each Event120 loop iteration, not only once at initialization.

The dirty-range manager consumer `0x8001EBDC` then processes the `{start,count}` ranges and resets manager+`0x14` at `0x8001ED24–0x8001ED30`. The list is thus drained at the render refresh before the GPU backend submission.

### Corrected conclusion — 43-entry upload list is not the observed overflow source

**Confirmed:** each Event120 render refresh schedules the atlas uploader with the same CTX; the immediately following Event120 service dispatch executes this one-shot callback and clears the dirty-range list before backend submission. The 43-entry list does not accumulate the 84 parser fragments across the whole message or across multiple loop iterations.

**Retraction:** the preceding hypothesis that the four-line string necessarily writes past the 43-entry list because it has 84 parser fragments is false. It ignored the one-shot callback dispatch performed in the same `0x80019CE8` render path. The earlier conditional callback path through `0x80031690` and globals `0x8006C270/0x8006C276` is separate and not needed to explain the regular flush.

**Remaining bound:** a single interval between successive `0x8001E880 → 0x80012F94 → 0x80012D80 → 0x80012E94` flushes could still overflow if more than 43 dirty ranges are produced before the next renderer refresh, but the normal Event120 script updater's four-call bound and the actor wrapper's own per-call flush make that a separate, much narrower question. No evidence currently shows 44+ producer calls in one interval.

### Implication for the visible-row symptom

The dirty-range list overflow should no longer be pursued as the primary explanation for disappearing visible-row glyphs. The independent 70-SPRT child ring remains a live candidate: the user's four-line string contains 81 glyph-producing characters, exceeding its 70 records by 11. The unresolved issue is which packet indices are occupied before this message, whether each new text-block command resets or preserves the cursor, and how the wrap interacts with the scroll displacement and still-visible line. Continue on that packet-lifecycle question; do not patch yet.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.


## Resource120 scenario 0: per-message state-record selection and cumulative glyph workload

The four adjacent opcode-0x0A commands in the original Resource120 scenario 0 were traced from raw bytes through their exact argument/dataflow in original Resource-1 and base EXE.

### Exact command bytes and state-record indices

The event script's scenario 0 starts at Resource120 offset 0x24. Its command sequence is:

| Resource120 offset | Bytes | Handler | First parameter | Second parameter |
|---:|---|---|---:|---:|
| 0x48 | 0A 00 01 00 | 0x80092F98 | 0 | 1 |
| 0x4C | 0A 01 02 00 | 0x80092F98 | 1 | 2 |
| 0x50 | 0A 00 03 00 | 0x80092F98 | 0 | 3 |
| 0x54 | 0A 00 04 00 | 0x80092F98 | 0 | 4 |
| 0x58 | 02 00 00 0E | 0x80092F24 | — | — |

Handler 0x80092F98 loads command byte +1 into a1 at 0x80093000, sign-extends byte +2 into a2 at 0x80093004, and calls resolver 0x800942F8 at 0x80093008 (delay slot passes a0=s0).

Inside 0x800942F8:

- 0x80094324 saves a2 as s0.
- 0x80094344–0x80094370 computes 24*s0 (s6=s0*2; then a1=(s6+s0)<<3).
- 0x80094374–0x80094378 adds 0x14AC and global base G=*(0x80066628), yielding event-state-record base G + 0x14AC + 24*command_byte_2.
- 0x800943A4 stores the selected block's CP932 text pointer at record+0.
- 0x800943E0 reads halfword at G + 24*i + 0x14B4, which is that record's +0x08 field (child-row index). It passes that index to 0x800206DC at 0x800943E4, with shared CTX=G+0x142C supplied in the delay slot.

Thus the second command byte selects a distinct 24-byte per-message event-state record. Scenario 0 selects records 1, 2, 3, and 4 consecutively. The first parameter byte selects a separate lookup entry used while resolving actor/event data; its full semantic label is not assigned here.

### Confirmed translated glyph workload in the reference ZIP

The authoritative ZIP's seed/0120.json includes the corresponding Russian translations. Counting all non-CR/LF characters (including spaces and punctuation, which the kit encoder emits as glyph-producing custom CP932 markers):

| Record index | Translation lines | Glyph characters | CRLF pairs |
|---:|---|---:|---:|
| 1 | 19 + 22 | 41 | 1 |
| 2 | 19 + 37 + 26 | 82 | 2 |
| 3 | 19 + 35 | 54 | 1 |
| 4 | 19 + 31 + 26 + 24 | 100 | 3 |
| Total | four sequential records | 277 | 7 |

The user's later four-line test for record 2 is a separate text: 19 + 22 + 14 + 26 = 81 non-CR/LF characters, with three CRLF pairs. It is not the same content as the ZIP's record-2 seed, which has 82 glyph characters across three lines.

### What remains unknown — per-record child ownership and cursor reset

The resolver obtains each selected record's child index from event-record+0x08 only after calling helper 0x800205A8; the result is then passed to 0x800206DC. The two Event120 setup records at G+0x14AC and G+0x14C4 each allocate a 70-record child range. The scenario's records 1–4 may map onto those two child ranges, but the exact mapping and reuse order have not been independently proven from the allowed caller-side dataflow.

Likewise, parser cursor event-record+0x12 is incremented/wrapped by 0x800201D4; the exact per-record initialization/reset of that cursor is not established by the resolver callsite alone. It depends on the state transition performed by 0x800205A8 (and/or the subsequent child update). This is the critical remaining dependency for deciding whether the 70-record ring resets per text record or is shared/preserved across consecutive messages.

**Evidence boundary:** the helper implementation range 0x800205A8–0x8002077C has remained excluded in prior scoped analysis and is not reopened here. Do not claim that the ring cursor persists across messages or resets at every message from these findings alone. Continue with any independent producer/consumer evidence outside that range; preserve this as Open until the relevant state transition is allowed to be inspected.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.


## Critical correction — scenario command byte fields select text block and event record separately

The preceding checkpoint titled “scenario 0: per-message state-record selection and cumulative glyph workload” conflated the two command parameters and incorrectly associated text blocks 1–4 with scenario 0. This section supersedes that association. The raw instruction/dataflow proves two separate indices:

- command byte +1 is passed as resolver a1 and selects the text pointer-table entry;
- command byte +2 is passed as resolver a2 and selects the 24-byte event-state record.

### Resolver proof

Resource-1 opcode-0x0A handler 0x80092F98:
- 0x80093000: lbu a1,1(command)
- 0x80093004: lb a2,2(command)
- 0x80093008: jal 0x800942F8

Inside 0x800942F8:
- 0x80094310–0x8009431C masks a1 to 8 bits and multiplies by 2.
- It loads the resource-base pointer from G+0x963B4, reads the second header offset (resource+2, value 0x00E6), and adds it to the resource base.
- 0x80094364–0x80094368 adds a1*2 to this text-pointer-table base and reads the selected BE16 block-relative offset.
- Independently, 0x80094324 saves a2 as s0; 0x80094344–0x80094378 computes 24*a2 + 0x14AC and adds G, producing event record base G+0x14AC+24*a2.
- 0x800943A4 stores the selected text pointer at that event record's +0.
- 0x800943E0 reads child-row index from the selected event record's +0x08.

Therefore a1 is the text block index, and a2 is the event-state-record index. They must not be called the same “record index”.

### Actual scenario mapping for text block index 2

The Resource120 header has two table offsets:
- resource+0 = 0x0004: command-script pointer table base;
- resource+2 = 0x00E6: text-block pointer table base.

The script resolver 0x8009428C selects one of these table bases using its first argument. Its code:
- multiplies a0 by two and reads the selected header halfword from resource base;
- adds the signed BE16 offset to resource base;
- multiplies a1 by two and reads the selected pointer from that table;
- returns the resulting address relative to the Resource120 base.

The command-script table begins at resource+4. Its script index 3 pointer is 0x00A2, so script 3 begins at resource offset 0x00A6. At offset 0x00AB the raw command is:

| Resource120 offset | Bytes | Text block index (byte +1) | Event-state index (byte +2) |
|---:|---|---:|---:|
| 0x00AB | 0A 02 05 00 | **2** | **5** |

Thus the user's Japanese/Russian block index 2 is selected by script 3, command at 0x00AB, and is associated with event-state record 5 (base G+0x14AC+24*5). This is the correct caller-side route to the tested text block. It is not the scenario-0 command at 0x4C, which is 0A 01 02 00 and selects text block 1 / event-state record 2.

### Scenario 0 parameter correction

Scenario 0 begins at resource offset 0x24. The four commands previously listed at 0x48, 0x4C, 0x50, and 0x54 have these independent fields:

| Resource offset | Bytes | Text block index | Event-state index |
|---:|---|---:|---:|
| 0x48 | 0A 00 01 00 | 0 | 1 |
| 0x4C | 0A 01 02 00 | 1 | 2 |
| 0x50 | 0A 00 03 00 | 0 | 3 |
| 0x54 | 0A 00 04 00 | 0 | 4 |

The earlier sum 41+82+54+100=277 remains only the arithmetic sum of seed translations with JSON indices 1–4; it is **not** the glyph workload of these four scenario-0 commands. Based on their first parameters, those commands select seed blocks 0,1,0,0 respectively. Do not use 277 as a measured workload for scenario 0.

### Correct next question

For the specific test block index 2, inspect caller-side state around event-state record 5:
- record base G+0x14AC+24*5;
- selected text pointer stored at record+0;
- child-row index consumed from record+0x08;
- packet cursor at record+0x12.

The resolver calls 0x800205A8 on the selected event-record base before storing the text pointer; its implementation remains excluded by the existing user boundary 0x800205A8–0x8002077C. Therefore the selected child ID and cursor initialization for record 5 remain Open. Do not assume it maps to either initial Event120 child allocation (record 0/1) or that its 70-packet ring is fresh/shared until independent evidence is found outside the excluded range.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.


## Confirmed event-state index persistence from command to per-frame parser

The caller-side path for the user's text block index 2 (script 3, command at Resource120+0xAB, bytes 0A 02 05 00) is now traced through the interpreter-state update and back into the per-frame parser updater.

### Opcode handler stores event-state index 5 in interpreter state

Resource-1 opcode-0x0A handler 0x80092F98:
- Calls resolver 0x800942F8 at 0x80093008 with a1=command[+1] (text block index) and a2=sign-extended command[+2] (event-state index).
- After resolver returns, 0x80093018 loads command[+2] into a0.
- 0x80093028 jumps to common interpreter continuation 0x80093CA4.
- 0x80093CA4–0x80093CAC sign-extends a0 and stores it to interpreter state halfword +0x06.
- The same handler advances the command pointer and sets its command-status flag.

For bytes 0A 02 05 00, interpreter state+0x06 therefore becomes **5**.

### Per-frame updater consumes the same event-state index

Resource-1 function 0x80093CE4:
- Loads interpreter state pointer s1=G+0x122C at 0x80093D04.
- Reads state code from interpreter+0x04 at 0x80093D08.
- In the active message-update branch, reads event-state index from interpreter+0x06 (e.g. 0x80093E48 / 0x80093E74).
- Computes 24*index, adds G+0x14AC, and calls base-EXE parser updater 0x800201D4 (normal path call at 0x80093E60; multi-pass path begins at 0x80093EA8).
- For event-state index 5, the parser receives event object pointer G+0x14AC+0x78 (since 24*5=0x78), exactly the record selected by resolver 0x800942F8.

This closes the selection path for the user's block: text pointer is stored in event record 5 at resolver time, event index 5 is saved in interpreter state+0x06, and the periodic updater later parses that same event record.

### Two physical image-upload targets are selected by zero/nonzero event-state value

The resolver at 0x800943C0 calls Resource-1 helper 0x800775CC and passes event-state index as a2 (delay slot 0x800943C4 copies s0 to a2). In 0x800775CC:
- a2 is saved in s3 at 0x800775E0.
- 0x80077654 tests s3 against zero.
- Zero selects image VRAM X=0x388 and CLUT X=0x380.
- Any nonzero value selects image VRAM X=0x39C and CLUT X=0x3A0.

Thus event-state index 5 selects the second physical auxiliary image/CLUT target. This confirms a two-way graphics target selection based on zero vs nonzero, but it **does not** prove that different nonzero event-state records share the same 70-packet child row or packet cursor. The child-row identity still comes from event record+0x08, and the packet cursor from event record+0x12.

### Remaining open packet ownership

For event record 5:
- text pointer: record+0x00 — confirmed stored by 0x800943A4;
- child-row index: record+0x08 — read at 0x800943E0 and passed to 0x80020734;
- glyph packet cursor: record+0x12 — consumed/advanced by 0x800201D4;
- text pen and scroll state are separately stored in the selected child row.

The actual assignment of record5+0x08 and initial value of record5+0x12 still depend on the previously excluded helper 0x800205A8. Do not equate the second image target with a shared child row without independent proof. Keep 0x800205A8–0x8002077C closed.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.


## Exact packet-cursor initialization and wrap; capacity for event record 5 remains unknown

The original PS-X EXE function 0x800201D4 was re-disassembled using the correct file mapping (load VA 0x80010000; file payload begins at 0x800). This section distinguishes event-object packet cursor fields from child-row scroll displacement fields.

### Event object to child row

At 0x800201FC–0x80020214:
- It reads child-row index from event-object+0x08.
- It computes child-row pointer as CTX+0x38+(event+0x08)*0x40.
- It separately reads event-object+0x12 as the current glyph packet cursor.

### First-use sentinel

At 0x80020214–0x80020230:
- If signed event-object+0x12 is -1, it loads child-row+0x02.
- It clears event-object+0x14 and event-object+0x16.
- It writes child-row+0x02 into event-object+0x12.

Thus the first parser invocation after a caller sets event+0x12 to -1 starts at the selected child row's packet base. This does **not** by itself prove who sets the sentinel for record5; the resolver calls excluded helper 0x800205A8 before later parser use.

### Active count and ring cursor advancement

After CP932 parsing returns glyph count in a1:
- 0x800204B0–0x800204D8 adds that count to child-row+0x04 and clamps the active SPRT count to child-row+0x06.
- 0x800204DC–0x80020510 adds the parser glyph count to event-object+0x12.
- It computes the end as child-row+0x02 + child-row+0x06.
- If the incremented event cursor reaches or exceeds that end, it writes child-row+0x02 back to event-object+0x12.

Important field distinction:
- event-object+0x12 = glyph packet cursor;
- child-row+0x02 = first packet index in the allocated range;
- child-row+0x04 = active SPRT count;
- child-row+0x06 = allocated packet capacity;
- child-row+0x12 = vertical scroll displacement consumed by renderer 0x8001E880.

The vertical scroll offset and packet cursor are therefore separate fields in separate objects.

### Capacity boundary for the user's text block index 2

The two initial Event120 child rows created in Resource-1 setup 0x800927B8 are each allocated with requested count 70 at calls 0x80092814 and 0x8009289C. That proves capacity 70 for those two rows.

However, the user's text block index 2 is selected by command 0A 02 05 00, which addresses event-state record 5, not either initial event record 0 or 1. Its resolver path calls 0x800205A8 with event record 5, then reads record5+0x08 as child-row index and passes it to 0x80020734. The prefix's second byte is zero, so the 0x800942F8 callsite supplies a0=60 to 0x80020734. These callees remain within the excluded implementation range 0x800205A8–0x8002077C.

Therefore:
- packet cursor mechanics are confirmed;
- capacity 70 is confirmed only for the two setup-allocated child rows;
- selected child-row index and capacity for event record5 are still **Open**;
- whether record5+0x12 is sentinel-reset at each command/message is also **Open**.

Do not apply the 70-packet arithmetic to the user's record5 text until its child-row identity and child-row+0x06 capacity are proven. This correction supersedes any implication that all Event120 event-state records necessarily share the two initial 70-packet allocations.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.


## Confirmed packet-range alias between auxiliary CTX rows and the Event120 windows

A re-read of the original base EXE and Resource-1 setup reveals that Event120 resets the shared packet allocator cursor while two earlier child rows still belong to the same CTX child array. This creates overlapping packet-index ranges. This section documents the structural alias; the exact visual consequence for the user's block2/event5 is still being correlated.

### Auxiliary rows allocated during CTX initialization

Base EXE helper 0x800193C0 uses the common CTX=G+0x142C:

- First call: a0=4, a1=CTX, jal 0x8001FE88 at 0x800193F0; returned child-row ID is stored at G+0x146C in the delay slot 0x80019400.
- Second call: a0=8, a1=CTX, jal 0x8001FE88 at 0x80019408; returned child-row ID is stored at G+0x146E at 0x80019410.
- Both base-EXE CTX initialization callsites (0x80017940 and 0x800188EC) call 0x800193C0 immediately after initializing the same context at 0x8001942C.

The allocator 0x8001FE88 uses the current halfword CTX+0x16 as the packet-record base. It writes that value to the new child row+0x02 at 0x8001FF14, writes the requested capacity to child+0x06 at 0x8001FF40, then increments CTX+0x16 by the requested count at 0x8001FF20–0x8001FF24. It also allocates a unique 0x40-byte child descriptor and links its row ID into the active list. Thus, for a freshly initialized context with no intervening allocations, the two auxiliary packet ranges are:

- G+0x146C child: packet records [0,4)
- G+0x146E child: packet records [4,12)

### Event120 resets the packet cursor and allocates two 70-record rows

Resource-1 Event120 setup 0x800927B8:
1. Calls 0x80081904 at 0x800927E0. That helper reads child-row ID from G+0x146C and calls 0x80020028 with the static text pointer 0x8007C134 and CTX=G+0x142C. This is a child-row text update, not a row deallocation; the helper contains no direct call to 0x800205E0 and does not reinitialize the child allocator.
2. At 0x80092804, it writes zero to CTX+0x16.
3. At 0x80092814, it calls 0x8001FE88 with capacity 70. Its child row therefore receives packet base 0 and range [0,70).
4. At 0x8009289C, it calls 0x8001FE88 with capacity 70. Its child row receives packet base 70 and range [70,140).

The same CTX+0x38 child-row array, active-list metadata, and CTX+0x34 packet-record array are used throughout. Event120 does not call a full child-array initializer (0x8001E644) between the prior 4/8 allocations and its cursor reset. The caller-visible sequence therefore reuses packet indices [0,12) while the two auxiliary child descriptors still exist in the CTX child array.

### The auxiliary child rows are part of the Event120 update path

- Event120 repeat loop calls 0x800929A0 every iteration, and 0x800929A0 calls 0x800763E0.
- Resource-1 helper 0x800763E0 uses the same CTX=G+0x142C and reads child IDs from G+0x146C and G+0x146E.
- Its active branches call 0x80020028 for those child IDs; the G+0x146C path uses a pointer from the actor/cell text lookup, and the G+0x146E path either uses a resolved dynamic string or the static blank string at 0x8007BFB4.
- The generic wrapper 0x80020028 calls 0x80020050 with the supplied child ID and same CTX. It updates that existing child row; it does not allocate a new child descriptor.
- The renderer refresher 0x8001E880 walks the context's active child-row list and reads each row's packet base/capacity from CTX+0x38. It derives SPRT records from CTX+0x34 using child+0x02 as the base packet index. Therefore rows whose packet ranges overlap refer to the same underlying 0x2C-byte glyph records.

### Proven overlap geometry

After the Event120 cursor reset, the packet address-space map is:

| Child owner | Packet range | Capacity |
|---|---:|---:|
| Auxiliary row G+0x146C | [0,4) | 4 |
| Auxiliary row G+0x146E | [4,12) | 8 |
| Event120 first row | [0,70) | 70 |
| Event120 second row | [70,140) | 70 |

The first Event120 row therefore aliases **all 12 packet records** originally assigned to the two auxiliary rows. This is a confirmed address-space overlap, not just matching child IDs. The child descriptors are unique, but their child+0x02 packet bases are not disjoint.

### Evidence boundary — visual effect not yet assigned

**Confirmed:**
- both auxiliary rows are allocated from the same CTX using capacities 4 and 8;
- Event120 calls the shared allocator twice for capacities70 after resetting CTX+0x16 to zero;
- Event120 does not reinitialize the 32-row child array at this point;
- the auxiliary child IDs are subsequently read by Event120's per-iteration helper 0x800763E0;
- 0x8001E880 refreshes active child rows using their packet bases into the same shared packet-record array.

**Still Open:**
- exact child IDs returned by 0x193C0 in the specific scene (expected 0 and1 only for a fresh CTX with no prior allocations);
- actual nonzero active-glyph counts in the two auxiliary rows during the opening combat message;
- whether the 0x800205A8–0x8002077C state helper indirectly changes those child rows or deactivates them; this helper range remains excluded;
- whether the target block2/event-state record5 uses Event120's first 70-record row or another child row;
- exact child refresh iteration order and which duplicate OT entry wins for the aliased packet addresses in the rendered frame.

**Inferred candidate mechanism:** if the auxiliary rows remain active with nonzero glyph counts, their later refreshes can rewrite XY/OT fields in the same SPRT records used by the first Event120 text row. The two capacities sum to 12 packets, matching the size of the short prefix that has appeared to vanish in earlier captures. This is a strong candidate, not yet a proven explanation of the user's exact block2/event5 visual symptom.

Do not patch this yet. First close the auxiliary-row active counts and the target event5 child ID using evidence outside the excluded helper implementation; then verify the OT refresh order and compare resulting packet addresses/XY coordinates. No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.


## RETRACTED — auxiliary row active-count check (2026-12-18 hypothesis, corrected 2026-12-19)

The following 2026-12-18 claim was wrong: that Event120 leaves four glyph packets active in G+0x146C and that these packets overwrite the first four Event120 records. The address passed by 0x80081904 was calculated incorrectly because the signed ADDIU immediate was treated as unsigned. During Event120 state 50, both auxiliary rows have active count zero. The complete correction and exact instruction/data evidence are recorded in the 2026-12-19 section at the end of this document. Do not use the former four-active-packet or four-packet-overwrite explanation.

## Duplicate packet insertion consistency test — possible OT link cycle if event5 aliases packet base 0

The earlier auxiliary-row overlap was checked one level deeper by disassembling the exact ordering-table insertion helper and tracing the caller's OT-head argument.

### Exact addPrim behavior: 0x80033DA0

The original base EXE routine 0x80033DA0 performs the standard OT-head insertion using low 24-bit packet addresses:

- It reads the current OT head tag at [a0] and the primitive tag at [a1].
- At 0x80033DBC–0x80033DC0 it writes to the primitive tag:
  (primitive_tag & 0xFF000000) | (old_head_tag & 0x00FFFFFF).
  This makes the inserted primitive link to the previous OT head.
- At 0x80033DC4–0x80033DD8 it writes to [a0]:
  (old_head_tag & 0xFF000000) | (a1 & 0x00FFFFFF).
  This makes the primitive the new OT head.

There is no search, de-duplication, or unlink of a primitive that may already be present in the same OT chain.

### 0x8001E880 sends every child row to the same OT head

At entry, 0x8001E880 saves a0 in stack+0x458. For each active child row:
- It derives the selected glyph SPRT address from the shared CTX+0x34 draw-record array using child+0x02 packet base (44-byte record stride) and current double-buffer selector.
- At 0x8001EA44 it calls 0x80033DA0 with a0 reloaded from the same saved stack+0x458 and a1 = selected glyph packet address.
- After all glyphs of that child are inserted, at 0x8001EAF0 it calls 0x80033DA0 again with that same OT head to insert the child's DR_AREA.
- It then advances to the next active child row and retains the same saved OT head pointer.

Therefore all child rows refreshed by a single 0x8001E880 invocation contribute primitives to the same OT bucket, and reusing a packet address across two active child rows is a duplicate insertion into the same ordering table.

### Consequence if the four-packet alias is simultaneously active

Conditionally assume:
1. the user text's event-state record5 resolves to the Event120 first row with packet base 0;
2. that Event120 row has at least four active glyph packets;
3. auxiliary row G+0x146C is still active with its four glyphs and packet base 0;
4. both rows are visited in the same 0x8001E880 refresh (the current allocation/link order puts auxiliary row G+0x146C after the Event120 first row).

The Event120 row first inserts packet pointers P0..P3 into the OT. Later the auxiliary row re-inserts those exact same P0..P3 pointers. Because 0x80033DA0 simply overwrites each packet's low-24-bit next-link with the current head while the earlier chain still contains the same packet address, re-insertion creates a linked-list cycle.

A minimal tag simulation using the helper's exact low-24-bit update rule reproduces the cycle immediately on re-inserting P0: the chain becomes P0 → current_head → … → P0. The later P1–P3 insertions prepend further nodes to the same cyclic chain. The child's DR_AREA is also added afterwards through the same insertion helper.

### Why this is a consistency check, not yet the user's proven failure

A cyclic PS1 OT linked list would be more severe than a few missing letters; when submitted to the GPU linked-list DMA path it could prevent normal list termination. The user's observation is that the game continues to render and scroll, so the four-packet alias hypothesis cannot be accepted as the complete explanation unless at least one of the conditions above is false or the actual backend has a cycle-handling boundary not yet documented.

The following remain open and must be resolved before assigning the visible-row symptom:
- actual event-state record5 child-row ID and its packet base/capacity;
- whether aux row G+0x146C remains in the active child list in the exact script3/event5 state, or whether another permitted state transition makes it inactive;
- whether a later OT rebuild/reset removes the earlier packet references before the overlapping row is inserted;
- actual DMA/backend traversal behavior when a duplicate packet address is reinserted.

Important correction: do not report the auxiliary overlap as a confirmed visible-row erasure. The address-range alias and active count4 are confirmed; the screen-space overwrite is inferred; the same-bucket duplicate insertion makes a cyclic OT a further conditional consequence that currently conflicts with the non-frozen user observation. This conflict is an explicit test criterion.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Major correction — command arguments, actual block2 event record, and auxiliary packet ranges (2026-12-18)

A re-read of the original Resource-1 opcode dispatcher, the original Resource120 bytes, and the base-EXE allocator disproves the preceding “record5 / four-packet alias” interpretation. This section supersedes those earlier statements; they remain in history only as retracted hypotheses.

### Opcode 0x0A arguments are read after the opcode byte

Resource-1 interpreter 0x80092E5C reads the opcode at the current script pointer, increments the pointer by one at 0x80092EA4, stores the advanced pointer at interpreter state+0x122C, then dispatches through the handler table at 0x8006C46C. Therefore the handler's current pointer references argument byte 0, not the opcode.

Opcode-0x0A handler 0x80092F98 reads:
- argument byte 0 at 0x80092FA0: actor selector;
- argument byte 1 at 0x80093000: Resource120 text-block index;
- signed argument byte 2 at 0x80093004: event-state index;
- resolver call 0x80093008 → 0x800942F8 passes actor selector in a0, block index in a1, event-state index in a2.

The event-state index is then copied from command byte 2 to interpreter state+0x06 through common continuation 0x80093CA4–0x80093CAC.

### Actual scenario commands from the original Resource120

Resource120's script-0 pointer is the BE16 word at file offset 0x04 (= 0x20). Its text-block offset table base is BE16 at file offset 0x02 (= 0x00E6). Text-block index 2 has relative offset 0x00BC and resolves to resource pointer 0x01A2, whose prefix is 00 00 01 and whose text is the Japanese message 帝国兵２… used for the user's translation.

The command at scenario-0 resource offset 0x4C is:

    0A 01 02 00

Its correct interpretation is:

| Field | Value | Meaning |
|---|---:|---|
| Opcode | 0x0A | resolve/display a text block |
| argument 0 | 1 | actor selector 1 |
| argument 1 | 2 | text-block index 2 |
| argument 2 | 0 | event-state record 0 |

Scenario-0 commands at offsets 0x48, 0x4C, 0x50, 0x54 are respectively 0A 00 01 00, 0A 01 02 00, 0A 00 03 00, 0A 00 04 00. All four use event-state index 0, not indices 1–4.

The command at scenario-3 resource offset 0xAB is 0A 02 05 00; its interpretation is actor selector 2, text-block index 5, event-state index 0. It is not the command for block index 2 and does not select event-state record 5.

**Retract:** every preceding statement identifying the user's block2 message as scenario-3 command 0A 02 05 00, event record 5, is wrong. The correct selection is scenario-0 command 0A 01 02 00, event record 0.

### Event-state record 0 and its initial Event120 child allocation

Event120 setup 0x800927B8 first calls helper 0x80081904 at 0x800927E0, then resets CTX packet-allocation cursor at 0x80092804:

- 0x80092804: CTX+0x16 := 0.
- 0x80092814: calls 0x8001FE88 with capacity 70 and CTX; return value is stored at event-state record0+0x08 at 0x80092820. Its packet-record base is zero because CTX+0x16 was reset immediately beforehand.
- 0x8009289C: allocates the second Event120 child row with capacity 70. Its packet-record base is 70, following the first allocation.
- The first event-state record is G+0x14AC; the opcode-0x0A resolver uses G + 0x14AC + 24*event_index. For the actual block2 command event_index is zero, so it selects exactly record0.

At this 2026-12-18 checkpoint the helper body had not yet been inspected. This was an Open item at that time and is superseded by the direct disassembly recorded in the 2026-12-19 correction below: 0x800205A8 preserves record0+0x08, clears the selected child active count and Y translation, restores its saved geometry fields, and writes -1 to event+0x12.

### Critical distinction: auxiliary rows occupy packet indices 250–261, not 0–11

The alleged four-/twelve-packet overlap arose from confusing child-row IDs with the packet-record base stored inside each child row. A fresh disassembly of base-EXE helper 0x800193C0 and allocator 0x8001FE88 resolves this.

The two auxiliary rows are created by 0x800193C0 after CTX initialization:

- 0x800193D4 loads literal 250 into v0.
- 0x800193F0 calls 0x8001FE88 with a0=4, a1=CTX; its delay slot 0x800193F4 stores v0=250 to CTX+0x16 **before the allocator executes**.
- Allocator 0x8001FE88 copies CTX+0x16 to the new child row+0x02 at 0x8001FF14 and advances CTX+0x16 by capacity at 0x8001FF24. Thus auxiliary child row stored in G+0x146C has packet range **[250,254)**.
- The second allocation at 0x80019408 uses a0=8 with CTX+0x16=254; the row ID is stored at G+0x146E at 0x80019410. Its packet range is **[254,262)**.
- Event120 setup later resets CTX+0x16 to zero at 0x80092804, then allocates its rows at packet ranges **[0,70)** and **[70,140)**. Resetting the allocator cursor does not rewrite the already-created auxiliary child rows' stored packet bases.

CTX+0x08 is initialized to 288 at 0x80019448; the draw-record array is allocated for 288 records, each 44 bytes. Therefore auxiliary packet indices 250–261 are within the shared draw-record allocation and are distinct from Event120's ranges 0–139.

G+0x146C and G+0x146E hold child-row IDs (indices into the CTX+0x38 child descriptors); they are **not** packet-record base indices. The packet-record base is child-row+0x02. This distinction is essential when following 0x8001E880 into CTX+0x34.

### Retraction of the auxiliary-row packet overwrite and OT-cycle candidates

**Further correction 2026-12-19:** the four-glyph bytes at 0x8007C134 are not the pointer passed by Event120 setup to G+0x146C. The actual effective pointer in 0x80081904 is 0x8006C134 because ADDIU sign-extends 0xC134; its first byte is 0x00. The parser therefore returns zero and the wrapper stores active count 0. During state 50 the per-iteration update of G+0x146C is skipped, while G+0x146E receives the NUL string at effective address 0x8006BFB4 and also remains at active count 0. The packet-base correction below remains valid: the allocated ranges are [250,254) and [254,262), disjoint from Event120's [0,140). Neither auxiliary row submits active glyph packets during this Event120 instance.

Although 0x8001E880 may refresh the auxiliary child after Event120's rows, it addresses separate draw-record memory. Its later refresh cannot rewrite XY fields in Event120 packet records 0–3 or 0–11 through this alleged alias.

The generic OT insertion helper 0x80033DA0 does not de-duplicate a packet if the same packet address is inserted twice. A duplicate insertion into the same OT can create a link cycle under the exact low-24-bit tag operation. However, this only matters if the exact same packet address is reused. The corrected packet ranges above do not overlap, so the proposed duplicate-insertion cycle between auxiliary row G+0x146C and Event120 row0 does **not** arise from this allocation path.

**Retract:** the previous “four-packet auxiliary row overwrite”, “first 12 packet indices alias”, and conditional OT-cycle explanation based on auxiliary packet base 0 are false. They came from overlooking the CTX+0x16=250 delay-slot store at 0x800193F4. No auxiliary-row alias with Event120's first 70 packet records has been demonstrated.

### Corrected remaining packet question

The actual block2 command uses event-state record0, whose first setup allocation is 70 records at packet base0. The four-line Russian text has 81 glyph-producing characters in the user's test variant, so **if** record0+0x08 still selects that 70-record child and the packet cursor starts at its base for this text, 11 later glyphs will reuse packet records 0–10. This remains a strong, testable packet-ring candidate, but it is conditional on two unclosed fields:

1. whether resolver helper 0x800205A8 preserves/reassigns record0+0x08 after block2 selection;
2. whether it sets event record0+0x12=-1 (or otherwise resets the packet cursor) before the new message.

At this 2026-12-18 checkpoint the 0x800205A8–0x8002077C range remained closed. The 2026-12-19 audit has since inspected only the directly relevant functions 0x800205A8 and 0x80020734; it does not imply that the rest of the range has been audited.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.


## Independent verification of renderer packet-index visited bitmap

The newest correction that places auxiliary packet rows at [250,254) and [254,262) removes the previously alleged overlap with Event120 [0,70)/[70,140). Independently, the renderer also contains a first-writer packet-index guard. This was re-disassembled from the original base EXE (payload file offset = VA - 0x80010000 + 0x800).

### Per-call bitmap

At 0x8001E8E8–0x8001E8F8, function 0x8001E880 clears 256 bytes at stack offsets +0x18 through +0x414. The active child-row traversal then computes a bitmap address for each packet index:

- packet base = child+0x02;
- active glyph count = child+0x04;
- bitmap pointer = sp+0x18+packet_base+local_glyph_index.

At 0x8001E9B4, it loads the bitmap byte. If nonzero, branch 0x8001E9BC skips the current packet before writing the selected SPRT coordinates at 0x8001E9E8/0x8001E9F8 and before addPrim at 0x8001EA44. If zero, it updates/links the packet, then sets the bitmap byte to 1 at 0x8001EA50–0x8001EA58.

This is a first-writer-wins guard by draw-record index across all child rows processed by the same 0x8001E880 call.

### Relationship to the corrected packet layout

Current corrected address-space allocation:
- auxiliary row G+0x146C: packet base250, capacity4;
- auxiliary row G+0x146E: packet base254, capacity8;
- Event120 row0: packet base0, capacity70;
- Event120 row1: packet base70, capacity70.

Therefore the auxiliary rows do not collide with Event120 packet indices in the first place. The visited bitmap is still relevant as a general invariant: even when two unrelated child rows intentionally reference the same packet index, the earlier active-list row owns the packet's coordinates and OT insertion for that refresh; later duplicates are skipped. It does not make disjoint packet ranges overlap or create a screen-space overwrite.

### Traversal order for the corrected Event120 setup

0x8001FE88 appends each child ID into the active-list records in allocation order. 0x8001E880 walks the 32 active-list outer slots from index31 down to0. On a fresh CTX with the two aux rows allocated first and Event120 rows allocated next, the visited order among these four is Event120 row1, Event120 row0, auxiliary row G+0x146E, auxiliary row G+0x146C.

Because the packet bases are now disjoint, all their active packets are eligible on first encounter. The previous conditional OT cycle based on duplicated addresses does not apply to this allocation map.

### Corrected scope

- **Confirmed:** 256-byte visited bitmap; per-index test before packet XY writes/addPrim; mark immediately after first insertion.
- **Confirmed:** auxiliary packet bases250/254; Event120 packet bases0/70. No packet-address overlap exists in this path.
- **Retracted:** the previous inferred auxiliary-row overwrite of Event120 packet indices0–3 and 4–11, and the OT-cycle conclusion based on those alleged duplicates.
- **Still Open:** Event120 record0's event+0x12 cursor state on each text command; effect of resolver helper 0x800205A8 remains excluded; separate packet/ring behaviour for text block2 still needs exact per-message state reconstruction.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Correction — 0x8001E880 visited-index map is 1024 bytes, not 256 bytes

The preceding packet-index guard analysis counted the loop iterations correctly (256) but described the cleared storage as a 256-byte bitmap. The MIPS loop performs word stores, not byte stores.

- 0x8001E8E8 sets the destination to sp+0x414.
- 0x8001E8EC stores a zero word at the current destination.
- 0x8001E8F0 decrements the loop counter, initialized to 255.
- 0x8001E8F4 branches while the decremented counter is nonnegative.
- Delay slot 0x8001E8F8 subtracts 4 from the destination each iteration.

This performs 256 word stores over the half-open stack range [sp+0x18, sp+0x418), exactly 0x400 = **1024 bytes**. The bitmap is then addressed bytewise: 0x8001E9B4 reads from sp+0x18+packet_index, and 0x8001EA58 writes byte 1 at that address after the first packet insertion.

The draw-record pool has 288 packet indices (CTX+0x08=288). The highest valid packet index, 287, accesses sp+0x18+287 = sp+0x137, safely inside the 1024-byte cleared region. The saved renderer data begins at stack+0x418 and is not overlapped by this map.

**Retract:** descriptions of this as a 256-byte visited bitmap. Correct description: 256 zeroed words / a 1024-byte byte-addressed visited map. Its semantics remain first-writer-wins per packet index within one 0x8001E880 refresh. This guard suppresses duplicate packet-address insertion; it does not change the separate 70-record event ring, whose cursor wraps across frames as text glyphs are produced.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Event-script command gating — the four scenario-0 text blocks are serialized on event-state 0

This closes the scheduling question for the four consecutive 0x0A commands, without opening the excluded helper implementation.

### Interpreter consumes one command then clears its ready flag

Resource-1 event interpreter 0x80092E5C:
- At 0x80092E84–0x80092E90 it checks bit0 of interpreter state+0x08. If clear, it returns through 0x80093CC0 without reading another command byte.
- If set, it reads the opcode at interpreter+[0x122C], advances the command pointer by one at 0x80092EA4, stores the advanced pointer, and dispatches the opcode.
- For opcode 0x0A, handler 0x80092F98 invokes resolver 0x800942F8 and then common continuation 0x80093CA4 with argument byte2 (event-state index).
- Common tail 0x80093CB0–0x80093CBC clears bit0 of interpreter state+0x08 (flags &= ~1) before returning. Therefore the next scenario opcode is not consumed until another path sets the ready bit again.

### Event text updater re-arms the interpreter only when the current block ends

Event120 loop order in Resource-1 0x800926C8:
1. 0x800929A0 → base render wrapper 0x80019CE8;
2. state/scene update helpers;
3. command interpreter 0x80092E5C;
4. if the command interpreter did not return terminal status, base helper 0x80019DAC;
5. text updater 0x80093CE4;
6. actor updater 0x80076AFC;
7. panel/packet builder 0x800929C8;
8. repeat.

For opcode-0x0A's message state (interpreter state+0x04 = 3), 0x80093CE4 calls 0x800201D4 on the selected event record. While the parser returns a nonterminal result, the path exits through 0x800941D0 without re-arming interpreter-ready bit0. When parser returns -1 (terminator/completion), the state-3 completion branch proceeds through the flag/transition logic and reaches the common tail 0x800941CC, which sets bit0 of interpreter state+0x08. This allows the next scenario opcode to be consumed on a subsequent loop iteration.

The 0x80093CE4 path can perform up to four 0x800201D4 calls in its global-flag-0x40 multi-pass branch, but this does not change the command-serialization rule: the next opcode stays gated until the active message updater signals completion.

### Consequence for scenario-0 text records

The four consecutive scenario-0 text commands at Resource120 offsets 0x48/0x4C/0x50/0x54 all pass event-state index0. They therefore reuse the same event-state record G+0x14AC, but they do so sequentially: command N+1 is not dispatched until command N's text updater returns completion and re-arms interpreter flag bit0.

At each opcode-0x0A dispatch, resolver 0x800942F8 calls 0x800205A8 with the selected event-record pointer before storing the new text pointer at record+0. Thus the same lifecycle helper is re-entered between each pair of serialized messages.

### What remains unknown (do not infer the hidden helper)

- Event record0+0x08 is initially assigned the first 70-capacity child row during Event120 setup at 0x80092820. The resolver later invokes 0x800205A8 on record0 before the updater reads record0+0x08.
- Event record0+0x12 is the packet cursor. 0x800201D4 uses -1 as the first-use sentinel and initializes from child+0x02 only when it sees that sentinel.
- No allowed caller-side instruction after 0x800205A8 writes record0+0x08 or record0+0x12 before the next updater reads them. The only possible direct writer in the currently scoped call path remains inside 0x800205A8–0x8002077C, which is intentionally excluded.
- Therefore, the facts that messages reuse the same event record sequentially and that each resolver re-enters the helper are Confirmed. Whether that helper preserves the same child row and resets the cursor to -1 per message remains Open.

### Reverse-engineering implication

The conditional 70-packet timeline remains valid within one message if the post-resolver state is child row [0,70) with cursor at its base. The four messages are serialized; their glyph workloads must not simply be summed as one 4-message packet string. Whether cursor state is reset between messages is not established by caller order alone.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Ring-overwrite proof refined — cursor reset is not required for within-message prefix replacement

The 70-record overwrite arithmetic was checked against the actual cursor update, rather than assuming a reset to packet base before every text block.

### Cursor invariant after the first parser invocation

In base EXE 0x800201D4:
- If event+0x12 equals -1, the first-use branch initializes it from child+0x02 (0x80020214–0x80020230).
- After parsing, the cursor advances by parser glyph count (0x800204DC–0x800204E8).
- It is compared against child+0x02+child+0x06 (0x800204EC–0x80020504).
- If it reaches or exceeds the end, it is set back to child+0x02 (0x80020508–0x80020510).

Thus, after the first successful parser update, the cursor is kept inside the selected child's packet interval. If a new message starts with a valid in-range cursor inherited from the preceding message, it still traverses all 70 packet indices exactly once before returning to that same start index.

### Consequence independent of the message-start cursor

For any selected child with base B and capacity70, and any starting cursor C in [B,B+70):
- glyphs 1–70 of the current text visit C,C+1,...,B+69,B,...,C-1 in cyclic order;
- glyph71 reuses C, which was assigned to glyph1 of the current text;
- glyphs71–81 replace the packet records that held glyphs1–11;
- glyphs71–82 replace the packet records that held glyphs1–12.

Therefore the prefix-overwrite prediction for an 81-/82-glyph message does **not** depend on proving that event+0x12 is reset to -1 for each message. Resetting to -1 only chooses C=B; preserving the prior in-range cursor rotates the absolute packet indices but produces the same within-message first-11/first-12 overwrite.

### Exact remaining condition

The decisive unresolved state is the child row selected by event record0+0x08 **after** resolver 0x800942F8 calls 0x800205A8. Event120 setup initially assigns record0 a child row with base0/capacity70 at 0x80092820. No permitted caller-side store after the resolver call is seen before parser 0x800201D4 reads record0+0x08. If the hidden helper preserves that row association, the 81-glyph four-line test necessarily cycles and replaces its first11 packet records regardless of the initial in-range cursor value.

The initial cursor sentinel remains worth tracing because it affects the first packet index and pen/scroll reset (event+0x14/+0x16), but it is no longer a prerequisite for the 70-record overwrite arithmetic.

### Explicit evidence boundary

The implementation 0x800205A8–0x8002077C remains excluded. This checkpoint does not infer that it preserves record0+0x08. It only narrows the condition: the child-row identity/capacity after the resolver is the single essential unknown for the ring explanation; event+0x12 reset-to-base is not.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Bounded writer census for Event120 record0 child ID and packet cursor

A new aligned MIPS store census was run over the original PS-X EXE (payload VA 0x80010000, file payload offset0x800) and original Resource-1 (runtime base0x8006BDB8). The user-excluded helper implementation range 0x800205A8–0x8002077C was omitted from the census output and not disassembled.

### Event record +0x08 child-row ID

In the Event120 setup path:
- 0x80092820 is the visible store of the child-row ID returned by allocator 0x8001FE88 into event record0+0x08.
- 0x800928AC is the corresponding visible store into event record1+0x08.
- Resolver 0x800942F8 later calls 0x800205A8 with the selected event-record base; after that call, it reads event record+0x08 at 0x800943E0 and passes the value to 0x80020734.
- No other direct-immediate Resource-1 store to event record0+0x08 was identified in the allowed Event120 call path. The base EXE contains many unrelated SH +0x08 instructions; their pointer provenance does not make them Event120 event-record writes. The generic allocator's store at 0x8001FECC is child-row+0x08, not event-record+0x08.

### Event record +0x12 packet cursor

The only confirmed direct stores through the selected event-record pointer in base EXE function 0x800201D4 are:
- 0x80020230: first-use initialization from selected child-row+0x02, taken only when event+0x12 == -1;
- 0x800204E8: advance by glyph count returned from CP932 parser;
- 0x80020510: wrap to child-row+0x02 when the advanced cursor reaches/exceeds child-row+0x02+child-row+0x06.

Other nearby +0x12 stores in the same function have different bases:
- 0x8002029C writes selected child-row+0x12 (vertical scroll displacement), not event+0x12;
- 0x8001FED8 initializes child-row+0x12 to zero, not event+0x12.

The aligned Resource-1 census found no direct-immediate store to event record0+0x12 in the allowed Event120 code paths. Other +0x12 stores in Resource-1 resolve to unrelated object/graphics records.

### What the census proves and what it cannot prove

**Confirmed within the inspected callers and parser:** setup writes event record0+0x08 once at 0x80092820; parser later reads that field after the resolver helper call. The parser owns normal cursor advancement/wrap and sentinel initialization.

**Open:** resolver 0x800942F8 re-enters 0x800205A8 before its read of record+0x08. That excluded function could reassign the child ID, set event+0x12 to -1, or leave these fields unchanged. The direct-store census cannot inspect or infer those hidden side effects. Keep this explicit uncertainty; do not report the row/capacity after the resolver as fully proven.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Translation encoder re-run from the actual Library ZIP — byte-accurate glyph-token counts

To avoid relying on the current Git tool, the two test strings were re-encoded using a temporary copy of the exact Japanese text tool from the authoritative Library archive EsVb_RU_FULL_BUILD_KIT_ID120_SEED_IMPORT_FIXED.zip:

- extracted tools/japanese/patch_ascii_compat.py (11,843 bytes) and its archived tools/japanese/jp_text_tool.py (50,493 bytes) to a temporary directory;
- ran the archived patch_ascii_compat.py against that temporary copy;
- imported the resulting archived jp_text_tool.py and called its own encode_game_text(text, "cp932");
- temporary files were outside the reference ZIP and outside the Git working tree; no kit/source file was changed.

Exact results:

| Test | Unicode length | CRLF pairs | Glyph-producing tokens | Encoded bytes |
|---|---:|---:|---:|---:|
| User's four-line text | 87 | 3 | **81** | **167** |
| Library ZIP three-line seed | 86 | 2 | **82** | **167** |

The four-line byte stream tokenizes as 80 CP932 double-byte glyphs plus the single-byte ASCII digit 2, and six CR/LF control bytes. The older seed tokenizes as 81 double-byte glyphs plus the ASCII digit and four CR/LF control bytes. The 22 custom punctuation characters (including ordinary space, colon, comma, and hyphen) are encoded by the ZIP's patcher as 0x84 0x9F..0xB4 marker pairs. In this exact text, each marker/custom CP932 pair is consumed as a two-byte character by the normalizer/parser; spaces are therefore glyph-producing packets, not pen-only ASCII spaces.

This independently confirms the 81/82 packet counts used in the conditional ring arithmetic against the actual reference-kit encoder. It does not resolve the post-resolver child-row identity: event record0+0x08 is still read only after the excluded 0x800205A8 call. The capacity70 overwrite conclusion remains conditional on that selected row retaining capacity70.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Renderer/clip cross-check — glyph Y scrolls, per-child DR_AREA does not

Base-EXE function 0x8001E880 was re-disassembled from the original executable (load VA0x80010000, file payload offset0x800) to distinguish the glyph displacement from the clip rectangle.

### Per-glyph displacement

For the selected child descriptor:
- 0x8001E960 reads child+0x02 (packet-record base).
- 0x8001E964 reads child+0x04 (active packet count).
- 0x8001E968 reads child+0x10 (X displacement).
- 0x8001E970 reads child+0x12 (Y displacement).
- 0x8001E9E4–0x8001E9F8 adds those X/Y values to the local XY stored in each selected packet copy. In particular, Y is written to the selected SPRT copy at 0x8001E9F8 from child+0x12 + localY.

Thus the 2px×8 scroll changes every active glyph's screen-space Y while keeping its packet-local position and packet index unchanged.

### Per-child DR_AREA is constructed separately

- 0x8001EAA8–0x8001EAB4 copies the child's rectangle fields beginning at child+0x18/+0x1C into a local DR_AREA packet.
- 0x8001EAB8–0x8001EACC applies only the double-buffer page offset (adds 0xF0 to DR_AREA Y when the selected page index is zero).
- 0x8001EAE4 calls 0x80031E60 to build GP0 E3/E4 from that rectangle; 0x8001EAF0 inserts it into the OT.
- No child+0x12 scroll displacement is added to the DR_AREA rectangle in this sequence.

**Confirmed:** glyph SPRTs move vertically by child+0x12; the child DR_AREA clip rectangle is independently sourced from child+0x18/+0x1C and remains fixed during that scroll. The clip itself is not scrolled along with the text.

### Relation to the reported visible-row erasure

Event120 setup passes rectangle-like arguments to 0x8002077C:
- slot0: (x=0, y=19, width=320, height=221), child row ID and CTX;
- slot1: (x=0, y=180, width=320, height=60), child row ID and CTX.

The implementation 0x8002077C remains in the explicitly excluded range, so the exact write destination/semantics of these values is not independently confirmed here. If these arguments establish the child DR_AREA top edge as indicated, then one scroll cycle moves the speaker baseline 19→3 under a stationary top clip at 19; the next dialogue row moves 35→19 and becomes the upper visible row.

For the user's 81-glyph four-line test, assuming a 70-packet row:
- speaker row ordinals 0–18;
- dialogue row 2 ordinals 19–40;
- dialogue row 3 ordinals 41–54;
- final row ordinals 55–80.

The 70-ring's last 11 glyphs reuse packet ordinals 0–10 (the start of the speaker row), independent of the ring's in-range starting cursor. It does **not** reuse packet ordinals19–40, which correspond to the next dialogue row. Therefore:

- **Confirmed conditional effect:** ring overflow replaces the first 11 glyph packets of the combined speaker+dialogue string.
- **Not explained by that ring arithmetic alone:** if the speaker row is already outside the stationary top clip and the user still sees the leading glyphs disappear from the next visible dialogue row (ordinals19–40), this is a separate effect or the assumed post-resolver child/packet mapping is wrong.

This prevents conflating the exact 70-ring prefix overwrite with the user's more specific “upper still-visible dialogue row” symptom. The latter remains Open and is the next renderer target.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.


## Original MIPS CP932 parser independently confirms the 81-glyph four-line workload

The archive-kit encoder count was independently checked against the original base-EXE parser, so the 81 count is not only a Unicode or tool-level count.

### Exact archived-encoder byte stream

Using the exact `jp_text_tool.py` and `patch_ascii_compat.py` extracted from the authoritative Library ZIP (patched only in a temporary directory), `encode_game_text(text, "cp932")` produces:

| Test | Encoded bytes | CP932 pairs | Single-byte glyphs | CR | LF | Glyph total |
|---|---:|---:|---:|---:|---:|---:|
| User four-line test | 167 | 80 | 1 (ASCII `2`) | 3 | 3 | **81** |
| ZIP three-line seed | 167 | 81 | 1 (ASCII `2`) | 2 | 2 | **82** |

Four-line line distribution is 19 / 22 / 14 / 26 glyph-producing characters:

1. `Имперский солдат 2:` — 19;
2. `Похоже, в этой деревне` — 22;
3. `из Нейро-мехов` — 14;
4. `есть только эти две машины` — 26.

The 80 CP932 pairs include the ZIP patcher's custom `0x84 xx` markers for spaces and punctuation. The only single-byte glyph in the stream is ASCII digit `0x32`. The stream contains six line-control bytes (three CR/LF pairs) and no literal ASCII space byte `0x20`.

### Original parser routes that produce the packets

Base EXE function `0x8001F1CC` was disassembled from the original `SLPS_014.65` (payload VA `0x80010000`, file payload offset `0x800`):

- CP932 double-byte path: lead-byte dispatch at `0x8001F22C–0x8001F250`; the normal two-byte branch reaches `0x8001F290–0x8001F298`, which calls glyph generator `0x8001EDF4). For the user's `0x84 xx` marker pairs, the special `0x81 0x40` branch is not taken, so they use this glyph-generating path.
- ASCII digit path: single-byte lookup normalization at `0x8001F2A4–0x8001F2E4`, followed by the glyph-generator call at `0x8001F300`. This confirms digit `2` also consumes a glyph packet.
- Literal ASCII space `0x20`: the distinct branch at `0x8001F368–0x8001F380` calls pen-wrap/advance helper `0x8001FE3C` and does not call `0x8001EDF4`.
- LF `0x0A`: branch at `0x8001F34C–0x8001F364` resets X and advances Y by `CTX+0x28`; it does not call `0x8001EDF4`.
- CR `0x0D`: goes through the non-glyph control/ignore path and does not call `0x8001EDF4`.

Therefore, for the four-line encoded stream, the original game parser issues exactly **81 glyph-generator calls**: 80 from CP932 pairs and one from ASCII digit `2`. The 6 CR/LF controls are not glyph packets. This confirms the line-by-line 19/22/14/26 packet ordinals used in the renderer analysis.

### Ring and visible-row implication — keep the two conclusions separate

If the selected post-resolver child still has capacity70, the 81st-glyph workload crosses the ring by 11 records. Those 11 later glyphs reuse current-message packet ordinals 0–10 (the speaker/name prefix). The next dialogue row is ordinals 19–40, so the ring-wrap arithmetic does not itself overwrite that row's packet records.

The current user's more specific observation — loss of glyphs at the beginning of the first still-visible dialogue row after the speaker row moves out of view — therefore remains **unexplained by the 70-ring arithmetic alone**. Continue examining the per-glyph screen coordinates, fixed DR_AREA clip, selected child identity and any separate text/actor layer sharing the same visible region. Do not silently relabel the speaker-prefix ring overwrite as the full root cause.

**Evidence boundary:** exact encoder output and original parser branches are confirmed statically. Child-row identity/capacity after resolver helper `0x800205A8` remains conditional under the standing excluded-range boundary. No emulator capture, patch, or game-file modification is claimed.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.


## Critical correction — descriptor addresses use sign-extended ADDIU, and the tables are in the EXE

A complete pointer-arithmetic audit corrected the actor-text constructor descriptors recorded in the earlier checkpoint. The low immediate in MIPS `ADDIU` is **sign-extended**, not treated as an unsigned 16-bit value.

### Correct effective addresses

Each callsite uses `LUI reg,0x8006` followed by `ADDIU reg,reg,0x9CC0` (or related low halfword). Since `0x9CC0` as a signed 16-bit immediate is `-0x6340`, the result is `0x80060000 - 0x6340 = 0x80059CC0`, not `0x80069CC0`.

Corrected addresses and PS-X EXE file offsets (load VA `0x80010000`, file payload offset `0x800`):

| Earlier incorrect label | Correct effective address | EXE file offset | Producer/caller |
|---|---:|---:|---|
| `0x80069CC0` | `0x80059CC0` | `0x4A4C0` | `0x8001AFAC` delay slot: `LUI a0,0x8006; ADDIU a0,a0,0x9CC0` |
| `0x80069CAC` | `0x80059CAC` | `0x4A4AC` | `0x8001DBFC` delay slot |
| `0x80069D10` | `0x80059D10` | `0x4A510` | `0x8001E408` computes descriptor base |
| `0x80069D24` | `0x80059D24` | `0x4A524` | second descriptor is base+`0x14` at `0x8001E418` |

**Retraction:** all earlier references to actor descriptor memory at `0x80069CC0/0x80069CAC/0x80069D10/0x80069D24` are wrong by `+0x10000`. The descriptors are in the original executable image and their exact contents can be read directly. The prior uncertainty about these structures being outside the EXE is withdrawn.

### Descriptor 0 — six main menu entries

At `0x80059CC0` the original EXE contains:

| Field | Value |
|---|---:|
| +0x00 | 126 |
| +0x02 | 85 |
| +0x04 | 68 |
| +0x06 | 86 |
| +0x08 (actor-record index) | 0 |
| +0x0A (text entry count) | 6 |
| +0x0C (pointer table) | `0x80059C74` |
| +0x10 (root child capacity) | 0 |

The six pointer-table entries resolve to base-EXE strings:

| Pointer | CP932 text | Glyph count returned/expected by string counter |
|---:|---|---:|
| `0x8001110C` | `部隊表` | 3 |
| `0x80011100` | `全体ﾏｯﾌﾟ` | 5 |
| `0x800110F8` | `ﾀｰﾝﾘｽﾄ` | 6 |
| `0x800110EC` | `作戦内容` | 4 |
| `0x800110E4` | `ｼｽﾃﾑ` | 4 |
| `0x800110DC` | `ｾｰブ` | 3 |

The child allocations therefore reserve a combined 25 glyph packets for these six menu labels, in addition to the zero-capacity root descriptor row. This is a main navigation/menu descriptor, not a Resource120 speaker/dialogue string.

### Descriptor 1 — unit command menu, populated per unit

Base descriptor `0x80059CAC` is a mutable template. Function `0x8001DA80–0x8001DBF0` selects its text-pointer table and count based on the selected unit and a status byte at `unit+0x41`; immediately before constructor call `0x8001DBF8`, it passes `a0=0x80059CAC`.

The candidate text tables in the EXE contain these command labels:

- `0x8005A858`: `移動 / 攻撃 / 特技 / 情報 / 待機` (5 entries).
- `0x8005A86C`: `移動 / 特技 / 情報 / 待機` (4 entries).
- `0x8005A87C`: `情報 / 待機` (2 entries).
- `0x8005A884`: `移動 / 攻撃 / 情報 / 待機` (4 entries).
- `0x8005A894`: `移動 / 情報 / 待機` (3 entries).
- `0x8005A8A0`: `攻撃 / 特技 / 情報 / 待機` (4 entries).
- `0x8005A8B0`: `特技 / 情報 / 待機` (3 entries).
- `0x8005A8BC`: `攻撃 / 情報 / 待機` (3 entries).

This identifies the descriptor as a unit-command menu. The exact branch-to-table selector can be reconstructed from the caller-side field writes; its runtime activation for the user's Resource120 scene remains Open.

### Descriptor 2/3 — save confirmation prompt and choices

- `0x80059D10`: actor index 1, one text entry, pointer table `0x80059CA0`, root capacity `0x19` (25). Its single string pointer `0x80011144` resolves to `本当にセーブしますか？` (“Save for real?”).
- `0x80059D24`: actor index 2, two text entries, pointer table `0x80059CA4`, root capacity 3. Its strings are `はい` (“Yes”, 2 glyphs) at `0x80011164` and `いいえ` (“No”, 3 glyphs) at `0x8001115C`.
- Both descriptors are installed by callback `0x8001E3E4` at `0x8001E40C/0x8001E414`; this is the save-confirmation menu path, not the Event120 dialogue resolver.

### Updated implication for Event120

The shared actor-text updater `0x80076AFC` can indeed parse menu/command labels into the same CTX child system when their actor records are state 1. However, the concrete descriptors now identified are main navigation, unit command, and save-confirmation UI. They are **not** the speaker/dialogue block. Their presence does not by itself prove they are active during the user's opening Resource120 scene or that their screen rectangles overlap the dialogue clip.

The next reverse step is to trace the state-1/state-2/state-3 lifecycle and teardown of these UI records around Event120 entry, and map their stored rectangle/position fields to actual child DR_AREA packets. Do not infer visual overlap from shared CTX alone. The user's leading-glyph loss in the first still-visible dialogue row remains Open.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Caller-side lifecycle of Event120 event records — 0x800205A8 call pattern and child-row reconfiguration

This checkpoint traces every relevant Resource-1 caller of the excluded helper 0x800205A8 without inspecting its body or any instruction in 0x800205A8–0x8002077C. The repeated call pattern is now bounded from setup, block resolution, and Event120 teardown.

### 1. Initial Event120 setup: one lifecycle call per event record

Resource-1 setup function 0x800927B8:

**Record 0:**
- Event context is CTX=G+0x142C; event record pointer is G+0x14AC (register s6).
- Allocates a 70-packet child row via 0x8001FE88 at 0x80092814; stores CTX pointer to event+4 in the JAL delay slot and stores returned child-row ID to event+8 at 0x80092820.
- Sets event+0x0C=66, +0x0E=2, +0x10=8; computes event+0x0A from 2 - u16[0x800665A0].
- Calls 0x800205A8(a0=event-record-0) at 0x80092848; its delay slot writes the computed value to event+0x0A.
- Immediately after the call, calls 0x80020734 at 0x8009285C with a0=60, a1=0, a2=event0+8 child ID, a3=CTX.
- Then calls 0x8002077C at 0x80092880 with rectangle arguments (0,19,320,221), selected child ID and CTX.

**Record 1:**
- Allocates the second 70-packet child row via 0x8001FE88 at 0x8009289C; event+8 receives returned row ID at 0x800928AC.
- Sets event+0x0C=227, +0x0E=2, +0x10=8, and computes event+0x0A.
- Calls 0x800205A8(a0=event-record-1) at 0x800928C4; delay slot stores computed event+0x0A.
- Calls 0x80020734(a0=60,a1=0,a2=event1+8,a3=CTX) at 0x800928D8, then 0x8002077C for rectangle (0,180,320,60) at 0x800928F8.

These calls establish that 0x800205A8 is part of each event-record's setup/lifecycle before the child-row post-configuration helpers. Its internal writes remain unknown.

### 2. Every opcode-0x0A block resolution re-enters the same lifecycle helper

Resource-1 resolver 0x800942F8 receives actor selector in a0, text-block index in a1, and event-state index in a2. It:
- Computes selected event record ER = G+0x14AC + 24*event_state_index into a0 at 0x80094374–0x8009437C.
- Computes text pointer block+3 into s5.
- Calls 0x800205A8(a0=ER) at 0x800943A0; delay slot 0x800943A4 stores the new text pointer at ER+0.
- Uses prefix byte 1 at block+1 to choose the next child configuration size: if it equals 1, a0=20; otherwise a0=60 (branch 0x800943C8–0x800943D8).
- Calls 0x80020734(a0=20|60,a1=0,a2=lh[ER+8],a3=CTX) at 0x800943E4. Thus the child-row ID is read after the hidden lifecycle call, not before it.
- Then clears/sets event-level metadata at G + 24*event_state_index + 0x123A based on block prefix byte 2 and byte 1. This is a separate interpreter/event metadata field, not ER+0x12.

For the specific scenario-0 messages:

| Resource120 script offset | Bytes | Text block | Event record | Prefix | Post-helper 0x80020734 size arg |
|---:|---|---:|---:|---|---:|
| 0x48 | 0A 00 01 00 | 1 | 0 | 00 01 01 | 20 |
| 0x4C | 0A 01 02 00 | 2 | 0 | 00 00 01 | 60 |
| 0x50 | 0A 00 03 00 | 3 | 0 | 00 01 01 | 20 |
| 0x54 | 0A 00 04 00 | 4 | 0 | 00 01 01 | 20 |

This confirms the same event record is reconfigured four times in sequence, and the 0x20734 size argument alternates 20→60→20→20. The size argument's semantic unit/name is intentionally left Open because the helper implementation is excluded; do not casually call it pixels, glyph capacity, or packet count.

### 3. Event120 teardown: lifecycle call then child-row release

After the Event120 repeat loop exits, runner 0x800926C8 calls cleanup routine 0x80092944 at 0x80092790.

Cleanup 0x80092944:
- Calls 0x800205A8(a0=G+0x14AC) at 0x8009295C.
- Calls 0x800205A8(a0=G+0x14C4) at 0x80092964.
- Loads the saved child-row IDs from G+0x14B4 and G+0x14CC and calls 0x800205E0(child_id, CTX=G+0x142C) at 0x80092974 and 0x80092980.

This establishes a clear caller-side life sequence: setup hook → repeated block-resolution hook → teardown hook → child-row removal for the two Event120 records.

### 4. What this does and does not resolve

**Confirmed caller-side facts:**
- All known Event120 calls to 0x800205A8 pass an event-record pointer as a0.
- Setup calls it once per event record after allocating its initial 70-packet child and before 0x80020734/0x8002077C configure the row.
- Every opcode-0x0A command calls it again for the selected event record immediately before the text pointer is stored; the selected child ID is read only after the call.
- Cleanup calls it for both records before releasing their child IDs through 0x800205E0.
- For the user's block2 command, prefix byte 1 selects 0x80020734 argument 60; the preceding block1 selects 20.

**Still Open (and explicitly not inferred):**
- Whether 0x800205A8 preserves or changes ER+8 child ID.
- Whether it sets ER+0x12 packet cursor to the first-use sentinel -1 on each block resolution.
- Whether it clears/reinitializes the selected child row's active count, pen X/Y, scroll displacement, or packet-local coordinates.
- What units/semantics argument 20/60 means in 0x80020734 and how that interacts with the persistent row clip/geometry.

The hidden implementation remains closed under the user's boundary. The first-visible-dialogue-row glyph loss remains unresolved; no packet-capacity or scroll patch is authorized yet.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Four-line Russian text width independently verified against the reference kit's actual font pipeline

The possible horizontal-auto-wrap explanation for this exact user test was checked against the real metric inputs and output path in the authoritative Library ZIP, not against a guessed average glyph width.

### Metric source is part of the actual build path

- The reference ZIP's workflow_two_bat.py build command passes tools/font/RU_CP932_88_metrics.csv to tools/font/apply_ru_font.py (the font overlay stage at workflow source line 675).
- apply_ru_font.py loads exactly 88 rows: 66 Cyrillic character advances plus 22 custom marker aliases. It validates each metric as an unsigned byte and writes Cyrillic advances into the ID5 table.
- The patcher preserves ID5's original 280 Latin advance bytes at old offset 0xCD64 and relocates/extends the table to 752 entries at new offset 0xD418. Untouched Latin entries remain from the original ID5.
- The original ID5 advance for ASCII digit '2' (lookup index 0x32) is 12 px. The custom-marker table has space=2 px and colon=2 px.
- Context initializer 0x8001942C sets CTX+0x2A=1; the original glyph routine adds this one-pixel bias to each glyph advance. The line-wrap guard separately protects a full 12-pixel SPRT cell.

### Exact line widths for the four-line user test

Using the reference ZIP's 88-row metrics, the original ID5 Latin advance for digit2, and the confirmed +1 context bias on each glyph:

| Line | Base metric sum | Glyph count | +1 per glyph | Runtime pen width |
|---|---:|---:|---:|---:|
| Имперский солдат 2: | 99 | 19 | 19 | **118 px** |
| Похоже, в этой деревне | 99 | 22 | 22 | **121 px** |
| из Нейро-мехов | 68 | 14 | 14 | **82 px** |
| есть только эти две машины | 130 | 26 | 26 | **156 px** |

The 320-pixel right boundary is CTX+0x26. The glyph routine's automatic-wrap guard checks whether the next full 12-pixel sprite cell fits; even the widest row ends at 156 px, so its following 12-pixel cell remains far inside the 320-pixel boundary.

### Conclusion for the scroll investigation

**Confirmed for this exact four-line test:** the Russian text does not horizontally wrap at the 320-pixel boundary. All four lines are explicit text rows supplied by the three CRLF pairs. There is no hidden fifth row caused by the end-of-line width guard.

Consequently, the known 47-pixel vertical threshold is crossed only when the explicit fourth row begins at pen Y=67 (slot 0 initial Y=19 plus 3×16). One completed scroll cycle shifts the four row origins from 19/35/51/67 to 3/19/35/51. This does not by itself explain why glyphs disappear from the first still-visible dialogue row; that symptom remains Open and must be solved through packet/clip/refresh behavior, not by assuming an extra horizontal wrap.

This is an analysis of the reference font pipeline and original code path. No font BMP, metrics CSV, EXE, ID5, or EPICA bytes were changed.

## 0x80020734 first two arguments confirmed as child-layer X/Y translation (2026-12-19)

A caller/consumer cross-check substantially narrows the semantics of 0x80020734 without entering its excluded implementation body.

### Consumer side: the renderer reads child+0x10/+0x12 as screen offsets

In base EXE renderer/refresher 0x8001E880, after selecting a child record at CTX+0x38 + child_index*0x40:
- 0x8001E960 reads child+0x02 (packet base).
- 0x8001E964 reads child+0x04 (active count).
- 0x8001E96C reads child+0x10 into t2.
- 0x8001E970 reads child+0x12 into t1.
- For each active 0x2C-byte glyph record, it adds t2 to the packet's local X and t1 to local Y before writing the selected SPRT copy at 0x8001E9E4–0x8001E9F8.

Thus child+0x10/+0x12 are consumed as X/Y translations of all sprites in that child layer. The scroll updater's subtraction from child+0x12 changes the Y translation; it does not change the saved text-pen Y.

### Caller-side cross-check: auxiliary row is explicitly placed at (41,210)

Resource-1 helper 0x800763E0 configures auxiliary child G+0x146C:
- 0x80076808 sets a0=41.
- 0x8007680C sets a1=210.
- 0x80076810 loads the child-row ID from state+0x146C.
- 0x80076814 calls 0x80020734; delay slot passes a3=CTX=G+0x142C.

The same function later configures the other auxiliary child at 0x800769DC with a0=0 and a1=(s2-12), plus its child ID and the same CTX. These values behave like screen X/Y placement, matching the fields consumed by 0x8001E880.

### Event120 call values and inferred per-block placement

The Event120 setup calls 0x80020734 for both slots with (a0,a1)=(60,0), at 0x8009285C and 0x800928D8.

The block resolver 0x800942F8 calls the same helper after each text block has been selected:
- If block prefix byte 1 is 1, arguments are (20,0).
- Otherwise arguments are (60,0).
- For scenario0 block sequence 1→2→3→4, the selected offsets are therefore (20,0) → (60,0) → (20,0) → (20,0).

**Confirmed by direct-store disassembly (2026-12-19):** 0x80020734 computes CTX+0x38+child_index*0x40, stores a0 to child+0x10 at 0x80020744, and stores a1 to child+0x12 in the return delay slot at 0x8002074C. Together with the renderer consumer above, these are the child layer's X/Y translations.

### Implications and correction to prior open items

- For block2, the message layer X translation is **confirmed as 60 px** and Y translation is **confirmed reset to 0** by the direct 0x80020734 stores.
- The line-width check above remains safely within the 320-pixel clip: widest line 156 px plus X offset60 and one full 12-pixel sprite cell = 228 px, still <320. Therefore changing the block's X origin cannot introduce horizontal auto-wrap.
- The resolver directly resets the child Y translation to 0 on every block. Whether that reset explains any part of the observed visible-row symptom remains Open; the store itself is Confirmed.
- Earlier wording that the positive producer of child+0x12 had not been located is superseded: the exact stores at 0x80020744/0x8002074C are now Confirmed.
- The visible first-dialogue-row glyph loss remains Open. The next step is compare the event child clip rectangle and sprite destinations before/after one scroll cycle, accounting for both the 60px X origin and the 0→-16 Y translation.

No excluded implementation code, game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Confirmed Event120 render order toggles the page selector between SPRT refresh and OT submission

This is a new static ordering result from the original base EXE. It establishes a potential double-buffer hazard, but does not yet prove that the selected SPRT copy is wrong for the drawing page.

### Event120 call order

Resource-1 Event120 runner calls 0x800929A0 from its repeat loop (0x8009272C). That helper calls base-EXE 0x80019CE8 at 0x800929B0.

Inside 0x80019CE8, the exact sequence is:

1. 0x80019D2C: call 0x8001E880 with CTX=G+0x142C in the delay slot.
2. 0x80019D34: call 0x80014A98.
3. 0x80019D3C: call 0x80012D80.
4. 0x80019D44: call 0x80035250 (renderer/backend submission).
5. 0x80019D4C: call 0x80013AC4.

Thus the page service is executed after the Event120 child packets are refreshed, but before their renderer submission.

### 0x8001E880 snapshots the current selector and inserts that copy

- At 0x8001E8B8 it calls 0x80034450; the return value is saved in s6 at 0x8001E8C4.
- 0x80034450 returns the signed halfword at global 0x8007019C.
- During the child traversal, 0x8001E880 uses s6 to select a 0x14-byte SPRT copy within each 0x2C glyph packet record. The selected packet copy is written and that same copy's address is inserted into the renderer OT via 0x80033DA0 at 0x8001EA44.
- The child DR_AREA is built in the same pass. If s6==0, the DR_AREA Y origin is adjusted by +0xF0 at 0x8001EAC0–0x8001EACC.
- The selector value is not reread inside the active-child packet loop; the refresh uses the entry-time s6 snapshot for all children.

### 0x80012D80 unconditionally requests and performs a page flip

The base-EXE routine 0x80012D80:
- At 0x80012DB4 calls 0x80041F10; its delay slot at 0x80012DB8 stores literal 1 to global halfword 0x80063ABC.
- At 0x80012DD0 it reads 0x80063ABC; 0x80012DD8 compares it to 1.
- Since this routine has just stored 1 itself, the condition is satisfied on every normal invocation.
- At 0x80012DE0 it calls 0x800345F0.
- It then calls 0x80012E94 at 0x80012DF0; the delay slot at 0x80012DF4 clears 0x80063ABC.

Therefore, the 0x800345F0 call is not a rare conditional path in this service routine: it executes on each 0x80012D80 invocation. Since Event120 calls 0x80012D80 once inside every 0x80019CE8 render pass, Event120 toggles the global page selector on every repeat iteration.

### What 0x800345F0 changes

- It reads the pre-flip selector from 0x8007019C.
- It indexes two per-page halfword tables at 0x80078100 and 0x80078104 and writes their values into the display-state structure at 0x80078178.
- It calls 0x800318CC before changing the selector. That helper builds a GP1 DisplayStart command with opcode 0x05 and the selected X/Y values, then passes it through the renderer interface.
- It then toggles the selector at 0x80034678 using 1-current_selector.
- After the toggle it calls 0x80034570 and 0x80034460, which rebuild the renderer environment structures using the new selector.
- The backend submission 0x80035250 in 0x80019CE8 occurs after this page service returns.

This proves the order: snapshot selector and refresh one SPRT copy → set old page's display-start state → toggle selector → rebuild page environment for new selector → submit the renderer OT.

### Why this is a live candidate, not yet a confirmed root cause

The OT assembled by 0x8001E880 contains pointers to the SPRT copy selected by its entry-time selector. The later page service toggles 0x8007019C before 0x80035250 submits the OT. This creates a potential one-page phase difference between:
- the packet-copy index captured by 0x8001E880; and
- the selector used by 0x80034570/0x80034460 to rebuild the page environment immediately before backend submission.

However, the exact page mapping is not yet resolved. The two SPRT copies may intentionally be arranged so the pre-flip copy is the one required for the post-flip drawing/display sequence; the table contents at 0x80078100/0x80078104 and the copy-local XY relationship must be verified before calling this a bug.

### Comparison caller showing another page-submit order

Base-EXE function around 0x800161F8 provides a separate rendering pattern:
- 0x800161F8 calls 0x80035250;
- 0x80016200 calls 0x8003109C;
- 0x80016208 calls 0x800345F0;
- 0x80016210 calls 0x80035250 again;
- 0x80016218 calls 0x8003109C again.

This caller submits once before the page flip and again after it. It is not assumed to be the same visual path as Event120, but it confirms that submission/flip ordering is caller-specific and must be considered explicitly.

### Next proof required

1. Trace initialization and actual runtime values of page tables 0x80078100/0x80078104 for the 320×240 Event120 display mode.
2. Trace the initial XY and UV values written to both 0x14-byte SPRT copies by glyph constructor 0x8001EDF4 and subsequent packet-copy helpers.
3. Determine whether the copy selected by entry-time selector s6 is intended for the page selected after the 0x800345F0 toggle, or vice versa.
4. Compare the selected DR_AREA page adjustment (+0xF0 for selector0) with the actual drawing-page offset produced by 0x80034570.
5. Only then decide whether this phase difference can selectively hide stale glyphs in the first still-visible dialogue row.

Conclusion boundary: per-Event120-iteration selector toggle and call order are Confirmed. A stale-copy/mismatched-page effect is Inferred as a live candidate only. No runtime emulator capture and no binary patch are claimed.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Address correction — page selector and GPU environment globals are 0x8006xxxx, not 0x8007xxxx

The immediately preceding double-buffer checkpoint used incorrect effective addresses because it treated MIPS signed 16-bit load/store displacements as unsigned. This section supersedes those address labels. The instruction/control-flow ordering remains valid; the absolute global addresses are corrected below.

### Sign-extension calculation

For a MIPS instruction with base register established by LUI reg,0x8007 and signed 16-bit displacement:
- displacement 0x819C is -0x7E64, so effective address is 0x8006819C.
- displacement 0x8100 is -0x7F00, so effective address is 0x80068100.
- displacement 0x8104 is -0x7EFC, so effective address is 0x80068104.
- displacement 0x8178 is -0x7E88, so effective address is 0x80068178.
- displacement 0x8190 is -0x7E70, so effective address is 0x80068190.
- displacement 0x8118 is -0x7EE8, so effective address is 0x80068118.
- displacement 0x8120 is -0x7EE0, so effective address is 0x80068120.

### Corrected page globals

| Instruction/access | Incorrect label used earlier | Correct effective address |
|---|---:|---:|
| 0x80034454 reads selector | 0x8007019C | **0x8006819C** |
| 0x80034678 toggles selector | 0x8007019C | **0x8006819C** |
| 0x800345F4 reads selector | 0x8007019C | **0x8006819C** |
| 0x800345F0 page table selector lookup | 0x80078100/0x80078104 | **0x80068100/0x80068104** |
| 0x80034618 display-state destination | 0x80078178 | **0x80068178** |
| 0x80034570 base environment | 0x80078190 | **0x80068190** |
| 0x80034570 destination environment | 0x80078118 | **0x80068118** |
| 0x80034460 base/destination environment | 0x80078110/0x80078120 | **0x80068110/0x80068120** |

The initialisation store in 0x80033F44 also clears selector at **0x8006819C**, not 0x8007019C.

### Corrected interpretation boundary

- The page selector is a runtime global halfword at 0x8006819C.
- The two per-page table halfwords consumed by 0x800345F0 are at 0x80068100 and 0x80068104.
- The page/display environment structures are around 0x80068110–0x80068178.
- These corrected locations lie in the runtime RAM/global region and are not Resource-1 overlay addresses. The previous idea of a Resource-1 address collision does not apply to these page globals.
- All conclusions about the sequence 0x8001E880 → 0x80012D80 → 0x800345F0 → 0x80035250 remain instruction-order observations, but any page-table-value or owner analysis must use these corrected addresses.
- The actual page mapping, table values and selected-copy-to-draw-page relation remain Open; no stale-copy bug is confirmed.

**Retraction:** all references in the preceding double-buffer checkpoint to selector 0x8007019C, tables 0x80078100/0x80078104 and environment structures 0x80078110/0x80078118/0x80078120/0x80078178/0x80078190 are wrong by +0x10000. Use the corrected 0x8006xxxx addresses above.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Double-buffer page mapping closed — the SPRT-copy phase difference is intentional, not stale data

The preceding page-order checkpoint correctly found that Event120 refreshes the selected SPRT copy before flipping the display selector, but it left a possible stale-copy mismatch open. The actual drawing environment and GP0 command encoding now resolve that concern: the pre-flip selector chooses the packet copy for the *new back page*, and the page offset/clip are both configured for that same back page. The order is intentional ping-pong rendering.

### 1. Default framebuffer page table values are established by real setup callers

The original base EXE has two initial display setup callers with the same argument pattern:

**Overlay dispatch setup at 0x80015E78–0x80015EA0**
- 0x80015E78–0x80015E84: calls 0x80034090 with (width,height,mode,flag)=(320,240,4,1).
- 0x80015E90–0x80015E98: sets a0=a1=a2=0.
- 0x80015E9C: calls 0x80034A80 with delay-slot a3=240.

**Main renderer setup at 0x800190D4–0x8001910C**
- 0x800190D4–0x800190E0: the same 0x80034090(320,240,4,1).
- 0x800190FC–0x80019104: sets a0=a1=a2=0.
- 0x80019108: calls 0x80034A80 with delay-slot a3=240.

The effective page globals use sign-extended addresses:
- selector: 0x8006819C;
- page0 pair: 0x80068100 (X at +0, Y at +2);
- page1 pair: 0x80068104 (X at +0, Y at +2);
- environment mode: 0x8006819E.

Function 0x80034090 writes 320 and 240 to the drawing dimensions, stores flag1 in its setup record, and sets environment mode to a2 & 4 = **4** at 0x800340DC. Function 0x80034A80 receives (a0,a1,a2,a3)=(0,0,0,240) and writes:
- page0 = (0,0) to 0x80068100/0x80068102;
- page1 = (0,240) to 0x80068104/0x80068106.
With mode4 active, it also duplicates those pairs to 0x80068108 and 0x8006810C (0x80034AB4–0x80034AF4). The primary page selector still indexes the first two pairs.

Startup initializer 0x80033F00 clears the selector at 0x8006819C (0x80033F44); the selector therefore begins at page0 before the page-flip loop.

### 2. The page environment really applies an E5 drawing offset

This is the key consumer proof; the page table is not merely metadata.

- 0x80034570 reads the current selector at 0x8006819C, obtains its page X/Y pair from 0x80068100 or 0x80068104, adds that pair to the base origin at 0x80068190, and writes the resulting rectangle/origin into environment record 0x80068118. It then calls 0x80031700.
- In mode4, 0x80034460 performs the corresponding per-page calculation from base record 0x80068110 and writes the secondary environment record 0x80068120; it also calls 0x80031700. It selects the same current page pair from the first two page-table entries.
- 0x80031700 calls 0x800321BC to build the draw-environment packet.
- 0x800321BC builds GP0 E3 (draw area top-left) via 0x8003244C and GP0 E4 (draw area bottom-right) via 0x800324E4. It then calls 0x8003257C with the environment record's +8/+0A fields.
- 0x8003257C encodes the GP0 **E5 drawing offset** command: opcode 0xE500, X in bits0–10 and Y in bits11–21. Thus 0x80034570/0x80034460 prepare the actual GPU drawing offset, not just a software-side descriptor.

### 3. Exact page-flip order: keep displaying the old page, render into the new page

Inside 0x800345F0:
1. Read old selector from 0x8006819C.
2. Select the corresponding page pair (0,0) or (0,240).
3. Store that pair into display-state record 0x80068178.
4. Call 0x800318CC, which builds GP1 DisplayStart command opcode 0x05 using that pair and sends it through the renderer interface. The old page remains the displayed/front page.
5. Toggle selector at 0x8006819C to 1-old.
6. Call 0x80034570 and 0x80034460. These now build GP0 E3/E4/E5 environments for the *new* selector/back page.

Event120's 0x80019CE8 then submits the OT after this call returns. Therefore the render target is the page opposite the one still being displayed.

### 4. Why Event120's selected SPRT copy is correct for that back page

At entry to 0x8001E880:
- It snapshots the old/front selector in s6.
- For each glyph packet record it chooses the 20-byte SPRT copy at packet_record+4+(20*s6), updates that copy's XY from the logical glyph position plus child translation, and inserts that exact selected copy into the OT.
- For selector0 it adds +240 to the child DR_AREA Y origin before inserting the DR_AREA packet.
- After E880, Event120 calls 0x80012D80; this calls 0x800345F0, which keeps page0 displayed and switches the drawing environment to page1 (E5 Y=240).
- The already-built OT therefore draws copy0 into page1: its logical glyph XY is shifted by E5 to physical Y+240, and the DR_AREA is also at Y+240.
- On the next iteration selector1 is the old/front page1. E880 selects copy1 and does not add +240 to DR_AREA. 0x800345F0 keeps page1 displayed and changes the drawing environment to page0 (E5 Y=0). The OT then draws copy1 into page0.

This establishes the intended inverse mapping:
- SPRT copy0 is refreshed for back page1 when old/front selector=0.
- SPRT copy1 is refreshed for back page0 when old/front selector=1.

### 5. Retraction and remaining problem

**Retraction:** the previous note's live stale-copy / one-page phase mismatch hypothesis is withdrawn. The observed sequence E880(old selector) → 345F0(display old page, toggle selector, set new E5 draw environment) → backend submit is the expected double-buffer protocol. The +0xF0 DR_AREA adjustment for selector0 matches the E5 offset of page1 exactly; selector1 maps to page0 without the adjustment.

**Still open:** this closes only the framebuffer-page/copy mapping. It does not explain the user's observed loss of glyphs at the start of the first still-visible dialogue row. Continue with event-record/child-row state, packet cursor reset/persistence at each block, and exact clip/position transitions. Do not patch based on the withdrawn stale-copy theory.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.

## Event120 panel sprite gates audited — the conditional X≈56 sprite is not enabled by scenario-0 commands

This audit checks the additional graphics created by Resource-1 function 0x800929C8 against the actual interpreter flags and the four scenario-0 text commands. It does not inspect the excluded helper body.

### Interpreter flag word at state+0x08: exact writes in the command interpreter

Resource-1 setup 0x800927B8 forms interpreter pointer s1=G+0x122C and initializes:
- state+0x0E = -1 at 0x80092908;
- state+0x10 = -1 at 0x8009290C;
- state+0x08 = 1 at 0x80092914.

An aligned MIPS scan of the full command-dispatch function 0x80092E5C–0x80093CE4 for stores through its proven interpreter base s1, displacement +8, found seven stores:

| Address | Instruction effect | Flag bits changed |
|---|---|---|
| 0x80092F94 | flags &= ~0x04 | clears bit 2 |
| 0x8009302C | flags |= 0x04 | sets bit 2 |
| 0x800930CC | flags |= 0x04 | sets bit 2 |
| 0x800937F0 | flags |= 0x04 | sets bit 2 |
| 0x80093A04 | flags |= 0x04 | sets bit 2 |
| 0x80093C9C | flags |= 0x04 | sets bit 2 |
| 0x80093CBC | flags &= ~0x02 | clears bit 1 |

No store in this command-interpreter body sets or clears bit 3 (mask 0x08). The scenario-0 opcode-0x0A handler at 0x8009302C sets bit2, and the opcode-0x02 handler at 0x80092F94 clears bit2. The common tail at 0x80093CBC clears bit1. Starting from flag word 1, the known scenario-0 command path therefore preserves bit3=0 throughout the four 0x0A blocks and the following 0x02 command.

**Bounded evidence statement:** no bit-0x08 setter exists in the scanned Event120 command interpreter body, and the scenario-0 commands exercised for this message only manipulate bits0/1/2. This does not exclude a writer elsewhere using a separately derived alias to the same global state; no such writer has yet been established in the Event120 runner path.

### 0x800929C8 sprite branches and their horizontal positions

The panel/side-sprite builder 0x800929C8 uses interpreter state pointer G+0x122C (saved at sp+0x20).

**Primary side strips:**
- Each of two side slots builds a 40-pixel-wide, 200-pixel-high strip packet from renderer data +0x9E70 + slot*0xA0.
- The horizontal position is selected between a left-side location starting at X=16 and a right-side location starting at X=264 (the branch is driven by the per-slot descriptor flags).
- The left strip's right edge is X=56 in its normal geometry. The alternate flag path reverses/adjusts the edge bytes but still forms the narrow side strip; no geometry extends into the central text span beginning at X=60.
- The right strip begins at X=264, well to the right of the text.

**Bit-0x02 marker sprite:**
- At 0x80092B58–0x80092B5C, it checks interpreter flags word & 0x02.
- If active, it creates a separate 16×16 marker sprite. Its X is selected between 286 and 246 according to event metadata bit 1; its Y is selected between 51 and 210 from the slot index.
- This remains outside the dialogue text X span (60–216).

**Bit-0x08 conditional sprite:**
- At 0x80092C64–0x80092C70, it checks interpreter flags word & 0x08.
- If set, it creates a further sprite at renderer data +0xC384, builds associated geometry from per-slot data including slot-record+0x15, inserts it with 0x80033DA0 at 0x80092D68, and then creates another packet at renderer data +0xC39C via 0x80033ED0 at 0x80092D88.
- This is the only branch in the audited panel builder that can create the extra near-inner-edge graphics requiring a closer overlap check.

### Reachability for the target Resource120 message

For scenario-0 target block2:
- event resolver passes X translation 60 and Y translation 0 to 0x80020734 (inferred from caller/consumer evidence recorded above);
- widest text row is 156 px, and the renderer's 12px cell guard leaves the right extent <=228 px;
- scenario0 interpreter flags are initialized to 1, then opcode0A sets bit2 (0x04), and opcode02 later clears it. The bounded writer census finds no bit-0x08 setter in the command interpreter that processes this scenario.

Therefore the 0x800929C8 bit-0x08 sprite branch is not enabled by the known scenario-0 command stream. The normal left/right strips and bit-0x02 marker are horizontally outside the dialogue span. This removes the panel builder's known extra sprite branches as the leading cause for glyph loss at the start of the first still-visible dialogue row.

### Evidence boundary / next

- **Confirmed:** initial interpreter flag value 1; exact seven interpreter+8 stores in 0x80092E5C–0x80093CE4; bit2 set/clear path for opcode0A/opcode02; coordinates and sizes of the panel's side strips and bit2 marker; conditional nature of bit8 graphics branch.
- **Bounded exclusion:** no bit8 producer within the scanned Event120 command-dispatch function, so the specific scenario0 script does not enable the bit8 branch through its own handlers.
- **Not globally excluded:** an external writer using a different alias to G+0x122C+8 has not been found or exhaustively disproven. Do not claim global impossibility.
- The visible first-dialogue-row glyph loss remains Open. Next inspect the actual Event120 per-child DR_AREA top edge and row-local sprite coordinates across scroll, and trace the 0x80020734 placement effects using callers/consumers only.

No game binary, overlay, Resource120, translation, font, atlas, build-kit file, or user asset was changed.


## 2026-12-19 — Event120 resolver preserves record0 child; both auxiliary rows inactive

This checkpoint re-audits the original Library ZIP, original base EXE, Resource-1, and Resource120. The extracted originals match the previously recorded SHA-256 values:
- SLPS_014.65: c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a
- EPICA.BIN: cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e
- Resource1: 75e138f35a9a7ba83654eb0fda7cec96b009fc9e3f1c5545878e01e6a45c20d2
- Resource120: e9e2b0105e6580b24b5a543668489c0b814ba86c484cff42880757642dfcaae0

### 1. Exact command and selected Event120 row

The scenario-0 command at Resource120 offset 0x4C is `0A 01 02 00`. Because the dispatcher has advanced past the opcode, the three payload bytes are:
- argument 0 = 1: actor selector;
- argument 1 = 2: text-block index 2;
- argument 2 = 0: Event120 event-state record 0.

The resolver computes ER = G+0x14AC+24*event_index, calls 0x800205A8(ER) at 0x800943A0, then reads ER+0x08 at 0x800943E0 and passes that child ID to 0x80020734. For this command, ER is record0 at G+0x14AC.

Event120 setup allocated record0's child at 0x80092814 with capacity 70 and stored the allocator's returned child-slot ID into ER0+0x08 at 0x80092820. CTX+0x16 had been reset to zero at 0x80092804, so this child's packet-record range is [0,70). Record1's second child is allocated at 0x8009289C with packet range [70,140).

### 2. Directly verified behavior of 0x800205A8

The original base-EXE disassembly at 0x800205A8–0x800205DC shows:
- load CTX from ER+0x04;
- load child-slot ID from ER+0x08;
- compute child descriptor = CTX+0x38+64*child_slot_id;
- copy child+0x08 to child+0x0C and child+0x0A to child+0x0E;
- clear child+0x04 (active glyph-packet count);
- clear child+0x12 (Y translation);
- write -1 to ER+0x12 in the return delay slot.

There is **no store to ER+0x08** in this function. It uses the existing child ID and preserves it. Therefore the block2 resolver selects the **same first Event120 row allocated for event record0**, not record1 and not a newly rebound row. Its packet base/capacity are [0,70). The numeric child-slot integer is the runtime value returned by the shared child allocator and stored at ER0+0x08; it is not a fixed literal in the setup code, so do not assume it is always 2 without a runtime snapshot of the other children allocated in that context.

The -1 value at ER+0x12 is the parser's first-use cursor sentinel. The following 0x80020734 call for block2 uses arguments (60,0). Direct disassembly of 0x80020734 confirms stores a0→child+0x10 at 0x80020744 and a1→child+0x12 at 0x8002074C. Thus block2 sets the row's X/Y translation to (60,0); the Y reset is real, not an inference.

### 3. Corrected auxiliary-row parser and active counts

The auxiliary allocator correction remains:
- G+0x146C child: packet base 250, capacity 4, range [250,254);
- G+0x146E child: packet base 254, capacity 8, range [254,262).

However, the previous claim that G+0x146C holds four active glyph packets during Event120 was caused by a signed-address error. Resource-1 setup helper 0x80081904 executes:
- `lui a0,0x8007`;
- `addiu a0,a0,-0x3ECC`, whose signed result is **0x8006C134**, not 0x8007C134;
- a1 = halfword child-slot ID at G+0x146C;
- a2 = CTX = G+0x142C;
- call 0x80020028 at 0x80081920.

At Resource-1 VA 0x8006C134 (file offset 0x37C), the first byte is 0x00. Parser 0x8001F1CC exits immediately with glyph count zero; wrapper 0x80020050 stores that zero at child+0x04. The four extended bytes at 0x8007C134 are not the text pointer passed by this setup call.

Event120 sets G+0x16C to state 50 in the delay slot at 0x80092708 before entering setup. During the per-iteration helper 0x800763E0:
- the G+0x146C text-update branch checks state < 32 at 0x8007677C and is skipped for state 50, so its count remains zero;
- the G+0x146E branch checks state < 5 at 0x80076908 and takes the blank-text path at 0x80076ABC. Its effective pointer is 0x8006BFB4 (again sign-extended ADDIU), whose first byte is 0x00; the parser returns zero and the child active count remains zero.

Therefore **both auxiliary rows have zero active glyph packets in this Event120 instance**. Their reserved packet ranges are separate from [0,140) in any case, and there are no active auxiliary SPRTs to rewrite or overlay the dialogue packets. The previous “four active auxiliary glyphs” and “four-packet prefix loss” explanation is withdrawn.

### 4. Consequence for the visible-row loss

The four-line Russian text still produces 81 glyph-generator calls against the first Event120 row's 70 packet records. Within that message, ring wrap can therefore reuse packet indices 0–10. It does not account for the reported disappearance at the start of the first dialogue line (the first dialogue line begins after the speaker-prefix glyphs), and the auxiliary rows are now excluded as an active-packet cause. Each scenario-0 0x0A command uses event record0 and calls 0x800205A8 again, so the four messages are reinitialized sequentially rather than accumulated into one 4-message ring stream.

**Scope correction 2026-12-19:** the 82-glyph archived seed is only a reference fixture, not the user's reported three-break/four-row runtime test. Its 12-prefix overwrite must not be used as the model for that longer proportional-font test. The user's actual upper-visible-row symptom is analysed in the following 2026-12-19 proportional-width section. No binary, overlay, Resource120, translation, font, atlas, or build-kit patch was made; this checkpoint is documentation-only.


## 2026-12-19 — Reference index2 seed: 82 glyphs overrun the 70-SPRT ring and erase exactly “Имперский со”

This re-check distinguishes the exact Library ZIP's three-line seed from the later four-line test. They are different inputs and must not be interchanged.

### 1. Exact archived translation and row widths

Read directly from `seed/0120.json`, record `index=2`, in `EsVb_RU_FULL_BUILD_KIT_ID120_SEED_IMPORT_FIXED.zip`:

```text
Имперский солдат 2:
Похоже, в этой деревне из Нейро-мехов
есть только эти две машины
```

The exact archived string has two CRLF breaks and **82 non-CR/LF characters**. Re-running the archived `jp_text_tool.py` encoder produces 167 bytes: 81 two-byte glyph tokens plus the one-byte ASCII digit `2`, and four CR/LF control bytes. The original parser sends all 82 glyph tokens (including the custom two-byte space and punctuation markers) to the glyph generator.

Using the ZIP's actual `RU_CP932_88_metrics.csv`, original ID5 advance for ASCII digit `2`, and the confirmed +1 context advance bias, row widths are:

| Archived seed row | Glyph tokens | Width |
|---|---:|---:|
| `Имперский солдат 2:` | 19 | 118 px |
| `Похоже, в этой деревне из Нейро-мехов` | 37 | 206 px |
| `есть только эти две машины` | 26 | 156 px |

Block2's X translation is 60. Even the widest row uses 60+206+12=278 px including the 12-pixel SPRT-cell guard, below the 320-pixel limit. Thus this exact seed makes **three rows**, not four; it does not horizontally wrap.

### 2. The three-line seed does not trigger the vertical-scroll threshold

Event120 record0 setup sets:
- event+0x0C = 66 (vertical pen threshold);
- event+0x0E = 2 (scroll step);
- event+0x10 = 8 (number of scroll steps).

At the start of each Event120 text tick, `0x800201D4` compares signed `child+0x0E + child+0x12` (saved text-pen Y plus child-layer Y translation) against `event+0x0C`. Only when the sum is greater than 66 does it start the eight-step scroll; each scroll tick subtracts 2 from child+0x12. The total displacement is therefore -16 px.

The archived seed's three row origins are 19, 35, and 51 (line advance 16). The last row remains at Y=51, so **no scroll starts while this three-line seed is emitted**. A fourth row would begin at Y=67 and would cross the 66 threshold; the scroll is triggered before that fourth row's glyphs are emitted. This is the precise distinction between “three rows have filled” and “a fourth row is requested.”

### 3. Exact 70-packet overwrite matches the missing prefix

For block2, resolver record0 retains its Event120 child row with packet base 0 and capacity 70. In `0x800201D4`:
- event+0x12 is initialized to packet base 0 on the -1 first-use sentinel;
- after each parsed glyph token, the active count child+0x04 increases but saturates at child+0x06 = 70;
- the event cursor advances by the parser return count;
- when cursor reaches base+capacity (70), it is reset to base 0.

Therefore:
- glyph tokens 1–70 populate packet records 0–69;
- tokens 71–82 reuse records 0–11, replacing the first 12 glyph records;
- the first 12 tokens of the archived prefix `Имперский солдат 2:` are exactly **`Имперский со`** (the custom space is a glyph-producing token).

The first two rows contain 19+37=56 glyphs. The first 14 glyphs of row three fill the remaining 14 packet records. Its final 12 glyphs then overwrite packet records 0–11, progressively removing exactly `Имперский со` as the third row is filled. This is a direct match to the reported left-to-right prefix loss and the approximately 70 active glyphs; it is not an inferred DR_AREA or auxiliary-row overlap.

### 4. Do not mix this with the later 81-glyph four-line test

The separate user four-line test is:
- row glyph counts: 19 / 22 / 14 / 26;
- total: 81 glyph tokens;
- row origins: 19 / 35 / 51 / 67.

That version crosses the vertical threshold when row four begins at Y=67, scrolls by -16 px over eight 2-pixel steps, and then its final 11 glyph tokens reuse packet records 0–10. Its first 11 prefix tokens are `Имперский с`; it does **not** overwrite the twelfth prefix token `о` by ring arithmetic alone.

Consequently, a screenshot in which all 12 characters `Имперский со` disappear matches the archived 82-glyph three-line seed exactly. A run of the separate 81-glyph four-line string predicts 11 overwritten prefix glyphs. Keep these expected outcomes distinct when matching the tested translation to a screenshot.

### 5. The 43-entry dirty-glyph upload list is not the cause of this 70-record loss

The upload manager at CTX+0x30 has 43 physical range-pair entries. The Event120 runner calls `0x800929A0` at the start of every repeat iteration (0x8009272C). `0x800929A0` calls `0x800763E0`; with Event120 state 50, its second auxiliary-row path reaches the blank-string call `0x80076AC8 → 0x80020028`. The string pointer is NUL at effective address 0x8006BFB4, but the generic wrapper still reaches its CTX+0x22=1 flush and calls `0x8001EBDC` at 0x800201A4, draining/resetting the dirty-range list.

This flush is before the current iteration's text-tick routine `0x80093CE4` (called from runner 0x8009275C). The normal text path calls `0x800201D4` once per tick; the fast/skip branch calls it at most four times before returning. Even allowing four queued glyph ranges in a fast tick, the next iteration drains them before the next text tick. The 43-entry upload-list capacity is therefore not approached by this Event120 path. The second auxiliary row has zero active SPRT glyphs; its blank wrapper call matters here as a **flush trigger**, not as a visible sprite producer.

### 6. Updated conclusion

**Confirmed for the Library ZIP's archived `index=2` translation:** the 82-token string is longer than the 70-packet Event120 row by exactly 12 glyphs, and the ring overwrites the first 12 records in order. This exactly accounts for the disappearance of `Имперский со` while the third row is being filled. The three-line seed does not start vertical scrolling because its final row is at Y=51, below the Y=66 trigger. The independent four-line variant scrolls on row four and overwrites 11 prefix glyphs.

The clip helper's internal stores at 0x8002077C remain outside the permitted inspection boundary. They are not needed to explain the exact 82-glyph prefix loss in the three-line seed. No game code, executable, overlay, EPICA resource, text, font, texture, atlas, or build-kit file was changed.


## 2026-12-19 — Three explicit line breaks: proportional Russian width makes the 70-packet ring overwrite row 2

This section corrects the prior use of the short 81-glyph four-line sample as though it represented the user's tested text. The user reports that the actual run used **three explicit line breaks (four screen rows)**. Its exact full string is not present in the Library reference ZIP; the Library's 3-line `seed/0120.json` and the earlier short 81-token example are not substitutes for that tested run.

### 1. Russian row capacity is about twice Japanese

The actual 88-entry reference metrics in `tools/font/RU_CP932_88_metrics.csv` are proportional:
- the 66 Cyrillic entries range from 4 to 9 px before the context bias; median is 5 px;
- typical lowercase Russian letters are mostly 5–6 px, and the widest entries are 9 px;
- punctuation and the custom ordinary space are narrower (ordinary space is 2 px before bias);
- Event120's context contributes the separately confirmed +1 px advance bias to each glyph.

These values are pen advances, not the fixed draw-quad width. The draw record still renders a 12-pixel-wide cell, but transparent parts of adjacent cells overlap when advances are smaller. The renderer's wrap guard still reserves the full 12-pixel cell.

For block2, the child X translation is 60 px and the right boundary is 320 px. The next 12-pixel draw cell must fit, so the pen may advance through approximately:
`320 - 60 - 12 = 248 px`.

With common Russian letter advances around 5.3 px plus the +1 bias (about 6.3 px), and narrower spaces/punctuation mixed in, a normal Russian row can hold roughly **39–43 glyphs**. Japanese's original 12 px advance plus the same +1 context bias gives about **19 glyphs** in the same horizontal span. The proportional Russian line therefore carries roughly twice as many glyphs as the Japanese line. This is the reason the old estimate of 19–26 glyphs per Russian row was not representative of the user's full-width, manually broken test.

### 2. Packet cursor continues across explicit CR/LF rows and independently of vertical scroll

For the selected Event120 record0 child:
- packet base = 0;
- packet capacity = 70;
- event+0x12 is initialized from -1 to the packet base on first use;
- each parsed glyph advances the same packet cursor;
- on reaching base+70, the cursor wraps to base 0;
- CR/LF changes the text pen row (X reset and Y advance), but does not reset this packet cursor.

The scroll displacement is a different field: child+0x12. The scroll updater subtracts 2 px per tick from child+0x12; the renderer applies it to each glyph's screen Y. It does not change event+0x12, packet base, or packet indices. Thus four text rows are still written as one sequential stream through the same 70 packet records even while the screen rows move upward.

### 3. Exact point where row 2 begins to be overwritten

Let:
- `L1` = glyph tokens in row 1;
- `L2` = glyph tokens in row 2;
- `L3` = glyph tokens in row 3.

The first glyph of row 2 occupies packet slot `L1` (base zero). The first later glyph that reuses that slot is global glyph number `L1 + 71`. Since row 3 begins at global glyph `L1 + L2 + 1`, the first row-2 glyph is overwritten at local position:

`(L1 + 71) - (L1 + L2 + 1) + 1 = 71 - L2`

in row 3.

For a proportional Russian row 2 of 39–43 glyphs, this is **the 32nd through 28th glyph of row 3**. In other words, the first symbols of row 2 start disappearing near the end of row 3, not only after a fourth row or after a full extra 70 glyphs.

The number of row-2 glyphs overwritten by the end of row 3 is:
`max(0, L2 + L3 - 70)`.
For L2 and L3 around 40 each, about **10 glyphs of row 2** have already been replaced by the time row 3 finishes. Row 4 continues overwriting the remaining row-2 packets. With three further dialogue rows each around 40 glyphs, their total is well over the 70-record capacity, so the start of row 2 is replaced while it has become the upper visible row.

### 4. Worked example: speaker row 19 glyphs, then three 40-glyph rows

This is an illustrative calculation, not a claim that the unavailable user string has exactly these per-row counts:

| Screen row | Global glyph ordinals | Packet slots |
|---|---:|---|
| 1 — speaker | 1–19 | 0–18 |
| 2 — dialogue | 20–59 | 19–58 |
| 3 — dialogue | 60–99 | 59–69, then 0–29 |
| 4 — dialogue | 100–139 | 30–69, then 0–? as the ring continues |

- Glyph71 (row3 glyph12) wraps to packet0 and starts replacing the speaker row.
- Glyph89 (row3 glyph30) has replaced the speaker row's last packet.
- Glyph90 (row3 glyph31) wraps to packet19 and replaces the **first glyph of row2**.
- By the end of row3 (glyph99), row2's first10 glyphs have been replaced.
- Row4 then replaces row2's remaining packets in order; by approximately its 30th glyph, the full 40-glyph row2 has been replaced.

This matches the reported sequence: the first screen row is moving out of the visible area; as row3 finishes, the first characters of the next row (now the upper visible row after the scroll) are overwritten; row4 continues the same process. No auxiliary child alias, DR_AREA movement, or atlas upload-list overflow is needed for this mechanism.

### 5. Scope and evidence boundary

**Confirmed from the original code and archived metrics:** 70-record ring capacity; wrap to packet base; persistent packet cursor across line-break controls; independent child Y displacement; block2 X=60; 12-pixel wrap guard; 4–9 px raw Cyrillic advances with +1 context bias.

**User-reported input condition:** three explicit breaks, therefore four screen rows. **Estimated, not exact:** about 39–43 Russian glyphs per full row based on the proportional metric table and available horizontal span. The exact tested text/per-row glyph counts are not present in the Library reference ZIP, so the worked 19/40/40/40 distribution is explicitly illustrative.

**Conclusion:** for full-width proportional Russian rows, the 70-packet ring can overwrite row2 during row3 and row4. The earlier conclusion that ring wrap only affects the initial speaker prefix was based on a short, different 81-token text and does not apply to the user's longer three-break test. This is the currently supported explanation for the reported upper-visible-row loss; no code patch has been made.


## 2026-12-19 — Original EXE confirms scroll gate timing; atomic-scroll output uses different Resource-1 parameters

This checkpoint re-reads the original executable extracted from the Library disc archive and compares the stored translated build artifacts. It separates the base parser/scroll routine from the two caller-supplied scroll constants in Resource-1.

### 1. Original executable identity and unchanged parser code

Extracted `SLPS_014.65` from the Library archive `Epica Stella (Japan).zip`:

- Size: 346,112 bytes.
- SHA-256: `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`, matching the previously established original EXE.
- Re-disassembled the original functions at `0x800201D4`, `0x8001F1CC`, `0x800205A8`, and `0x80020734`.

The Library's `SLPS_014(1).65_RU` has SHA-256 `09000f534bc18faf224dc3207a0f9e14a0a66a7ae87b8129d67e1e3935e1b33a`. It differs from the original in five byte positions, but the complete byte ranges for `0x800201D4`, `0x8001F1CC`, and `0x80020734` are identical. The EXE font/compatibility patch therefore does not alter this Event120 scroll/parser logic.

### 2. Exact scroll-gate behavior in 0x800201D4

The function reads distinct fields from the event record and the selected child row:

- `event+0x0C`: vertical threshold;
- `event+0x0E`: Y step per scroll update;
- `event+0x10`: number of scroll updates;
- `event+0x16`: remaining scroll-update counter;
- `event+0x12`: glyph-packet cursor;
- `child+0x0E`: saved text-pen Y;
- `child+0x12`: child-layer Y displacement used by the renderer.

At the start of the update, the routine compares signed `child+0x0E + child+0x12` with `event+0x0C`. When the sum exceeds the threshold, it initializes `event+0x16` from `event+0x10`.

While the scroll counter is nonzero, one invocation subtracts `event+0x0E` from `child+0x12` and decrements `event+0x16`. If the counter remains nonzero, the function returns before calling the text parser: no new glyph is generated and the event packet cursor does not advance in that invocation. When the counter reaches zero, the routine clears `event+0x14` and continues through the normal text-parse path in the same invocation.

For the original Event120 record-0 settings (threshold 66, step 2, count 8), the first seven invocations return without parsing; the eighth applies the last 2-pixel step, reaches -16 total Y displacement, and resumes parsing. This is a parser stall during the animated scroll, not a packet-ring reset or cursor movement.

### 3. Atomic-scroll patch changes Resource-1 constants, not the EXE routine

The Library's `EsVb_RU_FULL_BUILD_KIT_with_Event120_scroll_patch.zip` contains `tools/epica/patch_event120_atomic_scroll.py`. Its build workflow invokes that patch after EPICA repack and validation.

The patch changes only these two 32-bit instruction words inside raw Resource-1:

| Resource-1 offset | Original | Atomic-scroll |
|---:|---|---|
| `0x26A70` / VA `0x80092828` | `02 00 12 24` (`step=2`) | `10 00 12 24` (`step=16`) |
| `0x26A80` / VA `0x80092838` | `08 00 15 24` (`count=8`) | `01 00 15 24` (`count=1`) |

Ran the archived patch function in memory against the original EPICA container. It changed exactly two container bytes, at absolute offsets `0x4C270` and `0x4C280`; the original source file was not modified.

The Library's stored `EPICA_TRANSLATED.BIN` (SHA-256 `c17c7aa1adae78fc3b9720dc418346e3de6b77595e1d6ebeffdaada577049ed9`) contains the atomic instruction values at both Resource-1 offsets. Its accompanying `BUILD_REPORT_RU.json` confirms those two instruction values and `event120_atomic_scroll.verified=true`, but also records `translated_records=0`. Thus this proves the state of that stored artifact, **not** that it was necessarily the exact binary used in the user's reported four-row test.

With atomic parameters, the same EXE routine performs one 16-pixel displacement, decrements the counter from 1 to 0, and immediately continues parsing in that same invocation. The first glyph of row 4 can therefore be emitted during the invocation that performs the scroll. The eight no-parse calls described for the original constants do not apply to this atomic-scroll resource variant.

### 4. Glyph-token and line-break accounting rechecked

The parent normalizer in `0x800201D4` ends a text fragment on each custom two-byte marker pair `84 xx`. The CP932 parser `0x8001F1CC` sends that pair through one glyph-generation call to `0x8001EDF4`, so it contributes one packet-cursor increment, not two. The LF branch updates pen X/Y for the next text row and returns no glyph; CR/LF controls do not consume packet slots. The custom ordinary space is encoded as a marker pair and therefore does generate a glyph packet; raw ASCII space follows the pen-only path.

The event packet cursor remains `event+0x12`; the renderer's vertical displacement remains `child+0x12`. The 70-packet ring is unchanged by the atomic-scroll patch. A scroll update changes the child's screen Y only; it does not change the ring's base, capacity, or cursor.

### 5. Updated timing of the row-2 overwrite

For block2, command `0A 01 02 00` selects event record 0. Setup allocates its child packet range `[0,70)`; resolver lifecycle helper `0x800205A8` preserves the event record's child ID, clears the child active count and Y displacement, restores its saved pen coordinates, and writes the `-1` first-use sentinel to `event+0x12`. The next parser invocation starts the message at packet base 0.

Let `L1`, `L2`, and `L3` be the glyph-token counts in screen rows 1, 2, and 3. Row 2 glyph 1 is assigned packet slot `L1`; its first overwrite occurs at global glyph ordinal `L1+71), which is row-3 glyph `71-L2`. For an estimated Russian row length of 39–43 glyphs, the first row-2 glyph is therefore overwritten around row-3 glyph 28–32. By the end of row 3, the number of row-2 glyphs overwritten is `max(0, L2+L3-70)`; if both rows contain 39–43 glyphs, that is approximately 8–16 glyphs (10 at 40+40). Row 4 overwrites the remainder around its glyph `70-L3`, approximately glyph 27–31 for the same row-length range.

The fourth row begins at pen Y=67 and crosses the threshold 66. Under original parameters, the eight-call animation delays row-4 glyph output until the scroll finishes. Under atomic parameters, the one-call 16-pixel shift and row-4 glyph output happen in the same parser invocation. In both cases, row 2 is moved from Y=35 to Y=19 and becomes the upper visible dialogue row; its first several packets may already have been replaced near the end of row 3, and row 4 then continues replacing the rest. The scroll timing changes, but the ring-overwrite arithmetic does not.

### 6. Evidence boundary

**Confirmed from original bytes/disassembly:** EXE identity; scroll threshold comparison; early return while the original multi-step counter remains nonzero; continuation into parsing on the last scroll step; exact original and atomic Resource-1 immediates; unchanged 70-packet cursor mechanism; one custom `84 xx` marker = one glyph packet; CR/LF = no glyph packet; block2 event-record-0 child range `[0,70)) and first-use cursor reset.

**Confirmed only for the stored Library output:** `EPICA_TRANSLATED.BIN` has atomic-scroll constants and its report records zero translated entries. This does not identify the user's exact runtime EPICA.

**Estimated:** 39–43 glyph tokens per full Russian row, based on the actual proportional advance table and the approximately 248-pixel pen budget. The exact full text and per-row token counts from the reported four-row run are not present in the Library reference files; the row-19/40/40/40 example remains illustrative.

No game code, executable, EPICA, Resource120, translation, font, atlas, texture, or build-kit file was changed during this checkpoint.

## 2026-12-19 — Event120 per-iteration order: overwritten glyph records are refreshed on the next loop

The original runner, renderer wrapper, page refresh and text updater were re-disassembled together. This closes the question of when a packet overwrite becomes visible relative to the frame's SPRT refresh.

### 1. Runner loop order in Resource-1

The Event120 runner at 0x800926C8 enters its repeat loop at 0x8009272C. The relevant ordered calls are:

1. 0x8009272C -> 0x800929A0
2. 0x800929A0 -> 0x800763E0, then 0x80019CE8
3. After the render wrapper returns: 0x80019C74, 0x80019D6C, and scenario interpreter 0x80092E5C
4. If the scenario has not ended: 0x80019DAC, then text updater 0x80093CE4
5. Then 0x80076AFC, 0x800929C8, and the loop jumps back to 0x8009272C.

The order is direct from the call instructions at 0x8009272C–0x80092774; it is not inferred from function names.

### 2. What the render wrapper completes before text parsing

At 0x800929A0, the calls are:

- 0x800763E0 (the two auxiliary-row update wrappers);
- 0x80019CE8.

Inside 0x80019CE8, the exact order is:

1. 0x8001E880 walks active child rows, reads their current glyph records and local positions, updates the selected 0x14-byte SPRT copy for each glyph, and inserts those primitives into the OT.
2. 0x80014A98 performs the associated display setup.
3. 0x80012D80 dispatches the registered update callbacks; the 0x8001E880 path registers the one-shot glyph-upload callback 0x8001EBDC through 0x80012F94.
4. 0x80035250 enters the render backend callback path through 0x80031690.
5. 0x80013AC4 performs the final per-iteration service.

Thus the glyph SPRT copies and OT primitives for that iteration have already been refreshed and passed to the backend path before the runner reaches 0x80093CE4.

### 3. Text parsing occurs after that refresh

The runner calls 0x80093CE4 only after returning from 0x800929A0 and after the interpreter/update calls listed above. In the normal branch, 0x80093CE4 calls 0x800201D4 once at 0x80093E60. Its alternate multi-pass branch at 0x80093E70–0x80093EC8 may call the parser up to four times before returning.

For each custom Cyrillic/space/punctuation marker pair 84 xx, the normalizer ends the current fragment and the CP932 parser produces one glyph-generation call. Therefore the normal one-pass text path can replace one ring slot after the current iteration's SPRT refresh; the alternate branch can perform up to four parser passes before the next refresh.

### 4. Visibility consequence

A glyph record overwritten by 0x800201D4 after the current iteration's 0x8001E880 pass cannot retroactively change the SPRT copy/OT primitive already prepared earlier in that iteration. The next repeat-loop iteration calls 0x8001E880 again, reads the updated record, writes the selected SPRT copy, and dispatches the queued glyph upload before entering the backend path.

Consequently, in the normal one-pass path, ring-slot reuse can appear as a progressive one-glyph-at-a-time change across successive render iterations. It is not necessary for the engine to erase or scroll the old sprite explicitly: the old packet record has been replaced, and the next refresh reconstructs that slot from the new glyph record. In the alternate multi-pass path, up to four text parser passes may be reflected by the next refresh; the exact active branch in the user's test is not established without a runtime flag/capture.

This timing is consistent with the reported gradual disappearance at the upper visible row when the 70-slot packet ring begins reusing row-2 packet slots near the end of row 3. It does not supply the missing exact per-row text counts.

### 5. Evidence boundary

**Confirmed from original MIPS call order:** runner refresh wrapper precedes text updater; 0x8001E880 SPRT/OT construction precedes 0x80012D80 callback dispatch and 0x80035250 backend path; 0x80093CE4 parser call occurs later in the same repeat iteration; normal branch calls once and alternate branch is bounded to four calls.

**Confirmed from existing parser/render disassembly:** the renderer consumes child glyph records and writes the selected SPRT copy; parser mutates those records/cursor afterwards; one custom 84 xx pair produces one glyph token.

**Open:** whether the user's run used the normal one-pass or alternate multi-pass branch, and the exact per-row glyph counts in the full four-row string.

No executable, EPICA, Resource120, translation, font, atlas, texture, or build-kit file was changed. Documentation only.

## 2026-12-19 — Actor-text updater uses separate packet rows, not the Event120 dialogue ring

This re-check addresses whether the second call to 0x80076AFC, which occurs after the dialogue parser in each repeat iteration, can overwrite the same 70 SPRT records as the dialogue.

### 1. Shared CTX packet allocator baseline

The original EXE context initializer 0x8001942C clears CTX+0x16 to zero at 0x80019498. Both context setup callers 0x80017940 and 0x800188EC then call 0x800193C0 immediately afterwards.

In 0x800193C0:
- 0x800193D4 loads packet base 250;
- 0x800193F0 calls 0x8001FE88 with capacity 4, with the delay slot storing 250 to CTX+0x16;
- 0x80019408 calls 0x8001FE88 with capacity 8 after the first allocation has advanced CTX+0x16 to 254.

The allocator 0x8001FE88 stores the current CTX+0x16 into the allocated child row+0x02, then advances CTX+0x16 by the requested capacity. Therefore, after context setup the two reserved rows occupy [250,254) and [254,262), and the next free packet index is 262.

### 2. Actor constructor allocates each string into its own child row

Resource-1 constructor 0x80077170 uses CTX=G+0x142C. For each descriptor:
- It first allocates a root child with capacity descriptor+0x10 (call 0x8001FE88 at 0x80077264).
- It loops descriptor+0x0A text entries.
- It calls 0x8002084C on each text pointer to count glyph tokens (0x800772D0).
- It passes that returned count to 0x8001FE88 (0x800772DC), then stores the returned child ID in actor-record+0x2CA+j*2 (0x800772E4).

The updater 0x80076AFC later reads those per-entry child IDs from actor-record+0x2CA+j*2 and passes them as a1 to 0x80020028 at 0x80076C44. It does not pass Event120 event-record0's child ID. The parser therefore writes into the actor descriptor's own child packet base/capacity.

### 3. Concrete main-menu descriptor allocation

The original EXE descriptor at VA 0x80059CC0 has:
- root child capacity D+0x10 = 0;
- six text entries D+0x0A = 6;
- pointer table 0x80059C74.

The six original CP932 strings have glyph counts 3, 5, 6, 4, 4, and 3, for a total of 25. If this descriptor is constructed after the shared CTX setup and before Event120 resets the allocator, its child packet ranges are exactly:

| Entry | Glyph count | Packet range |
|---|---:|---:|
| main-menu label 1 | 3 | [262,265) |
| main-menu label 2 | 5 | [265,270) |
| main-menu label 3 | 6 | [270,276) |
| main-menu label 4 | 4 | [276,280) |
| main-menu label 5 | 4 | [280,284) |
| main-menu label 6 | 3 | [284,287) |

This is a concrete example of actor text using packet slots outside the Event120 dialogue range. Other actor descriptors use the same allocator/child-ID mechanism; their exact ranges depend on which descriptors were constructed.

### 4. Event120 deliberately reuses a disjoint lower range

Event120 setup at 0x80092804 resets CTX+0x16 to zero, then allocates its two child rows:
- record0: capacity70, packet range [0,70);
- record1: capacity70, packet range [70,140).

Resetting the allocation cursor does not rewrite the already allocated actor child rows' stored packet bases. Thus the concrete main-menu actor rows [262,287) do not alias dialogue record0 [0,70). The reserved auxiliary ranges [250,262) also remain disjoint.

### 5. Actor updater cadence and parser scope

Event120 runner 0x800926C8 calls 0x80076AFC once before entering its repeat loop (0x80092724), then once after the dialogue text updater in each repeat (0x80092764).

Within 0x80076AFC, the only call to generic text parser wrapper 0x80020028 is at 0x80076C44 inside the actor-record state==1 branch. After processing its descriptor entries, that branch stores state 2 to actor-record+0x2B8 at 0x80076C88. The remainder of 0x80076AFC updates actor-child geometry/animation states; no additional 0x80020028 call occurs in the function.

Therefore any state-1 actor text already present at Event120 entry is parsed by the pre-loop 0x80076AFC call, before the first Event120 render refresh, and is transitioned to state2. The post-text-tick 0x80076AFC call does not repeatedly feed those same strings into the Event120 dialogue ring. More importantly, even when actor text is parsed, it uses its own child-row packet range rather than the dialogue's [0,70) range.

### 6. Updated conclusion and boundary

**Confirmed:** actor updater parses through separate child IDs; the main-menu descriptor's known packet ranges are [262,287); Event120 dialog record0 uses [0,70); auxiliary rows use [250,262); the pre-loop actor updater executes before first renderer refresh; the state1 branch changes to state2 after parsing.

**Open:** exact descriptors and child ranges active in the user's particular scene are not established. This audit excludes actor text as a writer to the Event120 record0 70-packet ring through the known 0x80076AFC path; it does not claim that every possible actor sprite is geometrically outside the dialogue rectangle.

No game binary, overlay, Resource120, translation, font, atlas, texture, or build-kit file was changed. Documentation only.

## 2026-12-19 — Exact per-loop parser cadence for Resource120 message state 3

The original Resource-1 message handler and original base-EXE parser were re-read together to identify exactly how many parser invocations can happen between two renderer refreshes.

### 1. The target text command always selects interpreter state 3

At 0x80092F98:
- 0x80092FA8 stores literal 3 to interpreter-state+0x04.
- The handler reads text-block index from command argument+1 and event-state index from argument+2, then calls resolver 0x800942F8.
- The user's scenario-0 command at Resource120+0x4C is 0A 01 02 00, so block2 is processed by the state-3 branch in 0x80093CE4.

### 2. State-3 branch uses the global bit 0x40 to select one or up to four parser calls

At 0x80093E30–0x80093ECC:
- It reads the 16-bit global word at 0x80063AA8 (0x80093E34) and tests bit 0x40 (0x80093E3C).
- If bit 0x40 is clear, it clears G+0x1450 and calls 0x800201D4 exactly once at 0x80093E60.
- If bit 0x40 is set, it clears G+0x1450, initializes a pass counter to zero, then calls 0x800201D4 at 0x80093EA8. It exits early if the parser returns 1 at 0x80093EB4; otherwise it increments the pass counter and repeats while the counter is below 4 (0x80093EBC–0x80093EC8).

Thus, per Event120 repeat iteration, state 3 performs either exactly one parser invocation or between one and four invocations. The multi-pass flag's producer/semantic name is not established by this static read; keep it labelled only as global bit 0x40.

### 3. Parser return value 1 specifically means the scroll is still in progress

In original base-EXE function 0x800201D4:
- When the vertical threshold is exceeded, event+0x16 is initialized from event+0x10.
- If the remaining scroll counter is nonzero, the function subtracts event+0x0E from child+0x12, decrements event+0x16, and branches to the common return with v0=1 at 0x800202B4–0x800202B8.
- If that decrement reaches zero, it clears event+0x14 and continues into normal text parsing instead of returning 1.

Therefore the state-3 multi-pass loop's comparison against return value 1 is a scroll-stall guard: while an animated scroll step remains pending, one parser call performs that scroll step and the loop does not try to parse more glyph fragments in the same repeat iteration.

### 4. Consequence for glyph production and visible ring replacements

For the original step=2/count=8 settings:
- The first seven parser calls during the scroll return 1, each performing one 2-pixel Y step and no glyph generation.
- The eighth applies the final step, clears the scroll counter, and continues into text parsing in that same call.
- With global bit 0x40 clear, that eighth repeat can parse one fragment. With bit 0x40 set, it may parse up to four fragments total during that repeat, subject to the 4-call bound.

For the atomic step=16/count=1 Resource-1 variant:
- The one parser call applies the full 16-pixel displacement, reaches zero, and continues to parse the next text fragment in that same call.
- With bit 0x40 set, the state-3 loop can then make up to three further parser calls in that same repeat iteration; with bit clear it stops after the first.

The text updater still runs after the current iteration's SPRT refresh. Consequently, one to four packet-record mutations made in a repeat are consumed by the next renderer refresh, not by the already prepared frame. The total 70-slot overwrite order is unchanged; only the number of replacements visible per refresh interval changes.

### 5. Evidence boundary

**Confirmed:** target block2 enters state3; global bit0x40 branch; normal one-call and alternate max-four-call paths; early exit on parser return1; parser return1 is issued while the scroll counter remains nonzero; final scroll step continues into parsing.

**Open:** no direct static store to the 16-bit word at 0x80063AA8 was found in the original EXE or Resource-1 in the bounded direct-address scan. Its writer and bit0x40's user-facing meaning remain unknown. Do not label it as a particular button, text-speed setting, or skip mode without more evidence.

No executable, EPICA, Resource120, translation, font, atlas, texture, or build-kit file was changed. Documentation only.

## Correction — startup explicitly initializes 0x80063AA8 to zero; runtime writer remains Open

A broader read of startup function 0x80012C40 corrected the earlier statement that no direct store to 0x80063AA8 had been identified.

### Confirmed startup stores

At the end of startup function 0x80012C40:

- 0x80012C90: LUI v0,0x8006.
- 0x80012C94: SH zero,0x3AAE(v0) → 0x80063AAE := 0.
- 0x80012C98: LUI v0,0x8006.
- 0x80012C9C: SH zero,0x3AB6(v0) → 0x80063AB6 := 0.
- 0x80012CA0: LUI v0,0x8006.
- 0x80012CA4: JAL 0x800300F0.
- Delay slot 0x80012CA8: SH zero,0x3AA8(v0) → 0x80063AA8 := 0.

The store at 0x80012CA8 is executed as the delay-slot instruction whether or not the callee changes other registers; the effective address is established by the immediately preceding LUI. This proves an explicit startup zero-initialization of the 16-bit word used by Resource-1's bit-0x40 test.

### Retraction and remaining boundary

**Retract:** earlier wording that “no direct static store to 0x80063AA8 was found” was too broad. The startup zero store at 0x80012CA8 is confirmed.

**Still Open:** which later path, if any, sets bit0x40 after startup. The bounded direct-address scan has not identified another absolute store to 0x80063AA8. This does not exclude pointer-indirect writes or a generic helper receiving the address as an argument. Do not conclude that the bit remains zero at Event120 entry, and do not assign it a user-facing key/speed meaning.

The separate masks table used by helpers 0x80016DFC and 0x80016E1C is not, by itself, evidence that those helpers modify 0x80063AA8; their callers and pointer arguments must be traced before making that link.

This correction supersedes only the prior “no store found” wording. The state-3 parser cadence and the return-1 scroll-stall behavior remain unchanged. No game code or assets were modified; documentation only.

## Correction — the 0x40 multi-pass condition is the first controller's Cross (X) button

The startup zero-store correction is now extended through the controller-state producer. This identifies the user-input condition tested by the state-3 parser loop.

### 1. Event120 refresh calls the controller-state decoder before the text tick

Inside base-EXE function 0x80019CE8, Event120 calls 0x80012D80 each repeat iteration. In 0x80012D80:
- The pad-state service calls 0x80013190 at 0x80012E50 with a0=0x80063990 and a1=0x80053558.
- A second call at 0x80012E60 passes a0=0x800639B2 and a1=0x80053574.
- The first pointer table begins with the address 0x80063AA8; the second begins at 0x80063AAA. The first is therefore the current 16-bit state word for controller port 0.
- The same 0x80012D80 call completes before Event120 runner reaches text updater 0x80093CE4 in that repeat iteration.

The 0x80013190 decoder reads the controller ID/type from its input structure. For the standard digital pad ID 0x41, the high nibble is4 and the digital-pad branch at 0x800131C4 is taken. It reads the two button bytes at input offsets +2/+3 and writes their active-high pressed state to the first pointer-table target at 0x80063AA8. In this branch, the old state is saved separately and the newly pressed transition bits are written through the next pointer-table entry at 0x80063AB6.

### 2. Byte order identifies bit 0x40 as Cross, not D-pad Down

At 0x800131D8–0x800131E8, the decoder forms the state word as:
"~((input[2] << 8) | input[3])".

The first digital-pad button data byte is the D-pad/Select byte; the second contains L2, R2, L1, R1, Triangle, Circle, Cross, Square. The original game's byte assembly puts the first byte in the high halfword and the second in the low halfword. This byte order is independently confirmed by the game's directional-input logic at 0x8001C1C0–0x8001C238: it tests 0x1000/0x2000/0x4000/0x8000 as the four D-pad directions, i.e. in the high byte of the stored state word.

Consequently, bit0x40 in the low byte is bit6 of the second controller data byte: **Cross (X)**. The controller protocol reference lists the second digital-pad data byte as L2/R2/L1/R1/Triangle/Circle/Cross/Square and notes that button lines are active-low: https://www.gamesx.com/controldata/psxcont/psxcont.htm (controller data table, page3). The decoder's NOR operation converts that active-low wire state to the game's active-high pressed-bit convention.

### 3. Meaning for Resource120 parsing

The state-3 loop at 0x80093CE4 tests 0x80063AA8 & 0x40 before choosing parser cadence. Since Event120 calls the pad decoder earlier in the same repeat:
- Cross/X not pressed: exactly one 0x800201D4 parser call per repeat iteration.
- Cross/X pressed: up to four calls per repeat iteration, with the existing early exit when 0x800201D4 returns1 during scroll.

Thus the multi-pass branch is a **Cross-button fast-text path**, not an unexplained engine flag and not a D-pad direction. With the atomic-scroll resource parameters, holding Cross can allow up to four glyph fragments to be parsed after the 16-pixel scroll step in one repeat; with the original 8-step parameters, each of the first seven scroll calls still returns1 and stops further parsing in that repeat.

### 4. Evidence boundary

**Confirmed from original EXE:** 0x80012D80 calls 0x80013190 with first-port state pointer table before 0x80093CE4; table entry0 points to 0x80063AA8; digital pad ID0x41 selects the active-low decode path; the code reverses the two button bytes into its 16-bit convention; 0x8001C1C0 uses the high byte for D-pad directions; state-3 parser tests low-byte bit0x40.

**Confirmed protocol mapping:** the second digital-pad data byte's bit6 is Cross/X. **Conclusion:** global bit0x40 is the first controller's Cross/X pressed state.

No game code or assets were changed; documentation only.

## 2026-12-19 — Cross fast mode processes up to four custom Russian glyph tokens per renderer interval

The original normalizer confirms the granularity of each call to 0x800201D4. This converts the state-3 four-call ceiling into a concrete per-render glyph-production bound for the custom Russian encoding.

### 1. One 0x84 xx marker pair ends one parser fragment

At 0x800202EC–0x80020418, 0x800201D4 copies source characters into its small temporary fragment buffer:
- For a lead byte in the 0x80–0x9F range, 0x8002031C reads the following byte and advances the source pointer by two.
- It copies both bytes to the temporary fragment at 0x80020340–0x8002034C.
- Except for the special Japanese 0x81 0x40 pair, it sets the fragment-stop flag at 0x8002033C.
- At 0x800203D8–0x800203DC, that flag exits the collection loop, and 0x80020480–0x80020490 calls 0x8001F1CC on the fragment.
- For the Russian map's 0x84 xx markers, the special 0x81 0x40 exception does not apply. Each marker pair therefore forms one parser fragment and reaches the CP932 parser as one character.

The original CP932 parser's 0x84 xx branch calls glyph generator 0x8001EDF4 once, so each such fragment returns one glyph packet. The custom space and punctuation markers use the same path. CR/LF controls are separate and do not produce glyph packets.

### 2. State-3 loop turns Cross into a maximum four-glyph-per-refresh cadence

The input path established in the preceding section updates first-controller Cross/X in 0x80063AA8 before the text tick:
- Cross released: the state-3 branch makes one 0x800201D4 call per Event120 repeat.
- Cross held: the state-3 branch makes one call and may make up to three more, maximum four, unless a call returns1 during a pending scroll.

For a run of custom 0x84 xx Russian glyphs with no line-control between the calls, that means:
- normal mode: at most one new Russian glyph fragment is parsed between renderer refreshes;
- Cross fast mode: at most four new Russian glyph fragments are parsed between renderer refreshes.

The parser call happens after the current iteration's SPRT refresh; all of these mutations are rebuilt into the selected SPRT copy at the next repeat's renderer refresh.

### 3. Scroll stalls cap the fast path even when Cross is held

In original Resource-1 settings step=2/count=8, the first seven calls at the fourth-row Y threshold each return1 after performing only one scroll step. The four-call loop breaks on that return, so it cannot consume further glyph fragments during those seven repeat intervals. On the eighth call, the final step reaches zero and parsing resumes; if Cross remains held, up to three additional custom glyphs can be parsed in that same repeat.

In the atomic step=16/count=1 variant, the first call performs the full displacement and continues parsing; the three extra Cross passes can then run in that same repeat, up to four marker fragments total.

### 4. Consequence for the observed second-row loss

With illustrative L1=19, L2=40 and L3=40:
- The first row-2 packet replacement occurs at global glyph90 (row3 glyph31).
- By the end of row3, ten row-2 packet slots have been replaced.
- Row4 replaces the remaining 30 row-2 slots through approximately its glyph30.

In the normal path, those 40 replacements can be reflected one at a time over successive render refreshes. With Cross held and no scroll stall, they can be reflected up to four at a time. The ring-slot order and final overwritten glyph set do not change; only the pace at which replacement records are generated and become visible changes.

For original eight-step scrolling, the row-4 transition inserts seven no-glyph refresh intervals between the last row-3 glyphs and the next parse, while the atomic variant has no such seven-interval pause. The exact screenshot run's Cross state and precise line counts remain unknown; this section gives the verified input-dependent cadence and an illustrative ring model, not an asserted capture measurement.

### 5. Evidence boundary

**Confirmed from original EXE:** 0x80–0x9F lead-byte normalizer copies a two-byte character; 0x84 xx stops fragment collection after that pair; 0x8001F1CC routes each pair through one glyph-generator call; 0x80093CE4 normal/cross paths run one/max-four parser invocations and early-exit on return1; render refresh precedes the parser.

**Open:** exact user-tested per-row token counts and whether Cross was held in the reported run.

No game code or assets were changed; documentation only.

## 2026-12-19 — Russian row-capacity estimate refined from all saved translation seeds

The exact user-tested four-row string is still absent, but the row-width estimate can be refined from the full Russian seed corpus in the authoritative Library build kit rather than relying only on a generic average.

### 1. Corpus and metric inputs

Read all translated records from the five seed JSON files in EsVb_RU_FULL_BUILD_KIT_ID120_SEED_IMPORT_FIXED.zip:
- seed/0120.json
- seed/0481.json
- seed/0482.json
- seed/0483.json
- seed/0647.json

These contain 112 translated message records and 256 nonempty translation lines after splitting explicit line breaks. The 88-row RU_CP932_88_metrics.csv covers 66 Cyrillic characters and 22 custom marker aliases. For the corpus width sum:
- every mapped Cyrillic/marker character uses its actual advance_px plus the confirmed +1 context bias;
- raw ASCII quote and digits use the preserved original ID5 default advance12 plus the same bias;
- line controls are excluded from glyph counts/widths.

Across 4,271 counted glyphs, the effective weighted average is 5.94 px/glyph. Restricting to the 104 lines with at least20 glyphs gives 5.90 px/glyph; the 33 lines with at least30 glyphs give 5.86 px/glyph. The longest manually wrapped corpus lines include:
- 41 glyphs / 240 px (fits the 248-pixel pen budget);
- 42 glyphs / 253–257 px (exceeds the budget; at most40 glyphs fit for those particular compositions).

### 2. Updated practical row estimate

The 248-pixel available pen distance divided by the long-line weighted mean5.86 gives about42.3 average glyph steps, but actual per-character combinations vary. The corpus therefore supports a practical estimate of about40–42 glyphs for a full-width Russian row. It does not justify a universal fixed count: a line with more wide characters/quotes can fit fewer; one with many narrow letters, spaces and punctuation can fit more.

This replaces the broader 39–43 estimate as the more representative planning range, while retaining it as a possible outer range for unusual letter combinations. This is still a corpus-based estimate, not the exact user's runtime line count.

### 3. Refined ring-overwrite interval

For row2 and row3 lengths L2/L3 between40 and42:
- first row2 slot is overwritten at row3 local glyph 71-L2, i.e. row3 glyph31 to29;
- by row3 completion, max(0,L2+L3-70) row2 glyphs are replaced, i.e. about10–14;
- after row2 is moved to the upper visible position, row4 replaces the remaining row2 slots through approximately its glyph 70-L3, i.e. glyph30 to28 for L3=40–42.

Cross/X fast mode can generate up to four of those replacement glyphs per renderer interval (unless the scroll-stall return breaks the loop); with Cross released, the normal state-3 path generates one per interval. This changes the apparent speed of progressive loss, not the final set of ring slots overwritten.

### 4. Important input limitation

All five seed files were compared across the archived build kits. The index-2 translation in seed/0120.json is identical in each; it is the old three-line/two-break draft, not the user's explicitly reported three-break/four-row test. No saved seed variant inspected so far contains that exact four-row text. Do not substitute any of these corpus messages for the user's text.

No executable, EPICA, Resource120, translation, font, atlas, texture, or build-kit file was changed. Documentation only.

## 2026-12-19 — LF row step and stationary DR_AREA clip independently checked

The original CP932 parser and renderer were re-read to test whether clipping itself could selectively remove the first glyphs of row2.

### 1. Explicit LF advances the text pen by exactly 16 pixels

In original function 0x8001F1CC:
- LF branch begins at 0x8001F34C.
- It reads current CTX text-pen Y from CTX+0x1A and line advance from CTX+0x28.
- It adds the line advance and stores the result back to CTX+0x1A at 0x8001F358–0x8001F364.
- It resets CTX+0x18 (pen X) to CTX+0x24 at 0x8001F35C.
- This branch does not call glyph constructor 0x8001EDF4.

Event120 context initialization sets CTX+0x28=16, so each explicit LF advances one row by16px and does not consume a glyph packet. CR takes the non-glyph control path.

### 2. Glyph sprites move; the child DR_AREA is built from separate fixed fields

In original renderer 0x8001E880:
- Child+0x10 and child+0x12 are loaded as the child-layer X/Y translation and added to each glyph packet's local XY before the selected SPRT copy is written (0x8001E9E4–0x8001E9F8).
- The child DR_AREA packet is assembled separately from the child rectangle fields at +0x18/+0x1C (0x8001EA98–0x8001EAB4).
- The DR_AREA construction does not add child+0x12 to its rectangle coordinates. The only visible Y adjustment in that path is the +0xF0 framebuffer-page offset when selector0 is active.

Therefore the text scroll moves every glyph sprite vertically while the clip rectangle itself remains at its stored coordinates. The caller supplies rectangle-like values (0,19,320,221) to 0x8002077C during record0 setup, but this note does not reopen that helper's internal stores; do not claim a precise top/bottom interpretation beyond the caller arguments and renderer consumer.

### 3. What clipping can and cannot explain

A stationary vertical clip can progressively clip the departing speaker row as the whole child layer moves upward. Once the second text row moves to the former first-row Y position, it is visible within the same fixed clip. That matches the observed row transition.

The clip rectangle is not a glyph-level horizontal eraser: it does not change the child packet cursor, packet records, per-glyph X values, or replace a row's leading glyph slots. The selective loss of row2's first characters is still explained by the 70-slot packet ring reusing row2's packet records. The clip explains which vertically translated row is currently visible; it is not an independent mechanism for selectively deleting the first symbols of that row.

### 4. Combined four-row timeline

For explicit line step16, row pen origins are 19,35,51,67:
- row2 begins at Y35 and its packet slots start being reused near row3 glyph29–31 for the corpus-based L2=40–42 estimate;
- by row3 completion, roughly10–14 leading row2 packet records have been replaced;
- row4 starts at Y67 and triggers the -16 scroll; row2 moves from Y35 to Y19 and becomes the upper visible row inside the stationary clip;
- row4 then replaces the remaining row2 packet records through approximately row4 glyph28–30.

With original step2/count8 parameters, row4's first glyph is delayed until the eighth parser call completes the scroll. With atomic step16/count1, the scroll and first row4 parse occur in the same parser invocation. Neither changes the ring slot sequence.

### 5. Evidence boundary

**Confirmed from original EXE:** LF sets penX back to CTX+0x24 and increments penY by CTX+0x28=16; LF/CR do not call the glyph constructor; renderer adds child translation to each SPRT's local XY; DR_AREA is constructed from child+0x18/+0x1C without the child Y translation.

**Caller-side only:** record0 setup passes (0,19,320,221) to the still-closed 0x8002077C helper. Exact mapping of those four arguments into clip edges is not asserted here.

No game code or assets were changed; documentation only.

## 2026-12-19 — Active-child list traversal and OT insertion do not alias dialogue packet records

The context allocator, child-list initializer, renderer traversal and ordering-table helper were re-disassembled together to check whether child ordering could itself redirect or overwrite the Event120 dialogue glyph records.

### 1. Context child list is a mapping table, not a shared glyph ring

At context setup, 0x8001E644:
- reads the child-list capacity from CTX+0x06;
- initializes the first byte of each 0x40-byte child-list entry to 0xFF (free marker);
- clears the allocator manager's active-list serial counter at manager+0x10;
- initializes child row descriptors and their draw-record pointers separately from the packet-record base values.

Allocator 0x8001FE88 creates a child row in a free 0x40-byte descriptor slot. It stores that row's packet base at child+0x02, active glyph count0 at child+0x04, and its allocated capacity at child+0x06. Separately, it records the child-slot mapping in the active-list entry at +0x16 using manager+0x10 as the list-entry serial, increments that serial, and searches for the next free descriptor slot. The returned child ID identifies the child row descriptor; the packet base is a separate field inside that descriptor.

### 2. Renderer scans active-list entries in reverse allocation order

At 0x8001E880:
- It reads the list capacity from CTX+0x06 and begins at entry index capacity-1.
- For each list entry it reads the child-slot mapping from entry+0x16.
- A mapping of -1 is skipped; otherwise the renderer resolves the child descriptor by that child ID.
- It reads child+0x02 packet base, child+0x04 active glyph count, child+0x10/+0x12 screen translation and child+0x14 renderer state.
- It updates the selected 0x14-byte SPRT copy only for the active glyph count; that count is capped by child+0x06 in parser 0x800201D4.
- It then adds that child's DR_AREA and advances to the next active-list entry.

Thus the renderer visits populated list entries in descending list-serial order. It does not derive packet indices from list position or from the numeric child ID; it always uses the resolved child descriptor's own packet base and active count.

### 3. OT insertion prepends primitives but does not mutate their glyph data

Helper 0x80033DA0 (used by 0x8001E880 for both SPRTs and DR_AREA) performs a standard ordering-table prepend:
- It copies the current OT head's low24-bit address into the new primitive's low24-bit tag.
- It writes the new primitive address into the OT head's low24-bit link.
- It has no search, de-duplication, packet-index rewrite or child-row merge.

All active child rows contribute to the same OT head passed to 0x8001E880. This can affect primitive ordering and, if two rows geometrically overlap, which sprite appears in front. It does not change the child packet records or make one row use another row's packet base.

### 4. Packet-range consequence for the Event120 message

For the selected block2 event record0:
- dialogue child packet range is [0,70);
- second Event120 child range is [70,140);
- reserved auxiliary ranges are [250,254) and [254,262);
- actor descriptor text allocations made after the two auxiliary reservations use packet bases from the next free index (262 or higher) until Event120 resets only CTX+0x16 to0;
- resetting CTX+0x16 and allocating Event120 rows does not rewrite the stored packet base in those earlier actor child descriptors.

Therefore the known child-list/renderer traversal cannot make those actor rows rewrite the dialogue's [0,70) records. They remain distinct child descriptors and distinct glyph packet ranges even though all are refreshed into one OT.

### 5. Remaining visual-overlap boundary

The OT prepend order means separately allocated actor/menu sprites could still visually cover a dialogue glyph if an independently active child has overlapping screen coordinates and clip. That would be a separate drawn primitive, not a rewrite of the dialogue's packet slot. The exact active actor descriptors and their screen rectangles in the user's particular scene are not established by this static audit, so global geometric overlay is not claimed to be excluded.

**Conclusion:** child-list order and OT prepend semantics do not provide an alternative explanation for the dialogue ring's selective row2 packet replacement. They confirm that packet-range ownership is separate from renderer traversal order; possible unrelated sprite overlap remains a bounded, separate Open item.

No game code or assets were changed; documentation only.

## 2026-12-19 — Explicit CR/LF does not reset or advance the Event120 packet cursor

This final cursor audit follows the parser return value back into the event record, using the original EXE instructions rather than inferring behaviour from the text format.

### 1. Glyph count returned by the CP932 parser

In original function 0x8001F1CC:
- The glyph counter is initialized in register s4=0 at0x8001F1E4.
- The CP932 two-byte glyph path calls 0x8001EDF4 and increments s4 at0x8001F29C.
- The single-byte glyph lookup path also calls 0x8001EDF4 and increments s4 at0x8001F304.
- The LF branch at0x8001F34C–0x8001F364 only resets pen X and advances pen Y; it does not increment s4 and does not call 0x8001EDF4.
- CR follows the non-glyph control/ignore path and also does not increment s4.
- The function returns s4 in v0 at0x8001FA0C.

Thus, for the custom Russian 0x84 xx markers, each two-byte glyph call contributes1 to the returned glyph count; explicit CR and LF contribute0.

### 2. Event cursor update uses only that returned glyph count

In 0x800201D4:
- The event packet cursor is initialized from child+0x02 only when event+0x12 is the -1 sentinel (0x80020214–0x80020230).
- After the call to 0x8001F1CC at0x8002048C, the returned glyph count is added to event+0x12 at0x800204DC–0x800204E8.
- The cursor is compared against child+0x02+child+0x06 and wrapped to child+0x02 only when it reaches the allocated end (0x800204EC–0x80020510).
- The LF/CR handling is inside 0x8001F1CC, which receives no event-record pointer and has no access to event+0x12. It cannot reset that cursor.

Therefore CR/LF changes the pen row but leaves the packet cursor unchanged. All four explicit text rows use the same sequential 70-packet ring for the selected event record.

### 3. Exact ordinal matrix for the refined 40–42 glyph row estimate

For the common case where the speaker row remains19 glyphs (the archived index2 speaker string is19 tokens), and rows2/3 are each40–42 tokens:

| L2 | L3 | First row2 slot replaced | Row3 glyph where loss begins | Row2 slots lost by row3 end | Last row2 slot replaced in row4 |
|---:|---:|---:|---:|---:|---:|
| 40 | 40 | global90 | 31 | 10 | row4 glyph30 |
| 40 | 42 | global90 | 31 | 12 | row4 glyph28 |
| 42 | 40 | global90 | 29 | 12 | row4 glyph30 |
| 42 | 42 | global90 | 29 | 14 | row4 glyph28 |

This is conditional on L1=19 and the corpus-based L2/L3 range, not a reconstruction of the unavailable user string. The formula remains general:
- first row2 slot overwrite: global ordinal L1+71;
- row3 local position: 71-L2;
- row2 slots overwritten by row3 end: max(0,L2+L3-70);
- last row2 slot overwrite in row4: row4 local position 70-L3.

### 4. Combined screen timeline

The line pen origins are19/35/51/67 because LF adds16. Row2's leading packet slots start being reused near the end of row3 while row2 is still at its second-row Y origin. When the fourth row is requested atY67, the vertical scroll moves row1 out and moves row2 into the upper visible position. Row4 then replaces the remaining row2 packet slots near its glyph28–30 for the 40–42 range.

The packet overwrite is therefore already underway before row2 becomes the top visible line; it continues after the scroll. The clip determines which vertical row is visible, but CR/LF does not reset the ring and the scroll does not change ring indices.

### 5. Evidence boundary

**Confirmed from original EXE:** 0x8001F1CC glyph counter increments only on glyph-constructor branches; LF/CR do not increment; return v0 is the glyph count; 0x800201D4 advances event+0x12 by that count and only wraps at child range end; line controls have no event cursor reset path.

**Estimated/conditional:** row2/row3 lengths40–42 from the saved Russian corpus; L1=19 only if the speaker string remains the archived index2 speaker line. The user's exact four-row text is still unavailable.

No game code or assets were changed; documentation only.

## Current consolidated state — 2026-12-19 (supersedes earlier contradictory checkpoints)

This is the current evidence summary for the user's reported Resource120 block2 test. Earlier dated checkpoints remain in the file as a research history; where they conflict with the statements below, the later corrections in this consolidated section control.

### Confirmed

1. **Actual command / row ownership.** Resource120 scenario0 command at offset0x4C is 0A 01 02 00: actor selector1, text block2, event-state record0. It is not event record5. Setup allocates record0's child packet range [0,70). Resolver lifecycle helper 0x800205A8 preserves that child ID, clears its active count and child Y translation, restores saved pen coordinates, and writes -1 to event+0x12. The parser's first-use path initializes event+0x12 from child+0x02, so the message begins at the row's packet base.

2. **Ring and line controls.** event+0x12 is the glyph packet cursor; child+0x12 is the screen-Y translation. The first is advanced by the glyph count returned from 0x8001F1CC and wraps at child base+capacity70. CR/LF does not reset or advance it: LF resets penX and advances penY by16; CR is a non-glyph control. The custom Russian CP932 marker pair 84 xx produces exactly one glyph packet.

3. **Vertical movement.** The four explicit rows begin at pen Y19/35/51/67. Row4 crosses the Event120 threshold66 and initiates the -16px layer shift. Original Resource-1 parameters step2/count8 produce seven scroll-only parser returns and a final eighth call that scrolls and resumes parsing. The atomic Resource-1 variant step16/count1 performs the shift and resumes parsing in one call. The renderer translates glyph SPRTs by child+0x12 but builds DR_AREA separately from child+0x18/+0x1C; the clip is not translated with the glyph layer. Exact internal clip stores of 0x8002077C remain closed.

4. **Renderer timing and input cadence.** In each Event120 repeat, renderer refresh/backend path 0x80019CE8 runs before text updater 0x80093CE4. Newly changed packet records therefore become visible on the next renderer refresh. State3 parses one fragment per repeat with controller0 Cross/X released and up to four when Cross/X is held; a return1 during pending scroll stops the multi-pass loop. One custom 84 xx marker is one glyph per parse invocation.

5. **Packet ownership / actor rows.** Event120 dialogue row0 is [0,70), row1 is [70,140); auxiliary rows are [250,254) and [254,262). Actor text rows allocated after the auxiliary reservations use packet bases >=262 until Event120 resets only CTX+0x16; earlier child descriptors keep their stored bases. Actor updater 0x80076AFC uses its own per-entry child IDs and does not write into the dialogue [0,70) records. Renderer child-list order and common OT insertion do not merge packet ranges.

### Derived, not exact runtime counts

The saved five-seed Russian corpus provides 4,271 counted glyph tokens. Weighted effective advance is 5.86px/glyph for its longer rows; 248px of pen budget therefore supports about40–42 glyphs in a typical full-width Russian row, depending on character mix. This is a corpus estimate, not the user's exact four-row text.

For row2/row3 lengths L2/L3=40–42:
- first row2 slot is replaced at row3 position71-L2 = glyph29–31;
- row2 slots replaced by row3 completion = max(0,L2+L3-70) = about10–14;
- row4 replaces the remaining row2 slots through local glyph70-L3 = glyph28–30.

If row1 is the archived speaker line with19 glyph tokens, the first row2 overwrite is global glyph90. The user's exact speaker/text line counts are not present in the Library archive, so this is conditional, not a claimed runtime trace.

### Explicit retractions / superseded hypotheses

- **Event record5 / script3:** wrong command interpretation. Block2 is scenario0 offset0x4C, event record0; any record5/block2 conclusions are retracted.
- **Auxiliary packet overlap / first-four-glyph overwrite / OT cycle:** false. Aux packet ranges start at250 and254, not0; both auxiliary rows have zero active glyphs during this Event120 instance. Their known paths do not overlap [0,70).
- **Page double-buffer mismatch / stale SPRT copy:** false. The selector/page-offset mapping is intentional ping-pong rendering.
- **43-entry atlas range queue overflow:** not the observed mechanism; Event120's per-render one-shot upload callback drains it before the backend submit.
- **81-token four-line fixture:** not the user's reported full-width test. Its 11-packet prefix overwrite cannot be used to rule out row2 loss in the longer three-break test. The archived 82-token seed is a distinct three-row/two-break reference fixture only.
- **Global 0x40 unknown / possible D-pad:** superseded. The bit is controller0 Cross/X held, decoded before the state3 text tick. Startup initially zeros the word, then the controller decoder updates it each repeat.
- **Actor text sharing packet indices:** false for known child rows. Shared CTX/OT does not mean shared packet range; separate geometry overlap by an independently active sprite remains a separate Open question.

### Still Open

- The exact four-row translation and per-row token counts used in the user's reported run are absent from Library files. All inspected kit variants share the same old three-row index2 seed.
- Whether Cross/X was held in that exact run is unknown; this affects the rate (up to1 vs up to4 glyph fragments per renderer interval), not the ring overwrite order.
- Exact active actor/menu child rectangles in that runtime scene are unavailable. Geometric overlay by an independent sprite is not globally excluded, but no known actor child reuses the dialogue's [0,70) packet records.
- 0x8002077C's internal mapping of caller-supplied rectangle arguments remains uninspected. Do not claim exact stored clip edges from the call alone.

No game code, executable, overlay, EPICA, Resource120, translation, font, atlas, texture, or build-kit file was changed during this investigation. Only documentation checkpoints were committed.

## 2026-12-19 — One ring slot owns both its 44-byte draw record and its atlas upload tile

A final instruction-level pass ties the event cursor to both the draw-record pointer and the GPU atlas upload destination. This confirms how reusing a 70-slot index replaces the old glyph's position and image together.

### 1. Parser selects the draw record by event cursor

In original 0x800201D4, before calling CP932 parser 0x8001F1CC:
- 0x80020444 reads the current dirty-range manager count.
- 0x80020444–0x80020460 reads event+0x12 and computes 44*cursor.
- 0x80020460 loads CTX+0x34 (the draw-record pool base).
- 0x80020468 adds the offset and stores the result into manager+0x04, the active draw-record pointer.
- 0x80020470–0x8002047C also stores the same event+0x12 cursor as the start of the pending atlas-upload range.
- 0x8002048C calls 0x8001F1CC; its returned glyph count is stored as the range count and the manager queue count is advanced at 0x80020494–0x800204AC.

For this Event120 row, the event cursor is the packet slot number. The same value selects the 44-byte record and identifies the atlas upload start.

### 2. Glyph constructor overwrites that record's pen position and stages the new bitmap

Original constructor 0x8001EDF4:
- Reads the 84-byte-per-glyph staging pointer from manager+0x08 (0x8001EEF8).
- Decodes/copies the requested ID5 glyph bitmap into that staging area. Its cursor is advanced by 84 bytes and written back to manager+0x08 at 0x8001EF40–0x8001EF50.
- Reads the active draw-record pointer from manager+0x04 at 0x8001EFEC.
- Stores the current CTX pen X from CTX+0x18 into draw-record+0 at 0x8001EFF8.
- Stores current CTX pen Y from CTX+0x1A into draw-record+2 at 0x8001F008.
- Advances manager+0x04 to the next 44-byte record at 0x8001F0C0–0x8001F0D0.

Thus when the event cursor wraps to a previous slot, the constructor writes the new glyph's local pen X/Y into the same draw record previously used by the overwritten glyph. The image bytes for the new glyph are staged for upload.

### 3. Atlas uploader maps the same ring index to the destination VRAM tile

Original 0x8001EBDC reads each queued pair from manager+0x18:
- start packet/glyph slot from entry+0;
- glyph count from entry+2.
- It divides the start slot by18, obtains the column quotient and row remainder, and limits each upload piece to the remaining slots before the next 18-entry boundary (0x8001EC64–0x8001ECA8).
- It calculates the destination rectangle from the slot quotient/remainder and the context's atlas origin fields, then calls LoadImage 0x80031348 at 0x8001ECE4.
- The staging source pointer advances by 84 bytes per uploaded glyph at 0x8001ECF4–0x8001ED0C.

The upload destination is therefore derived from the exact same start slot that 0x800201D4 used to choose the draw record. A reused ring slot replaces the bitmap in that slot's atlas tile as well as replacing its draw-record local position.

### 4. Renderer consumes the replaced record and matching atlas cell

Original 0x8001E880:
- Resolves a child descriptor and reads child packet base+0x02 and active count+0x04.
- Computes the draw-record address as CTX+0x34 + 44*packetIndex.
- Reads local X/Y from draw-record+0/+2 and adds child+0x10/+0x12.
- Writes the resulting screen coordinates into the selected SPRT copy at +0x08/+0x0A (0x8001E9E4–0x8001E9F8).
- Inserts that selected SPRT copy into the current OT.

The renderer refresh occurs before the text tick. Therefore, after a glyph overwrites a ring slot, the next repeat refresh uses the new pen coordinates and the next one-shot atlas flush uploads the new glyph bitmap to that same slot's texture cell before backend submission.

### 5. Direct consequence for the user's row2 prefix

When the cursor wraps during row3:
- the row2 draw record at the reused packet index receives row3's pen coordinates;
- the atlas tile associated with that packet index receives row3's glyph bitmap;
- the next renderer refresh draws the replacement glyph at row3's coordinates, not at the old row2 position.

When row4 continues the wrap, the same paired replacement removes the remaining row2 records. The engine is not fading out or individually clearing the old row2 symbols: the draw record and its corresponding glyph tile have both been reassigned to later text.

This closes the mechanism that turns the 70-slot ring arithmetic into visible left-to-right loss. The exact number of row2 symbols lost in the user's test still depends on the unavailable four-row string; use the parameterized formulas and corpus-based estimate rather than inventing a fixed count.

### 6. Evidence boundary

**Confirmed from original EXE:** event cursor selects CTX+0x34+44*cursor and the atlas upload range start; constructor stages a new glyph bitmap and writes current pen X/Y into that draw record; uploader maps the same range start to VRAM atlas coordinates and consumes 84 bytes per glyph; renderer reads the replaced record coordinates and uses the selected SPRT copy.

No game code, executable, overlay, EPICA, Resource120, translation, font, atlas, texture, or build-kit file was changed. Documentation only.

## 2026-12-19 — Saved screenshot inventory does not contain the user's four-row test input

The available Library screenshots and screenshot archives were inspected visually to check whether they could supply the missing line lengths or runtime sequence.

- Screenshot_5.webp and Screenshot_14.webp both show the same old index-2 message: speaker "Имперский солдат 2:" followed by two dialogue rows ("Похоже, в этой деревне из Нейро-мехов" / "есть только эти две машины"). They are a three-row/two-break reference, not the user's explicitly reported four-row/three-break test.
- Screenshot_23.webp shows a different two-row dialogue panel with visibly overlaid/corrupted glyphs. It does not show the target block2 wording or the row3-to-row4 scroll transition.
- Screenshot_13.webp, Screenshot_21.webp and Screenshot_22.webp are glyph/sample-sheet previews, not a runtime four-row dialogue capture.
- Screenshot_.zip contains two menu screenshots (43/44), and Screenshot_20.zip contains a pixel-glyph close-up; neither supplies the target four-row text or runtime sequence.

**Conclusion:** no inspected saved screenshot or screenshot archive contains the exact user-tested four-row text or an unambiguous before/during/after sequence for its second-row loss. The archived three-row images must not be used to assign L1/L2/L3/L4 to the reported test. Continue to report the ring mechanism and parametric formulas, not an exact number of missing characters.

No game code or assets were changed; documentation only.

## 2026-12-20 — Event record 5 cursor field reset stores identified

A follow-up raw-instruction scan located two reset paths for the packet cursor of the actual text-block-2 event record:
- Record 5 base is G+0x14AC+5*24 = G+0x1524; record +0x12 is G+0x1536.
- Resource-1 function 0x80080368 loads global G from 0x80066628 and clears G+0x1536 at 0x800803D4. Its main-EXE caller is 0x8001B5C4.
- Resource-1 function 0x80094D28 also loads G from 0x80066628. Its A0=0 branch clears G+0x1536 at 0x80094DA4; its A0=1 branch clears it at 0x80094FD0. Caller 0x800937BC passes a sign-extended byte from the current script-state pointer.

The resolver 0x800942F8 later calls the still-excluded 0x800205A8 on record 5 before the per-frame parser uses it. So these are confirmed reset values, not yet the final cursor value at the exact parser call. Record 5 +0x08 child ownership also remains Open. No packet-capacity modification is justified.


## 2026-12-20 — Resource120 record-5 cursor assignment branches expanded

The complete function `0x80080368` was decoded beyond its early cursor-clear instruction:

- `0x80080380` loads global G from `0x80066628` into s0.
- `0x800803D4` clears G+0x1536.
- Main-EXE caller `0x8001B5C4` reaches it after `0x8007C83C` returns zero and updates a selected actor record/flags.
- Same function later calls `0x800800C8`. If the first call returns 2 and delta s2 is zero, `0x80080584` writes 1 to G+0x1536. A second call may write its returned value 1 at `0x8008065C` if it returns 1 and s2 is zero.

Thus the early zero is not necessarily the function's final cursor value. Helper semantics and scene-specific branch values remain Open. Additional matches at 0x8007AB70/ABA0/AD04 and 0x80088224/88344 remain candidate references because their base-register identity has not been proven to equal G/event record 5. The excluded 0x800205A8–0x8002077C helper was not inspected. No ring capacity change.


## 2026-12-20 — Raw command bytes re-confirm scenario-0 / record-0 ownership

Re-extracted original Resource120 from the original EPICA archive. Resource SHA-256 is e9e2b0105e6580b24b5a543668489c0b814ba86c484cff42880757642dfcaae0. Raw bytes at offset 0x4C are 0A 01 02 00, selecting actor1, text block2 and event-state record0. The different bytes 0A 02 05 00 at offset 0xAB belong to another script.

The user-relevant Event120 setup therefore uses record0 at G+0x14AC and its first child range [0,70), not record5. Earlier 2026-12-20 trace of record5 cursor writes is a valid but unrelated scenario and should not be used as evidence for the reported missing prefix.

Prior allowed, narrowly scoped analysis already confirmed the block-2 resolver's 0x800205A8 lifecycle call preserves record0's child ID and sets event+0x12 to the -1 first-use sentinel; parser then initializes its cursor from child+0x02 (base0). Keep the broader helper implementation range outside this evidence boundary closed.

## 2026-12-20 final code checkpoint — 160-slot visible-window ring

This is the current implementation state and supersedes the prior analysis-only 70-slot conclusions above.

- Target remains Scenario0 command Resource120 +0x4C = 0A 01 02 00, text-block2 / event record0. The previously documented child ID and packet cursor lifecycle evidence remains valid; no additional reverse pass or entry into 0x800205A8–0x8002077C was required.
- The first Event120 allocator count at Resource-1 +0x26A30 is now patched from70 (0x24040046) to160 (0x240400A0). First allocator call +0x26A5C and second call +0x26AE4 are exact guards; second child capacity at +0x26AD0 remains70.
- Effective child packet ranges are record0 [0,160) and record1 [160,230), total230 of288 persistent draw-record/atlas metadata slots. Existing auxiliary ranges [250,254) and [254,262) and actor ranges from262 are disjoint.
- The descriptor's160×84-byte glyph image staging area is transient source memory drained by the established upload path; it is not the 288-slot live draw-record/atlas pool. The capacity extension therefore uses two independent bounds: staging data is short-lived, and persistent indices remain below288.
- Measured workload for the target layout is about19 glyph tokens for the speaker prefix plus three Russian rows of about40–42 tokens each: roughly139–145 packet slots, leaving15–21 within the160-slot ring. Under that estimate, the four-row message completes without wrapping over its opening glyphs; the row4 threshold scroll also shifts the oldest line offscreen. Exact later test text is not archived, so longer lines may exceed the capacity.
- Integrated into the existing two root BATs via workflow_two_bat.py; no new BAT. epica_tool.py pack adds --event120-dialogue-ring-160 and validates both allocator calls, the unmodified second70, the changed first160, and idempotence. The packed verifier models only these explicit Resource-1 words plus the separate atomic-scroll words.
- Tests: focused patch5/5, packed model4/4, EPICA36/36, font18/18, py_compile passed. Original EPICA container smoke: both Event120 verifiers PASS, selftest all73 known outer LZSS profiles PASS, re-unpack byte comparison702/702 PASS.
- Actions: package run 50559534181 passed Windows-smoke and package jobs; Japanese resource-LZSS workflow PASS; proportional-font test run 50559333325 PASS.
- Latest complete build-kit artifact ID 17338297038, 76 files, exactly the two root BAT files, ZIP CRC PASS, SHA-256 6d7379d8b1facd98fa486705f857a1fea8c36405362119c606626b7cb6741d7d.
- Still Open: run the updated package in the user's Windows game and verify the long four-row battle message visually. The build/container tests do not establish physical gameplay behaviour. No glyph BMP, metric CSV, translated seed, Resource120 text payload, main EXE or other game resource was changed by this patch.

See docs/RESOURCE120_VISIBLE_WINDOW_RING_FIX_2026-12-20.md.
