# Resource0 96-slot test candidate built directly from 64_POOLFIX

**Status: TEST CANDIDATE ONLY — not the accepted baseline.** This branch is created from the user-confirmed 64_POOLFIX main commit `0435e4d405da5ae61e887e1eae366ef68666226a`. It is not based on the 72 test branch. The normal `main` branch remains unchanged.

## Requested change

The user tested the separate 72 candidate and reported that graphics were not visibly broken, though the difference from 64 was difficult to distinguish. This candidate increases the six Resource0 rings directly from 64 to 96 for a more visible runtime test.

## 96-slot allocation arithmetic

The first two Resource0 constructor paths each allocate four rings; the third allocates two. The matching parent array contains one extra 44-byte draw record beyond the sum of child-ring reservations.

| Constructor | Rings | Reservation | Parent owner+8 count | Allocation |
|---|---:|---:|---:|---:|
| Path 1 | 4 × 96 | 384 | 385 | 16,940 bytes |
| Path 2 | 4 × 96 | 384 | 385 | 16,940 bytes |
| Path 3 | 2 × 96 | 192 | 193 | 8,492 bytes |
| **Total** | **10** | **960** | — | **42,372 bytes** |

Matching parent pools: **385 / 385 / 193**. Compared with 64_POOLFIX (257 / 257 / 129; 28,292 bytes), the 96 candidate reserves **14,080 additional bytes** in the three draw-record arrays.

Target instruction words:
- Six ring sites: `0x24040060` (96).
- Parent-count sites: `0x24020180`, `0x24020180`, `0x240200C0` (caller inputs 384/384/192; helper stores owner+8 counts 385/385/193).

## Known atlas / graphics risk — must remain explicit

The existing static uploader analysis records atlas base X=960 VRAM words, 1024-word VRAM width, 3-word upload rectangles and 18 glyph slots per column. This yields 378 complete slots per four-ring owner. Four 96-slot rings reserve 384 slots, so the final six slots are outside that documented horizontal boundary. The earlier 96 candidate also has a recorded user runtime report of graphics/rendering corruption.

This request nevertheless builds a fresh, isolated 96-from-64 test candidate. The package and static checks do not override the known risk. The build must not be described as graphics-safe or accepted until the user tests it. Do not mask, relocate, resize or rewrite the atlas in this experiment.

## Patcher transition policy

The branch patcher accepts only fully consistent layouts:
- retail 54: six ring words `0x24040036`, pools `217/217/109`;
- accepted 64: six ring words `0x24040040`, pools `257/257/129`;
- target 96: six ring words `0x24040060`, pools `385/385/193`.

Patch may normalize either retail 54 or accepted 64 to 96. Mixed or unknown states are rejected. Verify accepts only the complete 96 state. Re-applying 96 is idempotent. Exact changed-byte validation compares the before/after bytes only within the six ring words and three pool words, then rejects any change outside those nine guarded instruction words.

## Strict scope

Allowed: the six Resource0 ring immediates, the three matching Resource0 backing-count immediates, and isolated patcher/test/build-report/package metadata on this branch.

Forbidden in this test: Resource1/Event120, EXE changes, scratch/staging counts, TIM or graphics payloads, P0/P1/P2, atlas assets, font BMP, font metrics, translations, or any change to `main` and the accepted 64 kit.

## Validation gate

1. Test stock 54 → 96 and accepted 64 → 96; test idempotence, exact changed-byte footprint, all parent/child call guards, and rejection of partial/unknown states.
2. Run Japanese/EPICA unit tests on Windows and Ubuntu.
3. Build separately named `EsVb_RU_FULL_BUILD_KIT_96_TEST`; verify ZIP integrity and exactly two root BATs, with no nested BAT, game binaries or Event120 artifacts.
4. Apply the exact packaged patcher to a fresh retail EPICA unpack, run verify, repack/self-test/unpack, and compare all 702 resources. Only Resource0 may differ.
5. The user must test the actual translated build in-game. Check dialogue completeness, graphics integrity, and normal renderer stability. Because of the known six-slot atlas overrun and prior graphics report, stop/roll back to 64 immediately if any graphics corruption appears.

**Current status:** arithmetic and patch words derived from the accepted 64 patcher and constructor counts. Static geometry predicts an out-of-range atlas region for six slots under the existing layout. Runtime acceptance is **Open**.
