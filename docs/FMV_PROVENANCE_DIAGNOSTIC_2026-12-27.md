# FMV provenance diagnostic — 2026-12-27

## Status

**Confirmed:** PR #6 contains a complete intended provenance chain from CD sector delivery through DMA3 RAM writes and DMA0 MDEC input. The supplied runtime trace proves the GPU receives no valid MDEC source interval for the affected frame. The SetLoc stream identity and generation do match.

**Not yet confirmed:** the exact point where the real game's LBA metadata is lost. The current trace reports only the final invalid MDEC source; it does not report the intermediate DMA3/RAM/DMA0 tag state.

**Constraint:** do not run a full Windows product rebuild while diagnosing this. Do not change the SetLoc table/range checks or weaken the GPU source-validity gate.

## Fresh runtime evidence

The affected 55409 and 69209 packs are found and their MP4 video decoders are prepared by Media Foundation. The GPU rejection is:

```text
mask=0x84
source_valid=0
source_stream=55408
timeline_stream=55408
source_gen=43
timeline_gen=43
source_serial=0
timeline_serial=0
source_lba=-1..-1
```

The rejection bits are `0x04` (invalid MDEC source) and `0x80` (source LBA cannot map to an MP4 frame). Stream identity and generation agree, so this is not a SetLoc mismatch. The current record does not identify whether the LBA was absent at CD DMA3, not marked in RAM, consumed from a different RAM address by DMA0, or rejected while MDEC aggregates its input.

The AAC short-read and missing `fmv_hd/83009/movie.mp4` are independent issues; they do not explain this video provenance rejection.

## Code path inspected in PR #6

Inspected PR head: `eb6d2cb2b396082fa4ee8a2f232772e11e6e70d0`.

1. `runtime/src/cdrom.c` records LBA/generation alongside delivered sector-ring entries. The BFRD data FIFO copies the corresponding tag, and `cdrom_dma_read_with_source()` returns it with the 32-bit word.
2. The CD DMA path in `runtime/src/dma.c` calls `cdrom_dma_read_with_source()`, writes the word with `psx_write_word()`, then calls `psx_fmv_provenance_mark_cdrom_word()` for that RAM address. The tag is written after the normal RAM-write invalidation hook, so that hook alone does not explain an immediate loss.
3. The MDEC DMA0 path reads each RAM word, calls `psx_fmv_provenance_take_word()`, and passes the result to `mdec_dma_write_word_with_source()`. The fast contiguous path is disabled while provenance capture is enabled, so the intended DMA0 path is per-word.
4. `runtime/src/mdec.c` stores the word's source tag on both input halfwords. `mdec_publish_color_source()` rejects the entire decode if allocation failed, the decode is not an input-end colour decode, the first halfword is untagged, any later halfword is untagged, generations differ, or LBA decreases. Only then are first/last LBA and generation published to the GPU.

This confirms the intended call chain in the patch; it does not prove that the real game uses the expected addresses and transfer path at runtime.

## Existing regression coverage and gap

- `test_cdrom_sector_fifo` validates LBA/generation returned by the CD FIFO and invalidation on snapshot restore.
- `test_mdec_mono_packing` injects already-formed source tags directly into MDEC and checks aggregation/rejection.
- There is **no end-to-end regression test** that exercises CD DMA3 → RAM provenance mark → DMA0 provenance take → MDEC source publication. Existing green tests therefore do not cover the failing boundary in the real execution path.

## Next implementation step

Add bounded `PSX_FMV_HD_TRACE` diagnostics at each boundary, scoped to the active FMV stream/generation:

- CD DMA3: returned `source_lba`/`source_generation`, destination RAM address, and whether the source is valid.
- RAM provenance: successful/invalid mark counts and physical word index.
- DMA0: RAM address, whether `take_word` found a tag, and returned LBA/generation.
- MDEC: first invalid halfword index, count of invalid tags, first/last valid LBA, mixed-generation/decreasing-LBA reason, allocation-failure state, consumed halfwords, and decode stop reason.

Use those diagnostics to fix the specific missing propagation or copy path. Then add a production-linked regression that reproduces the same sector-tag → RAM → MDEC sequence. Keep all existing fail-closed GPU checks. Do not change SetLoc ranges, frame mapping, or add a bypass.

## Separate follow-ups

