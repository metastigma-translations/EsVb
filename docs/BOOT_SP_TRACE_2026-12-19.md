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
