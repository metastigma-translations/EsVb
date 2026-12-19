# Callback dispatcher and pump-address correction — 2026-12-19

This note supersedes the earlier address correction committed as `6abae46e85a81f6eb6955fd555b193b7b073d4cf`. That correction was itself wrong: the local disassembly helper's RAM base variable was shadowed during an earlier scan, shifting the file offset used to read instruction words. Restoring the verified PS-X EXE load base `0x80010000` and re-running the raw decode gives the following correct map.

## Correct confirmed address map

| Address | Correct role | Evidence |
|---|---|---|
| `0x80012E94` | generic four-entry callback dispatcher | Reads `0x80063AA0`, uses A0 as table base, walks four 12-byte records, calls active entries, clears one-shots |
| `0x80012EC0` | internal `andi` instruction inside dispatcher | Not a function entry |
| `0x80013AE4` | Queue-A pump | Calls dispatcher with A0=`0x800639E0`, increments `0x8005354C` |
| `0x80012D80` | Queue-B pump | Calls dispatcher at `0x80012DF0` with A0=`0x80063A10` |
| `0x80013B18` | transient-latch helper | Conditional `0x800345F0`, then `0x80043064`, clears `0x80063ABC` in delay slot |
| `0x80013F88` | persistent Queue-A callback | Reads a 0..26 state at `0x80063AE4`, uses a 27-entry jump table at `0x8001002C` |

## Queue-A dispatch

`0x80013AE4` creates a 24-byte frame and calls `0x80012E94` with Queue-A base `0x800639E0`. After the dispatcher returns it increments `0x8005354C`, restores RA and returns.

## Queue-B dispatch and the text-renderer path

`0x80012D80` creates a 32-byte frame, calls timing/input helpers, then executes:
- `0x80012DEC`: set A0 to Queue-B base `0x80063A10`;
- `0x80012DF0`: JAL `0x80012E94`;
- `0x80012DF4`: delay slot clears transient halfword `0x80063ABC` before the dispatcher begins.

There are 17 direct JAL callers of `0x80012D80`, including `0x80019D3C`. In the `0x80019CE8` text-refresh path the order is `0x8001E880` (RefreshTextChildSprites) → `0x80014A98` → `0x80012D80` (Queue B pump). The one-shot callback `0x8001EBDC` registered at `0x8001EB2C` is therefore drained by the ordinary Queue-B pass, unless global suppression byte `0x80063AA0` prevents dispatch.

The transient `0x80063ABC` latch controls the separate call to `0x800345F0`; it is not the Queue-B dispatch gate.

## Persistent callback in Queue A

The two registrations at `0x80014404` and `0x800144C0` store callback `0x80013F88`, argument zero, state 3. The callback is a 27-way state dispatcher driven by `0x80063AE4`; the state domain is observed, but its high-level subsystem purpose is still Open.

## Second-level eight-slot registry

The Queue-A pump is also installed into the separate eight-slot callback registry at `0x80062EC4`, slot 4:
- `0x800428C0` clears/initializes the eight entries and returns setter `0x80042984`.
- Object method `+0x14` is set to `0x80042984` by `0x800422C4` (the value comes from the earlier `0x800428C0` result, stored in the JAL delay slot after the call to `0x800429E0`).
- `0x800421C0` calls that method with A0=4 and A1=caller callback pointer, so boot initialization registers `0x80013AE4` in registry slot 4.
- `0x80042918` increments counter `0x80062EE4` and calls all non-null entries in the eight-slot table. It is itself installed into top-level callback table `0x80061E20[0]` through the object's `+8` method.

The exact BIOS/IRQ/event that drives top-level callbacks remains Open; the registry setup and nested dispatch are confirmed.

## Retractions of the bad 6abae46 correction

The following claims from that checkpoint were wrong and are withdrawn:
- `0x80012E94` is not a shared frame-exit epilogue; it is the real callback dispatcher.
- `0x80012EC0` is not a dispatcher function entry; it is an ANDI inside the dispatcher.
- `0x80013AE4` is not an empty stub; it is Queue-A pump.
- `0x80012D80` is not a tail cleanup; it is Queue-B pump.
- `0x80012DAC` is not a separate function entry; it is inside Queue-B pump.
- `0x80013F88` is not an epilogue tail; it is the entry of a persistent callback using a 27-entry state table.

## Next trace

Continue from the confirmed top-level callback table `0x80061E20`: prove which BIOS IRQ/event invokes its entry 0, and then identify which object/interrupt path executes `0x80042918`. Separately reverse the state meanings used by persistent Queue-A callback `0x80013F88`.


## Additional confirmed interrupt-chain linkage (2026-12-19)

The Queue-B pump's helper `0x80041ED4` calls `0x8002FD7C`, which removes a game-owned BIOS priority-1 interrupt node at `0x80066730` via C0:03. Its installation routine `0x8002FDB4` registers two handler pointers (`0x8003FE64` and `0x8003FECC`) in that node with C0:02. The C0:02/C0:03/C0:0A meanings and exact raw thunk words are documented in [BIOS_INTERRUPT_CHAIN_2026-12-19.md](BIOS_INTERRUPT_CHAIN_2026-12-19.md). The callback pair's BIOS invocation order is still Open.


## Root-counter/VBlank fanout and priority-1 node independence (2026-12-19)

- The top-level object callback table `0x80061E20) is written by method `0x8004256C`. Slot 0 maps to C0:0A timer 3 (VBlank) and B0:5B ChangeClearPAD; slots 4/5/6 map to root counters 0/1/2.
- `0x800428C0` initializes subcallback table `0x80062EC4`, registers fanout `0x80042918` into top-level slot0, and returns setter `0x80042984`. Boot `0x80013088` registers Queue-A pump `0x80013AE4` into subslot 4.
- The final invoker of `0x80061E20[0]` is still open; do not state a completed BIOS-to-fanout runtime path yet.
- **Retraction:** Queue-B pump `0x80012D80` does not call `0x80041ED4`. The latter is called from boot initialization at `0x80012BC4`, `0x80012C50`, and `0x80012D58` only. It removes the separate priority-1 node.
- The priority-1 BIOS node layout has `+0x08` first handler 0x8003FECC and `+0x04` conditional second handler 0x8003FE64; see [BIOS_INTERRUPT_CHAIN_2026-12-19.md](BIOS_INTERRUPT_CHAIN_2026-12-19.md).