- AAC: investigate the Media Foundation audio stream duration and PCM frame-count expectation independently; keep native XA fallback until corrected.
- Third pack: provide/check `fmv_hd/83009/movie.mp4` independently.


## Additional confirmed conditional bypass in the pinned source-DMA implementation

Inspection of the pinned PSXRecomp source at `b55dd44151ba76cc5c2d8ba8ee32cec34e527300` found a second route around the PR's normal DMA hooks. These are **conditional code-path defects**, not yet proven active in the user's failing run.

### Source CD model

`runtime/src/dma_source_bus.inc::dsm_reset()` enables `cd_source_model` whenever `PSX_CD_DMA_MODEL` is non-empty; the supported value is `octoshock-2.2.2` and it also requires `PSX_INPUT_ROUTE_FILE`.

When this model owns channel 3, `dsm_device_word()` performs:

```c
uint32_t word = cdrom_dma_read_padded();
psx_write_word(ra, word);
```

It does not call `cdrom_dma_read_with_source()` and does not call `psx_fmv_provenance_mark_cdrom_word()`. The normal provenance-aware channel-3 loop in `runtime/src/dma.c` is guarded by `!cd_source_model`, so it is bypassed.

### Source MDEC model

`runtime/src/mdec_source_profile.inc::mdec_source_profile_init()` enables the alternate MDEC when `PSX_MDEC_SOURCE_MODEL` is non-empty. Accepted values in this pinned revision are `octoshock-2.3`, `nymashock-1.29.0`, `nymashock-1.32.1`, `octoshock-2.4.2`, and `octoshock-2.6.2`.

When this model owns channel 0, `dma_source_bus.inc::dsm_device_word()` feeds MDEC with `mdec_dma_write_word(psx_read_word(ra))`, not the provenance-aware API. Independently, the FMV patch's `mdec_dma_write_word_with_source()` explicitly delegates to `mdec_dma_write_word()` and returns when `source_mdec_enabled` is true. Therefore the alternate source-MDEC implementation does not publish the new per-halfword provenance.

### Runtime-environment status

The EsVb `START_ESVB.bat`, `CAPTURE_FMV_INDEXES.bat`, and `TRACE_FMV_PLAYBACK.bat` do not set or clear either variable. With their `setlocal` scopes they still inherit values from the parent PowerShell/CMD environment. Thus source-CD or source-MDEC can silently bypass the new FMV provenance chain if either variable was left set by a prior profiling session.

The current GPU trace does not print these model selections, and the uploaded build transcript does not contain their values. **It is not yet established whether either alternate model was active during the failing run.**

### Required discrimination before changing code

Record these values from the exact process-launch shell before launching the game:

```powershell
"PSX_CD_DMA_MODEL=$env:PSX_CD_DMA_MODEL"
"PSX_MDEC_SOURCE_MODEL=$env:PSX_MDEC_SOURCE_MODEL"
"PSX_INPUT_ROUTE_FILE=$env:PSX_INPUT_ROUTE_FILE"
```

Interpretation:
- Non-empty `PSX_CD_DMA_MODEL` means the present DMA3 provenance mark is bypassed.
- Non-empty `PSX_MDEC_SOURCE_MODEL` means the present DMA0/MDEC provenance consumer is bypassed.
- If both are empty, this conditional bypass is excluded and diagnosis must continue on the ordinary CD FIFO → DMA3 → RAM → DMA0 → MDEC path.

Do not globally clear or change these variables as a workaround; first record their exact values for the failing launch. Do not weaken the GPU gate. No build or runtime test was run during this source inspection.


## Confirmed provenance break in the original Resource-2 MIPS path — 2026-12-27

This is the first source-level explanation that directly accounts for the runtime's missing MDEC source tags. The evidence comes from the original Japanese PS-X EXE plus Resource-2 extracted from the verified original EPICA.BIN, not from assumptions about PSXRecomp internals.

### Buffer layout and DMA3 destination

Resource-2 init at `0x8006C244` creates a DECENV object and allocates these named buffers (the names are present as NUL-terminated strings in the original overlay):

| DECENV offset | Buffer | Size |
|---:|---|---:|
| `+0x0C` | `STRRBUF` | `0x10000` bytes |
| `+0x10` | `VLCBUF0` | `0x14000` bytes |
| `+0x14` | `VLCBUF1` | `0x14000` bytes |
| `+0x18` | ping-pong selector | 4 bytes |
| `+0x1C` | `IMGBUF0` | `0x2D00` bytes |
| `+0x20` | `IMGBUF1` | `0x2D00` bytes |

