# STELLA external MP4 guest timeline correction — 2026-12-28

## Confirmed source timing

The original STELLA MDEC extents contain ten physical CD sectors per source frame. The CD-ROM double-speed rate is 150 sectors/s, so the guest video cadence is:

`150 sectors/s ÷ 10 sectors/frame = 15 frames/s`.

The former built-in header used 15/2 (7.5 fps), which corresponds to 75 sectors/s (single speed). That was the wrong timeline for this stream.

## Corrected timestamp mapping

The provider's existing Media Foundation formula is:

`target_pts = frame_ordinal × 10,000,000 × fps_den / fps_num`.

- Old 15/2: 133.333 ms per source frame.
- Correct 15/1: 66.667 ms per source frame.

The game's source frame ordinal stays unchanged. MP4 container FPS is not the guest clock: a 30 fps replacement MP4 is sampled at the 15 fps guest cadence.

## Change and scope

- Built-in STELLA metadata now declares `fps_num=15`, `fps_den=1`.
- The pinned-runtime STELLA test and Python patch integrity test assert the corrected ratio.
- The external-FMV patch hash pins are updated.
- No changes to the LBA/frame mapping, source provenance validation, Media Foundation seek/read implementation, frame queue, worker count, buffer size, audio replacement, or native fallback.

## Validation boundary

Source edits and test assertions are committed on `feature/external-fmv-mp4`. CI must pass before treating the code as ready. Full Windows EsVb product rebuild and in-game MP4 playback are still unverified.
