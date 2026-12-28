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

The build helper now restores the original `FMV_RING=32`. It converts either previous patched value (64 or 128) back to 32, preserves LF/CRLF, is idempotent when already at 32, and refuses unknown capacities. Lookahead returns to at most 28 frames.

The STELLA guest-timeline metadata was not changed by this queue rollback. The separate ~2x playback / early fallback symptom remains open. Worker count, Media Foundation decoding, timestamps, source provenance validation, audio selection, and native-frame fallback are unchanged by this rollback.

## Validation boundary

The focused regression covers both 64→32 and 128→32, CRLF preservation, idempotence, preservation of the six-worker setting, an untouched 32-slot source, and refusal of an unexpected 96-slot layout. Windows patch/configure/provider CI must pass. This does not substitute for a fresh full EsVb build or live playback; the slideshow regression is not considered resolved until the user's real cutscene playback is verified.
