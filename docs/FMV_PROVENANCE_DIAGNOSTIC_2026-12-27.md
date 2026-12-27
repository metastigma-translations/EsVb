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
