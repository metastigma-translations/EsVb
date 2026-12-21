# Resource0 72-slot test candidate (based on 64_POOLFIX)

**Status: TEST CANDIDATE ONLY — not the accepted baseline.** The normal `main` branch remains the user-confirmed `64_POOLFIX`. This experiment lives on `test/resource0-72-poolfix`, created directly from `main` commit `0435e4d405da5ae61e887e1eae366ef68666226a`.

## Confirmed source layout

The selected 64 baseline changes six Resource0 child-ring immediates from 54 to 64 and enlarges the three parent draw-record arrays to 257/257/129 records. The first two constructor paths each allocate four rings (EA80 and EA98 across two loop iterations); the third path allocates two EA80 rings. Each draw record is 44 bytes.

## 72-slot arithmetic

For a target ring capacity (C=72), the required reservations are:

| Constructor path | Ring instances | Child slots reserved | Parent owner+8 count | Allocation |
|---|---:|---:|---:|---:|
| Path 1 | 4 | 4 × 72 = 288 | 289 | 12,716 bytes |
| Path 2 | 4 | 4 × 72 = 288 | 289 | 12,716 bytes |
| Path 3 | 2 | 2 × 72 = 144 | 145 | 6,380 bytes |
| **Total** | **10** | **720** | — | **31,812 bytes** |

The parent count is child reservations plus one because helper `0x80081EBC` stores `owner+8 = caller argument + 1`.

Against the 64 baseline, the parent pool counts change from `257/257/129` to **`289/289/145`**. The backing allocation rises from 28,292 to 31,812 bytes, a **3,520-byte** increase.

## VRAM geometry check

The previously documented uploader geometry permits at most 378 physical glyph slots per owner. The first two paths use four rings each:

- 64 slots: 4 × 64 = 256 slots per owner.
- 72 slots: 4 × 72 = 288 slots per owner.
- 72 remains below the 378-slot physical bound by 90 slots per owner.

The third path uses two rings (144 slots at capacity 72). Therefore 72 does not cross the documented atlas boundary that invalidated 96 and 128. This is only a static geometry check; it does not prove runtime stability.

## Exact Resource0 patch words

Six ring instruction sites, all in Resource0:

- `0x8008085C`, `0x8008091C`
- `0x80086264`, `0x80086324`
- `0x8008C960`, `0x8008CA38`

Target ring instruction: **`0x24040048`** (72).

Three parent backing-count instruction sites:

| VA | Caller immediate | Stored owner+8 count | Target instruction |
|---|---:|---:|---:|
| `0x800807D0` | 288 | 289 | `0x24020120` |
| `0x800861D8` | 288 | 289 | `0x24020120` |
| `0x8008C910` | 144 | 145 | `0x24020090` |

The patcher must recognize only three complete, internally consistent layouts: retail 54 (`217/217/109` pools), accepted 64 (`257/257/129` pools), and target 72 (`289/289/145` pools). It may convert either 54 or 64 to 72; mixed or unknown ring/pool states must be rejected. Verification must accept only the complete 72 layout. Patching an already-72 resource must be idempotent.

## Scope limits

This experiment changes only the six Resource0 ring immediates and three matching Resource0 backing-count immediates, plus the patcher/tests/build report/package metadata needed to make a separate test kit.

It does **not** change:
- the normal `main` branch or the known-good 64 package;
- Resource1 or Event120;
- scratch/staging owner counts;
- EXE, TIM, P0/P1/P2, atlas contents, font BMP, font metrics, or translation text.

No ring, atlas, font, or texture edits are to be copied into the accepted baseline.

## Validation plan and acceptance boundary

1. Unit-test patching stock 54 → 72, accepted 64 → 72, idempotence, exact byte footprint, all call guards, and rejection of mixed/unknown states.
2. Run the existing Japanese/EPICA test workflow on Windows and Ubuntu.
3. Build a separately named `EsVb_RU_FULL_BUILD_KIT_72_TEST` artifact; inspect ZIP integrity, exact two root BATs, no nested BATs, no game binaries, and no Resource1/Event120 patcher.
4. Apply the exact packaged patcher to a fresh retail EPICA unpack, run patch and verify, repack/self-test/unpack, then byte-compare all 702 resources. Only Resource0 should differ.
5. The user must test the actual translated game for dialogue completeness, graphics integrity, and general renderer stability. CI, patcher tests, and EPICA round-trip are not runtime acceptance.

