> **RETRACTED — DO NOT APPLY.** The 48/48/48 scratch-buffer experiment was incorrect and is not part of the selected build. Restore and keep the original owner configuration; use the user-confirmed `64_POOLFIX`.
> **RETRACTED PATCH HYPOTHESIS (2026-12-21).** The earlier 48/48/48 change was unnecessary. The renderer flushes the temporary glyph source after each bounded Resource0 parser chunk because `owner+0x22=1`; see `docs/RESOURCE0_VRAM_ATLAS_SLOT_LIMIT_2026-12-21.md`. Keep the original9/9/5 source-tile counts. The remaining text below is retained as historical analysis and includes estimates that have since been corrected.

# Resource0 glyph-staging buffer capacity audit — 2026-12-20

## Confirmed second capacity, separate from the draw-record ring

The previous 64/96/128 analysis resized the 44-byte draw-record array, but missed the separate 84-byte-per-glyph staging buffer allocated by the same owner.

Main-EXE allocator `0x8001E548` allocates these independent arrays from the owner fields:

- `owner+0x30`: 0xC4-byte manager.
- `owner+0x3C`: **84 × owner+0x04 bytes**, one decoded 4-bpp glyph tile per slot.
- `owner+0x34`: **44 × owner+0x08 bytes**, one draw/SPRT record per ring packet.
- `owner+0x38`: **64 × owner+0x06 bytes**, one child-state record per child.

The 44-byte formula for `owner+0x08` was correct. It is not the complete graphics/rendering capacity calculation because the 84-byte staging buffer has its own independent count.

## Actual Resource0 constructor inputs

The three Resource0 first-owner constructors pass the following first-owner fields through `0x80081EBC`, which stores each stack argument plus one:

| Resource0 constructor | caller value for owner+4 | actual owner+4 | staging buffer | ring pool count at original 54 |
|---|---:|---:|---:|---:|
| Path 1, `0x800807D8` | `s1=8` | **9 glyphs** | **756 bytes** | 217 draw records |
| Path 2, `0x800861E0` | `s1=8` | **9 glyphs** | **756 bytes** | 217 draw records |
| Path 3, `0x8008C914` | `4` | **5 glyphs** | **420 bytes** | 109 draw records |

For completeness, other owner objects initialized nearby use different staging counts (Path 1/2 secondary objects: 161 and 55; Path 3 secondary object: 49). They are not the first owner passed to the EA80/EA98 ring allocator and have not been folded into the table above.

## Confirmed write path and why the omitted size matters

- `0x800201D4` builds a temporary text chunk and stops at LF; the current line is sent to `0x8001F1CC`.
- `0x8001F1CC` loops over that line. Its glyph branches call `0x8001EDF4` once for each rendered glyph.
- `0x8001EDF4` reads the current staging pointer from `manager+0x08`, writes one 84-byte glyph tile, advances the pointer by 84, and stores the advanced pointer back to `manager+0x08`.
- There is no capacity comparison against the staging allocation in `0x8001EDF4` or in the glyph loop in `0x8001F1CC`. The latter continues until the line chunk's NUL terminator.
- The upload routine `0x8001EBDC` consumes the queued run list and resets `manager+0x08` to `owner+0x3C`. It is a separate consumer/reset step; the parser does not cap the number of glyphs it writes to `owner+0x04`.
- Therefore the original 9-/5-glyph staging allocations are not sufficient for translated lines longer than those counts unless another caller splits the text earlier. The direct Resource0 renderer path segments at LF, not at a 9-glyph boundary.

## Measured Russian line sizes in the saved seed snapshot

The snapshot `EsVb_RU_FULL_BUILD_KIT_ID120_SEED_IMPORT_FIXED.zip` was re-read and its translations were encoded with the current `jp_text_tool.py::encode_game_text`. Each encoded non-control character contributes one glyph packet; LF starts the next renderer chunk.

| Bank | Non-empty translated lines | Longest line | Lines longer than 9 glyphs |
|---|---:|---:|---:|
| Resource481 | 41 | 32 | 23 |
| Resource482 | 110 | **42** | 64 |
| Resource483 | 31 | **42** | 24 |
| Resource647 | 18 | 33 | 10 |

