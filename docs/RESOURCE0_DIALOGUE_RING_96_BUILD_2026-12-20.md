> **REJECTED — DO NOT USE.** The 96-slot experiment did not fix the user's glyph-loss problem and the user reports graphics corruption. The selected known-good baseline is `EsVb_RU_FULL_BUILD_KIT_64_POOLFIX.zip`.
# Resource0 story-dialogue ring expansion — 96 packets (2026-12-20)

> **REJECTED (2026-12-21):** the 4-ring atlas layout needs384 slots, while the uploader has at most378 physical slots from base X=960. The last six are out of range. See `docs/RESOURCE0_VRAM_ATLAS_SLOT_LIMIT_2026-12-21.md`; use the 94-slot geometry candidate, not this historical96 build.

## Runtime feedback that supersedes the 128-slot experiment

The user tested the 128-slot build and reported that rendering broke and graphics were corrupted. This is a confirmed gameplay regression report. The specific cause has not been isolated, so the 128-slot result is rejected as a usable build regardless of its previous static allocation checks.

The ring target is reduced from 128 to 96. This is a compromise between the former 64-slot build and the rejected 128-slot build: it reduces the Resource0 draw-record backing allocation by 14,080 bytes from the 128-slot layout, while retaining more text capacity than 64.

## Capacity and backing-pool arithmetic

The known longest translated story record in the inspected seed snapshot is 91 encoded glyph packets (Resource482: 91; Resource483: 90). A 96-packet ring leaves only five packets above that maximum. This margin is tight and is the explicit trade-off made to reduce memory allocation after the user's report. It must not be described as a proven runtime fix until the user tests this build.

The three parent arrays hold 44-byte draw records. Each path reserves one record in addition to the sum of its rings:

| Constructor | Rings | Capacity per ring | Draw-record count | Allocation |
|---|---:|---:|---:|---:|
| Path 1 (0x800807D8) | 4 | 96 | 385 | 16,940 bytes |
| Path 2 (0x800861E0) | 4 | 96 | 385 | 16,940 bytes |
| Path 3 (0x8008C914) | 2 | 96 | 193 | 8,492 bytes |
| **Total** | **10** | | **963** | **42,372 bytes** |

For comparison:
- The old 54-slot layout uses pools 217/217/109, totaling 23,892 bytes.
- The earlier 64-slot layout uses pools 257/257/129, totaling 28,292 bytes.
- The rejected 128-slot layout uses pools 513/513/257, totaling 56,452 bytes.
- The 96-slot layout is 14,080 bytes smaller than 128 and 14,080 bytes larger than 64.

The main-EXE allocator at 0x8001FE88 masks requested capacity with 0x00FF at 0x8001FF10. Therefore 96 is preserved by the allocator; 256 is not valid. Renderer 0x800201D4 reads the ring capacity as a halfword.

## Resource0 instruction changes

The six ring immediates are set to 96 (instruction word 0x24040060) at:
- 0x8008085C, 0x8008091C
- 0x80086264, 0x80086324
- 0x8008C960, 0x8008CA38

The three parent-pool arguments are set to:
- 0x800807D0: 384, yielding owner count 385
- 0x800861D8: 384, yielding owner count 385
- 0x8008C910: 192, yielding owner count 193

The matching instruction words are 0x24020180, 0x24020180, and 0x240200C0. Parent initialization stores owner+8 = caller argument + 1; the allocator creates one 44-byte record per count.

The patcher still checks all eight parent/child allocator call sites and all three loop back-edges. It writes only the six ring words and three pool words. The byte-level footprint depends on the input layout because some immediate bytes already match: retail 54→96 changes 11 bytes, 64→96 changes 9 bytes, and 128→96 changes 12 bytes. The exact changed-byte set is checked against the source payload, and no bytes outside the nine guarded instruction words may change.

## Safe transition behavior and isolation

The patch command accepts only four fully matched Resource0 layouts: retail 54, the previous 64-slot layout, the rejected 128-slot layout, and the target 96-slot layout. It refuses mixed/unknown states. This allows a clean original unpack or a previously patched 64/128 work directory to be normalized to 96. The verify command accepts only the 96-slot target.

No Resource1/Event120 instruction, EXE instruction, TIM, graphics payload, font BMP, or translation text is edited by this patcher. It changes only the 12 Resource0 bytes listed above. The reported gameplay graphics/rendering regression is not yet explained by static inspection; reducing allocation is a testable mitigation, not a proven diagnosis.

## Validation gate

The package must retain exactly two root BAT entry points. The patcher unit tests must cover original-to-96, 64-to-96, 128-to-96, idempotency, exact 12-byte footprint, guard checks, and rejection of mixed states.

Static EPICA pack/self-test/unpack can prove container integrity and Resource0-only patch scope. It cannot prove that graphics and story dialogue render correctly at runtime. The runtime gate remains open until the user tests the 96-slot build in-game.


## Static validation and build package (2026-12-20)

- CI package run: `50647976014` PASS; Japanese/EPICA tests run: `50647976018` PASS on Ubuntu and Windows (Python 3.11).
- Artifact ID `17374717071`; ZIP size 261,912 bytes; SHA-256 `71e61d768fec700982e95a42205c3c67bc0e6afee6ef897ccdff54d537108a31`. Package has exactly two root BATs, no nested BAT, test directory, or Event120 artifacts.
- Applied the exact package patcher to a fresh copy of the retail EPICA unpack. Six rings verified at 96; backing pools verified at 385/385/193. Repacked/self-tested/unpacked successfully.
- All 702 raw decoded resource payloads compared; only Resource0 changed (11 byte positions from stock 54 to 96). Resource1 and Resource482 remained byte-identical. External LZSS 73/73 and internal LZSS 192/192 decoded.
- Repacked original-based EPICA SHA-256 `d70664331e42c96bfc3e0ce441c75644e4a8b9c59335e619f8486118e328cb25`; Resource0 payload SHA-256 `443a719ab299097cc7cd9c83d890e840b390e59c70ae5892cb6e6cbd3e30de0c`.
- These are static/package checks only. The 96-slot runtime graphics/rendering acceptance gate is still OPEN, with only five packets beyond the longest measured story entry.


## Important runtime correction — separate glyph staging pool

The 96-slot draw-record pool arithmetic does not address the separate 84-byte glyph-staging buffer. The user reports 96 graphics are still broken. See `docs/RESOURCE0_GLYPH_SCRATCH_OVERFLOW_2026-12-20.md`: first-owner staging counts are only 9/9/5, while the saved Russian story seed has lines up to 42 glyphs. The 96-slot package is not runtime-accepted and no further ring-only build should be issued.
