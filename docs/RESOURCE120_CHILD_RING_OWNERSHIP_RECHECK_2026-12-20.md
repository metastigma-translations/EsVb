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
