# External FMV queue capacity and decode order (2026-12-28)

## Fixed capacity

- Pinned PSXRecomp starts with FMV_RING=32.
- Earlier experimental changes increased this to 64 and then 128.
- The prefetch loop requests FMV_RING - 4, so the 32-slot baseline keeps a 28-frame lookahead.
- At 720×540 RGBA32, 32 full-size slots represent 49,766,400 bytes (about 47.5 MiB). Larger rings were not accepted as a fix; they increase memory and work under the shared queue mutex.

## What the latest trace establishes

The new fmv_runtime_trace(2).log shows valid MDEC source provenance after the first startup packet, and successful MP4 decoding for the first 128 requests. The later trace contains repeated seek recovery and a non-monotonic recovery-target sequence: request 498/frame 1071, request 500/frame 669, then frames 1127, 1126 and 1218. Request 504/frame 1275 fails at target 85,079 ms after the last selected sample timestamp recorded at 81,333 ms, despite a logged media-source presentation duration of 92,063 ms.

The provider's last_sample_ms diagnostic records the last selected frame timestamp; it is not updated for every sample read during an unsuccessful seek. The 92,063 ms value is the Media Foundation media-source presentation duration. Neither value alone proves the selected video stream's exact final-sample timestamp. The final EOS may be a consequence of earlier out-of-order seeks/recovery; the log is not enough to distinguish that from an MP4 video-track duration mismatch.

## Why one worker was not enough

The preceding commit configured FMV_WORKERS=1 because six workers contended for one stateful IMFSourceReader. Source inspection of the pinned GPU queue revealed a second ordering flaw: each worker scans s_ring by array index and takes the first pending slot. slot_for() inserts jobs into LRU-reused slots, so array index does not represent enqueue order. Even one worker can therefore process a newer frame before an older pending frame. The provider mutex serializes calls but does not restore frame order.

## FIFO correction

The queue configurator now:
- retains FMV_RING=32 and FMV_WORKERS=1;
- adds a monotonic per-slot queue_order, independent of the LRU used counter;
- selects the pending job with the smallest enqueue order;
- resets the queue-order clock on shutdown.

The configurator applies only when every expected source anchor is present exactly once. It preserves LF/CRLF and is idempotent. Tests cover previous 64/128 ring settings, the default 32-slot source, known worker count 6, FIFO source transformation, and rejection of unknown layouts.

## Validation boundary

Passing patcher and CI tests validates the build-time source transformation, not real-time game playback. The fix is accepted only after a new local EsVb build plays the same STELLA sequence through the former fallback point without returning to native MDEC.
