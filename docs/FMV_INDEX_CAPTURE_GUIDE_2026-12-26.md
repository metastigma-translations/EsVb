# FMV indexes: one-playthrough capture and replacement videos

## The user does not need to find or download an index

The Windows runtime contains the native-scanout FMVHD003 recorder. It generates an index from the original in-game cutscene itself: each fully presented native frame contributes a 64x64 luminance signature and its delivered guest-sector LBA. The index is tied to the original game's stream, not to the replacement MP4's image content.

For the three source streams currently identified in the original disc, the recorder has exact end gates and expected frame counts:

| SetLoc start | Inclusive A/V end | Native colour frames |
|---:|---:|---:|
| 55409 | 69208 | 1380 |
| 69209 | 83008 | 1380 |
| 83009 | 88848 | 584 |

The third stream (SetLoc 83009) is triggered by an endgame event. A normal cold boot cannot jump directly to it: the runtime has no command that asks the game to execute that cutscene. The capture BAT records only streams the game actually reaches. To obtain an authentic 83009 index, use an existing endgame save/state or reach that event during normal play. This is separate from testing whether the index writer works.

## Capture on Windows

1. Extract the portable ZIP.
2. Run `CAPTURE_FMV_INDEXES.bat` (or drag the full CUE onto it). If prompted, paste the CUE path with or without outer quotes.
3. The BAT sets `PSX_FMV_HD_CAPTURE_DIR` to `fmv_hd\\captured`, then starts `EsVb.exe --no-launcher --disc "<CUE>"` directly.
4. The `--no-launcher` flag is essential for capture: `EsVb.exe --disc "<CUE>"` by itself opens the pre-game Recomp launcher UI and does not immediately boot gameplay. Do not call `START_ESVB.bat` from the capture BAT.
5. Play the game in one continuous run. Let the first and second supported movies finish, continue the story, and reach the third/endgame movie (SetLoc 83009). Do not quit or restart after the first two.
6. Each index is written only after that entire source stream and the associated pipeline drain are complete. After the game exits, inspect `fmv_hd\\captured\\`. Output filenames identify source starts: `55409`, `69209`, or `83009`.
7. For the stream you want to replace, create `fmv_hd\\<pack-name>\\`, copy that stream's generated file there as `index.bin`, and place your MP4 there as `movie.mp4`.
8. Add only `<pack-name>` as one line in `fmv_hd\\liste.txt`.

The CUE/BIN or CHD image used for capture must contain the original game's cutscenes and use the same disc layout expected by the compiled source LBA ranges.

## Can the MP4 show a different movie?

**Yes.** The index is a key for recognizing the original game's native frames and their stream position. Once the game reaches a known original frame, the runtime uses that frame's source ordinal to request the corresponding frame from `movie.mp4`. The replacement's picture does not need to resemble the original cutscene at all. It can be a completely different video.

The replacement still has technical constraints:
- H.264 video and AAC audio in an MP4 container (AAC may be absent; then native XA audio remains active).
- The video must be long enough for the source frame timeline; the current provider samples it by the source frame ordinal and the index timing, rather than retiming the game event.
- The AAC track must decode to enough 44.1-kHz stereo PCM for the original XA audio-sector span. Extra tail samples are discarded; insufficient/invalid AAC falls back to native XA audio.
- The runtime uses the original game's cutscene event and SetLoc range. This feature replaces existing cutscenes; it does not create a new cutscene event in a scene where the game never starts an FMV stream.

The previous README sentence saying that the user must supply a pre-generated index and that an MP4 from another movie is unsuitable was incorrect.

## Launcher correction (2026-12-26)

The generic `START_ESVB.bat` is intended to open the interactive Recomp launcher. Passing `--disc` alone does not bypass this UI. The capture helper must not call that generic launcher; it now starts the runtime itself with the supported `--no-launcher --disc` options so gameplay begins directly. It also removes literal quote characters from an interactively entered CUE path before checking it. Static source inspection confirms the CLI recognizes `--no-launcher`; the user's Windows gameplay launch and actual capture remain to be confirmed.


