# VBlank-associated callback fanout — 2026-12-19

## Keep the callback tables separate

There are four different structures involved in this path:

| Structure | Base | Size | Role |
|---|---:|---:|---|
| Top-level root-counter callback pointer table | `0x80061E20` | 8 × 4 bytes | callback pointers keyed to VBlank/root-counter index |
| Subcallback fanout table | `0x80062EC4` | 8 × 4 bytes | callbacks run by `0x80042918` |
| Queue A | `0x800639E0` | 4 × 12 bytes | persistent/one-shot game work callbacks |
| Queue B | `0x80063A10` | 4 × 12 bytes | deferred mainline work callbacks, including glyph upload |

Identical slot numbers in these tables do not imply identical index meaning.

## Top-level registration policy — 0x8004256C

The object's vtable slot +8 points to `0x8004256C`. The function receives `A0=index`, `A1=callback pointer`, remembers the previous pointer, and stores or clears the selected word in `0x80061E20[index]`.

For a non-null callback, it passes flag 0 to C0:0A; when the callback is null, it passes flag 1. PSX-SPX documents C0:0A as follows:
- timer indexes 0–2 are the three hardware root counters;
- index 3 is VBlank;
- flag 0 leaves the interrupt processing to the caller/handler chain;
- flag 1 makes the BIOS handler acknowledge the IRQ and return from exception immediately.

The game also calls B0:5B ChangeClearPAD for index 0. Therefore the confirmed mapping is:

| `0x80061E20` index | BIOS source | Additional policy |
|---:|---|---|
| 0 | VBlank (timer 3) | PAD clear/return policy is also changed |
| 4 | root counter 0 | C0:0A timer 0 |
| 5 | root counter 1 | C0:0A timer 1 |
| 6 | root counter 2 | C0:0A timer 2 |

This is a registration/policy table. It is not the four-entry Queue A/B work queue.

## Registering the subcallback fanout

The initializer `0x800428C0`:

1. Clears eight words at `0x80062EC4..0x80062EE3`.
2. Resets dispatch counter `0x80062EE4`.
3. Calls the object's vtable+8 method (`0x80042160 → 0x8004256C`) with index 0 and callback pointer `0x80042918`.
4. Returns the subcallback setter pointer `0x80042984`.

The object initializer `0x800422C4` stores the returned setter into vtable slot +0x14.

The setter wrapper `0x800421C0` calls that vtable+0x14 method. Boot initialization at `0x800130C0` sets A0 to `0x80013AE4`; the delay slot at `0x800130C8` passes that callback pointer. The wrapper's own delay slot sets the selected subslot index to 4, so `0x80042984` stores `0x80013AE4` at `0x80062EC4 + 4*4` = `0x80062ED4`.

## Fanout and Queue-A pump

`0x80042918`:
- increments the counter at `0x80062EE4`;
- iterates eight words starting at `0x80062EC4);
- calls every non-null pointer with JALR.

Thus the fanout `0x80042918` is registered in the top-level VBlank-associated pointer slot 0, and the Queue-A pump `0x80013AE4` is registered as subcallback 4.

Queue-A pump `0x80013AE4`:
- calls the generic four-entry dispatcher `0x80012E94` with A0=`0x800639E0`;
- increments `0x8005354C);
- returns.

The **registration relationship** from top-level VBlank-associated slot 0 to Queue-A pump through the 8-slot fanout is confirmed.

## Runtime invocation caveat

The base EXE's in-range static references show `0x8004256C` writing/reading the old selected slot, but no separate main-EXE loop that walks `0x80061E20`. The dispatcher `0x80042918` is stored into index 0 and has a confirmed 8-slot fanout body, but the instruction path that reads and invokes `0x80061E20[0]` is not present as a direct, self-contained routine in the main EXE. It may be part of the BIOS callback/interrupt path or code outside the static main text; that remains **Open** until directly traced.

Do not yet claim the final BIOS ISR → `0x80061E20[0]` → `0x80042918` runtime call chain as executed. What is proven is:
- index 0 is explicitly VBlank-associated by C0:0A timer 3;
- `0x80042918` is stored there;
- `0x80042918` dispatches the 8 subcallbacks;
- subcallback 4 is Queue-A pump `0x80013AE4`.

## Related separate Queue-B path

Queue B is driven by mainline pump `0x80012D80`, with direct caller `0x80019D3C) after `0x8001E880` refreshes child sprites. The pump calls `0x80012E94` with A0=`0x80063A10`. It does not dequeue the priority-1 BIOS node; that removal is performed in separate boot-init calls through `0x80041ED4`.

## References

- [PSX-SPX — BIOS interrupt and priority-chain structure](https://psx-spx.consoledev.net/ps1/kernelbios/interrupt-exception-handling/)
- [PSX-SPX — C0:0A ChangeClearRCnt, including timer 3 = VBlank](https://psx-spx.consoledev.net/ps1/kernelbios/timer-functions/)
