# External FMV early fallback diagnosis — 2026-12-28

## Observed behavior

The user reports that external video plays at roughly 2x speed and switches back to the original disc video around the middle of the scene. The same premature transition occurred during the preceding slideshow. Therefore the ring-size change is not the root cause of the repeated early end boundary.

## Confirmed code path

- The indexless STELLA mapper converts each validated ten-sector MDEC LBA range to a frame ordinal.
- The Media Foundation provider converts that ordinal into a target PTS using the header FPS.
- Preload currently checks that `movie.mp4` opens and supports RGB32, but does not compare its presentation duration with the duration implied by the guest frame count and FPS.
- If the reader reaches EOS before the requested target PTS, the provider returns failure. The renderer then displays the native MDEC frame.

This makes an MP4 that is too short one possible cause. A guest-rate mismatch or decode/queue problem remains possible until the requested frame and source duration are compared.

## Diagnostic change

The provider now queries `MF_PD_DURATION` from the Media Foundation source reader. With tracing enabled it reports the guest frame count and FPS, expected guest-stream duration, actual MP4 presentation duration, and (on first video decode failure) requested frame, target timestamp, MP4 duration, and last selected sample timestamp.

The regression suite checks that these diagnostics remain present.

## Scope / validation boundary

This change is diagnostic only. It does not alter guest FPS, frame/LBA mapping, target-PTS conversion, queue capacity, worker count, audio selection, provenance validation, or native fallback.

CI must pass for the diagnostic code. A full Windows product build and a trace from the same cutscene are still needed to determine whether the MP4 file is short or the runtime mapping/decoder is responsible.
