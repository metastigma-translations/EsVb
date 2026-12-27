# External MP4 cutscenes — built-in STELLA support

> **Build requirement:** this no-index layout is implemented on PR #6 but is not in the older `EsVb-Windows-x64-FMV-INDEX-CAPTURE-DIRECT-GAME.zip`. That EXE predates the indexless mapper and still requires `index.bin`. Rebuild the full EsVb product from the current feature branch before using the layout below.

## Confirmed SetLoc pre-roll failure found in the 2026-12-26 runtime trace

The supplied OpenGL trace showed that Windows Media Foundation successfully opened both external videos as `640x480 RGB32`, and the packs were registered. They were then rejected during frame lookup because the game's timeline reported `SetLoc=55408`, while the first actual A/V sector is `55409` (range `55409..69208`). The second stream has the same one-sector pre-roll pattern: SetLoc `69208`, first A/V sector `69209`.

This is a CD stream-start identity mismatch, not a missing MP4, a bad `index.bin`, or a Vulkan-only problem. The attached run explicitly selected OpenGL. The corrected mapper normalizes both the exact first A/V sector and its one-sector-earlier game SetLoc to the same built-in stream identity. The production-linked `gpu_fmv_hd_test` now drives the full `gpu_fmv_hd_lookup()` path with the presentation timeline at `SetLoc=55408` and the MDEC source tag at canonical `55409`, and requires frame zero from the `55409/movie.mp4` pack. The lookup canonicalizes both identities independently rather than demanding raw LBA equality.

A trace from the corrected runtime should no longer emit the old `GPU SetLoc range reject ... timeline_lba=55408 range=55409..69208` message. If selection still fails, the new diagnostics identify the remaining MDEC provenance gate (source validity, SetLoc identity, stream generation, MDEC colour-decode serial, or source-sector interval). Do not regenerate indexes to work around this particular mismatch.

The same trace reported `AAC unavailable/short/unsupported` for the two loaded movies. That path intentionally falls back to original XA audio; it does not prevent the external video from being presented. The missing AAC replacements therefore need a separate audio-format/duration check after video selection is working.

## Connect the three original cutscenes without index files

For the three original STELLA.XA cutscenes, the runtime has a built-in source map derived from the original disc. It uses the actual CD → DMA → MDEC source LBA to select the corresponding frame in the replacement MP4.

**You do not need to run the capture BAT, reach the ending, or create/copy an `index.bin`.** For these three streams, every pack folder needs only `movie.mp4`.

Create this layout beside `EsVb.exe`:

```text
fmv_hd/
  liste.txt
  55409/
    movie.mp4
  69209/
    movie.mp4
  83009/
    movie.mp4
```

Put one folder name per line in `fmv_hd\liste.txt`:

```text
55409
69209
83009
```

Only add the folders for the cutscenes you are replacing.

| Folder / SetLoc start | Original frames | Original A/V LBA interval |
|---:|---:|---:|
| `55409` | 1380 | 55409–69208 |
| `69209` | 1380 | 69209–83008 |
| `83009` | 584 | 83009–88848 |

The original source contains 10 physical sectors per MDEC frame. For every frame, the first MDEC source LBA is exactly `SetLoc + frame_number × 10`, where `frame_number` starts at zero. The runtime validates the tagged source interval and uses that ordinal to request the corresponding MP4 frame. All 3,344 frames in the three original streams were checked against the actual packet fragments in `STELLA.XA`.

The original presentation rate is 7.5 frames per second (15/2). Prepare the replacement so its video timeline covers the full duration of the relevant original sequence. The MP4 can contain entirely different imagery; no visual signature or pre-generated index is used for these three built-in streams.

The `83009` folder can be installed immediately. The game will use it only when its endgame logic starts SetLoc 83009. You do not need to reach that scene just to configure or validate the pack loader.

## MP4 requirements and fallback

Use an MP4 containing H.264 video. AAC audio is optional; when present it must decode to enough 44.1-kHz stereo PCM for the original XA audio-sector span. Extra tail samples are discarded. Missing, short or invalid AAC falls back to original XA audio. Failed MP4 video decoding falls back to the existing native MDEC presentation/replacement-image path.

The runtime only replaces the three existing game cutscene events. It does not create new cutscene events in scenes where the game never starts an FMV stream.

## Optional native index capture

The existing recorder remains available for custom FMV streams or workflows that specifically need a signature-based FMVHD003 index. It is **not required** for the three built-in STELLA folders above.

For an optional capture, run `CAPTURE_FMV_INDEXES.bat` (or drag the original CUE onto it). It sets `PSX_FMV_HD_CAPTURE_DIR` and starts gameplay directly. The recorder writes `FMVHD003_<SetLoc-start>_<generation>.index.bin` only after a complete source stream and the associated CD/DMA/MDEC drain.

The third source stream (SetLoc 83009) is an endgame event. Capturing its original signatures still requires an endgame save/state or reaching that in-game event. That is a separate, optional capture operation, not a prerequisite for connecting the MP4.

## Test coverage

The Windows `FMV-INDEX-WRITER-SELFTEST-WINDOWS-X64` artifact checks the optional index writer. It does not connect MP4s and is not the test for the indexless path.

The indexless regression exercises the production lookup path with a numeric `55409` pack folder containing no `index.bin`; it injects tagged native MDEC source intervals and verifies the first and second external MP4 frames are selected. Additional unit checks cover all 3,344 source-frame/LBA mappings across the three built-in streams.

**Validation boundary:** a green compile/test proves the deterministic mapping and pack-loader path. Actual H.264/AAC decoding, audio/video sync and in-game display still require rebuilding and launching the full Windows EsVb executable with a real MP4 pack.

## One-run runtime diagnostics

After rebuilding the full Windows game executable from the current feature branch, copy `tools/fmv/TRACE_FMV_PLAYBACK.bat` beside `EsVb.exe` and run it with the original CUE (drag-and-drop is supported). It starts the game directly with `PSX_FMV_HD_TRACE=1` and captures both standard output and standard error to:

`fmv_hd/fmv_runtime_trace.log`

The trace records these gates separately:

- provider activation, FMV root and `liste.txt` open;
- each listed pack and the result of opening/probing its `movie.mp4`;
- GPU registration of SetLoc folder `55409`, `69209` or `83009`;
- the first decoded MP4 frame, or the first Media Foundation failure and HRESULT;
- the exact GPU source-provenance rejection mask, or confirmation that an external MP4 frame was selected.

The source-rejection mask bits are: `0x01` MP4 pack not prepared; `0x02` provider disabled; `0x04` no valid colour-MDEC source tag; `0x08` source SetLoc mismatch; `0x10` guest timeline SetLoc mismatch; `0x20` stream-generation mismatch; `0x40` colour-MDEC serial mismatch; `0x80` source LBA interval did not map to a built-in frame.

Do not use this BAT with the older index-dependent EXE. The trace code is part of the rebuilt diagnostic revision; an old executable will not emit these messages.