This is a concrete mismatch: the Resource482/483 story banks contain lines of up to 42 glyph packets, while their first-owner staging buffer is only 9 glyphs (756 bytes) in the two corresponding Resource0 setup paths. A 42-glyph line writes 3,528 bytes before the buffer is reset; that exceeds 756 bytes by 2,772 bytes. Path 3's 5-glyph buffer is 420 bytes, so it is also below the same line maximum.

**Confirmed arithmetic:** the source staging buffer must be at least 42 glyph tiles (3,528 bytes) to hold the longest line in this saved snapshot. A 48-slot staging buffer would be 4,032 bytes and provide six slots of margin. This is a separate dimension from the 44-byte draw-record ring and its backing pools.

## Status of the previous ring calculations

- The draw-record arithmetic remains internally consistent: four rings × C plus one spare record gives owner+8 = 4C+1 for Paths 1/2; two rings × C plus one gives 2C+1 for Path 3.
- That calculation alone was insufficient to establish runtime safety. The omitted 84-byte staging-buffer count is a separate, smaller capacity and is a concrete explanation for graphics/rendering corruption with longer Russian lines.
- The 96-slot package is **not runtime-accepted**. The user reports graphics still broken. Do not issue another ring-size-only variant.
- The 128- and 96-slot variants are rejected as tested runtime outputs. Do not infer that merely reducing 128 to 96 resolves the defect.
- Next engineering step: implement a guarded Resource0-only change for the first-owner staging counts, keep the 44-byte ring/pool values separate, verify all call-site inputs and scratch pointers statically, then build a fresh package and wait for an in-game result. Do not modify font BMP, TIM/P0/P1/P2 resources, text data, Resource1/Event120, or the executable in this staging-buffer patch.


## Guarded Resource0 first-owner staging-buffer patch prepared

The patcher raises the independent first-owner glyph staging capacity from 9/9/5 to 48/48/48 tiles (84 bytes each) while retaining the separate 96-slot ring and 385/385/193 draw-record pools.

Exact Resource0 decoded payload instruction changes:
| VA | Old word | New word | Purpose |
|---|---:|---:|---|
| `0x80080774` | `0x24110008` | `0x2411002F` | Pass caller value 47; owner+4 becomes 48 in init helper |
| `0x800807E0` | `0x3404EA00` | `0x24110008` | Restore s1=8 before the secondary owner init |
| `0x800807E4` | `0x02E42021` | `0x26E4EA00` | Equivalent pointer calculation via addiu a0,s7,-0x1600 |
| `0x80086184` | `0x24110008` | `0x2411002F` | Pass caller value 47 for path 2 |
| `0x800861E8` | `0x3404EA00` | `0x24110008` | Restore s1=8 before secondary owner init |
| `0x800861EC` | `0x02C42021` | `0x26C4EA00` | Equivalent pointer calculation via addiu a0,s6,-0x1600 |
| `0x8008C8F8` | `0x24020004` | `0x2402002F` | Path 3 caller value 47; owner+4 becomes 48 |

The add-one in `0x80081EBC` is why the caller immediate is 47 rather than 48. Paths 1/2 explicitly restore s1 before the next parent-owner initialization; the secondary owners therefore retain their original capacities. Path 3 changes only its first-owner owner+4 argument.

Built first-owner staging allocations:
- Path 1: 48 × 84 = 4,032 bytes (increase +3,276).
- Path 2: 48 × 84 = 4,032 bytes (increase +3,276).
- Path 3: 48 × 84 = 4,032 bytes (increase +3,612).
- Total additional staging allocation: **10,164 bytes**.

The draw-record pools remain a separate calculation: 385/385/193 records × 44 bytes. The two capacity families are reported separately in BUILD_REPORT_RU.json. The combined patch changes only these seven first-owner constructor instructions and the nine ring/draw-pool instructions in Resource0; it does not modify the EXE, Resource1/Event120, TIM/P0/P1/P2 resources, font BMP, or translation text.

