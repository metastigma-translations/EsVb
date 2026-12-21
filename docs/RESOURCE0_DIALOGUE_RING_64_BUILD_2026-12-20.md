> **USER-CONFIRMED WORKING BASELINE (2026-12-21).** The user explicitly confirms that `EsVb_RU_FULL_BUILD_KIT_64_POOLFIX.zip` works. Keep six 64-slot rings and matching pools `257/257/129` in the normal build. This is the selected Resource0 implementation.
# Resource0 dialogue glyph-ring and backing-pool fix (2026-12-20)

## Why the first Resource0 patch froze the game

The previous 64-slot patch changed six child-ring capacities from 54 to 64, but only enlarged the third constructor's backing pool. It incorrectly treated each of the first two constructor paths as allocating two rings total.

Disassembly shows that both of the first two paths execute a two-iteration loop. Each iteration allocates two rings: EA80 and EA98. Therefore each path owns four rings, not two.

- Before: four rings × 54 = 216 draw records; backing pool count = 217.
- Faulty patch: four rings × 64 = 256 records; backing pool remained 217.
- Result: the final 39 reserved records are outside the initialized/allocated backing array. The ring allocator advances the parent's shared reservation cursor without checking the parent's array count. This is a concrete memory-overrun path and explains the reported first-dialogue hang.

This is why removing the separate Resource1/Event120 patch did not resolve the freeze: the Resource0 patch itself still contained this backing-pool mismatch.

## Instruction-level proof

Resource0 helper 0x80081EBC stores owner+8 = caller argument + 1. Main-EXE initializer 0x8001E548 allocates 44 × owner+8 bytes for the draw-record array at owner+0x34; 0x8001E644 initializes owner+8 records. Ring allocator 0x8001FE88 advances the parent's shared reservation cursor by every child-ring capacity without clamping to owner+8.

### Path 1 — four rings

- Parent initializer call 0x800807D8; seventh-argument immediate 0x800807D0, original 216 → parent count 217.
- Two-iteration loop 0x800809B0–0x800809B4 branches back to 0x80080850.
- Each iteration allocates EA80 at 0x80080880 and EA98 at 0x80080930.
- Total four rings.

### Path 2 — four rings

- Parent initializer call 0x800861E0; seventh-argument immediate 0x800861D8, original 216 → parent count 217.
- Two-iteration loop 0x800863B8–0x800863BC branches back to 0x80086258.
- Each iteration allocates EA80 at 0x80086288 and EA98 at 0x80086338.
- Total four rings.

### Path 3 — two rings

- Parent initializer call 0x8008C914; seventh-argument immediate 0x8008C910, original 108 → parent count 109.
- EA80 allocation at 0x8008C980 occurs in a two-iteration loop; second A0=54 is loaded in the branch delay slot at 0x8008CA38.
- Total two rings.

## Corrected, pool-safe 64-slot patch

| Constructor | Rings | Old reservation | Old pool | New reservation | New pool |
|---|---:|---:|---:|---:|---:|
| Path 1 | 4 | 216 | 217 | 256 | **257** |
| Path 2 | 4 | 216 | 217 | 256 | **257** |
| Path 3 | 2 | 108 | 109 | 128 | **129** |

The six ring-capacity sites remain 54 → 64:

- 0x8008085C, 0x8008091C
- 0x80086264, 0x80086324
- 0x8008C960, 0x8008CA38

The three backing-count arguments change:

| VA | Old argument | New argument | Stored owner+8 count |
|---|---:|---:|---:|
| 0x800807D0 | 216 | 256 | 217 → **257** |
| 0x800861D8 | 216 | 256 | 217 → **257** |
| 0x8008C910 | 108 | 128 | 109 → **129** |

The three parent-initializer call guards (0x800807D8, 0x800861E0, 0x8008C914) and all five distinct child-ring allocator call guards are checked. Storage sizes are 11,308, 11,308 and 5,676 bytes respectively (44 bytes per record). No Resource1/Event120 instruction is modified.

## Validation boundary

- Fourteen focused patcher tests pass, including the exact changed-byte footprint, all parent/child call guards, mixed-state rejection, idempotence, and rejection of the old underallocated backing state.
- Applied to fresh original EPICA unpack: Resource0 patch and verify PASS.
- Repacked original 702-resource container: EPICA self-test PASS; output unpack recovered 702 resources; 192 inner-LZSS resources were decoded.
- Resource1 and Resource482 remained byte-identical in the patch-only comparison.
- This is static allocation and package validation. The translated user build and in-game behavior still require testing.


## Superseded by the 128-packet story-dialogue patch

The 64-slot version remains as a historical checkpoint only. The user confirmed that it fixes shorter story lines but still truncates longer ones. Russian seed analysis found story records of 90–91 packets, so the active build kit now uses 128-packet Resource0 rings and backing pools 513/513/257. See docs/RESOURCE0_DIALOGUE_RING_128_BUILD_2026-12-20.md. Do not use the former 64-slot package for further testing.