The queue initialiser at Resource-2 `0x8006C36C` passes `STRRBUF` and a slot count of `0x20` to EXE `0x8003DBF0`. That function records the base at global `0x800684A8` and the count (32) at `0x800684AC`.

The 64-KiB STRRBUF is laid out as:
- 32 queue records × 32 bytes = `0x400` bytes at the start;
- 32 payload slots × 2016 bytes = `0xFC00` bytes after the records;
- total `0x10000` bytes.

EXE `0x80041290` returns the metadata record at `STRRBUF + slot*32` and the payload pointer at:

```text
STRRBUF + (32*32) + slot*2016
= STRRBUF + 0x400 + slot*2016
```

The DMA3 destination calculation at EXE `0x80041A4C–0x80041A98` independently computes the same payload address and stores it in global `0x800684A4`. The normal path at `0x80041B60–0x80041B80` starts channel 3 with BCR `0x1F8` (504 words = 2016 bytes). The alternate prebuffer path copies 504 words into that same STRRBUF payload slot. Thus the raw per-sector payload block that the Resource-2 VLC routine receives is in STRRBUF, not in either VLCBUF.

### CPU VLC transform destroys the provenance chain

Resource-2 routine `0x8006CA10` calls `0x8006CA84` to obtain the next STRRBUF payload pointer. On success it toggles the selector at DECENV `+0x18`, chooses the corresponding output pointer from DECENV `+0x10` / `+0x14`, and calls:

```text
0x8006CA48: JAL 0x800703B4
$a0 = raw payload pointer in STRRBUF
$a1 = selected output pointer (VLCBUF0 or VLCBUF1)
```

The selector makes the output **ping-pong** between VLCBUF0 and VLCBUF1. This is why both buffers need provenance handling; it is not a fixed VLCBUF0-only destination.

`0x800703B4` is an actual VLC bitstream transformation, not a byte copy. It reads the compressed STRRBUF payload using loads from `$a0`, then emits a new MDEC command and expanded run/level halfwords through ordinary guest `SW`/`SH` stores to `$a1`. Examples in the original function include:
- `SW $9, 0($5)` at `0x80070458` (new MDEC command);
- `SH` output stores at `0x80070548`, `0x80070588`, `0x80070630`, `0x80070650`, `0x80070670`, and `0x80070680`;
- `0x800706BC` fills the output tail with `0xFE00` halfwords up to the calculated packet boundary.

The boundary is computed from the low 16 bits of the generated command: `destination + 4 + word_count*4`. The transformed command and its VLC payload therefore live in the selected VLCBUF, separate from the source bytes in STRRBUF.

### DMA0 consumes the untagged transformed buffer

The later Resource-2 MDEC path at `0x8006C518` reads the current selector at DECENV `+0x18`, loads the same selected VLCBUF0/VLCBUF1 pointer, and calls `0x8006FE58`.

`0x8006FE58` updates the command flags and calls `0x800700A4`. The latter:
- sets DMA0 MADR to `selected_VLCBUF + 4`, skipping the command word;
- derives DMA0 BCR from the command's low-16-bit word count (`count >> 5` blocks of 32 words);
- writes the command word to MDEC DATA;
- starts DMA0 with CHCR `0x01000201`.

The ordinary FMV patch correctly tags DMA3-written STRRBUF words. However, the game then transforms those bytes into VLCBUF0/VLCBUF1 using normal CPU stores. The FMV patch's RAM-write hooks invalidate provenance on those CPU stores, and the original game has no FMV provenance propagation operation after the transform. DMA0 consequently calls `psx_fmv_provenance_take_word()` on the selected VLCBUF data range, where no valid tags exist. MDEC sees untagged halfwords and `mdec_publish_color_source()` rejects the source.

**This explains the observed `source_valid=0` and `source_lba=-1..-1` without any SetLoc or generation mismatch.** The CD DMA3 provenance can be correct and still disappear before the MDEC DMA0 input.

### Correct implementation point

The needed propagation boundary is immediately after a successful `0x800703B4` transform and before the subsequent DMA0 consumes the selected VLCBUF:

