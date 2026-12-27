# Native port roadmap — 2026-12-25

## Goal and current state

The native Windows x64 port has already been launched successfully by the user. Primary boot/launch is **complete**, not an outstanding task. The work below concerns reverse-engineering coverage, fidelity, replacement-media playback, and product-quality improvements.

The next implementation focus is external prerendered cutscenes. The user's requested runtime target is externally supplied MP4 assets using H.264 video + AAC audio. The user handles media conversion/restoration; this project must implement **runtime playback and game integration**, not add another conversion utility.

Original game inputs and generated proprietary assets remain outside Git. Public documentation must continue using neutral technical names and must not identify the original commercial title, publisher, disc serial, or original media basename.

## Priority order

### P0 — External cutscene playback (active workstream)

**Confirmed source facts**

- The supplied CD-XA sidecar contains three complete STR/MDEC A/V extents in range-table entries 3–5.
- The sequences contain 1,380, 1,380, and 584 frames respectively, all 304×208.
- Corresponding interleaved XA audio-sector counts are 1,725, 1,725, and 730. The recurring layout is seven MDEC sectors followed by one XA audio sector.
- Every declared MDEC frame-sector count and sector offset was accounted for; the three sequences have no detected incomplete frames.
- Frame numbering restarts at 1 for each extent. These are three distinct candidate movies, but scene names and game-facing IDs are not yet proven.

**Implementation sequence**

1. Trace the original MDEC/CD playback path from PS-X EXE code: hardware MDEC register/DMA setup, stream setup, start/stop/finish callbacks, user skip handling, and the caller that selects each extent. Do not infer event IDs from extent order.
2. Audit the pinned runtime's video, OpenGL texture, audio callback, and host-event facilities. Select a decoder integration that works in the existing Windows x64 build and can be packaged reproducibly. Avoid shelling out to a desktop media player.
3. Add a host-side movie service with explicit operations for open/play, pause/resume, stop, completion, skip, and error reporting. Decode MP4 video to the runtime's render surface and route AAC audio through the runtime's audio mixer/output path. Keep audio/video presentation timestamp-driven.
4. Add an external asset manifest keyed by confirmed game-facing movie/event IDs, not by guessed filenames or array positions. The manifest must keep the original event identity separate from the replacement asset path.
5. Intercept/bridge only the proven game call sites. Preserve the game's sequencing semantics: wait-for-completion, skip/confirm input, scene transition, and stop/cleanup. Do not show a replacement movie for unrelated BIOS or CD calls.
6. Add deterministic tests with synthetic MP4 fixtures for decoder startup, audio/video timestamps, pause/resume, skip, stop, missing assets, decode failure, and repeated playback. Then test all three real movie events in-game and compare transitions/audio against the source.
7. Package the decoder dependencies and external movie directory with the Windows build. Verify clean-machine startup when optional movie assets are absent and when they are present.

**Acceptance gates**

- A real game call site is mapped to each source sequence.
- All three external MP4s play through the port's own window/render/audio path.
- Audio stays synchronized over the full clip; pause/skip/completion transitions do not hang the game.
- Missing/bad external assets fail safely and do not corrupt the emulated guest state.
- No converter or proprietary original media is required at runtime.

**Explicitly not part of this workstream**

- Building a new XA/MDEC decoder for runtime use.
- Building a conversion/restoration editor; the user supplies the finished MP4s.
- Guessing scene labels or movie IDs from extent order.
- Replacing the game's original video triggers with a global "play next movie" heuristic.

### P1 — BIOS/IRQ/VBlank completion

- Trace the top-level BIOS interrupt path that invokes the callback table, including the VBlank slot at 0x80061E20.
- Close the 0x80042918 callback fan-out and Queue A path end-to-end.
- Verify timer/frame cadence and asynchronous CD/SPU completion effects in runtime.

### P2 — Dynamic EPICA overlays and native code coverage

- Instrument native dispatcher hits, interpreter fallback, unresolved indirect targets, and selected overlay variant.
- Exercise transitions among all four EPICA overlay images sharing guest base 0x8006BDB8.
- Verify code-cache invalidation after boot RAM reset and savestate restore.
- Discover remaining indirect call/jump-table roots; direct JAL seeds are not a completeness proof.

### P3 — Modern audio replacement

- Finish mapping XA/VAB selectors and runtime events to game-facing audio identities.
- Record loop, start/stop/pause, gain, pan, channel, concurrency, and overlap semantics.
- Use external OGG (record Vorbis vs Opus) or AAC assets. Keep multi-stem playback where simultaneous BGM/voice/SFX are required.
- Do not implement XA-ADPCM or VAB decoding unless a separate requirement is established.

