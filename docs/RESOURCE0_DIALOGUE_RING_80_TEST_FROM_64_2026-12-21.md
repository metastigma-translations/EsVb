# Resource0 80-slot test derived from the accepted 64 layout (2026-12-21)

## Status and scope

- **Baseline:** exact user-confirmed 64_POOLFIX commit 0435e4d405da5ae61e887e1eae366ef68666226a.
- **Runtime report:** the user reports that the 96-slot variant breaks graphics. The 96-slot test is rejected for runtime use; static pack/unpack checks do not override the user's runtime result.
- **This branch is experimental only.** It does not change main and is not accepted until the user tests graphics and story dialogue in-game.
- The patch changes only nine guarded words inside Resource0: six ring capacities and three matching parent draw-record pool counts. It does not touch Resource1/Event120, the EXE, TIM/P0/P1/P2 resources, the font bitmap, metrics, or translation records.

## Capacity calculation

| Constructor | Rings | Capacity per ring | Reserved records | owner+8 pool count | Allocation at 44 bytes/record |
|---|---:|---:|---:|---:|---:|
| Path 1 | 4 | 80 | 320 | **321** | 14,124 bytes |
| Path 2 | 4 | 80 | 320 | **321** | 14,124 bytes |
| Path 3 | 2 | 80 | 160 | **161** | 7,084 bytes |
| **Total** | **10** | — | **800** | **803** | **35,332 bytes** |

The caller immediates are 320/320/160 (0x140, 0x140, 0xA0); helper 0x80081EBC stores owner+8 = caller argument + 1, producing pool counts 321/321/161. Instruction words:

- Six ring sites: 0x24040050 (80).
- Parent sites 0x14A18, 0x1A420: 0x24020140 (320 passed; 321 records stored).
- Parent site 0x20B58: 0x240200A0 (160 passed; 161 records stored).

This adds 7,040 bytes to the parent record arrays over 64 (35,332 − 28,292).

## VRAM atlas bound

The documented atlas geometry has base X=960 VRAM words, total VRAM width 1024 words, three VRAM words per glyph column, and 18 physical slots per column. This permits 21 complete columns, or 378 slots per owner.

- 64 × 4 = 256 slots per four-ring owner.
- 80 × 4 = **320 slots**, leaving **58** slots below the 378-slot bound.
- 96 × 4 = 384 slots, exceeding the bound by six slots.

Therefore 80 is inside the documented atlas geometry, unlike 96. This geometric/static bound does not prove that larger RAM backing arrays cannot affect other runtime allocations or graphics consumers.

## Guarded transition behavior

The patcher accepts only complete stock54 (pools 217/217/109), accepted64 (257/257/129), and target80 (321/321/161) states. It rejects mixed/unknown sites and specifically refuses the 96-slot state. All eight known parent/child callsite guards are checked. Only bytes inside the six ring and three backing capacity words may change. Verify accepts only target80.

## Validation and runtime gate

Focused tests cover stock54→80, accepted64→80, idempotence, wrong pool/ring mixtures, unsupported96 state, call guards, and manifest path/count validation.

**Runtime gate: OPEN.** In-game test must check story lines around and above 64 packets, next-message progression, graphics, and general rendering in the same scenes. Inspected Russian seed maxima include records above 80 packets, so this capacity may still truncate the longest lines. Do not describe 80 as a complete dialogue fix or graphics-safe until the user confirms it in-game.
