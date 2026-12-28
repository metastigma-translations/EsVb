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