1. Read the source LBA/generation from the STRRBUF payload pointer supplied in `$a0`. Fail closed unless the source payload's relevant words consistently belong to one LBA and generation.
2. Read the generated command word at `$a1`; derive the exact DMA0 word count from the command/BCR rule. Verify the count is 32-word aligned (or use the exact BCR-truncated count), and check the destination range is inside the selected VLCBUF.
3. Mark the **selected** VLCBUF data range beginning at `$a1+4` with that source LBA/generation. The active buffer alternates between VLCBUF0 and VLCBUF1, so use the actual `$a1` pointer rather than hard-coding a buffer.
4. Let the existing DMA0 `take_word()` and MDEC halfword aggregation run unchanged. Keep all GPU LBA, generation, serial and frame-range checks fail-closed.

Do not simply tag the whole VLCBUF allocation: use only the words DMA0 will actually consume, and invalidate stale metadata outside that range as needed. Do not copy one sector's tag across the entire MDEC frame; successive transformed sector packets may contribute successive LBA intervals to one MDEC decode.

### Evidence boundary

The static original-code path, buffer names, allocations, ping-pong selection, transform stores, and DMA0 address/count derivation are confirmed. The next implementation step is to add a narrowly scoped post-transform provenance hook and a production-linked regression that covers STRRBUF tag → VLCBUF output tag → DMA0 take → MDEC published source. The live runtime trace has not yet been rerun with this correction. No runtime source was changed and no build was run.


## Refined original EXE prebuffer path and Source-MDEC serial clue — 2026-12-27

### Corrected STRRBUF prebuffer-copy path

The first notes above used the wrong global when describing the prebuffer source. The correct values, checked against the original executable disassembly, are:

- `0x80068498` is the optional prebuffer base pointer tested at EXE `0x80041B0C`. It is cleared during setup at `0x80041140`; a non-zero value selects the prebuffer-copy path.
- `0x80068468` is **not** the prebuffer pointer. At `0x80041810–0x8004182C`, the game reads the 16-bit field at offset `+8` of the current queue/header record and stores that scalar at `0x80068468`; other logic compares/clears this value. Earlier references identifying `0x80068468` as a buffer base are superseded and incorrect.
- In the payload copy branch (`0x80041B18–0x80041B58`), the game sets:
  - destination `$a0 = [0x800684A4]` (the current STRRBUF payload slot);
  - source `$a1 = [0x80068498] + [0x80068488]*0x800 + 0x20`;
  - count `$a2 = 0x1F8` words = 504 words = 2016 bytes.
  It calls `0x80041C8C`, a simple word-copy loop (`lw 0($a1)`, `sw 0($a0)`, increment both pointers by four, repeat count times).
- The prebuffer slot stride is `0x800` bytes: the preceding call at `0x80041594` copies 8 words (32 bytes) from `base + slot*0x800` into the queue metadata/header destination; the payload copy begins at `+0x20` and is exactly 2016 bytes. Thus each source slot is a 2048-byte sector image split into a 32-byte header and 2016-byte payload.
- If the optional prebuffer is active, provenance must survive the 504-word `0x80041C8C` copy from the prebuffer payload into STRRBUF. The normal direct-DMA path (when `0x80068498 == 0`) instead writes directly into STRRBUF through DMA3. The code review has not yet established who populates the optional prebuffer base or whether it was active in the user's run; this is a conditional additional break, not required to explain the later VLCBUF loss.

### Why the observed zero serial is a separate high-value clue

The code wiring is direct:

- PR #6 changes the final argument to `gl_renderer_present()` from the old generic `mdec_get_decode_count()` to `mdec_get_color_decode_count()`.
- `gl_renderer_present()` copies that argument directly into `FmvHdTimeline.decode_serial`.
- At depth24 scanout, the PR builds `FmvHdCaptureSource.decode_serial` from the same `mdec_get_color_decode_count()` value. The GPU rejection trace's `source_serial` and `timeline_serial` therefore report this exact colour-decode counter.
- The PR increments `g_mdec_color_decode_count` only inside the normal `execute_decode()` path in `runtime/src/mdec.c`.
- When `PSX_MDEC_SOURCE_MODEL` activates the alternate source-MDEC backend, `mdec_init()` returns after source-profile initialisation, MDEC writes/DMA are routed to `source_mdec_write()`, and the patched `execute_decode()` is bypassed. The FMV wrapper also explicitly delegates `mdec_dma_write_word_with_source()` to untagged `mdec_dma_write_word()` and returns in this mode. This alternate path consequently does not provide the new provenance or increment the new colour-decode serial.

