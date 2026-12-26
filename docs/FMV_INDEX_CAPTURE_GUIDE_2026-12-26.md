# FMV indexes: automatic capture and replacement videos

## The user does not need to find or download an index

The Windows runtime contains the native-scanout FMVHD003 recorder. It generates an index from the original in-game cutscene itself: each fully presented native frame contributes a 64x64 luminance signature and its delivered guest-sector LBA. The index is therefore tied to the original game's stream, not to the replacement MP4's image content.

For the three source streams currently identified in the original disc, the recorder has exact end gates and expected frame counts:

| SetLoc start | Inclusive A/V end | Native colour frames |
|---:|---:|---:|
| 55409 | 69208 | 1380 |
| 69209 | 83008 | 1380 |
| 83009 | 88848 | 584 |

The recorder writes a file named `FMVHD003_<SetLoc-start>_<generation>.index.bin` only after a complete supported stream and pipeline drain. Partial or unknown streams fail closed; no incomplete index is accepted.

## Capture on Windows

1. Extract the full portable ZIP.
2. Run `CAPTURE_FMV_INDEXES.bat` (or launch it with your CUE path as its argument). It sets `PSX_FMV_HD_CAPTURE_DIR` to the existing `fmv_hd\captured` directory and calls the normal `START_ESVB.bat`.
3. Let each original supported cutscene play to completion. Do not skip it or close the game early.
4. After the game exits, inspect `fmv_hd\captured\`. The output filename identifies its original SetLoc start: `55409`, `69209`, or `83009`.
5. For the stream you want to replace, create `fmv_hd\<pack-name>\`, copy that stream's generated file there as `index.bin`, and place your MP4 there as `movie.mp4`.
6. Add only `<pack-name>` as one line in `fmv_hd\liste.txt`.

The CUE/BIN or CHD image used for capture must contain the original game's cutscenes and be the same game/disc layout expected by the compiled source LBA ranges. The folder in `PSX_FMV_HD_CAPTURE_DIR` must exist before starting the game; the supplied BAT creates it.

## Can the MP4 show a different movie?

**Yes.** The index is a key for recognizing the original game's native frames and their stream position. Once the game reaches a known original frame, the runtime uses that frame's source ordinal to request the corresponding frame from `movie.mp4`. The replacement's picture does not need to resemble the original cutscene at all. It can be a completely different video.

The replacement still has technical constraints:
- H.264 video and AAC audio in an MP4 container (AAC may be absent; then native XA audio remains active).
- The video must be long enough for the source frame timeline; the current provider samples it by the source frame ordinal and the index timing, rather than retiming the game event.
- The AAC track must decode to enough 44.1-kHz stereo PCM for the original XA audio-sector span. Extra tail samples are discarded; insufficient/invalid AAC falls back to native XA audio.
- The runtime uses the original game's cutscene event and SetLoc range. This feature replaces existing cutscenes; it does not create a new cutscene event in a scene where the game never starts an FMV stream.

The previous README sentence saying that the user must supply a pre-generated index and that an MP4 from another movie is unsuitable was incorrect. The user supplies the MP4; EsVb generates the source index by capturing the original in-game cutscene.


## CUE path quoting correction (2026-12-26)

The packaged interactive launcher originally retained literal quote characters typed at the `CUE path:` prompt. It then surrounded the value with another pair of quotes for `if exist`, producing a doubled-quote path and a false "File not found". The launcher template is now tracked at `tools/fmv/START_ESVB.bat` and removes literal quote characters from the input before testing/launching the CUE. Users may enter the path with or without surrounding quotes. Drag-and-drop command-line arguments remain supported.

The Windows package was rebuilt with the corrected launcher and the root Russian README was corrected to describe automatic index capture. ZIP CRC and all 43 SHA256 manifest entries were verified. This is a package/static validation; actual launch on the user's Windows machine and real cutscene capture remain to be confirmed.