## Verify the dumper without playing through the game

Do **not** make a full game playthrough a prerequisite for testing whether the index writer works. The production-linked runtime test `gpu_fmv_hd_test` already synthesizes the three exact supported source ranges (SetLoc 55409 / 69209 / 83009), feeds the recorder 1380 / 1380 / 584 tagged native frames, polls the completed drain, then opens the generated FMVHD003 files and validates their headers, frame counts, stream LBA bounds, and last lookup LBA. It also checks that partial streams do not write an index. This test passed in the Linux CI job [overlay-runtime-validation, run 51948724879](https://github.com/metastigma-translations/EsVb/actions/runs/51948724879) at commit `13ad8f110f4ce068dff73618794865abe2b0c33a`. The current capture code and production patch are byte-identical to that tested commit; subsequent changes were documentation-only.

This automated test proves the writer/finalization rules for all three configured ranges without requiring the user to reach the endgame. It does **not** prove that the real game CD/DMA/MDEC path supplies correct frame tags on a Windows gameplay run. For that separate integration check, one accessible early original cutscene is enough to demonstrate that a real in-game frame stream reaches the recorder and produces a file. Capturing the authentic third/endgame index is only necessary when the user actually needs the original endgame signatures for a replacement pack; that requires reaching that event or loading a suitable endgame save. Do not tell the user to complete the whole game merely to test whether the dumper's writer works.


## Windows self-test: verify all three writer ranges without playing the game

The Windows CI builds and publishes a separate artifact named `FMV-INDEX-WRITER-SELFTEST-WINDOWS-X64`. Download and extract that ZIP (it is separate from the main game package), then run `TEST_FMV_INDEX_WRITER.bat`. It executes the same production-linked `gpu_fmv_hd.c` writer regression used by CI. The test synthesizes correctly tagged frames for all three configured ranges and verifies the resulting FMVHD003 headers, frame counts, final LBA lookup keys, drain/finalization gates, and rejection of incomplete or invalid streams.

Expected source test cases:

| SetLoc start | Test frames | Verified source end |
|---:|---:|---:|
| 55409 | 1380 | 69208 |
| 69209 | 1380 | 83008 |
| 83009 | 584 | 88848 |

**Important:** this self-test proves the writer and finalization path for all three configured ranges. It does not create authentic indexes from the original disc, does not play any original cutscene, and does not prove that the real game CD/DMA/MDEC path supplies correct frame tags. The synthetic indexes are temporary test data and must never be copied into a replacement pack.

## Directly launching the third original cutscene

There is no `--play-fmv 83009` or equivalent option. `--disc` boots the game; SetLoc 83009 is issued by the game's endgame code. A standalone command that merely seeks the CD to LBA 83009 would not recreate the game's MDEC/DMA/display pipeline and is not a valid cutscene launch. Use an endgame save/state to test the real third cutscene without replaying the full game. Until such a save/state is available, use the Windows self-test above for writer coverage and an accessible early cutscene for one real CD→DMA→MDEC→scanout integration check.


## Verified Windows self-test artifact — 2026-12-26

The Windows self-test has now been built, run, and published by workflow `51952094015`. Its user-facing package contains `fmv_index_writer_test.exe`, `TEST_FMV_INDEX_WRITER.bat`, and `README.txt`. Extract the ZIP and run the BAT; no CUE path or game launch is involved. Windows test output was `PASS FMV bounds, lifecycle, guest timeline and external audio sectors`.

This checks the production writer with synthetic source frames for all three configured source ranges, including SetLoc 83009. It does **not** create an authentic original-disc index. A genuine 83009 capture still requires an endgame save/state or reaching the original in-game event; a cold boot has no direct cutscene-start CLI.