Therefore `source_serial=0 timeline_serial=0` on an actual depth24 frame is a strong indicator that the alternate Source-MDEC path is active (or, less likely, that no normal colour decode has occurred yet). It is not standalone proof of the environment variable. The exact process-launch values of `PSX_MDEC_SOURCE_MODEL`, `PSX_CD_DMA_MODEL`, and `PSX_INPUT_ROUTE_FILE` still need to be recorded.

### Complete set of provenance-preserving boundaries now identified

For the standard MDEC path, a correct implementation needs to account for every actual copy/transform that lies on this path:

1. Direct CD DMA3 → STRRBUF, already tagged by the current PR patch.
2. Optional prebuffer payload → STRRBUF via `0x80041C8C` with count 504; copy source tags word-for-word if the prebuffer source is tagged.
3. STRRBUF → selected VLCBUF0/VLCBUF1 via the guest VLC transformation `0x800703B4`; propagate each sector's single LBA/generation to the exact generated MDEC input-word span, after validating all relevant raw source words.
4. Selected VLCBUF+4 → DMA0 → MDEC, which can then use the existing halfword tag aggregation unchanged.

The 8-word (`0x20`-byte) prebuffer header copy at `0x80041594` is metadata, not the 2016-byte MDEC payload copy. Do not blanket-tag the whole 0x800-byte sector slot or the whole VLCBUF allocation.

### Recommended next discrimination

Before changing runtime code, capture the inherited environment from the same launch shell:

```powershell
"PSX_CD_DMA_MODEL=$env:PSX_CD_DMA_MODEL"
"PSX_MDEC_SOURCE_MODEL=$env:PSX_MDEC_SOURCE_MODEL"
"PSX_INPUT_ROUTE_FILE=$env:PSX_INPUT_ROUTE_FILE"
```

- If `PSX_MDEC_SOURCE_MODEL` is non-empty, the zero serial and discarded MDEC source tags have a direct explanation. Integrating provenance requires extending that backend, not merely marking VLCBUF memory.
- If `PSX_CD_DMA_MODEL` is non-empty, its alternate channel-3 route also bypasses CD LBA tagging.
- If both are empty, the standard path's proven missing handoffs are the optional prebuffer copy (only if `0x80068498` is active) and the VLC transform.

No runtime source changes, builds, or tests were made during this inspection.


## Exact launch environment supplied by the user — 2026-12-27

The PowerShell process used for the failing EsVb run reported:

```text
PSX_INPUT_ROUTE_FILE=
PSX_MDEC_SOURCE_MODEL=
PSX_CD_DMA_MODEL=
```

This excludes both conditional source-model bypasses for that exact launch:
- The alternate Source-MDEC implementation was not enabled through `PSX_MDEC_SOURCE_MODEL`.
- The alternate Source-CD DMA3 implementation was not enabled through `PSX_CD_DMA_MODEL`; the empty route-file value is consistent with that.
- The zero/zero decode-serial trace is therefore **not explained by either of those environment switches**. Keep it as a separate unresolved observation; do not keep attributing it to Source-MDEC. It may indicate that no ordinary colour decode had incremented the serial at the sampled present, or that the tested executable predates the colour-serial change. The new VLC trace below should establish which stage is reached.

## Stock prebuffer branch is not activated by the verified game image

A complete textual search of the verified original executable disassembly (`slps_full.disasm.txt`) and Resource-2 overlay disassembly found:
- The global pointer at `0x80068498` is explicitly cleared to zero at EXE `0x80041140`.
- Other EXE sites only read it to choose the optional prebuffer branch.
- No non-zero store to `0x80068498` was found in the original EXE or Resource-2 overlay.

Therefore the alternate 504-word prebuffer copy at `0x80041C8C` is present in the code but is not activated by the stock executable/Resource-2 path examined here. It does not need a provenance-copy hook for the current unmodified game. A future mod that writes a non-zero value to `0x80068498` would change this conclusion and must also copy provenance from its prebuffer source.

## Implemented VLC provenance handoff — commit a4ced4f44d54c48efded47a71342b24cde2e950a

The EsVb external-FMV provider now registers a package-gated, residency-guarded function override at guest address `0x800703B4` (Resource-2 VLC transform). The four guard words match the verified overlay bytes:

```text
3C088007 250809E8 3C068007 24C61218
```

The wrapper uses the already-supported PSXRecomp `func_override_call_original()` contract, so the original MIPS function executes once and retains its real guest-cycle accounting. After it returns, the wrapper:

1. Saves the actual `$a0` STRRBUF source and `$a1` destination before calling the original. It only tracks the normal 2016-byte source range and a full 0x14000-byte VLCBUF allocation that resolve inside live guest RAM and do not overlap.
2. Calls `psx_fmv_provenance_take_word()` for all 504 STRRBUF source words. All tags must be valid and agree on exactly one nonnegative LBA and nonzero generation. It consumes all 504 entries even after a mismatch, so raw STRRBUF staging tags do not keep a finished generation alive.
3. Reads the generated MDEC command from the selected destination after the original transform. It accepts only opcode 1 (MDEC DECODE), derives the channel-0 DMA word count from the exact game rule in `0x800700A4`: `(command & 0xFFFF) >> 5` blocks × 32 words.
4. Validates the exact output range against the 0x14000-byte buffer and live guest RAM, then marks only `$a1 + 4` through the final DMA0 word with that sector's LBA/generation. The actual `$a1` pointer selects VLCBUF0 or VLCBUF1; neither is hard-coded.
5. Returns handled after the original body. If tracking is disabled, any source word is missing/mixed, the range is invalid, or the output command is not a valid bounded decode packet, it does not manufacture tags; normal native MDEC playback remains the fallback.

Registration is under `esvb.external-fmv:stella-vlc` with `FO_CREDIT_SELF`, and indexless source capture is enabled only after both an indexless pack and successful hook registration are present.

**Verification status:** code and guard values have been checked against the pinned PSXRecomp API and original Resource-2 disassembly. No C++ build, Windows package build, or live game/FM V runtime test has yet been run. The next runtime check must show the VLC hook being called, nonzero marked-word counts, DMA0 consuming those VLCBUF tags, and MDEC publishing a valid colour source. Preserve the existing GPU LBA/generation/serial/frame-range gates.

## VLC wrapper STR-header/BCR correction (2026-12-27)

The live failure was caused by an incorrect assumption in the post-transform wrapper, not by the CD DMA3 source tags or the MDEC halfword aggregation:

- The wrapper previously treated the first dword at VLCBUF as an MDEC command and required `(word >> 29) == 1`.
- The original Resource-2 path at `0x8006FEBC` actually reads the first **halfword** of VLCBUF with `LHU`; it passes this STR-header halfword to `0x800700A4` as its DMA count input.
- `0x800700A4` builds DMA0 BCR with block size 32 words and block count `dma_count_halfword >> 5`; DMA0 MADR is `VLCBUF + 4`.
- The first VLCBUF dword is the STR magic/header `0x80010160`, not an MDEC DECODE opcode. Therefore the former opcode test rejected valid source packets before output provenance could be marked.
- Corrected wrapper derives `dma_words = (str_header_low16 >> 5) * 32` (the original hardware uses the low 16-bit value directly), checks it against the VLCBUF allocation, and marks exactly that many words starting at `destination + 4`. It still requires a uniform nonzero LBA/generation across all 504 STRRBUF source words and remains fail-closed on missing/mixed tags or invalid bounds.
- The Windows host regression now models the authentic STR header `0x80010160` and verifies the 352-word DMA0 range for both ping-pong VLCBUF destinations, including the first word beyond the DMA boundary and invalid/zero counts.

Fix commits:
- `419f87d` — derive VLC output provenance span from the actual STR header/BCR rule.
- `e900f0f`, `4cc8be2` — align the Windows regression fixture with the original STR header and exact 352-word transfer range.

**Not yet proven:** the correction has not yet been validated in a rebuilt, live Windows game session. Green host/CI checks can prove callback logic and compilation, but not that the live game reaches the guest hook. The next live trace must show the callback hit and a valid colour-MDEC source LBA range. MP4 files contain no audio by design in this test, so keep native XA audio; do not modify AAC handling.


### Bounded live-hook diagnostics

With `PSX_FMV_HD_TRACE=1`, the runtime now logs successful registration at `0x800703B4` and at most the first 32 hook calls. Each call reports the guest source/destination pointers and whether it:
- rejected an invalid STRRBUF span;
- rejected source provenance (tagged/missing/mixed word counts, LBA and generation);
- rejected the STR-derived DMA0 count or payload bounds; or
- propagated a validated range, including the STR header, DMA count halfword, LBA and generation.

