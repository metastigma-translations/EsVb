# External FMV fallback after initial frames — 2026-12-28

## Timeline and early-fallback history

The prior 15/1 (15 FPS) setting played at approximately 2x and switched back to native video around the middle. The built-in STELLA header was restored to 15/2 (7.5 FPS) for A/B testing, but the user still reported accelerated playback and an initial delay. Changing the MP4 container's declared rate to 7.5 FPS produced a slideshow and is not an accepted workaround.

The 15/2 field is the guest presentation cadence. It means each MDEC frame ordinal remains visible for about 133.3 ms. The MP4 itself contains 1,380 encoded frames at about 15 FPS and lasts about 92 seconds; this is the correct source duration. The guest takes about 184 seconds to present the 1,380 source images.

## Trace evidence

- Pack 55409: 1,380 guest frames, guest FPS 15/2, computed guest-display duration 184,000 ms, actual MP4 duration 92,063 ms.
- MediaInfo: H.264 AVC, 1,380 frames implied by the stream inventory, 15.000 FPS (VFR 14.927–15.148), 92 seconds.
- Pack 69209: 1,380 frames, 184,000 ms guest presentation versus 92,000 ms MP4 source.
- Pack 83009: 584 frames, 77,866 ms guest presentation versus 38,933 ms MP4 source.
- The previous formula advanced MP4 PTS by the guest interval (133.3 ms) for each frame ordinal. MP4 source frames advance at approximately 66.7 ms. The old formula therefore consumed the video twice as fast and reached the MP4 end near the halfway point of the guest stream.

The first sample timestamp was 266.7 ms. The trace also shows request 27 targeting about 4.13 seconds but accepting a sample at 12.466 seconds, then repeating that same sample timestamp across many requests. The old provider accepted any sample with a timestamp greater than or equal to the target, with no bound on how late it could be.

## Separate startup workload

The first pack's AAC preload decoded 4,060,022 of 8,114,400 required PCM frames in 2,879 ReadSample iterations, then reached EOS and fell back to native XA. The actual elapsed time is not in the trace, but this was confirmed unnecessary work performed before rejecting the AAC track.

## Code correction now being validated

The provider now maps each guest MDEC ordinal onto the MP4 source timeline using the MP4's first-sample timestamp, presentation duration, and frame count. It does not use guest 15/2 as the encoded MP4 FPS. Backwards/large seeks flush queued samples, reject samples more than two source-frame intervals late (with a 100 ms minimum tolerance), and recover by reopening and decoding sequentially if a seek overshoots.

AAC duration is checked against the XA-required duration before decoding PCM. A track more than one XA sector short is rejected immediately; native XA remains in use.

The guest header remains 15/2; the FMV queue remains at 32; provenance validation and native MDEC fallback are unchanged. This branch is not ready for a user playback retest until the Windows Media Foundation workflow passes.