### P4 — Graphics/resource semantics

- Classify only resources needed by reachable scenes and UI; distinguish unknown from broken.
- Finish P0/P1/P2 and Resource16/Resource9/Resource10 semantics.
- Rebuild prerendered content from source evidence and restoration masters; no one-click ESRGAN final assets.
- Maintain source-resource → restored master → runtime-asset mapping.

### P5 — Port quality and compatibility

- Audit PGXP, Internal Resolution, Mods, Rewind, save/memory-card behavior, and settings migration with repeatable in-game tests.
- Verify controller hotplug and common Windows gamepad profiles beyond the current device-specific configuration.
- Fix the one-player debug JSON out-of-bounds access (g_players[1] while PSX_MAX_PLAYERS=1).
- Add Vulkan only as an optional renderer enhancement; current working build uses OpenGL and Vulkan is not a boot blocker.

## Working rules

- Continue the project's required loop: analyze → document the first confirmed finding → commit → verify main → continue.
- Keep **Confirmed**, **Inferred**, and **Open** evidence separate.
- Never commit original EXE, EPICA, XA, generated game C, restored media, or user-supplied MP4s.
- Keep experiments isolated from the accepted Resource0 64_POOLFIX translation baseline.
- The user has already launched the port; do not ask for a first boot test again.

## Active next action

The original MDEC/DMA and host render/audio interface audit has been progressed and the exact CD→DMA3→RAM→DMA0→MDEC provenance bridge plus opt-in native-scanout FMVHD003 writer are now in the feature patch. Continue from the latest recorder checkpoint in EXTERNAL_FMV_RUNTIME_INTEGRATION_2026-12-25.md: verify current-head CI, then rebuild the full Windows product and validate capture/indexing against the three real streams. Game-facing event IDs and in-game A/V/skip/pause/restore lifecycle remain separate open gates.

## 2026-12-25 — P0 implementation checkpoint

External cutscene playback is being implemented on feature/external-fmv-mp4. The implementation extends the existing guest-timeline/MDEC signature presenter and replaces only the corresponding XA sectors with AAC slices. The user supplies movie.mp4 and existing FMVHD003 index packs; no converter is part of this repository. See EXTERNAL_FMV_RUNTIME_INTEGRATION_2026-12-25.md for pack layout and implementation boundaries. CI, full Windows relink, and in-game sync tests are still required before merge.

## 2026-12-25 — External FMV implementation and automatic index follow-up

PR #6 (`feature/external-fmv-mp4`) now contains the in-process Windows Media Foundation provider and the PSXRecomp runtime bridge. Latest CI on head `26455b0a1fed0440c8f65cf275cb6ea1035e3ed6` passed both Windows UCRT64 provider compile/link and Linux pinned runtime regression/link jobs. The PR remains draft; full EsVb relink and in-game playback are not verified.

**Automatic FMVHD003 indexing is the next P0 task, not yet implemented.** Two tempting input values are insufficient:
- `mdec_get_decode_count()` increments for all MDEC decode commands, including 4/8-bit luma/texture decompression, not only colour video.
- `cdrom_get_delivered_lba()` is the latest sector buffered into the CD path; this does not prove which sectors have been consumed by the DMA feeding MDEC.

Next: follow CD BFRD/data FIFO → DMA3 → RAM → MDEC input DMA and establish exact compressed-input sector provenance for each completed colour decode. Expose a colour-only serial and a real XA EOF/stream-stop boundary. Generate FMVHD003 only from validated monotonic per-frame LBA ranges; reject/abort ambiguous captures. Preserve user-supplied MP4 workflow, existing fallback, `main`, and `64_POOLFIX`.


## 2026-12-25 — Exact source provenance for FMVHD003 capture

The automatic index work is now traced through the actual transfer pipeline: CD sector slot/FIFO → CD-ROM DMA3 (word-by-word RAM writes) → MDEC DMA0 (RAM reads) → MDEC colour decode completion. Current code does not carry LBA metadata through these transfers; its CD DMA log stamps SetLoc, which is not exact provenance. A single DMA3 may cross FIFO refills. The implementation must therefore tag the originating LBA and stream generation per sector/word, preserve those tags at the destination RAM addresses, and accumulate them as DMA0 feeds MDEC. Add a colour-only decode serial and explicit XA EOF/stop boundary. Capture must reject untagged/mixed/out-of-order input and leave normal runtime timing untouched when disabled.


## 2026-12-25 — External XA replacement and validation gate

