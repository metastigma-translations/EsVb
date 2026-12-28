# External FMV fallback after initial frames — 2026-12-28

## Evidence from the user's Vulkan trace

The runtime successfully registers the STELLA VLC provenance hook. The first 32 VLC transforms all propagate source tags into the selected VLCBUF payload. MDEC colour provenance is valid from decode serial 1 onward, with source LBAs progressing in ten-sector increments. The GPU selects external frame 0, and Media Foundation successfully decodes the first MP4 frame.

The initial GPU rejection mask `0x84` is emitted while decode serial is zero: there is no completed colour MDEC source yet, so source-valid and source-frame mapping correctly reject that pre-decode scanout. The SetLoc mismatches for 69209 and 83009 while stream 55409 is active are expected filtering. AAC HRESULT `0xC00D36B3` is unrelated to video: only the external audio stream fails selection, and original XA audio remains active.

## Why the trace did not yet identify the fallback

The previous trace was bounded too early: the VLC/MDEC log stopped at 32 calls; GPU source-rejection output hit its 24-record cap during initial pre-decode scanouts; the Media Foundation provider reported only the first successful frame. It therefore did not expose what happened after the first visible external frames.

## Diagnostic change

The VLC/MDEC trace now covers 128 calls. The Media Foundation provider logs its first 128 successful decode requests with request ordinal, requested frame index, target PTS, selected sample PTS, PTS delta and seek decision. Its first failure also includes the request ordinal. A regression test pins the bounded diagnostic behavior.

This change does not alter source validation, frame mapping, timing, fallback policy, or Vulkan presentation. The precise post-start failure remains open until the extended trace shows whether MDEC provenance continues and whether MP4 frame requests are decoded in order.
