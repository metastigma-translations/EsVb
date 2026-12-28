# External FMV queue capacity — restore original 32 slots (2026-12-28)

## Commit history

- Pinned PSXRecomp starts with `FMV_RING=32`.
- Commit `0013ede1` increased it from 32 to 64.
- Commit `aa1091b5` increased it again from 64 to 128.
- The prefetch loop requests `FMV_RING - 4`: 28 frames at the original 32-slot size, 60 at 64, and 124 at 128.
- At 720×540 RGBA32, 32 full-size slots represent 49,766,400 bytes (about 47.5 MiB); 64 represent 99,532,800 bytes (about 95 MiB); 128 represent 199,065,600 bytes (about 190 MiB).

## Runtime regression

The user reports slideshow playback after the 128-slot change. The 64-slot value was also already an increase over the original and is not the baseline to restore.

Source inspection identifies additional scaling cost: `gpu_fmv_hd_lookup()` holds the shared queue mutex while requesting lookahead frames, and each `slot_for()` searches the ring linearly. Increasing both ring length and lookahead expands work under the shared lock. This is a plausible contributor, not a measured sole root cause.

## Rollback

The build helper restores the original `FMV_RING=32` and configures `FMV_WORKERS=1` for the indexless MP4 path. It converts either previous ring value (64 or 128) back to 32, converts the pinned six-worker setting to one, preserves LF/CRLF, is idempotent, and refuses unknown values. Lookahead remains at most 28 frames.

The STELLA guest-timeline metadata, Media Foundation timing, provenance checks, audio selection, and native-frame fallback policy are unchanged. The single worker is a separate ordering correction for the stateful MP4 Source Reader, described below.

## Confirmed MP4 worker-order defect and correction

The new runtime trace reports an initially successful MP4 presentation, then repeated Media Foundation seek recoveries. Early calls include request 1/frame 0, request 2/frame 1, request 3/frame 7, and later request 25/frame 5, request 26/frame 4, and request 28/frame 2. Near the user's reported transition it records more non-monotonic targets: requests 453/473/477/481/485/487 target frames 452/457/482/455/484/551. No `video decode failed` event appears in this trace.

The pinned GPU implementation starts six workers. Each worker removes a pending frame job under the ring mutex, releases that mutex, and then calls the provider. The Media Foundation provider has one stateful Source Reader per movie and protects it with one `video_mutex`. Six workers can therefore reach that mutex in a different order from the queue order. The trace's out-of-order frame requests are consistent with that race; backward or large jumps force `Flush/SetCurrentPosition`, and an overshooting seek forces a full reopen plus sequential recovery.

The GPU ring requests up to 28 frames ahead, but when the exact frame is unavailable it can reuse only a small number of previous frames before returning the original native MDEC image. Repeated seeks can consequently starve the ready-frame ring and cause native fallback without any H.264 decode failure or visible frame shuffling beforehand.

The build helper now limits the FMV worker pool to one. This preserves the 32-slot ring and its 28-frame lookahead while ensuring the single Source Reader receives frame jobs in queue order. It does not make the worker pool a frame-rate setting: the MP4 source is 15 FPS and the guest presents its 1,380 frame ordinals at 7.5 FPS, leaving decode headroom when requests stay sequential.

**Evidence boundary:** the six-worker/single-Source-Reader race is confirmed by source inspection and matches the observed trace pattern. The code correction still requires patcher/Windows CI and a new full local EsVb build plus live playback before it is accepted as fixing the reported transition.

## Validation boundary

The focused regression covers both 64→32 and 128→32, CRLF preservation, idempotence, preservation of the six-worker setting, an untouched 32-slot source, and refusal of an unexpected 96-slot layout. Windows patch/configure/provider CI must pass. This does not substitute for a fresh full EsVb build or live playback; the slideshow regression is not considered resolved until the user's real cutscene playback is verified.
