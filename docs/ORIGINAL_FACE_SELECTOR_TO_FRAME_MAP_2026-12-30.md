# Original Face selector-to-frame map — 2026-12-30

## Paired resource families

For each `n` from 0 through 49, the original EPICA directory pairs Face image pack resource `215+n` (`0xD7+n`) with selector descriptor resource `357+n` (`0x165+n`). Resource 3's loader at `0x8007F000` loads the descriptor to a per-character block at `+0x1C00` and the Face pack to `+0x2C00`. The block stride is `0x5C00`, based on `manager + 0x4D48 + index * 0x5C00`.

## Selector descriptor format

The native lookup in `0x8007A19C` indexes a 68-entry table of big-endian 16-bit offsets. The first offset is `0x0088`, exactly `68*2` bytes. The code byte-swaps each `LHU`, adds the descriptor base, and reads one byte at the resulting offset. That byte is the Face frame slot (0..5), passed to `0x80081E1C`.

This meaning comes from the actual consumer. These are logical-selector-to-frame-slot maps. No artistic names such as blink, mouth, emotion, or eye pose are assigned to individual selectors.

## Full-corpus validation

- Original `EPICA.BIN` SHA-256: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- 50 Face packs and 50 paired selector descriptors validated.
- 68 selector entries per descriptor; 3,400 entries total.
- All offsets are monotonic, at or beyond `0x88`, inside the corresponding resource, and resolve to slot bytes `0..5`.
- Aggregate frame-slot selection counts:

| Face slot | Selector entries |
|---:|---:|
| 0 | 720 |
| 1 | 1,736 |
| 2 | 58 |
| 3 | 214 |
| 4 | 28 |
| 5 | 644 |

## Native selector call sites

- `0x8007A19C`: takes a per-character index and logical selector, resolves the descriptor offset, reads the slot byte, then calls `0x80081E1C` with the paired Face pack.
- `0x8007A24C`: derives a selector from a 26-entry timing/mask table at `0x80085CD8` and helper `0x80030190`, then calls `0x8007A19C`.
- `0x8007A310`: chooses selector ranges `0x1A..0x1D` or `0x2E..0x35` through its flag branches and `0x80030190`, then calls `0x8007A19C`.
- `0x8007A3B4`: for per-character state value 1, selects from `0x80085D10`, adds `4 + (0x80030190() & 0xF)`, and calls `0x8007A19C`.
- `0x8007FBFC`: under its global feature gate, increments the per-character field `+0x22B6`, wraps at 64, and passes the result as the logical selector to `0x8007A19C`. This directly demonstrates a cyclic 0..63 selector path.

## Face-index selection is a separate state dimension

The resource index is held at per-character field `+0x22CE`; it chooses the paired resource IDs `357+index` and `215+index`. Field `+0x1D2` is written from coordinate-derived grid data in the same large Resource 3 routine. Its linearization uses a 45-cell row stride. Comparisons against `0x2B6`, `0x2B7`, `0x2B9`, and `0x2BA` are spatial-cell conditions, not command IDs. Depending on the internal state branch, the first pair adjusts `+0x22CE`; the latter pair leads into the descriptor/Face resource reload path.

Bounds differ between native branches: one clamps the selected index to 0..38, another to 0..39. Do not generalize either bound to the entire Face resource family without tracing the remaining branches.

## Reproducible audit

`tools/port/audit_epica_face_selector_maps.py` is standard-library-only. Its synthetic self-test passes. Against the original EPICA it writes JSON and a 3,400-row CSV using `--json-out` and `--csv-out`. It validates the exact source SHA before reading resources.

## Next implementation step

Build a read-only runtime trace at `0x8007A19C` (or its caller) that records per-character index, logical selector, descriptor resource ID, resolved slot byte, and active VRAM placement. Then correlate that trace with actual scanout/present cadence. Only after that should the HD replacement path be attached to the native frame selector; do not replace the game-owned state machine with a guessed timer.