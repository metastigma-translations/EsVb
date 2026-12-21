> **HISTORICAL / NOT THE SELECTED FIX.** The 94-slot geometric calculation was another unneeded detour and is not part of the working build. The user-confirmed `64_POOLFIX` remains the only accepted Resource0 baseline. Do not apply 94 based on this document.
# Resource0 text atlas VRAM slot limit — 2026-12-21

## Confirmed uploader coordinate formula

The original main executable was decoded using PS-X EXE file offsets `0x800 + (VA - 0x80010000)`.

- Resource0 parent owner initializer `0x80081EBC` writes owner base VRAM X=960 words and Y=256 pixels (owner+0x0A/+0x0C).
- Ring allocator `0x8001FE88` loads the owner's current slot cursor from `owner+0x16`, stores it as the child's base at `child+0x02`, masks requested ring capacity to 8 bits, then increments `owner+0x16` by that capacity.
- Glyph uploader `0x8001EBDC` divides a glyph slot index by18. The quotient selects a horizontal column and the remainder selects a vertical glyph row. Each LoadImage rectangle is 3 VRAM words wide and 14 pixels high per glyph in that run.

Exact mapping:

```text
q = floor(slot_index / 18)
r = slot_index % 18
VRAM_X_words = 960 + 3*q
VRAM_Y_pixels = 256 + 14*r
glyph_rect_width = 3 VRAM words
glyph_rect_height = 14 * run_length pixels
```

A complete column contains18 slots and is3 VRAM words wide. Its height is18×14=252 pixels. The atlas page begins at word X=960; PS1 VRAM is1024 words wide, leaving64 words to the right edge.

## Maximum atlas capacity

`floor(64 / 3) = 21` complete columns. Each column has18 glyph slots:

`21 × 18 = 378` physically addressable glyph slots per owner.

The first two Resource0 constructors each allocate four child rings against this owner; the third allocates two. All ring capacities in one parent are contiguous in the same `owner+0x16` slot-index space.

| Uniform ring size C | 4-ring owner slots | 3-word columns | Last slot | VRAM result |
|---:|---:|---:|---:|---|
| 54 | 216 | 12 | 215 | within |
| 64 | 256 | 15 | 255 | within |
| 94 | 376 | 21 | 375 | within; 2 slots spare |
| 95 | 380 | 22 | 379 | exceeds by 2 |
| 96 | 384 | 22 | 383 | exceeds by 6 |
| 128 | 512 | 29 | 511 | exceeds by 134 |

For C=96, slots378–383 use column quotient21, so their destination starts at X=`960 + 3×21 = 1023` and requests a 3-word transfer. Only word X=1023 is inside VRAM; two words of the transfer lie beyond the 1024-word width. For C=128, 134 slots (378–511) are out of range.

The uniform per-ring maximum across the four-ring constructors is therefore:

`C <= floor(378 / 4) = 94`.

The two-ring Path3 owner reserves only `2×94 = 188` slots and is within the same bound.

## Correct 94-slot backing-pool counts

The independent 44-byte draw-record array uses one spare record beyond the total ring capacity:

- Path1: `4×94 + 1 = 377` records; allocation `377×44 = 16,588` bytes.
- Path2: `4×94 + 1 = 377` records; allocation `16,588` bytes.
- Path3: `2×94 + 1 = 189` records; allocation `189×44 = 8,316` bytes.
- Total draw-record allocation: **41,492 bytes**.

Caller immediates (the callee adds one) and instruction words:

| Resource0 VA | Old caller value | New caller value | New instruction word |
|---|---:|---:|---:|
| `0x800807D0` | 216 | 376 | `0x24020178` |
| `0x800861D8` | 216 | 376 | `0x24020178` |
| `0x8008C910` | 108 | 188 | `0x240200BC` |

The six ring instruction words become `0x2404005E` (94).

## Scratch-buffer hypothesis corrected and withdrawn

The earlier 48/48/48 staging edit is removed. Its justification incorrectly assumed the complete visual text line was written into the 84-byte glyph source buffer at once.

Direct original-instruction evidence:

- `0x80081EBC` sets A2=1 at `0x80081EE8` and stores it at `owner+0x22` at `0x80081F30`.
- `0x800201D4` builds a bounded temporary input chunk and calls `0x8001F1CC`; for an ordinary glyph-producing token it terminates that chunk after one glyph packet.
- At `0x80020194–0x800201A8`, `0x800201D4` checks `owner+0x22`; because the owner initializer sets this to1, it calls `0x8001EBDC` after each parse chunk.
- `0x8001EBDC` completes the pending upload and resets both its pending run-list count and current source pointer to `owner+0x3C` (stores at `0x8001ED24` and `0x8001ED30`).

Thus the9/9/5 source-tile allocations are not required to hold an entire41-glyph line; the previous claim of a42-glyph write into a9-glyph source buffer is withdrawn. The48-tile patch is removed because it is unnecessary and perturbs heap allocation. It was never runtime-tested.

## Runtime status and limit of this correction

The94 calculation proves that every slot assigned by this uniform layout stays inside the physical rightmost64-word VRAM extent starting at X=960. It does not prove that the graphics are now correct in-game: descriptor lifetime, ring reuse, other page users, text clipping, and actual user translation data remain runtime checks.

- 96- and128-slot ring builds are rejected due to out-of-range atlas uploads.
- The48-tile scratch experiment is withdrawn.
- 94 is the maximal uniform ring candidate by the hardware-edge calculation. It has only two atlas slots of spare capacity under the four-ring owner; no further uniform growth is possible without changing the uploader/page arrangement.
- Do not claim a runtime fix until the complete Russian game is tested in the emulator/console.



## Independent package / full-resource isolation verification (2026-12-21)

- Artifact 17445259142, ZIP SHA-256 bef342ede87c522ddca5bfd20b3d6b459834ab58baba7294f40a831521e67b1d; archive has 61 files and exactly two root BATs.
- Applied the exact packaged patcher to fresh retail EPICA unpack. Repacked/self-tested/unpacked and decoded outer 73 / inner 192 LZSS resources.
- Compared original and patched after identical unpack+LZSS decode pipelines. Only Resource0 differs: 11 bytes at 14A18, 14A19, 14AA4, 14B64, 1A420, 1A421, 1A4AC, 1A56C, 20B58, 20BA8, 20C80; Resource0 retains original size 147,336 bytes.
- Resource1 and Resource482 are byte-identical. No other resource changed.
- Retail Resource0 SHA d75fcaa72eba7ebed44565663aa4dc2a41d7d35ea65f911b080a81330a3a0424; patched Resource0 SHA e13dea80787659161f4ca0f61314d930c1a93fdab77fb6eec16bccf04961a983.
- Runtime acceptance remains OPEN: a clean resource diff cannot prove all graphics render correctly in-game.