AAC substitution now retains the active XA stream and its file/channel/coding identity while clearing incompatible ADPCM predictor history. A synthetic controller-level fixture exercises the real `cdrom.c` path and asserts the replacement yields 4704 stereo PCM frames for a matching XA audio sector. Its test target is registered idempotently by the FMV patch installer after a unique existing runtime CMake anchor, avoiding an overlapping `runtime/CMakeLists.txt` hunk in the external patch. The Linux CTest regex and duplicate link/artifact steps were also corrected. Latest head for CI is `851e6f7a2dc133a67fcfdc8c8c076b0fe6987b75`; both jobs must finish before declaring it verified.

This does not close automatic FMVHD003 recording, the full Windows EsVb relink, or in-game MP4/AAC verification.


## 2026-12-25 — XA cadence and colour-only MDEC serial: CI green

At feature branch code head `cda38bc588e9a3a44a8d1b993725bf72e5c4dc3d`, both required workflows passed: Linux run `51787715305` (pinned patch application, full runtime configuration, regression build, CTest 9/9, standalone `psx-runtime` link) and Windows run `51787715366` (UCRT64 Media Foundation provider compile/link).

The AAC replacement branch now retains the active XA stream and its file/channel/coding identity while clearing only incompatible predictor history. A controller-level fixture verifies matching provider selection, 4704 stereo PCM frames per XA sector, and retained stream state.

The FMV presenter now consumes a separate colour-only MDEC serial. The existing generic decode serial remains unchanged for other logic. The MDEC regression confirms luma-only 4/8-bit texture decodes do not advance this serial, while a valid 24-bit colour decode advances it once.

**Next P0:** exact source provenance for automatic `FMVHD003` indexing. Add per-sector LBA and stream-generation metadata to the CD ring/FIFO, tag each CD DMA3 destination RAM word, look up those tags while DMA0 feeds MDEC, and attach input provenance to each completed colour decode. Include CPU/non-CD write invalidation, wraparound, source-profile handling, seeks/rewind and XA EOF/stop. Ambiguous or incomplete provenance must abort capture. Then implement the opt-in index writer and validate against real game streams.

CI success does not equal product validation: full Windows EsVb executable relink, in-game MP4/AAC playback, real A/V sync, and pause/skip/end behavior remain open. Keep PR #6 draft; preserve `main` and the accepted `64_POOLFIX` baseline.


## 2026-12-25 — Automatic index provenance: CD FIFO layer added (CI pending)

Added host-only sidecar metadata to the CD ring and BFRD FIFO: exact source LBA and stream generation move with each sector buffer. Added an optional tagged CD DMA read API, including source-FIFO payload-end handling. Save-state ABI remains untouched; restore invalidates the tags. Regression coverage was added to `cdrom_sector_fifo_test` for delayed delivery, mid-drain refill, and conservative invalidation after restore. The workflow now builds/runs this existing test target.

This is only the CD FIFO→DMA-word stage. Next propagate tags into DMA3 destination RAM, invalidate on every later CPU/other write, then aggregate exact tagged input consumed by DMA0 into each colour MDEC decode. No automatic `FMVHD003` writing until provenance is complete. Fresh CI for this change is pending.


## 2026-12-25 — CD provenance CI checkpoint and next stage

Commit `7ff5d3f3e21b6ce9190e0daeb277231b3124fdc3` is verified green on Linux (`51791208459`) and Windows (`51791208433`). Linux successfully applied the exact pinned patches, built and ran production-linked regressions including CD FIFO, XA cadence, MDEC colour serial and FMV presenter tests, and linked `psx-runtime`. Windows compiled and linked the Media Foundation H.264/AAC provider.

The CD FIFO layer now returns the exact source LBA and stream generation alongside every DMA word, with payload-end and snapshot-restore invalidation. This is **not yet full automatic index capture**. Next, carry those tags into DMA3 destination RAM, invalidate them through all regular and raw RAM write paths, then pass tags into MDEC DMA0 and aggregate only the halfwords consumed by each colour decode. Keep capture opt-in and keep existing fast DMA/MDEC paths unchanged when disabled. No FMVHD003 writer until provenance passes these checks and has real-stream coverage.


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


