# Resource120 child-ring ownership recheck — 2026-12-20

## Result

The previously published 82-glyph / 70-packet overwrite arithmetic is not enough to prove the user's screenshot. The original seed text count and the existence of two Event120 70-entry allocations are confirmed, but the event-state record that selects text block index 2 is record 5, and its child-row index and initial cursor are still unproven.

No capacity patch is justified yet.

## Confirmed original-byte findings

### Descriptor allocation sizes

Base EXE SHA-256: `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`, load base `0x80010000`, payload begins at file offset `0x800`.

At `0x8001E548`, the constructor allocates:

- a 196-byte descriptor/context;
- `84 * descriptor+0x04` bytes of glyph tile source storage;
- `44 * descriptor+0x08` bytes of child-entry metadata;
- `64 * descriptor+0x06` bytes of child records.

Two base-EXE initializers set the following values:

| Initializer | +0x04 | +0x06 | +0x08 |
|---|---:|---:|---:|
| `0x80016654` | 128 | 32 | 288 |
| `0x8001942C` | 160 | 32 | 288 |

These are allocation counts, not arbitrary labels: the byte-size formulas are visible in the delay slots at `0x8001E588`, `0x8001E5B0`, and `0x8001E5C8`.

### Child allocator semantics

At `0x8001FE88`:

- `CTX+0x30` identifies the next 64-byte child-record slot;
- `CTX+0x38` is the child-record array;
- child-record `+0x02` receives the current `CTX+0x16` tile/packet base;
- child-record `+0x06` receives the requested count;
- `CTX+0x16` advances by that requested count;
- the 64-byte record allocator advances separately.

This separates the 32-record child descriptor pool from the glyph tile capacity and from the 288-entry, 44-byte metadata array.

### Event120 setup

At Resource-1 `0x800927B8`:

- event objects are located at `G+0x14AC` and `G+0x14C4`;
- both store the same context pointer `G+0x142C`;
- `CTX+0x16` is reset to zero;
- two child allocations request 70 each, at `0x80092814` and `0x8009289C`.

Those two allocations therefore reserve `[0,70)` and `[70,140)` in that context's tile/packet index space. This only describes the two initialized Event120 child records; it does not identify which one is selected by every event-state record.

### Actual event-state record for text block index 2

Resource120 script 3 has command bytes `0A 02 05 00` at resource offset `0x00AB`:

- command byte +1 selects text-block index 2;
- command byte +2 selects event-state record 5.

Resolver `0x800942F8` stores the selected string pointer in record `G+0x14AC+24*5`. The per-frame updater later passes the same record to `0x800201D4`. That parser selects the child using event-record `+0x08` and obtains its packet cursor from event-record `+0x12`.

The assignments of record 5 `+0x08` and `+0x12` remain Open. They depend on `0x800205A8` and subsequent state updates, which were kept outside the analysis scope.

## Consequences

- The earlier 12-packet overwrite arithmetic is conditional on event record 5 selecting a 70-entry child range and starting at its base. Neither condition is proven yet.
- `288` is not a pool of 288 glyph packets; it sizes the 44-byte child-entry metadata array.
- The 160-count descriptor reserves 160 glyph tile slots (84 bytes each). Increasing both Event120 child ranges to 96 would request 192 slots if they share this descriptor, so the former 96+96 proposal is withdrawn as unsafe.
- A narrower change (for example 82 in one selected ring while retaining 70 in the other) may fit the 160-slot count arithmetically, but it is not justified until record 5's child ID, cursor, and actual descriptor lifetime are resolved.

## Next analysis

Continue caller-side analysis of writes to event record 5 and its producer/consumer lifecycle, without reopening `0x800205A8–0x8002077C`. Search other code paths that assign the child-row and cursor fields, and correlate the actual selected child record's `+0x02` / `+0x06` values before making any change.

No game input, binary, overlay, generated C, font, translation, or user asset was modified.


## 2026-12-20 follow-up — direct reset writes to event record 5 packet cursor

A new caller-side scan identified explicit writes to the tested event record 5 cursor field without entering the excluded helper range.

The record layout already established above gives:
- Event record 5 base: G + 0x14AC + 5*0x18 = G + 0x1524.
- Packet cursor: event record +0x12 = G + 0x1536.
- Child-row index: event record +0x08 = G + 0x152C.

### Confirmed reset path A — Resource-1 function 0x80080368