The 48-tile target is six tiles above the maximum 42-glyph line measured in the saved translated seed snapshot. It proves capacity for that per-line size only. It does not by itself prove the aggregate number of glyphs queued before `0x8001EBDC` resets manager+8; callback/flush timing and multi-child aggregation remain runtime validation items. The build remains a test candidate, not an accepted runtime result.


## Correction from direct renderer-byte emulation: 87 glyph packets, not 88

The previous estimate of 88 glyph packets counted one non-glyph byte. Re-counting the exact saved translated records with the same byte classes as main-EXE `0x8001F1CC` gives:

- Two-byte CP932/custom marker token: one glyph packet, except the engine's special `81 40` space path (not present in the measured Russian encoded text).
- Single-byte printable range `0x28..0x7E`: one glyph packet.
- LF `0x0A`: line-control path, no glyph decoder call.
- Quote `0x22` immediately following LF: ignored by this renderer branch, no glyph decoder call.
- The custom Russian space pair `84 9F` is one glyph packet.

The inspected saved seed ZIP and extracted JSON files contain identical translations. Recounted maxima:
| Bank | Records | Max glyph packets per record | Max glyphs in a single line | Max non-empty lines in a record |
|---|---:|---:|---:|---:|
| Resource481 | 21 | 54 | 31 | 3 |
| Resource482 | 46 | **87** | **41** | 5 |
| Resource483 | 15 | **87** | **41** | 3 |
| Resource647 | 9 | 40 | 32 | 3 |

Resource482 record 16 has 87 actual glyph packets and three LF controls. The 88 estimate is withdrawn. The older 91 estimate incorrectly included LF bytes and the quote after one LF. This does not change the key conclusion: 48 staging tiles cannot hold the full record; 96 tiles can hold 87 with nine tiles of margin.

## Exact meaning of the 4/8/12 update loop

The Resource0 update loops at `0x80084A54` and `0x8008A334` call `0x800201D4` repeatedly on the same descriptor while its text pointer advances. Their iteration limit is 4, 8, or 12 according to the current state. The loop is not multiplying the required staging capacity by 4/8/12; it is allowing up to that many successive text chunks/lines from the same record during the update. Since the longest measured record has at most five non-empty lines and 87 glyph packets total, the per-stream staging bound is 87 for that saved snapshot, provided the callback flush/reset occurs between separate update frames as traced.

## Path 3 contains two parser descriptors before the completion check

The path3 update loop at `0x8007DA6C` calls `0x800201D4` first on descriptor base `context+0xEAB0+24*index` (call at `0x8007DAB8`), then on `context+0xEA80+24*index` (call at `0x8007DB78`). It checks the second parser's return value after both calls. Thus two text-descriptor parses can happen in one loop iteration before the completion flag is changed.

The constructor has two parent-owner objects: `context+0xE9C0` with owner+4=5, owner+6=3, owner+8=109; and `context+0xEA40` with owner+4=49, owner+6=4, owner+8=49. The ring descriptors explicitly initialized by the two `0x8001FE88` calls at `0x8008C980` and the loop back-edge are based at `context+0xEA80` and `context+0xEA98`, both attached to the first owner `E9C0`. The update also processes the separate `EAB0` descriptor.

**Still Open:** the `EAB0` descriptor's live owner pointer at `EAB0+4` has not yet been tied conclusively to either `E9C0`, `EA40`, or another owner setup path. It must not be assumed that the second parent `EA40` owns that descriptor merely because its address is nearby. If both path3 descriptors point at one parent manager, their staging writes can accumulate before reset; if they point at separate managers, each needs its own 87-tile capacity. This is the remaining blocker before choosing a final scratch-pool count or producing another package.

## Current conclusion

- The 44-byte draw-record pool formula `[385,385,193]` for the six 96-slot ring sites is arithmetically correct for the three traced ring-parent constructors.
- The earlier 48-tile staging candidate is **insufficient** for the measured 87-glyph story record and is not a runtime fix.
- A 96-tile staging array is the minimum tested-snapshot capacity for one independent parser stream (9 glyphs margin); path3 owner/sharing topology is still Open.
- Do not issue a further build until the EAB0 descriptor owner and callback aggregation are resolved. Neither static package success nor the Resource0-only EPICA round-trip certifies runtime graphics.