**Current status at creation:** arithmetic and instruction encodings are derived from the accepted 64 patcher and documented Resource0 constructor topology. All runtime effects remain **Open** until tested in-game.


## Validation results (2026-12-21)

### CI and package

- Japanese/EPICA test workflow run `50828036031`: **PASS** on `windows-latest / Python 3.11` and `ubuntu-latest / Python 3.11`. This workflow discovers and runs the EPICA test suite, including `test_resource0_text_ring.py`; both jobs completed successfully.
- Package workflow run `50828645620`: **PASS**. It produced the separate `EsVb_RU_FULL_BUILD_KIT_72_TEST` artifact. The final artifact ID, ZIP size and SHA-256 are recorded in the branch handoff/status so the packaged document does not contain a self-referential archive checksum.
- The downloaded ZIP passes `zipfile.testzip()`: 60 files, exactly the two root BAT files (`01_UNPACK_AND_DUMP.bat`, `02_BUILD_PATCH_REPACK.bat`), no nested BAT, no game binaries and no Event120 references. Packaged patcher has target `0x24040048` and pools `289/289/145`. Build report records path pools `289/289/145`.

### Original EPICA patch / repack round trip

- Used the exact packaged `epica_tool.py` and `resource0_text_ring.py` against a fresh unpack of Library source `Epica Stella (Japan).zip` (original EPICA.BIN, 46,120,960 bytes).
- Original unpack: 702 resources; 73 external LZSS resources decoded. Patcher and verify both report PASS; six ring sites read back as 72 and parent draw-record pools as `289/289/145` (12,716 / 12,716 / 6,380 bytes).
- Repacked EPICA: 46,120,960 bytes; SHA-256 `b723cfe8f5dbac4d703c2f738c6bb936855ed136be88bc68d331d9b8200442d7`. The output reported changed resource ID `0` (Resource0).
- The exact packaged tool's EPICA self-test passed all 73 known LZSS resources. Re-unpack recovered all 702 resources.
- Clean-retail vs repacked-patched comparison: exactly one resource differs — Resource0, same size 147,336 bytes. Exactly 11 bytes changed at offsets `0x14A18`, `0x14A19`, `0x14AA4`, `0x14B64`, `0x1A420`, `0x1A421`, `0x1A4AC`, `0x1A56C`, `0x20B58`, `0x20BA8`, `0x20C80`. Resource1 and Resource482 are byte-identical. All other 700 resources are byte-identical.

### Runtime acceptance remains open

- This proves the 72 patch survives the EPICA pack/unpack pipeline and is isolated to Resource0 in the original Japanese container.
- It does **not** prove that the translated game runs correctly or that graphics remain intact. The user must test the actual translated build for longer dialogue, normal renderer stability, and graphics integrity.
- Keep this candidate on `test/resource0-72-poolfix`. Do not merge to `main`; the user-confirmed `64_POOLFIX` remains the accepted baseline until explicit runtime acceptance.


## User decision after 80-slot delayed graphics regression (2026-12-21)

- **Confirmed user runtime report on 80:** graphics become corrupted at a particular point; corruption remains visible after transition into the following scene. This is a delayed/persistent graphics regression, so the 80-slot candidate is rejected even though its static EPICA checks passed.
- **User-selected target:** stop capacity expansion at **72 slots**, using this branch's exact 72 configuration derived from the accepted 64 baseline. The user had previously tested 72 and reported no visible graphics break at that point, although the visual difference from 64 was difficult to distinguish. Treat that as a positive but limited runtime observation, not proof for every scene.
- 72 configuration stays: six ring words `0x24040048`; parent words `0x24020120 / 0x24020120 / 0x24020090`; resulting owner+8 counts `289/289/145`.
- 72 requires 288 atlas slots per four-ring owner, leaving 90 below the documented 378-slot geometry. Its record arrays allocate 31,812 bytes total, +3,520 bytes over 64 and 3,520 bytes below 80.
- Do not increase above 72 on the current Resource0 design. Keep this branch isolated from `main` unless the user separately directs promotion. Keep the 80 branch and its runtime regression documented as rejected history.
- **Runtime status:** 72 is the selected working target based on the user's prior graphics observation and current instruction. Because 80's failure was delayed and persisted across a scene boundary, the next validation of 72 should include the same scene transition and subsequent scene, not only the moment of initial dialogue rendering.
