# External cutscene runtime integration — 2026-12-25

## Goal

Implement native playback of user-supplied external MP4 (H.264 video + AAC audio) from inside the Windows x64 port. The user handles conversion and restoration. This workstream is runtime decoding, timing, rendering, audio mixing, and game-event integration only.

## Confirmed existing runtime interfaces

**Pinned framework:** RetroPortingToolKit/psxrecomp `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.

### Video presentation

- Existing `runtime/src/gpu_fmv_hd.c` + `runtime/include/gpu_fmv_hd.h` already provide a guest-timeline-bound MDEC FMV replacement path.
- `FmvHdTimeline` is captured for the presenter with guest cycle/frame, execution epoch, CD stream generation, SetLoc start LBA, last delivered LBA, and MDEC colour-decode ordinal.
- Existing `FMVHD003` index files bind a replacement movie to an inclusive SetLoc LBA interval and carry per-source-frame signatures and starting LBAs. The presenter selects the source frame by delivered LBA, checks the native MDEC scanout signature, then presents a decoded replacement image.
- Existing worker path loads numbered JPEG/PNG frames into a bounded RGBA ring. The actual presenter calls `gpu_fmv_hd_lookup()` from the 24-bit present path and uses the returned RGBA image instead of the native scanout when a replacement is ready.
- This is the correct integration point for MP4 video decoding. A separate SDL window or global overlay would bypass the game’s own presentation path and is not the intended design.

### Audio presentation

- `PSXModPCMCallback` is called on the emulation thread for every rendered 44.1-kHz stereo S16 SPU block, after SPU/shadow synthesis and before host capture/mute/output.
- The runtime builds PCM hooks from the active Mods plan and routes them through `spu_set_pcm_overlay()`. The callback can add samples with saturation; it must not call guest code.
- The API contract specifically requires mutable playback cursors to live in allocated guest memory so savestates, rewind, and rollback reproduce the same sample sequence. Host audio/device clocks must not control guest sample generation.
- This offers a native-clocked route to mix decoded AAC PCM with the game’s existing SPU voices.

### Original XA audio

- `runtime/src/cdrom.c::maybe_deliver_xa_audio(raw_data, lba, delivery)` receives the delivered sector LBA and XA file/channel/coding fields before decoding the original XA audio.
- On a matching sector it decodes/resamples the XA payload and submits it through `spu_cd_audio_push()`.
- This is the narrow place to gate original XA audio for a specifically matched external movie. The implementation must match the exact movie LBA interval and expected file/channel/coding. It must not mute unrelated XA, CD-DA, or SPU voice audio.

## Proposed implementation boundaries

1. Keep the existing FMVHD003 stream identity and frame-signature checks. Extend the frame provider so it can supply decoded MP4 video frames rather than requiring `frames/*.jpg` or `frames/*.png`.
2. Use a real in-process decoder. For the Windows x64 target, Windows Media Foundation is a candidate H.264/AAC backend because it is supplied by Windows and does not need a separate media-player process. The exact compiler/header/import-library availability must be validated before committing to it as the selected backend.
3. Decode video on a worker and publish bounded BGRA/RGBA frames to the existing present-thread path. Use source-frame index / presentation timestamps, not host wall-clock timing.
4. Decode AAC to 44.1-kHz stereo PCM and mix it through the active PCM plugin path. Keep sample cursor state snapshot-safe and derive/reconcile it from guest timeline state on savestate/rewind/rollback.
5. Suppress only the original XA audio sectors belonging to the matched FMV LBA range and only while the replacement audio asset is active. Leave all other sound sources untouched.
6. Map clips by exact SetLoc/delivered-LBA ranges and confirmed game event IDs. Do not infer scene labels or event IDs from extent order.
7. Preserve game-owned movie start/stop/skip/wait-for-completion behaviour. Decoder failure or absent MP4 should fall back safely to the original MDEC/XA playback.
8. Test video decode ordering, audio/video sync, XA suppression boundaries, pause/skip/stop, missing file, decode failure, and snapshot/rewind timeline restoration.

## Current status

- **Confirmed:** existing native MDEC presenter, guest-cycle/LBA timeline, FMVHD003 stream binding, worker/RGBA output ring, SPU PCM mix hook, and exact XA-sector decode choke point.
- **Inferred design:** extend this existing path for MP4 instead of adding a second player/window.
- **Open:** Media Foundation compile/link support in the actual LLVM-MinGW toolchain; exact game-side clip start/stop/skip caller identities; precise XA suppression/session handoff; MP4 audio cursor state under savestate/rewind.
- No source code, original game inputs, or user media assets have been modified or committed in this checkpoint.
## 2026-12-25 — External MP4 runtime implementation (feature branch)

### Implemented in the feature branch; CI/runtime verification pending

- The pinned gpu_fmv_hd path is extended with an external provider contract. It continues to select the replacement image by the native MDEC signature and guest FmvHdTimeline; provider failure falls back to the existing JPEG/PNG replacement pack, then to native scanout.
- The exact XA-sector path is extended: only file 1/channel 1/coding 0x01 inside a matching FMVHD003 SetLoc LBA interval is eligible. Only every eighth sector at relative offset 7 is mapped to an AAC PCM slice. The expected slice size is exactly 4,704 stereo frames at 44.1 kHz. Audio goes through the existing CD volume, XA zero-scan and SPU CD-input path. Any missing/invalid AAC slice falls back to original XA decode.
- Native XA predictor state is reset before returning to the original XA path after a replaced sector.
- Windows provider source uses Media Foundation Source Reader for H.264 RGB32 frames and AAC-to-44.1-kHz-stereo-S16 PCM. Audio is predecoded during Mod activation, before guest scheduling; each actual CD sector selects its immutable PCM slice. This avoids a second audio clock and avoids storing a mutable playback cursor in host state.
- Mod activation runs before renderer/window setup. Therefore the provider preloads through Media Foundation without touching SDL; the existing FMV presenter creates worker threads later during normal rendering.
- Renderer shutdown releases per-renderer video Source Readers but retains the prepared PCM/audio cache, so renderer recreation does not discard preloaded assets. Session reset disables replacement without deleting the cache.

### External pack contract

The Windows runtime looks under the executable directory's fmv_hd folder unless PSX_FMV_HD_DIR overrides it (PSX_FMV_HD_DIR=0 disables the path).

- fmv_hd/liste.txt lists each replacement pack folder once.
- For the three built-in STELLA streams, list numeric SetLoc folder names `55409`, `69209`, `83009` and put only `movie.mp4` in each folder. No `index.bin` is required.
- The built-in mapping uses exact DMA0→MDEC source provenance: first MDEC LBA = SetLoc + 10 × zero-based frame ordinal. The three original intervals and all 3,344 frame ordinals were checked against `STELLA.XA`.
- Other/custom FMV packs can continue to use an FMVHD003 signature/LBA index and numbered JPEG/PNG frames as before.

### Verification boundary

- Patch applicator enforces the exact PSXRecomp pin and a four-file allow-list.
- Linux runtime CI is extended to build/run gpu_fmv_hd_test, including mapping of first/last AAC sectors, rejection of video-sector offsets, wrong XA channels and out-of-range LBAs.
- A separate Windows UCRT64 compile/link workflow checks the Media Foundation provider against Windows SDK-compatible MinGW headers/import libraries.
- Not yet verified at this checkpoint: actual Windows Media Foundation decode on the target system, full EsVb Windows product relink after the patch, playback/sync on the three real streams, and original scene labels. The feature must remain on its own branch until CI and in-game tests pass.

## 2026-12-25 — Sequential H.264 decode scheduling

- The provider owns a Media Foundation Source Reader per clip, protected by a per-movie mutex. The existing FMV worker pool may request frames concurrently, but Source Reader access is serialized.
- Normal consecutive requests advance by PTS without seeking; a backward request or a forward discontinuity larger than two seconds repositions the reader. This preserves sequential H.264 decoding where the look-ahead queue is ordered while remaining correct if worker scheduling reorders a request.




## 2026-12-25 — Verified CI and automatic-index feasibility audit

### Current implementation checkpoint

- Feature branch head before this documentation checkpoint: `26455b0a1fed0440c8f65cf275cb6ea1035e3ed6`; PR #6 remains a draft against `main`.
- GitHub Actions run `51783407870` (Windows UCRT64 Media Foundation compile/link) completed successfully. The exact external-FMV patch was applied twice; the MF provider compiled and linked against MinGW Windows SDK-compatible headers/import libraries, and the test executable ran.
- GitHub Actions run `51783407879` (Linux pinned runtime validation) completed successfully. Both safe patch applicators passed; the exact pinned PSXRecomp revision was confirmed; both patches applied through the CMake hooks; production-linked runtime regression targets including `gpu_fmv_hd_test` built and passed; the standalone PSX runtime linked.
- These CI results prove patch repeatability, compile/link compatibility and the covered runtime regression paths. They do **not** prove that Media Foundation decodes the user's real MP4s on the target PC, that the complete EsVb Windows executable has been relinked with this branch, or that gameplay A/V sync and pause/skip behaviour work.

### Confirmed constraints for FMVHD003 auto-capture

Pinned framework: `RetroPortingToolKit/psxrecomp` revision `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.

1. `runtime/src/mdec.c`: `g_mdec_decode_count` is incremented at the beginning of `execute_decode()`, **before** the `output_depth < 2` branch. The 4/8-bit luma/texture-decompression path returns from that branch too. Therefore `mdec_get_decode_count()` is not a colour-video-only frame serial and must not be treated as one when recording source-frame boundaries. The existing colour path updates `mdec_last_color_decode_cycle`; an explicit monotonic colour-decode serial (or equivalent event identity) is needed for reliable capture.
2. `runtime/src/cdrom.c`: `cdrom_get_delivered_lba()` returns `last_sector_lba`. That value is assigned when a sector is placed into the CD sector/data-buffer path. The source comment explicitly distinguishes the last sector delivered into that buffer from the sector actually requested/drained by the game. It is therefore not proof that a particular LBA's bytes have already been consumed by the DMA feeding MDEC.
3. The existing `FMVHD003` matcher selects the movie using the inclusive SetLoc LBA range and selects a source frame by its stored LBA interval: current delivered LBA must be at least `frame_lbas[f]` and, unless this is the last frame, less than `frame_lbas[f+1]`. The loader rejects non-increasing frame LBAs. An index recorder must preserve these exact semantics; an approximate LBA sampled at present time can produce a syntactically valid but incorrect index.
4. The CD sector-delivery code recognises XA EOF when `(xa_submode & (XA_SUBMODE_EOF | XA_SUBMODE_AUDIO)) == (XA_SUBMODE_EOF | XA_SUBMODE_AUDIO)` and arms `xa_data_end_pending`. The current FMV provider interface does not expose this EOF/LBA boundary as an index-capture event. The capture lifecycle must obtain an explicit stream-end signal (and its LBA), rather than infer the end from a pause or an idle frame.
5. The current renderer call passes `mdec_get_decode_count()`, `cdrom_get_stream_start_lba()`, `cdrom_get_delivered_lba()`, and `cdrom_get_stream_generation()` to `gl_renderer_present()`. This is a useful observation point, but the values currently passed do not by themselves prove the exact CD-sector-to-MDEC-DMA provenance required by an automatic index writer.

### Required next implementation step

Trace and instrument the **actual sector-consumption chain**: CD BFRD/data-FIFO selection → CD-ROM DMA channel 3 transfer into guest RAM → RAM-to-MDEC DMA/input command. Carry the source LBA alongside the bytes (or provide an equivalent deterministic provenance record) so each completed colour MDEC decode can be associated with the sectors that supplied its compressed input. In parallel, add a colour-only decode ordinal and an explicit EOF/stop boundary to the presentation-side capture state.

Only after those links are proven should an opt-in capture mode emit an FMVHD003 index. It must abort rather than fabricate entries if LBA provenance is missing, repeated, out of order, spans multiple SetLoc generations, or fails the header/range invariants. Keep capture output separate from user MP4 assets and never alter the accepted `64_POOLFIX` baseline.

### Current verification boundary

- Windows MF compile/link CI: PASS.
- Linux pinned runtime/production-linked regression CI: PASS.
- Full Windows EsVb product relink: OPEN.
- Actual MP4 decode/playback in-game: OPEN.
- Automatic capture of a trustworthy FMVHD003 index: OPEN; do not claim this feature exists yet.
- Real-stream A/V sync, skip/stop/end transitions: OPEN.



## 2026-12-25 — CD DMA → MDEC source provenance trace

Pinned source: RetroPortingToolKit/psxrecomp revision b55dd44151ba76cc5c2d8ba8ee32cec34e527300.

### Confirmed transfer chain

- runtime/src/cdrom.c: CdSectorBuf currently stores only sector bytes, size and pos; it has no LBA field. load_data_fifo() copies the announced sector slot into s_data_fifo. cdrom_dma_read_internal() consumes up to four bytes from this FIFO per word but does not expose the FIFO sector's LBA to the caller.
- runtime/src/dma.c: asynchronous CD-ROM DMA channel 3 calls cdrom_dma_read() for each word and writes the returned word to guest RAM at the current MADR. A single channel-3 transfer can continue while the CD FIFO refills, so provenance must be carried per word / sector span, not sampled once at DMA start.
- finish_async_cdrom_transfer() currently associates its diagnostic CD DMA log entry with cdrom_get_setloc_lba(). This is the SetLoc command stamp, not proof of the actual FIFO sector consumed by every word in that DMA operation.
- The MDEC input path is DMA channel 0: advance_mdec_channel(0) reads words from guest RAM and feeds mdec_dma_write_words() for contiguous addresses (or mdec_dma_write_word() for other address patterns). The RAM address is therefore available at the point where the MDEC receives each word.
- runtime/src/mdec.c: execute_decode() is triggered when the MDEC input command has received its expected data. Its colour path is the output_depth >= 2 branch; the luma-only 4/8-bit branch returns early. This gives a deterministic place to finalize the source-LBA provenance for one colour decode.

### Consequence / implementation design

A correct capture implementation can attach the real sector LBA to the bytes as they move:
1. Store an LBA (and stream-generation identity) in each CD sector-ring slot and copy it into the active data FIFO.
2. Add an opt-in per-word provenance read alongside cdrom_dma_read(); the channel-3 writer tags the destination RAM range with that word's originating LBA/generation. Preserve the existing fast path when capture is disabled.
3. On MDEC DMA0, look up the source RAM address tags as words are fed into MDEC. Accumulate provenance for the current MDEC input command; on a completed colour decode, publish its first/covered source LBA and generation. Do not assign an index entry if bytes are missing tags, mixed across incompatible stream generations, or violate expected ordering.
4. Keep a separate colour-decode ordinal (incremented only in the colour branch), because the existing generic decode count includes luma texture decodes.
5. Expose the CD XA EOF/stop boundary and its LBA to close the capture range explicitly.

The exact implementation details (RAM tag granularity, safe handling of CPU copies, RAM wrap, multiple MDEC DMA bursts and save/rewind restore) remain OPEN and must be tested. If any compressed bytes reach MDEC through CPU stores or an untracked path, the recorder must mark the frame unmapped rather than guess.

### Capture acceptance conditions

- Every captured colour frame has a verified ordered source-LBA mapping from the actual compressed input bytes.
- Captured frame LBAs are strictly increasing and compatible with the FMVHD003 inclusive SetLoc range / per-frame interval lookup.
- EOF/stop closes the exact stream range; pause/seek/rollback or missing provenance aborts or starts a new capture epoch explicitly.
- No capture mode changes guest CD/MDEC timing or controller behaviour when disabled.


## 2026-12-25 — XA replacement cadence fix and controller-level regression

### XA state correction

Commit `449e3ab354b598309c47654f24e7af75609537ad` corrected the AAC replacement branch in `cdrom.c`. A successful external AAC sector must not clear `xa_stream_active`: that state participates in the CD/XA stream cadence used during FMV. The replacement now preserves/sets the active stream identity (`file/channel/coding`) and clears only the ADPCM predictor history that cannot be continued across substituted AAC audio.

The exact commit passed both CI workflows:
- Linux run `51784980014`: patch safety/pinned revision, production-linked runtime tests, and standalone PSX runtime link all passed.
- Windows run `51784980091`: external-FMV patch applied and Media Foundation provider compiled/linked under UCRT64.

### Real controller regression fixture

Commit `cb1336fff4d8fe2ec478623123b06c970c3d68f9` extended the pinned upstream fixture `runtime/tests/test_ps1b109_xa_eof_model.c` with a synthetic matching XA sector and a stub AAC provider. The test verifies:
- only the matching `file=1/channel=1/coding=0x01` sector is taken by the external provider;
- exactly 4704 stereo PCM frames reach `spu_cd_audio_push()`;
- `xa_stream_active` remains set and the `file/channel/coding` identity is retained.

The Windows run `51785520281` successfully applied this expanded patch and passed its provider compile/link. The first Linux attempt `51785520218` stopped before runtime configure/build because the new patch also touched `runtime/CMakeLists.txt`, which the earlier overlay-validation patch had already modified. This was a patch-order/ownership conflict, not a compiler or test failure.

### Safe installer correction

The follow-up installer change moves test registration out of the external-FMV unified diff. The FMV patch now changes only five reviewed upstream files. `apply_external_fmv_patch.py` inserts the CMake target idempotently after the unique existing `gpu_fmv_hd_test` timeout anchor; it refuses to edit when the anchor is absent/ambiguous or when a partial target definition already exists. Unit tests cover successful insertion, repeat application, and refusal on a missing anchor. The Linux workflow now has a closed CTest regex and one runtime link/artifact-upload pair.

Current code head whose workflows are being checked: `851e6f7a2dc133a67fcfdc8c8c076b0fe6987b75`. Do not call this head green until both latest jobs finish. The automatic `FMVHD003` index recorder, full Windows EsVb product relink, and actual in-game MP4/AAC playback remain open.


## 2026-12-25 — Verified XA cadence and colour-only MDEC timeline

### Final CI checkpoint

Code head: `cda38bc588e9a3a44a8d1b993725bf72e5c4dc3d` on `feature/external-fmv-mp4`, PR #6 (draft).

- Linux run `51787715305`: PASS. Confirmed pinned PSXRecomp revision, applied overlay-validation and external-FMV patches through CMake, configured the complete pinned runtime, built the regression targets, passed CTest (9/9), and linked the standalone `psx-runtime`.
- Windows run `51787715366`: PASS. Reapplied the external-FMV patch and compiled/linked the Media Foundation H.264/AAC provider under UCRT64.
- CTest explicitly passed `gpu_fmv_hd_test`, `xa_external_audio_cadence_test`, and `mdec_mono_packing_test`, plus the six existing selected runtime regressions.
- The earlier Linux compile failure on `b61cdca` was an undeclared `mdec_get_color_decode_count()` in `main.cpp`; the final patch adds the direct `mdec.h` include and was verified by the successful full runtime link.
- The duplicate standalone runtime link/artifact-upload steps were removed; the current workflow contains one of each.

### Implemented controller and MDEC corrections

1. AAC sector replacement preserves `xa_stream_active` and the current `file/channel/coding` identity, while resetting only the stale ADPCM predictor histories. This prevents an external AAC sector from accidentally turning off the active XA streaming cadence.
2. The controller-level `xa_external_audio_cadence_test` fixture sends a matching XA sector through the real `cdrom.c` delivery path and a stub external AAC provider. It verifies one provider call, exactly 4704 stereo PCM frames delivered to `spu_cd_audio_push()`, and retained XA stream state/identity.
3. Added `mdec_get_color_decode_count()` alongside the existing all-decodes counter. It advances only in the colour-output MDEC branch, after the 4/8-bit luma-only texture path has returned. The FMV presenter uses this colour-only serial; the general `mdec_get_decode_count()` remains unchanged for unrelated logic such as auto-skip.
4. `mdec_mono_packing_test` now verifies that 4/8-bit luma-only decodes do not advance the colour serial and a valid 24-bit colour decode advances it once.
5. The external-FMV installer inserts the XA test target idempotently after the unique `gpu_fmv_hd_test` CMake anchor. This avoids overlapping the overlay-validation patch's `runtime/CMakeLists.txt` edit. The installer rejects a missing/ambiguous anchor or a partial target block.

### Verification boundary and next implementation

The Linux and Windows CI results verify patch application, Linux runtime regression/link and Windows provider compile/link. They do **not** verify a complete Windows EsVb product executable, actual Media Foundation playback in the game window, real XA/AAC synchronisation, skip/pause/EOF transitions, or the automatic `FMVHD003 index.bin` recorder.

Next: carry exact sector `LBA + stream_generation` from the CD sector-ring slot into BFRD FIFO, preserve provenance for each word written by CD DMA3 into guest RAM, then look it up as DMA0 feeds MDEC. Aggregate provenance for each completed colour decode and expose a real XA EOF/stop boundary. CPU writes, untagged bytes, RAM wrap, mixed generations, seeks/rewinds or out-of-order LBAs must invalidate/abort capture rather than produce an approximate index. Only then add opt-in `FMVHD003` writing and validate it against actual game streams.


## 2026-12-25 — CD DMA source-sector provenance (CI pending)

The next automatic-indexing stage is now implemented in the feature patch, pending its fresh Linux/Windows validation:

- Kept `CdSectorBuf` and the save-state serialization layout unchanged. Source tags live in sidecar arrays for each ring slot and BFRD FIFO.
- When a sector is delivered, the sidecar stores its exact input LBA and current stream generation. A FIFO latch copies the tag with its bytes; a later sector arrival cannot change the metadata of bytes already queued.
- Source-FIFO mode carries the same identity and tracks the real payload end, so padded bytes beyond the payload are returned as untagged.
- Added an opt-in `cdrom_dma_read_with_source()` API. Legacy `cdrom_dma_read()` and `cdrom_dma_read_padded()` remain available unchanged.
- Provenance is deliberately not serialized. On snapshot restore, all tags are invalidated while the emulated FIFO data remains readable; capture must reject untagged restored input rather than guess its source.
- Extended `cdrom_sector_fifo_test` to check sector identity across delayed notifications and mid-drain refill, and to verify that snapshot restore invalidates the tags. Added this existing target to the Linux workflow's build and CTest filter.

This is **not yet an automatic FMV indexer**: the new API marks CD DMA words, but the next stage must carry those tags to DMA3 destination RAM, invalidate them on subsequent CPU/other writes, and have DMA0/MDEC consume and aggregate the surviving source intervals for each colour decode. Until that work and real-stream validation are complete, no `FMVHD003 index.bin` is emitted.


## 2026-12-25 — CD source tags verified through DMA word boundary

Current code head: `7ff5d3f3e21b6ce9190e0daeb277231b3124fdc3`.

The pinned-runtime patch now applies cleanly after correcting the CD FIFO fixture's unified-diff section. The malformed separator had placed a second hunk outside its file diff; it was removed. The final patch has 11 unique upstream file sections and 39 hunks whose declared old/new line counts were rechecked.

### Verified CI at this checkpoint

- Linux workflow `51791208459`: PASS. Exact pinned PSXRecomp revision confirmed; overlay and FMV patches applied through the CMake hooks; runtime configured; production-linked regression targets built; CTest passed; standalone `psx-runtime` linked.
- Windows workflow `51791208433`: PASS. External patch applied and the Media Foundation H.264/AAC provider compiled and linked under UCRT64.
- The Linux CTest filter includes the existing `cdrom_sector_fifo_test`, `xa_external_audio_cadence_test`, `mdec_mono_packing_test`, and `gpu_fmv_hd_test`. The CD FIFO test has a test-only AAC provider stub so the FIFO fixture remains independent of the real provider.
- These results verify patch application, the CD FIFO provenance tests, controller cadence regressions, MDEC colour-only serial, runtime regression tests, standalone runtime linkage, and Windows MF provider compilation. They do not verify the full EsVb product executable or in-game MP4/AAC playback/synchronisation.

## 2026-12-25 — Complete CD→DMA3→RAM→DMA0→MDEC provenance path (CI green)

Code checkpoint: `a552219614632e95337a707f7704a98550299ddb`.

### Implemented

- **RAM sidecar:** each 4-byte RAM slot has host-only LBA, full 64-bit stream generation, and valid state. Storage is allocated only after explicit capture enable; it is not part of guest RAM or save-state ABI.
- **Invalidation:** ordinary word/halfword/byte CPU writes invalidate every overlapping tag. The inventoried raw writers also invalidate or clear the sidecar: boot low scratch, memory init, boot-state RAM restore, render-pass rollback, overlay shadow restores, translated-text writes, and cosim injection. The cosim hook is installed idempotently by the patch applicator and preserves the pinned overlay notifier.
- **DMA3:** when capture is enabled, each actually consumed CD DMA word is read together with its exact FIFO LBA/generation. The word is written through the normal RAM writer (which invalidates any previous tag), then its new CD source tag is attached to that destination word. Unknown or post-restore FIFO data stays untagged.
- **DMA0:** both synchronous and asynchronous MDEC input paths consult the tag for each RAM word. The contiguous fast burst remains unchanged when capture is disabled; capture mode uses the conservative word path so source identity cannot be skipped.
- **MDEC:** each accepted input halfword gets the source tag from its containing DMA word. A completed colour decode publishes a source interval from only the first `decode_input_pos` consumed halfwords. The result is accepted only if every consumed halfword is tagged, all tags share one generation, LBA is non-decreasing, and the decode completed at an input boundary with at least one macroblock. Luma-only texture decodes do not publish a video interval.
- **Restore/failure:** RAM and MDEC provenance are host-only. RAM restore clears RAM tags; an in-flight MDEC restore invalidates its input tags. Allocation failure, unknown bytes, mixed generations, decreasing LBA, or partial decode all fail closed. Existing CD and MDEC save-state wire layouts remain unchanged.

### Regression and CI

- Extended `psx_ram_runtime_map_test` covers the on-demand sidecar, aliases, overlapping word/halfword/byte invalidation, and the raw physical-range invalidation.
- Extended `mdec_mono_packing_test` covers a valid consumed-halfword interval plus rejection of an untagged halfword, mixed generation, and decreasing LBA.
- Existing `cdrom_sector_fifo_test` continues to cover delayed notification, FIFO continuation/refill, and tag invalidation after snapshot restore.
- Linux workflow [51805876053](https://github.com/metastigma-translations/EsVb/actions/runs/51805876053): PASS — exact pinned revision, overlay+FMV application, runtime configuration, production-linked regression build, selected CTest suite, and standalone `psx-runtime` link.
- Windows workflow [51805875971](https://github.com/metastigma-translations/EsVb/actions/runs/51805875971): PASS — exact FMV patch application and Media Foundation H.264/AAC provider compile/link under UCRT64.

### Still open

This closes source provenance through the completed colour MDEC decode; it does **not** yet create `FMVHD003 index.bin`. Next, connect the published `MDECDecodeSourceRange` to an explicit opt-in recorder, define safe frame/range boundaries and abort conditions, then validate emitted intervals against real game streams. Full EsVb product relink, in-game MP4/AAC playback, A/V sync, and pause/skip/end lifecycle remain separate validation gates. Do not infer source LBAs from wall-clock time or a later CD-ROM cursor.


## 2026-12-25 — FMVHD003 native-scanout recorder implementation (CI pending)

**Code checkpoint:** feature branch `feature/external-fmv-mp4`, latest reviewed code commit `2a3ef2bd289f40dd04a6331236b8110dde5077af` (the documentation commit that follows this checkpoint will not alter the runtime patch). The work remains in draft PR #6; do not merge to `main` or change the accepted Resource0 `64_POOLFIX` baseline.

### Implemented in the pinned-runtime patch

- The complete CD FIFO → DMA3 → RAM sidecar → DMA0 → MDEC consumed-halfword provenance path is connected to the native scanout recorder. Tags retain exact source LBA and 64-bit stream generation; ordinary/raw RAM writes and restore paths invalidate tags. MDEC publishes source bounds only for completed colour decodes.
- Capture is opt-in. Before emulation memory is initialised, `memory_init()` checks `PSX_FMV_HD_CAPTURE_DIR`; a non-empty value enables the on-demand RAM provenance sidecar. Leave it unset for normal play. Set it before launching the process and point it at an existing writable directory. No converter, MP4 asset or original game data is added to Git.
- The recorder is called on the guest-side native depth24 scanout path, where the actual BGRA frame, colour-decode serial, execution epoch, stream generation, SetLoc LBA and delivered LBA are simultaneously available.
- **FMVHD003 frame table now stores the scanout's `delivered_lba`**, because the existing `gpu_fmv_hd_lookup()` selects a frame by the sector delivered at presentation time. The MDEC `first_lba..last_lba` interval remains separately recorded in host capture state and is used as provenance/ordering evidence; it is not substituted for the index's scanout key.
- A capture writes only after a matching XA EOF and matching stream-end notification. Missing EOF, absent/untagged input, generation/epoch change, allocation failure, non-monotonic scanout LBA, overlapping source intervals, missing decode serials, changed pixels for a repeated serial, or out-of-order decode serials fail closed. An untagged pre-roll scanout before the first valid frame is ignored; the same condition after recording starts aborts the capture.
- Repeated presentation of the same decode is accepted only when source interval, signature and full-image hash are identical. The FMVHD003 index is written atomically through a temporary file and never overwrites an existing target.

### Regression coverage added

- Index entries are checked against exact delivered scanout LBAs, not source-interval starts.
- Capture tests cover overlapping source intervals, non-increasing scanout LBA, same decode serial with changed pixels, and an unmapped pre-roll scanout before the first proven frame.
- Patch-applicator tests assert opt-in activation in `memory_init()`, delivered-LBA index mapping, and the fail-closed recorder conditions.
- The unified diff currently contains 19 file sections and 80 hunks; a structural audit verified every hunk's declared old/new line count and new-side offset. The earlier corrupt EOF hunk headers were repaired in commit `a94d54775f7a78e5fdf855ef5d33d5fdb33d639c`.

### Verification boundary / next action

The prior green runs `51805876053` (Linux) and `51805875971` (Windows) validate the CD→RAM→MDEC provenance milestone before the automatic writer changes. They do **not** validate the current recorder revision. Latest current-head workflows at the time of this documentation checkpoint are being checked: Linux run `51836068739` and Windows run `51836068888`.

Next: wait for those jobs to complete and fix patch/application/build/test failures on this feature branch. Then rebuild the complete Windows EsVb product, run the recorder against the three actual game streams, check emitted FMVHD003 tables against the actual scanout sequence, and separately validate MP4/AAC presentation, A/V sync, pause/skip/stop and save/rewind behaviour. No claim is made that the recorder has yet been validated against real game streams or that the full game has passed in-game playback.


## 2026-12-25 — Capture abort on restored execution epoch

A final lifecycle edge was found after the recorder's first CI-green checkpoint. XA EOF can be observed before the first proven scanout, leaving a pending EOF while the capture state is still idle. If a savestate/rollback then restores the same CD stream generation, generation comparison alone is not enough to distinguish the old EOF from the restored execution timeline.

The pinned-runtime patch now calls `gpu_fmv_hd_capture_abort()` immediately after `s_fmv_timeline_epoch` increments in both `psx_frontend_on_savestate_loaded()` and `psx_frontend_on_rb_snap_loaded()`. This clears any in-progress frames and pending EOF without changing guest state or normal rendering. The patch-applicator regression asserts that both callbacks contain the abort. The full diff was re-linted after adding the two hunks: 19 file sections, 82 hunks, all declared counts and new-side offsets consistent.

The immediately preceding recorder checkpoint `2a3ef2bd289f40dd04a6331236b8110dde5077af` passed Linux run [51836068739](https://github.com/metastigma-translations/EsVb/actions/runs/51836068739) (patch application, production-linked regression build/CTest, standalone runtime link) and Windows run [51836068888](https://github.com/metastigma-translations/EsVb/actions/runs/51836068888) (external patch application and Media Foundation provider compile/link). Those runs predate this epoch-abort refinement.

Current code checkpoint: `c74eeed077d6ad5c1121efd438ff329f9820ce84`. Windows [51836544391](https://github.com/metastigma-translations/EsVb/actions/runs/51836544391): **PASS** — exact patch application and Media Foundation provider compile/link. Linux [51836544353](https://github.com/metastigma-translations/EsVb/actions/runs/51836544353): **PASS** — patch-applicator tests, exact patch application, complete runtime configure, production-linked regression build/CTest, and standalone `psx-runtime` link. These runs validate the pinned runtime patch and provider build; they do not replace the remaining full EsVb product/gameplay and real-stream capture checks.


### Recorder output format

The recorder writes only the source-signature/LBA index, not video or audio media. Each completed capture is emitted in the selected capture directory as `FMVHD003_<SetLoc-start-LBA>_<16-hex-digit-stream-generation>.index.bin`. It deliberately refuses to overwrite an existing target; use a fresh capture directory for each run. To use a captured index as a replacement pack, place/copy it in that pack directory as `index.bin` next to the user's `movie.mp4` (the pack directory must also be listed by the existing FMV pack list). This step does not convert or modify the MP4.


## 2026-12-25 — Deferred FMV stream close and final MDEC scanout (CI green)

**Code checkpoint:** `9bf8ecca6f2ba8d736722d92f53ba4960d5b14b0` on `feature/external-fmv-mp4`, draft PR #6. `main` and the accepted Resource0 `64_POOLFIX` baseline remain untouched.

### Stream identity and final-frame ordering

- CD `SetLoc`, `Stop`, and `SeekL/SeekP` close the old capture using the old `s_setloc_lba` before the live SetLoc value / stream generation changes. The recorder retains that old stream-start LBA when the XA EOF/stream-end notifications arrive before the first proven scanout.
- Guest-side scanout now takes the MDEC source generation from `MDECDecodeSourceRange` when valid; it does not compare the just-updated CD generation to the older decode. This preserves a final late scanout that still belongs to the stream being closed.
- CD stream-end is a boundary request, not an immediate write. It is finalized only after the native scanout serial equals the last captured colour-decode serial, DMA0/DMA1/DMA3 are inactive, MDEC is no longer busy, and its output FIFO is drained. Both the pre-present and post-present poll use the same serial/state snapshot.
- The DMA/MDEC drain probes are gated by a non-empty `PSX_FMV_HD_CAPTURE_DIR`; ordinary playback does not read debug state each frame. RAM provenance allocation is likewise enabled only before emulation initialisation when the environment variable is set.
- A stream-end that arrives before the first tagged scanout retains the old SetLoc LBA and EOF until proven frames arrive. The writer still requires at least two indexed frames and never writes an incomplete or ambiguous table.
- CD runtime reinitialisation, savestate load, and rollback abort an in-progress capture and clear pending EOF, preventing provenance from crossing a new CD or execution epoch.

### Regression coverage

- Added test cases for Stop before first native scanout, a final colour decode reaching scanout only after Stop, waiting for DMA/MDEC output drain, and a late old-generation scanout after SetLoc has already changed the live CD start LBA.
- Overlapping MDEC source-sector ranges and non-increasing delivered-LBA tables are now driven all the way through deferred finalization before asserting that no index is emitted.
- Patch-applicator checks cover old SetLoc identity at all three stream-end hooks, MDEC source generation, opt-in pipeline polling, CD reinitialisation abort, and final-frame/deferred-end regression cases.
- Unified diff structural audit: 19 file sections / 82 hunks; no malformed headers, declared-count mismatches, or new-side offset mismatches. The main presenter hunk was checked against the exact pinned source, including the preserved `g_video_aa` argument.

### CI on this exact checkpoint

- Linux workflow [51840063289](https://github.com/metastigma-translations/EsVb/actions/runs/51840063289): **PASS** — patch-applicator checks, exact pinned submodule verification, both runtime patch applications, complete runtime configure, production-linked regression build/CTest, and standalone `psx-runtime` link.
- Windows workflow [51840063354](https://github.com/metastigma-translations/EsVb/actions/runs/51840063354): **PASS** — exact external-FMV patch application and Media Foundation H.264/AAC compile/link under UCRT64.

### Remaining verification / next code layer

The recorder has still **not** been run against the real three game streams. Before claiming capture completeness, audit queued old-generation CD sector/FIFO bytes and CD-DMA3 data already staged in RAM when no DMA channel is currently active. Current deferred close checks active DMA0/1/3 and MDEC output drain; the next hardening step is to prove that no old-generation source payload remains buffered or staged before committing the index. Then capture all three streams, compare emitted frame-LBA tables with actual scanout, rebuild the full Windows EsVb product, and validate MP4/AAC A/V sync plus pause/skip/stop/save/rewind lifecycle. No full-gameplay pass is claimed.


## 2026-12-25 validation checkpoint — patch application restored

Code: `a70b4d8ae9419bbd5890be0c8991cbda79a5e8a7` on PR #6 branch `feature/external-fmv-mp4` (draft; base `main`).

- Linux Actions run `51844673622`: 20 patch-applicator tests passed; pinned submodule revision check passed; both overlay and external FMV patches applied through the CMake hooks. At checkpoint, Linux runtime configure/build/test/link steps were still running.
- Windows Actions run `51844673610`: the exact external-FMV patch applied successfully after pinned submodule checkout; UCRT64 setup and Media Foundation compile/link were still pending/in progress.
- Pinned PSXRecomp revision: `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.
- The earlier zero-context / malformed-boundary issues were removed. The CD DMA accessor hunk uses the known-good compact context; the generation-pending helper is inserted separately before sector-word-count logic.

Do not treat this as full CI green or as proof of capture finalization. Remaining gates: complete Linux configure, production-linked regression build, CTest and standalone link; complete Windows MF compile/link; then exercise all three real FMV streams and verify old-generation drain and final index write.


## 2026-12-25 — full cross-platform build checkpoint (PASS)

Validated code checkpoint: `a70b4d8ae9419bbd5890be0c8991cbda79a5e8a7`. The current branch tip after the preceding documentation-only commit was `4904e6539ed5a31b2dd5ee47a5d5a869bd9e9cf5`; this update records the completed CI results without changing the tested runtime code.

Completed GitHub Actions results:
- Linux runtime validation run `51844673622`: success. Patch-applicator tests: 20 passed. Overlay and external FMV patch application: success. CMake configuration: success. Production-linked regression build: success. Runtime CTest: `100% tests passed out of 10`. Standalone `PSXRecomp` executable link: success.
- Windows Media Foundation run `51844673610`: success. External FMV patch application, MSYS2 UCRT64 setup, and Media Foundation provider compile/link all succeeded.
- Both jobs verified PSXRecomp pin `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.

**What this closes:** the previous CD DMA hunk/application blocker, cross-platform patch application, Linux runtime build/test/link, and Windows MF provider compile/link.

**What remains open:** run the three real FMV streams end-to-end. Validate SetLoc stream-generation handoff; old-generation FIFO/ring and RAM provenance drain; MDEC decode/scanout serial agreement; DMA0/DMA1/DMA3 and MDEC idle before finalization; and the actual final `FMVHD003` index write. CI green is not evidence that automatic capture/indexing has completed in gameplay.

PR #6 remains draft against `main`. Do not merge until the real-stream validation is recorded. `main` and the accepted `64_POOLFIX` baseline remain untouched.


## 2026-12-25 — source-derived original XA MDEC stream inventory

Parsed the original user-supplied `Epica Stella (Japan).zip` without adding game media to Git. `STELLA.XA` SHA-256 is `ce5e6ee801a40b1fc9c38bc3a53f3d2e84467e49ec1a22f5554bab1fee583c19`; the RIFF/CDXA data contains 80,501 valid raw sectors. Filtering XA `file=1/channel=1/submode=0x48/coding=0` yields exactly 29,260 MDEC packet sectors and three complete packet sequences: LBA 55409–69207 (1,380 frames), 69209–83007 (1,380), and 83009–88847 (584). Every frame has a complete ordered 8/9-fragment set; no missing frame ordinals or malformed fragment groups were found. See `docs/STELLA_XA_MDEC_STREAM_MANIFEST_2026-12-25.md` for hashes, header layout, counts and limitations.

These are source-derived MDEC packet extents, **not proven SetLoc ranges and not runtime FMVHD003 captures**. Still run all three real movies with opt-in capture and compare actual SetLoc/generation, scanout-delivered LBA tables and final drain/write behavior. The newest ring-drain regression assertions in code commit `2cecb7886390c99a0c1a3f4e1de18b039099d074` are awaiting latest Linux CI run `51845635316`; Windows run `51845635324` passed.


## 2026-12-25 — full CD drain / ring-overflow checkpoint (cross-platform CI PASS)

**Validated code checkpoint:** `ef0dd285e72d2754c590f9f0596dc33fa1f21fe0` on `feature/external-fmv-mp4`; PR #6 is still open, draft, based on `main`.

### Confirmed implementation
- The capture-finalization gate is generation-specific. It waits for the old stream's tagged CD FIFO/source-FIFO/sector-ring payload and tagged RAM words to drain, for the last decoded serial to be presented by scanout, and for DMA0/DMA1/DMA3 plus MDEC to become idle before final index writing.
- If an unread CD ring slot is about to be overwritten and its source generation matches the active FMV capture generation, capture now aborts rather than finalizing an index known to be incomplete.
- The CD FIFO controller regression verifies that a second sector from the same generation keeps the generation pending after the first sector has been DMA-drained, and that the pending condition clears only after the second sector is drained.
- The ring-overwrite regression fills the ring without reading; it requires `s_ring_dropped` to increment and the matching capture to abort exactly once. It restores the fixture's `s_int1_lost` diagnostic counter so it does not contaminate later IRQ tests.
- All 13 standalone tests that directly include `cdrom.c` now provide the no-capture `gpu_fmv_hd_capture_stream_generation()` stub. Applicator allowlist and test allowlist are synchronized; the fixture-stub test checks the complete direct-include set.
- The diff validator checks unified-hunk counts, leading/trailing context, and separator format. The final patch contains 96 hunks across the allowlisted paths.

### Completed CI evidence on this exact code checkpoint
- Linux Actions run `51849356133`: success. Patch-applicator suite `Ran 21 tests ... OK`; pinned PSXRecomp revision `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`; both runtime patches applied; production-linked regression targets built; CTest `100% tests passed out of 10`; standalone `PSXRecomp` executable linked successfully.
- Windows Actions run `51849355935`: success. External-FMV patch applied; MSYS2 UCRT64 configured; Media Foundation provider compiled and linked with the required `mfplat`, `mfreadwrite`, `mfuuid`, and COM libraries.

### Original disc source inventory
The source-derived `STELLA.XA` manifest is in `docs/STELLA_XA_MDEC_STREAM_MANIFEST_2026-12-25.md`. It identifies three complete MDEC packet-bearing extents: LBA `55409–69207` (1,380 frames), `69209–83007` (1,380 frames), and `83009–88847` (584 frames). These are extents found by parsing the original XA image; **they are not proven SetLoc start/end ranges and are not runtime FMVHD003 captures**.

### Still open — gameplay acceptance
Run the original game through all three movie sequences with `PSX_FMV_HD_CAPTURE_DIR` enabled before emulator memory initialization. For each one, record the actual SetLoc LBA and generation, verify the decoded/scanout-delivered LBA table, confirm old-generation FIFO/ring and RAM provenance drain plus DMA/MDEC idle at the final scanout, and inspect the resulting valid `FMVHD003` index. Then verify user-supplied MP4/AAC replacement playback in gameplay. CI is fully green, but this does not prove that automatic capture/indexing works end-to-end in the game.

**Do not merge PR #6 yet.** Keep it draft until those three real-stream gameplay captures and replacement-playback checks are recorded. `main` and the accepted `64_POOLFIX` baseline remain untouched.

## 2026-12-26 — no-EOF STELLA stream close and exact-range gate

A direct raw-sector recount of the original STELLA.XA confirms that all sectors in the three complete audiovisual ranges are either MDEC (file=1, channel=1, submode=0x48, coding=0) or XA audio (file=1, channel=1, submode=0x64, coding=1). None carries submode EOF bit 0x80. The inclusive physical ranges and exact colour-frame counts are:

- 55409–69208: 13,800 physical sectors, 12,075 MDEC sectors, 1,725 XA audio sectors, 1,380 frames.
- 69209–83008: 13,800 physical sectors, 12,075 MDEC sectors, 1,725 XA audio sectors, 1,380 frames.
- 83009–88848: 5,840 physical sectors, 5,110 MDEC sectors, 730 XA audio sectors, 584 frames.

The recorder close API now carries the old SetLoc start LBA and last physical sector read into the close boundary. A no-EOF close is accepted only when both values exactly match one of those three source-derived ranges. It then requires the exact source frame count to reach native scanout before writing. A partial Stop/seek, unknown stream, or count mismatch fails closed. Generic EOF-based captures remain supported.

The patch tests synthesize all three full stream descriptors without an XA EOF marker (3,344 expected native frames total), check each emitted header and the final scanout LBA, and reject a partial close within the first movie. This remains source-anchored synthetic/runtime-unit validation, not proof that the original game issues those exact SetLoc values or that all three captures have run in gameplay.

Additional lifecycle check: when an exact no-EOF Stop/SetLoc arrives before the first proven scanout, the pending stream generation is now included in the old-generation CD FIFO/ring and RAM provenance drain gate. The first native frame therefore cannot cause the recorder to finalise before queued old-generation bytes have been accounted for.

## 2026-12-26 — PR #6 no-EOF capture close: CI PASS

**Validated feature-branch head:** `6098551f21bedb843faa8fa616281ab1cd07238b`.

- Linux Actions run `51921328787`, job `160529003894`: success. Patch-applicator unit tests `Ran 21 tests ... OK`; pinned PSXRecomp revision `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`; external overlay patch applied; production-linked targets built; CTest `100% tests passed out of 10`; standalone `PSXRecomp` executable linked.
- Windows Actions run `51921328797`, job `160529004183`: success. MSYS2 UCRT64 provider target compiled and linked against `mfplat`, `mfreadwrite`, `mfuuid`, and COM libraries; `external_fmv_windows_compile.exe` ran successfully.
- The first implementation commit had one lifecycle regression in the pre-existing EOF-before-first-scanout test. The follow-up retains a pending close through the first scanout and only polls finalization after the final expected frame/serial is presented. The latest Linux rerun passes all 10 selected CTests.
- `main` remains `de942fefebceb8d07291ef056445d78428206fc9`; PR #6 remains open and draft. These CI runs verify patch application, selected Linux runtime regressions/link, and Windows provider compile/link. They do not verify actual gameplay SetLoc values, all three original streams captured from the game, or MP4/AAC replacement playback.

## 2026-12-26 — actual STELLA SetLoc callers located (stream end still open)

- The original game code now confirms all three starts via Resource-2 callers: `0x8006D234` selects Resource ID 4 row 5; `0x8006DF44` selects row 3 or 4 based on `[s3+0x9A]`. Both call `0x8006C6D0 → 0x8006C244 → 0x800155A4`, then issue CD command `0x02` through `0x8003E14C` (SetLoc).
- With runtime base LBA 22713 from the EXE's `\\STELLA.XA;1` lookup, the actual starts are row3=55409, row4=69209, row5=83009. This directly validates the starts used by the source-anchored FMV recorder descriptors.
- The Resource ID 4 rows give source end LBAs 69208 / 83008 / 88848, but exact runtime last-sector-at-Stop remains unproven.
- Caller `a2` values 1372/575 are stored in object `+8` and compared to the `+8` field of an asynchronous record returned by `0x800410AC`; semantics are not yet established. Do not call them frame/sector counts.
- Detailed trace: `docs/STELLA_XA_RUNTIME_SETLOC_TRACE_2026-12-26.md`. Next: trace async record producer/fields `+8` and `+28`, then exact Stop/next-SetLoc trigger; capture actual runtime last-read LBA in gameplay.

## 2026-12-26 — same-target SetLoc retries preserve FMV identity

Resource-2's asynchronous loader can retry SetLoc for the same absolute LBA while polling readiness; the lower-level EXE CD command wrapper also retries command submission. Incrementing the FMV generation on every SetLoc therefore splits a single logical stream. The patch now closes/advances on a changed absolute SetLoc target, preserves identity for repeated same-target SetLoc retries, and advances generation explicitly on Stop. SeekL/SeekP continue to close/advance; Pause preserves stream identity.

The CD FIFO fixture verifies the same-target retry, changed-target boundary, Stop boundary, and same-target SetLoc after Stop. The new test ensures the capture-end callback is issued exactly once for each genuine boundary.

## 2026-12-26 — indexless STELLA frame selection

The three original STELLA.XA streams can be matched without a generated FMVHD003 signature file. The pinned source inventory confirms that for all frames in all three streams, the first MDEC packet LBA is `SetLoc + 10 × ordinal` and the final MDEC fragment is within that 10-sector cell. The runtime publishes the latest consumed colour-MDEC `FmvHdCaptureSource` even when `PSX_FMV_HD_CAPTURE_DIR` is unset, then maps the source interval directly to MP4 ordinal. The built-in pack folder name is the exact decimal SetLoc start. The Windows Media Foundation preload now accepts these numeric indexless folders.

The existing signature-index path remains available for custom streams. Indexless support is opt-in by exact numeric built-in SetLoc ID; unknown numeric folders and malformed source intervals are ignored safely.