**Current P0:** the opt-in `FMVHD003` native-scanout recorder now defers stream close until the final colour decode reaches scanout and the DMA/MDEC pipeline drains. SetLoc/Stop/Seek retain the old stream start and MDEC generation for late final frames. Linux run [51840063289](https://github.com/metastigma-translations/EsVb/actions/runs/51840063289) and Windows run [51840063354](https://github.com/metastigma-translations/EsVb/actions/runs/51840063354) both PASS on checkpoint `9bf8ecca6f2ba8d736722d92f53ba4960d5b14b0`. Next: audit old-generation CD FIFO/ring and staged RAM payloads before final index commit; then capture the three real streams, compare tables to scanout, rebuild the full Windows EsVb product, and validate in-game MP4/AAC sync and lifecycle. No real-stream or gameplay pass is claimed. See the latest integration checkpoint.


## 2026-12-25 — Recorder timeline-restore refinement

The opt-in FMVHD003 writer is implemented in the feature patch. A follow-up lifecycle fix aborts capture and drops pending XA EOF whenever the frontend increments the movie execution epoch due to savestate load or rollback. This avoids reusing an EOF observed before the restore when the CD stream generation is unchanged. Current patch checkpoint `c74eeed077d6ad5c1121efd438ff329f9820ce84`. Windows run `51836544391` and Linux run `51836544353` are both **PASS**. Linux passed patch-applicator tests, exact patch application, complete runtime configure, regression build/CTest and standalone runtime link; Windows passed patch reapplication and Media Foundation provider compile/link. The preceding recorder checkpoint passed runs `51836068739` / `51836068888`, but those do not validate the new restore hook. Next: full Windows EsVb product relink and real-stream index/gameplay validation.


## 2026-12-25 — Deferred final MDEC scanout is CI green

Code checkpoint `9bf8ecca6f2ba8d736722d92f53ba4960d5b14b0`. Linux workflow [51840063289](https://github.com/metastigma-translations/EsVb/actions/runs/51840063289) and Windows workflow [51840063354](https://github.com/metastigma-translations/EsVb/actions/runs/51840063354) both PASS. The writer now retains the old SetLoc/generation across late MDEC scanout and commits only after final captured serial matches the colour-decode serial and DMA0/1/3 + MDEC output drain. Ordinary playback avoids these debug probes unless `PSX_FMV_HD_CAPTURE_DIR` is set. Next hardening: detect old-generation CD FIFO/ring payloads and RAM-staged source words that can remain while DMA channels are idle. Real-stream capture, full product relink and in-game playback/A/V sync remain open.


## P0 update — 2026-12-25: patch application gate passed; build gates remain open

At code checkpoint `a70b4d8ae9419bbd5890be0c8991cbda79a5e8a7` on draft PR #6, the external FMV runtime patch now applies on both Linux and Windows against PSXRecomp pin `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`. Linux patch-applicator tests passed 20/20. The CD DMA diff uses a compact previously successful accessor hunk plus a separate generation-pending helper insertion.

**Remaining P0 sequence:**
1. Finish Linux complete runtime configure, production-linked regression targets, CTest and standalone link.
2. Finish Windows UCRT64 and Media Foundation provider compile/link.
3. Run the three real FMV streams; verify SetLoc generation handoff, final old-stream FIFO/RAM drain, scanout/decode serial agreement, DMA0/DMA1/DMA3 + MDEC idle, and final FMVHD003 write.
4. Only after all above pass, update status to complete and consider PR readiness. Keep PR #6 draft and leave `main` / accepted `64_POOLFIX` unchanged until then.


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

## 2026-12-26 — source-verified STELLA A/V close boundary (implementation added; CI pending)

- Re-read original STELLA.XA raw sectors around all three MDEC sequences. The full A/V intervals are 55409–69208, 69209–83008, and 83009–88848, not only the MDEC-only extents. Exact MDEC/audio sector totals and complete colour-frame counts are recorded in the source manifest.
- None of the physical sectors in those full ranges carries XA submode EOF bit 0x80; the original streams cannot be closed by waiting only for XA EOF.
- The external-FMV patch close notification now carries the old SetLoc start LBA and last physical sector read. No-EOF finalization is allowed only for one of the three exact source-derived A/V start/end pairs and requires the complete 1,380 / 1,380 / 584 colour-frame count to reach scanout.
- Unit coverage was added for all three complete stream descriptors and a partial-stop rejection. The new patch application and cross-platform CI results are pending.
- This is not a gameplay capture result: actual runtime SetLoc values, final read LBAs, all three generated FMVHD003 files, and MP4/AAC replacement playback remain to be verified in the Windows game.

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

## 2026-12-26 — repeated SetLoc retry generation fix (CI pending)

- Static tracing of Resource-2 `0x8006C244` proves it can reissue the same SetLoc at `0x8006C408` while asynchronous readiness is polled. The EXE wrapper at `0x8003E14C` also retries the lower-level command up to three times when submission returns zero.
- The previous PR patch treated every SetLoc as a new FMV generation and closed the prior capture, which could split one movie during those retries.
- New rule: identical absolute SetLoc target preserves the current stream generation; a changed target closes/advances; Stop closes and advances explicitly; SeekL/SeekP continue to close/advance; Pause preserves logical stream identity.
- Added CD FIFO controller regression for same-target retry, new target, Stop, and same target after Stop. Patch-applicator and cross-platform CI for this change are pending.