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
