# Combined 72-slot test: Resource0 story renderer + Resource120 battle renderer (2026-12-25)

## Status and scope

- This is a combined **test build** containing the selected 72-slot configuration for both the Resource0 story renderer and the Resource120 battle-message path.
- It starts from the isolated, previously validated `test/resource0-72-poolfix` branch, based on the user-confirmed 64 baseline `0435e4d405da5ae61e887e1eae366ef68666226a`. It does not change `main`.
- The 80-slot Resource0 experiment was rejected by the user after delayed graphics corruption persisted into the following scene. The combined build does not use 80 or 96 anywhere.
- Resource120 battle rendering is controlled by code in EPICA **Resource1 (overlay ID 1)**. The actual Resource120 command/text resource is ID120. The combined build modifies one instruction in Resource1; it does not rewrite the Resource120 text payload.
- Both patchers are separate, guarded and idempotent. The two-BAT interface remains unchanged.

## Resource0 story renderer: 72

The existing Resource0 patcher retains the previously tested 72 configuration:

- Six ring instructions: `0x24040048` (72).
- Parent backing pools: `289 / 289 / 145` records, including the helper's `owner+8` extra record.
- Aggregate 44-byte backing allocation: 31,812 bytes.
- Four rings per first/second constructor path and two for the third path.

This component is the prior `test/resource0-72-poolfix` implementation; it is not replaced by the battle patch below.

## Resource120 battle renderer: first child ring 72, second ring unchanged at 70

### Confirmed original bytes

Fresh extraction of the original Japanese `EPICA.BIN` confirms Resource1 is `resources/0001.bin`, 181,832 bytes, SHA-256 `75e138f35a9a7ba83654eb0fda7cec96b009fc9e3f1c5545878e01e6a45c20d2`.

The Event120 battle-message allocator is in that Resource1 overlay:

| Resource1 payload offset | Original word | Meaning |
|---:|---:|---|
| `0x26A30` | `0x24040046` | First child ring allocation: 70 |
| `0x26A5C` | `0x0C007FA2` | Guarded call to allocator `0x8001FE88` |
| `0x26AD0` | `0x24040046` | Second child ring allocation: 70; must remain unchanged |
| `0x26AE4` | `0x0C007FA2` | Guarded second call to allocator `0x8001FE88` |

### Exact patch

Only the first ring's immediate is changed:

- `Resource1 + 0x26A30`: `0x24040046` (70) → `0x24040048` (72).
- The patch changes exactly one byte at offset `0x26A30` in the Resource1 payload.
- The two allocator-call guards remain unchanged.
- The second ring at `Resource1 + 0x26AD0` remains exactly 70. This is intentionally not changed.

The user-relevant command in Resource120 is Scenario 0, `+0x4C`, bytes `0A 01 02 00`: text block 2, event record 0. That event record owns the first child range.

### Resulting allocation ranges and bounds

| Event child | Capacity | Packet range |
|---|---:|---:|
| Event record 0 (target battle message) | **72** | `[0, 72)` |
| Event record 1 (unchanged) | 70 | `[72, 142)` |
| **Combined** | **142** | `[0, 142)` |

The combined 142 entries are below both relevant documented bounds:

- Glyph source staging allocation: 160 entries — 18 entries remain.
- Persistent draw-record/atlas metadata pool: 288 entries — 146 entries remain.

This is deliberately a small increase from 70 to 72, not the rejected 160-slot experiment. The 160-slot experiment changed the first ring to 160 and was not a visible-row recycling algorithm; it merely delayed ring reuse. Do not describe this 72 test as a complete line-retention/scrolling fix.

## Combined build integration

The normal build order is now:

1. Insert user text and merge the existing Russian font overlay as before.
2. Apply Resource0 story-ring patch and verify its 72 layout.
3. Apply Resource120 battle-ring patch to Resource1 and verify 72/70, including both allocator-call guards and total allocation bounds.
4. Pack EPICA.
5. Re-unpack all 702 resources and verify both patch states independently.
6. Run the existing font, BE16, Event BE16 and nested-LZSS checks.

