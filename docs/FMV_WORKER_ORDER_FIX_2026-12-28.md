# External FMV MP4 worker ordering — 2026-12-28

## Runtime evidence

The user's latest trace shows successful external MP4 playback at the expected speed before it returns to native MDEC around the first third of the cutscene. There is no `video decode failed` entry. The first 128 decode logs include non-monotonic frame targets, for example:

- request 1 → frame 0
- request 2 → frame 1
- request 3 → frame 7
- request 25 → frame 5
- request 26 → frame 4
- request 28 → frame 2

Later seek-recovery diagnostics show requests 453, 473, 477, 481, 485 and 487 targeting frames 452, 457, 482, 455, 484 and 551. The recovery flag is successful in every logged case.

## Source-level cause

The pinned PSXRecomp `gpu_fmv_hd.c` uses six workers for the 32-slot decoded-frame ring. A worker takes the next pending slot while holding the queue mutex, marks it in progress, then releases the queue mutex before decoding. The EsVb Media Foundation provider owns one stateful `IMFSourceReader` per movie, protected by a single `video_mutex`.

Consequently, several worker threads can take frame jobs in queue order but acquire the per-movie decoder mutex in a different order. The trace confirms that provider call order is not monotonic. Because the Source Reader is sequential, a backward or large target causes a flush and seek; when the seek lands too far ahead, the provider reopens the MP4 and walks from the beginning to recover the target.

The GPU lookup prefetches up to 28 frames but can display only a small previous-frame allowance while a requested frame is still decoding. Sustained seek/recovery work can leave the ring without a ready current frame and make lookup return the original native MDEC presentation. This explains why playback can look correct and run at normal speed before suddenly falling back, without any visual reordering or a hard Media Foundation decode failure.

## Correction

The build-time FMV queue configurator now enforces:

- `FMV_RING=32` — retain the original queue and 28-frame lookahead;
- `FMV_WORKERS=1` — serialize MP4 frame jobs in queue order for the single stateful Source Reader.

The helper remains idempotent, preserves LF/CRLF and refuses unexpected ring or worker values. It converts either earlier ring size (64 or 128) to 32 and the pinned six-worker definition to one.

## Validation boundary

Patcher unit tests and Windows CI must pass before this revision is handed to the user for a local product rebuild. The actual fix is accepted only after the same STELLA cutscene is played through the former fallback point with external MP4 still selected. This source-level diagnosis is not a claim that live playback is fixed.
