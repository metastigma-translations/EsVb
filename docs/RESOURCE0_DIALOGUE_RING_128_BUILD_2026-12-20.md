# Resource0 story-dialogue ring expansion — 128 packets (2026-12-20)

> **Superseded by the 96-packet build.** The user later tested the 128-slot package and reported broken rendering and graphics. The failure mechanism has not been isolated; this document remains only as the historical record of the 128-slot experiment.

## Why 64 still truncated longer story dialogue

The previous, pool-corrected Resource0 patch raised each ring from 54 to 64 packets. The user confirmed that short story-dialogue records now display correctly, while longer story records still lose a smaller suffix/prefix. This is consistent with the ring wrapping again after packet 64.

The available Russian translation seed snapshot was measured with the current checked-in encoder (including its two-byte custom punctuation/space tokens). In the nested story banks:

| Bank | Records | Longest encoded record | Records above 64 |
|---|---:|---:|---:|
| Resource481 | 21 | 57 packets | 0 |
| Resource482 | 46 | **91 packets** | 8 |
| Resource483 | 15 | **90 packets** | 4 |
| Resource647 | 9 | 42 packets | 0 |

Across Resource482 and Resource483, 12 of 61 story records exceed the previous 64-packet ring. The longest known story record needs 91 packets. A 96-packet ring would leave only five packets of margin; 128 leaves 37 and is the next conservative power-of-two step.

The full Russian dialogue text is intentionally not copied into the repository. The measurement used the seed files in the prior 2026-12-19 build-kit snapshot and the current jp_text_tool.py encoder.

## Why 128 is a safe representable capacity

Main-EXE allocator 0x8001FE88 masks the requested child-ring capacity with andi a0,0x00FF at 0x8001FF10, then stores it as a 16-bit capacity at child descriptor +6. Therefore:
- 128 is preserved exactly by the allocator.
- 256 would be truncated to zero and is not a valid capacity.
- The active renderer 0x800201D4 loads the child capacity as a halfword and compares it with its halfword text cursor; 128 is in range.
- The parent reservation cursor and owner+8 backing count are 16-bit values. The new counts 513/513/257 are also in range.

The heap allocator initialization at 0x80012B74 / 0x80012D08 sets the arena to base 0x800B0000, size 0x00148000 (1,343,488 bytes). The three backing arrays grow by 28,160 bytes total compared with the previous 64-slot patch. This is about 2.1% of the initialized arena. This is a static capacity comparison, not a measurement of free heap at every point during gameplay.

## Constructor inventory and backing-pool arithmetic

The shared ring allocator 0x8001FE88 reserves A0 draw records by advancing the parent's 16-bit reservation cursor. Parent initialization 0x80081EBC stores owner+8 = caller_arg + 1. The main-EXE allocator 0x8001E548 reserves 44 * owner+8 bytes for draw records; 0x8001E644 initializes exactly that many records.

| Resource0 constructor | Ring instances | Old reservation | Old pool | New reservation | New pool |
|---|---:|---:|---:|---:|---:|
| Path 1 (0x800807D8) | 4 | 216 | 217 | 512 | **513** |
| Path 2 (0x800861E0) | 4 | 216 | 217 | 512 | **513** |
| Path 3 (0x8008C914) | 2 | 108 | 109 | 256 | **257** |

The six ring immediates change from 54 to 128 at:
- 0x8008085C, 0x8008091C
- 0x80086264, 0x80086324
- 0x8008C960, 0x8008CA38

The three parent pool arguments change at:
- 0x800807D0: 216 → 512, stored owner count 217 → 513
- 0x800861D8: 216 → 512, stored owner count 217 → 513
- 0x8008C910: 108 → 256, stored owner count 109 → 257

The two first constructors each execute a two-iteration loop:
- Path 1 back-edge guard: 0x800809B4 (bne back to 0x80080850)
- Path 2 back-edge guard: 0x800863BC (bne back to 0x80086258)

Path 3 has its two EA80 allocations in a two-iteration loop:
- Path 3 back-edge guard: 0x8008CA34; its delay slot at 0x8008CA38 supplies the second ring capacity.

The patcher guards all eight allocator/parent calls and all three loop back-edges, in addition to the six ring and three backing words. It refuses mixed or unknown states. The patch changes exactly 12 byte positions in Resource0 and is idempotent.

## Isolation

No Resource1/Event120 instruction is changed. Resource1 and Resource482 are byte-identical to their original decoded payloads after applying this Resource0-only patch. The battlefield/Event120 scroll path is not modified.

## Static validation on original EPICA

- 14 focused Resource0 tests passed locally.
- Original EPICA unpack: 702 resources; 73 external LZSS resources; 192 internal LZSS resources.
- Resource0 patch and independent verify: PASS; exactly 12 byte positions changed.
- EPICA repack and self-test: PASS. Output unpack recovered all 702 resources and decoded all 192 internal LZSS resources.
- Resource1 stayed byte-identical to original. Resource482 stayed byte-identical to original. The only modified decoded resource was Resource0.
- Repacked container: 46,120,960 bytes; SHA-256 b365423a872afd0551eec53a9460b4adaa43fbe7b7726ccea8a408dc7713f243.

## Runtime gate

This establishes that the ring and backing allocations are internally consistent and that the observed translation seeds fit with margin. It does not prove that the user's complete translated build displays every long story line correctly. The next in-game test must use the new 128-slot kit and check the longest Resource482/483 story records plus the following message.
