# BIOS interrupt-chain and root-counter callback setup — 2026-12-19

## Confirmed BIOS vector thunks

The original EXE contains exact call-vector trampolines:

```asm
8002FF70  addiu t2,zero,0x00C0
8002FF74  jr    t2
8002FF78  addiu t1,zero,0x0002   ; C0:02 SysEnqIntRP

8002FF80  addiu t2,zero,0x00C0
8002FF84  jr    t2
8002FF88  addiu t1,zero,0x0003   ; C0:03 SysDeqIntRP

80042120  addiu t2,zero,0x00C0
80042124  jr    t2
80042128  addiu t1,zero,0x000A   ; C0:0A ChangeClearRCnt
```

PSX-SPX defines C0:02 as inserting a 16-byte node at the head of a priority chain, C0:03 as removing it, and C0:0A as selecting whether the corresponding timer/VBlank BIOS handler automatically acknowledges the IRQ and returns from exception. References:
- [PSX-SPX — interrupt/exception handling and SysEnqIntRP node layout](https://psx-spx.consoledev.net/ps1/kernelbios/interrupt-exception-handling/)
- [PSX-SPX — timer functions and ChangeClearRCnt](https://psx-spx.consoledev.net/ps1/kernelbios/timer-functions/)

## Priority-1 node at 0x80066730

Installer `0x8002FDB4` creates a node with the BIOS-defined 16-byte layout:

| Node offset | Value | BIOS meaning |
|---:|---|---|
| `+0x00` | `0x00000000` | next link; BIOS writes this on enqueue |
| `+0x04` | `0x8003FE64` | second function; called only if first returns nonzero in V0 |
| `+0x08` | `0x8003FECC` | first function; called first |
| `+0x0C` | `0x00000000` | unused |

This invocation order comes from the BIOS node contract, not from the numerical order of the stored pointers. Thus `0x8003FECC` is the first handler; `0x8003FE64` is conditional second handler. Their higher-level purposes remain **Open**.

The installer:
1. Enters the critical section through `0x8002FF50`.
2. Writes the two handler pointers at `+4` and `+8`, and zeroes `+0` and `+0xC`.
3. Calls C0:03 with `a0=1`, `a1=0x80066730`.
4. Calls C0:02 with the same priority and node.
5. Leaves the critical section through `0x8002FF60`.

Static direct-call scan of the verified EXE found the installer called at `0x8002FC78` and `0x8002FD08`.

## Removal is a boot-initialization action, not Queue-B work

`0x8002FE2C` dequeues the node at priority 1. `0x8002FD7C` calls that remover and clears global `0x8006C174`. Wrapper `0x80041ED4` calls `0x8002FD7C`.

The complete direct-call scan found the wrapper called at:
- `0x80012BC4`
- `0x80012C50`
- `0x80012D58`

All three sites are in the boot-initialization sequence beginning at `0x80012B14` and its following initialization routine beginning at `0x80012BE4`. Crucially, `0x80012D80` does **not** call `0x80041ED4`: its raw instructions call `0x80041F10`, `0x8003109C), and the Queue-B dispatcher `0x80012E94` at `0x80012DF0`.

Therefore the earlier statement that Queue-B pumping removes this priority-1 node is withdrawn. The node install/remove path and the four-entry Queue-A/Queue-B work queues are separate mechanisms; no direct coupling between them has been established.

## Separate top-level root-counter callback table: 0x80061E20

Object method `0x8004256C` stores/clears callback pointers in the eight-entry table at `0x80061E20). It also adjusts BIOS interrupt-return policy through C0:0A:

| Top-level table index | C0:0A timer | BIOS source | Additional action |
|---:|---:|---|---|
| 0 | 3 | VBlank | also calls B0:5B ChangeClearPAD |
| 4 | 0 | root counter 0 | — |
| 5 | 1 | root counter 1 | — |
| 6 | 2 | root counter 2 | — |

For each case, the flag passed to C0:0A is `1` when the callback pointer is NULL (restore automatic acknowledge + immediate exception return), and `0` when a non-null callback is installed (do not automatically acknowledge/return at that point). PSX-SPX defines timer index 3 as VBlank and indices 0–2 as hardware root counters.

This confirms the *interrupt source associated with each registered table slot*. It does not by itself prove which function actually reads and invokes the table.

## The eight-slot VBlank-associated subcallback fanout

A distinct table exists at `0x80062EC4`; do not confuse it with `0x80061E20` or with Queue A/B.

- `0x800428C0` clears the eight pointers at `0x80062EC4), resets its counter `0x80062EE4), then calls object method +8 with index 0 and callback `0x80042918`. That object method is `0x8004256C), which stores `0x80042918` in top-level `0x80061E20[0]` and sets VBlank clear/return policy to flag 0.
- The same initializer returns `0x80042984`; `0x800422C4` stores it in object vtable slot +0x14. `0x800421C0` invokes that setter with the selected subslot index and callback pointer. `0x80042984` writes to `0x80062EC4[index]`.
- Boot initializer `0x80013088` calls `0x800421C0` with A0=`0x80013AE4`; the delay slot sets subslot index 4. Thus it registers the Queue-A pump `0x80013AE4` in `0x80062EC4[4]`.
- `0x80042918` increments `0x80062EE4` and calls each non-null pointer in all eight subslots.
- Queue-A pump `0x80013AE4` calls the four-entry work-queue dispatcher `0x80012E94` with A0=`0x800639E0`, then increments `0x8005354C`.

**Confirmed relationship:** the Queue-A pump is installed as subcallback slot 4 of the fanout function registered in the VBlank-associated top-level slot 0.

**Still open:** a static scan of the base EXE found no separate code that reads/iterates `0x80061E20`; `0x8004256C` is its setter, and its own read is only the old pointer at the selected index. The BIOS callback/event path or code outside the main EXE that invokes top-level slot 0 has not yet been identified. So registration and timer-3/VBlank association are confirmed; the final caller path to `0x80042918` remains open.

## Evidence status

- **Confirmed:** BIOS SysEnqIntRP node layout and invocation order; node values and priority; exact install/remove callsites; no Queue-B call to the removal wrapper; C0:0A timer-index mapping; table 0x80061E20 registration; distinct eight-slot table 0x80062EC4; Queue-A pump registration at subslot 4.
- **Open:** semantic purpose of handler pair 0x8003FECC/0x8003FE64; runtime invoker of 0x80061E20[0]; whether timer0–2 top-level slots are populated in later execution; source and lifecycle of the other subcallback slots.
