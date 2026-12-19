# Priority-1 BIOS interrupt chain — 2026-12-19

## Confirmed BIOS vector thunks

The original EXE contains two exact C-vector trampolines:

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

The BIOS C-function reference defines C0:02 as insertion of an interrupt routine into a priority chain, C0:03 as removal, and C0:0A as the timer/VBlank interrupt-clear policy selector. This independently identifies the raw thunks.

## Interrupt-chain node

The installer at `0x8002FDB4` creates a node at `0x80066730`:

| Address | Node offset | Value | Meaning/evidence |
|---|---:|---|---|
| `0x80066730` | `+0x00` | zero | next/link field initialized empty |
| `0x80066734` | `+0x04` | `0x8003FE64` | handler pointer |
| `0x80066738` | `+0x08` | `0x8003FECC` | second handler pointer |
| `0x8006673C` | `+0x0C` | zero | reserved/unused field |

The installer runs the following sequence:

1. Calls the game's critical-section syscall helper at `0x8002FF50`.
2. Initializes the node fields above.
3. Calls `0x8002FF80` (C0:03) with `a0=1`, `a1=0x80066730`, removing any prior copy of this node from priority chain 1.
4. Calls `0x8002FF70` (C0:02) with `a0=1`, `a1=0x80066730`, inserting the node in priority chain 1.
5. Calls `0x8002FF60` with `a0=2` to leave the critical section.

The two function pointers are confirmed as stored data. Their exact first/second invocation order and the full contract expected by the BIOS priority-chain dispatcher remain **Open**; they are adjacent code entry addresses, and must not be assigned high-level names based only on the pointer slots.

## Removal and Queue-B interaction

`0x8002FE2C` repeats the critical-section guard and calls C0:03 with priority 1 and the same node pointer `0x80066730`.

The shutdown helper `0x8002FD7C` calls `0x8002FE2C` and clears global `0x8006C174`. Wrapper `0x80041ED4` calls `0x8002FD7C`.

Queue-B pump `0x80012D80` invokes `0x80041ED4` near its start, before dispatching Queue B through `0x80012E94`. Therefore the ordinary Queue-B update path removes this priority-1 BIOS interrupt node before servicing the four-entry Queue-B table. Whether a matching re-enable is performed later by another path is still being traced.

This establishes that Queue-B pumping is coupled to interrupt-chain teardown. It does **not** yet prove that the two callbacks in node `0x80066730` are the same callbacks in the object table `0x80061E20); those are separate structures and their relationship is Open.

## Related interrupt-clear policy registration

The object callback registrar at `0x8004256C` stores a callback pointer into the eight-slot table `0x80061E20` using index `a0). For selected indices it also calls:

- index 0: B0:5B ChangeClearPAD with the enable flag, and C0:0A ChangeClearRCnt with timer index 3;
- index 4: C0:0A ChangeClearRCnt with timer index 0;
- index 5: C0:0A ChangeClearRCnt with timer index 1;
- index 6: C0:0A ChangeClearRCnt with timer index 2.

This links the object table to PAD and root-counter interrupt-clear policy. It still does not identify which BIOS interrupt priority invokes each callback-table slot.

## Evidence status

- **Confirmed:** C0:02/C0:03/C0:0A trampoline instruction sequences; priority-1 node address and its two handler pointers; enqueue/dequeue calls and arguments; Queue-B pump calls the wrapper that removes the node; object callback registrar's C0:0A timer arguments.
- **Open:** semantic order/contract of 0x8003FE64 and 0x8003FECC; which exact hardware interrupt/BIOS chain consumes this node; whether the priority-1 node is later re-enabled automatically or by a separate game path; relationship between this node and callback table 0x80061E20.

## Next trace

Trace the BIOS priority-chain call contract against the two handler pointers, then find all calls to the installer at `0x8002FDB4` and its shutdown wrapper. After that, map how the 0x80061E20 callback slots are scheduled, especially the Queue-A registry dispatcher at slot 0.