This distinguishes "registered but never invoked" from a guest callback that runs and cannot validate the source. It is intentionally bounded to avoid flooding the user's runtime log.

## TRACE_FMV_PLAYBACK.bat CMD parser fix (2026-12-27)

The previous BAT printed `Epica_Stella_(Japan).cue` inside a parenthesized `IF` block. CMD treated the unquoted closing parenthesis in the `echo` text as the end of that block, then stopped at `.cue.` with `Непредвиденное появление: .cue.`.

The corrected BAT removes that prompt and defaults directly to `%~dp0Epica_Stella_(Japan).cue`, i.e. the CUE beside the BAT and `EsVb.exe`. An explicit first command-line argument remains available as an override. The script uses labels rather than parenthesized error blocks, checks the adjacent executable, retains CRLF line endings, and writes the trace to `fmv_hd\\fmv_runtime_trace.log`.

Fix commit: `39b9b07`.


## Corrected VLC output command model — 2026-12-27

The user's live trace contains successful post-transform packets such as:

```text
header=38002C60 count=11360 words=11360
header=38002C80 count=11392 words=11392
```

These values are generated MDEC DECODE commands at the start of VLCBUF, not the original STR header. The earlier 352-word fixture modeled `0x80010160`, which is not the observed post-`0x800703B4` VLCBUF output. That fixture could pass while validating the wrong command interpretation.

The runtime wrapper now reads the generated VLCBUF dword, requires opcode 1 (`MDEC DECODE`), derives DMA0 BCR words from its low 16-bit count using the game's `count >> 5` × 32-word rule, and tags only the payload at VLCBUF + 4. The Windows host regression now exercises the observed `0x38002C60` / 11,360-word and `0x38002C80` / 11,392-word packets on the two ping-pong buffers, plus invalid opcode, zero count, overflow, missing/mixed provenance and capture-disabled cases.

This corrects the command-format assumption and fixture. It does **not** prove that DMA0 consumes the tags or that MDEC publishes a valid colour source. The live trace supplied so far ends after VLC propagation; it contains no post-propagation DMA0/MDEC success record. Do not claim external frame selection until a new runtime trace reports it.


## DMA0/MDEC boundary instrumentation — 2026-12-27

### Confirmed MDEC command semantics in the pinned implementation

At PSXRecomp pin `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`, `mdec.c::begin_command()` sets `expected_halfwords = (command & 0xFFFF) * 2` for `MDEC_CMD_DECODE`. Therefore the live VLC packets imply:

| VLCBUF command | DMA0 words from the game's BCR rule | MDEC expected halfwords |
|---|---:|---:|
| `0x38002C60` | 11,360 | 22,720 |
| `0x38002C80` | 11,392 | 22,784 |

The BCR-derived DMA0 payload length and MDEC's expected halfword count are consistent: two halfwords per 32-bit DMA word. The pinned `execute_decode()` then parses the collected `mdec.input_count` halfwords and records `decode_input_pos`, `decode_input_end`, `decode_stop_reason`, and `decode_macroblocks`. This is a source-level consistency check, not proof that the live DMA0 path reaches the MDEC FIFO.

### New bounded live trace

The package-gated VLC wrapper now queries the production MDEC debug API at each of its first 32 capture calls. It logs two points after the original VLC transform:

- `stage=before-current-dma0`: the 504 STRRBUF source tags for this packet have been consumed, but the current VLCBUF output range has not yet been marked. `pending_tag_words` therefore counts any prior still-tagged RAM words for the same generation.
- `stage=after-current-mark`: the current BCR-sized VLCBUF payload has been tagged. The pending count should increase by exactly the logged `new_words`, plus any tags already pending from earlier packets.

Both lines also report all-decode and colour-decode serials, last MDEC command, expected/input halfwords, busy state, decoder stop reason/position/end, macroblock count, and the last published source interval. The pending count is global to the RAM sidecar for that generation, not restricted to VLCBUF; interpret it as a pipeline-wide outstanding-tag count, not a per-buffer count.

Interpretation for the next live trace:

1. If pending tags remain after the previous packet and do not drain before the next VLC call, the break is between VLCBUF marking and DMA0 consumption (or the DMA0 path never runs).
2. If pending tags drain but colour serial remains zero, inspect whether the DMA0 request reached MDEC and whether a decode command was actually accepted.
3. If colour serial advances but `source_valid=0`, use stop reason, input position/end, macroblock count, and published source fields to distinguish incomplete colour decode from tag aggregation rejection.
4. If the range is valid, retain the existing GPU source-LBA/generation/serial checks and continue to external-frame selection.

The Windows compile harness now supplies stubs for the MDEC debug calls. No SetLoc table, LBA range, DMA count rule, MDEC decode behavior, XA path, or GPU fail-closed check was changed by this instrumentation.

**Status:** source changes are committed on `feature/external-fmv-mp4`; Linux/runtime and Windows compile CI are still being checked. The trace requires a rebuilt Windows product to produce live evidence. Do not describe the provenance path as fixed until MDEC publishes a valid colour source and GPU selects an external frame.


### Trace cost bound

The full-RAM `psx_fmv_provenance_count_words()` scan is now sampled only on hook calls 1 and 2. Later bounded MDEC snapshots omit the global count (`pending_sampled=0`) to avoid repeated 2 MiB sidecar scans on the sector hot path. The count remains a pipeline-wide value, not a VLCBUF-only count.

## Live SetLoc and terminal MDEC alignment findings — 2026-12-27

The latest Windows runtime trace resolves two remaining false-rejection boundaries.

### SetLoc identity

The trace reports:

```text
timeline_lba=55409
folder=.../55409
expected_setloc=55408
source_range=55409..69208
```

At the pinned PSXRecomp revision `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`, `cdrom_get_stream_start_lba()` returns `s_setloc_lba` directly. The renderer passes that return value into the FMV timeline. Therefore the observed `timeline_lba=55409` is the guest's actual SetLoc target, not a separately adjusted source LBA. The earlier comment that this game always SetLocs one sector before the first A/V extent was too narrow for the live path.

The built-in STELLA mapper now accepts both the exact stream start (`55409`, `69209`, `83009`) and the preceding-sector value (`55408`, `69208`, `83008`), normalizing either recognized value to the same built-in stream start. This is an exact three-value mapping, not a relaxed range check. The GPU regression uses the exact SetLoc values observed in the live game and retains explicit tests for the pre-roll values.

The mismatch messages for `69209` and `83009` while the first stream is active are expected because those are different packs. The mismatch for `55409` was the actual first-stream rejection.

### Complete MDEC frame with trailing FE00 alignment

The live trace repeatedly reports:

```text
stop_reason=2 decode_pos=22720 decode_end=22720 macroblocks=247
```

The pinned MDEC enum defines `2` as `MDEC_STOP_CR`. In `decode_rle_block()`, a terminal `0xFE00` alignment word is consumed and treated as “not another block”. When this happens after the full 247 macroblocks of the 304x208 STELLA frame, the decoder has consumed the entire input but leaves the stop reason as CR rather than INPUT_END. The old provenance publisher accepted only INPUT_END and therefore discarded a fully decoded frame.

The provenance publisher now accepts either:
- normal INPUT_END with `decode_input_pos == decode_input_end`; or
- terminal CR with the same full-input condition and exactly 247 decoded macroblocks.

All source-tag validity, monotonic-LBA, generation, and exact-consumed-halfword checks remain in place. Partial frames and CR stops before the end of input remain rejected.

A production MDEC regression feeds 1,482 data words representing six RLE blocks for each of 247 macroblocks, followed by one `0xFE00FE00` alignment word. It asserts that the decoder reports 247 macroblocks, consumes the full input with stop reason 2, and still publishes the valid source range.

### Implementation and verification boundary

Commit `afbdcb1a3eb09070a0ee14bdd13cd00c90005caa` updates `patches/upstream/psxrecomp-external-fmv.patch` with both corrections, direct-SetLoc regression cases, and the terminal-alignment MDEC regression.

**Not yet verified:** the updated patch has not yet been applied by CI to a fresh pinned submodule checkout, rebuilt into a Windows `EsVb.exe`, or tested in a new live game session. The next live trace must show the `55409` pack passing the SetLoc filter, repeated `source_valid=1` MDEC publications for 247-macroblock frames, and finally a GPU line selecting an external MP4 frame. Keep the existing source-LBA, generation, serial, and frame-range gates fail-closed.