The root entry points remain exactly `01_UNPACK_AND_DUMP.bat` and `02_BUILD_PATCH_REPACK.bat`.

## Validation and runtime gate

The Resource120 patcher accepts only a consistent original 70/70 state or the target 72/70 state. It refuses unknown instructions, any change to the second ring, wrong allocator calls, unsafe manifest paths, or incomplete manifests. It is idempotent and asserts that only one Resource1 byte changes.

Static validation includes unit tests, exact original-byte guards, EPICA self-test, pack/re-unpack of all 702 resources, and decoded-payload comparison. These checks do **not** prove that graphics remain safe during actual gameplay. Runtime testing must cover the battle-message scene where the 70-slot overwrite was observed, then continue through the next battle/menu/scene transition. The story path also retains the previously documented requirement to test the 72 build beyond the moment when 80 previously failed.

**Selected test capacities in this archive: Resource0 = 72; Resource120 battle first ring = 72; Resource120 second ring = 70.**

## Original EPICA round-trip checkpoint

- Fresh original Japanese container: `EPICA.BIN` SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- Repacked container after both ring patches: SHA-256 `f6d41340001f90dd89c934a87743d8fbd4f8e6a197f1e5921fb9903e0bdc81b8`.
- Container size remained 46,120,960 bytes. All 73 known outer-LZSS self-tests passed; all 192 inner-LZSS resources were decoded and re-verified.
- Decoded payload comparison against clean original: exactly two resources changed — Resource0 (11 bytes at its documented ring/pool words) and Resource1 (1 byte at `+0x26A30`). Resource120 text payload and the other 700 decoded resources are byte-identical.
- This is static/container validation only. The combined game build still needs the user's runtime test in both story and battle rendering paths, including scene transitions.


## CI and packaged-artifact validation (2026-12-25)

- Japanese/EPICA test workflow run `51769881447`: **PASS** on Ubuntu and Windows, Python 3.11. The EPICA test discovery ran 61 tests on each platform; all 9 `Resource120BattleRingTests` passed, including one-byte footprint, idempotence, unchanged second ring, two allocator-call guards and manifest safety.
- Package workflow run `51769963511`: **PASS**. Artifact ID `17841609232`, `EsVb_RU_FULL_BUILD_KIT_72_BOTH_TEST.zip`, 269,388 bytes, SHA-256 `d1a01d47fd543f1910eedca9b0be9b5653dd07195ba9277a2b0dd53d55edb0f8`.
- Downloaded archive audit: ZIP integrity PASS; 62 files; exactly `01_UNPACK_AND_DUMP.bat` and `02_BUILD_PATCH_REPACK.bat` as BAT files, both at archive root; no nested BAT, test folders, or original/translated game binaries. The archive contains both Resource0/Resource120 patchers and this combined technical note.
- The **exact patchers extracted from the CI archive** were run against a fresh original Japanese EPICA unpack. Both patch and verify passed; full repack and re-unpack passed all 702 resources. The 73 outer-LZSS self-tests and all 192 inner-LZSS resource decodes passed.
- Clean-retail vs repacked/unpacked decoded-payload comparison found exactly two changed resources: Resource0 (11 bytes) and Resource1 (1 byte, only `+0x26A30`). Resource120 text data and the other 700 decoded resources are byte-identical.
- Repacked container from exact archived tools: 46,120,960 bytes; SHA-256 `f6d41340001f90dd89c934a87743d8fbd4f8e6a197f1e5921fb9903e0bdc81b8`.
- This remains a **test kit**, not gameplay acceptance. Test the battle text through the previously affected message and into the following scene; also exercise Resource0 story scenes, including the scene-transition path where the 80-slot attempt previously failed.
