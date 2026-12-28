# External FMV queue buffer experiment — 2026-12-28

## User observation

After changing the external MP4 to 30 FPS, the user observed alternating native/external frames and stutter. This establishes a playback symptom, not the underlying cause.

## Source finding

- `FMV_RING` was 32 slots.
- The existing prefetch loop requests `FMV_RING - 4`, so the maximum lookahead was 28 frames.
- At 30 FPS, 28 frames represent less than one second of queue headroom.
- The existing decoded-image memory ceiling is 256 MiB. A full 64-slot ring of 720×540 RGBA32 images is 99,532,800 bytes (about 95 MiB).

## Isolated change

The patch applicator now raises only the pinned `FMV_RING` definition from 32 to 64 after applying the existing external-FMV patch. The existing prefetch loop then requests up to 60 frames. The helper is idempotent and fails closed if the source contains an unexpected ring definition.

Worker count (6), memory ceiling (256 MiB), timestamps/FPS metadata, `sub`, Media Foundation decoding, AAC/XA audio, and native-frame fallback remain unchanged.

## Validation boundary

A regression test covers the exact 32-to-64 transition, CRLF preservation, idempotence, and rejection of an unexpected value. Repository CI must also prove patch application and compilation on Windows. The user's full EsVb executable and actual playback have not been rebuilt or tested by this change; do not claim the fallback is fixed before that acceptance result.

