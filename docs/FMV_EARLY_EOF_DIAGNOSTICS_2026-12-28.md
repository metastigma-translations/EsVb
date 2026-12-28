# External FMV timing and early fallback diagnosis — 2026-12-28

## User-visible behavior

The user reports an initial delay, external playback at roughly 2x speed, then a return to the original disc video around the middle of the scene. The same premature transition occurred during the earlier slideshow, so queue capacity alone is not the cause. The accepted queue baseline remains 32 slots.

## Confirmed source timing

For STELLA SetLoc 55409, the source contains 1,380 original MDEC frames. The MP4 also contains 1,380 encoded video frames at 15 FPS (VFR range 14.927–15.148) and lasts about 92 seconds. The index's 15/2 value is the guest's presentation cadence: 7.5 FPS, or 133.3 ms per MDEC image. Therefore the same 1,380 MP4 images are presented over about 184 seconds in-game. The MP4 is not a half-length/incomplete video.

The old provider used the guest FPS to calculate source-reader timestamps. That advanced the MP4 target by 133.3 ms for every ordinal instead of approximately 66.7 ms, consuming the 92-second source in roughly 92 seconds of guest playback and reaching its end around ordinal 690. This explains the 2x appearance and midpoint fallback without changing the guest 15/2 header.

The same count/duration relationship is present in the other built-in streams: 69209 has 1,380 frames (about 92 seconds at 15 FPS); 83009 has 584 frames (about 38.9 seconds at 15 FPS).

## Separate Media Foundation seek defect

The trace shows that the provider sometimes returned a sample many seconds later than requested. For example, request 27 asked for a target near 4.13 seconds but accepted a sample timestamp of 12.466 seconds; subsequent requests repeatedly accepted that same timestamp. The code only required sample_time >= target_pts, so a grossly late sample was reported as a successful decode.

The update now:
- derives source PTS from MP4 first-sample PTS, media duration, and index frame count, not guest FPS;
- flushes queued video samples before a backwards/large seek;
- enforces a maximum accepted sample lateness of two source-frame intervals (at least 100 ms);
- if a seek still overshoots, reopens the source reader and advances sequentially from the beginning rather than displaying a frame from far ahead.

Microsoft documents that Source Reader seeking is not frame-accurate and normally starts at a preceding key frame; applications must read forward to the target. It does not justify accepting a frame several seconds after the requested timestamp. See Microsoft Learn: [SetCurrentPosition](https://learn.microsoft.com/en-us/windows/win32/api/mfreadwrite/nf-mfreadwrite-imfsourcereader-setcurrentposition) and [processing data with the Source Reader](https://learn.microsoft.com/en-us/windows/win32/medfound/processing-media-data-with-the-source-reader).

## Initial delay / AAC

The trace reports that the first pack's AAC track yielded 4,060,022 decoded PCM frames against 8,114,400 required for the XA duration; after 2,879 read iterations it reached EOS and was rejected in favor of native XA. This is a confirmed, unnecessary preload workload. The trace has no wall-clock timestamps, so it cannot quantify how much of the initial visible delay came from that work.

The update queries the MP4 audio presentation duration before decoding PCM. If it is more than one XA sector shorter than required, it skips full decode and keeps native XA. This avoids repeating the confirmed wasted work.

## Validation boundary

This is a code correction, not yet a playback acceptance. The 15/2 guest rate, 32-slot queue, source provenance checks, audio fallback, and native MDEC video fallback remain unchanged. Do not ask the user to retest until the Windows Media Foundation CI job passes.
