# Research handoff — 2026-12-08

## Mandatory research workflow — immediate save, automatic continuation

**This is the project's operating rule. Do not wait for the end of an analysis block or session to save a discovery. Git is the durable working memory; chat context is not.**

1. **Resume from Git first.** Before analysis, read `docs/HANDOFF.md` and `docs/RESEARCH_STATUS.md`, inspect the relevant manifest/source document, verify the current `main` HEAD, and continue from the recorded next action. Do not repeat completed work.
2. **Save the first confirmed fact immediately.** As soon as the analysis establishes the first independently verifiable fact — an address, caller/callee edge, data format, field meaning, table entry, branch condition, write, or a disproved hypothesis — stop expanding the investigation temporarily and write that evidence to the relevant canonical technical document. Update `docs/RESEARCH_STATUS.md` and `docs/HANDOFF.md` with the checkpoint, status, remaining uncertainty, and next concrete action. Do not wait to assemble a larger “coherent unit”; do not accumulate multiple findings in chat, scratch notes, or memory.
3. **Commit and verify every checkpoint.** Commit the documentation as soon as it is written. A finding is not saved until GitHub returns the commit SHA and a fresh read confirms that `main` points to that commit. Record the SHA and next action in the handoff.
4. **A commit is not a stopping point. Continue automatically.** Immediately after verifying the commit, resume analysis at the next concrete unresolved step. Do not pause for approval, ask “shall I continue?”, wait for the user to say “ok”, or treat a successful commit as the end of the task. Repeat the loop: analyze → first confirmed fact → document → commit → verify → continue.
5. **Stop only for a real reason:** a specific question that requires the user's decision or missing information; a genuine technical blocker such as unavailable input, access, or tooling; or the user's explicit instruction to stop/pause. Record all already-confirmed facts before asking. State the exact blocker and ask only the one necessary question. Do not manufacture a question or stop merely because a commit completed.
6. **Keep evidence levels explicit.** Distinguish **Confirmed**, **Inferred**, and **Open**. For confirmed results, include exact addresses, caller/callee relationships, arguments, offsets, bytes, source locations, and the evidence path. Never promote a guess into a confirmed fact; preserve negative results and corrected/retracted claims.
7. **Maintain a durable handoff.** Every checkpoint records what was inspected, what was proved or falsified, what remains open, the verified commit SHA, and the next executable analysis action. On interruption, resume from that checkpoint rather than restarting.
8. **Report work, not intentions.** Progress messages must state concrete findings and the documentation/commit that contains them. Avoid generic “continuing” narration or claims that work is saved before GitHub verification.
9. **Track progress honestly.** Keep the documented completion percentage and its denominator/method current. Do not confuse reverse-engineering/documentation progress with implementation or playability.

**Required loop: analyze → save the first confirmed fact → commit → verify `main` → continue analysis immediately. Stop only for a real user decision/blocker or an explicit stop instruction.**

## Current baseline

Continue from `docs/RESEARCH_STATUS.md`. The complete Library archive contains a PS-X EXE, a main resource container, system configuration, and the CD-XA sidecar. The sidecar is present and its container/sector inventory is documented below. Public documentation must remain neutral: do not identify the original title, publisher, disc serial, or media basename. Original disc/firmware assets remain outside Git.

## Optional consolidated audio-container fallback

The user suggested a fallback in which the extracted audio assets may be packaged into one media file and selected by switching audio tracks.

- Acceptable as an optional packaging strategy: one MP4 container with multiple AAC audio tracks, selected by a game-facing logical audio ID.
- The manifest must map each original XA/VAB/game audio event to `{container path, audio track ID, start/end time, loop flag, gain/pan, concurrency group}`. Keep the event IDs and control semantics independent from the container's track numbering.
- This is suitable when the audio items are mutually exclusive alternatives (for example, different vocal versions or alternate title/bonus tracks).
- Do not assume one selected-track API can play several tracks simultaneously. When BGM, voice, and SFX must overlap or be independently stopped/looped/mixed, use separate decoders/files or an explicit multi-stem mixer. A single container can still be used only if the chosen playback backend can open and mix the required tracks independently.
- OGG should not be assumed to provide equally portable alternate-track selection across all target backends. Prefer MP4/AAC for a tested multitrack fallback; retain standalone OGG files where appropriate.
- This is a fallback packaging option, not a requirement to combine every sound. Keep a separate-file/stem layout as the more flexible default until event concurrency and target decoder API are confirmed.

## Native-port media restoration requirements

The user explicitly rejects carrying forward original PS1 media defects by merely wrapping/transcoding them into modern containers, and rejects one-click ESRGAN-style enlargement.

- Final audio/video assets must use modern formats (minimum target: MP4 with H.264 video + AAC audio, and/or OGG audio; identify Vorbis vs Opus rather than assuming from `.ogg`). Original XA/MDEC/VAB/STR payloads are research evidence, not required runtime codecs.
- Retain a lossless restoration master for each video/audio asset. Generate final runtime files from that master rather than from repeated lossy transcodes.
- Video work is reconstruction/restoration, not direct upscale: inspect and restore frames individually where needed; repair blocking/compression defects, reconstruct degraded/missing detail and preserve cadence/transitions where supported by source evidence, then assemble the restored sequence. Do not use ESRGAN/one-button super-resolution as the final pipeline.
- Prerendered textures/backgrounds should be rebuilt or reconstructed from the best source material and frame/render evidence, not indiscriminately enlarged. 3D models should be regenerated/rebuilt from source geometry, animations, and reference renders wherever possible, rather than approximated by enlarging screenshots or baked frames.
- Keep separate mappings: original resource/XA range/voice/movie IDs → source sequence → restoration master → runtime asset path. Preserve game-facing event IDs, order, timing, loops, pauses, skips, audio mix/sync and transitions independently from replacement filenames.

## Port media compatibility target

The user has specified the target for the eventual native port: audio and video assets will not remain in PlayStation-specific media formats. The minimum target includes **MP4 with H.264 video and AAC audio**, plus **OGG audio assets**.

- Treat the PS-X EXE as the source of game-facing media semantics: resource/event IDs, lookup-table indices, play/stop/pause calls, bank/voice selection, loop boundaries, channel selection, timing and transition behaviour.
- The port must map those semantics to external modern media assets. It is not required to reproduce XA-ADPCM, VAB/VAG, STR/MDEC, or other PlayStation-specific decoding simply to play the replacement media.
- Do not infer the codec from an `.ogg` extension: OGG is a container; record whether each target file is Vorbis or Opus when the asset manifest is defined.
- Keep source-binary identifiers separate from replacement filenames. The future manifest should map original resource IDs / voice or sequence indices / call sites to replacement paths and retain any confirmed loop, gain, pan, channel, and stop/pause semantics.
- Reverse-engineer the original format only far enough to identify those mappings and timing/control rules. Do not spend the port effort implementing an XA or VAB decoder unless a separate, explicit requirement appears.

## CD-XA sidecar: container and sector evidence

- The complete archive found in the Library contains a fourth file: a CD-XA media sidecar of 189,338,396 bytes. It is not missing from this archive.
- The sidecar is a 44-byte RIFF/CDXA wrapper followed by a data chunk of 189,338,352 bytes, exactly 80,501 × 2,352-byte sectors.
- All 80,501 sectors have Mode 2 headers, the expected 12-byte sync pattern, and matching duplicated 4-byte subheaders.
- Audio sectors use submode 0x64 (real-time, Form 2, audio) and coding byte 0x01. The coding bits identify stereo, 37.8 kHz, 4-bit XA ADPCM. Sixteen terminal sectors use submode 0xE4 (the same audio flags plus EOF).
- Audio subheaders use file number 1 and channel numbers 0–7. Regular audio-sector counts by channel: 0=2,085; 1=6,287; 2=4,082; 3=3,774; 4=3,541; 5=3,339; 6=603; 7=714.
- A separate set of 29,260 sectors uses submode 0x48 (real-time Form 1 data) on file 1/channel 1. Another 26,799 sectors have zero submode/coding bytes; their role is not yet established. One final sector has EOF submode 0x80.
- Startup routine 0x8001464C resolves the main resource container, loads resource ID 4 into the table at 0x80065B08, then resolves the XA sidecar and stores its base sector address at 0x80066428.
- Helpers 0x80015578 and 0x800155A4 combine entries from the 0x80065B08 table with base 0x80066428; one returns the calculated sector address and the other converts it to a CD position. This ties the table to the sidecar's sector address space.
- The sector inventory and coding byte are confirmed from the supplied bytes. The exact runtime consumer, audio-sector scheduling, treatment of the data sectors, and full playback path remain open.

References: PSX Wiki, CD-ROM disc format (subheader/submode/coding information): https://psx.wiki/hardware/cd-rom/disc-format/ ; psx-spx, CD-ROM format and XA ADPCM layout: https://psx-spx.consoledev.net/dev/ps1/cdr/cdromformat/ ; Microsoft CD-ROM XA RIFF header definition: https://github.com/microsoft/Windows-driver-samples/blob/main/filesys/cdfs/cddata.c
### Resource ID 4: XA extent index and stream setup

- Resource ID 4 is the 0x920-byte payload at main-container offset 0x82800. Startup loads it to 0x80065B08 through 0x8001479C. Unlike the font resources, the 0x1479C path copies raw bytes into the destination; this table is not passed through the LZSS glyph-resource decoder.
- The payload is 292 records of 8 bytes each. Records 0–6 contain nonzero lengths; record 7 is a terminal entry with start 0x13A76 and length 0; records 8–291 are all zero.
- Each active record stores a relative sector start and sector length. The seven ranges are contiguous and partition the entire 80,501-sector CDXA data chunk. Helper 0x80015578 returns sidecar base LBA + relative start - 1; helper 0x800155E8 returns the record's length.

| Entry | Relative start | Length (sectors) | Zero-based data-sector interval |
|---:|---:|---:|---:|
| 0 | 0x000001 | 3,120 (0xC30) | [0, 3,120) |
| 1 | 0x000C31 | 1,904 (0x770) | [3,120, 5,024) |
| 2 | 0x0013A1 | 27,672 (0x6C18) | [5,024, 32,696) |
| 3 | 0x007FB9 | 13,800 (0x35E8) | [32,696, 46,496) |
| 4 | 0x00B5A1 | 13,800 (0x35E8) | [46,496, 60,296) |
| 5 | 0x00EB89 | 5,840 (0x16D0) | [60,296, 66,136) |
| 6 | 0x010259 | 14,365 (0x381D) | [66,136, 80,501) |
| 7 | 0x013A76 | 0 | terminal |

- Per-range subheader distribution, counted directly from the XA bytes:
  - Entry 0: 1,683 audio sectors (submode 0x64), 5 audio EOF sectors (0xE4), and 1,432 zero-submode sectors; audio channels 0–4.
  - Entry 1: 401 audio sectors, 3 audio EOF sectors, and 1,500 zero-submode sectors; audio channels 0–2.
  - Entry 2: 18,161 audio sectors, 8 audio EOF sectors, and 9,503 zero-submode sectors; audio channels 0–7.
  - Entries 3 and 4: each 1,725 audio sectors and 12,075 Form 1 data sectors (submode 0x48).
  - Entry 5: 730 audio sectors and 5,110 Form 1 data sectors.
  - Entry 6: 14,364 zero-submode sectors and one non-audio EOF sector (submode 0x80).
- 0x8001433C uses an entry index to compute a bounded sector interval from this table; 0x80014438 accepts an already-computed start and length. Both set the common stream globals, call 0x80047384 and 0x80014598(0x70), store two caller-provided metadata values, and register callback 0x80013F88 through 0x80012F1C if the stream callback is not already active.
- 0x80013F88 polls the result of 0x8003DE74, dispatches a 0x1B-state machine using the current state at 0x80063AE4, and updates/validates the current sector position against the configured end. This establishes the asynchronous sector-range read/control path. It does not by itself identify the final audio decoder or prove which caller is responsible for audio output.
- The XA service dispatches two registered per-stream callbacks from 0x8003EA1C/0x8003EC9C through global function-pointer slots 0x8006195C and 0x80061960. Startup routine 0x8003DC20 installs callback 0x8003DCA4 into the first slot and 0x8003DCCC into the second via setters 0x8003DEB4 and 0x8003DEC8.
- These callbacks are BIOS event-delivery wrappers, not audio decoders: 0x8003DCA4 invokes BIOS vector 0xB0 with function number 0x07 (B(07), DeliverEvent), class 0xF0000003 and spec 0x20; 0x8003DCCC invokes the same function/class with spec 0x40. The third wrapper at 0x8003DCF4 also delivers spec 0x40 through a separate registration path.
- 0x8003EA1C obtains the current sector/subheader state through 0x8003E4C0 and calls the registered event wrappers according to the returned status bits, passing the current file/channel byte and the corresponding XA buffer address. The wrappers ignore those payload arguments and deliver the two BIOS events.
- This proves that the XA sector service raises separate kernel events for two classes of sector-ready condition. It does not yet identify the event waiters or prove that either event performs XA ADPCM decoding/playback.
- Reference for the BIOS call number: PSX Wiki, BIOS B Functions: https://psx.wiki/system/bios/b-functions/ ; psx-spx, BIOS Function Summary (B(07h) = DeliverEvent): https://psx-spx.consoledev.net/ps1/kernelbios/.
- Direct-call search found 0x80014438 called at 0x80021338; 0x8001433C had no direct JAL call site in the executable. Do not infer its caller from proximity or from the callback table.

### Confirmed `CdSync` / `CdReady` API identity and sector-ready consumer

- `0x8003DE74` is a thin wrapper around `0x8003EA1C`; `0x8003DE94` is a thin wrapper around `0x8003EC9C`.
- The functions identify themselves through diagnostic labels: `0x8003EA1C` sets the current operation name to `CD_sync` (string VA `0x80012494`); `0x8003EC9C` sets it to `CD_ready` (string VA `0x8001249C`). Their argument and return handling matches PsyQ `CdSync(mode, result)` and `CdReady(mode, result)` respectively.
- `0x8003DCA4` and `0x8003DCCC` are the low-level BIOS event-delivery callbacks used by the CD subsystem: they call BIOS B(07) `DeliverEvent` for class `0xF0000003`, specs `0x20` and `0x40`. The corresponding callback slots are at `0x8006195C` and `0x80061960`; setters/getters are `0x8003DEB4` and `0x8003DEC8`. The callback slots are not audio decoder functions.
- PsyQ's Run-Time Library Reference defines `CdReady(mode, result)` as a sector-buffer readiness query following `CdRead2` / `CdControl(CdlReadS or CdlReadN)`: mode 0 blocks until the sector buffer becomes ready or errors; mode 1 returns the current status immediately. The optional result pointer addresses an 8-byte status/result buffer. `CdSync` similarly waits for or polls command completion. The manual explicitly says ready data must be copied out with `CdGetSector()` before the one-sector buffer is overwritten.

#### Call-site evidence

- `0x80013F88` calls `CdSync(1, sp+0x18)`, then dispatches the returned status through its 27-entry state table. This is a nonblocking CD-command status poll inside the sector-range service state machine, not a sector decoder.
- `0x80014BBC` and `0x80014C34` also call `CdSync(1, sp+0x10)`. They branch on returned statuses and update the service state at `0x800664DC` (including states 6, 8, and 1); the exact higher-level meanings of those states remain open.
- `0x80014854` and `0x800149B4` call `CdReady(0, NULL)` and test for return value 1. On the ready path, the caller transfers three words from the CD sector buffer into a small staging area through `0x8003E2B8` (which invokes the hardware transfer routine `0x8003F950`), then `0x8003E440` converts the three packed-BCD minute/second/frame bytes to a sector-position value. The first call site is the raw indexed-resource loader; the second is in the compressed-resource path.
- `0x80040E90` installs callback `0x80040F14` into the `CdReady` callback slot `0x80061960` through setter `0x8003DEC8`. The registered wrapper at `0x80040F14` calls `0x80041370`.
- `0x80041370` performs `CdReady(1, sp+0x30)`, reads the returned status/result bytes, and then updates a sector-ring/buffer structure. Its ready-path copies are routed through `0x80041C8C` (a word-copy helper) or `0x80041CB8` (a second hardware/buffer transfer routine). This is the first confirmed application callback that runs on the `CdReady` path and consumes per-sector state.
- Inside `0x80041370`, the transfer branch calls `0x80041CB8` with `$a0=3`. The helper forms the DMA register block from `0x1F801080 + channel*0x10`, reads/writes that channel's CHCR, and waits for the busy bit to clear. With channel 3, this is the CD-ROM DMA register block at `0x1F8010B0` (MADR/BCR/CHCR): the per-sector callback therefore has a confirmed CD-ROM-to-RAM DMA branch.
- Within `0x80041370`, the CD DMA helper `0x80041CB8` is invoked with channel `$a0=3` and a user-data block count `$a3=0x1F8` (504 32-bit words = 2,016 bytes). The callback therefore transfers the 2,016-byte sector payload into the stream data ring with CD-ROM DMA channel 3.
- The same callback keeps a separate header-record ring: it computes the header slot as `header_base + (slot_index << 5)` (32-byte stride), and the word-copy helper `0x80041C8C` copies eight words (32 bytes) into that header record. Other CD DMA calls in the function use `$a3=8` for an eight-word/32-byte block.
- This instruction-level split explains the `StGetNext` API outputs: a 32-byte header record and a 2,016-byte data block. It is the generic Form-1 sector stream path, not evidence that 2,016 bytes of XA Form-2 audio are being passed to the ADPCM decoder.
- `0x80041C8C` is a separate word-copy helper; it copies `$a2` words from `$a1` to `$a0`. Do not describe this helper as the DMA transfer itself.
- Hardware reference: psx-spx, [DMA Channels](https://psx-spx.consoledev.net/dev/ps1/system/dmachannels/) identifies DMA channel 3 / `0x1F8010Bxh` as CD-ROM-to-RAM and channel 4 / `0x1F8010Cxh` as SPU.
- The exact ring-buffer record format, channel/subheader routing, the mapping from the seven resource-ID-4 extents to this callback, and any subsequent XA ADPCM decode/SPU submission are still open. Do not equate `CdReady` or `0x80041370` with the XA decoder.

References: PsyQ Run-Time Library Reference, `CdReady` and `CdReadyCallback` definitions: https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=705 and https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=706 ; PsyQ Run-Time Library Overview, sector-buffer status and `CdGetSector` timing: https://psx.arthus.net/sdk/Psy-Q/DOCS/LibOver47.pdf#page=185 ; PSX Wiki, [CD/Streaming Library](https://psx.wiki/sdk/psy-q/libcd/).


### Static-reference status of the 57-entry range reader

- `0x800212D0` is the only direct caller currently found for `0x80014438`; the call is at `0x80021338`.
- The base PS-X EXE alone has no direct caller for `0x800212D0`; this base-only result is superseded by direct MIPS `JAL` sites in fixed-base raw overlay resources 1 and 3, documented in the later resource-overlay checkpoints and `docs/XA_SELECTOR_MANIFEST.md`. The overlay calls establish game-code references, although their script/event meaning must still be traced.
- `0x800212D0` accepts an index in `$a0`, rejects indices `>=57`, and preserves `$a1` as `$a3` for the range-reader call. It calls `0x80015578(0)` to obtain the sidecar base sector address, reads two halfwords from a 57-entry table at `0x8005ABD0` (4-byte stride), and reads one byte from a parallel 57-byte table at `0x8005AB94`.
- Its exact argument construction at `0x80021310–0x8002133C` is: `$a0 = base + ((u16(table[i].start)-1)*8)`; `$a1 = (u16(table[i].length)*8)-0x20`; `$a2 = table2[i]`; `$a3 = original second argument`. These are the observed arithmetic/data-flow operations only; the units and field meanings of the 57-entry tables remain open.
- `0x80014438` stores `$a0` as the range start, `$a0+$a1` as the end, `$a2` at `0x80063AE8`, and `$a3` at `0x80063AF0`; it resets the range state, initializes the CD service, and registers `0x80013F88` if the service is not already active.
- The only direct code call to `0x80014438` found is the `0x800212D0` call above. The table base addresses are only read in that helper in the current static disassembly; no initializer/writer for those table bases has yet been identified.
- Consequently, the 57-entry table is **not** proven to map the seven resource-ID-4 extents, and the 57-entry range helper is **not** proven to feed `StGetNext` or the XA Form-2 audio path. Those connections remain open.

### Identified PsyQ CD/Streaming ring-buffer API

The functions around `0x80040F14` are a match for the PsyQ `libcd` streaming ring-buffer API, not an XA ADPCM decoder.

- `0x8003DBF0` is the `StSetRing`-shaped entry: it stores `$a0` as the ring base at `0x800684A8`, `$a1` as the ring size in sectors at `0x800684AC`, then calls the ring reset routine `0x80040F40`.
- `0x80040F40` resets the ring indices/counters and clears the per-sector header state words via `0x80041250`.
- `0x80041110` matches `StSetStream(mode, start_frame, end_frame, func1, func2)`: it forwards the first three arguments to `0x80041350`, stores `func1` at `0x8006A8F8`, stores `func2` at `0x8006A8FC`, and resets stream/frame counters.
- `0x80041290` matches `StGetNext(addr, header)`: it tests the next header slot, changes the slot state from ready (`2`) to locked (`4`), writes the user-data pointer to the first output and the 32-byte sector-header pointer to the second output, and returns `0` on success / `1` when no frame is ready.
- `0x800411A0` matches `StFreeRing(base)`: it derives the released data-sector index from the supplied user-data pointer using the 2016-byte user-data stride, verifies that the corresponding header is locked, and releases the associated header slots. The return convention is `0` for successful release and `1` for an invalid/unlocked region.
- The ring has two logically separate circular regions: one 32-byte header record per sector and one 2016-byte user-data block per sector. The header records have 32-byte stride (`index << 5`); the user-data ring uses stride `0x7E0` (2016 bytes). `0x80041290` outputs both pointers, and `0x800411A0` reconstructs the slot index from the data pointer.
- `0x80040F14` is the registered `CdReadyCallback` wrapper and calls `0x80041370`. `0x80041370` is the streaming CD-ready/interrupt handler: it polls `CdReady(1, result)`, maintains the sector-header records, and transfers the sector user-data region through DMA channel 3. Its body is consistent with the role of PsyQ's internal `StCdInterrupt`, but that private function-name identity is a high-confidence behavioral match rather than a symbol directly present in this executable.
- `0x80041020` is the per-frame notification path used by the `func1` callback slot; `0x80041888` is a separate completion callback path associated with `func2`. Their callback payload semantics still need to be traced before assigning exact source-level prototypes.

#### Why this is not yet the XA audio decoder

- PsyQ's Run-Time Library Reference defines `StSetRing` as a ring for Form-1 CD-ROM sectors and describes 2048 bytes per sector. The corresponding documented ring layout is 8 words (32 bytes) of sector header plus 504 words (2016 bytes) of user data.
- The reference defines `StGetNext` as returning the user-data start and sector-header start for a complete frame; the returned region remains locked until `StFreeRing` is called. The executable's two output pointers, state transition `2 → 4`, 32-byte header stride, 2016-byte data stride, and release-by-user-data-pointer all match that documented contract.
- Therefore the newly identified ring is the generic PsyQ Form-1 streaming path (commonly used for sector/frame streaming). It must not be presented as the XA ADPCM audio path. The XA sidecar has audio Form-2 sectors as well as Form-1 data sectors; which of the seven extents are actually fed to this ring remains unproven.
- The exact caller(s) of the ring setup APIs and the downstream consumer of the returned user-data/header pointers are still to be identified. No XA decoder or SPU transfer has yet been connected to these returned pointers.

References: PsyQ Run-Time Library Reference, `StFreeRing` (10-47), `StGetNext` (10-49), `StSetRing` (10-56), `StSetStream` (10-57): https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=715 ; https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=717 ; https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=724 ; https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=725 . Run-Time Library Overview, ring layout and Form-1-only limitation: https://psx.arthus.net/sdk/Psy-Q/DOCS/Devrefs/Libovr.pdf#page=195 and #page=196.


### Active audio-subsystem initialization: 4×4 record grid

- `0x80013B58` has two direct callers in the executable: `0x80012B84` and `0x80012D18`. Both call it with `$a0=2`, `$a1=4`, `$a2=4` (the third argument is supplied in the JAL delay slot). These are active startup/reinitialization paths, not merely an unreferenced library helper.
- `0x80013B58` first calls `0x800449F4` with `$a0=$a2` (4 in these two callers), then sign-extends `$a1/$a2` and computes allocation size as `$a1 * ($a2 * 0xB0)`. With the observed parameters this is `4 * (4 * 176) = 2,816` bytes. It allocates this block through `0x80013418`, saves the returned base at `0x80063AC8`, and calls `0x80047C04(base, 4, 4)`.
- `0x80047C04` stores the group count/stride at `0x8006B248` and `0x8006B24A`, builds a pointer table at `0x8006A9C8`, and writes one group pointer per outer index. The group pointer formula is `base + outer_index * stride * 0xB0`; with stride 4, the four pointers reference blocks at offsets `0x000`, `0x2C0`, `0x580`, and `0x840`.
- For each group pointer, `0x80047C04` iterates `stride` records at 0xB0-byte intervals. The observed calls therefore initialize 16 records total (4 groups × 4 records). Each record receives initialization writes to fields including `+0x98`, `+0x9C`, `+0xA0`, `+0xA4`, `+0xA8`, `+0xAC`, byte fields `+0x22/+0x23`, halfwords `+0x48/+0x4A/+0x4C/+0x4E`, and defaults `0x7F` at `+0x58/+0x5A/+0x5C/+0x5E`.
- The same initializer constructs a bit mask in global `0x8006A9C0` for the configured group count and later reads the group pointers from `0x8006A9C8`. This is a fixed grouped-record pool managed by the sound/SPU subsystem; the exact public meaning of the two dimensions (count vs. stride/group width) is not inferred beyond the observed values.
- After `0x80047C04`, `0x80013B58` calls `0x80047E24(5)`, `0x80047F74(0x80013B18)`, `0x80047444(0x7F)`, `0x800492D4(1)`, and `0x800493E4()`. The first three configure supporting sound state; `0x800492D4(1)` enters the SPU transfer-control routine `0x8004F264` through its direct wrapper. The exact relationship between these 16 records and the ten SPU RAM destination regions in `0x80063658` is still open.
- A separate routine `0x8004F744` consumes a pointer to a record and writes halfwords from offsets `+0x04..+0x3E` into the SPU hardware register block beginning at `0x1F801DC0` (SPU voice register region). `0x8004F264` calls it with a stack-built record before its optional upload path. This confirms that the transfer controller also applies SPU voice-register state, but it does not identify the source of the `0x80063258` DMA staging bytes.
- Boundary: the grouped audio/SPU initialization is active and calls the voice/transfer control layer. No direct data-flow edge from the XA `CdReady` Form-1 ring, resource ID 4, or `STELLA.XA` Form-2 sectors to the 176-byte records or to staging source `0x80063258` has been established.

### SPU data-transfer caller chain (separate from CD-XA sector streaming)

- `0x8004F264` is a directly referenced SPU transfer/setup routine. Direct callers include `0x80049228`, `0x800492B8`, `0x8004934C`, and `0x800493A8`; these entry points are themselves called by multiple higher-level paths (`0x80013BE4`, `0x80013D30`, `0x80013D80`, `0x8002117C`, `0x80021234`, `0x80045598`, `0x800464F0`, `0x80046524`, `0x80046550`, `0x80046580`, and `0x800465B0`).
- `0x8004F264` allocates `100 * count` bytes for its transfer records (`count * 25 * 4`, confirmed from its shift/add sequence); the exact semantic name of this count and record layout is still open.
- At `0x8004F6C0`, `0x8004F264` conditionally calls `0x8004FC44` with the current transfer index loaded from global `0x8006318C`.
- `0x8004FC44` accepts an index, requires it to be less than 10, loads a buffer pointer from `0x80063658 + index*4`, validates the address/length against the allocator region via `0x8004F1D4`, and transfers the block in chunks of at most `0x400` bytes. Each chunk uses operation codes 2, 1, and 3 through `0x8004E028`; the source pointer advances by `0x400` between full chunks.
- `0x8004E028` is an SPU register/transfer helper. It accesses the hardware register block through pointer `0x800631E8`; halfword offsets `+0x1A6` and `+0x1AA` map to SPU transfer address `TSA` at physical `0x1F801DA6` and SPU control `SPUCNT` at `0x1F801DAA`. This confirms that `0x8004FC44` is an SPU RAM/data-transfer path.
- The saved event descriptor at `0x80063170` is opened inline in `0x8004D9EC` with BIOS `OpenEvent` class `0xF0000009`, spec `0x20`, mode `0x2000`, callback null. The observed caller chain is `0x80013B58` → `0x800449F4` → `0x80044A04` → `0x8004D8E4` → `0x8004D904` → `0x8004D944` → `0x8004D9EC`. The direct callers of `0x80013B58` have not yet been exhaustively resolved.
- The per-chunk stub at `0x8004FDE4` sets BIOS B-function number `0x0A` in the `jr $t2` delay slot; this is `WaitEvent`, not `CloseEvent`. `0x8004FC44` calls it with the descriptor at `0x80063170` on the chunk path, so the transfer loop waits on the previously opened SPU interrupt event.
- Boundary: the SPU transfer path is active and has direct code callers, but no direct caller/data-flow edge has yet connected `0x8004FC44`, `0x80063658`, or `0x8004E028` to the CD-XA `CdReady`/sector-ring path or to any of the seven resource-ID-4 ranges. It is not yet established as XA ADPCM playback.





#### Secondary indirect-command dispatcher checked; no proven route to the upload flag

- `0x80046684` is a command-byte dispatcher. It branches on command byte `$a2` and, for selected command IDs, loads a handler pointer from mutable global slots in `0x8007A940–0x8007A968`, then invokes it with `jalr` at `0x8004685C` or `0x8004687C`.
- The observed command-to-slot mapping is: `0x07 → 0x8007A940`, `0x0A → 0x8007A944`, `0x0B → 0x8007A948`, `0x40 → 0x8007A950`, `0x5B → 0x8007A964`, `0x62 → 0x8007A954`, `0x63 → 0x8007A958`, `0x64 → 0x8007A95C`, `0x65 → 0x8007A960`, `0x79 → 0x8007A968`.
- A full static-reference scan found no direct `JAL` caller of `0x80046684`, no literal function-pointer value for `0x80046684`/`0x800464E4`/`0x800492D4` in the PS-X EXE, and no store/initializer referencing the ten handler slots at their absolute addresses in the disassembly. Runtime registration through a computed pointer or external data is not ruled out, but no concrete registration has been found.
- Therefore this command dispatcher is only a possible dynamic dispatch mechanism; there is no evidence that any of its handler slots contain `0x800464E4` or that it can reach `0x800492D4` with a negative argument. Do not use it to overturn the direct-call reachability audit without identifying the slot writer and actual stored target.

#### Reachability audit for the optional SPU upload branch (`0x100` flag)

- `0x8004F264` only calls `0x8004FC44` when stack flag `sp+0x58` is nonzero at `0x8004F6B0–0x8004F6C0`. At entry, that stack flag is set to 1 only when input record halfword/dword field `+4` has bit `0x100` set; the routine then clears that bit from the copied index. This is the guard for the optional SPU RAM upload branch.
- The only observed code writer of the shared control record's field `+4` is `0x800492D4` at `0x8004932C`. It tests the sign of its `$a0`; for a negative input it sets an auxiliary flag, negates the index, and stores `(index | 0x100)` at `record+4`. For a nonnegative input it stores only the index.
- Exhaustive direct-call search of the PS-X EXE found exactly two `JAL 0x800492D4` sites: `0x80013BE4`, whose delay slot supplies `$a0=+1`; and `0x800464F0`, whose preceding instruction loads `$a0` with `lbu 0x48($sp)` (therefore zero-extended, 0–255). Both observed direct call paths supply nonnegative values and cannot set bit `0x100` through the sign-test branch.
- `0x800464F0` itself has no direct `JAL` caller in the executable. Its possible indirect reachability is not established. Static search did not identify a confirmed indirect registration pointing to it or to `0x800492D4`.
- Other direct wrappers `0x80049204`, `0x80049244`, and `0x80049384` call `0x8004F264` using the shared object at `0x8007B960`, but do not write field `+4`; they can preserve an existing value but do not set the upload flag themselves.
- Therefore the optional `0x8004FC44`/SPU-DMA upload path is **not demonstrated reachable from any currently confirmed direct caller**. This does not prove that the branch is dead: an indirect caller, an external callback, or a prior writer outside the statically identified paths has not been ruled out. In particular, do not claim that `0x80063258` is populated by the active startup path, and do not infer XA playback from the existence of the upload routine.

#### SPU range-descriptor pool behind `0x80063250`

- `0x80063250` is a pointer global, not the SPU sample staging buffer. Initialization is performed by `0x8004A694`, which calls `0x8004E694` with `$a0=0x20` (32 descriptor slots) and `$a1=0x80077620` (descriptor-array base).
- `0x8004E694` stores the descriptor-array pointer at `0x80063250`, the descriptor capacity 32 at `0x80063248`, and clears the active-count field at `0x8006324C`. It initializes the first 8-byte descriptor at `0x80077620`: word `+0 = 0x40001010`, word `+4 = (0x10000 << shift) - 0x1010`, with shift loaded from `0x80063210` (=3). The second word is therefore `0x7EFF0`, and the end address calculated from the low 28-bit base is `0x1010 + 0x7EFF0 = 0x80000`.
- The descriptor array is 32 entries × 8 bytes, as shown by the capacity parameter and the 8-byte iteration stride in the range manager. `0x8004F1D4` receives an SPU destination start in the allocator's 8-byte units, shifts it by the same factor 3, then scans descriptors from the pointer at `0x80063250`. It checks descriptor flag bits, masks the low 28-bit base, and tests whether the requested start and length fit within a descriptor interval.
- The initial descriptor word has bit `0x40000000` set. `0x8004F1D4` treats descriptor flags specially before comparing addresses; therefore the interval arithmetic is confirmed but its initial eligibility/reservation state must not be simplified to 'free range'. The range manager also has explicit flag/ordering operations in `0x8004EA94–0x8004ECBC`; exact meanings of the `0x40000000` and `0x80000000` states remain open.
- This distinguishes three independent objects: (1) `0x80063250` points to the 32-entry SPU range-descriptor pool; (2) `0x80063658` is the 10-entry SPU destination-unit table consumed by `0x8004FC44`; (3) `0x80063258` is the 0x400-byte fixed source/staging region used by SPU DMA channel 4. No producer for object (3) is identified yet.

#### SPU DMA channel 4, staging source, and ten destination regions

- The four hardware base pointers are initialized as literal values in the PS-X EXE data: `0x800631E8 = 0x1F801C00` (SPU register block), `0x800631EC = 0x1F8010C0` (DMA channel 4 MADR), `0x800631F0 = 0x1F8010C4` (DMA channel 4 BCR), and `0x800631F4 = 0x1F8010C8` (DMA channel 4 CHCR). This establishes that operation 3 in `0x8004E028` programs SPU DMA channel 4.
- Operation 3 receives the source pointer `0x80063258` from `0x8004FC44` and a chunk size no larger than `0x400`; the helper calculates the transfer block count in 64-byte units (rounding up), writes the source pointer to channel-4 MADR, writes the block count to BCR, and starts the transfer through CHCR. Thus `0x80063258` is the source/staging region used for the SPU DMA upload. Its producer/fill routine has not yet been identified.
- The static table at `0x80063658` contains ten 32-bit entries: `[0xFFFE, 0xFB28, 0xFC18, 0xF6F8, 0xF204, 0xEA44, 0xE128, 0xCFF8, 0xCFF8, 0xF880]`. It is not a table of RAM pointers: `0x8004FC44` reads each value as an SPU RAM address unit and shifts by the configured value `0x80063210 = 3`, i.e. converts the unit to bytes by multiplying by eight.
- For indices 1–9, `0x8004FC44` sets SPU transfer start to `entry[index] * 8` and the available transfer span to `(0x10000 - entry[index]) * 8`; each computed end is `0x80000`, the 512 KiB SPU RAM boundary. The derived start addresses are: index 1 `0x7D940`; 2 `0x7E0C0`; 3 `0x7B7C0`; 4 `0x79020`; 5 `0x75220`; 6 `0x70940`; 7 `0x67FC0`; 8 `0x67FC0`; 9 `0x7C400`.
- Index 0 is a special case and does not use the `0xFFFE` table entry as a normal start address. It sets start to `0x10 << 3 = 0x80` and span to `0xFFF0 << 3 = 0x7FF80`, again ending at `0x80000`.
- `0x8004F1D4` validates the scaled start/range against the region descriptors rooted at `0x80063250`; it is not a raw pointer check. Its exact descriptor semantics remain open.
- The physical gap between `0x80063258` and the table at `0x80063658` is exactly `0x400` bytes, consistent with the maximum DMA staging chunk. The DMA source use is confirmed; whether all `0x400` bytes are always populated before each transfer is not yet established.
- This SPU DMA route is still not tied to the CD-XA sector path: no data-flow edge has been found from `0x80041370`/the `CdReady` sector ring to the source region `0x80063258`, and the contents of the staging buffer have not been identified as XA ADPCM. Treat the SPU region table as confirmed SPU-RAM transfer metadata, not proof of XA playback.

### Separate SPU IRQ / RAM-transfer path

- `0x8004DA1C` opens class `0xF0000009`, spec `0x20`, mode `0x2000`, with no callback; the returned descriptor is stored at `0x80063170`. This is the SPU interrupt class.
- `0x8004FC44` uses the saved descriptor with BIOS B(0Ah) `WaitEvent` while transferring data in chunks no larger than `0x400` bytes. The call goes through stub `0x8004FDE4`: `addiu $t2,$zero,0xB0; jr $t2; addiu $t1,$zero,0x0A` (the delay-slot instruction supplies BIOS function number `0x0A`).
- The eight events opened by `0x80052BC0` are memory-card events: four `0xF4000001` specs (`0x0004`, `0x8000`, `0x0100`, `0x2000`) and four `0xF0000011` specs with the same values. Their handlers at `0x80052AE4`–`0x80052B70` set memory-card completion/error flags at `0x8007BD68`–`0x8007BD84`. They are unrelated to CD-XA sector-ready processing.
- Boundary: the SPU IRQ/RAM-transfer code is a separate path. No instruction-level link has yet connected it to the XA extent-ring consumer or established XA ADPCM decode output.


### `0x8003E4C0` is the CD-ROM hardware IRQ dispatcher, not an XA subheader parser

- The four global register pointers are literal initialized data in the executable: `0x80061C24 = 0x1F801800`, `0x80061C28 = 0x1F801801`, `0x80061C2C = 0x1F801802`, and `0x80061C30 = 0x1F801803`. These are the four byte-wide CD-ROM I/O registers, selected through the PS1 CD-ROM register bank.
- `0x8003E4C0` reads the interrupt cause from register `0x1F801803` and masks its low three bits. It waits until the cause value is stable across repeated reads before dispatching. Therefore the switch key at stack `sp+0x10` is the CD-ROM hardware interrupt cause, not the XA submode byte.
- When the controller status byte at `0x1F801800` has bit `0x20` set, the routine reads up to eight response bytes from the CD-ROM response FIFO at `0x1F801801` into the stack record at `sp+0x18`; it zero-fills any unread remainder. These bytes are command/interrupt response data, not the 4-byte duplicated XA sector subheader.
- It acknowledges/clears the interrupt by writing to the CD-ROM index/status registers (observed stores of `1` to `0x1F801800` and `7` to `0x1F801803` / `0x1F801802`) before dispatching the event.
- The five-entry jump table at VA `0x80012480` contains exact little-endian targets `[0x8003E868, 0x8003E81C, 0x8003E71C, 0x8003E8E8, 0x8003E968]`. The selection is `cause - 1`, accepting causes 1 through 5.

| CD-ROM cause | Handler target | PsyQ / hardware status |
|---:|---:|---|
| 1 | `0x8003E868` | `CdlDataReady` |
| 2 | `0x8003E81C` | `CdlComplete` |
| 3 | `0x8003E71C` | `CdlAcknowledge` |
| 4 | `0x8003E8E8` | `CdlDataEnd` |
| 5 | `0x8003E968` | `CdlDiskError` |

- This mapping matches the PsyQ normal subsystem status values and the PS1 CD-ROM interrupt-cause table: 1=DataReady, 2=Complete, 3=Acknowledge, 4=DataEnd, 5=DiskError. The binary independently confirms the switch order and branch code.
- The handlers update internal status bytes at `0x80061C3C` / `0x80061C3D`, copy the 8-byte response record to the appropriate internal response buffers (`0x800784B0`, `0x800784B8`, or `0x800784C0`), and return an internal dispatch code to the callers.
- The function is called from `0x8003EB84` (inside `CdSync`), `0x8003EE04` (inside `CdReady`), `0x8003F260` (CD command/control path), and `0x8003FB7C` (another CD status path). This is a shared CD-ROM interrupt/status parser used across command synchronization and sector readiness.
- The previous interpretation of `0x8003E4C0` as a candidate XA subheader parser is superseded. It parses the CD-ROM hardware IRQ cause and response FIFO only. Do not use it as evidence that XA Form-2 sector submodes, file numbers, or audio channels are routed to callbacks.
- The exact active code path that reads the 4-byte XA subheader from each 2,352-byte sector and routes Form-2 audio sectors remains open. The next search must focus on sector-buffer consumers and their actual payload pointers, not this IRQ cause parser.

References: PsyQ Run-Time Library Overview, normal subsystem status codes (`CdlDataReady=1`, `CdlComplete=2`, `CdlAcknowledge=3`, `CdlDataEnd=4`, `CdlDiskError=5`): https://psx.arthus.net/sdk/Psy-Q/DOCS/LibOver47.pdf#page=199 ; PSX Wiki, [CD-ROM Registers](https://psx.wiki/hardware/cd-rom/registers/) (INT0–INT5 cause mapping).


### INTR interface gate behind the channel-3 data-callback registration

- Global `0x80062EA4` is initialized to point at data object `0x80062E84`. The object's first word is the diagnostic version string at `0x800127A0`: `$Id: intr.c, v 1.76 1997/02/12 12:45:05 makoto Exp # Research handoff — 2026-12-08

## Mandatory research checkpoint policy

**Never defer saving confirmed research until the end of a session.** Git is the durable working memory for this project; chat context is not.

1. Before starting a substantial new analysis block, read the current `HANDOFF.md` and `RESEARCH_STATUS.md`, verify the current `main` HEAD, and resume from the recorded next action. Do not repeat completed work.
2. As soon as one function, call chain, data structure, resource layout, or other coherent unit is confirmed, immediately update `docs/HANDOFF.md` with the exact evidence and update `docs/RESEARCH_STATUS.md` with the corresponding status/task changes. Commit both files before starting the next substantial analysis block.
3. Do not accumulate several findings in chat or private notes with the intention of writing them later. A result is not considered saved until GitHub confirms the commit SHA and the updated `main` HEAD is verified.
4. Each checkpoint must distinguish **Confirmed**, **Inferred**, and **Open**; include exact function addresses, caller/callee relationships, relevant arguments/structure offsets, evidence source, and unresolved boundaries. Never promote a guess into a confirmed fact.
5. After every commit, record its SHA and the next concrete action in the handoff. If interrupted, resume from the latest committed checkpoint, not from memory or from the beginning.
6. If a tool or connection fails, stop expanding the analysis, preserve whatever is already verified in a small checkpoint as soon as Git access returns, and report precisely what was and was not committed.

**Operational rule: checkpoint first, continue second.** No long reverse-engineering run should proceed through multiple independent findings without an intervening Git commit.

## Current baseline

Continue from `docs/RESEARCH_STATUS.md`. The complete Library archive contains a PS-X EXE, a main resource container, system configuration, and the CD-XA sidecar. The sidecar is present and its container/sector inventory is documented below. Public documentation must remain neutral: do not identify the original title, publisher, disc serial, or media basename. Original disc/firmware assets remain outside Git.

## CD-XA sidecar: container and sector evidence

- The complete archive found in the Library contains a fourth file: a CD-XA media sidecar of 189,338,396 bytes. It is not missing from this archive.
- The sidecar is a 44-byte RIFF/CDXA wrapper followed by a data chunk of 189,338,352 bytes, exactly 80,501 × 2,352-byte sectors.
- All 80,501 sectors have Mode 2 headers, the expected 12-byte sync pattern, and matching duplicated 4-byte subheaders.
- Audio sectors use submode 0x64 (real-time, Form 2, audio) and coding byte 0x01. The coding bits identify stereo, 37.8 kHz, 4-bit XA ADPCM. Sixteen terminal sectors use submode 0xE4 (the same audio flags plus EOF).
- Audio subheaders use file number 1 and channel numbers 0–7. Regular audio-sector counts by channel: 0=2,085; 1=6,287; 2=4,082; 3=3,774; 4=3,541; 5=3,339; 6=603; 7=714.
- A separate set of 29,260 sectors uses submode 0x48 (real-time Form 1 data) on file 1/channel 1. Another 26,799 sectors have zero submode/coding bytes; their role is not yet established. One final sector has EOF submode 0x80.
- Startup routine 0x8001464C resolves the main resource container, loads resource ID 4 into the table at 0x80065B08, then resolves the XA sidecar and stores its base sector address at 0x80066428.
- Helpers 0x80015578 and 0x800155A4 combine entries from the 0x80065B08 table with base 0x80066428; one returns the calculated sector address and the other converts it to a CD position. This ties the table to the sidecar's sector address space.
- The sector inventory and coding byte are confirmed from the supplied bytes. The exact runtime consumer, audio-sector scheduling, treatment of the data sectors, and full playback path remain open.

References: PSX Wiki, CD-ROM disc format (subheader/submode/coding information): https://psx.wiki/hardware/cd-rom/disc-format/ ; psx-spx, CD-ROM format and XA ADPCM layout: https://psx-spx.consoledev.net/dev/ps1/cdr/cdromformat/ ; Microsoft CD-ROM XA RIFF header definition: https://github.com/microsoft/Windows-driver-samples/blob/main/filesys/cdfs/cddata.c
### Resource ID 4: XA extent index and stream setup

- Resource ID 4 is the 0x920-byte payload at main-container offset 0x82800. Startup loads it to 0x80065B08 through 0x8001479C. Unlike the font resources, the 0x1479C path copies raw bytes into the destination; this table is not passed through the LZSS glyph-resource decoder.
- The payload is 292 records of 8 bytes each. Records 0–6 contain nonzero lengths; record 7 is a terminal entry with start 0x13A76 and length 0; records 8–291 are all zero.
- Each active record stores a relative sector start and sector length. The seven ranges are contiguous and partition the entire 80,501-sector CDXA data chunk. Helper 0x80015578 returns sidecar base LBA + relative start - 1; helper 0x800155E8 returns the record's length.

| Entry | Relative start | Length (sectors) | Zero-based data-sector interval |
|---:|---:|---:|---:|
| 0 | 0x000001 | 3,120 (0xC30) | [0, 3,120) |
| 1 | 0x000C31 | 1,904 (0x770) | [3,120, 5,024) |
| 2 | 0x0013A1 | 27,672 (0x6C18) | [5,024, 32,696) |
| 3 | 0x007FB9 | 13,800 (0x35E8) | [32,696, 46,496) |
| 4 | 0x00B5A1 | 13,800 (0x35E8) | [46,496, 60,296) |
| 5 | 0x00EB89 | 5,840 (0x16D0) | [60,296, 66,136) |
| 6 | 0x010259 | 14,365 (0x381D) | [66,136, 80,501) |
| 7 | 0x013A76 | 0 | terminal |

- Per-range subheader distribution, counted directly from the XA bytes:
  - Entry 0: 1,683 audio sectors (submode 0x64), 5 audio EOF sectors (0xE4), and 1,432 zero-submode sectors; audio channels 0–4.
  - Entry 1: 401 audio sectors, 3 audio EOF sectors, and 1,500 zero-submode sectors; audio channels 0–2.
  - Entry 2: 18,161 audio sectors, 8 audio EOF sectors, and 9,503 zero-submode sectors; audio channels 0–7.
  - Entries 3 and 4: each 1,725 audio sectors and 12,075 Form 1 data sectors (submode 0x48).
  - Entry 5: 730 audio sectors and 5,110 Form 1 data sectors.
  - Entry 6: 14,364 zero-submode sectors and one non-audio EOF sector (submode 0x80).
- 0x8001433C uses an entry index to compute a bounded sector interval from this table; 0x80014438 accepts an already-computed start and length. Both set the common stream globals, call 0x80047384 and 0x80014598(0x70), store two caller-provided metadata values, and register callback 0x80013F88 through 0x80012F1C if the stream callback is not already active.
- 0x80013F88 polls the result of 0x8003DE74, dispatches a 0x1B-state machine using the current state at 0x80063AE4, and updates/validates the current sector position against the configured end. This establishes the asynchronous sector-range read/control path. It does not by itself identify the final audio decoder or prove which caller is responsible for audio output.
- The XA service dispatches two registered per-stream callbacks from 0x8003EA1C/0x8003EC9C through global function-pointer slots 0x8006195C and 0x80061960. Startup routine 0x8003DC20 installs callback 0x8003DCA4 into the first slot and 0x8003DCCC into the second via setters 0x8003DEB4 and 0x8003DEC8.
- These callbacks are BIOS event-delivery wrappers, not audio decoders: 0x8003DCA4 invokes BIOS vector 0xB0 with function number 0x07 (B(07), DeliverEvent), class 0xF0000003 and spec 0x20; 0x8003DCCC invokes the same function/class with spec 0x40. The third wrapper at 0x8003DCF4 also delivers spec 0x40 through a separate registration path.
- 0x8003EA1C obtains the current sector/subheader state through 0x8003E4C0 and calls the registered event wrappers according to the returned status bits, passing the current file/channel byte and the corresponding XA buffer address. The wrappers ignore those payload arguments and deliver the two BIOS events.
- This proves that the XA sector service raises separate kernel events for two classes of sector-ready condition. It does not yet identify the event waiters or prove that either event performs XA ADPCM decoding/playback.
- Reference for the BIOS call number: PSX Wiki, BIOS B Functions: https://psx.wiki/system/bios/b-functions/ ; psx-spx, BIOS Function Summary (B(07h) = DeliverEvent): https://psx-spx.consoledev.net/ps1/kernelbios/.
- Direct-call search found 0x80014438 called at 0x80021338; 0x8001433C had no direct JAL call site in the executable. Do not infer its caller from proximity or from the callback table.

### Confirmed `CdSync` / `CdReady` API identity and sector-ready consumer

- `0x8003DE74` is a thin wrapper around `0x8003EA1C`; `0x8003DE94` is a thin wrapper around `0x8003EC9C`.
- The functions identify themselves through diagnostic labels: `0x8003EA1C` sets the current operation name to `CD_sync` (string VA `0x80012494`); `0x8003EC9C` sets it to `CD_ready` (string VA `0x8001249C`). Their argument and return handling matches PsyQ `CdSync(mode, result)` and `CdReady(mode, result)` respectively.
- `0x8003DCA4` and `0x8003DCCC` are the low-level BIOS event-delivery callbacks used by the CD subsystem: they call BIOS B(07) `DeliverEvent` for class `0xF0000003`, specs `0x20` and `0x40`. The corresponding callback slots are at `0x8006195C` and `0x80061960`; setters/getters are `0x8003DEB4` and `0x8003DEC8`. The callback slots are not audio decoder functions.
- PsyQ's Run-Time Library Reference defines `CdReady(mode, result)` as a sector-buffer readiness query following `CdRead2` / `CdControl(CdlReadS or CdlReadN)`: mode 0 blocks until the sector buffer becomes ready or errors; mode 1 returns the current status immediately. The optional result pointer addresses an 8-byte status/result buffer. `CdSync` similarly waits for or polls command completion. The manual explicitly says ready data must be copied out with `CdGetSector()` before the one-sector buffer is overwritten.

#### Call-site evidence

- `0x80013F88` calls `CdSync(1, sp+0x18)`, then dispatches the returned status through its 27-entry state table. This is a nonblocking CD-command status poll inside the sector-range service state machine, not a sector decoder.
- `0x80014BBC` and `0x80014C34` also call `CdSync(1, sp+0x10)`. They branch on returned statuses and update the service state at `0x800664DC` (including states 6, 8, and 1); the exact higher-level meanings of those states remain open.
- `0x80014854` and `0x800149B4` call `CdReady(0, NULL)` and test for return value 1. On the ready path, the caller transfers three words from the CD sector buffer into a small staging area through `0x8003E2B8` (which invokes the hardware transfer routine `0x8003F950`), then `0x8003E440` converts the three packed-BCD minute/second/frame bytes to a sector-position value. The first call site is the raw indexed-resource loader; the second is in the compressed-resource path.
- `0x80040E90` installs callback `0x80040F14` into the `CdReady` callback slot `0x80061960` through setter `0x8003DEC8`. The registered wrapper at `0x80040F14` calls `0x80041370`.
- `0x80041370` performs `CdReady(1, sp+0x30)`, reads the returned status/result bytes, and then updates a sector-ring/buffer structure. Its ready-path copies are routed through `0x80041C8C` (a word-copy helper) or `0x80041CB8` (a second hardware/buffer transfer routine). This is the first confirmed application callback that runs on the `CdReady` path and consumes per-sector state.
- Inside `0x80041370`, the transfer branch calls `0x80041CB8` with `$a0=3`. The helper forms the DMA register block from `0x1F801080 + channel*0x10`, reads/writes that channel's CHCR, and waits for the busy bit to clear. With channel 3, this is the CD-ROM DMA register block at `0x1F8010B0` (MADR/BCR/CHCR): the per-sector callback therefore has a confirmed CD-ROM-to-RAM DMA branch.
- Within `0x80041370`, the CD DMA helper `0x80041CB8` is invoked with channel `$a0=3` and a user-data block count `$a3=0x1F8` (504 32-bit words = 2,016 bytes). The callback therefore transfers the 2,016-byte sector payload into the stream data ring with CD-ROM DMA channel 3.
- The same callback keeps a separate header-record ring: it computes the header slot as `header_base + (slot_index << 5)` (32-byte stride), and the word-copy helper `0x80041C8C` copies eight words (32 bytes) into that header record. Other CD DMA calls in the function use `$a3=8` for an eight-word/32-byte block.
- This instruction-level split explains the `StGetNext` API outputs: a 32-byte header record and a 2,016-byte data block. It is the generic Form-1 sector stream path, not evidence that 2,016 bytes of XA Form-2 audio are being passed to the ADPCM decoder.
- `0x80041C8C` is a separate word-copy helper; it copies `$a2` words from `$a1` to `$a0`. Do not describe this helper as the DMA transfer itself.
- Hardware reference: psx-spx, [DMA Channels](https://psx-spx.consoledev.net/dev/ps1/system/dmachannels/) identifies DMA channel 3 / `0x1F8010Bxh` as CD-ROM-to-RAM and channel 4 / `0x1F8010Cxh` as SPU.
- The exact ring-buffer record format, channel/subheader routing, the mapping from the seven resource-ID-4 extents to this callback, and any subsequent XA ADPCM decode/SPU submission are still open. Do not equate `CdReady` or `0x80041370` with the XA decoder.

References: PsyQ Run-Time Library Reference, `CdReady` and `CdReadyCallback` definitions: https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=705 and https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=706 ; PsyQ Run-Time Library Overview, sector-buffer status and `CdGetSector` timing: https://psx.arthus.net/sdk/Psy-Q/DOCS/LibOver47.pdf#page=185 ; PSX Wiki, [CD/Streaming Library](https://psx.wiki/sdk/psy-q/libcd/).


### Static-reference status of the 57-entry range reader

- `0x800212D0` is the only direct caller currently found for `0x80014438`; the call is at `0x80021338`.
- The base PS-X EXE alone has no direct caller for `0x800212D0`; this base-only result is superseded by direct MIPS `JAL` sites in fixed-base raw overlay resources 1 and 3, documented in the later resource-overlay checkpoints and `docs/XA_SELECTOR_MANIFEST.md`. The overlay calls establish game-code references, although their script/event meaning must still be traced.
- `0x800212D0` accepts an index in `$a0`, rejects indices `>=57`, and preserves `$a1` as `$a3` for the range-reader call. It calls `0x80015578(0)` to obtain the sidecar base sector address, reads two halfwords from a 57-entry table at `0x8005ABD0` (4-byte stride), and reads one byte from a parallel 57-byte table at `0x8005AB94`.
- Its exact argument construction at `0x80021310–0x8002133C` is: `$a0 = base + ((u16(table[i].start)-1)*8)`; `$a1 = (u16(table[i].length)*8)-0x20`; `$a2 = table2[i]`; `$a3 = original second argument`. These are the observed arithmetic/data-flow operations only; the units and field meanings of the 57-entry tables remain open.
- `0x80014438` stores `$a0` as the range start, `$a0+$a1` as the end, `$a2` at `0x80063AE8`, and `$a3` at `0x80063AF0`; it resets the range state, initializes the CD service, and registers `0x80013F88` if the service is not already active.
- The only direct code call to `0x80014438` found is the `0x800212D0` call above. The table base addresses are only read in that helper in the current static disassembly; no initializer/writer for those table bases has yet been identified.
- Consequently, the 57-entry table is **not** proven to map the seven resource-ID-4 extents, and the 57-entry range helper is **not** proven to feed `StGetNext` or the XA Form-2 audio path. Those connections remain open.

### Identified PsyQ CD/Streaming ring-buffer API

The functions around `0x80040F14` are a match for the PsyQ `libcd` streaming ring-buffer API, not an XA ADPCM decoder.

- `0x8003DBF0` is the `StSetRing`-shaped entry: it stores `$a0` as the ring base at `0x800684A8`, `$a1` as the ring size in sectors at `0x800684AC`, then calls the ring reset routine `0x80040F40`.
- `0x80040F40` resets the ring indices/counters and clears the per-sector header state words via `0x80041250`.
- `0x80041110` matches `StSetStream(mode, start_frame, end_frame, func1, func2)`: it forwards the first three arguments to `0x80041350`, stores `func1` at `0x8006A8F8`, stores `func2` at `0x8006A8FC`, and resets stream/frame counters.
- `0x80041290` matches `StGetNext(addr, header)`: it tests the next header slot, changes the slot state from ready (`2`) to locked (`4`), writes the user-data pointer to the first output and the 32-byte sector-header pointer to the second output, and returns `0` on success / `1` when no frame is ready.
- `0x800411A0` matches `StFreeRing(base)`: it derives the released data-sector index from the supplied user-data pointer using the 2016-byte user-data stride, verifies that the corresponding header is locked, and releases the associated header slots. The return convention is `0` for successful release and `1` for an invalid/unlocked region.
- The ring has two logically separate circular regions: one 32-byte header record per sector and one 2016-byte user-data block per sector. The header records have 32-byte stride (`index << 5`); the user-data ring uses stride `0x7E0` (2016 bytes). `0x80041290` outputs both pointers, and `0x800411A0` reconstructs the slot index from the data pointer.
- `0x80040F14` is the registered `CdReadyCallback` wrapper and calls `0x80041370`. `0x80041370` is the streaming CD-ready/interrupt handler: it polls `CdReady(1, result)`, maintains the sector-header records, and transfers the sector user-data region through DMA channel 3. Its body is consistent with the role of PsyQ's internal `StCdInterrupt`, but that private function-name identity is a high-confidence behavioral match rather than a symbol directly present in this executable.
- `0x80041020` is the per-frame notification path used by the `func1` callback slot; `0x80041888` is a separate completion callback path associated with `func2`. Their callback payload semantics still need to be traced before assigning exact source-level prototypes.

#### Why this is not yet the XA audio decoder

- PsyQ's Run-Time Library Reference defines `StSetRing` as a ring for Form-1 CD-ROM sectors and describes 2048 bytes per sector. The corresponding documented ring layout is 8 words (32 bytes) of sector header plus 504 words (2016 bytes) of user data.
- The reference defines `StGetNext` as returning the user-data start and sector-header start for a complete frame; the returned region remains locked until `StFreeRing` is called. The executable's two output pointers, state transition `2 → 4`, 32-byte header stride, 2016-byte data stride, and release-by-user-data-pointer all match that documented contract.
- Therefore the newly identified ring is the generic PsyQ Form-1 streaming path (commonly used for sector/frame streaming). It must not be presented as the XA ADPCM audio path. The XA sidecar has audio Form-2 sectors as well as Form-1 data sectors; which of the seven extents are actually fed to this ring remains unproven.
- The exact caller(s) of the ring setup APIs and the downstream consumer of the returned user-data/header pointers are still to be identified. No XA decoder or SPU transfer has yet been connected to these returned pointers.

References: PsyQ Run-Time Library Reference, `StFreeRing` (10-47), `StGetNext` (10-49), `StSetRing` (10-56), `StSetStream` (10-57): https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=715 ; https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=717 ; https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=724 ; https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=725 . Run-Time Library Overview, ring layout and Form-1-only limitation: https://psx.arthus.net/sdk/Psy-Q/DOCS/Devrefs/Libovr.pdf#page=195 and #page=196.


### Active audio-subsystem initialization: 4×4 record grid

- `0x80013B58` has two direct callers in the executable: `0x80012B84` and `0x80012D18`. Both call it with `$a0=2`, `$a1=4`, `$a2=4` (the third argument is supplied in the JAL delay slot). These are active startup/reinitialization paths, not merely an unreferenced library helper.
- `0x80013B58` first calls `0x800449F4` with `$a0=$a2` (4 in these two callers), then sign-extends `$a1/$a2` and computes allocation size as `$a1 * ($a2 * 0xB0)`. With the observed parameters this is `4 * (4 * 176) = 2,816` bytes. It allocates this block through `0x80013418`, saves the returned base at `0x80063AC8`, and calls `0x80047C04(base, 4, 4)`.
- `0x80047C04` stores the group count/stride at `0x8006B248` and `0x8006B24A`, builds a pointer table at `0x8006A9C8`, and writes one group pointer per outer index. The group pointer formula is `base + outer_index * stride * 0xB0`; with stride 4, the four pointers reference blocks at offsets `0x000`, `0x2C0`, `0x580`, and `0x840`.
- For each group pointer, `0x80047C04` iterates `stride` records at 0xB0-byte intervals. The observed calls therefore initialize 16 records total (4 groups × 4 records). Each record receives initialization writes to fields including `+0x98`, `+0x9C`, `+0xA0`, `+0xA4`, `+0xA8`, `+0xAC`, byte fields `+0x22/+0x23`, halfwords `+0x48/+0x4A/+0x4C/+0x4E`, and defaults `0x7F` at `+0x58/+0x5A/+0x5C/+0x5E`.
- The same initializer constructs a bit mask in global `0x8006A9C0` for the configured group count and later reads the group pointers from `0x8006A9C8`. This is a fixed grouped-record pool managed by the sound/SPU subsystem; the exact public meaning of the two dimensions (count vs. stride/group width) is not inferred beyond the observed values.
- After `0x80047C04`, `0x80013B58` calls `0x80047E24(5)`, `0x80047F74(0x80013B18)`, `0x80047444(0x7F)`, `0x800492D4(1)`, and `0x800493E4()`. The first three configure supporting sound state; `0x800492D4(1)` enters the SPU transfer-control routine `0x8004F264` through its direct wrapper. The exact relationship between these 16 records and the ten SPU RAM destination regions in `0x80063658` is still open.
- A separate routine `0x8004F744` consumes a pointer to a record and writes halfwords from offsets `+0x04..+0x3E` into the SPU hardware register block beginning at `0x1F801DC0` (SPU voice register region). `0x8004F264` calls it with a stack-built record before its optional upload path. This confirms that the transfer controller also applies SPU voice-register state, but it does not identify the source of the `0x80063258` DMA staging bytes.
- Boundary: the grouped audio/SPU initialization is active and calls the voice/transfer control layer. No direct data-flow edge from the XA `CdReady` Form-1 ring, resource ID 4, or `STELLA.XA` Form-2 sectors to the 176-byte records or to staging source `0x80063258` has been established.

### SPU data-transfer caller chain (separate from CD-XA sector streaming)

- `0x8004F264` is a directly referenced SPU transfer/setup routine. Direct callers include `0x80049228`, `0x800492B8`, `0x8004934C`, and `0x800493A8`; these entry points are themselves called by multiple higher-level paths (`0x80013BE4`, `0x80013D30`, `0x80013D80`, `0x8002117C`, `0x80021234`, `0x80045598`, `0x800464F0`, `0x80046524`, `0x80046550`, `0x80046580`, and `0x800465B0`).
- `0x8004F264` allocates `100 * count` bytes for its transfer records (`count * 25 * 4`, confirmed from its shift/add sequence); the exact semantic name of this count and record layout is still open.
- At `0x8004F6C0`, `0x8004F264` conditionally calls `0x8004FC44` with the current transfer index loaded from global `0x8006318C`.
- `0x8004FC44` accepts an index, requires it to be less than 10, loads a buffer pointer from `0x80063658 + index*4`, validates the address/length against the allocator region via `0x8004F1D4`, and transfers the block in chunks of at most `0x400` bytes. Each chunk uses operation codes 2, 1, and 3 through `0x8004E028`; the source pointer advances by `0x400` between full chunks.
- `0x8004E028` is an SPU register/transfer helper. It accesses the hardware register block through pointer `0x800631E8`; halfword offsets `+0x1A6` and `+0x1AA` map to SPU transfer address `TSA` at physical `0x1F801DA6` and SPU control `SPUCNT` at `0x1F801DAA`. This confirms that `0x8004FC44` is an SPU RAM/data-transfer path.
- The saved event descriptor at `0x80063170` is opened inline in `0x8004D9EC` with BIOS `OpenEvent` class `0xF0000009`, spec `0x20`, mode `0x2000`, callback null. The observed caller chain is `0x80013B58` → `0x800449F4` → `0x80044A04` → `0x8004D8E4` → `0x8004D904` → `0x8004D944` → `0x8004D9EC`. The direct callers of `0x80013B58` have not yet been exhaustively resolved.
- The per-chunk stub at `0x8004FDE4` sets BIOS B-function number `0x0A` in the `jr $t2` delay slot; this is `WaitEvent`, not `CloseEvent`. `0x8004FC44` calls it with the descriptor at `0x80063170` on the chunk path, so the transfer loop waits on the previously opened SPU interrupt event.
- Boundary: the SPU transfer path is active and has direct code callers, but no direct caller/data-flow edge has yet connected `0x8004FC44`, `0x80063658`, or `0x8004E028` to the CD-XA `CdReady`/sector-ring path or to any of the seven resource-ID-4 ranges. It is not yet established as XA ADPCM playback.





#### Secondary indirect-command dispatcher checked; no proven route to the upload flag

- `0x80046684` is a command-byte dispatcher. It branches on command byte `$a2` and, for selected command IDs, loads a handler pointer from mutable global slots in `0x8007A940–0x8007A968`, then invokes it with `jalr` at `0x8004685C` or `0x8004687C`.
- The observed command-to-slot mapping is: `0x07 → 0x8007A940`, `0x0A → 0x8007A944`, `0x0B → 0x8007A948`, `0x40 → 0x8007A950`, `0x5B → 0x8007A964`, `0x62 → 0x8007A954`, `0x63 → 0x8007A958`, `0x64 → 0x8007A95C`, `0x65 → 0x8007A960`, `0x79 → 0x8007A968`.
- A full static-reference scan found no direct `JAL` caller of `0x80046684`, no literal function-pointer value for `0x80046684`/`0x800464E4`/`0x800492D4` in the PS-X EXE, and no store/initializer referencing the ten handler slots at their absolute addresses in the disassembly. Runtime registration through a computed pointer or external data is not ruled out, but no concrete registration has been found.
- Therefore this command dispatcher is only a possible dynamic dispatch mechanism; there is no evidence that any of its handler slots contain `0x800464E4` or that it can reach `0x800492D4` with a negative argument. Do not use it to overturn the direct-call reachability audit without identifying the slot writer and actual stored target.

#### Reachability audit for the optional SPU upload branch (`0x100` flag)

- `0x8004F264` only calls `0x8004FC44` when stack flag `sp+0x58` is nonzero at `0x8004F6B0–0x8004F6C0`. At entry, that stack flag is set to 1 only when input record halfword/dword field `+4` has bit `0x100` set; the routine then clears that bit from the copied index. This is the guard for the optional SPU RAM upload branch.
- The only observed code writer of the shared control record's field `+4` is `0x800492D4` at `0x8004932C`. It tests the sign of its `$a0`; for a negative input it sets an auxiliary flag, negates the index, and stores `(index | 0x100)` at `record+4`. For a nonnegative input it stores only the index.
- Exhaustive direct-call search of the PS-X EXE found exactly two `JAL 0x800492D4` sites: `0x80013BE4`, whose delay slot supplies `$a0=+1`; and `0x800464F0`, whose preceding instruction loads `$a0` with `lbu 0x48($sp)` (therefore zero-extended, 0–255). Both observed direct call paths supply nonnegative values and cannot set bit `0x100` through the sign-test branch.
- `0x800464F0` itself has no direct `JAL` caller in the executable. Its possible indirect reachability is not established. Static search did not identify a confirmed indirect registration pointing to it or to `0x800492D4`.
- Other direct wrappers `0x80049204`, `0x80049244`, and `0x80049384` call `0x8004F264` using the shared object at `0x8007B960`, but do not write field `+4`; they can preserve an existing value but do not set the upload flag themselves.
- Therefore the optional `0x8004FC44`/SPU-DMA upload path is **not demonstrated reachable from any currently confirmed direct caller**. This does not prove that the branch is dead: an indirect caller, an external callback, or a prior writer outside the statically identified paths has not been ruled out. In particular, do not claim that `0x80063258` is populated by the active startup path, and do not infer XA playback from the existence of the upload routine.

#### SPU range-descriptor pool behind `0x80063250`

- `0x80063250` is a pointer global, not the SPU sample staging buffer. Initialization is performed by `0x8004A694`, which calls `0x8004E694` with `$a0=0x20` (32 descriptor slots) and `$a1=0x80077620` (descriptor-array base).
- `0x8004E694` stores the descriptor-array pointer at `0x80063250`, the descriptor capacity 32 at `0x80063248`, and clears the active-count field at `0x8006324C`. It initializes the first 8-byte descriptor at `0x80077620`: word `+0 = 0x40001010`, word `+4 = (0x10000 << shift) - 0x1010`, with shift loaded from `0x80063210` (=3). The second word is therefore `0x7EFF0`, and the end address calculated from the low 28-bit base is `0x1010 + 0x7EFF0 = 0x80000`.
- The descriptor array is 32 entries × 8 bytes, as shown by the capacity parameter and the 8-byte iteration stride in the range manager. `0x8004F1D4` receives an SPU destination start in the allocator's 8-byte units, shifts it by the same factor 3, then scans descriptors from the pointer at `0x80063250`. It checks descriptor flag bits, masks the low 28-bit base, and tests whether the requested start and length fit within a descriptor interval.
- The initial descriptor word has bit `0x40000000` set. `0x8004F1D4` treats descriptor flags specially before comparing addresses; therefore the interval arithmetic is confirmed but its initial eligibility/reservation state must not be simplified to 'free range'. The range manager also has explicit flag/ordering operations in `0x8004EA94–0x8004ECBC`; exact meanings of the `0x40000000` and `0x80000000` states remain open.
- This distinguishes three independent objects: (1) `0x80063250` points to the 32-entry SPU range-descriptor pool; (2) `0x80063658` is the 10-entry SPU destination-unit table consumed by `0x8004FC44`; (3) `0x80063258` is the 0x400-byte fixed source/staging region used by SPU DMA channel 4. No producer for object (3) is identified yet.

#### SPU DMA channel 4, staging source, and ten destination regions

- The four hardware base pointers are initialized as literal values in the PS-X EXE data: `0x800631E8 = 0x1F801C00` (SPU register block), `0x800631EC = 0x1F8010C0` (DMA channel 4 MADR), `0x800631F0 = 0x1F8010C4` (DMA channel 4 BCR), and `0x800631F4 = 0x1F8010C8` (DMA channel 4 CHCR). This establishes that operation 3 in `0x8004E028` programs SPU DMA channel 4.
- Operation 3 receives the source pointer `0x80063258` from `0x8004FC44` and a chunk size no larger than `0x400`; the helper calculates the transfer block count in 64-byte units (rounding up), writes the source pointer to channel-4 MADR, writes the block count to BCR, and starts the transfer through CHCR. Thus `0x80063258` is the source/staging region used for the SPU DMA upload. Its producer/fill routine has not yet been identified.
- The static table at `0x80063658` contains ten 32-bit entries: `[0xFFFE, 0xFB28, 0xFC18, 0xF6F8, 0xF204, 0xEA44, 0xE128, 0xCFF8, 0xCFF8, 0xF880]`. It is not a table of RAM pointers: `0x8004FC44` reads each value as an SPU RAM address unit and shifts by the configured value `0x80063210 = 3`, i.e. converts the unit to bytes by multiplying by eight.
- For indices 1–9, `0x8004FC44` sets SPU transfer start to `entry[index] * 8` and the available transfer span to `(0x10000 - entry[index]) * 8`; each computed end is `0x80000`, the 512 KiB SPU RAM boundary. The derived start addresses are: index 1 `0x7D940`; 2 `0x7E0C0`; 3 `0x7B7C0`; 4 `0x79020`; 5 `0x75220`; 6 `0x70940`; 7 `0x67FC0`; 8 `0x67FC0`; 9 `0x7C400`.
- Index 0 is a special case and does not use the `0xFFFE` table entry as a normal start address. It sets start to `0x10 << 3 = 0x80` and span to `0xFFF0 << 3 = 0x7FF80`, again ending at `0x80000`.
- `0x8004F1D4` validates the scaled start/range against the region descriptors rooted at `0x80063250`; it is not a raw pointer check. Its exact descriptor semantics remain open.
- The physical gap between `0x80063258` and the table at `0x80063658` is exactly `0x400` bytes, consistent with the maximum DMA staging chunk. The DMA source use is confirmed; whether all `0x400` bytes are always populated before each transfer is not yet established.
- This SPU DMA route is still not tied to the CD-XA sector path: no data-flow edge has been found from `0x80041370`/the `CdReady` sector ring to the source region `0x80063258`, and the contents of the staging buffer have not been identified as XA ADPCM. Treat the SPU region table as confirmed SPU-RAM transfer metadata, not proof of XA playback.

### Separate SPU IRQ / RAM-transfer path

- `0x8004DA1C` opens class `0xF0000009`, spec `0x20`, mode `0x2000`, with no callback; the returned descriptor is stored at `0x80063170`. This is the SPU interrupt class.
- `0x8004FC44` uses the saved descriptor with BIOS B(0Ah) `WaitEvent` while transferring data in chunks no larger than `0x400` bytes. The call goes through stub `0x8004FDE4`: `addiu $t2,$zero,0xB0; jr $t2; addiu $t1,$zero,0x0A` (the delay-slot instruction supplies BIOS function number `0x0A`).
- The eight events opened by `0x80052BC0` are memory-card events: four `0xF4000001` specs (`0x0004`, `0x8000`, `0x0100`, `0x2000`) and four `0xF0000011` specs with the same values. Their handlers at `0x80052AE4`–`0x80052B70` set memory-card completion/error flags at `0x8007BD68`–`0x8007BD84`. They are unrelated to CD-XA sector-ready processing.
- Boundary: the SPU IRQ/RAM-transfer code is a separate path. No instruction-level link has yet connected it to the XA extent-ring consumer or established XA ADPCM decode output.


### `0x8003E4C0` is the CD-ROM hardware IRQ dispatcher, not an XA subheader parser

- The four global register pointers are literal initialized data in the executable: `0x80061C24 = 0x1F801800`, `0x80061C28 = 0x1F801801`, `0x80061C2C = 0x1F801802`, and `0x80061C30 = 0x1F801803`. These are the four byte-wide CD-ROM I/O registers, selected through the PS1 CD-ROM register bank.
- `0x8003E4C0` reads the interrupt cause from register `0x1F801803` and masks its low three bits. It waits until the cause value is stable across repeated reads before dispatching. Therefore the switch key at stack `sp+0x10` is the CD-ROM hardware interrupt cause, not the XA submode byte.
- When the controller status byte at `0x1F801800` has bit `0x20` set, the routine reads up to eight response bytes from the CD-ROM response FIFO at `0x1F801801` into the stack record at `sp+0x18`; it zero-fills any unread remainder. These bytes are command/interrupt response data, not the 4-byte duplicated XA sector subheader.
- It acknowledges/clears the interrupt by writing to the CD-ROM index/status registers (observed stores of `1` to `0x1F801800` and `7` to `0x1F801803` / `0x1F801802`) before dispatching the event.
- The five-entry jump table at VA `0x80012480` contains exact little-endian targets `[0x8003E868, 0x8003E81C, 0x8003E71C, 0x8003E8E8, 0x8003E968]`. The selection is `cause - 1`, accepting causes 1 through 5.

| CD-ROM cause | Handler target | PsyQ / hardware status |
|---:|---:|---|
| 1 | `0x8003E868` | `CdlDataReady` |
| 2 | `0x8003E81C` | `CdlComplete` |
| 3 | `0x8003E71C` | `CdlAcknowledge` |
| 4 | `0x8003E8E8` | `CdlDataEnd` |
| 5 | `0x8003E968` | `CdlDiskError` |

- This mapping matches the PsyQ normal subsystem status values and the PS1 CD-ROM interrupt-cause table: 1=DataReady, 2=Complete, 3=Acknowledge, 4=DataEnd, 5=DiskError. The binary independently confirms the switch order and branch code.
- The handlers update internal status bytes at `0x80061C3C` / `0x80061C3D`, copy the 8-byte response record to the appropriate internal response buffers (`0x800784B0`, `0x800784B8`, or `0x800784C0`), and return an internal dispatch code to the callers.
- The function is called from `0x8003EB84` (inside `CdSync`), `0x8003EE04` (inside `CdReady`), `0x8003F260` (CD command/control path), and `0x8003FB7C` (another CD status path). This is a shared CD-ROM interrupt/status parser used across command synchronization and sector readiness.
- The previous interpretation of `0x8003E4C0` as a candidate XA subheader parser is superseded. It parses the CD-ROM hardware IRQ cause and response FIFO only. Do not use it as evidence that XA Form-2 sector submodes, file numbers, or audio channels are routed to callbacks.
- The exact active code path that reads the 4-byte XA subheader from each 2,352-byte sector and routes Form-2 audio sectors remains open. The next search must focus on sector-buffer consumers and their actual payload pointers, not this IRQ cause parser.

References: PsyQ Run-Time Library Overview, normal subsystem status codes (`CdlDataReady=1`, `CdlComplete=2`, `CdlAcknowledge=3`, `CdlDataEnd=4`, `CdlDiskError=5`): https://psx.arthus.net/sdk/Psy-Q/DOCS/LibOver47.pdf#page=199 ; PSX Wiki, [CD-ROM Registers](https://psx.wiki/hardware/cd-rom/registers/) (INT0–INT5 cause mapping).
. This directly identifies the associated PsyQ interrupt module record.
- Static object fields read from the supplied PS-X EXE are: `+0x00 = 0x800127A0` (version string), `+0x04 = 0`, `+0x08 = 0x8004256C`, `+0x0C = 0x800422C4`, `+0x10 = 0x800426B4`, `+0x14 = 0`, `+0x18 = 0x80042754`, `+0x1C = 0x80061E1C`, `+0x20 = 0x80062E84` (self/base pointer), `+0x24 = 0x1F801070` (I_STAT), `+0x28 = 0x1F801074` (I_MASK), `+0x2C = 0x1F8010F0` (DMA DPCR).
- Wrapper `0x80042190` obtains the object pointer from global `0x80062EA4`, loads the dword at object offset `+4`, and executes `jalr` through it without a null check. In the static data image, that slot is zero. No direct store to `0x80062EA4` or to object field `0x80062E88` was found in the complete disassembly; dynamic patching or an external initializer is not ruled out.
- `0x8003E2F8` is a thin wrapper that calls `0x80042190` with channel `$a0=3` and callback `$a1` unchanged. The `0x80040E90` stream setup passes callback `0x80041020` to this wrapper. Thus, in the unmodified static interface image, this channel-3 callback-registration route would indirect-call a null slot.
- This is a concrete implementation barrier for the `0x80040E90` path: it contains `CdlSetmode` and `CdlReadS`, but its required channel-3 callback registration is not backed by a non-null static INTR method slot. Together with the absence of a direct caller or literal function pointer for `0x80040E90`, this means the stream setup is **not demonstrated operational in the supplied executable image**. It does not prove that the function is unreachable under every runtime/external initialization scenario.
- The method identities at object offsets `+0x08`, `+0x0C`, `+0x10`, and `+0x18` have not yet been named from this executable. Do not assign their names based solely on neighboring PsyQ symbols.
- PsyQ's Run-Time Library Reference defines `CdDataCallback(func)` as the routine executed after a data transfer initiated by `CdGetSector()` or `CdGetSector2()` completes; it returns the previous callback. The `0x8003E2F8` signature and the channel-3 callback argument are consistent with that role, but the object method at offset `+4` remains null in the static image, so the operational API path is not yet confirmed.

Reference: PsyQ Run-Time Library Reference, `CdDataCallback`: https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=681 .
### `0x80040E90` contains the `CdlReadS` streaming setup sequence

- Routine `0x80040E90` accepts a mode/flags value in `$a0` (`$s0`). It first calls the generic CD command wrapper `0x8003DEDC` with command `$a0=0x0E` (`CdlSetmode`) and a pointer to a one-byte mode parameter at `sp+0x10`, whose value is the low byte of the input flags.
- It then calls `0x8003E2F8` with callback address `0x80041020`. That helper calls `0x80042190` with `$a0=3` and `$a1=0x80041020`; the callee is therefore given DMA channel 3 and the stream data callback. The exact callback-registration API name and slot semantics of `0x80042190` remain to be verified.
- Next, `0x80040E90` calls the `CdReadyCallback` setter `0x8003DEC8` with callback address `0x80040F14`; the callback wrapper calls `0x80041370`.
- Finally, it calls `0x8003DEDC` with command `$a0=0x1B` (`CdlReadS`), `$a1=0`, `$a2=0`. This is a real instruction-level `CdlReadS` invocation through the forwarding wrapper, missed by the earlier audit that searched only direct call sites to the lower-level `0x8003EF64` routine.
- Therefore the earlier statement that no `CdlReadS` call was found is superseded. The executable contains a complete streaming setup sequence: `CdlSetmode` → register channel-3 data callback `0x80041020` → register `CdReadyCallback` `0x80040F14` → issue `CdlReadS`.
- **Reachability boundary:** a static direct-call scan found no `JAL 0x80040E90`, and a literal pointer scan found no stored pointer `0x80040E90` in the PS-X EXE. The setup sequence and its `CdlReadS` command are confirmed inside the function, but an active runtime caller/registration for `0x80040E90` is not yet established. Do not describe the read as runtime-active until its entry path is found.
- The mode byte is taken from `$a0 & 0xFF`; additional input flag tests (`0x100` and `0x20`) control state around the callback registration. The exact bit semantics and corresponding `CdlSetmode` bit interpretation remain open.
- `CdlSetfilter` (`0x0D`) is confirmed in the `0x80013F88` state machine at `0x80014014`; see the section below for its exact parameter bytes and caller-supplied filter channel.



#### CD range-service state table recovered from the executable header

- `0x80013F88` loads the current state from `0x80063AE4`, verifies it is below 27, computes `0x8001002C + state*4`, reads the handler address, and jumps to it with `jr`. This is a true function-pointer state dispatch.
- The 27 little-endian 32-bit handler addresses were read directly from the PS-X EXE at file offset `0x82C` (runtime VA `0x8001002C`):

| State | Handler VA | Confirmed command / operation | Next-state evidence |
|---:|---:|---|---|
| 0 | `0x80013FD8` | `CdlSetmode` (`0x0E`), mode byte `0xC8` | sets state 1 |
| 1 | `0x80013FF4` | polls `CdSync` result and branches on response | conditional state transition |
| 2 | `0x80014014` | `CdlSetfilter` (`0x0D`), `{file=1, channel=(u8)0x80063AE8}` | sets state 3 |
| 3 | `0x80014040` | polls `CdSync` response | conditional state transition |
| 4 | `0x80014060` | `CdlPause` (`0x0C`) | sets state 5 |
| 5 | `0x80014074` | polls command response | conditional state transition |
| 6 | `0x80014094` | converts range LBA to `CdlLOC`, issues `Setloc` (`0x02`) at `0x800140B4` | sets state 7 |
| 7 | `0x800140C8` | processes read flags; one branch issues `CdlReadS` (`0x1B`) at `0x8001412C` | moves into read/wait state depending on flags |
| 8 | `0x80014140` | polls read/ready status | conditional state transition |
| 9 | `0x8001416C` | checks response status bits | conditional transition |
| 10 | `0x800141A0` | command `0x10` (name not assigned here) | sets state 11 |
| 11 | `0x800141B4` | increments/checks sector counter and updates sector position | state depends on range completion |
| 12–19 | `0x8001431C` | shared return/default handler | returns to dispatcher |
| 20 | `0x80014250` | command `0x15` (name not assigned here) | conditional |
| 21 | `0x80014270` | command `0x0B` (name not assigned here) | sets state 22 |
| 22 | `0x80014284` | status transition | conditional |
| 23 | `0x800142A4` | command `0x09` (name not assigned here) | sets state 24 |
| 24 | `0x800142B4` | status transition | conditional |
| 25 | `0x800142E4` | range/error handling | conditional |
| 26 | `0x80014310` | sets completion state `0x80063AE0=2` | terminal/complete |

- This table establishes that `CdlSetfilter` is state 2 and that the filter command is part of the same 27-state sector-range control machine that later issues `CdlReadS`. The exact PsyQ names for command IDs `0x10`, `0x15`, `0x0B`, and `0x09` are deliberately left unassigned here.
- The base PS-X EXE has no direct call sites for the state-machine setup helpers. This is superseded for the whole supplied program by direct calls in raw code-bearing resource overlays: seven `JAL 0x800212D0` sites and eight `JAL 0x8001433C` sites in resources 0–3. The range callback is registered through `0x80012F1C`; see the fixed-base overlay and selector-manifest checkpoints.



### Active CD-audio input / SPU initialization during subsystem startup

- `0x8001464C` has two direct callers in the executable: `0x80012B64` and `0x80012CF8`. Both call it as part of subsystem startup/reinitialization. `0x8001464C` directly calls `0x8003DC20` at `0x80014658`.
- `0x8003DC20` retries `0x8003DD6C(1)` up to four times. Once `0x8003DD6C` returns 1, `0x8003DC20` installs the CD-ROM event callbacks at `0x8006195C` / `0x80061960`, invokes the callback setup routines at `0x80040E58` and `0x80040E6C`, and returns success. The direct caller and retry/registration logic establish that this is an actual startup path, not an isolated helper.
- `0x8003DD6C(1)` first calls `0x8003F608`; if that CD-ROM initialization succeeds (returns 0), it calls `0x8003F4CC`. `0x8003F4CC` returns 0 after its register writes, causing `0x8003DD6C` to return 1 (success). In mode 2, `0x8003DD6C` instead calls `0x8003F5BC` and skips `0x8003F4CC`; the observed startup caller explicitly passes mode 1.
- `0x8003F4CC` gets the SPU I/O base from global `0x80061C38`, whose initialized value is `0x1F801C00`. It writes `0x3FFF` to offsets `+0x1B0` / `+0x1B2`, i.e. physical `0x1F801DB0` / `0x1F801DB2` (SPU CD-audio input left/right volume). This is maximum positive input gain in the documented signed-16-bit register range.
- Before that, it reads `0x1F801DB8` / `0x1F801DBA` (current main-volume left/right). Only when both read as zero does it write `0x3FFF` to `0x1F801D80` / `0x1F801D82` (main output volume left/right); existing nonzero main-volume settings are preserved.
- It then writes `0xC001` to SPUCNT at `0x1F801DAA`. Bit 0 (`CD Audio Enable`) is set; bits 15/14 (`SPU Enable` / `Mute SPU`) are also set (SPU enabled and unmuted). The hardware specification says bits 15/14 are don't-care for CD audio itself, while bit 0 is the actual CD-audio enable; CD-input reverb bit 2 is left clear.
- Thus the executable actively prepares the SPU CD-audio input and output path during subsystem startup: CD input L/R at `0x3FFF`, SPU CD-audio enable bit on, and main output volumes set to `0x3FFF` only if their current-volume registers show zero. This hardware route is shared by normal CD-DA and compressed XA-ADPCM; the register writes themselves do not distinguish them.
- Combined with the separate range-service state machine (`Setmode 0xC8` → `Setfilter(file=1, selected channel)` → `Setloc` → `ReadS`), this confirms that both the SPU CD-audio sink is initialized and the EXE contains the intended XA hardware playback command sequence. The remaining unresolved point is runtime entry into `0x8001433C` / `0x80014438` and the selected channel value at `0x80063AE8`; do not overstate this as proof that a particular XA track is actually played.

References: psx-spx, SPU control register bits and CD-input volume: https://psx-spx.consoledev.net/soundprocessingunitspu/ (SPUCNT, CD input volume); PSX Wiki, [SPU Registers](https://psx.wiki/hardware/spu/registers/) (register map).

#### Boot-entry reachability of the SPU CD-audio initialization

- PS-X EXE header entry PC is `0x80042D24` (also recorded in the boot-executable facts section). At the entry routine's `0x80042DC0` instruction, it directly calls `0x80012B14`.
- `0x80012B14` is the primary initialization path after entry setup. It performs general subsystem setup, then calls `0x8001464C` at `0x80012B64`; following this, it initializes the 4×4 sound-record pool through `0x80013B58(2,4,4)` at `0x80012B84`.
- `0x8001464C` calls `0x8003DC20` at `0x80014658`. `0x8003DC20` retries `0x8003DD6C(1)` up to four times. On success it installs CD-ROM event callbacks and invokes its CD callback setup helpers.
- `0x8003DD6C(1)` performs `0x8003F608` (CD-ROM subsystem initialization); if that returns 0, it calls `0x8003F4CC` to prepare SPU CD audio input. The SPU initializer writes `0x3FFF` to CD input L/R volume at `0x1F801DB0/DB2`, writes `0xC001` to SPUCNT at `0x1F801DAA` (including `CD Audio Enable`, bit 0), and conditionally initializes main output volume if the current main-volume registers are both zero.
- Direct boot path therefore is: PS-X entry `0x80042D24` → `0x80012B14` → `0x8001464C` → `0x8003DC20` → `0x8003DD6C(1)` → `0x8003F608` → `0x8003F4CC`. This proves that the CD-audio input/SPU sink setup is part of the actual executable startup, not merely a dormant function.
- This startup proof is independent of the still-unresolved range-service entry. It establishes that the SPU CD-audio input is prepared during boot; it does not by itself prove which XA stream/channel is later selected or that any track is actually started.

### XA-ADPCM playback sequence identified in the CD range-service state machine

- State 0 handler `0x80013FD8` builds a one-byte mode value `0xC8` at `sp+0x10` and issues `CdlSetmode` (`0x0E`) through `0x8003E018`.
- `0xC8` decomposes into the documented PS1 mode bits: `0x80` = double-speed CD transfer; `0x40` = enable XA-ADPCM forwarding to the SPU CD-audio input; `0x08` = enable the XA file/channel subheader filter. Bits `0x20`, `0x10`, `0x04`, `0x02`, and `0x01` are clear. Thus this is specifically an XA-ADPCM + XA-filter + double-speed mode, not merely a generic data-stream mode.
- State 2 handler `0x80014014` issues `CdlSetfilter` (`0x0D`) with exactly two parameter bytes: `file=1`, `channel=(u8)global[0x80063AE8]`. **Register clarification:** the instruction at `0x8001401C` loads `$s1=3` as the next state; it does not set `$a2` or pass a third argument to `CdlSetfilter`. The command wrapper receives `$a0=0x0D` and `$a1=sp+0x28`; the channel byte is written at `0x80014034` in the `jal` delay slot.
- State 6 handler `0x80014094` converts the current range LBA to a `CdlLOC` using `0x8003E33C`, then issues `CdlSetloc` (`0x02`) at `0x800140B4`; it advances the state to 7.
- State 7 handler `0x800140C8` processes the range/read flags and, on the read-start branch, calls `0x80047384` and then issues `CdlReadS` (`0x1B`) at `0x8001412C`. This is the expected XA-sector read command after mode, filter, and starting location have been configured.
- This command order matches the documented PS1 XA playback procedure: enable XA-ADPCM via Setmode, optionally enable Setfilter for the selected file/channel, set the start sector with Setloc, then issue a read (typically ReadS). With XA mode and filter active, sectors whose subheader is file 1 / the selected channel and whose submode marks real-time audio are sent by the CD-ROM controller's XA decoder to the SPU CD-audio input; they are not returned to the CPU as ordinary 2,016-byte Form-1 sector payloads. Non-XA data sectors continue through the CPU/interrupt path.
- The supplied XA sidecar matches the configured filter domain: all identified XA audio sectors use file number 1, channels 0–7, submode `0x64` (real-time Form-2 audio), and coding byte `0x01` (stereo, 37.8 kHz, 4-bit XA ADPCM). The Setfilter file byte therefore matches the sidecar. Which of channels 0–7 is selected remains dependent on the caller-supplied low byte of `0x80063AE8`.
- This identifies the hardware XA-ADPCM path. Its game-code reachability is established by direct callers of `0x800212D0` and `0x8001433C` in raw overlays 0–3. The exact logical event behind dynamic indices remains open.
- The separate `0x80041370` / `CdReady` / DMA-channel-3 ring is for non-XA/Form-1 sector payload and 32-byte headers. The separate manual SPU RAM DMA-channel-4 path (`0x8004FC44` → `0x8004E028`) is not the XA-ADPCM route described here. XA sectors are decoded by the CD-ROM controller and delivered to the SPU's CD-audio input.

References: PSX Wiki, [XA Audio](https://psx.wiki/hardware/cd-rom/xa-audio/) (filtering and sector delivery); psx-spx, [CD-ROM Control Commands](https://psx-spx.consoledev.net/psx-spx.pdf#page=140), including Setfilter, Setmode bits, and XA playback procedure (Setmode → Setloc → Read). PsyQ Run-Time Library Overview, CdlSetfilter / CdlSetmode bit definitions: https://psx.arthus.net/sdk/Psy-Q/DOCS/LibOver47.pdf#page=180 .
### Confirmed `CdlSetfilter` and `CdlReadS` commands inside the CD range-service state machine

- `0x80013F88` contains a real `CdlSetfilter` command branch. At `0x80014014` it sets `$a0=0x0D` and `$a1=sp+0x28`; it sets the next state register `$s1=3` at `0x8001401C` (this is **not** `$a2=3`). It writes file number `1` to byte `[sp+0x28]`, and in the `jal` delay slot at `0x80014034` writes the selected channel byte to `[sp+0x29]` from `lbu 0x80063AE8`. Thus the actual `CdlSetfilter` parameter pair is `{file=1, channel=(u8)global[0x80063AE8]}`.
- The command is issued through `0x8003E018`, a retry/parameter-length wrapper which forwards to generic command-control routine `0x8003EF64`. The earlier call-site audit searched direct calls to `0x8003EF64` and missed this wrapper path. The earlier conclusion that `CdlSetfilter` had no invocation is superseded.
- `0x80063AE8` is not a hard-coded channel. It is written from caller argument `$a2` by both range setup functions: `0x8001433C` at `0x800143E0` and `0x80014438` at `0x80014494`. The state machine reads its low byte when building the Setfilter parameter block. The source-level meaning of this caller argument (channel selector versus another stream index) is not inferred beyond its direct use as CD-ROM filter channel.
- The same state machine contains a `CdlReadS` command branch: at `0x8001412C` it sets `$a0=0x1B` and issues the command through `0x8003E018`. Additional exact command sites are: `0x80013FD8` `CdlSetmode` (`0x0E`, mode byte `0xC8`); `0x80014060` `CdlDemute` (`0x0C`); `0x800140B4` `CdlSetloc` (`0x02`); `0x8001415C` `CdlNop` (`0x01`); `0x800141A0` command `0x10` (`CdlGetlocL`); `0x80014270` `CdlMute` (`0x0B`); `0x800142A4` `CdlPause` (`0x09`); and `0x800140F4` / `0x800142F0` `CdlSeekL` (`0x15`). These IDs are set directly in `$a0` immediately before the `0x8003E018` wrapper calls.
- `0x80013F88` is registered as a callback by range setup APIs `0x8001433C` and `0x80014438` through `0x80012F1C`, when the CD range-service callback is not already active. The APIs set start/end sector globals and the channel/filter global before registering the state machine.
- **Base-EXE-only boundary (superseded):** the boot executable has no direct call to `0x8001433C`; raw code overlays 0–3 contain eight direct calls to it and seven direct calls to selector `0x800212D0`. The Setfilter/ReadS sequence is therefore referenced by game overlay code; dynamic event activation still needs mapping.
- This state-machine `CdlReadS` branch is separate from the `CdlReadS` setup sequence inside `0x80040E90`. That other function also has no confirmed caller and its channel-3 callback registration is gated by the statically zero INTR method slot at `0x80062E88`. Do not merge the two paths into one active audio pipeline without a demonstrated caller.
- `CdlSetfilter` is compatible with the XA sidecar's file-number convention (the sidecar sectors use file number 1); however, because the state machine's runtime reachability and caller-selected channel are unresolved, this does not yet prove that any specific XA audio channel (0–7) is selected during playback.


### CD-ROM XA audio is routed through SPU CD input (SPUCNT bit 0)

- This is a distinct, instruction-level link between the range-service state machine and the SPU audio path. At `0x8001411C–0x80014128`, state 7 calls `0x80047384` with `$a0=0`, `$a1=0`, `$a2=1`; immediately afterward, at `0x8001412C`, it issues CD command `0x1B` (`CdlReadS`) through `0x8003E018`.
- `0x80047384` builds an SPU-control operation record and forwards it to `0x800501A4`. For arguments `(0,0,1)`, it sets operation flag `0x200` and writes value `1` into record offset `+0x18` (the third argument).
- In `0x800501A4`, flag `0x200` selects the operation that reads the current halfword at hardware-register block pointer `0x800631E8 + 0x1AA`, changes bit 0 according to record field `+0x18`, and writes the result back. The register pointer is initialized to `0x1F801C00`; therefore this is physical register `0x1F801DAA`, the PS1 SPU Control register (`SPUCNT`). With `(0,0,1)`, the code sets `SPUCNT.bit0`; with `(0,0,0)`, it clears it.
- Both range setup functions `0x8001433C` and `0x80014438` call `0x80047384(0,0,0)` during setup, clearing CD audio input before preparing the stream. Later the state machine's state-7 path calls `(0,0,1)` immediately before `CdlReadS`, enabling CD audio for the read phase.
- Combining the instruction-level sequence: state 0 sends `CdlSetmode` (`0x0E`, mode byte `0xC8`); state 2 sends `CdlSetfilter` (`0x0D`) with file byte `1` and channel byte `(u8)0x80063AE8`; state 4 sends `CdlDemute` (`0x0C`); state 6 prepares/sends `CdlSetloc` (`0x02`); state 7 enables `SPUCNT.bit0` and issues `CdlReadS` (`0x1B`). Later states query location/status and contain Mute/Pause/SeekL handling. The code therefore implements a CD-ROM filtered audio-read path routed to the SPU's CD-audio input.
- The XA sidecar independently confirms audio sectors with file number `1`, submode `0x64`, and coding byte `0x01` (stereo, 37.8 kHz, 4-bit XA ADPCM). The Setfilter file byte therefore matches the actual sidecar file number. The selected channel still comes from the caller-supplied `$a2` and is not yet resolved to a specific one of XA channels 0–7.
- This path does **not** require the game's conditional SPU RAM DMA branch at `0x8004FC44` / staging source `0x80063258`: SPUCNT bit 0 enables the CD audio input for CD-DA and XA-ADPCM, i.e. the decoded CD audio stream enters the SPU through its dedicated CD input. Keep this separate from the optional sound-RAM DMA/upload mechanism and from the generic Form-1 2,016-byte sector ring.
- **Superseded base-EXE-only reachability note:** the later overlay scan found direct callers to `0x8001433C` and `0x800212D0` in raw resources 0–3. The whole-program entry is present in fixed-base overlay code; the event-to-index mapping is the remaining semantic task.

Hardware reference: PSX-SPX documents `SPUCNT` at `1F801DAA`, bit 0 as “CD Audio Enable” and explicitly lists CD-DA and XA-ADPCM: https://psx-spx.consoledev.net/psx-spx.pdf#page=100 . Its CD-ROM command reference describes `CdlMute`/`CdlDemute` effects on both CD-DA and XA-ADPCM: https://github.com/psx-spx/psx-spx.github.io/blob/master/docs/cdromdrive.md .
### CD-ROM command API table and current `Setfilter` / `ReadS` call-site audit

- Global table `0x80061984` contains 28 command-name pointers indexed by CD command ID. Directly decoded entries include index `0x0D` = CdlSetfilter, index `0x0E` = CdlSetmode, index `0x06` = CdlReadN, and index `0x1B` = CdlReadS. This is a diagnostic command-name table, not by itself evidence that a command is issued.
- `0x8003EF64` is the generic CD command-control routine. It logs the command name through table `0x80061984`, dispatches completion handling through `0x80061A04`, and has special parameter-copy handling for command `0x02` (Setloc, four bytes into `0x80061978`) and command `0x0E` (Setmode, one byte into `0x8006197C`). Other command IDs proceed through its generic dispatch path.
- The direct JAL call sites to `0x8003EF64` in the current complete disassembly pass `$a0=0x01` (Nop), `$a0=0x02` (Setloc), `$a0=0x0A` (Init), and `$a0=0x0C` (Demute), plus three forwarding sites where `$a0` is a runtime command parameter. None of the observed immediate direct call sites passes `0x0D` (Setfilter) or `0x1B` (ReadS).
- `0x8003DEDC` is a forwarding-style control entry that accepts command, parameter pointer, and callback arguments and forwards them to `0x8003EF64`. It has direct calls from `0x80040E90` at `0x80040EAC` (CdlSetmode) and `0x80040EFC` (CdlReadS), in addition to the other command-forwarding sites. Its callers and the runtime reachability of `0x80040E90` must be tracked separately.
- `0x8003F608` is part of CD initialization: it invokes `0x8003EF64` with commands `0x01` (Nop), `0x0A` (Init), and `0x0C` (Demute). `0x8003F7E8` is called only by thin wrapper `0x8003E324` in the static call graph; no direct caller of that wrapper was found. Do not treat this as an active XA path without a concrete caller.
- Conclusion: `CdlSetfilter` execution is confirmed in the `0x80013F88` state-machine code and `CdlReadS` execution is confirmed both there and in the separate `0x80040E90` setup routine. Runtime reachability of the range-service setup APIs and the separate `0x80040E90` routine remains unresolved; therefore actual playback use is not yet established.

## Confirmed resource loading and decompression

- Resource ID 5: on-disc offset `0x83800`, compressed size `0x8D20`, allocated output capacity `0xF000`, expanded size `0xE6B4`.
- Resource ID 6: on-disc offset `0x8C800`, compressed size `0x33D2`, allocated output capacity `0x7800`, expanded size `0x6FF4`.
- `0x80013418` is the heap allocator.
- `0x800148FC` reads an indexed CD resource and feeds it to `0x800153C8`.
- `0x80015388` initializes the 1 KiB dictionary at `0x1F800000`, write cursor 958, output pointer, and decoder state.
- `0x800153C8` is a streaming LZSS-style decoder: flag bit clear = literal; set = two-byte back-reference; source index = low byte | ((second & 0xC0) << 2); length = (second & 0x3F) + 3.
- The offline decoder with a modulo 1 KiB read window produces expanded headers whose terminal offsets match the exact expanded lengths. Reconcile the game's read-index behaviour at the window boundary before using the offline decoder as production code.

## Decoded font-resource layout

Expanded resource ID 5 header:
`[0x18, 0x3818, 0xCD64, 0xCE7C, 0xD27C, 0xE6B4]`

Expanded resource ID 6 header:
`[0x18, 0x3818, 0x6FF4, 0x6FF4, 0x6FF4, 0x6FF4]`

- Primary map begins at offset `0x18`, 7,168 little-endian 16-bit entries.
- Primary glyph data begins at `0x3818`.
- Each source glyph is 26 bytes: 13 little-endian 16-bit rows, 12 one-bit pixels per row.
- `0x8001EDF4` converts each 26-byte source glyph into 78 bytes (12×13, 4-bit pixel values), clears the 6-byte remainder, and advances by an 84-byte runtime glyph slot.
- The cache slot therefore represents a 12×14 4bpp tile: 12×13 glyph pixels plus one cleared row.
- Resource 5 has 1,470 primary glyphs; resource 6 has 550.
- Resource 5 also has a secondary map at `0xCE7C` and glyph data at `0xD27C`: 512 map entries, 199 distinct glyph IDs. The 2 trailing bytes at the end of that section remain unexplained.
- Both observed text-renderer descriptor initializers set descriptor `+0x20=0`, so their primary map path is selected.


### Resource ID 6 / `W_FONT`: confirmed Resource-1 glyph cache and atlas upload path

- Startup loads resource ID 6 through `0x800148FC` and stores its expanded base at `0x80066598`. Resource-1 `0x8006DDC4` reads that pointer at `0x8006DE14`, puts it in descriptor+0, and calls `0x80085EB8 → 0x80085FAC`; the latter relocates resource offsets +0/+4.
- Resource-1 `0x80086508` consumes those pointers: `0x8001ED68` maps two input bytes to a 16-bit-table index; the table supplies a glyph ID; the second pointer addresses the 26-byte bitmap. The function expands 13 halfwords into 104 bytes (two 4-bit nibbles per output byte), clears 8 bytes, and advances the cache pointer by 112 bytes per glyph.
- Resource-1 `0x800866A4` sequences NUL-terminated string bytes and calls `0x80086508`; `0x80086A3C → 0x80086A64` constructs the per-string/layout records. Confirmed wrapper call sites: `0x8006C840`, `0x8006C850`, `0x8006EC98`, `0x8006EDD8`, `0x8006F054`.
- Resource-1 `0x8008638C` groups adjacent glyph cells (18 slots per column), builds upload rectangles with width 4 words and height 14 rows per glyph, advances source by 112 bytes per glyph, then calls `0x80031348` (LoadImage). The rectangle is 4 words × 14 rows = 112 bytes, exactly matching the glyph cache stride. The upload routine is also registered through `0x80012F94` by initializer `0x80086178`.
- Thus W_FONT is demonstrably read as a glyph map + bitmap source, decoded into a cache, sequenced from strings, and uploaded to VRAM. **Still open:** exact screen/message label for each caller, semantic names for all descriptor flags, and the later primitive/texture-page submission path. Do not conflate this Resource-1/Resource-6 path with the separately traced PS-X EXE/Resource-5 text path (which uses its own 84-byte cache cells and different upload routine).
- Full instruction/caller/offset analysis: `docs/RESOURCE1_OVERLAY_FUNCTIONS_AND_WFONT_AUDIT_2026-12-11.md`.

## Text parser and mapping

- `0x8001F1CC` parses the input string and calls `0x8001EDF4` for two-byte glyphs.
- `0x8001EDF4` uses 188 positions per lead-byte row plus trail-byte normalization, consistent with a Shift-JIS-like mapping.
- Cross-check: pair `0x82A0` maps to lookup index 283, resource-5 glyph ID 112, and produces the expected known Japanese bitmap shape.

## Runtime cache and draw records

- Resource ID 5 pointer stored at `0x80066590`; resource ID 6 at `0x80066598`.
- Descriptor field `+0` carries resource ID 5 into `0x8001E548`.
- Descriptor `+4` allocates an 84-byte-per-glyph cache; `+6` allocates 64-byte runtime records; `+8` allocates 44-byte draw records.
- The 64-byte records are a separate heap array initialized to `0xFF`; do not confuse them with raw font data.
- `0x80017940` initializes persistent descriptor `state+0x142C`; `0x80019D2C` later passes it to `0x8001E880`.
- `0x8001E880` builds 44-byte draw records and queues a callback through `0x80012F94`.

## Confirmed glyph-atlas upload

- `0x80020050` parses text via `0x8001F1CC`; when descriptor halfword `+0x22 == 1`, it calls `0x8001EBDC` to flush newly generated glyphs.
- `0x8001EBDC` reads the pending glyph count at runtime-object offset `+0x14` and pending entries as two halfwords per item from `+0x18`.
- Glyph slot index `g` maps to column `floor(g/18)` and row `g%18`.
- Upload rectangle: x = descriptor `+10 + column*3`; y = descriptor `+12 + row*14`; width = 3; height = 14 × the contiguous run length (clamped to the remaining slots in the 18-entry column).
- The source pointer addresses the 84-byte-per-glyph cache and advances by 84 bytes per glyph in a run.
- `0x80031348` is the wrapper used for the upload. It logs the exact string `LoadImage` (at executable VA `0x80011E68`), then dispatches to graphics-backend method at interface offset `+8` with the rectangle, operation argument `8`, and source pointer.
- PSY-Q docs define LoadImage rectangle coordinates in 16-bit framebuffer pixels; for 4bpp, the rectangle width is divided by four. Width 3 therefore means 12 pixels. Height 14 per glyph matches 84 bytes at 4bpp.
- Both observed initializers set upload base X=960, base Y=256. Actual wrapping and texture-page interpretation at the VRAM boundary remain open.

## Confirmed deferred glyph upload and ordering-table submission

- `0x8001E880` registers callback `0x8001EBDC` through `0x80012F94`, passing the renderer descriptor as callback argument.
- The effective callback address is confirmed by `lui a0,0x8002` followed by `addiu a0,a0,-0x1424`: `0x8001EBDC`, not `0x8002EBDC`.
- The callback queue is at `0x80063A10`: four entries, 12 bytes each, with callback pointer, argument, and state flags.
- `0x80012D80` invokes dispatcher `0x80012E94`, which invokes active callback entries through their stored function pointer.
- The queued callback `0x8001EBDC` is the glyph-atlas uploader: it batches pending glyphs into `LoadImage` rectangles and calls `0x80031348`.
- At `0x8002EA70`, call order is `0x8001E880` (build records and enqueue callback) → `0x80012D80` (dispatch callback, including LoadImage) → `0x80035250` (submit display ordering table).
- `0x80035250` reads the ordering-table pointer at display-object offset `+0x10` and calls `0x80031690`.
- `0x80031690` logs `DrawOTag(%08x)...` at executable VA `0x80011EBC`, then dispatches the ordering-table pointer to graphics-backend method `+24` through interface method pointer `+8`.
- The exact primitive type and packet layout represented by the text renderer's 44-byte draw records remain open.

## Confirmed 40-byte FT4 packet setup and geometry update

- Routine 0x80016268 is a directly referenced FT4 packet initializer. Direct call sites: 0x800187E8, 0x8001884C, 0x80029D68, 0x8002AF80, 0x8002D7BC, and 0x8002E6B8.
- All six observed call sites pass a1=0x3F4, a2=0x100, and a3=0x7FC4.
- 0x80016268 initializes two banks of eight 40-byte entries. It calls 0x80033E30 for each entry; that helper writes DMA tag length 9 and GP0 command 0x2C, confirming POLY_FT4.
- The initializer writes UV bytes into the four vertex records, writes the CLUT halfword at packet offset +0x0E from its local stack slot `sp+0x30`, and writes the TPage halfword at +0x16.
- The observed `a1=0x3F4` and `a2=0x100` produce TPage `0x001F`: TBX=15, TBY=1, TPF=0 (4bpp). Callers also load `a3=0x7FC4`, but routine `0x80016268` does not read `a3`; therefore `0x7FC4` is not a verified CLUT value. The source and meaning of the `sp+0x30` value remain open.
- Routine 0x80016448 is a geometry updater for eight 40-byte quad records. It updates the four vertex XY pairs at packet offsets +0x08/+0x0A, +0x10/+0x12, +0x18/+0x1A, and +0x20/+0x22, and copies the source colour bytes to packet offsets +4..+6.
- The updater selects one of two 0x140-byte banks using the result from 0x80034450 and uses eight 3-byte selector records beginning at 0x80053590.
- The outer routine 0x8002EA70 conditionally calls 0x80016448 for each of eight 0x2C8-byte display-state records, then separately builds text draw records through 0x8001E880, dispatches the glyph-upload callback, and submits the ordering table. This establishes that the 0x16448 quad-update path is not the text renderer's 44-byte draw-record builder.
- 0x80033DA0 is a DMA tag/link helper: it exchanges the upper tag-length byte between two leading words while preserving their low 24-bit link fields.
- The previously noted routine 0x80016708 also initializes 40-byte FT4 entries, but no direct JAL reference to it was found. Do not equate it with the directly referenced 0x80016268 path or claim it is reached without an indirect-call proof.
- These findings establish a separate FT4 graphics path; they do not resolve the primitive type or field meanings of the text renderer's 44-byte records.
### Separate FT4 graphics path

- Separate routine `0x80016708` allocates two banks of 40-byte packet entries and initializes them through `0x80033E30`: DMA tag length 9 words, GP0 command byte `0x2C`.
- GP0 `0x2C` is `POLY_FT4`, a textured quadrilateral. This confirms FT4 packets in a separate graphics path; no link from the text path to `0x80016708` has been established.
- The eight-record geometry/state path through `0x80016448` also remains distinct; it does not call `0x80033E30`.

### Confirmed VAB sound-bank setup and voice-index dispatch (separate from CD-XA)

### Dynamic DSE bank replacement and voice playback calls

- `0x80020C50` switches the currently loaded dynamic sound bank. It compares its requested mode (`$a0`) with global `0x8006659E` and returns without reloading when they match.
- If an old mode is active, it reads the current VAB ID from `0x8006659C` and calls `0x80013ED0`; that wrapper calls `0x8004D314`, whose implementation validates the ID, frees the matching VAB's sound-RAM allocation through `0x8004ECC4`, clears the bank slot and decrements the active VAB count. This is the `SsVabClose` path.
- It allocates a temporary `0x5000`-byte body buffer, uses persistent header buffer `0x800665AC` (the `DSE_VH` allocation), and loads one of two resource pairs:
  - requested mode 0: header resource ID 420 (`0x1A4`), body resource ID 421 (`0x1A5`);
  - requested mode 1: header resource ID 13 (`0x0D`), body resource ID 14 (`0x0E`).
- The function then calls `0x80013C58(DSE_VH, temporary_body, -1)`, saves the returned VAB ID at `0x8006659C`, saves the selected mode at `0x8006659E`, and frees the temporary body buffer. Thus resource IDs 13/14 and 420/421 are confirmed alternative dynamic VAB header/body pairs, not CD-XA extent IDs.
- Complete-executable direct callers of `0x80020C50`: `0x8001759C` supplies mode 1; `0x8002790C` supplies mode 0. The mode value is therefore selected by real game call sites, although the full higher-level trigger semantics remain open.

### Confirmed VAB voice-event dispatch through `SsUtKeyOn`

- `0x80048974` matches PsyQ `SsUtKeyOn(vabId, prog, tone, note, fine, voll, volr)`: the function consumes the four register arguments and three stack arguments in the seven-argument order documented by the PsyQ Run-Time Library Reference.
- `0x80020D38` is the game-facing wrapper. It reads the active DSE mode from `0x8006659E`, the VAB handle from `0x8006659C`, and the event index from `$a0`.
- Mode 0 accepts indices 0–23. It reads a two-byte program/tone pair from `0x8005AA5C + index*2`, supplies note 60 and fine pitch 0, and forwards the two caller-supplied volume values.
- Mode 1 accepts indices 0–33. Program/tone comes from `0x8005AA8C + index*2`; note comes from `0x8005AAF4 + index`; if either caller volume is `-1`, the corresponding default is read from `0x8005AAD0 + index`. Fine pitch is 0.
- Direct callers of `0x80020D38` are `0x8001BE28` and `0x8001C140`. Both pass index from their current event state and volume arguments `-1, -1`, so mode-1 playback uses the default-volume table. The precise semantic name of each table index and its eventual replacement filename are not yet established.
- The initial resource-11/12 VAB loaded by `0x80017028` is a separate bank: its returned ID is at `0x800665B0`. Do not merge that SSE bank with the switchable DSE bank at `0x8006659C`.

PsyQ API references: [SsVabOpenHead](https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=971), [SsVabTransBody](https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=973), [SsVabTransCompleted](https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=975), [SsUtKeyOn](https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=953), [SsVabClose](https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=969).
This path is relevant to mapping original sound events to replacement audio files, but it is not the CD-XA stream path.

- Startup routine `0x80016E6C` allocates named buffers using the strings at executable VAs `0x8001025C` (`SSE_VH`) and `0x80010264` (`DSE_VH`). The corresponding returned pointers are saved at globals `0x800665A4` and `0x800665AC`. The names are allocator/debug labels; they must not be used by themselves to infer which argument is the VAB header or body.
- The same routine allocates a `BOOT_LD` work buffer (`0x30000) and loads resource IDs 7–10 into it. IDs 7 and 8 use `0x800148FC`; IDs 9 and 10 use `0x8001479C`. Each result is passed to `0x80013560`. That helper parses an image descriptor through `0x80035330` and submits it through `0x80031348` (the established `LoadImage` wrapper): these four resource loads belong to an image-upload path, not the sound-bank transfer.
- Startup then loads resource ID 11 into the buffer at `0x800665A4` (the allocation labelled `SSE_VH`) and resource ID 12 into the `BOOT_LD` work buffer. At `0x80017028`, it calls `0x80013C58(a0=resource11_SSE_VH_header_buffer, a1=resource12_BOOT_LD_body_buffer, a2=-1)`. `0x80013C58` saves the incoming `$a1` as the body pointer, sets `$a1=-1` for `0x8004D394` (header open) while preserving `$a0` as the resource-11 header pointer, then passes the saved resource-12 body pointer and returned VAB ID to `0x8004D7F4` (body transfer). The actual argument order is recorded here because the allocator labels alone are misleading.
- `0x80013C58` performs a three-stage PsyQ VAB operation: `0x8004D394(addr, -1)`, then on success `0x8004D7F4(body_addr, returned_vab_id)`, then `0x8004D8B4(1)` if the transfer call returns the same VAB ID. The internal header routine `0x8004D424` checks the VAB header signature before registering the bank. This matches the documented `SsVabOpenHead` → `SsVabTransBody` → `SsVabTransCompleted(SS_IMMEDIATE)` sequence. The output VAB ID is saved at `0x800665B0`.
- Direct `JAL` callers of `0x80013C58` found by scanning the complete PS-X EXE: `0x80017028`, `0x800185F8`, `0x80020CF8`, `0x8002A490`, and `0x8002ABFC`. Only the startup caller at `0x80017028` has been argument-traced in this checkpoint; the other four caller contexts remain open.
- `0x80020D38` is a bank-aware voice/event dispatcher. It reads bank-mode state at `0x8006659E`: mode 0 accepts indices 0–23 and selects its parameter pair from the table at `0x8005AA5C`; mode 1 accepts indices 0–33 and uses the tables at `0x8005AA8C`, `0x8005AAD0`, and `0x8005AAF4`. It passes the selected parameters, bank handle at `0x8006659C`, and caller values to `0x80048974`. Its two direct callers are `0x8001BE28` and `0x8001C140`. The semantic mapping of each table index to a replacement filename and the precise caller argument meanings are still open.
- This identifies a second, non-XA sound path: sound-bank/voice events are selected by game logic and routed through the PsyQ sound library. For the port, preserve the bank/index/event mapping and playback behaviour, then route each identified event to a modern audio asset; do not port the VAB-to-SPU transfer machinery as a media decoder.

References for the PsyQ call identities and semantics: [Run-Time Library Reference, SsVabOpenHead](https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=971), [SsVabTransBody](https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=973), [SsVabTransCompleted](https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=975).

### Confirmed 57-entry XA channel/range selector and loop-control flags

- Corrected effective-address calculation: the relevant MIPS sequences use `LUI 0x8006` followed by `ADDIU ..., 0xAxxx`. Since `ADDIU` sign-extends its 16-bit immediate, these resolve to **`0x8005Axxx`**, not `0x8006Axxx`. Earlier table addresses in the VAB notes have been corrected accordingly.
- `0x800212D0` bounds the selector index to `0..56`, calls `0x80015578(0)` to obtain the first XA extent's base LBA, then reads a pair of 16-bit values from `0x8005ABD0 + index*4` and one channel byte from `0x8005AB94 + index`.
- The call to `0x80014438` is assembled as: `$a0 = baseLBA + (startUnit - 1)*8`; `$a1 = lengthUnit*8 - 0x20` (the subtraction is in the JAL delay slot); `$a2 = selected channel`; `$a3 = the selector's second caller argument`. `0x80014438` stores `$a3` at `0x80063AF0` for the state machine's flags.
- Channel groups in the table are: indices 0–13 → channel 0; 14–23 → channel 1; 24–33 → channel 2; 34–43 → channel 3; 44–56 → channel 4. There are four `lengthUnit=1` rows (indices 6, 9, 10, 13); the computed span is `-24` sectors. Treat those four as non-positive/invalid entries until their runtime meaning is established, not as playable streams.
- The other 53 rows have positive spans. They fit inside XA extent 0 (3,120 sectors): the maximum computed end offset is 3,088 sectors. Direct inspection of the supplied XA bytes in these windows confirms that the selected channel is present among the interleaved Form-2 audio sectors. The same windows also contain audio sectors for other channels; the `CdlSetfilter` channel is what selects the target channel from that interleaving. Across the positive windows, the selected audio-sector counts are channel 0=205, 1=239, 2=348, 3=350, 4=317.
- The range arithmetic has a 32-sector tail gap: the next row's start is 32 sectors after the preceding row's calculated end when rows are consecutive in a channel group. Do not strip this padding when building a replacement manifest; preserve the exact start/span formulas.

#### Raw 57-entry range table

The sector offset and span columns are relative to the first extent's base LBA. Formula: `sectorOffset=(startUnit-1)*8`, `sectorSpan=lengthUnit*8-32`.

| Index | Channel | Start unit | Length unit | Sector offset | Sector span |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 1 | 13 | 0 | 72 |
| 1 | 0 | 14 | 30 | 104 | 208 |
| 2 | 0 | 44 | 28 | 344 | 192 |
| 3 | 0 | 72 | 24 | 568 | 160 |
| 4 | 0 | 96 | 23 | 760 | 152 |
| 5 | 0 | 119 | 13 | 944 | 72 |
| 6 | 0 | 132 | 1 | 1048 | -24 |
| 7 | 0 | 133 | 40 | 1056 | 288 |
| 8 | 0 | 173 | 42 | 1376 | 304 |
| 9 | 0 | 215 | 1 | 1712 | -24 |
| 10 | 0 | 216 | 1 | 1720 | -24 |
| 11 | 0 | 217 | 18 | 1728 | 112 |
| 12 | 0 | 235 | 14 | 1872 | 80 |
| 13 | 0 | 249 | 1 | 1984 | -24 |
| 14 | 1 | 1 | 21 | 0 | 136 |
| 15 | 1 | 22 | 31 | 168 | 216 |
| 16 | 1 | 53 | 36 | 416 | 256 |
| 17 | 1 | 89 | 46 | 704 | 336 |
| 18 | 1 | 135 | 12 | 1072 | 64 |
| 19 | 1 | 147 | 34 | 1168 | 240 |
| 20 | 1 | 181 | 27 | 1440 | 184 |
| 21 | 1 | 208 | 12 | 1656 | 64 |
| 22 | 1 | 220 | 29 | 1752 | 200 |
| 23 | 1 | 249 | 31 | 1984 | 216 |
| 24 | 2 | 1 | 31 | 0 | 216 |
| 25 | 2 | 32 | 49 | 248 | 360 |
| 26 | 2 | 81 | 44 | 640 | 320 |
| 27 | 2 | 125 | 44 | 992 | 320 |
| 28 | 2 | 169 | 44 | 1344 | 320 |
| 29 | 2 | 213 | 40 | 1696 | 288 |
| 30 | 2 | 253 | 44 | 2016 | 320 |
| 31 | 2 | 297 | 44 | 2368 | 320 |
| 32 | 2 | 341 | 17 | 2720 | 104 |
| 33 | 2 | 358 | 31 | 2856 | 216 |
| 34 | 3 | 1 | 40 | 0 | 288 |
| 35 | 3 | 41 | 33 | 320 | 232 |
| 36 | 3 | 74 | 53 | 584 | 392 |
| 37 | 3 | 127 | 51 | 1008 | 376 |
| 38 | 3 | 178 | 46 | 1416 | 336 |
| 39 | 3 | 224 | 33 | 1784 | 232 |
| 40 | 3 | 257 | 48 | 2048 | 352 |
| 41 | 3 | 305 | 28 | 2432 | 192 |
| 42 | 3 | 333 | 29 | 2656 | 200 |
| 43 | 3 | 362 | 29 | 2888 | 200 |
| 44 | 4 | 1 | 29 | 0 | 200 |
| 45 | 4 | 30 | 44 | 232 | 320 |
| 46 | 4 | 74 | 21 | 584 | 136 |
| 47 | 4 | 95 | 44 | 752 | 320 |
| 48 | 4 | 139 | 27 | 1104 | 184 |
| 49 | 4 | 166 | 34 | 1320 | 240 |
| 50 | 4 | 200 | 34 | 1592 | 240 |
| 51 | 4 | 234 | 10 | 1864 | 48 |
| 52 | 4 | 244 | 25 | 1944 | 168 |
| 53 | 4 | 269 | 23 | 2144 | 152 |
| 54 | 4 | 292 | 30 | 2328 | 208 |
| 55 | 4 | 335 | 11 | 2672 | 56 |
| 56 | 4 | 346 | 37 | 2760 | 264 |

#### XA range-service stop, retry and loop behaviour

- `0x80014438` and `0x8001433C` both clear `SPUCNT.bit0` through `0x80047384(0,0,0)` during setup. State 7 of `0x80013F88` later sets it through `0x80047384(0,0,1)` immediately before issuing `CdlReadS` (`0x1B`).
- The flags word stored at `0x80063AF0` has at least two observed bits. **Bit `0x02` is loop control**: in state 11 (`0x800141B4`), when the reported current sector reaches/exceeds the configured end, bit 1 set increments `0x80063ADC` and returns to state 6 (`0x80014094`) to reissue `CdlSetloc` and restart the read. If bit 1 is clear, the state machine goes to state 21 and sends `CdlMute` (`0x0B`).
- On the non-loop terminal path, state 21 sends `CdlMute`; state 22 waits for completion (retrying Mute on the observed error status); state 23 sends `CdlPause` (`0x09`); state 24 waits for Pause completion and removes the registered `0x80013F88` callback through `0x8001300C`, then clears the stream-active flag at `0x80063AE0`.
- **Bit `0x01` selects a distinct seek path** after the initial `CdlSetloc`: state 7 branches to `CdlSeekL` (`0x15`) and states 25/26 instead of taking the normal `SPUCNT.bit0=1` → `CdlReadS` path. Its higher-level purpose is not yet identified; do not label it as ordinary playback or as a loop flag.
- The normal Mute/Pause/callback-removal terminal path has no call that clears `SPUCNT.bit0`. In the complete direct-call scan, the only `0x80047384` invocations are the state-7 enable and the two setup-time clears. Thus the examined state machine stops the CD command stream with Mute/Pause but does not itself clear the SPU CD-input bit on that path; whether another external/indirect cleanup path clears it remains open.
- Base-EXE-only scan found no direct callers, but raw overlays 1 and 3 contain seven `JAL 0x800212D0` sites and overlays 0–3 contain eight `JAL 0x8001433C` sites. See the overlay call-site checkpoint and `docs/XA_SELECTOR_MANIFEST.md`; the semantic mapping of dynamic event indices remains open.

#### Separate eight-entry SSE voice table

- `0x80021270` reads eight program/tone pairs from `0x8005AB68` and eight note values from `0x8005AB7C`, then calls `0x80048974` with the initial SSE bank handle at `0x800665B0`. The decoded pairs are `(0,0), (0,1), (1,0), (2,0), (3,0), (3,0), (4,0), (4,1)`; notes are `65,60,60,60,60,58,60,60`.
- No direct JAL caller for `0x80021270` was found. Its table contents and `SsUtKeyOn` call are confirmed, but its game-facing trigger remains open.

### Confirmed STR/MDEC video sequences interleaved with XA audio

- Re-scanned all 80,501 sectors of the supplied XA sidecar, including the user-data bytes of all 29,260 sectors with XA submode `0x48` (real-time Form 1). Every one of these sectors starts its 32-byte user-data header with status `0x0160` and type `0x8001`. The type is the STR/MDEC animation-sector signature, so the former generic “Form 1 data” classification is now superseded for these three extents: they are video-frame data.
- The 29,260 MDEC sectors occur only in XA extent entries 3, 4 and 5. Their ranges and complete frame sequences are:

| XA extent entry | Sidecar sector interval | MDEC sectors | Frames | Resolution | Interleaved XA audio sectors |
|---:|---:|---:|---:|---:|---:|
| 3 | `[32696, 46496)` | 12,075 | 1,380 | 304×208 | 1,725 |
| 4 | `[46496, 60296)` | 12,075 | 1,380 | 304×208 | 1,725 |
| 5 | `[60296, 66136)` | 5,110 | 584 | 304×208 | 730 |

- In each extent, MDEC frame numbering starts at 1 and runs continuously to the listed final frame number. Every parsed frame header declares its sector count; all declared sector offsets are present exactly once from 0 through count−1. No missing or incomplete frames were found in these three ranges.
- The 32-byte MDEC header fields parsed from each Form-1 sector's user data are: status (`u16`, `0x0160`), type (`u16`, `0x8001`), sector offset (`u16`), sectors per frame (`u16`), frame number (`u32`), frame size (`u32`), width (`u16`, 304), height (`u16`, 208), followed by three 32-bit header/reserved fields. Frame size values vary per frame; the decoder-free port needs the decoded movie assets and the game-facing trigger/timing semantics, not this MDEC payload.
- Each of the three extents also contains XA audio sectors with file 1/channel 1/submode `0x64` and coding byte `0x01`. Exact per-extent counts are 1,725 / 1,725 / 730, respectively. Their positions repeat every eight sectors: seven MDEC (`0x48`) sectors followed by one XA audio (`0x64`) sector. This confirms three interleaved video+audio sequences in the sidecar, not video-only Form-1 data.
- **Inferred, not yet confirmed:** the three extent entries likely correspond to three replaceable movie/audio clips, because their MDEC frame counters restart independently at 1 and the XA audio channel is co-interleaved within each range. Do not assign game titles/scene names or final MP4 filenames until the runtime trigger/callers are identified.
- **Port implication:** map each original movie sequence to a modern MP4 (H.264 video + AAC audio) while preserving the game event, start/stop, synchronization, and any loop/skip rules. Its interleaved XA audio should not be separately reimplemented as an XA decoder.

### Confirmed generic asynchronous CD data reader (not yet tied to MDEC clips)

- `0x80014E14` starts a generic sector-range transfer. Its arguments are `$a0 = range-table index` and `$a1 = destination RAM pointer`. It stores the index at `0x8006642C` and the destination at `0x80066438`/`0x8006643C`.
- The selected 8-byte range descriptor is read from `0x80063AF8 + index*8`: the first dword is shifted right by 11 and added to the base LBA at `0x80065AF8`; the second dword is stored as the remaining transfer length at `0x800664E8`. Exact unit/producer of this table remains open.
- `0x80014E14` installs `0x80014D18` in the PsyQ `CdReady` callback slot through `0x8003DEC8`, initializes the current sector-position tracker through `0x80041F10(-1)`, and sets its state at `0x800664DC` to 6.
- `0x80014D18` is the ready callback. It accepts callback status byte 1, obtains the current sector state with `0x80041F10(-1)`, copies the sector-position header via `0x8003E2B8` and converts it with `0x8003E440`, then copies sector user-data into the destination pointer. It transfers in 0x800-byte chunks (`CdGetSector` helper `0x8003E2B8` with 0x200 words) and advances the destination pointer/remaining byte count. On the final tail it copies the rounded-up word count, sends `CdlNop` (`0x09`), sets the data-reader state to 3, and clears the pending byte count.
- The data-reader state machine is `0x80014B48`; it is driven by wrapper `0x80014AD0` from the state/update wrapper at `0x80014A98`. Its confirmed read setup sequence is `CdlSetmode` (`0x0E`, mode byte `0xA0`) → `CdSync` polls → set location from the selected range → `CdlReadN` (`0x06`) → `CdSync` polling. This is a normal CD data-read path, not the XA audio `CdlReadS` sequence.
- The end/cleanup path disables the `CdReady` callback through `0x8003DEC8(0)`, sends `CdlPause` (`0x09`), and clears state at `0x800664DC`. The callback and state machine have their own status/error transitions; exact game-facing caller and higher-level semantics remain open.
- Queue dispatcher `0x80014F18` consumes 8-byte descriptors at `0x80066458`, with fields `{destination pointer:+0, resource/range index:+4, type:+6}`. Type 1 calls raw resource loader `0x8001479C`; type 3 calls compressed resource loader `0x800148FC`; type 4 configures the generic range reader using `0x80014E14`. Unsupported/other types take a separate diagnostic/skip path.
- Queue builder `0x80015148` copies up to 16 nonzero descriptors, optionally sorts by signed halfword `+4`, and calls `0x80014F18`. Its only direct JAL caller found in the complete PS-X EXE is `0x80017D10`; that caller builds two stack descriptors with type 2 and passes sort flag 0. Thus the one proven queue-builder caller does **not** establish a type-4 video transfer. The type-4 path exists in code, but a game-facing producer for it has not yet been found.
- The MDEC/STR sectors in XA extents 3–5 are confirmed separately. No instruction-level data-flow link has yet been established from those XA extents or the MDEC frame headers to `0x80063AF8`, `0x80014E14`, `0x80014D18`, or a type-4 queue descriptor. It is therefore only a possible delivery path, not a confirmed movie player.
- Direct-call xrefs: `0x80014E14` at `0x80014CA4` and `0x80014CD0`; `0x80014F18` at `0x80015128` and `0x80015280`; `0x80015148` at `0x80017D10`. Callback registration of `0x80014D18` is via function pointer at `0x80014E1C` / setter call, rather than a direct JAL callback invocation.

### Working Designs release: why the English build may expose 11 movie clips

- The English North American release is `Vanguard Bandits` (Working Designs; product ID `SLUS-01070`), corresponding to the Japanese release known as `Epica Stella`.
- The Working Designs in-game unlock structure documents the normal opening plus nine alternate opening-movie bloopers. The nine bloopers unlock across story-route completions: Ruin unlocks normal and Bloopers 1–3; the Sadira Empire route unlocks Bloopers 4–8; the bad Kingdom ending unlocks Blooper 9. A contemporary-style fan guide describes the blooper variants as changing the opening-song lyrics; Blooper 9 changes the whole theme/song performance.
- The walkthrough reward list also names a separate `Introduction movie` in the Ruin-branch unlock set. This gives a plausible logical accounting of 11 movie entries: normal opening + Bloopers 1–9 + Introduction movie.
- **Important boundary:** this is a strong explanation of the 11 logical movie entries, not yet a byte-level proof that the US disc has exactly 11 independent MDEC streams. The current supplied archive is the Japanese `Epica Stella` set only; its confirmed XA payload has three MDEC sequences. To prove the US physical-file/sector layout, inspect the actual `SLUS-01070` disc image and compare its XA extents, MDEC frame headers, and movie-selection tables. Do not infer the physical layout from the unlock list alone.
- References: [Vanguard Bandits walkthrough — route rewards and Bloopers 1–9](https://gamefaqs.gamespot.com/ps/199182-vanguard-bandits/faqs/9149); [RPGClassics Vanguard Bandits shrine — Opening Movie option and lyric changes](https://shrines.rpgclassics.com/psx/vanguard/starting.shtml); [GameFAQs release data — US Working Designs release / SLUS-01070](https://gamefaqs.gamespot.com/ps/199182-vanguard-bandits/data).

### Region-specific vocal recordings, bonus XA audio and opening-video variant changes

- Public credit records and soundtrack/gamerip listings establish two separately recorded language versions of the main vocal songs:
  - `Believe My Heart`: Japanese vocal by Yuko Nagashima, Japanese lyrics by Kōji Niikura; English vocal by Jennifer Stigile, English lyrics by Victor Ireland. Composition remains by Kōji Niikura. Published rip durations are about 1:36 (Japanese) and 1:34 (English).
  - `Together`: Japanese vocal by Ai Maeda, Japanese lyrics by Chiyomaru Shikura; English vocal by Shiya Almeda, English lyrics by Victor Ireland. Composition/arrangement remain by Chiyomaru Shikura. Published rip durations are about 3:08 (Japanese) and 3:06 (English).
- `Tomorrow to Start` is credited to Yukiko Mannaka, with lyrics by Chiyomaru Shikura and composition by Masafumi Takada; the examined US credits do not list a separate English lyricist or second vocalist for this song. Current best interpretation: this track was retained rather than re-recorded into English, but verify against extracted audio before treating it as definitive.
- The published 34-track Japanese soundtrack lists the two `Believe My Heart` versions, `TOGETHER`, short `TOGETHER`, `At the End of the Battle`, `The Future`, and the main instrumental score through `Tomorrow to Start`. A separate 36-file game-rip listing includes the English recordings of `Believe My Heart` and `Together` alongside Japanese variants. This supports a localized-vocal change rather than wholesale replacement/recomposition of the instrumental score.
- A fan-maintained XA audio list for the North American game names additional XA materials: `Believe My Heart (Blooper version)`, `The Final Battle`, `2nd Title Screen Theme`, `Promotional Video Song`, `Tomorrow` (Empire ending) and `Bells` (Ruin ending). These are reported asset labels, not verified descriptions of their spoken content. In particular, do not repeat the list's Faulkner/Bastion dialogue claim as a property of any video: the user watched all 11 North American video entries and confirms that none contains spoken commentary/dialogue.
- An English walkthrough lists unlock rewards: Cecilia Empire unlocks `Believe`, `Together`, `The Battle`, `Tomorrow`; the good Kingdom ending unlocks `Ballad`, `Fanfare`, `Bells`; Ruin unlocks normal opening, Bloopers 1–3 and Introduction Movie; Sadira Empire unlocks Bloopers 4–8; bad Kingdom unlocks Blooper 9.
- The user-provided North American BIN/XA inspector screenshot shows 13 audio objects, IDs `[5]–[17]`, before 11 video objects, IDs `[18]–[28]`. The audio objects include durations `0:04, 0:04, 0:12, 0:59, 0:47, 1:29, 3:03, 3:11, 2:51, 2:48, 2:58, 0:32, 0:38`. These durations are useful cross-check keys, but exact mapping of each object ID to a named song is **open**; do not assign titles purely by nearest duration.
- A Japanese-version comparison note in an English mini-FAQ says the Japanese version has an advertisement-style second opening showing key scenes, and that this second opening was omitted from the Working Designs English version. The North American guide's unlock table and the user's screenshot support an 11-video logical set of normal opening + Bloopers 1–9 + Introduction Movie. This is a high-confidence logical accounting, but the per-index video-to-name mapping still needs frame-level verification.
- The 34-track Japanese OST/gamerip tracklists and English game's extra XA materials should not be conflated: the former lists the musical score and language versions of songs; the latter includes bonus/title/video-associated XA audio objects and ending unlock assets.

#### Source references

- Credits / performer and lyric attribution: https://www.mobygames.com/game/14170/vanguard-bandits/credits/playstation/ ; https://yappari.info/vanguard-bandits/
- Japanese original soundtrack tracklist and timings: https://downloads.khinsider.com/game-soundtracks/album/epica-stella
- Game-rip tracklist with Japanese and English versions: https://downloads.khinsider.com/game-soundtracks/album/vanguard-bandits
- XA bonus-audio list: https://shrines.rpgclassics.com/psx/vanguard/downloads.shtml
- Branch unlocks and video/music rewards: https://gamefaqs.gamespot.com/ps/199182-vanguard-bandits/faqs/8384 ; https://gamefaqs.gamespot.com/ps/199182-vanguard-bandits/faqs/9149
- Reported removal of the Japanese promotional second opening: https://gamefaqs.gamespot.com/ps/199182-vanguard-bandits/faqs/4486

### Correction: no spoken commentary in any of the 11 video entries

- The earlier note describing `The Final Battle` as `Together` with Faulkner/Bastion dialogue was an unsupported embellishment from a fan-maintained XA list. It must not be used as a confirmed content description and has been removed.
- The user explicitly confirms after watching all 11 North American BIN video entries that **none** contains spoken commentary or dialogue by Faulkner, Bastion, or other characters.
- Keep the user's direct inspection separate from the fan-maintained audio-item labels. The label `The Final Battle` may remain as a reported standalone XA audio label, but no speech/dialogue content is established by that label.

### User-verified comparison of the 11 North American video entries

- The user has personally watched all 11 video entries in the North American BIN and confirms that the visual footage is essentially unchanged; the principal difference is the vocal performance/audio, not a materially different set of visual scenes.
- Treat this direct viewing as the current comparison result. Do not describe the 11 entries as 11 newly created visual sequences, and do not infer substantial picture-content changes from the blooper/unlock labels alone.
- For future restoration, prioritize identifying and restoring the distinct vocal/audio versions while preserving the matching visual sequence. This note does not yet assign individual XA audio IDs to song names; the user explicitly paused that mapping.

## 2026-12-09 checkpoint: object-bound VAB loading and dynamic voice events

### Confirmed

- Re-opened the supplied archive and disassembled the PS-X EXE call sites. Resource-pair byte checks in `EPICA.BIN` confirm VAB header magic `70 42 41 56` (little-endian `VABp`) at resource IDs 11 (size `0x1420`), 13 (`0x3A20`) and 420 (`0x3E20`). Their paired body resources are IDs 12 (`0x6340`), 14 (`0x53360`) and 421 (`0x51190`). Resources 413–415 begin with a different six-entry descriptor-like prefix; do not identify them as VAB headers.
- `0x800210C8(index)` reads a 16-bit base resource ID from runtime table `0x8005AB28 + index*2`, stores the base at `0x80066678`, writes the consecutive triplet `{base, base+1, base+2}` at `0x80066678..+4`, and returns that pointer. Direct callers are `0x800185B8` (index from `lhu 8($s3)`), `0x8002A450` (literal index 3), and `0x8002ABBC` (literal index 0). The source is static executable data at VA `0x8005AB28` (file offset `0x4B328`), containing exactly 32 halfwords: [422, 424, 426, 428, 422, 422, 422, 430, 432, 434, 436, 438, 440, 442, 444, 446, 448, 450, 452, 454, 456, 458, 460, 462, 464, 466, 468, 470, 472, 474, 476, 477]. The first 30 entries select base IDs 422–474 (mostly shared pairs); entries 30 and 31 select 476 and 477. The returned triplet is still written to runtime scratch `0x80066678`.
- The VAB load inside `0x80017D3C` is part of a caller-confirmed initialization chain: `0x80019B8C` → `0x80017530` → `0x80017650` → `0x80017D3C`. In `0x80017D3C`, the selector is read from `lhu 8($s3)`; its triplet is obtained through `0x800210C8`; triplet[0] is loaded through compressed resource loader `0x800148FC`, triplet[1] through raw loader `0x8001479C`. The VAB header pointer is computed as `buffer + 4 * word[buffer+4]`, then passed with the body pointer and `-1` to `0x80013C58`. The returned VAB ID is stored at object offset `+0x13C6`. A separate call to `0x80013CC8` stores its return at `+0x13C4`; resources 476 and 477 are subsequently loaded through `0x800148FC`. Do not assign these resource IDs to named sounds without the runtime table and asset mapping.
- `0x8002A3C0` is called from `0x80029C08` (inside `0x80029BD8`). It chooses raw resource ID 414 when the input record's halfword at `+8` is in `[12,23)` or `[36,44)`; chooses 415 when it is `>=46`; otherwise chooses 413. It loads the chosen resource at object `0x800666F0 + 0x98`, then calls `0x800210C8(3)`, loads triplet[0] compressed and triplet[1] raw, and opens a VAB through `0x80013C58`; the returned VAB ID is stored at object offset `+0x0C`. This branch also calls `0x80013CC8` and `0x80015298`. The meaning of resources 413–415 and of triplet index 3 remains open.
- `0x8002AB70` is called at `0x8002AA90` from initializer `0x8002AA0C`, itself called at `0x8002A81C`. It loads resource 417 raw at object offset `+0x36E8`, calls `0x800210C8(0)`, loads triplet[0] compressed and triplet[1] raw, opens a VAB through `0x80013C58`, and stores the VAB ID at object offset `+0x12`. It also calls `0x80013CC8` and `0x80015298`. This is a separate object-owned VAB instance, not the switchable DSE handle at `0x8006659C`.
- The two direct callers of voice dispatcher `0x80020D38` remain `0x8001BE28` and `0x8001C140`. Both pass index `$s7` and volume arguments `-1,-1`. The index is not a hard-coded immediate: the first site receives it from a per-event lookup, where the signed displacement read at `0x8001BDE0` selects a stack-local record and `0x8001BDEC` loads its byte at offset `+0x28`. The second site dispatches the same saved index from a later state branch. The mode-dependent index-to-program/tone/default-volume tables are documented above; mapping those indices to external asset filenames remains open.
- The mode switch call sites for `0x80020C50` are `0x8001759C` (mode 1) and `0x8002790C` (mode 0). Mode 1 loads VAB resources 13/14; mode 0 loads 420/421. This confirms two real caller-selected DSE configurations, separate from the object-owned VAB setups above.

### Inferred

- `0x800210C8` is a resource-group selector, not the voice-event selector: its callers provide triplet indices 0, 3, or a record-derived index, while `0x80020D38` accepts the final voice-event index. Keep these ID domains distinct in the future manifest.

### Open

- Continue mapping each static group selector to its actual resource payload and establish where triplet[2] is consumed. In the reconstructed LZSS output, each base resource 422–474 has a `VABp` header at `4 * word[+4]`; the final table entries 476/477 do not match that signature at the same calculated offset.
- Establish the semantic role of resources 413–415, 417, 476 and 477, and the higher-level object/state names for the `0x17D3C`, `0x2A3C0`, and `0x2AB70` paths.
- Do not infer named audio tracks or filenames from resource numbers alone.

## 2026-12-09 checkpoint: XA callback queue and CD-ROM state machine

### Confirmed

- `0x80014438(start_lba, span, channel, flags)` stores the range at globals `0x80063AD0` (start), `0x80063AD4` (end = start + span), `0x80063AD8` (current position), the filter channel at `0x80063AE8`, and flags at `0x80063AF0`. It resets loop counter `0x80063ADC`, calls `0x80047384` and `0x80014598(112)`, sets state `0x80063AE4=0`, and marks active `0x80063AE0=1`.
- On first activation, `0x80014438` registers callback `0x80013F88` via `0x80012F1C`, passing argument 0 and `$a2=1`. The registration helper writes one of four 12-byte entries at `0x800639E0`: function pointer, argument, flags. `$a2=1` causes flags value 3 (active + persistent). It avoids duplicate registration while active.
- Generic dispatcher `0x80012E94(queue_base)` walks four 12-byte entries, calls an active function pointer with its stored argument through `jalr`, and clears the entry after the call only when flag bit 1 (persistent) is not set. Its guard is global byte `0x80063AA0`.
- The XA callback queue at `0x800639E0` is dispatched by helper `0x80013AE4`, which calls `0x80012E94(0x800639E0)` at `0x80013AF0`. A separate queue at `0x80063A10` is dispatched from `0x80012D80` at `0x80012DF0`; do not conflate the two queues. The direct/indirect scheduling root for `0x80013AE4` remains unlocated: no direct `JAL` caller or literal pointer to that address was found in the executable.
- Callback removal helper `0x8001300C(function)` searches `0x800639E0` and clears the matching entry's flags. `0x80013F88` is registered by the XA setup path and removed by its terminal branch. The separate stop helper `0x80014560` also removes `0x80013F88`, sends command 9 through `0x8003E14C`, and clears active state; it has no direct `JAL` callers in the executable.
- `0x80013F88` reads phase `0x80063AE4`, obtains the current CD response through `0x8003DE74(1, &stack[0x18])`, bounds the phase to 0–26, and dispatches through the 27-entry address table at VA `0x8001002C`. This is a true indirect phase table (`jr`), not a direct-call chain.
- The phase actions map to PsyQ CD-ROM primitive command IDs: phase 0 issues `CdlSetmode` (14) with parameter byte `0xC8`; phase 2 issues `CdlSetfilter` (13) with `{file=1, channel=0x80063AE8}`; phase 4 issues `CdlDemute` (12); phase 6 converts start LBA to a location and issues `CdlSetloc` (2); phase 7 either issues `CdlSeekL` (21) when flags bit 0 is set, or calls `0x80047384` then issues `CdlReadS` (27); phase 9 checks response byte bit `0x20` before advancing; phase 10 issues `CdlGetlocL` (16) and phase 11 polls the current position through `0x8003E440`.
- At the end boundary, phase 11 either restarts phase 6 when flags bit 1 is set (incrementing loop counter `0x80063ADC`), or enters the terminal branch: phase 21 sends `CdlMute` (11), phase 23 sends `CdlPause` (9), and phase 24 waits for completion, removes callback `0x80013F88` via `0x8001300C`, and clears active global `0x80063AE0`. Phase 25 is the alternate seek completion route selected by flags bit 0; phase 26 sets active state to 2.
- The command names/numbers above match the PsyQ Run-Time Library Reference, Table 10-1: https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=677. The executable evidence remains the actual command immediates and argument construction at `0x80013F88`.
- Static xrefs remain a hard boundary: `0x80014438` has one direct caller, `0x80021338`, inside the selector routine `0x800212D0`; `0x800212D0` itself has no direct `JAL` caller. `0x8001433C` also has no direct `JAL` caller. Therefore the setup/stream/stop machinery is documented, but its game-facing runtime entry path is not yet proven.

### Inferred

- The registered callback is designed to poll the CD command result and current LBA repeatedly while the selected file/channel stream runs; this follows from its persistent queue flag, phase polling and `CdlReadS`/`CdlGetlocL` sequence. Whether the XA-specific dispatch helper `0x80013AE4` is actually reached in a normal game session remains open.

### Open

- `0x80013AE4` scheduling is resolved by the event-4 callback registration documented in the next checkpoint. The remaining open item is the game-facing caller or indirect entry to `0x800212D0`.
- Trace every write to `0x80063AF0` and `0x80063AE0`, including the source of flags bits 0 and 1.
- Confirm the `SPUCNT.bit0` set/clear lifecycle across successful completion, error, cancellation and callback removal; the examined terminal branch sends `CdlMute`/`CdlPause` and removes the callback but does not itself show the bit being cleared.
- Establish whether `0x8001433C` is an unused alternate setup path or reached through a non-direct mechanism.
Checkpoint commits for the XA callback/state-machine work: `docs/HANDOFF.md` — `a481d0f8fe59d001c41d5ff0f54538da42769506`; `docs/RESEARCH_STATUS.md` — `8dd2a5aa7dc071e337046d7e5f21a8af16b5aaa2`. The next concrete target is to locate the scheduling root for `0x80013AE4` and any indirect/runtime caller of `0x800212D0`, then trace writers of `0x80063AF0`/`0x80063AE0` and `SPUCNT.bit0` cleanup.

## 2026-12-09 checkpoint: XA callback scheduler root and SPUCNT flag audit

### Confirmed

- `0x80013AE4` is registered indirectly, not called by a static `JAL`. Initialization function `0x80013088` clears the four callback flags in each of queues `0x80063A10` and `0x800639E0`, then constructs callback address `0x80013AE4` at `0x800130C0–0x800130C8` and calls wrapper `0x800421C0`.
- `0x800421C0` loads the platform/service interface pointer from global `0x80062EA4`, loads its method pointer at interface offset `+0x14`, and calls it with `$a0=4`, `$a1=0x80013AE4`. This confirms registration of the function under service event/type 4. The semantic name and cadence of type 4 are not identified by the executable-only evidence. All executable references to `0x80062EA4` are reads in wrappers `0x80042130`–`0x80042254` and setup code `0x80042364` / `0x80042374`; no store/initializer for this interface pointer or its method table is present in the PS-X EXE.
- `0x80013088` is on the real boot path: PS-X entry `0x80042D24` calls `0x80012B14` at `0x80042DC0`; `0x80012B14` calls `0x80013088` at `0x80012B54`. It is also called during a second initialization path from `0x80012CE8` inside `0x80012BE4`.
- The service callback `0x80013AE4` invokes `0x80012E94(0x800639E0)` at `0x80013AF0`, then increments counter global `0x8005354C`. The only other executable read found is at `0x80017554`; that code masks the counter with `0x1FF` and uses it as a loop-iteration bound at `0x8001756C–0x80017584` before the mode-1 DSE-bank switch. Thus the counter has a real consumer, but its time unit/cadence is not established. This supersedes the earlier open statement that no scheduling root for `0x80013AE4` was found.
- The event-4 registration is distinct from the ordinary update-queue dispatch in `0x80012D80`, which calls `0x80012E94(0x80063A10)`. The two four-entry queues remain independent.
- `0x80063AF0` flag writes found in the complete executable are: setup stores caller `$a3` at `0x800143F4` (`0x8001433C`) or `0x800144B0` (`0x80014438`); helper `0x800144E8` clears bit 0 by `flags & 0xFFFE` at `0x80014508`. Bit 1 is read at `0x80014224` for loop/restart. The setup argument is preserved as the state-machine flags word.
- `0x80063AE0` active-state writes are: set 1 at `0x80014410` / `0x800144CC`; set 2 at `0x80014318` when the state machine reaches phase 26; clear at `0x800142E0` on the terminal phase path and at `0x8001458C` in stop helper `0x80014560`. `0x800144E8` can re-arm it to 1 at `0x80014544` while redirecting phase 26→7 or 25→5.
- `0x80063AE4` phase writes are: setup clear at `0x800143E8` / `0x800144A4`; state-machine next-phase store at `0x80014320`; helper transitions 26→7 (`0x80014524`) and 25→5 (`0x8001453C`); helper `0x80014550` sets phase 20 at `0x8001455C`. Filter channel stores remain `$a2` to `0x80063AE8` at `0x800143E0` / `0x80014494`.
- `0x80047384` is the only game-side helper found that modifies `SPUCNT.bit0` through operation flag `0x200` in `0x800501A4`. It translates `(a0=0,a1=0,a2)` into a halfword RMW of hardware address `*(u32*)0x800631E8 + 0x1AA` (base `0x1F801C00`, therefore `0x1F801DAA`): `a2=1` sets bit 0; `a2=0` clears bit 0.
- Complete-executable direct callers of `0x80047384` are exactly `0x80014124`, `0x800143C4`, and `0x80014480`. At `0x80014124`, state 7 passes `(0,0,1)` immediately before `CdlReadS` at `0x8001412C`. The two setup functions pass `(0,0,0)` at `0x800143C4` and `0x80014480`, clearing CD input before configuring a new stream.
- The ordinary terminal path in `0x80013F88` sends `CdlMute` at `0x80014270`, `CdlPause` at `0x800142A8`, removes callback `0x80013F88` at `0x800142D0`, and clears active state at `0x800142E0`. Stop helper `0x80014560` removes the callback at `0x8001456C`, sends Pause at `0x8001457C`, and clears active at `0x8001458C`. Neither path calls `0x80047384(0,0,0)` or otherwise explicitly clears `SPUCNT.bit0` in the examined executable code.

### Inferred

- The event-4 platform callback invokes the XA callback queue whenever the external service delivers that event. This provides the scheduler infrastructure needed to poll `0x80013F88` after `0x80014438` registers it; the precise event cadence is still unknown.
- Since setup clears `SPUCNT.bit0` and the read-start path sets it, while the two examined stop paths omit the matching clear operation, the register may remain enabled after a completed/stopped XA stream unless the CD-ROM command or external platform service changes it. Do not treat Mute/Pause as proof that the SPU control bit is cleared.

### Open

- Identify the semantic name and cadence of platform interface event 4 (`0x800421C0` → vtable method `+0x14`).
- Resolve the game-facing caller or indirect entry to `0x800212D0`; the scheduler is now established, but no proven stream setup producer has yet been connected to it.
- Check whether the event-4 callback or CD command completion causes any out-of-line SPUCNT cleanup not visible in the PS-X EXE. The code-side stop helpers themselves do not clear bit 0.
- Establish whether alternate range setup `0x8001433C` is used by any non-direct path.
## 2026-12-09 checkpoint: callback slot registry behind the XA scheduler

### Confirmed

- Corrected the interpretation of `0x800421C0`: it is not merely an unknown external event API. Constructor/setup code at `0x80042360` stores the address returned by `0x800429E0` (`0x80042BAC`) into interface object field `+0x14` at global object pointer `0x80062EA4`. Wrapper `0x800421C0` calls this internal method with `$a0=4` and `$a1=0x80013AE4`.
- `0x80042BAC(index, callback)` is a callback-slot register/unregister function. It uses an eight-entry pointer table at `0x80062EF8 + index*4` and a status/control word reached through the pointer stored at global `0x80062EF4`. For nonzero callback it writes the function pointer into the selected slot and sets bit `(index+16)` plus global-enable bit `0x00800000` in the control word. For callback 0 it clears the selected pointer and clears that slot-enable bit. It returns the previous slot pointer.
- Therefore the call from `0x80013088` registers `0x80013AE4` in local callback slot 4 (`0x80062EF8 + 0x10`), not a proven named BIOS event. Earlier wording 'platform event/type 4' is superseded by this more precise description: local callback slot 4 in the internal event/interrupt callback table.
- `0x800429E0` initializes the eight-pointer table at `0x80062EF8` to zero, clears the pointed-to control word through `0x80062EF4`, and registers `0x80042A2C` in callback slot 3 via `0x80042160` (`$a0=3`, `$a1=0x80042A2C`). The `0x80042160` wrapper invokes interface method `+0x08`.
- `0x80042A2C` is the internal pending-callback dispatcher. It reads the control word through `0x80062EF4`, extracts pending bits 24–30, and for each set bit `i` (0–6) clears that pending bit before calling the handler pointer at `0x80062EF8 + 4*i` through `jalr`. Slot 4's registered handler is `0x80013AE4`; it dispatches the XA queue `0x800639E0` and increments counter `0x8005354C`.
- Callback registration is layered: boot init `0x80013088` → wrapper `0x800421C0` → local register method `0x80042BAC` stores `0x80013AE4` in slot 4; separately, `0x800429E0` → wrapper `0x80042160` installs dispatcher `0x80042A2C` in slot 3. The actual producer of the pending high-byte bit for slot 4 and the mechanism that invokes slot-3 dispatcher remain open.
- Global pointers `0x80062EA4` (interface object) and `0x80062EF4` (control-word pointer) are read in this code path, but no direct store/initializer to either global has been found in the PS-X EXE. The method `+0x14` at runtime is nevertheless established by the internal setup store at `0x8004236C`.

### Inferred

- The slot registry is an interrupt/event callback layer: handler execution is gated by pending bits in the high byte of the control word, and slot enables are stored in the corresponding lower control bits. The exact upstream producer of those pending bits is not established by this executable-only trace.

### Open

- Identify which runtime source sets pending bit 28 for local slot 4, and how/when the slot-3 dispatcher `0x80042A2C` is invoked.
- Trace initialization of the pointers at `0x80062EA4` and `0x80062EF4` beyond the code that consumes them; determine whether the host interface or interrupt service is supplied by another runtime component.
- The game-facing incoming path to XA selector `0x800212D0` remains unresolved; registering the queue dispatcher does not itself populate that queue with an XA stream.
Callback-slot follow-up commits: `docs/HANDOFF.md` — `6ce95d98d9214f17c303322649e9f7448f79437f`; `docs/RESEARCH_STATUS.md` — `3f02a373e96b3436c8a588d66b12d8b6ddf2dad5`.

## 2026-12-09 correction: the callback slot is DMA4/SPU, not a generic event

### Confirmed from PS-X EXE data and MIPS code

- Static data at `0x80062EA4` contains pointer `0x80062E84`, the local interrupt-interface method table. The adjacent hardware pointers are initialized in the EXE: `0x80062EA8 = 0x1F801070` (`I_STAT`), `0x80062EAC = 0x1F801074` (`I_MASK`), `0x80062EB0 = 0x1F8010F0` (`DPCR`), and `0x80062EF4 = 0x1F8010F4` (`DICR`). This supersedes the earlier statement that these pointer globals had no EXE initializer.
- The method at interface offset `+0x08` is `0x8004256C`; it registers/unregisters handlers in the CPU IRQ callback array at `0x80061E20 + irq_index*4` and updates the CPU `I_MASK` through `0x80062EAC`. The wrapper is `0x80042160`.
- The method at interface offset `+0x14` is `0x80042BAC`, installed by `0x800422C4` at `0x8004236C`; it registers/unregisters per-DMA-channel callbacks in the eight-slot table at `0x80062EF8 + dma_channel*4` and updates DICR at the address pointed to by `0x80062EF4`. The wrapper is `0x800421C0`.
- `0x800429E0` initializes the DMA callback table (`0x80062EF8`, eight 32-bit slots), clears DICR, then registers `0x80042A2C` for CPU IRQ index 3 by calling `0x80042160(3, 0x80042A2C)`. CPU IRQ index 3 is the DMA-controller IRQ. The IRQ callback dispatcher is thus installed from the actual interrupt-subsystem initialization path, not guessed from a `JAL` to `0x80042A2C`.
- `0x80042A2C` reads DICR through `0x80062EF4`, tests bits 24–30, acknowledges each pending channel flag by writing its bit back (write-one-to-clear), and dispatches the corresponding per-channel handler through the slot table at `0x80062EF8 + index*4`.
- `0x80013088` calls `0x800421C0(4, 0x80013AE4)`. Since this is the `0x80042BAC` DMA callback method, this registers `0x80013AE4` specifically for DMA channel 4. The method sets DICR channel-4 mask bit 20 and master-enable bit 23. The corresponding completion flag is DICR bit 28.
- `0x80013AE4` is therefore the DMA4 completion callback. It dispatches the four-entry deferred callback queue at `0x800639E0` and increments `0x8005354C`. The queue is not a generic periodic/platform event queue: callbacks in it execute when the DMA4 handler dispatches them after a channel-4 interrupt.
- `0x80014438` registers `0x80013F88` into `0x800639E0` through `0x80012F1C`. Consequently the XA range state machine is queued to run from the DMA4 completion callback path. Keep this scheduling relationship separate from the audio data route itself: the state machine's `CdlReadS` + `SPUCNT.bit0` sequence routes decoded XA audio directly from the CD-ROM to the SPU CD input; it is not the SPU RAM DMA4 payload transfer.
- The hardware register interpretation is cross-checked against the PS1 DMA map: `0x1F8010F4` is DICR; bits 16–22 are channel IRQ masks, bit 23 is master enable, bits 24–30 are per-channel interrupt flags; DMA channel 4 is SPU. References: https://psx-spx.consoledev.net/psx-spx.pdf#page=119 and https://psx-spx.consoledev.net/dev/ps1/system/dmachannels/ .

### Inferred

- The code deliberately uses DMA4 completion as the dispatch point for deferred work in `0x800639E0`; this is the execution context in which the registered XA range-state callback `0x80013F88` will be advanced. The specific SPU DMA transfer or game event that provides that trigger in an actual session is not yet identified.

### Open

- Trace the concrete DMA4 transfer producers/callers and determine which transfers trigger `0x80013AE4` while the range-state callback is queued.
- Locate the game-facing caller or indirect/runtime entry to XA selector `0x800212D0`; scheduler and DMA4 callback path are now established, but the code that actually starts a range is not.
- Determine whether any external completion/error route clears `SPUCNT.bit0` after normal stop/cancel; the two examined code-side stop paths do not call the bit-clear helper.
- Find a non-direct/runtime caller for alternate range setup `0x8001433C`, if one exists.
## 2026-12-09 checkpoint: confirmed DMA4 producer in VAB body transfer

### Confirmed

- Complete-executable direct JAL xrefs show that `0x8004E2A8` has exactly one caller, `0x8004FFDC`; `0x8004FFB4` has exactly one caller, `0x8004D864`; `0x8004D7F4` is called by the VAB wrapper `0x80013C8C` inside `0x80013C58`.
- The VAB body transfer path is therefore: `0x80013C58` → `0x8004D7F4` → `0x8004FFB4` → `0x8004E2A8` → `0x8004E028`.
- At `0x8004D848`, the body-transfer routine calls `0x80050074(0)`. This stores zero in transfer-state global `0x80063204` (and zero in `0x80063178`). `0x8004E2A8` tests `0x80063204` at entry; when zero, it performs the hardware-transfer path. The alternate nonzero-state branch calls `0x8004DD04` and is not the path selected by this VAB body-transfer setup.
- `0x8004FFB4` caps its `$a1` length to `0x7EFF0` if necessary, then calls `0x8004E2A8` with the body source pointer in `$a0` and the transfer size in `$a1`.
- `0x8004E2A8` performs `0x8004E028` operations 2, 1, and 3. Operation 3 receives the source pointer and size; `0x8004E028` writes DMA4 MADR at `0x1F8010C0`, BCR at `0x1F8010C4` (ceil(bytes/64) blocks, with low halfword `0x10`), and starts CHCR at `0x1F8010C8` with control word `0x01000200` or `0x01000201` depending on global `0x80063238`. The DMA4 register base pointers are the statically initialized globals `0x800631EC`, `0x800631F0`, and `0x800631F4`.
- `0x80013C58` calls `0x8004D8B4(1)` after `0x8004D7F4` returns the expected VAB ID. `0x8004D8B4` calls `0x800500A4(1)`, which polls the BIOS event handle stored at `0x80063170` using BIOS B(0x0B) (`TestEvent`). The handle is opened by `0x8004DA1C` with event class `0xF0000009`, spec `0x20`, mode `0x2000`. This is a separate completion/event wait from the DMA4 DICR/IRQ3 callback chain; do not conflate the two interrupt mechanisms.
- Thus normal VAB header/body loading through `SsVabOpenHead`/`SsVabTransBody` contains a confirmed DMA4 start, which can generate the DMA4 completion handled by `0x80013AE4`. That handler dispatches the deferred callback queue `0x800639E0`, where `0x80014438` registers the XA range state machine `0x80013F88`. This gives a concrete DMA4 producer for the XA callback scheduler, even though the audio payload route remains the separate CD-ROM `CdlReadS` + `SPUCNT.bit0` path.
- The separate optional uploader `0x8004FC44` is called only from `0x8004F264` at `0x8004F6C0`. `0x8004F264` reaches it only when input record field `+4` carries bit `0x100`. Known direct writers/callers of that field still do not establish this condition: `0x800492D4` has only two direct callers (`0x80013BE4` supplies +1; `0x800464F0` supplies an unsigned byte), so the optional upload branch remains unproven reachable.
- `0x8004E32C` is a second helper that also emits operation-2/0/3 sequences through `0x8004E028`, but no direct JAL caller was found in the complete executable. Do not treat it as an active DMA4 producer without an indirect caller.

### Inferred

- The DMA4 completion callback queue is serviced during actual VAB body uploads. Any already-queued `0x80013F88` XA state callback can therefore be advanced when a VAB body transfer completes. The exact relationship between VAB uploads, CD command polling cadence, and the lifetime of an XA stream during normal gameplay remains to be mapped.

### Open

- Find the game-facing caller or indirect/runtime entry to `0x800212D0`; this still decides which XA range/channel is started and when.
- Establish whether `0x80013F88` remains queued across several independent VAB body DMA4 completions and identify the point that eventually removes it.
- Confirm whether any external SPU/CD completion route clears `SPUCNT.bit0` after normal stop/error; the two code-side stop paths do not call the bit-clear helper.
- Find a non-direct/runtime caller for alternate range setup `0x8001433C`, if one exists.
## 2026-12-09 checkpoint: inspected indirect dispatch candidates for XA selector

### Confirmed

- A complete scan of the loaded PS-X EXE found no direct `JAL`, `J`, or conditional-branch target to `0x800212D0`, and no literal aligned word containing the absolute function address.
- The only dynamic dispatch site found in the nearby game audio/action code is `jalr` at `0x8001ACF4`. It resolves a two-level table: first a pointer from static table at VA `0x8005A7B4` using the halfword index at object `$s2+0x12`; then a function pointer from that selected subtable using signed halfword `$s1+0x2C2`.
- The 10-entry pointer table at `0x8005A7B4` selects static subtables at `0x8005A724`, `0x8005A73C`, `0x8005A750`, `0x8005A760`, `0x8005A768`, `0x8005A770`, `0x8005A780`, `0x8005A78C`, `0x8005A79C`, and `0x8005A7A8`. The subtables contain pointers only to handlers in the `0x8001Axxx` / `0x8001Exxx` ranges (e.g. `0x8001E330`, `0x8001A734`, `0x8001E438`, `0x8001A874`, `0x8001A960`, `0x8001AA28`, `0x8001E46C`, `0x8001AAF0`); none points to `0x800212D0`.
- The other inspected indirect call site at `0x8001EA90` loads a function pointer from a 64-byte runtime text/glyph record offset `+0x38` and its argument from `+0x3C`. This is the already-documented deferred text-render callback field, not evidence for the XA audio selector.
- Therefore the two identified indirect call mechanisms examined in the nearby code do not provide a path to `0x800212D0`. The selector's caller remains open; this is a negative result about these specific candidate tables, not proof that no runtime/host path exists.

### Inferred

- The function `0x800212D0` may be a dormant or externally entered helper in this build. Its XA range table and live CD-ROM state machine are present, but static in-EXE call/branch references and the inspected local action dispatch table do not establish how the game invokes it.

### Open

- Search other state/event tables and runtime-provided callback registrations for a path to `0x800212D0`; keep the static absence result scoped to direct code references and the inspected `0x8005A7B4` dispatch table.
- Continue tracing queue `0x800639E0` lifetime across VAB DMA4 completions and the SPUCNT bit-0 clear on stop/error.
## 2026-12-09 checkpoint: persistent lifetime of XA range callback across DMA4 IRQs

### Confirmed

- `0x80012F1C` registers `0x80013F88` into `0x800639E0` as a 12-byte record `{function,arg,flags}`. When called with `$a2=1`, it stores flags value `3` at record offset `+8` (active bit 0 + persistent bit 1). The callback argument is zero.
- `0x80012E94(queue)` tests flag bit 0 before invoking the record's function pointer with its saved argument. After the call it reloads the flags and tests bit 1; when bit 1 is set, it does not clear the record. Only nonpersistent records have their `+8` flags word zeroed automatically.
- Therefore the XA state-machine callback remains registered across successive DMA4 completion dispatches. Each invocation of DMA4 handler `0x80013AE4` calls `0x80012E94(0x800639E0)`, so every DMA4 interrupt while the XA callback is queued gives `0x80013F88` another state-machine step.
- The XA callback is explicitly removed by `0x8001300C(0x80013F88)`, which scans the four entries in `0x800639E0` and clears the matching entry's flags at `+8`. Proven code paths include terminal state-machine phase 24 (`0x800142D0`) and the stop helper `0x80014560` (`0x8001456C`).
- Setup functions `0x8001433C` and `0x80014438` only call `0x80012F1C` when active-state global `0x80063AE0` is zero. They then set it to 1. This prevents a second registration while the XA state machine is active.
- The completion phase 26 sets active-state global `0x80063AE0=2` at `0x80014318`; that store alone does not remove the persistent callback. Removal is a separate explicit action through `0x8001300C`. The precise game-side code that handles active state 2 and requests stop remains open.
- With VAB body transfer confirmed as a DMA4 producer, the callback chain is now fully described through the repeated-poll boundary: VAB/SPU body transfer starts DMA4 → DICR channel-4 completion → CPU IRQ3 dispatcher `0x80042A2C` → per-channel callback `0x80013AE4` → persistent deferred queue `0x800639E0` → XA state-machine callback `0x80013F88`.

### Inferred

- The XA command state machine advances in DMA4-completion service context, rather than from an independent frame timer. The number of XA state steps per wall-clock interval therefore depends on DMA4 completion activity. The game-facing stream-start and stop orchestration is not yet identified.

### Open

- Find the game-facing caller/indirect entry to selector `0x800212D0`, and identify when it fills the persistent queue with a particular range/channel.
- Find the caller or runtime owner that reacts to `0x80063AE0==2` and invokes `0x8001300C` / `0x80014560`; establish how the XA callback is stopped after completion.
- Determine whether a distinct external SPU/CD completion path clears `SPUCNT.bit0` after normal stop/error; the two code-side stop paths do not call the bit-clear helper.
## 2026-12-09 checkpoint: XA selector callers recovered in code-bearing container resources

### Confirmed

- Expanded the static xref search from the base PS-X EXE to the populated entries in `EPICA.BIN`. Its top-level directory has 768 8-byte slots (IDs 0–767), of which 703 are populated. A full aligned-word scan of all 703 populated payloads finds exactly seven direct `JAL 0x800212D0` sites: five in resource 1 and two in resource 3. Resource ID 4 itself contains a separate 292-record extent table; that internal record count is not the container-directory count.
- Resource 1 has five direct `JAL 0x800212D0` sites:
  - payload offset `+0x03EAC` (file `0x296AC`): `$a0 = lb(-1($s2))` (signed byte from the current event/script pointer), `$a1 = 1`.
  - payload offset `+0x18248` (file `0x3DA48`): `$a0 = 0x24` (36), `$a1 = 1`.
  - payload offset `+0x18304` (file `0x3DB04`): `$a0 = lbu(0x8007DBDC + 4*index)` where the preceding selector path uses an event/state byte; `$a1 = 1`.
  - payload offset `+0x19BDC` (file `0x3F3DC`): `$a0 = 0x38` (56), `$a1 = 1`.
  - payload offset `+0x19D28` (file `0x3F528`): `$a0 = 0x34` (52), `$a1 = 1`.
- Resource 3 has two direct `JAL 0x800212D0` sites:
  - payload offset `+0x09BE4` (file `0x71BE4`): `$a0 = lh(0x94($sp))`, `$a1 = 0`.
  - payload offset `+0x0F1AC` (file `0x771AC`): `$a0 = lb(-1($s2))` (signed byte from the current event/script pointer), `$a1 = 1`.
- The selector rejects indices `>=57`; its table at `0x8005ABD0` and channel table `0x8005AB94` were already recovered. The overlay calls now prove that the selector is referenced by two separate code-bearing resource payloads, with both flag modes (`1` and `0`) and both literal and runtime-derived indices. This closes the previous claim that no game-side call site had been found.
- The alternate extent-based setup function `0x8001433C` also has eight aligned MIPS `JAL` sites in container resources: two in resource 0 (`+0x0BAB0`, `+0x1CC18`), two in resource 1 (`+0x013A4`, `+0x0F30C`), one in resource 2 (`+0x02268`), and three in resource 3 (`+0x09B48`, `+0x09BB8`, `+0x14314`). These calls supply range/extent arguments directly; the payload-specific argument tuples are recorded in the associated disassembly session. Thus `0x8001433C` is not unreferenced globally; it is called from container-resident code.
- The call-site contexts contain coherent surrounding MIPS instructions and additional calls into known EXE functions (`0x80014618`, `0x800144E8`, `0x80014550`, `0x80014598`, and `0x80020D38`), confirming that these are code-bearing resource payload sections rather than isolated byte-pattern coincidences.

### Inferred

- Resource IDs 0–3 contain executable code or code-bearing overlay sections with fixed-address calls into the base EXE. Their exact load/relocation routine and runtime base addresses have not yet been established. Do not assign each resource a scene or module name until the loader path is traced.
- The resource-1 and resource-3 call sites likely correspond to in-game XA range starts. Resource-1/3 values 36, 52 and 56 are direct selector indices; runtime-derived indices are drawn from event/state data. The actual sound/sequence label for each index remains open.

### Open

- Trace the loader that reads resource IDs 0–3 and determine their runtime code/data placement; identify which resource is resident when each selector call is executed.
- Trace the state values and payload fields feeding dynamic selector indices at resource 1 `+0x03EAC`, `+0x18304` and resource 3 `+0x09BE4` / `+0x0F1AC`.
- Map selector index/channel/flags to the corresponding XA audio sequence and determine the caller that observes `0x80063AE0==2` and removes the persistent callback.
## 2026-12-09 checkpoint: overlay code acknowledges XA state 2 and rearms the callback

### Confirmed

- `0x80014618` is a direct getter for active-state global `0x80063AE0`; it returns the current 32-bit state unchanged.
- In code-bearing resource 1, the selector call with index 36 / flags 1 at payload offset `+0x18248` is followed by repeated `0x80014618` polling until `$v0==2` (`+0x1826C..+0x18274`), then the overlay calls `0x800144E8` at `+0x182AC`. A similar pattern follows selector index 56 (`+0x19BDC` → poll at `+0x19C00..+0x19C08` → `0x800144E8` at `+0x19C10`) and index 52 (`+0x19D28` → poll at `+0x19D4C..+0x19D54` → `0x800144E8` at `+0x19D5C`).
- `0x800144E8` does not remove a callback. If active state `0x80063AE0` is nonzero, it clears bit 0 of `0x80063AF0` (`flags &= 0xFFFE`), changes phase `0x80063AE4` from 26 to 7 or from 25 to 5, and sets active state `0x80063AE0=1`. It does not call `0x8001300C` and does not modify the callback queue.
- The same helper is called after state-2 polling in resource 0 (`+0x0BAD0` after setup through `0x8001433C` at `+0x0BAB0`) and resource 1 (`+0x013C8` after `0x8001433C` at `+0x013A4`). The resource-1 selector sequences above confirm this is also used after `0x800212D0` starts.
- This establishes a two-stage use of flags bit 0: a selector call with `$a1=1` enters the seek-related phases; once the overlay observes active state 2 it calls `0x800144E8`, which clears the one-shot bit and restarts the state machine from phase 7 (or 5). After that re-arm, the state machine no longer takes the bit-0 `CdlSeekL` branch. This explains why six of the seven recovered selector call sites pass flags 1, while one resource-3 call site passes flags 0.
- The callback record is persistent (flags 3) and remains in `0x800639E0` when state 2 is observed. `0x800144E8` only rearms the phase/active state; actual callback removal remains the explicit `0x8001300C(0x80013F88)` in terminal phase 24 or stop helper `0x80014560`.
- The inspected resource 0/1 overlays call `0x800144E8` after state-2 polling, but the complete resource payloads 0–3 contain no direct `JAL 0x80014560`. No external stop-helper call has been established from these overlay code sections.

### Inferred

- For the resource-1 selector events, `$a1=1` is used as a one-shot seek stage before the state machine is rearmed to its phase-7 read path. `$a1=0` starts without that initial seek stage. The phase and flag changes directly support this interpretation; the exact media-level meaning of the requested seek position remains dependent on the selector's range calculation.

### Open

- Identify the fixed runtime load addresses and loader for code-bearing resource payloads 0–3; the direct selector calls are confirmed in the raw payloads, but their loader/overlay activation chain is not yet traced.
- Trace the remaining resource-2/3 state-2 handling and determine which paths let phase 24 remove the persistent callback versus explicitly rearm it.
- Map dynamic selector indices from script/event data to the corresponding XA audio range/channel and replacement-asset manifest.
## 2026-12-09 checkpoint: confirmed raw overlay loader and fixed execution base for resources 0–3

### Confirmed

- PS-X EXE data word at VA `0x80010000` (file offset `0x800`) is the fixed destination address `0x8006BDB8`. This is the first argument-2 destination value loaded by overlay-manager call sites.
- Static selector data at VA `0x800100B8` (file offset `0x8B8`) is four little-endian halfwords `{0,1,2,3}`. `0x80014748(index, destination)` copies those four IDs to its local stack, selects the requested halfword by `index`, then calls `0x8001479C(resource_id, destination)`. `0x8001479C` is the established raw indexed-resource reader; this wrapper does not call the compressed loader `0x800148FC`.
- The confirmed overlay-manager dispatch path at `0x80015DE0` gets a state/selector through `0x80013AD4(0x80010104)`, bounds it to 0–12, and dispatches through the 13-entry function-pointer table at `0x800101D4`. Several selected handlers call `0x80014748` with resource indices 1, 2, or 3 and then call fixed entry points in the newly loaded image.
- Runtime placement is therefore established: raw resource payload ID 0, 1, 2, or 3 is copied to `0x8006BDB8`; the code's fixed absolute `JAL` targets and overlay-local entry points resolve relative to this address. This is not a compressed resource and does not use a separately allocated destination.
- Confirmed overlay entry points and their exact payload-relative offsets (each first instruction is a valid MIPS function prologue):
  - Resource 0, size `0x23F88`: `0x800893EC` (offset `0x1D634`), `0x800811E0` (`0x15428`), `0x8008D484` (`0x216CC`), and `0x800869C0` (`0x1AC08`). The manager helper `0x8001610C` loads resource 0 to `0x8006BDB8` and calls `0x800893EC`; resource-0 handlers in `0x8002FA84` select among the other three entry points.
  - Resource 1, size `0x2C648`: `0x800736A0` (offset `0x78E8`), called after resource index 1 is loaded by the overlay manager.
  - Resource 2, size `0x15C74`: `0x8006C6D0` (offset `0x918`), called after resource index 2 is loaded by the overlay manager.
  - Resource 3, size `0x1A438`: `0x80074B18` (offset `0x8D60`), `0x80070A24` (`0x4C6C`), `0x800700B0` (`0x42F8`), `0x8007FC38` (`0x13E80`), `0x80074578` (`0x87C0`), `0x8007557C` (`0x97C4`), and `0x800748DC` (`0x8B24`). These are selected by handlers in the `0x80015DE0` state dispatch after resource index 3 is loaded.
- The seven `JAL 0x800212D0` resource call sites now have exact runtime VAs after adding payload offset to `0x8006BDB8`: resource 1 — `0x8006FC64`, `0x80084000`, `0x800840BC`, `0x80085994`, `0x80085AE0`; resource 3 — `0x8007599C`, `0x8007AF64`. At all seven locations the stored instruction word is `0x0C0084B4`, which decodes to `JAL 0x800212D0`.
- The eight direct resource-payload calls to alternate setup `0x8001433C` likewise map to runtime VAs: resource 0 — `0x80077868`, `0x800889D0`; resource 1 — `0x8006D0BC`, `0x8007B0C4`; resource 2 — `0x8006E020`; resource 3 — `0x80075900`, `0x80075970`, `0x800800CC`.
- This establishes that the selector call sites are in actual fixed-base MIPS overlays loaded by the base EXE's raw resource loader; their existence is no longer merely a pattern scan over unplaced container bytes. The exact higher-level state/event that selects each overlay is still being traced.

### Inferred

- Resource IDs 0–3 are mutually exclusive or reused code overlays sharing the single destination base `0x8006BDB8`; loading another one overwrites the prior image at that base. This follows from the common destination address used by the manager and the fixed entry-point mapping. The precise lifetime/ownership protocol still needs tracing.

### Open

- Trace resource-2 and resource-3 caller paths that poll active state 2; determine which XA requests are rearmed with `0x800144E8` and which progress to terminal phase 24 / callback removal.
- Resolve the runtime/event data producing dynamic selector indices in resource 1 and resource 3; map each index/channel/flag combination to actual XA range content.
- Determine whether any external CD/SPU completion or error path clears `SPUCNT.bit0` after XA stop; the two code-side stop paths do not call the bit-clear helper.
## 2026-12-09 checkpoint: overlay stop requests drive XA phase 20 through terminal callback removal

### Confirmed

- `0x80014550` is a stop-request helper, not the routine that immediately removes the callback. It only stores phase `20` at global `0x80063AE4`. Overlay callers then poll `0x80014618()` (the getter for `0x80063AE0`) until the active state becomes zero.
- In `0x80013F88`, phase 20 waits for the current CD command response: after `0x8003DE74`, the handler advances to phase 21 when the response status is 2 (`Complete`) or 5 (`DiskError`); other statuses leave the machine in phase 20. This prevents issuing the stop commands while a command is still pending.
- Phase 21 issues `CdlMute` (command 11) and advances to phase 22; phase 22 waits for command completion; phase 23 issues `CdlPause` (command 9) and advances to phase 24; phase 24 waits for completion, calls `0x8001300C(0x80013F88)` to remove the persistent callback, then clears active state `0x80063AE0=0`. Thus `0x80014550` plus the phase machine performs orderly queue removal.
- Direct `JAL 0x80014550` requests in the four fixed-base overlay payloads are exhaustive at these sites: resource 0 `+0x0B834` / runtime `0x800775EC` and `+0x1D804` / `0x800895BC`; resource 1 `+0x00EDC` / `0x8006CC94`; resource 2 `+0x02100` / `0x8006DEB8`, `+0x02238` / `0x8006DFF0`, `+0x024FC` / `0x8006E2B4`; resource 3 `+0x09748` / `0x80075500`, `+0x09B08` / `0x800758C0`, `+0x09B68` / `0x80075920`, `+0x09BC8` / `0x80075980`, and `+0x143A8` / `0x80080160`. Each inspected site immediately polls `0x80014618` until zero before proceeding.
- The resource-2 path at `+0x02238` first calls `0x8002124C` with a signed event index from object `+0x98` and volume sentinel `-1`, then requests XA stop and waits for state zero; afterward it loads a range value from table `0x80070764 + 4*index` and starts alternate extent-based setup with `0x8001433C(index, range, index, 0)`. `0x8002124C` is a separate eight-entry voice dispatcher using SSE bank handle `0x800665B0`; it is not the XA range selector `0x800212D0`.
- Resource 3 `+0x09B08` stops the previous XA stream, waits for state zero, then starts extent setup with `$a0=2`, `$a1=*(0x800857A8 + 4*index)`, `$a2=index`, `$a3=0` through `0x8001433C`. Resource 3 `+0x09B68` similarly stops first, reads start/length/channel values from tables at `0x800857B8`, `0x800857D4`, and `0x800857E4`, then calls `0x8001433C` at `+0x09BB8`.
- Resource 3 `+0x09BC8` stops the previous stream and waits for active state zero, then reads selector index from stack halfword `+0x94` and calls `0x800212D0(index, flags=0)` at runtime `0x8007599C`; it then invokes `0x80014598` with the caller's saved parameter. This proves an explicit stop-before-new-XA-selector sequence in the resource-3 overlay.
- Resource 3 `+0x09748` stops XA before a sequence of object-owned sound-bank/VAB operations (`0x80020F7C`, `0x80013D64`, `0x80013E28`, `0x80013ED0`). Resource 3 `+0x143A8` also stops XA, waits for active zero, then removes a separate overlay callback at `0x80075E64` through `0x8001300C`.
- The known `0x80014550` stop path does not call `0x80047384(0,0,0)` and does not explicitly clear `SPUCNT.bit0`. It guarantees Mute/Pause, persistent-callback removal, and active-state clear; it does not prove that the SPU CD-input enable bit is cleared.
- The separate helper `0x80014560` still has no direct caller in the examined EXE/overlay code. It directly removes `0x80013F88`, sends Pause, and clears active state, but it is not needed by the confirmed overlay stop-request sequences.

### Inferred

- Overlay code uses phase 20 to cancel/replace an existing XA stream before starting another extent or selector range. The repeated stop → wait-for-zero → setup sequence supports serializing XA range ownership across these overlay actions.
- Resource 3's timer/update function at runtime `0x8007B94C` calls `0x800144E8` when its local countdown field at object `+0x14AC` reaches zero; that is a timed rearm/update path, distinct from the explicit phase-20 stop-and-remove sequence.

### Open

- Map the static selector indices, resource-4 extent indices and caller-supplied channels to actual XA sidecar segments and named logical events; resolve dynamic index sources in resources 1–3.
- Establish whether hardware/CD-ROM or external interrupt cleanup clears `SPUCNT.bit0` after the overlay stop sequence; no code-side clear is present in the confirmed stop path.
- Determine how the resource-3 overlay's timed `0x800144E8` rearm interacts with its earlier selector/extent request and which paths eventually enter terminal phase 24.
## 2026-12-09 checkpoint: all XA selector rows verified against sidecar bytes

### Confirmed

- Added canonical joined manifest: `docs/XA_SELECTOR_MANIFEST.md` (commit `166b9c066c763d0610ca6e869417c6d064d44dc6`). It contains all 57 selector rows, the seven resource-ID-4 extents, selected channel/audio-sector counts from direct sidecar inspection, EOF sector/channel notes, and all seven direct selector call sites.
- Re-read the 57 selector records directly from `SLPS_014.65`: start/length table file offset `0x4B3D0` (VA `0x8005ABD0`), channel table file offset `0x4B394` (VA `0x8005AB94`). Each row uses `sector_offset=(start_unit-1)*8`, `sector_span=length_unit*8-32`.
- All 57 rows are in the first sidecar extent (resource-ID-4 entry 0, 3,120 sectors). 53 have positive spans; rows 6, 9, 10 and 13 calculate to -24 sectors and remain invalid/sentinel entries. The maximum positive interval end is sidecar sector 3,088 (exclusive), within extent 0 `[0,3120)`.
- Scanning the actual 2,352-byte sectors in `STELLA.XA` confirms that the 53 positive selector intervals contain the selected channel's file-1 audio sectors. Across all rows, selected-channel audio counts total 1,459: channel 0=205, channel 1=239, channel 2=348, channel 3=350, channel 4=317.
- The three literal selector IDs used by the resource-1 overlay resolve as follows (sidecar sector intervals are zero-based, half-open; file-byte intervals include the 44-byte RIFF/CDXA wrapper):
  - Selector 36, channel 3, start unit 74, length unit 53: offset 584, span 392, sidecar sectors `[584,976)`, file bytes `[1,373,612, 2,295,596)`. Contains 245 audio sectors across channels 0–4 (49 each); selected channel 3 has 49 sectors at 587, 595, …, 971; no EOF sector.
  - Selector 52, channel 4, start unit 244, length unit 25: offset 1944, span 168, sidecar sectors `[1944,2112)`, file bytes `[4,572,332, 4,967,468)`. Contains 89 regular audio sectors plus one `0xE4` EOF sector at sidecar sector 1984, file 1/channel 0. Selected channel 4 has 21 regular `0x64/0x01` audio sectors at 1948, 1956, …, 2108. The EOF belongs to channel 0, not the selected channel.
  - Selector 56, channel 4, start unit 346, length unit 37: offset 2760, span 264, sidecar sectors `[2760,3024)`, file bytes `[6,491,564, 7,112,492)`. Contains 99 regular audio sectors on channels 2, 3 and 4 (33 each); selected channel 4 has 33 sectors at 2764, 2772, …, 3020; no EOF sector.
- All three literal calls pass `$a1=1`. This is the one-shot seek flag, not the loop flag. After the first seek stage, the overlay waits for `0x80063AE0==2` and calls `0x800144E8`, which clears bit 0 and rearms phase 7 (`CdlReadS`).
- Direct `JAL 0x800212D0` caller mapping from the fixed-base overlays is: resource 1 `0x8006FC64` (dynamic signed-byte index, flags 1), `0x80084000` (36, flags 1), `0x800840BC` (event/state table index, flags 1), `0x80085994` (56, flags 1), `0x80085AE0` (52, flags 1); resource 3 `0x8007599C` (stack halfword index, flags 0), `0x8007AF64` (dynamic signed-byte index, flags 1).
- All XA audio sectors counted above have subheader file number 1 and coding byte `0x01`; selected streams use the filter channel from the selector table. The sector count is not a duration estimate and no logical song names are assigned.

### Inferred

- The 57 selector entries describe subranges inside extent 0's multiplexed/interleaved XA content. `CdlSetfilter(file=1,channel=selector_channel)` isolates the selected stream from the other channels sharing the same sector interval.
- The repeated one-audio-sector-per-eight-sector cadence for selectors 36, 52 and 56 is consistent with the physical interleaving observed in the sidecar; no decoded duration or track name is inferred from this cadence.

### Open

- Trace dynamic selector indices in resource 1 and resource 3 back to their script/event records; map those runtime values to the 57 manifest rows.
- Map the separate `0x8001433C` extent-based overlay calls to their exact resource-ID-4 entries and to the MDEC/Form-1 plus XA audio content in extents 1–6.
- Determine whether any external CD/SPU/IRQ completion route clears `SPUCNT.bit0` after the phase-20 stop sequence; the current code-side path shows Mute/Pause/removal but no bit clear.
- Trace the resource-3 timed `0x800144E8` rearm to the initiating request and phase.
Selector-manifest checkpoint commits: `docs/XA_SELECTOR_MANIFEST.md` — `166b9c066c763d0610ca6e869417c6d064d44dc6`; `docs/HANDOFF.md` — `8b55697cca11116723c248913896feeea96d495c`; `docs/RESEARCH_STATUS.md` — `5cd4086ef29e4a01b1a61096bc27af60a28dcebb`.

## Immediate next action

Continue with the semantic media map now that the stop lifecycle is established: (1) reconstruct the 57 selector rows and seven resource-4 extent ranges as one manifest, keeping selector index, channel, start/span, flags and caller sites distinct; (2) trace the dynamic selector indices in resources 1–3 back to their script/event records; (3) resolve the outstanding `SPUCNT.bit0` cleanup question and the resource-3 timed rearm path.

Stop-path checkpoint commits: `docs/HANDOFF.md` — `8d941a5d6b95803f35cd302edb3e754c0a228026`; `docs/RESEARCH_STATUS.md` — `0af80b1ad0f0867d1dba92e98f9395cc76f0707f`.## Still open

1. Exact primitive types and draw-record field meanings in `0x80016448`.
2. Glyph-atlas horizontal VRAM wrapping and texture-page mapping.
3. Closed for static xrefs: resource ID 6 / `W_FONT` is loaded and stored at `0x80066598`, but no direct reads of that global exist in the executable; reopen only if a concrete runtime alias or dynamic consumer is identified.
4. `MFONT` and the secondary resource-5 section semantics.
5. LZSS read-index wrap/boundary semantics at the 1 KiB dictionary edge.
6. BIOS B(51h) / `Krom2RawAdd` call-path status.
7. XA sidecar consumer/playback chain, sector scheduling, and the role of the interleaved Form 1 data and zero-submode sectors.

## Public-repository wording

Keep README, commit messages, issue titles, and research notes generic. Do not add the original product name, publisher, disc serial, cover art, copyrighted media, or the original media basename.


## 2026-12-09 checkpoint: dynamic XA selector call arguments traced

### Confirmed

- Resource 1 runtime VA 0x8006FC64 and resource 3 runtime VA 0x8007AF64 are both opcode-3 handlers in their 36-entry dispatch tables. Their common record shape is 32-byte stride, opcode at byte 26, signed selector operand at byte 27. The handlers load record[27] and call 0x800212D0 with flags 1. The runtime record arrays and owning events have not yet been recovered.
- Resource 1 runtime VA 0x800840BC uses a separate lookup: index = halfword at global-object offset 0x13B4; selector = byte at 0x80097BAC + index; flags = 1. Global-object pointer is loaded from 0x80066628. The first nine table bytes are [23,23,23,29,50,54,31,49,52]. Their channels and sidecar ranges are recorded in docs/XA_SELECTOR_MANIFEST.md. The lookup site itself has no bounds check.
- In the scanned boot EXE and resource-1 payload, offset 0x13B4 is written at boot-EXE VAs 0x8001A9E8, 0x8001AACC and 0x8001B8E0 from helper return values, and at resource-1 VAs 0x80094D64 and 0x80094F98 with constant 4. The helper return domain and field's semantic name remain unknown.
- Resource 3 runtime VA 0x8007599C is resolved to selector 0, not a dynamic value. Its parent frame starts at 0x8007557C (312-byte allocation); [sp+0x94] is zeroed at 0x8007569C and has no other store in that function before the call. The seven-entry dispatch table at 0x8006CF20 maps slot 2 to handler 0x80075980. That handler stops/waits, then calls selector 0 with flags 0. Selector 0 is channel 0, sidecar sectors [0,72), and contains 9 selected-channel audio sectors.

### Inferred

- The two opcode-3 handlers consume per-object runtime command records; their operand bytes are likely command/event parameters. This does not yet identify a script filename, event label, or song name.
- The 0x13B4 lookup appears to be a small state-to-selector mapping, but neither the field meaning nor the legal index domain is proven by the current call-site evidence.

### Open

- Recover the 32-byte command-record arrays for resource-1/resource-3 opcode-3 handlers; map each record's byte-27 value to its owner/event.
- Trace the 0x13B4 field's legal values and the helper return paths from 0x8007DC90 / 0x8007EAE0.
- Continue with the eight 0x8001433C extent callers and resource-ID-4 extents 1–6; retain the separate SPUCNT.bit0 and timed-rearm questions.

### Durable checkpoint references

- XA selector manifest with runtime-source additions: 029113e1a554203f7e6a844d7259a3268a03847c.
- Research status checkpoint: 130e755e29a12920696f84ce6f1b7a4896d698e1.
- This handoff update is committed next; after recording its SHA, the next concrete task is to recover the runtime command-record arrays rather than repeat the selector/sidecar work.

- Preceding handoff checkpoint commit: 55a9a349bc47cbecc75059c4d35a99549d5f4206.
- Verified base before this bookkeeping commit: main HEAD 55a9a349bc47cbecc75059c4d35a99549d5f4206.


## 2026-12-09 checkpoint: command-record buffer address formulas recovered

### Confirmed — resource 1

- Interpreter entry is runtime VA `0x8006F53C`. Its argument is stream slot 0 or 1. It reads global block pointer `*(0x80098398)` and computes per-slot object base `global_block + 0x288 + slot*0x23E0`.
- At that object it reads the command-table pointer at `+0x11B0` and signed halfword table selector at `+0x148A`. With `table=*(object+0x11B0)`, it loads `table[lh(object+0x148A)]` as a 32-bit value and computes the record region:
  `record_region = table + 4*table[lh(object+0x148A)] + 0x40`.
- Current command record is selected by `lh(object+0x1486)`, with 32-byte stride:
  `record = record_region + 32*lh(object+0x1486)`.
  Byte 26 is the one-based opcode; signed byte 27 is the operand for opcode 3, which dispatches to selector helper `0x800212D0`.
- Setup function `0x8006C9E8` allocates `0x8814` bytes via `0x80015FCC`, stores the pointer in global `0x80098398`, and zero-fills the region via `0x800300F0`. The interpreter reads the pointer at per-object offset `+0x11B0`, but a writer for that field/source block has not yet been identified.
- Direct update caller `0x80071248` invokes slot 0 and `0x80071250` invokes slot 1 every update. It repeats slot 0 if bit 0 of object field `+0x1706` is set (`0x8007126C`), and repeats slot 1 if bit 0 of field `+0x3AE6` is set (`0x80071288`).

### Confirmed — resource 3

- Interpreter entry is runtime VA `0x8007A8F4`; argument is slot 0 or 1; global heap pointer is `*(0x80086148)`.
- Per-slot object base is `heap + 0x40D48 + slot*0x5C00`. Command-area base is selected by slot: `heap+0x26C` for slot 0 or `heap+0x1126C` for slot 1. It then adds `0x440*lh(object+0x1482)`.
- Current record is selected by `lh(object+0x147E)`, 32-byte stride:
  `record = heap + (slot==0 ? 0x26C : 0x1126C) + 0x440*lh(object+0x1482) + 0x40 + 32*lh(object+0x147E)`.
  Byte 26 is the one-based opcode; signed byte 27 is the opcode-3 operand sent to `0x800212D0` at `0x8007AF64`.
- Setup `0x8007FC38` allocates `0x5CEF8` bytes via `0x80015FCC`, stores the pointer in global `0x80086148`, then zero-fills the entire block via `0x800300F0`.
- Direct update caller `0x8007FFEC` invokes slot 0 and `0x8007FFF4` invokes slot 1 every update. It repeats slot 0 if bit 0 at caller-object offset `0x21BE` is set (`0x80080010)), and slot 1 if bit 0 at offset `0x7DBE` is set (`0x8008002C`).

### Confirmed — direct-call census across all populated container payloads

- `EPICA.BIN` directory at file offset `0` contains 768 entries of 8 bytes each (`0x1800` bytes). IDs 0–702 contain 703 populated payloads; IDs 703–767 are zero entries. All populated payload offsets are 0x800-aligned and lie within the file.
- Resource ID 4 is at offset `0x82800`, size `0x920`; this payload contains 292 8-byte extent records. This is the source of the earlier mistaken “292-entry resource index” wording; the top-level directory count is 768.
- Scanned each populated payload at every 4-byte-aligned word. Exactly seven `JAL 0x800212D0` words occur (the seven resource-1/3 sites already listed); exactly eight `JAL 0x8001433C` and eleven `JAL 0x80014550` words occur (the existing resource-0–3 lists). No direct `J 0x800212D0` word or aligned literal pointer to `0x800212D0` was found.
- The direct-call site inventories are therefore exhaustive across all 703 populated payloads for these aligned instructions. Indirect `jalr` or computed function-address paths remain a separate unresolved boundary.

### Inferred

- Resource 1 and resource 3 each update two independent command streams on every update. Separate bit flags can trigger an additional interpreter pass for either stream. These two stream slots are unrelated to XA channel IDs.

### Open

- Identify the writer/populator of resource-1 per-object field `+0x11B0` and determine which resource/data block it references.
- Trace the producer/copy path for resource-3 command regions at heap offsets `0x26C` and `0x1126C`; do not infer their source from nearby resource loads alone.
- Recover actual records and map their byte-27 values to logical command/event owners; retain unknown labels until proved.
- Keep resource-ID-4 extents 1–6, SPUCNT.bit0 cleanup, and the timed resource-3 rearm as separate research tasks.

### Durable references and next action

- Command-buffer trace + full-container xref manifest: `0db0848afeb6d77eddae5152bb30b9e5be849f35`.
- Research-status checkpoint: `9eac60c157e44bca45017430ed3cdadc137478de`.
- Next: find the resource-1 writer for `object+0x11B0` and resource-3 writers for the two command-area ranges, starting from their initializers and any copies into the heap; do not repeat already verified selector/sidecar work.

- Pre-bookkeeping handoff checkpoint commit: f362ff444f31d3fa24ec1d5d42ec62d130720f94.
- The preceding manifest and status commits are `0db0848afeb6d77eddae5152bb30b9e5be849f35` and `9eac60c157e44bca45017430ed3cdadc137478de`.


## 2026-12-09 checkpoint: resource-3 command-stream population path confirmed

### Confirmed — pool selection and storage

- Resource-3 routine `0x8007C23C` loads heap pointer `*(0x80086148)` into `$s3`.
- It writes the active command-pool pointer at `heap+0x2226C`: default pointer is `heap+0x26C); when `lh(heap+0x1D6)==1`, it points instead to `heap+0x1126C`. This exactly matches the two base regions consumed by interpreter `0x8007A8F4`.
- The long routine entered at `0x8007C23C) reaches the staging/copy code at `0x8007E494–0x8007E6A8) with the same preserved `$s3` heap pointer; no `jr ra` exit occurs in the interval.
- The active source index is `lh(heap+0x222C4)`. Resource-3 VA `0x800858AC) is a 36-entry pointer table; each entry points to a NUL-terminated string inside the loaded resource-3 payload. The contents are not copied into these generic notes.

### Confirmed — staging read and command-block expansion

- The path pointer is loaded as `*(0x800858AC + 4*index)`. Staging destination is `heap + 0x222D8 + index*0x6000`.
- At runtime VA `0x8007E608), the loader calls `0x80015D40(path_pointer, staging, 0, 0x6000)`. The wrapper rearranges the arguments into internal helper `0x800519B8) and calls `0x80052028) to obtain the operation status; successful completion is followed by `0x80015BC4). Confirmed conclusion is path-based acquisition to the specified staging buffer/size; the exact file-system/device implementation and path labels remain unassigned.
- A 64-entry source-offset directory begins at `staging+0x180). Each 32-bit entry is multiplied by four and added to that directory base to locate one source block.
- The block begins with a signed halfword count. Copy length is computed as `0x40 + count*0x20`, then copied by `0x80030120) (verified byte-copy implementation) to the current destination block.
- Before copying, `0x800300F0(pool,0x11000,0)` zeroes the selected pool. The copy loop runs exactly 64 iterations, advances destination by `0x440) each time, and uses the selected pool pointer stored at `heap+0x2226C`.
- Exact pool geometry: `64*0x440=0x11000). Each slot is `0x440) bytes: `0x40) block header + capacity for 32 records of 32 bytes. The interpreter `0x8007A8F4` uses that same 32-byte record stride and reads opcode at byte 26 / signed operand at byte 27. The copy loop does not show a separate count guard against exceeding the slot capacity.
- The copied blocks therefore supply the runtime command records used by resource-3 opcode-3 handler `0x8007AF60` and selector call at `0x8007AF64).

### Inferred

- The 36 static pointers represent alternative path/data sources for the resource-3 command streams. The particular index used for a particular runtime state and semantic names of records are not yet established.
- The block's halfword count is the number of command records, supported by the exact copy arithmetic and the interpreter's 32-byte stepping; no human-readable command schema beyond the observed field offsets is asserted.

### Open

- Resolve the resource-1 interpreter's command table pointer at per-object offset `+0x11B0), its writer, and its source block.
- Read/map the selected resource-3 staging data for a concrete runtime index and decode actual record byte-27 values to selector rows; retain unknown event labels.
- Continue the independent resource-ID-4 extents 1–6, SPUCNT.bit0 cleanup, and timed-rearm questions.

### Durable references and next action

- Manifest staging/copy trace: `37df96fd2f0f00acc6f35b9e2d086ea8111fc3bd`.
- Research-status checkpoint: `390b14678161f5ba1d2e6a8fb2ab47d544ccc277`.
- Next: find the resource-1 writer for `object+0x11B0`; resource-3 producer/copy path is now documented and should not be re-analysed.

- Pre-bookkeeping handoff checkpoint commit: a07b66935e2cacdc6878718da32c362d3caa2c9d.
- The immediately preceding evidence commits are manifest `37df96fd2f0f00acc6f35b9e2d086ea8111fc3bd` and status `390b14678161f5ba1d2e6a8fb2ab47d544ccc277`.


## 2026-12-09 checkpoint: resource-1 command-table pointer writer not yet found

### Confirmed — setup descriptor and object initialization

- Resource-1 setup at runtime VA `0x8006C9E8) receives an input descriptor in `a0), saves it in `s3), allocates a zeroed `0x8814)-byte block with `0x80015FCC`, stores the allocation at global `0x80098398), and clears the whole block with `0x800300F0`.
- It stores the descriptor pointer at global-block offset 0, then calls `0x8006D010`. That helper reads descriptor pointers at offsets 0 and 4 and a group of halfword parameters at offsets `0x32), `0x34), `0x36), `0x38), `0x3A), `0x3C), `0x3E), `0x40); it constructs per-slot object state at global-block offsets `0x288) and `0x2668`. Field semantics are still not named.
- Runtime routine `0x800728D0) (resource-1 payload offset `0x6D18)) stores only two pointer fields in its `a0)-based object: `+0x11A8 = a1 + 4*word[a1+0]`, `+0x11AC = a1 + 4*word[a1+4]`. It does not write `+0x11B0). Its direct JAL caller is not present in the scanned resource-1 disassembly. Helper `0x8006D8D4) reads those adjacent fields and does not initialize `+0x11B0`.
- The three direct loads of field `object+0x11B0) in resource 1 are:
  - payload offset `0x2850), runtime `0x8006E608): selects a block through `object+0x148A) and reads metadata from the block header.
  - payload offset `0x35CC), runtime `0x8006F384): selects a block through a caller-supplied index.
  - payload offset `0x37E4), runtime `0x8006F59C): selects the current command block for the 32-byte interpreter.
- A full aligned-instruction scan of the boot executable and all 703 populated container payloads found no direct `SW/SWL/SWR/SH/SB` using immediate offset `0x11B0). The adjacent-field stores to `+0x11A8) and `+0x11AC) occur only in the routine `0x800728D0). This negative scan does not exclude whole-structure copy, computed offset, or indirect destination writes.

### Inferred

- `object+0x11B0) is the table base used by the command readers: a 32-bit offset table is indexed, the selected block base is computed, and a 0x40-byte header precedes its 32-byte command records.
- The adjacent `+0x11A8)/`+0x11AC) pair is a different pair of input-data pointers. No evidence currently ties their initializer to the command-table pointer.

### Open

- Trace the source/input descriptor that is passed to `0x8006C9E8`, including whole-structure copies and table pointers that may initialize the per-slot object.
- Search for computed/indirect writes to the address corresponding to `object+0x11B0`; don't assume that no immediate-offset store means the field is never written.
- Establish runtime ownership and dispatch routes to `0x8006E608), `0x8006F384), and `0x8006F59C), then recover actual record contents and their byte-27 XA operands.

### Durable references and next action

- Manifest checkpoint: `28afc96dcc953d214c133dcd14853d830d3acb3f`.
- Research-status checkpoint: `4c84e8f7fc03a8bf06bbf833dfdd8490c9859c6d`.
- Next: trace the input descriptor back from the call to `0x8006C9E8) and inspect generic structure-copy paths that populate the global slot objects.

- Pre-bookkeeping handoff checkpoint commit: 433e42469fa4ed17114c4fa7730052103f4c9f9c.
- Corresponding evidence commits: manifest `28afc96dcc953d214c133dcd14853d830d3acb3f`, status `4c84e8f7fc03a8bf06bbf833dfdd8490c9859c6d`.


## 2026-12-09 checkpoint: resource-1 command-table pointer writer resolved

### Confirmed — alias arithmetic and exact write sites

- Resource-1 global block is `G=*(0x80098398)`; per-slot object bases are `O0=G+0x288) and `O1=G+0x2668`. Therefore the command-table fields read by the interpreters are aliases: `O0+0x11B0=G+0x1438) and `O1+0x11B0=G+0x3818).
- Resource-1 helper at runtime VA `0x8006D010) reads descriptor pointer `D=*(G+0)`. It reads `T0=*(D+0)` and `T1=*(D+4)`; for each table root it normalizes three 32-bit offset entries:
  - `G+0x1430 = T0 + 4*word[T0+0]`;
  - `G+0x1434 = T0 + 4*word[T0+4]`;
  - `G+0x1438 = T0 + 4*word[T0+8]` → exactly `O0+0x11B0`;
  - `G+0x3810 = T1 + 4*word[T1+0]`;
  - `G+0x3814 = T1 + 4*word[T1+4]`;
  - `G+0x3818 = T1 + 4*word[T1+8]` → exactly `O1+0x11B0`.
- Exact store instructions: payload offset `0x12BC), runtime `0x8006D074), stores `G+0x1438); payload offset `0x1310), runtime `0x8006D0C8), stores `G+0x3818) in the delay slot after `JAL 0x8006DAAC). The previous offset-immediate scan was not wrong about the absence of a store using literal displacement `0x11B0`; it missed that both actual destinations are the same fields when the address base is `G`.
- Resource-1 setup `0x8006C9E8) calls `0x8006CCF8) first, then `0x8006D010). The first helper allocates a `0x30000)-byte block and a `0x1D000)-byte block. The first pointer is stored at global `0x80098394); the second result is written to descriptor+4 at resource-1 payload offset `0x0FB8) / runtime `0x8006CDD0). Thus descriptor+4 is populated before `0x8006D010) dereferences it.
- Boot-EXE function `0x80017098) stores its incoming `$a1` at local descriptor `[sp+0x10]`, initially sets `[sp+0x14]=0`, and calls resource-1 wrapper `0x8006C7C0) with `a0=sp+0x10` at EXE VA `0x8001745C). The resource-1 setup's `0x8006CCF8) call then populates descriptor+4 before pointer normalization. The direct caller of `0x80017098) is boot-EXE VA `0x8001B5DC`; it sets `a0=0) in the delay slot but leaves incoming `$a1` inherited from its own caller. The producer of that `$a1` remains open.

### Inferred

- Descriptor+0 and descriptor+4 are the two command-stream source-table roots for the slot-0 and slot-1 objects. Each root's third offset entry yields the command-table base consumed by its stream interpreter; the first two derived pointers serve other per-stream data.
- The first root is caller-provided, while the second root is allocated by `0x8006CCF8`. The table contents, record source, and higher-level event labels remain unestablished.

### Open

- Trace the producer of incoming `$a1` at boot-EXE VA `0x8001B5DC), resolving the source of descriptor+0.
- Inspect how `0x8006CCF8) initializes/populates the `0x1D000)-byte descriptor+4 region and recover its command data.
- Read concrete command blocks from both command-table pointers and map byte-27 values to XA selector rows without inventing event names.

### Durable references and next action

- Manifest alias/pointer-source evidence: `0b02fe0a9c3e9ae6b67114c0f0c82f833b090e62`.
- Research-status checkpoint: `b82ef2ceb4f332a0e209933fcb134cf4924ec436`.
- Next: trace the inherited `$a1` at `0x8001B5DC` back through its caller; then trace the allocated second stream region's producer. Do not repeat the alias calculation or resource-3 copy path.

- Pre-bookkeeping handoff checkpoint commit: c169149d00ec39d07e664446c391ed7d20bf0712.
- Pointer-alias evidence commits: manifest `0b02fe0a9c3e9ae6b67114c0f0c82f833b090e62`; status `b82ef2ceb4f332a0e209933fcb134cf4924ec436`.


## 2026-12-09 handoff: resource-1 command roots and CD decompression chain

### Verified correction

Do **not** trace the incoming `$a1` at `0x8001B5DC` as descriptor+0. The direct caller reaches `0x80017098`, but that function overwrites `$a1`: it loads `$s1=*(0x80066628)`, computes `$a1=$s1+0x53FB4` at `0x80017198–0x800171CC`, and stores this pointer into local descriptor+0 at `0x800171F4`. Descriptor+4 is zeroed at `0x800171F8`. The unresolved first-stream problem is now the data writer for state address `*(0x80066628)+0x53FB4`, not the caller's register value.

### Verified second-stream population

- `0x8006CCF8` allocates the `0x1D000)-byte destination, stores it at descriptor+4, and registers resource index `descriptor[0x2E]+1` as a type-2 descriptor.
- `0x80015148` registers it in the descriptor list at `0x80066458`; `0x80014F18` routes type 2 to `0x800148FC`.
- `0x800148FC` selects an 8-byte index record from `0x80063AF8+8*index`: first dword is a byte offset converted to sectors by `>>11` and added to base LBA `0x80065AF8); second dword is compressed length.
- CD chunks arrive in a temporary buffer through `0x8003E2B8` / `0x8003F950`. Decoder setup `0x80015388` installs the destination at `0x80066450`; decompressor `0x800153C8` writes expanded bytes there, including byte store `0x800154B4`.
- `0x8001464C` initializes CD position/base and fills the 128-byte runtime lookup at `0x80063AF8) through `0x80040C90(4,0x80063AF8,0x80)`. The 128-byte table provides 16 8-byte entries. The value 4 is the CD-wrapper operation/callback selector, not a proven absolute sector number.

### Next task

Trace the writer of state-relative table root `*(0x80066628)+0x53FB4`, then recover its concrete records. In parallel, parse the runtime table loaded at `0x80063AF8` only after establishing its CD source location. Do not revisit the already resolved `object+0x11B0` alias writer, resource-3 copy loop, or assume XA names from selector IDs.

Detailed instruction addresses and data flow are in `docs/XA_SELECTOR_MANIFEST.md`.


## 2026-12-09 handoff correction: first root producer found

Do not resume by chasing incoming `$a1` at `0x8001B5DC`: it is overwritten inside `0x80017098`. The real producer/loader registration is now traced:

1. `0x80019BE4 → 0x80017C64` passes the current state slot.
2. `0x80017C64` creates two type-2 records: `{dest=*(state+0x138C), index=n}` and `{dest=state+0x53FB4, index=n+1}`. The code byte from the current object's instance record indexes the EXE halfword mapping table `0x80053868`; `n) is read from that table.
3. `0x80015148` enqueues both records in the global descriptor list at `0x80066458).
4. Scheduler `0x80019D34 → 0x80014A98 → 0x800150DC → 0x80014F18` dispatches type-2 records to `0x800148FC(index,destination)).
5. `0x800148FC` resolves the CD resource record at `0x80063AF8+8*index`, downloads the compressed payload and calls the resource decoder; `0x80015388` installs the destination and `0x800153C8` writes decoded bytes to it (byte store at `0x800154B4)). Thus this path fills `state+0x53FB4` from resource index `n+1`. The `0x80072AD0` routine later parses/relocates the decoded structure.

**Important correction:** `0x80040C90(4,0x80063AF8,0x80)` does not prove a 128-byte read. `0x80040C90` stores `a2` as control flags and examines bits `0x30`; the earlier claim that this means a 128-byte / 16-entry table is withdrawn. Keep the actual extent and source-read contract of `0x80063AF8` open. The mapping at `0x80053868` contains early resource indices up to `0x163`, but a full reachable-domain analysis is still needed.

Next: determine the exact table source/extent, then map actual code-byte values to resource indices and inspect the corresponding command payloads. Do not repeat the already closed `object+0x11B0` writer analysis.


## 2026-12-09 handoff: exact EPICA directory read and PSXRecomp tooling comparison

### Latest binary checkpoint

- Current boot EXE header: load `0x80010000`, entry `0x80042D24`, loaded size `0x54000`, stack `0x801FFFF0`.
- `0x8001464C` searches `\\EPICA.BIN;1`, converts its file position to base LBA `0x80065AF8`, sets the read location, then requests four sectors into `0x80063AF8).
- `0x8004057C(count,start_lba,destination)` proves the first argument forwarded to `0x80040C90` is a sector count. The `0x80` mode selects 512 dwords per sector; the callback copies `0x800) bytes per sector. Total initial directory-buffer fill: `0x2000) bytes.
- The logical directory is 768 8-byte entries (`0x1800) bytes; IDs 0–702 populated, 703–767 zero. The 4-sector read covers the entire directory.
- Resource map at `0x80053868` is 92 halfwords (`0xB8) bytes) mapping object code bytes to resource ID `n`; 85 nonzero entries and seven zero sentinels. `0x80017C64` loads resource `n) and companion `n+1) into the two state destinations. The legal code-byte domain is still open; do not assume the whole 0–91 range is reachable.

### External recompilation reference reviewed

The separate public PS1 recompilation example was inspected at project and framework level. It pins PSXRecomp revision `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`. Reusable ideas are the standalone static analyzer's function/call/indirect/reference exports, confidence labels, Ghidra importer, explicit symbol-status tracking, and the separation between static boot analysis and dynamically captured overlays. The comparison and scope limits are in `docs/PSXRECOMP_REFERENCE.md`.

**Do not claim PSXRecomp has been built or run on this executable.** The next practical tool experiment is to run its static analyzer on the standard PS-X EXE and compare its function/indirect/reference outputs with the existing evidence; any per-overlay pass must use the true fixed load base. It is not an XA decoder and cannot supply event names or command arrays absent from the loaded resource data.

### Next concrete binary task

Trace the runtime code byte feeding the 46-halfword primary map back to object creation/initialization and establish which map rows are reachable. Then dump one confirmed selected resource pair and decode its actual 32-byte command blocks. Do not repeat the resolved EPICA directory preload, `object+0x11B0` alias writer, or resource-3 copy loop.


## 2026-12-09 handoff: static object descriptors now supply 34 observed map codes

The map-size question is resolved: the former 92-entry description was two adjacent independent maps, each 46 halfwords.

- `0x80017D3C` selects one of 56 fixed 28-byte descriptor rows at `0x80057DAC`; row count is `lh(row+0x0C)`, and its main 12-byte descriptor-array pointer is `lw(row+0x10)`.
- Each main descriptor's first dword is pointer `P). The loop at `0x80018418` writes `P) into a 132-byte slot's `+0x1B8` field.
- The selector call path at `0x80017CD0–0x80017CE0` reads `Q=*(P+0x10)`, then `code_byte=*Q`, and indexes `0x80053868`.
- A full enumeration of the 56 static main descriptor rows recovered 706 valid pointer records and 34 unique code bytes; all 34 map to nonzero resource pairs, with both IDs populated in EPICA. The exact occurrence table is in `XA_SELECTOR_MANIFEST.md`.

**Do not call this the full runtime code-byte domain yet.** The same initializer supports optional entries from the dynamic pointer list saved at `sp+0x11C`; `0x80018510` writes those pointers into the same slot field. That separate list's source remains open.

Next: trace optional-list producer and enumerate its codes; then decode the command blocks in one pair (starting with a main-array pair such as `0x0127/0x0128`) and join command byte 27 to XA selector IDs.


## 2026-12-09 handoff correction: LZSS ring indices wrap on every byte

The earlier "read-index wrap/boundary" item is closed. Initialization `0x80015388` zeroes the 1 KiB dictionary, sets write cursor 958 and clears the persistent decoder globals. Back-reference source cursor is masked per byte by `andi $t1,$t1,0x3FF` at `0x80015500`, inside the copy loop; destination cursor likewise masks at `0x80015514`. Flags are LSB-first, 0 literal / 1 reference. Decoder cursors/state persist across consecutive input chunks.

Validated local output:
- resource 6: compressed `0x33D2` → `0x6FF4`; decoded header +8 equals `0x6FF4`;
- resource 13: compressed `0x3A20` → `0xC3B1`; begins with `VABp`;
- selected pair `0x127/0x128`: `0x39C6E` / `0x6E86A` expanded bytes. Their internal structure and event meaning remain open.

Next: inspect the decoded `0x127/0x128` block schema and trace the separate optional-object pointer list passed to `0x80019B80 → 0x80017530`. Do not repeat the dictionary-boundary analysis.


## 2026-12-09 handoff correction: type-2 resources are raw sector copies

Before continuing, use this corrected queue dispatch (MIPS delay slots included): type 1 → `0x8001479C`, type 3 → `0x800148FC` (LZSS), type 2 → `0x80014FDC` / callback `0x80014D18` (raw CD sectors), type 4 → `0x8001507C` range path.

Type 2 reads directory dword[0] >> 11 plus EPICA base LBA, then copies raw sectors of 0x800 bytes into its destination; tail bytes are transferred in words. It does not initialize or invoke the LZSS decoder. Dispatcher proof: `bne` at `0x80014F88` has delay-slot constant 3 at `0x80014F8C`; comparison at `0x80014FA4` has delay-slot constant 2 at `0x80014FA8`; comparison at `0x80014FD4` has delay-slot constant 4 at `0x80014FD8`.

Therefore the two descriptors built at `0x80017C64` (resources n/n+1) and the extra buffer descriptor built by `0x8006CCF8` are raw resource inputs. For code byte `0x0F`, `0x127/0x128` raw sizes are `0x6320/0x1B630`, fitting their `0x8400/0x1D000) destinations. The LZSS sizes earlier calculated for this pair are invalid and must not be used.

Consumer confirmation: resource-1 `0x80079B84` calls `0x80072AD0` with `a1=state+0x53FB4`. `0x80072AD0` reads first two dword word-offsets and stores derived pointers at object `+0x11A8/+0x11AC`; `+0x11B0` is separately generated from the third table root by `0x8006D010`.

The LZSS per-byte wrap finding remains correct for type-3 resources (e.g. startup resource 6) only.

Next: inspect raw pair `0x127/0x128` internal structure and enumerate optional-object pointer entries from `sp+0x11C`; then join interpreter command byte 27 to XA selectors.


## 2026-12-09 handoff: optional-list producer established; raw pair schema sample

The optional-object pointer list is constructed at EXE `0x80029050`, not loaded from an unlocated global table:
- descriptor dword 0 = saved `$s2` row index;
- 12 candidate records, each `0x38) bytes;
- active test: byte `record+0x56 == 1`;
- stored pointer: `record+0x7C`;
- active pointers are packed from descriptor+4, with remaining zero slots terminating the list.
The caller is `0x80029050 → 0x80019B7C → 0x80017530 → 0x80017D3C`. The initializer assigns each optional pointer to a runtime object slot's `+0x1B8` at `0x80018510). The optional code-byte values remain unresolved; the static 34-value list is not the global domain.

Raw companion structure example: resource `0x128` (for map code byte `0x0F`) begins with dwords `4, 0x1EDE, 0x593C, 0x6D8C`. Parser `0x80072AD0` uses first two dwords to derive relative pointers `+0x10) and `+0x7B78), then table lookup at `+0x7E0C` yields 30 entries and sets object `+0x58)=30. Its caller `0x80079B84` passes the raw buffer at `state+0x53FB4`. Semantics of those records and the role of raw resource `0x127` are open.

Next: enumerate optional-pointer code bytes and map the 30 record descriptors/sub-blocks to their actual consumers. Keep type-2 raw copy separate from type-3 LZSS.


## 2026-12-09 handoff: first concrete command-record → XA selector mapping

Use resource `0x128` from the raw code-byte pair `0x0F → 0x127/0x128`:

- Third root offset `0x593C) yields `T=raw+0x164F0`, the command-block offset table.
- 64 dword offsets; block header `T+4*offset[j]`; record area `header+0x40`; header halfword 0 = record count. All 64 blocks fit, total 514 records, 32-byte stride; byte 26 opcode and byte 27 signed operand.
- `0x8006F338(a0=slot,a1=block_index)` stores `a1) to object `+0x148A` at `0x8006F438`; interpreter reads that field.
- Ten concrete opcode-3 entries now map selectors to sector ranges: blocks 2, 20, 21, 50, 53, 57, 58, 59, 60 and 61. Operand selectors: 41, 14, 15, 44, 3, 14, 15, 15, 30 and 41. The detailed table including record index, raw offset, channel and physical XA sector window is in `XA_SELECTOR_MANIFEST.md`.

Next: trace which command handlers choose those table block indices and map the remaining opcode types. Keep semantic event labels unknown; this proves selector/range use, not track names.


## 2026-12-09 handoff: common command-table schema and all-static-pair XA census

The scan now covers all 34 distinct raw companion resources `n+1` selected by the 34 main-list code bytes. Every one has the same 64-entry word-offset block table and bounded 32-byte command-record layout. Across them are 16,777 records; 272 opcode-3 records map to 11 XA selector IDs: `0,3,14,15,30,32,33,41,44,48,50`. The two code bytes `0x0C` and `0x2C` have no opcode-3 record in their static 64 blocks.

See `docs/XA_SELECTOR_MANIFEST.md` for the full 34-row cross-reference, selector frequency counts, channels and sidecar-sector intervals.

Block selection is runtime: `0x8006F338(a0=slot,a1=block_id)` stores `a1` into object `+0x148A` at `0x8006F438`; `0x8006F53C` later reads that selector. Next trace the per-object block-index table pointers `+0x14D8/+0x14DC`, then enumerate optional-object code bytes. Do not equate the block ID with the XA selector ID.


## 2026-12-09 handoff: resource-1 transition-table pointer source is now known

Do not continue searching for direct stores to resource-1 object `+0x14D8/+0x14DC`: setup writes them through global aliases in `0x8006C9E8`.

Descriptor `D) comes from boot EXE `0x80017098`; it stores `D+0x44 = state+0x14EE` at `0x80017378`. Resource-1 setup then writes:
- slot0 `+0x14D8 → state+0x14EE`;
- slot0 `+0x14DC → state+0x14FE`;
- slot1 `+0x14D8 → state+0x150E`;
- slot1 `+0x14DC → state+0x151E`.

Exact instructions are `0x8006CAA8/0x8006CAB8/0x8006CAC8/0x8006CAD8`. Readers index these tables by the per-object halfword `+0x148C) and pass values into `0x8006F338`; table A uses signed `lh` and `-1` terminates the list, table B uses unsigned `lhu`. Readers: `0x8006F730/0x8006F75C`, `0x80070208/0x80070224`, `0x800711A0/0x800711A4`.

Do not confuse resource-3 stores at same offsets (`0x80081AB8/0x80081AE4`): those write halfword geometry values into a different object layout, not pointers.

Next: find who populates the four main-state arrays at `0x14EE–0x152D), then trace the state conditions and block IDs. Separately, optional object setup has many more `0x80029180` callers than the two previously inspected; its active templates and code-byte domain need their own pass.


## 2026-12-09 handoff: resource-1 transition-array first entries have a runtime writer

The transition arrays are consumed sequentially, not static-only metadata:
- In resource-1 update path `0x80071180–0x80071244`, if `lh(*(O+0)+0x3A)==0`, it reads signed `A[idx]` and unsigned `B[idx]` through the pointers at object `+0x14D8/+0x14DC), passes them to `0x8006F338`, and increments `object+0x148C` after success.
- If the parent halfword is nonzero, it calls `0x8006F338(0,1,1)` and `0x8006F338(1,1,1)), then resets first entries:
  `A0[0]=-1` at `0x8007121C`;
  `A1[0]=-1` at `0x80071228`;
  `B0[0]=1` at `0x80071234`;
  `B1[0]=1` at `0x80071240`.
- The four destination pointers are the ones installed by `0x8006C9E8` and point to `state+0x14EE/+0x14FE/+0x150E/+0x151E).

Open: establish who writes later list indices (if any), and the meaning/producer of parent header halfword `+0x3A`. Keep object-relative `+0x14EE) fields separate from global-state `state+0x14EE` list storage.

## 2026-12-09 handoff correction: two 46-entry maps; template data resides in boot EXE

Do not resume with the old 92-entry map or 0x8006xxxx template addresses.

Primary/secondary maps from the supplied SLPS_014.65:
- Primary 0x80053868, 46 halfwords, all nonzero 0x0109, 0x010B, …, 0x0163.
- Secondary 0x800538C4, 46 halfwords, 39 nonzero 0x00B0–0x00D6, zero indexes 0x0E, 0x15, 0x18, 0x23, 0x24, 0x28, 0x29.
- Primary uses Q[0]; secondary uses Q[1], where Q=*(P+0x10). These are separate fields and maps. File offsets: 0x44068 and 0x440C4.

Optional helpers are independent:
- 0x80029180: 29 direct callers; scans 24 marker bytes at object+0x62+i, writes six-byte entries at object+0x31C+6*i. Known EXE templates: 0x8005BEB0 = 03 03 03 10 12 03, 0x8005BEB6 = 20 20 20 10 00 20, 0x8005BEEC = 00 00 00 00 1B 00.
- 0x80029080: 21 direct callers; scans 12 marker bytes at object+0x56+i, copies 20-byte templates to object+56*i+0x7C. Known EXE templates: 0x8005BD0C and 0x8005BD20; bytes are in the selector manifest.
- Effective template addresses are 0x8005xxxx, because signed negative addiu offsets from lui 0x8006 subtract from 0x80060000. They are not resource-1 offsets.

Next: inventory all 29 and 21 callsites with template pointers/values, then follow each helper's created records into 0x80017D3C and distinguish primary-map Q[0] from secondary-map Q[1].


## 2026-12-09 handoff: optional-helper callsite census saved

Direct JAL counts in the original boot EXE:
- 0x80029180: 29 callsites, six-byte templates, 24 marker slots.
- 0x80029080: 21 callsites, 20-byte templates, 12 marker slots.

Every callsite is mapped to its effective 0x8005xxxx boot-EXE template pointer and exact bytes in XA_SELECTOR_MANIFEST.md. Some templates are reused; the callsite rows are retained separately. Keep the two record layouts separate and continue from the pointer/ID fields that feed Q[0] and Q[1] of the 46-entry primary and secondary maps.


## 2026-12-09 handoff: optional code-byte mapping chain fully linked

Optional construction is now traced end to end:
1. 0x80029180 picks one of 24 six-byte records at object+0x31C+6*i and returns i.
2. 0x80029080 creates one of 12 wider records at R=object+56*i, copies 20 template bytes to R+0x7C, and stores the 6-byte-record index at R+0x90.
3. 0x80028FF0 computes Q=object+0x31C+6*lh(R+0x90), writes Q to R+0x8C, and appends P=R+0x7C to the optional pointer list.
4. 0x80017D3C consumes P; because P+0x10=R+0x8C, it obtains Q. Q[0] indexes primary 46-entry map at 0x80053868; Q[1] indexes secondary 46-entry map at 0x800538C4.

All 29 0x80029180 callsites reduce to 19 unique six-byte template values. Their Q[0]/Q[1] bytes match for every observed template. All indices resolve to populated primary resource n/n+1 pairs and a nonzero secondary value. Four optional codes (0,2,3,0x2A) extend the 34 main-static set to 38 distinct observed primary map values. Full table with primary IDs, secondary map values and raw sizes is in XA_SELECTOR_MANIFEST.md.

Next: trace the downstream read/consumer of the secondary-map result and the state branches selecting each optional template. Do not reopen the now-closed pointer-list linkage or merge the 12-slot and 24-slot layouts.


## 2026-12-09 handoff: secondary map is a compressed-resource index

Do not treat 0x800538C4 as an unlabeled metadata map. Q[1] indexes it; the mapped resource ID is saved in the second local list at sp+0x90. Consumer 0x8001828C–0x80018338 loads each new mapped ID by calling 0x800148FC(id,s4), the type-3 LZSS loader. The decoded output is parsed/installed by 0x80073E20 at 0x8001834C.

Thus:
- primary map 0x80053868 → raw type-2 pair n/n+1;
- secondary map 0x800538C4 → compressed type-3 resource m.

Optional six-byte templates in the current set use equal Q[0] and Q[1], so each selected optional record resolves both resource classes. Do not assume all main descriptors have equal bytes until their full records are checked.

Next: classify the 39 populated secondary resource payloads and follow the 0x80073E20 structure consumers. Keep secondary zero sentinels distinct from missing primary rows.


## 2026-12-09 handoff: secondary map resource class identified as compressed graphics/image sets

The 39 nonzero secondary IDs (0xB0–0xD6) are now confirmed type-3 LZSS resources. After 0x800148FC expands the selected ID, the initializer calls 0x80073E20 with a pointer into the expanded buffer. 0x80073E20 submits one initial and then 16 repeated image transfers through 0x80031348 (LoadImage). All 39 decode fully; payloads share prefix 03 00 88 04 8B 04 and expand to 0x1E80–0x247C bytes.

The manifest contains the complete 39-row offset/size table. Next decode the descriptor records and map their source rectangles/VRAM destinations; also trace zero-secondary-map behavior. Individual texture names are not yet proven.

## 2026-12-09 handoff: secondary resource payload layout is now structurally mapped

All 39 compressed secondary resources share this root header:
{image_start_words=3, image_size_words=0x488, aux_start_words=0x48B, aux_size_words=variable, total_words=expanded_size/4, reserved=0}.
Therefore:
- image data: expanded offset 0x0C, length 0x1220;
- auxiliary block: offset 0x122C, variable length up to 0x1250;
- total length matches the expanded buffer exactly.

0x80073E20 submits one 16×1 image plus 16 6×24 images through LoadImage wrapper 0x80031348. Source pointer advances 0x20, then 0x120 per each of 16 transfers. Do not call the first strip a palette yet; that's plausible, not proven.

The auxiliary block is copied byte-for-byte by 0x80030120 to G+0x863C+unique_index*0x125C. Its first three halfwords are relative pointers. The initializer at 0x800183A4–0x800183D4 turns those into the per-object slot's pointers O+0/O+4/O+8, where O=G+0x1A8+0x84*object_index; O+0x14 gets the unique-resource ordinal. Maximum aux length is 0x1250, 12 bytes under the 0x125C stride.

The p2 subregion at the third relative pointer has 29 increasing u16 offsets and a zero terminator; the last offset equals its subregion length, giving 28 intervals. Pointer-root variants and IDs are in XA_SELECTOR_MANIFEST.md. Semantics of P0/P1/P2 still need static or dynamic consumers.

Next: follow references to object O+0/O+4/O+8 in overlays and runtime code; then interpret the three subtables and trace which fields are used by render/update paths.

## 2026-12-09 handoff: post-load object normalization pass identified

After graphics/auxiliary loading, boot code loops O=G+0x1A8+0x84*i and calls 0x8001965C(O,0) at 0x80018674. This helper reads O+0x10 (original descriptor P) and Q=*(P+0x10), derives/clamps six size/class bytes at O+0x28..O+0x2D, stores their sum at O+0x26, constructs -1-terminated candidate lists at O+0x64/O+0x70 and builds mask O+0x7C.

Important: 0x8001965C does NOT read auxiliary pointers O+0/O+4/O+8. It is an intermediate normalization stage, not the renderer/subtable consumer.

Next trace later object-slot readers for fields O+0/O+4/O+8 and the new candidate arrays/mask. Full address-level logic is in XA_SELECTOR_MANIFEST.md.

## 2026-12-09 handoff: first auxiliary pointer consumer identified (P1 / O+4)

Resource-1 function 0x8007809C computes the object slot O=G+0x1A8+0x84*index and loads P1=*(O+4) at 0x800780E4. It reads the first P1 directory entry: halfword[0] offset in 16-bit units, halfword[1] tuple count; tuple data start P1+2*offset. The function consumes count 4-byte tuples. Bytes 0/1 are signed x/y offsets; bytes 2/3 are additional per-tuple selection/flags. It combines these with input x/y and object flip flags at O+0x48 and writes four XY corners plus per-corner fields into 0x28-byte packet records. O+0x14 (unique secondary-resource ordinal) is used for atlas/VRAM placement. Packet helpers are 0x80033E30 and 0x80033DA0.

All 39 resources validate this P1 directory:
- 38 resources: 18 {offset,count} entries;
- resource 0xC8: 25 entries;
- first group count: 4 for 35 resources, 6 for 0xBC/0xC9/0xD5, 5 for 0xC8;
- 709 groups total; every referenced tuple block fits before P2.
Example 0xB0 first group {0x24,4} at P1=0x68 starts at aux-relative 0xB0.

P1 is now a confirmed geometry/quad-record subtable. P0/O+0 and P2/O+8 are still unconsumed by any identified code path. The direct caller/dispatch path into 0x8007809C and the mapping of its directory groups to the 16×24 VRAM uploads are still open.

## 2026-12-09 handoff: secondary-map zero slots are not explicitly skipped

At 0x8001828C the initializer checks the signed object index for <0; it does not check the mapped secondary resource ID for zero. A new ID, including zero, is passed to 0x800148FC at 0x80018338 and then 0x80073E20 at 0x8001834C. Therefore zero is not a skip sentinel in the loader.

However, the 38 observed main+optional Q[1] keys do not use any of the seven zero positions (0x0E,0x15,0x18,0x23,0x24,0x28,0x29). Treat them as currently unused map slots for the enumerated corpus; do not claim global dynamic unreachability until all descriptor sources are accounted for.


## Mandatory research workflow rule — document at first opportunity

This is a hard project rule, not a preference:

1. As soon as a new binary fact, corrected interpretation, confirmed address/data flow, or useful negative result is established, stop the current analysis and write it immediately to all three canonical documents:
   - `docs/XA_SELECTOR_MANIFEST.md` — detailed evidence, addresses, data layouts, and limits;
   - `docs/RESEARCH_STATUS.md` — current progress, closed items, and remaining work;
   - `docs/HANDOFF.md` — concise next-session continuation point.
2. Do not accumulate several findings before documenting them. One confirmed finding is enough to trigger a checkpoint.
3. After writing, verify the resulting `main` HEAD and record its full commit SHA in the user-facing update. Only then resume analysis.
4. If a finding is provisional, document it as `Open` or `Inferred`, with the exact missing proof. Do not delay documentation merely because its interpretation is incomplete.
5. If a correction invalidates an earlier statement, explicitly mark the old statement as superseded/withdrawn in the same checkpoint; do not silently append contradictory claims.
6. If a GitHub write fails or the branch moves, do not claim the result was saved. Retry against the current HEAD or report the blocker before doing more analysis.

The next research task must never take priority over recording the result just established.


## 2026-12-09 handoff correction: P1 helper has a direct caller

Direct resource-1 JAL callsite: 0x80078DEC → 0x8007809C. Caller takes object index from the local descriptor at stack+0xC90; callee builds O=G+0x1A8+0x84*index and consumes P1 at O+4. The former "direct callers not found" note is superseded.

Next continue tracing consumers of P0/O+0 and P2/O+8; P1's first consumer and one direct caller are now confirmed.


## 2026-12-09 handoff: resource-1 P0/P2 search boundary

P1 has one direct caller: 0x80078DEC → 0x8007809C. No P0/O+0 or P2/O+8 consumer is yet confirmed in the resource-1 slot paths inspected.

Do not mistake the loads at raw offset 0x18E94 for O+0/O+4/O+8. Their base register is set to static address 0x80097924 at 0x18E90, and the code copies fixed 16-byte records to a temporary buffer. That is a static-table copy, not a dereference of the object slot.

Next: pivot to boot/runtime paths and other overlays, preserving the object slot base O=G+0x1A8+0x84*i; no need to re-open the 0x18E94 false lead.


## 2026-12-09 handoff: P0 four-section directory decoded, meaning still unknown

All 39 secondary resources have a four-u16 offset directory at P0. The entries are strictly increasing byte offsets relative to P0 and partition the interval up to P1:
- common 35 resources: P0 length 0x60, offsets (8,27,46,71);
- 0xC5: P0 length 0x44, offsets (8,24,40,53);
- 0xC8: P0 length 0x6C, offsets (8,27,46,77);
- 0xCB: P0 length 0x5C, offsets (8,27,46,68).
The four internal subregion formats and P0/O+0 consumers remain open. P1/O+4 is the known quad geometry path at 0x8007809C; P2/O+8 remains unconsumed.

## Overlay address correction: remove the erroneous +8 bias from resource-1 runtime VAs — 2026-12-09

This correction supersedes the earlier resource-1 VA labels for the P1 geometry helper and its caller. The disassembly's offsets are relative to the beginning of `resource1.bin`, and the overlay is loaded at `0x8006BDB8`; no extra 8-byte header bias is applied to instruction addresses.

Direct proof:
- Resource-1 raw offset `0xD034` contains the MIPS instruction `jal 0x7809C`; its absolute runtime target is `0x8007809C).
- Resource-1 raw offset `0xC2E4` is exactly `0xC2E4-0xD034) bytes away from that call's target mapping, and `0x8006BDB8 + 0xC2E4 = 0x8007809C). Raw offset `0xC2E4` begins the P1 geometry helper's stack-frame prologue.
- Within that helper, the `lw P1,4(O)` instruction at raw offset `0xC32C` maps to runtime `0x800780E4), not `0x800780EC).
- The direct caller at raw offset `0xD034` maps to runtime `0x80078DEC), not `0x80078DF4`.

Corrected values:
| Meaning | Earlier incorrect VA | Correct VA |
|---|---:|---:|
| P1 helper entry (raw 0xC2E4) | 0x800780A4 | 0x8007809C |
| P1 pointer load O+4 (raw 0xC32C) | 0x800780EC | 0x800780E4 |
| direct JAL callsite (raw 0xD034) | 0x80078DF4 | 0x80078DEC |

The raw offsets and data-flow conclusions remain unchanged: the helper computes `O=G+0x1A8+0x84*object_index`, loads P1 from `O+4), and parses the first P1 directory entry into 4-byte geometry tuples. Only the absolute runtime VA labels are shifted back by 8 bytes. Future overlay VAs must use `runtime_VA = 0x8006BDB8 + raw_offset` for this image.


## 2026-12-09 handoff: resource-1 P0/P2 false leads triaged

Do not mistake these for auxiliary-slot consumers:
- raw 0x18E94 copies fixed 16-byte entries from static address 0x80097924;
- raw 0x15B80 (runtime 0x80081938) is a rectangle-bounds helper called nine times; reads descriptor +0x2E/+0x2F and writes four output bytes;
- raw 0x1A100 (runtime 0x80085EB8) is an allocator-backed descriptor constructor, only called by raw 0x02094 after a local descriptor is initialized. It allocates four heap buffers at fields +0x30/+0x34/+0x38/+0x3C; paired destructor is raw 0x1A1A0.

None of these proves use of boot object slot O+0/O+4/O+8. Known P1 geometry helper remains raw 0xC2E4 / runtime 0x8007809C, caller raw 0xD034 / runtime 0x80078DEC. Next pivot to boot-level callback routing and the other resource images for P0/P2.


## 2026-12-09 handoff: P0 now has a confirmed resource-1 consumer

Resource-1 raw function `0xA628` (runtime `0x800763E0`) reads the boot-slot P0 pointer:
- Loads `G=*(0x80066628)` at raw `0xA634`.
- Per-object loop: `O=G+0x1A8+0x84*i`; current `$s16) starts at G, `O) is formed at `0xA7F8`, and stride `0x84` is advanced at `0xA8F8`.
- `lw $a0,0x1A8($s16)` at raw `0xA854` reads `P0=*(O+0)`.
- A 0..3 phase built from `G+0x5C` and object byte `O+0x42` indexes the four halfword offsets at P0. The selected `P0+offset` byte record populates `O+0x44..O+0x48`.
- The follow-up helper at raw `0xA8F0` targets runtime `0x80073F74`; its role is still open.

This closes P0/O+0 consumer existence and direct use of all four P0 region choices. Still open: record field meanings, helper 0x80073F74, and any P2/O+8 consumer. Continue with P2 next; do not repeat the P0 pointer-writer/offset-directory discovery.


## 2026-12-09 handoff: P2 first consumer found

P2 is read in resource-1 helper raw 0x81BC (runtime 0x80073F74), called by the P0 object-slot processor. It receives O in a0 and saves it in $s4/$20. It parses P1 tuples from O+4; tuple byte 3 controls the P2 branch:
- byte3 < 0x10: skip P2;
- byte3 >= 0x10: raw 0x8778 loads P2=*(O+8) (runtime instruction VA 0x80074530);
- raw 0x8784 reads u16 at P2 + 2*(byte3-16), raw 0x8790 forms P2+offset;
- raw callsite 0x878C passes that P2-selected record pointer to helper raw 0x15604.

This closes P2/O+8 consumer existence and proves the linked P0→P1→conditional P2 path. Next decode raw helper 0x15604 and enumerate actual tuple byte-3 values/P2 indices across all 39 resources. Keep semantics unnamed until the helper confirms them.


## 2026-12-09 handoff correction: follow P2 into base EXE, not overlay offset

At resource-1 raw 0x878C the call word is 0x0C005581. MIPS J-format resolves this to absolute boot-EXE VA 0x80015604. Do **not** decode resource1.bin raw offset 0x15604 as the callee; its matching offset is coincidental. Call arguments: a0 = P2 + selected u16 offset, a1 = scratch/destination pointer $s16. Next inspect boot.dis at VA 0x80015604; the P2 directory lookup itself (P2+2*(tuple_byte3-16)) remains confirmed.


## 2026-12-09 handoff: P2 records are compressed 6×24 image uploads

Follow P1 tuple byte 3 into P2:
- value <16: no P2 image branch;
- value >=16: load P2=O+8, lookup u16 at P2+2*(byte3-16), form source pointer P2+offset;
- call base-EXE decoder 0x80015604 (code file offset 0x5604; MIPS JAL target is absolute 0x80015604), with a0=source and a1=output buffer.
- The resource-1 caller allocates staging output at G+0x6E9C+0x120*counter, counter range 0..20. After decode it submits LoadImage 0x80031348 with RECT width=6, height=24. Thus P2 is a directory of compressed image pieces, uploaded as 6×24 VRAM rectangles.
- This is not the resource-directory LZSS codec 0x800153C8. Keep decoder grammar/color depth unnamed until proven.

Next: disassemble the exact bitstream format in boot decoder 0x80015604 and enumerate the P1 byte-3 values/P2 indices reached across all 39 resources.


## 2026-12-09 handoff: P2 index reachability from the full P1 tuple corpus

All P1 groups in all 39 secondary resources have now been parsed: 2,934 four-byte tuples. Tuple byte 3 spans 0–39; 881 records have values 16–39 and select P2 indices 0–23 (index = byte3-16). No tuple references P2 indices 24–27. These four table entries are unused by the parsed static data corpus, but dynamic reachability has not been ruled out.

Important: the first P1 group in each resource contains only values 0–9 (163 tuples total), so it never selects P2. The helper chooses P1 group using O+0x47. P0 parsing sets O+0x47, so the P0-selected record determines which P1 group is processed.

The full byte-3 frequency table is in XA_SELECTOR_MANIFEST.md. Next map P0 records/phases to O+0x47 and inspect the P2 compressed payloads; don't use first-group-only counts as a proxy for all groups.


## 2026-12-09 handoff: initial P0 state now joined to P1 groups

The initial P0 parse (O+0x44=O+0x45=0) computes P1 group index O+0x47 = record[1 + (record[1] >> 1)]. Across the four P0 subregion starts in all 39 secondary resources, 156 records resolve to valid P1 groups:
- group 0: 109;
- group 2: 4;
- group 4: 3;
- group 6: 1;
- group 8: 2;
- group 10: 33;
- group 15: 4.

Those selected P1 groups contain 648 tuples, including 109 byte-3 values >=16 that select P2 indices 1,3,5,6,7,9,10,11,13,14,15,16,17,19,21,23. This census covers initial records only, not subsequent P0 cursor states.

Next trace the P0 nonzero/cursor branch to get further groups, then decode actual P2 compressed payloads.


## 2026-12-09 handoff correction: P0 initial group key is byte 1 directly

The earlier formula `record[1+(record[1]>>1)]` was wrong and the associated census is withdrawn. Raw 0xA8E4 reads P0record[1], and raw 0xA8F0 stores it as O+0x47. P0record[2]>>1 is stored separately as O+0x45 at raw 0xA8B4–0xA8C0; it is not used to calculate the P1 group index.

Corrected 156 initial P0 starts across 39 resources produce group indexes:
0=72, 2=1, 4=3, 5=1, 8=3, 9=2, 13=36, 14=2, 15=1, 17=33, 21=2.
All are in P1 bounds. The corresponding selected groups contain 649 tuples, of which 11 trigger P2 (indices 1,5,10,11,12,14,15). This is only the initial branch; later P0 cursor state is open.


## 2026-12-09 handoff: complete P0 counted-triplet stream and P1/P2 coverage

All 39 secondary resources now have their four P0 subregions decoded as counted triplet streams:

- Grammar: leading u8 count, then count × 3-byte entries.
- Entry byte0 = P1 group index (copied to O+0x47); byte1 is shifted right one into O+0x45 countdown; byte2 copied to O+0x48.
- O+0x44 tracks remaining records; P0 cursor O+0x46 advances by 3 after each entry expires. This is the confirmed sequential reader behavior in resource1 raw 0xA874–0xA8F0.
- 156 subregions, 1,084 records; 154 have no tail, while C5 phase3 and CB phase3 have exactly two trailing zero pad bytes after the declared records. All P1 group references are in bounds; all group IDs 0–24 appear.
- Expanding selected P1 groups gives 4,510 tuples; 1,318 enter P2. All P2 indices 0–23 are used; 24–27 are not referenced in this static corpus.
- Full frequency tables are in XA_SELECTOR_MANIFEST.md. Prior initial-record-only P0 count was a subset, not the full P0 stream coverage.

Next: decode base-EXE bitstream helper 0x80015604 precisely and determine output payload/pixel format; investigate what triplet byte1/countdown and byte2/O+0x48 mean; trace which runtime state selects each P0 phase.


## 2026-12-09 handoff: P2 codec is LZW-style; all 1,092 records decode to 6×24 VRAM-word rectangles

Use base-EXE VA 0x80015604 (not an overlay-relative function). It reads MSB-first bits from little-endian 32-bit words. Code width starts at 9; literals 0–255; 0x100=end, 0x101=width increase, 0x102=clear/reset; next dictionary code starts 0x103. Dictionary is prefix/suffix LZW-style. P2 sample streams do not use clear or width-increase commands.

All 39 resources have 28 P2 intervals, for 1,092 total. Every interval decompresses without error to exactly 0x120 bytes; compressed size range 0x20–0xD4. That equals staging stride 0x120 and a LoadImage rectangle of 6×24 VRAM words (each transfer word is 16 bits). It does not establish 16bpp texture pixels. Exact P2 TPF/texel depth, CBA/CLUT source, and visual identity remain open.

Next: map P2 index/ordinal to VRAM rectangle coordinates and correlate the P2 pieces with the P1 tuple selection. Do not assume these are the separate 16 image blocks in the root image section.


## 2026-12-09 handoff: P2 VRAM atlas coordinates closed

Do not confuse P2 directory index with the global atlas slot:
- P2 index = P1 tuple byte3 − 16; it selects the compressed source interval.
- Global upload ordinal = G+0x13D8; guard <21.
- Output staging = G+0x6E9C+0x120*ordinal.
- LoadImage RECT: x=0x1C0+6*(ordinal mod6), y=0x100+24*floor(ordinal/6), w=6, h=24.
- Coordinates formed raw 0x8794–0x87E8; LoadImage at 0x87EC; ordinal increment/write at 0x87F4–0x87FC.
This gives a 6-column ×4-row atlas, 21 occupied slots, origin (0x1C0,0x100), extent 36×96. P2 content index and global atlas slot are independent.

Next: compare this P2 atlas against the separate root image-section upload path (16×1 +16×6×24); don't assume same tile content from matching dimensions.


## 2026-12-09 handoff: root image atlas and P2 atlas are separate; byte-level comparison complete

Root image upload path:
- helper resource-1 raw 0x8068 = runtime 0x80073E20; boot caller 0x8001834C passes unique secondary-resource ordinal N in a1.
- N starts at zero and increments only for each new secondary ID at boot 0x800183CC; the per-pass object list is bounded to 32 records.
- One 16×1 transfer uses x=0x2C0+16*(N mod12), y=0xF0+floor(N/12).
- Sixteen 6×24 transfers use, for k=0..15: q=floor(N/6), r=N mod6, z=16*r+k, x=0x2C0+64*q+6*(z mod10), y=24*floor(z/10). Source offsets 0x20+0x120*k. Keep the 16×1 strip unnamed; no proof it is a CLUT.

P2 atlas is independently assigned by G+0x13D8: x=0x1C0+6*(counter mod6), y=0x100+24*floor(counter/6), 6×24, maximum 21 uploads. Nominal y regions are separate (root 0..0xF3, P2 0x100..0x15F).

Across the decoded corpus:
- root: 624 6×24 blocks, 512 unique payloads;
- P2: 1,092 6×24 blocks, 716 unique payloads;
- exactly one shared unique 288-byte payload: root resource 0xC8 tile13 equals P2 resource 0xC8 indices21/23/26/27.
This closes the “same dimensions imply same atlas” question; the paths are separate collections with one duplicated payload. Full byte-address/formula notes are in XA_SELECTOR_MANIFEST.md.

Next: inspect LoadImage/GPU command packing for root ordinals 30–31 whose raw RECT X reaches 0x400; identify the 16×1 strip's real consumer; continue semantic tracing of P0 triplet byte1/2 without naming fields prematurely.


## 2026-12-09 handoff: P0 triplet counters and LoadImage X>=0x400 boundary

P0 triplet interpretation now supported at byte level:
- byte0 = P1 group index;
- byte1 / 2 = repeat count for the P1 helper. Parser stores byte1>>1 to O+0x45, decrements it, and calls the helper immediately; while the countdown remains nonzero, subsequent updates call the same helper without consuming another triplet. Observed repeat counts 1–5.
- byte2 = XOR modifier stored at O+0x48; P1/P2 helper XORs it with O+0x49. All 1,084 static triplets use byte2=0.

Root atlas boundary:
- 0x80031348 is base-EXE LoadImage wrapper, boot offset 0x21348. It keeps RECT* and image-data pointer, calls 0x80031104 for runtime bounds/mode validation, then sends original RECT* and image data to callback loaded indirectly from 0x8005C26C+8 (context at +0x20).
- No 0x3FF mask appears in the wrapper; 0x31104 may reject based on runtime bounds but does not mutate RECT in the inspected instructions.
- Root ordinals 30–31 compute X>=0x400. Actual callback behavior is unknown until pointer initialization/target is resolved. Do not claim wrap/success/rejection.

Next: resolve global callback initializer/target for 0x8005C26C+8; then resume the still-open P0 semantic mapping and the 16×1 strip consumer.


## 2026-12-09 handoff: LoadImage callback pointer resolved; final handler next

Global 0x8005C26C points to dispatch structure 0x8005C22C. Its +8 field is 0x80032F10; +0x20 field is 0x80032940. Base wrapper 0x80031348 invokes 0x80032F10 with original RECT* and image data. The 0x80032F10 wrapper queues/waits, then indirectly calls the 0x80032940 handler with the same RECT* and data; no coordinate mask/rewrite occurs in this wrapper.

Next: inspect base-EXE function 0x80032940 and its callees, tracing RECT.x to the GP0/GPU command word. Specific unresolved case: root resource ordinals 30–31 calculate X >= 0x400. Do not conclude wrap/rejection until final packet field operation is seen.


## 2026-12-09 handoff: root X>=0x400 result closed — GPU wraps to left edge

The final handler is base EXE 0x80032940 (offset 0x22940), reached through 0x8005C22C+0x20. It receives RECT* and image data. It may clamp RECT.w/h against runtime maxima (global 0x8005C278/0x8005C27A), but leaves x/y untouched. At raw 0x22ABC it loads the packed RECT[0] x/y word and writes it directly to the GP0 data port through pointer slot 0x8005C378; RECT+4 w/h follows at 0x22AD8.

PS1 GP0 CPU→VRAM transfers use Xpos AND 0x3FF and Ypos AND 0x1FF, with no carry between axes (PSX-SPX GPU memory transfer documentation). Hence root ordinals 30–31 raw X 0x400–0x43C are seen by the GPU as 0x000–0x03C; the separately computed Y rows remain unchanged. This is hardware wrap to the left VRAM edge, not a software clamp. Supersedes the former “callback behavior unknown” note.

Next: determine whether the wrapped edge uploads are referenced or overwritten later, then continue with the 16×1 strip consumer and P0 phase/state semantics.


## 2026-12-09 handoff: root strip = per-resource 16-color CLUT; root textures are 4bpp

The resource-1 P1 helper raw 0xC2E4 (runtime 0x8007809C) writes the FT4 packet fields directly. `$18=packet_base+6` at raw 0xC394; store at raw 0xC4C4 to 0x8($18) is packet+0x0E (CBA), and store at raw 0xC47C to 0x10($18) is packet+0x16 (TPAGE). Helper 0x80033E30 sets FT4 command 0x2C.

CBA formula: x=0x2C0+16*(N mod12), y=0xF0+floor(N/12), encoded `(y<<6)|(x/16)`. It exactly matches the 16×1 strip LoadImage rectangle for the same unique-resource ordinal N. Therefore the strip is the resource's 16-entry CLUT.

TPAGE formula: TBX=11+floor(N/6), with TBY/ABR/TPF zero. TPF=0 means 4bpp; page X base equals root tile band `0x2C0+64*floor(N/6)`. Each 6-word×24-row root tile is therefore 24×24 texels at 4bpp, using that CLUT.

Scope: this is proven for the root tuple byte3<16 path. The P2 byte3>=16 branch skips these CBA/TPAGE writes, so do not project 4bpp/CLUT onto P2 without inspecting its draw state.

Next: identify P2 draw packet/TPage state independently; then correlate root tile UVs/CLUT selections with actual sprite/object identity.


## 2026-12-09 handoff: P2 render branch has no local CBA/TPAGE writes

In resource-1 FT4 builder raw 0xC2E4 / runtime 0x8007809C:
- tuple byte3 read at raw 0xC440;
- branch at raw 0xC44C sends byte3>=16 to common path raw 0xC500;
- root-only path byte3<16 writes TPAGE packet+0x16 at raw 0xC47C and CBA packet+0x0E at raw 0xC4C4.

The P2 branch bypasses both stores. Do not infer its CBA/TPAGE as zero: a caller/template may initialize the packet fields. Next inspect the output packet buffer passed in a3 (in the current caller it is a stack buffer under sp+0xD38) and find who sets +0x0E/+0x16 for P2 records. Determine P2 TPF/CLUT/page separately; root 4bpp proof does not automatically transfer.


## 2026-12-09 handoff: P2 FT4 packets are staged in two alternating stack banks

Boot helper 0x80034450 returns halfword 0x8006819C. Setup clears it at 0x80033F44; the toggle routine stores `old<1` back at 0x80034678, so the selector alternates 0/1. Resource-1 caller raw 0xCFFC computes `sp+0xD38+0x140*selector` and passes it as a3 to P1 helper at raw 0xD034. Packet stride is 0x28, exactly eight combined packets per 0x140-byte bank; bases are sp+0xD38 and sp+0xE78.

CBA/TPAGE boundary remains open:
- command helper 0x80033E30 initializes only packet bytes +3=9 and +7=0x2C;
- root branch byte3<16 writes CBA +0x0E and TPAGE +0x16;
- P2 branch byte3>=16 skips both stores;
- caller's bank-pointer arithmetic does not initialize those fields.
Because banks alternate and stack is reused, bytes could persist from a previous use; no claim that they are zero/uninitialized is justified.

Next: trace both banks' reuse and all writers to packet+0x0E/+0x16, then determine P2 TPF/CLUT/page separately.


## 2026-12-09 handoff: resource-1 initializer is reached via boot state dispatcher 7

Boot EXE raw 0xC480 dispatches on G+0x16C through table 0x800111F4. Entry 7 (0x80011210) targets resource-1 VA 0x8007858C via direct JAL at boot raw 0xC514. a0 is *(G+0x1384) from raw 0xC498. Resource-1 VA 0x8007858C = overlay raw 0xC7D4; it creates its own 0x1000 stack frame, then computes P1-helper output pointer sp+0xD38+0x140*selector.

Boot selector 0x8006819C is read by 0x80034450 and toggled by 0x800345F0. Five direct toggle calls: boot raw 0x2DE0, 0x3B34, 0x6208, 0x7A08, 0x7C28. Each selected 0x140-byte bank holds 8 0x28-byte packets. The selector is shared boot graphics state, not a counter dedicated only to the P1 renderer.

P2 CBA/TPAGE remains open: root tuples set +0x0E/+0x16, P2 branch skips them; the dispatcher does not pass or initialize these buffers. Don't infer defaults or P2 depth.

Next: locate the outer event/update loop that invokes dispatch state 7 and compare with toggle calls; continue searching concrete writers/retained state for P2 packet +0x0E/+0x16.


## 2026-12-09 handoff: direct caller and cadence boundary for state-7 dispatch

Boot function 0x80019B7C (raw 0x9B7C) prepares object/resource state, calls 0x80017C64 with the slot at descriptor+0x174, runs setup helpers, then calls the state dispatcher 0x8001C480 once at raw 0x9C0C. The dispatcher chooses by G+0x16C and supplies a0=*(G+0x1384); state 7 selects resource-1 VA 0x8007858C. After return, the caller invokes 0x80076AFC, 0x80019DAC and 0x800763E0, then continues based on s0+0x19E.

There is no local loop repeating the dispatcher inside 0x80019B7C. This is a confirmed preparation/dispatch/post-dispatch sequence, not evidence of per-frame repetition. Other callers of 0x80019B7C and global re-entry cadence remain open. Do not infer the two stack packet banks persist between invocations or supply inherited P2 CBA/TPAGE.

Next: enumerate callers of 0x80019B7C, then continue finding concrete CBA/TPAGE initialization for tuple byte3>=16.


## 2026-12-09 handoff: direct caller of the state-7 preparation/dispatch sequence identified

Static boot EXE scan:
- Only one direct JAL to 0x80019B7C: from raw 0x19050.
- Caller 0x80018F2C builds the local descriptor at sp+0x10 from up to 12 optional wrappers (stride 0x38), resolving each wrapper to the selected six-byte record at object+0x31C+6*index, writing that pointer at wrapper+0x8C, and appending wrapper+0x7C.
- It calls 0x80019B7C after the list is built; on return it calls 0x80016144.
- 0x80019B7C has one direct call of dispatcher 0x8001C480 at raw 0x9C0C. State 7 targets resource-1 VA 0x8007858C.
- Neither loop in 0x80018F2C nor 0x80019B7C repeats the dispatcher in a per-frame loop. Other indirect/re-entry paths are not ruled out.
- The resource-1 handler has its own 0x1000 stack frame, with two packet banks at sp+0xD38/sp+0xE78. No persistence of their contents across invocations is demonstrated.

Next: check callers and function-pointer references of 0x80018F2C/0x80019B7C; inspect 0x80016144 return/status path; continue concrete packet CBA/TPAGE field tracing for P2.


## 2026-12-09 handoff: 0x80081904 / 0x800819C0 checked; P2 FT4 source not established

- 0x80081904 (overlay raw 0x15B4C) calls boot helper 0x80020028 with script string 0x8006C134 (starts `NOW LOADING`), state halfword G+0x146C, and G+0x142C. It does not set graphics packet fields.
- 0x800819C0 (overlay raw 0x15C08) creates a separate GT4 record at fp+0xA9FC, fp=*(G+0x1384). It writes CBA=0x7C80 at packet+0x0E and TPAGE=a2−16 at packet+0x16. The state-7 call at raw 0xD094 passes a2=0x2E, so that separate GT4's TPAGE is 0x001E.
- This packet is not the P1 FT4 staging bank at sp+0xD38/sp+0xE78. No write/copy from the GT4 record into that bank has been demonstrated. Do not label 0x7C80/0x001E as P2 FT4 values.
- P2 FT4 builder 0x8007809C still skips its CBA/TPAGE stores for tuple byte3>=16, and the common tail leaves packet+0x0E/+0x16 untouched. The producer for those fields remains open.

**Correction:** LoadImage RECT width counts 16-bit VRAM words. P2's 6×24 rectangle and 0x120-byte output mean six transfer halfwords per row for 24 rows; no P2 16bpp texel-depth conclusion follows. Root TPF=0 establishes 4bpp only for the root branch.

Next: trace any write/copy to +0x0E/+0x16 of the two state-7 FT4 banks, and prove whether those values are initialized or retained across bank reuse before assigning P2 TPF/CBA.


## 2026-12-09 handoff: stack aliases corrected; research status 76%

### New confirmed facts

- 0x80081938 is a leaf rectangle-classification routine, not a texture-packet initializer. It derives four bounds from signed object bytes +0x2E/+0x2F, quantized in 16-unit steps, returns class 0..3, and has nine direct resource-1 callers.
- The direct state-7 caller chain has exact frames: 0x80019B7C=0x20; 0x80017530=0x28; 0x80017D3C=0x150; nested loader 0x800148FC=0x848. The state dispatcher separately allocates 0x18 bytes before calling the 0x1000-byte resource-1 handler.
- With C=SP at boot callsite 0x80019050, state-7 P1 banks are C−0x300 and C−0x1C0. First packet CBA/TPAGE addresses are C−0x2F2/C−0x2EA and C−0x1B2/C−0x1AA.
- The final 0x800148FC call from 0x80017D3C is at raw 0x8644 and saves RA=0x8001864C at C−0x19C. This equals bank 1 packet 0 offset +0x24, **not** its CBA field. Withdraw the earlier assertion that the saved RA overwrites CBA.
- Bank 1 CBA/TPAGE addresses coincide with offsets +0x82E/+0x836 in the 0x800148FC frame, inside the local area based at SP+0x828 passed to 0x8003E14C. Address overlap is proven; actual writes to those exact bytes are not yet proven. The post-loader setup path is also not yet checked for later overwrites.

### Current progress

**Overall documentation: 76%** across ten equally weighted technical research areas (not game implementation or playability). P2 FT4 CBA/TPAGE provenance: **55%**. The detailed table and denominator are in RESEARCH_STATUS.md.

### Next actions

1. Inspect 0x8003E14C's exact writes and all post-loader setup functions against bank 0 offsets +0x6EE/+0x6F6 and bank 1 offsets +0x82E/+0x836.
2. Determine whether the subsequent setup sequence writes or preserves these two halfwords before state 7.
3. Then inspect P1 helper packet emission and establish final P2 TPF/TPAGE/CBA; do not infer them from the separate GT4 packet's 0x7C80/0x001E.

## Latest automatic-continuation checkpoint — 2026-12-09

- Inspected boot `0x800148FC), helper `0x8003E14C), and CD dispatcher `0x8003EF64`.
- Confirmed that the Setmode parameter at `sp+0x828) is read into global `0x8006197C), while the Setloc parameter at `sp+0x810) is read into globals `0x80061978..0x8006197B). The dispatcher’s optional output copy is skipped because all these calls pass `a2=0`.
- This helper chain does not write the P2 bank-1 CBA/TPAGE aliases at loader-frame `sp+0x82E` / `sp+0x836`. The exact later writer remains open.
- Next: inspect the remaining post-loader setup calls and their child-function stores against both banks' exact CBA/TPAGE offsets. Do not stop at this checkpoint.

## Latest automatic-continuation checkpoint — 2026-12-09

- Disassembled `0x80012D80`, `0x80012BE4`, `0x80017070`, and `0x80016E6C`.
- Found a conditional post-loader re-entry path to `0x800148FC` for resource IDs 5–8. Its nested stack-frame arithmetic places its own packet banks over part of the earlier P1 packet-bank range; the previous bank-1 CBA/TPAGE addresses coincide with fields in nested bank-0 packet 2.
- This is a proven stack-address alias, not yet proof that the nested code writes these specific fields or executes before state 7. Preserve that distinction.
- Next: evaluate the `0x80012D80` branch conditions and temporal ordering; follow the nested `0x800148FC` path to the exact packet writes. Continue without waiting for approval.

## Latest automatic-continuation checkpoint — 2026-12-09

- Inspected EPICA resource ID 3 raw offsets `0x5CAC–0x5CE0`; corrected the earlier unproven runtime address attribution. This payload-relative MIPS block temporarily writes `0x80063AA8 & 0x0FFF`, calls VA `0x80070DBC`, then restores the original halfword. Its runtime load base and caller are not yet established.
- The `0x010F` bits tested by boot `0x80012D80` survive the temporary mask. Do not equate resource-3 raw `+0x5CAC` with runtime VA `0x80075CAC`: that VA maps to different resource-1 bytes under the known resource-1 base.
- Next: establish resource-3 load base/caller and resolve `0x80070DBC`; search for actual global flag setters and check the `0x80012BE4` re-entry branch's timing relative to state 7. The nested resource-5–8 `0x800148FC` stack alias remains a possible overwrite, not a proven store.

## Latest automatic-continuation checkpoint — 2026-12-09

- Swept full boot and extracted overlay payloads 0–3 for aligned MIPS store instructions with direct offsets corresponding to globals `0x80063AA8` and `0x80063AB6`.
- Confirmed boot `0x80012BE4` clears both halfwords (`0x80012C9C` and `0x80012CA8`) before calling `0x80017070`; the only overlay direct stores to `0x80063AA8` are resource-3 raw `+0x5CCC` and `+0x5CE0`, a temporary mask and restore. No direct store to global `0x80063AB6` was found in payloads 0–3.
- Scope is limited to direct, aligned displacement-form stores in the inspected images; indirect stores/copies and any unexamined runtime code are not excluded. Resource-3 runtime mapping remains unresolved.
- Next: trace writers to global word `0x80063AA4` and map the boot state/object path that supplies the `0x3AA8/0x3AB6` gate values after reset. Continue immediately.

## Latest automatic-continuation checkpoint — 2026-12-09

- Traced boot `0x80016E6C`: it loads/prepares resource IDs 5–12 and sets global word `0x80063AA4=1` only at `0x80017054`, after `0x80013C58` and the resource calls.
- `0x80012BE4` clears global halfwords `0x80063AA8` and `0x80063AB6` before calling `0x80017070 → 0x80016E6C`, so this path re-arms `AA4` after clearing both flags.
- The separate caller `0x8002A808` sets `AA4=0` immediately before its `0x80012D80` call (`0x8002A854`), guaranteeing that the `AA4==1` branch cannot be taken for that call; it restores `AA4=1` later at `0x8002A910`.
- Next: find writers to the `AA8/AB6` flag bits, and classify the other `0x80012D80` call sites by whether their surrounding state allows the nested resource-5–8 loader. Do not equate inferred state names with proven semantics.

## Latest automatic-continuation checkpoint — 2026-12-09

- Audited two more boot-side loops. `0x8002D3E0` clears `0x80063AA4` at `0x8002D414`, calls `0x80012D80` at `0x8002D41C`, and restores `AA4=1` at `0x8002D4C0`. The loop around `0x8002E0D4` clears at `0x8002E0D4`, calls the checker at `0x8002E0D8`, and restores `AA4=1` at `0x8002E184`.
- Together with `0x8002A808`, three distinct boot update loops force the `AA4==1` gate false while invoking `0x80012D80`; they cannot trigger its conditional resource-5–8 reloader at those call sites.
- Next: classify the other `0x80012D80` callers, especially main boot caller `0x80019BEC` and overlay caller `0x800737D4`, and establish whether the conditional re-entry can occur before state 7.

## Latest automatic-continuation checkpoint — 2026-12-09

- Mapped resource-3's internal absolute-call graph against the known overlay base `0x8006BDB8`. Raw `+0x5CAC` calls VA `0x80070DBC`, which maps to raw `+0x5004`; that block calls VAs `0x80071A64`, `0x80071B50`, `0x80071F90`, which map back to raw `+0x5CAC`, `+0x5D98`, and `+0x61D8`, each a function prologue. This strongly infers the shared overlay base but is not yet a substitute for reading the loader's destination field.
- Under that mapping, the mask wrapper is VA `0x80071A64` and its target/update function is VA `0x80070DBC`. The latter reads global `0x80063AB6` bits `0x0100/0x0800` and `0x80063AA8` movement/control bits while updating the object at `0x80085EF8`; it does not directly write either global halfword.
- Resource 1 has different bytes at the same VA `0x80070DBC` (zero + epilogue), consistent with alternative overlays sharing the address window.
- Next: find the exact loader invocation and destination for resource ID 3; then trace indirect producers for the global gate bits. Preserve the shared-base mapping as strongly inferred until the loader confirms it.

## Latest automatic-continuation checkpoint — 2026-12-09

- Found the indirect flag writers: boot `0x80012D80` calls `0x80013190` twice (`0x80012E50` for input slot 0 at `0x80063990` using descriptor table `0x80053558`; `0x80012E60` for slot 1 at `0x800639B2` using `0x80053574`).
- Slot-0 table `0x80053558` points `+0` to current state `0x80063AA8` and `+4` to edge state `0x80063AB6`. For type nibble 4, `0x80013190` writes the active-low 16-bit sample `~((record[2]<<8)|record[3])` to AA8, then writes `new & (old ^ new)` to AB6 (newly-active edges). Type nibble 1 uses the restricted mask `~record[3] & 0x000C` and updates additional byte destinations.
- This resolves why an immediate-address store scan missed the writers: the stores are indirect through descriptor pointers. Prior scan scope remains valid only for direct stores.
- Next: trace the producers of both input-record buffers (`0x80063990`, `0x800639B2`) and identify the input packet type values 1/4; establish whether `0x80012D80` evaluates AA8/AB6 before or after a fresh sample in its callback cadence. Continue automatically.

## Latest automatic-continuation checkpoint — 2026-12-09

- Inspected boot helper `0x80013340`. Argument `a0=0` selects raw input buffer `0x80063990`; nonzero selects `0x800639B2` (+34 bytes). It validates byte 0 == 0 and `(byte1 >> 4) == 1`, then reads bytes +4/+5 into two halfwords at output `a1`; invalid records produce two zero halfwords.
- This confirms two 34-byte structured raw-input slots and a second consumer/accessor, but no device/protocol label is assigned yet. No direct JAL to `0x80013340` appears in the current aligned call sweep; an indirect caller remains possible.
- Next: find the producer of these raw input buffers through initialization, SIO/DMA setup, callback registrations, or indirect references. Also resolve indirect use of `0x80013340`.

## Latest automatic-continuation checkpoint — 2026-12-09

- Inspected both direct registration sites for frame callback table `0x80063A10`. Boot `0x8001EB2C` registers `0x8001EBDC` with `a2=0` (state 1, one-shot); resource1 `0x80086350` registers `0x8008638C` likewise.
- Both callbacks iterate transfer entries and call `0x80031348`; that helper forwards a descriptor through a method at backend object vtable offset `+8` (`*(0x8006C26C)+8`). Neither callback reads/writes `0x80063990` or `0x800639B2` in its inspected body. Thus these known callback registrations are not the raw input producer.
- Next: trace device/SIO initialization at `0x80030D20`, BIOS wrapper `0x80033D30` (`A0/0x49`), and backend object `0x80062EA4`; locate the hardware/IRQ producer for the two 34-byte input buffers. Callback-queue timing alone is insufficient to identify the source.

## Latest automatic-continuation checkpoint — 2026-12-09

- Corrected the `0x80030D20` device-init lead: its call to `0x80033D30` passes the masked object value to BIOS vector `0xA0` with function `0x49`, which is `GPU_cw` (GP0 command-word write to `0x1F801810`), per PSX-SPX and PSXDev BIOS references.
- This route is GPU command output, not proof of PAD/SIO setup; removed it from the candidate input-producer path. The known callback queue also carries GPU/backend transfers, not the raw input records.
- Next: find the producer of `0x80063990`/`0x800639B2` directly from serial/SIO hardware accesses, event callbacks, or input-driver state. Do not continue treating GPU transfer setup as controller initialization.


## Current durable resume point — 2026-12-09

### Confirmed and saved in the manifest/status

- **Resource 3 load address:** boot EXE stores fixed overlay destination `0x8006BDB8` at `0x80010000`; selector table at `0x800100B8` is `[0,1,2,3]`. `0x80014748` selects the ID and calls loader `0x8001479C`; dispatcher `0x80015DE0` loads resource IDs 1–3 into that base and calls their mapped entry points. Thus resource-3 raw `+0x5004` = runtime `0x80070DBC`; raw `+0x5CAC` = runtime `0x80071A64`. Earlier “base not proven” comments are superseded.
- **AA8/AB6 writer:** boot checker `0x80012D80` calls `0x80013190` for slot 0 (`a0=0x80063990`, table `0x80053558`) and slot 1 (`a0=0x800639B2`, table `0x80053574`). Slot-0 table `+0/+4` point to `0x80063AA8` (current active-low state) and `0x80063AB6` (newly-active edge mask). For record type nibble 4, `0x80013190` writes `~((record[2]<<8)|record[3])` to AA8 and `new & (old ^ new)` to AB6. Type 1 uses `~record[3] & 0x000C` and updates additional byte destinations. A nonzero status byte enters the reset/disconnect path.
- **AA4 gate:** `0x80012D80` enters the secondary-resource branch only if `AA4==1`, `(AA8 & 0x010F)==0x010F`, and `(AB6 & 0x0800)!=0`. Initialization `0x80012BE4` clears AA8/AB6 before `0x80017070 → 0x80016E6C` loads resources 5–12 and sets AA4 back to 1. Three separate update loops (`0x8002A808`, `0x8002D3E0`, `0x8002E0D4`) set AA4=0 around their calls to `0x80012D80`, so their checker calls cannot enter that secondary-resource branch.
- **Input buffers:** `0x80063990` and `0x800639B2` are two raw slots separated by `0x22` (34) bytes. Helper `0x80013340` reads the slot selected by `a0`, validates status/type bytes, and on type 1 copies bytes `+4/+5` to two output halfwords. The actual producer of the raw buffers and the external input/device protocol are still unknown.
- **Callback false lead:** the two known `0x80063A10` registrations (`0x8001EBDC` and resource-1 `0x8008638C`) are one-shot backend transfer callbacks via `0x80031348`; their inspected bodies do not populate `0x80063990/0x800639B2`.
- **GPU false lead:** `0x80030D20 → 0x80033D30 → BIOS A0(0x49)` is `GPU_cw` / GP0 command output, not SIO/PAD input setup. Do not pursue it as the input-record producer without a separate data-flow edge.

### Next concrete analysis target

Trace the producer/refresher for `0x80063990` and `0x800639B2` using direct and computed references to SIO registers, IRQ/DMA paths, BIOS PAD/SIO calls, and callback registrations outside the already-excluded GPU transfer callbacks. Preserve the unresolved boundary: no controller model or protocol label until the producer is established.

### Progress accounting

Overall technical documentation remains **76%** under the existing ten-track equal-weight method. These new results clarify already-open tracks; they do not justify increasing the percentage until a tracked area actually closes. This is research/documentation progress, not a playable-build percentage.


## 2026-12-09 checkpoint: the two 34-byte input slots are BIOS PAD buffers

**Confirmed from the boot PS-X EXE call chain:**

- Function `0x80013150` constructs the four arguments for the BIOS PAD initialization call:
  - `a0 = 0x80063990`
  - `a1 = 0x22` (34 bytes)
  - `a2 = 0x800639B2`
  - `a3 = 0x22` (34 bytes)
- It calls wrapper `0x8002FCBC`. That wrapper preserves all four arguments and forwards them to BIOS vector `B0:12` through `0x8002FF10`. The kernel-call reference identifies `B0:12` as `InitPad(pad1, size1, pad2, size2)`.
- After initialization, `0x80013150` calls `0x8002FD4C`; that wrapper invokes BIOS `B0:13` through `0x8002FF20`, identified as `StartPad()`.
- The setup function `0x80013150` is called from boot initialization at `0x80012B5C` and from the reinitialization path at `0x80012CF0`. Both therefore configure the same two buffers and then start the PAD service.
- This identifies `0x80063990` and `0x800639B2` as the two buffers registered with the BIOS PAD interface, one per PAD slot. Their 34-byte stride is not an inferred device size: both lengths are explicit arguments in the executable.
- The application-side consumers remain `0x80012D80 → 0x80013190` (type/status mapper) and `0x80013340` (accessor). The meanings of accepted type nibbles 1 and 4 still need to be established from their exact field handling and protocol references; do not infer a controller model from the nibble alone.
- The BIOS implementation itself is in system ROM, not this PS-X EXE. The EXE proves the buffer registration and `StartPad` activation; it does not expose the BIOS's internal SIO0 receive/write routine.

**External references used for API/register naming:**

- PSXDev kernel-call table: `B0:12 InitPad(char *pad1, int size1, char *pad2, int size2)`, `B0:13 StartPad(void)`: https://psxdev.narod.ru/docs/syscall.html
- PSX-SPX I/O map: SIO0 registers at `0x1F801040–0x1F80104E`, shared by controller and Memory Card ports; I_MASK at `0x1F801074`: https://psx-spx.consoledev.net/dev/ps1/system/iomap/

**Supersedes:** the prior checkpoint saying the producer/refresher of `0x80063990` / `0x800639B2` was unknown, and the next-step instruction to keep searching for a separate custom producer. The known GPU transfer callbacks remain unrelated false leads.

**Next:** trace the application-side interpretation of PAD-buffer bytes and the type-1/type-4 branches in `0x80013190` / `0x80013340`; distinguish BIOS-populated fields from fields the game merely reads. Check the reset/disconnect handling and any use of `B0:15/B0:16` separately. Do not claim BIOS internal writes are disassembled.

**Progress:** overall technical documentation remains **76%** under the existing ten-track equal-weight method. Producer identification closes this specific proof gap but does not yet close the entire input/protocol track.


## 2026-12-09 checkpoint: input mapper distinguishes digital PAD reports from mouse reports

### Confirmed — BIOS buffer fields and supported ID1 classes

- The BIOS PAD buffer format is `status@+0`, `ID1@+1`, then payload data at `+2..`. The low nibble of ID1 gives the number of following 16-bit data words; the high nibble is the device/type class. The BIOS PAD API documentation gives `0x41` for a digital pad, `0x73` for an analog pad, and `0x12` for a mouse.
- Correct API names for the executable calls are `B0:12 InitPAD2(buf1,size1,buf2,size2)` and `B0:13 StartPAD2()`; the earlier shorthand “InitPad/StartPad” is superseded.
- In `0x80013150`, after registering the two buffers with `InitPAD2` and starting the service with `StartPAD2`, the code calls `B0:5B ChangeClearPAD(0)`. The call and argument are confirmed; no further interpretation of the flag is assigned here.
- `InitPAD2` zero-fills each supplied buffer. `StartPAD2` enqueues the PAD/Card IRQ handler, which reads both ports on VBlank while PAD handling is enabled. Thus the raw slots are BIOS-maintained snapshots, not game-authored packet buffers. The BIOS ROM's internal SIO0 byte-transfer routine is not part of this executable and is not claimed to have been disassembled.

### Confirmed — type nibble 4: digital-pad buttons

- `0x80013190` checks `record[1] >> 4`. For value 4, it builds the 16-bit application state as `~((record[2] << 8) | record[3])` and writes it through descriptor `+0`.
- This matches BIOS `ID1=0x41`: a standard digital pad report with one 16-bit data word at bytes `+2/+3`. Controller button bits are active-low in the raw report; the EXE complements them into active-high game state.
- The code tests only the upper nibble. It does not check the complete ID1 byte or branch for the analog-mode IDs `0x53` / `0x73`; those do not enter this type-4 path. An analog-capable pad in digital mode reports `0x41` and follows this branch.

### Confirmed — type nibble 1: mouse buttons and motion

- For type nibble 1, `0x80013190` reads `record[3]`, computes `~record[3] & 0x000C`, and writes this active-high two-button mask through descriptor `+0`. In the PS1 mouse report, the first data word is the button word; bits 10 and 11 (bits 2 and 3 of its high byte at record `+3`) are Right and Left respectively.
- The same branch copies `record[4]` and `record[5]` to the per-port byte destinations supplied in descriptor fields `+0x0C` and `+0x10`. For port 1 these are `0x80063AAC` (X) and `0x80063AB4` (Y); for port 2 they are `0x80063AB0` (X) and `0x80063AB5` (Y). The bytes are copied without sign conversion in this function; signed interpretation by any later consumer remains to be traced.
- This matches mouse `ID1=0x12`, whose low nibble indicates two 16-bit data words: button word at `+2/+3`, then X/Y motion bytes at `+4/+5`.
- Independent corroboration: helper `0x80013340` selects one of the same two PAD buffers, requires status byte `+0 == 0` and ID1 upper nibble 1, then returns bytes `+4` and `+5` as two 16-bit outputs; otherwise it writes zero to both outputs. A complete aligned direct-call scan still found no `JAL 0x80013340`; its runtime caller remains open.

### Confirmed — edge/reset behavior retained

- Both recognized types save the prior current-state halfword at descriptor `+0x18`, update the current state via descriptor `+0`, and compute newly pressed bits as `new & (old ^ new)` into descriptor `+4`. For the first port these destinations are current state `0x80063AA8` and edge state `0x80063AB6`; the second port uses `0x80063AAA` and `0x80063AB8`.
- Any nonzero status byte enters the reset/disconnect branch: the mapper writes `0xFF` to the per-port type byte at descriptor `+0x14`, clears the current, edge, and repeat/state halfwords through descriptor pointers `+0`, `+4`, `+8`, and clears the saved prior-state halfword at `+0x18`.
- The mapper's type test is only on ID1's high nibble. For unknown type classes it clears the descriptor `+8` output but does not parse a device-specific payload.

**References:** PSX-SPX, BIOS Joypad Functions (buffer offsets, ID1 layout, InitPAD2/StartPAD2, VBlank handling): https://psx-spx.consoledev.net/ps1/kernelbios/joypad-functions/ ; PSX-Wiki, Controller Protocol (ID values and mouse/digital report fields): https://psx.wiki/hardware/controller/protocol/ ; PSX-SPX, Controllers and Memory Cards (mouse button and motion word): https://psx-spx.consoledev.net/controllersandmemorycards/ .

**Next:** trace consumers of the per-port mouse X/Y bytes and the descriptor `+8` repeat/state outputs; resolve their signedness and update cadence. Separately search for any actual `B0:15 PAD_init2` / `B0:16 PAD_dr` call sites rather than assuming this program uses them. Keep direct EXE behavior separate from BIOS ROM implementation.

**Progress:** overall technical documentation remains **76%**. The report-type distinction is now documented, but downstream mouse consumers and the complete PAD input track are still open.


## 2026-12-09 checkpoint: PAD repeat output, mouse-coordinate consumers, and unused PAD helper wrappers

### Confirmed — repeat/state output at descriptor +8

- In `0x80013190`, descriptor field `+8` is cleared at the beginning of each valid-status mapper pass. If the current active-high button state differs from the saved prior state at descriptor `+0x18`, the mapper copies the new state to the `+8` destination immediately, loads the initial countdown from `0x80053554` (`0x10`), and clears the second counter.
- If the button state stays unchanged, the first counter is decremented once per mapper invocation. After it reaches zero, the mapper emits the current button state through descriptor `+8` and loads the repeat counter from `0x80053555` (`0x04`). Subsequent unchanged invocations decrement that counter; after it expires, the state is emitted again and the counter is reloaded. This is a delayed, periodic repeat-state output, not the raw current-state or rising-edge field.
- For PAD 1, descriptor `+8` points to `0x80063AAE`. Direct consumer reads occur at `0x8001AC98` and `0x8001AD74`; the former checks `0x80063AAE & 0x0040` as a repeat condition and separately checks `0x80063AB6 & 0x0020` for a newly pressed edge. Under the standard digital-pad bit map, these correspond to Cross-held/repeat and Circle-new-press respectively.
- PAD 2's `+8` destination is `0x80063AB2`; no direct absolute read of that halfword was found in the complete PS-X EXE scan. Preserve this as a negative static-xref result, not proof it is never accessed indirectly.
- The timer units are mapper invocations. The exact wall-clock/frame duration depends on how often the boot checker runs; do not convert the 0x10/0x04 counters into milliseconds without a separately proven cadence.

### Open — mouse X/Y bytes

- The mapper writes mouse X/Y bytes indirectly through the descriptor table to `0x80063AAC` / `0x80063AB4` (PAD 1) and `0x80063AB0` / `0x80063AB5` (PAD 2). The values are copied unchanged from raw bytes `record[4]` / `record[5]`, so the mapper itself does not sign-extend them.
- A full direct absolute-address scan found no code load from these four coordinate globals; the only literal occurrences are their pointer values in the descriptor table. Their downstream consumer and signed interpretation therefore remain unproven.
- The alternate accessor `0x80013340` reads raw `record[4]` / `record[5]` and stores them into two 16-bit output words only when the status is zero and ID1's high nibble is 1. It has no direct `JAL` caller or aligned literal function pointer in the inspected PS-X EXE. It is consistent with a mouse-motion accessor, but a live caller is not established.

### Confirmed — BIOS PAD_init2 / PAD_dr wrappers are not used by a found static caller

- `0x8002FF48` is the BIOS `B0:15 PAD_init2` wrapper; `0x80041F08` is the BIOS `B0:16 PAD_dr` wrapper. Neither has a direct `JAL` caller or aligned literal function pointer in the supplied executable.
- The `B0:14 StopPAD2` wrapper at `0x8002FF38` likewise has no direct `JAL` caller or aligned literal pointer in the scanned image.
- Consequently, the confirmed active input setup remains `B0:12 InitPAD2` followed by `B0:13 StartPAD2` inside `0x80013150`; do not attribute the application's parsed buffer fields to the hidden `PAD_init2/PAD_dr` API.

**References:** PSX-SPX, BIOS Joypad Functions (B0:12–B0:16 and ChangeClearPAD): https://psx-spx.consoledev.net/ps1/kernelbios/joypad-functions/ ; PSX-Wiki, Controller Protocol (digital button bit assignments and active-low convention): https://psx.wiki/hardware/controller/protocol/ .

**Next:** trace the cadence/callers of `0x80012D80` to express the 0x10/0x04 debounce/repeat counters in update cycles; investigate whether the mouse coordinate fields or `0x80013340` are reached through computed pointers outside the direct-call census. Do not assign signed-coordinate behavior or claim mouse support is live until a consumer/caller is identified.

**Progress:** overall technical documentation remains **76%**. The PAD report formats and repeat logic are resolved; mouse-motion use/reachability and the full polling cadence remain open.


## 2026-12-09 correction: resource-3 code consumes mouse motion through PAD slot 2

**Confirmed from the loaded resource-3 payload:**

- Resource-3 raw offset `0xA0C4` (runtime VA `0x80075E7C` under the confirmed overlay base `0x8006BDB8`) contains `JAL 0x80013340`. This is a direct caller in the resource overlay, missed by the earlier base-PS-X-EXE-only call census.
- The containing routine starts at resource-3 raw `+0xA0AC`, runtime VA `0x80075E64`. It sets `a0=1`, passes `sp+0x10` as the output structure, and calls `0x80013340`. Since any nonzero selector chooses `0x800639B2`, this routine reads PAD slot 2.
- After the helper returns, the routine loads the two output halfwords with signed `lh` instructions and adds them to object fields `+0x1B8` and `+0x1BC` of the object pointer loaded from global `0x80086148`. It stores the updated values back to those fields. This is a concrete mouse-motion coordinate-accumulation consumer for PAD slot 2.
- **Signedness correction:** `0x80013340` loads each raw motion byte with `lbu` and stores the zero-extended value with `sh`. The caller's later `lh` therefore reads a value in `0..255`, not a sign-extended `int8_t`. For standard PS1 mouse motion bytes (signed `-128..+127`), raw values `0x80..0xFF` arrive at the accumulator as positive `128..255`. No correction instruction appears in the inspected producer/consumer sequence. Treat this as the executable's observed behavior; do not silently “fix” it in a port without deciding whether reproducing this quirk or correcting it is intended.
- This supersedes the earlier statement that the mouse-motion helper had no direct caller: it has a direct caller in resource 3. It also supersedes the statement that mouse X/Y downstream use was wholly unknown.

**Reachability boundary:**

- A complete aligned `JAL` and literal-pointer scan of all 703 populated EPICA payloads found no direct caller or aligned literal pointer to the containing routine `0x80075E64`. The routine and its internal call to `0x80013340` are confirmed, but a static path that invokes `0x80075E64` has not yet been identified. Do not claim mouse-coordinate accumulation is runtime-active until that outer caller or computed dispatch is found.
- The global mouse-coordinate bytes written by `0x80013190` remain without a direct absolute load in the inspected code; the demonstrated consumer reads the raw PAD2 buffer through `0x80013340` instead.

**Next:** find an indirect/computed entry to resource-3 routine `0x80075E64` and determine its cadence. In parallel, classify direct callers of boot input checker `0x80012D80` across the executable and all code-bearing resource overlays, distinguishing per-update callers from one-off state paths.

**Progress:** overall documentation remains **76%**. The PAD2 mouse coordinate transformation and signedness quirk are now established; routine reachability and polling cadence remain open.


## 2026-12-09 correction: resource-3 mouse callback is persistently registered and removed at overlay teardown

**Confirmed registration/lifetime path in resource 3:**

- Resource-3 entry function `0x8007FC38` (raw offset `0x13E80`) is already established as a loader-mapped entry point for the overlay.
- At `0x8007FD3C`, the delay slot of `jal 0x80080C2C` sets `s6=1`. The value is preserved through the following setup calls.
- At `0x8007FD6C–0x8007FD7C`, the entry function constructs callback address `0x80075E64`, sets argument `a1=0`, passes `a2=s6=1`, and calls `0x80012F1C`.
- `0x80012F1C` registers this callback in the deferred callback queue at `0x800639E0`. Under the already verified helper semantics, `a2=1` sets active + persistent flags (value 3); this is not a one-shot callback.
- The same resource-3 entry function later waits on `0x80014618` in the loop at `0x80080168–0x80080170`, then calls `0x8001300C(0x80075E64)` at `0x80080174–0x8008017C`. This is the explicit teardown/removal of the persistent callback.
- DMA callback dispatch chain is already confirmed: CPU IRQ dispatcher `0x80042A2C` dispatches DMA channel 4 through slot `0x80062EF8+4*4`; slot 4 contains `0x80013AE4`; this handler invokes `0x80012E94(0x800639E0)`. Therefore `0x80075E64` is scheduled for delivery on DMA4 completion events during the interval in which the resource-3 entry has it registered.
- This supersedes the previous statement that the containing function `0x80075E64` had no established outer entry/reachability. It has no direct `JAL` caller, but its runtime scheduling path is now explicitly demonstrated through callback registration and removal.
- Execution on a particular frame still depends on a DMA4 completion arriving while the registration is active; do not relabel this as a VBlank callback or claim one invocation per frame.

### PAD mapper cadence census

- An aligned MIPS `JAL` census of the complete boot PS-X EXE found 17 direct call sites to `0x80012D80`.
- The four code-bearing overlay payloads contain another 62 direct sites: resource 0 = 23, resource 1 = 8, resource 2 = 14, resource 3 = 17. Total across boot EXE + overlays 0–3 = 79 direct call sites.
- The sites are distributed across multiple initialization, object/state, and overlay paths rather than one unique central update loop. Example: resource-3 entry `0x8007FC38` calls `0x80012D80` at `0x8007FD88` after registering the mouse callback; the boot helper chain `0x800278DC → 0x80028F2C → 0x80029050 → 0x80019B7C` reaches another checker call at `0x80019BEC`.
- Consequently the `0x10` initial-repeat and `0x04` repeat counters in `0x80013190` decrement per mapper invocation, and the invocation cadence depends on which of these caller paths execute. There is no evidence for a fixed one-call-per-VBlank cadence. Keep the units as **mapper calls** until a concrete caller is traced to a frame-synchronous loop with a proven call count.
- Census scope: direct aligned `JAL` instructions in the boot executable and the four code overlays. It does not count computed calls, and it does not prove that every static site executes in every scene.

**Next:** trace the DMA4-producing operation(s) during the lifetime of the resource-3 callback to determine when the mouse-motion callback is actually delivered; then inspect consumers of the accumulated object fields `+0x1B8/+0x1BC` and preserve the signed-byte quirk in the port decision record.

**Progress:** overall documentation remains **76%**. The mouse callback reachability and its lifecycle are now established; actual event cadence and downstream coordinate-field consumers remain open.


## 2026-12-09 correction: mouse delta sign is restored by the coordinate consumer

**Supersedes the preliminary signedness concern in the preceding PAD2 mouse trace.**

- Mouse accessor `0x80013340` loads raw report bytes `record[4]` and `record[5]` with `lbu` and stores zero-extended halfwords to its output structure. Resource-3 caller `0x80075E64` loads those halfwords with `lh` and adds them to 32-bit accumulators at object offsets `+0x1B8` and `+0x1BC`.
- The downstream coordinate update routine `0x80075EC0` loads the low byte of each accumulator with `lbu`, then applies `sll value,24` followed by `sra value,12`. This sign-extends the low 8-bit two's-complement mouse delta and converts it to the routine's fixed-point scale before multiplying by sensitivity at object `+0x22E`.
- Therefore an individual raw delta such as `0xFF` is ultimately interpreted as `-1` by `0x80075EC0`, not as positive 255. The earlier conclusion that negative motion is turned positive at the final consumer was based only on the intermediate zero-extension and is withdrawn.
- The accumulator is a 32-bit word, but the consumer reads only its low byte. If multiple callbacks add motion before `0x80075EC0` consumes it, the effective delta is the signed interpretation of the sum modulo 256. Whether this causes loss/wrap in actual operation depends on callback frequency and consumer cadence; it is an open timing/accumulation question, not a confirmed per-sample sign bug.
- `0x80075EC0` clears the full 32-bit accumulators at `+0x1B8/+0x1BC` after consumption. Its currently identified direct call from the resource-3 entry is `0x8007FDA0`; any additional/computed call path and repeated cadence remain to be established.

**Next:** determine whether `0x80075EC0` is invoked repeatedly while the persistent mouse callback is active, and bound the maximum number of PAD2 motion callbacks that can accumulate before its low-byte consumption. Do not mark the signed mouse input as broken on the basis of the `lbu` at the accessor alone.


## 2026-12-09 reachability correction: resource-3 handler-table entries are not yet runtime-proven

**This corrects the earlier handoff wording that treated the 0x80015DE0 handler table as proof that its resource-3 branches execute. The earlier statements describe static code mapping; they do not prove the dispatcher is entered or that its selector chooses those entries.**

### Confirmed static structure

- Boot routine 0x80015DE0 is a 13-entry indirect dispatcher. It calls 0x80013AD4 at 0x80015E04 with a0=0x80010104, stores the return in s1, checks s1 < 13, then indexes the handler table at 0x800101D4.
- In this executable, 0x80013AD4 is exactly jr ra with delay-slot addu v0,zero,zero; it returns constant zero. No write to its code address was found in the inspected boot EXE or overlays 0–3.
- The 13 table entries are:
  - 0 → 0x80015E30
  - 1 → 0x80015F9C
  - 2 → 0x80015F9C
  - 3 → 0x80015E4C
  - 4 → 0x80015F9C
  - 5 → 0x80015EAC
  - 6 → 0x80015EC8
  - 7 → 0x80015EE4
  - 8 → 0x80015F00
  - 9 → 0x80015F1C
  - 10 → 0x80015F38
  - 11 → 0x80015F54
  - 12 → 0x80015F88
- Case 7 performs 0x80014748(3, *(u32*)0x80010000) and then calls resource-3 VA 0x8007FC38.
- Case 9 performs the same resource-3 load and then calls resource-3 VA 0x8007557C.
- The fixed destination word at 0x80010000 contains 0x8006BDB8, and the resource-3 internal addresses map to valid in-bounds code offsets under that base. This confirms the static overlay address arithmetic and table contents.

### Reachability boundary / superseded claims

- The static selector value from 0x80013AD4 is zero. Therefore, if 0x80015DE0 is entered with the supplied unmodified EXE and no runtime patch to the selector stub, the dispatcher selects only case 0 (0x80015E30); cases 7 and 9 are not reached through the observed selector result.
- A complete direct J/JAL, aligned-literal, and LUI 0x8001 + matching low-immediate scan across the boot EXE and code-bearing overlays 0–3 found no reference to dispatcher entry 0x80015DE0. No external or computed caller has yet been established. This is a static-reference boundary, not proof that no indirect/runtime entry can exist.
- Consequently, the case-7 call to 0x8007FC38 is not currently proven to execute. The callback registration of 0x80075E64 inside that function, its persistent queue flags, its PAD2 reads, and its teardown removal are confirmed instructions, but the outer dispatch path that would enter the function remains open.
- Likewise, case 9 contains a call to 0x8007557C, whose body calls 0x80013C58 at 0x80075A28; 0x80013C58 enters the VAB body-transfer route through 0x8004D7F4 and then the DMA4 transfer/wait code. This is a confirmed static DMA4-producing code path in the resource-3 payload, but it is not proven to execute because the dispatcher entry and case-9 selection are unresolved.
- The earlier wording that these table entries establish active runtime loader calls or active resource-3 callback/VAB paths is superseded. Use **static branch present / runtime reachability open** until an actual caller or selector source is demonstrated.
- Do not use the VAB call in case 9 as proof that the DMA4 mouse callback registered by case 7 is delivered during the same lifetime. The case-7 entry removes its callback before returning; the relationship between the separate case-7 and case-9 branches is not established.

**Next:** locate a real entry to 0x80015DE0 or another caller/computed entry to 0x8007FC38; determine whether 0x80013AD4 is ever patched or bypassed. Independently search for another runtime reference to 0x8007557C/0x80013C58. Do not infer activity from the internal table alone.

**Progress:** overall documentation remains **76%**. The PAD report parsing and mouse coordinate conversion are understood statically, but entry/reachability of the relevant resource-3 handlers is now explicitly marked open.


## 2026-12-09 checkpoint: unique resource-data literal for PAD2 accessor found in EPICA resource 699

**Confirmed byte-level evidence:**

- EPICA.BIN directory entry 699 resolves to file offset 0x2BBB800, payload size 0x22CB3.
- At resource-relative offset 0x1260C, the aligned little-endian dword is exactly 0x80013340 (bytes 40 33 01 80).
- 0x80013340 is a real boot-EXE function entry. Its instructions select PAD slot 0 or slot 1 from argument a0, require status byte zero and ID1 high nibble 1 (mouse), then copy raw report bytes +4/+5 to caller output halfwords.
- A complete four-byte-aligned scan of the supplied EPICA.BIN found this exact dword only once: resource 699 raw +0x1260C. No second aligned occurrence exists in the container.
- A direct aligned JAL scan of resource 699 does not show a call to 0x80013340; the occurrence is a data literal, not a MIPS JAL instruction.
- Other values in the numeric range 0x80010000..0x8008FFFF occur within this same payload, including unaligned values and values that map to data/mid-instruction locations. Therefore do not treat every pointer-shaped word in the block as a verified function pointer.

**Interpretation boundary:**

- The unique exact literal is a strong candidate for a stored callback/function address, relocation-like value, or command parameter referring to the PAD2 accessor. Its containing record/field type, resource-699 loader, destination memory address, and consuming code have not yet been identified.
- This occurrence does not establish a second InitPAD2 registration, an active callback, or runtime mouse use. The only proven direct JAL call to 0x80013340 remains resource-3 raw +0xA0C4 (runtime VA 0x80075E7C under the confirmed resource-3 mapping); the outer resource-3 entry reachability is separately marked open because the 0x80015DE0 selector stub returns 0 and its dispatcher entry has no identified caller.
- The raw payload around +0x1260C contains structured/script-like binary data; no format conclusion is assigned from this single literal.

**Next:** classify the resource-699 container format and locate its loader/consumer. Determine whether raw +0x1260C is copied into a runtime callback table or parsed as a scalar/operand. Search for references to resource ID 699 through the generic raw/compressed resource queues and trace any code that performs jalr through the resulting record. Do not mark this as another active PAD caller until those steps prove it.

**Progress:** overall documentation remains 76%. This is a new cross-resource xref lead, not a closed PAD/runtime-reachability track.


## 2026-12-09 statistical correction: the resource-699 0x80013340 word is not evidence of a pointer table

**Supersedes the preceding description of the resource-699 literal as a “strong candidate” stored callback/function address.**

- Resource 699 is 142,515 bytes long (0x22CB3), or 35,628 aligned 32-bit words.
- It contains 21 aligned words whose values fall in the broad KSEG-like numerical interval 0x80010000–0x8008FFFF. Of these, nine are 4-byte-aligned values.
- Using the observed byte frequencies within this payload as an independent-byte baseline, the expected count of aligned words in that broad interval is approximately 21.53. The observed count is 21. Thus the payload is not enriched for pointer-shaped values relative to this simple baseline; these values can arise naturally in its high-entropy/packed data.
- The exact word 0x80013340 at raw +0x1260C remains a confirmed byte sequence, and 0x80013340 remains a valid PAD/mouse helper address in the boot EXE. However, the word's presence alone does not establish a stored pointer, callback, relocation, or code reference. Under the observed global byte frequencies, an independent-byte model predicts roughly 0.215 occurrences of this exact four-byte sequence among all aligned words in the supplied 46 MB container; a single match is therefore not statistically decisive.
- Resource 699 still has no direct aligned JAL to 0x80013340. No code has yet been shown to read raw +0x1260C as an address or call through it.

**Interpretation boundary:** reclassify this item as an **unclassified exact literal / likely chance match until a reader proves otherwise**. It is not an xref, not a second mouse callback, and not a proven function pointer. Do not spend further effort tracing it as a callback unless the resource format or consuming code shows that the field is interpreted as an address.

**Next:** prioritize a positive code/data-flow route from the resource-699 loader and its parsed record consumer. If no such route can be tied to +0x1260C, keep the literal out of the PAD caller graph and resume the documented reachability investigation for 0x80015DE0 / resource-3 entrypoints.

**Progress:** overall documentation remains 76%.


## 2026-12-09 correction: resource-566 apparent J-to-dispatcher word is data, not a proven code xref

**Withdraw the preliminary report that resource ID 566 contains a new executable entry to 0x80015DE0.**

- Directory entry 566 points to file offset 0x2008000 and has size 0x2F682. Its leading bytes form a structured data header/table; the payload contains Japanese CP932 dialogue strings and mixed binary records. It is not established as an executable MIPS overlay.
- At raw offset 0x2A174 the four bytes are 08 00 57 78, little-endian word 0x08005778. If incorrectly disassembled as MIPS code at the hypothetical overlay VA 0x80095F2C, that word decodes as J 0x80015DE0.
- The surrounding bytes from raw 0x2A0F4 through 0x2A274 do not form a plausible MIPS function/control-flow region. They are high-entropy resource data. No MIPS function prologue or coherent neighboring instruction sequence establishes that this word is executable.
- Under the observed per-byte frequencies of this payload, an independent-byte baseline predicts approximately 0.000468 occurrences of the exact four-byte sequence 08 00 57 78 in aligned words of this file. The single occurrence is a data coincidence candidate, not enough to promote the record to code.
- Therefore the RID566 word is **not a code xref** and must not be added to the dispatcher call graph. The prior progress message reporting a new entry from RID566 is withdrawn.
- The all-payload raw-byte scan is useful only as a candidate generator. Any apparent J/JAL hit in payload IDs outside the established code overlays must first be classified by the containing resource's format and execution/loading path. The earlier no-caller result for 0x80015DE0 in the boot EXE and code-bearing overlays 0–3 remains unchanged.

**Next:** continue from the genuine code-bearing images and their verified entry/callback tables. Keep arbitrary instruction-shaped words inside script, dialogue, texture, or compressed resources out of the executable xref graph unless an executable consumer proves they are code.

**Progress:** overall documentation remains 76%.


## 2026-12-09 checkpoint: the PAD mapper has a concrete boot path and a variable 0–12-call batch

### Confirmed boot-entry chain

- The PS-X entry routine at 0x80042D24 calls primary initializer 0x80012B14 at 0x80042DC0 (entry path previously documented).
- 0x80012B14 performs PAD/DMA callback setup (0x80013088 at 0x80012B54), registers the two BIOS PAD buffers through 0x80013150 at 0x80012B5C, runs CD/audio setup and sound-pool initialization, then calls 0x80017070 at 0x80012BAC.
- 0x80017070 calls 0x80016E6C at 0x80017078, then calls 0x80029898 at 0x80017080.
- 0x80029898 is a directly reached initialization/state-processing routine. In its later branch it calls 0x800275A4 at 0x80029B88.
- 0x800275A4 calls 0x80028F2C at 0x800278DC; 0x80028F2C calls 0x80019B7C at 0x80029050; 0x80019B7C calls the PAD checker/mapper 0x80012D80 at 0x80019BEC.
- Thus there is a statically direct, boot-reachable call chain from the PS-X entry's primary initializer into 0x80012D80. This is a real startup/state-processing path, not a proof of one-call-per-VBlank input polling.

### Confirmed batching semantics inside the PAD-checker caller

- 0x80028F2C sets a record pointer to s0, a parallel output pointer to sp+0x10, then iterates exactly 12 records with stride 0x38: index counter a0 starts at 0, increments at 0x80029034, and the loop terminates when it is no longer <12 at 0x80029038–0x80029040.
- For each record, it checks byte record+0x56 at 0x80028FF0–0x80028FFC. Only records with that byte equal to 1 take the active branch and append a pair of context pointers to the local array.
- After the 12-record scan, the function calls 0x80019B7C once at 0x80029050, passing the local context array at sp+0x10; the callee iterates the contexts prepared by the scan.
- Inside 0x80019B7C, the only PAD mapper call is at 0x80019BEC. It executes once per 0x80019B7C invocation. The subsequent inner retry/update loop (0x80019BF4–0x80019C44) repeats object processing but does not call 0x80012D80 again.
- Therefore, for one 0x80028F2C pass, the number of PAD-mapper invocations is the number of its 12 records whose +0x56 byte equals 1: 0 through 12. The mapper repeat counters (0x10 initial delay / 0x04 repeat interval) count these invocations, not frames and not necessarily one tick per outer state pass.
- 0x800275A4 reaches 0x80028F2C only along its selected record/state branch. Its parent 0x80029898 is called by 0x80017070 on the confirmed primary boot chain and can revisit its state-processing path while waiting for the resource/state result. This explains why the observed mapper call frequency is data/state dependent; do not convert the counters to time without a frame-synchronous caller and proven cadence.
- The other direct 0x80012D80 sites in boot loops that clear gate 0x80063AA4 remain separate. Those calls still update PAD mapping but specifically cannot enter the conditional secondary-resource branch while their local gate is forced to zero.

**Conclusion:** the repeat/debounce unit is definitively a PAD-mapper invocation. A representative boot path batches up to 12 active per-record contexts into one checker pass; neither “one per frame” nor a fixed rate is supported.

**Next:** continue classifying the remaining direct checker call sites by outer owner and gate state, then inspect whether any proven steady-state update caller supplies a frame-synchronous cadence. Keep the 76% overall project progress unchanged until the input research track itself closes.


## 2026-12-09 correction: the 0x80019B7C retry loop calls the PAD mapper again through 0x80019CE8

**Supersedes the preceding statement that the 0x80019BF4–0x80019C44 retry/update loop does not invoke 0x80012D80 again.**

- The initial invocation of 0x80019B7C calls 0x80012D80 at 0x80019BEC.
- After the object-update helpers, 0x80019B7C reads halfword object+0x19E at 0x80019C2C and compares it with value 1 in s1. If equal, it exits the loop. If not equal, it calls 0x80019CE8 at 0x80019C3C, then jumps back to 0x80019BF4 at 0x80019C44.
- Helper 0x80019CE8 itself calls 0x80012D80 at 0x80019D3C, after its reset/setup and 0x80014A98 call. Therefore each retry pass contributes another PAD-mapper invocation.
- The jump target is 0x80019BF4, not the function entry at 0x80019B7C. The initial 0x80019BEC call occurs once per 0x80019B7C invocation; each subsequent not-yet-complete retry adds one call through 0x80019CE8 / 0x80019D3C.
- 0x80028F2C still scans 12 records and includes a context only when that record's byte +0x56 equals 1. It then invokes 0x80019B7C once for the prepared context array. For each included context, total mapper calls are therefore 1 + the number of retry passes taken before object halfword +0x19E becomes 1.
- The previously reported 0–12 count describes only the initial 0x80019BEC entries for the 0–12 prepared contexts. It is not the total mapper-call count for one 0x80028F2C pass. No fixed retry bound or wall-clock/frame duration has been established.
- The reliable unit remains **one invocation of 0x80012D80 / 0x80013190**, not one frame. A single outer context pass may incur multiple mapper ticks while its object state is still pending.
- No high-level meaning is assigned to object+0x19E; its tested value and loop condition are confirmed, but the semantic state name is still open.

**Next:** determine what writes object+0x19E and what event/state transition makes it equal 1; then bound the retry loop and its relation to the input sampling cadence. Keep the 12-slot batch count separate from per-context retries.


## 2026-12-09 checkpoint: 0x80019B7C retry completion is gated by object state 40→41, not a frame timer

### Confirmed — state 40 setup and state-machine completion latch

- In the object initialization path, caller 0x80017684 invokes 0x800137B4 with a0=2, a1=8; its delay slot at 0x80017688 writes 0x28 (40) to the current object state halfword at object+0x16C.
- The 0x80019B7C update loop calls 0x8001C480 at 0x80019C0C. That dispatcher reads the same object+0x16C field and selects one of 42 handlers through the table at 0x800111F4.
- State 40 selects handler 0x8001C620. It obtains *(object+0x1384)+4, calls 0x8001383C, and when the returned value is zero checks *(object+0x1380)+0x38. If that field is zero it calls 0x80086C80, then returns without setting the completion latch.
- State 41 selects handler 0x8001C65C. It calls the same 0x8001383C test; when the return is zero, it writes halfword 1 to object+0x19E at 0x8001C670.
- 0x80019B7C checks object+0x19E at 0x80019C2C. If it is not 1, it calls 0x80019CE8, which invokes the PAD mapper 0x80012D80 at 0x80019D3C, then the loop repeats at 0x80019BF4. Once state 41's handler sets +0x19E=1, the loop exits through 0x80019C4C.
- Therefore object+0x19E is a completion latch for this wait/update loop. The repeat mapper's extra calls are bounded by the time/state it takes the object's state field to advance to 41 and for handler 41's 0x8001383C test to pass; they are not a fixed number of frames.

### Confirmed — state 40→41 transition checks in 0x8001DE98

- 0x8001DE98 is called from 0x8001B600. The caller 0x8001B4B8 contains that call; 0x8001B4B8 itself is called at 0x8001B960 when the selected object/event record passes the caller's validity/change checks.
- 0x8001DE98 reads the current state from object+0x16C; if it is already 41, it takes its completion/cleanup path. Otherwise it reads the status word at *(object+0x1380).
- For status 11, it scans 32 object-associated records (stride 0x84), checking each record's byte +0x1C8 and byte +0x1C6. If it finds a record with +0x1C8==1 and +0x1C6>=16, it leaves state 40 pending; if no such record exists, it calls 0x80086CF8, configures the 0x800137B4(0,16) progress/display state, then writes state 41 and sets flag bit 0 at object+0x16E.
- For other status values, it performs the corresponding 32-record scan (active marker +0x1C8 != 0 and byte +0x1C6 >= 16). If no qualifying record remains, it follows the same 0x80086CF8 + 0x800137B4(0,16) path and sets state 41.
- Additional branches can also set state 41 based on the associated status word and helper results: 0x8008757C(0/3) for status 0x22; status values in 5..7, 0x1B, 0x1D, or 0x2C; status 0x1C with 0x80087518(17) == -1; and status 0x2C with bit 0x0100 set at object+0x1258. These are exact branch predicates; semantic labels for the status codes remain unassigned.
- The unique direct caller of 0x8001DE98 in the base executable is 0x8001B600. Its containing input/event update path is therefore a concrete source of state-41 progression; the exact top-level scheduling cadence of that path remains to be mapped.

### Interpretation boundary for 0x8001383C

- 0x8001383C computes from globals 0x80063A4C, 0x80063A4E, and flag word 0x80063A50, clears 0x80063A4C, conditionally updates the records rooted at 0x80063A60 / 0x80063A90, and returns the resulting halfword from 0x80063A4C.
- Its callers in state handlers 40/41 use a zero return as the gate for the associated action/latch. The exact source-level name and wall-clock units of these globals are not yet established. Do not call them milliseconds, frames, or a VBlank timer.
- The repeat counters 0x10 and 0x04 still count invocations of the PAD mapper. The object wait loop can add one further mapper invocation per not-yet-complete retry through 0x80019CE8; total retry count is governed by state-40/state-41 progress and the 0x1383C gate, not a fixed frame interval.

**Next:** trace the top-level caller/scheduler of 0x8001B4B8 / 0x8001B600, and identify the writer/producer of status word *(object+0x1380) and the relevant per-record +0x1C8/+0x1C6 fields. Also audit the two resource-0 stores to offset +0x19E (0x800733E4, 0x80073A10) as separate stack-derived record writes; do not merge them with the current object's completion latch until their pointer bases are proven identical.

**Progress:** overall documentation remains 76%. The retry exit predicate is now linked to the object state machine, but status-code semantics and the input/event update scheduler remain open.


## 2026-12-09 correction: state 40 is cleared to state 0; a direct 40-to-41 completion link is not yet proven

**This supersedes the preceding shorthand that described 0x8001DE98 as the direct state-40-to-state-41 transition responsible for the 0x80019B7C wait-loop latch.**

### Confirmed state-40 handler behavior

- State index 40 in the dispatch table at 0x800111F4 selects handler 0x8001C620.
- Handler 0x8001C620 calls 0x8001383C with *(object+0x1384)+4. If the result is nonzero, it returns without changing the state.
- If the result is zero, it writes halfword zero to object+0x16C at 0x8001C638. Only after clearing the state does it read the status word through *(object+0x1380) and test its field +0x38. If +0x38 is zero it calls 0x80086C80; otherwise it returns.
- Thus successful execution of the state-40 handler clears state 40 to state 0 before its subsequent status/action branch. It does not directly set state 41.

### Confirmed state-41 latch behavior

- State index 41 selects handler 0x8001C65C. This handler calls the same 0x8001383C gate; when that helper returns zero, it writes 1 to object+0x19E at 0x8001C670.
- The wait loop in 0x80019B7C tests object+0x19E at 0x80019C2C. If the latch is not 1, it calls 0x80019CE8, which invokes PAD mapper 0x80012D80 at 0x80019D3C, then repeats the state-processing loop. This latch/test/retry mechanism is confirmed.

### What 0x8001DE98 proves — and does not prove

- The direct base-EXE call to 0x8001DE98 is at 0x8001B600, inside 0x8001B4B8.
- The two code-context callers found for 0x8001B4B8 are base callsite 0x8001B960 and resource-1 runtime callsite 0x80082D60 (resource-1 raw +0x16FA8). The latter is reached from resource-1 routine 0x80082718, itself called at 0x8001B744 from handler 0x8001B6E0.
- Dispatcher table entry 1 at 0x800111F8 selects 0x8001C5F0, which calls 0x8001B6E0. Thus the directly mapped base and resource-1 caller paths for 0x8001B4B8 are within state-1 handler processing.
- 0x8001DE98 can write state value 41 at several status-dependent branches (including 0x8001DF98, 0x8001E064, 0x8001E138, 0x8001E18C, and 0x8001E1DC). That write behavior is confirmed.
- However, these caller contexts do not yet establish that 0x8001DE98 is invoked as the continuation of the state-40 wait loop. The state-40 handler first clears the state to 0; any subsequent route through state 0 / state 1, or any asynchronous/computed path that invokes 0x8001B4B8 while the same wait-loop object remains active, has not yet been proved.
- Therefore, the earlier statement that 0x8001DE98 directly explains the state-40 wait loop's transition to state 41 is too strong. Keep the following facts separate: (1) state 40 clears to 0 in handler 1C620; (2) state 41 sets latch +0x19E in handler 1C65C; (3) function 1DE98 can produce state 41 from its state-1 processing caller path. The path joining these three facts remains **Open**.
- 0x80086C80 calls 0x800926C8 under its status-dependent branches. 0x800926C8 temporarily writes state 50 into object+0x16C and restores the saved state at 0x8009278C; it is not itself a confirmed state-41 producer.

**Next:** trace state-0 handler 0x8001AF04 and the other 0–41 handlers for a proven state-0/state-1 progression of the same object during 0x80019B7C, or identify a separate event/indirect caller that reaches 0x8001B4B8 during the wait. Keep the completion latch's actual exit path open until this link is proved.

**Progress:** overall documentation remains 76%. PAD mapping, repeat-call sites, and the independent state-handler operations are documented; the wait-loop completion cause is not closed.


## 2026-12-09 checkpoint: resource-0 stores at +0x19E are coordinate/record fields, not the wait-loop completion latch

**The two resource-0 stores previously listed as possible +0x19E writers have now been traced to a separate data context.**

- Both stores are inside the resource-0 routine beginning at runtime VA 0x80071EB8 (resource-0 raw offset 0x6100), which allocates a 280-byte stack frame and loads a manager/context pointer from global address 0x8008FC5C.
- At 0x80071EEC–0x80071F08, the routine loads *(0x8008FC5C+4) and *(0x8008FC5C+0) into local stack slots sp+0xB8 and sp+0xBC.
- The store at 0x800733E4 uses the pointer from sp+0xB8 as its base and writes a computed value to structure offset +0x19E. The value is formed from the halfword at manager-context offset +0x1F4, shifted left four bits, then increased by 0x49: value = (u16(index) << 4) + 0x49.
- The second store at 0x80073A10 also uses the sp+0xB8 pointer and writes another computed value to the same structure offset +0x19E; its source is again the manager-context halfword at +0x1F4, scaled by 16 and combined with a coordinate/bounds constant.
- These stores operate on a structure pointer obtained from the separate global manager context 0x8008FC5C. They do not use the active object pointer loaded from 0x80066628 by the wait-loop state handlers. Their stored values are computed coordinate/record data, not boolean value 1.
- Therefore 0x800733E4 and 0x80073A10 are **not producers of the wait-loop completion latch** at object+0x19E. This resolves the earlier audit note that explicitly listed these two stack-derived writes as needing separation; exclude them from the latch writer graph.

**Next:** continue tracing how the wait-loop object moves from state 0 after handler 40 clears +0x16C toward state 41, and identify the actual state-41/latch producer path for the same object. Treat the state-1 caller path through 0x8001B4B8 → 0x8001DE98 as a candidate only after same-object progression is proved.

**Progress:** overall documentation remains 76%.


## 2026-12-09 resolution: the wait loop itself advances object state 40 → 0 → 41 and sets its completion latch

**This closes the previously open same-object path from the state-40 wait setup to the state-41 handler that writes object+0x19E. It supersedes the earlier hypothesis that 0x8001DE98 or an external asynchronous path must provide the transition.**

### Confirmed loop order and same-object identity

- 0x80019B7C obtains the active object pointer from global 0x80066628 at 0x80019B9C and stores it in s0.
- Each wait-loop iteration starts at 0x80019BF4. After helpers 0x80019C74 and 0x80019D6C, it calls 0x8001E094 at 0x80019C04, then calls the 42-state dispatcher 0x8001C480 at 0x80019C0C.
- 0x8001E094 independently loads the same object pointer from 0x80066628 at 0x8001E0A0. It reads object+0x16C and *(object+0x1380); this proves the state producer and the wait loop operate on the same global object, not a separate record.
- 0x8001E094 has one direct aligned JAL caller in the inspected boot EXE and populated code overlays 0–3: the wait-loop call at 0x80019C04. It is not the neighboring 0x8001DE98 routine.

### Confirmed state-40 clearing and state-41 production

- The wait setup creates the object in state 40 (0x28) at 0x80017688.
- While object+0x16C is nonzero, 0x8001E094 takes its early exit to 0x8001E1E8; it does not evaluate its state-zero status branches.
- In the same loop iteration, dispatcher 0x8001C480 selects state-40 handler 0x8001C620. That handler calls 0x8001383C; if the result is nonzero it leaves state 40 pending. If the result is zero, it writes zero to object+0x16C at 0x8001C638, then conditionally calls 0x80086C80 based on *(object+0x1380)+0x38.
- On the next loop iteration, 0x8001E094 now sees object+0x16C==0 and evaluates the status predicates below. When a predicate is met, it writes 41 (0x29) to object+0x16C and sets bit 0 of object+0x16E.
- The same iteration then reaches 0x8001C480, which dispatches state 41 to handler 0x8001C65C. That handler calls 0x8001383C; when its result is zero, it writes halfword 1 to object+0x19E at 0x8001C670.
- Returning to 0x80019B7C, the loop tests object+0x19E at 0x80019C2C. If it equals 1, it exits to 0x800176AC. If not, it calls 0x80019CE8, which performs another PAD mapper invocation at 0x80019D3C, and repeats. Thus the object-state transition and state-41 handler are the concrete in-loop mechanism that can satisfy the latch.

### Confirmed state-zero predicates in 0x8001E094

The routine first requires object+0x16C==0, then branches on the status word at *(object+0x1380):

- **Status 3:** reads object+0x13BE, derives an entry address as object + 0x469F + 10*(8*index+2), and loads a signed selector byte. If that byte is -1, no transition is made. Otherwise it derives object + 39*selector, checks byte +0x1C8, and proceeds only when that byte is zero. It calls auxiliary routine 0x80092518, calls 0x800137B4(0,16) with the observed delay-slot store clearing global 0x80066638, then writes state 41 and sets flag bit 0 at object+0x16E (0x8001E138–0x8001E140). The helper 0x80092518 performs additional status-3 record/sequence processing; its internal details are documented separately and are not needed to establish the state write.
- **Status 0x1C:** calls resource-1 routine 0x80087518(17). That helper scans the 32 records rooted at object+0x1A8 with stride 0x84; it considers records whose byte +0x1E is at least 16 and compares the first byte of the pointer stored at record +0x10 with the requested value 17. It returns the matching record index or -1. Only when it returns -1 does 0x8001E094 call 0x800137B4(0,16), set the observed global flag at 0x80066638, write state 41, and set bit 0 at object+0x16E (0x8001E15C–0x8001E194).
- **Status 0x2C:** checks object+0x1258 & 0x0100. If the bit is set, it calls 0x800137B4(0,16) (with the delay-slot store clearing global 0x80066638), writes state 41, and sets bit 0 at object+0x16E (0x8001E1B0–0x8001E1E4).

These are exact observed branch predicates. Higher-level names for status codes 3, 0x1C, and 0x2C, and the semantic meaning of global 0x80066638, remain unassigned.

### Corrections to prior state-handler notes

- The state-41 stores at 0x8001E138, 0x8001E18C, and 0x8001E1DC belong to function 0x8001E094, not 0x8001DE98. The earlier grouping of those addresses under 0x8001DE98 was a function-boundary error and is withdrawn.
- 0x8001DE98 remains a separate status/state handler reached through 0x8001B600 from the state-1 processing path. Its behavior must not be used as evidence for the 0x80019B7C wait-loop latch.
- The two resource-0 stores at 0x800733E4 and 0x80073A10 remain unrelated coordinate/record fields based on the separate context pointer from 0x8008FC5C; they are not writers of this boolean latch.
- The retry path is therefore no longer an open “who sets state 41?” question. The in-loop status/state producer is 0x8001E094; what remains open is the upstream production/meaning of its status word and the exact behavior/timing of gate helper 0x8001383C.

**Next:** trace writers and lifecycle of *(object+0x1380) and object field +0x13BE; identify the source of the status values and selected record index. Separately map the producer and cadence behind 0x8001383C globals 0x80063A4C/0x80063A4E/0x80063A50. Keep the mapper's 0x10/0x04 repeat counters in invocations, not frames.

**Progress:** overall documentation remains 76%. The wait-loop completion path is now closed at instruction level; status semantics and helper timing remain open.


## 2026-12-09 checkpoint: 55-row input-state dispatch table and source of object subrecord progress fields

### Correct address for the 55×7 state dispatch table

- In `0x800275A4`, the static table base is built as `lui v0,0x8006; addiu s3,v0,-17532`. The signed low immediate produces **`0x8005BB84`**, not `0x8006BB84`. This is loaded PS-X EXE data.
- The row address is `0x8005BB84 + state_index*7`. The index is read from halfword `record+8`; the function calculates `index*8 - index`.
- The table has exactly 55 seven-byte rows for indices 0–54. Every row's byte `+3` equals its own row index. This has been checked against the actual loaded EXE bytes; e.g. row 0 byte +3 = 0, row 11 byte +3 = 11, row 34 byte +3 = 34, and row 54 byte +3 = 54.
- This is not a freely varying external status value. The state value passed onward to `0x80028F2C` is the record's own current state index, confirmed both by the identity `table[index].byte[3] == index` and by the caller loading that byte immediately before the call.

### Table consumer and direct boot call path

- A complete aligned JAL census of the loaded PS-X EXE finds exactly one direct caller of `0x800275A4`: `0x80029B88`.
- `0x80029898` allocates and clears a 0x500-byte buffer at global `0x800666E0`, initializes its leading record bytes, builds/copies associated tables, then enters its state-processing loop at `0x80029B28`.
- In that loop, the code calls `0x8006CF94` to obtain a state/result value (`s1`), conditionally calls `0x8002A808` with flag 2 or 0 while the result is 1 or 2, then invokes `0x80016144` and calls `0x800275A4(0x800666E0, s1)` at `0x80029B88`. If the returned value differs from the loop's current comparison value, it repeats; otherwise it loads resource index 0 and calls `0x80077514` before restarting the outer loop.
- `0x80029898` is called by `0x80017070` at `0x80017080`; `0x80017070` is on the primary boot-initialization path from `0x80012B14`. Thus this state-table consumer is connected to the boot path, not merely an unreferenced helper.
- Inside `0x800275A4`, the seven row bytes are consumed in separate stages:
  - `+0`: if not 0xFF, passed as first argument to `0x800811E0(record)` in stage 0.
  - `+1`: if not 0xFF, passed to `0x8008D484(record)` in stage 1.
  - `+2`: if not 0xFF, passed to `0x800811E0(record)` in stage 2, with a special conditional remap of value 39 to 40 for one record-byte condition.
  - `+3`: copied state index, passed to `0x80028F2C(record, state_index, flag)`.
  - `+4`: passed to `0x800869C0(record)` in its later stage.
  - `+5`: conditionally passed to `0x800811E0(record)`.
  - `+6`: conditionally passed to `0x800811E0(record)`; observed special substitutions include 54→55 and 69→70 under record-byte conditions, and 17/19 remaps to 109/110 under a global flag test.
- The table's raw selectors and branch conditions are confirmed. High-level names for the seven columns and the external behavior of helper IDs are deliberately left unassigned until their helper bodies/callers are traced.

### The wait-loop context is a stack record carrying both state ID and caller flag

- `0x80028F2C` scans 12 input records at 0x38-byte stride, checking byte `+0x56 == 1`. For each active one it prepares a context containing pointers to the main object's corresponding 0x84-byte subrecord and to the relevant 0x38-byte source record.
- Immediately before calling `0x80019B7C`, it stores the state ID (`a1`, copied from table byte +3) at local context offset `+0`, the input-record base pointer at context offset `+0x34`, and the caller flag (`a2`) at context offset `+0x38`.
- `0x80019B7C` passes that context pointer to `0x80017530`; the latter stores it at `object+0x1380`. Thus `object+0x1380` is a pointer to this stack context, not a standalone status integer.
- `0x8001DE98` reads `*(object+0x1380)` and then its first word, which is the copied input/event state index (same as `record+8`). The state-40 handler's read of `context+0x38` is the caller flag, not a separate status table field. This supersedes any description that treats `*(object+0x1380)` as an opaque external status value.

### Proven producer of the 32 main-object subrecord fields +0x1C6/+0x1C8

- `0x80017530` is called only from `0x80019B8C` in the base EXE. It calls main object loader `0x80017D3C` at `0x80017650`.
- `0x80017D3C` obtains main-object base from global `0x80066628`, gets the current input/event state index from the context pointer saved at `object+0x1380`, and selects a 28-byte per-state descriptor row at `0x80057DAC + index*28`.
- In the primary subrecord population loop (count = halfword descriptor field +0x0C), each source pointer from descriptor field +0x10 is used to populate one object subrecord at stride 0x84:
  - source dword +0 → object subrecord +0x1B8;
  - source byte +4/+5 → +0x1D8/+0x1D9;
  - source byte +7 → +0x1C6;
  - high nibble of source byte +6 → +0x1C8;
  - source byte +6 low nibble → +0x1DB;
  - source byte +8/+9 → +0x20A/+0x20B;
  - +0x1C9 is initialized to 1.
- In the optional secondary subrecord population loop (count = halfword descriptor field +0x14, source pointer array at descriptor field +0x18), the code writes object +0x1B8/+0x1D8/+0x1D9, initializes +0x1C8 to 0, writes source byte +3 to +0x1C6, takes low nibble of source byte +2 into +0x1DB, and stores the high nibble of another referenced byte into +0x1C9.
- This proves +0x1C6 and +0x1C8 are seeded from per-state resource descriptors and source subrecords during object construction; they are not PAD report bytes and are not written by the BIOS PAD driver.
- The other apparent aligned writes found at `0x8004F7DC/0x8004F800` use the hardware SPU base pointer `*(0x800631E8)=0x1F801C00`, so their offsets 0x1C6/0x1C8 are SPU register addresses. They are **not** writes into the object's 0x84-byte records.

### Existing runtime updates to subrecord progress

- `0x8001D48C` scans the 32 object subrecords beginning at the index in `object+0x1A2`. It reads `+0x1C6`; values below 16 take the non-progress branch. For `+0x1C6 == 24`, it adds the halfword at `+0x1C2` to `+0x1BE`, clamping at 10000. Otherwise it subtracts `+0x1C2` from `+0x1C0`; when the signed result becomes negative it writes 16 back to `+0x1C6` and clears `+0x1C0`.
- The main-object event/state handler `0x8001DE98` tests these seeded/updated fields: for input state 11 it searches for subrecords with `+0x1C8 == 1` and `+0x1C6 >= 16`; for other state classes it searches for `+0x1C8 != 0` and `+0x1C6 >= 16`. These conditions govern whether its state-41 branch is allowed.
- This connects the previously unresolved +0x1C6/+0x1C8 fields to a concrete resource-driven per-object subrecord population path. The semantics of the original source bytes and the named meaning of the 16/24 thresholds remain open.

**Next:** decode the 28-byte per-state descriptor rows at `0x80057DAC + index*28` for the event-state indices used by the 55-row table; trace the producer of the primary/optional source-pointer arrays (+0x10/+0x18), then inspect helpers `0x800811E0`, `0x8008D484`, and `0x800869C0` without assigning semantic names from table values alone. The same-object 40→0→41 wait-loop transition is closed by the later instruction-level proof; keep only the upstream meaning of object+0x1380 and the timing/input behavior of 0x8001383C open.

**Progress:** overall documentation remains **76%**. The state-index source, boot call path, +0x1380 context layout, and +0x1C6/+0x1C8 resource producer are now established; state-table column semantics remain open; the same-object 40→0→41 progression is closed, while upstream object+0x1380 meaning and 0x8001383C timing remain open.


## 2026-12-09 checkpoint: 28-byte per-state descriptor format and resource/subrecord loading are recovered

### Confirmed layout of the 55-entry descriptor table at 0x80057DAC

Each descriptor is exactly 28 bytes (14 little-endian halfwords), indexed by the same state ID used by the 55×7 selector table at 0x8005BB84.

| Offset | Observed use |
|---:|---|
| +0x00 | Compressed resource ID; loaded by 0x800148FC |
| +0x02 | Compressed resource ID; loaded by 0x800148FC |
| +0x04 | Compressed resource ID; loaded by 0x800148FC |
| +0x06 | Compressed resource ID; loaded by 0x800148FC |
| +0x08 | Audio/VAB selector passed to 0x800210C8 |
| +0x0A | Raw indexed resource ID; loaded by 0x8001479C |
| +0x0C | Primary subrecord count |
| +0x0E | Zero in the inspected rows; no semantic use assigned |
| +0x10 | Pointer to primary descriptor array |
| +0x14 | Optional/additional subrecord count |
| +0x16 | Zero in inspected rows; no semantic use assigned |
| +0x18 | Pointer to optional/additional descriptor array |
| +0x1C | Zero in inspected rows; no semantic use assigned |

The disassembly of 0x80017D3C establishes each use: it computes row = 0x80057DAC + state_id*28; loads the four compressed resource IDs; loads the raw resource at +0x0A; reads counts and pointers at +0x0C/+0x10/+0x14/+0x18; and resolves the +0x08 value through 0x800210C8. That lookup returns a triplet: triplet[0] is loaded through 0x800148FC, triplet[1] through 0x8001479C, and the resulting header/body pair is passed to 0x80013C58. The returned VAB ID is saved at main-object +0x13C6. A second call 0x80013CC8 stores its result at +0x13C4. The loader then loads fixed compressed resources 476 and 477 into object-relative regions +0x8C3B4 and +0x913B4.

### Selected rows used by the state-40/state-41 event checks

The following values were read directly from the loaded EXE, not inferred from neighboring records:

| State index | Compressed IDs (+0/+2/+4/+6) | VAB selector (+8) | Raw ID (+A) | Primary count | Optional count |
|---:|---|---:|---:|---:|---:|
| 5 | 0x1A, 0x45, 0x58, 0x67 | 0x0B | 0x7D | 10 | 6 |
| 6 | 0x1C, 0x46, 0x56, 0x68 | 0x0D | 0x7E | 9 | 6 |
| 7 | 0x1E, 0x47, 0x57, 0x69 | 0x0E | 0x7F | 7 | 6 |
| 11 | 0x22, 0x49, 0x5C, 0x6B | 0x0C | 0x83 | 19 | 7 |
| 27 | 0x16, 0x43, 0x56, 0x65 | 0x0E | 0x93 | 12 | 5 |
| 29 | 0x32, 0x51, 0x5F, 0x73 | 0x0A | 0x95 | 5 | 5 |
| 34 | 0x1A, 0x45, 0x58, 0x67 | 0x0B | 0x9A | 10 | 6 |
| 44 | 0x22, 0x49, 0x5C, 0x6B | 0x0C | 0xA4 | 19 | 7 |

State 44 reuses the same primary/optional descriptor arrays as state 11 (0x800563F0 and 0x8005798C) and the same four compressed resource IDs / VAB selector, but has a different raw resource ID (0xA4 versus 0x83).

### Primary and optional subrecord array format

- The primary array at row +0x10 uses a 12-byte stride. The first dword of each entry is a pointer to a source record. The selected rows contain 5–19 such entries; a fixed 32-entry stack workspace is used during population/sorting.
- The optional array at row +0x18 uses a 4-byte stride. During population, its entries are followed through a secondary pointer to their source data; the count is limited by the row's +0x14 value.
- Both arrays feed the main object's 0x84-byte subrecords. The main object base is global 0x80066628. The loader clears/initializes the scratch workspaces, prepares and sorts 32-entry index/key arrays, populates primary entries, then appends optional entries.
- For each primary source record pointed to by a +0x10 array entry, the loader writes:
  - source-record pointer → subrecord +0x1B8;
  - byte +4 → +0x1D8; byte +5 → +0x1D9;
  - byte +7 → +0x1C6;
  - high nibble of byte +6 → +0x1C8; low nibble of byte +6 → +0x1DB;
  - byte +8/+9 → +0x20A/+0x20B;
  - sets +0x1C9 = 1.
- For each optional source record reached through a +0x18 descriptor, the loader writes its referenced pointer → +0x1B8; source bytes +0/+1 → +0x1D8/+0x1D9; sets +0x1C8 = 0; source byte +3 → +0x1C6; low nibble of source byte +2 → +0x1DB; high nibble of source byte +2 → +0x1C9.
- This validates the producer of the +0x1C6/+0x1C8 fields used by 0x8001DE98. These values come from event/state-specific resource descriptor records, not from either BIOS PAD buffer.

### Per-state helper dispatch in 0x800275A4

- Before dispatching, 0x800275A4 loads overlay selector index 0 through 0x80014748; this is resource 0, not resource 1. Its runtime contents therefore must be decoded from resource-0 payload.
- It uses bytes 0, 1, 2, 5, and 6 of the companion seven-byte table at 0x8005BB84 as helper selectors:
  - byte +0 → resource-0 helper 0x800811E0;
  - byte +1 → resource-0 helper 0x8008D484;
  - byte +2 → 0x800811E0, with the observed 39→40 conditional remap;
  - byte +5/+6 → 0x800811E0 with the state/flag-specific substitutions already listed in the selector-table checkpoint.
- Other branches call 0x800869C0, 0x80029BD8, or state-specific handlers. Those call targets are kept separate from the 28-byte descriptor loader until their input/output semantics are independently traced.
- Resource-0 helpers 0x800811E0, 0x8008D484 and 0x800869C0 each allocate/initialize their own working objects and call 0x80012D80 internally (0x800811E0 at 0x80081330 and conditionally 0x80081404; 0x8008D484 at 0x8008D598 and additional branch sites; 0x800869C0 at 0x80086B10). This confirms that the per-state helper stages themselves contribute PAD-mapper invocations; it does not define a frame cadence.

**Interpretation boundary:** the resource IDs, lookup, array counts/strides, field copies, and direct helper calls are confirmed. High-level names for the four compressed resources, the raw resource, the VAB selector values, the 7-byte table columns, and the byte meanings in source subrecords remain unassigned.

**Next:** inspect the loaded content/headers for the four compressed resources and raw resource for selected state IDs 11/34/5–7/27/29/44; trace 0x800210C8's returned triplets and identify whether the VAB mapping reuses the same audio assets; then resolve helper consumers of per-record +0x1C6/+0x1C8. Preserve raw resource IDs as IDs until actual file contents are identified.

**Progress:** overall documentation remains **76%**. The descriptor-table schema and the resource-driven subrecord source are now established; resource semantics remain open; the same-object state-40/state-41 completion path is closed by the later proof.


## 2026-12-09 checkpoint: audio selector table resolves to paired VAB + SEQ containers; compressed resource outputs validated

### Audio selector lookup and resource triplets

- The lookup used by `0x800210C8` is the halfword table at `0x8005AB28`. The function computes `table + selector*2`, reads the base resource ID, and returns three halfwords `[base, base+1, base+2]` in temporary structure `0x80066678`.
- The selector mappings actually present in the 55-row state descriptor table are:

| Selector | Returned triplet |
|---:|---|
| 0x08 | 0x1B0, 0x1B1, 0x1B2 |
| 0x09 | 0x1B2, 0x1B3, 0x1B4 |
| 0x0A | 0x1B4, 0x1B5, 0x1B6 |
| 0x0B | 0x1B6, 0x1B7, 0x1B8 |
| 0x0C | 0x1B8, 0x1B9, 0x1BA |
| 0x0D | 0x1BA, 0x1BB, 0x1BC |
| 0x0E | 0x1BC, 0x1BD, 0x1BE |
| 0x0F | 0x1BE, 0x1BF, 0x1C0 |
| 0x10 | 0x1C0, 0x1C1, 0x1C2 |

- In this specific caller, `0x80017D3C` consumes triplet[0] and triplet[1]. It loads triplet[0] through compressed-resource loader `0x800148FC` into object buffer `G+0x843B4`; triplet[1] through raw-resource loader `0x8001479C` into temporary buffer `s4`. Triplet[2] is returned by the lookup but is not read by this call sequence; its role remains unassigned.

### Embedded VAB and sequence headers in the compressed triplet[0] output

- The compressed triplet[0] resources were regenerated with the same LZSS implementation whose per-byte dictionary wrap was verified against resource 6's exact expanded length. The earlier scratch `/tmp/rid1b*.dec` files were stale intermediate outputs and are not used for this result.
- All nine selector resources have the same decoded container prefix:
  - dword `+0x00 = 3`;
  - dword `+0x04 = VAB header offset in 32-bit words`;
  - dword `+0x08 = total expanded length in 32-bit words`;
  - byte offset `+0x0C` begins with `pQES` (bytes `70 51 45 53`);
  - byte offset `4 * dword[+0x04]` begins with `pBAV` (bytes `70 42 41 56`) followed by version byte `0x07`.
- The output length exactly equals `4 * dword[+0x08]` for every tested selector. The calculated VAB header pointer is therefore not a guess: it lands on the required `pBAV` signature in the actual decoded resource.
- `0x80017D3C` uses these exact offsets:
  - `0x80013C58(header = decoded + 4*dword[+4], body = triplet[1], id = -1)`;
  - `0x80013CC8(sequence = decoded + 4*dword[+0], VAB handle returned by 0x80013C58, arg = 1)`.
- The VAB path is independently confirmed by the callee: `0x80013C58 → 0x8004D394 → 0x8004D424`; `0x8004D424` loads the first header dword, checks `(word >> 8) == 0x00564142` and low byte `0x70`, i.e. exact little-endian bytes `pBAV`. On successful validation, `0x80013C58` calls the VAB body-transfer path `0x8004D7F4`. The sequence call separately receives the `pQES` header at decoded +0x0C, the signed VAB handle returned by `0x80013C58`, and literal argument 1; it does not receive the raw companion body pointer.
- This resolves the apparent failure reported in the earlier scratch inspection: it had examined stale decode files, not the current output of the verified decoder. The actual current outputs contain both embedded signatures at the exact pointers constructed by the executable.

### Exact decoded VAB/SEQ container values

| Selector | Triplet[0] | Expanded bytes | VAB offset (words) | VAB header VA-relative offset | Sequence header offset |
|---:|---:|---:|---:|---:|---:|
| 0x08 | 0x1B0 | 0x50E8 | 0x0F32 | 0x3CC8 | 0x0C |
| 0x09 | 0x1B2 | 0x7CA8 | 0x1922 | 0x6488 | 0x0C |
| 0x0A | 0x1B4 | 0x6230 | 0x1304 | 0x4C10 | 0x0C |
| 0x0B | 0x1B6 | 0x6C48 | 0x150A | 0x5428 | 0x0C |
| 0x0C | 0x1B8 | 0x475C | 0x0BCF | 0x2F3C | 0x0C |
| 0x0D | 0x1BA | 0x5AD8 | 0x10AE | 0x42B8 | 0x0C |
| 0x0E | 0x1BC | 0x5054 | 0x0E8D | 0x3A34 | 0x0C |
| 0x0F | 0x1BE | 0x47E4 | 0x0B71 | 0x2DC4 | 0x0C |
| 0x10 | 0x1C0 | 0x30F0 | 0x0634 | 0x18D0 | 0x0C |

- Raw companion body IDs are respectively 0x1B1, 0x1B3, 0x1B5, 0x1B7, 0x1B9, 0x1BB, 0x1BD, 0x1BF, and 0x1C1. They are loaded by `0x8001479C`, not passed through the LZSS decoder.
- For the state rows already listed above, this gives direct mappings: state 5→selector 0x0B→VAB resource 0x1B6/body 0x1B7; state 6→0x0D→0x1BA/0x1BB; state 7 and 27→0x0E→0x1BC/0x1BD; state 11 and 44→0x0C→0x1B8/0x1B9; state 29→0x0A→0x1B4/0x1B5; state 34→0x0B→0x1B6/0x1B7.

### Distinction from the four state-specific compressed graphics/resource blocks

- The four row fields at offsets +0/+2/+4/+6 are separate compressed resources, not the VAB/SEQ triplet above. In `0x80017D3C`, each is loaded through `0x800148FC`; its decoded buffer is then passed to `0x80013560` at the descriptor section addressed by `buffer + 4*word[buffer+0]`.
- `0x80013560` calls `0x80035330` to build one or two VRAM rectangle descriptors, then submits them through `0x80031348` (the established `LoadImage` wrapper). This establishes an image/VRAM-upload role for these four resources; no specific sprite, UI, or texture names are assigned yet.
- After the image submission, `0x80017D3C` separately copies the resource's header-selected auxiliary section into state-specific object regions via byte-copy helper `0x80030120`. The actual semantic names for these auxiliary tables remain open.
- Therefore keep the data families distinct:
  1. row +0/+2/+4/+6 = compressed image/descriptor resources (LZSS + LoadImage);
  2. row +0x08 selector → triplet[0] compressed VAB/SEQ header container + triplet[1] raw audio body;
  3. row +0x0A = a separate raw indexed data resource.

**Next:** trace the remaining open SEQ payload grammar and the consumer(s) of the separate 37-entry table; inspect the auxiliary sections copied from the four state-specific graphics resources; then tie the VAB/SEQ object fields at +0x13C4/+0x13C6 to the state handler's use/stop paths. Keep the 55×7 state helper selector columns as a separate task. The third triplet element is now narrowed to “written, no direct consumer found in the three direct lookup callers”; indirect use and intended meaning remain open. The same-object 40→0→41 completion path is closed.


## 2026-12-09 checkpoint: static callers of audio triplet lookup consume only slots +0 and +2

### Complete direct-caller audit of 0x800210C8

The original PS-X EXE from the supplied archive was scanned and the three direct JAL call sites to `0x800210C8` were disassembled:

| Call site | Selector source | Triplet fields consumed |
|---:|---|---|
| `0x800185B8` | `lhu record+8` | `+0`, `+2` |
| `0x8002A450` | literal `3` | `+0`, `+2` |
| `0x8002ABBC` | literal `0` | `+0`, `+2` |

At each site, the returned pointer is retained in a register. The halfword at result `+0` is passed to compressed-resource loader `0x800148FC`; result `+2` is passed to raw-resource loader `0x8001479C`. The decoded resource from result `+0` then supplies the VAB header offset through its dword `+4` and the sequence header through its dword `+0`; these are passed respectively to `0x80013C58` and `0x80013CC8`.

Function `0x800210C8` itself:
- indexes the halfword table at `0x8005AB28`;
- writes the selected base resource ID to `0x80066678`;
- writes `base+1` to `0x8006667A`;
- writes `base+2` to `0x8006667C`;
- returns the address `0x80066678`.

**Confirmed boundary:** the result slot at `+4` is populated on every call, but none of the three direct callers reads that slot. The complete static scan found no other direct instruction reference to global output slot `0x8006667C` beyond the store in `0x800210C8`. This does **not** prove that no indirect alias or non-static access exists, and it does not assign an intended semantic name to the third value. Record it as **written / no direct consumer found**, not as globally unused.

A potentially confusing load in the `0x8002A450` path was checked: `lhu 0x4($s18)` reads from `$s18 = $s20+0x98`, the destination buffer for the separate raw resource loaded at `0x8002A42C`. It is not a read from the lookup result pointer held in `$s17`, and therefore is not evidence that triplet slot `+4` is consumed.

### Sequence-open call path checked against the third slot

- `0x80013CC8` is a wrapper that forwards its sequence pointer and two signed 16-bit arguments to `0x80044A24`; the wrapper's only direct call to that function is at `0x80013CDC`.
- `0x80044A24` reads the 32-slot busy/unavailable bitmap at `0x8006A9C0`, chooses the first clear slot, marks it busy, and calls `0x80046BD4` to initialize each subrecord in that slot. `0x80046BD4` reads setup bytes from the SEQ cursor; its returned byte count advances the cursor. A return value of `-1` takes the error path.
- At `0x80044CCC`, the arguments are the allocated slot index, the subrecord index within that slot, the forwarded subrecord count/parameter, and the current sequence-data cursor. The accumulated cursor advances by the byte count returned from `0x80046BD4`; it is not derived from triplet output slot `+4`.
- `0x8006A928` is a separate 37-entry code-pointer table written by `0x80044A24`; `0x80046BD4` instead resolves the per-slot base pointer through the independent array at `0x8006A9C8`. The direct consumer of the 37-entry table remains open.

### Corrected open/closed ledger

- **Closed:** all three direct callers of `0x800210C8` have been enumerated; their use of result slots `+0` and `+2` is confirmed.
- **Open:** intended meaning and any indirect use of result slot `+4`; direct consumers of the 37-entry code-pointer table at `0x8006A928`; SEQ subrecord byte grammar and meanings of the per-record flag bits at `record+0x98`.
- **Closed earlier, stale in older summary text:** the same-object wait loop advances state `40 → 0 → 41` and sets its completion latch. The proof is recorded in the earlier section titled “resolution: the wait loop itself advances object state 40 → 0 → 41”. Do not list the same-object transition itself as open again.
- **Still open in that state-machine area:** upstream producer/meaning of `*(object+0x1380)` and the detailed timing/input semantics of `0x8001383C`.

**Next executable analysis step:** trace direct/indirect consumers of the 37-entry pointer table at `0x8006A928`, then classify the SEQ subrecord bytes consumed by `0x80046BD4` and the update routines selected by `record+0x98`. Keep this VAB/SEQ work separate from the independent XA selector-to-sector manifest.

**Progress accounting:** the direct-caller audit of `0x800210C8` is **100% complete (3/3 direct JAL callers)**. Overall technical-documentation progress remains **76%** under the existing ten-area equal-weight formula; none of those ten area scores has been changed without a defined sub-area denominator. This is not a port/build/playability percentage.


## 2026-12-09 correction and checkpoint: SEQ mask is a 32-slot allocation bitmap, not a command-type mask

The prior checkpoint incorrectly described `0x8006A9C0` as a handler-selection mask and `0x80046BD4` as a selected command handler. The original executable disproves that interpretation. The mask is a **32-slot busy/unavailable bitmap** for SEQ stream instances; `0x80046BD4` initializes one record inside an allocated slot.

### Confirmed pool configuration

- `0x80047C04` stores the configured slot count at `0x8006B248` and the number of subrecords per slot at `0x8006B24A`.
- It fills the 32-entry slot-base pointer array beginning at `0x8006A9C8`. For group index `g`, the base pointer is the supplied pool base plus `g * subrecord_count * 0xB0`. The `0xB0`-byte stride is confirmed by the per-record loops in both the initializer and update routine.
- Slots with indices from the configured slot count through 31 are marked unavailable in bitmap `0x8006A9C0`. The configured slots begin as free. This is why a set bit means “not allocatable”; for in-range slots it denotes an allocated/busy stream, while out-of-range bits are permanently set to exclude nonexistent slots.

### Confirmed allocate → update → release lifecycle

- `0x800449D0` clears the bitmap at `0x8006A9C0` during subsystem reset.
- `0x80044A24` scans bits 0–31 and selects the first clear bit. It sets that bit in `0x8006A9C0`, then calls `0x80046BD4` for each requested sequence subrecord. The call at `0x80044CCC` passes:
  - `a0`: allocated slot index;
  - `a1`: subrecord index within the slot;
  - `a2`: requested subrecord count/parameter forwarded from the wrapper;
  - `a3`: current SEQ-data cursor.
- `0x80046BD4` resolves the slot base through `0x8006A9C8 + slot_index*4`, adds `subrecord_index*0xB0`, initializes that record, and reads its setup bytes from the supplied SEQ cursor. Its returned byte count is added to the cursor before the next record is parsed. The data grammar and semantics of the record fields are still open.
- The stream-update routine begins at `0x80043064`; its slot traversal begins at `0x800430C8`. It iterates the configured slot count, skips slots whose bitmap bit is clear, and for each allocated slot walks the configured subrecords at `0xB0`-byte intervals. It tests per-record flags at `record+0x98` and dispatches update routines. Confirmed branches include bit masks `0x01`, `0x02`, `0x04`, `0x08`, `0x10`, `0x20`, `0x40`, and `0x80`; the associated update addresses are `0x80043A24`, `0x80043984`, `0x80047914`, `0x800442F4`, `0x800432D4`, `0x800435E4`, and `0x80048164` (the last is used for both `0x40` and `0x80`). The `0x04` branch clears the record flags after its handler.
- `0x80044354` is the slot release/teardown routine: it performs lower-level per-slot shutdown calls, clears the corresponding bitmap bit, and resets the configured subrecord fields for that slot. It therefore makes an in-range slot allocatable again.
- The bitmap's direct lifecycle is now closed: reset → free-slot search/mark → per-frame active-slot update → slot release/clear. The precise semantic names of the per-record flags and the SEQ byte grammar remain open.

### Separate table at 0x8006A928

Function `0x80044A24` also writes 37 code pointers into a separate table spanning `0x8006A928` through `0x8006A9B8`. This table is distinct from the bitmap at `0x8006A9C0` and the slot-base pointer array at `0x8006A9C8`. Do not describe the 37-entry code-pointer table as the bitmap or as the slot pointer array. Its direct consumers have not yet been traced.

### Corrected open/closed ledger and next action

- **Closed:** selector lookup table and all nine previously documented selector/resource pairs; direct caller census for `0x800210C8` (3/3); VAB/SEQ container signatures and VAB/SEQ loader hand-off; 32-slot SEQ allocation, update gating, and release lifecycle.
- **Open:** meaning/indirect use, if any, of triplet output slot `+4`; the direct consumer(s) of the 37-entry table at `0x8006A928`; SEQ subrecord byte grammar and semantic meaning of the eight observed per-record flag bits; the state of the resource-specific graphics auxiliary tables and the 55×7 state dispatch columns.
- **State-machine correction:** the same-object wait loop's `40 → 0 → 41` transition and completion latch are already proved in the earlier “wait loop itself advances object state 40 → 0 → 41” section. They are **not open**. The upstream producer/meaning of `*(object+0x1380)` and the detailed timing/input semantics of `0x8001383C` remain open.
- **Next executable analysis step:** trace direct/indirect consumers of the 37-entry pointer table at `0x8006A928`, then classify the SEQ record data consumed by `0x80046BD4` and the update routines selected by `record+0x98`. Keep that work separate from the independent XA selector-to-sector mapping.

### Progress checkpoint

The SEQ stream-slot lifecycle subtask is **100% complete for the bounded lifecycle question** (configuration, allocation, update gating, and release all have instruction-level evidence). The broader SEQ payload interpretation is still open. The repository's aggregate **76%** remains the historical ten-area equal-weight score; this stream-lifecycle subtask was not a separately weighted row in that formula, so the aggregate cannot honestly be claimed to have increased from this finding alone. This is a documentation/reverse-engineering score, not a port or playability score.


## 2026-12-09 SEQ record-parser checkpoint: header prefix, timing field and 7-bit continuation cursor

### Record initializer 0x80046BD4

Directly confirmed from the PS-X EXE:

- It resolves the configured slot base from pointer array `0x8006A9C8`, then selects a `0xB0`-byte subrecord using the subrecord index.
- For subrecord index 0 only, the first input byte is checked as either ASCII `p` or `S`. The `p` branch advances the cursor by 2 bytes. The `S` branch checks the byte at input offset +5; it accepts zero and advances the cursor by 8 bytes, otherwise it takes the error path and returns `-1). Other subrecord indices skip 2 bytes without this prefix check.
- It reads a two-byte big-endian value and stores it at record +`0x50`.
- It then reads a three-byte big-endian value. The code divides constant `0x03938700` (60,000,000 decimal) by that value and stores the quotient/remainder-derived timing values in the record (including +`0x8C`, +`0x94`, +`0x52`, and +`0x54`). A zero divisor reaches the explicit MIPS divide-by-zero break path.
- The parser next consumes additional per-record bytes, saves its evolving input cursor at record +0, and calls helper `0x80044144). The exact semantic names of these fields and the meaning/units of the 60,000,000 divisor remain open.

### Variable-length cursor helper 0x80044144

A direct JAL scan finds 24 call sites to `0x80044144`, including the call from `0x80046BD4). Its exact behavior is now bounded:

1. It reads one unsigned control byte from the current cursor stored at the subrecord's +0 and advances that cursor by one.
2. A zero byte returns zero without changing the secondary pointer at subrecord +`0x88).
3. If bit 7 is clear, the byte itself is the value.
4. If bit 7 is set, the low seven bits are accumulated with subsequent bytes as a 7-bit continuation integer: each prior value is shifted left by 7 and combined with the next byte's low seven bits; reading continues while the current byte has bit 7 set.
5. The helper multiplies the decoded value by 10 and adds that byte distance to the secondary pointer at subrecord +`0x88). The returned value is the same `10 × decoded_value` distance.

This proves a 7-bit continuation encoding and a 10-byte unit for this cursor operation. It does **not** yet prove whether the unit counts event records, commands, or another fixed-width data item; keep that name unassigned until the callers and pointed-to blocks are decoded.

### Bounded SEQ/VAB workstream progress

The VAB/SEQ workstream now has an explicit six-item denominator:

| Item | Completion | Evidence boundary |
|---|---:|---|
| Selector lookup and resource triplets | 100% | All documented selector rows mapped |
| Direct lookup caller census | 100% | 3/3 direct JAL callers and consumed fields traced |
| pBAV/pQES signatures and loader hand-off | 100% | Header checks, offsets, VAB transfer and SEQ open traced |
| 32-slot pool configuration/allocation/update/release | 100% | Configure, choose-free, mark-busy, update gating and release proven |
| SEQ record initializer/field grammar | 25% | Prefix alternatives, BE16/BE24 fields, timing arithmetic and helper call mapped; remaining fields/meaning open |
| Triplet output +4 intended/indirect use | 0% | No direct caller read found; indirect use and intent unresolved |

**VAB/SEQ workstream: 70.8%** (4.25 of 6 equally weighted items). This is separate from the XA sector/event-name workstream.

The previous aggregate of 76.0% averaged 10 areas and omitted VAB/SEQ as a separately weighted area. Adding this distinct 11th area (70.8%) gives a **rebased aggregate of 75.5%**: `(760.0 + 70.8) / 11 = 75.5`. The lower normalized number is a denominator correction, not lost work. Use 75.5% as the current aggregate from this checkpoint onward; preserve earlier 76.0% entries as historical snapshots.


## 2026-12-09 checkpoint: 37-entry SEQ dispatch table has two confirmed parser consumers

### Table construction and exact slot contents

The original PS-X EXE was re-disassembled from the supplied `SLPS_014.65`. Function `0x80044A24` builds the function-pointer table at `0x8006A928`. Its stores cover offsets `+0x00` through `+0x90) with a 4-byte stride: exactly 37 entries.

| Slot | Table VA | Handler VA |
|---:|---:|---:|
| 0 | 0x8006A928 | 0x80046A84 |
| 1 | 0x8006A92C | 0x80046B64 |
| 2 | 0x8006A930 | 0x800465D4 |
| 3 | 0x8006A934 | 0x800468B4 |
| 4 | 0x8006A938 | 0x80046684 |
| 5 | 0x8006A93C | 0x80044D34 |
| 6 | 0x8006A940 | 0x80044DB4 |
| 7 | 0x8006A944 | 0x80045204 |
| 8 | 0x8006A948 | 0x800452D4 |
| 9 | 0x8006A94C | 0x800453A4 |
| 10 | 0x8006A950 | 0x80045494 |
| 11 | 0x8006A954 | 0x800455D4 |
| 12 | 0x8006A958 | 0x800456D4 |
| 13 | 0x8006A95C | 0x80045814 |
| 14 | 0x8006A960 | 0x80045884 |
| 15 | 0x8006A964 | 0x80045544 |
| 16 | 0x8006A968 | 0x800458F4 |
| 17 | 0x8006A96C | 0x800459B4 |
| 18 | 0x8006A970 | 0x80045A44 |
| 19 | 0x8006A974 | 0x80045B04 |
| 20 | 0x8006A978 | 0x80045B94 |
| 21 | 0x8006A97C | 0x80045C24 |
| 22 | 0x8006A980 | 0x80045DD4 |
| 23 | 0x8006A984 | 0x80045E94 |
| 24 | 0x8006A988 | 0x80045F44 |
| 25 | 0x8006A98C | 0x80045FF4 |
| 26 | 0x8006A990 | 0x800460A4 |
| 27 | 0x8006A994 | 0x80046164 |
| 28 | 0x8006A998 | 0x80046214 |
| 29 | 0x8006A99C | 0x800462C4 |
| 30 | 0x8006A9A0 | 0x800463A4 |
| 31 | 0x8006A9A4 | 0x80046444 |
| 32 | 0x8006A9A8 | 0x800464E4 |
| 33 | 0x8006A9AC | 0x80046514 |
| 34 | 0x8006A9B0 | 0x80046544 |
| 35 | 0x8006A9B4 | 0x80046574 |
| 36 | 0x8006A9B8 | 0x800465A4 |

### Consumer 1: control-byte high-nibble dispatcher 0x80043D94

- Direct caller: `0x80043B04`.
- It reads the next input byte, stores it at record +`0x16`, masks the high nibble with `0xF0`, and dispatches through the pointer table:
  - high nibble `0x90` → slot 0 → `0x80046A84`;
  - `0xB0` → slot 4 → `0x80046684`;
  - `0xC0` → slot 1 → `0x80046B64`;
  - `0xE0` → slot 2 → `0x800465D4`;
  - `0xF0` → slot 3 → `0x800468B4`, except the observed following-byte `0x2F) branch, which calls `0x80043B50` instead.
- These are actual indirect calls through the pointer values loaded from `0x8006A928), `+4`, `+8`, `+0xC`, and `+0x10`; the dispatch is not inferred from adjacency.

### Consumer 2: secondary selector dispatcher 0x80046684

Slot 4 points to `0x80046684`. This handler reads the next selector byte and dispatches through additional table entries:

| Selector byte | Character / value | Slot | Handler VA |
|---:|---|---:|---:|
| 0x06 | control byte | 6 | 0x80044DB4 |
| 0x07 | control byte | 7 | 0x80045204 |
| 0x0A | control byte | 8 | 0x800452D4 |
| 0x0B | control byte | 9 | 0x800453A4 |
| 0x40 | `@` | 10 | 0x80045494 |
| 0x5B | `[` | 15 | 0x80045544 |
| 0x62 | `b` | 11 | 0x800455D4 |
| 0x63 | `c` | 12 | 0x800456D4 |
| 0x64 | `d` | 13 | 0x80045814 |
| 0x65 | `e` | 14 | 0x80045884 |
| 0x79 | `y` | 16 | 0x800458F4 |

Unmatched selectors take the local fallback path through `0x80044144`, which advances the record's secondary cursor according to the already documented 7-bit continuation value and 10-byte scale.

### Static-reference boundary

- The direct absolute pointer-load sites found in the complete executable disassembly reference slots 0–4 and 6–16.
- Slot 5 and slots 17–36 are initialized with concrete code addresses, but no direct absolute-load reference to those table cells was found in the current static scan. Do not label those entries unused: computed aliases or another non-obvious consumer remain possible.
- This closes the claim “no consumers of the 37-entry table are known”: two independent parser paths are now proven. It does **not** close the semantic interpretation of the handlers or the bytes they consume.

### Progress and next action

- **Closed:** table construction and all 37 slot values (37/37); primary high-nibble dispatch mapping (5 routes); secondary selector dispatch mapping (11 routes); direct parser call chain `0x80043B04 → 0x80043D94` and table callback chain `slot 4 → 0x80046684`.
- **Open:** behavior and data layout inside the 16 handlers reached by the observed routes; any consumers of slots 5 and 17–36; payload meanings and playback/update/stop semantics.
- **Next executable step:** trace one routed leaf at a time, starting with the 0xB0 → slot 4 → secondary selector path, and record each handler's exact input reads, record writes, return value, and cursor advancement before assigning semantic names.


## 2026-12-09 checkpoint: secondary SEQ dispatch bank is dynamically indexed by record+0x1A

This refines the previous static-reference boundary. Slots 17–36 are not merely “without direct references”: the parser uses them through a computed base-plus-index access in handler `0x80044DB4`.

### Producer of the dynamic selector

- The secondary selector dispatcher `0x80046684` routes selector byte `0x62` (`b`) through table slot 11 to function `0x800455D4`.
- `0x800455D4` resolves the same record using the passed slot and subrecord indices. Under the branch where the existing `record+0x1B` value is not `0x1E`, `0x14`, or `0x28`, it copies the incoming `$a2) byte into `record+0x1A` at `0x80045690), clears `record+0x1C`, and increments `record+0x1F`.
- This proves that the value later used as an indirect-dispatch index is populated by the parsed `b` selector path; it is not an index invented by the disassembler or inferred from table adjacency.

### Dynamic consumer in 0x80044DB4

- The function resolves the selected `0xB0`-byte record from the slot-base pointer array `0x8006A9C8), then reads `record+0x1A`.
- It constructs the second-bank base as `0x8006A96C), which is exactly table slot 17 (the entry at `0x8006A928 + 17*4)).
- The computed address is `0x8006A96C + 4 * record[0x1A]`; the function loads the pointer and calls it indirectly at `0x800450C8) in the repeated path or `0x80045194) in the single-dispatch path.
- If `record+0x1B == 0x10` and the parsed count at local `sp+0x38` is nonzero, the handler repeats this indirect call for the parsed count, incrementing the loop index at `sp+0x30`. Otherwise it follows the other branch and dispatches once.
- Thus the 20-entry region in table slots 17–36 is a real second-level callback bank selected by the one-byte field at `record+0x1A). The exact allowed range of that byte is **not yet proven**: no range clamp was seen on the two indirect paths traced here, so do not assume every possible byte value is safe or valid.

### Resulting route and updated reference boundary

The verified route is:

`0x80043D94` high-nibble `0xB0` → table slot 4 → `0x80046684` → selector `b` / slot 11 → `0x800455D4` writes `record+0x1A` → slot-6 handler `0x80044DB4` indexes table slots 17–36 and calls the selected second-level callback.

- **Closed:** dynamic use of the slots 17–36 bank; producer of its index through the `b` selector path; single-call versus repeated-call branch predicate `record+0x1B == 0x10` plus the parsed count.
- **Open:** validated range/meaning of `record+0x1A`; field/payload semantics of the 20 second-level callbacks; how/when the same record reaches `0x80044DB4` in the complete parse/update lifecycle.
- **Corrected boundary:** the previous checkpoint's “no direct absolute-load reference” note applied only to fixed absolute-load patterns. The computed `0x8006A96C + 4*record+0x1A` access proves dynamic use of slots 17–36. Slot 5 remains without a consumer identified in the paths inspected so far; it is not declared globally unused.

### Next executable step

Trace the first second-bank callback, table slot 17 → `0x800459B4`, including its callees `0x80048734` and `0x80049404`. Resolve its exact input fields, output bytes, cursor changes and return behavior; then compare against the other indices only after the index source and valid range are established.


## 2026-12-09 checkpoint: second-bank slot 17 is a guarded 24-byte record read/modify/write callback

### Route and callback body

The dynamic second-bank index established in the previous checkpoint can select table slot 17, whose pointer is `0x800459B4`. Its body is now traced through both callees.

- `0x800459B4` receives the slot index, subrecord index, third index/selector argument, and a caller-provided pointer. It makes a 0x28-byte local stack frame and reserves a 24-byte working record beginning at local `sp+0x34).
- It calls `0x80048734(slot, subrecord, third_argument, local_buffer)` to read the selected global record into the local buffer.
- It then writes the low byte of a caller-stack value read at this function's `sp+0x58) into `local_buffer[0]`.
- It calls `0x80049404(slot, subrecord, third_argument, local_buffer)` to write the local record back.
- The second helper returns zero; `0x800459B4` restores its registers and returns that result.

### Guard and backing-buffer address

Both `0x80048734` and `0x80049404` perform the same guard:

- They read byte global `0x8006BA78`.
- Only value 1 enters the buffer-transfer path. Otherwise the helper returns `-1` without doing the record transfer.
- On the active path, both call `0x8004D234` with the slot and subrecord indices.
- The backing base pointer is loaded from `0x8006BA50`; the byte offset is calculated from the third argument plus the byte global `0x8006BA5F`, scaled by 32 (`<< 5`). No higher-level name for this buffer or either global has been assigned.

### Exact transferred fields

The two helpers transfer the following record layout between the global backing buffer and the local working record:

| Record offsets | Transfer |
|---|---|
| `0x00–0x05` | Six bytes, same offsets |
| `0x06–0x07` | Same offsets preserved; the read/write helpers process +7 before +6, but do not swap the bytes |
| `0x08–0x0D` | Six bytes, same offsets |
| `0x0E–0x0F` | Not transferred by these helpers |
| `0x10, 0x12, 0x14, 0x16` | Four 16-bit values, same offsets |

The local representation therefore contains 24 bytes at offsets 0x00–0x0D and 0x10–0x17, with the two bytes at 0x0E–0x0F omitted; all copied byte offsets are preserved. The backing buffer uses a 0x20-byte record stride.

Because `0x800459B4` changes only `local_buffer[0]` between the read and write calls, its verified effect is: **read the selected 24-byte record, replace byte 0 with the caller-stack low byte, then write the record back**. The two helper routines preserve the remaining transferred fields at the same offsets, including bytes +6 and +7. The intended semantic name of this record remains open.

### Current bounded callback progress

- **Closed:** slot 17 callback route; guard global; backing base and 0x20 stride; 24-byte field map; slot-17 read/modify/write effect; helper return behavior.
- **Open:** semantic identity of the backing pool and its records; interpretation of the caller-stack replacement byte; remaining second-bank callback slots 18–36 and their field maps.
- **Next:** trace the producer and lifecycle of `0x8006BA78`, `0x8006BA50), and `0x8006BA5F`; then compare slot 18 (`0x80045A44`) to determine whether it uses the same backing record layout or a different operation.


## 2026-12-09 checkpoint: VAB slot-state lifecycle and current-bank context behind the SEQ callback buffer

### VAB slot state array at 0x8006BA78

Directly confirmed from the executable:

- `0x8004A740` clears the 16 bytes beginning at `0x8006BA78) during subsystem initialization/reset.
- The VAB-header path `0x8004D424` supports a slot index from 0 through 15. When allocating a new slot (requested index `-1`), it scans the state bytes for a zero entry and reserves the first available slot by writing 1. A specified slot is checked against the same 16-entry array.
- After the header has been accepted and its per-slot structures allocated/initialized, `0x8004D424` writes state value 2 to the selected slot at `0x8004D7C8).
- Body-transfer routine `0x8004D7F4` proceeds only when the selected slot's state is 2. On the success path it writes state value 1 at `0x8004D880).
- Close routine `0x8004D314` checks the slot state, closes/frees the associated bank allocation through `0x8004ECC4`, clears the selected state byte to zero, and decrements the active-bank counter at `0x8006B4D0).

**Observed lifecycle:** `0` = free; `1` = temporarily reserved during header setup and, after successful body transfer, ready/available; `2` = header accepted and body transfer pending. Do not collapse state 1 into “ready” during the transient allocation interval.

### Current VAB/subrecord context binder 0x8004D234

This helper explains how the slot-17/slot-18 callbacks reach the backing buffer:

- Inputs are a VAB slot index and a subrecord index. It rejects slot indices outside 0–15, any slot whose `0x8006BA78[slot]` state is not 1, and subrecord indices not below the configured count halfword at `0x8006BA42`.
- For the selected slot, it loads three independent pointer values from arrays:
  - `0x8006B9B8 + slot*4`;
  - `0x8006B978 + slot*4`;
  - `0x8006BA00 + slot*4`.
- It binds these into current-context globals `0x8006BA4C`, `0x8006BA44), and `0x8006BA50), respectively.
- It writes the active slot byte to `0x8006BA59), the subrecord index to `0x8006BA5E), and the source record's byte at `(pointer_from_0x8006B978 + subrecord_index*0xB0 + 8)` to `0x8006BA5F`. The 0xB0 stride is directly formed in the function; it is not the 0x20-byte backing-record stride used by the second-bank transfer helpers.
- The selected pointer at `0x8006BA50` is the base used by `0x80048734` / `0x80049404`. Those helpers calculate the per-record byte offset from the third argument plus 16 times the signed context byte at `0x8006BA5F`, then scale the result by 0x20. The precise semantic name of that byte and the backing data structure remains open.

### Consequence for second-bank callbacks

- The slot-17 read/modify/write helpers are not operating on a free-floating global buffer: they first bind a validated, body-transferred VAB slot and one of its configured subrecords through `0x8004D234`.
- The VAB-slot state, the VAB subrecord array with 0xB0 stride, the current-bank pointer at `0x8006BA50), and the 0x20-stride transfer records are now linked at instruction level.
- This does not yet identify the semantic meaning of the 0x20-stride record or the fields copied by slot 17.

### Updated bounded status and next action

- **Closed:** VAB slot-state reset/reserve/header/body-ready/close transitions; the 0–15 slot range; validation performed by `0x8004D234); source of current-context pointers and byte at `0x8006BA5F`; link from VAB subrecords (0xB0 stride) to the second-bank callback backing region (0x20 stride).
- **Open:** semantic labels for the three per-slot pointer arrays; intended meaning of the byte at `0x8006BA5F`; semantics of the 0x20-stride records; whether slot 18's post-transfer mode switch is a general VAB/voice setting or a narrower callback action.
- **Next:** finish comparing slot 18 (`0x80045A44`) with slot 17, then trace writers/readers of the pointer arrays `0x8006B9B8`, `0x8006B978`, and `0x8006BA00` to identify their initialization and storage ownership.


## 2026-12-09 checkpoint: slot 18 performs guarded SPU-enable control; VAB per-slot pointer arrays have concrete sources

### Slot 18 callback 0x80045A44 compared with slot 17

Both callbacks use the same read → modify local record → write sequence through `0x80048734` and `0x80049404), but change different bytes:

- Slot 17 (`0x800459B4`) replaces local record byte `+0) with the low byte of its caller stack argument.
- Slot 18 (`0x80045A44`) replaces local record byte `+1) with the low byte of its caller stack argument.
- After writing the updated record, slot 18 masks that value to 8 bits:
  - value `0` calls `0x800493C4`, which calls `0x8004F084(0));
  - value `4` calls `0x800493E4`, which calls `0x8004F084(1));
  - all other values return without calling either wrapper.

### Exact effect of 0x8004F084

The hardware pointer at `*(0x800631E8)` is the SPU register base `0x1F801C00). Offset `+0x1AA) is the SPU control register `SPUCNT` at `0x1F801DAA).

- Argument 0:
  - writes zero to software state global `0x8006317C);
  - reads SPUCNT and clears bit 7 (`AND 0xFF7F));
  - writes the modified halfword back to SPUCNT.
- Argument 1:
  - if global `0x80063180` already equals 1, it takes the direct enable path;
  - otherwise it calls `0x8004F1D4(0x80063184)` as a range guard;
  - if the guard returns 0, it writes 1 to `0x8006317C) and sets SPUCNT bit 7;
  - if the guard returns 1, it writes 0 to `0x8006317C) and leaves SPUCNT bit 7 cleared.

The guard `0x8004F1D4` scans 8-byte address/length entries rooted at pointer global `0x80063250`, with iteration/shift configuration from `0x80063210`. It returns 1 when the queried address lies inside one of the checked ranges (after excluding entries with the observed `0x80000000` or `0x40000000` high-bit classes), otherwise 0. Initialization at `0x8004D95C–0x8004D988` sets `0x80063184 = *(0x80063658)`, and clears `0x8006317C` and `0x80063180`.

**Confirmed effect:** slot 18's second record byte selects a guarded SPU-control operation: 0 disables SPU control bit 7; 4 requests enabling it, subject to the range guard. The higher-level meaning of the encoded byte values in the SEQ stream remains unassigned.

### Producer of the three per-slot pointer arrays

Inside VAB header setup `0x8004D424), after a slot is chosen and the `pBAV` header is accepted, the function writes these three slot-indexed pointer arrays:

| Global array entry | Stored value | Evidence |
|---|---|---|
| `0x8006B9B8 + slot*4` | Original `pBAV` header pointer (`a0` at entry) | store at `0x8004D544` |
| `0x8006B978 + slot*4` | Header pointer + `0x20` | store at `0x8004D5D4` |
| `0x8006BA00 + slot*4` | Header pointer + `0x20` + `capacity*0x10` + `header_u16[0x12]*0x200` | store at `0x8004D634` |

The capacity stored at `0x8006BA42` is 0x40 when the header version field at +4 is below 5, otherwise 0x80. Setup rejects a header whose halfword at +0x12 exceeds this capacity. These are exact pointer derivations and bounds checks; semantic names for the regions after header+0x20 remain open.

VAB setup also stores an allocated working-buffer pointer in the separate per-slot array `0x8006BAD8 + slot*4` (store at `0x8004D724`). This allocation size is calculated from 256 halfword entries read from the table following the per-slot header regions; the format meaning of the entries is not assigned here.

The context binder `0x8004D234` later loads the three arrays above and binds them to `0x8006BA4C`, `0x8006BA44`, and `0x8006BA50`, respectively. This confirms the producer → current-context consumer relationship for all three arrays.

### Updated bounded status and next action

- **Closed:** slot-18 byte offset and value dispatch; SPUCNT bit-7 effect; memory-range guard behavior and its configured pointer; exact producer expressions for the three per-slot pointer arrays; relationship between those arrays and current context globals.
- **Open:** semantic labels for the SEQ byte values 0 and 4; meaning of the two regions addressed by the derived pointers; format meaning of the 256 halfword table and the allocated buffer; initialization/ownership of the range list at `0x80063250`; remaining second-bank handlers.
- **Next:** trace the lifecycle and writers/readers of the range-list globals `0x80063210` / `0x80063250`, then compare slot 19 (`0x80045B04`) to determine whether it uses another SPU control bit or a different record side effect.


## 2026-12-09 correction: 0x80063250 is the SPU sound-RAM range allocator, not a DMA-range list

The previous slot-18 checkpoint called the structure at `0x80063250` an “active DMA list”. That label was incorrect. Its initializer and allocator prove that it tracks free/allocated ranges inside the PS1 SPU sound RAM address space.

### Initializer and exact initial free range

- Subsystem initializer `0x8004A694` calls `0x8004E694(0x20, 0x8006BB20)`.
- `0x8004E694` stores the list base pointer at `0x80063250`, capacity 32 at `0x80063248`, current split/index `0` at `0x8006324C), and uses scale shift 3 from `0x80063210`.
- Its initial free-range entry is:
  - tagged base `0x40001010` (free marker bit `0x40000000`, SPU RAM byte offset `0x1010`);
  - size `0x7EFF0`;
  - exact end `0x1010 + 0x7EFF0 = 0x80000).
- Thus the initial managed SPU sound-RAM region spans byte offsets `0x1010–0x7FFFF` (exclusive end `0x80000)); the address/length table uses 8-byte units where converted by the allocator.
- `0x8004E6F4` is the allocation routine called from VAB setup `0x8004D6A0`. It rounds/scales the requested size, searches the tagged range entries, splits a fitting free range, and returns the selected SPU RAM offset. `0x8004E9C4` performs range-list coalescing/compaction used by the allocator.
- The allocation pointer is stored per VAB slot at `0x8006BAD8 + slot*4` by `0x8004D724`.

### Correct interpretation of 0x8004F1D4

- The helper receives a SPU RAM offset in 8-byte address units and converts it to byte units with the configured shift (`0x80063210 = 3)).
- It scans the range entries through `0x80063250). Entries tagged with `0x80000000` are skipped; a `0x40000000)-tagged free entry terminates the search with result 0. For untagged allocated entries, it masks the marker bits and tests whether the converted address lies strictly inside `[base, base+size)).
- It returns 1 when the queried SPU RAM offset lies in a currently allocated block, otherwise 0.
- Therefore the function is an **SPU sound-RAM allocation membership test**, not a DMA-range overlap checker.

### Source of the queried SPU address

- Static data at VA `0x80063658` is a ten-entry halfword-scale SPU RAM offset table. Direct reads occur in `0x8004F2F8`; the same table's first value is loaded into `0x80063184` at `0x8004D95C–0x8004D988`.
- The first ten little-endian 16-bit values at file offset `0x53E58) are:
  `FFFE, FB28, FC18, F6F8, F204, EA44, E128, CFF8, CFF8, F880`.
- `0x8004F264) selects an entry by index 0–9, passes it through `0x8004F1D4), and rejects the path when the queried offset is already within an allocated SPU RAM block. This provides an independent consumer of the same allocator.
- No static store to the ten-entry table was identified in the complete disassembly; treat its values as loaded EXE data unless a non-static writer is found.

### Corrected slot-18 interpretation

Slot 18 still calls `0x8004F084(0/1)) after updating record byte +1:
- argument 0 writes zero to `0x8006317C` and clears SPUCNT bit 7;
- argument 1 checks `0x80063184) through the SPU RAM allocation membership test; it sets the software flag and SPUCNT bit 7 only on the allowed path, otherwise leaves them cleared.
The exact higher-level meaning of the SEQ values 0 and 4 remains open. What is now confirmed is that the gate is based on SPU RAM allocation state, not DMA activity.

### Updated open/closed ledger and next action

- **Closed:** the range structure's identity as the SPU sound-RAM allocator; its 32-entry table, initial free interval, 8-byte unit conversion, VAB allocation caller, and membership-test semantics; source and first ten values of the SPU address table.
- **Open:** semantic labels for the ten SPU address entries; relationship of the special `0xFFFE` value to the slot-18 gate; full meaning of the SPU-control mode transitions; remaining second-bank callbacks.
- **Next:** trace slot 19 (`0x80045B04`) and compare its modified record byte and side effects with slots 17/18. Separately trace the writers/callers that assign the ten-entry SPU address table if any non-static producer is reachable.


## 2026-12-09 correction and checkpoint: slots 19 and 20 patch record bytes +6 and +7; the transfer helpers do not swap offsets

### Correction to the slot-17 transfer-layout note

The read helper `0x80048734` reads global record byte +7 into local byte +7 first, then reads global +6 into local +6. The write helper `0x80049404` writes local +7 back to global +7 first, then local +6 back to global +6. The instruction order is reversed relative to natural ascending order, but **the byte offsets are preserved; no 6/7 permutation occurs**.

The earlier table entry claiming “global +7 → local +6” / “global +6 → local +7” and an inverse write permutation was incorrect and is superseded here. The other transferred offsets remain unchanged: bytes 0–0x0D and halfwords +0x10/+0x12/+0x14/+0x16; +0x0E/+0x0F are omitted.

### Slots 19 and 20: exact byte effects

Both functions call the same guarded read/write pair and differ only in which byte of the local 24-byte record they replace:

| Table slot | Handler | Local byte overwritten | Backing record byte changed | Additional side effect |
|---:|---:|---:|---:|---|
| 19 | `0x80045B04` | `+6` at function stack `sp+0x3A` | `+6` | None observed after write |
| 20 | `0x80045B94` | `+7` at function stack `sp+0x3B` | `+7` | None observed after write |

Evidence in the handler bodies:
- `0x80045B04`: saves the caller-supplied stack byte from function `sp+0x58), reads the record through `0x80048734`, calls `0x80049404` with the local buffer, and stores the byte at `sp+0x3A) in the delay slot of the write call.
- `0x80045B94): same call sequence, but stores the caller byte at `sp+0x3B), i.e. local buffer byte +7.
- Neither function performs a conditional helper call after the record write; they restore registers and return.

### Current second-bank callback map

For the handlers traced so far, the exact byte effects are:
- slot 17 / `0x800459B4` → backing record byte +0;
- slot 18 / `0x80045A44` → backing record byte +1, then guarded SPUCNT bit-7 control for byte values 0 and 4;
- slot 19 / `0x80045B04` → backing record byte +6;
- slot 20 / `0x80045B94` → backing record byte +7.

All four operate on the selected VAB subrecord's current-context backing entry through `0x80048734` / `0x80049404`. The 0x20-byte backing-record stride and VAB slot/subrecord context binding remain as previously documented.

**Next executable step:** trace slot 21 (`0x80045C24`), which uses a larger local buffer and invokes two additional helpers before writing the record back. Record its exact fields, branch conditions, and any SPU register effects before assigning meaning.


## 2026-12-09 checkpoint: second-bank slot 21 repacks caller parameters; backing VAB record is unchanged

### Route and record access

- Dynamic second-bank selector value 4 resolves to table slot 21, handler `0x80045C24`.
- The handler reads the selected VAB subrecord's 24-byte backing entry through `0x80048734` into a local buffer at its frame `sp+0x4C).
- It later calls `0x80049404` with that same local buffer. No instruction between those calls changes any byte in the local record buffer. Therefore the backing record is written back unchanged; this callback's observable data transformation is on its caller-stack parameter pair, not the 0x20-stride backing record.

### Two packed 16-bit caller parameters

The handler reads the two halfwords at its incoming stack locations `sp+0x5C` and `sp+0x5E` and passes them to `0x80045CD4`. That helper decomposes them into fields in an intermediate structure at `sp+0x10):

| Intermediate offset | Extracted source |
|---:|---|
| +0x00 | `(A >> 8) & 0x7F` |
| +0x02 | `(A >> 4) & 0x0F` |
| +0x04 | `A & 0x0F` |
| +0x06 | `(B >> 6) & 0x7F` |
| +0x08 | `B & 0x1F` |
| +0x0A | `A & 0x8000` |
| +0x0C | `B & 0x8000` |
| +0x0E | `B & 0x0020` |
| +0x10 | `B & 0x4000` |

Here A is the incoming halfword at `sp+0x5C` and B is the incoming halfword at `sp+0x5E`. The output flag fields are stored as halfwords (zero or the corresponding bit mask), not as a normalized Boolean integer.

The handler then performs two explicit changes to that intermediate structure:
- it sets intermediate +0x0A to 1 (the sign/bit-15 flag for reconstructed A);
- it replaces intermediate +0x00 with the low byte of its caller's additional stack argument (the byte loaded into `$s3` from incoming `sp+0x70`).

### Repacking and exact caller-stack writes

Helper `0x80045D30` repacks the intermediate fields and writes the two resulting halfwords back to the same incoming stack locations, via pointers passed as its second and third arguments:

- New A is `((replacement_byte & 0x7F) << 8) | ((field_+0x02 & 0x0F) << 4) | (field_+0x04 & 0x0F) | 0x8000`.
- New B preserves the decomposed B fields: `((field_+0x06 & 0x7F) << 6) | (field_+0x08 & 0x1F)`, with bit 15 from field +0x0C, bit 14 when field +0x10 is nonzero, and bit 5 when field +0x0E is nonzero.
- It stores new A at the caller's `sp+0x5C) location and new B at `sp+0x5E).

The observable callback effect is therefore:
1. preserve the low 7-bit and low-nibble fields of A while replacing A's 7-bit field at bits 8–14 from the extra caller byte and forcing bit 15;
2. reconstruct B from its extracted bit fields, preserving its encoded flags;
3. write both packed values back into the caller's stack argument pair;
4. round-trip the selected VAB backing entry unchanged through the standard guarded helpers.

No SPU register write or other hardware side effect is observed in this handler. Do not assign semantic names to A, B, or the extracted fields yet; this checkpoint establishes only the bit-level transformation and storage destinations.

### Updated callback map and next action

- Slots 17–20: backing-byte edits already documented for +0, +1, +6 and +7; slot 18 additionally performs guarded SPUCNT bit-7 control.
- **Slot 21 / `0x80045C24`:** packed caller-parameter decode/replace/re-encode; backing VAB entry is unchanged.
- **Next:** trace slot 22 (`0x80045DD4`) and compare its record reads/writes and any caller-stack parameter changes with slot 21. Continue to retain raw bit fields until their consumers establish semantics.


## 2026-12-09 checkpoint: second-bank slot 22 updates the same packed A field but preserves its bit-15 flag

### Slot 22 / handler 0x80045DD4

The function at `0x80045DD4` follows the same packed-parameter path as slot 21:

1. Reads the selected VAB subrecord into local buffer `sp+0x4C` through `0x80048734`.
2. Reads the incoming caller-stack halfwords A at `sp+0x5C` and B at `sp+0x5E).
3. Decomposes A/B through `0x80045CD4` into the intermediate structure at `sp+0x10).
4. Loads the caller's extra byte from `sp+0x70) and writes it into intermediate field `+0x00` in the delay slot of the `0x80045D30` call.
5. Calls `0x80045D30` to repack A/B and write them back through pointers to the original caller-stack halfwords.
6. Writes the local VAB record back through `0x80049404`. No instruction modifies the local record buffer between read and write, so the 0x20-stride backing entry is unchanged.

### Difference from slot 21

- Slot 21 / `0x80045C24` additionally writes value 1 to intermediate field `+0x0A` before repacking. This forces bit 15 in reconstructed A.
- Slot 22 / `0x80045DD4` does **not** write intermediate field `+0x0A`. It therefore preserves A's original bit-15 value extracted by `0x80045CD4`.
- Both callbacks replace A's 7-bit field at bits 8–14 with the low seven bits of the extra caller byte; both preserve A's bits 4–7 and 0–3 and preserve B's decomposed fields/flags.
- Neither callback performs a post-write SPU register action.

### Confirmed effects so far

| Slot | Handler | Caller-stack data effect | Backing VAB entry |
|---:|---:|---|---|
| 21 | `0x80045C24` | Replace A bits 8–14; force A bit 15 | Unchanged |
| 22 | `0x80045DD4` | Replace A bits 8–14; preserve A bit 15 | Unchanged |

A and B remain raw packed fields; no semantic names are assigned.

**Next:** trace slot 23 / `0x80045E94`, which writes the incoming byte into intermediate field +0x02 instead of +0x00, then compare the affected A bit range and any flag writes.


## 2026-12-09 checkpoint: second-bank slot 23 replaces A's 4-bit field at bits 4–7

### Slot 23 / handler 0x80045E94

- Reads the selected VAB subrecord into local buffer `sp+0x4C` through `0x80048734`.
- Loads caller halfwords A/B from incoming stack locations `sp+0x5C` and `sp+0x5E`, then calls `0x80045CD4` to decompose their packed fields into the intermediate structure at `sp+0x10`.
- Loads the extra caller byte from `sp+0x70) into intermediate offset `+0x02` in the delay slot of `0x80045D30`.
- The intermediate offset +0x02 is the extracted `(A >> 4) & 0x0F` field. The repacker therefore replaces A bits 4–7 with the low four bits of the extra caller byte.
- It does not write intermediate flag +0x0A; A bit 15 is preserved from the original A value.
- All other decomposed fields are reconstructed unchanged, and the two halfwords are written back to caller-stack locations `sp+0x5C` and `sp+0x5E).
- The local VAB record buffer is not modified between `0x80048734` and `0x80049404); the backing entry is written back unchanged. No SPU-register side effect is observed.

### Current packed-field callback matrix

| Slot | Handler | Replaced packed field | Flag behavior |
|---:|---:|---|---|
| 21 | `0x80045C24` | A bits 8–14 | Force A bit 15 = 1 |
| 22 | `0x80045DD4` | A bits 8–14 | Preserve A bit 15 |
| 23 | `0x80045E94` | A bits 4–7 | Preserve A bit 15 |

**Next:** trace slot 24 / `0x80045F44`, which writes the incoming byte into intermediate +0x04 (A bits 0–3), then continue with the B-side field handlers.


## 2026-12-09 checkpoint: second-bank slot 24 replaces A's low nibble

### Slot 24 / handler 0x80045F44

- Uses the same guarded VAB record read/write pair as slots 21–23: `0x80048734` reads the selected 24-byte logical entry into local `sp+0x4C), and `0x80049404` writes it back unchanged.
- Reads the packed caller halfwords A/B at incoming stack locations `sp+0x5C` and `sp+0x5E`, decomposes them with `0x80045CD4`, and repacks them through `0x80045D30`.
- Its delay-slot store writes the extra caller byte from `$s3` (loaded from incoming `sp+0x70)) to intermediate offset `+0x04`.
- Offset +0x04 is `A & 0x0F`; consequently the callback replaces A bits 0–3 with the low nibble of the extra caller byte.
- It does not override intermediate flag +0x0A; A bit 15 is preserved. All other A/B fields and B flags are reconstructed from their extracted values.
- No additional SPU hardware side effect is observed.

### Updated packed-field callback matrix

| Slot | Handler | Replaced packed field | A bit-15 behavior |
|---:|---:|---|---|
| 21 | `0x80045C24` | A bits 8–14 | Force 1 |
| 22 | `0x80045DD4` | A bits 8–14 | Preserve |
| 23 | `0x80045E94` | A bits 4–7 | Preserve |
| 24 | `0x80045F44` | A bits 0–3 | Preserve |

**Next:** trace slot 25 / `0x80045FF4`, which writes a replacement value into B bits 6–12 and clears B bit 15; compare with slot 26, which appears to set that flag.


## 2026-12-09 checkpoint: second-bank slots 25 and 26 replace B bits 6–12 with opposite bit-15 modes

### Slot 25 / handler 0x80045FF4

- Reads the selected VAB subrecord into local `sp+0x4C` through `0x80048734`.
- Decomposes caller halfwords A/B from incoming stack locations `sp+0x5C` and `sp+0x5E` with `0x80045CD4`.
- Stores the low seven bits of the extra caller byte from `sp+0x70) into intermediate field `+0x06`, which is `(B >> 6) & 0x7F`.
- Explicitly clears intermediate field `+0x0C` (the extracted B bit-15 flag), so reconstructed B has bit 15 clear.
- The other packed fields/flags are reconstructed unchanged by `0x80045D30`; both packed halfwords are written back to the caller's stack argument pair.
- The selected VAB backing entry is round-tripped unchanged through `0x80049404`. No SPU hardware side effect is observed.

### Slot 26 / handler 0x800460A4

- Uses the same VAB record read and packed A/B decomposition.
- Replaces the same intermediate field `+0x06) with the low seven bits of the extra caller byte (B bits 6–12).
- Unlike slot 25, it sets intermediate field `+0x0C` to 1 before calling `0x80045D30`, forcing B bit 15 set.
- Reconstructs B and writes the packed A/B pair back to caller-stack locations `sp+0x5C`/`sp+0x5E`; the VAB backing entry is written back unchanged.
- No SPU hardware side effect is observed.

### Updated packed-field callback matrix

| Slot | Handler | Replaced field | Forced flag |
|---:|---:|---|---|
| 21 | `0x80045C24` | A bits 8–14 | A bit 15 = 1 |
| 22 | `0x80045DD4` | A bits 8–14 | Preserve |
| 23 | `0x80045E94` | A bits 4–7 | Preserve |
| 24 | `0x80045F44` | A bits 0–3 | Preserve |
| 25 | `0x80045FF4` | B bits 6–12 | B bit 15 = 0 |
| 26 | `0x800460A4` | B bits 6–12 | B bit 15 = 1 |

All six handlers preserve the selected 0x20-stride backing VAB entry; their verified data effect is to transform the caller's packed A/B halfword pair. Do not assign semantic names to A, B or the subfields without evidence from the calling code.

**Next:** trace slot 27 / `0x80046164`, which replaces B's low five-bit field and clears B bit 5; compare with slot 28 / `0x80046214`, which sets that flag.


## 2026-12-09 checkpoint: slot 27 clears B bit 5; slot 28 has an uninitialized repacker-input anomaly

### Slot 27 / handler 0x80046164 — confirmed packed-field update

- Reads the selected VAB subrecord into the local 24-byte buffer through `0x80048734); it does not modify that buffer.
- Calls `0x80045CD4` to initialize the intermediate structure at `sp+0x10) from caller halfwords A/B.
- Writes the extra caller byte from `sp+0x70) into intermediate `+0x08`, corresponding to B's low five-bit field `B & 0x1F`.
- Explicitly writes zero to intermediate `+0x0E`, corresponding to B bit 5. The repacker `0x80045D30` therefore replaces B bits 0–4 and clears bit 5, while preserving all other decoded A/B fields and flags.
- Writes the reconstructed A/B halfwords back to caller-stack `sp+0x5C)/`sp+0x5E). The selected VAB backing entry is written back unchanged; no SPU register side effect is observed.

### Slot 28 / handler 0x80046214 — confirmed anomaly, semantic effect remains open

This handler has the same frame shape and calls `0x80048734` to read the selected VAB backing record. However, unlike slots 21–27:

- It does **not** call `0x80045CD4` to initialize the intermediate packed-field structure at `sp+0x10).
- Before calling `0x80045D30`, it explicitly writes only:
  - value 1 to intermediate `+0x0E) (the B bit-5 flag);
  - the extra caller byte to intermediate `+0x08) (the B low-five-bit field).
- The repacker `0x80045D30` reads all of intermediate fields +0x00, +0x02, +0x04, +0x06, +0x08, +0x0A, +0x0C, +0x0E, and +0x10. This function initializes only +0x08 and +0x0E in its own frame before the call. The other fields are not initialized in the visible function body.
- It then calls `0x80049404` to write the selected VAB backing buffer back unchanged; no code modifies that buffer between the read and write.

**Confirmed boundary:** the function attempts to repack two words after setting the B low-five field and bit-5 flag, but most repacker inputs are uninitialized stack contents in this function's own frame. Therefore it is not safe to classify this as a clean “set B bit 5” operation: the resulting A/B pair depends on unspecified prior stack contents unless the runtime path is proven unreachable or an external stack initialization is demonstrated. Do not infer the callback's intended purpose.

### Updated callback map and next action

- **Closed:** slot 27 replaces B bits 0–4 and clears bit 5; its VAB backing record remains unchanged.
- **Open/anomalous:** slot 28 has no local call to the packed-field decoder, initializes only two repacker fields, and then passes the incomplete structure to `0x80045D30`. The valid range of selector byte `record+0x1A` is not yet known, so reachability of slot 28 is also unproven.
- **Next:** trace all producers/callers of `record+0x1A` and establish its possible runtime values. This determines whether slot 28 is reachable before its undefined-looking repacker input can have runtime significance. Then inspect slot 29 / `0x800462C4` separately; it is a distinct handler with its own local bounds/flag logic.


## 2026-12-09 correction: record+0x1A is the raw byte immediately following selector 'b'; no index-range guard exists in the dispatch path

### Exact parser-to-record producer chain

The previous note described the +0x1A source as the incoming selector value but did not identify precisely which stream byte it is. The caller chain now establishes the exact source:

1. `0x80043D94` routes a high-nibble `0xB0` control byte to table slot 4 / `0x80046684`.
2. `0x80046684` reads the next stream byte through the current cursor stored at the selected subrecord +0, advances that cursor by one, then dispatches based on the selector byte passed in `a2`.
3. For selector byte `0x62` (ASCII `b`), it loads the function pointer at table slot 11 (`0x800455D4`) and calls it with:
   - `a0`: VAB slot index;
   - `a1`: subrecord index;
   - `a2`: the just-read byte following the `b` selector.
4. `0x800455D4` stores the low byte of `a2) into the selected record +`0x1A` at `0x80045690), unless the record's +`0x1B` mode selects one of its other branches.

This confirms that record +0x1A is a one-byte value embedded immediately after the `b` selector in the SEQ stream. It is not an index synthesized from the subrecord number or table slot.

### Dynamic use and missing bounds validation

- The repeated path in `0x80044DB4` reads record +`0x1A` at `0x80045028` and uses it to form `0x8006A96C + index*4`; the loaded function pointer is called via `jalr` at `0x800450C8`.
- The alternate path reads record +`0x1A` at `0x800450EC`, forms the same base-plus-index address at `0x80045180–0x8004518C), and calls via `jalr` at `0x80045194`.
- Neither branch checks that the byte is below 20 before reading the pointer. The producer `0x800455D4` also stores the byte without a range comparison in the normal assignment branch.
- The second-bank pointer array occupies exactly 20 entries (slots 17–36, `0x8006A96C–0x8006A9B8`). Thus values 0–19 select those entries; larger byte values would address beyond the documented array unless another input-level restriction is present. No such restriction is established in the traced parser/callback path.

### Consequence for slot 28 reachability

- Slot 28 is selected by index 11 (table address `0x8006A998), handler `0x80046214`.
- The parser/callback machinery can route to this entry if the byte immediately following selector `b` is 11. The static code contains no bounds guard that rejects it.
- Whether any actual VAB/SEQ payload uses index 11 has **not** yet been proven. Do not mark the slot runtime-reachable from real content until the source SEQ streams are decoded and scanned for `b, 0x0B` pairs in the relevant grammar.
- This remains the next evidence requirement for resolving whether slot 28's incomplete local repacker input is an executable content path or a dormant/invalid table entry.

### Updated open/closed ledger and next action

- **Closed:** exact source byte for record +0x1A; parser cursor advance; sole confirmed producer store; both dynamic consumers; exact pointer arithmetic; absence of local 0–19 range validation.
- **Open:** actual byte values following selector `b` in the nine loaded SEQ payloads; whether index 11 occurs in valid content; behavior of out-of-range values; semantic meaning of the 20 second-bank callbacks.
- **Next:** extract/decode the nine SEQ payloads referenced by selectors 0x08–0x10 and scan the actual command stream to collect every `b` argument value. Use that corpus to establish the valid index set and determine the runtime reachability of slot 28 before labeling the anomaly as live or dormant.


## 2026-12-09 correction: 0x80013CC8 receives the opened VAB handle, not the raw companion body pointer

The previous VAB/SEQ checkpoint described the second argument to `0x80013CC8` as the raw companion-body pointer. This is disproved by all three complete call-site sequences in the original executable.

### Exact arguments at all three sequence-open call sites

- `0x80017D3C` call at `0x80018618):
  - `a0`: decoded compressed resource + `4*dword[+0]` (the `pQES` header; `dword[+0]=3), therefore decoded +0x0C;
  - `a1`: signed 16-bit VAB handle returned by the immediately preceding `0x80013C58` call, saved in the main object at +0x13C6;
  - `a2`: literal 1.
  - The return from `0x80013CC8` is saved separately at main-object +0x13C4.
- `0x8002A450` call at `0x8002A4B0`: same pattern; `a1) is the VAB handle returned by `0x80013C58`, `a2=1).
- `0x8002ABBC` call at `0x8002AC1C`: same pattern; `a1) is the VAB handle returned by `0x80013C58`, `a2=1).

The wrapper `0x80013CC8` sign-extends a1 and a2 to 16 bits before calling `0x80044A24`. This is consistent with the VAB slot handle and literal mode/parameter 1, not a 32-bit pointer.

### Correct division of the resource triplet

- triplet[0] is the compressed container with both `pQES` and `pBAV) structures.
- triplet[1] is the raw companion VAB body resource. It is passed to `0x80013C58` for VAB body transfer, not to the sequence parser.
- `0x80013C58` returns the VAB handle. That handle, together with the `pQES` pointer and argument 1, is passed to `0x80013CC8`.
- triplet[2] remains written by the lookup but has no direct consumer found in the three lookup callers.

This correction supersedes the earlier sentence claiming that the SEQ call receives “the same raw companion body pointer”. The sequence parser is linked to the already-open VAB through its returned handle; the raw companion body belongs to the VAB-loading step.

### Consequence for the pending SEQ scan

For selectors 0x08–0x10, the actual SEQ command stream to scan is the expanded triplet[0] resource beginning at its `pQES` offset +0x0C. The raw triplet[1] resource is a VAB body and must not be scanned as if it were the SEQ command stream. The opened VAB handle is runtime state, not an input buffer pointer.

## 2026-12-10 handoff — Russian font path

### Closed / confirmed

- The earlier claim “CP932 cannot encode Cyrillic” is withdrawn. CP932 contains all 66 Russian letters including Ё/ё. Uppercase codes are 0x8440–0x8460; lowercase codes are 0x8470–0x847E and 0x8480–0x8491.
- Text parser 0x8001F1CC routes lead byte 0x84 through its existing double-byte path and calls 0x8001EDF4.
- The resulting primary-map indices are 564–596 and 612–644. All 66 entries in ID5 currently map to glyph 0.
- ID5 is the active traced font. ID6 is loaded but has no direct static consumer; do not treat it as an established second font.
- 66 new glyphs can be added as IDs 1470–1535. Each is 26 bytes (12×13, 1bpp); insert 0x6B4 bytes at old primary end 0xCD64 and shift the secondary section. New ID5 header offsets: primary end 0xD418, secondary map 0xD530, secondary bitmap 0xD930, resource end 0xED68. This fits the existing 0xF000 output buffer with 0x298 bytes free.
- The placeholder extension preserved the original Japanese glyph data and secondary section, and passed game-compatible LZSS round-trip. This does not prove rendered glyph appearance.
- CP932 Russian insertion into real ID357 / ID120 / ID488 samples round-tripped through the three supported inserter families.

### Next exact actions

1. Build the 66 bitmap glyphs from a selected design source, 12×13, 1bpp. First validate row/bit orientation against a known decoded ID5 glyph.
2. Implement a guarded ID5 font patcher: reject any non-zero Russian lookup cell, append exactly 66 glyph records, shift/copy the secondary section unchanged, update the six header words, and verify all map targets/bounds.
3. Recompress ID5 and repack EPICA.BIN. Verify decompressed resource layout and 0xF000 capacity before runtime testing.
4. Test the patched original EXE in an emulator for uppercase/lowercase/Ё, line spacing, clipping and punctuation.
5. For the native port, inspect its actual text renderer and choose either the same bitmap resource path or CP932→Unicode + a Cyrillic-capable TTF. No runtime source is present in the current EsVb repository tree; obtain the actual port repository before claiming code integration.

See `docs/RUSSIAN_FONT_SUPPORT.md` for the formulas, exact offsets and integration plan.

## 2026-12-10 handoff — corrected Photoshop font crop geometry

### Source roles
- First uploaded image HEBh5... = pirate Russian.
- Second uploaded image HEBh4... = English original.

### Geometry correction
The former 224-cell extraction was invalid. It cut the left margin and center separator as glyph columns and used a 16px row pitch in the wide block, slicing through strokes.

Correct cells:
- Wide: x=16+16*c; y=15*r; six columns × 16 rows; 16×15 cells; 96 total.
- Narrow: x=120+8*c; y=16*r; six columns × 16 rows; 8×16 cells; 96 total.
- Gutter/separator strips x=0..15 and x=112..119 are excluded.
- Total 192 cells.
- Difference threshold >48: 45 wide + 42 narrow changed cells, 3,192 pixels.

### Fixed pack and validation
- Use CP932_Russian_Font_Photoshop_Pack_FIXED.zip.
- Russian crops: Pirate_RU_Source/wide_16x15 and narrow_8x16.
- English references: Pirate_RU_Source/english_reference/wide_16x15 and narrow_8x16.
- Grid overlay: corrected_cell_grid_overlay_4x.png. CSV: cell_manifest.csv.
- SHA-256: 65afbe4538a5c2867a547da2c6a43a4a9981d9345b2b86525d89f948a8c4bb1f; ZIP CRC passed, 2,886 entries.
- The 66 CP932 targets and post-Photoshop importer are unchanged. Pipeline test remains synthetic; real glyph art and emulator display are open.

Next: manually transfer glyph shapes from these corrected crops into the 176×120 BMP target sheet, then run the importer.
See docs/RUSSIAN_FONT_SUPPORT.md sections 8 and 12.

## 2026-12-10 handoff — full 224-cell chart

## 2026-12-10 correction — full 224-cell font chart restored

The previous 192-cell extraction was wrong. It incorrectly dropped the first wide column (x=0..15), dropped the first narrow column (x=112..119), and used a 15-pixel vertical pitch in the wide block. Both first columns are real glyph cells. Both blocks have a 16-pixel row pitch.

The complete 168×256 image is tiled into two exact regions:
- Wide block: x=0..111, 7 columns × 16 rows, each 16×16. Crop x=16*c, y=16*r; c=0..6 and r=0..15. Total 112.
- Narrow block: x=112..167, 7 columns × 16 rows, each 8×16. Crop x=112+8*c, y=16*r; c=0..6 and r=0..15. Total 112.
- No rows or columns are excluded. Both first columns and all rows r00–r15 are present. Blank-looking cells remain in the manifest as reserved/empty positions.

Source attribution is unchanged: first uploaded image is pirate Russian; second is English original.

Per-cell absolute grayscale difference >48: 53 wide + 43 narrow = 96 changed cells, 3,279 pixels. Full extraction contains 224 Russian crops and 224 corresponding English reference crops.

Use only CP932_Russian_Font_Photoshop_Pack_FULLGRID.zip. SHA-256: a014cff7f890d1693e686431a66ba56d73ebf07f711d7f750309c616ad35f261. The archive has 2,770 entries and passed ZIP CRC validation. Every saved crop was checked pixel-for-pixel against the exact source image region.

The earlier 192-cell pack and all prior grids are superseded. The CP932 66-target Photoshop sheet and importer are unchanged. Screenshot crop coordinates are visual locations, not character-code assignments. Actual artwork and in-game rendering remain untested.

## 2026-12-10 handoff — final wide crop geometry


## 2026-12-10 final geometry correction — wide crop is 16×15, row pitch is 16

The previous FULLGRID pack still used 16×16 for the wide crop. The actual wide glyph crop is **16×15**, while the row pitch is **16px**. The narrow crop is **8×16**, also with a 16px row pitch. Do not confuse crop height with vertical pitch.

Exact complete source grid (both screenshots are 168×256):
- Wide: 7 columns × 16 rows; crop 16×15; x=16*c, y=16*r; the last scanline of each 16px pitch is excluded from the wide crop.
- Narrow: 7 columns × 16 rows; crop 8×16; x=112+8*c, y=16*r.
- Total: 112 wide + 112 narrow = 224 cells. No rows or columns are omitted.

The new archive is CP932_Russian_Font_Photoshop_Pack_FULLGRID_WIDE15.zip.
- Wide crop count: 112; each PNG is exactly 16×15.
- Narrow crop count: 112; each PNG is exactly 8×16.
- Matching English reference crops: 224.
- All 448 saved Russian/English crops were compared pixel-for-pixel with their exact source coordinates.
- At absolute grayscale difference >48: 52 wide + 43 narrow = 95 changed cells; 3,140 differing pixels.
- ZIP: 2,770 entries; CRC validation passed.
- SHA-256: b3562ead154805213b9a1d9ef66a240a48c51450950191d621a5184be491bb0b.

This supersedes CP932_Russian_Font_Photoshop_Pack_FULLGRID.zip and every earlier geometry version. Only use the FULLGRID_WIDE15 archive. The CP932 66-letter target map and post-Photoshop importer are unchanged. Real Russian glyph artwork and in-game rendering are still pending.


## 2026-12-10 durable resume point — nine pQES streams exclude selector 'b' / slot 28

- Current verified research checkpoint: selectors 0x08–0x10, triplet[0] resources 0x1B0, 0x1B2, 0x1B4, 0x1B6, 0x1B8, 0x1BA, 0x1BC, 0x1BE, 0x1C0 were decoded from the supplied EPICA archive and scanned from pQES at resource offset 0x0C to the embedded pBAV header.
- All nine container boundaries and decoded hashes were validated against EPICA_work/manifest.json.
- The parser's slot-28 route requires 0xB? 0x62 ('b'), followed by argument 0x0B. None of the nine complete QES regions contains the pair 0xB? 0x62.
- Exactly 25 0xB? introducers were found; all 25 are followed by 0x63 ('c'). Selector 0x0D contributes nine; each other selector contributes two.
- This closes slot-28 reachability only for this nine-resource corpus, not globally.
- Reproducible scanner: tools/japanese/scan_seq_selector_payloads.py.
- **Next:** disassemble and trace secondary selector 'c' handler 0x800456D4 (slot 12), since it is the only secondary selector observed in these payloads. Preserve exact byte offsets, stores and cursor changes. After this, check other sequence-resource families before making any global reachability claim.
- The immediately preceding documentation/tool checkpoint is recorded by commit 3a446442008cb4bc9fe262dcafecdfb19cb73df5. This SEQ census is to be committed as a separate checkpoint before continuing.


### Verified Git checkpoint — 2026-12-10

- SEQ payload census, scanner, RESEARCH_STATUS and HANDOFF checkpoint committed as `b7094c3a1b187c5bc13263b9bfc10a08f32b7344`.
- Fresh read of `main` confirmed it points to that exact SHA. Scanner path: `tools/japanese/scan_seq_selector_payloads.py`.
- Next executable analysis action: trace handler `0x800456D4` (secondary selector `c`, slot 12) against the 25 observed occurrences, then check the remaining sequence-resource families before making any global reachability claim.


## 2026-12-10 durable resume point — selector-c handler and field lifecycle

- Latest code-dataflow checkpoint is to be committed from parent f700a96658c9ce1870cf96cb9edcb8e83cd65d26.
- Confirmed: secondary selector 0x63 calls 0x800456D4 (slot 12); selector 0x06 calls 0x80044DB4 (slot 6). In both calls, the next stream byte is passed in a2.
- 0x800456D4 argument 0x14 writes record+0x1B, sets record+0x1C=1, invokes 0x80044144, stores its return at +0x90, and saves cursor +0 to +8.
- 0x800456D4 argument 0x1E reads/decrements record+0x1D, conditionally rewinds cursor +0 from +8, and clears record+0x15 on the observed terminal branches.
- 0x80044DB4 selector-0x06 branch gates on record+0x1C==1 and record+0x15==0; it stores its input argument to record+0x1D, clears +0x1C, and sets +0x15=1.
- Initializer 0x80046BD4 zeros +0x15, +0x1C, +0x1D; reset/update handler 0x80047914 clears them again.
- The nine known pQES streams initialize command cursors at resource offsets 0x19 (eight resources) and 0x1A (resource 0x1B0). The initialized-interval raw scan finds 25 selector-c candidates but no selector-b or selector-0x06 candidates. A full command parser/emulator is still needed before treating every raw byte pattern as an executed command.
- Next: inspect the audio selector lookup table and its literal callers (selectors 0 and 3) to identify other VAB/SEQ triplets; extend the validated scan to those additional streams, then emulate sequential command cursor alignment in one stream.


### Verified Git checkpoint — selector-c handler dataflow — 2026-12-10

- Commit `37a78e86d537e48bf730622bb25bc43ff224933a` records the slot-12/slot-6 dataflow, initialized pQES command cursor, bounded candidate census, refreshed scanner and research status.
- Fresh read of `main` confirmed that exact SHA. Scanner: `tools/japanese/scan_seq_selector_payloads.py`.
- Next executable analysis step: read the actual 0x8005AB28 selector halfword table and trace all selector-0 and selector-3 literal callers of 0x800210C8, identify their triplet[0]/triplet[1] resource IDs, then validate any additional pQES/pBAV boundaries and include them in the command-area census.


## 2026-12-10 durable resume point — selector 0/3 containers decoded; LZSS census extended to 14 streams

- 0x800210C8 selector table at 0x8005AB28 returns [base, base+1, base+2]. Literal selector 0 at 0x8002ABBC resolves [0x1A6,0x1A7,0x1A8]; literal selector 3 at 0x8002A450 resolves [0x1AC,0x1AD,0x1AE]. The 55-row state descriptor table uses selectors 0x08..0x10.
- The five early first-triplet containers 0x1A6, 0x1A8, 0x1AA, 0x1AC, 0x1AE were incorrectly marked raw by the previous EPICA tool preset. Their callers pass them to compressed loader 0x800148FC. Manual game-LZSS decode validates all five: output word0=3, pQES at +0x0C, pBAV at 4*dword[+4], output size 4*dword[+8], and full compressed input consumed.
- The validated pQES/pBAV set now covers 14 unique containers 0x1A6..0x1C0 (even IDs). Across 200,300 bytes of initialized command intervals: 35 raw B-family candidates, all secondary selector 0x63; 21 carry argument 0x14, 14 carry 0x1E; no secondary selector 0x62 or 0x06 appears. This remains a raw-pattern census, not a full command interpreter.
- EPICA unpacker updated to version 1.0.2: 61 LZSS presets, 641 raw. Self-test passed; no-edit rebuild matched original EPICA SHA-256 cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e.
- Reproducible extended scanner: tools/japanese/scan_seq_selector_payloads.py.
- **Next:** emulate one direct-call sequence's command stream sequentially. Start with selector 0 / resource 0x1A6: initialized cursor 0x19; first raw candidate B9 63 14 at resource offset 0x2F; last candidate at 0x1C89. Prove every intervening cursor advance from 0x80043B04 through 0x80043D94 / 0x80046684 and handler calls before describing either as executed.


### Verified Git checkpoint — expanded selector-family LZSS correction — 2026-12-10

- The next commit records the 14-resource census, updates the scanner, replaces the EPICA unpacker package with v1.0.2, and updates the three research documents.
- After verification, the next concrete action is sequential parser emulation in resource 0x1A6, from cursor 0x19 to first candidate 0x2F, then to the second candidate 0x1C89.


### Verified Git checkpoint — expanded selector-family LZSS correction — 2026-12-10

- Commit f5463bd8bae16fa2ddaf8f5b923c4f27a50a973a records the early five-resource decoder correction, 14-stream byte census, extended scanner, updated status/manifest, and EPICA tool v1.0.2.
- A fresh read of main confirmed that exact SHA. EPICA self-test: 61 LZSS resources; 416,520 stored -> 853,595 expanded bytes. Full 702-resource extraction: 61 LZSS / 641 raw. No-edit rebuild is byte-identical to original EPICA.BIN.
- **Next executable step:** sequentially emulate the selector-0 stream resource 0x1A6 from initialized cursor 0x19 to first raw c candidate B9 63 14 at 0x2F, then through the closing candidate at 0x1C89. Establish every command length and helper cursor move; do not treat byte patterns as executed until this is proven.


## 2026-12-10 corrected command cursor and first executed selector-c route

- Correction superseding the previous +0x18 initial-helper offset: initializer 0x80046BD4 reads pQES BE16 +0x14, BE24 +0x16, six descriptor bytes +0x19..+0x1E, then calls 0x80044144 at +0x1F. All 14 inspected streams have byte +0x11=0; their first command cursor is 0x20.
- Updated scanner tools/japanese/scan_seq_selector_payloads.py: INITIAL_DELTA=0x1F; validates the pQES branch byte and scans from 0x20. Recalculated scan length 200,204 bytes; raw candidate count remains 35, all secondary 0x63, no 0x62/0x06.
- Confirmed resource 0x1A6 sequential path: setup helper at 0x1F reads 01 -> 10; C-family commands at 0x20/23/26/29/2C consume C9 00 00, C0 02 00, C1 03 00, C2 01 00, C3 04 39. Handler 0x80046B64 processes them; last helper 39 returns 570, leaving cursor 0x2F.
- The timing wrapper may defer the next parser pass but does not change record+0; on the next eligible pass the parser reads B9 63 14 at 0x2F..0x31. Secondary selector 63 routes to 0x800456D4, argument 14; helper byte at 0x32 is 01, returns 10, and cursor is saved as 0x33.
- This proves the first raw selector-c candidate in resource 0x1A6 is an executed command, not a byte-pattern accident.
- Next: continue emulating resource 0x1A6 from cursor 0x33 to the closing candidate at 0x1C89, recording exact byte consumption, timing accumulation and direct handler calls.


## 2026-12-10 durable resume point — cached-B0 selector-0x06 route proven in resource 0x1A6

- The parser has executed B9 63 14 01 at offsets 0x2F..0x32; c/0x14 handler 0x800456D4 sets record+0x1C=1 and leaves cursor 0x33.
- At cursor 0x33, byte 06 is not a fresh high-nibble control. It has bit7 clear, so 0x80043D94 dispatches through cached mode record+0x16==0xB0 at 0x80043FB8 -> 0x8004405C -> slot4/0x80046684.
- 0x80046684 reads argument 7F at 0x34, routes selector06 to slot6 handler 0x80044DB4, and supplies the argument in a2.
- 0x80044DB4 sees +0x1C=1 and +0x15=0, stores +0x1D=0x7F, clears +0x1C, and sets +0x15=1. Its helper at 0x800451C8 consumes byte 01 at 0x35, returns 10, and cursor becomes 0x36.
- This proves the content exercises the previously inferred cross-handler field transition. It also explains why the earlier raw 0xB? 0x06 pattern scan missed this path; the selector06 is dispatched via cached-B0 mode rather than as an adjacent raw pair.
- Next: continue sequential emulation from cursor 0x36, byte 0x99, and trace mode changes/handlers through the closing raw candidate at 0x1C89. Do not claim later candidates execute until individually reached by the cursor model.


### Verified Git checkpoint — cached-B0 selector-0x06 execution — 2026-12-10

- Commit 2820c2c3b311f1258bf20ae0047ecc07ae282ee9 records the actual selector-0x06 execution in resource 0x1A6, the +0x1C/+0x1D/+0x15 field transition, scanner limitation, and exact next cursor.
- A fresh read of main confirmed that exact SHA.
- Next: continue sequential emulation at resource offset 0x36 (byte 0x99) through the 0x90 branch and subsequent handler calls, then test whether the closing selector-c candidate at 0x1C89 is actually reached.


### Verified Git checkpoint — cached-B0 selector-0x06 execution — 2026-12-10

- Commit 2820c2c3b311f1258bf20ae0047ecc07ae282ee9 records the actual selector-0x06 execution in resource 0x1A6, the +0x1C/+0x1D/+0x15 field transition, scanner limitation, and exact next cursor.
- A fresh read of main confirmed that exact SHA. A separate handoff checkpoint follows this note.
- Next: continue sequential emulation at resource offset 0x36 (byte 0x99), through the 0x90 mode path and following cached-mode commands, then test whether the closing selector-c candidate at 0x1C89 is actually reached.


## 2026-12-10 durable resume point — 0x1A6 cursor reaches closing B9 63 1E

- From cursor 0x36 with prior mode B0, the 0x99 command switches to mode90. The recovered grammar gives fresh 0x9? = control + two operand bytes + 7-bit helper, cached mode90 = current byte + helper.
- Bounded walk to 0x1C89 succeeds exactly: 2,716 commands (793 fresh90, 1,923 cached90), 233 multi-byte helpers. Last command 92 31 00 01 at 0x1C85 leaves cursor 0x1C89.
- B9 63 1E 00 at 0x1C89..0x1C8C is therefore reached and dispatches c/0x1E to 0x800456D4.
- c/0x1E checks +0x1D; when >=0x7F it resets +0x90 and restores input cursor from +8. Earlier slot6 set +0x1D=0x7F and +8=0x33, but side effects of all lower-level slot0 calls on these fields have not yet been exhaustively audited. Treat actual rewind as conditional until this is proven.
- Reproducer: tools/japanese/trace_seq_mode90.py.
- **Next:** audit 0x80046A84's lower-level call graph for writes to the subrecord flag/counter bytes; then emulate the first replay from 0x33, including the selector-0x06 alternate branch.



### Verified Git checkpoint — mode-0x90 cursor walk to closing selector-c — 2026-12-10

- Commit 49bc8ec882b17e78c43d0fa5ca5dd0361fbe044d records the bounded mode-0x90 cursor walk, reproducible walker, and reached closing B9 63 1E command.
- A fresh read of main confirmed that exact SHA.
- Next: inspect the transitive slot-0 leaf callees reached through 0x80046A84 for writes to the current subrecord's +0x1D/+0x1C/+0x15 fields. This is required before deciding whether the closing c/0x1E command takes its >=0x7F cursor-rewind branch. Then emulate the first replay from cursor 0x33.


## 2026-12-10 durable resume point — slot-0 call graph preserves SEQ loop fields; rewind is confirmed

- For the 2,716 mode-0x90 calls in resource 0x1A6, 0x80046A84 selects 0x8004A9E4 or 0x8004AF58; neither path writes the current subrecord's +0x15/+0x1C/+0x1D/+0x1E/+0x1F.
- Normal leaf 0x8004A9E4 uses its $s21 subrecord pointer for reads only (+0x17, +0x60); nested accessor 0x8004BB44 re-fetches a subrecord pointer but reads only +0x58/+0x5A; all stores go to audio scratch/global tables. Alternate leaf 0x8004AF58 does not reference the subrecord table and uses global audio helpers.
- The closing c/1E at 0x1C89 therefore sees +0x1D=0x7F and definitely rewinds cursor to saved +8=0x33.
- The first replay at 0x33 hits selector06 again. With +1E=0, branch 0x80044E78 skips; with +1F=0, branch 0x80044FE4 skips; common tail consumes helper 01 at 0x35 and returns cursor 0x36 without changing the loop fields.
- Confirmed bounded internal cycle: 0x33 -> 0x36 -> 0x1C89 -> 0x33. This is not a process-wide infinite-loop claim; external handlers or lifecycle events may set +1E/+1F to 2.
- Next: trace producers 0x8004584C and 0x800458BC for +0x1E/+0x1F, find their selector IDs and runtime callers, and search other loaded resources for those selector paths.


### Verified Git checkpoint — slot-0 side-effect audit and internal SEQ repeat cycle — 2026-12-10

- Commit 5934e4e87fd49bf3b596324478e364b266714e33 records the slot-0 call-graph audit, confirmed c/1E rewind to cursor 0x33, and first replay through the selector-06 alternate branch.
- Fresh read of main confirmed this exact commit SHA.
- Next: trace handlers 0x8004584C and 0x800458BC, which can set current subrecord +0x1E/+0x1F; map their secondary selector slots and actual callers/resources to determine whether either terminal value 2 is reachable in this stream or through an external state transition.

## 2026-12-10 durable resume point — exit-counter producers identified

- Secondary selector 0x64/handler 0x80045814 stores a2 at current subrecord +0x18 and increments +0x1E.
- Secondary selector 0x65/handler 0x80045884 stores a2 at +0x19 and increments +0x1E.
- Secondary selector 0x63 (c) with arguments other than 0x14/0x1E reaches 0x800457D0-0x800457F4, stores argument at +0x1B and increments +0x1F.
- These are the concrete producers for the +0x1E==2 and +0x1F==2 branch gates in 0x80044DB4. Initializer/reset paths also clear the counters.
- The traced 0x1A6 cycle contains no d/e or c/other producer commands, so its internal repeat remains active absent external updates.
- Next: scan all 14 pQES streams for these producer routes, including cached-B0 command forms, then sequentially emulate candidate paths.


### Verified Git checkpoint — selector d/e and c-other counter producers — 2026-12-10

- Commit 637faf5f073e46315668dc966560920c1e456da3 records the handler mapping and exact writes that increment subrecord +0x1E and +0x1F.
- Fresh read of main confirmed this exact SHA.
- Next: scan the 14 decoded pQES resources for selector 0x64/0x65 and selector 0x63 with other arguments. Include both fresh B-family and cached-B0 secondary dispatch. Report raw candidates separately from sequentially proven commands.

## 2026-12-10 durable resume point — exit-counter producers identified

- Secondary selector 0x64 / handler 0x80045814 stores a2 at current subrecord +0x18 and increments +0x1E.
- Secondary selector 0x65 / handler 0x80045884 stores a2 at +0x19 and increments +0x1E.
- Secondary selector 0x63 ('c') with arguments other than 0x14/0x1E stores at +0x1B and increments +0x1F.
- These are the concrete producers for the +0x1E==2 and +0x1F==2 branch gates in 0x80044DB4. The already-traced 0x1A6 cycle does not contain these producers.
- Next: scan all 14 pQES streams for d/e and c/other-argument routes, including cached-B0 forms; distinguish raw candidates from sequentially proven calls.

## 2026-12-10 durable resume point — exit-counter producers identified

- Secondary selector 0x64 / handler 0x80045814 stores a2 at current subrecord +0x18 and increments +0x1E.
- Secondary selector 0x65 / handler 0x80045884 stores a2 at +0x19 and increments +0x1E.
- Secondary selector 0x63 ('c') with arguments other than 0x14/0x1E stores at +0x1B and increments +0x1F.
- These are the concrete producers for the +0x1E==2 and +0x1F==2 branch gates in 0x80044DB4. The already-traced 0x1A6 cycle does not contain these producers.
- Next: scan all 14 pQES streams for d/e and c/other-argument routes, including cached-B0 forms; distinguish raw candidates from sequentially proven calls.


## 2026-12-10 durable resume point — 14-stream sequential counter-producer scan complete

- Reproducer: tools/japanese/scan_seq_counter_producers.py, importing the validated game-LZSS loader from scan_seq_selector_payloads.py.
- It follows actual fresh/cached parser modes from command cursor 0x20 and stops at the first c/0x1E or F0 '/' terminal per resource.
- Across 14 resources / 69,739 parser items: c/14=21, c/1E=9, cached-B0 selector06=14; d=0, e=0, c-other=0. No parser-reached d/e/c-other producer increments +0x1E/+0x1F in these first-pass streams.
- Corrected raw scan: of 35 raw B?63 pairs, only 30 are parser-dispatched c calls. Five false pairs are inside cached-90 helper varints: 1B2@647F, 1B4@4C03, 1B8@2F33, 1BA@42AC, 1BC@3A2B.
- Nine resources terminate at executed c/1E; five at executed F0 '/'. All 14 execute c/14 and cached-B0 selector06/argument7F before their terminal.
- Detailed offsets, per-resource counts and reproduction command: docs/SEQ_COUNTER_PRODUCER_SCAN.md. Result is bounded to selector resources 0x00..0x10 and does not exclude external state writes or other SEQ families.
- **Next:** inspect selector-table entries 0x11..0x1F from the actual EXE table; identify their base resource IDs and literal/dynamic call paths, then inspect each selected first resource for codec, pQES, pBAV and runtime loader before scanning it.


### Verified Git checkpoint — 14-stream sequential SEQ counter census — 2026-12-10

- Commit cbe144112bef02f7396d39955479b768bc87d3df records the parser-cursor walker, the 14-resource counter-producer report, the correction of five raw B?63 false positives, and updates to SEQ trace/status/handoff.
- Fresh reads confirmed main points to this exact SHA; the scanner and report paths are present on main.
- **Next executable action:** inspect the actual selector table at 0x8005AB28 for values 0x11..0x1F, map their base resource IDs, then trace which paths actually pass those first-triplet resources to the compressed loader before assuming they share pQES/LZSS layout.


## 2026-12-10 durable resume point — selector table 0x11..0x1F validated

- Full 32-entry halfword table at 0x8005AB28 documented in docs/SEQ_SELECTOR_TABLE_TAIL_2026-12-10.md.
- Base-EXE direct-JAL call sites to 0x800210C8: 0x800185B8 (dynamic row+8 selector), 0x8002A450 (literal 3), 0x8002ABBC (literal 0). The 55-row data source at 0x80057DAC/file 0x485AC contains only selectors 0x08..0x10. Do not state global unreachability; overlays/generated selector sources remain outside this particular static proof.
- 13 additional IDs 0x1C2..0x1DA decode with the game LZSS codec despite raw manifest labels and validate as pQES/pBAV. Sequential walk: 40,440 items; c/14=11, c/1E=5, cached-B0/06=11, d=e=c-other=0.
- Combined with the previous 14 structurally valid pQES/pBAV streams: 27 containers / 110,179 parser items; c/14=32, c/1E=14, cached-B0/06=25; no d/e/c-other producers. This is not a runtime-reachability claim for table-only selectors 0x11..0x1D.
- Selector 0x1E/0x1F bases 0x1DC/0x1DD are expanded LZSS, pQES at +0x0C but have no pBAV signature; declared VAB offsets 0x4324/0x4DF4 point to CRLF bytes. EXE separately fixed-loads them at 0x80018630 and 0x80018644 into $23+0x8C3B4 and $23+0x913B4. Semantic roles remain Open.
- Reproducer: tools/japanese/scan_seq_selector_table_tail.py. Full data: docs/SEQ_SELECTOR_TABLE_TAIL_2026-12-10.md.
- **Next:** trace consumers of $23+0x8C3B4 and $23+0x913B4, starting at call 0x800134F8 after the two fixed resource loads. Establish field layout/use through actual reads before naming either payload.


### Verified Git checkpoint — selector table tail / pQES resource validation — 2026-12-10

- Commit 40e52376e556adb68f306cab0df7db66df78adf7 records the complete 32-entry selector table, static caller domain, 13 additional LZSS pQES/pBAV resources, two pQES-only exceptions, updated research status/manifest/trace, and the reproducible table-tail scanner.
- Fresh reads confirmed main points to this exact SHA; the scanner and selector-tail report are present on main.
- **Next executable action:** trace consumers and later readers of fixed-load destinations $23+0x8C3B4 (resource 0x1DC) and $23+0x913B4 (resource 0x1DD), beginning with the call at 0x800134F8. Do not assign their semantic role until the dataflow supports it.


## 2026-12-10 durable resume point — fixed-loaded pQES-only streams 476/477 traced

- Corrected the stale next-action pointer: 0x800134F8 is allocator release/coalescing, not the consumer of resources 476/477.
- 0x80017D3C loads resource 476 into object+0x8C3B4 at 0x80018630 and 477 into object+0x913B4 at 0x80018644.
- Actual consumer 0x80017098 selects a buffer using current subrecord byte +0x1C8, computes buffer+4*dword[+0] (both word0=3 -> pQES +0x0C), and calls 0x80013CC8 with global signed VAB handle 0x8006659C and parameter/count 1. Returned handle is saved at object+0x13C8.
- Setup path 0x80017530 calls 0x80020C50 mode1; that path opens VAB resources 13/14 and writes its handle to 0x8006659C at 0x80020D08. A separate mode0 caller at 0x8002790C opens resources 420/421, so 0x8006659C is a mutable current handle.
- Resource 476: pQES-only, no pBAV, 17,192 bytes; 5,285 first-pass items; c/14 @0x1933, cached-B0 selector06/arg7F @0x1937, c/1E @0x431A; physical F0-/ at 0x431E.
- Resource 477: pQES-only, no pBAV, 19,960 bytes; 5,991 first-pass items; c/14 @0x1BD6, cached-B0 selector06/arg7F @0x1BDA, c/1E @0x4DED; physical F0-/ at 0x4DF1.
- The dword[+4] offsets point to CRLF CRLF, and are not used by 0x80017098. Do not call them VAB offsets.
- Reproducer: tools/japanese/trace_seq_fixed_resources.py. Detailed report: docs/SEQ_PQES_ONLY_FIXED_RESOURCES_476_477.md.
- **Next:** trace 0x80013DB4 and its callees for the sequence handles returned from 0x80013CC8. Preserve numeric arguments 0x28/0x26 until actual use gives them meaning.


### Verified Git checkpoint — fixed-loaded pQES-only resources 476/477 — 2026-12-10

- Commit efee7e04d7fd29cc24dc3bdaa3531897f8364de3 adds the detailed resource/consumer report, updates SEQ trace/status/handoff, and adds tools/japanese/trace_seq_fixed_resources.py.
- A fresh read of main confirmed that exact SHA. The repo file checks confirm the two-resource evidence, new tool path, and next-step entry.
- Local byte-level validation of decoded resources 476/477 reproduced the parser counts and secondary routes recorded in the report. The repository wrapper script is designed to reproduce the same check from the EPICA work directory and manifest.
- **Next:** trace 0x80013DB4 and its callees for sequence handles returned from 0x80013CC8. Keep arguments 0x28 and 0x26 numeric until instruction-level use establishes their meaning.


## 2026-12-10 durable resume point — 0x80013DB4 setup path resolved to bit-0x20 updater

- 0x80013DB4 has four direct JAL callers: 0x80017454, 0x80017468 (resource-476/477 setup; args 0x28 and 0x28/0x26), 0x80029EB8 and 0x8002A8B4 (separate callers; arg 0x14).
- It queries current subrecord zero's u16 +0x58/+0x5A through 0x8004812C → 0x8004C9F8, chooses their unsigned maximum, then calls 0x8004481C → 0x800446C4.
- 0x800446C4 re-reads/clamps against those fields and calls 0x80048384. The unguarded path writes selected value to +0x48/+0x4A, copies original a3 unchanged to +0x9C/+0xA0, and computes a ratio into +0x4C.
- 0x800446C4 sets record+0x98 bit0x20 and clears 0x10; tail 0x80048368 clears 0x80. Updater traversal 0x80043064 dispatches bit0x20 to 0x800435E4.
- 0x800435E4 decrements record+0xA0 on every invocation; uses +0x9C/+0xA0 and +0x4C/+0x48 for progression calculations. Thus 0x28/0x26 are unmodified updater/countdown parameters, but their unit/cadence is not named.
- +0x58/+0x5A are initialized to 0x7F by 0x80044354 and modified/clamped by 0x8004C474. Semantic names remain open.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md.
- **Next:** follow 0x800435E4 → 0x8004C474 and terminal state/flag changes after +0xA0 becomes negative; prove update cadence before assigning units to 0x28/0x26.


## 2026-12-10 durable resume point — bit-0x20 updater terminal paths closed

- 0x800435E4 decrements current subrecord +0xA0 once per handler dispatch. If the signed result is negative, it branches to 0x80043934, clears only +0x98 bit 0x20 and returns current +0x58/+0x5A via 0x8004C9F8.
- Two additional terminal routes exist: if +0x58 and +0x5A are both nonpositive after adding +0x4C, it zeros the pair via 0x8004C474 then clears bit0x20 at 0x800437D0–0x800437DC; if +0x4A takes its negative terminal, it also zeros both and clears bit0x20 at 0x800438CC–0x800438DC.
- Continuing path advances both +0x58/+0x5A by +0x4C and sends the pair to 0x8004C474. That setter stores/clamps the pair to <=0x7F and updates unnamed per-index arrays: halfwords at 0x8006B790+0x10*i and 0x8006B792+0x10*i; byte flags at 0x8006B770 + index. Active index mask 0x80062F58 and count byte 0x8006BA54 gate the loop; each active index passes through 0x8004CAEC.
- Update traversal 0x80043064 is called directly by wrappers 0x80013B3C and 0x80013F50. First checks halfword latch 0x80063ABC (calls 0x800345F0 if 1), then always updates and clears the latch; second calls 0x80044854 then updates. No direct base-EXE JAL callers to these wrappers were found; upstream/indirect scheduling remains open.
- Therefore 0x28/0x26 are proven countdown/update parameters with one decrement per invocation, but no real-time unit or call cadence has been proven.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md.
- **Next:** trace upstream registration/indirect invocations of 0x80013B3C/0x80013F50 and the descriptor/consumer chain behind global arrays 0x8006B770/0x8006B790.


### Verified Git checkpoint — bit-0x20 updater terminal paths — 2026-12-10

- Commit 551323dd53ee42e12b76be06801e90e676e914a4 records the 0x800435E4 underflow exit, the two boundary-exhaustion exits, 0x8004C474 clamping/fan-out, and the still-open scheduler cadence.
- A fresh read of main confirmed this exact SHA.
- **Next:** identify indirect/callback registration and upstream invocation of wrappers 0x80013B3C and 0x80013F50; in parallel, trace descriptor writers/readers for global tables 0x8006B770 and 0x8006B790 used by 0x8004C474/0x8004CAEC.



## 2026-12-10 durable resume point — registered SEQ updater callback and independent update route

- Corrected function ownership: 0x80013B3C is the update-traversal JAL inside callback function 0x80013B18; 0x80013F50 is the update-traversal JAL inside wrapper function 0x80013F40. Neither call-site PC is a function entry.
- Initialization paths at 0x80012B14 and 0x80012CAC call 0x80042C80(0) before invoking setup 0x80013B58. That stores zero to 0x80062F24; the following 0x80047E24(5) path therefore writes 50 to 0x80062F98.
- 0x80013B58 installs callback 0x80013B18 through 0x80047F74; the callback pointer is held at 0x80062FA0.
- From 0x80013C0C → 0x800476C4 → 0x80047494(1), the verified mode-50 path computes 0x204CC0 / 50 = 42336, writes it to slot index 2, field +0x08 (slot table base pointer at 0x80062FBC), writes 0x0258 to slot +0x04, and registers wrapper 0x80047750 through dynamic API-table thunk 0x80042160 with ID 6.
- 0x80042160 calls the function pointer at *(u32*)0x80062EA4 + 0x08; that concrete runtime API target and its clock basis are not statically available in this EXE.
- 0x80047750 alternates on global latch 0x80062FAC: one call sets it to 1; the next calls pointer 0x80062FA0 (0x80013B18) and clears the latch. Thus the installed callback is invoked on every other wrapper invocation. 0x80013B18 calls 0x80043064 once, optionally calling 0x800345F0 when latch 0x80063ABC==1.
- Independent direct route: function 0x80013F40 calls 0x80044854 then 0x80043064, with five direct callers at 0x80012C38, 0x80017784, 0x8002A394, 0x8002AB3C, 0x8002E35C.
- Therefore the bit-0x20 handler decrements +0xA0 once per handler dispatch, but aggregate cadence can be affected by both the alternating callback route and the independent direct route. Do not convert 42336, 600, 0x28 or 0x26 to a time unit.
- Full instruction-level evidence and remaining unknowns: docs/SEQ_HANDLE_CONFIG_13DB4.md.
- **Next:** trace the producer of runtime function table 0x80062EA4 and its +0x08 entry; follow all five 0x80013F40 callers outward; continue producers/consumers for 0x8006B770, 0x8006B790 and 0x8006B792.



## 2026-12-10 durable resume point — Timer 2 callback cadence established

- Correction to the previous “unknown runtime API target” note: [0x80062EA4] = 0x80062E84 and table[+0x08] = 0x8004256C.
- Function 0x8004256C registers callback pointers in 0x80061E20 + 4*ID. For ID 6 it calls 0x80042120 with timer index 2 and callback-null flag; 0x80042120 invokes BIOS C(0Ah), ChangeClearRCnt(2, flag). This configures kernel handling for Timer 2 IRQ, while actual counter registers are set elsewhere.
- [0x80062FBC] = 0x1F801100. Function 0x800477A4 uses index 2 / stride 0x10 and writes Timer 2 COUNT/MODE/TARGET at 0x1F801120 / 0x1F801124 / 0x1F801128.
- It writes TARGET=0xA560 (42336) and MODE=0x0258. Bits 3/4/6/9 mean reset at target, target IRQ, repeated IRQ, Timer 2 clock divide-by-8.
- Nominal PS1 clock 33.8688 MHz; Timer 2 /8 = 4.2336 MHz; TARGET 42336 gives nominal 100 Hz (10 ms).
- Callback wrapper 0x80047750 alternates. It calls registered pointer 0x80013B18 every second Timer 2 IRQ, nominally 50 Hz (20 ms). 0x80013B18 invokes 0x80043064 once.
- For the regular Timer 2 path only, +0xA0 decrements once per 20 ms; numeric 0x28 is 0.80 s and 0x26 is 0.76 s only if no extra dispatches occur.
- Independent 0x80013F40 route has five direct call sites: 0x80012C38 (initialization), 0x80017784 (object/sequence setup), 0x8002A394 (handler 0x8002A34C), 0x8002AB3C (handler 0x8002AB00), and 0x8002E35C (state-machine handler 0x8002E340). Each call performs an additional 0x80043064 traversal. The latter three outer trigger conditions/cadence remain open; do not merge them into the fixed 50 Hz rate.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §12.
- Existing aggregate progress values remain as documented: VAB/SEQ 70.8%, normalized aggregate 75.5%. No denominator change was made; this checkpoint closes the registered Timer 2 subtask but does not close the independent call-context work.
- **Next:** follow the three state/event owners outward (0x8002A34C, 0x8002AB00, 0x8002E340), identify any indirect registrations that invoke 0x8002AB00, and resume the descriptor/consumer chain for 0x8006B770 / 0x8006B790 / 0x8006B792.




## 2026-12-10 durable resume point — IRQ-to-Timer-2 callback path closed

- 0x800422C4 saves an exception-return context at 0x80061E54 and installs it through BIOS B(19h) HookEntryInt. The saved return path resumes at 0x8004232C after a completed exception and falls through to dispatcher 0x8004239C.
- 0x8004239C reads callback-active bits at 0x80061E4C, I_STAT pointer [0x80062EA8]=0x1F801070, and I_MASK pointer [0x80062EAC]=0x1F801074. It intersects enabled+pending IRQ bits with the active callback bitmap, clears the selected pending bit and JALRs the callback at 0x80061E20+4*IRQ index.
- 0x8004256C installs callback pointers at 0x80061E20+4*ID, sets the corresponding active bitmap and I_MASK bit, and for ID 6 calls BIOS C(0Ah) ChangeClearRCnt(2,0). Thus callback ID 6 is Timer 2 / IRQ bit 6.
- 0x800422C4 installs the post-exception hook; 0x8004239C dispatches the Timer 2 callback once for each enabled/pending Timer 2 IRQ. Mode-50 setup passes 0x80047750 as ID-6 callback.
- 0x80047750 calls stored callback 0x80013B18 every other IRQ; the latter calls 0x80043064 once. Timer 2 target 42336 under MODE 0x0258 (/8, target IRQ, repeat and reset-at-target) gives nominal 100 Hz IRQ / 50 Hz registered updater path.
- 0x28 and 0x26 therefore equal 40/38 dispatches, or nominal 0.80/0.76 seconds under the regular Timer 2 path only. Five direct calls to 0x80013F40 can consume extra dispatches; no universal wall-clock lifetime is claimed.
- Full machine-code evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §13. No resource 476/477 rescanning was performed.
- **Next:** follow outer state/event conditions for owners 0x8002A34C, 0x8002AB00 and 0x8002E340; then return to producers/consumers for 0x8006B770, 0x8006B790 and 0x8006B792.




## 2026-12-10 durable resume point — three independent updater routes bounded by state conditions

- The earlier shorthand 0x8002AB00 as a function entry is corrected: the actual routine begins at 0x8002AAFC; 0x8002AB00 is an interior instruction. Its direct caller is 0x8002A808 at 0x8002A8F0.
- The 0x8002AAFC branch requires object halfword +0x14==0 and +0x0A==1. Before that, owner 0x8002A808 decrements +0x0C; when it reaches zero, it sets +0x0A=1 and calls 0x80013DB4(handle at +0x10, parameter 0x14). The following eligible pass calls 0x8002AAFC, which invokes 0x80013F40 once at 0x8002AB3C.
- The route to 0x8002A34C is 0x800275A4 -> 0x80029BD8 -> 0x8002A34C -> 0x80013F40. The 0x800275A4 call site is a state-dispatch branch; values +0x08=0x2A/0x2E/0x32 adjust local arguments but are not claimed as the only possible inputs.
- The five direct 0x8002E098 callers are in 0x80028C94's table dispatch. Exact object+0x08 values and branch entries: 0x16 -> 0x80028E08; 0x17 -> 0x80028E30; 0x28 -> 0x80028E88; 0x2B -> 0x80028EBC; 0x33 -> 0x80028EE4.
- In the 0x8002E098 loop, 0x8002E340 runs only on the branch where object +0x0A==0 and +0x06==1. It calls 0x80013F40 once; the owner is a state-machine completion path, not a fixed-rate callback.
- Therefore the three previously unknown 0x80013F40 call sites are state/event-driven and can add SEQ traversals beyond the nominal 50 Hz Timer 2 route. Do not assign them fixed frequency or convert 0x28/0x26 into universal seconds.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §14. No resource 476/477 re-analysis.
- Existing progress stays VAB/SEQ 70.8%, normalized aggregate 75.5%; the denominator is unchanged.
- **Next:** trace upstream registration/invocation paths for 0x800275A4 and 0x80028C94; then producers/consumers for 0x8006B770, 0x8006B790 and 0x8006B792.




## 2026-12-10 durable resume point — indexed SEQ queue stride corrected

- Critical correction: flag array is dense. Flag address is 0x8006B770 + index (stride 1), not 0x8006B770 + 0x10*index. The old stride claim is replaced in the preceding handoff text.
- The two output halfwords remain in 16-byte payload rows: 0x8006B790 + 0x10*index and 0x8006B792 + 0x10*index. Other row halfwords at +0x04/+0x06/+0x08/+0x0A are read by the consumer.
- 0x8004C474 computes both addresses separately: scaled index for payload writes, unscaled index for flag read/OR 0x03/write. Independent helpers 0x80049610 and 0x80049720 confirm the same layout and validate index < 24.
- Main consumer 0x8004A204 scans 24 flag bytes from 0x8006B770 (stride 1) and 16-byte payload rows from 0x8006B790 (stride 0x10). It assembles a stack packet based on flag bits 0x01/0x04/0x08/0x10, calls 0x80050524 if action mask nonzero, then clears the selected flag byte.
- 0x80043064 normally invokes 0x8004A204 at 0x800430A8 before subrecord traversal; global reentry guard 0x8006A9BC bypasses the queue consumer when already set. 0x8004A9AC is the other direct caller of 0x8004A204.
- 0x80050524 reads the packet and writes indexed values through [0x800631E8]=0x1F801C00, the SPU voice-register base. Proven row mappings are VOLL/VOLR, PITCH and SSA; the 0x10 flag's packet offsets remain unresolved.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §15.
- Existing VAB/SEQ progress remains 70.8%, overall normalized aggregate 75.5%; no denominator change.
- **Next:** trace the structure and consumers behind [0x800631E8], then map all producers for row fields +0/+2/+4/+6/+8/+A and flag masks 1/4/8/10.




## 2026-12-10 durable resume point — indexed queue identified as SPU voice-register updates

- [0x800631E8] is initialized to 0x1F801C00, the PS1 SPU voice-register base. Function 0x80050524 uses index*0x10 from this pointer; the queue scans 24 indices, matching SPU voices 0..23.
- Pending byte flags are 0x8006B770 + index (stride 1); per-voice payload rows begin at 0x8006B790 + 0x10*index (stride 0x10).
- Flag 0x01 with row +0/+2 passes two values through packet action mask 0x03 to SPU voice offsets +0/+2: VOLL/VOLR.
- Flag 0x04 with row +4 passes action mask 0x10 to SPU voice offset +4: PITCH.
- Flag 0x08 with row +6 passes action mask 0x80 through 0x8004E3D4; the helper converts the game-side address and writes SPU voice offset +6: SSA.
- Flag 0x10 is resolved: LUI 0x6 produces action mask 0x00060000; row +8/+A go to packet +0x3A/+0x3C and 0x80050524 writes them to SPU ADSR1/ADSR2. See §19.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §§15–16. Hardware register map references are included there.
- Existing VAB/SEQ progress remains 70.8%, overall normalized aggregate 75.5%; no denominator change.

**Next:** trace VAB-derived source records behind 0x8006BA44/0x8006BA50 to identify the semantic origin of row +0x08/+0x0A.




## 2026-12-10 correction — SPU queue effective addresses

- Critical address correction: the SPU queue arrays are at 0x8006B770 and 0x8006B790, not 0x8007B770 / 0x8007B790. LUI 0x8007 plus signed displacements -0x4890/-0x4870/-0x486E resolves to 0x8006B770/0x8006B790/0x8006B792.
- Queue consumer 0x8004A204 initializes flag pointer 0x8006B770 and row pointers 0x8006B790 + offsets 0/+2/+4/+6/+8/+A. Flags stride 1; each of 24 payload rows strides 0x10. The row extent is 0x8006B790..0x8006B90F.
- SPU base pointer remains a separate location: [0x800631E8] = 0x1F801C00. The 0x10000 correction does not change the SPU hardware address.
- Additional VOLL/VOLR writers: 0x8004B4B4 at call sites 0x80048C74/0x80049120/0x8004AECC writes row +0/+2 and ORs flag 0x03; a second branch writes +0/+2/+4 and ORs 0x07.
- Additional PITCH writer: 0x8004C014 (called at 0x8004C288 from 0x8004C210, owner called at 0x80046654) writes row +4 and ORs flag 0x04.
- 0x80049A34 (callers 0x80048C5C, 0x80049108, 0x8004AEB0) writes within row +6/+8/+A using literal 2*descriptor_halfword offsets and sets masks 0x08 / 0x30. Descriptor scale is not yet renamed as a voice index.
- 0x80050524 maps mask 0x20000 / packet +0x3A to SPU ADSR1 (+0x08) and mask 0x40000 / packet +0x3C to ADSR2 (+0x0A). Queue flag 0x10 sets action mask 0x00060000, so the transfer is confirmed.
- Full corrected calculations and writer addresses: docs/SEQ_HANDLE_CONFIG_13DB4.md, §17.
- VAB/SEQ remains 70.8%, normalized aggregate 75.5%; denominator unchanged.
- **Next:** trace VAB-derived source records behind 0x8006BA44/0x8006BA50; BA72/BA74 voice-index arithmetic is already resolved.




## 2026-12-10 durable resume point — VAB row source and voice-index identity resolved

- Corrected §17.3 arithmetic: 0x8006BA72 is the resolved voice index; 0x8006BA74 = 8*BA72; row payload byte offset is 2*BA74 = 0x10*voice_index. The row +0x06 address is 0x8006B796 + 2*BA74. Pending flags use 0x8006B770 + BA72.
- 0x8006BA6E is set to constant 0x21, not an index. 0x8006BA70 is a VAB-derived u16 selector. The previous 0x8006B770 + BA6E flag expression was wrong and is corrected to BA72.
- 0x80020D38 callers 0x8001BE28 and 0x8001C140 pass a1/a2=-1. Its mode-0 fallback reads lookup bytes from 0x8006AAD0 + input index; the resolved second byte is passed as argument 7 to 0x80048974 and stored at BA72.
- 0x80048974 calls 0x8004D234 with the current VAB handle and selector. That helper validates the handle/selector and installs VAB-derived pointers at 0x8006BA44 and 0x8006BA50.
- 0x80049A34 writes row +0x06 from VAB-derived table [BA44] at offset +0x0C or +0x0E selected by BA70 parity; it ORs flag 0x08 at B770+BA72. Row +0x08/+0x0A come from [BA50] record offsets +0x10/+0x12 (the +0x0A result adds [0x8006B9F8]); it ORs flag 0x30 at B770+BA72.
- The +0x08/+0x0A row values are VAB-derived ADSR1/ADSR2 low-nibble inputs. The queue's LUI 0x6 sets 0x00060000 and passes them through packet +0x3A/+0x3C to the matching 0x20000/0x40000 consumer branches. Source-record semantics remain open.
- Full corrected source and address trace: docs/SEQ_HANDLE_CONFIG_13DB4.md, §18.
- Existing VAB/SEQ progress remains 70.8%, normalized aggregate 75.5%; denominator unchanged.
- **Next:** trace VAB record producers behind [0x8006BA44]/[0x8006BA50] and compare all direct 0x80050524 packet builders.




## 2026-12-10 correction — flag 0x10 queue action mask is 0x00060000; ADSR transfer closed

- At 0x8004A53C, LUI $3,0x6 yields 0x00060000 (not 0x6000). The queue ORs this into packet action mask, then copies row +0x08/+0x0A to packet +0x3A/+0x3C.
- 0x80050524 tests bit 0x20000, reads packet +0x3A, and writes the low nibble to SPU voice +0x08 (ADSR1). It tests bit 0x40000, reads +0x3C, and writes the low nibble to voice +0x0A (ADSR2).
- There are exactly three direct calls to 0x80050524: 0x8004855C, 0x8004A578 and 0x8004A90C. Both non-queue callers independently build action mask 0x00060093 and initialize packet +0x3A/+0x3C, confirming the same packet fields/action bits.
- The apparent +0x3A/+0x3C versus +0x34/+0x36 mismatch was caused by misreading the LUI immediate. The +0x34/+0x36 fields belong to separate 0x2000/0x4000 actions; the queue selects 0x20000/0x40000.
- Therefore row +0x08/+0x0A are confirmed VAB-derived ADSR1/ADSR2 low-nibble values, and their queue transfer succeeds at the static-code level. Their source VAB record halfwords +0x10/+0x12 still need semantic tracing.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §19. VAB/SEQ remains 70.8%, overall normalized aggregate 75.5%; denominator unchanged.
- **Next:** trace the VAB-derived source records behind pointers 0x8006BA44/0x8006BA50 and determine the source meaning of row +0x08/+0x0A.




## 2026-12-10 correction — SEQ queue re-entry guard effective address

- Verified from 0x80043068/0x8004306C: LUI 0x8007 followed by LW -0x5644 resolves to 0x8006A9BC.
- 0x800430A0/0x800430A4 writes 1 to that same address before calling 0x8004A204; exit 0x8004329C/0x800432A0 clears it.
- Therefore the guard is 0x8006A9BC, not 0x8007A9BC. This is separate from slot-base table 0x8006A9C8, queue flags 0x8006B770 and payload rows 0x8006B790.
- Full instruction-level evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §20.




## 2026-12-10 durable resume point — VAB ToneAttr source and ADSR2 addend mapped

- 0x8004D424 advances the VAB-backed pointer by 0x20 to Program Attributes, then by program_count*0x10 to Tone Attributes and stores the per-handle ToneAttr base in table 0x8006BA00+4*handle.
- 0x8004D234 copies that ToneAttr base to scratch pointer 0x8006BA50. It separately copies the Program Attribute base to 0x8006BA44.
- 0x80049A34 selects ToneAttrBase + ((s8[BA5F]*16 + s8[BA64])*0x20), reads +0x10 ADSR1 to row +0x08 and +0x12 ADSR2 to row +0x0A.
- Before storing row +0x0A it adds u16[0x8006B9F8]. Queue flag 0x10 and §19 transfer this to SPU ADSR2.
- 0x8006B9F8 is set to 0 by 0x8004A1E4 and to 2 by 0x8004A1F4. Init 0x8004A694 resets it to 0. Handler slot 10, function 0x80045494, selects 0 for argument a2<0x40 and 2 for a2>=0x40. Direct zero-setter calls also occur at 0x80045944 and 0x800479DC.
- This is a proven VAB ADSR1/ADSR2 source. The program-side byte BA5F still needs its exact semantic name; the meaning of handler-slot-10 a2 and the reason for addend 2 remain open.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §20. VAB/SEQ remains 70.8%, overall normalized aggregate 75.5%; denominator unchanged.
- **Next:** trace the origin of BA5F / ProgramAttr+0x08 and the command contexts that pass a2 to handler slot 10.




## 2026-12-10 durable resume point — ToneAttr VAG number identified; resource 13 VAB layout checked

- At 0x80048B28, 0x80048974 loads u16 ToneAttr+0x16; at 0x80048B30 it stores this to scratch 0x8006BA70. VAB layout names +0x16 vag, the referenced VAG number. 0x80049A34 later tests its parity and selects ProgramAttr +0x0C or +0x0E.
- Decoded resource 13 is a 0x3A20-byte v7 VAB header. Program count 24, tone count 40, VAG count 32; ProgramAttr base +0x20; fixed 128*16 ProgramAttr area ends at +0x820; ToneAttr is +0x820 with 24*16*0x20 bytes; VAG size table starts +0x3820 and occupies +0x200.
- Resource 14 body is 0x53460 bytes; together the pair totals 0x56D80, matching resource 13 header +0x0C.
- 0x8004D234 copies selected ProgramAttr byte +0x08 to BA5F. Sony/Psy-Q ProgAtr layout lists +0x08..+0x0F as system-reserved. All 24 active ProgramAttr records in this resource have FF at +0x08; later code sign-extends that byte as -1. Keep BA5F unnamed.
- The raw resource-13 .VH has 0xFFFF at ProgramAttr +0x0C/+0x0E, but VAB loader 0x8004D424 overwrites these reserved2 halves with computed SPU sample-start addresses. ToneAttr.vag selects the correct pair half; see §22.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §21. VAB/SEQ progress remains 70.8%, normalized aggregate 75.5%; no denominator change.
- **Next:** trace BA5F/reserved ProgramAttr+0x08 and the reason VAG parity selects +0x0C/+0x0E.




## 2026-12-10 durable resume point — VAB loader to SPU SSA mapping closed

- 0x8004D424 parses the VAB VAG-size table after ToneAttr; for version >=5 each u16 size is multiplied by 8. The converted sizes are summed and passed to 0x8004E6F4 to obtain the SPU body base in ordinary load mode.
- The loader then iterates VAG indices i=0..VAG_count-1, accumulates each converted VAG size, computes (SPU_body_base+cumulative_size)>>3, and stores that halfword in ProgramAttr row (i>>1) at +0x0C for even i or +0x0E for odd i.
- ToneAttr.vag at +0x16 is 1-based. Therefore ProgramAttr[(vag-1)>>1].(+0x0C if vag odd else +0x0E) is the runtime SPU sample-start address for that tone's VAG.
- This replaces the earlier runtime impression from raw .VH: ProgramAttr +0x0C/+0x0E are 0xFFFF in the original resource file but are overwritten by 0x8004D424 during VAB loading. They are runtime VAG-start address slots.
- 0x80049A34 reads that slot and publishes it to voice queue row +0x06 with pending bit 0x08. Queue consumer 0x8004A204 and 0x80050524 pass it through 0x8004E3D4 to SPU voice SSA +0x06. VAG->SSA is now a closed end-to-end chain.
- Resource 13 v7 VAG table is at +0x3820 and contains 32 sizes; total 40,258*8=322,064 bytes. Resource 14 body is 340,832 bytes. The loader's allocation sum is the VAG-size total; the remaining body bytes are not assigned a role here.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §22. Existing VAB/SEQ progress remains 70.8%, overall normalized aggregate 75.5%; no denominator change.
- **Next:** investigate ProgramAttr reserved1 byte +0x08 copied to BA5F and the indirect VAB attribute-access callers/arguments. Do not re-open the now-closed VAG-to-SSA mapping.



## 2026-12-10 durable resume point — ToneAttr ordinal and VAG outputs separated

- 0x8004A9E4 calls 0x8004CBA4 with A0=sp+0x90 (ordinal output list) and A1=sp+0x10 (VAG-number output list).
- 0x8004CBA4 iterates the signed count in BA58; candidate ToneAttr index = 16*s8[BA5F+i]+i; input key s8[BA5A+i] must fall inclusively between ToneAttr+0x06 and +0x07.
- Each match emits ToneAttr+0x16 to A1 and zero-based tone ordinal i to A0. 0x8004A9E4 stores A1 to BA70+0x13*i and A0 to BA64+0x13*i.
- **BA64 = selected ToneAttr zone ordinal i; BA70 = VAG number.** These fields are separate. BA64 is the low-order component of the ToneAttr flattened index in 0x80048974; BA70 feeds the independent VAG-to-SSA path.
- Section §23's 0x8004C014 reloads BA64 from cached 0x36-byte records (stride 54); the producer of those records is still open, so do not equate their whole layout with ToneAttr.
- Evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §24. VAB/SEQ 70.8%, normalized aggregate 75.5%; denominator unchanged.
- **Next:** trace ProgramAttr+0x08/BA5F and the cache-record producers; map five direct 0x80048974 callers. VAG-to-SSA §22 remains closed.


## 2026-12-10 correction — ToneAttr scan uses constant BA5F and BA5A

- At 0x8004CBA4, $8 points to BA5F and is not advanced; $10 points to BA58 and is not advanced. 0x8004CBD0 and 0x8004CBF4 therefore reuse fixed bytes s8[BA5F] and s8[BA5A] on every loop iteration.
- Candidate ToneAttr index = **16*s8[BA5F] + i**; i is the zero-based ordinal. Input key = s8[BA5A]. The earlier BA5F+i and BA5A+i formulation is wrong and superseded.
- ToneAttr+0x06/+0x07 are inclusive key limits in this comparison. On match, A1 receives ToneAttr+0x16 (VAG number) and A0 receives ordinal i.
- 0x8004A9E4 stores the A1 value in BA70+0x13*i and A0 in BA64+0x13*i; therefore BA70=VAG number, BA64=ToneAttr ordinal.
- Corrected technical proof: docs/SEQ_HANDLE_CONFIG_13DB4.md, §24. Progress remains 70.8% / 75.5%.
- **Next:** prove ProgramAttr+0x08/BA5F's role and trace the 0x36-byte cache-row producer; then finish caller arguments for 0x80048974.


## 2026-12-10 durable resume point — five VAB attribute-access calls mapped

- All five direct JALs to 0x80048974 are mapped in §25: 0x80020DB8, 0x80020E4C, 0x80020EFC, 0x80020F30, 0x800212B8.
- 0x80048974 consumes A0=VAB handle index, A1=ProgramAttr ordinal, A2=ToneAttr ordinal (stored BA64), A3=input key (stored BA5A); fifth stack arg is zero at every site; args6/7 feed further scalar calculations.
- The callsite-specific lookup arrays and mode branches are documented in §25. 0x80020D38 callers 0x8001BE28/0x8001C140 both supply -1/-1 scalar overrides; 0x8002124C has numerous callers using a default value from 0x8006AB88 when its input is -1.
- No direct incoming call or literal pointer to wrapper 0x80020E78 was found; keep its dispatcher unresolved.
- Progress remains 70.8% VAB/SEQ and 75.5% normalized aggregate.
- **Next:** identify lookup-table initializers and writer of 0x8006B260's 0x36-byte cache records; then test semantics of signed ProgramAttr+0x08 group offset. Do not reopen closed VAG-to-SSA.


## 2026-12-10 durable resume point — 0x36-byte cache row producer found

- 0x8004A9E4 builds runtime rows at 0x8006B260 with stride 0x36. 0x800497A4 returns the row index, saved in the temporary descriptor at +2.
- The temporary descriptor holds selected ToneAttr ordinal at -0x0C (BA64+0x13*i), while the VAG number is at +0 (BA70+0x13*i).
- 0x8004AE00 reads the saved ordinal and 0x8004AE2C writes it as a halfword to row+0x16. 0x8004C014 later reads that byte back to BA64 after matching fields +0x10/+0x18/+0x14.
- Therefore §23's BA64 cache source is resolved: cache-row+0x16 is the zero-based ToneAttr ordinal; BA70 remains the distinct VAG number. Do not label the complete 0x36-byte structure beyond evidence.
- Evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §26. VAB/SEQ remains 70.8%, overall 75.5%.
- **Next:** trace runtime lookup-table data initializers and validate ProgramAttr+0x08 / BA5F's signed group-offset range. §§21–22 remain closed.


## 2026-12-10 durable resume point — lookup bases mapped inside runtime clear interval

- 0x80044904 clears [0x8006AA48,0x8006B248), exactly 32 rows of 0x40 bytes (16 zeroed dwords per row).
- Attribute lookup bases are inside this interval: AA5C=row0+14, AA8C=row1+04, AAD0=row2+08, AAF4=row2+2C, AB18=row3+10, AB68=row4+00, AB7C=row4+14, AB88=row5+00.
- 0x80045640 uses the same base as a callback dispatch table [base+0x40*A0+4*A1] after subrecord mode byte +0x1B==0x28.
- The attribute lookup views are mutable runtime memory, zeroed at init. Their post-init producer is still open; do not automatically label them callback pointers.
- Evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §27. Current progress remains 70.8% / 75.5%.
- **Next:** trace post-init writer or bulk-copy source for [0x8006AA48,0x8006B248), then validate ProgramAttr+0x08/BA5F range. Keep VAG-to-SSA closed.


## 2026-12-10 durable resume point — ProgramAttr dense ordinal and physical slot separated

- 0x8004D424 sets ProgramAttr capacity 64 or 128 (standard VAB magic + version>=5 =>128), validates nPrograms, then scans the physical slot array in 16-byte steps.
- For each nonempty slot (ProgramAttr+0 != 0), the delay slot at 0x8004D600 writes the current dense ordinal to dword +0x08; 0x8004D604 increments it. Empty physical slots are skipped.
- 0x8004D234 A1 is the physical ProgramAttr slot index, not the dense ordinal. It selects ProgramAttrBase+0x10*A1, loads dword+0x08 and copies the low byte to BA5F.
- BA5F = dense active-ProgramAttr ordinal. BA64 = zero-based ToneAttr zone ordinal. BA70 = VAG number. ToneAttr flattened index = 16*BA5F+BA64.
- Raw EPICA VABs 11/13/420 all version 7: nPrograms vs nonempty-slot counts 5/5, 24/24, 26/26. Resource420 holes demonstrate compaction: slot8→ordinal7, slot13→11, slot27→25. All active raw +0x08 dwords start FFFFFFFF and are rewritten on load.
- §25 argument mapping is corrected: A0 VAB handle; A1 physical ProgramAttr slot; A2 ToneAttr ordinal; A3 input key; stack arg5=0. See §28 for instruction and data evidence.
- **Next:** trace population of the lookup area [0x8006AA48,0x8006B248), distinguishing callback-table entries from attribute lookup fields. VAG-to-SSA §§21–22 remain closed.


## 2026-12-10 durable resume point — selector array signed addresses corrected

- Wrapper LUI 0x8006 + ADDIU immediate must sign-extend. All five 0x80048974 callsite wrappers read static EXE bytes at 0x8005AA5C, AA8C, AAD0, AAF4, AB18, AB68, AB7C and AB88, not 0x8006AAxx. Exact file offsets and all pair/key/fallback values are in docs/SEQ_HANDLE_CONFIG_13DB4.md §27.
- The actual runtime callback table at 0x8006AA48 is distinct: initialized/cleared by 0x80044904 and read as [base+0x40*A0+4*A1] callback pointers by 0x80045640.
- The prior task to locate repopulation of 0x8006AA48 wrapper lookup fields is withdrawn; those arrays are not there.
- Corrected 0x8004D5FC delay-slot interpretation: SW 0x8004D600 executes for every physical ProgramAttr slot; ordinal counter increments only when ProgramAttr+0 is nonzero. Empty slots receive the current count as an unused +8 value; active slots get compact ordinals.
- Technical source §§27–28. Progress remains 70.8% / 75.5%.
- **Next:** compare the static pair families with the three VAB records and determine which VAB handle/mode each wrapper uses. Keep VAG-to-SSA closed.


## 2026-12-10 durable resume point — selector arrays mapped to actual VAB resources

- 0x80020C50 uses mode0 -> header/body 420/421 and mode1 -> 13/14; stores returned handle at 0x8006659C and mode at 0x8006659E. Callers 0x8002790C(mode0) and 0x8001759C(mode1) confirm.
- Startup 0x80016E6C loads header/body 11/12, opens via 0x80013C58, stores handle at 0x800665B0. Single writer 0x80017038; sole reader 0x800212A8.
- Pair table mapping: 0x8005AA5C -> 420/421; 0x8005AA8C -> 13/14; 0x8005AB18 -> 420/421; 0x8005AB68 -> 11/12.
- ProgramAttr physical slot is compacted through loader-written +0x08; ToneAttr index = 16*denseProgramOrdinal + localToneOrdinal. ToneAttr area starts at VAB offset 0x820 and reserved length is nPrograms*0x200. VAG-size table starts at 0x1220/0x3820/0x3C20 for VAB resources 11/13/420.
- Resource13 table selector28 is pair (11,1), despite ProgramAttr slot11 declaring one tone; reserved record177 has key bounds 0/0 and VAG ref0. Zero VAG ref skips VAG allocation, so it is dummy/silent or unreachable; exact intent/reachability open.
- Resource420 and resource11 pair families validate against populated ToneAttr rows; selector arrays are recorded in §27 and validated in §29.
- Evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md §29. Progress 70.8% / 75.5%.
- **Next:** trace the source of selector values at both callers of 0x80020D38 and the unknown dispatcher into 0x80020E78. Specifically establish whether selector28 can occur. Keep VAG-to-SSA closed.


## 2026-12-10 durable resume point — overlay sound-wrapper callers found

- Base and overlays now have 20 direct JAL sites to 0x80020D38; resource0 contributes 0x80079ECC/0x8008836C, resource1 contributes 13 sites (listed in §30), resource3 contributes 0x80075B0C/0x8007B978/0x8008007C; resource2 none.
- 0x80020E78 has two direct overlay JALs: resource0 0x800883E4 and resource3 0x80075B20. It is therefore not a dead/unreferenced routine.
- Resource0 0x883E4 reads selector/parameters from object [0x8008FC8C] + cursor [object+0x8000+0x6B52] + offsets EB65/EB67/EB68, uses EB69 as result-pointer-table index, then advances cursor by six. 0x8836C uses same event tuple and 20D38, cursor +=5.
- Resource3 0x75B20 follows signed [SP+0x9C] >= 0x18; A0 becomes input-0x18, A1/A2=0x7F. Wrapper range demands original input 0x18..0x1E. The containing function zero-initializes SP+0x9C at 0x75690; later writes/reachability are open.
- Evidence: technical doc §30. VAG-to-SSA and BA5F/64/70 mappings remain closed.
- **Next:** find writer/source of resource0 cursor records and SP+0x9C; complete caller A0 census in resource1/3; determine if DSE mode1 selector28 is reachable. Do not reopen closed VAG-to-SSA.


## 2026-12-10 durable resume point — overlay calls to 0x80020E78

- Direct overlay callers: resource0 raw+0x1C62C/runtime 0x800883E4; resource3 raw+0x09D68/runtime 0x80075B20.
- Resource3 path branches on SP+0x9C. The function 0x8007557C initializes it to zero and has no subsequent store; its >=24 route to E78 is unreachable for this caller.
- Resource0 function 0x80088398 calls E78 with three bytes from a dynamic buffer: selector=P+C+0xEB65, A1=P+C+0xEB67, A2=P+C+0xEB68; P from global 0x8008FC8C; cursor C at P+0xEB52. It stores V0 into table P+0x18B6C indexed by P+C+0xEB69, then cursor +=6. Global pointer writer 0x8008943C. Runtime entry/value not proven.
- E78 only works in VAB mode0, selector0..6, using AB18 seven-pair table, handle 0x8006659C, key 0x3C.
- Two base-exe D38 callers always send selector29 from profile/template computation; mode1 selects VAB13 pair(3,1), populated ToneAttr record49. This does not settle selector28 globally because overlay D38 callers (especially resource1's 13 direct sites) remain open.
- See docs/SEQ_HANDLE_CONFIG_13DB4.md §30. Progress 70.8% / 75.5%.
- **Next:** trace resource0 pointer/buffer lifecycle and resource1 selector callsites. VAG-to-SSA and BA5F/BA64/BA70 remain closed.


## 2026-12-10 durable resume point — resource-0 event cursor producer closed

- Resource-0 object G=[0x8008FC8C] is allocated as 0x18BBC bytes by 0x800811E8 and zeroed before initialization.
- Constructor A0 selector reaches 0x8008173C at 0x800812DC. It looks up signed BE16 resource ID in 0x8008EF64+2*selector and signed codec flag in 0x8008F064+selector; zero loads raw via 0x8001479C, nonzero compressed via 0x800148FC. Selector -1 uses static built-in descriptor 0x8007C8F8.
- 0x80081854 copies first three resource partitions to G+0xEB64, G+0xF764 and G+0x1BC. The nested descriptor is separate and writes to H=[0x8008FC78] at +0xD9D4/+0xC8.
- Cursor halfword is G+0xEB52. 0x80088398 reads G+0xEB64+cursor+1/+3/+4 as E78 args; reads +5 as pointer table index G+0x18B6C; stores returned value and advances +6. Adjacent D38 cursor reader advances +5.
- Static table examples: selector0→RID0x1E2/compressed; selector1→0x1E1/compressed; selector2→0x1E4/compressed; selector3→0x1E3/compressed; selector4→0x1E6/raw; selector5→0x1E5/compressed. Exact source VMA/file offsets in §31.
- Producer route is closed through the payload partition; runtime selector and tuple field semantics remain open.
- Evidence: technical doc §31. Progress remains 70.8% VAB/SEQ, 75.5% normalized aggregate.
- **Next:** find direct/indirect constructors/caller selector values, parse resource first partitions and map event bytes, and continue resource1 D38 selectors/mode. Resource3 >=0x18 E78 branch is locally unreachable; VAG-to-SSA remains closed.


## 2026-12-10 durable resume point — resource-1 stack-template selector path bounded

- In resource-1 function 0x8009467C, selector $23 = u8[SP+0x28+s8[0x80058D58+16*rowIndex+9]].
- Row index is read from the selected object/subrecord +0x05. The 24 static table row+9 displacements are: 00 02 00 00 00 00 00 05 00 01 05 05 02 00 00 00 00 01 00 00 00 00 00 03.
- The third stack template is copied from resource1 VA 0x8007C548 / ELF offset0x11790; bytes SP+0x28..+0x2D = 00 00 00 00 27 BD. So all in-range row indexes produce A0 selector0 or 0xBD, never 28.
- D38 calls at resource1 0x80094824 and 0x80094B3C reuse the same $23; A1/A2=-1. 0xBD is rejected by wrapper bounds; selector0 is valid.
- This excludes selector28 only for these two sites in 0x8009467C. Remaining resource1 D38 selectors/global selector28 remain open.
- Evidence: technical doc §32. Progress remains 70.8% / 75.5%.
- **Next:** establish rowIndex producer/range, trace the remaining 11 resource1 callsites, and parse resource0 cursor partitions. VAG-to-SSA stays closed.


## 2026-12-10 durable resume point — second resource-1 dynamic selector bounded

- 0x8006F13C maps A3 row index (guarded by signed $6<44) through 44 five-byte rows at 0x8009742C; non-sentinel row+1→object+0x23A, signed row+3→+0x23C, signed row+2→+0x23E.
- When +0x23C counts down to zero, 0x80070DE8 calls D38 at 0x800712B8 using A0=+0x23A and A1=A2=+0x23E.
- Exhaustive row+1 values: FF,01,00,FF,FF,05,00,FF,FF,09,02,FF,FF,0D,00,FF,FF,0F,00,FF,FF,13,00,FF,FF,17,00,FF,FF,1B,00,FF,FF,1F,00,FF,FF,23,00,FF,FF,27,00,FF. No selector28 occurs in rows 0..43; row lower bound still to validate.
- The separate 0x708E0 call gets A0 from object+0x14B5; only writer 0x70374 stores u8[$18-1], with +0x14B6 countdown from u8[$18]+1 at 0x70388. Need find the source of this three-byte command cursor stream.
- Evidence §33. **Next:** trace $18 input buffer and decode stream bytes at the cursor boundary; this remains the key open resource1 selector28 path. VAG-to-SSA stays closed.


## 2026-12-10 durable audit — nothing lost; font source/target geometry separated

- Repository state checked at pre-audit HEAD `3bc6419b9a7b`: only branch `main`; no PRs. Latest saved binary analysis includes §33 for `0x8006F13C` and the 44×5 selector table. The `0x8006F53C` resource-1 command interpreter's earlier slot/table/record layout is saved in RESEARCH_STATUS and this HANDOFF; its separate `+0x14B5` stream source remains open in the current pushed state.
- Keep the two structures distinct until linked by dataflow: the earlier command-table record layout (32-byte records, opcode +26 / operand +27) and the DSE byte copied from `u8[$18-1]` into object `+0x14B5`.
- Font source: use only `CP932_Russian_Font_Photoshop_Pack_FULLGRID_WIDE15.zip`. Wide source cell is **16×15**, row pitch 16; narrow is 8×16, pitch 16. The later `WIDE15_PITCH15` archive contains inconsistent row-pitch metadata and shifted later wide crops.
- Source splitter `tools/font/split_glyph_tables.py` remains untouched; it currently specifies wide `yp=15` and must not be rerun to regenerate the approved crop pack.
- Target is not 16×15: ID5 stores 12×13 one-bit glyphs. The Photoshop importer uses the 176×120 24-bit BMP montage, 11×6, with 12×13 glyph pixels at `x=16*c+2,y=20*r+2`; threshold >=128; packs 13 LE16 row words = 26 bytes. It does not resize source crops.
- The 16×15 references must be adapted/redrawn to 12×13 before placing in the montage. Existing CSV maps Russian letters to CP932 lookup indices/new glyph IDs, but does not map source crop filenames to letters. Source crop files remain unchanged.
- Detail: `docs/RUSSIAN_FONT_SUPPORT.md` §15 and `docs/PHOTOSHOP_CROP_GEOMETRY_CORRECTION.md`.
- **Next:** decode the remaining resource-1 three-byte stream for selector byte +0x14B5; prepare a separate target-cell adapter once the 66 source-cell-to-letter assignments are known. Do not alter source slicing.


## 2026-12-10 synthetic ID5 importer round-trip verified on original EPICA

- Original `EPICA.BIN` hash matched the importer. A synthetic 176×120 BMP with 66 nonblank 12×13 cells was accepted by the archived importer.
- ID5 size changed `0xE6B4 → 0xED68`; output EPICA kept size 46,120,960 bytes.
- Repacked container unpacked successfully. Every expanded resource matched its patched work directory; only resource ID5 differs from the original. Re-unpacked ID5 equals patched ID5 byte-for-byte.
- Test output SHA-256: `a48a1a2d028cf3aee960cbca905e7570e975b6d18882c640d1df0f7fc3fa01c4`.
- This closes the importer/EPICA repack path structurally. It does not complete real Russian glyph art or the 16×15-to-12×13 adaptation.
- Source splitter remains untouched. Canonical crop package and target dimensions are recorded in `docs/RUSSIAN_FONT_SUPPORT.md` §15.
- **Next:** create an independent target-cell adapter once each Russian letter has a confirmed source crop; keep source 16×15 PNGs unchanged.


## 2026-12-10 correction — English Latin advances versus planned Cyrillic font

- Disassembled the original `SLPS_014.65` and extracted original ID5 from `Epica Stella (Japan).zip`. The English ASCII path is not a fixed 12-pixel path: parser `0x8001F1CC` remaps one-byte Latin through the in-EXE pair table at VA `0x8005A8C8`.
- Effective address correction: the instruction pair `LUI $3,0x8006; ADDIU $3,$3,-0x5737` computes odd base `0x8005A8C9`, not `0x8006A8C9`. The pair reader uses bytes at `base-1` and `base`; the previous 0x8006A8xx address and alleged overlap with 0x8006A928 callback storage were wrong.
- ASCII `i` (0x69) maps at index 65 to CP932 `82 89`; the actual EXE pair bytes are at file offset `0x4B14A). CP932 `82 89` resolves to ID5 lookup index 260, glyph ID 93, and width byte 4 at resource offset `0xCE68`. Thus English lowercase `i` advances 4 px. Other direct ID5 checks: `I`=8, `A`=10, `a`=8, `m`=12.
- ID5 has a 280-byte advance table at `0xCD64–0xCE7B`, addressed by the ID5 header word `+0x08`. The renderer reads it for lookup indices below 280. Russian CP932 indices 564–644 currently take fixed advance 12. The bitmap-only RU patch would therefore make Cyrillic wider than the original proportional Latin; do not call the current 12-px behavior equivalent to English typography.
- Proposed, not implemented: extend the advance table to 752 bytes, preserving current bytes 0–279 and filling indices 280–751 with 12 except per-letter Cyrillic metrics at 564–644. Change the immediate at EXE VA `0x8001F02C` from `0x0118` to `0x02F0` (little-endian bytes `18 01 62 29` → `F0 02 62 29`). Then the existing upper-bound test at `0x8001F024` limits metric reads to indices below 752 while preserving the previous 12-px default for other indices.
- Proposed resulting ID5 layout after the existing 66-glyph insertion plus metric extension: width table starts `0xD418`, secondary map `0xD708`, secondary bitmap `0xDB08`, expanded end `0xEF40`; still below the `0xF000` allocation by `0xC0` bytes. Header words +0x0C/+0x10/+0x14 must be updated accordingly; +0x08 remains `0xD418`.
- **Not done:** no EXE/resource patch for proportional Cyrillic has been applied; the 66 real glyph designs and per-letter advance values remain open. The previous synthetic importer test covered bitmap insertion only. Full formulas, byte evidence and guardrails are in `docs/RUSSIAN_FONT_SUPPORT.md` §17.
- **Next:** choose/derive RU advances from reviewed 12×13 artwork, extend the importer and guarded ID5 patcher, then test mixed English/Russian strings in an emulator. Keep the approved source-crop archive and source splitter unchanged.


## 2026-12-10 durable resume point — proportional Cyrillic metric-table dry run passed

- Follow-up to the Latin advance audit: ASCII `i` maps through the original in-EXE remap table to CP932 `82 89`, ID5 lookup index 260 / glyph ID 93, advance 4 px. The actual pair bytes are at EXE file offset `0x4B14A`; the correct table VA is `0x8005A8C8`, not `0x8006A8C8`.
- Original Latin metrics are in the 280-byte ID5 table at `0xCD64–0xCE7B`. Cyrillic CP932 indices 564–644 still use fixed advance 12 in the unpatched EXE, so bitmap-only insertion would not match English proportional spacing.
- Ran a synthetic resource-layout dry run: 66 nonblank test glyphs, 752-entry metric table, existing first 280 width bytes preserved, unmodified indices 280–751 defaulted to 12, temporary width values placed in the 66 Cyrillic slots. The relocated secondary section remained byte-identical.
- New ID5 header `(0x18,0x3818,0xD418,0xD708,0xDB08,0xEF40)`; size `0xEF40`, leaving `0xC0` bytes under the existing `0xF000` allocation.
- Verified the EXE patch site: VA `0x8001F02C` / file offset `0xF82C`, original bytes `18 01 62 29`, proposed bytes `F0 02 62 29`. Only a separate local test copy was patched; original executable untouched.
- Repacked and unpacked the original EPICA. All 702 resources validated, only ID5 changed, ID5 re-unpacked byte-identically, outer EPICA remained 46,120,960 bytes. Test output SHA `97eb0e054f39529f9f31bb252aff543598d219c5e86cdac59e194987c9826eee`; ID5 SHA `401eadde37da32d68ca65ed431744473a2f6c2ebc9fbd2bfdf70fcbb38fd04bb`.
- **Not done:** final 66 glyph images, actual Russian advance values, production importer/patcher changes, emulator test. Temporary advance values are test data only. Full proof and addresses: `docs/RUSSIAN_FONT_SUPPORT.md` §17–17.1.
- **Next:** finish reviewed 12×13 Russian artwork and select per-letter advances; then update the importer to write the metric table and apply the guarded one-instruction EXE patch in a separate output build.

## 2026-12-10 durable resume point — proportional Cyrillic renderer width path implemented

- User clarified the division of work: user handles identifying/placing/redrawing the 66 glyphs; assistant task is the renderer's advance mechanism. Do not restart source crop recognition or ask the user to map glyph crops.
- Read current main at a2b9b9a7ef3bbdabe0eb076b4dcc1f7ff89967eb; after this checkpoint, the proportional patcher and documentation commits below are on main.
- Added tools/font/apply_ru_font.py. It patches ID5 with 66 glyph records + a 752-byte advance table and patches SLPS_014.65 at file offset 0xF82C / VA 0x8001F02C. Existing upper threshold at 0xF824 already checks 752; the lower threshold immediate changes 280 → 752.
- New ID5 header: (0x18, 0x3818, 0xD418, 0xD708, 0xDB08, 0xEF40). First 280 English metric bytes remain unchanged; indices 280–751 default to 12; Russian indices 564–596 and 612–644 are populated from tools/font/RU_CP932_66_metrics.csv. The secondary section remains byte-identical.
- Width semantics: advance_px is pen movement to the next glyph origin, not ink bounding-box width. Draw bitmap remains 12×13. The tool requires explicit values 1–12 for all 66 characters and refuses blanks.
- Added tools/font/RU_CP932_66_metrics.csv (blank template) and tools/font/README_PROPORTIONAL_RU.md. Existing RU_CP932_66_insert_map.csv is reused.
- End-to-end synthetic structural run passed against the supplied original EPICA.BIN / SLPS_014.65. 66 synthetic glyphs and temporary test values used; output ID5 0xEF40; EXE only two bytes changed at 0xF82C; original 280 metrics and secondary ID5 data byte-identical; 0xF000 allocation has 0xC0 bytes spare.
- EPICA pack/unpack succeeded; all 702 active expanded resources plus resource-10's one-byte tail were compared against the patched work directory; ID5 round-tripped byte-identically; outer EPICA remained 46,120,960 bytes. Test hashes are recorded in docs/RUSSIAN_FONT_SUPPORT.md §17.2 and docs/RESEARCH_STATUS.md.
- Not done: final Russian BMP artwork, final 66 advance values, emulator/runtime test. Synthetic values are only fixtures and must not be used as approved widths.
- Next: use the user's completed 176×120 target BMP and chosen values in RU_CP932_66_metrics.csv; run apply_ru_font.py to produce a separate EPICA/EXE pair; then test strings with narrow/wide letters, mixed Latin/Cyrillic, and wrapping. Leave crop splitter and source-image geometry untouched.

- Wrap-guard invariant: line layout still checks a full 12-pixel draw quad after applying the per-letter pen advance. Keep that 12px check; only the pen increment is proportional.


## 2026-12-10 durable resume point — proportional Cyrillic patcher ready for final artwork and metrics

- User handles recognition/placement/redrawing of the 66 letters. Assistant scope for this task is the renderer's horizontal advance mechanism. Do not restart crop-to-letter analysis or ask the user to assign source crop filenames.
- The original 12×13 bitmap/draw cell is unchanged. The renderer moves the pen by the ID5 advance byte before the next glyph. For an 8-pixel visible drawing at x=0 plus one empty pixel at the right, set advance_px=9. Left bearing must also be counted: advance = left bearing + visible ink width + right bearing.
- Current patcher: tools/font/apply_ru_font.py. It extends ID5 with 66 glyphs and a 752-byte advance table, changes only the threshold instruction at EXE file offset 0xF82C / VA 0x8001F02C, and rebuilds separate EPICA/EXE outputs.
- The metric is a positive unsigned byte, 1..255; common font widths should generally stay near the original Latin values (4..12). Values greater than 12 are valid where additional side bearing is needed. The draw quad and wrap guard still use 12 pixels.
- Hardened input validation checks all 702 original EPICA resource payloads and sidecar tails, original directory prefix, CP932 bytes/indexes, the 66 target sheet positions, BMP bounds and output path separation. Post-pack validation checks the new prefix against the built container, all 702 resource round-trips and the resource-10 tail.
- Synthetic integration rerun passed: ID5 0xEF40 / SHA d26a0ad719cc67ef74a1c80dc1764fa0b903b65aac418281cf0f731818b99a5c; EPICA SHA 4f52204553aa6315c41c8cfc8becefed104a9104e05fe93df03e0d55a2d86aed; patched EXE SHA be8f9f20a97c46b5d1a1e51481acfca334e893a6c565b43b8e9b73c51a55b330. Only expanded resource ID5 differs; 702/702 and resource-10 tail FF verified. EXE differs in exactly two bytes at F82C/F82D.
- Seven regression tests are committed at tools/font/tests/test_apply_ru_font.py. Workflow: .github/workflows/proportional-font-tests.yml. The first run passed; the follow-up run for the full unsigned-byte metric bound is expected from the latest tool/test commits. Check the latest workflow conclusion before reporting.
- A deliberately corrupted copy of source resource 3 was rejected before output creation. The original EPICA and EXE are unchanged.
- **Next:** when the user has completed the 176×120 BMP and chosen all 66 advance_px values, run the patcher against the original EPICA work directory and original SLPS_014.65, then test in emulator: narrow strings, wide strings, mixed Latin/Cyrillic, and line wrapping. No finished artwork or final advance values exist yet; synthetic fixtures are not usable in a real build.


## 2026-12-10 correction — CI and 13-pixel advance test passed

- The latest follow-up CI is not pending: GitHub Actions run 5 completed successfully for the unsigned-byte range change. Run link: https://github.com/metastigma-translations/EsVb/actions/runs/48618869790.
- advance_px is accepted as 1..255 (zero rejected), because the renderer reads an unsigned byte and imposes no 12-pixel cap. The target quad remains 12 px wide. Example: visible width 8 at x=0 plus right sidebearing 1 => advance 9; visible width 12 plus right sidebearing 1 => advance 13.
- End-to-end pack/unpack with synthetic index 564 advance 13 passed: ID5 byte at D418+564 is 13; 702 resources verified; ID5 byte-identical after unpack; EPICA size 46,120,960. Output hashes are recorded in docs/RUSSIAN_FONT_SUPPORT.md §17.4 and docs/RESEARCH_STATUS.md.
- **Current state:** patching mechanism, guardrails, unit tests and CI are complete. Remaining are only the real 176×120 Russian glyph sheet, 66 chosen advances, and actual emulator/game rendering and wrapping tests.


## 2026-12-10 durable resume point — Windows BAT workflow and glyph shadow path

- User asked for Windows BAT wrappers and whether the Russian glyphs will receive the gray shadow seen in the English version.
- Added tools/font/PREPARE_RU_FONT.bat, APPLY_RU_FONT.bat and RUN_RU_FONT_TESTS.bat. README_PROPORTIONAL_RU.md documents their order, default input paths and optional BMP/metrics arguments. The preparation BAT checks the original files, extracts EPICA tool if required, runs EPICA selftest, and unpacks EPICA_work if absent; apply BAT creates separate EPICA_RU.BIN and SLPS_014.65_RU.
- Default edited BMP location is tools/font/RU_66_GLYPHS_EDITED.bmp. The 66 metric values remain in tools/font/RU_CP932_66_metrics.csv; no final values are invented.
- Original Japanese EXE has a generated drop-shadow path: source 1bpp foreground becomes 4bpp index1 in 0x8001EF10..0x8001EF40; branch at 0x8001EF9C checks descriptor +0x1E bit0 and writes index2 at the next row / one pixel right. Both font initializers set +0x1E=1 (0x800166C8 and 0x800194A0).
- Palette bytes at RAM 0x8005A9FC (EXE file offset 0x4B1FC) include two grayscale light/dark pairs: (index1,index2) = (0x7BDE,0x2529) and (0x4A52,0x18A5); there are also tinted darker pairs. Thus raw Japanese ID5 has no gray pixels, but the original renderer synthesizes a one-pixel down/right shadow for glyphs at runtime. Russian BMP must contain solid glyph foreground only; do not paint the gray shadow. No extra EXE shadow patch is necessary.
- Evidence and boundary are in docs/RUSSIAN_FONT_SUPPORT.md §17.5. The code path and palette bytes are confirmed statically; final Russian on-screen appearance still needs emulator confirmation.
- **Next:** when the user has completed the 176×120 BMP and the 66 advance values, run APPLY_RU_FONT.bat (or the Python patcher directly), then verify the actual glyph shadow, mixed text, and line wrapping in emulator. Keep original EPICA/EXE unchanged.

## 2026-12-10 correction — Windows test BAT validated in CI

- Workflow .github/workflows/proportional-font-tests.yml now has Linux and Windows jobs.
- Run 14, commit 2b25b4f19aa7b5ae735c2feab90aa46b70d894ab: both jobs completed successfully. The Windows job invoked tools/font/RUN_RU_FONT_TESTS.bat through CMD; run https://github.com/metastigma-translations/EsVb/actions/runs/48625080410.
- PREPARE_RU_FONT.bat and APPLY_RU_FONT.bat are committed and statically reviewed. They were not executed end-to-end on GitHub because original commercial EPICA.BIN/SLPS_014.65 are not committed; they require those exact original inputs in the user's Windows project root.
- When the user's actual BMP/metric values are ready: place them at the README defaults or pass them as APPLY_RU_FONT.bat arguments. Then build and emulator-test the actual Russian glyph shadows.

## 2026-12-10 durable resume point — resource-1 two-slot command tuples

- Resolved the previously open source of object+0x14B5 in the resource-1 D38 path. It is not a separate stream: resource-1 interpreter 0x8006F53C reads 32-byte command records and loops over two 3-byte tuples at record+0x1A and record+0x1D.
- At 0x8006FC00, $s6 is record+0x1A and $s2 is record+0x1C. The shared loop tail 0x80070570 advances both by 3 and loops for two iterations.
- Opcode 1 dispatches to 0x8007036C. It writes u8[$s2-1] to object+0x14B5 at 0x80070374 and u8[$s2]+1 to countdown object+0x14B6 at 0x80070388.
- Opcode 3 dispatches to 0x8006FC48; it passes signed byte [$s2-1] to 0x800212D0 with flags 1. It skips the call if input descriptor D+0x3A equals 2.
- Added scanner tools/japanese/scan_seq_command_tuples.py and synthetic tests tools/japanese/tests/test_seq_command_tuples.py. It validates all 64 blocks, every header/record boundary, record counts, both tuple slots and operand ranges across the 34 static main code-byte families.
- Original EPICA.BIN SHA-256 cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e. Scan: 16,777 records / 33,554 tuple slots; 2,867 opcode-1 tuples (2,505 slot 0 / 362 slot 1), with zero 0x1C event-index bytes; 467 opcode-3 tuples (272 slot 0 / 195 slot 1).
- This supersedes the previous first-slot-only XA census total of 272: that number is still the correct slot-0 subtotal, but the second slot adds 195. See docs/XA_SELECTOR_MANIFEST.md and docs/SEQ_HANDLE_CONFIG_13DB4.md §34.
- Bounds: only 34 static main families are scanned, not optional objects; stored commands are not proof every block executes; opcode-3 has the +0x3A==2 skip guard. Selector 28 reachability is narrowed for this corpus but not globally closed.
- Next: trace optional-object code-byte list through the 12 candidate records at descriptor+4 (marker +0x56, pointer +0x7C), enumerate those objects' command families, then classify opcode-1 event indices and continue the independent resource-3 command-pool path. Do not reopen closed VAG-to-SSA, VAB mappings, or the Russian font pipeline.

## 2026-12-10 handoff — optional command families included in the tuple census

- Correction to the previous “Next”: the optional-record bridge and its 19 map keys were already resolved in `XA_SELECTOR_MANIFEST.md` §“Optional-record bridge is now closed”. Do not repeat their producer analysis.
- Combined the 34 main-list primary code bytes with the 19 optional-template keys. Their union is 38 unique values; four are optional-only: 00, 02, 03, 2A → resource pairs 109/10A, 10D/10E, 10F/110, 15D/15E.
- Expanded `tools/japanese/scan_seq_command_tuples.py` to scan all 38 companion resources. Every resource passed validation of all 64 block offsets, headers, record counts, and boundaries.
- Full original EPICA corpus: 18,828 command records / 37,656 tuple positions; opcode 1 = 3,224 (2,808 slot 0 / 416 slot 1); opcode 1 event parameter 0x1C = 0; opcode 3 = 525 (305 slot 0 / 220 slot 1). All opcode-3 operands fit selector IDs 0..56.
- Four optional-only families add 2,051 records, 357 opcode-1 tuples and 58 opcode-3 tuples. Main families 0C and 2C each have two opcode-3 tuples in their second slot; their first-slot-only count remains zero.
- Detailed audit and per-family table: `docs/SEQ_OPTIONAL_COMMAND_TUPLE_AUDIT_2026-12-10.md`. Technical summary: `docs/SEQ_HANDLE_CONFIG_13DB4.md` §35.
- Bounds: these are all 38 values from the enumerated static main descriptors and 29 direct optional six-byte-template callsites. Indirect/dynamically synthesized values and runtime reachability of each block remain open. Stored tuples are not proof of execution; opcode 3 has its input descriptor D+0x3A == 2 skip guard.
- Next evidence target: trace how interpreter block selectors reach `0x8006F338` (fixed IDs 3/4; command-derived IDs; per-object table at +0x14D8) and map reachability conditions over the 64 blocks. Keep block IDs distinct from XA selector IDs and DSE event indexes. Do not repeat optional-list construction, VAG-to-SSA, VAB mappings, or the completed Russian font pipeline.

## 2026-12-10 handoff — resource-1 block dispatch narrowed; transition-array writes bounded

- New detailed report: `docs/SEQ_BLOCK_REACHABILITY_2026-12-10.md`; technical §36 in `docs/SEQ_HANDLE_CONFIG_13DB4.md`.
- Resource-1 dispatch at `0x8006FC00` subtracts one from the stored opcode and indexes the 36-entry table at `0x8006BE7C`. Entry 19 / opcode 20 points to `0x8006FF48`; its handler reads the signed second byte of the tuple and passes it to `0x8006F338` as block ID (A2=1). The updated scanner reports zero opcode-20 tuples across all 38 main/optional families and both slots (37,656 tuple positions).
- State-driven selection: block-header byte +2 of 1/2 produces current-slot mode 5/6, or 41/42 when the per-slot descriptor halfword at `G+0x280+20*slot+8` is 1. The opposite-slot lookup at `0x800975A8 + object+0x14B2` maps mode 5→block0, 6→block0, 41→block32, 42→block0.
- Other directly observed F338 block IDs: 0,1,3,4,7,24,25, plus 5,6,32,41,42 from the state-driven path. These are call-argument observations, not a complete reachability proof.
- State block at global `0x80066628` is allocated/zeroed (`0x9B164) bytes) by boot `0x800175A4–0x800175CC`. Descriptor D+0x44 points to state+0x14EE and D+0x48 to state+0x152E. Four 8-halfword A/B regions are at +14EE/+14FE/+150E/+151E.
- Resource-1 has three A-pointer loads and three B-pointer loads, but only four stores through them: A0[0]=-1, A1[0]=-1, B0[0]=1, B1[0]=1 at `0x8007121C/28/34/40`. Boot direct-immediate scan finds no stores to the arrays; this is bounded negative evidence only. Writers via generic copies/computed aliases or other overlays remain open for indexes 1..7.
- Updated scanner/test commits: `491e5eb3645924a22decafcbdf363c090766357a`, `e6029faa8c4fb33158f0ed7993baf575063173ff`. CI run [48636640664](https://github.com/metastigma-translations/EsVb/actions/runs/48636640664) passed on Ubuntu and Windows.
- Next: trace indirect/generic writers to main-state arrays +0x14EE..+0x152D and identify producer/meaning of input descriptor D+0x3A. Separately map runtime reachability of blocks 0..63 without conflating them with XA selectors or DSE event indexes.

## 2026-12-10 handoff — D+0x3A producer traced to current map cell

- Resolved the field controlling resource-1's reset/skip branches: `lh(*(O+0)+0x3A)` is the input descriptor field **D+0x3A**, since `*(O+0)` is the D pointer stored at global block offset 0. Stop describing it as a parent-object/header field.
- Boot writer in `0x80017098`: calls `0x80080F10` for current map-cell pointer, reads signed byte cell[0], uses the 56-row pointer table at `0x80059658` selected by descriptor-row index, and stores the resulting u8 to D+0x3A in delay slot `0x80017194`.
- Map loading: `0x80017D3C` loads the row map EPICA resource; `0x80017E10–0x80017E28` copies `expanded+4*dword[2]`, size `4*dword[3]`, to `state+0x4698`. Grid header is 4 bytes, 10-byte cell records start at `state+0x469C`. Helper `0x80080F10` computes `cell=state+0x469C+10*(s16[state+0x18E]*u16[state+0x13BE]+s16[state+0x18C])`.
- Added `tools/japanese/scan_map_cell_codes.py`, tested all 56 descriptor rows / 24 unique map resources / 19,060 cells. Nonempty code domain 0..6,8..11; 0xFF empty sentinel; 7 absent. Exact output D+0x3A counts: 0=10,890, 1=3,558, 2=759, 3=297. Actual maps therefore use both 2 and 3.
- Full audit: `docs/SEQ_MAP_CELL_D3A_AUDIT_2026-12-10.md`; technical §37 and XA selector note updated. Scanner commit `ef29f438ef40f2928a0930daa4f653b7945502fc`; regression tests `04a877132e5d75822740908bbcfb4097cd14bb0f`; workflow path filter `87153fcc6932607bf12e592c398bd8cc818c7d29`.
- CI run [48639847470](https://github.com/metastigma-translations/EsVb/actions/runs/48639847470) passed on Windows and Ubuntu, Python 3.11.
- Bounds: this proves the static source map-cell domain and D+0x3A output domain. It does not name states 0..3 or prove which active coordinate cell is selected in every runtime path. Do not conflate D+0x3A with the unrelated +0x3A store through 0x800665B8.
- Next: trace writers/initializers of state current-cell coordinates +0x18C/+0x18E and understand which runtime event changes the selected cell. Keep descriptor mode 0..3 separate from block IDs, XA selector IDs and opcode-1 DSE event indexes.

## 2026-12-10 audit of the reported map-cell investigation batch

### Recorded and verified in current main

- Transition/block selection and its branch conditions: `docs/SEQ_BLOCK_REACHABILITY_2026-12-10.md`, technical `SEQ_HANDLE_CONFIG_13DB4.md` §36.
- Exact identity and producer of the tested field: `lh(*(O+0)+0x3A)` is input descriptor `D+0x3A`, not a parent-object/header member. Boot function `0x80017098` reads current cell[0] through `0x80080F10`, selects a row-specific 12-byte lookup through the 56-pointer table at `0x80059658`, and stores the result at `0x80017194`.
- Map loading/copying and LZSS resource path: boot `0x80017D3C` loads type-6 EPICA map resources through `0x800148FC`; `0x80017E10–0x80017E28` copies the header-plus-cell subrange to `state+0x4698`; cells start at `state+0x469C), stride 10. The current-cell coordinate expression and exact table/data bounds are in `docs/SEQ_MAP_CELL_D3A_AUDIT_2026-12-10.md`.
- All 56 map descriptor rows, 24 unique resources, 19,060 cells, cell-code histogram/domain, empty marker, and row-specific output histogram are in that audit. Scanner: `tools/japanese/scan_map_cell_codes.py`.
- Resource-1 consumers and branch effects of D+0x3A are listed in map audit §4 and technical §37. These include the value-2 branches, opcode-3 suppression, block-7 fallback, and transition-array reset/consume branch.
- The previous parent-object interpretation and the unrelated `0x800665B8` +0x3A write are explicitly distinguished/corrected in the audit, technical section and status.
- Resource-1 transition arrays, their zero-filled state allocation, pointer sources, first-entry writes and still-open higher-index writer boundary are in block-reachability report §4 and technical §36.
- The 38-family two-slot command scan, optional-only pairs, opcode-20 census, synthetic tests and Windows/Linux CI are documented in the command tuple audit and workflow.

### 2026-12-11 closure of the reported function/overlay documentation gaps

- Preserved the exact boot disassembly bookmark `boot.dis:7190–7470`; decisive helper calls and D+0x3A dataflow are at lines 7239–7253 (boot VAs `0x8001715C–0x80017194`).
- Added full Resource-1 overlay function/caller/boundary analysis for `0x8006D010`, `0x8006DF88`, and `0x8006DDC4`, including their Resource-1 payload offsets and absolute EPICA file positions. `0x8006D010` calls `0x8006DF88`; `0x8006DDC4` reads W_FONT and calls `0x80085EB8 → 0x80085FAC`.
- Resolved the ownership of the current-cell helper: `0x80080F10` is a Resource-1 overlay function at payload offset `0x15158`, not a Resource-3 helper. Resource 3 has different code at the same virtual address; Resource 2 has non-code bytes there. This is a fixed-base overlay alias, not a single global function identity.
- Corrected the W_FONT conclusion: an EXE-only global-xref search missed the Resource-1 overlay's read of `0x80066598`. The new trace follows W_FONT through `0x80086508` (26-byte bitmap → 112-byte glyph cache), `0x800866A4` (string sequencing), and `0x8008638C → 0x80031348` (LoadImage VRAM upload). Draw-primitive/texture-page submission remains open.
- Detailed audit: `docs/RESOURCE1_OVERLAY_FUNCTIONS_AND_WFONT_AUDIT_2026-12-11.md`. The 56-row lookup data remains structurally documented; `cellClass` is still not established as an original engine symbol.
- Existing CI run [48639847470](https://github.com/metastigma-translations/EsVb/actions/runs/48639847470) validates synthetic parser fixtures only; this documentation-only overlay audit was checked against original local binary hashes and does not add the copyrighted binaries to CI.


## 2026-12-11 checkpoint: original archive revalidated; EXE size corrected

- Re-opened the supplied archive `/mnt/data/EsVb_source/Epica Stella (Japan).zip`. It uses PKWARE ZIP-LZMA (method 14, ZIP version 6.3); the system `unzip` 6.0 skips the three binary members, but Python's standard `zipfile` reader extracts them successfully. This is an extraction-tool compatibility issue, not a damaged archive.
- Re-extracted the original `SLPS_014.65` and `EPICA.BIN`. Their SHA-256 values exactly match the map-cell audit inputs:
  - `SLPS_014.65`: `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`
  - `EPICA.BIN`: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`
- **Correction:** the PS-X EXE file size is `346,112` bytes, not `338,944`. It includes a `0x800`-byte header. Header text address is `0x80010000`, declared text size is `0x54000` (344,064 bytes), and the PS-X EXE initial PC is `0x80042D24`. The previously recorded SHA-256 was correct; only the decimal file-size field was wrong. Corrected in `docs/SEQ_MAP_CELL_D3A_AUDIT_2026-12-10.md`.
- Verified correction commit on `main`: `9d76ff6d8c51d1fbed10d5ce25f4442f6962ded6`.
- **Next executable action:** derive the exact EPICA resource/container offsets for the Resource-1 overlay containing `0x8006DF88` and `0x8006DDC4`, disassemble their call boundaries and effects, then trace the origin/overlay ownership of helper `0x80080F10`. Keep the older Resource-1 pointer-normalization role of `0x8006D010` separate from any Resource-6/map-loader use until actual call sites prove a connection.


## 2026-12-11 checkpoint: W_FONT glyph decode and VRAM atlas upload traced

- Resource-1 `0x80085EB8` creates the cache pool: for DDC4's concrete descriptor, descriptor+0x3C is `112*57 = 6384` bytes; +0x34 is `44*57 = 2508` bytes; +0x38 is `64*4 = 256` bytes; +0x30 is a fixed `0xC4`-byte working object.
- `0x80086508` reads resource-6 relocated pointers +0/+4, maps two input bytes through `0x8001ED68` and the 16-bit table to a glyph ID, then reads `26*glyph_id` from the glyph bitmap base. It emits 104 decoded bytes plus 8 cleared bytes, exactly 112 bytes per cache cell.
- `0x800866A4` sequences string characters and calls the decoder. `0x80086A3C → 0x80086A64` builds placement/layout records. Confirmed call sites for the wrapper: `0x8006C840`, `0x8006C850`, `0x8006EC98`, `0x8006EDD8`, `0x8006F054`.
- `0x8008638C` reads pending glyph runs, computes atlas positions with 18 slots per column, 4-word rectangle width and 14 rows per glyph, then calls `0x80031348` (LoadImage). Source advances 112 bytes per glyph, matching its allocation and RECT dimensions. `0x80086178` also registers `0x8008638C` through `0x80012F94`.
- Packet types are now exact: each 44-byte layout record contains two 20-byte GP0 `0x64` textured-sprite (`SPRT`) packets. `0x80033E90` sets tag length 4 and command byte 0x64; the caller sets RGB=0x80 and size 16×14; `0x80086178` fills XY, UV (`U=16*floor(index/18)`, `V=14*(index mod18)`) and CLUT from the selected 64-byte slot record.
- The working object contains two 8-byte `DR_TPAGE` packets. `0x80033D40` computes TPage `0x3F` from descriptor X/Y `0x3C0/0x100`; `0x80033ED0` adds bit `0x200` and writes command **`0xE100023F`** (not `0xE100003F`). `0x80086178` links the selected `SPRT` and matching `DR_TPAGE` packet into the OT with `0x80033DA0`.
- The selector comes from `0x80034450` reading global `0x8006819C`; startup zeroes it at `0x80033F44`, and `0x80034630` toggles it 0↔1. Two packet copies are therefore alternate one-bit slots; the purpose of that alternation is not yet semantically named.
- Record distinction corrected in technical §7.3/§7.7: descriptor+0x38 holds 64-byte slot/state records; descriptor+0x34 holds 44-byte layout records, selected via slot_record+2. Do not mix the two arrays.
- This proves the W_FONT path builds actual textured `SPRT` packets and matching `DR_TPAGE` commands, uploads glyph pixels through `LoadImage`, links both packet tags into the selected OT, and then reaches the EXE `DrawOTag` wrapper. The active selector picks one of two OT backing pointers (`0x8009839C` / `0x800983A0`) and the render routine submits both OT objects at offsets 0 and `0x4014`. The backend method is indirect through the interface at global `0x8006C26C`; its actual target/traversal is still open. Named screen for each caller remains open. Keep it separate from the EXE/Resource-5 text pipeline (84-byte cache cells).
- Exact byte-pair lookup arithmetic is now included in technical §7.6: `0x8001ED68` returns 283 for `0x82A0`; its two arithmetic branches are documented from instructions, with no encoding-name assumption. It is called by Resource-1 `0x80086508`; adjacent `0x8001EDF4` is a separate helper for the EXE/Resource-5 path.
- Technical trace: `docs/RESOURCE1_OVERLAY_FUNCTIONS_AND_WFONT_AUDIT_2026-12-11.md`, §§7.2–7.10.


## 2026-12-11 checkpoint: selected W_FONT ordering table reaches DrawOTag

- Resource-1 `0x8006C8DC–0x8006C95C` (called from `0x8006C7F8`) calls `0x80034450`, stores the selector at G+0x1FA, and chooses one of two OT backing pointers: selector 0 → global `0x8009839C`; selector 1 → global `0x800983A0`. It stores the chosen pointer at G+0x1E8 and initializes OT objects at selected+0 and selected+0x4014.
- EXE `0x80035280` initializes each OT object: +8/+0xC receive the two low-16-bit input args; +0 is read as the log/depth exponent; +4 is the bucket-array base; +0x10 is computed as `*(OT+4)+(4<<*(OT+0))-4`. It calls ClearOTagR `0x80031588` with that base and count `1<<arg1`; Resource-1 passes args 0,0 (count 1).
- EXE `0x80035250` reads OT+0x10 and calls `0x80031690`. The latter contains the `DrawOTag(%08x)...` diagnostic string at EXE file offset 0x26BC and dispatches indirectly through interface pointer global `0x8006C26C`: method at +8, context at +0x18, arguments (context, OT tail, 0, 0). Dynamic method target is not statically resolved.
- R1 `0x8006C960–0x8006C9E4` (called from `0x8006C8A4`) inserts its packet at `*(s1+4)+4`, then calls W_FONT initializer `0x80086178` at 0x8006C9A0 with the same bucket head and descriptor G+0x240. It runs callback/dispatch calls `0x80014A98` and `0x80012D80`, then calls `0x80035250(s1+0x4014)` followed by `0x80035250(s1)`. The W_FONT-containing OT (`s1`) is therefore sent second.
- Detailed sequence and bounds are documented in technical §7.10. The backend's indirect DrawOTag implementation, OT depth values/backing layout, display flip semantics and named screen/caller mapping remain open.


## 2026-12-11 handoff — concrete DrawOTag backend and GPU DMA2 submission traced

- Resume state verified: `main` was `16f64d8979758f49bea23e8dd2346bd94336dcba`; the original archive was re-extracted and both original binary hashes match the prior audit inputs. Original PS-X EXE SHA-256: `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- Resolved the previously open DrawOTag dispatch. Global `0x8005C26C` contains pointer `0x8005C22C`; table slot +8 is method `0x80032F10`, slot +0x18 is callback `0x80032E74`. The distinct logger pointer at `0x8005C270` is `0x80030310`.
- EXE `0x80031690` calls method `0x80032F10` with callback `0x80032E74` and the OT tail. Method `0x80032F10` reaches callback callsite `0x80033014`, passing (OT tail, 0).
- Callback `0x80032E74` programs GP1(04h)=`0x04000002`, DMA2 MADR=OT tail, DMA2 BCR=0, and DMA2 CHCR=`0x01000401`: the GPU DMA2 linked-list transfer. It is also directly called from `0x8003291C` with a different OT/list pointer `0x80066790`.
- Exact file offsets, instruction boundaries, table values, register pointers, and source references are in technical audit §7.11. Earlier statements that the backend method/traversal were wholly unresolved are historical and superseded by this checkpoint.
- **Next executable action:** trace `0x800336AC`, `0x800336E0`, and `0x800422AC` from the backend queue path; find the separate DPCR channel-2 enable/priority write; then continue the still-open helper contracts called by Resource-1 `0x8006DF88` (`0x80034BA0`, `0x80036530`, `0x8003654C`, `0x800346C0`). Do not repeat the already closed Resource-1 function-boundary, W_FONT decode, OT packet, or DrawOTag target work.


- Correction: in `0x800336E0`, `0x800337B8` writes `0x401` to DMA2 CHCR (`0x1F8010A8`) via global `0x8005C388`; the separate DPCR pointer at `0x8005C398` points to `0x1F8010F0`, read at `0x800337C8`, ORed with `0x800` at `0x800337D0`, and written at `0x800337D4`. This still confirms DMA2 DPCR enable bit 11, but does not attribute CHCR's `0x401` value to DPCR.


## 2026-12-11 handoff — I_MASK save/restore identified in DrawOTag queue recovery

- `0x800422AC` is not a generic unknown helper: global `0x80062EAC` points to `0x1F801074` (I_MASK); the routine returns the old halfword and writes incoming `a0` back in its delay slot.
- The `0x800336E0` recovery branch calls it with zero at `0x80033784`, stores the previous mask at `0x8005C3AC`, then restores the saved mask at `0x80033800`.
- Technical proof and all nine direct JAL sites are in audit §7.13.
- **Next:** analyze `0x800336AC` initialization and all incoming paths; then trace `0x800336E0` queue-full/recovery branch conditions and ring/slot globals. Continue with the remaining direct callers of `0x800422AC` after this queue path is understood.



## 2026-12-11 handoff — queue timer-window initializer resolved

- `0x800336AC` calls `0x80041F10(-1)`; the helper returns a low-16-bit delta from the saved baseline using Timer 1 COUNT at `0x1F801110`.
- It stores `delta+0xF0` at global `0x8005C3B0` and clears `0x8005C3B4`. `0x800336E0` uses these as a timer-delta limit and retry/iteration count.
- Direct callers: `0x800326A0`, `0x80032964`, `0x80032B9C`, `0x80032F34`, `0x80033580`.
- **Next:** trace `0x800336E0` from its entry and each branch: timer comparison, retry count limit, I_MASK masking, DMA2 stop, DPCR, GP1 reset sequence, and return values. Do not infer the physical duration represented by `0xF0` until Timer 1 mode/clock initialization is traced.



## 2026-12-11 handoff — GPU timeout/recovery branch closed

- `0x800336E0` is a GPU timeout checker/recovery routine, identified by its exact diagnostic `GPU timeout:que=%d,stat=%08x,chcr=%08x,madr=%08x`.
- It compares Timer 1 delta to `0x8005C3B0`, increments `0x8005C3B4`, and recovers if the deadline expires or old count exceeds `0x000F0000`.
- Recovery: save/mask I_MASK; clear `0x8005C3A0/3A4`; write `0x401` to DMA2 CHCR; set DPCR DMA2 enable bit; GP1(02h) acknowledge IRQ; GP1(01h) reset command buffer; restore I_MASK; return `-1`. Normal path returns `0`.
- The GP1 writes are not a full GPU reset. Exact register values, instruction ranges, queue log arguments, and 11 direct callers are in audit §7.15.
- **Next:** trace producers/consumers of `0x8005C39C`, `0x8005C3A0`, and `0x8005C3A4` (especially the six-bit queue difference in the timeout log); then inspect caller loops around the 11 `0x800336E0` callsites. Continue toward the remaining backend queue helper contracts and Timer 1 configuration.



## 2026-12-11 correction — timeout resets the producer and consumer indices

- Exact disassembly shows `0x800336E0` zeroes `0x8005C3A0` (consumer index) at `0x8003378C`, and `0x8005C39C` (producer index) at `0x800337A8`.
- `0x8005C3A4` is not copied from the zeroed index; it is the producer's saved I_MASK at `0x80032F90`, restored through `0x800422AC` at `0x80033024`.
- The earlier sentence assigning C3A4 as the timeout-reset destination is superseded.


## 2026-12-11 handoff — 64-slot GPU callback ring traced

- Resume from verified `main` commit `205dca93ba90b9b9623b6ba67e19a90f1373f766`; original EXE SHA remains `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- `0x80032F10` producer and `0x800331C0` consumer are now instruction-traced. Index globals are C39C (write) and C3A0 (read), modulo 64. Ring full leaves a sentinel slot; effective capacity 63.
- Record at `0x800668E0 + 0x60*index`: callback, arg0, arg1, optional copied payload. DrawOTag's callback uses zero payload length and stores the OT tail directly as arg0.
- I_MASK save words have separate owners: C3A4 producer, C3A8 consumer, C3AC timeout recovery. The prior timeout reset correction stands: recovery resets C39C+C3A0, not C3A4.
- The queue base is outside the static EXE image and standard BSS is not declared in the header; the runtime allocator/owner is still unknown.
- **Next:** investigate the auxiliary fast-path structure `0x8005C274–0x8005C280`, the CHCR bit-18 gate, and direct caller contexts; then trace Timer 1 COUNT baseline initialization and DPCR priority bits. Do not rederive the queue record or ring arithmetic.



## 2026-12-11 handoff — 0x80033420 reset modes documented

- `0x80033420` is a mode-dependent GPU/DMA reset path called from setup routine `0x80030D20`.
- It always clears read/write queue indices under I_MASK. `a0&7` modes 0/5 trigger DMA2+DPCR setup, clear 0x100 bytes at `0x800667D8`, send GP1(00h) full GPU reset, and zero-fill the 0x1800-byte GPU queue ring at `0x800668E0`.
- Modes 1/3 set up DMA2/DPCR and send GP1(02h) IRQ acknowledge plus GP1(01h) command-buffer reset. Modes 2/4/6/7 do not execute either hardware-reset branch.
- Restores I_MASK via C3AC. Direct parent caller is `0x80030DC0`; the parent setup function has four known direct callers in boot/runtime init.
- Full ranges/values in audit §7.17. **Next:** trace `0x80033824` post-reset readback/TPage code, then map `0x8005C274–0x8005C280` creation and its auxiliary callback lifecycle. Do not repeat the queue layout or timeout branch.



## 2026-12-11 handoff — GPU-version probe and optional VRAM mode decoded

- 0x80033824 issues GP1(10h,index 7), reads GPUREAD at 0x1F801810, and checks whether the low 24 bits equal 2.
- GPU-v2: return 1 normally; if input bit 3 is set, GP1(09h)=0x09000001 enables second-half VRAM Y addressing and return is 2. Other/old version: re-emits GP0(E1h) from GPUSTAT and returns 0.
- 0x80030D20 stores this 0/1/2 result in C274+0 and uses it to select two descriptor halfwords at +4/+6.
- Detailed byte/instruction mapping and hardware reference in audit §7.18.
- **Next:** trace 0x80030D20's selected lookup tables and the rest of the C274 auxiliary record; map callers' mode flags including bit 3.



## 2026-12-11 handoff — auxiliary queue-drained callback fields resolved

- 0x80030D20 initializes the C274 0x80-byte record; GPU status return goes at +0, enabled/initialized byte +1=1, table values at +4/+6.
- Table values by GPU status 0/1/2: C274+4 is always 0x0400; C274+6 is 0x0200, 0x0200, 0x0400.
- C27C (C274+8) is the producer-set pending flag; C280 (C274+0xC) is an optional function pointer. Consumer clears C27C and calls C280 after the ring drains when both are nonzero.
- Likely a one-shot queue-drained notification, but event identity and callback ABI remain inferred/open. Exact instruction evidence in audit §7.19.
- **Next:** locate all C280 callback-pointer writers and inspect the callback's registration path; separately characterize C274+2/C274+1 and the GPU lookup halfword consumers.



## 2026-12-11 handoff — indirect mode-1 reset pass found in graphics setup

- C26C points to dispatch table C22C; slot +0x34 is 0x80033420. The same table provides DrawOTag method +8, GPU callback +0x18, and queue drain +0x24.
- Setup 0x80030D20 calls 0x80033420 directly with its incoming mode, initializes C274, then calls the table's +0x34 entry indirectly at 0x80030E78 with a0=1.
- Thus every setup pass includes a second mode-1 GPU/queue reset, after the optional full reset mode. Technical proof in §7.20.
- **Next:** continue tracing C280 registration. The setter 0x80030FA4 has no direct JAL caller in EXE and no direct JAL target in overlays 0–3; inspect indirect dispatch/API exposure and all C274+2 state transitions.



## 2026-12-11 handoff — named graphics API wrappers and DrawSyncCallback slot

- C275 = SetGraphQueue mode: zero direct-submits; nonzero uses the callback ring. Setter 0x80030EF0 resets the queue on changes.
- C276 = SetGraphDebug level; C274+0 = GPU type/status; C277 = reverse byte read by the diagnostic setter. The rectangle checker uses levels 1 and 2.
- C280 is positively identified as DrawSyncCallback from the literal EXE diagnostic "DrawSyncCallback(%08x)..."; setter 0x80030FA4 returns old pointer and stores the new one; consumer dispatches it after draining the queue under pending flag C27C.
- SetDispMask (0x80031004) sends GP1(03h); DrawSync wrapper (0x8003109C) calls the table's +0x3C method 0x80033570.
- Setters/getter have no located static xrefs across EXE and overlays 0–3; exact-byte entry-pointer scan across all 702 EPICA resources also found none. Treat external/computed registration as open, not as impossible.
- **Next:** trace 0x80033570 DrawSync wait implementation, then inspect how DrawSyncCallback is registered by any dynamic path and characterize 0x80042190(2,0) and its interface object.



## 2026-12-11 handoff — DrawSync wait and poll contracts

- DrawSync wrapper 0x8003109C uses backend method 0x80033570.
- DrawSync(0) blocks: drains C39C/C3A0 ring, checks timeout 0x800336E0, waits for DMA2 CHCR bit24=0 and GPUSTAT bit26=1; returns 0 or timeout -1.
- DrawSync(nonzero) is nonblocking: snapshots queue depth, tries one drain, then polls CHCR/GPUSTAT. Returns 0 when complete; nonzero when work is pending (initial depth, or 1 when queue is empty but GPUSTAT not ready).
- Full instruction-level detail in audit §7.22.
- **Next:** inspect 0x80042190(2,0) call chain and the initialization of C2EA4+4/+0x14, including why the constructor stores the result of BIOS A(72h) in the +4 callback slot.


## 2026-12-11 handoff — DMA callback setter and unresolved A72 return in interface slot +4

- Table +0x14 is 0x80042BAC (returned by 0x800429E0). This function installs/removes per-channel DMA callbacks in C2EF8 and changes DICR per-channel enable/master bits. Interrupt handler 0x80042A2C dispatches channels 0..6.
- Wrapper 0x80042190 calls slot+4 with original channel/callback arguments. Its callsites use 2/GPU, 3/CD-ROM, 4/SPU and callback/null values, strongly matching SetDMACallback.
- Only static initializer for slot+4 is 0x8004237C, storing V0 from BIOS A(72h). A72 is documented void _96_remove and broken due SysDeqIntRP. The previous call 0x800429E0 returned V0=0x80042BAC; if A72 leaves V0 untouched, slot+4 aliases +0x14. Keep this as inferred until BIOS runtime semantics are proved.
- Channel 7 appears in one +0x14 caller but is outside the actual hardware channel and dispatch loop range 0..6; identify its purpose before assigning semantics.
- **Next:** follow channel 7 registration and callback 0x8005254C, then inspect DICR dispatcher/event registration details and other interface methods. Revisit A72 behavior only with BIOS-level evidence; don't mark slot+4 confirmed from the matching call arguments alone.



## 2026-12-11 handoff — channel-7 DMA callback anomaly

- 0x80050F2C registers 0x8005254C at callback index7 through 0x800421F4; 0x80050F7C unregisters it.
- 0x80042BAC accepts index7, storing to C2EF8+0x1C (0x80062F14) and setting DICR bit23, which is the master-enable bit, not a channel7 enable bit.
- DMA interrupt handler 0x80042A2C loops index<7 and loads callback slots0..6 only; table slot7 is not read by that handler. No other callback-table consumer was located in the original static image.
- **Next:** trace the asynchronous request subsystem around 0x80050F2C/0x80050FC4 and callback 0x8005254C to find how completion is actually signalled. Keep the distinction between DMA channels0..6 and software callback slot7.



## 2026-12-11 handoff — asynchronous request completion pump decoded

- 0x8005254C pumps a separate four-slot LIFO task stack (counter 0x80063950; function table 0x8006BD38; 16-byte contexts at 0x8006BCF8). 0x80052A60 advances one callback; nonzero result pops the slot.
- Once the stack is empty, 0x8005254C sets C068+8, copies C068+0/+4 to 0x8006BCB8/BCBC, clears source fields, and calls optional completion callback at 0x8006BCA8 with the two copied **values** in A0/A1 (not pointers to the copy words).
- Setup 0x80050F2C registers this pump at callback index7. Stop/wait 0x80050F7C waits for outer completion, unregisters slot7, then cleans request resources.
- Hardware DMA dispatcher still does not read slot7; actual invocation route is not proven. The software task stack is distinct from the DMA callback table.
- **Next:** trace the callback functions enqueued into the four task slots and their writes to the 16-byte contexts; separately continue searching for the actual invocation path to 0x8005254C. The optional user-callback setter is now confirmed in audit §7.26.
## 2026-12-11 handoff — corrected inner LZSS layer and Japanese dialogue dump

**Resume from this Japanese task, not the unrelated ENG LZSS set and not the withdrawn CP932-fragment approach.**

Correction: resources 481–487 were incorrectly called raw. Their outer EPICA manifest said raw only because the original extractor did not recognize the resource-level compression layer. The resource bytes are inner LZSS-compressed. Do not scan the compressed payload for CP932 and do not use the removed dump_jp_fragments.py.

Implemented and committed:
- tools/epica/epica_tool.py is now present directly in the repository.
- tools/epica/unpack_resource_lzss.py detects inner LZSS by decoded dynamic-header/segment-directory validation and exact input consumption, not compressed magic bytes. On the original Japanese EPICA.BIN it recognizes exactly 192 pinned IDs.
- tools/japanese/dump_lzss_dialogue.py reads only resources that have the corrected inner-LZSS manifest metadata and extracts CP932 strings from the decoded segment ranges.
- tools/windows/02_UNPACK_EPICA.bat now runs both outer EPICA extraction and inner resource LZSS decode.
- tools/windows/04_DUMP_ALL_TEXT.bat re-runs/validates the inner pass, keeps A/B/C behavior unchanged, and creates dumps_D_lzss_dialogue for the new decoded dialogue range.
- tools/windows/07_RUN_TESTS.bat runs tests for the inner codec helper and dialogue dumper.
- .github/workflows/japanese-resource-lzss.yml runs the new test sets on Linux and Windows.

Actual results on the supplied Japanese EPICA.BIN:
- 192 resources pass dynamic header, ordered segment boundaries, full decode and exact compressed-input-consumption checks; 22,493,242 compressed bytes decode to 30,603,556 bytes.
- Resources 481–487 decode to 1,632,220 bytes and yield 892 Japanese text runs.
- ID481 starts ランディ at decoded 0x266, followed by 「いつまでたってもけいこばかり！.
- ID482 starts レジーナ at decoded 0x338, followed by 「災難だったね。 and the dialogue with ジュリエ.
- Diagnostic CP932-fragment pass over all 192 validated resources yields 16,349 runs; these are not insertion records. The editable nested LE32/LE16 bank has 4,220 pointer-addressed records.
- A no-op pack of the full postprocessed workdir copied the original EPICA.BIN byte-for-byte; source and rebuilt hash: cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e.
- Local tests: 2 new resource-LZSS tests, 3 new dialogue-dumper tests, and existing A/B/C pointer bank tests all passed.

Output folders generated locally:
- EPICA_work_LZSS_FIXED: 702 resource workdir with all 192 inner-LZSS payloads decoded and manifest corrected.
- JP_INNER_DIALOGUE_481_487_FIXED: JSON/TXT for 481–487, 892 text runs, summary.csv/json.
- JP_DIALOGUE_ALL_INNER_LZSS: diagnostic CP932-fragment output for all 192 resources, 16,349 text runs. Editable structured output: dumps_D_lzss_nested, 4,220 records.

Remaining open work: decode the complete opcode/command semantics in opaque script segments. Insertion for the validated nested text banks is enabled: existing jp_text_tool.py recalculates LE16 string pointers and LE32 segment boundaries before the inner LZSS encoder runs.

Next exact action: continue tracing the command interpreter in SLPS_014.65 for non-string opaque segments, without regressing the completed D insertion route. Preserve the verified order: outer unpack → inner LZSS decode → nested LE32/LE16 builder → inner LZSS encode → outer pack → fresh unpack/decode/verify.
## 2026-12-11 final scope update — standard dump covers all 192

The standard `04_DUMP_ALL_TEXT.bat` now calls the inner-LZSS dialogue dumper with `--all-resource-lzss`. As a result, `dumps_D_lzss_dialogue` covers all 192 validated resources / 16,349 Japanese text runs. For just IDs481–487, use `--start 481 --end 487` / 892 runs. The current CI run for the resource-LZSS decoder/dialogue dumper passed on both Windows and Ubuntu, including the ASCII-safe console fix.

### 2026-12-11 — обратное сжатие динамических LZSS-ресурсов

В tools/epica/epica_tool.py добавлена обратная ветка для decode_mode=dynamic-header-final-boundary. После изменения decoded-файла packer валидирует размер динамического заголовка, все LE32 границы сегментов (строго возрастают; последняя равна длине файла), выполняет LZSS-сжатие и контрольное полное декодирование. Исходные сжатые payload неизменённых ресурсов переиспользуются побайтно.

Проверен end-to-end настоящий EPICA.BIN: в ID482 заменены два байта первого CP932-глифа (レ → ユ) без изменения длины; pack собрал контейнер, после повторной внешней распаковки и декодирования внутреннего LZSS ID482 совпал с изменённым decoded-файлом побайтно. Изменился только ресурс 482; размер контейнера остался 46,120,960 байт.

Добавлены тесты на повторное сжатие после правки равной длины, после изменения длины с обновлённой конечной границей и на отказ при устаревшей границе. Командная грамматика, перестройка сегментов при переводах другой длины и релокация внутренних указателей остаются отдельной незакрытой задачей; один лишь pack не делает text dumper inserter-ом.


### 2026-12-11 — применён существующий nested LE32/LE16 inserter к 192 внутренним LZSS-ресурсам

Предыдущая пометка read-only была ошибочной. После декомпрессии внутреннего LZSS все 192 ресурса проходят существующий jp_text_tool.py nested parser; всего найдено 4 220 реальных NUL-terminated pointer-записей. Каждый no-op вызов build_nested_le32_le16_bank возвращает исходный decoded-файл байт-в-байт.

Добавлен адаптер tools/japanese/lzss_nested_text.py: он создаёт редакторские JSON, делегирует пересборку jp_text_tool.py, проверяет SHA/metadata до вставки, сравнивает восстановленные строки, сохраняет остальные сегменты и выдаёт отчёт. В штатный Windows pipeline D добавлен после существующих A/B/C inserter и перед epica_tool.py pack.

Подтверждён variable-length end-to-end тест на оригинальном EPICA.BIN: первая запись ID482 удлинена на 10 байт. Existing builder пересчитал последующее LE16-relative offset и все последующие LE32 segment ends; непрозрачные сегменты сохранились. epica_tool.py pack пересжал изменённый payload; повторные outer unpack + inner LZSS decode + verify подтвердили resource_count=192, record_count=4220, verified_translated_records=1. Изменён только ресурс 482.

CP932-fragment dumper с 16 349 runs оставлен диагностическим. Редактировать нужно dumps_D_lzss_nested — 4 220 записей из действующих LE16 pointer-таблиц. Это устраняет ошибочную предыдущую инструкцию, будто 481–487 остаются read-only.

Windows steps 04_DUMP_ALL_TEXT.bat, 05_INSERT_ALL_AND_PACK.bat, 06_VERIFY_TRANSLATED.bat и CI workflow подключены к этому порядку. Новые tests проверяют variable-length insert, inner pointer shift, preserved opaque segment, no-op byte equality и verification after simulated fresh manifest.


### Current implementation checkpoint — commits and CI

Implementation commit: 0ccd89ed46be7e90f42dfbe1f2fa86874d280dcf (adapter, tests, Windows dump/insert/verify BATs and CI integration). Documentation/handoff cleanup commit: 3dafe8175fb7210288e7977deb78660bc6ceeed2.

GitHub Actions run 48690774546 completed successfully on ubuntu-latest and windows-latest. Each runner extracted jp_text_tool.py from the bundled Japanese tools archive, then passed the inner LZSS decoder tests, dialogue dump tests and nested inserter pipeline tests.

Local full-original integration was also rerun: one variable-length ID482 string edit was inserted; the existing builder recalculated LE16 pointer and LE32 segment tables; the inner LZSS packer and outer EPICA pack completed; a fresh outer unpack + all-192 inner decode + verify reported resource_count=192, record_count=4220, verified_translated_records=1.


### 2026-12-11 — end-to-end русская строка после nested inserter

Проведён полный тест на оригинальном EPICA.BIN. В JSON ID482 первая запись заменена с японского текста на `Регина\nДосадно вышло.`. CP932-строка занимает 39 байт вместо 25. Существующий jp_text_tool builder пересчитал LE16 указатели строк и LE32 границы сегментов; `epica_tool.py pack` пересжал только ресурс 482; повторные outer unpack + inner LZSS decode + verify восстановили строку дословно.

Результат проверки: 192 resources / 4,220 records / verified_translated_records=1. Размер тестового контейнера 46,120,960; SHA-256 `09c7248c6ac9dd6cc8b8763b023658d3d29cbc5d4ae750828ca012b80e34b4d2`. Это data round-trip, не проверка вывода глифов на экране: ID5 bitmap/lookup patch остаётся отдельным пунктом.

Строгий CP932 encoder отклоняет U+00AB/U+00BB (типографские русские кавычки-ёлочки); латинские кавычки/другая поддерживаемая пунктуация допустимы. 66 русских букв, включая Ё/ё, проходят кодирование.



## 2026-12-11 handoff — optional async completion callback setter found

- **Confirmed:** EXE function 0x80052014 implements a getter/setter for C068+0x40 at 0x8006BCA8: it loads and returns the previous pointer in V0, then stores incoming A0 in its delay slot.
- Direct callers 0x8002A84C and 0x8002E0D0 install pointers 0x8003B654 and 0x8002ECC0; 0x8002A8F8, 0x8002D414 and 0x8002E16C clear the slot. These are pointer-value observations; the semantic identity of the two callbacks remains open.
- 0x80050E94 temporarily clears the slot and saves the previous pointer at 0x8006BCC4; 0x80050EB8 restores it through 0x80052014. Initialization 0x80050EE0 also clears 0x8006BCA8.
- Correction to the previous handoff: 0x8005254C invokes the optional callback with the **values** loaded from 0x8006BCB8/0x8006BCBC as A0/A1, not with addresses of those words.
- The hardware dispatcher still does not invoke slot 7, and no static invocation path to 0x8005254C has yet been proven.
- **Next:** classify the internal task callbacks enqueued via 0x800529E0 and trace their context writes; continue the bounded invocation-path search for 0x8005254C.


## 2026-12-11 handoff — corrected asynchronous continuation-stack enqueue helper

- **Verified source:** original Japanese `SLPS_014.65`, SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- **Correction to audit §7.25.1:** `0x800529E0` writes the incoming function pointer only to the new callback slot `0x8006BD38 + 4*i`; it does not rewrite the lower active callback slots.
- It zeroes all four dwords of only the new 16-byte context `0x8006BCF8 + 0x10*i`. The exact loop is 0x80052A40 with the pointer decrement in delay slot 0x80052A4C.
- This retracts the prior inaccurate description of the callback-pointer loop. No glyph/font assets or game binaries were changed.
- Overall research aggregate remains 75.5%; VAB/SEQ remains 70.8%.
- **Next:** classify the 11 direct enqueue call sites and trace callback context fields; continue the bounded search for the runtime invocation path to `0x8005254C`.


## 2026-12-11 handoff — Memory Card BIOS event layer

- Original binary verified: `SLPS_014.65`, SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- 0x80052BB4 creates eight BIOS OpenEvent descriptors: four class 0xF4000001 (high-level Memory Card file/device events) and four class 0xF0000011 (low-level card I/O events); specs are 0x0004, 0x8000, 0x0100, and 0x2000; mode is 0x1000; each gets a dedicated event callback and is then enabled with B(0Ch).
- Eight callbacks 0x80052AE4–0x80052B80 each set one flag word at 0x8007BD68–0x8007BD84. Polling helpers 0x80052F74/0x80053040 wait on the separate four-word groups and acknowledge/test the opposite group's event handles.
- File read and write use B(32h) open with mode 0x8001 (asynchronous Memory Card access), then B(33h) lseek and B(34h)/B(35h) read/write; file descriptors are closed through B(36h).
- Read chain: orchestrator 0x80051AD8 queues worker 0x80051694. Write chain: orchestrator 0x80051D00 queues worker 0x80051880. Their nested common status worker is 0x80051028.
- All eleven direct enqueue callsites for 0x800529E0 are listed in audit §7.28.
- **Still open:** actual invocation route of 0x8005254C. It is registered via SetDMACallback index 7, but hardware DICR dispatch at 0x80042A2C iterates only indexes 0–6. The eight new Memory Card event callbacks are different functions and only set event flags.
- Aggregate remains 75.5%; VAB/SEQ remains 70.8%. No glyph/font assets, atlases, or game binaries changed.
- Next: classify public file-operation wrappers and trace the file-list/delete/format paths while maintaining a separate search for the pump's caller.



## 2026-12-11 handoff — public Memory Card operation map verified from original EXE

- Original `SLPS_014.65` re-extracted from the Library source archive; SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- BIOS wrapper stubs are documented in audit §7.29.1: B(32h) open at 0x80052630; B(33h) lseek at 0x80052640; B(34h) read at 0x80052650; B(35h) write at 0x80030D10; B(36h) close at 0x80052660; B(41h) format at 0x80052670; B(42h) firstfile2 at 0x80052940; B(43h) nextfile at 0x80052680; B(45h) erase at 0x80052690; A(ABh)/A(ACh) at 0x80052950/0x80052960.
- Public request edges: 0x80015D64→0x800519B8 read; 0x80015DB4→0x80051BE0 write; 0x80015C6C→0x80052138 open/create probe; 0x80015CA8 and 0x80015D28→0x80051E08 directory enumeration; 0x80015C90→0x800522A4 erase; 0x80015C40→0x800523C0 format.
- Directory enumeration calls firstfile2 through 0x800526A0→0x80052814→0x80052940 and subsequent B(43h) nextfile at 0x80051F48. Directory records are copied in 40-byte units; field meanings remain open.
- **Open:** caller-visible return status semantics; global 0x8007BCC8 indirect entry callback; completion pump 0x8005254C invocation path.
- **Next:** trace 0x8007BCC8 writer/consumer and classify public status returns. Continue a separate call-path search for 0x8005254C.
- Progress remains 75.5% aggregate / 70.8% VAB-SEQ. No font/glyph work was performed.



## 2026-12-11 handoff — directory callback dispatch traced to device-record +0x34

- 0x800526A0 scans 80-byte entries at base 0x80000150; count comes from 0x80000154. A match with non-null record+0x34 copies that callback pointer to global 0x8007BCC8 at 0x80052788.
- If no matching pointer is found, 0x8005283C is installed as fallback in record+0x34 at 0x800527A0.
- 0x8005283C reads 0x8007BCC8, updates the matched record's +0x34 field at 0x800528E8, then performs `jalr ra,v0` at 0x80052910 with A0/A1/A2 passed through.
- Exact callback identity and argument names remain open. No semantic label is assigned to the function pointer without its runtime target.
- **Next:** trace the initializer/populator for 0x80000150/0x80000154 and callback field +0x34; keep 0x8005254C's actual invocation path as a separate unresolved task.



## 2026-12-11 handoff correction — DCB table-of-tables size field

- Correction: 0x00000150 is the BIOS Table-of-Tables DCB entry. Its first dword is the DCB-array base pointer; 0x00000154 is the total byte size, **not** a count.
- The EXE computes count = size / 0x50 and iterates DCB entries with 0x50 stride. The BIOS DCB schema identifies +0x34 as the firstfile2 pointer and +0x38 as nextfile.
- This supersedes the earlier inaccurate phrase “record count from 0x80000154”. Raw EXE reads are documented in audit §7.30.
- Next: identify the BIOS-populated DCB firstfile2 pointer and actual callback target/ABI; separately continue the unresolved completion-pump invocation search.


## 2026-12-11 handoff correction — DCB compare branch polarity; card init sequence

- Retract the previous description of the DCB record selected by 0x800526A0 as a “matching” record. The original comparator 0x800405F0 returns zero for equality, while both branches at 0x80052754 and 0x800527FC test nonzero. The selected candidate is the first non-equal name in the DCB scan; its actual runtime identity and reason for this polarity remain open.
- 0x8005283C restores the saved +0x34 pointer to that first non-equal record and calls it indirectly with A0/A1/A2 preserved. This is a temporary DCB callback substitution/trampoline; the actual target identity is not proven from the EXE.
- Startup callers 0x80012B8C and 0x80012D20 enter 0x80050EE0 with A0=1. 0x80050EE0 calls 0x80052B84; that runs InitCARD2 (B4A) → StartCARD2 (B4B) → _bu_init (A70). At 0x80053194, helper 0x8002FC1C may force InitCARD2's A0 argument to zero; exact gate meaning open.
- BIOS documentation assigns DCB +0x34/+0x38 to firstfile/nextfile, with Memory Card functions A69/A6A. Psy-Q DIRENTRY matches the exact 40-byte copies: name[20], attr, size, next pointer, system[8].
- **Next:** do not assume a matched DCB; resolve runtime DCB order/name values or leave this boundary explicitly open. Continue caller-visible status mapping and separate 0x8005254C invocation-path research.
- Aggregate remains 75.5%; VAB/SEQ remains 70.8%. No glyph/font files changed.

