# Boot entry and heap setup trace — 2026-12-19

## Input identity

All instruction words below are read from the original Japanese PS-X EXE:

- File: `SLPS_014.65`
- SHA-256: `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`
- PS-X EXE loaded image: `0x80010000..0x80063FFF` (`text_size=0x54000`)
- Entry PC: `0x80042D24`
- `SYSTEM.CNF`: BOOT `SLPS_014.65`, STACK `0x801FFF00`

## Confirmed execution mode and initial CPU state

The port project sets `[runtime] bios_hle=false` and does not enable the deprecated fast-boot / shell-skip flag. In the pinned runtime, the CPU structure is zero-initialized and begins at BIOS reset vector `0xBFC00000`; no game register is injected before BIOS execution. Thus the intended first path is the recompiled BIOS, not a direct jump to the game entry.

The BIOS reads `SYSTEM.CNF` and parses `STACK` into its `SYSTEM_CONFIG.Stack` field before loading and executing the BOOT file. For this disc the BOOT stack value is `0x801FFF00`. The BIOS OS reference describes this as the initial stack pointer for the BOOT executable.

## BootEntry disassembly

The first instructions at `0x80042D24` were independently decoded from the verified EXE.

| PC | Instruction | Result |
|---|---|---|
| `80042D24` | `lui v0,0x8006` | |
| `80042D28` | `addiu v0,v0,0x3968` | `v0=0x80063968` |
| `80042D2C` | `lui v1,0x8007` | |
| `80042D30` | `addiu v1,v1,-0x4248` | `v1=0x8006BDB8` |
| `80042D34` | `sw zero,0(v0)` | start of word-clear loop |
| `80042D38` | `addiu v0,v0,4` | next word |
| `80042D3C` | `sltu at,v0,v1` | unsigned end comparison |
| `80042D40` | `bne at,zero,0x80042D34` | loop while address is below end |
| `80042D44` | `nop` | branch delay slot |
| `80042D48` | `lui v0,0x8005` | |
| `80042D4C` | `lw v0,0x3544(v0)` | reads `0x80053544` |
| `80042D54` | `addi v0,v0,-8` | subtracts 8 |
| `80042D58` | `lui t0,0x8000` | KSEG0 bit |
| `80042D5C` | `or sp,v0,t0` | installs a new stack |
| `80042D60..` | address/size arithmetic | computes heap arguments |
| `80042DAC` | `jal 0x80042EA4` | calls BIOS A0 thunk |
| `80042DB0` | `addi a0,a0,4` | delay slot adjusts heap start to `0x8006BDBC` |
| `80042DB4..` | restore RA | |
| `80042DC0` | `jal 0x80012B14` | enters next startup routine |
| `80042DC8` | `break 0x13` | reached if that routine returns |

The initial clear is exactly the half-open address interval `[0x80063968, 0x8006BDB8)`: `0x8450` bytes / `0x2114` words. Its semantic ownership is still **Open**; the EXE header's BSS/memfill fields are zero, so it must not be casually called a conventional PS-X EXE BSS clear.

## Stack override proved by the game's own instructions

The original values are different at two stages:

1. BIOS transfers to BOOT with the `SYSTEM.CNF STACK` value `0x801FFF00`.
2. The first instructions of `BootEntry` load `0x00200000` from `0x80053544`, subtract 8, OR with `0x80000000`, and write that result to `$sp`: **`0x801FFFF8`**.

Thus `0x801FFF00` remains the correct BIOS/Exec initial value in `game.toml`, while the actual game's own entry code then changes the live stack to `0x801FFFF8`. These values are not contradictory: they belong to successive stages of startup.

## Confirmed heap arguments and BIOS thunk

A second constant at `0x80053548` is `0x00008000` (32 KiB). The entry code forms:

- RAM size: `0x00200000`
- reserve/subtract constant: `0x00008000`
- heap physical start before the delay slot: `0x0006BDB8`
- actual heap start after the delay slot: `0x8006BDBC`
- size in `a1`: `0x0018C240`
- end: `0x8006BDBC + 0x18C240 = 0x801F7FFC`

The three words at `0x80042EA4` are:

```asm
80042EA4  addiu t2,zero,0x00A0
80042EA8  jr    t2
80042EAC  addiu t1,zero,0x0039   ; delay slot
```

This is the standard BIOS A0-table thunk shape: `t2=0xA0`, `t1=0x39`. BIOS function A0:39 is `InitHeap(addr,size)`. Therefore the call at `0x80042DAC` initializes the heap at `0x8006BDBC`, size `0x18C240`.

The calculated heap end is four bytes below `0x801F8000`; the top `0x8000)-byte RAM region is not included in this heap. Its purpose as stack/system reservation is **Inferred**, not yet proven by all later consumers. The live `$sp=0x801FFFF8` lies within that top region.

## Next startup routine: 0x80012B14

At `0x80012B14` the code allocates a 32-byte frame, saves `ra`, and performs a long ordered initialization sequence. Confirmed direct call targets, in execution order:

`0x80042DCC`, `0x8002FC00`, `0x8002FBD0`, `0x80042C80`, `0x80042130`, `0x80041F10`, `0x80013088`, `0x80013150`, `0x8001464C`, `0x8001339C`, `0x80013B58`, `0x80050EE0`, `0x80033F00`, `0x80017070`, `0x80030D20`, `0x80013F68`, `0x80041ED4`, `0x80042224`.

The first target `0x80042DCC` is a one-shot guarded callback-table runner. Its guard is at `0x80062F34`; on first entry it sets the flag, then loads its table base `0x80010000` and a zero count, so its callback loop does not execute for this binary. The exact semantic names/roles of the later call targets are not assigned here.

## Evidence labels and next step

- **Confirmed:** EXE header values, the instruction words above, the runtime's reset PC, BIOS's SYSTEM.CNF parsing path, the live stack rewrite, the heap A0:39 call and its computed arguments.
- **Inferred:** the withheld top 32 KiB is the intended stack/system region; validate against later heap/stack consumers.
- **Open:** semantic ownership of the clear interval and the 18 ordered calls in `0x80012B14`.

Next action: reverse `0x80012B14` and its callees, then follow the storage at `0x80053544/0x80053548` to establish whether those constants describe the runtime memory geometry or game-specific policy. After that, trace the first EPICA resource load from the main EXE into the overlay window beginning at `0x8006BDB8`.


## Additional BootInitializationSequence decode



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

- `0x80012E94` dispatches Queue A. It walks exactly four entries. For an entry with `state & 1`, it calls the function pointer at `+0` with the value at `+4` as `a0`.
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

