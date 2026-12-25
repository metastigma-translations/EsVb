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
- Each listed folder contains index.bin (the existing FMVHD003 signature and LBA index) and movie.mp4 (user-supplied H.264 video + AAC audio).
- The index remains the authoritative mapping to original MDEC frames and the inclusive CD SetLoc LBA range. No converter or index generator is added to the repository.

### Verification boundary

- Patch applicator enforces the exact PSXRecomp pin and a four-file allow-list.
- Linux runtime CI is extended to build/run gpu_fmv_hd_test, including mapping of first/last AAC sectors, rejection of video-sector offsets, wrong XA channels and out-of-range LBAs.
- A separate Windows UCRT64 compile/link workflow checks the Media Foundation provider against Windows SDK-compatible MinGW headers/import libraries.
- Not yet verified at this checkpoint: actual Windows Media Foundation decode on the target system, full EsVb Windows product relink after the patch, playback/sync on the three real streams, and original scene labels. The feature must remain on its own branch until CI and in-game tests pass.

## 2026-12-25 — Sequential H.264 decode scheduling

- The external MP4 presenter uses one FMV decode worker whenever at least one MP4 replacement is prepared. The provider owns a sequential Media Foundation Source Reader per clip and consumes the MDEC frame look-ahead queue in order.
- Source Reader seeks only on first frame, a backwards request, or a forward discontinuity larger than two seconds. Normal consecutive frame requests advance by PTS without repeatedly decoding the preceding H.264 GOP.
- Existing still-image-only packs retain the original six-worker parallel decoder.
