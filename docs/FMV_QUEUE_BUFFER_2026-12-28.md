# External FMV queue buffer experiment — 2026-12-28

## User observation

After changing the external MP4 to 30 FPS, the user observed alternating native/external frames and stutter. The first 64-slot expansion (60 requested frames ahead) was still insufficient in the user's test. This is a playback observation, not proof of the underlying cause.

## Source finding

- The base runtime had `FMV_RING=32`; the first buffer-only pass raised it to 64.
- The existing prefetch loop requests `FMV_RING - 4`, so a 64-slot ring requests up to 60 frames.
- At 30 FPS, 60 frames are about 2 seconds of lookahead.
- The existing decoded-image memory ceiling is 256 MiB.
- A full 128-slot ring of 720×540 RGBA32 images is 199,065,600 bytes (about 190 MiB), below that ceiling.

## Current isolated change

The patch applicator now raises the pinned `FMV_RING` definition to 128. It accepts the pristine value 32 or the previously installed value 64, preserves line endings, is idempotent at 128, and rejects unexpected values. The unchanged prefetch loop then requests up to 124 frames (about 4.13 seconds at 30 FPS).

Worker count (6), memory ceiling (256 MiB), timestamps/FPS metadata, `sub`, Media Foundation decoding, AAC/XA audio, and native-frame fallback remain unchanged.

## Validation boundary

The regression covers both 32→128 and 64→128, CRLF preservation, idempotence, rejection of an unexpected value, and the 720×540 RGBA memory bound. The existing prefetch loop is unchanged and derives its 124-frame request window from `FMV_RING - 4`. Repository CI and Windows provider compile must pass before treating the code change as ready. The user's full EsVb executable and actual playback still require separate verification.

