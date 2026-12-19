# Callback dispatcher and pump-address correction — 2026-12-19

This correction supersedes the earlier 2026-12-19 callback note's attribution of `0x80012E94` as the callback dispatcher, `0x80013AE4` as the Queue-A pump, and `0x80012D80` as the Queue-B pump. The earlier conclusion that Queue B is dispatched immediately after `RefreshTextChildSprites` is withdrawn.

## Address-accurate disassembly

### Actual generic callback dispatcher — 0x80012EC0

The dispatcher begins at `0x80012EC0`:

- reads the signed suppression byte at `0x80063AA0`;
- creates a 32-byte frame;
- if suppression is zero, uses `a0` as the base of four records, each 12 bytes;
- checks state bit 0, calls the callback pointer at +0 with the record argument at +4;
- clears state at +8 unless bit 1 is set;
- restores its frame and returns.

Thus the generic Queue-A/Queue-B dispatcher body is **confirmed** at `0x80012EC0`.

### 0x80012E94 is a shared frame-exit sequence, not a dispatcher

It increments `0x80053550`, restores RA/S1/S0 from offsets +0x18/+0x14/+0x10, advances SP by 0x20 and returns. It does not use A0. Direct calls into this epilogue are at `0x80012E1C` and `0x80013B1C`.

### 0x80013AE4 is an empty callback stub

`0x80013AE0` is `jr ra`, `0x80013AE4` is its delay-slot NOP; the next instruction at `0x80013AE8` is another `jr ra`. Entering at `0x80013AE4` therefore performs no work and returns. `0x80013088` passes it through the indirect method-table initialization path, but it is not a Queue-A dispatcher/pump.

### 0x80012D80 is a caller-visible tail cleanup entry

The 19 December callers that JAL to `0x80012D80` enter a NOP delay-slot instruction and then execute the two helper calls at `0x80012D84` (`0x80041ED4`) and `0x80012D8C` (`0x80042224`), before restoring a 48-byte frame at `0x80012D94..0x80012DA4`. This body contains no Queue-B base load or callback dispatch.

The next routine begins separately at `0x80012DAC`. It queries `0x80041F10` and `0x8003109C`, uses the transient field `0x80063ABC`, may call `0x800345F0`, and exits via the shared epilogue `0x80012E94`. The `a0=0x80063A10` value in the delay slot at `0x80012E20` is passed to the exit epilogue, which ignores it.

## What remains confirmed

- Queue A table base `0x800639E0`, Queue B base `0x80063A10`; both have four 12-byte records.
- Queue registration/removal routines and the state bit semantics remain valid.
- `0x8001EB2C` registers `0x8001EBDC` in Queue B as a one-shot callback with the descriptor pointer as argument.
- The dispatcher body exists at `0x80012EC0`.

## What is now Open

- The indirect call path that invokes `0x80012EC0`.
- Whether the Queue-B callback is drained in the text-refresh/backend path, an IRQ/method-table path, or a later asynchronous service.
- The exact runtime role of the Queue-A callback pointer `0x80013F88`. Its address is the epilogue tail of a routine beginning at `0x80013F6C`; it should not be given a semantic callback name until its stack contract and invocation context are proven.

## Next trace

Trace the indirect method installed through object/table `0x80062E84/0x80062EA4`, and backend/IRQ code reached after `0x80019CE8`'s refresh sequence. Specifically find an indirect caller of `0x80012EC0` and verify whether it receives `0x800639E0` or `0x80063A10`.
