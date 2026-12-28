# STELLA MP4 timeline experiment — superseded pending measured duration (2026-12-28)

## Status

The earlier 15/1 (15 fps) change is **not accepted as a verified timing correction**. The user reports that the external MP4 plays at roughly 2x speed and returns to the original disc video around the middle of the cutscene. The same early transition had already occurred during the preceding slideshow, so this is not explained by the frame-ring capacity alone.

## Mapping currently in source

The indexless STELLA mapper assigns one MP4 frame ordinal to each ten-sector MDEC source range:

`source_frame = (source_first_lba - stream_start_lba) / 10`.

Media Foundation then selects a sample at:

`target_pts = frame_ordinal × 10,000,000 × fps_den / fps_num`.

The previous note treated 150 physical sectors/s as proven guest playback cadence and concluded 15 fps. That assumption is not established by the available runtime evidence and must not be used to justify another blind rate change.

## Early fallback path

The provider currently checks that `movie.mp4` opens and can be converted to RGB32, but does not compare its presentation duration with the duration implied by the guest frame count and rate. When Media Foundation reaches EOS before a requested target timestamp, the provider returns failure and the renderer displays the original MDEC frame.

A diagnostic-only update now reports both durations at preload and reports requested target timestamp, MP4 duration, and last decoded sample timestamp on the first video decode failure. This should distinguish a replacement file that is too short from a guest-rate or decode/queue problem.

## Scope and validation boundary

The diagnostic update does not change the guest FPS, frame/LBA mapping, Media Foundation target-PTS formula, frame queue, worker count, audio path, provenance checks, or native fallback. CI must pass before this diagnostic build is considered ready. The runtime issue remains open until the emitted MP4 duration and first failing frame are inspected.
