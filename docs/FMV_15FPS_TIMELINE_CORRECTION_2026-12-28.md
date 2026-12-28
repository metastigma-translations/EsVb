# STELLA MP4 guest timeline — restore 15/2 for A/B playback (2026-12-28)

## Requested test change

The user reported that the 15/1 (15 fps) experiment played the external video at roughly 2x speed and returned to the original disc video around the middle. At the user's request, the built-in STELLA header is now restored to:

- `fps_num = 15`
- `fps_den = 2`
- Guest presentation cadence: **7.5 fps** (one source-frame interval every 133.333 ms).

This is an A/B test, not a claim that the problem is solved. The earlier slideshow also returned to native video around the middle, so the queue capacity is a separate issue.

## Unchanged mapping and decoder

The indexless STELLA mapper still assigns one external MP4 frame ordinal to each ten-sector MDEC LBA range:

`source_frame = (source_first_lba - stream_start_lba) / 10`.

Media Foundation still calculates:

`target_pts = frame_ordinal × 10,000,000 × fps_den / fps_num`.

The MP4 duration/EOF diagnostics remain enabled. Frame/LBA mapping, queue capacity (32), worker count, audio handling, provenance validation, and native fallback are unchanged.

## Validation boundary

The runtime patch and its self-test now require 15/2, and both patcher SHA pins are updated. CI must pass before this test build is treated as ready. The user must verify the same cutscene to determine whether playback speed and the early native-video transition change.

## User playback result — 2026-12-28

The user tested the built-in 15/2 setting in the same cutscene. Playback remained visibly accelerated and there was a delay before the external picture appeared. Changing the MP4 container's declared frame rate to 7.5 fps produced a slideshow rather than correcting playback. Therefore 15/2 is **not validated as the source cadence**, and container retiming is not an accepted workaround. Do not infer the correct guest cadence from either result.

The header FPS affects only the provider's frame-ordinal-to-PTS calculation:

`target_pts = frame_ordinal * 10,000,000 * fps_den / fps_num`.

It does not pace the guest's MDEC frame requests or renderer presentation cadence. The next diagnosis must compare consecutive guest frame ordinals/LBAs with the provider's `target_pts` and selected MP4 `sample_pts`, while separately locating the startup wait. Keep the 15/2 setting as an explicitly failed A/B experiment until the trace identifies the correct mapping; do not make another speculative FPS change.