At Resource-1 0x80080368, the function loads the global state pointer from 0x80066628 into s0 at 0x80080380. It then clears the exact address G+0x1536:
- 0x800803D4: sh zero,0x1536(s0).

The main EXE has a direct caller at 0x8001B5C4. In the caller, this runs after 0x8007C83C returns zero and after the local state flags are updated. Thus the original code explicitly clears event record 5's packet cursor during this state-reset/transition path.

### Confirmed reset path B — Resource-1 function 0x80094D28

The function at 0x80094D28 also loads G=*(0x80066628) into s0 at 0x80094D34.

Its caller at 0x800937BC passes the sign-extended byte at the current script-state pointer as A0. The function has two explicit branches that clear the same global field:
- For A0==0, 0x80094DA4 stores zero to G+0x1536.
- For A0==1, the branch at 0x80094F8C enters the second initializer and 0x80094FD0 stores zero to G+0x1536.
- Other A0 values do not take these two initialization paths; do not generalize the clear to all invocations.

Both stores are to the exact event record 5 cursor field, not merely to a similarly named local variable.

### Important remaining boundary at text-block resolution

For script 3 command 0A 02 05 00, resolver 0x800942F8 calculates event record 5, writes the selected string pointer at record +0x00, then calls 0x800205A8 at 0x800943A0 with A0 pointing to that event record. The delay slot writes the text pointer. The resolver subsequently reads record +0x08 at 0x800943E0 and passes it to 0x80020734.

The excluded helper 0x800205A8–0x8002077C remains untouched. It may change the cursor or child-row association after the explicit reset stores above. Therefore:
- Confirmed: event record 5 cursor field G+0x1536 is explicitly cleared to zero in the two reset paths above.
- Open: the effective value of record 5 +0x12 after the resolver's 0x800205A8 call and immediately before 0x800201D4.
- Open: event record 5 child-row index at G+0x152C and the selected child's effective +0x02 base / +0x06 capacity.

This narrows the state lifecycle but does not yet prove the packet ring used by the 82-glyph block. No ring-capacity patch was made.


## 2026-12-20 follow-up — record-5 cursor reset path contains conditional nonzero assignments

A complete instruction-level pass over Resource-1 function 0x80080368 changes the interpretation of the earlier clear-only observation.

### Confirmed global pointer and caller

- Resource-1 0x80080368 loads the global state pointer G from absolute word 0x80066628 into s0 at 0x80080380.
- It first clears G+0x1536 at 0x800803D4.
- The main EXE calls this function at 0x8001B5C4. The caller reaches the call only after helper 0x8007C83C returns zero; immediately before it, the caller updates flags in global G and the selected actor record. This proves a state-transition call path, not that it necessarily precedes Resource120 script-3 text block 2.

### Later writes in the same function

The clear at 0x800803D4 is not necessarily the final value left by the function:

- At 0x80080564 the function calls Resource-1 helper 0x800800C8 with A0=G+0x14EE, A1=G+0x150E, A2=0, and a set of stack arguments copied from G fields.
- If that helper returns 2 and the previously computed global index delta s2 is zero, 0x80080584 writes halfword 1 to G+0x1536.
- In a later branch, 0x80080640 calls the same helper with A0/A1 reversed and other state arguments. If it returns 1 and s2 is zero, 0x8008065C stores the returned value v1 (which is 1 on that branch) to G+0x1536.
- The helper's higher-level result semantics and the branch conditions for the opening scene are not yet established. Do not claim that every call leaves the cursor zero.

### Other references found by a bounded immediate scan

- Resource-1 0x8007AB70, 0x8007ABA0, and 0x8007AD04 load a halfword at offset +0x1536 from pointers derived as s2+v1. The pointer base/record identity at these sites is not proven to be G or event record 5; they are not counted as record-5 accesses yet.
- Resource-1 0x80088224 and 0x80088344 store zero to +0x1536(t0). The identity of t0 at these sites is not yet proven to be G or record 5; retain as candidate writes, not confirmed writes to G+0x1536.

### Updated conclusion

The following are now distinct:

- **Confirmed:** G+0x1536 is event record 5's packet-cursor field under the previously established record layout.
- **Confirmed:** function 0x80080368 clears that field, and has two conditional branches that subsequently set it to 1.
- **Open:** whether that function is called in the opening Resource120 scene; which branch is taken; and what subsequent resolver call to excluded helper 0x800205A8 does before the parser reads the record.
- **Open:** whether the candidate t0/s2+v1 accesses target the same record.

