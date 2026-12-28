# External FMV fallback after initial frames — 2026-12-28

## Timeline and early-EOF status

The prior 15/1 (15 fps) setting was reported to play at approximately 2x and switch back to native video around the middle. The header is now restored to 15/2 (7.5 fps) for a user A/B test. The same early switch occurred during the previous slideshow, so changing the ring size alone cannot solve it.

The frame index is derived from the exact ten-sector MDEC LBA window. Media Foundation converts that index to a target presentation timestamp using the built-in guest FPS. Preload currently checks only that the MP4 opens as RGB32; it does not compare MP4 duration with the duration implied by the guest frame count/rate. When the source reader reaches EOS before the next target timestamp, the provider fails the frame request and the renderer uses native MDEC video.

A diagnostic-only update now logs the MP4's Media Foundation presentation duration, the expected guest-stream duration, and (on the first failed request) requested frame, target time, MP4 duration, and last selected sample time. The FPS value and fallback policy are intentionally unchanged until the trace shows whether the MP4 itself is short or the frame/time mapping advances too quickly.
## Evidence from the user's Vulkan trace

The runtime successfully registers the STELLA VLC provenance hook. The first 32 VLC transforms all propagate source tags into the selected VLCBUF payload. MDEC colour provenance is valid from decode serial 1 onward, with source LBAs progressing in ten-sector increments. The GPU selects external frame 0, and Media Foundation successfully decodes the first MP4 frame.

The initial GPU rejection mask `0x84` is emitted while decode serial is zero: there is no completed colour MDEC source yet, so source-valid and source-frame mapping correctly reject that pre-decode scanout. The SetLoc mismatches for 69209 and 83009 while stream 55409 is active are expected filtering. AAC HRESULT `0xC00D36B3` is unrelated to video: only the external audio stream fails selection, and original XA audio remains active.

## Why the trace did not yet identify the fallback

The previous trace was bounded too early: the VLC/MDEC log stopped at 32 calls; GPU source-rejection output hit its 24-record cap during initial pre-decode scanouts; the Media Foundation provider reported only the first successful frame. It therefore did not expose what happened after the first visible external frames.

## Diagnostic change

The VLC/MDEC trace now covers 128 calls. The Media Foundation provider logs its first 128 successful decode requests with request ordinal, requested frame index, target PTS, selected sample PTS, PTS delta and seek decision. Its first failure also includes the request ordinal. A regression test pins the bounded diagnostic behavior.

This change does not alter source validation, frame mapping, timing, fallback policy, or Vulkan presentation. The precise post-start failure remains open until the extended trace shows whether MDEC provenance continues and whether MP4 frame requests are decoded in order.

## User playback result — 2026-12-28

The user tested the built-in 15/2 setting in the same cutscene. Playback remained visibly accelerated and there was a delay before the external picture appeared. Changing the MP4 container's declared frame rate to 7.5 fps produced a slideshow rather than correcting playback. Therefore 15/2 is **not validated as the source cadence**, and container retiming is not an accepted workaround. Do not infer the correct guest cadence from either result.

The header FPS affects only the provider's frame-ordinal-to-PTS calculation:

`target_pts = frame_ordinal * 10,000,000 * fps_den / fps_num`.

It does not pace the guest's MDEC frame requests or renderer presentation cadence. The next diagnosis must compare consecutive guest frame ordinals/LBAs with the provider's `target_pts` and selected MP4 `sample_pts`, while separately locating the startup wait. Keep the 15/2 setting as an explicitly failed A/B experiment until the trace identifies the correct mapping; do not make another speculative FPS change.
