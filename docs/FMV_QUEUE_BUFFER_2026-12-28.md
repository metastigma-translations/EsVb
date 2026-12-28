# External FMV queue capacity regression and rollback — 2026-12-28

## Commit history

- The pinned runtime starts with `FMV_RING=32`.
- Commit `0013ede1` raised it to 64. The prefetch loop requests `FMV_RING - 4`, so this means up to 60 frames ahead.
- Commit `aa1091b5` raised it again to 128, allowing up to 124 frames ahead. It did not change the six workers or the 256 MiB decoded-image ceiling.
- At 720×540 RGBA32, 64 full-size slots represent 99,532,800 bytes (about 95 MiB); 128 represent 199,065,600 bytes (about 190 MiB).

## Runtime regression

The user reports that playback became a slideshow after the 128-slot change. This is a confirmed observation on the user's build, not proof that memory pressure is the only cause.

Source inspection identifies an additional scaling cost: `gpu_fmv_hd_lookup()` holds the shared queue mutex while it requests the lookahead frames, and each `slot_for()` searches the ring linearly. The maximum lookahead and ring-search work both grew when the capacity changed from 64 to 128. The workers still share that mutex while acquiring jobs and publishing decoded frames.

## Rollback

The build helper now keeps `FMV_RING=64`. It changes either the pristine 32-slot source or an already-patched 128-slot source to 64, preserves LF/CRLF, is idempotent at 64, and refuses unknown capacities. The lookahead returns to at most 60 frames.

The 15 fps STELLA guest-timeline correction is independent and remains unchanged. Worker count, Media Foundation decoding, timestamps, source provenance validation, audio selection, and native-frame fallback are unchanged by this rollback.

## Validation boundary

The focused regression covers 32→64 and 128→64, CRLF preservation, idempotence, preservation of the six-worker setting, and refusal of an unexpected 96-slot layout. Windows patch/configure/provider CI must pass. This does not substitute for a fresh full EsVb build or live playback; the slideshow regression is not considered resolved until the user's real cutscene playback is verified.