The 82-glyph/70-capacity overflow remains unproven for text block 2. No binary or capacity patch was made.


## 2026-12-20 scope correction — the user's block-2 case is scenario 0 / event record 0

This correction supersedes the earlier emphasis on script-3 event record 5 in this file. That record-5 trace is valid for a different Resource120 script, but it does not identify the event record used by the user's current block-2 battle-message case.

### Re-read of original Resource120 bytes

- Original extracted resource: `EPICA_work/resources/0120.bin`.
- SHA-256: `e9e2b0105e6580b24b5a543668489c0b814ba86c484cff42880757642dfcaae0`.
- At resource offset `0x4C`, the original bytes are `0A 01 02 00`: actor selector 1, text-block index 2, event-state record 0.
- At resource offset `0xAB`, a different script contains `0A 02 05 00`: actor selector 2, text-block index 5, event-state record 0? (payload byte +2 = 5). This command is not the scenario-0 block-2 command; the record-5 interpretation used in the previous checkpoint describes this separate command.

For the user's known block-2 case the selected event object is record 0 at `G+0x14AC`, not record 5 at `G+0x1524`.

### Correct ring ownership for scenario 0

The existing caller-side Resource-1 setup trace confirms:

- Event record 0 receives the first 70-entry child descriptor at `0x80092820`, after allocation at `0x80092814`.
- With the context allocator cursor reset to zero, its packet-record range is `[0,70)`.
- Event record 1 receives the second range `[70,140)`.
- The scenario-0 resolver selects event record 0 for block 2.
- The already-recorded direct examination of the narrowly relevant lifecycle instructions in `0x800205A8` shows it reads and preserves the existing event-record child ID, clears the child active count/Y displacement, restores saved geometry, and writes the `-1` first-use sentinel to event+0x12.
- The parser's first-use path initializes event+0x12 from the selected child's +0x02 packet base. For record 0, the message therefore starts at packet base 0 with capacity 70.

The standing scope boundary over the rest of `0x800205A8–0x8002077C` remains in force. Do not reopen unrelated helper instructions or infer extra state transitions from the record-5 caller paths.

### Consequence for the packet-ring question

The 70-packet ring is relevant to the user's scenario-0 block 2. LF/CR controls do not reset its packet cursor; parser return glyph counts advance the cursor and it wraps only at the child capacity. Thus an 81-glyph four-row message reuses packet indices 0–10; an 82-glyph reference fixture reuses indices 0–11. The archived 82-glyph three-row seed is not the user's exact four-row text and must not be used as its exact glyph count.

The record-5 cursor reset/conditional-write findings added on 2026-12-20 remain valid observations about the separate script path, but they are **not evidence** about the scenario-0 block-2 ring.

No binary, generated C, translation, font, or resource bytes were modified.


## 2026-12-20 correction — exact user-kit block 2 is event record 5

The late section above titled “the user's block-2 case is scenario 0 / event record 0” is incorrect and is superseded by this correction. The mistake conflated text-table index with event-state record index.

The verified kit archive SHA-256 is `1532c1a045ed5a1dd121cb8e4a50338e49800738415956be050e36664c205e87`. Its `seed/0120.json` record `index: 2` contains the target “Имперский солдат 2” message. Resource120 command at `+0xAB` is `0A 02 05 00`; handler `0x80092F98` interprets byte +1 as text index 2 and byte +2 as event index 5. The per-frame updater passes event record 5 to `0x800201D4`. By contrast, `+0x4C` command `0A 01 02 00` selects text index 1 / event record 2.

Thus target event state is record 5 at `G+0x1524`, with child index `+0x08=G+0x152C` and packet cursor `+0x12=G+0x1536`. The two 70-entry allocations in `0x800927B8` belong to setup records 0 and 1; do not infer record 5's child ID or capacity from them.

**Still Open:** record 5 selected child ID, parse-time cursor/base, and effective capacity. The 82-glyph seed wraps a 70-entry ring by 12 slots only if that selected record actually uses the 70-entry range from base zero. No capacity patch. Keep the existing `0x800205A8–0x8002077C` boundary closed. See `docs/RESOURCE120_BLOCK2_SELECTION_CORRECTION_2026-12-20.md`.
