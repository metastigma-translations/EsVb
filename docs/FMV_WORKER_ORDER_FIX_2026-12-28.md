# External FMV MP4 worker ordering — FIFO queue correction (2026-12-28)

## New runtime trace

The latest user trace, fmv_runtime_trace(2).log, changes the earlier diagnosis:

- MDEC source provenance is rejected on the first startup packet, then is valid from the second DMA call onward. Later calls preserve a progressive LBA/serial sequence.
- The provider successfully decodes the first 128 requests in source-ordinal order (frames 0–127).
- The trace then records repeated seek-recovery operations. The visible recovery-target sequence is non-monotonic: request 498 targets frame 1071, request 500 targets frame 669, then requests 501–503 target frames 1127, 1126 and 1218.
- Request 504 fails on frame 1275 at 85,079 ms. The last selected/accepted sample reported by the provider is 81,333 ms, while the logged MP4 presentation duration is 92,063 ms. The 81,333 ms diagnostic is the provider's last selected frame timestamp, not necessarily the last sample read from Media Foundation: the provider updates that field only when it accepts a sample for output. The 92,063 ms duration comes from the Media Foundation media-source presentation attribute; it does not prove that the selected video stream has a sample at every time through the end.

## Corrected source-level cause

The previous change set FMV_WORKERS=1. This removed concurrent access from six workers but did not make the ring scheduler FIFO.

In the pinned PSXRecomp gpu_fmv_hd.c, slot_for() assigns pending jobs to whichever LRU slot is available. The worker then scans s_ring from index 0 and claims the first state==1 slot. Slot-array index is not enqueue order: an LRU-reused low-index slot can contain a newer frame while older pending frames remain in higher slots. A single worker can therefore still feed frames to the stateful Media Foundation Source Reader out of order.

The provider's video_mutex serializes Source Reader operations, but cannot repair the order in which the GPU worker submits them. Backward or large target jumps trigger Flush/SetCurrentPosition; inaccurate seeks trigger a reopen and sequential recovery. Repeated recovery work can starve the ready-frame ring, and the final failed seek may be a consequence of this request disorder. The trace alone does not establish that the video track itself ends at 81.333 seconds.

## Correction

The build-time queue configurator now enforces all of the following against the exact pinned source layout:

- FMV_RING=32 — preserve the original 28-frame lookahead.
- FMV_WORKERS=1 — keep one caller for the stateful Source Reader.
- Add a dedicated monotonic queue_order to each slot, separate from the LRU used counter.
- Assign queue_order only when a pending job is first enqueued.
- Have the worker choose the pending slot with the smallest queue_order, not the first occupied array index.
- Reset the queue-order clock on GPU FMV shutdown.

The helper validates every source anchor before writing, preserves LF/CRLF, is idempotent, migrates known ring sizes 64/128 to 32, and rejects unknown ring/worker/scheduler layouts.

## Validation boundary

The focused Python regression verifies slot metadata, FIFO enqueue/dequeue, CRLF and LF preservation, idempotence, safe conversion from the known previous settings, and refusal of unexpected source layouts. Windows CI also performs a syntax-only compile of the exact patched GPU worker C source against SDL3 headers. Windows/Linux CI must pass before this revision is handed back.

This source-level correction is not a claim that live playback is fixed. Acceptance still requires a fresh local EsVb build and confirmation that the same STELLA cutscene passes the previous fallback point with external MP4 still selected.
