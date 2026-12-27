# External FMV OpenGL/Vulkan presentation diagnosis — 2026-12-28

## Confirmed Vulkan no-frame defect

The pinned runtime's shared indexless FMV matcher stores the most recent native MDEC provenance in the private `s_last_present_source` field. That field is updated only by `gpu_fmv_hd_capture_native_frame()`.

The external-FMV patch publishes this source record from the OpenGL presenter path: its depth-24 `gl_renderer_present()` call evaluates a lambda that calls `mdec_get_last_color_decode_source()`, fills `FmvHdCaptureSource`, and calls `gpu_fmv_hd_capture_native_frame()` before entering the shared lookup.

The separate Vulkan presentation branch runs earlier in `main.cpp`. It called `gpu_fmv_hd_lookup()` directly and then returned from the Vulkan path, so it never executed the OpenGL lambda and never updated `s_last_present_source`. The indexless branch of `gpu_fmv_hd_lookup()` requires `source_valid`, matching stream generation and decode serial, and a valid source-LBA-to-frame mapping. With no source publication, the initial record remains zero/invalid and every external replacement is rejected. This explains why Vulkan showed no external MP4 frames even though the decoder and Vulkan presenter were built.

### Fix committed

The Vulkan depth-24 branch now performs the same MDEC source publication as OpenGL immediately after `depth24_stage_scanout()` and before `gpu_fmv_hd_lookup()`. It publishes the colour decode serial and the latest validated source LBA range without weakening any GPU validation gate.

A regression test requires the Vulkan source publication to occur before the shared lookup and checks the MDEC source/serial fields. The pinned-runtime patch-application integration test still exercises FMV → Controller → Vulkan patch order.

- Vulkan presentation patch: commit `bd55d4197fd788c74b1d41acd52ce8c53dda4f37`.
- Patch SHA-256: `8469a31c8f0fb872cc62b5d7fa4788d13449e7c22a1050b3333da676430f0085`.
- Patcher digest update: commit `02a647aec78d5c34fe6a9ce29788d8669f836baf`.
- New regression: commit `4956d5196a25924e0a060aede407466409123b9e`.

**CI verified:** GitHub Actions run [52191240712](https://github.com/metastigma-translations/EsVb/actions/runs/52191240712) completed SUCCESS on commit `4956d5196a25924e0a060aede407466409123b9e`. Linux ran 86 tests, including the pinned-runtime FMV → Controller → Vulkan patch integration; Windows ran 79 tests and accepted the PowerShell helper. The new `test_vulkan_fmv_publishes_mdec_source_before_lookup` passed on both jobs. **Not yet verified:** full Windows product rebuild and live Vulkan playback.

## OpenGL: why it can revert to the original movie

OpenGL already publishes the MDEC source record before lookup. However, the shared matcher is fail-closed. For indexless STELLA MP4s, a frame is rejected when the latest MDEC source is invalid, the stream generation or colour-decode serial differs, or its LBA interval cannot map to one of the known ten-sector source-frame windows. If no movie/frame candidate survives, `gpu_fmv_hd_lookup()` increments the miss count, calls `reset_tracking()`, returns zero, and the renderer draws the original native MDEC frame.

Therefore one invalid MDEC provenance record can terminate external replacement at that presentation. A sequence of several external frames followed by the original movie is consistent with the source-provenance chain becoming invalid after initially valid packets. The existing source checks must remain intact; removing them would risk showing a wrong MP4 frame or continuing a replacement across a stream boundary.

The current source review does not establish which exact gate fails in the user's latest OpenGL run. The VLC wrapper has bounded `PSX_FMV_HD_TRACE=1` diagnostics for STRRBUF source-tag rejection, invalid VLCBUF command/range, and the first 32 hook calls. The GPU matcher also logs the first 24 rejected MDEC source records, including reject mask, source-valid flag, stream generation, serial, and LBA interval. The next live trace should be used to distinguish a failed VLC handoff from incomplete/mixed MDEC input provenance or a stream/frame-range mismatch.

## Required verification

1. Run the new Vulkan patcher and presentation regression tests on Linux and Windows; require the pinned PSXRecomp fixture to apply FMV → Controller → Vulkan in order.
2. Build the Windows product from the committed branch and verify the resulting EXE hash/install state.
3. Test the same FMV once in OpenGL and Vulkan. Vulkan must select external frames. For OpenGL, retain the trace from the first transition back to native video so the precise rejection mask and preceding VLC/MDEC boundary can identify the remaining cause.

No SetLoc table, source-LBA mapping, MDEC validity rule, stream-generation guard, or accepted game/translation baseline is changed by this diagnosis.
