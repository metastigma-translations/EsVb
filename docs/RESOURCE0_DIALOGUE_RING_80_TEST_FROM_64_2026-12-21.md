> **REJECTED AFTER IN-GAME TEST (2026-12-21).** The user reports delayed graphics corruption in the 80-slot build; it appears at a particular point and persists into the following scene. Do not use this package. The selected fallback is the previously tested 72-slot variant on branch `test/resource0-72-poolfix`.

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


## Final package and original-EPICA validation (2026-12-21)

- CI Japanese/EPICA test workflow run `50845106074`: **PASS** on Ubuntu and Windows, Python 3.11. The Resource0 unit tests ran as part of the EPICA test discovery; the existing LZSS, Japanese dialogue dump, 66-letter CP932 and nested insertion checks also passed.
- CI packaging workflow run `50845105832`: **PASS**. Artifact ID `17456642203`, name `EsVb_RU_FULL_BUILD_KIT_80_TEST`, size 261,217 bytes, SHA-256 `b2284d083998ae63ccde5333030976bfa042993fb1131be48f5cc099d96cf391`.
- Downloaded package audit: ZIP integrity PASS; 60 files; exactly `01_UNPACK_AND_DUMP.bat` and `02_BUILD_PATCH_REPACK.bat` at archive root; no nested BAT, no EPICA/EXE binaries, and the 80-slot note and patcher are included. Packaged patcher has target word `0x24040050` and pools `321/321/161`.
- The exact patcher extracted from that CI artifact was run against a fresh original Japanese EPICA unpack. Patch+verify PASS for six 80-slot rings and pools 321/321/161. Original container selftest passed (73 known LZSS presets); pack/selftest/unpack recovered all 702 resources, including 73 external and 192 internal LZSS decodes.
- A fresh clean retail unpack compared against the repacked/unpacked result: exactly one payload differs, Resource0 (`resources/0000.bin`, 147,336 bytes). Resource1, all graphics/TIM resources and all remaining payloads are byte-identical to clean retail. Patched Resource0 SHA-256: `c85ccb9d591f1b5ae64a71fab6449c44ecb13f0dd55fc478fa6cafb8af612bc8`.
- Repacked EPICA: 46,120,960 bytes; SHA-256 `a3ef363f8a60abe0259d6b7b1a1aa48d3e40ce2e146c016b2b8c9c670d9c4c05`.
- Exact transition check: original retail was unpacked and patched with the exact accepted 64 kit patcher, then with the exact 80 patcher from the CI artifact. The resulting EPICA is byte-identical to direct retail54→80 output (same SHA-256 above).
- **Runtime gate remains OPEN.** CI and byte comparison validate the Resource0-only patch and pack pipeline, not in-game rendering. Test graphics and story dialogue in-game before accepting this branch. Seed lines above 80 packets may still be truncated.


## Runtime rejection update (2026-12-21)

The user subsequently tested this 80-slot package and reports delayed graphics corruption at a particular point which persists into the next scene. This overrides the previous static package/round-trip PASS. **80 is rejected; do not test or use this as the selected build.** The user selected the existing 72-slot branch `test/resource0-72-poolfix` as the stopping point. See the 72 technical note for the selected settings.
