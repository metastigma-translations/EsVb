# Binary research status — 2026-12-08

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

## Port media compatibility target

The user has specified the target for the eventual native port: audio and video assets will not remain in PlayStation-specific media formats. The minimum target includes **MP4 with H.264 video and AAC audio**, plus **OGG audio assets**.

- Treat the PS-X EXE as the source of game-facing media semantics: resource/event IDs, lookup-table indices, play/stop/pause calls, bank/voice selection, loop boundaries, channel selection, timing and transition behaviour.
- The port must map those semantics to external modern media assets. It is not required to reproduce XA-ADPCM, VAB/VAG, STR/MDEC, or other PlayStation-specific decoding simply to play the replacement media.
- Do not infer the codec from an `.ogg` extension: OGG is a container; record whether each target file is Vorbis or Opus when the asset manifest is defined.
- Keep source-binary identifiers separate from replacement filenames. The future manifest should map original resource IDs / voice or sequence indices / call sites to replacement paths and retain any confirmed loop, gain, pan, channel, and stop/pause semantics.
- Reverse-engineer the original format only far enough to identify those mappings and timing/control rules. Do not spend the port effort implementing an XA or VAB decoder unless a separate, explicit requirement appears.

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

## Scope and public naming

This repository is a native PlayStation binary-analysis and static-recompilation workspace. Public documentation intentionally uses neutral technical terminology and does not identify the original commercial title, publisher, disc serial, or original media basename.

Original disc and firmware inputs are supplied separately and are not stored in Git. No copyrighted game payload is committed here.

## Supplied input archive

The complete user-provided archive found in the Library was inspected directly. It contains four files:

| Role | Size |
|---|---:|
| Boot executable (PS-X EXE) | 346,112 bytes |
| Main resource container | 46,120,960 bytes |
| System configuration | 68 bytes |
| CD-XA media sidecar | 189,338,396 bytes |

The XA sidecar is present in this archive; the earlier three-file inventory is superseded. The executable contains a path reference to the sidecar. Its RIFF/CDXA wrapper, sector count, subheaders, and audio coding byte are documented below. The exact playback consumer and stream scheduling remain open.

The system configuration selects the boot executable and declares TCB = 4, EVENT = 16, and STACK = 801fff00.
### Confirmed VAB header/body setup and sound-event dispatch (separate from CD-XA)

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
The native-port media requirement is to replace original audio/video payloads with modern external assets. Preserve the game's event selection, indexing, timing, looping and stop/pause behaviour; do not make decoding original PS1 media a port requirement.

- Startup routine `0x80016E6C` allocates the buffers labelled by strings at `0x8001025C` (`SSE_VH`) and `0x80010264` (`DSE_VH`), saving their pointers at `0x800665A4` and `0x800665AC`. These labels identify the buffers but their header/body roles are established by the actual calls below.
- Startup loads resource IDs 7–10 into the `BOOT_LD` work buffer and passes each result to `0x80013560`. That helper calls `0x80035330` to parse an image descriptor and `0x80031348` to submit the image transfer; these are image/VRAM upload resources, not the sound-bank transfer.
- Startup then loads resource ID 11 into `0x800665A4` (`SSE_VH`) and resource ID 12 into the `BOOT_LD` work buffer. At `0x80017028`, the actual registers are `$a0=ID11/SSE_VH`, `$a1=ID12/BOOT_LD`, `$a2=-1`.
- `0x80013C58` saves `$a1` as the body pointer; it calls `0x8004D394($a0,-1)` to open/register the header, then calls `0x8004D7F4(saved_body, vab_id)` to transfer the body, and, when the returned ID matches, calls `0x8004D8B4(1)` to signal transfer completion. It stores the VAB ID at `0x800665B0`. The sequence matches PsyQ `SsVabOpenHead` → `SsVabTransBody` → `SsVabTransCompleted(SS_IMMEDIATE)`.
- Complete-executable direct JAL xrefs to `0x80013C58`: `0x80017028`, `0x800185F8`, `0x80020CF8`, `0x8002A490`, `0x8002ABFC`. Only the startup call has been argument-traced in this checkpoint.
- `0x80020D38` dispatches a selected sound event using bank state at `0x8006659E`. Mode 0 accepts indices 0–23 and reads a two-byte parameter pair from `0x8005AA5C`; mode 1 accepts indices 0–33 and uses tables at `0x8005AA8C`, `0x8005AAD0`, and `0x8005AAF4`. It calls `0x80048974` with the selected parameters, bank handle at `0x8006659C`, and caller-supplied values. Direct callers: `0x8001BE28` and `0x8001C140`. Table-index-to-asset meanings and detailed argument semantics remain open.
- These VAB/voice operations are independent of the XA range reader and SPU CD-input path. For the port, the goal is a semantic event/index → modern-asset mapping, not a VAB/SPU decoder.

## CD-XA sidecar container and sector inventory

The sidecar begins with a 44-byte RIFF/CDXA wrapper. The RIFF size field equals file size minus 8; the data chunk contains 189,338,352 bytes, exactly 80,501 sectors of 2,352 bytes each.

Direct byte checks over all 80,501 sectors confirm:

- Every sector has Mode 2 in the header, the expected 12-byte sync sequence, and identical copies of the 4-byte subheader.
- 24,425 regular XA audio sectors use submode 0x64 (real-time, Form 2, audio), coding byte 0x01. The coding byte means stereo, 37.8 kHz, 4-bit XA ADPCM.
- 16 additional audio sectors use submode 0xE4, i.e. the same audio flags with EOF set.
- Audio file number is 1; channel numbers 0–7 are present. Regular-sector counts are 2,085; 6,287; 4,082; 3,774; 3,541; 3,339; 603; and 714 for channels 0 through 7 respectively.
- 29,260 sectors use submode 0x48 (real-time Form 1 data) on file 1/channel 1.
- 26,799 sectors have zero submode and coding bytes; their role is open. One sector carries EOF submode 0x80.

Startup routine 0x8001464C resolves the main resource container and loads resource ID 4 into 0x80065B08, then resolves the XA sidecar and stores its base sector address at 0x80066428. Helpers 0x80015578 and 0x800155A4 combine offsets from 0x80065B08 with that base address. The exact runtime consumer, read scheduling, and meaning of the Form 1 and zero-submode sectors remain open.

References: PSX Wiki, CD-ROM disc format: https://psx.wiki/hardware/cd-rom/disc-format/ ; psx-spx, CD-ROM format and XA ADPCM: https://psx-spx.consoledev.net/dev/ps1/cdr/cdromformat/ ; Microsoft CD-XA RIFF header definition: https://github.com/microsoft/Windows-driver-samples/blob/main/filesys/cdfs/cddata.c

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

### INTR interface gate behind the channel-3 data-callback registration

- Global `0x80062EA4` is initialized to point at data object `0x80062E84`. The object's first word is the diagnostic version string at `0x800127A0`: `$Id: intr.c, v 1.76 1997/02/12 12:45:05 makoto Exp # Binary research status — 2026-12-08

## Mandatory research checkpoint policy

**Never defer saving confirmed research until the end of a session.** Git is the durable working memory for this project; chat context is not.

1. Before starting a substantial new analysis block, read the current `HANDOFF.md` and `RESEARCH_STATUS.md`, verify the current `main` HEAD, and resume from the recorded next action. Do not repeat completed work.
2. As soon as one function, call chain, data structure, resource layout, or other coherent unit is confirmed, immediately update `docs/HANDOFF.md` with the exact evidence and update `docs/RESEARCH_STATUS.md` with the corresponding status/task changes. Commit both files before starting the next substantial analysis block.
3. Do not accumulate several findings in chat or private notes with the intention of writing them later. A result is not considered saved until GitHub confirms the commit SHA and the updated `main` HEAD is verified.
4. Each checkpoint must distinguish **Confirmed**, **Inferred**, and **Open**; include exact function addresses, caller/callee relationships, relevant arguments/structure offsets, evidence source, and unresolved boundaries. Never promote a guess into a confirmed fact.
5. After every commit, record its SHA and the next concrete action in the handoff. If interrupted, resume from the latest committed checkpoint, not from memory or from the beginning.
6. If a tool or connection fails, stop expanding the analysis, preserve whatever is already verified in a small checkpoint as soon as Git access returns, and report precisely what was and was not committed.

**Operational rule: checkpoint first, continue second.** No long reverse-engineering run should proceed through multiple independent findings without an intervening Git commit.

## Scope and public naming

This repository is a native PlayStation binary-analysis and static-recompilation workspace. Public documentation intentionally uses neutral technical terminology and does not identify the original commercial title, publisher, disc serial, or original media basename.

Original disc and firmware inputs are supplied separately and are not stored in Git. No copyrighted game payload is committed here.

## Supplied input archive

The complete user-provided archive found in the Library was inspected directly. It contains four files:

| Role | Size |
|---|---:|
| Boot executable (PS-X EXE) | 346,112 bytes |
| Main resource container | 46,120,960 bytes |
| System configuration | 68 bytes |
| CD-XA media sidecar | 189,338,396 bytes |

The XA sidecar is present in this archive; the earlier three-file inventory is superseded. The executable contains a path reference to the sidecar. Its RIFF/CDXA wrapper, sector count, subheaders, and audio coding byte are documented below. The exact playback consumer and stream scheduling remain open.

The system configuration selects the boot executable and declares TCB = 4, EVENT = 16, and STACK = 801fff00.
## CD-XA sidecar container and sector inventory

The sidecar begins with a 44-byte RIFF/CDXA wrapper. The RIFF size field equals file size minus 8; the data chunk contains 189,338,352 bytes, exactly 80,501 sectors of 2,352 bytes each.

Direct byte checks over all 80,501 sectors confirm:

- Every sector has Mode 2 in the header, the expected 12-byte sync sequence, and identical copies of the 4-byte subheader.
- 24,425 regular XA audio sectors use submode 0x64 (real-time, Form 2, audio), coding byte 0x01. The coding byte means stereo, 37.8 kHz, 4-bit XA ADPCM.
- 16 additional audio sectors use submode 0xE4, i.e. the same audio flags with EOF set.
- Audio file number is 1; channel numbers 0–7 are present. Regular-sector counts are 2,085; 6,287; 4,082; 3,774; 3,541; 3,339; 603; and 714 for channels 0 through 7 respectively.
- 29,260 sectors use submode 0x48 (real-time Form 1 data) on file 1/channel 1.
- 26,799 sectors have zero submode and coding bytes; their role is open. One sector carries EOF submode 0x80.

Startup routine 0x8001464C resolves the main resource container and loads resource ID 4 into 0x80065B08, then resolves the XA sidecar and stores its base sector address at 0x80066428. Helpers 0x80015578 and 0x800155A4 combine offsets from 0x80065B08 with that base address. The exact runtime consumer, read scheduling, and meaning of the Form 1 and zero-submode sectors remain open.

References: PSX Wiki, CD-ROM disc format: https://psx.wiki/hardware/cd-rom/disc-format/ ; psx-spx, CD-ROM format and XA ADPCM: https://psx-spx.consoledev.net/dev/ps1/cdr/cdromformat/ ; Microsoft CD-XA RIFF header definition: https://github.com/microsoft/Windows-driver-samples/blob/main/filesys/cdfs/cddata.c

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
## Boot executable facts

| Field | Value |
|---|---:|
| Load address | `0x80010000` |
| Entry PC | `0x80042D24` |
| Text size | `0x00054000` |
| PS-X EXE stack field | `0x801FFFF0` |

The PS-X EXE stack field differs from the `STACK` setting in the system configuration. Keep them as separate values.

## Main resource-container index

The container begins with little-endian resource records. Each record is 8 bytes: 32-bit data offset followed by 32-bit compressed size. The first payload begins at offset `0x1800`.

| Zero-based resource ID | Container offset | Compressed size |
|---:|---:|---:|
| 5 | `0x83800` | `0x8D20` (36,128 bytes) |
| 6 | `0x8C800` | `0x33D2` (13,266 bytes) |

These are on-disc compressed payload sizes, not the sizes of the expanded resources.

## Resource loading and decompression

### Call site and allocation

The executable contains labels `SCSFONT` and `W_FONT` at file offsets `0xA4C` and `0xA54`, corresponding to VAs `0x8001024C` and `0x80010254`.

At `0x80016EC4`, the code:
1. Requests a `0xF000`-byte heap buffer through `0x80013418`, passing the `SCSFONT` label in `$a1`.
2. Calls `0x800148FC` with resource ID 5 and the allocated destination.
3. Stores the destination pointer at `0x80066590`.

At `0x80016EE8`, the code similarly:
1. Requests a `0x7800`-byte buffer through `0x80013418`, passing the `W_FONT` label in `$a1`.
2. Calls `0x800148FC` with resource ID 6.
3. Stores the destination pointer at `0x80066598`.

### Helper `0x80013418`: heap allocation

Confirmed from the instructions:
- `$a0` is the requested size.
- The size is rounded to a 4-byte boundary.
- The allocator adds `0x18` bytes of block overhead and returns the usable pointer at block+0x18.
- It operates on the heap descriptor rooted at `0x80063A40`.
- The call-site `$a1` label is not read by this helper.

Therefore `0xF000` and `0x7800` are expanded-buffer capacities, not the compressed sizes in the resource index.

### Helper `0x800148FC`: indexed CD resource loader

Arguments:
- `$a0`: zero-based resource ID.
- `$a1`: destination buffer.

Confirmed flow:
1. Calls `0x80015388` to initialize the transfer/decompression state and destination pointer.
2. Looks up the resource record at `0x80063AF8 + resource_id * 8`.
3. Reads the compressed byte offset and compressed byte size.
4. Uses base disc LBA `0x80065AF8` and computes the starting LBA using `base_LBA + (resource_offset >> 11)`.
5. Converts LBA to CD position via `0x8003E33C`, then issues CD-ROM Setloc (`0x02`) and ReadN (`0x06`) operations.
6. Feeds the returned data through `0x800153C8`; this is not a plain copy. It expands the compressed stream into the supplied destination buffer, preserving decoder state across input chunks.

### Helper `0x80015388` / `0x800153C8`: LZSS-style streaming decoder

The instructions at `0x80015388` clear the 0x400-byte scratchpad window at `0x1F800000`, set the initial dictionary write cursor to `958` (`0x3BE`), store the output pointer at `0x80066450`, and reset the decoder state.

The streaming routine at `0x800153C8` maintains:
- a 1 KiB dictionary window;
- a dictionary write cursor masked to 10 bits;
- a control-bit register;
- a resumable state for literal and two-byte back-reference tokens.

The decoded token structure from the instruction flow is:
- control bit clear: copy one literal byte;
- control bit set: read a two-byte match token;
- match source index: `low_byte | ((second_byte & 0xC0) << 2)`;
- match length: `(second_byte & 0x3F) + 3` (3–66 bytes).

The source index is masked to 10 bits when the match begins. The write cursor wraps at 1 KiB. The disassembly increments the read index during a match without an evident per-byte wrap; the emulator used for the structural cross-check wraps the read index as a 1 KiB dictionary index. This read-boundary detail remains to be reconciled against hardware behaviour before using the emulator as a definitive replacement for the game's decoder.

### Expanded resource validation

A byte-accurate offline decoder using the 1 KiB dictionary model reconstructs these resource layouts:

| Resource ID | Compressed input | Expanded output | Allocated capacity |
|---:|---:|---:|---:|
| 5 | 36,128 bytes | 59,060 bytes (`0xE6B4`) | 61,440 bytes (`0xF000`) |
| 6 | 13,266 bytes | 28,660 bytes (`0x6FF4`) | 30,720 bytes (`0x7800`) |

The expanded sizes equal the terminal offsets stored in the decoded resource headers. This is a strong cross-check of the decompressed layout.

The first 16 bytes on disc are compressed-stream bytes, not the runtime font header:
- ID 5: `02 18 BB C1 38 00 00 64 CD 00 08 00 7C CE C8 C0`
- ID 6: `82 18 BB C1 38 00 00 F4 6F C4 CB 80 00 00 01 00`

After expansion, the first six 32-bit header words are:

| Resource ID | Header words (offsets are relative to expanded buffer) |
|---:|---|
| 5 | `0x18, 0x3818, 0xCD64, 0xCE7C, 0xD27C, 0xE6B4` |
| 6 | `0x18, 0x3818, 0x6FF4, 0x6FF4, 0x6FF4, 0x6FF4` |

The first word is positive (`0x18`) after expansion, so the relocation path in `0x8001E644` **does execute**: it adds the expanded resource base to the first five 32-bit offsets. The earlier conclusion based on the compressed on-disc prefix was incorrect and is superseded by this expanded-data check.

### Resource ID 6 / `W_FONT`: Resource-1 overlay consumer confirmed (supersedes EXE-only negative result)

- Startup routine `0x80016E6C` allocates a `0x7800`-byte output buffer, calls `0x800148FC` with resource ID 6, and stores the returned pointer at global `0x80066598` (`0x80016F08`).
- The earlier xref search was restricted to the PS-X EXE image and therefore missed overlay reads. Resource-1 function `0x8006DDC4` loads global `0x80066598` at `0x8006DE14`, stores the pointer at descriptor+0 in the delay slot at `0x8006DE50`, and calls `0x80085EB8`.
- Resource-1 `0x80085EB8` allocates working arrays then calls `0x80085FAC`. At `0x8008611C–0x80086140`, `0x80085FAC` reads resource dwords +0/+4 and relocates both offsets against the resource base. The original decoded resource-6 header is `[0x18, 0x3818, 0x6FF4, 0x6FF4, 0x6FF4, 0x6FF4]`; both first offsets are positive, so this relocation executes.
- Resource 1 then consumes both relocated pointers in `0x80086508`: it calls `0x8001ED68` for the two-byte input key, indexes the 16-bit glyph table, and reads the selected 26-byte bitmap. It expands 13 halfwords into 104 bytes, clears 8 bytes, and advances the cache pointer by 112 bytes.
- `0x800866A4` sequences NUL-terminated string bytes and calls the glyph decoder; `0x80086A3C → 0x80086A64` builds position/layout records. Five direct Resource-1 wrapper call sites are `0x8006C840`, `0x8006C850`, `0x8006EC98`, `0x8006EDD8`, and `0x8006F054`.
- `0x8008638C` groups pending glyphs and sends 4-word-wide, 14-row-per-glyph rectangles to `0x80031348` (LoadImage). Source stride 112 bytes matches 4 words × 2 bytes × 14 rows. The upload routine is also registered by `0x80086178` through `0x80012F94`.
- Resource 6 / W_FONT therefore has a confirmed glyph lookup, bitmap decode/cache, string-sequencing, and VRAM atlas upload path. The later textured primitive/texture-page submission and named screen for each caller remain open. Keep this Resource-1/Resource-6 path separate from the EXE/Resource-5 text pipeline.
- Full call/boundary/offset record: `docs/RESOURCE1_OVERLAY_FUNCTIONS_AND_WFONT_AUDIT_2026-12-11.md`, especially §7.

## Font table and bitmap layout

### Primary table and glyph data

For both expanded resources:
- the primary 16-bit lookup table begins at offset `0x18`;
- the primary bitmap data begins at offset `0x3818`;
- the primary table occupies `0x3800` bytes = 7,168 little-endian 16-bit entries.

Resource ID 5:
- primary bitmap region: `0x3818–0xCD64`;
- length: 38,220 bytes = 1,470 × 26 bytes;
- primary lookup table maps to 1,470 distinct glyph IDs, from 0 through 1,469.

Resource ID 6:
- primary bitmap region: `0x3818–0x6FF4`;
- length: 14,300 bytes = 550 × 26 bytes;
- primary lookup table maps to 550 distinct glyph IDs, from 0 through 549.

### Optional secondary section in resource ID 5

The decoded resource-5 header also provides:
- secondary lookup-table offset `0xCE7C`;
- secondary bitmap-base offset `0xD27C`;
- terminal offset `0xE6B4`.

The secondary lookup table occupies `0x400` bytes (512 halfword entries). It maps to 199 distinct glyph IDs, from 0 through 198. The secondary bitmap region contains 5,176 bytes: 199 × 26 bytes plus 2 trailing bytes whose role is not yet established.

In `0x8001EDF4`, the secondary table is selected only when descriptor field `+0x20` is nonzero and the computed character index is below 462. Both currently observed setup callers initialize descriptor field `+0x20` to zero, so their normal path uses the primary table. The other selector states remain possible in other callers.

### Glyph index calculation and bitmap expansion

`0x8001F1CC` parses the input text stream. It handles ASCII bytes, two-byte high-bit sequences, a special `0x8140` case, and a single-byte mapping lookup at `0x8006A8C9`.

The parser calls `0x8001EDF4` for two-byte glyphs. That routine:
1. Converts the two input bytes to a row/column index using 188 positions per lead-byte row and a trail-byte adjustment around `0x7F`. For extended lead-byte ranges it applies an additional row offset of 594.
2. Reads a 16-bit glyph ID from the selected resource lookup table.
3. Locates the source glyph at `bitmap_base + glyph_id * 26`.
4. Reads 13 little-endian 16-bit source rows (26 bytes total).
5. Extracts 12 one-bit pixels per row and expands them to 6 bytes per row, with the two source bits stored as low/high 4-bit pixel values.
6. Writes 78 bytes of expanded bitmap data, clears the following 6 bytes, and advances the destination cursor by an 84-byte glyph slot.

Thus the source glyph representation is 12 × 13 pixels, 1 bit per pixel; the runtime cache representation is 12 × 13 pixels expanded to 4-bit pixel values in 84-byte slots (78 bitmap bytes plus 6 cleared bytes).

A concrete cross-check: input pair `0x82A0` calculates lookup index 283; resource ID 5 maps that entry to glyph ID 112. Decoding the 26-byte source at `0x3818 + 112*26` produces the expected bitmap shape for that known Japanese character. This supports the Shift-JIS-like interpretation of the character mapping. The complete encoding contract still needs tests across the full supported ranges.

## Runtime glyph cache and draw records

The global at `0x80066590` is the expanded resource-5 buffer. Setup paths at `0x80016654` and `0x8001942C` load it, place it at descriptor offset `+0`, and call `0x8001E548`.

| Descriptor field | Caller `0x80016654` | Caller `0x8001942C` |
|---:|---:|---:|
| `+0` | resource ID 5 buffer | resource ID 5 buffer |
| `+4` | 128 | 160 |
| `+6` | 32 | 32 |
| `+8` | 288 | 288 |
| `+10` | 960 | 960 |
| `+12` | 256 | 256 |
| `+16` | 511 | 511 |
| `+18` | 320 | 320 |
| `+20` | 240 | 240 |
| `+0x20` | 0 | 0 |

The meanings of the numeric geometry/count fields other than their allocation use are not fully established.

`0x8001E548` allocates:
- a `0xC4`-byte runtime object at descriptor `+0x30`;
- a glyph cache of count `descriptor+4` × 84 bytes at descriptor `+0x3C`;
- a 64-byte-stride runtime record array of count `descriptor+6` at descriptor `+0x38`;
- a draw-record array of count `descriptor+8` × 44 bytes at descriptor `+0x34`.

`0x8001E644` initializes the 64-byte-stride runtime record array to `0xFF`, sets up the draw structures, and relocates the first five resource-header offsets after expansion. These 64-byte runtime records are separate heap objects; they are not the raw glyph payload records.

`0x8001E880` walks the runtime records and fills 44-byte draw records. It reads a signed halfword at runtime-record offset `+0x16`; `-1` is an unassigned sentinel. It also reads fields at `+0x02`, `+0x04`, `+0x10`, `+0x12` and `+0x14`. If the dword at `+0x38` is nonzero, it calls it indirectly with the dword at `+0x3C` as its argument.

### Confirmed deferred atlas upload and ordering-table submission

The final instructions at `0x8001EB20–0x8001EB30` in `0x8001E880` register callback `0x8001EBDC` through helper `0x80012F94`, passing the renderer descriptor as the callback argument and flags value 0.

The callback address is confirmed by the MIPS address calculation at the call site:
- `lui a0, 0x8002` forms `0x80020000`;
- `addiu a0, a0, -0x1424` produces `0x8001EBDC`.

The callback queue is a four-entry array at `0x80063A10`, with 12 bytes per entry:
- +0: callback function pointer;
- +4: callback argument;
- +8: state/flags.

`0x80012F94` finds the first unused entry, stores the callback, argument, and flags, and marks it active. Dispatcher `0x80012E94` walks all four entries and invokes the function pointer with the stored argument when the active flag is set. `0x80012D80` invokes this dispatcher as part of the drawing/update path.

The queued callback target `0x8001EBDC` is the glyph-atlas uploader documented above. It receives the renderer descriptor, batches pending glyphs into LoadImage rectangles, and calls wrapper `0x80031348`. Thus the callback is specifically the deferred atlas-upload operation; it is not the routine that iterates eight 712-byte display-state records.

At the outer drawing call site in `0x8002EA70`, the sequence is:
1. `0x8002EB24`: call `0x8001E880`, which builds text draw records and queues the `0x8001EBDC` upload callback;
2. `0x8002EB2C`: call `0x80012D80`, which dispatches the pending callback queue, including the deferred LoadImage upload;
3. `0x8002EB34`: call `0x80035250` with the display object.

`0x80035250` loads the ordering-table pointer from display-object offset `+0x10` and passes it to `0x80031690`. The latter references the diagnostic string `DrawOTag(%08x)...` at executable VA `0x80011EBC` and dispatches the pointer to graphics-backend method `+24` through the method pointer at interface offset `+8`. This is the ordering-table submission point.

The confirmed text/display sequence is:

`0x8001F1CC` text parse → `0x8001EDF4` glyph expansion → `0x8001E880` text draw-record construction + deferred callback enqueue → `0x80012D80` / `0x80012E94` callback dispatch → `0x8001EBDC` glyph-atlas `LoadImage` → `0x80035250` → `0x80031690` `DrawOTag` backend submission.

The exact primitive type and packet layout represented by the text renderer's 44-byte draw records remain open.

### Confirmed 40-byte FT4 packet setup and geometry update

Routine 0x80016268 is directly called at 0x800187E8, 0x8001884C, 0x80029D68, 0x8002AF80, 0x8002D7BC, and 0x8002E6B8. All six observed call sites pass a1=0x3F4, a2=0x100, and a3=0x7FC4.

0x80016268 initializes two banks of eight 40-byte packet entries. It calls 0x80033E30, which writes DMA tag length 9 and GP0 command 0x2C (POLY_FT4). The initializer writes UV bytes into the four vertex records, the CLUT halfword at packet offset +0x0E from local stack slot sp+0x30, and TPage at +0x16. The observed a1=0x3F4 and a2=0x100 yield TPage 0x001F (TBX=15, TBY=1, TPF=0/4bpp). Callers also load a3=0x7FC4, but 0x80016268 does not read a3; 0x7FC4 is not a verified CLUT value. The origin of the sp+0x30 halfword remains open.

0x80016448 updates eight 40-byte quad records. It writes the four vertex XY pairs at offsets +0x08/+0x0A, +0x10/+0x12, +0x18/+0x1A, and +0x20/+0x22, and copies RGB bytes to +4..+6. It selects one of two 0x140-byte banks using the result of 0x80034450 and reads eight 3-byte selector records from 0x80053590.

The outer routine 0x8002EA70 conditionally calls 0x80016448 for each of eight 0x2C8-byte display-state records, then separately calls 0x8001E880 to build text draw records, dispatches the glyph-upload callback, and submits the ordering table. This establishes that the 0x16448 quad path is separate from the text renderer's 44-byte record builder.

0x80033DA0 exchanges the high tag-length byte between two leading DMA words while preserving the low 24-bit link fields.

The previously noted routine 0x80016708 also initializes 40-byte FT4 entries, but no direct JAL reference to it was found. Its relationship to the directly referenced 0x80016268 path is not established.

These FT4 findings do not resolve the primitive type or field meanings of the text renderer's 44-byte draw records.

## Other font leads and unresolved items

- The string `MFONT` occurs at main-container offset `0x1E64`. Nearby strings include `SPSB`, `SPDB_0`, `SPDB_1`, and `LOADBUF`. Its role is open.
- Resource ID 6 / W_FONT is consumed through Resource-1 `0x8006DDC4 → 0x80085EB8 → 0x80085FAC`; `0x80086508` reads its glyph map/bitmap and builds 112-byte cache cells; `0x800866A4` sequences strings; `0x8008638C → 0x80031348` uploads atlas rectangles. The overlay also builds GP0 `0x64` SPRT packets and DR_TPAGE `0xE100023F`, links them into one of two selected OT backing sets, and calls the DrawOTag wrapper for both OTs. The runtime backend method itself and named screen uses remain open; see technical audit §§7.7–7.10.
- This confirms an in-game Japanese glyph source for the traced two-byte text path. It does not prove that no separate text path uses BIOS functions.
- BIOS function B(51h) / `Krom2RawAdd` has not been confirmed in the executable's call paths. Continue checking direct, indirect, and wrapper dispatches rather than claiming it is absent.
- The CD-XA sidecar is present in the complete Library archive. Its header and sector coding byte have been inspected directly; the runtime playback consumer and scheduling remain open. Do not infer any additional format details from the filename or extension.

### Confirmed XA stream selector table and runtime flags

- MIPS effective addresses are corrected for sign-extended `ADDIU`: the audio tables used by `0x80020D38` are at `0x8005AA5C`, `0x8005AA8C`, `0x8005AAD0`, and `0x8005AAF4`, not `0x8006AAxx`. The separate eight-entry SSE tables used by `0x80021270` are at `0x8005AB68` and `0x8005AB7C`.
- `0x800212D0` indexes 57 pairs at `0x8005ABD0` plus 57 channel bytes at `0x8005AB94`. It computes `baseLBA+(start-1)*8` and `length*8-32`, then calls `0x80014438` with selected CD-XA filter channel and the second caller argument as flags.
- The 57 descriptors are grouped by filter channel: IDs 0–13 channel 0, 14–23 channel 1, 24–33 channel 2, 34–43 channel 3, and 44–56 channel 4. Four entries (6, 9, 10, 13) have length unit 1 and therefore a computed span of -24 sectors; their semantic role is open. The 53 positive ranges lie within the first XA extent (3,120 sectors), with the highest computed end at sector 3,088.
- Cross-check against the supplied XA bytes confirms each positive range contains interleaved audio sectors for several channels and includes the channel selected by its table byte. The filter is therefore essential to selecting the intended audio substream from the multiplexed range.
- `0x80063AF0` stores selector flags. Bit `0x02` controls loop-on-end: in state 11, reaching the end increments `0x80063ADC` and restarts at state 6 when set; otherwise the state machine sends `CdlMute`, then `CdlPause`, removes the callback and clears the active flag. Bit `0x01` selects a separate `CdlSeekL` branch instead of the normal `SPUCNT.bit0` + `CdlReadS` branch; its high-level meaning remains open.
- The state machine sets `SPUCNT.bit0` immediately before `CdlReadS`; setup clears it. The examined terminal Mute/Pause path does not clear it. A different external or indirect cleanup route has not been ruled out.
- Runtime reachability is still unresolved: `0x800212D0` and `0x8001433C` have no direct callers; `0x80014438` is called directly only by the selector. See the complete 57-row table and formulas in `HANDOFF.md`.

### Confirmed STR/MDEC video plus interleaved XA audio in extents 3–5

- All 29,260 sectors previously classified as XA submode `0x48` (Form 1 data) have a 32-byte user-data header beginning with status `0x0160` and type `0x8001`, the STR/MDEC animation-sector signature.
- These sectors form three complete frame sequences in XA extent entries 3–5: entry 3 has 1,380 frames, entry 4 has 1,380 frames, and entry 5 has 584 frames. All are 304×208. Each frame's declared sector count matches the observed sector count and its offset list is complete; no incomplete frame was detected.
- The corresponding extent ranges contain 1,725, 1,725, and 730 XA audio sectors, all file 1/channel 1/submode `0x64`, coding byte `0x01`. Their positions repeat every 8 sectors as seven MDEC sectors followed by one XA audio sector. The three media sequences are therefore multiplexed A/V, not independent generic data plus unrelated audio.
- The frame counters reset independently at 1 for each extent. This supports (but does not by itself prove) three separate movie clips. Mapping them to actual scene/event IDs, determining frame rate/duration, and locating playback/skip/stop callers remain open.
- Port target remains modern MP4 (H.264 + AAC): preserve game-facing playback and synchronization semantics, not MDEC or XA decoding.

### Confirmed generic asynchronous CD data reader; video linkage open

- `0x80014E14(index, destination)` selects an 8-byte descriptor from `0x80063AF8 + index*8`, computes an LBA from `descriptor[0] >> 11` plus base `0x80065AF8`, stores `descriptor[1]` as remaining transfer length, installs `0x80014D18` as the `CdReady` callback, and enters state 6.
- `0x80014D18` handles `CdReady` status 1 and copies data from the CD sector buffer to destination RAM using `0x8003E2B8` in 0x800-byte chunks. It updates destination/remaining-length globals and ends with `CdlNop` when only the final tail remains.
- `0x80014B48` is a distinct generic CD data state machine. Its setup issues `CdlSetmode(0x0E, mode 0xA0)`, `CdlSetloc`, and `CdlReadN(0x06)`, using `CdSync` polling. Its cleanup removes the callback and sends `CdlPause`. This is not the CD-XA audio `CdlReadS` + `SPUCNT.bit0` route.
- `0x80014F18` interprets queue descriptor type 1 as raw (`0x8001479C`), type 3 as compressed/LZSS (`0x800148FC`), type 2 as raw asynchronous CD sectors (`0x80014FDC` / callback `0x80014D18`), and type 4 as a generic range request (`0x8001507C`). The queue descriptor is 8 bytes: destination pointer, u16 resource/range index, s16 type.
- `0x80015148` constructs the queue; its only direct caller is `0x80017D10`, which supplies two type-2 descriptors, not type 4. A type-4 producer and runtime path remain open.
- The reader could potentially supply MDEC data, but there is currently no verified link from the MDEC XA extents 3–5 to the reader's range descriptors or queue. Do not label this path a video player.

### Working Designs release: why the English build may expose 11 movie clips

- The English North American release is `Vanguard Bandits` (Working Designs; product ID `SLUS-01070`), corresponding to the Japanese release known as `Epica Stella`.
- The Working Designs in-game unlock structure documents the normal opening plus nine alternate opening-movie bloopers. The nine bloopers unlock across story-route completions: Ruin unlocks normal and Bloopers 1–3; the Sadira Empire route unlocks Bloopers 4–8; the bad Kingdom ending unlocks Blooper 9. A contemporary-style fan guide describes the blooper variants as changing the opening-song lyrics; Blooper 9 changes the whole theme/song performance.
- The walkthrough reward list also names a separate `Introduction movie` in the Ruin-branch unlock set. This gives a plausible logical accounting of 11 movie entries: normal opening + Bloopers 1–9 + Introduction movie.
- **Important boundary:** this is a strong explanation of the 11 logical movie entries, not yet a byte-level proof that the US disc has exactly 11 independent MDEC streams. The current supplied archive is the Japanese `Epica Stella` set only; its confirmed XA payload has three MDEC sequences. To prove the US physical-file/sector layout, inspect the actual `SLUS-01070` disc image and compare its XA extents, MDEC frame headers, and movie-selection tables. Do not infer the physical layout from the unlock list alone.
- References: [Vanguard Bandits walkthrough — route rewards and Bloopers 1–9](https://gamefaqs.gamespot.com/ps/199182-vanguard-bandits/faqs/9149); [RPGClassics Vanguard Bandits shrine — Opening Movie option and lyric changes](https://shrines.rpgclassics.com/psx/vanguard/starting.shtml); [GameFAQs release data — US Working Designs release / SLUS-01070](https://gamefaqs.gamespot.com/ps/199182-vanguard-bandits/data).

### Audio localization comparison and North American XA extras

- Two major vocal tracks have distinct English performances and lyrics, not merely dubbed dialogue: `Believe My Heart` (Yuko Nagashima / Kōji Niikura in Japanese; Jennifer Stigile / Victor Ireland in English) and `Together` (Ai Maeda / Chiyomaru Shikura in Japanese; Shiya Almeda / Victor Ireland in English). Their compositions remain by Kōji Niikura and Chiyomaru Shikura respectively.
- `Tomorrow to Start` remains credited to Yukiko Mannaka with Chiyomaru Shikura lyrics and Masafumi Takada composition; no separate English vocal/lyric credits were found. Treat retention of the Japanese vocal as probable, pending direct audio comparison.
- The Japanese 34-track OST includes the vocal/short versions and the same main instrumental score. A 36-file game-rip list includes both Japanese and English versions of `Believe My Heart` and `Together`. No evidence found for a wholesale re-composition of the background score.
- The fan-maintained XA list for the North American release identifies: `Believe My Heart (Blooper version)`, `The Final Battle`, `2nd Title Screen Theme`, `Promotional Video Song`, `Tomorrow`, and `Bells`. These are unverified labels for separate audio items. The earlier parenthetical claim that `The Final Battle` is `Together` with Faulkner/Bastion dialogue is withdrawn; the user confirms that none of the 11 video entries contains spoken commentary/dialogue. Exact mapping to BIN XA audio IDs 5–17 remains open.
- The user screenshot shows 13 XA audio objects `[5]–[17]` and 11 video objects `[18]–[28]`. Their displayed durations are recorded in HANDOFF; ID-to-track mapping remains open.
- English guide unlocks: Cecilia Empire → Believe/Together/The Battle/Tomorrow; good Kingdom ending → Ballad/Fanfare/Bells; Ruin → normal opening + Bloopers 1–3 + Introduction Movie; Sadira Empire → Bloopers 4–8; bad Kingdom → Blooper 9.
- A contemporaneous mini-FAQ says the Japanese version's advertisement-style second opening was omitted in the English release. The US 11-video count is consistent with normal opening + Bloopers 1–9 + Introduction Movie, but individual XA video IDs still require frame-level matching.

### Correction: no character speech/commentary in the 11 videos

- Withdraw the earlier description of `The Final Battle` as the `Together` theme with Faulkner/Bastion dialogue; it was not verified and was incorrectly attached to the video content.
- User has watched all 11 North American BIN video entries and confirms there is no spoken commentary or character dialogue in any of them.
- `The Final Battle` remains only an unverified fan-list label for an XA audio item. Do not describe it as speech or map it to one of the videos without separate evidence.

### User-verified US video comparison: visuals largely unchanged, vocals differ

- The user watched all 11 video entries in the North American BIN. Their direct observation is that the visual footage is essentially the same; the principal difference is the vocal performance/audio.
- This supersedes any inference that the 11 entries necessarily represent substantially different visual scenes. Do not spend further effort classifying the XA audio IDs or mapping each clip to a song until the user resumes that task.
- Current practical priority is the vocal/audio differences, not reclassifying the visual footage.

## 2026-12-09 checkpoint: VAB caller contexts and resource-group selector

**Confirmed from the supplied archive and executable disassembly:**

- VAB header magic `70 42 41 56` occurs at resource IDs 11 (`0x1420) bytes), 13 (`0x3A20)) and 420 (`0x3E20)); their paired body resources are 12 (`0x6340)), 14 (`0x53360)) and 421 (`0x51190)). Resource IDs 413–415 do not begin with this VAB signature.
- `0x800210C8(index)` reads a 16-bit base ID from runtime table `0x8005AB28 + 2*index`, writes `{base, base+1, base+2}` at scratch global `0x80066678`, and returns the triplet pointer. Its direct callers: `0x800185B8` (index from `lhu 8($s3)`), `0x8002A450` (index 3), `0x8002ABBC` (index 0). The source table is static executable data at VA `0x8005AB28` (file offset `0x4B328`); its 32 halfwords are [422, 424, 426, 428, 422, 422, 422, 430, 432, 434, 436, 438, 440, 442, 444, 446, 448, 450, 452, 454, 456, 458, 460, 462, 464, 466, 468, 470, 472, 474, 476, 477]. The output triplet is written to runtime scratch `0x80066678`.
- The object-owned VAB path `0x80017D3C` is reached by `0x80019B8C → 0x80017530 → 0x80017650`. It selects the triplet from `$s3+8`, loads triplet[0] compressed and triplet[1] raw, computes the header pointer as `buffer + 4*word[buffer+4]`, then calls `0x80013C58(header, body, -1)`. Returned handle stored at object `+0x13C6`; `0x80013CC8` result stored at `+0x13C4`; resources 476 and 477 loaded afterward.
- `0x8002A3C0` (caller `0x80029C08`) selects raw resource 414 for selector values 12–22 and 36–43, 415 for values >=46, otherwise 413. It also opens a triplet-selected VAB from `0x800210C8(3)` and stores its handle at object `+0x0C`.
- `0x8002AB70` (called from `0x8002AA90` in `0x8002AA0C`, called by `0x8002A81C`) loads resource 417 and a VAB pair selected through `0x800210C8(0)`; handle stored at object `+0x12`. It is independent of the global DSE handle.
- `0x80020D38` direct callers are `0x8001BE28` and `0x8001C140`; each passes a computed `$s7` event index and default-volume sentinels `-1,-1`. At `0x8001BE28`, the index originates from a per-event stack lookup (`0x8001BDE0–0x8001BDEC`), not a literal.
- `0x80020C50` is called with mode 1 at `0x8001759C` and mode 0 at `0x8002790C`; the resource pairs are 13/14 and 420/421, respectively.

**Inferred:** `0x800210C8` selects a group of consecutive resource IDs; `0x80020D38` selects a voice event inside the currently active DSE bank. They are separate ID domains.

**Open:** semantic mapping of resource groups and voice-event indices to actual audio payloads; determine where triplet[2] is consumed; establish the roles of resources 413–415, 417, 476 and 477. No audio filenames are assigned from resource IDs alone.

## 2026-12-09 checkpoint: XA callback queue and command-state flow

**Confirmed from executable instructions:**

- `0x80014438` initializes start/end/current LBA globals `0x80063AD0`, `0x80063AD4`, `0x80063AD8`, filter channel `0x80063AE8`, flags `0x80063AF0`, loop counter `0x80063ADC`, phase `0x80063AE4`, and active flag `0x80063AE0`. It calls `0x80047384` and `0x80014598(112)` during setup.
- It registers `0x80013F88` via `0x80012F1C` in queue `0x800639E0`, a four-entry array with 12-byte `{function,arg,flags}` records. Passing `$a2=1` sets flags to 3 (active and persistent). Generic dispatcher `0x80012E94` invokes active entries by `jalr`; `0x80013AE4` calls it with queue `0x800639E0`. A separate queue `0x80063A10` is passed to the same dispatcher by `0x80012D80`.
- The scheduling/incoming-call root for `0x80013AE4` is not established: no direct `JAL` caller or literal pointer to it was found. The callback machinery is statically linked, but end-to-end XA playback reachability is not yet proven.
- `0x80013F88` is a 27-phase CD-ROM state machine. It reads phase `0x80063AE4`, response status from `0x8003DE74`, and dispatches through the table at `0x8001002C`. Confirmed command sequence includes `CdlSetmode(14, 0xC8)`, `CdlSetfilter(13, {1, channel})`, `CdlDemute(12)`, `CdlSetloc(2)`, `CdlReadS(27)`, `CdlGetlocL(16)`, and terminal `CdlMute(11)` followed by `CdlPause(9)`. The flag-bit-0 route uses `CdlSeekL(21)` instead of `CdlReadS`.
- At the stream boundary, flag bit 1 loops back to phase 6 and increments `0x80063ADC`; otherwise the phase machine waits through Mute/Pause and removes `0x80013F88` using `0x8001300C`, then clears `0x80063AE0`. The stop helper `0x80014560` performs callback removal + Pause + active clear but has no direct caller.
- The command names and numeric codes match PsyQ Run-Time Library Reference Table 10-1: https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=677.
- Static reachability: `0x80014438` has one direct caller (`0x80021338`) inside `0x800212D0`; `0x800212D0` and alternate setup `0x8001433C` have no direct `JAL` callers.

**Inferred:** persistent callback registration plus phase polling, `CdlReadS`, `CdlGetlocL`, and loop handling form the intended XA stream scheduler.

**Superseded by the next checkpoint:** the scheduling root for `0x80013AE4` is the event-4 callback registered by `0x80013088`. Remaining open: identify any indirect caller of `0x800212D0`, resolve external SPUCNT cleanup, and locate any non-direct path to `0x8001433C`.
## 2026-12-09 checkpoint: XA service callback registration and SPUCNT writes

**Confirmed:**

- Boot entry `0x80042D24` calls initialization routine `0x80012B14`; that routine calls `0x80013088` at `0x80012B54`. A second initialization path calls the same routine at `0x80012CE8`.
- `0x80013088` clears all four callback flags in both `0x80063A10` and `0x800639E0`, then passes callback pointer `0x80013AE4` to `0x800421C0`. Wrapper `0x800421C0` invokes the platform interface method at object offset `+0x14` with arguments `{event/type=4, callback=0x80013AE4}`. The label/cadence of event 4 remains unknown.
- `0x80013AE4` dispatches queue `0x800639E0` by calling `0x80012E94` and increments `0x8005354C`; the only other EXE read (`0x80017554`) masks this counter with `0x1FF` and uses it as a loop bound before the mode-1 DSE-bank switch. Ordinary frame/update code `0x80012D80` separately dispatches queue `0x80063A10`. The event cadence is unknown, and no producer for range setup `0x800212D0` is established.
- Flag writes: `0x80063AF0` receives caller flags at `0x800143F4` or `0x800144B0`; `0x800144E8` clears bit 0 at `0x80014508`. Bit 1 is read at `0x80014224` for looping. Active flag `0x80063AE0` is set at `0x80014410` / `0x800144CC`, set to 2 at `0x80014318`, and cleared at `0x800142E0` / `0x8001458C`. Phase `0x80063AE4` is set by the state machine at `0x80014320`, reset by setup at `0x800143E8` / `0x800144A4`, and adjusted by helper `0x800144E8` (phases 26→7 and 25→5); `0x80014550` sets phase 20.
- `0x80047384` generates a `0x200` operation for `(a0=0,a1=0)` and calls `0x800501A4`, which performs read-modify-write on SPUCNT at `*(u32*)0x800631E8 + 0x1AA = 0x1F801DAA`: `a2=1` sets bit 0; `a2=0` clears it. Its only direct call sites are `0x80014124` (set immediately before `CdlReadS`), `0x800143C4` and `0x80014480` (both setup clears).
- Normal state-machine termination (`CdlMute` → `CdlPause` → callback removal → active clear) and stop helper `0x80014560` (callback removal → `CdlPause` → active clear) do not call the SPUCNT clear helper. No code-side bit-0 clear is present in those paths.

**Inferred:** event 4 is the periodic/service trigger for the `0x800639E0` callback queue, but its exact timing is not proven. Because the start path explicitly sets SPUCNT bit 0 and the examined stop paths do not clear it, do not assume it is disabled by Mute/Pause alone.

**Open:** identify event 4; find runtime/indirect entry to `0x800212D0`; determine whether external service or hardware cleanup clears SPUCNT after a stopped/failed stream; find any non-direct caller of `0x8001433C`.
## 2026-12-09 checkpoint: internal callback-slot manager behind `0x80013AE4`

**Confirmed:**

- `0x80042360` installs internal function `0x80042BAC` as interface method `+0x14` on the object referenced by `0x80062EA4`. Thus `0x800421C0` is a wrapper around this internal callback-slot registration method.
- `0x80042BAC(index, callback)` stores callbacks in the eight-entry table at `0x80062EF8 + 4*index`. It updates the control word addressed by `*(u32*)0x80062EF4`, setting slot-enable bit `index+16` plus `0x00800000` for registration; callback 0 removes the slot and clears its enable bit.
- `0x80013088` therefore registers `0x80013AE4` in local slot 4, rather than proving a BIOS event named/type 4. Previous generic 'platform event/type 4' wording is superseded.
- `0x800429E0` zeroes the eight-entry table/control word and registers `0x80042A2C` in slot 3 through wrapper `0x80042160` (`$a0=3`). `0x80042A2C` reads pending bits 24–30 from the control word; for each pending slot 0–6, it clears the pending bit and invokes the corresponding handler by `jalr`.
- The callback layers are: local slot 4 → `0x80013AE4` → queue dispatcher `0x80012E94(0x800639E0)`; local slot 3 → `0x80042A2C` → pending-bit scan and callback execution. The producer of pending bit 28 and the trigger for slot 3 are not established.
- Globals `0x80062EA4` and `0x80062EF4` are read as interface/control pointers, but no direct initializer/store to either was found in the PS-X EXE.

**Inferred:** the slot mechanism is an interrupt/event callback layer because handlers are gated by pending high-byte bits and their corresponding lower enable bits. The precise upstream event source and cadence remain unknown.

**Open:** source of pending bit 28, trigger for slot 3, initialization of the two global pointers, and the still-unresolved game-facing caller/indirect entry for `0x800212D0`.
## 2026-12-09 correction: XA callback queue is dispatched by DMA4/SPU IRQ

**Confirmed:**

- EXE data initializes `0x80062EA4 = 0x80062E84`, `0x80062EA8 = 0x1F801070` (`I_STAT`), `0x80062EAC = 0x1F801074` (`I_MASK`), `0x80062EB0 = 0x1F8010F0` (`DPCR`), and `0x80062EF4 = 0x1F8010F4` (`DICR`). This corrects the earlier claim that the pointer globals lacked an EXE initializer.
- `0x80042160` calls the interface method at `+0x08` (`0x8004256C`), which updates CPU IRQ handlers at `0x80061E20 + 4*index` and `I_MASK`. `0x800421C0` calls the method at `+0x14` (`0x80042BAC`), which updates per-DMA handlers at `0x80062EF8 + 4*channel` and the DICR enable mask.
- During interrupt subsystem initialization, `0x800429E0` clears the eight-entry DMA callback table and DICR, then registers `0x80042A2C` as the CPU IRQ3 (DMA-controller) handler by calling `0x80042160(3, 0x80042A2C)`. `0x80042A2C` tests DICR channel flags 24–30, acknowledges each pending flag, and invokes the matching per-channel callback.
- Boot initialization `0x80013088` registers `0x80013AE4` for DMA channel 4 via `0x800421C0(4, 0x80013AE4)`. It enables DICR bit 20 (DMA4 mask) and bit 23 (master enable); DMA4 completion is flagged at bit 28. DMA channel 4 is the SPU channel.
- `0x80013AE4` is the DMA4 completion callback and dispatches queue `0x800639E0`. `0x80014438` inserts the XA range state callback `0x80013F88` into that queue. Thus the range-state machine is advanced from the DMA4 completion callback path; this is distinct from the direct CD-ROM XA → SPU CD-input audio route controlled by `CdlReadS` and `SPUCNT.bit0`.
- Hardware references: PS1 DICR bit map and channel assignments: https://psx-spx.consoledev.net/psx-spx.pdf#page=119 ; DMA4 = SPU: https://psx-spx.consoledev.net/dev/ps1/system/dmachannels/ .

**Inferred:** DMA4 completion provides the callback dispatch point for the pending range-state work. The exact DMA4 transfer/game action that triggers each callback during normal play is not identified yet.

**Open:** concrete DMA4 transfer producers and their relationship to the queued XA state machine; caller/indirect entry for `0x800212D0`; possible external SPUCNT bit-0 clear on stop/error; non-direct entry to `0x8001433C`.
## 2026-12-09 checkpoint: VAB body upload is a confirmed DMA4 producer

**Confirmed from direct call sites and disassembly:**

- `0x80013C58` calls `0x8004D7F4` for VAB body transfer. `0x8004D7F4` calls `0x80050074(0)` to clear transfer-state global `0x80063204`, then calls `0x8004FFB4`; `0x8004FFB4` has its only direct caller at `0x8004D864` and its only direct transfer-helper call at `0x8004FFDC` to `0x8004E2A8`.
- `0x8004E2A8` checks `0x80063204`; with the VAB path's cleared value, it invokes `0x8004E028` operations 2, 1, 3. Operation 3 programs DMA4 MADR/BCR/CHCR through `0x800631EC`/`0x800631F0`/`0x800631F4`, with source body pointer and size. This is a normal VAB body-transfer path, not only the optional `0x8004FC44` upload branch.
- After the body transfer, `0x80013C58` calls `0x8004D8B4(1)`; `0x8004D8B4` calls `0x800500A4(1)`, which polls BIOS B(0x0B) `TestEvent` using handle `0x80063170`. That event was opened as class `0xF0000009`, spec `0x20`, mode `0x2000`. This BIOS SPU event wait is separate from the DMA controller's channel-4 completion callback.
- The DMA4 completion path dispatches `0x80013AE4` → queue `0x800639E0`; the XA state-machine callback `0x80013F88` is inserted in that queue by `0x80014438`. VAB body transfers therefore provide a confirmed DMA4 completion source for advancing already-queued XA state work.
- Optional `0x8004FC44` remains separate: it is only called by `0x8004F264` and is guarded by input record `+4` bit `0x100`; current known direct callers do not prove that bit is supplied. `0x8004E32C` also contains operation-3 code but has no direct caller.

**Inferred:** VAB bank loads can drive the DMA4 callback queue and thereby advance the CD-XA range state machine when it has been queued. The game-side schedule and selector that starts an XA range are still not identified.

**Open:** caller/indirect entry for `0x800212D0`; persistence/removal timing of the queued XA callback across VAB transfers; out-of-line SPUCNT bit-0 cleanup; any non-direct caller of `0x8001433C`.
## 2026-12-09 checkpoint: nearby indirect dispatch tables do not reference XA selector

**Confirmed:**

- Full code scan found no direct `JAL`, `J`, or conditional-branch target to `0x800212D0`, and no literal absolute pointer to that address in the loaded EXE.
- `0x8001ACF4` is a two-level `jalr` dispatch through the static 10-entry pointer table at `0x8005A7B4`; its subtables at `0x8005A724`–`0x8005A7A8` contain pointers to handlers in `0x8001Axxx` / `0x8001Exxx`, not `0x800212D0`.
- `0x8001EA90` is the deferred text-render callback dispatch using runtime-record fields `+0x38/+0x3C`, previously documented separately.

**Inferred:** the inspected local action/audio dispatch table is not the missing XA selector caller. `0x800212D0` may be dormant or entered through a runtime/host path not represented by direct in-EXE branches.

**Open:** inspect other state/event tables or callback registrations for `0x800212D0`; continue the XA callback lifetime and SPUCNT cleanup work.
## 2026-12-09 checkpoint: XA state callback persistence and removal

**Confirmed:**

- Queue registration at `0x80012F1C` with `$a2=1` stores flags `3` in callback record `+8`, meaning active + persistent.
- Dispatcher `0x80012E94` invokes active callbacks by `jalr`; after invocation it preserves any record with flag bit 1 set. Thus `0x80013F88` remains queued across successive DMA4 completions and is stepped by each `0x80013AE4` callback while registered.
- `0x8001300C(0x80013F88)` clears the matching callback record's flag word. It is called by the normal state-machine terminal phase 24 and by stop helper `0x80014560`.
- Setup routines `0x8001433C` / `0x80014438` register only when `0x80063AE0==0`, then set that active state to 1. State-machine phase 26 changes it to 2, but does not itself remove the persistent callback.

**Inferred:** XA state advances in DMA4-completion context rather than a free-running frame loop. The exact frequency depends on DMA4 completion traffic.

**Open:** identify the runtime owner that observes active state 2 and stops/removes the XA callback; locate the caller of `0x800212D0`; determine SPUCNT bit-0 teardown outside the two known stop helpers.
## 2026-12-09 checkpoint: direct XA selector calls found in container resources

**Confirmed from raw `EPICA.BIN` payload instructions:**

- Extended the xref scan beyond the base EXE to the code-bearing entries in the `EPICA.BIN` container directory. The directory has 768 slots (IDs 0–767), of which 703 have nonzero offset/size pairs. Seven direct `JAL 0x800212D0` sites exist in code-bearing payloads: five in resource 1 (`+0x03EAC`, `+0x18248`, `+0x18304`, `+0x19BDC`, `+0x19D28`) and two in resource 3 (`+0x09BE4`, `+0x0F1AC`). The 292-record count belongs to the internal extent table in resource ID 4, not the container directory.
- Argument values include resource-1 literal selector indices 36, 52, and 56, runtime event/state-derived byte indices, and one resource-3 stack-derived halfword index. `$a1` flags are 1 at six observed sites and 0 at the resource-3 stack-index site.
- Eight direct `JAL 0x8001433C` sites also occur in payload resources 0–3: two in resource 0, two in resource 1, one in resource 2, and three in resource 3. This supersedes the earlier base-EXE-only statement that the alternate extent setup had no caller.
- Adjacent instructions call known base-EXE routines such as `0x80014618`, `0x800144E8`, `0x80014550`, `0x80014598` and the DSE voice dispatcher `0x80020D38`, supporting the MIPS-code interpretation of these resource regions.

**Inferred:** resource IDs 0–3 contain overlay/code-bearing material that can call fixed-address base-EXE helpers. Exact loading/placement is not yet demonstrated.

**Open:** identify the loader and runtime base for the code-bearing parts of resources 0–3; resolve dynamic selector-index sources; map ranges to audio events; trace the state-2 completion owner and callback teardown.
## 2026-12-09 checkpoint: state-2 handling in code-bearing overlays is a rearm, not callback removal

**Confirmed:**

- `0x80014618` returns active-state global `0x80063AE0` unchanged.
- Resource 1 polls this getter until state 2 after selector indices 36 (`+0x18248`), 56 (`+0x19BDC`) and 52 (`+0x19D28`), then calls `0x800144E8` at `+0x182AC`, `+0x19C10` and `+0x19D5C` respectively.
- `0x800144E8` clears `0x80063AF0.bit0`, changes phase 26→7 or 25→5, and sets active state back to 1. It does not remove the persistent callback or alter `0x800639E0`.
- Resource 0 and resource 1 also call this rearm helper after polling state 2 from alternate extent setup `0x8001433C`.
- Callback removal is a separate operation: `0x8001300C(0x80013F88)` is called in terminal phase 24 or by stop helper `0x80014560`. No direct call to `0x80014560` was found in payload resources 0–3.

**Inferred:** flags bit 0 selects a one-shot `CdlSeekL` stage; after state 2, the overlay acknowledges it by calling `0x800144E8`, which clears bit 0 and resumes at phase 7 / `CdlReadS` (or phase 5 for the alternate phase-25 route).

**Open:** resource-2/3 end/rearm paths; script/event mapping for dynamic selector indices; which events eventually reach terminal phase 24 and remove the callback. Fixed overlay base for resources 0–3 is confirmed below.
## 2026-12-09 checkpoint: resource 0–3 fixed-base overlay loading confirmed

**Confirmed from EXE data, direct loader calls, and payload bytes:**

- The fixed destination address stored at `0x80010000` is `0x8006BDB8`. The four-entry resource selector at `0x800100B8` is `[0,1,2,3]`.
- `0x80014748(index,destination)` selects a resource ID from that table and forwards it to raw loader `0x8001479C`; it does not use the LZSS loader `0x800148FC`.
- Overlay state dispatch `0x80015DE0` obtains a selector through `0x80013AD4(0x80010104)`, bounds it to 0–12, then indexes the 13-entry handler table at `0x800101D4`. Handler paths load resource IDs 1–3 into `0x8006BDB8` and call entry points within those images. Other callers load resource 0 and execute its mapped entries.
- Verified loaded entry points: resource 0 → `0x800893EC` / `0x800811E0` / `0x8008D484` / `0x800869C0`; resource 1 → `0x800736A0`; resource 2 → `0x8006C6D0`; resource 3 → `0x80074B18`, `0x80070A24`, `0x800700B0`, `0x8007FC38`, `0x80074578`, `0x8007557C`, `0x800748DC`. Each maps to an in-bounds code offset in its matching raw payload and begins with a MIPS stack prologue.
- Seven direct selector calls to `0x800212D0` map to runtime addresses: resource 1 `0x8006FC64`, `0x80084000`, `0x800840BC`, `0x80085994`, `0x80085AE0`; resource 3 `0x8007599C`, `0x8007AF64`.
- Eight direct calls to `0x8001433C` map to runtime addresses: resource 0 `0x80077868`, `0x800889D0`; resource 1 `0x8006D0BC`, `0x8007B0C4`; resource 2 `0x8006E020`; resource 3 `0x80075900`, `0x80075970`, `0x800800CC`.

**Inferred:** the four resources are code overlays sharing the fixed destination base. Loading another ID likely replaces the prior image, but ownership/lifetime still needs a caller-level trace.

**Open:** state-2/terminal handling in resources 2–3; map dynamic selector indices to XA ranges and audible content; establish any SPUCNT bit-0 clear external to the known stop routines.
## 2026-12-09 checkpoint: overlay XA stop path reaches terminal phase 24 and removes callback

**Confirmed from the phase machine and resources 0–3:**

- `0x80014550` only sets phase 20. The XA callback then waits for CD status `Complete` (2) or `DiskError` (5), enters phase 21 (`CdlMute`, command 11), waits, enters phase 23 (`CdlPause`, command 9), waits through phase 24, removes itself with `0x8001300C`, and clears `0x80063AE0` to zero.
- Eleven overlay call sites to `0x80014550` were inspected: two in resource 0, one in resource 1, three in resource 2, and five in resource 3. Every site polls `0x80014618` until active state zero before continuing.
- Resource 2 +`0x02238` does a voice event via `0x8002124C`, then stops XA and waits for zero before starting an extent via `0x8001433C` using index/range data from `0x80070764`.
- Resource 3 +`0x09B08` and +`0x09B68` stop the prior range before calling `0x8001433C` with table-derived extent data. Resource 3 +`0x09BC8` stops the prior range and then calls `0x800212D0(stack_index, 0)` at runtime VA `0x8007599C`.
- Resource 3 +`0x09748` stops XA before object-owned VAB operations; +`0x143A8` stops XA and then removes a separate overlay callback at `0x80075E64`.
- The phase-20 stop sequence does not call the SPUCNT bit-0 clear helper. It confirms Mute/Pause + callback removal, not SPUCNT disable.

**Inferred:** resource overlays serialize range ownership by stopping and draining the active XA state machine before switching to another range/extent.

**Open:** map the selector/extent indexes and filter channels to XA sidecar data and logical audio events; establish SPUCNT bit-0 cleanup outside the confirmed stop path; trace the resource-3 timed `0x800144E8` rearm to its initiating request.
## 2026-12-09 checkpoint: joined XA selector table to physical sidecar sectors

**Confirmed:**

- Added `docs/XA_SELECTOR_MANIFEST.md`, joining all 57 selector records from EXE addresses `0x8005ABD0` / `0x8005AB94` to actual `STELLA.XA` sector counts, sidecar byte offsets, and the seven extent records from resource ID 4.
- All 57 selector rows target extent 0 `[0,3120)`. 53 rows have positive spans; 6, 9, 10 and 13 yield -24 and are retained as invalid/sentinel rows. Maximum positive end is sector 3,088.
- Direct sidecar scan counts 1,459 audio sectors across the configured selector channels: channel 0=205, 1=239, 2=348, 3=350, 4=317.
- Fixed direct caller sites from resource 1 map to selector 36/channel 3 (`0x80084000`), 52/channel 4 (`0x80085AE0`), and 56/channel 4 (`0x80085994`); all pass flags 1 (seek stage). Exact sidecar windows: 36 `[584,976)`, 52 `[1944,2112)`, 56 `[2760,3024)`.
- Selector 52's single EOF-marked sector is channel 0 at sidecar sector 1984; selected channel 4 has 21 regular audio sectors. The EOF is not the selected channel's terminal marker.
- Seven direct selector call sites from resource 1 and 3, including the three fixed IDs and four dynamic indices, are listed in the manifest with runtime VAs and arguments.

**Inferred:** the selector table describes filtered substreams within the first multiplexed XA extent; the channel filter extracts the configured channel from sectors containing several audio channels.

**Open:** dynamic selector-index-to-script/event mapping; resource-ID-4 extent callers 1–6 and their video/audio content; `SPUCNT.bit0` stop/error cleanup; resource-3 timed rearm.
## Next research tasks

1. Trace dynamic selector indices at overlay runtime VAs `0x8006FC64`, `0x800840BC`, `0x8007599C`, and `0x8007AF64` back to their script/event records; preserve unknown labels rather than guessing.
2. Map the eight overlay callers of `0x8001433C` to exact resource-ID-4 extent entries and inspect matching MDEC/Form-1 and XA audio content in extents 1–6.
3. Determine whether any external CD/SPU/IRQ completion route clears `SPUCNT.bit0` after the phase-20 stop sequence; current code-side path shows Mute/Pause/removal but no bit clear.
4. Trace the resource-3 timer/update call to `0x800144E8` and establish which XA request/phase it rearms.
5. Establish the primitive type and packet layout used by the text callback's `0x80016448` path; do not infer it from the separate `0x80016708` initializer.
6. Decode the text renderer's 44-byte draw records and trace their actual UV, CLUT, and TPage fields to their sources. The confirmed FT4 TPage/CLUT values belong to the separate 40-byte graphics path, not to the text renderer.
7. Determine whether the separate FT4 packet initializer `0x80016708` participates in text rendering; its call relationship is currently unproven.
8. Resource ID 6 / W_FONT's glyph table, bitmap decoder, 112-byte cache cells, string sequencer, and LoadImage VRAM upload are confirmed in Resource 1. Continue with the later textured primitive/texture-page submission and identify which of the five callers correspond to each named screen/message. Do not re-open the disproved EXE-only 'no consumer' conclusion.
9. Identify the role of `MFONT` and the optional secondary section in resource ID 5.
10. [CLOSED 2026-12-09] LZSS source and destination indices wrap modulo 1 KiB per copied byte; exact instruction and output-length validation are recorded in the later checkpoint.
11. Continue the BIOS B(51h) / `Krom2RawAdd` call-path search.
12. Keep the `CdReady` Form-1 ring (`0x80040F14` → `0x80041370`) separate from the confirmed CD-ROM XA `CdlReadS`/SPUCNT.bit0 route. Determine whether any of the Form-1 extents have a distinct downstream consumer.

## Evidence discipline

Use three labels:
- **Confirmed** — directly read from archive bytes or supported by executable instructions.
- **Inferred** — supported by control/data flow but not fully validated.
- **Open** — not established.

No gameplay-completeness percentage is assigned at this stage. This is binary/resource research progress, not a playable-build percentage.

## 2026-12-09 checkpoint: dynamic XA selector sources partially resolved

**Confirmed:**

- Resource-1 VA 0x8006FC64 and resource-3 VA 0x8007AF64 are the opcode-3 handlers in their respective 36-entry command dispatch tables. The command records have a 32-byte stride; byte 26 is the opcode and signed byte 27 is passed to 0x800212D0. Both calls pass flags 1. The runtime command arrays and their event owners are not yet identified.
- Resource-1 VA 0x800840BC selects through the first nine bytes at 0x80097BAC using the halfword field at global-object offset 0x13B4 (global pointer at 0x80066628). Observed lookup bytes are [23,23,23,29,50,54,31,49,52]; these join to manifest channels/ranges in docs/XA_SELECTOR_MANIFEST.md. The lookup site has no local bounds check; field meaning and valid domain remain open.
- The 0x80013B4 field is written by boot-EXE sites 0x8001A9E8, 0x8001AACC and 0x8001B8E0 from helper return values, and by resource-1 sites 0x80094D64 and 0x80094F98 with constant 4. Helper return producers and full field semantics remain open.
- Resource-3 VA 0x8007599C is not dynamic on the traced path. Its containing 312-byte frame starts at 0x8007557C; [sp+0x94] is zeroed at 0x8007569C and has no other store in that function before the call. Its argument is therefore selector 0, with flags 0. The dispatch table at 0x8006CF20 routes slot 2 to the handler at 0x80075980 that issues the call.
- Selector 0 maps to channel 0, sidecar sectors [0,72), and 9 selected-channel audio sectors. The lookup selector values and their sidecar windows are recorded in the manifest.

**Inferred:**

- The two opcode-3 call sites are instances of the same runtime command-record format in separate overlays. Their operand values are likely event/action parameters, but their names and originating script records must not be inferred until the command arrays are recovered.

**Open:**

1. Locate the runtime 32-byte command-record arrays feeding resource-1/resource-3 opcode-3 handlers; map operand bytes to concrete records and event owners.
2. Establish the valid range and semantic meaning of global-object field 0x13B4; trace results of 0x8007DC90 and 0x8007EAE0 to their producers.
3. Map the eight overlay callers of 0x8001433C to resource-ID-4 extent entries and inspect extents 1–6.
4. Determine whether external CD/SPU/IRQ cleanup clears SPUCNT.bit0 after the phase-20 stop path, and trace the resource-3 timed rearm.

Manifest update commit: 029113e1a554203f7e6a844d7259a3268a03847c.

## 2026-12-09 checkpoint: XA command-record buffer addresses and update slots recovered

**Confirmed:**

- Resource-1 interpreter `0x8006F53C` uses stream slot `a0=0/1`, global block pointer `*(0x80098398)`, and per-slot object base `global_block + 0x288 + slot*0x23E0`. It reads the command-table pointer at `object+0x11B0`, uses `lh(object+0x148A)` to select a 32-bit table offset, then starts the command records at `table + 4*table[lh(object+0x148A)] + 0x40`. Current record index is `lh(object+0x1486)`; stride is 32 bytes; byte 26 is the one-based opcode and signed byte 27 is the operand for opcode 3.
- Resource-1 setup `0x8006C9E8` allocates `0x8814` bytes via `0x80015FCC`, stores the pointer in `0x80098398`, and zero-fills the block via `0x800300F0`. The table pointer read at each object's `+0x11B0` is not yet linked to a confirmed writer or source payload.
- Resource-1 update caller `0x80071248` calls the interpreter for slot 0 and slot 1 every update. It repeats slot 0 if bit 0 of its object field `+0x1706` is set (`0x8007126C`), and repeats slot 1 if bit 0 of `+0x3AE6` is set (`0x80071288`).
- Resource-3 interpreter `0x8007A8F4` uses `a0=slot 0/1`, heap pointer `*(0x80086148)`, and per-slot object base `heap + 0x40D48 + slot*0x5C00`. Command area base is `heap+0x26C` for slot 0 or `heap+0x1126C` for slot 1, plus `0x440*lh(object+0x1482)`. Current record index is `lh(object+0x147E)`; stride is 32 bytes; byte 26 is the one-based opcode and signed byte 27 is the selector operand for opcode 3.
- Resource-3 setup `0x8007FC38` allocates a `0x5CEF8`-byte block via `0x80015FCC`, stores it in global `0x80086148`, then zero-fills the full allocation via `0x800300F0`.
- Resource-3 update caller `0x8007FFEC` calls slot 0 and slot 1 unconditionally; it repeats slot 0 when bit 0 of caller-object offset `0x21BE` is set (`0x80080010)), and slot 1 when bit 0 of offset `0x7DBE` is set (`0x8008002C`).
- Corrected the container count: the `EPICA.BIN` directory is 0x1800 bytes of 8-byte entries = 768 slots (IDs 0–767); 703 are populated and 65 are zero. Resource ID 4 is a separate 0x920-byte payload containing 292 eight-byte extent records. This supersedes the earlier mistaken description of the container as a 292-entry directory.

**Inferred:**

- Resource 1 and resource 3 each update two independent command streams per invocation, with optional repeat/extra advancement controlled by per-object flag bits. This is supported by the four call sites in each updater and should not be confused with the XA selector/channel number.
- The per-object command data is built or referenced through runtime descriptors and buffers; its source resource IDs/event labels have not yet been established.

**Open:**

1. Locate the writer/populator of resource-1 object field `+0x11B0`; resolve the target command block and the data descriptor it references.
2. Locate the producers for resource-3 command areas at heap offsets `0x26C` and `0x1126C`, and determine whether command bytes are copied from any indexed resource or synthesized at runtime.
3. After the command-record sources are mapped, decode byte-27 operands and join them to selector IDs/sidecar windows without guessing event names.
4. Continue separately with resource-ID-4 extents 1–6, XA stop/SPUCNT cleanup, and the timed resource-3 rearm.

Command-buffer trace and container-count correction added to the selector manifest in commit `da85b254dc8d5b8786d6e49085b3c9ff43dbc7a5`.

## 2026-12-09 checkpoint: command-record buffer address formulas and exhaustive direct-call census

**Confirmed:**

- Resource-1 interpreter `0x8006F53C` receives slot 0 or 1. Its outer block is `*(0x80098398)`, and its per-slot object base is `block + 0x288 + slot*0x23E0`. It loads a command-table pointer from `object+0x11B0`, then indexes that table by signed halfword `object+0x148A`. With `table=*(object+0x11B0)`, the command-record base is `table + 4*table[lh(object+0x148A)] + 0x40`. Current record index is `lh(object+0x1486)`; stride is 32 bytes; byte 26 is the one-based opcode; signed byte 27 is the operand for opcode 3.
- Resource-1 setup `0x8006C9E8` allocates `0x8814` bytes via `0x80015FCC`, saves the pointer in `0x80098398`, and zero-fills it with `0x800300F0`. The table pointer read at `object+0x11B0` is not yet linked to a confirmed writer or source payload.
- Resource-1 caller `0x80071248` runs slot 0 and `0x80071250` runs slot 1 on every update. It can repeat slot 0 when bit 0 of object field `+0x1706` is set (`0x8007126C`), and repeat slot 1 when bit 0 of `+0x3AE6` is set (`0x80071288`).
- Resource-3 interpreter `0x8007A8F4` receives slot 0 or 1; its heap pointer is `*(0x80086148)`. Per-slot object base is `heap + 0x40D48 + slot*0x5C00`. Command-area base is `heap+0x26C` for slot 0 or `heap+0x1126C` for slot 1, plus `0x440*lh(object+0x1482)`. Current record index is `lh(object+0x147E)`; stride is 32 bytes; byte 26 is the one-based opcode; signed byte 27 is the operand for opcode 3.
- Resource-3 setup `0x8007FC38` allocates `0x5CEF8` bytes via `0x80015FCC`, saves the pointer in `0x80086148`, and zero-fills that full block via `0x800300F0`.
- Resource-3 update caller `0x8007FFEC` runs slot 0 and `0x8007FFF4` runs slot 1 on every update. It can repeat slot 0 when bit 0 of caller-object offset `0x21BE` is set (`0x80080010`), and repeat slot 1 when bit 0 of offset `0x7DBE` is set (`0x8008002C`).
- Reparsed `EPICA.BIN` directory: 768 8-byte entries (0x1800 bytes), 703 populated IDs 0–702 and 65 empty IDs 703–767. Resource ID 4 is a separate 0x920-byte payload containing 292 8-byte extent records.
- Scanned every 4-byte-aligned instruction word in all 703 populated payloads. Found exactly seven `JAL 0x800212D0`, eight `JAL 0x8001433C`, and eleven `JAL 0x80014550` occurrences, matching the existing resource 0–3 lists. No direct `J 0x800212D0` instruction or aligned literal pointer to `0x800212D0` was found. This confirms the direct-call census across the whole populated container; it does not exclude computed/indirect `jalr` paths.

**Inferred:**

- Resource 1 and resource 3 each update two distinct command streams per invocation; the optional extra advances are controlled by separate per-stream bit flags. These stream slots are not XA filter-channel numbers.
- The command streams are populated or linked through runtime descriptors/buffers. Their source resource IDs, record bytes and higher-level event labels remain unestablished.

**Open:**

1. Locate the writer/populator of resource-1 object field `+0x11B0` and trace the referenced block's source.
2. Locate the producers for resource-3 command areas at heap offsets `0x26C` and `0x1126C`; verify whether the data is copied from indexed resources or synthesized.
3. Recover actual byte-27 values and join them to selector IDs/channels/sidecar windows without assigning unverified event names.
4. Continue separately with resource-ID-4 extents 1–6, SPUCNT.bit0 cleanup, and the timed resource-3 rearm.

The command-buffer address formulas and full-container direct-call sweep are in manifest commit `0db0848afeb6d77eddae5152bb30b9e5be849f35`.

## 2026-12-09 checkpoint: resource-3 command-stream source and copy layout confirmed

**Confirmed:**

- Resource-3 routine `0x8007C23C` loads heap pointer `*(0x80086148)` into `$s3` and writes the active command-pool pointer to `heap+0x2226C`: default `heap+0x26C`; if `lh(heap+0x1D6)==1`, `heap+0x1126C`. This is the same selected pool used by interpreter `0x8007A8F4`.
- The long routine entered at `0x8007C23C` reaches the data-loading sequence at `0x8007E494–0x8007E6A8) without an intervening return, so both operations share the same heap pointer and execution context.
- The selected source/path index is `lh(heap+0x222C4)`. Resource-3 runtime address `0x800858AC) begins a 36-entry pointer table; all 36 values point to NUL-terminated strings inside resource 3. The note records the table location/count only and does not reproduce string contents.
- The loader selects pointer `*(0x800858AC + 4*index)` and computes staging buffer `heap+0x222D8 + index*0x6000`. It calls `0x80015D40(path_pointer, staging, 0, 0x6000)` at `0x8007E608). The wrapper forwards these to `0x800519B8) and checks operation status through `0x80052028); on success it calls `0x80015BC4). This establishes a path-based data-acquisition operation and explicit destination/size, without assigning a source filename or guessing the media-layer semantics.
- The staging block's 64-entry source-offset directory begins at `staging+0x180`. For each of its 64 entries, the code computes `source_block = (staging+0x180) + 4*offset[i]`, reads the signed halfword count at the block start, then calls `0x80030120) to copy `0x40 + 32*count` bytes to the selected pool.
- Before copying, `0x800300F0(pool, 0x11000, 0)` clears the entire pool. The 64 destination blocks are spaced by `0x440`. `0x80030120) is byte-copy; `0x800300F0) is zero-fill. Exact pool geometry is `64*0x440=0x11000). Given the already confirmed 32-byte interpreter record stride and the `0x40)-byte block header, each slot has room for 32 command records; no explicit count-bound check is visible in the copy loop.
- This resolves the source path for resource-3 command streams: the opcode-3 byte-27 XA operands consumed by `0x8007AF64) reside in the copied 32-byte records inside these 64 selected command blocks.

**Inferred:**

- The 36 pointer-table entries select alternative command-data source paths. Which one is used in a specific run, and the semantic command/event names represented by the data, are not yet established.
- The `0x40)-byte header plus count-prefixed 32-byte records is the block layout consumed by the interpreter; the `count` field is treated as the number of records based on the interpreter's 32-byte stepping.

**Open:**

1. Identify the writer of resource-1 object field `+0x11B0` and the referenced command-table source; resource 1 remains unresolved.
2. Recover the actual runtime resource-3 path index and source block contents for individual records; map byte-27 values to selector rows without inventing event labels.
3. Continue the separate extent-1–6/MDEC/Form-1 mapping, SPUCNT.bit0 cleanup, and resource-3 timed-rearm investigations.

Resource-3 staging/copy evidence was added to `docs/XA_SELECTOR_MANIFEST.md` in commit `37df96fd2f0f00acc6f35b9e2d086ea8111fc3bd`.

## 2026-12-09 checkpoint: resource-1 command-table pointer writer remains unresolved

**Confirmed:**

- Resource-1 setup `0x8006C9E8) receives an input descriptor in `a0), saves it as `s3), allocates a zeroed `0x8814)-byte global block, stores its pointer in `0x80098398), and calls `0x8006D010` with that descriptor preserved at global-block offset 0.
- `0x8006D010` reads descriptor pointers at offsets 0 and 4 and count/index-like halfwords at `0x32), `0x34), `0x36), `0x38), `0x3A), `0x3C), `0x3E), `0x40); it constructs the two per-slot object bases at global block offsets `0x288` and `0x2668`. The semantic names of those descriptor fields remain open.
- Resource-1 routine `0x800728D0` stores only the two adjacent object pointers `+0x11A8) and `+0x11AC), deriving them from two 32-bit offset entries in its second argument. It does not store `+0x11B0). Its direct-JAL caller was not found in the resource-1 payload.
- The resource-1 helper `0x8006D8D4` reads `+0x11A8) and `+0x11AC) but not `+0x11B0`.
- Exact direct reads of `+0x11B0) in resource 1 are at payload offsets `0x2850) / runtime `0x8006E608), `0x35CC) / `0x8006F384), and `0x37E4) / `0x8006F59C). They use the field as a base for a 32-bit block-offset table; the final reader is the 32-byte command interpreter.
- A full scan of aligned instruction words in the boot executable and all 703 populated container payloads found no direct `SW/SWL/SWR/SH/SB` using immediate offset `0x11B0). Resource 1 does have stores at `+0x11A8) and `+0x11AC) in the separate routine `0x800728D0). This negative result does not rule out whole-structure copies, computed address aliases, or stores through an indirect destination.

**Inferred:**

- `object+0x11B0` is the command-table pointer because the three readers use it as the base of a 32-bit offset table whose selected entry locates a command-block header and the 32-byte records. The write-side owner/source has not been demonstrated.
- The adjacent `+0x11A8)/`+0x11AC) pointer pair is distinct; adjacency alone is not evidence that the same producer initializes `+0x11B0).

**Open:**

1. Trace the input descriptor passed to `0x8006C9E8`, including all source pointers and any structure-copy operations into the two slot objects.
2. Locate a generic copy or computed/indirect write that can supply `object+0x11B0); do not infer it from `+0x11A8)/`+0x11AC).
3. Identify the runtime object owner and the dispatch paths reaching `0x8006E608), `0x8006F384), and `0x8006F59C`.
4. Once the pointer source is proven, read the selected command blocks and map byte-27 XA operands to selector IDs.

Manifest evidence added in commit `28afc96dcc953d214c133dcd14853d830d3acb3f`.

## 2026-12-09 checkpoint: resource-1 command-table pointer writer resolved through base aliasing

**Confirmed:**

- With resource-1 global block `G=*(0x80098398)), the two interpreter objects are `O0=G+0x288` and `O1=G+0x2668`. Hence `O0+0x11B0=G+0x1438` and `O1+0x11B0=G+0x3818`.
- Resource-1 helper `0x8006D010` writes those exact global-block-relative destinations. It reads a descriptor pointer from `G+0`; descriptor+0 supplies table root `T0), while descriptor+4 supplies table root `T1). It normalizes the three 32-bit offset entries in each root:
  - `G+0x1430/0x1434/0x1438 = T0 + 4*word[T0+0/4/8]`;
  - `G+0x3810/0x3814/0x3818 = T1 + 4*word[T1+0/4/8]`.
  The third pointer in each set is exactly the interpreter's `object+0x11B0` command-table base.
- Exact stores: resource-1 payload offset `0x12BC), runtime `0x8006D074), writes `G+0x1438); payload offset `0x1310), runtime `0x8006D0C8), writes `G+0x3818) in the delay slot after `JAL 0x8006DAAC`. Thus the prior immediate-offset scan found no `SW offset 0x11B0) because the stores use the global-block base and alias the per-object field; the writer is now established.
- Resource-1 setup `0x8006C9E8) invokes `0x8006CCF8) before `0x8006D010). The former allocates a `0x30000)-byte block (stored at global `0x80098394)) and a `0x1D000)-byte block; the second allocation result is stored at descriptor+4 (payload offset `0x0FB8), runtime `0x8006CDD0`). Therefore the second descriptor table root is allocated before the pointer-normalization helper dereferences it.
- The first descriptor table root at descriptor+0 is passed in as incoming `$a1` to boot-EXE routine `0x80017098). That routine stores incoming `$a1` at its local descriptor `[sp+0x10]`, initially clears `[sp+0x14]`, and passes `sp+0x10` to resource-1 wrapper `0x8006C7C0) at `0x8001745C). Setup helper `0x8006CCF8` subsequently fills descriptor+4. The upstream producer for incoming `$a1` is still open.

**Inferred:**

- Descriptor+0 and descriptor+4 are two per-stream table roots. Each root's third offset entry yields the command-table base consumed by that stream's interpreter; the first two derived pointers serve other per-stream data.
- The first root is caller-provided, while the second is generated by the resource-1 setup allocator. Exact table contents and command-data provenance remain open.

**Open:**

1. Trace the incoming `$a1` supplied to the sole direct caller of `0x80017098` at boot-EXE VA `0x8001B5DC`; identify the source table and its producer.
2. Trace how `0x8006CCF8` fills/initializes its `0x1D000)-byte descriptor+4 allocation, then validate the second table's command records.
3. Dump the selected command blocks from both command-table pointers and map their byte-27 XA operands to selector IDs/channels.
4. Keep resource-ID-4 extents 1–6, SPUCNT.bit0 stop cleanup, and the resource-3 timed rearm as independent tasks.

Manifest pointer-alias resolution committed as `0b02fe0a9c3e9ae6b67114c0f0c82f833b090e62`.

## 2026-12-09 checkpoint: resource-1 descriptor source corrected; second buffer writer confirmed

**Confirmed:**

- The direct caller at EXE VA `0x8001B5DC` does not provide the source of descriptor+0 through incoming `$a1). Inside `0x80017098`, `$s1=*(0x80066628)`; `0x80017198–0x800171CC` compute `$a1=$s1+0x53FB4`, and `0x800171F4` stores it as local descriptor+0. Descriptor+4 is zeroed before resource-1 setup. The first-root address is known; its data writer remains open.
- `0x8006CCF8` allocates `0x1D000`, writes its pointer to descriptor+4, and registers a type-2 resource descriptor with index `descriptor[0x2E]+1`.
- `0x80015148` adds the pointer/index/type record to the global descriptor list at `0x80066458`. Dispatcher `0x80014F18` routes type 2 to `0x800148FC(index,destination)`.
- `0x800148FC` reads an 8-byte index entry at `0x80063AF8+8*index`: start offset dword[0] shifted right 11, plus base LBA `*(0x80065AF8)`; compressed length is dword[1]. It reads CD data into a temporary input buffer via `0x8003E2B8/0x8003F950` and expands it through `0x800153C8` into the destination pointer installed in `0x80066450` by `0x80015388`. Confirmed output byte store: `0x800154B4`.
- Boot routine `0x8001464C` performs the CD setup/position sequence and invokes `0x80040C90(4,0x80063AF8,0x80)` at `0x800146C0–0x800146D0`; the table is therefore populated at runtime and occupies 128 bytes (16 slots of 8 bytes). The first argument 4 is passed through the CD wrapper's operation/callback state; it is not established as an absolute LBA.

**Inferred:**

- The second stream's `0x1D000` buffer contains decompressed contents of the indexed CD resource selected by `descriptor[0x2E]+1`. Its internal table root and later command-block interpretation are separate from the first stream's state-relative root.

**Open:**

1. Find the source/writer of the first root at `*(0x80066628)+0x53FB4`.
2. Decode the runtime 16-entry table at `0x80063AF8` and identify its actual disc extent source. Do not interpret callback selector 4 as a sector number.
3. Recover actual command blocks and join opcode-3 byte-27 operands to XA selector IDs/channels/ranges; do not infer event names.
4. Continue separately with resource-ID-4 extents 1–6, stop/SPUCNT cleanup, and the timed resource-3 rearm.

The detailed address-level evidence is appended to `docs/XA_SELECTOR_MANIFEST.md`.

## 2026-12-09 correction: first command root producer resolved; table-size inference withdrawn

**Confirmed first-root population path:**

- `0x80019BE4` calls `0x80017C64` with current state slot `lhu a0,372(s0)`.
- `0x80017C64` builds two type-2, 8-byte pending descriptors at `sp+0x10` and `sp+0x18):
  - first: destination `*(state+0x138C)`, resource index `n);
  - second: destination `state+0x53FB4`, resource index `n+1).
- `n) is loaded from `0x80053868 + 2*code_byte`, where the code byte comes from the current object's instance data (field path at `0x80017CC0–0x80017CF0`).
- `0x80015148` queues both records at `0x80066458`; the scheduler `0x80019D34 → 0x80014A98 → 0x800150DC → 0x80014F18` dispatches type 2 to `0x800148FC(index,destination)`.
- `0x800148FC` sets the output destination via `0x80015388` and uses `0x800153C8` to decompress the indexed CD payload into it. Confirmed output store: `0x800154B4`. Therefore the second descriptor loads resource `n+1` into `state+0x53FB4`.
- The later `0x80072AD0` routine consumes and relocates that loaded structure; it is a parser, not its producer. Incoming `$a1` at `0x8001B5DC` is not the root's origin.

**Correction to preceding note:** `a2=0x80` passed by `0x800146CC` to `0x80040C90` is stored as a control/mode field and inspected through bits `0x30`; it is not evidence that exactly 128 bytes were read. Withdraw the inferred 16-entry limit for `0x80063AF8`. The table's actual size and source-read contract are still open. The static lookup at `0x80053868` contains early resource-index values up to `0x163`, so the 16-record assumption was untenable, but this alone does not establish the full valid index range.

**Remaining:** establish the exact runtime table extent/source, bound actual valid code-byte values for `0x80053868`, then recover records and map command XA operands to selectors/channels/ranges.

## 2026-12-09 checkpoint: four-sector EPICA directory preload and paired 46-entry primary/secondary maps resolved

**Confirmed:**

- `0x8001464C` searches `\\EPICA.BIN;1`, converts its returned MSF position with `0x8003E440`, and stores the EPICA base LBA at `0x80065AF8`. It sets the start position and calls `0x80040C90(4,0x80063AF8,0x80)`.
- The first argument is the sector count: generic wrapper `0x8004057C(count,start_lba,destination)` converts/sets the LBA, forwards `count` and destination to `0x80040C90), then waits via `0x80040D90`. The boot path's count is 4.
- Mode `0x80` selects 512 dwords per sector; the callback's 512-word path copies `0x800) bytes and advances the destination by `0x800). The boot pre-read therefore fills `0x2000) bytes at `0x80063AF8`.
- This covers the 768-entry, 8-byte EPICA directory (`0x1800) and the next `0x800) bytes. The directory begins at EPICA file offset 0; 703 IDs are populated and 65 are zero. Buffer end `0x80065AF8) coincides with the base-LBA variable address. The table source and logical size are no longer open.
- Static code-to-resource map at `0x80053868) is 46 halfwords (`0x5C` bytes) ending at `0x800538C4`; all entries are nonzero and contain `0x0109,0x010B,…,0x0163`. A distinct secondary map at `0x800538C4` is another 46 halfwords ending at `0x80053920`; it has 39 nonzero IDs and seven zero sentinels at indexes `0x0E,0x15,0x18,0x23,0x24,0x28,0x29`. Every observed nonzero `n` and `n+1` has a populated EPICA directory record. `0x80017C64` queues the corresponding resource pair to destinations `*(state+0x138C)` and `state+0x53FB4`.

**Inferred:** the four-sector pre-read is deliberately sized to cover the full `0x1800)-byte directory plus one additional sector; the sector-count and buffer geometry are confirmed, but the reason for the extra sector is not asserted.

**Open:**

1. Establish the legal runtime code-byte values that index the 46-entry primary map; the lookup has no local bounds check.
2. Recover concrete command blocks from selected `n/n+1` resource pairs and map opcode-3 byte-27 values to XA selectors/channels/ranges without guessing event names.
3. Continue the separate XA extent 1–6 / Form-1 content, SPUCNT stop cleanup, and timed-rearm investigations.

The external PSXRecomp method comparison is recorded in `docs/PSXRECOMP_REFERENCE.md`.

## 2026-12-09 checkpoint: code-byte map joined to static object descriptors

**Confirmed:**

- Resource-1/boot routine `0x80017D3C` selects a 28-byte descriptor row from `0x80057DAC` using the index from the current pointer stored at global-state `+0x1380). The row count is `lh(row+0x0C)`; main descriptor array pointer is `lw(row+0x10)`.
- Each main descriptor has a 12-byte stride. Its first dword is pointer `P); `0x80018418` writes `P) into the current 132-byte object slot's `+0x1B8` field. The global object slots advance by `0x84) bytes.
- The later `0x80017C64` reads `P=*(object+0x1B8)`, then `Q=*(P+0x10)`, then unsigned byte `*Q) at `0x80017CD0–0x80017CE0`, and indexes the 46-halfword primary resource map at `0x80053868`.
- Enumerating all main descriptors across the 56 static rows yields 706 pointer records and 34 distinct code bytes. Every one maps to a nonzero resource ID `n), with a populated EPICA record for both `n) and `n+1`. The exact code-byte → resource-pair → occurrence table is stored in the selector manifest.

**Open / limitation:**

- Additional/optional object entries use a separate runtime pointer list (stack `sp+0x11C)); `0x80018510` writes their pointer to the same `object+0x1B8` field. Their possible code-byte values are not included in the 706 static main descriptor records.
- The `0x80017C64` lookup has no local bounds check. The 34-value main-list subset is not a full runtime-domain proof.

**Next:** trace the producer of the optional-object pointer list and enumerate those code bytes; then recover actual data from a selected resource pair and decode its command blocks. Resource IDs must not be confused with XA selector IDs.

## 2026-12-09 checkpoint: LZSS ring wrap verified; selected resource pair decoded

**Confirmed:**

- `0x80015388` zeroes the 1 KiB dictionary at `0x1F800000`, sets write cursor 958 and clears decoder state.
- Reference source cursor is masked with `andi $t1,$t1,0x3FF` at `0x80015500), inside the per-byte copy loop. The cursor increments at `0x80015508` and the loop branches back to the mask. Read wrap is therefore per byte, modulo 1024.
- Destination cursor wraps per byte through `andi $t0,$t0,0x3FF` at `0x80015514`; literal writes use the same ring at `0x800154B0–0x800154C0`.
- Flags are LSB-first; 0 = literal, 1 = two-byte back-reference. The marker bit `0x100` triggers the next flag-byte load at `0x80015480–0x80015488).
- State/cursors are preserved in globals `0x80066440–0x80066450`, so sequential resource input chunks continue one decoder stream; do not reset the dictionary between chunks.
- Exact decoder validation: resource 6 compressed `0x33D2` → `0x6FF4` expanded, with its header +8 field equal to `0x6FF4`; resource 13 compressed `0x3A20` → `0xC3B1`, beginning with `VABp`. This validates the ring decoder against existing binary-derived checks.
- Selected object-code pair `0x0F → 0x127/0x128` now decodes to `0x39C6E` and `0x6E86A) bytes respectively. Their semantic asset/event roles are not yet assigned.

**Open:**

1. Map the structure inside decoded resources `0x127/0x128` and confirm which blocks/records are consumed by the object initializer.
2. Trace the optional-object pointer-list source passed through `0x80019B80 → 0x80017530`; static main-array coverage is not the full runtime domain.
3. Map command-record byte-27 XA operands to selector IDs/channels/ranges and keep event labels unassigned until the records prove them.

The old 1 KiB wrap-boundary concern is closed; the earlier note is superseded by `docs/XA_SELECTOR_MANIFEST.md`.

## 2026-12-09 correction: queue type 2 is raw CD copy, not LZSS

The previous checkpoints that described type-2 descriptors as invoking `0x800148FC` and `0x800153C8` are incorrect. They did not account for MIPS branch delay slots in dispatcher `0x80014F18`.

**Confirmed dispatch:**
- type 1 → `0x8001479C`;
- type 3 → `0x800148FC` (compressed/LZSS);
- type 2 → `0x80014FDC` (raw CD-sector callback `0x80014D18`);
- type 4 → `0x8001507C` range path.
The delay-slot constants are `v0=3` at `0x80014F8C`, `v0=2` at `0x80014FA8`, and `v0=4` at `0x80014FD8`.

Type-2 setup derives the raw starting LBA from directory dword[0] >> 11 + base `0x80065AF8`, stores dword[1] as the raw byte count, then reads 0x800-byte sectors through `0x8003E2B8` into the queued destination. A partial tail is transferred by word count. This path does not call the LZSS initializer or decoder.

Consequences:
- `0x80017C64` queues both resource IDs `n` and `n+1` as raw type-2 payloads into `*(state+0x138C)` and `state+0x53FB4`.
- `0x8006CCF8` also registers its `0x1D000)-byte buffer as a raw type-2 destination; it is not an LZSS output buffer.
- For code byte `0x0F`, resource IDs `0x127/0x128` have raw directory sizes `0x6320/0x1B630`, fitting the `0x8400/0x1D000) destination capacities. The previously calculated LZSS sizes `0x39C6E/0x6E86A` are invalid for this type-2 path and are withdrawn.
- Consumer confirmed: resource-1 `0x80079B84` calls `0x80072AD0` with `a1=state+0x53FB4`. The parser uses the first two dword offsets to populate object fields `+0x11A8` and `+0x11AC`; the `+0x11B0` command-table base remains the third pointer produced by `0x8006D010`.
- LZSS wrap findings remain valid for actual type-3 calls, including startup resource 6. Do not apply that decoder to the code-byte resource pair.

**Open:** parse the raw `0x127/0x128` structures and trace the separate optional-object code-pointer list; continue mapping command byte-27 values to XA selectors.

## 2026-12-09 checkpoint: optional pointer-list producer and raw companion structure partially mapped

**Confirmed:**

- Boot routine `0x80029050` constructs the descriptor consumed by `0x80019B7C`. It stores the row index in descriptor dword 0, initializes eleven subsequent pointer slots to zero, then scans 12 records with stride `0x38`.
- For each `R_i=s0+i*0x38`, byte `R_i+0x56 == 1` enables an optional pointer `R_i+0x7C`, written sequentially from descriptor+4. The zero-filled remainder terminates the list.
- `0x80019B7C → 0x80017530 → 0x80017650 → 0x80017D3C` stores/consumes this descriptor. The main row is selected by descriptor word 0; optional pointers are scanned from descriptor+4 until null and are written to object slot `+0x1B8` at `0x80018510`. The optional code-byte values have not yet been enumerated.
- For main code byte `0x0F`, resource `0x128` raw header begins `[4,0x1EDE,0x593C,0x6D8C,...]`; parser `0x80072AD0` derives pointer offsets `+0x10)/`+0x7B78` and stores them at object `+0x11A8/+0x11AC`. At `+0x7B78), halfword 0 is `0x14A`; table lookup at `+0x7E0C` returns `0x1E`, which is stored at object `+0x58`. The parser's next loop handles 30 entries.
- `0x80079B84` is the resource-1 caller of `0x80072AD0`, passing `a1=state+0x53FB4`; that buffer receives raw companion resource `n+1` through the corrected type-2 queue path.

**Open:**

1. Enumerate code bytes reached through optional pointers and determine whether they add map entries beyond the 34 observed static main-list values.
2. Trace the referenced blocks/records inside raw pair `0x127/0x128`; do not assign semantic model/animation names yet.
3. Recover command blocks and map opcode-3 operands to XA selector IDs/channels/ranges.

## 2026-12-09 checkpoint: raw resource-128 command blocks now map to XA selector rows

**Confirmed:**

- For code byte `0x0F), resource `0x128` third root word `0x593C` gives command-table base `T=raw+0x164F0`, stored in object `+0x11B0` by `0x8006D010`.
- `T` contains 64 word-offset entries. Each block header is `T+4*table[j]`; record start is header+0x40. Each header's first halfword is a record count from 0 to 21. Across 64 blocks: 514 records, 32-byte stride, opcode byte 26, signed operand byte 27. All blocks fit the raw resource.
- `0x8006F338` receives block index in `a1` and stores it in object `+0x148A` at `0x8006F438`. Interpreter `0x8006F53C` reads this field.
- Ten opcode-3 records are confirmed in the raw companion command blocks. Their selector operands are `41,14,15,44,3,14,15,15,30,41`. All join to known selector rows and their XA sidecar windows/channels. Exact block index, record index and raw-relative record offsets are in `docs/XA_SELECTOR_MANIFEST.md`.
- This is now a confirmed end-to-end mapping for the raw pair: command record → opcode-3 operand → selector table row → selected XA channel → physical sidecar sector interval. Event/song names are intentionally not assigned.

**Open:**

1. Map the callers/state paths that choose table indices 2, 20, 21, 50, 53, 57–61 and the other 64 blocks.
2. Recover the remaining command semantics and the raw resource-127 companion role.
3. Enumerate the optional-object code-byte values and extend beyond the 34 observed static main descriptors.
4. Continue remaining extent 1–6/Form-1, SPUCNT cleanup and timed XA-rearm work.

## 2026-12-09 checkpoint: all 34 static raw companion command tables scanned

**Confirmed:**

- All 34 distinct code bytes in the static main descriptor lists map to 34 unique populated companion resources `n+1`. In each resource, root dword[2] at +8 resolves a common 64-entry command-block offset table. Every table offset is increasing; each block header and its 32-byte records fit within the raw resource.
- Across those 34 resources: 16,777 command records total; 272 records have opcode byte 26 equal to 3. Their signed byte-27 operands yield 11 distinct valid XA selector IDs: `0,3,14,15,30,32,33,41,44,48,50`.
- Selector occurrence counts across all records: `0=3, 3=1, 14=53, 15=78, 30=25, 32=1, 33=1, 41=54, 44=31, 48=24, 50=1`. Two code-byte pairs (`0x0C`, `0x2C`) contain no opcode-3 record in their static 64 blocks.
- The full code-byte → resource pair → raw size → record count → opcode-3 count → selector list table, plus channel/sidecar windows, is in `docs/XA_SELECTOR_MANIFEST.md`.
- Runtime block index selection is separate: `0x8006F338` writes its `a1` argument to object `+0x148A` at `0x8006F438); interpreter `0x8006F53C` reads that field. State/command paths select among the 64 blocks; exact per-object reachability remains open.

**Open:**

1. Trace the runtime block-index pointer/table at object `+0x14D8/+0x14DC), and map which block IDs are selected under each state.
2. Enumerate optional-object code bytes from the `0x80029050` descriptor list.
3. Continue other command opcodes and raw companion resource analysis without assigning unsupported event names.

## 2026-12-09 checkpoint: resource-1 transition-table pointers resolved to four main-state arrays

**Confirmed:**

- Resource-1 setup `0x8006C9E8` writes object transition-table pointers from descriptor+0x44 into global-block-relative fields at `0x8006CAA8`, `0x8006CAB8`, `0x8006CAC8`, and `0x8006CAD8`.
- With object aliases `O0=G+0x288`, `O1=G+0x2668`, the four pointers are `O0+14D8 → state+14EE`, `O0+14DC → state+14FE`, `O1+14D8 → state+150E`, `O1+14DC → state+151E`.
- The source pointer is built by EXE `0x80017098`: `D+0x44 = state+0x14EE` at `0x80017378`; descriptor D begins at `sp+0x10) and is passed to `0x8006C7C0` at `0x8001745C`.
- Resource-1 readers use signed/unsigned halfwords from these arrays, indexed by `2*lh(object+0x148C)`: `0x8006F730/0x8006F75C`, duplicate handlers `0x80070208/0x80070224), and update path `0x800711A0/0x800711A4`. Signed table-A value `-1` is a no-next-block sentinel. Successful selection calls `0x8006F338` and advances the current list index.
- Resource 3 writes at its own offsets `+0x14D8/+0x14DC` (`0x80081AB8/0x80081AE4`) are halfword geometry fields in the other overlay's object layout, not resource-1 pointers.

**Open:**

1. Locate the producers for the four halfword arrays at main-state offsets `0x14EE–0x152D`.
2. Bound the list index range and map conditions/selected block IDs; do not conflate block IDs with XA selector IDs.
3. Continue optional-object code-byte enumeration and command opcode coverage.

## 2026-12-09 checkpoint: first-entry writer of resource-1 transition arrays located

**Confirmed:**

- Resource-1 updater path `0x80071180–0x80071244` checks update/active flags, then branches on halfword `lh(*(O+0)+0x3A)`.
- On the nonzero branch it calls `0x8006F338(0,1,1)` and `0x8006F338(1,1,1)`, then writes the first elements through the four transition-table pointers:
  - slot 0 A pointer `*(O+0x1760)`: `sh -1` at `0x8007121C`;
  - slot 1 A pointer `*(O+0x3B40)`: `sh -1` at `0x80071228`;
  - slot 0 B pointer `*(O+0x1764)`: `sh 1` at `0x80071234`;
  - slot 1 B pointer `*(O+0x3B44)`: `sh 1` at `0x80071240`.
- On the zero branch it reads `A[idx]` as signed and `B[idx]` as unsigned at `0x800711A0–0x800711B8), calls `0x8006F338(0,A[idx],B[idx])), and increments `O+0x148C` only when the call returns success (`0x800711CC–0x800711D8`).
- This proves the four arrays are runtime transition lists; their first-entry reset is `A[0]=-1` (no-next-block sentinel), `B[0]=1` (initial parameter), for both streams.
- Keep the field `lh(*(O+0)+0x3A)` semantically unnamed for now. It controls the reset-vs-consume branch, but its meaning isn't established.

**Open:**

1. Find any writer to list entries above index 0 (the table allocation/pointer span is 8 halfwords per list).
2. Determine how parent header halfword `+0x3A` is set and under what runtime conditions it becomes nonzero.
3. Continue optional-object code-byte set and exact block-index conditions.

## 2026-12-09 correction: primary and secondary resource maps are separate 46-entry arrays

The supplied boot EXE bytes were checked directly. Runtime address conversion: file offset = 0x800 + VA - 0x80010000.

- 0x80053868 = primary map, 46 halfwords, file offsets 0x44068–0x440C3, all nonzero values 0x0109, 0x010B, …, 0x0163.
- 0x800538C4 = secondary map, 46 halfwords, file offsets 0x440C4–0x4411F, 39 nonzero values 0x00B0–0x00D6 and zero indexes 0x0E, 0x15, 0x18, 0x23, 0x24, 0x28, 0x29.
- The tables are adjacent, total 0xB8 bytes, but independent. Primary map is indexed by Q[0] where Q=*(P+0x10); secondary map is indexed by Q[1]. Primary read path: 0x80017CD8–0x80017CF0; secondary read paths: 0x80017F8C–0x80017FA4 and 0x80018028–0x80018048.
- Withdraw previous claim that primary map has 92 entries and seven sentinels at indexes 0x3C, 0x43, 0x46, 0x51, 0x52, 0x56, 0x57. Those seven sentinels are actually in the secondary map; primary has 46 nonzero entries.

### Corrected template address provenance

- 0x80029180: 29 direct EXE JAL callsites. It scans 24 marker bytes at object+0x62+i, writes a six-byte record at object+0x31C+6*i, and calls 0x80029530 with template bytes 3 and 4. Representative caller 0x80027D34 passes 0x8005BEB0 (bytes 03 03 03 10 12 03); next call 0x80027D5C passes 0x8005BEB6 (bytes 20 20 20 10 00 20). Another callsite uses 0x8005BEEC (bytes 00 00 00 00 1B 00).
- 0x80029080: 21 direct EXE JAL callsites. It scans 12 marker bytes at object+0x56+i, writes a 20-byte template to object+56*i+0x7C. Representative templates at 0x8005BD0C and 0x8005BD20; exact byte values and addresses are in XA_SELECTOR_MANIFEST.md.
- These effective pointers are in the boot EXE. Former addresses 0x8006BEB0, 0x8006BD0C, 0x8006BD20 came from failing to apply signed addiu to lui 0x8006; they are incorrect.

**Open:** enumerate all template arguments at all 29/21 callsites and trace resulting records through the optional-object list. Do not mix the 24-record and 12-record helper layouts.

## 2026-12-09 checkpoint: all optional-helper direct callsites and template bytes inventoried

- Full boot-EXE scan confirms 29 direct JAL callsites to 0x80029180 (six-byte records) and 21 direct JAL callsites to 0x80029080 (20-byte records).
- Effective template pointers all resolve into boot EXE address space 0x8005xxxx after applying signed addiu immediates. None of these templates is in resource 1.
- The complete callsite → template VA → raw bytes tables are recorded in docs/XA_SELECTOR_MANIFEST.md.
- The two helper layouts remain separate: 0x80029180 scans 24 marker bytes and writes six-byte slots; 0x80029080 scans 12 marker bytes and copies 20-byte records. Repeated template VAs remain represented per callsite.

**Open:** trace all created template records into the optional descriptor list and follow how their Q[0]/Q[1] identifier bytes select the two separate 46-entry maps. Do not assign semantic names to the template fields until a consumer establishes them.

## 2026-12-09 checkpoint: optional-list producer now joined to both resource maps

**Confirmed:**
- 0x80029180 creates 6-byte records in a 24-slot array (markers object+0x62+i; data object+0x31C+6*i) and returns selected slot index.
- 0x80029080 creates 20-byte wrappers in a separate 12-slot array (markers object+0x56+i; data R+0x7C..R+0x8C) and stores the selected 6-byte index at R+0x90.
- 0x80028FF0 reads R+0x90, calculates Q=object+0x31C+6*idx, writes Q to R+0x8C, and appends P=R+0x7C to the optional-pointer list. The resulting descriptor is passed through 0x80019B7C → 0x80017530 → 0x80017650 → 0x80017D3C.
- At the resource-1 initializer, P becomes object+0x1B8 and Q=*(P+0x10) is the selected six-byte record. Q[0] indexes primary map 0x80053868; Q[1] indexes secondary map 0x800538C4. Thus both helper layouts are directly connected; they are not unrelated optional paths.
- Across all 29 0x80029180 template callsites there are 19 unique code indexes. Their first two bytes are equal in every observed template. All 19 index values map to populated EPICA n/n+1 records and nonzero/valid secondary results.
- Optional templates add four primary code indexes not in the 34 static main-descriptor values: 0x00, 0x02, 0x03, 0x2A. Combined observed primary map codes: 38 distinct values.

Full per-index primary pair, secondary value and raw sizes are in XA_SELECTOR_MANIFEST.md.

**Open:** downstream consumer/meaning of the secondary-map result; exact state branches that select the optional templates.

## 2026-12-09 checkpoint: secondary map proven to select compressed resources

The 46-entry map at 0x800538C4 is now traced to its runtime consumer:

- Main and optional initializer paths read Q[1] from Q=*(P+0x10), map it through 0x800538C4, and store the resulting ID in a local per-object list at sp+0x90.
- Resource-1 initialization consumes that local list at 0x8001828C–0x80018338. For a new mapped ID, it calls 0x800148FC(id,destination=s4) at 0x80018338.
- 0x800148FC is the type-3 compressed resource loader and expands the selected resource via the LZSS decoder. The resulting data is parsed/installed through 0x80073E20 (call at 0x8001834C).
- Therefore primary map 0x80053868 → raw type-2 pair n/n+1, while secondary map 0x800538C4 → compressed type-3 resource m. They are separate resource classes, not two aliases for one pair.

**Open:** classify all populated secondary resource IDs 0xB0–0xD6 and their 0x80073E20 data structures; explain zero-map sentinel handling; then correlate these compressed resources with primary raw-pair command tables.

## 2026-12-09 checkpoint: all secondary-map graphics resources decoded

**Confirmed:**
- Secondary map values 0x00B0–0x00D6 (39 resources) are loaded by type-3 compressed helper 0x800148FC at 0x80018338.
- The expanded buffer is passed to 0x80073E20 at 0x8001834C. That helper builds image/rectangle descriptors and invokes LoadImage wrapper 0x80031348: one initial upload plus a 16-iteration upload loop.
- All 39 EPICA records decompress completely with the established 1 KiB ring-buffer LZSS decoder. All share leading bytes 03 00 88 04 8B 04; expanded lengths range 0x1E80–0x247C.
- These are therefore compressed graphics/image-set resources. Individual texture names and VRAM destinations still require parsing the descriptor format. Full resource offsets/compressed/expanded sizes are in XA_SELECTOR_MANIFEST.md.

**Open:** decode 0x80073E20's descriptor fields and image rectangles; establish handling of seven zero secondary-map entries; join each secondary graphics resource back to its primary raw command-table family.

## 2026-12-09 checkpoint: secondary graphics header and auxiliary pointer layout parsed

Confirmed across all 39 populated secondary resources:
- Six-halfword/12-byte header: [3, 0x488, 0x48B, variable_aux_words, total_words, 0]. Image section starts at +0x0C, is exactly 0x1220 bytes; auxiliary section starts at +0x122C; length is header[3]*4. header[4]*4 equals full expanded size, and 0x48B + header[3] == header[4].
- 0x80073E20 uploads one 16×1 strip then 16 rectangles of 6×24 pixels through 0x80031348. Source sizes exactly consume the 0x1220-byte image section (0x20 + 16*0x120). The first strip may be a palette/lookup strip, but that semantic label remains unconfirmed.
- 0x80018354–0x80018370 copies the auxiliary section via 0x80030120 to G+0x863C+unique_index*0x125C; it is a byte copy. Maximum aux length is 0x1250 (resource 0xBA), leaving 12 bytes of slot padding.
- First three auxiliary halfwords are relative pointers. 0x800183A4–0x800183D4 adds them to the copied block base and stores pointers into object slot O=G+0x1A8+0x84*object_index at O+0/+4/+8; O+0x14 stores the unique-resource ordinal.
- Five pointer-root variants exist; complete resource IDs and (p0,p1,p2) values are in XA_SELECTOR_MANIFEST.md.
- At p2, all 39 resources contain 29 increasing nonzero 16-bit offsets then zero. The last value equals the p2-subregion byte length; preceding 28 intervals partition the data after the offset directory. This is structurally an offset directory, but its item semantics remain unknown.

Open: consumers of O+0/O+4/O+8; visual identity of the 16×1 and 16×24 image blocks; exact skip/default behavior of seven zero secondary-map entries; mapping auxiliary records to raw command-table state. Do not assign animation-frame meaning to p2 offsets until a consumer proves it.

## 2026-12-09 checkpoint: post-load object normalizer 0x8001965C partly decoded

- Boot initializer loops object slots at O=G+0x1A8+0x84*i and calls 0x8001965C(O,0) at 0x80018674 after secondary image and auxiliary data setup.
- Function reads O+0x10 to obtain original descriptor P, then Q=*(P+0x10). It does not read O+0/O+4/O+8; the three auxiliary pointers are not consumed by this pass.
- It calculates six derived byte parameters O+0x28..O+0x2D using P[4], P[8..13], Q[3..5] and indexed tables at 0x80068D58, 0x80068FB8, 0x80069148, 0x80069348; clamps them to 32; sums into O+0x26.
- It builds two -1 terminated candidate lists at O+0x64 and O+0x70 using class tables, helper 0x800194E0, and fixed candidate IDs; builds an attribute mask at O+0x7C from Q[0] and 0x8006996C.
- Exact instruction-level logic and table addresses are in XA_SELECTOR_MANIFEST.md.
- This identifies a post-load object normalization stage, not the consumer of the auxiliary subtable pointers.

Open: later routines that read O+0/O+4/O+8; consumers of O+0x64/O+0x70/O+0x7C; separate zero-secondary-map behavior.

## 2026-12-09 checkpoint: P1 auxiliary subtable has a confirmed geometry-packet consumer

- In resource-1 function 0x8007809C, the first argument is an object index. The routine computes O=G+0x1A8+0x84*index, then loads P1=*(O+4) at 0x800780E4.
- It reads P1[0] as an offset in 16-bit halfwords and P1[1] as a record count. It sets its tuple pointer to P1+2*P1[0] and reads P1[1] consecutive 4-byte tuples.
- Tuple bytes 0 and 1 are sign-extended coordinate offsets; bytes 2 and 3 are used with per-object flags/selection branches. The function applies caller x/y inputs and flip bits 0x40/0x80 from O+0x48, then assembles four XY pairs and per-corner fields in a 0x28-byte packet.
- The object unique-resource ordinal at O+0x14 participates in atlas/VRAM placement calculations. Packet helpers called are 0x80033E30 and 0x80033DA0; the former sets packet header fields +3=0x09 and +7=0x2C.
- Across all 39 secondary graphics resources, P1 consists of 4-byte directory entries {u16 offset_in_halfwords,u16 tuple_count}; tuple data begins at P1+2*offset. The first directory entry is what this routine consumes.
- Validation: 38 resources have 18 P1 directory entries; resource 0xC8 has 25. First tuple counts are 4 (35 resources), 6 (0xBC/0xC9/0xD5), or 5 (0xC8). All 709 directory groups and referenced tuple spans remain bounded before P2.
- Example 0xB0 first entry {0x24,4} points to four signed-offset tuples: FC E6 00 03, F6 DE 00 00, F6 F0 00 04, EF E2 00 02.

**Open:** P1 caller/dispatch path and selection of non-first groups; P0 and P2 consumers; exact mapping from geometry groups to 16×24 image blocks remains unproven. Do not call these groups animation frames without evidence.

## 2026-12-09 checkpoint: zero entries in secondary map are not loader sentinels

- Consumer 0x8001828C reads a signed object-slot index at record+0; only a negative value terminates/skips the entry.
- It reads the mapped secondary ID at record+2 without testing for zero. If new, it calls 0x800148FC(ID,destination) at 0x80018338 and 0x80073E20 at 0x8001834C. Thus ID 0 would be sent through the type-3 loader; there is no special zero skip.
- The 34 main-descriptor keys plus 19 optional-template keys form 38 distinct observed Q[1] indexes. None intersects the seven zero secondary-map positions 0x0E,0x15,0x18,0x23,0x24,0x28,0x29.
- Current evidence therefore treats these zero entries as unused/reserved map positions for the enumerated static corpus, not runtime sentinel values. Do not claim full dynamic unreachability before every descriptor source is closed.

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

## 2026-12-09 correction: direct caller of P1 helper resolved

A direct resource-1 overlay callsite was found at runtime VA 0x80078DEC (raw image offset 0xD034): JAL 0x8007809C. The call's a0 comes from the object index in local descriptor sp+0xC90; the target computes O=G+0x1A8+0x84*object_index and reads P1=*(O+4). This closes the former open statement that no direct JAL callsite had been found. Do not assume it is the only dynamic entry.

## 2026-12-09 checkpoint: resource-1 P0/P2 scan has no confirmed consumer yet

- Resource-1 object-slot paths inspected so far confirm P1/O+4 use in 0x8007809C.
- The apparent triple load at resource-1 raw offset 0x18E94 (lw offsets 0/4/8) is a false lead: base register is assigned static address 0x80097924 at 0x18E90; the code copies a static 16-byte table into a temporary buffer. It does not read the boot object slot's O+0/O+4/O+8 fields.
- No P0/O+0 or P2/O+8 consumer is confirmed in the inspected resource-1 paths. This does not establish global absence; next inspect the other overlays and boot/runtime indirect helper paths.

## 2026-12-09 checkpoint: P0's four relative subregion offsets validated

Across all 39 decoded secondary resources, the first four P0 halfwords are strictly increasing byte offsets relative to P0 and partition the P0 region into four bounded contiguous subregions. Observed layouts:
- 35 resources: P0 length 0x60, offsets (0x08,0x1B,0x2E,0x47);
- 0xC5: length 0x44, offsets (0x08,0x18,0x28,0x35);
- 0xC8: length 0x6C, offsets (0x08,0x1B,0x2E,0x4D);
- 0xCB: length 0x5C, offsets (0x08,0x1B,0x2E,0x44).
Example B0 P0=[0x08,0x68), offsets (8,27,46,71), yielding subregions [8,27), [27,46), [46,71), [71,96). This is a structural directory only; the four sections' semantics and consumers remain unknown.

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

## 2026-12-09 checkpoint: resource-1 P0/P2 candidate triage expanded

Two additional apparent candidates were checked and ruled out:

- Resource-1 raw 0x15B80 (runtime 0x80081938) has nine direct callers. It reads signed bytes at descriptor +0x2E/+0x2F, calculates a 4-byte rectangle, and writes it through a2. It does not calculate the boot slot O=G+0x1A8+0x84*i or dereference O+0/O+4/O+8.
- Resource-1 raw 0x1A100 (runtime 0x80085EB8) has one direct caller at raw 0x02094. Caller raw 0x0200C–0x02098 initializes a separate descriptor, including +4=0x39, +6=4, +8=0x39, then calls the constructor. The constructor allocates four heap buffers through 0x80013418 and stores them at +0x30/+0x34/+0x38/+0x3C; destructor raw 0x1A1A0 releases them. This is not a boot object-slot P0/P2 path.
- Earlier false lead raw 0x18E94 remains a static 16-byte-table copy from base 0x80097924, not an O pointer dereference.

**Result:** no P0/O+0 or P2/O+8 consumer has been confirmed in the inspected resource-1 paths. This is a scoped negative result, not a proof of global absence. Continue with boot/callback paths and other overlays.

## 2026-12-09 checkpoint: resource-1 first confirmed P0 reader

- Function entry at resource-1 raw `0xA628` (runtime `0x800763E0)) loads G from `0x80066628`.
- Its loop forms the same boot object slot `O=G+0x1A8+0x84*i`: `$s16) starts at G, `$a1=$s16+0x1A8` at raw `0xA7F8`, and the loop increments `$s16) by 0x84 at `0xA8F8`.
- Raw `0xA854` executes `lw $a0,0x1A8($s16)`, directly loading `P0=*(O+0)`.
- Index is reduced to 0..3 from a global phase halfword at `G+0x5C` and object byte `O+0x42` (raw `0xA804–0xA828`). Raw `0xA858–0xA870` loads `P0[phase]` as a relative halfword offset and forms `record=P0+offset`.
- The record then supplies bytes copied/decoded into `O+0x44), `O+0x45), `O+0x47), and `O+0x48` (raw `0xA874–0xA8F0`). The path skips when `O+0x1C6 < 0x10`; otherwise it may call helper runtime `0x80073F74`.
- This proves the four P0 directory entries are consumed as selectable subregions. The semantic names of their records and the role of `0x80073F74` remain open. No P2/O+8 consumer is confirmed yet.

## 2026-12-09 checkpoint: first P2/O+8 consumer confirmed

- The P0 follow-up helper is resource-1 raw 0x81BC / runtime 0x80073F74. It receives the boot slot O in a0 and saves it in $s4 ($20).
- It reads P1=*(O+4) and processes a four-byte P1 tuple. Tuple byte 3 is loaded at raw 0x8740.
- If byte 3 < 0x10, the helper skips the P2 path. If byte 3 >= 0x10, instruction raw 0x8778 (lw $3,8($20), runtime 0x80074530) reads P2=*(O+8).
- The effective P2 lookup index is tuple_byte3 - 16. Raw 0x8784 reads a u16 at P2 + 2*index; raw 0x8790 adds the relative offset to P2, then the pointer is passed to helper raw 0x15604 at raw callsite 0x878C.
- This confirms a real P2 consumer. P0→P1→conditional P2 is now a proven call/data flow in the resource-1 object processing path.

**Open:** inspect raw helper 0x15604 to establish the P2 subrecord format; enumerate byte-3 values and reachable P2 indices across all 39 P1 tables. Do not assign visual/animation semantics from directory shape alone.

## 2026-12-09 correction: P2 call target is base EXE 0x80015604

The P2-selected pointer is passed at resource-1 raw callsite 0x878C. Its instruction bytes are 81 55 00 0C (JAL word 0x0C005581), whose absolute MIPS J-format target is 0x80015604 in the boot EXE. It is not resource1+raw 0x15604; the matching offset in the overlay is incidental. At the call, a0 is P2+selected_relative_u16 and a1 is the scratch/destination pointer in $s16. Decode the callee from boot.dis at VA 0x80015604 before assigning semantics. The prior reference to “helper raw 0x15604” is withdrawn.

## 2026-12-09 checkpoint: P2 resolves to compressed 6×24 image data

- Correct call target from resource-1 raw 0x878C is base-EXE VA 0x80015604 (boot code offset 0x5604), not resource1+0x15604.
- Base function 0x80015604 takes compressed source in a0 and output pointer in a1, reserves 0x6000 bytes stack workspace, uses scratchpad 0x1F800000, and emits decoded bytes to the supplied output. Its exact token grammar is still open; it is a separate decoder from LZSS function 0x800153C8.
- Resource-1 caller uses upload counter G+0x13D8, bounded to 0..20. Destination buffer is G+0x6E9C+0x120*counter.
- If P1 tuple byte 3 >= 16, it indexes P2 at tuple_byte3-16, adds the u16 relative offset, and passes the selected P2 subrecord to 0x80015604.
- After decode, caller sets RECT width=6 and height=24 and calls LoadImage wrapper 0x80031348 with the output buffer. The 0x120-byte stride is one staging slot per upload.
- P2 is therefore a directory of compressed 6×24 VRAM image payloads, selected by P1 tuple byte 3. The actual texture identity, pixel depth, and precise compression token format remain open.

## 2026-12-09 checkpoint: P1 tuple values bound actual P2 index range

- Parsed all P1 directory groups and four-byte tuples across all 39 secondary resources: 2,934 tuples total.
- Signed tuple byte 3 ranges 0–39. There are 881 tuples with values >=16; in the resource-1 helper, byte3>=16 selects P2 index byte3-16. Thus all observed P2 lookup indices are 0–23.
- Four remaining P2 directory indices 24–27 are not referenced by any tuple in the parsed 39-resource corpus.
- The first P1 group contains 163 tuples across the corpus and uses only byte3=0–9; it never enters P2. Later P1 groups contain all P2-producing values.
- P1 group selection is based on O+0x47 (resource1 raw 0x8208–0x8220). P0 parsing populates O+0x47 at raw 0xA8D8–0xA8F0, so P0-selected subregions choose which P1 group and hence which P2 record is consumed.
- Per-byte-3 frequencies for values 16–39 and exact P2 index mapping are stored in XA_SELECTOR_MANIFEST.md. Counts are static occurrences, not runtime invocation counts.

**Open:** determine which P0 phase/records produce each O+0x47 group index for actual object classes; inspect the P2-selected compressed byte records and map their output data shape/LoadImage destination. Four P2 entries 24–27 remain unreferenced in the current static tuple set.

## 2026-12-09 checkpoint: P0 initial record values select valid P1 groups

- Recovered the P0 initialization path: with O+0x44/O+0x45 initially zero, the code computes O+0x47 as P0record[1 + (P0record[1] >> 1)] after setting O+0x46 from 0xFE to 1.
- O+0x47 indexes the P1 directory in resource-1 raw 0x8208–0x8220.
- Across four P0 subregion starts for all 39 resources (156 starts), computed P1 group indexes are all in bounds. Distribution: group 0=109, 2=4, 4=3, 6=1, 8=2, 10=33, 15=4.
- The P1 groups selected by those 156 initial records contain 648 tuples; 109 have tuple byte3 >=16 and reach the P2 lookup. Their observed P2 indices are 1,3,5,6,7,9,10,11,13,14,15,16,17,19,21,23.
- This is only the first initialization record per P0 subregion. Later P0 cursor/state updates are not included.

**Open:** trace the O+0x44/O+0x45 nonzero/sequential branch; then decode the P2-selected payloads and verify actual output sizes/format against the 6×24 LoadImage upload.

## 2026-12-09 correction: P0→P1 initial group index formula corrected

The preceding checkpoint used the wrong expression `P0record[1 + (P0record[1] >> 1)]`; its group histogram and P2 occurrence counts are withdrawn.

Instruction review shows:
- raw 0xA8B4 reads P0record[2] and stores P0record[2]>>1 in O+0x45;
- raw 0xA8C8 reads P0record[3] into O+0x48;
- raw 0xA8E4 reads P0record[1];
- raw 0xA8F0 stores that byte directly into O+0x47.
Therefore initial P1 group index = P0record[1]. O+0x45 is a separate countdown field, not part of the index formula.

Recomputed 156 initial P0 subregion starts across all 39 resources:
- P1 group 0: 72; group 2: 1; group 4: 3; group 5: 1; group 8: 3; group 9: 2; group 13: 36; group 14: 2; group 15: 1; group 17: 33; group 21: 2. All are in bounds.
- Their selected P1 groups contain 649 tuples. 11 have byte3>=16 and select P2 indices: 1, 5, 10 (2x), 11 (2x), 12, 14 (2x), 15 (2x).
- This covers initial P0 records only; later O+0x44/O+0x45 progression is still open.

## 2026-12-09 checkpoint: full P0 counted-triplet streams mapped to P1/P2

The complete P0 data was parsed for all 39 secondary resources, all four subregions each:

- P0 grammar confirmed by resource-1 raw 0xA874–0xA8F0: leading u8 count, followed by count × 3-byte records. In each record byte 0 goes directly to O+0x47 and selects the P1 directory group; byte 1 is shifted right one and drives O+0x45 countdown; byte 2 is copied to O+0x48.
- Object O+0x44 is the count of remaining records and decrements when the next triplet is selected. Cursor O+0x46 advances by 3. Thus this is a sequential counted record stream, not one static first record per phase.
- All 156 subregions validate. 154 end exactly after declared triplets. Two have two trailing zero bytes: resource 0xC5 phase 3 (count 4) and 0xCB phase 3 (count 7). No truncated records or nonzero tails.
- Total records: 1,084. P1-group selection frequencies are recorded in XA_SELECTOR_MANIFEST.md; all group IDs 0–24 are used and each per-resource reference is in bounds.
- Triplet byte1 values: 0x02=34, 0x04=432, 0x06=516, 0x08=18, 0x0A=84. Triplet byte2 is zero in all 1,084 records. Do not yet label their semantics.
- Expanding every P0-selected P1 group with multiplicity yields 4,510 P1 tuples; 1,318 enter the P2 branch (P1 byte3 >=16). All P2 indices 0–23 are referenced; indices 24–27 are not referenced in this static corpus.
- The earlier “initial P0 record only” census remains a subset and is superseded as a whole-corpus reachability estimate by this complete sequence scan.

**Open:** identify the semantic meaning of P0 triplet byte1 and byte2 / O+0x45 and O+0x48; decode the distinct 0x80015604 bitstream to exact 6×24 image payload lengths and pixel format; map runtime object/state selection of the four P0 phases.

## 2026-12-09 checkpoint: P2 LZW-like decoder validated for all 1,092 image records

- Boot decoder 0x80015604 reconstructed as an LZW-style prefix/suffix dictionary decoder. Source is read as little-endian 32-bit words, most-significant bit first; initial width 9, first free code 0x103; 0x100 ends, 0x101 grows code width, 0x102 resets dictionary/width.
- Actual P2 record streams contain no reset/width-growth codes and remain 9-bit throughout.
- Parsed 28 P2 intervals in each of 39 graphics resources (1,092 total). Every stream decoded successfully to exactly 288 bytes (0x120), with zero failures or size mismatches. Compressed sizes range 32–212 bytes.
- This equals the caller's G+0x6E9C+0x120*counter staging slot and a LoadImage rectangle 6×24 VRAM words (6×24×2=288 bytes). LoadImage transfer units are 16-bit VRAM words; they do not declare the texture's texel depth.
- This closes the codec and byte-count/transfer-rectangle question for P2. The P2 texture TPF/texel depth and CBA/CLUT source remain open; do not infer 16bpp or identify a palette role from transfer size.
- Full instruction-level notes and validation scope are in XA_SELECTOR_MANIFEST.md.

## 2026-12-09 checkpoint: P2 upload atlas coordinates resolved

- Counter source: G+0x13D8, read at resource1 raw 0x8754; upload branch is skipped at >=21.
- Decode destination: G+0x6E9C+0x120*counter.
- After base decoder 0x80015604 returns, destination RECT is:
  - x = 0x1C0 + 6*(counter mod 6);
  - y = 0x100 + 24*floor(counter/6);
  - width=6, height=24.
- Coordinates calculated at raw 0x8794–0x87E8, LoadImage call at 0x87EC, counter increment/store at 0x87F4–0x87FC.
- The P2 directory index (P1 tuple byte3−16) selects the compressed image data; it is not the VRAM cell number. G+0x13D8 is a separate global upload ordinal.
- 21-cell capacity forms 6 columns × 4 rows (last row has 3 slots), VRAM origin (0x1C0,0x100), bounding rectangle 36×96.
- Mapping this atlas against the other root image section's 16×1 +16×6×24 upload path remains open.

## 2026-12-09 checkpoint: root upload atlas compared with P2 atlas

- Root uploader is resource-1 raw 0x8068 / runtime 0x80073E20. Boot call at 0x8001834C passes unique-resource ordinal $s5 in a1; it starts at zero and increments only for a new secondary ID at 0x800183CC. The initializer scans at most 32 object entries.
- Root image section: first 0x20 bytes uploaded as 16×1; next 0x1200 bytes are 16 images of 0x120 bytes each (6×24×16-bit).
- Root strip coordinates: q12=floor(N/12); x=0x2C0+16*(N mod12), y=0xF0+q12, w16,h1.
- Root tile coordinates: q6=floor(N/6), r6=N mod6; for k=0..15, z=16*r6+k, col=z mod10, row=floor(z/10); x=0x2C0+64*q6+6*col, y=24*row, w6,h24; source offset 0x20+0x120*k.
- P2 remains independent: counter G+0x13D8, destination G+0x6E9C+0x120*counter; x=0x1C0+6*(counter mod6), y=0x100+24*floor(counter/6), w6,h24.
- The nominal root upload rows occupy y=0–0xF3; P2 occupies y=0x100–0x15F. Same-sized rectangles do not share the same atlas or selector.
- Byte-level comparison: 624 root 6×24 blocks (512 unique) vs 1,092 P2 images (716 unique). One shared unique 288-byte sequence only: resource 0xC8 root tile13 equals its P2 indices21,23,26,27. This points to separate image collections with one reused payload, not duplicate paths.
- The exact formulas, call offsets, and shared SHA-256 are in XA_SELECTOR_MANIFEST.md.

**Open:** graphics-library packing of root X coordinates for ordinals 30–31 (raw formula enters the 0x400 band); consumer evidence for the 16×1 strip; visual names/roles for both image sets.

## 2026-12-09 checkpoint: P0 byte1 repeat count and byte2 XOR modifier; LoadImage dispatch limit

- P0 parser loads byte1, stores byte1>>1 to O+0x45, decrements O+0x45, then calls the P1/P2 helper. While O+0x45 remains nonzero, later updates skip selecting a new P0 triplet but call the helper again. Thus byte1/2 is the number of P1-helper passes for a triplet (1–5 in observed data), not the P1 group index. Static counts: 1=34, 2=432, 3=516, 4=18, 5=84 passes.
- Triplet byte2 is copied to O+0x48 and XORed with O+0x49 by helper raw 0x81BC before downstream per-tuple processing. All 1,084 static values are zero, so no observed record changes O+0x49.
- Base wrapper 0x80031348 (boot raw 0x21348) receives RECT* and image data pointer, calls 0x80031104 for a mode-dependent rectangle/bounds check, then forwards the original RECT pointer and data pointer to a function pointer loaded from global dispatch structure 0x8005C26C+8. There is no explicit 0x3FF mask in this wrapper.
- 0x80031104 does not rewrite the RECT in the inspected path; it can branch to a failure path depending on the runtime mode/bounds. The indirect callback target is not statically identified.
- Root ordinals 30–31 therefore have raw calculated X values >=0x400 and reach an unresolved runtime callback path. Do not infer success, masking, wrapping or rejection until the callback is identified.

Open: resolve the callback pointer initialization/target and its X packing; continue high-level meaning of P0 repeat/XOR bytes without overnaming them.

## 2026-12-09 checkpoint: LoadImage dispatch callback is EXE-resident, not external

- Global 0x8005C26C points to static structure 0x8005C22C (verified from PS-X EXE file offset 0x4CA6C).
- Structure +8 = 0x80032F10; structure +0x20 = 0x80032940 (EXE file offsets 0x4CA34 and 0x4CA4C).
- Base wrapper 0x80031348 calls 0x80032F10 with a0=0x80032940, a1=original RECT*, a2=8, a3=image data pointer.
- 0x80032F10 prepares/queues the request, waits for queue availability, then calls the saved 0x80032940 handler indirectly with original RECT* and image data. No RECT coordinate rewrite or 0x3FF mask occurs in 0x80032F10.
- This closes the claim that the callback target was not statically identifiable. Final GPU-command packing is still open; next inspect 0x80032940 and its downstream helpers for X handling at 0x400+.

## 2026-12-09 checkpoint: root ordinals 30–31 confirmed to wrap at the GPU X field

- Final handler 0x80032940 receives RECT* and image data from 0x80032F10. It may clamp only RECT.w/RECT.h against runtime maxima at 0x8005C278/0x8005C27A; it does not clamp RECT.x/y.
- At boot raw 0x22ABC it loads the original 32-bit RECT[0] (x/y) and writes it unchanged to the GP0 data port via pointer slot 0x8005C378. RECT+4 (w/h) is separately written at 0x22AD8 after possible size clamp.
- PS1 GP0 CPU→VRAM transfer has 10-bit X and 9-bit Y fields; Xpos is interpreted as X AND 0x3FF, Y independently as Y AND 0x1FF; no carry from X to Y (PSX-SPX GPU memory-transfer docs).
- Therefore root ordinal 30/31 raw X starts 0x400–0x43C are interpreted as 0x000–0x03C, wrapping to the leftmost VRAM band while retaining their separate computed Y rows. This is GPU-field wrap, not an EXE software mask.
- Previous open question about unknown X handling is closed. Whether those edge uploads are later used/overwritten remains open.

## 2026-12-09 checkpoint: root 16×1 strip is proven CLUT; root tiles are 4bpp

- In resource-1 raw 0xC394, `$18=FT4_packet_base+6`. Stores at 0xC4C4 (`+8($18)`) and 0xC47C (`+0x10($18)`) therefore write standard FT4 packet CBA at packet+0x0E and TPAGE at packet+0x16. The packet command 0x2C is initialized by 0x80033E30.
- CBA at raw 0xC480–0xC4C4 is `(y<<6)|(x/16)`, with `x=0x2C0+16*(N mod12)` and `y=0xF0+floor(N/12)`. These are exactly the 16×1 root strip LoadImage coordinates for the same unique-resource ordinal N. This proves that strip is the resource's 16-entry CLUT.
- TPAGE at raw 0xC454–0xC47C sets `TBX=11+floor(N/6)` and zeroes TBY/ABR/TPF bits. PS1 TPF=0 means 4bpp; page X base is `0x2C0+64*floor(N/6)`, aligned with the root tile bands.
- Root tiles are stored 6 VRAM halfwords ×24 rows. At 4bpp, four texels occupy each 16-bit halfword, so each logical root tile is 24×24 texels and indexes its 16-entry CLUT. The 0x120-byte raw tile size is consistent.
- This proof applies to root tuples taking the byte3<16 branch. P2 takes the byte3>=16 branch before these CBA/TPAGE stores; do not assume P2 is also 4bpp until its draw state is traced.
- Instruction detail and external hardware references are in XA_SELECTOR_MANIFEST.md.

## 2026-12-09 checkpoint: P2 FT4 branch skips root CBA/TPAGE calculation

- Resource-1 FT4 helper 0x8007809C loads tuple byte3 at raw 0xC440. `slti byte3,0x10` at raw 0xC448 branches to raw 0xC500 when byte3>=16.
- The root-only fall-through writes TPAGE at raw 0xC47C (packet+0x16) and CBA at raw 0xC4C4 (packet+0x0E). The P2 branch jumps over both stores.
- Thus root 4bpp/CLUT proof applies only to byte3<16. P2's CBA/TPAGE must come from another packet setup/default source or other path; current evidence does not tell whether fields are zero, inherited, or set elsewhere.
- This is a confirmed negative result within 0x8007809C. Next locate the P2 packet-buffer initialization and final drawing state before assigning P2 color depth.

## 2026-12-09 checkpoint: P1 helper packet output uses two alternating 0x140-byte banks

- Resource-1 initializer calls boot getter 0x80034450 at raw 0xCA7C. It returns halfword 0x8006819C.
- Boot setup 0x80033F00 clears that halfword at raw 0x23F44. Boot routine 0x80034600–0x80034678 toggles it by storing `old_value < 1` at raw 0x24678; observed state is therefore 0/1.
- Resource-1 caller computes output pointer `sp+0xD38+0x140*selector` at raw 0xCFFC–0xD020 and passes it in a3 to P1 helper at raw 0xD034.
- P1 helper emits packets with 0x28-byte stride (raw 0xC590); the bank size 0x140 is exactly eight packets. The two bases are sp+0xD38 and sp+0xE78. This establishes two alternating packet-staging banks, not an ordinal or an unbounded counter.
- Base packet header helper 0x80033E30 sets only combined-packet bytes +3=0x09 and +7=0x2C. Root tuple path writes CBA +0x0E and TPAGE +0x16; P2 tuple path bypasses both stores. Caller computes the bank pointer but has no store to those fields before helper execution.
- Because the two banks alternate and stack storage is reused, prior contents may persist. Current static evidence does not establish who first writes P2 packet CBA/TPAGE or whether the renderer intentionally reuses old values. Do not infer zero, 16bpp, or a particular P2 page yet.

**Open:** trace all writes/lifetimes for the two 8-packet banks and find the initial/alternate writer of CBA/TPAGE for P2 records. Full instruction addresses are in XA_SELECTOR_MANIFEST.md.

## 2026-12-09 checkpoint: boot dispatcher entry to the resource-1 object initializer identified

- Boot EXE raw 0xC480 dispatches on state halfword G+0x16C through function table 0x800111F4.
- State entry 7 is at table VA 0x80011210 and targets resource-1 VA 0x8007858C. The direct boot JAL is raw 0xC514; a0 remains *(G+0x1384), loaded at raw 0xC498.
- Resource-1 VA 0x8007858C is overlay raw offset 0xC7D4. It allocates a 0x1000-byte stack frame; it later calls P1/FT4 helper at raw 0xD034/VA 0x80078DEC with output pointer inside that frame.
- The packet output bank pointer is built as sp+0xD38+0x140*selector. Each packet stride is 0x28, so each 0x140 bank holds exactly 8 packets. Corrected the manifest's editorial typo to this exact ratio.
- The 0/1 selector is a shared boot-global value returned by 0x80034450 and toggled by 0x800345F0. Five direct JAL sites to the toggle helper exist at boot raw offsets 0x2DE0, 0x3B34, 0x6208, 0x7A08 and 0x7C28; their local conditions/context are recorded in the manifest.

**Open:** invocation cadence of dispatcher state 7 relative to toggle calls; any producer of P2 packet CBA/TPAGE at +0x0E/+0x16. The boot dispatcher itself neither passes nor initializes the packet-bank memory.

## 2026-12-09 checkpoint: state-7 dispatcher cadence bounded to its direct caller

- Boot function 0x80019B7C (raw 0x9B7C) prepares the descriptor/object state, calls 0x80017C64 for the slot at descriptor+0x174, then runs setup helpers 0x80012D80, 0x80019C74, 0x80019D6C and 0x8001E094.
- It calls dispatcher 0x8001C480 once at raw 0x9C0C. The dispatcher independently loads a0=*(G+0x1384) and selects the handler by G+0x16C. For state 7, table entry 7 targets resource-1 VA 0x8007858C.
- After the dispatcher returns, 0x80019B7C calls 0x80076AFC, 0x80019DAC and 0x800763E0, then branches based on s0+0x19E. The function contains no local loop repeating the dispatcher call each frame.
- This proves one dispatch in this preparation path, not a per-frame event loop. Other callers of 0x80019B7C may re-enter it; global cadence remains open.
- Therefore the two 0x140-byte packet banks inside the state-7 handler's 0x1000-byte stack frame cannot be assumed to persist across handler invocations or to inherit P2 CBA/TPAGE from a previous invocation.

**Open:** enumerate callers of 0x80019B7C and establish lifecycle/re-entry conditions; locate the true P2 packet-field initialization or reuse path.

## 2026-12-09 checkpoint: direct caller of 0x80019B7C and optional-list preparation found

- One direct boot-EXE JAL to 0x80019B7C exists at raw 0x19050. Its caller begins at raw 0x18F2C and allocates a 0x60-byte frame.
- Caller 0x80018F2C builds the optional pointer list from 12 wrapper slots (stride 0x38): active marker at object+0x56+i; selected six-byte record index at wrapper+0x90; six-byte record pointer Q=object+0x31C+6*index stored at wrapper+0x8C; wrapper pointer P=wrapper+0x7C appended to a local list. The local descriptor starts at sp+0x10.
- It then calls 0x80019B7C with a0=sp+0x10 at raw 0x19050. After return, it calls 0x80016144.
- 0x80019B7C itself has one direct dispatcher JAL at raw 0x9C0C to 0x8001C480; state 7 resolves to resource-1 VA 0x8007858C.
- The two loops over 12 wrappers and optional slots build the descriptor before the call; they do not wrap/repeat the dispatcher call. Static scan finds one direct 0x80019B7C callsite, but indirect/re-entry paths are not excluded. Do not label the handler per-frame.
- The 0x8007858C handler allocates its own 0x1000-byte frame and makes two 0x140-byte packet banks inside that frame. The caller chain does not show packet bytes persisting across calls.

**Open:** search callers/indirect references to 0x80018F2C and re-entry paths; trace return handling after 0x80016144; continue P2 CBA/TPAGE field provenance.

## 2026-12-09 checkpoint: auxiliary handlers are not the missing P2 FT4 CBA/TPAGE source

- Resource-1 VA 0x80081904 (overlay raw 0x15B4C) passes script bytes at 0x8006C134 (beginning `NOW LOADING`), G+0x146C, and G+0x142C to boot helper 0x80020028. It has no P1-bank pointer and no CBA/TPAGE store.
- Resource-1 VA 0x800819C0 (overlay raw 0x15C08) constructs a separate GT4 record at `fp+0xA9FC`, with `fp=*(G+0x1384)`. It explicitly writes CBA=0x7C80 at packet+0x0E and TPAGE=a2−16 at packet+0x16. The state-7 call passes a2=0x2E, giving TPAGE=0x001E for that GT4 record.
- State-7 reaches 0x800819C0 at overlay raw 0xD094, after the P1 helper. The GT4 destination is separate from the P1 FT4 banks at sp+0xD38/sp+0xE78. No copy or shared packet base has been demonstrated.
- Therefore the exact CBA/TPAGE producer for P2 FT4 packets is still **open**. Do not assign 0x7C80/0x001E to P2 based on this adjacent GT4 call.

**Transfer-size correction:** P2's 6×24 LoadImage rectangle counts 16-bit VRAM words, not texels. The 0x120-byte payload proves a 6-word ×24-row transfer only; it does not prove 16bpp texture depth. Root TPF=0 is a separate, root-only result.

## 2026-12-09 checkpoint: corrected state-7 stack layout and P2 field status

- Added 0x80081938 rectangle classifier: it reads signed object bytes +0x2E/+0x2F, quantizes them in 16-unit steps, writes four bounds and returns class 0..3. Nine direct callers; no direct association with the P1 packet banks.
- Corrected the state-7 stack arithmetic. Let C=SP at boot callsite 0x80019050. The dispatcher has a 0x18-byte frame; state-7 handler SP=C−0x1038. P1 bank bases are C−0x300 and C−0x1C0.
- Earlier preparation chain: 0x80019B7C frame 0x20 → 0x80017530 frame 0x28 → 0x80017D3C frame 0x150 → 0x800148FC frame 0x848. The deepest loader SP is C−0x9E0.
- The final 0x800148FC call in 0x80017D3C is at raw 0x8644; RA=0x8001864C is saved at C−0x19C, which aliases bank 1 packet 0 offset +0x24..+0x27. The previous claim that this store hit CBA is withdrawn.
- Bank 1 first-packet CBA/TPAGE addresses map to 0x800148FC frame offsets +0x82E/+0x836. These lie within the local area passed at SP+0x828 to helper 0x8003E14C. This proves address overlap only; the precise bytes written by that helper are unverified. Bank 0's first CBA/TPAGE map to offsets +0x6EE/+0x6F6 in the same frame.
- Post-loader setup calls have not yet been audited for writes to these exact addresses. Final P2 CBA/TPAGE remains open; no inferred value has been assigned.

### Progress measurement — 2026-12-09 (rebased to include VAB/SEQ)

**Current aggregate technical-documentation coverage: 75.5% across 11 equally weighted areas.** The previous 76.0% figure used 10 areas and omitted the separately tracked VAB/SEQ stream workstream. Adding that area at 70.8% yields `(760.0 + 70.8) / 11 = 75.5%`. This is a denominator correction, not a regression in completed work; it is not a build/playability percentage.

| Research area | Completion |
|---|---:|
| PS-X EXE, resource container and load structure | 100% |
| XA selector table → physical sidecar-sector mapping | 100% |
| P0 counted-record grammar and full 39-resource corpus | 100% |
| P1 directory, tuple grammar and static coverage | 100% |
| P2 offset directory, LZW decoder and upload atlas | 100% |
| Root FT4 texture path, 4bpp TPAGE and 16-entry CLUT | 100% |
| P2 FT4 CBA/TPAGE/TPF provenance | 55% |
| Runtime state dispatch and packet-bank lifetime | 65% |
| Visual identity of atlas entries / object-to-image semantics | 20% |
| Logical XA track/event names and content attribution | 20% |
| VAB/SEQ resource lookup, header loading and stream-record grammar | 70.8% |
| **Rebased mean** | **75.5%** |

The VAB/SEQ row has a separate six-item denominator: lookup mapping 100%; direct caller audit 100%; pBAV/pQES loader hand-off 100%; stream-pool lifecycle 100%; SEQ record initializer 25%; triplet output +4 intent/indirect-use boundary 0%. Mean = 70.8%.

The active P2 CBA/TPAGE subtask is **55%**: P2 selection, packet layout, both bank addresses, nearby GT4 initialization and prior-stack aliases are mapped; the actual final writer/value at the P2 FT4 CBA/TPAGE offsets is still missing.

## 2026-12-09 checkpoint: CD helper parameters do not write P2 bank-1 CBA/TPAGE aliases

**Confirmed:**

- In boot function `0x800148FC` (frame size `0x848`), the P2 bank-1 first-packet CBA and TPAGE aliases are at this function's current `sp+0x82E` and `sp+0x836`, respectively. This follows the previously documented common caller-SP reference and bank layout.
- The call at `0x80014938` invokes `0x8003E14C` with command `0x0E`, `a1=sp+0x828`, and `a2=0`; its delay slot stores the Setmode parameter byte `0xA0` at `sp+0x828`. `0x8003E14C` forwards the arguments to `0x8003EF64`. The latter handles command `0x0E` by **reading** `a1[0]` and storing that byte to global `0x8006197C`; it does not write to the pointed-to stack buffer.
- The command-`0x02` call at `0x80014980` passes `a1=sp+0x810`, `a2=0`. `0x8003EF64` copies four bytes **from** that parameter block to globals `0x80061978..0x8006197B`; it does not write back to the stack block.
- The remaining calls to `0x8003E14C` in this loader pass `a2=0). The lower dispatcher’s optional seven-byte output copy is guarded by the captured `a2) pointer and is skipped when it is null. The command-`0x06`/`0x09` calls therefore provide no destination pointer for a stack write.
- Consequently, this particular `0x800148FC → 0x8003E14C → 0x8003EF64` path does **not** overwrite the aliased bytes at `sp+0x82E` or `sp+0x836`. The address overlap with the helper's parameter area is real, but this helper path is not the writer that supplies the P2 CBA/TPAGE values.

**Still open:**

- Audit the other loader operations and the subsequent setup calls in `0x80017530` / `0x80019B7C` for stores to the exact bank-0 and bank-1 CBA/TPAGE addresses. This negative result excludes only the traced `0x8003E14C) path; it does not prove the bytes are never overwritten.

## 2026-12-09 checkpoint: conditional post-loader path re-enters 0x800148FC and its packet banks alias earlier P1 buffers

**Confirmed:**

- After the original `0x80017D3C` loader chain returns, boot function `0x80019B7C` calls `0x80012D80` at `0x80019BEC`. In `0x80012D80`, the branch at `0x80012E38` calls `0x80012BE4` when all three conditions hold: global `0x80063AA4 == 1`; `(*(u16*)0x80063AA8 & 0x010F) == 0x010F`; and `(*(u16*)0x80063AB6 & 0x0800) != 0`.
- `0x80012BE4` calls `0x80017070` at `0x80012D40`; `0x80017070` calls `0x80016E6C` at `0x80017078`.
- `0x80016E6C` makes repeated calls to the same `0x800148FC` loader used in the original P1 path: resource IDs 5 and 6 at `0x80016EE0` and `0x80016F04), then IDs 7 and 8 at `0x80016F9C` and `0x80016FB8`. It also calls `0x8001479C` for IDs 9–12.
- Relative to original anchor C (SP immediately before boot call `0x80019050 → 0x80019B7C)), the nested call frames are: `0x80019B7C` = `C−0x20`; `0x80012D80` = `C−0x40`; `0x80012BE4` = `C−0x70`; `0x80017070` = `C−0x88`; `0x80016E6C` = `C−0xB0`; nested `0x800148FC` = `C−0x8F8`.
- Applying the already-proven `0x800148FC` packet-bank layout to this second invocation gives bank 0 at `C−0x218) and bank 1 at `C−0xD8). The nested bank 0/bank 1 packet ranges therefore intersect the earlier P1 bank ranges `[C−0x300,C−0x80)`.
- The earlier packet bank-1 CBA/TPAGE aliases `C−0x1B2` and `C−0x1AA` map into nested invocation bank 0, packet index 2, at packet offsets `+0x16` and `+0x1E), respectively. These are addresses within the nested 0x28-byte packet slot.

**Not yet proven:**

- Address overlap does not by itself prove a store to those exact bytes. The precise nested resource tuple/packet contents and whether this conditional branch executes before the state-7 handler consumes the original P2 packet bank remain to be established.
- The earlier CD helper result remains valid: the `0x800148FC → 0x8003E14C → 0x8003EF64` command path reads the stack parameter blocks and does not itself write the old CBA/TPAGE aliases. The newly identified repeated `0x800148FC` path is a separate possible writer and must be audited.

**Next:** establish the runtime conditions/order for the `0x80012D80` branch, then trace nested `0x80016E6C` calls through `0x800148FC` to determine whether nested packet 2 writes FT4 fields at `C−0x1B2/C−0x1AA`.

## 2026-12-09 checkpoint: resource-3 payload contains a temporary mask of global 0x80063AA8

**Confirmed from static payload bytes:**

- In EPICA directory resource ID 3, raw payload offset `0x5CAC` begins a function-like MIPS block with `addiu sp,-0x20`, sets `$s2=0x80060000`, and loads the halfword at `$s2+0x3AA8` (`0x80063AA8`).
- At resource-3 raw offset `0x5CCC`, it writes `$s0 & 0x0FFF` to `0x80063AA8`; at raw offset `0x5CD8` it calls target VA `0x80070DBC`; at raw offset `0x5CE0` it restores the original `$s0` halfword.
- The conditional entry test in boot `0x80012D80` checks `(0x80063AA8 & 0x010F) == 0x010F`. The temporary `& 0x0FFF` preserves all those tested bits; the payload block neither sets nor clears that tested low-bit pattern during its temporary mask.

**Address/base correction:**

- The runtime load base for resource ID 3 and the caller path for this raw block have not been proven. Do **not** label raw offset `0x5CAC` as runtime VA `0x80075CAC` without independent relocation/load-base evidence.
- Under the separately documented resource-1 mapping (base VA `0x8006BDB8`), VA `0x80075CAC` corresponds instead to resource-1 raw offset `0x9EF4`, which contains different instructions. This demonstrates why the two address spaces must not be conflated.
- Target VA `0x80070DBC` is not yet resolved to a confirmed runtime function for this resource-3 payload. The earlier statement that this is a scoped mask around a known runtime call is withdrawn.

**Open:** establish resource-3's actual runtime base/caller; resolve target VA `0x80070DBC`; identify the actual writer/provisioning path for `0x80063AA8 & 0x010F` and `0x80063AB6 & 0x0800`; determine whether the target/callback path can re-enter boot `0x80012D80` while the temporary mask is active.

## 2026-12-09 checkpoint: direct stores to selector-gate globals are limited to boot reset and resource-3 temporary mask

**Confirmed by a 4-byte-aligned instruction sweep of the full boot EXE and extracted EPICA code payloads 0–3:**

- Boot EXE `0x80012BE4` clears global halfword `0x80063AB6` at `0x80012C9C` and global halfword `0x80063AA8` at `0x80012CA8`. The two clears are in the same initialization routine, before its call to `0x80017070` at `0x80012D40`.
- The only overlay direct-store pair found to global `0x80063AA8` is in EPICA resource ID 3 raw offsets `0x5CCC` and `0x5CE0`. The base register is explicitly initialized with `lui $s2,0x8006` at raw `0x5CB4`; the stores are the temporary `& 0x0FFF` mask and restoration of the saved halfword.
- No direct immediate-offset store to global `0x80063AB6` was found in the four extracted overlay payloads 0–3. No other direct immediate-offset store to global `0x80063AA8` was found in payloads 0–2.
- Numerous reads of `0x3AA8` and `0x3AB6` occur in the boot/overlay payloads; the sweep distinguishes those reads from the above writes.

**Scope boundary:** this is a static sweep for aligned MIPS store instructions using the direct displacement fields observed for these globals in the inspected images. It does not exclude indirect writes through a computed pointer, DMA/memory-copy routines, a runtime-generated address, or code outside the boot EXE and extracted code-bearing payloads 0–3. It also does not establish resource ID 3's runtime load base/caller.

**Implication:** the boot routine `0x80012BE4` resets both gate fields together. The overlay's observed resource-3 path only temporarily masks/restores `0x80063AA8`; it does not set the tested `0x010F` pattern or the `0x0800` bit in `0x80063AB6`. The producer of the gate values therefore remains open.

**Next:** inspect callers/state around the writes to global word `0x80063AA4`, and trace the boot-side object/state path that can populate `0x80063AA8` and `0x80063AB6` between the reset and the later `0x80012D80` test.

## 2026-12-09 checkpoint: global 0x80063AA4 is re-armed only after resource-5–12 setup; one caller explicitly gates out the nested reload

**Confirmed:**

- Boot function `0x80016E6C` builds/loads the secondary resource set: IDs 5 and 6 through `0x800148FC` at `0x80016EE0` and `0x80016F04`; IDs 7 and 8 through `0x800148FC` at `0x80016F9C` and `0x80016FB8`; IDs 9 and 10 through `0x8001479C` at `0x80016FD4` and `0x80016FF0`; and IDs 11 and 12 through `0x8001479C` at `0x8001700C` and `0x80017018`.
- After loading/preparing these resources, the function calls `0x80013C58` at `0x80017028`, writes the returned handle into global `0x800665B0`, prepares additional global fields, and stores the literal value 1 into global word `0x80063AA4` at `0x80017054` (the delay slot of `jal 0x800134F8`).
- Boot wrapper `0x80017070` calls `0x80016E6C` at `0x80017078`, then calls `0x80029898`, and returns. Boot initializer `0x80012BE4` clears `0x80063AB6` and `0x80063AA8` at `0x80012C9C/0x80012CA8` before calling `0x80017070` at `0x80012D40`. Therefore that initialization path clears both gate halfwords, reloads resources 5–12, and only then re-arms `0x80063AA4` to 1.
- A separate boot function beginning at `0x8002A808` explicitly clears global word `0x80063AA4` at `0x8002A850`, then calls the gate checker `0x80012D80` at `0x8002A854`. The checker reads the word and requires it to equal 1 at `0x8002DFFC/0x8002E004`; for this call site the check is guaranteed false. The caller later restores the global word to 1 at `0x8002A910`, after its intermediate update path.

**Interpretation boundary:** `0x80063AA4` behaves as a gate/phase latch for the conditional secondary-resource path; the code proves its set/reset order, not a higher-level source name. Its value alone does not establish that the `0x3AA8/0x3AB6` halfword conditions are set.

**Open:** identify the producers of the `0x010F` pattern in `0x80063AA8` and the `0x0800` bit in `0x80063AB6`; audit the other `0x80012D80` callers to distinguish those which can enter the resource-5–8 reloader from those which explicitly force `0x80063AA4=0` first.

## 2026-12-09 checkpoint: three boot-side update loops force the secondary-loader gate off during their checker call

**Confirmed:**

- In addition to the loop at `0x8002A808`, boot function `0x8002D3E0` clears global word `0x80063AA4` in the delay slot of `jal 0x80052014` at `0x8002D414`, calls `0x80012D80` at `0x8002D41C`, and later restores `0x80063AA4=1` at `0x8002D4C0` before returning.
- The separate boot-side loop containing `0x8002E0D4` uses the same order: clear `0x80063AA4` at `0x8002E0D4`, call `0x80012D80` at `0x8002E0D8`, then restore `0x80063AA4=1` at `0x8002E184` before returning.
- Since `0x80012D80` tests `lw(0x80063AA4)==1` before checking `0x80063AA8`/`0x80063AB6`, the secondary-loader branch is guaranteed not to run on these three call sites (`0x8002A854`, `0x8002D41C`, `0x8002E0D8`).

**Scope boundary:** this excludes the nested resource-5–8 reloader only for these three specific caller paths. Other `0x80012D80` call sites may enter with `0x80063AA4==1` and remain to be classified.

**Next:** classify the remaining boot and resource-1 calls to `0x80012D80`, prioritizing the main caller at `0x80019BEC` and the overlay call at `0x800737D4`; determine whether either can enter the conditional resource-5–8 path before state 7.

## 2026-12-09 checkpoint: resource-3 internal absolute-call graph strongly identifies the shared overlay base

**Strongly inferred — not yet confirmed from the loader destination field:**

- Resource ID 3 raw offset `0x5CAC` contains `JAL 0x80070DBC` at raw `0x5CD8`. If this overlay uses the established resource-1 overlay base `0x8006BDB8`, the target VA `0x80070DBC` is exactly resource-3 raw offset `0x5004`.
- Resource-3 raw `0x5004` begins with a normal function prologue (`addiu sp,-0x10`). Its fixed-address calls target `0x80071A64`, `0x80071B50`, and `0x80071F90`; subtracting base `0x8006BDB8` gives resource-3 raw offsets `0x5CAC`, `0x5D98`, and `0x61D8`, each of which begins another valid function prologue in this same payload. The `0x5CAC` function also calls back to `0x80070DBC`.
- This closed internal call graph is strong evidence that the resource-3 payload is intended to execute at the same `0x8006BDB8` overlay base as resource 1. At that base, its raw `0x5CAC` mask wrapper is runtime VA `0x80071A64`, and its raw `0x5004` state/update helper is runtime VA `0x80070DBC`.
- The same VA `0x80070DBC` maps to resource-1 raw `0x5004`, which is a zero instruction followed by a function epilogue, not the resource-3 function body. This is consistent with resource 1 and resource 3 being alternative overlays occupying the same runtime window.

**Confirmed behavior inside the strongly mapped resource-3 code:**

- The candidate function at raw `0x5004` reads global halfword `0x80063AB6`; bit `0x0100` controls writes to fields `+0x908`, `+0x91E`, and `+0xBBA` of the object pointer loaded from `0x80085EF8`; bit `0x0800` toggles object field `+0x924`.
- It also reads global `0x80063AA8` and tests bits `0x0004`, `0x0008`, `0x0001`, and `0x0002` while updating object fields beginning at `+0x90A`/`+0x90C` and associated counters. It does not directly store to either global flag halfword in the inspected function.
- The mask wrapper at raw `0x5CAC` temporarily strips the upper nibble of `0x80063AA8` around this function and restores the original value. The boot gate's `0x010F` mask and the separate `0x80063AB6 & 0x0800` test are not changed by that operation.

**Remaining proof gap:** recover the resource-3 loader invocation/destination to verify the exact base, rather than relying solely on the payload's mutually consistent absolute JAL graph. Keep the 0x8006BDB8 mapping marked inferred until that loader path is read.

**Next:** trace the loader call that places resource ID 3 into the overlay window; then find indirect producers for `0x80063AA8`/`0x80063AB6` flags consumed by the mapped update routine.

## 2026-12-09 checkpoint: indirect input mapper is the confirmed writer of 0x80063AA8 and 0x80063AB6

**Confirmed:**

- Boot checker `0x80012D80` runs the input-record dispatcher `0x80012E94`, evaluates the secondary-resource gate, and then calls input mapper `0x80013190` twice: at `0x80012E50` with `a0=0x80063990`, `a1=0x80053558`; and at `0x80012E60` with `a0=0x800639B2`, `a1=0x80053574`.
- The first 0x38 bytes of the descriptor table at `0x80053558` contain pointer fields: `+0x00 → 0x80063AA8`, `+0x04 → 0x80063AB6`, `+0x08 → 0x80063AAE`, `+0x0C → 0x80063AAC`, `+0x10 → 0x80063AB4`, `+0x14 → 0x80063ABA`, `+0x18 → NULL`, then additional pointer fields at `+0x1C..+0x30`. The second table at `0x80053574` begins with `0x80063AAA`, `0x80063AB8`, `0x80063AB2`, `0x80063AB0`, `0x80063AB5`, `0x80063ABA`, then NULL.
- In `0x80013190`, when the input record byte 0 is nonzero it follows the reset/disconnect path: writes `0xFF` to the table's `+0x14` target and clears the pointed-to halfword fields at `+0x00`, `+0x04`, and `+0x08`.
- For input-record type nibble `4` (`record[1] >> 4 == 4`), it reads the prior halfword through `*(table+0)`, saves it at `table+0x18`, constructs the new 16-bit state as `~((record[2] << 8) | record[3])`, and writes that value through the pointer at `table+0` (for slot 0, this is global `0x80063AA8`). It computes `new & (old ^ new)` and writes that rising-edge mask through the pointer at `table+4` (for slot 0, global `0x80063AB6`).
- For input-record type nibble `1`, it updates the same pointer pair using the restricted `~record[3] & 0x000C` mask and also writes record bytes 4 and 5 through the table's `+0x0C` and `+0x10` pointer fields. Type nibble and transition state are retained via the table's `+0x14` pointer.
- Thus the earlier direct-store sweep was incomplete for these globals because it only counted direct absolute-address stores: `0x80013190` writes via a runtime pointer loaded from the descriptor table. This is the confirmed writer path for slot-0 `0x80063AA8` current state and `0x80063AB6` newly-active edge bits.

**Still open:** identify where the two input records at `0x80063990` and `0x800639B2` are filled/refreshed, what hardware/API input type nibble 1 vs 4 represents, and whether the gate check at `0x80012D80` observes the previous or just-refreshed input sample in the full dispatcher cadence.

## 2026-12-09 checkpoint: second input accessor confirms two 34-byte raw slots and extracts fields 4–5

**Confirmed:**

- Boot helper `0x80013340` chooses the raw input slot from argument `a0`: slot 0 base is `0x80063990`; any nonzero slot selects `0x800639B2` (`base + 0x22`, i.e. 34 bytes).
- It checks raw record byte `+0` for zero, then checks the upper nibble of byte `+1` for the value 1. Only when both conditions pass does it copy raw bytes `+4` and `+5` into two consecutive 16-bit words at caller output pointer `a1`; otherwise both output halfwords are zeroed.
- This independently confirms the 34-byte slot spacing and that both buffers hold structured raw input records whose first two bytes are status/type fields. It does not by itself identify the external device/protocol or which runtime callback writes the records.
- A full aligned direct-call scan of the current boot disassembly and overlay payload disassemblies found no `JAL 0x80013340`; the helper may be reached indirectly or from an image/path not covered by this direct-call list.
- The only two direct callers of `0x80013190` remain the slot-0 and slot-1 mapper calls inside `0x80012D80`. Its current-state/edge-state writes are indirect through descriptor table `0x80053558` / `0x80053574`.

**Next:** trace who fills `0x80063990` and `0x800639B2`, starting from input/SIO-related initialization and callback registration; identify the role of helper `0x80013340` via indirect xrefs. Avoid naming a controller model or protocol until its producer is identified.

## 2026-12-09 checkpoint: the known 0x80063A10 callback registrations are one-shot data-transfer callbacks, not raw-input acquisition

**Confirmed:**

- Boot caller at VA `0x8001EB2C` registers callback `0x8001EBDC`, argument pointer `sp+0x45C`, and `a2=0` through `0x80012F94`. Since `0x80012F94` stores state 1 when `a2 != 1`, this is a one-shot registration, not a persistent callback.
- The callback `0x8001EBDC` iterates a list/count at `*(arg+0x30)` and, for each populated entry, builds a small transfer descriptor on its stack and calls `0x80031348`. That helper calls `0x80031104` for setup and then calls a method at `(*(0x8006C26C)+0x08)` with the saved backend/context pointer and transfer descriptor. This is a queued backend transfer operation; the examined body does not reference or write the raw input buffers `0x80063990` / `0x800639B2`.
- Resource-1 caller VA `0x80086350` registers callback `0x8008638C` with `a1=sp+0x454`, `a2=0`. This is also a one-shot entry. Its examined loop similarly invokes `0x80031348` for repeated transfer descriptors; it does not reference the two raw input buffers.
- A direct-call search across the inspected boot EXE and extracted overlay payloads 0–3 finds these as the two visible direct registration sites for `0x80012F94`. This does not exclude calls in unexamined payload IDs or computed callback registration.
- Therefore the two currently known registrations in the `0x80063A10` callback table do not explain who fills `0x80063990` / `0x800639B2`. The callback dispatcher runs before the AA8/AB6 gate test, but its known registered callbacks are not the raw-input producer.

**Next:** inspect SIO/device initialization around `0x80030D20`, the BIOS call wrapper `0x80033D30` (`t2=0xA0,t1=0x49`), and the backend object/vtable stored at `0x80062EA4`; trace whether initialization configures a serial/PAD transfer DMA/IRQ path to the two 34-byte buffers. Do not assign a device label based solely on packet size.

## 2026-12-09 checkpoint: A0(0x49) in 0x80030D20 is GPU GP0 command output, not controller initialization

**Confirmed from the binary and external BIOS call reference:**

- Boot `0x80030D20` loads the object pointer from global `0x8006C26C`, masks it with `0x00FFFFFF`, and passes it as `$a0` to helper `0x80033D30`.
- `0x80033D30` loads `$t2=0xA0`, jumps to BIOS vector `0xA0`, and places `$t1=0x49` in the delay slot. Thus it invokes BIOS A-function `A0(0x49)` with the masked object value as the argument.
- The PSX-SPX BIOS GPU-function reference identifies `A(49h)` as `GPU_cw(gp0cmd)`, which writes the command word to GP0 register `0x1F801810` after GPU synchronization. The PSXDev kernel-call table independently lists `A0:49` as `GPU_cw`.
- Therefore the `0x80030D20 → 0x80033D30 → BIOS A0(0x49)` sequence is an explicit GPU-command path, not evidence for pad/SIO controller setup. Do not pursue it as the producer of `0x80063990` / `0x800639B2` unless a separate data-flow edge is found.

**External references:**

- PSX-SPX, BIOS GPU functions, A(49h) GPU_cw: https://psx-spx.consoledev.net/ps1/kernelbios/gpu-functions/
- PSXDev, Playstation Kernel Calls, A0:49 GPU_cw: https://psxdev.narod.ru/docs/syscall.html

**Next:** continue from the unresolved 34-byte raw input buffers, and locate the independent producer through direct/indirect references to the serial I/O registers, event handlers, or input-driver state. Do not confuse the GPU callback transfer table with input acquisition.

## Correction: resource-3 overlay base is confirmed by the boot loader/dispatcher

**Confirmed from the boot EXE:**

- Fixed overlay destination is `0x8006BDB8`, stored at `0x80010000`; the resource selector table at `0x800100B8` contains `[0,1,2,3]`.
- `0x80014748(index,destination)` selects the resource ID from that table and forwards to raw loader `0x8001479C`.
- Overlay state dispatcher `0x80015DE0` indexes its 13-entry handler table at `0x800101D4`; the resource-1/2/3 handlers load their corresponding images at `0x8006BDB8` and call mapped entry points within them.
- Resource-3 mapped entry points already verified in the loader trace include `0x80074B18`, `0x80070A24`, `0x800700B0`, `0x8007FC38`, `0x80074578`, `0x8007557C`, and `0x800748DC`; each maps to an in-bounds code offset in resource 3 and begins with a MIPS function prologue.
- Therefore `runtime_VA = 0x8006BDB8 + raw_offset` is **confirmed for resource 3**, not just inferred from internal JAL consistency. Raw `+0x5004` is runtime `0x80070DBC`; raw `+0x5CAC` is runtime `0x80071A64`.

**This supersedes** the earlier proof-gap notes that asked to recover resource 3's loader base. Keep raw payload offsets and runtime VAs distinct; do not apply this overlay formula to boot EXE offsets or resources loaded through other loaders.

## 2026-12-09 checkpoint: BIOS PAD registration is the producer path for both raw input slots

The previously open producer question is resolved at the executable/API boundary.

- At `0x80013158–0x8001316C`, `0x80013150` sets `a0=0x80063990`, `a1=0x22`, `a2=0x800639B2`, and `a3=0x22`, then calls `0x8002FCBC`.
- `0x8002FCBC` forwards those preserved four arguments to BIOS `B0:12` through wrapper `0x8002FF10`. The PSXDev kernel-call table names this API `InitPad(pad1,size1,pad2,size2)`.
- `0x80013150` next calls `0x8002FD4C`, which invokes BIOS `B0:13` through `0x8002FF20` (`StartPad()`).
- The setup routine is called by boot initialization at `0x80012B5C` and the reinitialization path at `0x80012CF0`. Both configure the same pair of buffers and start PAD polling.
- Therefore `0x80063990` and `0x800639B2` are the two BIOS PAD buffers, each exactly 34 bytes. This conclusion comes from the explicit `InitPad` call arguments, not just from their spacing or apparent record structure.
- The application then parses the registered records through `0x80012D80 → 0x80013190`; `0x80013340` is a second accessor. Accepted type nibbles 1 and 4 remain to be mapped to the precise PAD response/record cases. BIOS ROM internals are not included in the executable, so the BIOS's own SIO0 write routine is not claimed as disassembled.
- The separate `B0:4A/4B/4C` calls around `0x80053264–0x8005328C` are the Memory Card API path, not the PAD initializer. Likewise, `0x80030D20 → 0x80033D30 → A0:49` remains GPU command output, not the producer.

**References:** PSXDev kernel-call table (`B0:12 InitPad`, `B0:13 StartPad`) https://psxdev.narod.ru/docs/syscall.html ; PSX-SPX I/O map (SIO0 and I_MASK register addresses) https://psx-spx.consoledev.net/dev/ps1/system/iomap/

**Next:** determine what the PAD record type nibbles 1 and 4 mean in this program, map the exact bytes consumed by each branch, and trace the status/disconnect/reset paths. Keep BIOS ROM implementation separate from EXE-proven behavior.

Overall documentation remains **76%**; only the producer-identification proof gap is closed at this checkpoint.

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

## 2026-12-10 checkpoint — CP932 Cyrillic and ID5 font extension

### Confirmed

- Python CP932 encodes and decodes the complete 66-letter Russian alphabet (including Ё/ё). Exact byte pairs: uppercase `0x8440–0x8460`; lowercase `0x8470–0x847E` and `0x8480–0x8491`. The current text-tool encoder successfully inserted a 66-letter Russian test string into real resources in all three supported families (ID357 BE16, ID120 event BE16, ID488 nested LE32/LE16) and parsed it back.
- The parser at `0x8001F1CC` routes lead byte `0x84` through its existing two-byte path and calls `0x8001EDF4`. For this lead byte, the table indices are `564–596` for uppercase and `612–644` for lowercase.
- In original ID5's 7,168-entry primary LE16 map, all 66 corresponding cells currently equal glyph ID 0. ID6's cells are also zero, but ID6 has no established static consumer.
- ID5 has 1,470 primary glyph records (26 bytes each), a 0xF000-byte allocated destination and an expanded size of 0xE6B4. A 66-glyph extension adds 0x6B4 bytes and yields 0xED68, still 0x298 bytes below the allocation capacity.
- A structural placeholder patch assigned glyph IDs 1470–1535, shifted the optional secondary section by 0x6B4 and updated header offsets to 0xD418 / 0xD530 / 0xD930 / 0xED68. Existing primary data and the entire secondary section remained byte-identical; LZSS encode/decode round-trip passed. Placeholder glyphs are blank, so this is not a visual/gameplay test.
- A committed regression test checks all 66 CP932 byte pairs, including Ё/ё.

### Open

- Produce and inspect the 66 actual 12×13 1bpp glyph images; verify bit orientation and baseline against existing ID5 characters.
- Apply those images to ID5, recompress resource 5, repack EPICA.BIN and test the original executable in an emulator.
- Integrate either the faithful ID5 bitmap path or a CP932-to-Unicode/TTF path in the native port. The current EsVb Git tree contains only research documents/tools and no port runtime source, so no renderer code has been patched.
- Continue mapping the other confirmed but currently read-only text pools and SLPS_014.65 static strings.

Detailed layout, formulas and both port strategies: `docs/RUSSIAN_FONT_SUPPORT.md`.

## 2026-12-10 correction — font-chart crop geometry fixed

### Source attribution
- First supplied image HEBh5... = pirate Russian.
- Second supplied image HEBh4... = English original.

### Correct geometry
- The previous 224-cell extraction was invalid: it treated the left margin and center separator as glyph columns and used the wrong vertical pitch for the wide block.
- Wide: x=16+16*c, y=15*r, six columns × 16 rows, cell 16×15 = 96 cells.
- Narrow: x=120+8*c, y=16*r, six columns × 16 rows, cell 8×16 = 96 cells.
- x=0..15 and x=112..119 are excluded gutter/separator strips.
- Total actual cells: 192.
- At absolute grayscale difference >48: 45 changed wide + 42 changed narrow = 87 cells; 3,192 changed pixels.

### Corrected artifact
- Fixed Photoshop pack: CP932_Russian_Font_Photoshop_Pack_FIXED.zip.
- The archive contains RU crops under wide_16x15 and narrow_8x16, matching English reference crops, 192-entry cell_manifest.csv, corrected contact sheets and corrected_cell_grid_overlay_4x.png.
- All source crops use first image for Russian and second image for English. The visual contact sheets were inspected after extraction; the old cells cut across strokes due to the wrong grid and must not be used.
- SHA-256: 65afbe4538a5c2867a547da2c6a43a4a9981d9345b2b86525d89f948a8c4bb1f. ZIP CRC validation passed; 2,886 entries.
- CP932 target map, 66-letter BMP target sheet and post-Photoshop importer are unchanged.

### Next
1. Select the intended Russian letter shapes from the corrected W_/N_ crops; coordinates still are not byte/codepoint labels.
2. Place them in the CP932 target sheet (12×13 per glyph) and save exact 176×120 BMP24.
3. Run importer and test the resulting EPICA in an emulator. Actual artwork/runtime have not yet been tested.

See docs/RUSSIAN_FONT_SUPPORT.md sections 8 and 12.

## 2026-12-10 latest correction — full 224-cell chart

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

## 2026-12-10 final geometry correction — wide crop 16×15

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

## 2026-12-10 SEQ payload census — selector 'b' / second-bank slot 28 absent from selectors 0x08–0x10

### Confirmed parser route required for slot 28

1. 0x80043D94 dispatches a control byte whose high nibble is 0xB0 to table slot 4 / 0x80046684.
2. 0x80046684 consumes the immediately following byte as a secondary selector. Byte 0x62 ('b') routes to slot 11 / 0x800455D4.
3. In its normal producer branch, 0x800455D4 stores the byte after selector 0x62 at subrecord record+0x1A (store at 0x80045690).
4. The dynamic consumer uses record+0x1A as an index into the second-bank table based at 0x8006A96C. Index 11 selects table entry 0x8006A998, handler 0x80046214 (slot 28).

Thus a slot-28 call from a SEQ payload requires the adjacent stream selector pair 0xB? 0x62; argument 0x0B is the index selecting slot 28.

### Corpus and boundaries checked

The original supplied archive was extracted and EPICA.BIN was unpacked with the repository's EPICA tool. The nine LZSS-expanded triplet[0] resources for selectors 0x08–0x10 were scanned:

| Selector | Resource ID | pQES start | pBAV offset (exclusive end) | Bytes scanned | 0xB? introducers | b routes | c routes |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0x08 | 0x1B0 | 0x0C | 0x3CC8 | 15,548 | 2 | 0 | 2 |
| 0x09 | 0x1B2 | 0x0C | 0x6488 | 25,724 | 2 | 0 | 2 |
| 0x0A | 0x1B4 | 0x0C | 0x4C10 | 19,460 | 2 | 0 | 2 |
| 0x0B | 0x1B6 | 0x0C | 0x5428 | 21,532 | 2 | 0 | 2 |
| 0x0C | 0x1B8 | 0x0C | 0x2F3C | 12,080 | 2 | 0 | 2 |
| 0x0D | 0x1BA | 0x0C | 0x42B8 | 17,068 | 9 | 0 | 9 |
| 0x0E | 0x1BC | 0x0C | 0x3A34 | 14,888 | 2 | 0 | 2 |
| 0x0F | 0x1BE | 0x0C | 0x2DC4 | 11,704 | 2 | 0 | 2 |
| 0x10 | 0x1C0 | 0x0C | 0x18D0 | 6,340 | 2 | 0 | 2 |
| **Total** | | | | **144,344** | **25** | **0** | **25** |

All 25 occurrences of a 0xB? introducer are followed by 0x63 ('c'), never 0x62 ('b'). There are zero candidate b routes in the nine complete pQES-to-pBAV regions. Therefore none of these nine payloads can set record+0x1A through the selector-'b' producer, and slot 28 / 0x80046214 is not selected by this nine-resource corpus.

Observed selector-c resource-relative offsets:
- Resource 0x1B0: 0x15E9 (B0 63 14), 0x3CBF (B0 63 1E).
- Resource 0x1B2: 0x0037 (B5 63 14), 0x647F (B9 63 1E).
- Resource 0x1B4: 0x0032 (B9 63 14), 0x4C03 (B9 63 1E).
- Resource 0x1B6: 0x0035 (B9 63 14), 0x5414 (B9 63 1E).
- Resource 0x1B8: 0x0032 (B9 63 14), 0x2F33 (B9 63 1E).
- Resource 0x1BA: 0x0020 (B9 63 14), 0x0024 (B0 63 14), 0x0028 (B1 63 14), 0x002C (B2 63 14), 0x0030 (B3 63 14), 0x0034 (B4 63 14), 0x0038 (B5 63 14), 0x0051 (B9 63 14), 0x42AC (B9 63 1E).
- Resource 0x1BC: 0x0032 (B9 63 14), 0x3A2B (B9 63 1E).
- Resource 0x1BE: 0x0038 (B9 63 14), 0x2DBB (B9 63 1E).
- Resource 0x1C0: 0x0035 (B9 63 14), 0x18C0 (B9 63 1E).

### Evidence boundary

- **Confirmed negative result:** no 0xB? 0x62 byte pair exists anywhere in the nine scanned QES regions; this is stronger than merely not finding 0xB? 0x62 0x0B.
- **Not claimed:** global unreachability. Other sequence resources outside selectors 0x08–0x10, malformed/runtime-generated data, or other producer paths have not been excluded.
- The 25 observed c routes are actual byte-pair occurrences; their semantic effect is not assigned by this census.

### Reproducibility

New tool: tools/japanese/scan_seq_selector_payloads.py.

Run after EPICA unpack:

~~~powershell
py -3 tools/japanese/scan_seq_selector_payloads.py --work EPICA_work --manifest EPICA_work/manifest.json --report SEQ_SELECTOR_SCAN.txt
~~~

The scanner validates all nine expanded payloads and their pQES/pBAV boundaries before counting the secondary selectors. It reports resource-relative offsets of all observed c routes.

### Updated open/closed ledger and next action

- **Closed for this corpus:** slot 28 cannot be reached by selector-'b' in any of the nine pQES resources selected by 0x08–0x10.
- **Still open:** whether any other sequence resource contains selector 'b'; whether slot 28 is reached through any producer path outside the traced parser; meanings of the 25 selector-'c' commands and the subrecord fields they update.
- **Next executable action:** trace handler 0x800456D4 (secondary selector 'c', table slot 12) because it is the only secondary selector observed in these nine loaded pQES payloads. Record exact input bytes, stores, branch conditions, and cursor advancement before assigning semantics.

**Progress accounting:** this corpus-bounded slot-28 reachability question is closed. No aggregate project percentage is increased because it was not a separately weighted item in the established research denominator.

## 2026-12-10 checkpoint — SEQ selector-c handler dataflow and subrecord field lifecycle

### Confirmed selector dispatch and handler arguments

- In 0x80043D94, a control byte with high nibble 0xB0 enters the secondary-selector path. The dispatcher reads the following byte from the current record+0 cursor at 0x80043F1C, advances/stores the cursor at 0x80043F20–0x80043F24, loads the slot-4 pointer at 0x8006A938 (0x80043F2C), then calls it indirectly through 0x80044110.
- Secondary dispatcher 0x80046684 reads one additional byte from record+0 at 0x800466D4, advances/stores the cursor at 0x800466D8–0x800466DC, and routes according to its incoming selector byte:
  - selector 0x06 loads table entry 0x8006A940 (slot 6 / handler 0x80044DB4) at 0x8004679C–0x800467A0;
  - selector 0x63 ('c') loads table entry 0x8006A958 (slot 12 / handler 0x800456D4) at 0x80046824–0x80046828.
- Both indirect handlers are called at 0x8004685C; delay slot 0x80046860 moves the byte read by 0x800466D4 into a2. Therefore the byte immediately after the secondary selector is the handler's third argument. This is an instruction-level call-argument proof; it does not make every raw byte-pattern match a proven executed command.

### Handler 0x800456D4 (slot 12 / selector 'c')

The handler computes the subrecord address from the configured slot base (0x8006A9C8 + slot*4) and a 0xB0-byte subrecord stride (0x800456EC–0x80045720). It masks the incoming selector argument to one byte and branches:

- Argument 0x14:
  - 0x80045748: stores the input argument to record+0x1B;
  - 0x80045750 (delay slot of the helper call at 0x8004574C): sets record+0x1C = 1;
  - calls 0x80044144, stores its returned value at record+0x90 (0x80045758);
  - saves the post-helper input cursor record+0 to record+8 (0x80045760).
- Argument 0x1E:
  - 0x80045764 reads record+0x1D; 0x80045770 stores the input argument to record+0x1B;
  - if the counter is zero, it clears record+0x15 (0x8004577C), calls 0x80044144, and stores the result at record+0x90;
  - if the counter is 1–126, it decrements record+0x1D (0x80045790), calls 0x80044144, stores the return at record+0x90, then:
    - if the decremented counter remains nonzero, restores record+0 from the saved record+8 cursor (0x800457A4–0x800457AC);
    - if it reached zero, clears record+0x15 (0x800457B4);
  - if the counter is at least 127, it calls 0x80044144, sets record+0x90 = 0 (0x800457C4), and restores record+0 from record+8 (0x800457CC).
- Other arguments store the input byte at record+0x1B, increment record+0x1F, call 0x80044144, and store the result at record+0x90 (0x800457D8–0x800457F4).

### Cross-handler lifecycle of record+0x1C, +0x1D, and +0x15

- The subrecord initializer 0x80046BD4 initializes record+0x15, record+0x1C, and record+0x1D to zero at 0x80046C44, 0x80046C60, and 0x80046C64.
- Selector 0x06 maps to handler 0x80044DB4. In its branch at 0x80044E44–0x80044E74, it tests record+0x1C == 1 and record+0x15 == 0; only when both conditions hold does it:
  - store its incoming selector argument to record+0x1D (0x80044E68);
  - clear record+0x1C (0x80044E6C);
  - set record+0x15 to the prior record+0x1C value (which is 1) in the branch delay slot at 0x80044E74;
  - continue through the helper call at 0x800451C8, storing its return at record+0x90 (0x800451D0).
- This gives a confirmed structural dataflow: selector-c argument 0x14 can set record+0x1C; a later selector-0x06 handler can transfer its argument into record+0x1D and move the two flag bytes from (1,0) to (0,1). Field semantics remain unnamed.
- The reset/reinitialization path 0x80047914 clears record+0x1C at 0x80047A10 and 0x80047A34, clears record+0x1D at 0x80047A38, and clears record+0x15 at 0x80047A3C.
- These are the confirmed writes in the traced SEQ-subrecord paths; similarly numbered offsets found in unrelated functions use different base objects and are not merged into this lifecycle.

### Initialized pQES cursor and bounded byte-pattern census

- The first-subrecord initializer 0x80046BD4 starts at the pQES header at resource offset 0x0C. Its observed pQES branch consumes a fixed 12-byte prefix/descriptor region through offset 0x17, then calls 0x80044144 at resource offset 0x18 to consume the initial 7-bit continuation value. The next input cursor is therefore 0x18 + encoded_varint_length.
- Across the nine selectors 0x08–0x10, the initial encoded bytes and resulting first command-area cursor are:
  - resource 0x1B0: E2 02, first cursor 0x1A;
  - resources 0x1B2, 0x1B4, 0x1B8, 0x1BA, 0x1BC: one-byte initial values 1B, 1B, 1E, 1E, 1B, first cursor 0x19;
  - resources 0x1B6, 0x1BE: 20, first cursor 0x19;
  - resource 0x1C0: 4A, first cursor 0x19.
- The updated reproducible scanner searches only from this initializer-derived cursor to the validated embedded pBAV boundary. It reports 25 raw 0xB? candidates, all followed by selector 0x63; there are zero raw selector-0x62 ('b') candidates and zero raw selector-0x06 candidates in these nine command areas.
- The 25 raw c candidates are followed by helper bytes 00 or 01 for the argument-0x14 cases (helper return amounts 0 or 10); all nine argument-0x1E cases are followed by 00 (helper return amount 0). The scanner validates expanded sizes, SHA-256 values, pQES and pBAV signatures before scanning.
- Evidence boundary: the raw candidates are within the command-area interval computed from the initializer, but a full sequential emulation of every preceding command/handler has not yet been done. Do not claim that every raw candidate is dynamically executed. The instruction-level dispatch and handler dataflow above are confirmed independently.

### Updated open/closed ledger and next action

- Closed: selector-c handler branch behavior; static field dataflow across handlers 0x800456D4 and 0x80044DB4; reset writes in 0x80047914; initial pQES cursor formula for the nine p-prefixed containers; zero b and zero 0x06 raw candidates within these nine initialized command areas.
- Open: full sequential parser alignment/reachability of the 25 raw c candidates; meaning of record+0x15, +0x1B, +0x1C, +0x1D, +0x1F fields; whether other sequence-resource families carry selector b or 0x06.
- Next: inspect the audio selector lookup table and all literal callers (including selectors 0 and 3) to identify additional VAB/SEQ resource triplets, then run the same boundary-validated census on those streams. After the corpus expands, emulate command cursor alignment for one sequence from its first command to the first c candidate before calling the raw candidates executed commands.

Progress: this is a bounded handler/dataflow checkpoint, not a weighted project-completion increase.

## 2026-12-10 correction — early selector resources 0x1A6..0x1AE are compressed pQES/pBAV LZSS containers

### Selector-table mapping and call-site evidence

- 0x800210C8 indexes the halfword table at PS-X EXE VA 0x8005AB28 (file offset 0x4B328) by selector*2 and constructs [base, base+1, base+2] in 0x80066678, +2 and +4.
- The first 17 table entries are:

| Selector | Base | Returned triplet |
|---:|---:|---|
| 0x00 | 0x1A6 | 0x1A6, 0x1A7, 0x1A8 |
| 0x01 | 0x1A8 | 0x1A8, 0x1A9, 0x1AA |
| 0x02 | 0x1AA | 0x1AA, 0x1AB, 0x1AC |
| 0x03 | 0x1AC | 0x1AC, 0x1AD, 0x1AE |
| 0x04 | 0x1A6 | 0x1A6, 0x1A7, 0x1A8 |
| 0x05 | 0x1A6 | 0x1A6, 0x1A7, 0x1A8 |
| 0x06 | 0x1A6 | 0x1A6, 0x1A7, 0x1A8 |
| 0x07 | 0x1AE | 0x1AE, 0x1AF, 0x1B0 |
| 0x08 | 0x1B0 | 0x1B0, 0x1B1, 0x1B2 |
| 0x09 | 0x1B2 | 0x1B2, 0x1B3, 0x1B4 |
| 0x0A | 0x1B4 | 0x1B4, 0x1B5, 0x1B6 |
| 0x0B | 0x1B6 | 0x1B6, 0x1B7, 0x1B8 |
| 0x0C | 0x1B8 | 0x1B8, 0x1B9, 0x1BA |
| 0x0D | 0x1BA | 0x1BA, 0x1BB, 0x1BC |
| 0x0E | 0x1BC | 0x1BC, 0x1BD, 0x1BE |
| 0x0F | 0x1BE | 0x1BE, 0x1BF, 0x1C0 |
| 0x10 | 0x1C0 | 0x1C0, 0x1C1, 0x1C2 |

- Complete direct callers remain the three already enumerated: 0x800185B8 passes a dynamic halfword from record+8; 0x8002A450 passes literal selector 3; 0x8002ABBC passes literal selector 0.
- The 55-row static state descriptor table uses only selector values 0x08..0x10. Selectors 0x00 and 0x03 are separately proven by their literal call sites. Table entries 0x01, 0x02 and 0x07 are decoded here because they address this same resource family, but this census does not claim an independent runtime call site for each of those values.
- At the literal selector-0 and selector-3 call sites, triplet[0] is passed to compressed loader 0x800148FC; triplet[1] is passed to raw loader 0x8001479C. The resulting pQES pointer and VAB handle are linked by 0x80013CC8. Triplet[2] is still written by 0x800210C8 but no static direct caller read has been found.

### Correction to EPICA resource codec classification

The unpacker previously left resource IDs 0x1A6, 0x1A8, 0x1AA, 0x1AC and 0x1AE marked raw. This was a false negative in the tool's automatic codec presets, not the game's runtime format: their actual first-triplet callers use 0x800148FC, the compressed-resource loader.

All five stored payloads decode with the same game LZSS dictionary/token format and u32x4@0x08 expanded-length rule. Full compressed input is consumed; the decoded container has:
- dword +0x00 = 3;
- dword +0x04 = VAB header offset in 32-bit words;
- dword +0x08 = total expanded length in 32-bit words;
- pQES at +0x0C;
- pBAV at 4*dword[+0x04].

| Resource ID | Stored bytes | Expanded bytes | pBAV offset | Initial helper bytes at +0x18 | First command cursor |
|---:|---:|---:|---:|---|---:|
| 0x1A6 | 3,896 | 12,468 | 0x1C94 | 1B | 0x19 |
| 0x1A8 | 6,139 | 16,156 | 0x26FC | 9A 01 | 0x1A |
| 0x1AA | 5,784 | 16,076 | 0x28AC | 1B | 0x19 |
| 0x1AC | 7,004 | 20,040 | 0x3828 | 4E | 0x19 |
| 0x1AE | 7,604 | 20,292 | 0x3724 | 58 | 0x19 |

These are the five newly classified resources. Together with the nine already decoded containers 0x1B0..0x1C0 (even IDs), the complete inspected set is 14 unique pQES/pBAV streams. Their combined original stored size is 106,008 bytes; combined expanded size is 283,532 bytes.

### Expanded command-area byte-pattern census

For all 14 streams, the scan starts at the initializer-derived command cursor (0x18 + length(initial 7-bit value)) and stops at the validated embedded pBAV offset.

| Resource | Selector-table values mapping to resource | pBAV | Initial helper | Command start | Bytes scanned | Raw 0xB? candidates | b (0x62) | c (0x63) | 0x06 |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| 0x1A6 | 0, 4, 5, 6 | 0x1C94 | 1B | 0x19 | 7,291 | 2 | 0 | 2 | 0 |
| 0x1A8 | 1 | 0x26FC | 9A 01 | 0x1A | 9,954 | 2 | 0 | 2 | 0 |
| 0x1AA | 2 | 0x28AC | 1B | 0x19 | 10,387 | 2 | 0 | 2 | 0 |
| 0x1AC | 3 | 0x3828 | 4E | 0x19 | 14,351 | 2 | 0 | 2 | 0 |
| 0x1AE | 7 | 0x3724 | 58 | 0x19 | 14,091 | 2 | 0 | 2 | 0 |
| 0x1B0 | 8 | 0x3CC8 | E2 02 | 0x1A | 15,534 | 2 | 0 | 2 | 0 |
| 0x1B2 | 9 | 0x6488 | 1B | 0x19 | 25,711 | 2 | 0 | 2 | 0 |
| 0x1B4 | 10 | 0x4C10 | 1B | 0x19 | 19,447 | 2 | 0 | 2 | 0 |
| 0x1B6 | 11 | 0x5428 | 20 | 0x19 | 21,519 | 2 | 0 | 2 | 0 |
| 0x1B8 | 12 | 0x2F3C | 1E | 0x19 | 12,067 | 2 | 0 | 2 | 0 |
| 0x1BA | 13 | 0x42B8 | 1E | 0x19 | 17,055 | 9 | 0 | 9 | 0 |
| 0x1BC | 14 | 0x3A34 | 1B | 0x19 | 14,875 | 2 | 0 | 2 | 0 |
| 0x1BE | 15 | 0x2DC4 | 20 | 0x19 | 11,691 | 2 | 0 | 2 | 0 |
| 0x1C0 | 16 | 0x18D0 | 4A | 0x19 | 6,327 | 2 | 0 | 2 | 0 |
| **Total** | | | | | **200,300** | **35** | **0** | **35** | **0** |

The 35 raw candidates have c as the secondary selector: 21 have handler argument 0x14, and 14 have argument 0x1E. The helper varint after those arguments decodes to 1 in 15 candidates and 0 in 20. Resource 0x1BA contributes nine candidates; the other 13 streams contribute two each.

### Interpretation boundary

- **Confirmed negative corpus result:** there is no raw 0xB? 0x62 sequence and no raw 0xB? 0x06 sequence in these 14 initialized pQES command intervals. This expanded known corpus provides no new candidate route to slot 28 and no selector-0x06 candidate.
- **Not claimed:** this does not prove that the candidates are all executed commands, nor that slot 28 is globally unreachable. The sequential parser cursor has not yet been emulated through all preceding commands, and selectors/resources beyond 0x10 have not yet been scanned.
- The c-handler branch/field effects are documented separately under the selector-c handler checkpoint. Do not assign new semantic names to the subrecord fields from these byte counts alone.

### EPICA tool correction and validation

- EPICA unpacker preset version 1.0.2 now marks all 14 even resource IDs 0x1A6..0x1C0 as LZSS u32x4@0x08 containers; other unproven resources remain raw.
- Self-test: 61 LZSS resources; 416,520 stored bytes → 853,595 expanded bytes; all decoder/recompressor round-trips passed.
- Full extraction: 702 resource entries; 61 LZSS decoded, 641 retained raw/stored.
- No-edit pack with the original container as base was byte-identical to the input, SHA-256 cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e.
- Updated archive: tools/EPICA_Unpacker.zip, CRC check passed. The previous preset's 56-resource count is superseded.

### Next exact action

Emulate the actual command cursor, not a byte-pattern search, in the smallest direct-call stream: selector 0x00, resource 0x1A6. Its initialized command cursor is 0x19; its first raw c candidate is B9 63 14 at resource offset 0x2F. Trace every byte consumption from 0x19 through that candidate using the parser at 0x80043B04, the B-family dispatch at 0x80043D94, the secondary dispatch at 0x80046684, and the selected handlers. This will establish whether the raw candidate at 0x2F is actually reached as a command and whether the selector-c field transition is exercised. Then repeat for the closing c candidate at 0x1C89, using the proven cursor after the preceding commands.

**Progress:** this expands the validated corpus; no aggregate research percentage is changed without a defined new denominator.

## 2026-12-10 correction and confirmed sequential trace — pQES setup cursor is 0x20; first selector-c call executes

The prior checkpoint used 0x18 as the initial 7-bit helper offset. Re-reading the complete initializer at 0x80046BD4 disproves that offset. For the 14 validated pQES containers:
- pQES begins at resource offset 0x0C; byte +0x11 is zero, selecting the p initialization branch that advances to +0x14.
- The initializer reads BE16 at +0x14..+0x15, BE24 at +0x16..+0x18, six descriptor bytes at +0x19..+0x1E, then calls 0x80044144 at +0x1F.
- The initial 7-bit value is therefore at +0x1F, not +0x18; all 14 first command cursors are +0x20.
- The scanner in tools/japanese/scan_seq_selector_payloads.py is corrected to INITIAL_DELTA=0x1F, validates byte +0x11==0, and scans from 0x20.
- Recalculated command intervals total 200,204 bytes (the prior 200,300-byte count used the incorrect cursor); the 35 raw B-family candidate count remains unchanged: 35 secondary 0x63, zero 0x62 and zero 0x06.

### Confirmed sequential execution in resource 0x1A6

- Resource 0x1A6 decoded size 12,468; pBAV begins at 0x1C94.
- Setup bytes: +0x14..15 = 01 E0 (480); +0x16..18 = 06 8A 1B (0x068A1B); descriptor +0x19..1E = 01 05 00 00 1C 75; initial helper at +0x1F = 01, return 10; command cursor 0x20.
- Commands C9 00 00, C0 02 00, C1 03 00, C2 01 00, C3 04 39 at offsets 0x20, 0x23, 0x26, 0x29, 0x2C are read sequentially. The C-family path at 0x80043F38–0x80043F60 calls 0x80046B64; that handler writes operand to record+0x37+low_nibble and calls 0x80044144. The first four helpers return zero; the final 0x39 helper returns 570 and leaves cursor 0x2F.
- The parser scheduler 0x80043A54 only changes the elapsed remainder while waiting; it does not change record+0. Thus the next eligible parser pass resumes at 0x2F.
- At 0x2F, control B9 sets mode B0, nibble9; 0x30 selector 63 routes through 0x80046684; 0x31 argument 14 reaches 0x800456D4. That handler's argument-0x14 branch sets record+0x1B=0x14, record+0x1C=1, calls the helper at 0x32 (01 -> return10), stores record+0x90=10, and saves cursor 0x33 at record+8.
- Confirmed: the B9 63 14 candidate at resource offset 0x2F is actually reached and dispatched by the game parser; it is not merely a raw byte-pattern false positive.

For the default global timing rate of 60 (initialized by 0x80044904 at 0x800449C0), the 0x80046BD4 arithmetic yields record+0x54=187. The initial elapsed amount is 10; after C3 adds 570, the accumulator is 580, leaving 393. The scheduler subsequently reduces the stored remainder 393 -> 206 -> 19 without moving the stream cursor, then resumes at 0x2F. The timing threshold may be altered by other rate-setting paths; this numerical example is specifically the default-60 case.

Next: continue sequential emulation in resource 0x1A6 from confirmed post-handler cursor 0x33, through the remaining commands to the closing raw candidate at 0x1C89. The other 34 raw c candidates remain unclassified until their sequential parser paths are proven.

## 2026-12-10 confirmed sequential path — cached-B0 selector-0x06 executes in resource 0x1A6

### Confirmed byte path and dispatch

Following the first proven selector-c command at resource offset 0x2F, the active parser mode remains record+0x16 = 0xB0. The next bytes are 06 7F 01 at offsets 0x33..0x35.

- Byte 0x06 at 0x33 has its high bit clear, so 0x80043D94 dispatches through the cached-mode branch at 0x80043FB8.
- The cached mode is still 0xB0; branch 0x8004405C–0x80044078 loads table slot 4 from 0x8006A938, calls secondary dispatcher 0x80046684 through 0x80044110, and passes current byte 0x06 as a2.
- 0x80046684 reads argument 0x7F at offset 0x34, advances cursor to 0x35, selects slot 6 pointer at 0x8006A940, and dispatches to 0x80044DB4; delay slot 0x80046860 supplies a2=0x7F.
- 0x80044DB4 sees record+0x1C==1 and record+0x15==0 from the preceding c/0x14 command. It stores 0x7F to record+0x1D at 0x80044E68, clears record+0x1C at 0x80044E6C, and sets record+0x15=1 in delay slot 0x80044E74.
- Tail path 0x800451C8 calls 0x80044144; byte 0x01 at offset 0x35 is consumed, return 10 is stored at record+0x90 by 0x800451D0, and the stream cursor advances to 0x36.

### Evidence significance

This confirms that the previously documented cross-handler field transition is exercised by actual content in resource 0x1A6. It also establishes a limitation in the earlier raw byte-pattern census: it only searched for 0xB? 0x06 adjacent pairs. The actual 0x06 command occurs as a cached-B0 secondary selector after B9 has set record+0x16; therefore the raw scan's zero count for 0xB? 0x06 is not a no-selector-0x06 conclusion.

### Updated open/closed ledger and next action

- Closed: selector-c argument 0x14 in resource 0x1A6 sets the prerequisite fields; the following cached-mode selector 0x06 with argument 0x7F reaches 0x80044DB4 and performs the +0x1C/+0x1D/+0x15 transition.
- Open: full sequential execution of the remaining stream through the closing candidate at 0x1C89; parser mode transitions and command lengths after cursor 0x36; whether other streams exercise the same pattern.
- Next: continue from cursor 0x36 (0x99), trace the 0x90 mode path and subsequent handler calls, then reach the closing B9 63 1E candidate at 0x1C89.

## 2026-12-10 confirmed mode-0x90 cursor walk — closing selector-c/0x1E command reached

- Parser paths recovered from 0x80043D94: fresh high-bit 0x9? control consumes two following operands and a 7-bit helper; cached mode0x90 command consumes the current byte and a following helper. Both paths dispatch through slot-0 handler pointer 0x8006A928.
- A bounded walk over decoded resource 0x1A6, from cursor 0x36 in prior cached mode0xB0, parses 2,716 commands and lands exactly at 0x1C89. It finds 793 fresh-90 controls, 1,923 cached-90 commands, and 233 multi-byte helper varints. No unsupported high-bit command or cursor overrun occurred.
- Last parsed command: 92 31 00 01 at 0x1C85; next cursor 0x1C89. Bytes at 0x1C89 are B9 63 1E 00, proving the final candidate is reached by the sequential parser and dispatches selector-c/argument-0x1E to 0x800456D4.
- The c/0x1E handler tests record+0x1D. Its >=0x7F branch calls helper, writes +0x90=0 and restores cursor from +8 (branch at 0x800457B8–0x800457CC). The previous selector-0x06 command wrote +0x1D=0x7F and saved +8=0x33. However, the full transitive side effects of the 2,716 slot-0 handler calls on +0x1D have not yet been audited, so the branch outcome/rewind at the closing command remains conditional pending that audit.
- Reproducer: tools/japanese/trace_seq_mode90.py; input resource SHA-256 3b6080079a8589bd92e540463d8f9b3a6d954334d59c7aec4792ba75551477d.
- Next: audit slot-0 callees for writes to record+0x1D/+0x1C/+0x15; then follow the first replay from 0x33 and trace the selector-0x06 alternate branch at 0x80044E78 onward.

## 2026-12-10 slot-0 side-effect audit — closing c/1E rewind is confirmed

- 0x80046A84 computes the current subrecord pointer but passes only scalar slot/index/value arguments to either 0x8004A9E4 (normal path) or 0x8004AF58 (alternate path).
- 0x8004A9E4 independently reconstructs the subrecord pointer in $s21; the only reads through $s21 are +0x17, indexed +0x60 and the repeated +0x17 read. It has no stores through $s21. Its $s16 writes target audio scratch address 0x8006BA5D. Direct calls take scalars, stack buffers or audio-global handles.
- The only nested subrecord-table read in that call graph is 0x8004BB44: it reconstructs the table pointer at 0x8004BC0C, reads +0x58/+0x5A, and writes only separate global audio state. It has no subrecord-pointer stores.
- 0x8004AF58 has no reference to table base 0x8006A9C8 and does not receive the current subrecord pointer. It calls global audio helpers 0x8004BA34 / 0x8004BA74 and may re-enter 0x8004A9E4, whose pointer-use behavior is as above.
- Therefore the 2,716 slot-0 commands between cursor 0x36 and the final c/1E candidate do not modify current subrecord fields +0x15/+0x1C/+0x1D/+0x1E/+0x1F.

The final c/1E handler consequently sees +0x1D=0x7F, definitely takes the >=0x7F path at 0x800457B8–0x800457CC, consumes helper 00 at 0x1C8C, stores +0x90=0, and restores the cursor from +8=0x33.

### First replay and repeat cycle

At cursor 0x33, cached-B0 selector 06 runs again with state (+15,+1C,+1D,+1E,+1F)=(1,0,0x7F,0,0).
- 0x80044DB4 bypasses the initial (+1C==1 && +15==0) transition.
- Branch 0x80044E78 sees +1E=0, not 2, and goes to 0x80044FE4.
- Branch 0x80044FE4 sees +1F=0, not 2, and goes to 0x800451BC.
- The tail consumes helper 01 at resource offset 0x35, stores return 10 at +0x90, leaves the loop fields unchanged and returns cursor 0x36.
- The mode-0x90 parser segment repeats with the same fields; at its end, the c/1E handler again rewinds to 0x33.

Thus the traced 0x1A6 SEQ subrecord has a confirmed internal repeat cycle 0x33 -> 0x36 -> 0x1C89 -> 0x33. It has no internally changing loop counter or terminal field in the cycle. This does not prove process-wide infinite playback: external updates, reset/stop paths or other handlers may set +0x1E or +0x1F to 2 and select the alternate 44DB4 paths. Those producers remain open.

### Next action

Trace the exact producers of subrecord +0x1E and +0x1F, starting at handlers 0x8004584C and 0x800458BC; establish their selector-table indices, branch conditions, and whether either is reachable from another loaded resource or external state transition.

## 2026-12-10 confirmed producer map for SEQ loop exit counters

- Secondary selector 0x64 (d) dispatches in 0x80046684 through table entry 0x8006A95C (slot13) to 0x80045814. The handler stores incoming a2 at current record +0x18 (0x8004585C), increments +0x1E and stores it in the delay slot of helper call 0x80045864 (0x80045860-0x80045868), then saves helper result at +0x90.
- Secondary selector 0x65 (e) dispatches through 0x8006A960 (slot14) to 0x80045884. It stores incoming a2 at +0x19 (0x800458CC) and increments/stores shared +0x1E in the delay slot at 0x800458D0-0x800458D8, then stores helper result at +0x90.
- Both commands pass the following stream byte as a2 through 0x80046860 after indirect call at 0x8004685C.
- Secondary selector 0x63 (c) with arguments other than 0x14 and 0x1E reaches fallback 0x800457D0-0x800457F4; it stores the argument at +0x1B, increments/stores +0x1F at 0x800457E4-0x800457E8, then stores helper result at +0x90.
- Therefore two executed d/e commands can satisfy the +0x1E==2 equality gate at 0x80044E80; two c/other-argument commands can satisfy the +0x1F==2 gate at 0x80044FEC, with additional guards and possible resets still applying.
- Initializer 0x80046BD4 zeros both counters at 0x80046C68/0x80046C6C; reset path 0x80047914 clears them at 0x80047A1C/0x80047A28. Alternate branches clear their respective counter in delay slots at 0x80044FE0 and 0x800451B8.
- Resource 0x1A6 repeat segment itself contains only c/0x14, cached B0 selector06 and c/0x1E plus mode90 slot0 commands; it does not exercise the d/e or c-other producers. No claim is made yet about other resources.

Next: scan the 14 initialized pQES streams for d/e and c/other-argument routes while accounting for cached-B0 mode; sequentially emulate any candidates before calling them executed commands.

## 2026-12-10 confirmed producer map for SEQ loop exit counters

- Secondary selector 0x64 ('d') routes through 0x8006A95C (slot13) to 0x80045814. It stores a2 at current record +0x18 (0x8004585C), increments +0x1E (0x80045860-0x80045868), then stores the helper result at +0x90.
- Secondary selector 0x65 ('e') routes through 0x8006A960 (slot14) to 0x80045884. It stores a2 at +0x19 (0x800458CC), increments +0x1E (0x800458D0-0x800458D8), then stores the helper result at +0x90.
- Selector 0x63 ('c') with arguments other than 0x14/0x1E reaches 0x800457D0-0x800457F4, stores the argument at +0x1B and increments +0x1F at 0x800457E4-0x800457E8.
- Two d/e commands can satisfy the +0x1E==2 gate at 0x80044E80; two c/other-argument commands can satisfy +0x1F==2 at 0x80044FEC, subject to downstream guards/reset paths.
- Initializer 0x80046BD4 and reset path 0x80047914 clear both counters; alternate branches clear the relevant counter.
- The already-traced 0x1A6 repeat segment contains no d/e or c/other-argument producer. Other resource streams have not yet been exhaustively checked.

Next: scan the 14 decoded pQES command areas for these producer routes with cached-B0 mode included, then sequentially verify candidate streams.

## 2026-12-10 confirmed producer map for SEQ loop exit counters

- Secondary selector 0x64 ('d') routes through 0x8006A95C (slot13) to 0x80045814. It stores a2 at current record +0x18 (0x8004585C), increments +0x1E (0x80045860-0x80045868), then stores helper result at +0x90.
- Secondary selector 0x65 ('e') routes through 0x8006A960 (slot14) to 0x80045884. It stores a2 at +0x19 (0x800458CC), increments +0x1E (0x800458D0-0x800458D8), then stores helper result at +0x90.
- Secondary selector 0x63 ('c') with arguments other than 0x14/0x1E reaches 0x800457D0-0x800457F4, stores the argument at +0x1B and increments +0x1F at 0x800457E4-0x800457E8.
- Two d/e commands can satisfy the +0x1E==2 equality gate at 0x80044E80; two c/other-argument commands can satisfy +0x1F==2 at 0x80044FEC, subject to downstream guards/reset paths.
- Initializer 0x80046BD4 and reset path 0x80047914 clear both counters; alternate branches clear the relevant counter.
- The already-traced 0x1A6 repeat segment contains no d/e or c/other-argument producer. Other resource streams have not yet been exhaustively checked.

Next: scan the 14 decoded pQES command areas for these producer routes with cached-B0 mode included, then sequentially verify candidate streams.

## 2026-12-10 sequential SEQ counter-producer census — 14 parser-reached streams

A reproducible sequential cursor walker now checks all 14 unique pQES first-triplet resources mapped by selector-table values 0x00..0x10. It starts at the corrected 0x20 command cursor, validates pQES, the expanded-size word and embedded pBAV boundary, then follows fresh/cached parser modes from 0x80043D94 / 0x80043FB8 through secondary dispatcher 0x80046684 and helper 0x80044144. Each stream stops at its actual first c/0x1E terminal or F0 '/' marker.

**Confirmed counts across 69,739 parser items:** c/0x14 setup calls 21; c/0x1E terminal calls 9; cached-B0 selector-0x06 calls 14; selector d (0x64) 0; selector e (0x65) 0; selector c with arguments other than 0x14/0x1E 0. None of these 14 first-pass parser paths supplies the increments required for selector-0x06's alternate +0x1E==2 / +0x1F==2 gates. This is bounded to loaded selector resources 0x00..0x10 and does not exclude external writes or further resource families.

**Correction to previous raw scan:** 35 raw adjacent B?63 pairs were counted previously, but only 30 are secondary selector-c commands reached by the parser (21 c/14 + 9 c/1E). Five are false raw matches inside cached-mode-0x90 helper varints:
- 0x1B2 @ 0x647F
- 0x1B4 @ 0x4C03
- 0x1B8 @ 0x2F33
- 0x1BA @ 0x42AC
- 0x1BC @ 0x3A2B

At each location B9 63 are continuation bytes of a helper value; 1E 00 is the next cached-90 command and its helper. The old raw count 35 is superseded as an executed-command count.

Reproducer: tools/japanese/scan_seq_counter_producers.py. Detailed resource table and exact false-positive offsets: docs/SEQ_COUNTER_PRODUCER_SCAN.md.

**Next:** inspect selector table entries 0x11..0x1F (the remaining 15 halfwords), map their actual base resource IDs and loader paths, then validate each first triplet's format/codec before extending the SEQ parser scan. Do not extrapolate pQES or LZSS from ID adjacency.

## 2026-12-10 selector-table tail and extended pQES resource validation

### Confirmed selector table and caller domain

The complete 32-halfword table at PS-X EXE VA 0x8005AB28 (file offset 0x4B328) is now documented in docs/SEQ_SELECTOR_TABLE_TAIL_2026-12-10.md. A direct-JAL scan of the supplied boot EXE finds three callers of 0x800210C8: dynamic selector at 0x800185B8, literal 3 at 0x8002A450, and literal 0 at 0x8002ABBC. The dynamic source is row+0x08 in the 55-row table at VA 0x80057DAC / file offset 0x485AC; all 55 rows use selectors 0x08..0x10 only (histogram 7,2,5,6,5,13,7,7,3). Thus no selector 0x11..0x1F occurs in that static row table. This is a boot-EXE static boundary, not global unreachability proof against overlays/generated values.

### Confirmed additional pQES/pBAV containers

Resources 0x1C2..0x1DA (13 even IDs) were marked raw by the manifest, but the runtime first-triplet loader is 0x800148FC. The verified game LZSS decoder consumed all stored bytes and produced valid u32x4 kind-3 containers for all 13: exact expanded length, pQES at +0x0C, pBAV at 4*dword[+4], +0x11=0, one-byte initial helper at +0x1F, first parser cursor +0x20. A sequential cursor walk through the existing parser grammar produced 40,440 parser items; c/14=11, c/1E=5, cached-B0 selector06=11, d=0, e=0, c-other=0. 26 raw B?63 patterns include 10 cached-0x90 alignment false positives; only 16 are parser-dispatched c calls.

Combined with the previous 14 valid pQES/pBAV containers, the structural census now covers 27 distinct containers, 110,179 parser items, c/14=32, c/1E=14, cached-B0 selector06=25, and no parser-reached d/e/c-other producer in these first-subrecord passes. This is a structural/table-resource census; selectors 0x11..0x1D are not present in the 55-row dynamic caller table and are not thereby proven runtime reached.

### Confirmed pQES-only exceptions at selector indices 0x1E and 0x1F

Resources 0x1DC and 0x1DD have manifest-verified LZSS-expanded outputs and pQES at +0x0C, but no pBAV signature anywhere. Their declared VAB offsets (0x4324 and 0x4DF4) point at bytes 0D 0A 0D 0A. They are excluded from the pQES/pBAV parser corpus. The EXE separately fixed-loads 0x1DC at 0x80018630 to $23+0x8C3B4 and 0x1DD at 0x80018644 to $23+0x913B4; the consumer/meaning of those destinations remains Open.

Reproducer: tools/japanese/scan_seq_selector_table_tail.py. Detailed 32-entry table, static call-site boundary, resource rows, false raw patterns, hashes and limitations: docs/SEQ_SELECTOR_TABLE_TAIL_2026-12-10.md.

**Next:** trace the data written by fixed loads 0x1DC/0x1DD into $23+0x8C3B4 and $23+0x913B4, beginning with the following call 0x800134F8 and auditing later reads. Do not assign semantic names before the use chain is confirmed.

## 2026-12-10 correction — fixed-loaded pQES-only sequence streams 476/477

The prior handoff incorrectly pointed to 0x800134F8 as the next consumer. That function is the allocator release/coalescing path; the actual sequence consumer occurs earlier in 0x80017098.

### Resource-load and consumer chain

- 0x80017D3C fixed-loads resource 476 (0x1DC) into object+0x8C3B4 via 0x800148FC at 0x80018630, and resource 477 (0x1DD) into object+0x913B4 via the same compressed loader at 0x80018644.
- 0x80017098 computes the current primary subrecord from object+0x174 and tests its byte +0x1C8 at 0x800173D0–0x800173D8. Zero selects object+0x8C3B4; nonzero selects object+0x913B4.
- Both branches read dword[buffer+0], multiply by four and pass buffer+4*dword[+0] as a0 to 0x80013CC8. Both resources have dword[+0]=3, so the pQES sequence pointer is buffer+0x0C.
- The same call passes signed global halfword 0x8006659C as a1 and literal a2=1. The returned sequence handle is stored at object+0x13C8.
- 0x80017098 then calls 0x80013DB4 on the new handle with numeric argument 0x28 if +0x1C8==0 or 0x26 if nonzero. Their meanings remain Open.
- 0x8001B5DC is the only direct base-EXE JAL caller found for 0x80017098. It calls only when the preceding 0x8008DB4C result is zero; delay slot sets a0=0.

### Separately opened VAB handle

- Object setup function 0x80017530 calls 0x80020C50 with mode 1 at 0x8001759C.
- The mode-1 branch of 0x80020C50 selects raw VAB resources 13 and 14, opens them through 0x80013C58, and stores the returned signed handle in global halfword 0x8006659C at 0x80020D08. The selected mode is written to 0x8006659E.
- Another direct caller, 0x8002790C, calls 0x80020C50 with mode 0, which selects resources 420/421. Therefore 0x8006659C is a mutable current VAB handle; 0x80017098 uses its current value. The mode-1 call in 0x80017530 is the observed setup path for resources 13/14.
- Thus 476/477 are pQES-only sequence streams linked to a separately opened VAB handle; they are not self-contained pQES/pBAV containers.

### Expanded-resource and sequential-parser validation

- Resource 476: 17,192 bytes; SHA-256 eaa3748b821d928244711d8441a3bdfc75ccbbec92d56af49b7aaccb81e8598b; pQES +0x0C; no pBAV anywhere; dword[+4]*4=0x4324 (bytes 0D 0A 0D 0A); initial helper +0x1F=01; command start 0x20.
- Resource 477: 19,960 bytes; SHA-256 5867605f843c37f6583344d8dfe3357c656eb6675d7b95c2a23c2f5e3c36e0f2; pQES +0x0C; no pBAV anywhere; dword[+4]*4=0x4DF4 (bytes 0D 0A 0D 0A); initial helper +0x1F=01; command start 0x20.
- Sequential first-pass walker reaches c/0x1E in both:
  - 476: 5,285 parser items; 3,080 fresh-90; 2,190 cached-90; 7 fresh-C; 5 ignored one-byte 0x80-family controls; c/14 @0x1933; cached-B0 selector06/arg7F @0x1937; c/1E @0x431A.
  - 477: 5,991 parser items; 3,702 fresh-90; 2,274 cached-90; 7 fresh-C; 5 ignored one-byte 0x80-family controls; c/14 @0x1BD6; cached-B0 selector06/arg7F @0x1BDA; c/1E @0x4DED.
- The physical F0-/ bytes follow the first c/1E command at 0x431E (476) and 0x4DF1 (477), but c/1E may rewind according to +0x1D; the report does not claim these markers execute on the first pass.
- dword[+4] is kept as a raw offset field. It is not the VAB pointer on this path; the executable explicitly uses dword[+0] to find the sequence pointer.

New reproducer: tools/japanese/trace_seq_fixed_resources.py. Full byte/handler evidence and exact parser offsets: docs/SEQ_PQES_ONLY_FIXED_RESOURCES_476_477.md.

Next: trace 0x80013DB4 and its callees for the sequence handles returned from 0x80013CC8; keep numeric modes 0x28/0x26 unnamed until their use is proven.

## 2026-12-10 SEQ follow-up — 0x80013DB4 configures the bit-0x20 subrecord updater

- Full base-EXE direct-call scan found four JAL sites to 0x80013DB4: 0x80017454, 0x80017468, 0x80029EB8 and 0x8002A8B4. The first pair belongs to 0x80017098 and passes 0x28 plus 0x28/0x26; the latter two separate paths pass 0x14.
- 0x80013DB4 queries two u16 fields for subrecord index zero through 0x8004812C, which packs handle/index and forwards to 0x8004C9F8. That helper resolves the slot base through 0x8006A9C8, adds index*0xB0 and reads subrecord +0x58/+0x5A. The wrapper selects their unsigned maximum.
- 0x80013DB4 then calls 0x8004481C(handle,0,selected_value,original_parameter). 0x8004481C forwards to 0x800446C4.
- 0x800446C4 re-reads the two fields, applies its second bound-selection check, and calls 0x80048384(handle,0,effective_value,original_parameter).
- If record+0x98 bits 0x04/0x100 are clear and effective_value is nonzero, 0x80048384 writes effective_value to +0x48/+0x4A, copies original a3 unchanged to +0x9C/+0xA0, and computes a signed ratio at +0x4C.
- 0x800446C4 sets record flag bit 0x20, clears bit 0x10, and tail 0x80048368 clears bit 0x80.
- The SEQ update traversal 0x80043064 dispatches bit 0x20 to 0x800435E4. That routine decrements +0xA0 on every invocation, and reads +0x9C/+0xA0 and +0x4C/+0x48 for progression arithmetic. Therefore 0x28/0x26 are unmodified updater/countdown parameters; their units are not yet established.
- The subrecord reset path 0x80044354 initializes +0x58/+0x5A to 0x7F. Setter 0x8004C474 writes those halfwords and clamps them to 0x7F. Their semantic names remain unassigned.

New evidence document: docs/SEQ_HANDLE_CONFIG_13DB4.md.

**Next:** trace 0x800435E4 → 0x8004C474 and its state/flag changes after +0xA0 becomes negative; establish the actual cadence before assigning temporal units to 0x28/0x26.

## 2026-12-10 SEQ updater terminal path — expiration and boundary completion clear bit 0x20

- At entry to 0x800435E4, current record+0xA0 is decremented and stored (0x80043644–0x80043654). If the signed result is negative, the function branches to 0x80043934, clears only flag bit 0x20 in record+0x98 (AND with 0xFFFFFFDF), calls 0x8004C9F8 to fetch final +0x58/+0x5A values and returns.
- There are additional active-boundary terminal branches: at 0x80043794/0x800437A8, if neither +0x58 nor +0x5A remains positive after adding +0x4C, the function calls 0x8004C474 with both values zero and then clears bit 0x20 at 0x800437D0–0x800437DC. The negative +0x4A path at 0x800438A4 likewise sets both boundaries to zero and clears bit 0x20 at 0x800438CC–0x800438DC.
- On a continuing progression path, 0x80043878–0x80043898 adds +0x4C to both current boundaries and calls 0x8004C474(handle,index,new58,new5A,1).
- 0x8004C474 writes caller a1/a2 into record+0x58/+0x5A at 0x8004C4D4–0x8004C4E8 and clamps each to 0x7F. It iterates up to signed global byte 0x8006BA54, selecting active indices via bitmask 0x80062F58; for each active index it calls 0x8004CAEC, derives two halfword outputs and stores them at 0x8006B790+0x10*i / 0x8006B792+0x10*i, then ORs bits 0x03 into byte 0x8006B770 + index. These tables remain unnamed.
- The 0x80043064 traversal has direct callers 0x80013B3C and 0x80013F50. 0x80013B3C conditionally calls 0x800345F0 if halfword 0x80063ABC==1, then calls the traversal and clears that latch. 0x80013F50 calls 0x80044854 and then the traversal. No direct base-EXE JAL callsites to these two wrappers were found; upstream scheduling/cadence remains unresolved.
- Therefore 0x28/0x26 remain numeric updater countdown parameters. One dispatch decrements +0xA0, but its real-world time unit is still unknown.

New detail appended to docs/SEQ_HANDLE_CONFIG_13DB4.md.

**Next:** trace upstream registration/indirect calls of 0x80013B3C/0x80013F50 and producers/consumers for per-index global tables used by 0x8004C474/0x8004CAEC.

## 2026-12-10 SEQ follow-up — callback registration chain and multiple updater origins

- Function-boundary correction: 0x80013B3C and 0x80013F50 are JAL instruction addresses, owned by callback 0x80013B18 and synchronous wrapper 0x80013F40, respectively.
- Both verified initializer paths call 0x80042C80(0) before 0x80013B58. This makes the return from 0x80042C94 zero for the following 0x80047E24(5) case, which writes 50 to global 0x80062F98.
- 0x80013B58 stores callback pointer 0x80013B18 at global 0x80062FA0 through setter 0x80047F74.
- 0x80013C0C → 0x800476C4 → 0x80047494(1) uses the mode-50 path: 0x204CC0 / 50 = 42336, stored at slot-2 table entry +0x08; for the supplied a2=0x1000, slot entry +0x04 receives 0x0258 (600). The function then registers callback wrapper 0x80047750 with ID 6 through 0x80042160.
- 0x80042160 resolves its actual function target through the runtime table pointer at 0x80062EA4, entry +0x08, then uses jalr. The API implementation and clock/time unit remain open.
- 0x80047750 invokes callback pointer 0x80062FA0 on every other wrapper invocation, using latch 0x80062FAC. The callback 0x80013B18 then invokes 0x80043064 once; its optional call to 0x800345F0 is guarded by 0x80063ABC==1.
- A separate route through 0x80013F40 always calls 0x80044854 then 0x80043064; five direct callers are 0x80012C38, 0x80017784, 0x8002A394, 0x8002AB3C, 0x8002E35C.
- This partially resolves dispatch structure, not wall-clock cadence. The handler decrements +0xA0 once per dispatch. Do not label 42336, 600, 0x28 or 0x26 as frames, milliseconds, samples or seconds without the external API implementation.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md.

**Next:** identify the producer of runtime API table 0x80062EA4 (especially entry +0x08), trace outer scheduling for the five 0x80013F40 callers, and map producers/consumers of per-index tables 0x8006B770 / 0x8006B790 / 0x8006B792.

## 2026-12-10 SEQ follow-up — hardware Timer 2 cadence resolved for registered callback route

- Resolved the previously unknown API-table target: global pointer 0x80062EA4 points to 0x80062E84; entry +0x08 is 0x8004256C. That function stores callback ID entries at 0x80061E20 + 4*ID and for ID 6 calls BIOS C(0Ah) ChangeClearRCnt(2, flag) through 0x80042120.
- 0x80062FBC is initialized to 0x1F801100. Function 0x800477A4 programs root counter 2 using base + 2*0x10, writing TARGET 42336 (0xA560) and MODE 0x0258.
- MODE bits: ZRET (3), target IRQ CMP (4), repeated IRQ REPT (6), Timer 2 prescaler /8 (9). With nominal PS1 system clock 33.8688 MHz, the counter receives 4.2336 MHz; 42336 counts per target interrupt gives nominal 100 Hz / 10 ms.
- The registered 0x80047750 wrapper calls callback 0x80013B18 every other Timer 2 interrupt: nominally 50 Hz / 20 ms. That callback performs one 0x80043064 traversal, so the Timer 2 route contributes one updater dispatch per 20 ms.
- Conditional only on the regular Timer 2 route, 0x28 dispatches take 0.80 s and 0x26 take 0.76 s. These are not universal sequence lifetimes because a separate 0x80013F40 path invokes 0x80043064 from five call sites.
- The five direct 0x80013F40 call sites are 0x80012C38, 0x80017784, 0x8002A394, 0x8002AB3C, and 0x8002E35C. They occur in initialization/setup or separate state/event-handler contexts; the latter's exact trigger rates remain open and are not added to the 50 Hz periodic route.
- Evidence and byte/address detail: docs/SEQ_HANDLE_CONFIG_13DB4.md, §12. BIOS and hardware references are linked in that section.
- Existing VAB/SEQ progress remains 70.8%, and normalized aggregate remains 75.5%; the six-area denominator was not changed by this callback-cadence checkpoint.

**Next:** identify the outer triggers/indirect registrations for 0x8002A34C, 0x8002AB00 and 0x8002E340, then resume global descriptor/output table tracing.

## 2026-12-10 SEQ follow-up — BIOS exception hook proves Timer 2 callback dispatch

- 0x800422C4 initializes a saved exception context at 0x80061E54 and installs it with BIOS B(19h), HookEntryInt. The exception hook resumes at 0x8004232C and reaches the game's dispatcher 0x8004239C after an IRQ is processed.
- 0x8004239C intersects the active callback bitmap at 0x80061E4C with hardware I_STAT [0x80062EA8]=0x1F801070 and I_MASK [0x80062EAC]=0x1F801074. For each matching pending+enabled bit it clears the pending bit and calls the callback slot at 0x80061E20+4*i through JALR.
- 0x8004256C stores callback ID i at slot 0x80061E20+4*i, sets active bit i and corresponding I_MASK bit. For ID 6 it additionally calls BIOS C(0Ah) ChangeClearRCnt(2,0). This ties ID 6 to Timer 2 / IRQ bit 6.
- Mode-50 path registers 0x80047750 at ID 6. The hardware Timer 2 setup from 0x800477A4 writes TARGET=42336 and MODE=0x0258; Timer 2's /8 prescaler plus nominal 33.8688 MHz clock gives 100 IRQs/s.
- The actual post-IRQ dispatcher therefore invokes 0x80047750 once on each Timer 2 IRQ. Its alternating latch invokes 0x80013B18 every other IRQ, i.e. nominal 50 Hz; 0x80013B18 runs 0x80043064 once.
- Values 0x28/0x26 correspond to 40/38 regular callback dispatches (nominal 0.80/0.76 seconds) only if the independent direct update path does not add traversals. The five 0x80013F40 call sites remain separately scoped.
- Full instruction details and references: docs/SEQ_HANDLE_CONFIG_13DB4.md, §13.
- Existing VAB/SEQ progress remains 70.8%; normalized aggregate remains 75.5%. The callback subtask is now supported by the complete static IRQ-to-callback chain; no progress denominator was changed.

**Next:** trace outer trigger/cadence contexts for 0x8002A34C, 0x8002AB00 and 0x8002E340; then continue global descriptor/output table tracing.

## 2026-12-10 SEQ follow-up — outer conditions for all five direct update call sites

- Corrected routine boundary: the function previously abbreviated as 0x8002AB00 actually starts at 0x8002AAFC. Direct caller is 0x8002A808 at 0x8002A8F0. Its gate is object +0x14==0 and +0x0A==1; +0x0C counts down, and reaching zero sets +0x0A=1 and invokes 0x80013DB4(handle +0x10,0x14). The following eligible pass executes 0x80013F40 at 0x8002AB3C.
- 0x8002A394 path is now bounded to 0x800275A4 -> 0x80029BD8 -> 0x8002A34C -> 0x80013F40. The +0x08 comparisons for 0x2A/0x2E/0x32 alter local argument/flag values in that branch; they are not described as an exhaustive list of call-enabling states.
- The five direct 0x8002E098 branches are selected by dispatcher table 0x8001148C for object +0x08 values 0x16, 0x17, 0x28, 0x2B and 0x33. The actual calls are at 0x80028E08, 0x80028E30, 0x80028E88, 0x80028EBC and 0x80028EE4.
- 0x8002E098 calls 0x8002E340 only when object +0x0A==0 and +0x06==1. The terminal routine performs the third state-driven 0x80013F40 call at 0x8002E35C.
- The three state-driven 0x80013F40 routes are additional SEQ update traversals, separate from the nominal 50 Hz registered Timer 2 route. Their outer invocation cadence remains open; 0x28/0x26 have no universal wall-clock duration.
- Full evidence and instruction addresses: docs/SEQ_HANDLE_CONFIG_13DB4.md, §14. Existing VAB/SEQ progress remains 70.8% and normalized aggregate remains 75.5%; no denominator change.

**Next:** trace outer registration/invocation of 0x800275A4 and 0x80028C94; then descriptor/output table producers and consumers for 0x8006B770, 0x8006B790 and 0x8006B792.

## 2026-12-10 SEQ follow-up — dense indexed flags and queued payload rows

- Corrected prior stride error: 0x8006B770 is a dense byte array indexed as 0x8006B770 + i (stride 1). It is not indexed with i*0x10.
- Payload rows are separate: halfwords at 0x8006B790 + 0x10*i and 0x8006B792 + 0x10*i, with additional fields at row offsets +0x04/+0x06/+0x08/+0x0A.
- 0x8004C474 uses the scaled index for payload writes and the unscaled index for flag byte OR 0x03. Independent writers 0x80049610 and 0x80049720 confirm both formulas and a 24-entry limit.
- 0x8004A204 scans 24 dense flag bytes and corresponding 16-byte rows, tests masks 0x01/0x04/0x08/0x10, builds an action packet and sends it to 0x80050524; then clears the flag byte.
- 0x80043064 invokes this queue consumer before the subrecord update traversal unless re-entry guard 0x8006A9BC is already set. A second direct caller is 0x8004A9AC.
- 0x80050524 writes through [0x800631E8]=0x1F801C00, the SPU voice-register base. VOLL/VOLR, PITCH and SSA are mapped; the 0x10 flag and +0x08/+0x0A row fields remain unresolved.
- Detailed evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §15. Existing VAB/SEQ remains 70.8% and normalized aggregate 75.5%; denominator unchanged.

**Next:** trace readers/writers of the structure addressed by [0x800631E8] and map additional producers for the indexed payload fields and pending masks.

## 2026-12-10 SEQ follow-up — SPU voice-register mapping confirmed

- Initialized data at VA 0x800631E8 contains 0x1F801C00, the SPU voice-register base. The 0x80050524 consumer indexes it with 0x10*voice; 0x8004A204 processes 24 queue entries, matching voices 0..23.
- The corrected pending byte array is 0x8006B770 + index (stride 1); payload rows are 0x8006B790 + 0x10*index (stride 0x10).
- Queue flag 0x01 maps row +0/+2 to SPU VOLL/VOLR; flag 0x04 maps row +4 to PITCH; flag 0x08 maps row +6 through address conversion helper 0x8004E3D4 to SSA.
- Flag 0x10 is resolved: LUI 0x6 produces action mask 0x00060000; row +0x08/+0x0A are sent at packet +0x3A/+0x3C and written to SPU ADSR1/ADSR2 by 0x80050524.
- Full address-level evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §§15–16.
- Existing VAB/SEQ progress remains 70.8%; normalized aggregate remains 75.5%. No denominator change.

**Next:** trace VAB-derived source record producers behind 0x8006BA44/0x8006BA50 to identify the source meaning of row +0x08/+0x0A.

## 2026-12-10 correction — SPU queue address arithmetic and additional producers

- Corrected the 0x10000 effective-address error: MIPS LUI 0x8007 plus signed displacement -0x4890 is 0x8006B770; -0x4870 is 0x8006B790; -0x486E is 0x8006B792. The queue is therefore 0x8006Bxxx, not 0x8007Bxxx. Flag stride 1 and payload-row stride 0x10 remain unchanged.
- 0x8004A204 initializes its flag pointer at 0x8006B770 and row pointers from 0x8006B790, scanning 24 rows. The separate SPU hardware pointer [0x800631E8] remains 0x1F801C00.
- 0x8004B4B4 provides additional paired-volume and volume+pitch writes (row +0/+2 with mask 0x03; row +0/+2/+4 with mask 0x07).
- 0x8004C014 provides an additional row +4 PITCH write and pending bit 0x04.
- 0x80049A34 writes row +6/+8/+A using 2*descriptor_halfword offsets and sets pending masks 0x08/0x30. Descriptor scale remains unresolved.
- In 0x80050524, action mask 0x20000 and packet +0x3A update ADSR1 (+0x08); mask 0x40000 and packet +0x3C update ADSR2 (+0x0A). Queue flag 0x10 sets 0x00060000, so both ADSR transfers are confirmed.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §17. Progress figures remain unchanged: VAB/SEQ 70.8%, normalized aggregate 75.5%.

**Next:** trace VAB-derived records behind 0x8006BA44/0x8006BA50; resolved voice-index fields BA72/BA74 stay closed.

## 2026-12-10 SEQ follow-up — resolved VAB voice index and corrected row producer arithmetic

- Corrected the 0x80049A34 descriptor interpretation: BA6E is constant 0x21; BA70 is a VAB-derived halfword selector; BA72 is the resolved voice index; BA74 is assigned 8*BA72. Thus row offsets use 2*BA74 = 0x10*voice index, while pending flag addresses use B770+BA72.
- 0x80020D38 callers 0x8001BE28 and 0x8001C140 pass -1/-1 to be resolved from lookup table 0x8006AAD0; the resolved second byte is passed to 0x80048974 as arg7 and stored in BA72.
- 0x80048974 calls 0x8004D234 with the current VAB handle/selector; 0x8004D234 installs the VAB-derived pointers at BA44 and BA50 after its handle/selector guards.
- 0x80049A34 writes row +6 from [BA44] record +0x0C/+0x0E selected by BA70 parity, then sets flag0x08 at B770+BA72. It writes row +8/+A from [BA50] record +0x10/+0x12 (with additional [0x8006B9F8] added to +A), then ORs flag0x30 at B770+BA72.
- The row +8/+A fields are VAB-derived ADSR1/ADSR2 low-nibble inputs. Queue flag 0x10 sets 0x00060000 via LUI 0x6 and sends them at +0x3A/+0x3C to the matching mask0x20000/0x40000 branches.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §18. VAB/SEQ remains 70.8%, normalized aggregate 75.5%, denominator unchanged.

**Next:** trace producers for VAB-derived records behind BA44/BA50 and compare direct 0x80050524 call-site packet layouts.

## 2026-12-10 correction — flag 0x10 queue-to-ADSR packet path confirmed

- The queue producer at 0x8004A53C executes LUI 0x6, which sets 0x00060000, not 0x6000. It ORs this action mask when flag 0x10 is pending and places row +0x08/+0x0A at packet +0x3A/+0x3C.
- Consumer 0x80050524 maps action bit 0x20000 and packet +0x3A to SPU voice +0x08 (ADSR1 low nibble); bit 0x40000 and packet +0x3C map to voice +0x0A (ADSR2 low nibble).
- The two other direct 0x80050524 callers (0x80048474 at 0x8004855C and 0x8004A694 at 0x8004A90C) independently build action mask 0x00060093 and populate +0x3A/+0x3C. This confirms the queue packet convention.
- Previous claims of a 0x6000 versus 0x60000 action-mask error and +0x3A/+0x3C versus +0x34/+0x36 offset mismatch are superseded. The +0x34/+0x36 fields are consumed by distinct bits 0x2000/0x4000.
- Row +0x08/+0x0A are therefore confirmed VAB-derived ADSR1/ADSR2 low-nibble values transferred by the queue. The source VAB record halfwords +0x10/+0x12 remain semantically unclassified.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §19. VAB/SEQ remains 70.8%; normalized aggregate 75.5%, denominator unchanged.

**Next:** trace VAB-derived record producers behind 0x8006BA44/0x8006BA50 and identify the source meaning of the ADSR payload halfwords.

## 2026-12-10 address correction — queue re-entry guard

- The guard tested at 0x8004306C is [0x8006A9BC], because LUI 0x8007 plus signed displacement -0x5644 resolves to 0x8006A9BC.
- 0x800430A4 sets this word to 1 before 0x8004A204; 0x800432A0 clears it on exit.
- This replaces the earlier 0x8007A9BC label. The slot-base pointer array at 0x8006A9C8 is a different global.
- Evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §20.

## 2026-12-10 SEQ follow-up — ToneAttr ADSR source and global ADSR2 adjustment

- VAB parser 0x8004D424 advances from header+0x20 by program_count*0x10 to the ToneAttr region and stores the per-handle pointer in 0x8006BA00+4*handle. Helper 0x8004D234 loads it into scratch pointer 0x8006BA50.
- 0x80049A34 indexes a 0x20-byte ToneAttr record using (s8[0x8006BA5F]*16 + s8[0x8006BA64])*0x20; source +0x10 is ADSR1 and +0x12 is ADSR2 according to the VAB layout.
- VAB ADSR1 is stored to SPU queue row +0x08. VAB ADSR2 is read from +0x12, adjusted by global u16 0x8006B9F8, and stored to row +0x0A. §19 proves queue transfer to SPU ADSR1/ADSR2.
- Global 0x8006B9F8 is written as zero by 0x8004A1E4 and as 2 by 0x8004A1F4. 0x8004A694 resets it to zero. Handler slot 10 (0x80045494) chooses zero when a2<0x40 and 2 when a2>=0x40; other direct zero-setter calls are at 0x80045944 and 0x800479DC.
- Program-side byte BA5F (read from ProgramAttr+0x08 during 0x8004D234 setup) and the semantic meaning of handler slot 10's a2 parameter remain open. No name is assigned to addend 2 beyond its proven arithmetic behavior.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §20. VAB/SEQ remains 70.8%, normalized aggregate 75.5%; denominator unchanged.

**Next:** trace BA5F's source and identify the parser command contexts that feed a2 into handler slot 10.

## 2026-12-10 SEQ follow-up — ToneAttr VAG-number field and VAB header/body layout

- 0x80048B28 loads ToneAttr u16 +0x16 and 0x80048B30 stores it at 0x8006BA70. VAB ToneAttr +0x16 is vag, the VAG-number reference. 0x80049A34 uses its parity when selecting ProgramAttr +0x0C/+0x0E.
- Resource 13 byte audit: 0x3A20 bytes, VAB version 7, program count 24, tone count 40, VAG count 32, total header+body size 0x56D80. ProgramAttr +0x20; ToneAttr +0x820; VAG size table +0x3820. Resource 14 is 0x53460 bytes and completes the declared 0x56D80 total.
- 0x8004D234 copies ProgramAttr +0x08 to BA5F. This belongs to ProgAtr's system-reserved +0x08..+0x0F dword. In the 24 active records of resource 13, this byte is FF; later code sign-extends it as -1. Its semantic role stays open.
- ProgramAttr +0x0C/+0x0E are FFFF in every active record of resource 13; their parity-based selection and subsequent 0x8004E3D4 transformation to SSA remain under investigation.
- Full evidence and source offsets: docs/SEQ_HANDLE_CONFIG_13DB4.md, §21. Existing VAB/SEQ 70.8%, aggregate 75.5%; denominator unchanged.

**Next:** trace BA5F and ProgramAttr reserved bytes, then determine the purpose of the VAG-parity-selected +0x0C/+0x0E fields.

## 2026-12-10 SEQ follow-up — ProgramAttr paired VAG sample-start map resolved

- 0x8004D424 converts each VAG size-table halfword to bytes (x8 for version >=5), sums the total and in ordinary load mode requests SPU body allocation through 0x8004E6F4.
- After allocation it writes cumulative sample-start addresses in SPU units (byte address >>3) into ProgramAttr reserved2: for VAG index i, row i>>1, offset +0x0C if i even or +0x0E if i odd.
- ToneAttr.vag (+0x16) is 1-based. 0x80049A34 uses (vag-1)/2 and parity to retrieve the corresponding paired ProgramAttr address.
- That address is published to voice queue row +0x06 with pending bit 0x08, consumed by 0x8004A204/0x80050524 and converted by 0x8004E3D4 to SPU voice SSA +0x06. The VAB VAG-to-SSA dataflow is closed end-to-end.
- ProgramAttr +0x0C/+0x0E are raw-file 0xFFFF placeholders, overwritten at VAB load by 0x8004D424 with cumulative VAG sample-start addresses in SPU units. ToneAttr.vag parity selects the corresponding halfword. Resource-13 VAG size sum is 322,064 bytes; body resource 14 is 340,832 bytes.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §22. Existing VAB/SEQ 70.8%, normalized aggregate 75.5%; denominator unchanged.

**Next:** trace reserved1 byte ProgramAttr+0x08 -> BA5F and the source of the tone/program indices supplied to the indirect attribute-access path.

## 2026-12-10 correction — BA64 is ToneAttr ordinal; BA70 is VAG number

- Corrected the two parallel outputs of 0x8004CBA4: A0 points to the selected ToneAttr ordinal list (caller 0x8004A9E4 passes sp+0x90), while A1 points to the VAG-number list (delay slot at 0x8004AB8C supplies sp+0x10).
- 0x8004CBA4 loops over signed ProgramAttr+0-derived count in BA58. For ordinal i it forms candidate ToneAttr index 16*s8[BA5F+i]+i, then tests input key s8[BA5A+i] against candidate ToneAttr bytes +0x06..+0x07 inclusively.
- A match stores ToneAttr+0x16 (VAG number) in A1 and zero-based ordinal i in A0. 0x8004A9E4 copies A1 to BA70+0x13*i and A0 to BA64+0x13*i. Therefore BA64=i (ToneAttr zone ordinal), BA70=VAG number; the prior interchange is explicitly superseded.
- 0x80048974 uses signed BA5F*16 + signed BA64 to flatten the ToneAttr bank/group and zone ordinal into the 0x20-byte ToneAttr table. BA70 remains separate for the VAG-to-SSA mapping closed in §22.
- Evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §24. VAB/SEQ progress remains 70.8%, normalized aggregate 75.5%; denominator unchanged.
- **Next:** trace ProgramAttr+0x08 / BA5F semantics and producer of the cached 0x36-byte records read at 0x8004C014; map all five direct callers of 0x80048974. Do not reopen VAG-to-SSA.

## 2026-12-10 correction — fixed ProgramAttr bank offset and key inputs in ToneAttr scan

- Corrected §24's loop indexing after checking register lifetimes in 0x8004CBA4: $8 is initialized once to BA5F and never incremented; $10 is initialized once to BA58 and never incremented. At each iteration, 0x8004CBD0 reads the same s8[BA5F], and 0x8004CBF4 reads the same s8[BA5A].
- The true candidate ToneAttr index is **16*s8[BA5F] + i**, where i is the zero-based loop ordinal. It is not 16*s8[BA5F+i]+i. The input key is the single fixed s8[BA5A], not BA5A+i.
- Candidate ToneAttr records use stride 0x20; key is compared inclusively against +0x06/+0x07. Matching results are still emitted separately: VAG number ToneAttr+0x16 to the A1 list; ordinal i to the A0 list.
- 0x8004A9E4 stores A1 to BA70+0x13*i and A0 to BA64+0x13*i. Therefore BA64=i (ToneAttr zone ordinal), BA70=VAG number.
- The previous BA5F+i / BA5A+i description is superseded. Full proof: docs/SEQ_HANDLE_CONFIG_13DB4.md, §24 (corrected).
- Progress unchanged: VAB/SEQ 70.8%, normalized aggregate 75.5%; denominator unchanged.
- **Next:** identify semantics of ProgramAttr+0x08 / BA5F, trace producer of cached 0x36-byte rows, then map five direct 0x80048974 call sites. Do not reopen VAG-to-SSA.

## 2026-12-10 SEQ follow-up — five 0x80048974 call sites mapped

- Callee signature roles confirmed: A0 VAB handle index; A1 ProgramAttr ordinal (ProgramAttr base + 0x10*A1); A2 ToneAttr ordinal stored as BA64; A3 input key stored as BA5A. Caller stack arg5 is zero at all five direct JAL sites; args6/7 are passed through to the routine's scalar calculations.
- Direct sites: 0x80020DB8 (lookup pair 0x8006AA5C+2*selector, key 0x3C); 0x80020E4C (pair 0x8006AA8C+2*selector, key byte 0x8006AAF4+selector, with -1 scalar fallback from 0x8006AAD0+selector); 0x80020EFC (pair 0x8006AB18+2*selector, key 0x3C); 0x80020F30 (constant ProgramAttr/ToneAttr ordinals 0x17/1, key 0x3C, only selector==3); 0x800212B8 (pair 0x8006AB68+2*selector, key byte 0x8006AB7C+selector).
- Wrappers 0x80020D38 and 0x80020E78 use handle slot [0x8006659C]; wrapper 0x8002124C uses [0x800665B0]. All pass fifth stack arg zero.
- 0x80020D38 is called at 0x8001BE28 and 0x8001C140; both pass selector from $23 and -1/-1 for scalar args. 0x8002124C has many callers (e.g. 0x8001A63C selector5, 0x8001ACC0 selector0, 0x8001AD94 selector2, 0x8001B070 selector0), passing -1 as override and letting its table supply the value.
- No direct JAL or literal pointer occurrence for 0x80020E78 was found in the executable image; its incoming dispatch remains open.
- Evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §25. Progress unchanged at 70.8% VAB/SEQ and 75.5% normalized aggregate; denominator unchanged.
- **Next:** trace producers for the lookup tables and 0x36-byte cache rows, then analyze ProgramAttr+0x08 semantics. Do not reopen VAG-to-SSA.

## 2026-12-10 SEQ follow-up — cache-row producer and BA64 reload fully traced

- 0x8004A9E4 produces the 0x36-byte runtime cache rows at 0x8006B260. For each match, it calls 0x800497A4; the returned row index is saved in the temporary 0x13-byte descriptor at +2 and used with stride 0x36.
- The selected ToneAttr ordinal is saved at descriptor-0x0C (BA64+0x13*i). At 0x8004AE00 the writer reloads that byte, sign-extends it, and at 0x8004AE2C stores it as a halfword into cache-row +0x16.
- 0x8004C014 later matches a row using +0x10/+0x18/+0x14 against caller-supplied halfwords and reloads row+0x16 into BA64. This closes the §23 producer/consumer path.
- Confirmed: row+0x16 = cached zero-based ToneAttr ordinal; BA70 remains separate VAG number. The overall 0x36-byte row structure still has no full semantic name.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §26. Progress unchanged: 70.8% VAB/SEQ, 75.5% normalized aggregate; denominator unchanged.
- **Next:** trace the runtime attribute-pair lookup-table initializers and determine the exact legal meaning/range of ProgramAttr+0x08 / BA5F. Keep VAG-to-SSA closed.

## 2026-12-10 SEQ follow-up — attribute lookup memory region confirmed runtime-initialized

- 0x80044904 clears the interval [0x8006AA48,0x8006B248): 32 rows x 0x40 bytes, 16 zeroed dwords per row.
- All attribute lookup bases from §25 (AA5C, AA8C, AAD0, AAF4, AB18, AB68, AB7C, AB88) fall inside that interval, with row/in-row offsets recorded in §27.
- 0x80045640 reads the same region as [0x8006AA48 + 0x40*A0 + 4*A1] callback pointers after checking object subrecord +0x1B==0x28. This is a proven 32x16 word dispatch-table view; do not assume the different byte/halfword lookup views are callback pointers.
- Since initialization zeros all those addresses, their later contents must come from runtime population or a bulk copy. No producer is assigned yet.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §27. Progress remains 70.8% VAB/SEQ and 75.5% normalized aggregate; denominator unchanged.
- **Next:** locate the post-init writer/bulk-copy path for this 0x800-byte interval and distinguish callback table population from ProgramAttr/ToneAttr lookup data.

## 2026-12-10 correction — ProgramAttr+0x08 / BA5F is a loader-generated dense ordinal

- Function 0x8004D424 selects ProgramAttr capacity 0x40 or 0x80; for standard VAB magic and header version >=5 it selects 128 slots. It validates header nPrograms against that capacity.
- The loader scans the physical 16-byte ProgramAttr slots. At each slot, if byte +0 is nonzero, the delay-slot store at 0x8004D600 writes the current dense active-program ordinal to dword +0x08; the counter increments only for active rows at 0x8004D604. Empty slots are skipped.
- Function 0x8004D234 A1 is the physical ProgramAttr slot index: it selects ProgramAttrBase+0x10*A1, reads dword+0x08 at 0x8004D2E0 and copies its low byte to BA5F at 0x8004D2E8.
- Thus BA5F is not the raw disk reserved value: the raw headers contain FFFFFFFF in active +0x08 fields, but load rewrites those dwords to dense ordinals. ToneAttr index is 16*BA5F+dense ToneAttr-zone ordinal BA64.
- Raw EPICA.BIN audit found three VAB headers (IDs 11, 13, 420), all VAB version 7. Header nPrograms matched active-slot counts 5/5, 24/24 and 26/26. Resource 420 has holes; physical slot 8 gets dense ordinal 7, slot 13 gets 11, slot 27 gets 25. All active raw +0x08 fields are FFFFFFFF.
- Corrected §25 terminology: 0x80048974 A1 is physical ProgramAttr slot index; A0 is VAB handle; A2 ToneAttr ordinal (BA64); A3 key (BA5A). BA5F is obtained internally from the selected ProgramAttr slot's load-generated +0x08.
- This supersedes older status notes that described BA5F as an unexplained signed reserved byte or A1 as the ProgramAttr ordinal. Full instruction-level and raw-byte evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §28.
- Progress remains 70.8% VAB/SEQ and 75.5% normalized aggregate; denominator unchanged.
- **Next:** trace repopulation of the runtime lookup views cleared by 0x80044904, separating callback dispatch words from byte/halfword attribute lookup fields. §§21–22 VAG-to-SSA remains closed.

## 2026-12-10 correction — signed ADDIU lookup bases and ProgramAttr delay slot

- Retracted the previous §27 conclusion that the attribute lookup bases were in runtime RAM at 0x8006AAxx. Wrapper calculations use LUI 0x8006 followed by signed ADDIU immediates, so the actual bases are 0x8005AA5C, 0x8005AA8C, 0x8005AAD0, 0x8005AAF4, 0x8005AB18, 0x8005AB68, 0x8005AB7C and 0x8005AB88. These are inside the loaded EXE image (load 0x80010000, text size 0x54000), with exact file offsets and table bytes in technical doc §27.
- The true 0x8006AA48 runtime table is separate: LUI 0x8007 + ADDIU -0x55B8 at 0x80044990/44994; it is cleared as 32x16 dwords and later read as an indirect callback table by 0x80045640. It is not used by the attribute wrappers.
- The 24/34/7/8 static selector pairs and corresponding key/fallback arrays were extracted from the EXE image and recorded in §27. This removes the previously planned but false “repopulate the wrapper lookup region” task.
- Corrected the VAB loader's delay-slot interpretation at 0x8004D5FC–0x8004D604: SW at D600 is the BEQZ delay-slot instruction and therefore writes ProgramAttr+8 for every physical slot, including empty ones. D604 increments the compact counter only for nonempty slots. Empty slots receive a duplicate current ordinal and are not active program indices. Active slots still receive compact zero-based ordinals.
- All preceding statements that empty slots skip the +8 write are superseded. Full correction and byte evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md §§27–28.
- Progress remains 70.8% VAB/SEQ and 75.5% normalized aggregate; denominator unchanged.
- **Next:** cross-check the four static selector-pair families against the three VAB headers/resources and then map which handle/mode paths use each family. Do not reopen VAG-to-SSA or search for dynamic initialization of the static tables.

## 2026-12-10 VAB selector handles and raw-table cross-check

- 0x80020C50 mode 0 loads header/body resources 420/421; mode 1 loads 13/14; the returned handle is stored at 0x8006659C and mode at 0x8006659E. Callers: 0x8002790C passes 0; 0x8001759C passes 1.
- Startup at 0x80016E6C loads resources 11/12, opens them through 0x80013C58, and stores the returned handle at 0x800665B0. This global has one writer 0x80017038 and one reader 0x800212A8.
- Selector-pair families map as: AA5C (24 rows) -> VAB420/421; AA8C (34 rows) -> VAB13/14; AB18 (7 rows) -> VAB420/421; AB68 (8 rows) -> VAB11/12.
- Loader arithmetic at 0x8004D638 sets VAG-size-table base = ToneAttrBase + (nPrograms<<9). ToneAttrBase is VAB file offset 0x820; reserved ToneAttr region length = nPrograms*0x200. This matches offsets 0x1220 (resource11), 0x3820 (resource13) and 0x3C20 (resource420).
- Raw pair validation uses dense ProgramAttr ordinal from +0x08, not physical slot. All pairs in 420 and 11 families address active, in-range ToneAttr records. Resource13's selector28 pair (11,1) is the exception: slot11 declares one tone, addressed record177 has key 0/0 and VAG ref0. It is an in-bounds dummy/reserved slot; intentional silence vs unreachable/stale selector remains unresolved.
- Technical evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §29. VAB/SEQ progress remains 70.8%, overall 75.5%; denominator unchanged.
- **Next:** prove selector-28 reachability by tracing selector input from callers; map the dispatch source of 0x80020E78. Do not reopen BA5F/BA64/BA70 or VAG-to-SSA.

## 2026-12-10 SEQ follow-up — overlay sound-wrapper callsites discovered

- Expanded the caller census from base EXE to all four extracted EPICA overlays. Direct JAL 0x80020D38 sites: two in base EXE; resource0 at 0x80079ECC/0x8008836C; resource1 at 0x800708E0, 0x800712B8, 0x800840E4, 0x80084B5C, 0x8008570C, 0x800858C0, 0x80085BD0, 0x8009354C, 0x800935C8, 0x800936D0, 0x800937A0, 0x80094824, 0x80094B3C; resource3 at 0x80075B0C, 0x8007B978, 0x8008007C. Resource2 has none. Total across executable and overlays = 20.
- Direct JAL 0x80020E78 sites found in resource0 at 0x800883E4 and resource3 at 0x80075B20; none in base EXE, resource1 or resource2.
- Resource0's 0x8008836C/0x800883E4 helpers read tuple fields from object [0x8008FC8C] + cursor [object+0x8000+0x6B52] + offsets EB65/EB67/EB68. 0x8836C calls 20D38 and advances cursor 5; 0x883E4 calls 20E78, uses tuple byte EB69 to store returned handle in pointer table object+0x18B6C, then advances cursor 6.
- Resource3 0x80075B20 is the upper branch of comparison signed [SP+0x9C] >= 0x18. Caller subtracts 0x18 and sends result to 20E78; selector 0..6 requires original value 0x18..0x1E. A1/A2 are both 0x7F. The containing function initializes SP+0x9C to zero at 0x80075690; later mutation/reachability is still open.
- Full evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §30. Progress remains 70.8% VAB/SEQ, 75.5% normalized aggregate; denominator unchanged.
- **Next:** trace the resource0 event cursor-record producer and resource3 stack+0x9C source; enumerate remaining overlay A0 event-index sources and compare them against mode state, especially selector28.

## 2026-12-10 overlay caller audit — 0x80020E78 and selector reachability

- Extending the boot-EXE call census to code-bearing overlays 0–3 found direct JAL 0x80020E78 at resource0 raw+0x1C62C/runtime 0x800883E4 and resource3 raw+0x09D68/runtime 0x80075B20. No such site in resources1/2.
- Resource3 call sits in function 0x8007557C; SP+0x9C is initialized to zero at 0x8007568C and has no later store in the function. Its >=24 branch to E78 is locally unreachable; values<24 route to D38.
- Resource0 caller 0x80088398 reads pointer global 0x8008FC8C, cursor P+0xEB52, and calls E78 with A0/A1/A2 from bytes P+C+0xEB65/+0xEB67/+0xEB68. It stores V0 into P+0x18B6C indexed by byte P+C+0xEB69 and advances cursor by 6. Global pointer write observed at 0x8008943C. Runtime buffer format and outer entry remain open.
- E78 only performs its 7-row 0x8005AB18 lookup when mode=0 and selector A0<7; uses handle 0x8006659C and key 0x3C.
- Two boot-EXE calls to D38 (0x8001BE28/0x8001C140) always pass selector29; 16-row profile 0x80058D58 selects template offsets0/1/2/5, each byte0x1D. Under mode1 this is VAB13 pair(3,1), a valid populated ToneAttr record49 at file offset0xE40.
- Selector28's VAB13 row(11,1) remains an in-bounds reserved ToneAttr record with VAGref0; it is not selected by those two boot-EXE calls, but resource-1 and other overlay D38 callers remain untraced. Global selector28 reachability open.
- Technical proof: docs/SEQ_HANDLE_CONFIG_13DB4.md §30. VAB/SEQ progress remains 70.8%, overall 75.5%.
- **Next:** trace global buffer 0x8008FC8C / resource0 helper entry, then resource1 D38 selectors/mode. Do not reopen closed VAG-to-SSA path.

## 2026-12-10 SEQ follow-up — resource-0 cursor event stream source traced

- Resource-0 constructor 0x800811E8 preserves its selector/index in $21 and allocates main object G (0x18BBC bytes) via 0x80081F78/0x80013418. It clears G with 0x800300F0 and stores its pointer at 0x8008FC8C.
- At 0x800812DC, the constructor passes that selector to 0x8008173C. The loader uses signed BE16[0x8008EF64+2*selector] as EPICA resource ID and signed byte[0x8008F064+selector] as codec mode: 0=raw loader 0x8001479C, nonzero=compressed loader 0x800148FC. Selector -1 is a separate built-in descriptor path at 0x8007C8F8.
- 0x80081854 parses four dword offsets and copies the first three top-level intervals to G+0xEB64, G+0xF764 and G+0x1BC. The nested descriptor's two further intervals are copied to H+0xD9D4 and H+0xC8, where H=[0x8008FC78]; this H object is distinct from G=[0x8008FC8C].
- The event cursor at G+0xEB52 indexes tuple bytes in the first partition G+0xEB64. Reader 0x80088398 sends bytes +1/+3/+4 to 0x80020E78, uses +5 to index result table G+0x18B6C, stores V0 there, and advances cursor by six. Neighbor 0x8008836C sends the tuple to 0x80020D38 and advances by five.
- Table bases are in resource-0 ELF: BE16 resource IDs at 0x8008EF64/file+0x241AC; signed codec bytes at 0x8008F064/file+0x242AC. First examples: selector0→RID0x1E2/compressed, selector1→0x1E1/compressed, selector2→0x1E4/compressed, selector3→0x1E3/compressed, selector4→0x1E6/raw, selector5→0x1E5/compressed.
- This closes the producer route from indexed EPICA payload through 0x80081854 into the cursor-event reader. It does not identify semantic names for tuple bytes or prove which constructor selectors are chosen at runtime.
- Full instruction-level evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §31. VAB/SEQ progress remains 70.8%, normalized aggregate 75.5%; denominator unchanged.
- **Next:** trace incoming dispatch/callers for constructor 0x800811E8 and actual selector values, parse the first partitions for selected resources, then finish the resource-1 event-index sources. Resource-3's stack+0x9C >=0x18 route remains locally unreachable; do not reopen closed VAG-to-SSA.

## 2026-12-10 SEQ follow-up — resource-1 dynamic selector calculation bounded

- Function 0x8009467C copies three code-template fragments to stack. The selector comes from SP+0x28+s8[0x80058D58+16*rowIndex+9]; row index is read from the selected object/subrecord +0x05.
- The 24 extracted table row +9 displacements are 00,02,00,00,00,00,00,05,00,01,05,05,02,00,00,00,00,01,00,00,00,00,00,03.
- Third copied fragment at resource-1 ELF VA 0x8007C548 / file offset0x11790 supplies stack bytes SP+0x28..+0x2D = 00 00 00 00 27 BD. Thus every in-range row produces selector0 or selector0xBD; none produces selector28.
- D38 callsites 0x80094824 and 0x80094B3C in this function both pass the same $23; A1/A2=-1. The second call occurs without a write to $23 between them.
- Therefore this particular dynamic resource-1 path cannot issue mode-1 selector28. Values 0xBD are rejected by D38's mode bounds; selector0 is a valid table entry.
- Evidence: docs/SEQ_HANDLE_CONFIG_13DB4.md, §32. This conclusion is bounded to the 24-row table and these two callsites; global selector28 reachability remains open.
- Progress remains 70.8% VAB/SEQ and 75.5% normalized aggregate; denominator unchanged.
- **Next:** trace object-field rowIndex producer/range and remaining 11 resource-1 D38 callsites; parse resource-0 selector-selected first partitions.

## 2026-12-10 SEQ follow-up — resource-1 second dynamic D38 selector excluded from selector28

- Writer 0x8006F13C has a signed upper-bound test $6<0x2C and selects a five-byte row at 0x8009742C+5*$6.
- If signed row+1 is not -1, it stores row+1→object+0x23A (selector), sign(row+3)→+0x23C (countdown), and sign(row+2)→+0x23E (parameter). If row+4 != -1 it also schedules the auxiliary +0x22A timer.
- Reader 0x80070DE8 decrements +0x23C; at zero it calls D38 at 0x800712B8 with A0=+0x23A and A1=A2=+0x23E.
- Resource-1 table is at VA0x8009742C / ELF offset0x2C674, 44 rows x5. The signed +1 selector sequence is FF,01,00,FF,FF,05,00,FF,FF,09,02,FF,FF,0D,00,FF,FF,0F,00,FF,FF,13,00,FF,FF,17,00,FF,FF,1B,00,FF,FF,1F,00,FF,FF,23,00,FF,FF,27,00,FF. None is 0x1C.
- Therefore the table-backed D38 call at 0x800712B8 cannot issue selector28 for row indices 0..43. The writer has a signed upper bound but a separate lower-bound invariant remains open.
- Separate dynamic D38 path at 0x800708E0 reads +0x14B5; sole writer 0x80070374 stores previous cursor byte u8[$18-1], timer +0x14B6 is u8[$18]+1. The source/allowed values of the three-byte command stream remain open.
- Evidence: technical doc §33. Progress remains 70.8% VAB/SEQ and 75.5% normalized aggregate; denominator unchanged.
- **Next:** trace the data buffer feeding $18 in the 0x8006F53C parser and decode command records to determine whether +0x14B5 can ever be 0x1C.

## 2026-12-10 audit — command-interpreter checkpoint and Russian font pipeline

- Confirmed no repository state was lost from the last pushed checkpoint: only branch is `main`, no open/closed PRs were returned, and HEAD before this audit was `3bc6419b9a7b`.
- The earlier `0x8006F53C` resource-1 interpreter analysis is already present in this file: slot 0/1 object bases, `+0x11B0` command-table pointer, `+0x148A` block selector, `+0x1486` current record index, 32-byte records, opcode at +26 and signed operand at +27. Resource-3's corresponding interpreter is also recorded.
- The newer `0x8006F13C` 44×5 countdown table and `0x800712B8` selector path are documented in technical §33. The separate `+0x14B5` selector byte is copied from `u8[$18-1]`; the source and legal values of the three-byte stream remain an explicit open boundary in current main. Do not merge this stream with the separate 32-byte command-record table until the dataflow proves they are the same source.
- Font audit: canonical source package is `CP932_Russian_Font_Photoshop_Pack_FULLGRID_WIDE15.zip` (wide 16×15 crop, 16-pixel row pitch; narrow 8×16; 224 RU + 224 English files). The later `WIDE15_PITCH15` Library archive is inconsistent; details and hashes are in `docs/RUSSIAN_FONT_SUPPORT.md` §15.
- The current committed splitter still uses wide `yp=15`; it was **not changed or run**. Use only the already verified FULLGRID_WIDE15 archive for source crops.
- ID5 target is 12×13, not 16×15. The importer takes a 176×120 24-bit BMP sheet, 11×6 cells, 12×13 ink at each 16×20 pitch cell (origin +2,+2), thresholds white-on-black and packs 26 bytes per glyph. No automatic 16×15 resize exists.
- Progress percentages unchanged: VAB/SEQ 70.8%, normalized aggregate 75.5%.
- **Next:** preserve and decode the resource-1 three-byte stream feeding `+0x14B5`; separately prepare a per-character 16×15-to-12×13 adaptation map without modifying the source crop pipeline.

## 2026-12-10 font importer executed against the original EPICA

- Materialized the original `Epica Stella (Japan).zip`; extracted `EPICA.BIN` SHA matched the importer requirement `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- Re-ran the archived `apply_ru_glyphs.py` using a synthetic 176×120 BMP with 66 nonblank 12×13 patterns. ID5 expanded from `0xE6B4` to `0xED68` (within `0xF000`).
- Repack succeeded; outer file remained 46,120,960 bytes; unpack of the output succeeded. All resource payloads matched the patched working directory and only expanded resource ID5 differed from the original. Re-unpacked ID5 matched patched ID5 byte-for-byte.
- Synthetic output SHA-256: `a48a1a2d028cf3aee960cbca905e7570e975b6d18882c640d1df0f7fc3fa01c4`.
- This validates the insertion/repack mechanics, not real glyph appearance. Source 16×15 art still needs adaptation to target 12×13 and an explicit source-crop-to-letter map.
- Evidence: `docs/RUSSIAN_FONT_SUPPORT.md` §15.6. Source slicing remains unchanged.

## 2026-12-10 correction — measured Latin glyph advance and proportional Cyrillic plan

**Confirmed from the original executable and original EPICA/ID5:**

- Parser `0x8001F1CC` remaps one-byte Latin through the in-EXE pair table at `0x8005A8C8`. Effective base correction: `LUI 0x8006; ADDIU -0x5737` = `0x8005A8C9`; the previous `0x8006A8C9` value and alleged overlap with `0x8006A928` are withdrawn.
- ASCII `i` (0x69) maps at index 65 to bytes `82 89` in the original executable (file offset `0x4B14A)). That CP932 pair maps to ID5 index 260 / glyph ID 93. Its original width byte is 4 at ID5 offset `0xCE68`; English lowercase `i` therefore advances 4 pixels.
- Other verified metrics: `I` 8, `A` 10, `a` 8, `m` 12. The 280-byte original advance table is ID5 `0xCD64–0xCE7B`, reached through header `+0x08`.
- Cyrillic CP932 indices 564–644 currently take the fixed 12-pixel branch. A bitmap-only 66-glyph insertion therefore does not match the proportional English spacing.

**Proposed, not implemented:** expand the active advance table from 280 to 752 bytes, preserve the original first 280 bytes, set untouched entries 280–751 to 12, and put selected RU per-letter advances at indices 564–644. Patch PS-X EXE VA `0x8001F02C` compare immediate from `0x0118` to `0x02F0` (bytes `18 01 62 29` → `F0 02 62 29`). The existing upper bound at `0x8001F024` is already 752, so other characters retain their old 12-pixel advance by default.

Proposed ID5 result after bitmap and width-table expansion: table start `0xD418`, secondary map `0xD708`, secondary bitmap `0xDB08`, resource end `0xEF40`, within the existing `0xF000` buffer by 0xC0 bytes. Header +0x0C/+0x10/+0x14 must be updated. Per-letter RU advances, importer changes, EXE patch, structural round-trip and emulator test remain open.

Detailed evidence and instructions: `docs/RUSSIAN_FONT_SUPPORT.md` §17 and `docs/HANDOFF.md` latest durable resume point.

## 2026-12-10 proportional Cyrillic metric-table dry run

- Original ASCII `i` maps through the EXE remap table at VA `0x8005A8C8` to CP932 `82 89`; ID5 index 260 / glyph ID 93; metric byte at `0xCE68` is 4. Corrected the previous effective-address calculation: the LUI/ADDIU pair resolves to `0x8005A8C9`, not `0x8006A8C9`. The previous callback-table-overlap claim is withdrawn.
- Original Latin widths verified from ID5: `i=4`, `I=8`, `A=10`, `a=8`, `m=12`. ID5's active advance table is 280 bytes at `0xCD64–0xCE7B`. Cyrillic indices 564–644 take the fixed 12px branch in the original executable.
- Proposed proportional path: extend the advance table to 752 entries and change EXE instruction at VA `0x8001F02C` from immediate `0x0118` to `0x02F0`. Preserve original first 280 entries, default 280–751 to 12, supply measured RU advances at 564–644. This is a proposed patch, not yet applied to a game build.
- Synthetic test passed against original EPICA: 66 nonblank placeholder glyphs and 752-entry metric table. Secondary section preserved byte-identically; new header `(0x18,0x3818,0xD418,0xD708,0xDB08,0xEF40)`; size `0xEF40`, 0xC0 bytes below allocation. EXE patch site bytes confirmed (`18 01 62 29` → test-copy `F0 02 62 29`).
- EPICA repack/unpack: 702 resources verified, only ID5 changed, re-unpacked ID5 byte-identical; outer file remained 46,120,960 bytes. Test EPICA SHA `97eb0e054f39529f9f31bb252aff543598d219c5e86cdac59e194987c9826eee`; ID5 SHA `401eadde37da32d68ca65ed431744473a2f6c2ebc9fbd2bfdf70fcbb38fd04bb`.
- This proves the proposed metric/resource layout is structurally compatible with the original container and buffer. It does not validate the temporary width values, actual glyph art or in-game rendering. The real 66 glyphs and their advance values are still open.
- Details: `docs/RUSSIAN_FONT_SUPPORT.md` §17–17.1 and latest durable resume point in `docs/HANDOFF.md`.

## 2026-12-10 proportional Cyrillic renderer patcher implemented

- The renderer-width mechanism is now implemented in tools/font/apply_ru_font.py. It keeps the 12×13 bitmap/draw cell and changes the pen advance only.
- Original SLPS_014.65 hash is c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a. File offset 0xF824 already checks index < 752; patch offset 0xF82C / VA 0x8001F02C changes from bytes 18 01 62 29 (index < 280) to F0 02 62 29 (index < 752). The test output differs in exactly two bytes.
- ID5 expands to 0xEF40. Header: 0x18 / 0x3818 / 0xD418 / 0xD708 / 0xDB08 / 0xEF40. Original 280 English metrics remain byte-identical; indices 280–751 default to 12; 66 Russian entries are read from a separate explicit metric CSV. Secondary ID5 data is preserved byte-for-byte; 0xF000 allocation has 0xC0 bytes remaining.
- Added tools/font/RU_CP932_66_metrics.csv (blank values to be filled) and tools/font/README_PROPORTIONAL_RU.md. Every advance must be explicitly 1–12; the value is pen movement, not visible ink width.
- Ran the new patcher with 66 synthetic glyphs and temporary test advances. EPICA pack/unpack succeeded; all 702 active expanded resources and resource 10's one-byte sidecar tail matched the patched working directory; ID5 re-unpacked byte-identically. Outer EPICA remained 46,120,960 bytes.
- Test hashes: EPICA 4f52204553aa6315c41c8cfc8becefed104a9104e05fe93df03e0d55a2d86aed; ID5 d26a0ad719cc67ef74a1c80dc1764fa0b903b65aac418281cf0f731818b99a5c; patched EXE be8f9f20a97c46b5d1a1e51481acfca334e893a6c565b43b8e9b73c51a55b330.
- This is a structural/tool validation only. The temporary metric values are not real Russian widths; no final artwork or emulator result was used.
- Font-specific next step: use the user's completed target BMP and choose the 66 advance values in the metrics CSV, then build and test mixed Latin/Russian strings and line wrapping. Do not spend time reassigning source crop names to letters for this width-path task.

## 2026-12-10 durable checkpoint — proportional Cyrillic patcher audited, hardened and covered by CI

- The proportional renderer path is implemented: original EXE VA 0x8001F02C / file offset 0xF82C changes the metric threshold from 280 to 752; ID5 grows to 0xEF40 and its metric table starts at 0xD418. The glyph/draw cell remains 12×13; only the pen advance changes.
- Patcher hardening validates the original work directory against the exact original EPICA: all 702 stored payload hashes, decoded payload sizes/hashes, directory prefix, IDs and sidecar tails are checked. Character-to-CP932 bytes/indexes and all 66 target sheet positions are recomputed/validated.
- The post-pack prefix check compares the re-unpacked prefix with the built EPICA's first 6,144 bytes, not the original prefix. This distinction matters because repacking changes the ID5 directory entry. Full end-to-end rerun succeeds.
- Synthetic integration result: EPICA output size 46,120,960 bytes; only resource ID5 changed; all 702 expanded resources plus resource-10 tail byte FF verified; ID5 re-unpacked byte-identically. ID5 SHA  d26a0ad719cc67ef74a1c80dc1764fa0b903b65aac418281cf0f731818b99a5c. EPICA SHA 4f52204553aa6315c41c8cfc8becefed104a9104e05fe93df03e0d55a2d86aed.
- EXE output SHA be8f9f20a97c46b5d1a1e51481acfca334e893a6c565b43b8e9b73c51a55b330. Exactly two bytes differ from original, at 0xF82C–0xF82D; all other 346,110 bytes are unchanged. Original EPICA and EXE hashes remain unchanged.
- A negative integration test corrupted resource 3 in a copied work directory. Validation aborted before generating any output. Cleanup after a separate failed prefix assertion also left no partial output files.
- Added seven Python unit tests, including CP932 map/index/cell validation, advance CSV range (13 accepted; values above uint8 rejected), ID5 metric/secondary-bank preservation, blank glyph rejection, exact EXE patch byte count, workdir tamper detection and truncated BMP rejection. GitHub Actions run 1 passed on 2026-12-10; after the unsigned-byte range change the workflow is triggered again by the latest font-tool commit.
- advance_px is an unsigned-byte pen movement, not visible ink width. The tool accepts 1..255; common values should stay close to original Latin metrics (4..12). Example: 8 ink pixels starting at x=0 plus one empty pixel at right => advance 9. A 12-pixel ink width plus one trailing pixel => advance 13 is also supported.
- **Still open:** user-provided 176×120 target BMP, final 66 advance values, and emulator rendering/wrap tests. No final Russian widths are invented. The font crop/source splitter is not to be reworked as part of this renderer task.
- VAB/SEQ progress remains 70.8%, normalized aggregate 75.5%; this font work is tracked separately.

## 2026-12-10 follow-up — unsigned-byte metric bound confirmed

- Corrected the patcher policy: the renderer loads advance_px as an unsigned byte and does not clamp it to the 12-pixel quad width. The tool accepts 1..255 and rejects zero. The earlier 1..12 tool limit was an unnecessary restriction.
- Updated the regression suite to prove 13 is accepted and 256 is rejected. GitHub Actions run 5 for commit 89a64d3b82af517b61d9e0ba59f0f80f8d57e8bc completed successfully (Python 3.11; unittest step success): https://github.com/metastigma-translations/EsVb/actions/runs/48618869790.
- Separate end-to-end synthetic pack/unpack with index 564 set to 13 succeeded. The re-unpacked ID5 byte at 0xD418+564 is exactly 13; all 702 resources and the ID5 round-trip passed. Test EPICA SHA 16a31a7247161c3856f9ba83c8eaafc92de9201e3b7004ac29e5a8ec7fb94846; ID5 SHA 4de787aac4a1ee9added67c47b0d60200a375d881dfbd90e1687a9fe7a1408b9; EXE SHA unchanged at be8f9f20a97c46b5d1a1e51481acfca334e893a6c565b43b8e9b73c51a55b330.
- No final glyph artwork or Russian advance values have been selected. The test value 13 is only a format/round-trip fixture.

## 2026-12-10 — Windows font BAT workflow and generated shadow confirmed

### Windows BAT files added
- tools/font/PREPARE_RU_FONT.bat: checks Python 3.9+, original EPICA.BIN/SLPS_014.65, extracts the EPICA utility from tools/EPICA_Unpacker.zip if required, runs the original EPICA self-test, and creates EPICA_work if absent. Existing/partial work folders are never removed.
- tools/font/APPLY_RU_FONT.bat: invokes the proportional patcher with the default BMP tools/font/RU_66_GLYPHS_EDITED.bmp and metrics CSV tools/font/RU_CP932_66_metrics.csv; accepts optional BMP and CSV paths as arguments; outputs EPICA_RU.BIN, SLPS_014.65_RU, EPICA_work_RU and EPICA_RU_check.
- tools/font/RUN_RU_FONT_TESTS.bat: runs the Python patcher regression suite.
- The batch workflow and paths are documented in tools/font/README_PROPORTIONAL_RU.md.

### Original Japanese EXE glyph-shadow path — confirmed
- The 1bpp-to-4bpp expansion at 0x8001EF10..0x8001EF40 writes foreground pixels as palette index 1 and transparent pixels as index 0.
- At 0x8001EF9C the renderer tests descriptor +0x1E bit0. When enabled it masks 0x1111, shifts the foreground bit by 5 (destination color index 2 and one pixel to the right), and writes via a pointer +6 bytes (one 12px row lower). This creates a one-pixel down/right drop shadow in the 84-byte 4bpp cache slot.
- Both observed font initializers enable the pass: 0x8001669C loads 1 then 0x800166C8 stores it at descriptor +0x1E; 0x80019474 loads 1 then 0x800194A0 stores it at +0x1E.
- Palette source: RAM VA 0x8005A9FC / PS-X EXE file offset 0x4B1FC. First grayscale set values: index0=0x0000, index1=0x7BDE (RGB555 30,30,30), index2=0x2529 (9,9,9), index3=0x7BDE. Second grayscale set: index1=0x4A52 (18,18,18), index2=0x18A5 (5,5,6). Two further sets use darker tinted color pairs.
- Therefore the Japanese source ID5 glyph itself contains no gray bitmap pixels, but the original renderer generates a palette-index-2 shadow at runtime. Russian glyphs automatically receive the same effect with the existing +0x1E=1 flag; no separate shadow patch is required. Do not paint gray into the edited BMP; insert solid foreground pixels only.
- This establishes the code path and source palette, not the final on-screen appearance of the patched Russian glyph sheet. Confirm visually in emulator after the real artwork is built.

## 2026-12-10 — Windows BAT CI validation

- Expanded .github/workflows/proportional-font-tests.yml to run both Linux unit tests and the Windows RUN_RU_FONT_TESTS.bat.
- GitHub Actions run 14 for commit 2b25b4f19aa7b5ae735c2feab90aa46b70d894ab completed both jobs successfully: Linux unittest and Windows cmd invocation of RUN_RU_FONT_TESTS.bat.
- Windows run link: https://github.com/metastigma-translations/EsVb/actions/runs/48625080410.
- This validates the regression-test BAT under Windows CMD. PREPARE_RU_FONT.bat and APPLY_RU_FONT.bat are committed and statically reviewed, but their real-binary end-to-end execution still requires the user's original EPICA.BIN/SLPS_014.65 in the Windows project folder.

## 2026-12-10 resource-1 command tuple audit — +0x14B5 source resolved

- Recovered the cursor setup in resource-1 interpreter 0x8006F53C: at 0x8006FC00 the opcode cursor starts at record+0x1A and the third-byte cursor at record+0x1C. Shared tail 0x80070570 advances each by three and loops exactly twice, so each 32-byte record contains two three-byte tuples at +0x1A and +0x1D.
- Dispatch table at 0x8006BE7C: opcode 1 -> 0x8007036C; opcode 3 -> 0x8006FC48. Opcode 1 writes unsigned tuple byte +1 to object+0x14B5 at 0x80070374 and tuple byte +2 plus one to countdown +0x14B6 at 0x80070388. Opcode 3 passes signed tuple byte +1 to 0x800212D0, flags 1; it skips the call when input descriptor D+0x3A == 2.
- Added tools/japanese/scan_seq_command_tuples.py and tools/japanese/tests/test_seq_command_tuples.py. The scanner validates the EPICA directory/EOF marker, all 64 block offsets, block headers, record counts, 32-byte record bounds, both tuple slots, dispatch opcode range, and signed XA selector range.
- Against original EPICA.BIN SHA-256 cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e: 34 static main code-byte families, 16,777 records, 33,554 tuple slots; opcode 1 = 2,867 (2,505 first slot, 362 second slot), with zero 0x1C event-index bytes; opcode 3 = 467 (272 first slot, 195 second slot). All opcode-3 operands are valid 0..56.
- Correction: the previously documented 272 opcode-3 records was a first-slot-only subtotal, not the total for both tuples. The two-slot scan adds 195 second-slot records. The selector table and physical sidecar intervals remain unchanged.
- Scope: only the 34 static main descriptor families are enumerated. Optional-object families remain open; the static absence of event index 0x1C does not establish global unreachability. Opcode-3 static tuples are also subject to the +0x3A == 2 skip guard.
- Synthetic unit tests passed locally for both-slot extraction, signed opcode-3 validation and record-count enforcement. Full corpus scanner passed against the supplied original container. Python syntax compilation passed before publishing the scanner; a clean Windows/Linux CI run for this new scanner/test pair has not yet been added.
- Git commits: scanner 835815a4ded702c50d313a21d8050dad894271de; tests 44287e42798b1bc871c38c7f46a32158ea2e8762; XA manifest da93a856081fcce9c6046b44e7a1ab1973eb0561; technical §34 509468ab3bc1ceb63ea67d5504f1f615c3516d76; handoff abefb4d2be975ac848d6df8c8681c04218ba64b2.
- Next: enumerate optional-object code-byte records and map their companion resources through the same scanner; then determine runtime block reachability separately. Do not reopen closed VAG-to-SSA, VAB mappings, or the Russian font pipeline.

- CI follow-up: added `.github/workflows/resource1-command-tuple-tests.yml` (Ubuntu + Windows, Python 3.11). Run 1 / [48633541361](https://github.com/metastigma-translations/EsVb/actions/runs/48633541361): Ubuntu job completed successfully; Windows job was still in progress at the last status poll. Do not mark the matrix green until the Windows result completes.
- CI workflow commit: 39a87627219a51a70d535f2f06c57692dcfccf97.

- CI final result: run 1 / [48633541361](https://github.com/metastigma-translations/EsVb/actions/runs/48633541361) completed successfully on both Ubuntu and Windows with Python 3.11. The earlier pending-Windows note above is superseded by this completed result.
- Final documented HEAD after CI status update: 5952a1add6cbaee89ab8701391fcc87460600c42.

## 2026-12-10 resource-1 optional command-family census completed

- The optional-record bridge was already closed in the current repository: 29 direct calls to the 6-byte template helper produced 19 unique primary-map code keys, each with Q[0] == Q[1]. Their union with the 34 main-list values is 38 unique families; the optional-only additions are code 00 → pair 109/10A, 02 → 10D/10E, 03 → 10F/110, and 2A → 15D/15E.
- Expanded `tools/japanese/scan_seq_command_tuples.py` to all 38 families and added a regression check that the four optional-only pairs remain included. New detailed report: `docs/SEQ_OPTIONAL_COMMAND_TUPLE_AUDIT_2026-12-10.md`.
- Original EPICA.BIN SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`; validated all 2,432 blocks and 18,828 records / 37,656 three-byte tuples.
- 3,224 opcode-1 tuples (2,808 slot 0 / 416 slot 1); DSE event-index byte 0x1C occurs zero times. 525 opcode-3 tuples (305 slot 0 / 220 slot 1); all operands fall in 0..56. The four optional-only families add 357 opcode-1 and 58 opcode-3 tuples.
- Correction: 272 was only the first-slot opcode-3 count for 34 main families. Their two-slot total is 467; 38-family total including optional-only pairs is 525. Families 0C and 2C each have two opcode-3 tuples in the second slot.
- This remains a static census for the values covered by the 34 main descriptors and 29 direct optional-template callsites. Dynamically generated values and state-driven block reachability remain open; the opcode-3 input descriptor D+0x3A == 2 suppression rule still applies.
- New scanner commit: b69f67e702ddf9c363dcc14c3017011329dfe9d5; new optional-family regression test commit: 05f9aa0bcaa68c57c4c1bfa7a68d0c2948091861; audit report commit: 7a52b6db921c49c72f0e9c5be40170bf9a70bddd.
- Next: trace runtime selection inputs to `0x8006F338` and establish which of 64 blocks can execute for each object state. Do not reopen optional-list producer, VAG-to-SSA, VAB, or font work.

## 2026-12-10 resource-1 runtime block-selector audit

- Updated `tools/japanese/scan_seq_command_tuples.py` to retain opcode-20 tuples and validate their signed block-ID operands against the 64-entry command table. Added synthetic tests for opcode-20 detection and out-of-range values. Git commits: scanner `491e5eb3645924a22decafcbdf363c090766357a`, tests `e6029faa8c4fb33158f0ed7993baf575063173ff`.
- CI run [48636640664](https://github.com/metastigma-translations/EsVb/actions/runs/48636640664) passed on Ubuntu and Windows (Python 3.11).
- Dispatch proof: interpreter `0x8006FC00` maps stored opcode 20 through table entry 19 at `0x8006BE7C` to handler `0x8006FF48`; handler passes signed tuple byte 2 as A1/block ID to `0x8006F338`, A2=1. Opcode 20 is absent from all 37,656 tuple positions across the 38 static main/optional families.
- State-driven selection proof: header byte +2 (1/2) selects current-slot mode 5/6; per-slot descriptor halfword +8 can add 36 -> mode 41/42. The byte lookup at `0x800975A8 + object+0x14B2` maps relevant indexes 5→0, 6→0, 41→32, 42→0 for the opposite slot.
- Direct F338 block arguments observed: 0,1,3,4,5,6,7,24,25,32,41,42. This is a set of proven call arguments, not a global complete list of reachable IDs; transition arrays can supply additional values.
- Boot main-state block is allocated as 0x9B164 bytes and zero-filled by `0x800300F0`; D+0x44 points to state+0x14EE, D+0x48 to state+0x152E. Four 8-halfword A/B lists are at +14EE/+14FE/+150E/+151E.
- Resource-1 has three direct A pointer reads and three B pointer reads, but only four stores through them (A0[0]=-1, A1[0]=-1, B0[0]=1, B1[0]=1 at `0x8007121C/28/34/40`). The boot immediate-offset scan found only the two ADDIU pointer constructions, no direct data stores to the list region. This is a bounded negative result, not a proof that generic/indirect or other-overlay writes cannot exist. Contents of list indexes 1..7 remain open.
- Detailed report: `docs/SEQ_BLOCK_REACHABILITY_2026-12-10.md`; technical §36 and handoff updated. Commits: reachability report `c2b01e5b72cb48005f367f8355cb7f9db4fc7543`, XA manifest `7ce3dad8b7d0735aac39ac3a08b0b8df1844699d`, technical note `8df838c8871a4bde0e715da7400c36ff371d403c`, handoff `2a5b6de8a361a9ce946e8be26736aed767ad33ad`, tuple audit `a52b68212f7a4099d0443e0afe23c94b0f20a719`.
- Next evidence target: find generic/indirect writes to transition arrays and the producer/meaning of input descriptor D+0x3A; separately prove which state-driven block paths can execute. Keep block IDs distinct from XA selector IDs and opcode-1 DSE event indexes.

## 2026-12-10 D+0x3A fully traced to map-cell data

- Corrected the field identity: resource-1 reads `lh(*(O+0)+0x3A)`, where `*(O+0)` is input descriptor D. It is **D+0x3A**, not a parent object/header field. This also distinguishes it from the unrelated `+0x3A` write through global base `0x800665B8`.
- Boot writer at `0x80017098`: `0x8001715C` gets current cell through resource-1 helper `0x80080F10`; `0x8001717C` reads signed cell byte 0; the 56-row pointer table at VA `0x80059658` selects a 12-byte lookup; `0x80017194` stores its result to D+0x3A.
- Map resource loader `0x80017D3C` loads the row's EPICA resource and `0x80017E10–0x80017E28` copies the grid range to state+0x4698. Grid header is two u16 dimensions; cells at state+0x469C, stride 10. Helper formula: `state+0x469C+10*(s16[state+0x18E]*u16[state+0x13BE]+s16[state+0x18C])`.
- Added `tools/japanese/scan_map_cell_codes.py`; all 56 rows/24 unique resources/19,060 cells validate. Nonempty cell code domain = 0..6,8..11; 0xFF empty; code 7 absent. D+0x3A output histogram = `0:10890, 1:3558, 2:759, 3:297`. Both 2 and 3 are observed in real map cells.
- Full report: `docs/SEQ_MAP_CELL_D3A_AUDIT_2026-12-10.md`; technical §37. Commits: scanner `ef29f438ef40f2928a0930daa4f653b7945502fc`; tests `04a877132e5d75822740908bbcfb4097cd14bb0f`; CI filter `87153fcc6932607bf12e592c398bd8cc818c7d29`; audit report `6d08bdaf495a3b2a06a01a4bd58dad380eb6ef04`.
- CI run [48639847470](https://github.com/metastigma-translations/EsVb/actions/runs/48639847470) passed on Windows and Ubuntu (Python 3.11).
- Open: semantic names of descriptor modes 0..3 and the runtime writers/updaters of state coordinates +0x18C/+0x18E. The static audit proves only the actual map-cell code and output domains; it does not claim every cell becomes current.

## 2026-12-10 persistence audit for the reported map-cell batch

- Persisted: boot map load/copy path, type-6 EPICA resource decode via 0x800148FC, current cell pointer helper 0x80080F10, cell[0] signed lookup, boot pointer table 0x80059658, 56 descriptor rows, 12-byte per-row lookups, 10-byte cells at state+0x469C, full 56-row/19,060-cell census and D+0x3A histogram. See `SEQ_MAP_CELL_D3A_AUDIT_2026-12-10.md`, technical §37.
- Persisted: D+0x3A's correct identity as input descriptor D+0x3A rather than a parent-object/header field; distinction from unrelated +0x3A store through 0x800665B8; resource-1 consumer branches and block/transition-array paths. See `SEQ_BLOCK_REACHABILITY_2026-12-10.md`, technical §§36–37.
- Persisted: command tuple scan for 38 main/optional resource families, opcode 1/3/20 counts, map scanner implementation, regression tests and workflow; CI run 48639847470 passed Windows and Ubuntu.
- Not yet explicitly persisted: the raw `boot.dis` line-range bookmark 7190–7470; detailed function-specific disassembly/call boundary/effects for 0x8006DF88 and 0x8006DDC4; the map/resource-6-specific role of 0x8006D010; and an explicit Resource-3 image attribution for runtime helper 0x80080F10. Do not label these as completed in the handoff yet.
- Terminology boundary: lookup data is saved as a 56-pointer table of 12-byte row-specific arrays; `cellClass` is not yet a proven original engine symbol.
- The complete 56-row corpus census was run against supplied original EXE/EPICA with recorded hashes. GitHub Actions tests synthetic parser/command fixtures; they do not bundle the original copyrighted game binaries.

## 2026-12-11 checkpoint: original archive and PS-X EXE metadata revalidated

- Re-extracted the supplied PKWARE ZIP-LZMA archive with Python `zipfile` (the system Info-ZIP `unzip` 6.0 cannot decode method 14 / ZIP 6.3 members). The SHA-256 values of `SLPS_014.65` and `EPICA.BIN` match the recorded audit inputs exactly.
- Correct source-file metadata for `SLPS_014.65`: 346,112 bytes including the 0x800-byte PS-X EXE header; header text load address 0x80010000; header text size 0x54000 = 344,064 bytes; initial PC 0x80042D24. SHA-256 remains c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a.
- Corrected the erroneous 338,944-byte figure in `docs/SEQ_MAP_CELL_D3A_AUDIT_2026-12-10.md`; no binary identity or address result changed.
- Verified commits: technical correction `9d76ff6d8c51d1fbed10d5ce25f4442f6962ded6`; handoff checkpoint `8189c4bacfaa61f014adacf8b8f1ac56b1802996`.
- Open: re-derive the exact Resource-1 overlay extraction base/offset from the original EPICA directory, disassemble `0x8006DF88` and `0x8006DDC4` with their callers/callees, distinguish the known Resource-1 table setup function `0x8006D010` from the yet-unverified map/resource-6 role, and prove or reject Resource-3 ownership for helper `0x80080F10`.

## 2026-12-11 checkpoint: Resource-1 overlay function boundaries and W_FONT consumer

- Re-extracted the four EPICA code-overlay payloads from the original `EPICA.BIN` and built separate disassemblies at their common fixed load address `0x8006BDB8`; the overlay ID is required to interpret any runtime VA.
- Resource-1 `0x8006D010` is bounded `0x8006D010–0x8006D19C`, called directly at `0x8006CA70`; it calls `0x8006DF88` at `0x8006D02C` and normalizes both three-entry descriptor pointer roots into global-block offsets `0x1430/0x1434/0x1438` and `0x3810/0x3814/0x3818`.
- Resource-1 `0x8006DF88` is bounded `0x8006DF88–0x8006E024`, called from `0x8006D02C`. Its confirmed data flow is recorded at instruction level in the new technical audit; helper semantics remain unlabelled where not independently traced.
- Resource-1 `0x8006DDC4` is bounded `0x8006DDC4–0x8006DE60`, called from `0x8006D1E4`. Its caller passes `a1=0x38`, `a2=0xBE`, `a0=G+0x240`. The function loads W_FONT global `0x80066598` and calls `0x80085EB8`; this calls `0x80085FAC`, which relocates the first two offsets in the expanded resource-6 header against its base.
- Resource-1 `0x80080F10` is the 16-instruction cell-pointer leaf routine at payload offset `0x15158`, absolute EPICA offset `0x3A958`. Formula: `state+0x469C+10*(s16[state+0x18E]*u16[state+0x13BE]+s16[state+0x18C])`. Resource-1 callers include `0x800767C4`, `0x800768CC`, `0x8007BEEC`, and `0x80094534`; boot callers at `0x8001715C/0x80017190` are preserved in `boot.dis:7190–7470`, especially lines 7239–7253.
- Overlay alias correction: Resource-3's bytes at 0x80080F10 are an instruction inside a different function beginning 0x80080DBC; Resource-2's bytes there are non-code data. The map-cell helper is Resource 1, not Resource 3.
- Detailed audit: `docs/RESOURCE1_OVERLAY_FUNCTIONS_AND_WFONT_AUDIT_2026-12-11.md`. Original input identity/hashes and function offsets are recorded there. The decoded resource-6 image has size `0x6FF4`, SHA-256 `a89563368059102fe8edd29567121afe7e3f0aa847f91512b1624902a24e7ba8`.
- **Open:** semantic labels for D+0x3A values 0–3 and D descriptor fields; the downstream meaning and draw/VRAM use of W_FONT-derived structures; full semantics of helper callees 0x80034BA0, 0x80036530, 0x8003654C, and 0x800346C0.

## 2026-12-11 checkpoint: W_FONT glyph decoder and VRAM uploader identified

**Confirmed from the Resource-1 overlay bytes:**
- DDC4's descriptor allocation is concrete: +0x30 = 0xC4-byte working object; +0x3C = 112×57 = 6,384-byte glyph pool; +0x34 = 44×57 = 2,508-byte record array; +0x38 = 64×4 = 256-byte record/cache array.
- `0x80086508` uses W_FONT +0/+4 after relocation. The two-byte key goes through `0x8001ED68` to an index in the 7,168-entry halfword table; the result selects one 26-byte glyph bitmap. The routine expands 13 halfwords to 104 bytes (two 4-bit nibbles per output byte), zeros 8 bytes and increments the cache pointer by 112.
- `0x800866A4` walks NUL-terminated strings and calls the glyph decoder; wrapper `0x80086A3C` enters layout builder `0x80086A64`. Calls to the wrapper are confirmed at `0x8006C840`, `0x8006C850`, `0x8006EC98`, `0x8006EDD8`, and `0x8006F054`.
- `0x8008638C` consumes pending glyph runs and calls `0x80031348` (LoadImage) with VRAM rectangles width 4 words and height 14×run length; the source pointer advances by 112 bytes per glyph. The upload routine is registered by `0x80086178` through `0x80012F94`.
- Packet payloads are identified: every 44-byte layout record contains two 20-byte GP0 `0x64` `SPRT` packets (tag length 4, RGB `0x80,0x80,0x80`, XY set from slot+layout offsets, UV from the 18-row atlas index, CLUT from slot+0x14, WH=16×14). `0x80086178` fills fields and inserts the selected packet into the OT with `0x80033DA0`.
- The working object has two 8-byte `DR_TPAGE` packets. With descriptor X/Y `0x3C0/0x100`, `0x80033D40` returns `0x3F`; `0x80033ED0` adds `0x200` and writes **`0xE100023F`**. The chosen DR_TPAGE packet and its selected SPRT packet are both linked to the OT.
- Selector domain is confirmed: `0x80034450` reads global `0x8006819C`, initialized to 0 at `0x80033F44`; `0x80034630` toggles the stored value between 0 and 1. Its high-level role remains open.
- Array mapping clarified: descriptor+0x38 is the 64-byte slot/state-record array; descriptor+0x34 is the 44-byte layout-record array. `0x80086A64` selects the slot record first, then uses its halfword +2 to select the corresponding layout record.
- W_FONT now traces through the full static OT submission path: `0x8006C8DC` uses selector 0/1 to choose backing pointer global `0x8009839C`/`0x800983A0`, initializes objects at offsets 0 and `0x4014`; `0x8006C960` links the selected `SPRT` and `DR_TPAGE` tags then calls `0x80035250` for both OT objects. The adapter passes each OT+0x10 tail to EXE wrapper `0x80031690` (`DrawOTag` diagnostic string at file offset `0x26BC`), which calls the runtime backend method indirectly via global interface `0x8006C26C` (method +8, context +0x18). Open: actual indirect backend target/traversal, OT depth/backing-buffer layout, whether selector also flips display buffers, and named screen mapping.
- Exact byte-pair transform in PS-X EXE helper `0x8001ED68` is documented in technical §7.6, including both branch formulas and the `0x82A0 → 283` check. The helper is called from Resource-1 `0x80086508`; the adjacent `0x8001EDF4` belongs to the separate Resource-5 path. No encoding label is asserted from the arithmetic alone.
- Detailed function bounds, code/payload/file offsets, input hashes, caller evidence, byte-pair transform, OT insertion, SPRT/DR_TPAGE layouts, selector domain, and DrawOTag dispatch are in `docs/RESOURCE1_OVERLAY_FUNCTIONS_AND_WFONT_AUDIT_2026-12-11.md` §§7.2–7.10.

**Keep the two text paths separate:** the PS-X EXE / Resource-5 text path previously traced uses its own 84-byte cache cells and different upload routine. Do not merge its metadata into the Resource-1 / Resource-6 W_FONT records.

## 2026-12-11 checkpoint: W_FONT ordering-table submission reaches DrawOTag

**Confirmed:**
- Resource-1 `0x8006C8DC` uses selector 0/1 to choose backing pointer global `0x8009839C`/`0x800983A0`; stores chosen pointer at G+0x1E8; initializes two OT objects at +0 and +0x4014.
- EXE helper `0x80035280` stores its args at OT+8/+0xC; reads the existing OT depth/log at +0 and bucket base at +4; computes OT+0x10 = base + (4 << depth) - 4; calls ClearOTagR wrapper `0x80031588` with count `1<<arg1` (Resource-1 passes 0, so count 1).
- EXE `0x80035250` loads OT+0x10 and calls `0x80031690`. Its diagnostic string identifies the API as `DrawOTag(%08x)...` (EXE file offset 0x26BC).
- The DrawOTag wrapper loads graphics interface pointer from global `0x8006C26C`, context at interface+0x18 and method pointer at +8, then performs an indirect call with args (context, OT tail, 0, 0). The concrete method target/runtime backend is not resolved.
- R1 `0x8006C960` inserts the W_FONT `SPRT`/`DR_TPAGE` tags into the bucket at `*(s1+4)+4`, invokes callback/dispatch, then draws OT object `s1+0x4014` followed by `s1`; the latter is the OT containing the W_FONT packet chain.
- Technical evidence with full address ranges and instruction-level formulas: `docs/RESOURCE1_OVERLAY_FUNCTIONS_AND_WFONT_AUDIT_2026-12-11.md` §7.10.

**Still open:** indirect backend implementation and OT traversal internals; runtime values for OT depth/log fields and full allocated backing layout; whether selector toggles display buffers in addition to selecting OT storage; semantic mapping from wrapper call sites to named screens/messages.

## 2026-12-11 correction: DrawOTag backend and GPU DMA2 linked-list path resolved

- Revisited the PS-X EXE DrawOTag wrapper `0x80031690` against the original `SLPS_014.65` bytes (SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`). The earlier open statement about an unresolved method target is superseded by the static interface-table evidence below.
- Global pointer `0x8005C26C` at file offset `0x4CA6C` contains `0x8005C22C`. The table at `0x8005C22C` / file offset `0x4CA2C` contains method `0x80032F10` at +8 and callback `0x80032E74` at +0x18. Separate diagnostic callback global `0x8005C270` contains `0x80030310`; it is not the DrawOTag backend target.
- `0x80031690` calls the table method with `a0=0x80032E74`, `a1=OT tail`, `a2=0`, `a3=0`. Method `0x80032F10` (file offset `0x23710`, return `0x800331B8`) retains the callback and OT tail, performs internal queue checks, then calls the callback at `0x80033014` with `(OT tail,0)`.
- Callback `0x80032E74` (file offset `0x23674`, return `0x80032EB4`) writes GP1 address `0x1F801814` with `0x04000002`, DMA2 MADR `0x1F8010A0` with the OT tail, DMA2 BCR `0x1F8010A4` with zero, and DMA2 CHCR `0x1F8010A8` with `0x01000401`. This is the documented GPU DMA2 linked-list send sequence. The callback has a second direct caller at `0x8003291C`, supplying `a0=0x80066790`.
- Register pointer globals are statically initialized: `0x8005C37C→0x1F801814`, `0x8005C380→0x1F8010A0`, `0x8005C384→0x1F8010A4`, `0x8005C388→0x1F8010A8`. The callback does not write DPCR; channel-2 enable/priority setup remains open.
- Technical report updated in `docs/RESOURCE1_OVERLAY_FUNCTIONS_AND_WFONT_AUDIT_2026-12-11.md` §7.11. Hardware register interpretation cross-checked against PSX-SPX's GPU/DMA references (GP1(04h), DMA2 MADR/BCR/CHCR and linked-list transfer).
- **Open:** internal queue/synchronization contracts of `0x800336AC`, `0x800336E0`, and `0x800422AC`; DPCR channel-2 enable/priority producer; OT depth/backing allocation and the purpose of the +0x4014 split; display-buffer flip semantics; named screen/message mapping. The indirect DrawOTag target and the DMA2 linked-list submit operation are closed.

- Correction to the initial DPCR note: `0x800337B8` writes `0x00000401` to DMA2 CHCR through global `0x8005C388` → `0x1F8010A8`, not DPCR. Separate global `0x8005C398` → `0x1F8010F0` is DPCR; `0x800336E0` reads it at `0x800337C8`, ORs `0x800` at `0x800337D0`, and writes back at `0x800337D4`. DMA2 enable bit 11 is therefore confirmed, but the former `0x401`-to-DPCR attribution was incorrect. The low-level callback `0x80032E74` does not itself write DPCR.

## 2026-12-11 checkpoint: DrawOTag queue helper's interrupt-mask primitive resolved

- EXE helper `0x800422AC` at file offset `0x323AC` loads pointer global `0x80062EAC`; original data at file offset `0x536AC` is `0x1F801074`, PS1 I_MASK.
- It reads a halfword from I_MASK into `v0`, then stores incoming `a0` to I_MASK in the `jr ra` delay slot. It therefore returns the old mask and replaces the register with the caller's value. This is a load/store pair, not a single atomic exchange.
- In `0x800336E0`, callsite `0x80033784` passes zero and saves the returned mask at global `0x8005C3AC`; callsite `0x80033800` reloads and restores the saved mask.
- Direct EXE JAL callsites (nine): `0x80032F7C`, `0x80033024`, `0x80033178`, `0x800331EC`, `0x80033378`, `0x80033430`, `0x80033544`, `0x80033784`, `0x80033800`. Other caller contexts remain open.
- Technical report: `docs/RESOURCE1_OVERLAY_FUNCTIONS_AND_WFONT_AUDIT_2026-12-11.md` §7.13. Hardware register identity cross-checked against PSX-SPX's I_MASK definition.
- **Open:** the remaining internals of queue helpers `0x800336AC` and `0x800336E0`, other caller contexts of `0x800422AC`, and the complete DPCR priority policy.

## 2026-12-11 checkpoint: 0x800336AC timer-window initializer traced

- `0x800336AC` (PS-X EXE file offset `0x23EAC`) calls `0x80041F10(-1)`; this path reads the Timer 1 COUNT register via global `0x80061DB0` → `0x1F801110`, subtracts baseline global `0x80061DB4`, masks to 16 bits and returns the delta.
- It adds `0xF0` and stores the result at global `0x8005C3B0`; it clears global `0x8005C3B4` to zero. Consumer `0x800336E0` compares the timer delta against the first field and increments the second before the recovery threshold, so they are a timer-delta deadline and retry/iteration counter structurally.
- Direct JAL callers: `0x800326A0`, `0x80032964`, `0x80032B9C`, `0x80032F34`, `0x80033580`.
- Hardware timer identity checked against PSX-SPX Timer 1 documentation; detailed evidence in technical audit §7.14.
- **Open:** exact timer unit/calibration and caller-level use of the shared deadline; full `0x800336E0` branch/recovery state and any other queue state fields.

## 2026-12-11 checkpoint: 0x800336E0 GPU timeout recovery traced

- Function `0x800336E0` samples the same Timer 1 delta used by `0x800336AC`; compares it against deadline global `0x8005C3B0`; and increments global `0x8005C3B4`. Timeout branch is taken when current delta exceeds the stored deadline or the old counter exceeds `0x000F0000` (not `0xF000)).
- The diagnostic at VA `0x80011F1C` / file offset `0x271C` is exactly `GPU timeout:que=%d,stat=%08x,chcr=%08x,madr=%08x\n`. The call supplies queue difference `(0x8005C39C-0x8005C3A0)&0x3F`, GPUSTAT, DMA2 CHCR and DMA2 MADR.
- Recovery masks interrupts with `0x800422AC(0)`, saves/restores I_MASK via `0x8005C3AC`, clears queue globals `0x8005C3A0` and `0x8005C3A4`, writes `0x401` to DMA2 CHCR (`0x1F8010A8`), ORs `0x800` into DPCR (`0x1F8010F0`), sends GP1(02h) acknowledge GPU IRQ, then GP1(01h) reset command buffer. It does **not** issue GP1(00h) full GPU reset.
- Return values: healthy path `0`; recovery path `-1`. Direct JAL callers (11): `0x800326CC`, `0x80032A4C`, `0x80032C80`, `0x80032D2C`, `0x80032F44`, `0x80033598`, `0x800335CC`, `0x8003391C`, `0x80033A08`, `0x80033AFC`, `0x80033C4C`.
- Technical evidence: audit §7.15; GP1 command identifiers cross-checked against PSX-SPX.
- **Open:** queue-state meanings for globals `0x8005C39C/3A0/3A4`, Timer 1 setup/calibration, DPCR priority lifecycle, and caller-specific queue behavior.

## 2026-12-11 correction: GPU timeout recovery resets both ring indices

- Rechecked the exact instructions in `0x800336E0`: `0x8003378C` stores zero to consumer/read index global `0x8005C3A0`; `0x800337A8` stores the same zero to producer/write index global `0x8005C39C`.
- Correction: the prior audit statement that `0x8005C3A4` was reset is wrong. `0x8005C3A4` stores the old I_MASK from producer critical section `0x80032F7C` (write at `0x80032F90`, restore via `0x800422AC` at `0x80033024`).
- This establishes timeout recovery resets the queue indices as a pair; the exact ring storage/entry layout is documented in the subsequent queue audit.

## 2026-12-11 checkpoint: DrawOTag producer/consumer ring queue decoded

- `0x80032F10` is the producer; `0x800331C0` is the drain/consumer.
- Queue indices: `0x8005C39C` write, `0x8005C3A0` read; each advances with `(index+1)&0x3F`. Full when `(write+1)&0x3F == read`, leaving one empty slot; usable capacity is 63 records. Both producer and consumer return depth `(write-read)&0x3F`.
- Slot address formula: `0x800668E0 + 0x60*index`; stride `0x60`; slot fields callback +0, arg0 +4, arg1 +8, optional payload +0xC. Payload requests copy `ceil(length/4)` words. DrawOTag uses length/third arg zero and stores OT pointer directly.
- Producer saves/restores I_MASK through `0x8005C3A4`; consumer uses `0x8005C3A8`; timeout recovery uses `0x8005C3AC`. These are three separate save slots, not queue indices.
- Producer has a direct callback path when its auxiliary gate conditions are satisfied; otherwise it enqueues under an I_MASK critical section and invokes the consumer. Full queue invokes `0x800336E0` and then drain/retry; negative return indicates timeout recovery.
- Consumer checks DMA2 CHCR bit 24 before draining, pulls callback/args from the read slot, waits according to CHCR bit 18 and GPUSTAT bit 26, invokes callback, advances read index, and restores I_MASK.
- Queue storage at `0x800668E0` lies beyond the loaded EXE end `0x80064000`; EXE header BSS fields are zero. Allocation/owner is **not** inferred.
- Correction to §7.15: timeout recovery sets both C3A0 and C39C to zero; C3A4 is producer's saved I_MASK. Details and evidence: technical audit §7.16.
- **Open:** auxiliary gate structure `0x8005C274–0x8005C280`, CHCR bit-18 condition semantics, queue storage allocation owner, Timer 1 configuration, DPCR priority setup, and caller-specific queue usage.

## 2026-12-11 checkpoint: mode-dependent GPU reset routine 0x80033420 traced

- `0x80033420` clears the queue indices under I_MASK and dispatches on `a0&7`.
- Modes 0 and 5: write DMA2 CHCR `0x401`; set DPCR bit `0x800`; zero-fill `0x800667D8` for `0x100` bytes; GP1(00h) full GPU reset; clear ring storage `0x800668E0` for `0x1800` bytes.
- Modes 1 and 3: write CHCR `0x401`; set DPCR bit `0x800`; GP1(02h) acknowledge GPU IRQ; GP1(01h) reset command buffer. No GP1(00h) full reset or queue-buffer memset in this branch.
- Modes 2,4,6,7: only index reset/I_MASK restoration; no GP1/DMA reset block.
- Previous I_MASK is saved in C3AC and restored through `0x800422AC`. One direct caller at `0x80030DC0`; parent setup `0x80030D20` has direct callers `0x80012BB4`, `0x80012BF4`, `0x80012D48`, `0x80033FC4`.
- Post-reset helper `0x80033824` is called when mode is nonzero; its readback/TPage side effects remain open.
- Detailed instructions in technical audit §7.17. GP1 meanings cross-checked against PSX-SPX GPU command reference.

## 2026-12-11 checkpoint: GPU version probe and VRAM-size flag identified

- EXE helper 0x80033824 writes GP1(10h,index 7) = 0x10000007, reads GPUREAD from 0x1F801810, and compares the low 24 bits with 2.
- A value of 2 selects the GPU-v2 path: when input bit 3 is set it writes GP1(09h)=0x09000001 and returns 2; without the flag it returns 1.
- Non-2 result: reads GPUSTAT from GP1 0x1F801814, writes GP0(E1h) as 0xE1001000 | (GPUSTAT & 0x3FFF) to restore render attributes, performs a GPUREAD dummy read, and returns 0.
- Pointer globals: C378 → GP0/GPUREAD 0x1F801810; C37C → GP1/GPUSTAT 0x1F801814.
- Parent setup 0x80030D20 stores the result in auxiliary record C274+0 and writes C274+1=1; two halfword table lookups use returned status 0/1/2 to set fields +4/+6.
- Hardware sequence cross-checked against PSX-SPX GPU detection and GP1 references; technical audit §7.18.
- **Open:** origin of mode bit 3, meaning of selected table values, and any other GPU variant fallback behavior.

## 2026-12-11 checkpoint: auxiliary ring notification and GPU-status lookup fields

- Setup 0x80030D20 zero-fills 0x80 bytes at 0x8005C274, stores GPU status 0/1/2 at +0, sets +1=1, and selects table-derived halfwords into +4/+6.
- Lookup table A at 0x8005C2F4 yields +4 = 0x0400 for status 0, 1, or 2. Table B at 0x8005C300 yields +6 = 0x0200, 0x0200, or 0x0400 for status 0,1,2.
- Producer 0x80032F10 sets C27C (C274+8) to 1 at 0x80032FA0. It loads C280 (C274+0xC) at 0x80032FE0; a non-null value steers away from the eligible direct-submit path.
- Consumer 0x800331C0, after the ring becomes empty, reads C27C; if pending and C280 is non-null, it clears C27C and calls the pointer indirectly at 0x800333E8.
- Confirmed structural label: C27C pending flag, C280 optional callback pointer. Inferred purpose: one-shot notification when the queue drains. Callback identity/signature and all writers of C280 remain open.
- Detailed audit §7.19; no semantic names assigned to GPU lookup values or C274+2.

## 2026-12-11 checkpoint: setup has a second indirect mode-1 GPU reset call

- Global C26C points to static function table C22C. Relevant entries: +8=0x80032F10, +0x18=0x80032E74, +0x24=0x800331C0, +0x34=0x80033420.
- Setup 0x80030D20 first calls 0x80033420 directly at 0x80030DC0 with incoming mode. After initializing C274, it loads table slot +0x34 and calls it indirectly at 0x80030E78 with a0=1.
- This is a second mode-1 pass: clears ring indices, DMA2 CHCR/DPCR setup, GP1(02h) IRQ acknowledge and GP1(01h) command-buffer reset; no GP1(00h) full reset and no ring-memory memset.
- Direct JAL xref count to 0x80033420 remains one; indirect call path is separately proven.
- Detailed evidence: technical audit §7.20.

## 2026-12-11 checkpoint: graphics API diagnostics identify C274 control fields

- EXE diagnostic string at VA 0x80011DA8 is "SetGraphDebug:level:%d,type:%d reverse:%d". Setter 0x80030E94 stores C276 and logs (C276 level, C274+0 GPU type/status, C277 reverse); getter 0x80030F94 returns C276. Rectangle guard 0x80031104 uses C276 level 1 for bounds validation and level 2 for a separate diagnostic branch.
- EXE diagnostic at VA 0x80011DD4 is "SetGrapQue(%d)...". Setter 0x80030EF0 changes C275, returns its previous value, and on change invokes reset mode 1 then helper 0x80042190(2,0). Producer 0x80032F10 uses C275=0 for direct submit and nonzero for the ring queue; setup initializes C275=1.
- EXE diagnostic at VA 0x80011DE8 is "DrawSyncCallback(%08x)...". Setter 0x80030FA4 returns old C280 and stores new pointer in C280. Consumer 0x800331C0 clears C27C and invokes C280 after the ring drains.
- EXE diagnostic at VA 0x80011E04 is "SetDispMask(%d)..."; wrapper 0x80031004 submits GP1(03h) through interface slot +0x10. Direct caller 0x80034630 passes 1.
- EXE diagnostic at VA 0x80011E18 is "DrawSync(%d)..."; wrapper 0x8003109C dispatches through table slot +0x3C (0x80033570). It has 27 direct EXE callers, recorded in audit §7.21.
- Bounded negative search: no direct JAL/raw pointer/standard MIPS address-pair reference to 0x80030E94, 0x80030EF0, 0x80030F94, or 0x80030FA4 in EXE or overlays 0–3; no exact function-entry pointer bytes in 702 expanded EPICA resources. C277 is read but no static store found in EXE/overlays; zero-init of C274 leaves it at zero on proven paths.
- Technical report §7.21. Registration callers and external/dynamic use remain open.

## 2026-12-11 checkpoint: DrawSync blocking and nonblocking paths resolved

- Static dispatch: wrapper 0x8003109C calls DrawSync method 0x80033570 through table C22C+0x3C.
- Argument zero: calls timer-window initializer 0x800336AC; repeatedly drains queue via 0x800331C0, checks timeout via 0x800336E0, waits for C39C=C3A0, DMA2 CHCR bit 24 clear, and GPUSTAT bit 26 set. Returns 0 on completion, -1 on timeout.
- Nonzero argument: snapshots initial queue depth (C39C-C3A0)&0x3F, calls consumer once if nonempty, and polls DMA2 CHCR bit 24/GPUSTAT bit 26 without entering the timer loop. Returns 0 when queue empty and GPU ready; returns initial nonzero depth while queued/DMA work remains; returns 1 when queue is empty but GPUSTAT is not ready.
- Therefore nonblocking convention is 0=complete, nonzero=pending; the nonzero value is not always literal depth because 1 is also a not-ready sentinel.
- 27 direct wrapper callers are listed in audit §7.21.2; individual argument values are still open.
- Detailed branch/instruction map: audit §7.22.

## 2026-12-11 checkpoint: DMA callback setter identified; +4 slot remains a BIOS-return anomaly

- Table C2EA4+0x14 is positively initialized to 0x80042BAC by helper 0x800429E0.
- Method 0x80042BAC is a SetDMACallback-style setter: callback table at C2EF8+4*channel; nonzero callback sets DICR bit 16+channel and master bit 23; zero callback clears slot and channel enable; returns previous pointer.
- Handler 0x80042A2C dispatches completion flags for channels 0..6, acknowledges DICR and invokes callbacks. The loop bound is strictly <7.
- Wrapper 0x800421C0 calls +0x14 with fixed channel 4; wrapper 0x800421F4 forwards caller args.
- Wrapper 0x80042190 calls interface slot +4. Its 11 caller pairs use channel IDs 2, 3, 4 and callback/null values matching the DMA callback ABI, including GPU ring consumer callback 0x800331C0.
- Critical anomaly: constructor writes A(72h) stub result to +4. BIOS docs define A(72h) as void _96_remove(), non-working due SysDeqIntRP bug. Immediately before A72, V0 is 0x80042BAC from helper 0x800429E0. If A72 preserves V0, +4 duplicates +0x14; this is an inference only, not a confirmed target. No other static +4 writer found in EXE/overlays/resources.
- Direct caller also passes channel ID 7 with callback 0x8005254C (registered/removed via +0x14); hardware channel range and dispatcher cover only 0..6. Treat channel 7 as an open special/invalid index, not a real DMA channel.
- Detailed audit §7.23; hardware register reference: PSX-SPX DMA channels/DICR.

## 2026-12-11 checkpoint: DMA callback index 7 is not a hardware channel

- Asynchronous setup 0x80050F2C registers callback 0x8005254C with channel index 7 via wrapper 0x800421F4 at 0x80050F64; stop/wait path 0x80050F7C unregisters index 7 with null.
- Setter 0x80042BAC performs no range check: index7 writes slot 0x80062F14 and sets DICR bit23. Bit23 is master enable, not a per-channel enable.
- DMA interrupt handler 0x80042A2C extracts status bits 24–30 and loops index<7, reading slots0..6 only. No load of slot 7 occurs in that dispatcher. Callback table base 0x80062EF8 has only three located code users: clear, bounded handler, setter.
- Callback 0x8005254C has no other located direct call or pointer reference in the original EXE; only the registration address in 0x80050F5C–0x80050F68 was found.
- **Confirmed:** software slot 7 is registered/unregistered but not consumed by the hardware DMA dispatcher. **Open:** possible sentinel use or external/dynamic callback invocation; do not label it a real DMA channel.
- Detailed evidence: audit §7.24.

## 2026-12-11 checkpoint: asynchronous completion pump 0x8005254C decoded

- 0x8005254C is a completion pump, not a hardware DMA channel handler. It checks a separate work stack driven by global 0x80063950.
- Four callback pointers at 0x8006BD38; four 0x10-byte task contexts at 0x8006BCF8. Counter starts at -1; enqueue helper 0x800529E0 caps active slots at four and initializes their callback pointers. Step helper 0x80052A60 invokes one indexed callback with its 16-byte context and pops the index only when the callback returns nonzero.
- 0x8005254C steps one callback per invocation. When the work stack becomes empty, it sets C068+8 (0x8006BC70), copies C068+0/+4 to 0x8006BCB8/+0xBC, clears the original fields, and optionally invokes user callback 0x8006BCA8 with the two copied **values** in A0/A1 (not with pointers to the storage words).
- 0x80050F2C registers 0x8005254C at software callback index7 after calling 0x80052BB4 to set up request resources; 0x80050F7C waits for request state to clear, unregisters index7, then calls cleanup 0x80052DCC.
- Distinction: this proves the completion semantics of 0x8005254C, but not its invocation path. Hardware DICR dispatcher 0x80042A2C still loops only over channels0..6 and does not read callback slot7.
- Detailed trace: technical audit §§7.25–7.26. Open: producer/source of each four-word context, meanings of their fields/internal callbacks, and callback's actual dispatch mechanism. The setter/writer for 0x8006BCA8 is now confirmed.
## 2026-12-11 checkpoint — corrected Japanese resource-level LZSS and dialogue dump

Previous IDs481–487-as-raw and CP932-fragment-only conclusions were wrong and are superseded. The `raw` value in the outer EPICA manifest meant only that the container-level extractor had not identified this second codec. These resource payloads contain an **inner LZSS stream**; fragment scanning before that decode was invalid for the user's task.

Added `tools/epica/unpack_resource_lzss.py`. It detects resource LZSS by decoded structure, not a byte signature: dynamic header size, self-consistent header, strictly ascending segment boundaries, reasonable final decoded size, identical header/full decode, and exact consumption of the entire compressed payload. On the original Japanese EPICA.BIN, the strict detector confirms 192 resources (22,493,242 compressed bytes → 30,603,556 decoded bytes).

Added `tools/japanese/dump_lzss_dialogue.py`. It accepts only the corrected post-inner-LZSS manifest and extracts Japanese CP932 strings from decoded segment ranges. The 481–487 set yields 892 text runs:

| ID | Decoded bytes | Strings | First text |
|---:|---:|---:|---|
| 481 | 201,792 | 95 | ランディ @ 0x266 |
| 482 | 268,352 | 177 | レジーナ @ 0x338 |
| 483 | 189,432 | 41 | フォークナー @ 0x1C2 |
| 484 | 178,724 | 146 | ジュリエ @ 0x476 |
| 485 | 376,012 | 253 | ランディ @ 0x770 |
| 486 | 220,656 | 59 | フォークナー @ 0x1BE |
| 487 | 306,016 | 121 | カモーシュ @ 0x18C |

First dialogue from ID482 is now present: レジーナ / 「災難だったね。 / ジュリエ / 「私はアバロン公国軍の / ジュリエと申します。 ... ID481 begins ランディ / 「いつまでたってもけいこばかり！ ...

All 192 validated inner-LZSS resources contain Japanese text runs in the extended read-only pass; total 16,349 strings.

Windows workflow fixed: `02_UNPACK_EPICA.bat` performs outer unpack then inner-LZSS decode. `04_DUMP_ALL_TEXT.bat` revalidates the second stage, leaves existing A/B/C dumps intact, and creates `dumps_D_lzss_dialogue`. The previous incorrect fragment dumper and workflow have been removed from the repository.

Safety/round-trip: no-op packing from the fully processed workdir reported no changes and copied the original EPICA.BIN byte-for-byte; both SHA-256 values are `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.

Local regression tests: 2 resource-LZSS tests, 3 dialogue-dumper tests, and all existing A/B/C pointer-bank tests passed. A Linux/Windows GitHub Actions workflow was added.

Remaining open: decode the complete command/opcode grammar in opaque script segments. Structured nested string-bank records in all 192 inner-LZSS resources are no longer read-only: the existing LE32/LE16 builder recalculates both pointer levels before LZSS recompression.

Canonical details: `docs/JP_RESOURCE_LZSS_481_487_2026-12-11.md`; main format research: `docs/JAPANESE_TEXT_RESEARCH.md`.
## 2026-12-11 final workflow coverage — all 192 inner-LZSS resources

The final standard `tools/windows/04_DUMP_ALL_TEXT.bat` now passes `--all-resource-lzss` to `tools/japanese/dump_lzss_dialogue.py`. Its `dumps_D_lzss_dialogue` folder covers all 192 resources that passed dynamic-header/segment-boundary/exact-consumption checks, not just 481–487. The verified full pass contains 16,349 Japanese text runs; the requested 481–487 subset contains 892.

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

## 2026-12-11 checkpoint — C068+0x40 optional completion callback setter confirmed

The previous open item concerning the writer of `0x8006BCA8` is closed by the original EXE disassembly (technical audit §7.26):

- `0x80052014` reads the previous callback pointer from `0x8006BCA8` into V0 and stores incoming A0 to that slot in the JR delay slot. Its contract is therefore a getter/setter returning the previous value.
- Direct callers install `0x8003B654` at `0x8002A84C` and `0x8002ECC0` at `0x8002E0D0`. Calls at `0x8002A8F8`, `0x8002D414` and `0x8002E16C` pass zero to clear the slot.
- Wrapper `0x80050E94` clears the slot and saves the old pointer at `0x8006BCC4`; `0x80050EB8` restores it. Initialization at `0x80050EE0` clears `0x8006BCA8`.
- **Confirmed:** writer, clear path, save/restore path, and the two installed pointer values. **Open:** semantic identity/ownership of the callbacks and the actual invocation path to `0x8005254C`.

## 2026-12-11 correction — asynchronous continuation-stack enqueue helper

- Rechecked `0x800529E0` directly against the original `SLPS_014.65` (SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`).
- **Correction:** for the newly allocated stack index `i`, the helper writes the incoming callback pointer only to `0x8006BD38 + 4*i`. It does not rewrite callback pointers in older active slots.
- The helper clears all four dwords of only the new 16-byte context at `0x8006BCF8 + 0x10*i`, not merely its +0x0C word. The store at 0x80052A40 and delay-slot decrement at 0x80052A4C show the exact four-word loop.
- The former description in technical audit §7.25.1 is corrected; no font/glyph assets or game binaries were changed.
- **Progress:** overall reverse-engineering/documentation aggregate remains 75.5%; VAB/SEQ remains 70.8%. Denominators are unchanged; this is a correction to an existing callback-stack subtask, not a basis for changing the weighted aggregate.
- **Next:** classify the 11 direct enqueue call sites and trace each callback's context-field reads/writes; then continue the independent search for the actual invocation path to `0x8005254C`.

## 2026-12-11 checkpoint — Memory Card event and async-file layer

- Traced 0x80052BB4 directly: it opens eight BIOS events using B(08h), with four high-level class 0xF4000001 and four lower-level class 0xF0000011, each in callback mode 0x1000; then enables each with B(0Ch).
- Confirmed the eight event callbacks at 0x80052AE4–0x80052B80 only set their corresponding flag words 0x8007BD68–0x8007BD84. The wait/consume helpers 0x80052F74 and 0x80053040 wait on the two four-flag groups and test the opposite event-handle group.
- Confirmed B(32h) open uses mode 0x8001 in both file read and file write orchestration; this sets the documented bit-15 asynchronous Memory Card mode. Mapped the read path 0x80051AD8 → 0x80051694 and write path 0x80051D00 → 0x80051880, including B(33h), B(34h), B(35h), and B(36h).
- Classified all eleven direct enqueue sites to 0x800529E0 in audit §7.28.
- **Unresolved:** 0x8005254C is still registered through software callback index 7, while the only located DICR dispatcher loops 0–6. The eight BIOS event callbacks are not 0x8005254C and do not explain its invocation path.
- Overall aggregate remains 75.5%; VAB/SEQ remains 70.8%. This checkpoint adds detail inside the existing asynchronous Memory Card task and does not change the weighted completion denominator.
- No font/glyph files, texture atlases, or game binaries changed.
- Next: trace the public callers of 0x800519B8/0x80051BE0 and the file-list/delete/format paths; continue the bounded search for 0x8005254C's actual dispatch route.

## 2026-12-11 checkpoint — public Memory Card file operations

- Re-extracted the original `SLPS_014.65` from the supplied `Epica Stella (Japan).zip`; SHA-256 verified as `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- Decoded BIOS stubs and confirmed B(32h/33h/34h/35h/36h), B(41h/42h/43h/45h), A(ABh), and A(ACh) wrappers at the exact addresses recorded in audit §7.29.1.
- Mapped public call edges: 0x80015D64→read submitter 0x800519B8; 0x80015DB4→write submitter 0x80051BE0; 0x80015C6C→open/create probe 0x80052138; 0x80015CA8/0x80015D28→directory worker 0x80051E08; 0x80015C90→erase worker 0x800522A4; 0x80015C40→format worker 0x800523C0.
- The directory worker uses B(42h) firstfile2 and B(43h) nextfile; it copies 40-byte entries to the caller. The erase/format workers call B(45h)/B(41h). Caller-visible status semantics and directory record fields remain open.
- The Memory Card event and async-file findings in §7.27 are now cross-checked against the original executable, not only inherited documentation. The enqueue call map in §7.28 was also re-counted from raw JAL instructions: exactly eleven direct calls to 0x800529E0.
- Overall aggregate remains 75.5%; VAB/SEQ remains 70.8%. No denominator changes.
- No font/glyph assets, texture atlases, or game binaries were changed.
- **Next:** trace global 0x8007BCC8 and the directory entry callback contract; map the public return statuses; independently continue the search for the runtime invocation source of 0x8005254C.

## 2026-12-11 checkpoint — directory callback field and indirect dispatch

- Original EXE code at 0x800526A0/0x8005283C now maps global 0x8007BCC8 to a callback pointer copied from a device-table record at +0x34.
- Table base is 0x80000150, count is 0x80000154, and records are stepped by 0x50 bytes. The table-selection routine compares record names through 0x800405F0.
- A matching non-null callback field is loaded to 0x8007BCC8 at 0x80052788. If no matching callback is found in the first pass, fallback function 0x8005283C is installed in record+0x34 at 0x800527A0.
- The callback trampoline 0x8005283C copies the selected pointer back to the record at 0x800528E8 and performs the indirect call at 0x80052910 with A0/A1/A2 preserved from its caller.
- **Open:** callback target identity/ABI argument meanings and BIOS/device table initialization; completion pump 0x8005254C dispatch route remains unresolved.
- Aggregate remains 75.5%; VAB/SEQ 70.8%. No denominator changes and no font/glyph assets changed.
- **Next:** identify who populates 0x80000150/0x80000154 and the callback targets in record+0x34; then resume the separate completion-pump call-path search.

## 2026-12-11 correction — BIOS DCB Table-of-Tables interpretation

- Corrected audit §7.30: address 0x00000150 is the BIOS Table-of-Tables DCB entry, not the DCB array itself. Its first dword is the DCB-array base pointer; its second dword at 0x00000154 is total byte size, not count.
- The EXE computes the DCB record count by dividing the size by 0x50 using multiply-high by 0xCCCCCCCD and shift-right 6, then walks records with a 0x50 stride. This matches the PSX BIOS DCB layout (ten 0x50-byte records) and DCB field +0x34 = firstfile2 callback, +0x38 = nextfile callback.
- Raw original-EXE references: 0x8005270C/0x800527B4/0x8005288C read [0x150]; 0x800526FC/0x800527A4/0x8005287C read [0x154]. No EXE stores to either ToT word were found.
- This explicitly retracts the previous wording that 0x80000154 stores a record count. The callback target and its A0/A1/A2 semantic names remain open.
- Overall aggregate remains 75.5%; VAB/SEQ 70.8%. No glyph/font assets changed.
- Next: trace the BIOS/device DCB initializer/runtime target for +0x34 and return statuses; keep the 0x8005254C call-path gap separate.

## 2026-12-11 correction — DCB branch opcode re-read; matching-device trampoline

- **Supersedes the immediately preceding DCB comparator correction.** I had decoded the branch opcodes at 0x80052754 and 0x800527FC incorrectly as BNE. The original instruction words are 0x1040000A and 0x1040FFE5, both `beq v0,zero,target`. Since 0x800405F0 returns zero for equal strings, both passes select the equal DCB name, not a non-equal name.
- In the first pass, 0x80052780–0x80052788 saves the matched record's +0x34 firstfile pointer to 0x8007BCC8. The local found flag is set at 0x8005278C. The second pass finds the same equal-name record and temporarily writes wrapper 0x8005283C to its +0x34 slot at 0x800527A0, then the code calls BIOS B(42h) firstfile2.
- The trampoline 0x8005283C sets the first dword of the A0 FCB structure to 1 if it was zero. Its DCB comparison at 0x800528DC is word 0x14400003 = BNE, so it continues across non-equal names and restores the saved original +0x34 pointer at 0x800528E8 only on equality. It then invokes the saved pointer at 0x80052910 with original A0/A1/A2.
- The accurate description is a temporary firstfile hook on the matching DCB, not a fallback installed on a nonmatching record. No actual runtime DCB callback address is embedded in the EXE; the pointer is read from the BIOS-populated record.
- Earlier "first non-equal DCB" statements in the preceding status checkpoint and handoff note are explicitly retracted. The FCB+0 status field is identified; the purpose of the conditional write is inferred as a firstfile2 FCB-allocation workaround (audit §7.34).
- The independent Memory Card initialization evidence remains valid: callers 0x80012B8C and 0x80012D20 enter 0x80050EE0 with A0=1; 0x80052B84 performs InitCARD2 → StartCARD2 → _bu_init.
- Overall aggregate remains 75.5%; VAB/SEQ remains 70.8%. No denominator change and no glyph/font/atlas or game-binary changes.
- **Next:** trace the FCB first-dword contract or leave it explicitly open; continue caller-visible status/event mapping and keep the independent 0x8005254C invocation path open.

## 2026-12-11 checkpoint — Memory Card event normalization and public read/write status

- Original `SLPS_014.65` instruction trace: 0x80052F74 reduces high-level callback flags as `(f0 + 2*f1 + 4*f2 + 8*f3) >> 1`; 0x80053040 performs the same reduction for the low-level flags. Both test the opposite event-handle group and clear their own flags.
- For one raised event flag, BIOS spec 0x0004→event code 0→normalized 0; 0x8000→1→2; 0x0100→2→1; 0x2000→4→3. This is a combined interpretation of the event reducer and normalizer; it is not a direct mapping of raw spec values. Multi-flag combinations remain semantically open.
- Normalizer 0x800524F8 is confirmed: A0=0 returns 0; 1 returns 2; 2 returns 1; 4 returns 3; all other values return A0|0x8000.
- Exact seven direct JAL callers: 0x800510FC, 0x800511A8, 0x80051430, 0x80051794, 0x80051928, 0x80051EF4, 0x80052418. Read/write worker and common status branches store normalized results in C068+4.
- 0x80052028 with A0=0 waits for C068+8, copies C068+4 to A2 and C068+0 to A1, clears C068+8, returns 1. With no active/completed request it returns -1.
- Public read 0x80015D40 and write 0x80015D90 call 0x80052028 and return the C068+4 value copied to stack+0x1C. This proves status propagation at the wrapper boundary; every numeric code's high-level application naming remains open.
- External cross-check for BIOS event classes/specs: https://psx.wiki/system/bios/events/ and https://psx-spx.consoledev.net/ps1/kernelbios/event-summary/.
- Overall aggregate remains 75.5%; VAB/SEQ 70.8%. No denominator changes and no font/glyph assets changed.
- **Next:** map the other public wrapper return codes and identify the C068+0 word's application-level role; keep 0x8005254C's scheduler gap separate.

## 2026-12-11 checkpoint — Memory Card event normalization and public read/write status

- 0x80052F74 reduces high-level flags as `(f0 + 2*f1 + 4*f2 + 8*f3) >> 1`; 0x80053040 does the same for low-level flags. Both TestEvent the opposite event group and clear their own flags.
- For one raised flag: BIOS spec 0x0004→event code 0→normalized 0; 0x8000→1→2; 0x0100→2→1; 0x2000→4→3. This combines the event reducer and normalizer; it is not a direct raw-spec mapping. Simultaneous flags remain open.
- 0x800524F8: A0=0→0; 1→2; 2→1; 4→3; all other values→A0|0x8000.
- Exactly seven direct callers are listed in audit §7.32.3. Read/write/common workers store results in C068+4.
- 0x80052028 with A0=0 waits for C068+8, copies C068+4 to A2 and C068+0 to A1, clears C068+8, and returns 1. No active/completed request returns -1.
- Public read 0x80015D40 and write 0x80015D90 return the C068+4 value copied to stack+0x1C. This proves propagation at the wrapper boundary; caller-facing semantic names for every code remain open.
- BIOS event cross-check: https://psx.wiki/system/bios/events/ and https://psx-spx.consoledev.net/ps1/kernelbios/event-summary/.
- Overall aggregate remains 75.5%; VAB/SEQ 70.8%. No denominator change; no glyph/font assets changed.
- **Next:** map other public return values and determine C068+0 semantics; keep the independent 0x8005254C invocation gap open.

## 2026-12-11 checkpoint — C068+0 active-operation tag separated from result status

- Confirmed C068+0 (0x8006BC68) is the shared async-request idle/busy discriminator. Initializer 0x80050F2C sets zero; 0x80050F7C waits until it becomes zero; read/write/open/delete/format entry points reject a competing request while it is nonzero.
- A bounded direct-store scan of the original EXE finds six nonzero tags: 1 at 0x80050FEC → enqueue 0x80051028; 2 at 0x80051208 → enqueue 0x80051244; 3 at 0x80051A70 → enqueue 0x80051AD8; 4 at 0x80051C98 → enqueue 0x80051D00; 5 at 0x80051650 → enqueue 0x80051694; 6 at 0x8005183C → enqueue 0x80051880.
- Direct callers: 0x80050FC4 from 0x80015C20; 0x800511E0 from 0x80015BEC/0x8005150C/0x80051F1C/0x80052208/0x8005233C; read submitter 0x800519B8 from 0x80015D64; write submitter 0x80051BE0 from 0x80015DB4. Tags 5/6 are set by nested worker enqueue helpers 0x800515E0/0x800517D0.
- Completion pump 0x8005254C passes the saved C068+0 tag as completion callback A0 and the saved C068+4 normalized result as A1, then clears C068+0/+4 and sets C068+8.
- Therefore C068+0 is not an error/status value: it is an active asynchronous-operation/worker tag. C068+4 is the separate result status.
- Aggregate remains 75.5%; VAB/SEQ 70.8%; no denominator change and no glyph/font changes.
- **Next:** continue identifying application contracts for tags/callbacks and search separately for the actual scheduler path to 0x8005254C.

## 2026-12-11 checkpoint — FCB status and firstfile2 allocation workaround

- Rechecked the original `SLPS_014.65` (SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`) at 0x8005283C–0x80052878. It reads `*(A0+0)`; if zero, it writes 1; if nonzero, it leaves the value unchanged.
- PSX-SPX BIOS FCB schema identifies FCB+0 as `status`: 0 = free; nonzero = access mode. Read mode is value 1. This resolves the field meaning; the earlier “FCB first-dword meaning remains open” wording is superseded.
- PSX-SPX documents that BIOS B(42h) `firstfile2` selects a free search FCB but fails to mark it allocated, and retains that search FCB for later `nextfile` calls even if another operation could claim it.
- **Confirmed:** game trampoline conditionally marks the FCB status 1 before chaining the original DCB firstfile function.
- **Inferred:** this is a workaround for the documented firstfile2 FCB-allocation bug, reserving the search FCB during enumeration. The code proves the write; the programmer's intent is not stated in the binary.
- **Open:** exact BIOS-selected FCB index, active runtime DCB firstfile pointer, and whether all target BIOS revisions exhibit the documented bug.
- Overall aggregate remains 75.5%; VAB/SEQ 70.8%; denominator unchanged. No glyph/font assets, atlases, or game binaries modified.
- **Next:** map remaining caller-visible directory/status results and continue the independent search for the actual invocation source of 0x8005254C.

## 2026-12-11 checkpoint — single-entry directory existence probe

- Confirmed from original EXE 0x80015CA8: it calls worker 0x80051E08 with A0=0, path as A1, a local DIRENTRY at A2, a local result-count pointer at A3, stack arg5=0, and stack arg6=1. The count word is initialized to zero.
- After the worker returns, the wrapper replaces V0 with -1 only when exactly one result was returned. Thus -1 means “one matching file exists”; ordinary no-match success returns 0; a worker error is preserved when count is not one.
- Exactly five direct callers: 0x8002BFB8, 0x8002C47C, 0x8002CE54, 0x8002DE18, 0x8002F2E0. All compare V0 to -1 and enter their 0x80015D40 file-read path only when the sentinel is present.
- Path pointers: first three use 0x80011730; fourth 0x800118D4; fifth 0x800119E0. The associated reads request 0x180 bytes.
- General forwarder 0x80015D00 has no direct JAL callers in the original executable scan.
- Aggregate remains 75.5%; VAB/SEQ 70.8%; no denominator change. No font/glyph files, atlases, or game binaries modified.
- **Next:** identify path string semantics and trace status returns through the public delete/format/list wrappers; keep the independent 0x8005254C invocation path open.

## 2026-12-11 checkpoint — Memory Card path construction and save filename

- Rechecked original EXE 0x800525D4: it copies the six-byte NUL-terminated `bu00:` template from VA 0x80012AF0 and replaces prefix bytes +2/+3 with two hexadecimal digits from A0. Port 0 → `bu00:`; port 0x10 → `bu10:`.
- 0x800301D0 concatenates this prefix with the supplied NUL-terminated filename via two string-length calls to 0x800302D0.
- The five 0x80015CA8 existence probes documented in §7.35 pass filename pointers at 0x80011730/0x800118D4/0x800119E0. All three address locations contain the exact same NUL-terminated ASCII bytes `BISLPS-01465 SNEO`.
- A0=0 in the existence wrapper yields the actual path `bu00:BISLPS-01465 SNEO`; a found file returns -1, then the five callers read 0x180 (384) bytes with 0x80015D40.
- The string bytes are confirmed; semantic meaning of `SNEO` remains open. The general 0x80015D00 forwarding wrapper has no direct JAL callers.
- Overall aggregate remains 75.5%; VAB/SEQ 70.8%; no denominator change. No font/glyph assets or game binaries modified.
- **Next:** map delete/format result branches and any slot-2 callsites; keep the separate 0x8005254C scheduler gap open.

## 2026-12-11 checkpoint — open-or-create and format public result mapping

- 0x80015C58 calls 0x80052138 with port selector 0 (slot 1), filename, and requested block count.
- 0x80052138 first attempts BIOS B(32h) open with mode 1. Success → B(36h) close → return 6 (existing file). On failure it retries B(32h) using `(blocks << 16) | 0x0200` (create). Create success → close → return 0 (new file created).
- Two direct callers: 0x8002C820 (filename 0x80011730, blocks=2) and 0x8002F63C (filename 0x800119E0, blocks=2). Both write file contents only on return 0; nonzero enters alternate/error handling.
- Failed create path: normalized event 3 retries creation; normalized 2 increments a bounded retry counter (four attempts); zero becomes 5; other normalized values propagate; no-event/default path returns 7. User-facing meanings of 5/7 and other event codes remain open.
- Format wrapper 0x80015C38 supplies port 0 and returns worker 0x800523C0 result. Worker calls B(41h), gathers low-level event flags, and returns 0x800524F8-normalized value.
- Two direct callers 0x8002C6C4/0x8002F500 use return 0, return 1, and other values for state halfwords 0, 1, and error state 5 respectively.
- Aggregate remains 75.5%; VAB/SEQ 70.8%; no denominator change. No font/glyph assets or game binaries modified.
- **Next:** map exact UI meanings only where caller evidence exists; continue slot-2 and completion-pump scheduler searches separately.

## 2026-12-11 checkpoint — EPICA payload count and DMA callback slot-7 dispatch boundary

### 2026-12-11 correction — EPICA directory payload count and callback-7 cross-reference

- Original `EPICA.BIN` was re-read directly from the supplied source archive; size is 46,120,960 bytes and SHA-256 is `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- The directory has 768 eight-byte slots. Exactly 702 entries (IDs 0–701) have nonzero payload size. ID 702 is a zero-size EOF marker whose offset equals the file length (`0x2BFC000)); IDs 703–767 are all-zero slots. The earlier “703 populated payloads” count incorrectly included the EOF marker; no payload bytes exist at ID 702.
- Repeating the aligned-word xref census over all 702 nonempty payloads gives the documented 7 direct `JAL 0x800212D0`, 8 direct `JAL 0x8001433C`, and 11 direct `JAL 0x80014550` sites. It finds no direct `JAL` or `J` to `0x8005254C), and no literal little-endian pointer word `0x8005254C` in any of the 702 stored payloads.
- Additional code-pointer-form scan found no `LUI reg,0x8005` followed within eight instructions by `ADDIU/ORI reg,reg,0x254C` in the stored payloads. This is a bounded pattern search, not proof against arbitrary runtime arithmetic or dynamically loaded function pointers.
- Original EXE `SLPS_014.65` remains SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`. Fresh disassembly of DMA callback dispatcher `0x80042A2C` confirms:
  - DICR channel-completion flags are extracted as `(DICR >> 24) & 0x7F` at 0x80042A5C–0x80042A60.
  - Callback-table base is 0x80062EF8. The dispatch loop starts at channel 0 and checks `s0 < 7` at 0x80042A8C; branch 0x80042A90 exits the loop at channel 7. Thus only callback slots 0–6 are consumed.
  - The subsequent DICR master-flag diagnostic loop also checks `s0 < 7` at 0x80042B7C–0x80042B80 and prints only slots 0–6; it is not a fallback callback invocation.
  - Setter `0x80042BAC` computes slot `0x80062EF8 + 4*channel`. For channel 7 it writes slot `0x80062F14` and sets DICR bit 23, the master-enable bit, not a per-channel completion bit. The dispatcher has no read of slot 7.
- **Confirmed:** index 7 is not dispatched by the only located DICR callback handler. The registration of `0x8005254C` via `SetDMACallback(7, ...)` therefore does not explain its invocation.
- **Open:** a separate indirect/runtime scheduler for `0x8005254C` has still not been identified. No conclusion that the callback is dead or never called is made; the scan excludes only direct/static forms and the known DICR dispatcher.
- Overall aggregate remains 75.5%; VAB/SEQ remains 70.8%. No denominator change and no glyph/font/atlas or game-binary changes.
- **Next:** investigate the other event/interrupt registration paths and generic callback queues that might invoke the four-slot request pump independently of the DICR dispatcher. Keep the 0x8005254C call route explicitly open.

## 2026-12-11 checkpoint — completion pump has no static caller; task-step is pump-only

- Re-read the original `SLPS_014.65` (SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`) around 0x8005254C. The pump calls `0x80052AD4` at 0x80052554, steps one task via `0x80052A60` at 0x80052564, and rechecks emptiness at 0x8005256C. On completion it clears C068+0/+4, sets C068+8, and optionally calls the external completion callback via JALR at 0x800525BC.
- Full original-EXE direct-JAL scan: zero JAL callers of 0x8005254C; one JAL caller of 0x80052A60 (0x80052564); two JAL callers of 0x80052AD4 (0x80052554, 0x8005256C).
- The only standard pointer construction for 0x8005254C in the EXE is 0x80050F5C `lui a1,0x8005` plus 0x80050F68 `addiu a1,a1,0x254C`, passed at 0x80050F64 through wrapper 0x800421F4 with A0=7.
- 0x80050F7C is a wait loop on C068+0; after the tag becomes zero it unregisters slot 7 and cleans up. It does not call the pump or its step helper.
- Together with §7.38, the boot DICR handler's only callback consumer stops at slot 6. This confirms the static entry/dispatch gap; it does not prove that no external/runtime scheduler exists.
- Overall aggregate remains 75.5%; VAB/SEQ 70.8%. No denominator changes and no glyph/font/atlas or game-binary changes.
- **Next:** inspect BIOS/device async completion delivery and any event/interrupt bridge outside the DICR table for a dynamic caller; leave pump reachability open until an actual dispatch edge is proven.

## 2026-12-11 checkpoint — original W_FONT and SCSFONT raw banks extracted

- Re-opened the library's original `Epica Stella (Japan).zip`; ZIP CRC validation passed. It contains `SLPS_014.65` (346,112 bytes), `EPICA.BIN` (46,120,960 bytes), `STELLA.XA`, and `SYSTEM.CNF`.
- Source hashes: EXE `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`; EPICA `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- Used the verified EPICA 1.0.1 unpacker: 702 resource payloads extracted; 56 known LZSS entries decoded; IDs 5 and 6 were decoded with their documented size fields.
- ID5 / SCSFONT: 59,060 bytes, 7,168-entry LE16 lookup, 1,470 primary 26-byte glyph records; separate Resource-5 path expands 12×13 source glyphs to 84-byte 12×14 cache cells.
- ID6 / W_FONT: 28,660 bytes, 7,168-entry LE16 lookup, 550 primary 26-byte glyph records; Resource-1 decoder expands each to 112-byte 16×14 4bpp cache cells. Existing upload routine confirms 18 glyph rows per X-column; extracted atlas is 496×252.
- Exported original resources, headers, lookup tables, bitmap banks, pixel dumps, runtime cache cells, packed W_FONT atlas, PNG previews, lookup-index CSVs, and SHA-256 manifest to `EsVb_Font_Texture_Extract.zip`. ZIP test passed; 24 files; archive SHA-256 `f01b5f3e958d06126fca029392a4f709207ba91d5d705402f5ed8c1aed20d902`.
- **Confirmed:** EXE labels and loaders distinguish SCSFONT (resource 5) from W_FONT (resource 6); W_FONT's glyph decode, VRAM upload and OT submission path are already established in the Resource-1 audit.
- **Inferred:** W_FONT is the likely candidate for the English font observed in battle, but its five wrapper callers have not yet been mapped to named screens.
- **Open / next:** map Resource-1 W_FONT callsites `0x8006C840`, `0x8006C850`, `0x8006EC98`, `0x8006EDD8`, `0x8006F054` to parent screen/update routines; identify battle text source strings and actual lookup indices; then export a battle-only glyph subset without altering glyph IDs or original atlas order.
- Aggregate research progress remains 75.5%; VAB/SEQ 70.8%. No progress denominator change. No original EXE, EPICA, glyph, font, or atlas bytes were modified.

## 2026-12-11 correction — ASCII lookup proves SCSFONT, not W_FONT, contains English letters

- Re-read the original EXE's ASCII remap table at VA `0x8005A8C8`, file offset `0x4B0C8`. For printable ASCII `0x28–0x7E`, the index is byte minus 0x28; each pair resolves through the established CP932 pair-index arithmetic into the font lookup table.
- Cross-checked all 87 mapped printable positions against original EPICA resources 5 and 6. SCSFONT: 87/87 nonzero glyph IDs. W_FONT: 7/87 nonzero. Across Latin letters A–Z/a–z specifically, SCSFONT: 52/52 nonzero; W_FONT: 0/52 (all glyph ID 0).
- A–Z use CP932 pairs 82 60–82 79, lookup indices 220–245, SCSFONT glyph IDs 59–84. a–z use pairs 82 81–82 9A, lookup indices 252–277, SCSFONT IDs 85–110. Lowercase i: 82 89 → index 260 → SCSFONT ID93 (advance 4 at ID5 offset 0xCE68), W_FONT ID0.
- The earlier handoff inference that W_FONT was likely the English battle font is withdrawn. It is not the English Latin bank through the standard ASCII remap route.
- **Confirmed:** SCSFONT/ID5 contains the original English letters; W_FONT/ID6 does not contain mapped A–Z/a–z artwork.
- **Open:** prove which SCSFONT callsites are the battle screen by tracing the draw-record renderer's parent functions and actual HP/AP/TP and WEP/DEF/AGL/DEX/POW/BAS label references. “Contains English” does not alone prove “used in battle.”
- Full 87-character byte-pair/index/glyph comparison is exported to `ascii_font_lookup_comparison.csv`, SHA-256 `8506c728c14bf596f64b4d0e1ff9e2426f8ed2c8d51666027e2dce08d1074c85`; technical note `docs/SCSFONT_ASCII_LOOKUP_CORRECTION_2026-12-11.md`.
- No original EXE, EPICA, font or atlas data changed. Overall progress denominator not changed.

## 2026-12-11 checkpoint — battle HUD ASCII font identified in EPICA resource 7

- The distinct English 8×8-style HUD sprite font is in EPICA resource ID7, not SCSFONT/ID5 or W_FONT/ID6.
- Original resource 7 expands to 26,400 bytes (SHA-256 `f32cdcb9d0a7fe5a26557741f66faad4327255a44bfc146f2106eb4e597a2241`). The boot EXE loads ID7 at startup and calls its dual-RECT image uploader.
- ID7 uploads two rectangles: palette block (896,250,64 words,6 rows), 768 bytes at resource+0x14; texture image (896,0,64 words,200 rows), 25,600 bytes at resource+0x320.
- Resource-1 ASCII sprite initializer 0x80080F50 prepares 96 20-byte SPRT records in alternating banks, sets CLUT CBA 0x3F38 and 7×7 draw size; selected DR_TPAGE is 0xE100022E, a 4bpp page at VRAM X=896,Y=0. Both texture page and CLUT lie in ID7's upload rectangles.
- Text renderer 0x80081060 maps visible ASCII byte c to i=c-0x20; U=(i%32)*8; V=184+(i//32)*8. The first two 8-pixel rows (0x20–0x5F) exist within ID7's 200-row upload. The third row 0x60–0x7F would be V=200–207 and is outside this RECT; do not infer its source yet.
- State handler 0x8007858C (state-table entry 7) calls 0x80081060 with %2d/%2d at 0x80078E70, AP at 0x80078ED0, TP at 0x80078EE8, and HP at 0x80078F00. This directly confirms ID7's ASCII atlas is used by the battle status HUD.
- Exact extraction archive: `EsVb_Battle_ASCII_Font_Extract.zip`, 61,447 bytes, 15 files, ZIP test passed, SHA-256 `d53f6ffa05fe5c964cd275a4db665c1d49980f8d633dc83a9baa1828d60869f0`. Includes raw ID7, image RECT, CLUT RECT, font slice 0x20–0x5F, selected 32-byte palette, previews, codepoint/UV map and manifest.
- Technical details: `docs/BATTLE_HUD_ASCII_FONT_RESOURCE7_2026-12-11.md`.
- **Open / next:** identify the source of the third ASCII row 0x60–0x7F and trace other non-battle uses of this renderer; emulator capture colour/transparency test remains open. No EXE/EPICA source bytes modified.

## 2026-12-11 checkpoint — extended battle menu ASCII callsites and 27-glyph subset

- Further direct xref analysis of Resource-1 ASCII renderer 0x80081060 found a second group of string callsites: 0x8007E474 -> "NAME       AP  TP"; 0x8007E4B0 -> "ATTACK"; 0x8007E4C8 -> "RANGE"; 0x8007E4E0 -> "HIT"; 0x8007E4F8 -> "TYPE"; 0x8007F270 -> "NAME       AP  TP"; 0x8007F2AC -> "ABILITY"; 0x8007F2C4 -> "RANGE"; 0x8007F2DC -> "TYPE".
- Exact string VAs: NAME header 0x8006C350; ATTACK 0x8006C364; RANGE 0x8006C36C; HIT 0x8006C374; TYPE 0x8006C378; ABILITY 0x8006C3A8.
- Combined with state-7 HUD strings AP/TP/HP and numeric format strings, proven visible glyphs comprise space, slash, digits 0–9, uppercase A/B/C/E/G/H/I/K/L/M/N/P/R/T/Y: 27 unique characters. %2d and %3d are formatter syntax, not displayed glyphs.
- Generated exact 27-glyph subset: 864 bytes of native packed 4bpp glyphs (32 bytes each), plus exact CLUT 0x3F38, map CSV, callsite/string CSV, PNG previews and checksums.
- Expanded archive `EsVb_Battle_ASCII_Font_Extract_v3.zip`: 86,575 bytes; 33 files; ZIP test passed; SHA-256 `56bf841b1d0cbd1bcbd7f550fda09d4a5ed6f449c4a890038600e518f42e2375`.
- The exact text addresses, callsites and 27-glyph set are documented in `docs/BATTLE_HUD_ASCII_FONT_RESOURCE7_2026-12-11.md` §6.
- **Open:** the dispatcher/state identity of the second menu/list caller group, additional strings rendered there, and source of third ASCII row 0x60–0x7F. Keep the second caller's battle/action-menu interpretation labelled Inferred until its parent dispatcher is identified.
- No EXE/EPICA original data modified.

## 2026-12-11 checkpoint — LV:/ST: status panel adds S, V and colon to ID7 ASCII inventory

- New direct calls through Resource-1 renderer 0x80081060: 0x8007C230 -> string VA 0x8006C28C "LV:"; 0x8007C248 -> 0x8006C290 "ST:"; 0x8007C264 -> AP; 0x8007C280 -> TP; 0x8007C29C -> HP; 0x8007C2C0 and 0x8007C2E0 -> "%3d/100"; 0x8007C300 -> "%3d/%3d".
- The combined proven visible set now has 30 unique glyphs: SPACE, slash, colon, digits 0–9, uppercase A/B/C/E/G/H/I/K/L/M/N/P/R/S/T/V/Y. The formatter's %d markers are not visible glyphs.
- Generated and ZIP-tested `EsVb_Battle_ASCII_Font_Extract_v4.zip`: 101,318 bytes, 41 files, SHA-256 `1832821e88066b7320da37ce3fa8f871f7d44c1248635f5d9395d92697b2239d`. New `battle_status_subset` has 960 original packed 4bpp bytes, 30 glyphs, exact CLUT, UV/source map and direct string callsite CSV.
- Technical note §7 records every additional VA/callsite and keeps dispatcher identity open. No original executable or EPICA bytes altered.
- **Open / next:** identify the top-level dispatcher for the LV/ST group; trace remaining dynamic-string ASCII renderer callsites and confirm whether other font pages are loaded for lowercase or other symbols.

## 2026-12-12 checkpoint — complete direct-call inventory for Resource-1 ASCII renderer

- Re-scanned the complete decoded Resource-1 overlay (181,832 bytes; runtime base 0x8006BDB8) for aligned MIPS JAL instructions targeting renderer 0x80081060 (overlay offset 0x152A8).
- Found **52 direct callsites**, not 24. The prior 24-entry string CSV and the 30-glyph inventory are therefore a confirmed subset, not a complete list of text emitted by this renderer.
- Full address inventory and scan scope are committed in `docs/BATTLE_ASCII_RENDERER_CALLSITE_AUDIT_2026-12-12.md`.
- **Confirmed:** all 52 direct-JAL addresses in Resource 1. **Open:** per-call argument/string recovery, dynamic %s inputs, parent screen/state identification, and final translated glyph inventory.
- No game binary, resource, source glyph, or atlas data changed. Overall research percentage is unchanged; this is a new bounded renderer audit, not a denominator redefinition.
- **Next:** inspect argument setup for each callsite and trace every dynamic string source before preparing the uppercase-only Cyrillic atlas.

## 2026-12-12 checkpoint — formatted and indirect text inputs identified

- Recovered call arguments including MIPS delay slots. Two renderer calls (`0x8007A064`, `0x8007B97C`) pass literal `%s` formats with dynamic string pointers loaded from a table rooted at runtime VA `0x8009763C).
- A third indirect source at `0x8007C5E0` loads a string pointer from `[s2]` and passes it directly to the renderer.
- Newly recovered literal formats include `%1d`, `%3d`, `%2dH`, `%2d%%`, `HP`, `%3d/%3d`, and `%2d`; `NOW LOADING` is recorded but not treated as a battle label.
- Exact instruction-level evidence and unresolved boundaries are in `docs/BATTLE_ASCII_RENDERER_CALLSITE_AUDIT_2026-12-12.md`.
- **Open:** decode the runtime pointer table, the `s2` string-pointer array, and the parent screen/state for all caller groups. The final glyph list remains deferred until the actual Russian text is known.
- No EXE/EPICA/resource/glyph/atlas bytes changed. Overall research percentage unchanged.
- **Next:** trace writes/initializers and consumers of `0x8009763C`, then recover the array passed at `0x8007C5E0`.

## 2026-12-12 checkpoint — dynamic %s calls resolve to stat-label table

- Runtime Resource-1 VA `0x8009763C` (overlay offset `0x2B884`) is a six-entry pointer table, not a character-name table.
- Both dynamic `%s` renderer sites (`0x8007A064`, `0x8007B97C`) select from this table using caller stack-derived offsets.
- Confirmed table values: `BAS`, `POW`, `DEX`, `AGL`, `DEF`, `WEP`. Their exact pointer addresses and order are documented in `docs/BATTLE_ASCII_RENDERER_CALLSITE_AUDIT_2026-12-12.md`.
- **Confirmed:** six dynamic stat labels. **Open:** selected ordering per UI mode and the separate string-pointer array at `0x8007C5E0`.
- No game resources, original glyphs, or atlas pixels changed. Research percentage unchanged.
- **Next:** trace the `s2` pointer array used at `0x8007C5E0`, then identify translation labels and their exact uppercase character union.

## 2026-12-12 checkpoint — indirect AP/TP/HP array and percent output

- The indirect call loop at 0x8007C5E0 iterates exactly three pointers beginning at Resource-1 VA 0x80097738: AP, TP, HP. It advances the pointer by four bytes and stops at count 3.
- Renderer 0x80081060 explicitly turns %% into one literal percent byte; %2d%% therefore displays a percent sign. The ID7 ASCII % tile at codepoint 0x25, UV (40,184), is visibly nonblank and **must remain untouched**.
- Exact pointer values, call-loop evidence and renderer branch addresses are in docs/BATTLE_ASCII_RENDERER_CALLSITE_AUDIT_2026-12-12.md.
- **Open:** parent-state ownership of the wider caller groups, including the NOW LOADING call at 0x80079BF0; final Russian translation labels and resulting Cyrillic union remain to be established.
- No EXE/EPICA/font/atlas pixels changed. Overall research percentage unchanged.
- **Next:** map the parent function/state for 0x80079BF0 and the remaining renderer caller groups; then construct a translation-first string inventory with width constraints.

## 2026-12-12 checkpoint — uppercase Russian Resource-7 atlas draft prepared

- Completed a full direct-call audit of Resource-1 ASCII renderer 0x80081060: 52 direct JAL callsites; a scan of all 703 unpacked resources found those matching instructions only in Resource 1.
- Resolved dynamic text sources: %s selects BAS/POW/DEX/AGL/DEF/WEP from six pointers at 0x8009763C; the indirect loop at 0x8007C5E0 iterates exactly AP/TP/HP at 0x80097738. %% emits one visible percent; original % tile is preserved.
- Recovered source text strings and formats into tools/font/BATTLE_ASCII_RENDERER_CALLS.csv; proposed Russian translations into tools/font/BATTLE_RU_TRANSLATION_DRAFT.csv.
- Built a separate uppercase-only Resource-7 draft with 20 required letters: А В Г Д Е Ж З И К Л М Н О П Р С Т У Щ Я. No lowercase and no Ё are needed in the current draft. Exact one-byte IDs and UV positions are in tools/font/BATTLE_RU_GLYPH_MAP.csv.
- Custom game-text aliases use unused printable ASCII IDs; CP1251 C0–FF must not be written directly into this renderer's strings. The 20 assigned IDs were verified unused by the complete recovered text/format inventory.
- Added deterministic builder tools/font/build_battle_ru_atlas.py, which rejects any source ID7 other than the verified original SHA-256 and preserves all non-target 4bpp nibbles.
- Draft Resource-7 binary: 26,400 bytes; SHA-256 35f6e496c37218c1a7a27058e6281454acc3fb85ca5d2fd5b54c0c059ae656bf. The target footprint is 20×32=640 bytes; 423 byte values / 718 4bpp nibbles differ. All nibbles outside target cells were verified unchanged.
- Translation terms remain draft/unapproved. ST is identified as Stone and H as terrain altitude from the English manual; the proposed abbreviations (КАМ, В, ОД, ОЖ, ТП, ПОП etc.) need in-game width/appearance review. NOW LOADING uses the same renderer but is not confirmed as battle-only.
- No source EXE, original EPICA, original ID7, Resource 1, code path, or translation strings were patched. No EPICA repack or emulator test was performed.
- Technical record: docs/BATTLE_RU_UPPERCASE_ATLAS_DRAFT_2026-12-12.md. Overall research percentage unchanged; do not change unrelated aggregate/VAB-SEQ metrics.
- Next: review/approve translation wording, then patch translated Resource-1 byte strings using the custom map; preserve formats, pack Resource 1 and Resource 7, round-trip verify, and test rendered layouts in emulator.

## 2026-12-12 checkpoint — Resource-1 ASCII caller-function grouping

- Revalidated the supplied original archive and extracted original Resource 1. Original EPICA.BIN SHA-256: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`; original SLPS_014.65 SHA-256: `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- Mapped all 52 direct JAL callsites to Resource-1 ASCII renderer `0x80081060` into 11 containing functions using MIPS stack-frame prologues and saved-RA evidence. Full addresses, frame sizes and text groups are recorded in `docs/BATTLE_ASCII_RENDERER_CALLSITE_AUDIT_2026-12-12.md`.
- **Confirmed:** `NOW LOADING` at `0x80079BF0` belongs to function `0x8007915C`, which also emits the dynamic stat labels and AP/TP/HP/status values. Its literal pointer is `0x8006C138`. The string is not proven to be battle-only.
- **Confirmed:** the two dynamic `%s` stat-label calls are in different functions: `0x8007915C` and `0x8007B02C`. The LV/ST and AP/TP/HP groups, indirect AP/TP/HP loop, attack details and skill details also have separate code owners.
- **Open:** map the 11 owner functions to state-table entries and named screen/state handlers; first trace the indirect dispatch path for `0x8007915C`. Do not infer state index 8 from adjacency to `0x8007858C`.
- Working constraint for this continuation: do not alter glyphs, fonts, atlases, Resource 1/7, or translated strings. The committed uppercase-atlas draft remains an unapproved separate artifact and is not being integrated.
- Aggregate research progress remains **75.5%**; VAB/SEQ remains **70.8%**. No denominator change: this checkpoint refines the existing renderer audit only.
- No original game binary, resource payload, font, glyph, atlas, or EPICA container was changed.

## 2026-12-12 checkpoint — object selection fields are record indices

- Correctly mapped the original PS-X EXE after its 0x800-byte header: text destination `0x80010000`, text size `0x54000`; file offset = `0x800 + (VA - 0x80010000)`.
- **Confirmed:** initializer path `0x80017530` requests a `0x9B164)-byte object from allocator `0x80013418`, zero-fills it through `0x800300F0`, and writes its pointer to global `0x80066628` in the delay slot at `0x800175CC`.
- **Confirmed:** EXE input handler `0x8001AF04` obtains a structure from `0x80080F10`; its signed byte at offset 3 is written to global-object halfword `+0x178` at `0x8001B0E0` on the changed-selection path.
- **Confirmed:** the selected-entry scan around `0x8001D4B8` iterates up to 32 entries, computes entry addresses with stride `0x84), and writes the chosen index to global-object `+0x174` at `0x8001D570). It then passes that index to `0x80017C64`.
- **Confirmed:** Resource-1 function `0x8007915C` compares `+0x174) with `+0x178`; on mismatch it passes `+0x178) to `0x80017C64`. That helper scales the index by 132 bytes before reading an entry via object offset `+0x1B8).
- **Independent confirmation:** Resource-1 function `0x8007C83C` uses `+0x174) and `+0x17A) as two separate indices, each scaled by 132 bytes to address entries from object offset `+0x1A8).
- **Conclusion:** these fields are record-selection indices, not state numbers. Current vs candidate/pending is the supported interpretation; the exact record type and UI label are still open.
- **Next:** trace the source and semantics of `0x80080F10`, build the writer/reader map for `+0x174/+0x178/+0x17A), then return to the independent state/screen-dispatch route for the 11 renderer-owner functions.
- User constraint remains: do not touch glyphs, fonts, atlases, Resource 1/7, EXE, or translated strings. Research aggregate remains **75.5%**; VAB/SEQ remains **70.8%**. No denominator change.

## 2026-12-12 checkpoint — map-cell record and selected unit slot

- **Confirmed:** Resource-1 helper `0x80080F10` calculates a pointer into `object+0x469C) using `(object+0x18E) * (object+0x13BE) + (object+0x18C)`, then multiplies the linear index by 10. This is the cursor/current map-cell accessor; row/column/row-width field names remain inferred.
- **Confirmed:** EXE input handler `0x8001AF04` calls this accessor and reads signed `cell+3`. It compares that ID to `object+0x174` and writes it to pending selected-unit index `object+0x178` on change. A value of `-1` is handled as an empty cell.
- **Independent confirmation:** Resource-1 routine `0x8007BEBC` also calls the accessor and reads `cell+3`; a nonnegative value is multiplied by `0x84` to address the 32-entry unit record array, loading its pointer at offset `+0x1B8`.
- **Confirmed:** map-cell records use a 10-byte stride. Other consumers in routine `0x8007619C` read cell bytes `+0`, `+4`, and `+5`.
- **Negative result:** clearing routine `0x8001C950` starts from `object+0x46A1` (not `+0x469C`) and resets bytes `+5), `+7), `+8), `+9`; it does not set the unit-slot byte `+3). Map-neighbor routine `0x8001C688` writes metadata `+6) through `+9), not the occupant index.
- **Conclusion:** `object+0x174) is the current selected unit slot, `object+0x178) is the pending candidate from the cell under the current cursor, and `cell+3) stores that unit slot ID (negative means no selectable unit). The writer/populator of this cell byte remains open.
- **Next:** trace the population and movement update paths that write cell byte `+3`; identify other 10-byte cell fields; then resume the still-separate state/screen dispatch mapping for the 11 renderer-owner functions.
- User constraint remains: do not change glyphs, fonts, atlases, Resource 1/7, translated text, or original EXE. Aggregate research remains **75.5%**; VAB/SEQ remains **70.8%**; no denominator change.

## 2026-12-12 checkpoint — map occupancy initialization and writers

- **Runtime codec verified:** Resource 16 is passed through EXE loader `0x800148FC`, which initializes the LZSS state at `0x80015388` and processes the stream through `0x800153C8`. The existing unpack manifest marks `resources/0016.bin` as raw/unclassified, but that is an auto-classification limitation; no manifest/tool edit was made.
- Resource 16 stored size/hash: 49,357 / `79100e32c8e317c65f467fa6e1212b0bcddda70871b4a2a1691b3808e6b6b8dd`. Full decode consumed all bytes, output 57,132 / `a9deb4b595bba0b28c792d3a9b24e4d7c1b3a7cee1b15a830147973206f7dfcc`.
- **Confirmed:** stage loader `0x80017D3C` copies Resource-16 block at decoded offset `0xD438`, length `0xAF4`, to `object+0x4698`. It contains dimensions 20×14 and 280 ten-byte cells; template byte `+3` is zero in all cells.
- **Confirmed:** stage setup routine `0x80019B7C`, called from `0x80029050`, calls `0x8001A654` on both branches. `0x8001A654` clears every map-cell byte `+3` to `-1`, then loops through 32 unit records (stride 132 bytes), accepts records where byte `+0x1E < 16`, and writes the slot index at each record's `(+0x30,+0x31)` coordinates.
- This explains the template's all-zero byte-`+3` values: they are overwritten during runtime scene initialization and do not represent occupied cells.
- **Confirmed later placement writer:** `0x80094C14`, called at `0x8009353C`, accepts a unit-slot ID and a base X/Y pair, searches up to 85 candidate offsets, checks bounds and that both cell byte `+3` and byte `+0` equal `-1`, then writes the unit ID to byte `+3` and stores resolved coordinates in unit-record `+0x1D8/+0x1D9`.
- **Confirmed movement/update writer:** `0x800937A4` stores the moving unit-slot ID to the computed target cell's byte `+3`.
- The occupant byte `+3) writer is no longer open. The meaning of unit record byte `+0x1E) remains deliberately limited to its observed `<16` predicate; cell byte `+0` availability semantics also remain open.
- **Next:** trace cell byte `+0` and the caller/action routes into `0x80094C14` / `0x800937A4`; continue the separate state/screen dispatch mapping for the 11 renderer-owner functions. Do not edit codec tools or manifest until the whole Resource-16 loader family is audited.
- No font/glyph/atlas/translation or original binary/resource content changed. Aggregate research remains **75.5%**; VAB/SEQ **70.8%**, no denominator change.

## 2026-12-12 follow-up — setup caller chain and placement gate

- **Confirmed:** EXE routine `0x80029050` calls stage/setup routine `0x80019B7C`. The latter calls `0x80017530`, branches on input `+0x38), and calls occupancy reconstruction `0x8001A654` in both branches (with different adjacent setup routines).
- This proves the `0x8001A654` clear-and-repopulate pass belongs to stage/setup, not just cursor navigation or a later movement callback.
- Decoded Resource-16 map cell byte `+0` distribution across 280 cells: `FF=90`, `00=118`, `08=56`, `04=16`. Placement helper `0x80094C14` requires both cell byte `+0) and byte `+3) to equal `-1`. Byte `+0) is therefore an additional eligibility filter; its exact field meaning is not yet established.
- Next: trace writers of cell byte `+0) and action dispatch paths into the placement/movement helpers. Keep its meaning open until the producer is found.
- No binary/resource/font/glyph/atlas/translation changes. Aggregate remains 75.5%; VAB/SEQ remains 70.8%.

## 2026-12-12 checkpoint — Resource 16 complete layout identified

- **Confirmed:** decoded Resource 16 is 57,132 bytes (`0xDF2C`), SHA-256 `a9deb4b595bba0b28c792d3a9b24e4d7c1b3a7cee1b15a830147973206f7dfcc`; stored size 49,357, SHA-256 `79100e32c8e317c65f467fa6e1212b0bcddda70871b4a2a1691b3808e6b6b8dd`. Runtime load path uses EPICA LZSS decoder at `0x800148FC/0x80015388/0x800153C8`, despite offline manifest raw classification.
- **Confirmed:** resource offset `0x18` begins a standard PS1 TIM image: magic `0x10`, flags `0x09` (8bpp + embedded CLUT), CLUT block size `0x2A0C), pixel block size `0xAA0C).
- CLUT block: VRAM rectangle (448,0), 64×84 16-bit entries, 10,752 bytes at offset `0x2C). Total 5,376 color entries (21×256 by size); actual palette-to-material assignment remains open.
- Pixel block: VRAM rectangle (320,0), 128×170 16-bit words, 43,520 bytes at offset `0x2A38), i.e. 256×170 8bpp indexed pixels.
- **Confirmed:** stage loader `0x80017D3C` passes the TIM at Resource-16 offset `0x18` to `0x80013560`; parser `0x80035330` extracts two block RECTs and `0x80031348` uploads them to VRAM.
- **Confirmed:** map block starts at `0xD438), length `0xAF4), and contains dimensions 20×14 followed by 280 ten-byte cell records. This is copied to runtime object offset `+0x4698`.
- Previously established: cell `+3` is the runtime occupant ID, reset to -1 then rebuilt from unit records; cell `+0` is an independent placement-eligibility condition, semantic name still open.
- Full byte-range layout and instruction evidence are in `docs/RESOURCE16_STAGE_MAP_FORMAT_2026-12-12.md`.
- Next: identify how the 21 CLUTs are partitioned/selected by map materials and map the meanings of cell bytes `+0/+1/+2); maintain distinction between stored TIM/CLUT/image data and the runtime map-cell table.
- No source binary/resource/font/glyph/atlas/translation changed. Aggregate research remains 75.5%; VAB/SEQ 70.8%, no denominator change.

## 2026-12-12 EPICA inventory scan — expanded compression and TIM findings

- Revalidated original EPICA.BIN: 46,120,960 bytes; SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`; 702 active resource IDs.
- **New confirmed codec finding:** the outer LZSS inventory is 75 entries, not 56. Added discovery of ID16 (EOF LZSS; 49,357 → 57,132 bytes) and 18 further `u32x4@0x08` LZSS pQES/pBAV resources: 422, 424, 426, 428, 430, and 450–474 even IDs. Each strictly decodes to pQES at decoded offset 0x0C, pBAV later in the output, and consumes the entire stored input.
- The previous description of these 18 pQES entries as raw is superseded for the codec profile. The stored bytes visibly contain `pQES` at +0x0D, but that is not proof of an uncompressed resource; the strict LZSS decode restores the structured header/signatures. The exact EXE loader route for the 18 newly reclassified entries remains to be cross-referenced separately.
- The 27-resource pQES/pBAV LZSS group is the complete even-ID sequence 422–474, step 2. The old profile included only 9 entries (432–448).
- A strict dynamic-header probe continues to validate the 192 inner-LZSS resources. Total resource IDs known to contain at least one LZSS layer is now 267 (75 outer + 192 inner; disjoint groups).
- A structurally validated TIM scan found 213 standard TIM images in 213 resource IDs: 211 8bpp and 2 4bpp. Families: 7–8; 16 (TIM embedded at +0x18); odd IDs 265–355 (46); 478; 481–590 (110 inner-LZSS resources); 647–699 (53 inner-LZSS resources).
- Resources 9/10 and IDs 176–214 are not standard TIM according to the signature/size parser; 9/10 are startup image-upload inputs and 176–214 are the compressed graphics/image-set family. Do not equate absence of TIM magic with absence of graphics.
- Generic EOF-only decompression generated hundreds of false candidates and is explicitly not considered sufficient classification. Remaining 435 IDs after the known two LZSS layers remain unclassified pending loader/format review.
- Detailed record: `docs/EPICA_COMPRESSION_AUDIT_2026-12-12.md`. Next: update outer codec presets, add the TIM catalogue/export/import workflow, then decode the 39 image-set entries and startup descriptors.
- No original EPICA payload, EXE, Resource 1/7/16, font/glyph/atlas, or translation was modified.

## 2026-12-12 checkpoint — resource-wide EPICA inventory and TIM-aware packer

- **Outer LZSS:** tool v1.1.0 now contains 75 verified profiles (IDs 5/6, 7–10, 16, 176–214, even 422–474, and 476/477).
- **Inner LZSS:** 192 strict dynamic-header resources. Together 267 different resource IDs contain an LZSS layer. The remaining 435 are explicitly Open/unclassified, not declared uncompressed.
- **TIM:** 213 standard TIMs detected in 213 resource IDs (211 8bpp, 2 4bpp). Complete per-ID and per-TIM catalogues are generated as CSV/JSON in `EPICA_work/catalog/`.
- **Tools:** new importable/runnable `tools/epica/epica_texture_tool.pyz` implements `prepare`, `export`, and `import`. Export retains exact image/CLUT bytes and emits indexed PNGs/previews. Import checks resource hashes, offsets, geometry and fixed block sizes; writes to a new workdir. Existing packer recompresses changed resources and reuses untouched stored bytes.
- **Round-trip proof on original EPICA:** edited a 4bpp TIM in ID8 and embedded 8bpp TIM in ID481; after pack/unpack/inner decode, all 702 decoded resource files matched the edited workdir; only outer IDs8/481 changed. Original EPICA.BIN unchanged.
- **Windows / CI:** `02_UNPACK_EPICA.bat` now performs external + inner decode and catalogue; `08_BUILD_TEXTURE_CATALOG.bat` exports all TIM. CI installs Pillow and runs TIM/codec regression tests.
- **Open work:** custom graphics format ID176–214 and startup ID9/10; runtime material/CLUT selection; cell schema +0/+1/+2; format and compression review of remaining 435 resources.
- Full guide: `tools/epica/README_RESOURCE_CATALOG_RU.md`; journal: `docs/EPICA_RESOURCE_CATALOG.md`.
- No game payload, EXE, font, glyph, font atlas or translated string changed.

## 2026-12-12 checkpoint — custom image-set family 176–214 is structurally decoded

- **Correction to earlier summary:** the custom format in IDs176–214 is no longer wholly Open. Existing instruction-level analysis in docs/XA_SELECTOR_MANIFEST.md proves the P0/P1/P2 format and the LZW-like P2 decoder. This checkpoint carries those findings into the EPICA inventory journal; it does not claim all visual semantics are solved.
- All 39 outer-LZSS resources have root headers, P0/P1/P2 pointers and bounded substructures validated. Root image section length is 0x1220: one 16-entry 4bpp CLUT strip (32B) plus sixteen 288B 6×24 root tiles.
- Root strip is conclusively a per-resource CLUT: its uploaded 16×1 RECT exactly matches the CBA computed by the FT4 renderer. Root TPAGE TPF=0 confirms 4bpp for root tile selectors0–15.
- P0 contains 156 four-way subregions and 1,084 three-byte records. P1 has 709 group descriptors and 2,934 four-byte geometry tuples; P0-expanded traversal visits 4,510 tuples. P0 byte0 selects P1 group; byte1>>1 is helper pass count; byte2 XORs object flag O+0x49 (all observed values zero).
- P1 tuple byte3 <16 selects one of 16 root 4bpp tiles; byte3 >=16 selects P2 tile index byte3-16. 1,318 expanded tuple visits take the P2 path, and all 24 indices0–23 occur; four P2 directory slots24–27 are currently unreferenced.
- Each resource has 28 P2 compressed intervals, 1,092 total. Base decoder 0x80015604 is custom LZW-like, separate from LZSS. Every block decodes exactly to 288B and consumes the entire compressed interval (32–212B). Output corresponds to a 6×24 LoadImage rectangle.
- **Open:** P2 CBA/TPAGE/colour depth and final draw-state; do not transfer the root 4bpp assumption to P2. P0/P1 record high-level semantics and visual asset names also remain partly open.
- Total family-level graphics structures in IDs176–214: 39 CLUT strips +624 root tiles +1092 P2 tiles =1,755 records. Across the whole EPICA archive, additionally 213 standard TIMs are catalogued (1,968 graphic subresources by these categories; do not call them all unique textures).
- New detailed doc: docs/EPICA_GRAPHICS_IMAGE_SET_176_214.md. Next: implement P0/P1/P2 parser/export and the custom LZW encoder for safe same-size imports; after round-trip proof extend the catalogue. Continue audit of 435 other IDs.
- No original resource, PS-X EXE, fonts, glyphs, atlases or translated strings were modified.

## 2026-12-12 checkpoint — custom graphics 176–214 tooling completed

- Added P0/P1/P2 parser/export/import to the P2-aware EPICA graphics tool.
- Full catalog: 702 resource IDs; 75 outer LZSS; 192 inner LZSS; 213 standard TIM; 39 custom image sets; 39 CLUTs; 624 root 4bpp tiles; 1,092 P2 decoded raw blocks; 1,084 P0 records; 709 P1 groups; 2,934 P1 tuples.
- P2 remains a distinct LZW-like codec (not LZSS). All 1,092 original P2 streams re-encode byte-identically. The tool re-encodes modified 288-byte decoded blocks and rebuilds 29 relative offsets and resource size fields. P2 bpp/CBA/TPAGE remains open; no invented colour format or PNG preview.
- Full original EPICA round-trip edited one ID176 root tile, one CLUT word and one P2 decoded block. After pack/unpack/inner decode all 702 payloads matched expected workdir; only entry176 changed. Original archive untouched.
- P2-aware tool is reconstructed from tracked Base64 fragments; builder checks SHA-256, size and ZIP CRC, and restores a golden ID176 fixture. CI exercises 10 tests on Windows and Linux.
- Remaining work: trace P2 colour/CLUT/TPAGE state, map visual assets and P0/P1 semantics, parse startup custom formats9/10, and continue auditing 435 open resources. No font/glyph/atlas/translation changes.

## 2026-12-13 checkpoint — P2 FT4 bank stack writers narrowed (intermediate values only)

- **Confirmed bank-1 writer:** boot loop `0x80018668–0x80018698` calls `0x8001965C` for `O=G+0x1A8+0x84*i`. Its frame SP is `C-0x1C8`; `sw s1,0x14(sp)` saves zero over bank-1 CBA at `C-0x1B2`; `sw s3,0x1C(sp)` saves O over bank-1 TPAGE at `C-0x1AA`. Thus the intermediate contents are CBA=0 and TPAGE=high16(O) from the last visited object slot. This is callee-save stack overlap, not an explicit graphics-state assignment.
- **Confirmed bank-0 scratch overlap:** in the final Resource-477 loader call, the 0x800-byte LZSS input buffer is at loader SP+0x10. Resource 477 stored length is 0x2D8C, so the final read is 0x58C bytes; offsets 0x6DE/0x6E6 in the buffer are retained tail bytes from the preceding full chunk. These map to bank-0 CBA/TPAGE at loader SP+0x6EE/+0x6F6. Original resource-477 bytes at offsets 0x26DE/0x26E6 are E7 40 / 5A 00, yielding intermediate little-endian fields 0x40E7 / 0x005A. The decoder 0x800153C8 reads the input buffer without writing back into it.
- **Not proven:** whether bank 0 or bank 1 is selected on the state-7 P2 path, whether subsequent setup/nested reload calls overwrite either field, and what exact packet reaches submission. Do not assign P2 colour depth, TPF, CLUT, or final TPAGE from these intermediate values.
- Current focused continuation: audit stack effects of 0x80017530 follow-up calls and nested 0x80012D80 reload; determine the selector 0x8006819C at the state-7 P2 emission point.
- Progress remains 75.5% aggregate / 70.8% VAB-SEQ; no denominator change. No original EXE/EPICA bytes, tools, fonts, glyphs, atlases, or translations were modified.

## 2026-12-13 correction — current EPICA compression inventory supersedes older checkpoint totals

- The current canonical `docs/EPICA_RESOURCE_CATALOG.md` and `docs/EPICA_STARTUP_GRAPHICS_ID_9_10.md` supersede historical 75/267 totals still visible in older checkpoints: **73 external LZSS + 192 internal LZSS = 265 resource IDs** with a confirmed LZSS layer.
- IDs 9 and 10 are confirmed raw custom startup-graphics descriptors loaded through `0x8001479C`, not outer-LZSS streams.
- The remaining 435 resource IDs remain unclassified/open, not presumed raw.
- This is a documentation reconciliation only; the original resource census is not being repeated.

## 2026-12-13 checkpoint — nested conditional ID8 reload overwrites both FT4 banks with intermediate input-buffer tail bytes

- **Conditional call path confirmed:** `0x80019B7C → 0x80012D80`; if the three recorded gate predicates pass, `0x80012D80 → 0x80012BE4 → 0x80017070 → 0x80016E6C). The nested `0x80016E6C` loads ID8 through `0x800148FC` at `0x80016FB8).
- Nested ID8 loader SP is `C−0x8F8`; input buffer = `C−0x8E8). The bank CBA/TPAGE addresses map to input-buffer offsets bank0 `0x5F6/0x5FE`, bank1 `0x736/0x73E`.
- Original ID8 stored payload is offset `0x92800), size `0x32E8`: six `0x800)-byte reads, then a final `0x2E8)-byte read. The final partial read leaves the remainder of the input buffer from the preceding full chunk (resource offsets `0x2800–0x2FFF`).
- At the four aliased offsets the original ID8 bytes are `99 99`, `02 BC`, `DD 94`, `17 44`. Immediately after this load/decode the intermediate bank values are bank0 CBA/TPAGE `0x9999/0xBC02`; bank1 `0x94DD/0x4417`. Decoder `0x800153C8` reads the source pointer and writes output to separate global decode state.
- **Not final:** raw loads IDs9–12 and trailing setup after ID8, plus later preparation before state-7, have not yet been ruled out as subsequent writers. These values do not identify an intended P2 texture mode.
- Next: trace stack reach/write footprints of raw loader `0x8001479C` and the remainder of `0x80016E6C → 0x80017070 → 0x80012BE4`; then inspect later setup before the renderer.
- Overall progress remains 75.5% / VAB-SEQ 70.8%; no denominator change.

## 2026-12-13 checkpoint — raw ID9–12 payload destination does not alias FT4 packet banks

- **Confirmed:** `0x80016E6C` passes its caller-owned graphics workspace in `a1` to raw loader `0x8001479C` for IDs9, 10 and 12; ID11 receives a separate caller-provided pointer from global `0x800665A4`. Loader entry stores `a1) in `s5), sets `s2=s5), and transfers each full/partial payload chunk through `s2). Its local transfer descriptor is `sp+0x18), not the payload destination.
- IDs9/10 then pass the same workspace to `0x80013560`; its RECT descriptors are local to the parser frame (`sp+0x14`, optional `sp+0x20)) and the parser submits LoadImage work through `0x80031348`.
- **Scoped negative result:** resource payload DMA itself does not land on the four FT4 bank CBA/TPAGE aliases. Still open: nested raw-loader command/transfer helper stack side effects and the deeper LoadImage queue/callback chain. Do not mark the entire ID9–12 phase as non-writer yet.
- Next: audit exact nested stack writes in `0x8003E14C → 0x8003EF64 → 0x8003EA1C` and `0x8003E2B8 → 0x8003F950`; then inspect `0x80013560 → 0x80031348 → 0x80032F10` callback descendants for the same aliases.

## 2026-12-13 checkpoint — raw CD transfer-control helper adds no FT4-bank stack writes

- **Confirmed:** raw-loader payload transfer goes through `0x8003E2B8`, a 0x18-byte wrapper that calls leaf `0x8003F950`. The leaf has no stack frame, no further calls, and writes only through global CD-control/descriptor pointers; it has no stack-relative destination.
- In the nested ID9–12 loader, `0x8003E2B8` SP=C−0x118; bank1 aliases are C−0x1B2/C−0x1AA (0x9A/0x92 below its SP), bank0 farther below. The helper frame cannot overlap the bank fields.
- This is a scoped negative result for the CD control helper only. The command setup path `0x8003E14C → 0x8003EF64` and LoadImage callback descendants remain under review.

## 2026-12-13 checkpoint — raw-loader command service cannot copy optional status bytes back to its stack arguments

- **Confirmed:** raw-loader commands `0x0E`, `0x02`, `0x06), and `0x09` all invoke `0x8003E14C` with `a2=0). The wrapper passes that value into `0x8003EF64` as `a2/s6).
- `0x8003EF64` copies seven bytes from global `0x800784B0` only when `a2 != 0` (`0x8003F308–0x8003F320)); with the actual raw-loader arguments it skips that branch. Its internal call to `0x8003EA1C` is made with `a0=0,a1=0), not with the raw-loader's local parameter block.
- **Scope:** this excludes the optional return-copy path only. Global CD callback side effects and other command-service paths remain to be checked.

## 2026-12-13 checkpoint — raw-loader command callbacks do not receive FT4 bank pointers

- **Confirmed:** `0x8003EF64 → 0x8003EA1C` passes `a0=0,a1=0` in the raw-loader command path (call at `0x8003F024`, delay slot `0x8003F028`).
- `0x8003EA1C` conditionally calls global callback pointer `0x80061960` with `a1=0x800784B8`, and `0x8006195C` with `a1=0x800784B0`. These are global buffers, not stack or FT4-bank pointers.
- **Open:** callback implementations can still change globals or other memory; setters/registrations and targets need separate tracing. This closes only the absence of an explicit FT4-bank argument in the callbacks.

## 2026-12-13 checkpoint — global raw-loader callbacks registered from boot initialization

- **Confirmed:** boot routine `0x8001464C` calls `0x8003DC20` at `0x80014658`. The setup routine attempts `0x8003DD6C(1)` up to four times; only a return value of 1 takes the registration branch.
- Success stores `0x8006195C = 0x8004DCA4` via `0x8003DEB4` at `0x8003DC48), and `0x80061960 = 0x8004DCCC` via `0x8003DEC8` at `0x8003DC54`.
- Four failed attempts leave this registration path without installing the fixed callback targets and take the diagnostic/zero-return path.
- Callback high-level semantics remain Open. This identifies the precise source and condition for the two callback pointers previously found in `0x8003EA1C`.

## 2026-12-13 correction — raw-loader callback targets are 0x8003DCA4 / 0x8003DCCC, not 0x8004DCA4 / 0x8004DCCC

- The previous checkpoint's address arithmetic was wrong: lui a0,0x8004; addiu a0,-0x235C = 0x8003DCA4; addiu a0,-0x2334 = 0x8003DCCC. The erroneous 0x8004... values are withdrawn.
- 0x8003DCA4 and 0x8003DCCC are short wrappers that each save RA at sp+0x10, set a0=0xF0000003, use a1=0x20 or 0x40, and call BIOS trampoline 0x8003DD20 (B0:07).
- Under the nested raw-loader anchor, wrapper SP=C−0x1C8; the single RA store lands at C−0x1B8..C−0x1B5, not on bank-1 CBA/TPAGE C−0x1B2/C−0x1AA. These wrappers do not pass through the raw status byte or global buffer pointer.
- This closes these two game-code callback wrappers as bank-1 stack writers for the raw-loader path; no claim is made about BIOS implementation internals.

## 2026-12-13 checkpoint — raw-loader callback slots are cleared before the conditional ID5–12 reload

- **Confirmed order:** conditional 0x80012D80 branch calls 0x80012BE4; inside it, 0x8001464C (at 0x80012CF8) runs before 0x80017070 (at 0x80012D40), which enters 0x80016E6C and loads IDs5–12.
- 0x8001464C initially calls 0x8003DC20 to register fixed wrappers. It then calls 0x80040C90 at 0x800146CC. That routine unconditionally sets a0=0 before calling setters 0x8003DEB4 (0x80040D10) and 0x8003DEC8 (0x80040D1C), clearing global callback slots 0x8006195C and 0x80061960.
- Therefore both callback slots are NULL immediately before the 0x80017070 ID5–12 reload phase. 0x8003EA1C's indirect callback branches are guarded by nonzero slot values.
- **Open:** verify that no later setter in 0x80017070 / 0x80016E6C / nested loader descendants re-installs callbacks. This checkpoint does not assume the NULL values persist beyond the traced point.

## 2026-12-13 checkpoint — callback slots remain NULL through the statically traced ID5–12 loader path

- Full aligned direct-JAL census: setter `0x8003DEB4` has six callsites (3DC48, 408BC, 4099C, 40A24, 40C3C, 40D10); `0x8003DEC8` has thirteen (14B14, 14CE0, 14E8C, 1503C, 3DC54, 408C8, 409A8, 40A2C, 40B90, 40C48, 40D1C, 40EEC, 40FE4).
- The ID5–12 descendant graph `0x80017070 → 0x80016E6C → {0x800148FC,0x8001479C,0x80013560}` contains no direct JAL to either setter.
- The other setter sites in the 0x80014xxx family are in the distinct `0x80014AF8/0x80014B48` service family, reached from `0x80017530` at 0x80017758 and 0x80017C7C before the conditional `0x80012D80` branch, not from the nested reload after slots are cleared.
- `0x8003EA1C` remains the only identified indirect callback site in these loader helpers; its two branches load the global slots and are skipped while those slots remain zero.
- **Scope:** this establishes no direct static re-registration and no execution of the known guarded callbacks under the NULL-slot condition. Asynchronous BIOS/event writes or arbitrary computed function-pointer effects remain outside the static proof.

## 2026-12-13 checkpoint — LoadImage RECT diagnostic callback is a static EXE pointer

- Corrected effective addresses in `0x80031104`: the negative-displacement instruction forms `0x8005C276) (mode byte), not `0x8006C276). Maximum width/height are `0x8005C278/0x8005C27A).
- Error callback pointer slot is `0x8005C270), initialized in the original EXE static data (file offset `0x4CA70)) to `0x80030310). Adjacent `0x8005C26C) is the existing LoadImage dispatch structure pointer `0x8005C22C).
- Mode 1 validates positive w/h, nonnegative x/y, and x+w/y+h within the two global maxima. On failure it calls 0x80030310 with diagnostic strings/RECT values; mode2 has a separate message path.
- Runtime initialization of mode/maxima and the body of 0x80030310 must be checked before saying whether ID9/ID10 takes an error branch or can affect other memory.

## 2026-12-13 checkpoint — LoadImage mode/bounds state initialized with validation mode zero

- Boot initializer `0x80030D20) sets `S=0x8005C274), calls byte-clear helper `0x80033D04(S,0,0x80)) at 0x80030D90–0x80030D9C, zeroing `0x8005C274..0x8005C2F3`.
- It calls `0x80033420) and stores the returned display-mode/index at `0x8005C274), sets byte `0x8005C275=1), and loads maximum width/height table entries to `0x8005C278/0x8005C27A`.
- Validation mode byte `0x8005C276) remains zero after this initializer. Therefore `0x80031104) does not take its mode-1 bounds branch or mode-2 error branch immediately after this initialization.
- **Open:** later writers of `0x8005C276` and exact order relative to ID9/10 LoadImage calls; do not extend the zero-mode result beyond the initializer.

## 2026-12-13 checkpoint — startup ID9/ID10 LoadImage validator runs with mode zero

- `0x80012BE4` calls `0x80030D20` at 0x80012BF4 before the nested resource loader. That initializes mode `0x8005C276=0).
- It then calls `0x80031220` and `0x8003109C`; neither stores to mode. It calls `0x80017070), which enters `0x80016E6C).
- ID9 is loaded raw at 0x80016FD4 and parsed at 0x80016FDC; ID10 at 0x80016FF0 and 0x80016FF8. Both paths reach `0x80031104` through `0x80013560 → 0x80031348`.
- Within this path, 3109C and its static target 33570 only read/check mode; no mode write was found. The only identified writer is 30E94, with zero direct JAL callers and no static literal pointer reference in the EXE.
- Therefore mode stays zero at both startup ID9/ID10 RECT validations: mode-1 bounds and mode-2 diagnostic branches are bypassed. The independent final handler 32940 size clamp remains active.
- Scope only covers this exact startup path; future or other callers may run with a different mode.

## 2026-12-13 checkpoint — original EPICA ID7 payload and both upload dimensions revalidated

- Original archive source integrity: EPICA.BIN 46,120,960 bytes, SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- ID7 directory entry: stored offset `0x90000`, length `0x273A`, stored SHA-256 `d7a2c7829ca3f6a88ea2a270757d341fe3c7199de59ee93697995ca4bb409bdd`.
- Re-decoded all `0x273A` bytes with the tracked game LZSS decoder: output `0x6720)=26,400 bytes; full input consumed; decoded SHA-256 matches `f32cdcb9d0a7fe5a26557741f66faad4327255a44bfc146f2106eb4e597a2241`.
- RECT1 `(896,250,64,6)`, data 768 bytes; RECT2 `(896,0,64,200)`, data 25,600 bytes. The second transfer descriptor is 64 VRAM words ×200 rows; bitness is verified separately from runtime TPAGE, not inferred from byte count.
- This is an independent raw-source revalidation of the already-documented ID7 extraction, not a change to the original archive or to research denominator.

## 2026-12-13 checkpoint — ID7 runtime TPAGE confirms 4bpp and 256×200 pixels

- Resource-1 initializer `0x80080F50` (resource-1 offset 0x15198) sets `a0=s3+0xA754), `a1=0), `a2=1), calls `0x80033ED0) and sets `a3=0x2E) in the JAL delay slot.
- Original EXE helper `0x80033ED0` at file offset 0x246D0 writes packet+4 = `0xE100022E). This result depends on executing the branch delay slot `andi v0,a3,0x09FF` at 0x80033EE8 even though the branch at 0x80033EE4 is taken.
- TPAGE TPF=(0x022E>>7)&3=0 → **4bpp**; TBX=14 → VRAM X=896 words; TBY=0. This exactly matches the ID7 image upload RECT x=896,y=0,w=64 VRAM words,h=200 rows.
- 4bpp means four texels per 16-bit VRAM word: width=64×4=256 pixels; height=200; decoded image=**256×200 pixels**. Expected raw size 256×200/2=25,600 bytes, matching the original image payload exactly.
- Conclusion: ID7 is not 8bpp or 16bpp; it is a 256×200 4bpp texture. The 25,600-byte size alone was not used to assign bpp.
- No change to source assets or project progress denominator.

## 2026-12-13 correction — ID7 standard TIM dump is 128×200; runtime HUD samples the same bytes as 256×200 4bpp

- Direct original-source parse: ID7 header magic 0x10, flags 0x09 (TIM mode field=1 / 8bpp, CLUT present). Image block at +0x314 has RECT (896,0,64,200); data at +0x320, 25,600 bytes. Standard 8bpp TIM width is 64 VRAM words×2 pixels/word = **128×200**. The user's dumper size is correct.
- Independent runtime draw-mode proof remains: ASCII initializer 0x80080F50 creates DR_TPAGE 0xE100022E; TPF=0 => 4bpp. The 64 VRAM words are then sampled as 256 packed 4bpp texels per row, giving **256×200 runtime atlas interpretation**.
- Same 25,600 bytes /128-byte row stride; standard TIM interpretation is 128 8bpp pixels, runtime ASCII interpretation is 256 4bpp pixels (low/high nibbles). These must be documented separately.
- Supersedes the prior unqualified conclusion that ID7 is “256×200 4bpp and not 128×200 8bpp”. No source bytes or texture tools changed.

## 2026-12-13 checkpoint — generic TIM exporter source confirms 128×200 ID7 output

- Inspected the actual compressed source inside tools/epica/epica_texture_tool.pyz. parse_tim() maps TIM mode 1 to 8bpp and pixel_width=w_words×2; ID7 flags 0x09 -> mode1, w_words64 -> 128×200.
- render_tim_preview() mode1 treats one source byte as one indexed pixel and creates an indexed image at 128×200. Export writes image_data.bin byte-for-byte; import_indices_png requires the same 128×200 geometry and returns mode1 pixels as bytes unchanged.
- The separate build_battle_ru_atlas.py splits each byte into low/high nibbles at row stride128, generating a 256×200 runtime 4bpp interpretation to match TPAGE 0xE100022E.
- Palette distinction: generic TIM preview begins at CLUT data +0x14 and uses its first 256 words. HUD CBA 0x3F38 selects 16 words at +0x114, so the generic preview palette is not the actual battle font palette.
- Conclusion: 128×200 is the correct generic TIM/dumper representation; 256×200 is a separate runtime 4bpp HUD view. No exporter bug and no code/asset change required.

## 2026-12-13 structural correction — ID7 is a standard TIM block sequence, not a custom dual-RECT descriptor

- The earlier doc labels at ID7+4/+8 were wrong. ID7+0=0x10 TIM magic; ID7+4=0x09 standard TIM flags (mode1 / 8bpp, CLUT present); ID7+8=0x30C is the first CLUT block's total byte size, not a relative descriptor offset.
- CLUT block: starts +0x08, RECT +0x0C, image data +0x14, total0x30C, ends +0x314. Image block: starts +0x314, size0x640C, RECT +0x318, data +0x320, ends +0x6720.
- The 128×200 standard TIM export and 256×200 runtime 4bpp HUD interpretation are preserved as separate views. Phrases “dual-rectangle flag” and “relative secondary-descriptor offset” are withdrawn.

## 2026-12-13 checkpoint — ID7 generic TIM import and HUD nibble-edit paths are not interchangeable

- Generic TIM importer mode1 expects 128×200 and returns one byte per pixel unchanged. It writes 25,600 bytes but treats each byte as one 8bpp index.
- Runtime HUD TPAGE=4bpp sees each same byte as two independent pixel indices (low/high nibbles), yielding 256×200.
- Dedicated build_battle_ru_atlas.py uses offset 0x320+y*128+x//2 and modifies an individual nibble; it verifies the source SHA and preserves every non-target glyph pixel.
- **Confirmed workflow boundary:** do not edit the 128×200 TIM indices PNG and import it as a way to patch HUD glyphs. Use the nibble-aware 256×200 path only for an explicitly approved glyph edit. No edit was performed here.

## 2026-12-13 checkpoint — queued LoadImage wait path can overwrite bank-1 TPAGE via a RECT-pointer save

- **Confirmed:** ID9/ID10 LoadImage chain stack depths are parser 0x13560 SP=C−0xE8, wrapper 0x31348 SP=C−0x108, scheduler 0x32F10 SP=C−0x130, optional queue consumer 0x331C0 SP=C−0x150, final handler 0x32940 SP=C−0x180.
- On the queued route, if handler 0x32940 sees bit 0x400 clear at 0x8005C37C, it calls 0x336E0 → 0x41F10. The latter SP is C−0x1C8; its prologue store `sw s17,0x1C(sp)` at 0x80041F28 covers C−0x1AC..C−0x1A9, including bank-1 TPAGE C−0x1AA..C−0x1A9. Since s17 is the RECT pointer, the intermediate TPAGE becomes high16(RECT*). The other nearby stores do not cover bank-1 CBA C−0x1B2..C−0x1B1.
- Direct-submit path without consumer 0x331C0 is shallower: 0x41F10 SP=C−0x1A8, and its saved s17 does not overlap the bank fields.
- **Open:** the queue consumer waits for the same GPU status bit 0x400 to become set before calling the handler, which then tests it again. It is not yet demonstrated that the bit clears again between those two tests in the relevant runtime sequence. This is a conditional stack-overlap writer, not a proven final TPAGE value.
- Next: inspect the remainder of 0x336E0's timeout/error path and determine whether any reachable status transition permits the queued handler to take the overlapping 0x41F10 poll branch; then continue final packet selection/submission tracing.

## 2026-12-13 checkpoint — 0x336E0 timeout diagnostics add no further FT4-bank stack writes

- **Confirmed:** on the queued LoadImage branch, `0x800336E0` timeout calls `0x80030310` at 0x8003377C. The diagnostic frame SP is C−0x1B8; its stores at +0x10/+0x18/+0x1C do not touch bank1 CBA/TPAGE at +0x06..+0x07 and +0x0E..+0x0F.
- Formatter `0x80030350` uses its own 0x78-byte frame; its maximum local save offset is +0x74, while the bank aliases are +0x7E/+0x86 relative to that frame. Character output is appended to global buffer `0x80066770` via `0x80030AB0` and flushed through `0x80030BAC → 0x80030D10`; the caller varargs pointer is read, not written.
- Remaining timeout recovery actions affect global queue indices, I_MASK and DMA2/GP1/GPU registers; no further stack alias to the FT4 bank fields is found.
- **Result:** the timeout/error descendants do not add another CBA/TPAGE writer. The only identified overlap in this LoadImage polling chain is the conditional `sw s17,0x1C(sp)` at `0x80041F28`.
- **Open:** whether bit `0x400` can clear between the queue consumer's wait and the final handler's second test in the actual runtime path.

## 2026-12-13 major correction — Resource-1 P1/FT4 handler is dispatcher index 35, and C-relative bank alias claims are withdrawn

- **Confirmed from the original `SLPS_014.65` table bytes:** dispatcher `0x8001C480` uses table base `0x800111F4). Index 7 entry `0x80011210` contains `0x8001C674` (generic epilogue); index 35 entry `0x80011280` contains `0x8001C514`, whose JAL targets Resource-1 runtime `0x8007858C`. Index 40 and 41 map to `0x8001C620` and `0x8001C65C`.
- **Confirmed:** the known `0x80019B7C` wait-loop path sets object state 40, then transitions 40→0→41 through `0x8001C620`, `0x8001E094) and `0x8001C65C`. It does not show entry into index 35 / `0x8007858C`.
- **Correction / withdrawn:** previous documentation labelled `0x8007858C` as state/table index 7 and used `C=SP before 0x80019050` to call stack ranges at C−0x300/C−0x1C0 live FT4 banks. Both conclusions are invalid for the documented `0x80019B7C` path. The bank aliases derived from that anchor — including purported overlaps at `0x8001965C`, Resource 477/ID8 loader tails and queued LoadImage `0x80041F28` — are withdrawn as packet-bank evidence. Those raw memory writes/bytes remain observations, but their meaning as P1 packet fields is not proven.
- **Retained:** if Resource-1 handler `0x8007858C` is actually entered, its own 0x1000-byte frame has two candidate P1 banks at handler SP+0xD38 and +0xE78; each is 0x140 bytes with 0x28-byte packets. Shared selector `0x8006819C` remains 0/1. This is handler-relative structure only.
- **Next:** identify an actual caller/state producer that sets `G+0x16C=35` or otherwise enters `0x8007858C`; derive its true incoming SP, then restart the live-bank provenance analysis from that path. Do not repeat the already established P0/P1/P2 format, decoder census, or root 4bpp/CLUT trace.
- Overall documentation percentage remains 75.5%; VAB/SEQ 70.8%. This is a correction of an earlier interpretation, not a progress-denominator change. No EPICA/EXE bytes, tools, fonts, glyphs, atlases or translations were changed.

## 2026-12-13 checkpoint — state-0 handler explicitly writes state 35, providing a path to P1/FT4 handler

- **Confirmed:** dispatcher index 0 uses thunk `0x8001C4C4 → 0x8001AF04`. In `0x8001AF04`, if earlier object/state guards pass, `G+0x3AA8.bit4` is set and `G+0x3AB6.bit12` is set, the code reaches `0x8001AFC4–0x8001AFCC`, loads literal `0x23`, and stores it to `G+0x16C`.
- **Confirmed:** this state-0 handler is called by the same 42-state dispatcher used in the `0x80019B7C` wait loop. After it writes state 35, the next loop iteration passes through `0x8001E094` (nonzero state early exit) and dispatches index 35; table index 35 points via `0x8001C514` to Resource-1 `0x8007858C`.
- **Open:** full earlier guards and runtime production of bits 0x10 / 0x1000; whether the branch is reached for the actual start sequence; exact SP when the dynamic state-35 entry calls 0x7858C. Prior C-relative bank aliases remain withdrawn pending that stack trace.

## 2026-12-13 follow-up correction — C-relative P1 bank anchor reinstated for the conditional index-35 path

- **Confirmed stack path:** C is SP immediately before `0x80019050 → 0x80019B7C`. The wait-loop SP is C−0x20; dispatcher `0x8001C480` SP is C−0x38; state-0 thunk `0x8001C4C4` calls `0x8001AF04` with that dispatcher frame, and `0x8001AF04` uses an additional 0x20-byte frame (SP=C−0x58).
- When `0x8001AF04` writes state35 at `0x8001AFCC`, its frame and dispatcher frame unwind. On the next wait-loop iteration the dispatcher is again at SP=C−0x38; index35 enters thunk `0x8001C514`, which calls `0x8007858C`. The handler subtracts 0x1000, giving **handlerSP=C−0x1038**.
- Consequently, on this conditional path, bank0/bank1 bases are C−0x300/C−0x1C0; their first CBA/TPAGE positions are C−0x2F2/C−0x2EA and C−0x1B2/C−0x1AA respectively. This reinstates those C-relative geometries specifically for the newly proven index-35 route.
- **Still intermediate:** 1965C register-save overlaps, Resource477/ID8 input-tail bytes, and queued LoadImage `0x80041F28` store are valid geometric overlaps with the candidate bank fields, but do not establish final values. Shared selector `0x8006819C`, the LoadImage polling condition, order of nested reloads and P1 helper emission still need to be established.
- The previous checkpoint’s blanket withdrawal of C-relative bank geometry is superseded. The dispatcher index correction remains: state index35 (not 7) invokes `0x8007858C`.
- Next: prove the full preconditions/producer for `0x8001AF04`’s state35 branch and determine selector `0x8006819C` at the subsequent index-35 handler entry.

## 2026-12-13 checkpoint — PAD mapper refresh precedes the state-0 handler that can enter state 35

- **Confirmed loop order:** if `object+0x19E` is not complete, `0x80019B7C` calls `0x80019CE8` at `0x80019C3C`, then repeats at `0x80019BF4`. `0x80019CE8` invokes input checker `0x80012D80` at `0x80019D3C` before the next dispatcher iteration.
- In `0x80012D80`, the secondary-resource gate tests the old `0x80063AA8/0x80063AB6` values before mapper calls at `0x80012E50/0x80012E60). The first mapper call uses descriptor `0x80053558`, whose pointers target current-state `0x80063AA8` and rising-edge `0x80063AB6`.
- For type-nibble-4 digital reports, `0x80013190` writes `AA8 = ~((record[2]<<8)|record[3])` and `AB6 = new & (old ^ new)`. The subsequent state-0 dispatcher iteration therefore reads the refreshed values in `0x8001AF04`.
- **Result:** the state-35 trigger `AA8&0x0010` + `AB6&0x1000` is driven by the current/edge fields produced in the preceding PAD mapper pass. No physical button label is assigned.
- Next: establish the earlier `0x8001AF04` object guards and trace selector `0x8006819C` around the actual state-35 dispatch.

## 2026-12-13 checkpoint — 0x80017974 resets the two-bank selector to zero on return

- **Confirmed path:** `0x80017098` calls `0x80017974` at `0x80017494`, before its later state-40 write at `0x80017688`.
- `0x80017974` reads selector via `0x80034450`; if entry selector is zero it calls toggle `0x800345F0` at `0x80017A08); it always calls `0x800345F0` again at `0x80017C28`.
- Toggle helper stores `(selector < 1)` to `0x8006819C` at `0x80034678), i.e. 0→1 and 1→0. Therefore for either valid entry value 0 or 1, the two-call sequence leaves selector **0** on `0x80017974` return.
- **Open:** later `0x80012D80 → 0x80012DE0` and `0x80013B34` can toggle again when transient `0x80063ABC==1`. Its producer is the return from `0x8003109C(0)` via the delay-slot store at `0x80012DB8`; the backend method and the timing of the 13B34 consumer remain to be identified. Thus zero after 17974 is not yet a proof of selector at P1 helper entry.
- Next: trace the `0x8003109C` interface object's initialization and return contract (global slots `0x80063D6C`, `0x80063D70`, mode byte `0x80063D76`), then establish all selector toggles between setup and index-35 P1 call.

## 2026-12-13 correction — 0x80012D80 always toggles selector once; 63ABC is not DrawSync return

- **Confirmed instruction order:** `0x80012DA0` calls `0x8003109C(0)); delay-slot `0x80012DA4` stores the prior `v0` to `0x80063AC0). Then `0x80012DA8` loads argument 1; `0x80012DB0` sets `v0=1`; `jal 0x80041F10` at `0x80012DB4` has delay-slot `sh v0,0x3ABC(s16)` at `0x80012DB8), storing literal 1.
- `0x80012DD0` reads that just-written ABC=1, so branch at `0x80012DD8` reaches `0x80012DE0` and calls `0x800345F0`. `0x80012DF4` clears ABC after the subsequent `0x80012E94` call.
- `0x8003109C` dispatches through method `0x80033570` at `0x8005C22C+0x3C`; its return is not the ABC source and does not gate the toggle.
- **Result:** each normal completed 12D80 pass executes exactly one selector toggle. Prior handoff statement that ABC was populated from the 3109C return is withdrawn.
- Next: count 12D80 invocations from the initial 19BEC path to the exact state-0→35 iteration and check any 13B34 invocation/order between that toggle and the index-35 handler.

## 2026-12-13 checkpoint — complete earlier object guards before the state-35 PAD trigger identified

- **Confirmed:** `0x8001AF20–0x8001AF34` computes `O=G+0x1A8+0x84*(G+0x174)`. Signed byte `O+0x1C9` must be zero; if nonzero, `0x80082024` runs and handler exits to `0x8001B178`.
- If that byte is zero, handler calls `0x8001A214` then `0x80080F10`; their return values are not tested before the next guard. It then requires `(G+0x16E & 0x0002)==0` or exits to 1B178.
- Only after both object guards does the branch require `(G+0x3AA8 & 0x0010)!=0` and `(G+0x3AB6 & 0x1000)!=0`, leading to state35 store at 1AFCC.
- Complete current predicate: `s8(O[0x1C9])==0 && !(G[0x16E]&2) && (G[0x3AA8]&0x10) && (G[0x3AB6]&0x1000)`.
- **Open:** semantic labels/lifecycle of O+0x1C9 and global object flag +0x16E bit1, and whether their values allow the branch in the target sequence. No user-facing physical PAD button label inferred.
- Next: inspect 1A214, 80F10 and 77170/77370 only for side effects on the state/selector; then compute P1 selector parity from actual number of wait-loop refreshes.

## 2026-12-13 checkpoint — state-35 predicate forces helper 0x8001A214 to fast-return

- **Confirmed:** AF04 calls `0x8001A214` before testing PAD bits. At 1A214 entry, `0x8001A220–0x8001A230` tests `G+0x3AA8 & 0x10`; if set, it branches directly to epilogue 1A644–1A650.
- The state-35 branch later requires this same bit to be set at 1AF88. Therefore any successful state-35 transition necessarily bypasses the rest of 1A214’s body; it only performs this check and returns. 80F10 still executes afterwards.
- Next: characterize 77170/77370 effects and the wait-loop toggle parity; avoid re-auditing 1A214’s skipped body.

## 2026-12-13 checkpoint — state-35 pre/post helpers save and restore state/slot metadata, not selector directly

- **Confirmed:** `0x80077170` maps descriptor index to slot `G+0x21E8+0x84*i`; it checks slot marker `+0x2C0), saves `G+0x16C/+0x170` at slot `+0x2C4/+0x2C6), sets marker=1, temporarily sets global state=8 and selection=`descriptor[+8]`, then calls `0x800774AC(0)`. Its optional nested `774AC(1)` branch only applies when the prior global state was already 8 and a slot-specific count check passes.
- **Confirmed:** AF04 invokes `0x80077370` with `a1=0`. That function loops slot records via `0x800205E0), restores `G+0x16C/+0x170` from slot `+0x2C4/+0x2C6`, marks slot `+0x2C0=3), then exits. The later `a1==1` recursive/extra branch is not taken on AF04's call.
- **Confirmed:** `0x800774AC` walks the slot's descriptors and calls `0x80020814`; the base helper writes a calculated halfword to `*(G+0x142C+0x38)+0x14). The overlay helper writes slot `+0x21F0) as 0x80 (mode0) or 0x40 (mode1).
- Direct bodies of `77170/77370/774AC/20814` have no direct read/write of `0x8006819C). Their visible purpose on this AF04 path is temporary state/selection plus per-slot metadata.
- **Open:** indirect effects of callees `0x8001FE88`, `0x800206C0), and `0x800205E0` remain unreviewed; do not conclude the full call tree is selector-neutral yet.
- Next: inspect those three callees and their data/write targets, then resume selector parity from 0x80017974 through the actual wait-loop branch.

## 2026-12-13 checkpoint — direct callees of the state-35 overlay save/restore pair are leaf record helpers

- **Confirmed:** overlay call at `0x80077264` to base `0x8001FE88` returns at `0x8001FFB0` with no further calls; its stores are through caller-provided descriptor/object pointers and update per-record geometry/state/cursor fields.
- **Confirmed:** call at `0x80077284` to base `0x800206C0` is a leaf that stores the supplied pair at selected record offsets `+0x38/+0x3C` and returns at `0x800206D4` (delay-slot store at 206D8).
- **Confirmed:** call at `0x800773D4` to base `0x800205E0` is a leaf, returns at `0x800206B8), marks/compacts the selected per-slot descriptor-list entry, and decrements active count at `+0x10`.
- None of these three bodies has a direct selector `0x8006819C) reference or a nested call. This closes their call-tree descendants but not arbitrary pointer aliasing: pointer targets are descriptor/list data and have not been exhaustively proven disjoint from all globals.
- Next: trace wait-loop counter sources `0x80063A4C/0x80063A4E/0x80063A50) and any indirect 13B34 caller; derive actual number of 12D80 toggles before state35 entry.

## 2026-12-13 address correction — C anchor is the pre-call SP at runtime VA 0x80029050

- **Confirmed from boot disassembly:** caller function begins at runtime VA `0x80028F2C` (0x60-byte frame). Its direct JAL is runtime VA `0x80029050`, whose `.text` offset is 0x19050; that JAL targets `0x80019B7C`.
- Runtime VA `0x80019050` is an unrelated `bgez` instruction. Earlier references incorrectly used the .text offset 0x19050 as though it were a runtime VA and also labelled caller as 0x80018F2C.
- **C definition corrected:** SP immediately before runtime call `0x80029050 → 0x80019B7C`, in the 0x60-byte caller frame at 0x80028F2C.
- Relative SP arithmetic remains unchanged because the caller frame size and pre-call SP anchor are the same: wait-loop SP=C−0x20; dispatcher SP=C−0x38; dynamic state-35 handler SP=C−0x1038; candidate banks at C−0x300/C−0x1C0. This corrects VAs only, not the relative offsets.
- This supersedes older address labels 0x80018F2C/0x80019050 in this one call-chain context; other uses of those numeric addresses elsewhere must be assessed independently.

## 2026-12-13 checkpoint — state-40 countdown is initialized to 255 and ends after exactly 32 dispatches

- **Confirmed setup:** `0x80017098` path sets `a0=2,a1=8` for `0x800137B4` at `0x80017684`; delay slot `0x80017688` stores state40 (0x28) to G+0x16C.
- `0x800137B4` sets `0x80063A4E=8`, `0x80063A4C=255), and `0x80063A50=2`.
- `0x8001383C` subtracts 8 from 3A4C on each call, clamps below-zero results to zero, and because 3A50.bit1 is set returns signed 3A4C.
- State40 handler `0x8001C620` preserves state while the result is nonzero and clears G+0x16C when it reaches zero. Thus 31 dispatches leave 7; dispatch 32 clamps −1 to 0 and clears state40.
- While state40 is nonzero, `0x8001E094` branches to its epilogue immediately and cannot take its state-0→41 transitions.
- **Open:** full toggle parity still depends on the number of completed 12D80 refreshes after those dispatches and on any actual 13B18 callback invocation before the index-35 handler. No final bank choice inferred yet.

## 2026-12-13 checkpoint — shared 0x80063ABC latch creates a possible Timer-2 selector-toggle interleaving

- **Confirmed:** mainline `0x80012D80` sets `0x80063ABC=1` in the delay slot at `0x80012DB8), reads it at `0x80012DD0), conditionally toggles selector at `0x80012DE0), dispatches queue `0x80063A10` at `0x80012DF0), and clears the latch at `0x80012DF4`.
- **Confirmed:** Timer-2 callback `0x80013B18` reads the same latch at `0x80013B24`, conditionally toggles selector at `0x80013B34), and clears the latch at `0x80013B40`. It is stored at `0x80062FA0` by `0x80013B58` and invoked through registered Timer-2 wrapper `0x80047750` (every other IRQ on the documented path).
- The `0x80012D80` body contains no direct I_MASK manipulation around this interval.
- **Inferred possibility, not a confirmed event:** a Timer-2 callback during the open ABC=1 interval can consume the latch and toggle the selector; depending on whether it runs before/after the mainline ABC read, it may replace the mainline toggle or add a second one. No exact parity conclusion is drawn.
- Next: inspect interrupt-mask/scheduling effects of `0x80041F10`, `0x8003109C/0x80033570`, `0x80012E94`; prove registration timing on the exact state-35 route and whether the interval is interruptible.
- State-40 timer remains 32 dispatcher calls. The number of completed `0x80019CE8` retries is still state/latch dependent; no fixed total refresh count has been asserted.

## 2026-12-13 correction — ABC delay-slot clear precedes 0x80012E94

- **Confirmed MIPS ordering:** `0x80012DF0` is `jal 0x80012E94`; `0x80012DF4` is its delay-slot `sh zero,0x3ABC(s0)`. ABC is therefore cleared **before** queue-dispatch entry. The 63A10 callback bodies do not execute inside the transient ABC=1 interval.
- **Confirmed corresponding Timer-2 callback ordering:** `0x80013B3C` is `jal 0x80043064`; `0x80013B40` clears ABC in its delay slot, before updater entry.
- This withdraws the previous claim that ABC stays set throughout `0x80012E94`. It also means queue LoadImage waits / 32F10's I_MASK critical section are outside the 12D80 latch window.
- **Open race narrowed:** only a Timer-2 IRQ between the ABC set at `0x80012DB8` and delay-slot clear at `0x80012DF4` can consume the latch. Before the mainline read at 12DD0 it can replace the mainline toggle; after the branch has committed to toggle it can add a second toggle. IRQ enable state and Timer-2 registration at this exact interval remain to be verified.

## 2026-12-13 checkpoint — 0x800345F0 reaches a bounded GPU I_MASK critical section

- **Confirmed call path:** `0x800345F0` stores the toggled selector at `0x80034678), calls `0x80034570) and `0x80034460); both reach `0x80031700), whose call at `0x8003178C` invokes LoadImage scheduler `0x80032F10) through static dispatch structure `0x8005C22C+8).
- **Confirmed mask writes:** `0x80032F10` calls `0x800422AC(0)` at `0x80032F7C`. The helper saves prior I_MASK from `*(0x80062EAC)` and writes zero; old mask is saved at `0x8005C3A4). It restores at `0x80033024` (direct handler) or `0x80033178` (queue branch) before subsequent queue consumption.
- **Boundary:** this is a bounded critical section inside the toggle helper's graphics path, not an atomic wrapper around all of `0x800345F0`. The selector is already updated at `0x80034678); mask restoration occurs before toggle helper returns. IRQs may be serviced in the remaining unmasked intervals. Whether Timer-2 actually lands in one is still Open.

## 2026-12-13 checkpoint — queued GPU consumer adds a second bounded I_MASK critical section

- **Confirmed:** on the queued LoadImage path, `0x80032F10` restores its own prior I_MASK then calls `0x800331C0` at `0x80033180`.
- If GPU status bit `0x10000000` is clear, `0x800331C0` disables the hardware mask at `0x800331EC` through `0x800422AC(0)), saving the previous mask at `0x8005C3A8). It polls GPU status, consumes queue records, and invokes the stored callback at `0x80033310` while the mask is zero.
- It restores the prior mask at `0x80033378). If the initial status bit is already set, it returns through the early branch without masking.
- This creates another bounded masked interval within the graphics work called by `0x800345F0); it still does not make the entire selector toggle helper or ABC latch window atomic. Timer-2 service may run after consumer restore and before ABC clear; the exact runtime interleaving is Open.

## 2026-12-13 checkpoint — selector helper read/modify/write can lose a nested Timer-2 toggle

- **Confirmed:** `0x800345F0` reads selector a second time at `0x80034660`, computes `selector<1` at `0x8003466C`, and commits to `0x8006819C` in the delay slot at `0x80034678). The Timer-2 callback invokes the same helper.
- Preparatory calls `0x800318CC) and `0x80031004(1)` precede that second read; their statically resolved direct callees do not call I_MASK helper `0x800422AC) or write COP0 Status. The later nested GPU queue path that masks I_MASK begins only after the selector store.
- **Inferred reentrancy consequences:** if Timer-2 pre-empts before the second read, the mainline can read/toggle the callback's new value; if it pre-empts after that read but before the store, the mainline can overwrite the callback's store with a stale value; if it pre-empts after the store, it toggles the new value again. Thus the last case may produce two net toggles, the first can also produce two sequential toggles (returning to original), and the middle case can lose one update.
- This supersedes the earlier simplified one-/two-toggle parity description. Exact final selector is runtime-interleaving dependent unless IRQ scheduling/order is proven.
- Next: verify any indirect/platform callbacks in the pre-store helper sequence, establish Timer-2 active/IRQ-enabled state during the narrow ABC interval, then compute only the non-racy refresh-call baseline. No final parity asserted.

## 2026-12-13 checkpoint — mode-gated diagnostic callbacks in selector pre-store helpers

- **Confirmed:** `0x800318CC` reads mode byte `0x8005C276` at 0x800318EC; for mode >=2 it invokes callback `*(0x8005C270)=0x80030310` through JALR at 0x80031914, with diagnostic format pointer 0x80011F04. It later invokes method `*(0x8005C22C+0x10)=0x80032DFC` at 0x80031948.
- **Confirmed:** `0x80031004` reads the same mode at 0x8003101C; for mode >=2 it invokes the same diagnostic callback at 0x80031044 with format pointer 0x80011E04, then invokes method 0x80032DFC at 0x80031080.
- These indirect calls were omitted in the earlier “no indirect pre-store calls” shorthand; that wording is superseded. The callback pointer 0x8005C270 is the LoadImage diagnostic formatter, distinct from the runtime API table at 0x80062EA4.
- **Mode boundary:** initializer 0x80030D20 zero-clears block 0x8005C274..0x8005C2F3, including mode byte 0x8005C276. Setter 0x80030E94 writes that byte, but no direct JAL to 0x80030E94 appears in the supplied base EXE. Indirect/computed use remains Open.
- Next: trace any indirect caller/registration of 0x80030E94 and inspect diagnostic formatter 0x80030310 descendants for effects relevant to the selector's read/modify/write interval. Do not repeat the already-proven static callback address or 32DFC method target.

## 2026-12-13 checkpoint — C270 diagnostic callback does not mask IRQs or write selector

- **Confirmed:** `0x80030310` calls only formatter `0x80030350`; that formatter writes through `0x80030AB0` into global diagnostic buffer `0x80066770` and optionally flushes via `0x80030BAC → 0x80030D10` (BIOS B(35h) trampoline).
- The static callback/formatter tree has no `0x800422AC` call, no COP0 Status manipulation, no direct `0x8006819C` access, and no direct Timer-2 callback registration changes.
- **Boundary:** BIOS B(35h) internals are not disassembled here; diagnostic-path activation remains dependent on `0x8005C276 >= 2` and a possible dynamic call to `0x80030E94`. This is not a proof that the callback is active in the state-35 sequence.

## 2026-12-13 address-space correction — Resource-1 VA 0x8006C270 maps to static string bytes

- **Confirmed:** original EPICA ID1 payload begins at absolute file offset 0x25800, size 0x2C648; Resource-1 overlay base is 0x8006BDB8. Thus runtime 0x8006C270 maps to payload offset 0x4B8.
- Original payload bytes at +0x4B8 are 83 67 00 00 49 4E 44 45 58 20 45 52 52 4F 52 20 3E 20 4D 49 44 49 4E 46 4F 00; the ASCII string at +0x4BC is INDEX ERROR > MIDIINFO. It is static data, not a callback pointer in Resource 1.
- **Scope:** fixed-base overlays can replace one another. The same VA might contain something else under Resource 3 or another overlay; inspect the active overlay identity before treating 0x8006C270 as a global. Keep it distinct from base-EXE slot 0x8005C270=0x80030310.
- Next: inspect the same payload-relative address in other fixed-base overlays, especially Resource 3, then trace any actual writer/initializer the user-provided 0x8006C270 reference was pointing to.

## 2026-12-13 checkpoint — Resource 2 call path resolves the overlay-specific meaning of VA 0x8006C270

- **Confirmed:** base dispatcher 0x80015DE0 has a 13-entry table at 0x800101D4. Its handler block at 0x80015E4C loads EPICA resource ID2 through 0x80014748 and then calls Resource-2 0x8006C6D0 twice at 0x80015E60/0x80015E70, with arguments (3,1,0x55F) and (4,1,0x55F).
- 0x8006C6D0 calls 0x8006C244 at 0x8006C77C. In Resource 2, 0x8006C270 is the instruction sw s3,0x2C(sp) in the 0x38-byte initializer frame, not a global/callback address.
- 0x8006C244 allocates and stores a stream-related object pointer in global 0x80081A18, copies caller arguments to object +0/+4/+8, sets buffer/size fields, records current selector at object +0x38, then calls 0x8003DBF0 and 0x80041110 before CD command/poll loops.
- **Open:** semantic names for args and object fields; callback installation/producer downstream. Resource 1 and Resource 2 share overlay base 0x8006BDB8, so VA 0x8006C270 must always be interpreted with the active overlay identified.

## 2026-12-13 correction — Resource-2 table slot 3 is not selected by the 0x80015DE0 base dispatcher call

- **Confirmed:** handler table at 0x800101D4 has slot0=0x80015E30 and slot3=0x80015E4C.
- Dispatcher 0x80015DE0 calls 0x80013AD4 at 0x80015E04; 0x80013AD4 is a jr ra at 0x80013AD4 with delay-slot move v0,zero at 0x80013AD8. The selector returned to dispatcher is therefore zero.
- This call dispatches slot0 / Resource3, not slot3 / Resource2. The previously documented slot3 code remains present, but that code is not reached through this particular static dispatch invocation.
- **Scope:** other ID2 load/call routes remain possible; scan other boot/overlay loader sites before claiming Resource2 unreachable.

## 2026-12-13 checkpoint — Resource 2 is loaded through a second base-EXE path

- **Confirmed:** base runtime 0x80029B2C calls compressed-resource loader 0x80014748 with resource ID2 and caller-provided destination pointer from s19. Immediately after load, 0x80029B34 calls Resource-2 runtime entry 0x8006CF94.
- The return value drives a state loop: result 2 invokes 0x8002A808 and returns to the load loop; other non-1 outcomes can re-enter; result 1 exits the loop and proceeds through 0x80016144 / 0x800275A4.
- A second ID2 load occurs at 0x80029B9C and then calls Resource-2 VA 0x80077514; this target looks like a branch/dispatch table region, and its convention remains Open.
- This proves the Resource-2 overlay is reachable through a distinct route, despite slot3 being unselected by the current 0x80015DE0 / 0x80013AD4 dispatch path.
- Next: trace the outer state/event owner of 0x80029B04 and the internal dispatch/table in overlay 2 beginning at 0x8006CF94; establish whether that chain reaches 0x8006C244 / 0x80081A18.

## 2026-12-13 checkpoint — Resource-2 five-stage dispatcher contains a conditional route to the 0x8006C270 initializer

- **Confirmed:** Resource-2 function 0x8006CF94 sets s19=0 and dispatches through a five-entry handler table at payload +0x34 / runtime VA 0x8006BDEC. Entries are [0x8006D000, 0x8006D0D8, 0x8006D1B0, 0x8006D1E8, 0x8006D228].
- Handler 4 at 0x8006D228 calls Resource-2 function 0x8006C6D0 at 0x8006D234 with arguments (5,1,0x23F). 0x8006C6D0 then calls 0x8006C244 at 0x8006C77C; instruction 0x8006C270 in that initializer is its stack save.
- **Open:** whether actual stage progression reaches handler4 during the 0x80029B2C → 0x8006CF94 route. Stages0–3 transition/return conditions and the success outcome of the stage4 call remain to be established.

## 2026-12-13 checkpoint — Resource-2 setup builds a five-entry 0x28-stride record list

- **Confirmed:** 0x8006D484 allocates a 0x200A4-byte context via 0x80015FCC and stores it in global pointer 0x80066570; it also allocates two 0x168-byte blocks and stores them at context offsets +4 and +8.
- 0x8006D344 reads context+0 as a base pointer; iterates five records at context offsets +0x58, +0x80, +0xA8, +0xD0, +0xF8 (stride 0x28); each record's +4 pointer is advanced by 0x3C and passed with the record address to 0x80033DA0.
- This confirms five records and the exact loop geometry. Record semantics and their relation (if any) to the five-stage switch in 0x8006CF94 remain Open.

## 2026-12-13 checkpoint — 0x80033DA0 performs a low-24-bit field exchange in each Resource-2 list record

- **Confirmed:** helper 0x80033DA0 computes B'=(B&0xFF000000)|(A&0x00FFFFFF), stores to [a1], then A'=(A&0xFF000000)|(a1&0x00FFFFFF), stores to [a0]. It exchanges the low 24 bits of the two words, preserving each high byte; the second source is the a1 pointer value itself.
- In the Resource-2 loop, a0=*(record+4)+0x3C and a1=record. For each of five records, the low24 field at [record] is exchanged with low24 at [*(record+4)+0x3C].
- **Open:** semantic labels for the preserved high-byte flags and the exchanged low24 address/index fields; no material/texture naming is assigned.

## 2026-12-13 correction — 0x80033DA0 is a linked-list insertion, not a low-24 swap

- **Confirmed exact operation:** for A=[a0], B=[a1], store B'=(B&0xFF000000)|(A&0x00FFFFFF) to [a1], then store A'=(A&0xFF000000)|(a1&0x00FFFFFF) to [a0]. Both high bytes are preserved.
- This means the old low-24 successor from [a0] is moved into the a1 node, then [a0] is relinked to address a1. It is a link splice/insertion; the previous checkpoint's “low24 fields are exchanged” wording is withdrawn.
- In Resource-2 loop 0x8006D344, a1 is the current record; a0 is *(record+4)+0x3C. The current record is inserted at that link location. Which exact owner list this represents remains Open.
- The formulas in prior checkpoint were correct; its operation label and interpretation were not. No tag/texture/material semantics are inferred.

## 2026-12-13 correction — Resource-2 records are inserted into one shared DMA link head

- **Confirmed correction:** 0x8006D344 loads s17=[context+0] as the selected 0x168-byte block base. In its five-pass loop, lw a0,4(s17) reads the same block-level pointer every time; it does not read current record+4. The current record is a1=s17+0x58+i*0x28.
- Resource-2 0x8006D62C sets [base+4]=base+0x14 at 0x8006D678 (delay slot), so a0=[base+4]+0x3C=base+0x50. The five a1 nodes are base+0x58, +0x80, +0xA8, +0xD0, +0xF8.
- 0x80033DA0 inserts each node at the same link head: node link receives old head successor; head link is rewritten to the node address; both high tag/length bytes remain intact.
- This supersedes both previous statements that the pointer came from each record+4 and that five separate links were being edited. The five records are inserted into one shared list. Exact OT consumer/submission and rendering semantics remain Open.

## 2026-12-13 checkpoint — Resource-2 shared DMA list is submitted through backend method

- **Confirmed head setup:** 0x80035280 initializes the selected block's list head pointer: [block+0x10]=[block+4]+(4<<[block+0])-4. With [block+0]=4 and [block+4]=block+0x14, this equals block+0x50.
- **Confirmed nodes:** 0x8006D344 inserts five 0x28-byte records at block+0x58, +0x80, +0xA8, +0xD0, +0xF8 into the same head via 0x80033DA0.
- **Confirmed extra descriptor:** 0x8006D42C calls 0x80034318, which builds a 16-byte entry at 0x800780E0+16*index and inserts it into [block+0x10] via 0x80033DA0.
- **Confirmed submission path:** 0x8006D42C then calls 0x80035250(block); it loads [block+0x10] and calls 0x80031690. 0x80031690 invokes the configured backend method at [*(0x8006C26C)+0x08], passing the list head in a1 and backend context in a0.
- **Open:** backend implementation and precise GPU/DMA submission semantics. The code path now proves construction, addition of the fifth/extra node and method handoff; hardware completion behavior is not yet inferred.

## 2026-12-13 checkpoint — Resource-2 DMA list is handed to base scheduler 0x80032F10

- **Confirmed:** 0x8006D42C calls 0x80035250(block); 0x80035250 passes [block+0x10] to 0x80031690.
- 0x80031690 resolves global pointer slot 0x8005C26C (lui 0x8006 plus signed -0x3D94), obtaining structure 0x8005C22C. It reads method +0x08 = 0x80032F10 and context +0x18, then calls the method with a0=context, a1=list_head, a2=0, a3=0.
- This is distinct from ordinary LoadImage RECT calls into 0x80032F10 with a2=8/a3=image_data. Resource-2's linked list is thus passed to the same base scheduler in a separate list mode.
- **Open:** what 32F10 does with a2=0/a3=0 and the exact downstream queue/DMAC consumer/completion boundary.

## 2026-12-13 checkpoint — distinct scheduler handlers for DMA-list vs direct image RECT mode

- **Confirmed from original EXE data:** dispatch structure at 0x8005C22C has +0x08=0x80032F10, +0x18=0x80032E74, +0x20=0x80032940.
- Resource-2 chain via 0x80031690 calls scheduler 0x80032F10 with a0=0x80032E74, a1=list_head, a2=a3=0.
- Ordinary 0x80031348 LoadImage RECT path calls same scheduler with a0=0x80032940, a1=RECT*, a2=8, a3=image data.
- This proves separate callbacks inside the same scheduler: list-mode handler 0x80032E74, direct RECT handler 0x80032940. Next decode 0x80032E74 and its downstream DMA/GPU/queue effects.

## 2026-12-13 checkpoint — Resource-2 list-mode callback directly starts GPU DMA channel 2

- **Confirmed hardware pointers from original EXE data:** 0x8005C37C→0x1F801814 (GP1); 0x8005C380→0x1F8010A0 (DMA2 MADR); 0x8005C384→0x1F8010A4 (DMA2 BCR); 0x8005C388→0x1F8010A8 (DMA2 CHCR).
- **Confirmed callback writes:** 0x80032E74 writes 0x04000002 to GP1, the Resource-2 list head to MADR, zero to BCR, and 0x01000401 to CHCR.
- Therefore the chain 0x8006D344 (five packet nodes) + 0x8006D42C/0x80034318 (additional 16-byte descriptor) → [block+0x10] head → 0x80031690 → 0x80032F10 list-mode → 0x80032E74 directly starts GPU DMA channel 2 from that linked list.
- **Open:** exact bitfield/command interpretation and packet opcodes; this result alone does not determine P2 pixel depth, CBA, or TPAGE.

## 2026-12-13 checkpoint — Resource-2 packet list is confirmed PS1 GPU DMA2 linked-list mode

- **Hardware-spec cross-check:** PSX-SPX defines GP1(04h) value 2 as CPU-to-GP0 DMA request mode; CHCR 0x01000401 as RAM→GPU, linked-list sync and DMA enable; BCR is unused in linked-list mode.
- Linked-list tags are 32-bit words: high byte = additional word count, low 24 bits = next-node address/end marker.
- Resource-2 callback 0x80032E74 writes those exact launch values: GP1 0x04000002, DMA2 MADR=list_head, BCR=0, CHCR=0x01000401. The Resource-2 chain is therefore definitively a PS1 GPU DMA2 linked list.
- The scheduler 0x80032F10 and queue consumer 0x800331C0 provide readiness/wait/queue handling before the callback writes the DMA registers.
- Sources recorded in XA_SELECTOR_MANIFEST.md: PSX-SPX GPU/DMA and DMA Channels sections. This confirms transport type, not the meaning or texture depth of every GP0 packet.

## 2026-12-13 checkpoint — Resource-2 five-node list contains flat modulated opaque FT4 packets

- **Confirmed source stores:** 0x8006D62C initializes every node through 0x80033E30 with DMA tag length byte +3=0x09 and GP0 opcode byte +7=0x2C; it writes RGB 0x80/0x80/0x80 to node+4..+6.
- The GP0 command word is therefore 0x2C808080. PSX-SPX bitfield confirms flat shading, four vertices, texture mapping enabled, opaque (no semi-transparency), modulated texture colour.
- DMA tag count 9 means nine GP0 words after the tag: command + eight parameter words, matching a textured quadrilateral.
- Each of the five 0x28-stride nodes begins with this FT4 command. Next: decode eight parameters (XY/UV/CBA/TPAGE) per node and separate fields written vs inherited/zero-filled.

## 2026-12-13 checkpoint — exact 33/34 refresh count on the state-40 → state-0 → state-35 route

- **Confirmed from the original executable** (SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`): `0x80019BEC` performs one initial `0x80012D80` refresh. Each non-latched wait-loop iteration calls `0x80019CE8`, which performs exactly one more `0x80012D80` at `0x80019D3C`.
- The immediate successful path contains 32 state-40 dispatcher calls, then one successful state-0/`0x8001AF04` call that writes state 35 at `0x8001AFCC`. The post-dispatch loop still refreshes once before entering state-35 handler `0x8007858C`.
- Therefore **33 mainline refresh/toggle passes have completed at the state-35 write; 34 have completed at first state-35 handler entry**. This assumes the state-0 guard/input check succeeds at its first opportunity. Additional state-0 retries add further passes.
- The count is mainline-only. Timer-2 asynchronous toggles remain outside this count; no final selector parity is claimed.
- **Next:** prove the exact Timer-2 registration route and whether its callback can be active during the latch window. Then classify the remaining selector RMW interleavings. Do not revisit the already-complete 32-call countdown or state-35 guards.
- Overall aggregate remains **75.5%**; VAB/SEQ remains **70.8%**. Denominator unchanged; no game binary, resource, font, glyph, atlas, or translation data changed.

## 2026-12-13 correction — VBlank callback remains installed across the state-35 wait-loop

- Original PS-X EXE SHA-256: `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- `0x80019B7C → 0x80017530` sets up the wait. `0x80017530` calls `0x80016144` at `0x80017548`; that function unconditionally calls `0x800345F0` at `0x80016208`. Count this one pre-loop mainline selector-toggle call.
- `0x80017530` installs IRQ0 wrapper `0x80047704` through `0x80013C0C → 0x80047494(1)` at `0x80017648`. It ends at `0x800176A8`; it does **not** restore the handler.
- Wait-loop exit is `0x80019C4C → 0x800176AC`, reached only when the object halfword at +0x19E equals 1 (read `0x80019C2C`, compare `0x80019C34`). The separate exit function `0x800176AC` calls `0x80013F40` at `0x80017784`; that calls `0x80044854`, which restores the saved IRQ0 handler from `0x80062FA4`. Hence `0x80013B18` remains the chained VBlank/IRQ0 callback during the actual retry loop.
- The earlier claim that the callback is removed before the wait-loop is withdrawn. Setup also sets `0x80063ABE=2` via `0x80017530 → 0x80018748`; the third `0x80041F10` call polls `0x80062EE4`. On normal successful wait completion, dispatcher `0x80042918` is followed by callback `0x80013B18`, which consumes ABC before mainline resumes. The bounded timeout case remains separate.
- Existing refresh count remains **33 passes at the state-35 write / 34 passes at first state-35 handler entry**. On normal successful `0x80041F10(2)` counter waits, each refresh toggles once through callback `0x80013B18`, which clears ABC before mainline reaches `0x80012DD0`; the mainline toggle branch is skipped. Adding the pre-loop `17548 → 16144 → 16208` call gives **34 selector-helper calls at the state-35 write / 35 at handler entry**, relative to selector at setup entry. This excludes timeout/late-IRQ fallback behavior.
- The direct `0x800345F0` call at `0x80029058` is after `0x80019B7C` returns and is excluded. Calls at `0x80017A08/0x80017C28` are on the separate `1B5DC → 17098 → 17974` route; no direct call-graph evidence places them in the current `29050 → 19B7C` path.
- `0x800331C0` masks/restores I_MASK only in its bounded GPU queue consumer, after the selector store at `0x80034678`; it does not serialize the entire `0x800345F0` RMW. The vtable mapping stays: `0x80042190` → DMA setter `0x80042BAC`; `0x800421C0/0x800421F4` → software callback setter `0x80042984`.
- **Next:** bound possible VBlank landing and stale/nested selector RMW effects; do not redo state-40 countdown or `0x8001AF04` guards. Aggregate and VAB/SEQ progress unchanged at 75.5% / 70.8%; no executable or resource payload changed.

## 2026-12-13 decisive result — 0x80063ABE=2 forces a VBlank callback on each state-35 refresh

- Setup function `0x80017530` calls `0x80018748` at `0x80017660`. The latter loads literal 2 at `0x8001878C` and stores it to `0x80063ABE` at `0x80018790`. This is before `0x80019B7C` starts the wait-loop's first refresh.
- The state-35 wait cleanup is separate: after the loop sees object+`0x19E == 1`, it calls `0x800176AC`; the cleanup later clears `0x80063ABE` at `0x80017804`. No intervening base-EXE store resets this global during the retry loop.
- The third call to `0x80041F10` in `0x80012D80` receives `0x80063ABE=2`. Its argument-2 path performs two counter waits; critically, the second is `0x80042088(0x80062EE4+1,1)`, so normal completion waits for at least one new VBlank/IRQ0 dispatch before the function returns; the helper also has a bounded 0x8000-iteration timeout.
- IRQ0 dispatcher `0x80042918` increments `0x80062EE4` at `0x80042944). The installed wrapper `0x80047704` calls that previous dispatcher first and then `0x80013B18`. Because the CPU remains in the interrupt handler until the wrapper returns, the waiting `0x80042088` loop cannot resume before `0x80013B18` runs.
- The callback therefore observes `0x80063ABC=1`, calls `0x800345F0`, and clears the latch at `0x80013B40). Mainline resumes and sees zero at `0x80012DD0`; it skips `0x80012DE0`.
- **Conclusion on the normal successful-wait path:** one VBlank-callback selector toggle is performed by every `0x80012D80` refresh. The callback clears ABC before mainline resumes, so mainline `0x80012DE0` is skipped. The timeout fallback is not covered by this serialization proof; if it occurs, the mainline test and any late IRQ need separate timing analysis.
- Refresh count remains 33 at state-35 write / 34 at first handler entry. Including pre-loop `0x80017548 → 0x80016144 → 0x80016208`, total selector-helper calls are 34 / 35 respectively on the normal successful-wait path, relative to the selector state at entry to setup. The helper call at `0x80029058` is post-loop and excluded.
- This closes the earlier Timer-2/IRQ6 race hypothesis for the state-35 route. Timer-2 APIs may be used elsewhere; here the callback is VBlank/IRQ0.
- Aggregate remains 75.5%; VAB/SEQ 70.8%. No executable or resource data changed; documentation only.

## Final 2026-12-13 qualification — IRQ0 mask and bounded wait

- 0x8004256C disables I_MASK while changing the IRQ handler, sets bit0 for a non-null handler, then restores the updated mask at 0x8004268C. The state-35 setup registers 0x80047704 at IRQ0, so registration enables IRQ0.
- Direct callers of I_MASK helper 0x800422AC are 0x80032F7C, 0x80033024, 0x80033178, 0x800331EC, 0x80033378, 0x80033430, 0x80033544, 0x80033784, 0x80033800. None belongs to the pre-wait chain 0x80012D80 → 0x80041F10 → 0x80042088; queue 0x80063A10 is dispatched only after the wait.
- A full-image MTC0-to-Status scan found only 0x80038F00, which sets COP2 enable; no explicit Status write clearing global CPU interrupt enable was found in the wait path.
- Thus successful VBlank counter completion is supported by static setup and mask evidence. It is not unbounded: 0x80042088 has an 0x8000-iteration timeout. The 34/35 relative helper-call count applies to normal successful waits; timeout/late-IRQ fallback remains open.

## 2026-12-13 font-build correction — ASCII-space advance remains CSV-controlled

- **Confirmed:** the failed build supplied ASCII space as lookup 658 → GID 437 with `advance_px=3`. In `tools/font/apply_ru_font.py`, `patch_marker_slots()` incorrectly compared the full tuple against `(658, 437, 2)`, despite `load_marker_slots()` accepting the configured advance as a valid unsigned-byte value and the write path storing `row["advance_px"]`.
- **Root cause:** the marker-stage validation contradicted the CSV-driven metric design and rejected a valid configured value before the ID5 overlay was written.
- **Correction:** validate only the invariant lookup/GID pair (658 → 437); preserve the advance from the supplied metrics CSV. The tracked default metrics row is set to 3 px. Regression test updated to assert the 3 px configuration.
- **Scope:** font patcher, its regression test and documentation only. No BMP pixels, glyph artwork, EPICA resources, EXE, text dumps or translation data changed.
- **Validation:** pending the proportional-font GitHub Actions workflow.

## 2026-12-13 correction — regression tests and build output no longer pin user-edited character widths

- **Confirmed:** on the current baseline after `c569a5d`, `tools/font/tests/test_apply_ru_font.py` still asserted fixed values for the editable `RU_CP932_88_metrics.csv` rows: ASCII space = 3, ASCII hyphen = 3, and em dash = 6. A user changing those cells would fail the regression suite despite the patcher accepting and writing the values.
- **Confirmed:** `tools/font/apply_ru_font.py` also printed the hyphen and em-dash widths as literal 3 and 6, so build output could report stale values after a user adjustment.
- **Correction:** route tests now validate only CP932 lookup/GID routing. A new regression test writes non-default values into all 22 marker rows of a temporary metrics CSV, loads that CSV, and verifies that every value is copied unchanged to the ID5 width table. The standard punctuation test likewise uses non-default configured widths rather than requiring 4 px.
- **Correction:** build output now prints the live ASCII-space, hyphen, and em-dash values read from the supplied metrics CSV. Documentation describes repository values as starting settings, not constraints.
- **Scope:** `apply_ru_font.py`, its regression test, and font instructions/status notes only. The user's `RU_CP932_88_metrics.csv`, glyph map, punctuation map, BMP pixels, EPICA resources, EXE, and translation files are not changed.
- **Structural mapping remains separate:** the CP932 lookup-to-GID routes are still validated; these determine which glyph a character selects and do not prescribe its editable width.
- **Next:** verify the new proportional-font test workflow on the resulting commit and confirm `main` points to it.

## 2026-12-13 checkpoint — battle-map ID5 advance bias normalized in the EXE patcher

- **Confirmed:** Resource-1 text objects use the shared ID5 descriptor at `global+0x142C` (`0x800927FC` forms the pointer; `0x80092818` stores it in the text object; `0x80020200` reads it from `object+4`).
- **Confirmed:** EXE helper `0x8001942C` initializes that descriptor. `$a2=1` is loaded at `0x80019474` and used by `0x800194A0` to enable the generated shadow. The original instruction at `0x800194B0` stored `$zero` into descriptor `+0x2A`; the renderer adds this field to every glyph advance.
- **Fix:** patch only file offset `0x9CB0` / VA `0x800194B0` from `A480002A` to `A486002A` (`sh $a2,0x2A($a0)`). This gives the Resource-1 battle-map text path the same one-pixel post-glyph offset as ordinary dialogue; it does not change glyph width or CSV metrics.
- Added strict checks for the `$a2=1` load and shadow-flag store, plus tests asserting the exact five changed byte positions across three EXE patch ranges.
- Scope: `tools/font/apply_ru_font.py`, `tools/font/patch_ru_exe.py`, tests, and technical documentation. No BMP, metrics, EPICA payload, glyph art, text bank or translation changed.
- **Validation:** regression workflow is triggered by this commit; emulator/in-game visual comparison remains outstanding.

## 2026-12-13 checkpoint — punctuation-test fixture correction

- **Confirmed on main:** `3b71843f7fac69f1634de252930627b31d0485dc` changes one test line in `tools/font/tests/test_apply_ru_font.py`, replacing the undefined local fixture source `punctuation_rows` with `self.punctuation_rows`.
- This corrects test setup only. It makes no production-code or game-data change and does not constrain or rewrite any configured glyph advance.
- **Validation state:** CI for this main commit is not yet verified in this checkpoint. The user-reported Linux failure `49135557585` is still to be compared with the current run's failure logs.
- Existing documented aggregate progress remains 75.5% and VAB/SEQ 70.8%; no denominator or completion claim is changed by a test-fixture correction.
- **Next:** inspect current workflow run/job logs, resolve any reproducible test failure, then continue the battle-map vs ordinary-dialogue rendering-path analysis.

## 2026-12-13 validation — Linux test failure explained and resolved

- Run `49135557585` used commit `15b7ef347b5a3ebb24144d47ce6c5e33f88a05e9`. Linux failed only because the punctuation test read its own not-yet-initialized local variable (`UnboundLocalError`, test line 279); Windows BAT passed.
- Commit `3b71843f7fac69f1634de252930627b31d0485dc` corrected the test fixture to clone `self.punctuation_rows`.
- Follow-up run `49136140203` passed: Linux 14 font tests + 6 Japanese compatibility tests; Windows BAT passed.
- Build-kit run `49136140206` passed both package and Windows smoke jobs, including validations/tests, kit assembly and artifact upload.
- This confirms CI test and kit packaging, not runtime visual equivalence. Emulator/in-game comparison of normal dialogue vs battle-map text remains open. No user-editable BMP or metrics CSV was touched for this correction.
- Next: inspect the uploaded kit artifact metadata and continue with the renderer-path source comparison. Aggregate completion remains 75.5%; VAB/SEQ 70.8%.

## 2026-12-13 renderer-path separation — ID5 versus ID7

- Resource-1 ID7 ASCII renderer `0x80081060` uses Resource 7, 8×8 UV cells, 7×7 sprite packets and a fixed six-pixel pen step (space advances six without emitting a sprite; visible glyphs advance six).
- The EXE patch at `0x800194B0` modifies the separate Resource-1/ID5 text-object descriptor field `+0x2A`; it does not alter `0x80081060` or its fixed step. Thus the ID5 one-pixel correction is path-local, not a global battle/HUD spacing fix.
- The dedicated ID7 atlas builder updates only selected nibbles in approved 8×8 tiles, preserving neighboring nibbles and all other source pixels.
- **Open:** identify the actual rendering path and pen increment for combat-message block/resource `0120`; do not assume ID5/ID7 based on appearance. Continue analysis-only until that path is proved.
- No game/source/font/texture/translation bytes changed. Aggregate 75.5%; VAB/SEQ 70.8% unchanged.

## 2026-12-13 confirmed fact — Resource 120 first CP932 message location

- Original EPICA source re-extracted and SHA-256 verified: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e` (46,120,960 bytes).
- Resource 120 directory entry: offset `0x4B9000`, stored size `0x586`, exact payload SHA-256 `e9e2b0105e6580b24b5a543668489c0b814ba86c484cff42880757642dfcaae0`.
- First observed CP932 text begins at payload +`0x1B1` / file `0x4B91B1`. Its 44 bytes decode to `この村に想機は\r\n　この２機しか無いようです。`; NUL terminator at payload +`0x1DD`.
- **Open:** preamble structure, event/control bytes after strings, all message boundaries, consumer, renderer and pen-advance source. Do not equate this fact with proof of rendering path.
- Detailed bytes and evidence boundary: `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`.
- No game, text, font, atlas or translation data changed; aggregate remains 75.5%, VAB/SEQ 70.8%.

## 2026-12-13 — Resource 120 event-bank layout confirmed

- Header `00 04 00 E6`: marker `0x0004), BE16 table base `0x00E6`; table-size word `0x0080), 64 BE16 relative pointers. Record data begins at `+0x166`.
- Original ID120 parsed as 20 editable, 42 empty, 2 locked blocks; a no-op rebuild is byte-identical across the entire 1,414-byte payload.
- Corrected earlier wording: `+0x1B1` is inside block 2, after the speaker `帝国兵２\\r\\n「`, not the first message start. See `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md` for exact ranges and bytes.
- Three-byte prefixes remain opaque. The parser does not identify their runtime meanings or the renderer/advance path. Next: find runtime consumer of event records and exact X-advance operation.
- No game resources, EXE, translation text, BMP or metrics CSV changed. Aggregate 75.5%; VAB/SEQ 70.8% unchanged.

## 2026-12-13 confirmed parser path (ID120 linkage not yet proven)

- Original EXE contains generic CP932 parser `0x8001F1CC`; it processes two-byte CP932 via `0x8001EDF4` at `0x8001F294), single-byte mappings via the same helper at `0x8001F300), and treats ASCII space / LF separately.
- Direct parser callers: `0x800200EC` and `0x8002048C`.
- **Open:** no proved source-pointer path from Resource120 event blocks to either caller; no ordinary-glyph X advance identified yet. Do not assume the path from text content alone.
- Full evidence: `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`. No game or user font assets changed; aggregate remains 75.5%, VAB/SEQ 70.8%.

## 2026-12-13 CP932 wrap-guard finding

- `0x8001FE3C` is a line-wrap guard: compares current X + 12 against `context+0x26`; on overflow sets X=`context+0x24` and Y += `context+0x28`.
- Called from ASCII-space branch; that branch adds 10 to X before the guard. Do not treat +12 as glyph width/advance.
- Still open: normal-glyph advance after `0x8001EDF4`, and runtime link from Resource120 to parser callers. See `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`.

## 2026-12-13 confirmed ID5 glyph advance operation

- Original EXE routine `0x8001EDF4`: metric lookup reads `byte[*(font_descriptor+8)+lookup]`; original lower threshold is 280 at `0x8001F02C), patch raises it to 752; pen update `0x8001F078–0x8001F08C` adds descriptor bias `context+0x2A` then stores `X += metric + bias` at context `+0x18`.
- Independent wrap check uses X+12 and boundary `context+0x26`; it is not advance.
- **Open:** Resource120-to-ID5 parser dataflow is still not established. See `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`. No source/game/font files changed. Progress percentages unchanged.

## 2026-12-13 runtime selection table → raw loader link

- Confirmed 56-row table at `0x80057DAC), stride `0x1C`; every row's u16 at +0x0A equals 120+index (120–175).
- `0x80017D3C` calculates selected row from `*( *(state+0x1380) )`; `0x80017EF8–0x80017F00` calls raw loader `0x8001479C` with that row's ID and destination `state+0x963B4`.
- Selected index 0 => raw-load ID120. This is a confirmed static code/data mapping; the actual combat scene selection and consumer remain open.
- Next: trace writers/readers of selector at state+0x1380 and loaded buffer at state+0x963B4. No binary/font/translation assets changed.

## 2026-12-13 runtime event-bank consumer found

- Base EXE raw-loads selected resource to `state+0x963B4`; row index 0 is ID120.
- Resource-1 `0x8009430C` reads that same buffer, parses its BE16 header table base and selected BE16 block offset, then reads block prefix bytes +0/+1/+2 (the first is passed to `0x800775CC`).
- This proves the Resource-120 event-bank is consumed at runtime by Resource-1 overlay code. It does not yet prove the text at +3 reaches `0x8001F1CC) or any particular renderer.
- Next: disassemble `0x800205A8`, `0x800775CC), and direct callers of `0x8009430C`. No source/game/font files changed.

## 2026-12-13 end-to-end Resource120 → CP932 renderer confirmed

- Corrected boundary: resolver function entry is 0x800942F8; 0x8009430C is an instruction within it.
- Resource-1 command interpreter entries 3/4 (0x80092FAC / 0x80093030) call 0x800942F8, which stores the selected event block's block+3 CP932 string pointer into state + slot_index*24 + 0x14AC.
- 0x80093E5C → 0x800201D4 → 0x8001F1CC → 0x8001EDF4 is the text consumer/glyph path. Resource120 messages use the ID5 proportional CP932 renderer, not ID7 fixed-six-pixel ASCII renderer.
- Open: exact context+0x2A bias value/initializer for this event-message context, context wrap parameters and proof which game scene picks resource 120. See technical note for full instruction evidence.
- Analysis only; no EXE, EPICA, text, translation, BMP, atlas or metrics changed. Aggregate percentages unchanged.

## 2026-12-13 event context ownership confirmed

- Both event slots `state+0x14AC` and `state+0x14C4` are initialized by Resource-1 setup `0x800927B8` with the same renderer-context pointer `state+0x142C` in slot+4 (stores at `0x80092818` and `0x800928A0`).
- This proves the Resource120 event strings use the shared CP932 render context associated with these slots.
- Open: effective `context+0x2A` bias during rendering; scan post-initialization writers. Full addresses in technical note.

## 2026-12-13 later writer to shared CP932 glyph bias

- Resource-1 `0x8006F93C` loads `state+0x14D4` into $6; `0x8006FA04` stores it to `state+0x1456` (shared context+0x2A). No intervening write to $6.
- Effective bias is therefore not guaranteed to remain the initializer's 1. Source writer of +0x14D4, actual runtime value, and execution ordering remain open.
- Details in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`. No source/game data changed.

## 2026-12-13 correction — retract false alias at Resource-1 0x8006FA04

- `0x8006FA04` does **not** presently prove a write to the event text context's +0x2A field. Its register $17 is an indexed Resource-1 object pointer: `*(0x80098398)+0x288+index*0x23E0`, established by the containing function prologue `0x8006F53C`.
- The event text context is separately formed as `*(0x80066628)+0x142C` in setup `0x800927B8`. Matching +0x1456 offsets are not object identity.
- Effective bias for event messages remains open; earlier claim of a later overwrite at 0x8006FA04 is withdrawn. See technical note.

## 2026-12-13 shared event-context direct-writer scan

- Context lifecycle direct calls: initializer 0x8001942C(CTX), destructor 0x8001E5F0(CTX), coordinate reset 0x800193C0(CTX), refresh `0x8001E880(a1=CTX)`. The destructor/reset/refresh have no direct store to CTX+0x2A; current patched initializer sets it to 1.
- The refresh function invokes per-child callback pointers at `0x8001EA90`; these are unresolved and remain an open possible indirect writer.
- Do not assert effective runtime bias final until that callback path is checked. Full evidence in technical note.

## 2026-12-13 shared event-context callback registration found

- Resource-1 `0x8007F4EC` sets up CTX=`*(0x80066628)+0x142C`, initializes one child record and calls `0x800206C0` to store callback `0x8008F40C` with callback data 0 in that record.
- Callback dispatch path is `0x80019D28 → 0x8001E880 → jalr`. Callback body/contract is still open; do not conclude whether it modifies bias until traced.
- Full addresses in technical note. No source/game/font data changed.

## 2026-12-13 event-context callback branch scan

- Registered callback `0x8008F40C` was traced through its inspected command-state continuation. It scans unit records, uses read-only helper `0x80087518`, and updates global `state+0x1258) flag bits.
- No direct event-context `+0x2A) write appears in this branch. Callback is an internal continuation; this is not a whole-program no-writer proof. Other paths/callback entries and runtime ordering remain open.
- No game/font/data edits. Full addresses in RESOURCE120 technical analysis note.

## 2026-12-13 multiple callback registrations on event CTX

- Confirmed shared CTX registrations: 0x8007F56C → 0x8008F40C (data 0); 0x8007DD8C and 0x8007EB88 → 0x8008D69C (data 0); 0x800786BC → 0x80087B68 (user data sp+0xD18). All explicitly pass *(0x80066628)+0x142C to setter 0x800206C0.
- Remaining callbacks 0x8008D69C and 0x80087B68 need tracing before effective glyph bias can be finalized. Callsite 0x80077284 excluded until its context alias is proved.
- Detailed xrefs in RESOURCE120 technical analysis note.

## 2026-12-13 callback event-update path confirmed

- `0x8008D69C` callback calls `0x800926C8` at `0x8008D8C8` and `0x8008DB28`.
- `0x800926C8` unconditionally calls `0x800927B8` then runs event interpreter loop through `0x80092E5C`.
- `0x800927B8` does not call `0x8001942C); this establishes slot/context re-setup, not a repeated bias write. Effective +0x2A remains open.

## 2026-12-13 callback CFG and event CTX bias initializer verified

- Both EXE calls to `0x8001942C` pass the real shared CTX=`*(0x80066628)+0x142C`: callers `0x80017940` and `0x800188EC`. Patched initializer stores bias 1 to CTX+0x2A.
- Callback `0x8008D69C` has connected direct CFG 0x8008D3B0–0x8008DB44; writes state+0x1258, calls 0x926C8 twice, returns. Callback `0x80087B68` has connected direct CFG 0x80087ABC–0x8008A14C; writes state fields +0x1258/+0x1550/+0x154A/+0x153C/+0x1536, calls 0x926C8 once, returns.
- Neither callback directly writes CTX+0x2A. Their call to 0x926C8 enters 0x927B8 slot setup, which does not re-run 0x1942C.
- This closes those direct callback-body paths, not every possible alias/indirect write. See technical note.

## 2026-12-13 callback 0x8008F40C boundary correction

- `0x8008F40C` is an internal entry in Resource-1 function `0x8008DB4C`, not a standalone function. Prologue at 0x8DB4C saves a 0x30-byte frame; common epilogue at 0x92510 restores it.
- Earlier partial inspection up to 0x8F800 is incomplete for this callback. Need reconstruct direct-flow and call/store effects through 0x92510 before making any conclusion about event-CTX writers.

## 2026-12-13 callback 0x8008F40C direct suffix result

- Direct-flow suffix `0x8008F3A8–0x80092514`: 74 stores all target state+0x1258; no direct write to shared event CTX+0x2A. 140 calls to read-only 0x80087518, one call to 0x800926C8; no JALR; common JR at 0x92510.
- This does not close nested 0x926C8 descendants or resolve the internal-entry stack/register contract. Do not claim a whole-program no-writer proof.

## 2026-12-13 fifth shared event-context callback found

- Setter callsite `0x80077284 → 0x800206C0` registers target `0x80076FD4` on global CTX=`*(0x80066628)+0x142C`.
- User data is signed halfword from per-record +0x08; child index comes from `0x8001FE88`. Caller state makes registration conditional.
- This is the fifth confirmed shared-CTX callback callsite. See RESOURCE120 analysis note for exact instructions. Callback effects remain open.
## 2026-12-13 callback 0x80076FD4 traced

- Callback target 0x80076FD4 uses a0 as per-object index, computes state+0x21E8+index*0x3E00, builds six graphics/rectangle records and submits them via 0x33ED0/0x33DA0/0x16448.
- Its direct stores target only its stack and indexed draw records; no direct event-context +0x2A write. This is a graphics callback, not a text-metric update.
- See RESOURCE120 analysis note for full register/offset evidence.

## 2026-12-13 delay-slot-aware callback CFG validation

- Callback `0x8008F40C`: 3,153 reachable instruction addresses, one return `0x80092510), no indirect JR/JALR in its own graph.
- Direct callees: 140×`0x80087518` and 1×`0x800926C8` (callsite `0x800924E0`, a0 = sign-extended selector in `$19`). 74 stores are all `sw 0x1258($18)` (70) or `sw 0x1258($21)` (4).
- Retracted exploratory false path: `0x80092EE0` is not reachable within the callback's direct CFG; it is the computed event-command dispatch inside `0x80092E5C`, downstream of the separate updater call `0x800926C8`. Prior inflated CFG count was caused by return-delay-slot fallthrough and short-J target normalization error.
- See RESOURCE120 technical analysis note. No source/game/font/translation files changed.

## 2026-12-13 callback dispatch contract discrepancy (runtime activation unresolved)

- Dispatcher `0x8001E880` loads S21 from outer child record +0x16 and uses it as a 0x40-byte callback-record index before `jalr 0x8001EA90`; callback is loaded from record+0x38 and userdata from +0x3C.
- Registered callback `0x8008F40C` uses S21 as an address base for state offset +0x1258 before assigning it; its epilogue reads S21 from SP+0x24. Dispatcher instead saves S21 at SP+0x444 in a 0x458-byte frame and keeps that frame active at jalr.
- This is a confirmed static calling-context mismatch **conditional on the callback record being dispatched**, not proof of runtime execution or a game defect.
- Next: prove registration-to-iteration reachability and active-state gating. Full addresses in RESOURCE120 technical analysis note. No source/game/font/translation files changed.

## 2026-12-13 callback-registration path traced to state handler

- Base EXE dispatcher `0x8001C480) selects handler entry 0 `0x8001AF04`; that handler directly calls Resource-1 `0x8007F4EC` at `0x8001B018`.
- This path is conditional on `state+0x16E bit 0x2=0`, `0x80063AA8 bit 0x10=1`, `0x80063AB6 bit 0x1000=0`, bit `0x4000=0`, bit `0x2000=1`. It calls `0x80077370(state+0x170,1)` immediately before registration.
- A second direct call exists at `0x8001E454) from `0x8001E438`; no direct caller of that helper was found, so it remains unclassified.
- This proves the callback-registration routine is conditionally reachable from a state-dispatch path, not that the record is later reached by `0x8001E880`. Next: trace execution ordering between state handler and shared-context refresh. Full detail in RESOURCE120 analysis note.

## 2026-12-13 outer update-loop order confirmed

- Base-EXE loop at `0x80019B7C` calls state dispatcher `0x8001C480` at `0x80019C0C), then tests `s16[state+0x19E] == 1`.
- If the field is not 1, the loop calls `0x80019CE8` at `0x80019C3C`; that function calls `0x8001E880` with shared CTX at `0x80019D2C).
- This places callback refresh after state handler 0 (`0x8001AF04)), which can register callback `0x8008F40C` via `0x8007F4EC`. Same-iteration dispatch is conditional on `state+0x19E != 1` and child-list inclusion.
- Full evidence: RESOURCE120 technical note. Next verify these two activation conditions; no game/font/translation files changed.

## 2026-12-13 same global state base confirmed

- In `0x80019B7C`, incoming `a0) is used for one +0x38 check, then `s16) is replaced by `*(0x80066628)` at `0x80019B9C`. The loop's `+0x19E) test uses this global state base.
- `0x80019CE8` reloads the same global state and forms CTX=`state+0x142C` for `0x8001E880`.
- Therefore the loop-exit gate and event context are fields of the same state allocation. This alone does not establish callback execution; child-record membership/iteration is still the next question.
- Full addresses in RESOURCE120 technical note. No source/game/font/translation assets changed.

## 2026-12-13 callback-list insertion and iteration confirmed

- CTX+6 = 32; `0x8001E644` fills all 32 x 0x40 records under CTX+0x38 with FF.
- `0x8001FE88` allocates a free slot, links its index at active-list record +0x16, increments active count, and returns the index. `0x800206C0` then writes callback +0x38 and user data +0x3C in that slot.
- The 0x8F40C registration at `0x8007F56C` therefore has an active-list link. `0x8001E880` scans all 32 records, skips -1 links, follows the link and calls any non-null callback pointer.
- This proves list membership/dispatch eligibility. Actual callback execution in the specific route still requires the later refresh to be reached and no intervening record removal; callback ABI mismatch remains unresolved. Full evidence in RESOURCE120 analysis note.

## 2026-12-13 post-state helper 0x80019DAC audited

- Complete function `0x80019DAC–0x8001A15C`: direct stores only at state offsets `+0x190`, `+0x70`, `+0x72`, `+0x1254`, `+0x5C`, `+0x186`, `+0x188`, `+0x16A`, `+0x74), and `+0x68); no JAL/JALR and return at `0x8001A158`.
- No direct change to shared event CTX child metadata, callback list links or slot callback/data fields. Therefore it is not an intervening unlink/replace operation.
- Remaining post-state helpers to screen: `0x80076AFC), `0x800763E0). Full details in Resource120 technical note.

## 2026-12-13 pre-refresh CTX-list removal path found in 0x80076AFC

- Resource-1 helper 0x80076AFC loops six records from G+0x21F0, stride 0x348, with CTX=G+0x142C.
- If a record is in state 3 (record+0x2B8) and its extent checks pass, it calls 0x800205E0(record+0x2C0, CTX) at 0x80076D40 (delay-slot a1 at 0x80076D44).
- The previously analyzed 0x800205E0 contract removes/compacts a CTX-associated list entry. This happens before the later callback refresh.
- Open: whether record+0x2C0 is the same index namespace and actual slot as a callback created by 0x8001FE88; no claim that it removes callback 0x8008F40C. Next trace producers of these six index fields and screen 0x800763E0.
- See RESOURCE120 technical analysis note. No source or user assets changed.

## 2026-12-13 callback-removal index identity resolved

- 0x80077170 computes per-slot record R=G+0x21E8+index*0x348; allocates a CTX child slot with 0x8001FE88; stores its returned index at R+0x2C8; registers callback 0x80076FD4 via 0x800206C0.
- 0x80077370 marks R+0x2C0=3. 0x80076AFC uses row base G+0x21F0 = G+0x21E8+8, so its +0x2B8 state read is R+0x2C0 and its +0x2C0 removal index is R+0x2C8.
- Thus 0x80076AFC removes the child slot of the per-slot callback 0x80076FD4. It does not remove the separately allocated event callback 0x8008F40C from 0x8007F4EC.
- See RESOURCE120 technical analysis note. Other potential removal paths remain separate; next screen 0x800763E0.

## 2026-12-13 post-state helper 0x800763E0 direct-path screen

- Resource-1 0x800763E0 has no direct stores to CTX child-list base/metadata, +0x16 links, callback ptr +0x38 or userdata +0x3C; no direct calls to 0x8001FE88 / 0x800205E0 / 0x800206C0.
- It uses CTX=G+0x142C in two calls to 0x80020028, with child indices G+0x146C and G+0x146E. The wrapper reaches CP932 parser 0x8001F1CC and restores X/Y (a3=0).
- Calls to 0x80020734 / 0x800206DC are in the previously user-reviewed 0x205A8–0x2077C range and were not revisited.
- This is a bounded direct-path result, not a proof over all graphics-helper descendants. The identity of the two text child indices relative to callback 0x8008F40C remains open.
- See RESOURCE120 technical analysis note; no game/user asset changes.

## 2026-12-13 correction — 0x8007F56C callback target is 0x8007F40C

- The original code at 0x8007F554/0x8007F558 computes callback address 0x8007F40C (LUI 0x8008 plus signed ADDIU immediate 0xF40C = -0x0BF4), not 0x8008F40C.
- 0x8007F40C is a standalone function with its own 0x20-byte frame and save/restore sequence. It loads global state via 0x80066628, uses fields +0x3854/+0x1384 and calls 0x80016448; it ignores incoming a0 and does not use S21.
- Retract the prior ABI mismatch conclusion for callback registration 0x8007F56C; the mismatch described code at 0x8008F40C, which is not the address constructed by that registration.
- Full evidence/retraction in docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md. No executable, resource or user assets changed.

## 2026-12-13 actual callback 0x8007F40C effects bounded

- Correct callback target from 0x8007F56C is 0x8007F40C. It loads global state and object pointer, checks state halfword +0x3854, updates the object/packet region derived from state+0x1384 for state 4, and calls common helper 0x80016448 with pointers based on state+0x3598 and object+8.
- No direct construction/use of event text CTX=state+0x142C, no CP932 parser call, and no direct write to CTX+0x2A. Bounded direct conclusion: not the glyph-spacing writer for Resource120 dialogue.
- Full scope in RESOURCE120 technical analysis note. No game/user assets changed.

## 2026-12-13 callback pointer map corrected after signed-immediate audit

The callback addresses created at the five known setter sites are:
- 0x800786BC → 0x80077B68 (not 0x80087B68).
- 0x8007DD8C → 0x8007D69C (not 0x8008D69C).
- 0x8007EB88 → 0x8007D69C (not 0x8008D69C).
- 0x8007F56C → 0x8007F40C (not 0x8008F40C).
- 0x80077284 → 0x80076FD4 (unchanged).

Reason: ADDIU sign-extends the low 16-bit immediate. Function prologues/epilogues are confirmed at 0x80077B68, 0x8007D69C, 0x8007F40C and 0x80076FD4. Withdraw the earlier S21/stack ABI mismatch for the registered 0x7F56C target: that target is 0x8007F40C, a standalone function. Full evidence and correction of all three prior high-address labels are in RESOURCE120 technical analysis note.

## 2026-12-13 corrected 0x800786BC callback path

- The exact callback target is 0x80077B68, a standalone 0x30-byte-frame function, not 0x80087B68.
- It uses the registered stack-buffer user data and calls Resource-7 ASCII renderer 0x80081060; this is separate from Resource120's CP932/ID5 text path.
- No direct CTX=G+0x142C formation, CP932 parser call or event glyph-bias store in the callback body. See Resource120 technical note for bounds.

## 2026-12-13 corrected callback callgraph — prior high-address re-entry claims withdrawn

- Actual setter targets are 0x80077B68, 0x8007D69C (twice), 0x8007F40C and 0x80076FD4.
- Direct calls: 77B68 includes 0x80081060 (ID7 ASCII), 81410, 81670 and graphics helpers; 7D69C/7F40C call only 33DA0/16448; 76FD4 calls 33ED0/33DA0/33DE0/16448/774AC.
- None of the actual registered callbacks directly calls 0x800926C8, 0x800201D4, 0x8001F1CC or 0x80020028. The old 0x8D69C → 0x926C8 event-reentry path and 0x8F40C CFG are not the registered callback targets and are withdrawn for these setter sites.
- 77B68 returns at 0x80077D2C; the following function at 0x80077D34 is separate despite its later 0x20028 call.
- Detailed direct-call lists and scope limits: RESOURCE120 technical analysis note. No source or user assets changed.

## 2026-12-13 callback-order correction

- Actual registered targets 0x80077B68, 0x8007D69C (two sites), 0x8007F40C and 0x80076FD4 have no direct call to event updater 0x800926C8.
- 0x80077B68 calls Resource-7 ASCII renderer 0x80081060; 0x80076FD4's 0x800774AC edge is the per-slot descriptor path.
- Retract earlier claim that callback 0x8008D69C registered at two setter sites calls 0x800926C8. Signed ADDIU correction shows those sites register 0x8007D69C.
- The outer CTX callback refresh still occurs under its documented state gate, but these callbacks do not directly re-enter the event interpreter. See technical note for the corrected callgraph map.

## 2026-12-13 callback 0x80077B68 helper boundary verified

- 0x80081670 has own 0x38-byte frame, builds geometry/packet records from incoming pointers/index, calls 0x80034450 and 0x80033DA0, then returns at 0x800818FC.
- Function 0x80081904 begins separately with a new prologue and calls 0x80020028 at 0x80081920 using CTX=state+0x142C. That call is not inside 0x81670 and is not a descendant of callback 0x80077B68.
- Thus the corrected callback's 0x81670 child remains a graphics builder, not a CP932 text helper. See RESOURCE120 technical note.

## 2026-12-13 Resource120 CP932 context-bias checkpoint

- Russian patch initializer 0x8001942C sets CTX+0x2A to 1 (0x80019474 loads 1; store at 0x800194B0).
- After correcting signed-ADDIU callback pointers, none of the five registered callback targets has a proven write to CTX+0x2A. The 0x76FD4→0x774AC/0x20814 path updates a child-record +0x14 field, not the context descriptor bias.
- The previous apparent callback writers/re-entry paths at 0x8008F40C/0x8008D69C/0x80087B68 were wrong targets for those setter sites and are withdrawn.
- Bounded conclusion: the patched initializer sets bias 1 and the corrected registered callback paths do not overwrite it. Exact value at a particular runtime draw remains unproven without runtime trace or exhaustive alias-aware proof.
- See RESOURCE120 technical analysis note; no game/user assets changed.

## 2026-12-13 callback 0x80076FD4 function-boundary correction

- 0x80076FD4 returns at 0x80077168; its direct callees are 0x80033ED0, 0x80033DA0, 0x80033DE0, 0x80033DA0 and 0x80016448.
- 0x80077170 is a separate function with a new prologue; the call to 0x800774AC at 0x80077214 belongs to that next per-slot setup/producer routine, not callback 76FD4.
- Retract earlier statements that 76FD4 calls 774AC or that this callback has a CTX-related 774AC descendant. Its bounded callback body has no CP932/event interpreter or CTX+0x2A write. See technical note.

## 2026-12-14 Resource120 real glyph advance resolved statically

- **Confirmed:** Resource120 event strings flow through `0x800942F8 → 0x800201D4 → 0x8001F1CC → 0x8001EDF4` using the shared descriptor `global_state+0x142C`.
- **Confirmed:** ordinary-glyph X increment is `ID5_metric[lookup] + s16[CTX+0x2A]`. In the current patched EXE, `0x8001942C` stores 1 into this field at the two verified shared-context callsites; therefore the step is the configured ID5 metric byte plus exactly one pixel. This does not alter CSV widths or glyph artwork.
- **Confirmed:** setter `0x800786BC` registers `0x80077B68`, not `0x80087B68`. The real callback calls the ID7 ASCII renderer `0x80081060`, whose independent cursor step is six pixels; it is not the Resource120/ID5 CP932 advance path.
- ASCII space/LF handling and the 12-pixel wrap guard remain separate from ordinary-glyph advance.
- **Open boundary:** static mechanism and initializer value are proven; a live `CTX+0x2A` sample during a specific combat message still requires an emulator/runtime trace. Full address-level evidence and callback retraction are in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`. Analysis only; no executable or user font/translation assets changed.

## 2026-12-14 event-slot X/Y scratch isolation confirmed

- **Confirmed:** both Resource-1 event objects point to shared descriptor `global_state+0x142C`, but each receives its own returned child index at setup sites `0x80092820` / `0x800928AC).
- **Confirmed:** base-EXE wrapper `0x800201D4` selects the child record using `object+8` and a 0x40-byte stride. It saves shared CTX X/Y, loads child-record +0x0C/+0x0E into CTX+0x18/+0x1A before CP932 parsing, then restores the saved X/Y at `0x80020530/0x80020534`.
- **Confirmed:** parser `0x8001F1CC` returns the ordinary-glyph count in `$s4`, not pixel width. Wrapper `0x800201D4` uses that count for progress metadata; the real pixel increment remains ID5 metric + descriptor bias inside `0x8001EDF4`.
- **Consequence:** X movement accumulated during one parser call is scoped to the selected child's coordinate origin and is not left in the shared CTX for the other event object.
- **Open:** whether another producer updates a selected child record's +0x0C/+0x0E between successive parser batches. Next inspect only those field writers in relation to the `0x80093CE4` update loop. No game/user assets changed. Full evidence in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`.

## 2026-12-14 correction — Resource120 event cursor persists across parser batches

- **Correction/retraction:** the preceding note incorrectly stated that `0x800201D4` did not copy its final X/Y to the selected child record. Correct EXE mapping (load VA `0x80010000`, file payload offset `0x800`) and direct instruction check show that `0x8002051C` stores CTX+0x18 to selected child+0x0C and `0x80020528` stores CTX+0x1A to child+0x0E; only afterwards are shared CTX X/Y restored at `0x80020530/0x80020534`.
- **Confirmed:** before parsing, `0x800201D4` loads saved child+0x0C/+0x0E into CTX X/Y; it therefore resumes from the previous cursor and persists the new end position. The parser return count is used internally for progress accounting; it is not pixel width and is not the caller-visible continuation status of `0x800201D4`.
- **Confirmed:** Resource-1 updater `0x80093CE4` invokes this same cursor-committing routine once or up to four times depending on state/flag branch (`0x80093E60), `0x80093EA8`, `0x80093F4C`, `0x80093F84`, `0x80093FA4`, `0x80093FC4`). Each completed batch can feed the next from the newly saved child coordinates.
- **Related path:** `0x80020028 → 0x80020050` starts from child+0x08/+0x0A and also commits final X/Y to child+0x0C/+0x0E (`0x80020134/0x80020140`), then restores shared CTX X/Y.
- **Consequence:** metric+bias advances are persistent across Resource120 batch boundaries for the same selected child. The previous conclusion that shared CTX restoration discarded the saved cursor was wrong; only the shared scratch state is restored, not the child record.
- Full corrected address evidence and retraction are in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`. Analysis only; no game/user assets changed.

## 2026-12-14 same child record persists through repeated event batches

- **Confirmed:** each repeated call from Resource-1 updater `0x80093CE4` rebuilds the same event-object pointer from the same interpreter halfword `+0x06`; the state-3 loop repeats at `0x80093E98–0x80093EA8`, and the state-4 branch calls at `0x80093F74–0x80093FC4`.
- **Confirmed:** `0x800201D4` reads the selected child index from event-object+0x08 and has no direct store to that field in its full bounded body. `0x80093CE4` has no direct store to interpreter+0x06. There are no intervening calls within those repeated loops other than the cursor-updating `0x800201D4` itself.
- **Conclusion:** repeated parser batches in these updater loops target the same child record. The prior confirmed child+0x0C/+0x0E writeback therefore carries the cursor from one batch into the next for that same record.
- Scope is limited to the repeated loops and direct stores; this is not a global alias-aware proof against unrelated selector mutation elsewhere. Full evidence in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`. Analysis only; no executable or user assets changed.

## 2026-12-14 event text parser count versus updater status resolved

- **Confirmed:** inner parser `0x8001F1CC` returns an ordinary-glyph count to `0x800201D4` at `0x8002048C`; it is used for progress bookkeeping, not pixel width.
- **Confirmed:** caller-visible return from `0x800201D4` is a separate status: common path 0; -1 when source is already empty or reaches terminator; 1 when the event-object +0x16 halfword is decremented and remains nonzero (`0x800202A0–0x800202B8`).
- **Confirmed:** state-3 updater loop in `0x80093CE4` repeats until status 1 or four calls; state-4 branch can make four calls total and tests the final status for -1. It does not compare the parser glyph count or a pixel width.
- **Open:** semantic label for event-object +0x16; retain only the verified branch condition. Full evidence in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`.

## 2026-12-14 event-object +0x16 local counter condition isolated

- **Confirmed:** `0x800201D4` checks event-object+0x16; if nonzero it decrements and stores the value at `0x800202A8/0x800202AC). If the post-decrement value remains nonzero, it returns status 1 at `0x800202B4/0x800202B8). If it reaches zero, it clears event-object+0x14 at `0x800202BC`.
- **Confirmed:** when event-object+0x12 is -1, the initialization branch clears both event-object+0x14 and +0x16 at `0x80020224–0x80020230`. Resource-1 setup explicitly zeroes +0x16 for the first event slot at `0x80092804).
- **Open:** no positive-value producer for Resource120 event-object+0x16 has yet been confirmed; the field's higher-level meaning is therefore unassigned. Do not call it a line/page/frame counter without producer evidence. The `0x80093CE4` repeated-call loop itself does not directly write it.
- Full bounds in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`. Analysis only; no game/user assets changed.

## 2026-12-14 Resource120 +0x16 direct-store candidates — offset collision resolved

- **Confirmed:** event objects are `G+0x14AC` and `G+0x14C4`, where `G=*(0x80066628)`; their respective +0x16 fields are `G+0x14C2` and `G+0x14DA`.
- **Confirmed exclusion:** Resource-1 stores at `0x80070444` and `0x80070500` use a different indexed-object base. Containing function `0x8006F53C` loads `$s4=*(0x800A8398)` and computes `$s1=$s4+index*0x23E0+0x288`. These +0x14C4 stores do not prove a write to either Resource120 event object.
- Other aligned Resource-1 +0x16 stores screened to descriptor `state+0x142C`, graphics/draw records, W_FONT cache records, or generic descriptor child-array records; none is a confirmed event-object+0x16 producer. Full candidate list and address provenance are in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`.
- **Bounded conclusion:** within the screened Resource-1 direct stores, no positive-value producer for Resource120 event-object+0x16 is confirmed. Existing decrement/reset in `0x800201D4` and slot-0 zero at `0x80092804` remain the only proven event-object mutations.
- **Open:** another overlay or indirect pointer alias may still write the field; do not claim global absence. No executable or user assets changed.

## 2026-12-14 correction — reclassify candidate +0x16 writes by exact base

- **Retraction:** `0x80092804` is `sh zero,0x16(CTX)` with `CTX=G+0x142C), not a zero initialization of event-object 0 +0x16. Event object 0 is separately `G+0x14AC); its +0x16 is `G+0x14C2). Event object 1 is `G+0x14C4); its +0x16 is `G+0x14DA).
- **Retraction:** Resource-1 stores `0x8009333C/0x800933F8` use `s1=G+0x122C` from dispatcher `0x80092E5C`; they write the interpreter's +0x16 (`G+0x1242`), not either event object.
- Resource-3 stores `0x800818E0/0x800818F0/0x80081ACC` use a separately allocated indexed-table root at `0x80086148`; no alias to G/event objects is established.
- Resource-0 stores `0x80079910/0x80079AB8` use a separate heap-backed 0x28-stride pool rooted at `0x8009FC8C`; callers provide record indexes, not Resource120 event-object pointers.
- Other Resource-1 and Resource-2 +0x16 candidates inspected here resolve to CTX itself, interpreter state, or local graphics/draw descriptors. Full exact base evidence and retractions are in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`.
- **Corrected bounded conclusion:** none of these candidates proves a positive write to event-object+0x16. The earlier claimed setup zero at `0x80092804` is withdrawn; object+0x16 initial value and positive producer remain open. The previously confirmed conditional decrement/clear in `0x800201D4` remains valid.
- No game/user binaries or assets changed.

## 2026-12-14 direct callers of 0x800201D4 classified by overlay

- **Confirmed:** Resource-1 has six direct callers of `0x800201D4`: `0x80093E60/0x80093EA8/0x80093F4C/0x80093F84/0x80093FA4/0x80093FC4`. Every delay slot passes `G + selected_slot*0x18 + 0x14AC`, with `G=*(0x80066628)`; these are the two-slot Resource120 event-object update path.
- **Confirmed:** Resource-0 has 12 direct callers. Reconstructed families include `0x8006F364: a0=*(0x8009FC50)+0x5C`, `0x80071440: a0=*(0x8009FC5C)+0x5C`, and `0x80077238/0x800772E8/0x80077304/0x800774D4: a0=*(0x8009FC68)+0x58`. The remaining sites use computed local `s2/s0` substructures and are still open for full root/alias resolution.
- **Confirmed scan result:** no direct `0x800201D4` JAL call in Resource-2 or Resource-3; those contain calls to fresh-text wrapper `0x80020028`, which is a separate callee.
- **Boundary:** differing global roots and pointer formulas do not by themselves mathematically exclude runtime aliasing; no direct caller listed above constructs the Resource120 event-object formula. Full addresses and exact scopes in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`.
- **Next:** resolve only the remaining Resource-0 computed caller roots if they have an actual edge to the Resource120 event-object pointers. No game/user assets changed.

## 2026-12-14 all Resource-0 0x800201D4 callers traced to separate heap roots

- Resource-0's 12 direct callers are now fully grouped by caller-side pointer roots:
  - `0x8006F364`: `*(0x8009FC50)+0x5C`; global FC50 receives a 0x490-byte allocator result at `0x8006F640).
  - `0x80071440`: `*(0x8009FC5C)+0x5C`; global FC5C receives a 0x8A0-byte allocator result at `0x80070AD8).
  - `0x80077238/0x800772E8/0x80077304/0x800774D4`: `*(0x8009FC68)+0x58`; global FC68 receives a 0x1B50-byte allocator result at `0x80075A18`.
  - `0x8007DAB8/0x8007DB40/0x8007DB78/0x80081B68/0x80084AA8/0x8008A388`: indexed object records under `*(0x8009FC8C)`; FC8C receives a 0x18BBC-byte allocator result at `0x800840D8`.
- **Confirmed:** all 12 Resource-0 direct callers use Resource-0-owned heap roots. None derives its argument directly from `G=*(0x80066628)` or constructs `G+0x14AC/G+0x14C4`. No pointer transfer alias to Resource120 is proven.
- Combined direct-call census: Resource-1 six calls are the Resource120 object path; Resource-0 twelve calls are separate pools; Resource-2/3 none. Full callsite/root evidence in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`.
- **Open:** initial/positive writer for Resource120 event-object+0x16 remains unresolved. Continue only on an exact pointer transfer to the two event objects; do not redo overlay-local pool analysis or excluded prior ranges. No game/user assets changed.

## 2026-12-14 correction — 0x800201D4 itself produces event-object+0x16

- **Retraction:** the previous status saying no positive-value producer had been found for Resource120 event-object+0x16 is superseded.
- **Confirmed producer:** in `0x800201D4`, `0x80020254–0x80020264` tests signed `event_object+0x0C < child+0x0E + child+0x12`. On true, `0x80020270` loads unsigned `event_object+0x10); delay slot `0x80020278` stores it to the exact event-object+0x16.
- **Confirmed follow-on:** while +0x16 is nonzero, the routine subtracts child+0x0E from child+0x12 and stores the remainder, then decrements event+0x16. If the post-decrement value remains nonzero it returns status 1; when it reaches zero it clears event+0x14.
- **Confirmed initialization:** if event+0x12 is -1, the routine clears event+0x14/+0x16 and sets event+0x12 from selected child+0x02. Resource-1 setup sets event+0x10 to 8 for both event objects at `0x80092840`; that value is copied into +0x16 when the threshold branch is taken.
- **Open semantics:** the comparison is proven, but names/roles of event+0x0C/+0x10 and child+0x02/+0x0E/+0x12 are not assigned. Next trace producers of only these exact source fields through the established child-record pointer. Full instruction evidence in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`.

## 2026-12-14 event-object+0x12 parser-progress cursor resolved

- **Confirmed:** on return from `0x8001F1CC`, `0x800201D4` adds the ordinary-glyph count to event-object+0x12 and stores it at `0x800204E8`.
- **Confirmed:** it computes child-record+0x02 + child-record+0x06 and, when event-object+0x12 is not below that upper bound, resets event-object+0x12 to child-record+0x02 at `0x80020510`. First-use initialization also sets event-object+0x12 from child+0x02 when the prior value is -1.
- **Conclusion boundary:** event-object+0x12 is a bounded parser-progress/index cursor; it is not pixel width. The child-record+0x12 used in the separate +0x16 threshold comparison is a different field at a different base. Do not assign page/line/frame semantics yet.
- Full addresses in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`. Analysis only; no binary or user asset changes.

## 2026-12-14 event-object+0x16 gates parser execution, not glyph advance

- **Confirmed:** when event-object+0x16 is nonzero, `0x800201D4` decrements it. If the post-decrement value remains nonzero, the function returns status 1 at `0x800202B4/0x800202B8` via epilogue `0x8002057C`, before normalization and before parser call `0x8002048C`.
- **Confirmed:** if the decrement reaches zero, `0x800202BC` clears event-object+0x14 and the function continues into normal parsing at `0x800202D8`.
- **Conclusion:** +0x16 temporarily gates text-batch processing; it does not add to or modify the per-glyph advance formula. During an early-return invocation, no new glyph batch is parsed. Once parsing resumes, advance remains ID5 metric + CTX bias.
- Keep the three separate values distinct: pixel advance, event progress cursor +0x12, and update gate +0x16. Full control-flow boundary in the technical note.

## 2026-12-14 child-record+0x12 initializer candidate 0x8008690C excluded from Resource120

- **Confirmed:** `0x8008690C` zeros selected child-record+0x10/+0x12 at `0x80086958/0x8008695C`, among other child descriptor initialization stores.
- **Confirmed caller base:** its only two direct calls, `0x8006D2D8` and `0x8006D2F0`, pass `a1=s1); containing setup `0x8006D1A0` formed `s1=*(0x800A8398)+0x240` at `0x8006D1E0`.
- **Exclusion:** this is not Resource120 `CTX=*(0x80066628)+0x142C`; its child array at CTX+0x38 is a different descriptor root. No transfer alias is proven.
- **Open boundary:** the selected Resource120 child+0x12 producer remains unconfirmed outside the user-excluded `0x800205A8–0x8002077C` region. Do not re-disassemble that region or reuse the state+0x240 zero store as evidence for Resource120. Full addresses in the technical note.

## 2026-12-14 global state allocation — event-object+0x16 allocation-time baseline confirmed

- **Confirmed direct caller chain:** `0x80029050 → 0x80019B7C → 0x80017530`; the PS-X EXE aligned direct-JAL scan found one direct caller for `0x80019B7C` and one for `0x80017530`.
- **Confirmed allocation:** constructor `0x80017530` allocates `0x9B164` bytes through `0x80013418`; the returned base is stored at global `0x80066628` in the delay slot of `jal 0x800300F0` at `0x800175CC`.
- **Confirmed zero-fill:** `0x800300F0` returns the base pointer and byte-clears the complete length in a loop (`sb zero,0(a0)` at `0x80030108`, count decrement `0x8003010C`, pointer increment `0x80030114`).
- **Consequence:** both Resource120 event-object+0x16 fields (`G+0x14C2` and `G+0x14DA`) are zero immediately after this state block allocation/zero-fill.
- **Boundary:** allocation-time initial value only; no claim that later setup or runtime paths never overwrite either field. The in-function threshold producer in `0x800201D4` is already documented. Full address-level evidence in the Resource120 technical note.

## 2026-12-14 event child+0x0E confirmed as Y cursor; event+0x0C likely Y bound (inferred)

- **Confirmed:** fresh-text wrapper `0x80020050` loads child+0x0A into CTX Y (+0x1A) and stores final Y back to child+0x0E (`0x80020140`). Continuing wrapper `0x800201D4` reloads child+0x0E into CTX Y (`0x8002043C`) and saves final Y back (`0x80020528`). Thus child+0x0E is the saved text-pen Y coordinate.
- The +0x16 trigger is consequently a vertical-progress comparison: signed `child_Y(+0x0E) + child(+0x12) > event(+0x0C)`; it is not glyph-X advance.
- **Confirmed numerical relation:** slot 0 starts at Y `0x13` with event+0x0C `0x42`; slot 1 starts at Y `0xB4` with event+0x0C `0xE3`. Both thresholds are exactly `0x2F` (47) below the initial Y.
- **Inferred:** event+0x0C likely represents a per-slot vertical threshold/boundary. Do not assign “bottom edge”, line limit, or box height as Confirmed until child+0x12 meaning is traced.
- The Resource120-specific producer of child+0x12 remains unresolved outside the user-excluded `0x800205A8–0x8002077C` range; do not reopen that range. Full evidence and inference boundary in the technical note.

## 2026-12-14 event-object+0x14 early-return gate separated from +0x16

- **Confirmed:** after +0x16 reaches zero, `0x800202BC` clears event-object+0x14. The routine then tests +0x14 at `0x800202C0–0x800202C8`.
- If +0x14 is zero, parsing continues at `0x800202D8). If nonzero, `0x800202CC/0x800202D4` decrements and stores it, then returns before parser entry through `0x80020578`.
- This +0x14 path returns current `$s4` (0 or -1), not forced status 1; therefore it differs from the +0x16 gate. Both are separate from per-glyph X advance.
- **Open:** positive-value producer and semantic name for +0x14. Do not label it as frame/line/animation delay until independently established. Full bounds in the Resource120 technical note.

## 2026-12-14 first Resource120 prefix consumer does not write event countdowns

- **Confirmed:** Resource-1 helper `0x800775CC`, called for the first block-prefix byte from `0x800943B8), uses the block data as a lookup/source for a graphics upload. It prepares a 20×200 image RECT and a separate 32×1 rectangle, issuing two `0x80031348` LoadImage calls.
- Its direct global write is a toggle of upload-bank selector `0x80097638`; no event-object pointer is formed and no direct event-object+0x14/+0x16 store is present in the helper body.
- **Bounded exclusion:** this first-prefix consumer is not the direct producer of event+0x14. The other prefix bytes are not reclassified here; avoid repeating the earlier prefix/state analysis. Full scope in the Resource120 technical note.

## 2026-12-14 Resource120 child-record+0x12 allocation-time zero confirmed

- **Confirmed caller root:** Resource-1 setup `0x800927B8` passes the exact `CTX=G+0x142C` to base-EXE allocator `0x8001FE88` for both event objects (`0x80092814/0x80092818` and `0x8009289C/0x800928A0`). Returned child indices are stored into the corresponding event-object+0x08 fields (`0x80092824`, `0x800928AC`).
- **Confirmed selected record:** allocator `0x8001FE88` reads the active index from `CTX+0x30`, the array base from `CTX+0x38`, and forms `child = array_base + index*0x40` (`0x8001FE8C–0x8001FEA0`).
- **Confirmed reset:** `0x8001FED8` stores zero to that exact selected child-record+0x12. `0x8001FED4` also zeroes child+0x10.
- **Conclusion boundary:** both Resource120 event-slot records receive child+0x12 = 0 on allocation. This resolves the allocation-time baseline, not the later positive-value producer. The known conditional update at `0x8002029C` subtracts child+0x0E from child+0x12 while event+0x16 is active; it does not explain an earlier positive assignment.
- **Open:** identify the later positive/nonzero writer outside the already user-excluded `0x800205A8–0x8002077C`; preserve the distinction from event-object+0x12. The unrelated `0x8008690C` initializer remains rooted in `state+0x240` and is not Resource120 evidence. Full instruction/caller chain in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`. No game/user assets changed.

## 2026-12-14 Event120 event-object+0x14 producer confirmed

- **Confirmed direct producer:** base EXE function `0x800201D4` uses `$16` for the event object. When event-object+0x14 is zero, `0x800202DC` reads event-object+0x0A and `0x800202E4` stores it to event-object+0x14. When +0x14 is nonzero, `0x800202CC` computes minus one and delay-slot store `0x800202D4` writes it back.
- **Confirmed initial +0x0A source:** Resource-1 event setup `0x800927B8` computes `2 - u16[0x800665A0]` for both slots. Slot 0 stores in the delay slot at `0x8009284C`; slot 1 computes at `0x800928C0`, calls `0x800205A8` at `0x800928C4`, and stores in the JAL delay slot at `0x800928C8`.
- **Confirmed runtime refresh:** Resource-1 update function `0x80093CE4` selects `G+0x14AC+index*0x18`. On the branch gated by bit `0x40` of `0x80063AA8`, it clears selected event+0x0A at `0x80093E8C`, calls `0x800201D4` at `0x80093EA8` up to four times (early exit on status 1), then writes `2-u16[0x800665A0]` back at `0x80093EF4`. The unflagged path performs a single updater call at `0x80093E60`.
- **Open upstream provenance:** direct stores found for `0x800665A0` in the analyzed EXE/Resources 0–3 are `0x80027638` (byte from object+0x12), `0x80029B0C` (literal 1), `0x8007AAF8` (signed byte from input/object+0x04), and `0x8006D880` (signed halfword from object+0x90). Semantic owner and scenario-specific source remain unresolved.
- **Separate open issue:** later positive producer for Resource120 child-record+0x12 remains unresolved; its allocation-time zero at `0x8001FED8` and conditional decrement at `0x8002029C` are already confirmed. The 47-pixel vertical threshold at event+0x0C also remains Inferred. Full instruction/provenance chain in `docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md`. No game/user assets changed.

## 2026-12-14 Resource120 child-array lifecycle confirmed

- **Context root:** G = *(0x80066628), CTX = G+0x142C. Base-EXE setup call sites 0x80017940 and 0x800188EC call 0x8001942C with this exact CTX and zero a1/a2.
- **32-row capacity:** 0x8001942C writes CTX+0x06 = 0x20 at 0x80019440. 0x8001E548 allocates child data at CTX+0x38 with size CTX+0x06 * 0x40 = 0x800 and invokes 0x8001E644.
- **Free-row fill:** 0x8001E644 loads CTX+0x30 and CTX+0x38 (0x8001E674/0x8001E678), zeros metadata fields (0x8001E67C/0x8001E680), then fills all 32 child rows, 0x40 bytes each, with 0xFF (0x8001E698–0x8001E6B4). Therefore a free row initially has child+0x12 = 0xFFFF.
- **Selected-row reset:** 0x8001FE88 selects the next free child row, changes row+0 from 0xFFFF to zero (0x8001FEF0), and zeros child+0x10 and child+0x12 (0x8001FED4/0x8001FED8). It scans the shared array to find the next row whose +0 marker remains 0xFFFF (0x8001FF84–0x8001FFAC).
- **Resource120 allocation users:** base helper 0x800193C0 invokes 0x8001FE88 twice using the same CTX; Resource-1 Event120 setup invokes it twice more for the two event objects. Returned indices are saved to their respective selector fields. Do not infer fixed row numbers without the runtime call order.
- **Parser exclusion:** CP932/control parser 0x8001F1CC obtains the same shape of row pointer, but the inspected selected-row store at 0x8001F4D8 targets child+0x14, not child+0x12. This excludes that store as the positive child+0x12 writer only.
- **Open:** later positive producer for an already allocated Resource120 child+0x12 remains unresolved. Full evidence and life-cycle chain: docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md. No game/user assets changed.

## 2026-12-14 Resource120 +0x12 direct-store false candidates excluded

- Resource-1 stores at 0x80092AC0, 0x80092C30, and 0x80092D38 are inside the routine at 0x80092C10. That routine loads a separate table pointer from G+0x1384, forms entries from pointer +0x9E70 + loop offset, and advances entries by 0xA0. The stores use selected entry pointer $16, not Resource120 CTX+0x38 child-row pointer. Excluded as false candidates.
- In the updater, 0x80020230/0x800204E8/0x80020510 are event-object+0x12 writes through $16; they do not target selected child pointer $17. The confirmed Resource120 selected-child writes remain allocator reset 0x8001FED8 and conditional subtraction 0x8002029C.
- Parser store 0x8001F4D8 is child+0x14; 0x8008695C belongs to the unrelated state+0x240 descriptor. The user-excluded 0x800205A8–0x8002077C range was not reopened.
- **Open:** later positive producer for Resource120 child+0x12. No new producer was established by this candidate audit. Full pointer-provenance elimination: docs/RESOURCE120_MESSAGE_BLOCK_ANALYSIS_2026-12-13.md.

## 2026-12-14 generic CTX row initializer 0x80020050 audited — Resource120 link not proven

- Wrapper 0x8001FFB8 calls allocator 0x8001FE88 and then generic initializer 0x80020050 with the same context and returned row index.
- Inside 0x80020050, $18 is the incoming context and $17 is computed from CTX+0x38 + index*0x40 (0x8002007C–0x8002008C). Writes through this row pointer include +0x04, +0x0C, +0x0E and conditional +0x10; no +0x12 store occurs through $17 in this function.
- **Scope correction:** known callers of 0x8001FFB8 are 0x80019CE4 and 0x8001B0C4. Their arguments have not been proven to be Resource120 CTX=G+0x142C. The known Resource120 allocation calls at 0x800193C0 and 0x80092814/0x8009289C call 0x8001FE88 directly; no follow-up call to 0x80020050 from those specific sites has been demonstrated.
- **Conclusion:** 0x80020050 is a generic no-+0x12 candidate, not a confirmed post-allocation step for the Resource120 Event slots. Resource120-proven child+0x12 writes remain 0x8001FED8 (allocation reset) and 0x8002029C (conditional subtract). Later positive producer remains unresolved.

## 2026-12-14 Resource120 child+0x12 reader / false-store separation

- **Confirmed reader:** `0x8001E880` selects a child row from CTX+0x38 with 0x40-byte stride and reads row+0x12 at `0x8001E970`.
- **Confirmed false store:** `0x8001EA3C` writes +0x12 through a pointer derived from CTX+0x34 (layout array), not the selected row under CTX+0x38.
- **Confirmed callback edge:** `0x8001E880` reads selected row+0x38 and, when nonzero, calls it with row+0x3C at `0x8001EA90`. Callback write to row+0x12 is not established.
- **Open:** later positive producer for Resource120 child+0x12. Known row writes remain `0x8001FED8` allocation reset and `0x8002029C` conditional subtraction. Do not reopen `0x800205A8–0x8002077C`.
- **Task handoff:** park this producer search and start a separate text-renderer investigation for the reported visual symptom: while a long lower text line is drawn, the upper speaker/name line is progressively erased/overwritten. First inspect line-feed Y changes, glyph destination rectangles, per-glyph transfer/clear regions, and the two event-slot draw/update routes. No binary or user asset changed.

## 2026-12-14 CP932 glyph-atlas and LF renderer checkpoint

- **Confirmed LF:** `0x8001F34C–0x8001F364` sets X to `CTX+0x24` and increments Y by `CTX+0x28`.
- **Confirmed auto-wrap:** `0x8001EDF4) uses `CTX+0x26` as a nonzero right boundary; after the X step, if `X+12` crosses it, X resets to `CTX+0x24` and Y increments by `CTX+0x28`.
- **Confirmed glyph staging:** `0x8001EDF4` outputs 13×6 bytes plus 6 zero bytes = 84 bytes per glyph; source pointer advances 84.
- **Confirmed atlas upload:** `0x8001EBDC` is called from `0x80020050` only when `CTX+0x22 == 1`; it flushes dirty glyph strips with LoadImage (`0x80031348`). Atlas cells are 3 VRAM words ×14 rows (12×14 pixels), arranged in columns of 18 indices.
- **Boundary:** this describes pen movement and glyph-atlas uploads, not the visible screen-space draw rectangle. It does not yet explain why the lower line erases the upper name.
- **Next:** trace the consumer of the per-glyph packet records and the textured-quad / display-list submission; compare name and message destination geometry and clipping. No game or user assets changed.

## 2026-12-14 screen-space glyph-packet offset use confirmed

- **Confirmed:** `0x8001E880` selects the active Resource120 child row and uses its `+0x02` as a 0x2C-byte offset into the packet array rooted at `CTX+0x34`.
- **Confirmed:** for each active packet, child-row `+0x10` is added to the packet's first local coordinate and child-row `+0x12` to the second; the results are stored at packet `+0x08/+0x0A` (`0x8001E9D8–0x8001E9F8`). Thus these fields act as X/Y displacements in this packet-preparation pass.
- **False-store distinction:** `0x8001EA3C` writes child+0x14 to packet/layout +0x12; it is still not a child+0x12 producer.
- **Open:** positive producer/runtime values for child+0x10/+0x12; non-overlapping ranges for name/message; and the actual GPU ordering-table consumer of these packets. The symptom is not yet explained. Do not reopen `0x800205A8–0x2077C`.

## 2026-12-14 Event120 slot packet ranges confirmed disjoint

- **Confirmed allocator contract:** `0x8001FE88` writes current `CTX+0x16` to selected child+0x02 (`0x8001FF14`), writes the requested low-byte count to child+0x06 (`0x8001FF40`), then advances CTX+0x16 by that count (`0x8001FF24`).
- **Confirmed Event120 setup:** Resource-1 `0x800927B8` resets CTX+0x16 to zero at `0x80092804`. Both calls at `0x80092814` and `0x8009289C` pass count 0x46 (70) and the same CTX. Therefore slot 0 gets packet range `[0,70)`; slot 1 gets `[70,140)`.
- The slots have separate origins (Y=0x13 and Y=0xB4). Their packet-index ranges do not overlap; simple slot-range aliasing cannot explain the lower line erasing the upper name.
- **Open:** whether one parser invocation can write beyond 70 packet records before the post-parser wrap check; actual visible-screen draw/submit path and clipping. No game/user assets changed.

## 2026-12-14 likely cause of progressive upper-name replacement — 70-packet ring reuse

- **Confirmed normalizer behavior:** `0x800201D4` sets a batch-stop flag for ordinary two-byte CP932 characters other than `0x8140`, and for LF; it calls `0x8001F1CC` after terminating the normalized buffer (`0x80020328–0x80020400`, parser call `0x8002048C`).
- **Confirmed glyph packet step:** each ordinary glyph writes through the current `CTX+0x30` manager packet pointer, then advances it by 0x2C bytes (`0x8001EDF4`, `0x8001F0C0–0x8001F0D0)). The continuing wrapper selects the packet start from `CTX+0x34 + event-object+0x12*0x2C` before parser invocation (`0x80020444–0x8002046C`).
- **Confirmed wrap order:** parser writes occur before event-object+0x12 is advanced and compared with `child+0x02 + child+0x06` (`0x800204E4–0x80020510)). At the 70-record limit it resets to the same child's start; child+0x0C/+0x0E text X/Y are then saved separately, so the lower-line pen position persists.
- **Inferred visual consequence:** if the name and lower dialogue are in one Event120 text block, cumulative glyphs beyond 70 cause later lower-line glyphs to reuse the first packet records that had drawn the name, replacing them with lower-coordinate glyphs. This matches the reported progressive disappearance. It is not yet a runtime/emulator capture.
- **Next:** verify the actual block's encoded glyph count and line boundaries, then identify the screen-facing display/ordering consumer. No game/user assets changed.

## 2026-12-14 screenshot likely matches Resource120 block 2; 70-glyph count caveat

- **Inferred source match:** screenshot speaker+two dialogue rows semantically/structurally match original Resource120 block 2 at resource offsets `0x1A2..0x1DE`, prefix `00 00 01`, source CP932 text `帝国兵２\r\n「この村に想機は\r\n　この２機しか無いようです。`. This is not a runtime-confirmed record selection.
- **Confirmed parser count detail:** ASCII space is pen-only (+10), LF advances Y, and CR is ignored; none consumes an ordinary glyph packet. CP932 fullwidth space `0x8140` follows a two-byte character path.
- **Open validation:** exact Russian encoded block bytes/marker mapping were not found in this pass, so do not claim the screenshot definitely crossed the 70 ordinary-glyph threshold. The 70-packet ring reuse remains a confirmed static mechanism; activation for this screenshot needs the actual translated bytes or a runtime sample.
- No game or user assets changed.

## 2026-12-14 correction — Event120 child offsets are written into actual SPRT screen XY

- **Correction:** in `0x8001E880`, `$7 = packet_record + 4`; therefore stores through `$7+8/$7+0xA` land at packet-record `+0x0C/+0x0E`, not `+0x08/+0x0A`.
- **Confirmed primitive:** `0x8001E644` calls `0x80033E90(record+4)`, which sets OT-tag length 4 at record+7 and GP0 command `0x64` at record+0x0B; width/height are 12×14 at record+0x14/+0x16. This is a variable-size SPRT packet.
- **Confirmed XY:** `0x8001E880` adds selected child+0x10 to the record-local X at +0, and child+0x12 to local Y at +2; writes final screen X/Y to +0x0C/+0x0E. Child+0x14 is written to record+0x12, the sprite CLUT field, at `0x8001EA3C`.
- **Retract:** previous packet-offset wording +0x08/+0x0A. The conclusion that `0x8001EA3C` is not a child+0x12 producer remains true; its destination is identified as the sprite CLUT halfword.
- **Open:** OT/GPU submission consumer, positive producers/runtime values for child+0x10/+0x12, and whether the two slots correspond to name vs dialogue in the screenshot.

## 2026-12-14 exact-context helper audit — 0x80020814 writes child+0x14 only

- **Confirmed caller:** Resource-1 `0x800774AC` calls `0x80020814` with `a2=CTX=G+0x142C` at `0x80077544/0x80077548`.
- **Confirmed row pointer:** `0x80020824–0x80020830` forms `child = *(CTX+0x38) + a1*0x40`.
- **Confirmed destination:** `0x80020848` stores the computed halfword to `child+0x14`; this is the per-sprite CLUT value later copied by `0x8001E880` to packet-record+0x12.
- **Exclusion:** no store to selected child+0x12 occurs in `0x80020814`. Positive child+0x12 producer remains Open. GPU OT insertion/submission consumer also remains Open.

## 2026-12-14 Resource120 SPRT and child draw-area packets are linked into the GPU OT

- **Confirmed caller:** `0x80019CE8` passes `a0=word[renderer+0x04]+8` and `a1=G+0x142C` into `0x8001E880` (`0x80019D24–0x80019D30`).
- **Confirmed OT linker:** `0x80033DA0` exchanges the low 24-bit link portions of two tag dwords while preserving their high tag-length bytes. `0x8001E880` invokes it for every active glyph SPRT at `0x8001EA44` with the caller OT and packet+4.
- **Confirmed per-child clipping:** `0x8001E880` reads child+0x18/+0x1C, builds a DR_AREA packet at child+0x20+buffer_index*0x0C using `0x80031E60`, and inserts it into the same OT. `0x80031E60` sets tag length 2 and builds GP0 E3/E4 draw-area commands through `0x8003244C/0x800324E4`.
- **Confirmed active packet cap:** `0x800201D4` increments child+0x04 by parsed glyph count, then clamps it to child+0x06. Event120 allocates 70 records; active packet count therefore saturates at 70. event+0x12 wraps within that range while cursor X/Y is preserved.
- **Inferred symptom:** after 70 ordinary glyphs in one string, later glyphs overwrite the first SPRT records and are inserted/drawn at the later lower-line coordinates, potentially erasing the former name. Specific screenshot still lacks exact encoded translation count/runtime sample.
- **Open:** actual per-slot DR_AREA rectangles from child+0x18/+0x1C and runtime proof that screenshot's rows cross the 70 glyph boundary.

## 2026-12-14 Resource120 per-child clipping rectangle defaults confirmed

- **Confirmed context values:** `0x8001942C` sets `CTX+0x12=0x140` and `CTX+0x14=0xF0`.
- **Confirmed selected-row geometry:** `0x8001FE88` initializes child+0x18/+0x1A to zero, child+0x1C from CTX+0x12 and child+0x1E from CTX+0x14. The initial rectangle is x=0, y=0, width=320, height=240.
- **Confirmed GPU area:** `0x80031E60` emits GP0 E3/E4 top-left/bottom-right with inclusive bottom-right `(x+w-1,y+h-1)`; `0x8001E880` uses it for each child and inserts it into the same OT as the glyph SPRTs.
- **Confirmed page offset:** when buffer index is zero, `0x8001E880` adds 0xF0 to the DR_AREA Y origin before building the packet. This is the area packet's page shift, not yet proven to be applied to SPRT Y.
- **Open:** whether child+0x12 is synchronized to that page offset and the runtime X/Y row offsets in the screenshot. The per-row clip rectangle itself is full-frame, not a narrow line-specific clip.

## 2026-12-14 renderer pipeline connected to GPU; draw-area rectangles identified

- **Confirmed OT insertion:** `0x80033DA0` links an OT-tag packet into a bucket by exchanging the low-24-bit linked-list pointer while preserving high-byte tag length. Main `0x80019CE8` passes the text CTX and OT bucket to `0x8001E880`; the per-row path calls `0x80033DA0` at `0x8001EA44`.
- **Confirmed per-child clip packet:** `0x8001E880` reads selected child+0x18/+0x1C, builds a 2-tag-word GP0 draw-area packet through `0x80031E60`, and inserts it at `0x8001EAF0`. `0x80031E60` emits E3h (top-left) and E4h (bottom-right), with right/bottom = origin + extent - 1.
- **Confirmed frame submission:** `0x80019CE8 → 0x80035250 → 0x80031690`; backend table global `0x8005C26C` dispatches through `0x80032F10` and `0x80032E74`. The latter programs GPU DMA2 MADR/BCR/CHCR (`0x1F8010A0/0xA4/0xA8`) with GP1 DMA direction `0x04000002`.
- **Pointer qualification:** E880's target packet pointer includes a selector-dependent offset `0xB0 + 20*sign16[0x8006819C]`; keep the exact target subpacket role Open. Child+0x12 is proven as the Y value added in this transform, but its positive writer remains Open.
- **Line step:** CTX+0x28 is initialized to 16; LF increments Y by 16 and resets X to CTX+0x24.
- **Symptom boundary:** the per-slot 70-packet ring can replace earlier glyphs within one event object, but the two objects' assigned ranges `[0,70)` and `[70,140)` are disjoint. It does not by itself explain erasure across two separate slots. Screenshot/block/slot association remains Inferred. Next trace the per-child clip rectangle writers (+0x18/+0x1C), actual rectangle values and OT ordering for the two visible text rows.

## 2026-12-14 Resource120 renderer backend handoff confirmed

- **Confirmed:** `0x80019CE8` builds/links child sprite and area packets via `0x8001E880`, then calls `0x80035250(renderer)` at `0x80019D44`.
- **Confirmed wrapper:** `0x80035250` passes `renderer+0x10` to `0x80031690`.
- **Confirmed interface dispatch:** `0x80031690` optionally invokes the global callback at `0x8006C270` when `0x8006C276>=2`, then invokes the method pointer at `[ *(0x8006C26C) + 8 ]` with `a0=object+0x18` and `a1=renderer+0x10`.
- **Open:** exact runtime method address in object+8 and the low-level GPU/OT transfer. Do not label this dispatch `DrawOTag` without resolving the function pointer.

## 2026-12-14 correction — Event120 child+0x12 decreases by event-object+0x0E (2 px), not child+0x0E

- **Retraction:** the prior explanation of `0x8002029C` as `child+0x12 -= child+0x0E` used the wrong base register.
- **Confirmed source:** at `0x80020290`, `$3` is loaded from `event_object+0x0E` (`$16`); `$17` remains the selected Resource120 child row. `0x80020298–0x8002029C` therefore performs `child+0x12 -= event_object+0x0E`.
- **Confirmed step:** Resource-1 setup initializes event-object+0x0E to 2 for both slots (`0x8009283C`, `0x800928B8`). The child SPRT Y displacement therefore decreases by 2 per scroll updater tick.
- **Confirmed trigger/gate:** trigger comparison is `child+0x0E + child+0x12 > event+0x0C` (`0x80020254–0x80020264`); event+0x10 seeds event+0x16 (`0x80020270–0x80020278`); countdown decrements at `0x800202A0–0x800202AC`, and while nonzero returns before CP932 parsing (`0x800202B4–0x800202B8`).
- **Inferred:** this is whole-child vertical scrolling; all active SPRTs inherit the same child+0x12 Y displacement. This may contribute to the speaker/name moving out of or being covered within the dialogue region, but the covering layer is not yet identified.
- **Next:** identify the background/window packet or overlay that covers the upper-name region during scroll ticks; compare slot update and OT ordering.

## 2026-12-14 Event120 vertical scroll geometry confirmed: 47-pixel viewport threshold

- Slot 0 (`G+0x14AC`): initial pen Y=19 (`0x8009280C`), event threshold+0x0C=66 (`0x80092830`), scroll step+0x0E=2 (`0x8009283C`), countdown seed+0x10=8 (`0x80092840`). Threshold is 47 px below origin.
- Slot 1 (`G+0x14C4`): initial pen Y=180 (`0x80092894`), threshold+0x0C=227 (`0x800928B0`), scroll step+0x0E=2 (`0x800928B8`), countdown seed+0x10=8 (`0x800928BC`). Again exactly 47 px.
- **Confirmed scroll condition:** `child+0x0E + child+0x12 > event+0x0C`. When true, `event+0x16` is loaded from `event+0x10`; while nonzero, child+0x12 is reduced by the event's +0x0E step (2 px). The nonzero countdown returns before parser execution (`0x80020254–0x800202B8`).
- `0x8001E880` adds child+0x12 to every active SPRT screen Y, so the scroll shifts all existing glyphs in the selected child layer, including the speaker/name.
- **Inferred visual explanation:** when the lower text pushes the pen past the 47-px threshold, the accumulated text layer scrolls upward in 2-px steps; the upper name can move out of the visible panel while the lower line remains. This is the best-supported explanation for the reported smooth disappearance. Dynamic frame capture/panel boundary proof remains open.
- The independent 70-packet ring reuse remains confirmed but is not assumed to be the cause unless the actual translated glyph count reaches 70.

## 2026-12-14 double-buffered glyph sprites confirmed; 70-ring not enough to explain supplied screenshot

- **Confirmed packet layout:** each 0x2C glyph record contains two 20-byte SPRT copies, starting at record+0x04 and record+0x18. Their XY fields are +0x0C/+0x0E and +0x20/+0x22; their CLUT halfwords are +0x12 and +0x26; both are 12×14 pixels.
- **Confirmed selector:** 0x80034450 reads 0x8007019C. 0x8001E880 selects record + 0x14*selector, writes adjusted XY to the selected copy and inserts its OT tag. Selector 0 targets the first copy; selector 1 targets the second.
- **Confirmed page flip:** 0x800345F0 toggles 0x8007019C at 0x80034670–0x80034678, then refreshes draw/display environments via 0x80034570/0x80034460. 0x8001E880 shifts the selected child DR_AREA Y origin by 0xF0 when selector is zero.
- **Open:** positive producer and value of Resource120 child+0x12 relative to selector/page shift. It is read at 0x8001E970 and added to local glyph Y for the selected SPRT; no producer is asserted here.
- **Screenshot count:** visible text is approximately 60 packet glyphs (6 name + 32 first line + 22 second line, excluding ordinary spaces/LF). The confirmed 70-packet ring wrap therefore does not explain this screenshot absent extra encoded glyphs not visible. This count is manual, not byte-exact.
- **Next:** prove exact child+0x12 row writer(s) and selector/page synchronization using CTX+0x38 provenance; then compare selected SPRT XY against E3/E4 page origin. No binary or user asset changes.

## 2026-12-14 renderer backend resolved — static vtable method queues GPU DMA2

- **Address correction:** `0x80031690` references global `0x8005C26C` (signed displacement `-0x3D94`), not `0x8006C26C`. The initialized global points to table `0x8005C22C`.
- **Confirmed static table:** table+0x08 = method `0x80032F10`; table+0x18 = callback `0x80032E74`. `0x80031690` invokes the method with the callback and `renderer+0x10` (`0x800316D0–0x800316EC`).
- **Confirmed queue:** `0x80032F10` maintains a 64-slot ring (`0x8005C39C/0x8005C3A0`, `&0x3F`) and stores callback/source/extra-argument descriptors at 0x60-byte stride under `0x800668E0`; it dispatches through `0x800331C0`.
- **Confirmed DMA callback:** `0x80032E74` writes GP1 command `0x40000002` to `0x1F801814`, source pointer to DMA2 MADR `0x1F8010A0`, clears BCR `0x1F8010A4`, and writes CHCR `0x100` to `0x1F8010A8`.
- **End-to-end static chain:** Resource120 updater → child SPRT/DR_AREA packets and OT linking → backend queue → callback → GPU/DMA2 register programming. No runtime execution trace is implied.
- **Retraction:** the previous status that backend target/global remained unresolved and the addresses `0x8006C26C/270/276` are superseded by the corrected static `0x8005C26C/270/276` table/fields.

## 2026-12-14 primary renderer cause identified — 47px threshold scrolls all active Event120 glyphs

- **Confirmed trigger:** `0x800201D4` tests `child+0x0E + child+0x12 > event+0x0C` (`0x80020254–0x80020264`). Each slot's threshold is 47 px below its initial text Y: slot0 `0x13→0x42`, slot1 `0xB4→0xE3`. Text line step is 16 px.
- **Confirmed scroll step:** on threshold, event+0x10 is copied to event+0x16; setup value is 8. While the countdown is nonzero, the updater writes `child+0x12 -= event+0x0E`; event+0x0E is 2. Thus each invocation moves the row upward by 2 px; eight steps yield 16 px total.
- **Confirmed pause:** with the countdown still nonzero, `0x800201D4` returns status 1 before normalization / parser `0x8001F1CC` (`0x800202A0–0x800202B8`). The renderer still refreshes the active packets, so the movement is presented progressively rather than by rewriting text.
- **Confirmed layer scope:** `0x8001E880` adds child+0x12 to the local Y of every active glyph SPRT in that child row. Previously rendered speaker/name glyphs move together with the lower dialogue.
- **Conclusion:** the reported “upper name being erased” is statically explained as a whole-child upward scroll when the lower text advances beyond the 47-pixel threshold, not as the lower line overwriting the name.
- **Separate mechanism:** 70-packet ring wrap remains real but the supplied screenshot is about 60 ordinary glyphs, below the ring limit; it is not the primary explanation for this effect.
- **Open:** exact background/dialogue-panel sprite bounds and OT ordering, to identify where the upward-moving name is covered/leaves the panel. No game/user assets changed.

## 2026-12-14 text geometry confirms fourth-line scroll trigger

- **Confirmed context constants:** Resource120 initializer gets `a1=a2=0`; `CTX+0x24=0` (left margin), `CTX+0x26=0x140` (right edge 320), `CTX+0x28=0x10` (line pitch 16 px). Stores are at `0x80019478`, `0x800194A8`, `0x800194B0`.
- **Confirmed slot arithmetic:** slot 0 starts Y=19, threshold66; slot 1 starts Y=180, threshold227. With pitch16, both produce three non-scrolling line positions and a fourth at Y=67/228, which exceeds threshold by 1 px.
- **Confirmed wrap interaction:** a long line crossing the 320-pixel `CTX+0x26` boundary triggers the same 16-pixel Y increment through `0x8001FE3C` from the glyph/space wrap path.
- **Confirmed scroll effect:** each scroll cycle subtracts 2 px eight times from child+0x12; all active SPRTs receive that shared Y displacement. The sprite layer moves upward by 16 px per cycle while text parsing is gated.
- **Inferred visual result:** a fourth line caused by a long lower row shifts the speaker name from Y=19 to 3, then -13 on the next cycle, clipping it above screen while lower dialogue remains. This is the primary geometric explanation for the symptom, but exact screenshot/runtime slot association is unverified.

## 2026-12-14 event-block image asset and reveal-pass distinction

- **Confirmed:** 0x800942F8 → 0x800775CC passes the selected event block's prefix byte 0 as a texture selector for block 2. 0x800775CC resolves an offset through the object's halfword table, prepares the selected image through 0x80015770, then loads a 20×200 image at VRAM X=0x388 (slot 0) or 0x39C (slot 1), Y=0x30, plus a 32×1 CLUT at X=0x380/0x3A0, Y=0xF8. Image source banks are double-buffered at G+0x530B4 / G+0x53834 using global selector 0x80097638.
- **Open semantic role:** the upload is confirmed but its use as a message panel/portrait/border is not. Find the SPRT with matching UV and CLUT before naming it.
- **Confirmed unrelated transition:** Resource-1 0x800776D0 is called from 0x80094F28 and 0x80095154. Its ten iterations expand a DR_AREA from centre 32×24 to full 320×240, while building a full-screen semi-transparent RGB 16/16/16 GP0 0x28 polygon and submitting one frame each step. This is a reveal/wipe transition, not the persistent message panel and not the progressive Event120 scroll.
- **Next:** map the uploaded image's UV/CLUT to the actual SPRT and determine its OT order versus the scrolling text. No game/user assets changed.

## 2026-12-14 progressive name clipping — numeric 2 px × 8 scroll sequence

- Each threshold event loads countdown 8; every scroll update reduces child+0x12 by 2 px and decrements the countdown. One complete cycle shifts all active SPRTs upward 16 px.
- Speaker SPRTs are 12×14. Starting at Y=19, slot0 speaker baselines after cycles are 19, 3, -13, -29. At -13 at most one scanline remains within screen Y>=0; at -29 the sprite is fully above the 320×240 DR_AREA. Slot1 is the same relative displacement from initial Y=180.
- A lower line that triggered at Y=67 moves to Y=51 after one cycle. The parser is paused only during the eight scroll ticks and then continues.
- **Inferred visual explanation:** the speaker/name is progressively clipped by the top edge because the entire child text layer scrolls; no explicit glyph erase routine is needed. This is statically derived, not a runtime capture.

## 2026-12-14 actor render-object DR_AREA distinguished from Event120 text clip

- Confirmed owner: Resource-1 function 0x8007915C selects an actor/unit record and a separate render object. The 116×144 DR_AREA target is an indexed record at render_object+0x8028+index*0x38, not a CTX+0x38 Event120 child row.
- Confirmed geometry: X = selected coordinate base + 0x0B; Y=0x10 for buffer selector 1, Y=0x100 (240+16) for selector 0; W=0x74 (116), H=0x90 (144). It is inserted at that object's OT bucket +0x3FFC.
- Confirmed companion page area: the same function inserts a full-page 320×240 DR_AREA at origin Y=0 (selector1) or Y=0xF0 (selector0) into the render object's base OT.
- Boundary: this is a per-actor render-object clip/viewport that tracks the active framebuffer page. Its visible subject is not yet identified; do not call it the dialogue panel. It is distinct from Event120 child draw-area state initialized to full-screen.
- Prefix image boundary: actor setup 0x8007915C also calls 0x800775CC with a unit-owned source table and prefix selector. It loads a 20×200 image and 32×1 CLUT into slot-specific VRAM coordinates; exact SPRT consumer and semantic role remain Open.
- No game/user assets changed.

## 2026-12-14 Event120 per-child clip order confirmed; atomic line-removal design recorded

- **Confirmed:** glyph SPRTs are inserted at the OT head; the child's E3/E4 DR_AREA packet is inserted at that same head afterwards. The DR_AREA therefore precedes that child's glyph SPRTs during OT traversal and can clip the whole glyph row.
- **Proposed, not implemented:** make each Event120 child's clip top equal to its initial line Y (slot 0: 19; slot 1: 180), preserving the bottom edge, and replace the 8×2 px animation with one 16 px update (countdown 1, step 16). This moves the speaker row above its clip while moving the first dialogue row onto the clip boundary.
- **Open before binary patch:** prove selected SPRT-copy Y alignment with the DR_AREA +0xF0 draw-page adjustment; identify a slot-local write site so other users of the shared CTX allocator are unaffected.
- No executable, overlay or user assets changed.

## 2026-12-14 Event120 control values confirmed; atomic movement alone does not evict the old row

- Original Resource-1 setup uses shared `s2=2` (`0x80092828`) and `s5=8` (`0x80092838`) for both Event120 slots. They are stored as per-slot step +0x0E and scroll-count seed +0x10.
- Candidate timing patch: `s2=16` and `s5=1`. The confirmed updater then subtracts 16 from child+0x12 once and reaches countdown zero, allowing the parser to resume in the same invocation.
- Original EPICA absolute words: `0x4C270: 0x24120002 → 0x24120010`; `0x4C280: 0x24150008 → 0x24150001`. This is a proposed patch map only; no binary bytes changed.
- Row positions after one 16px scroll: slot 0 `19,35,51,67 → 3,19,35,51`; slot 1 `180,196,212,228 → 164,180,196,212`.
- **Not complete yet:** the full-frame DR_AREA starts at Y=0, so the old first row at Y=3 remains inside that clip. Need a verified slot-local top clip/mask at Y=19 / Y=180; do not modify the common child allocator globally or reopen `0x800205A8–0x8002077C`.

## 2026-12-16 correction — exact Resource120 82-glyph block overruns the 70-packet child ring

- **Correction to 2026-12-14 screenshot count:** the earlier manual estimate counted only the visible/remnant speaker text and omitted the fact that normal spaces in translated text are encoded as glyph-producing custom marker `84 9F`. It is superseded.
- Exact `seed/0120.json` record `index: 2` is `Имперский солдат 2:\r\nПохоже, в этой деревне из Нейро-мехов\r\nесть только эти две машины`: line counts 19 + 37 + 26 = **82 glyph packets**.
- `tools/japanese/patch_ascii_compat.py` maps ordinary space to `84 9F`; the parser consumes it as a two-byte glyph, not the pen-only ASCII space branch. The exact kit encoder produces 167 bytes; the confirmed parser path yields 82 glyph packets and four CR/LF controls.
- Event120 slot allocations remain exactly 70 packets each: slot 0 `[0,70)`, slot 1 `[70,140)`. `0x800201D4` clamps active count to 70 while the packet cursor wraps within the selected child range; text X/Y persists independently.
- Packets 70–81 are `и две машины`; they reuse packet records 0–11, which previously contained `Имперский со`. This exactly accounts for the disappearing prefix. The 70-packet overwrite, not the vertical scroll, is the primary static explanation for this screenshot.
- The separate 47-pixel scroll trigger requires a fourth line here: the block has only two LF controls and the pen reaches the third baseline Y=51 from initial Y=19; slot-0 threshold is 66, line pitch 16. The dialogue lines also fit within the 320-pixel right boundary. The scroll remains a separate mechanism for longer content.
- **Candidate, not patched:** increase both Event120 per-child packet allocations from 70 to 96; total 192 records is within the descriptor's 288 draw-record pool. Audit all descriptor consumers before changing the allocation values. Shortening a string to <=70 glyph-producing characters is only a workaround.
- **Evidence boundary:** exact data/encoder/parser/allocation arithmetic is confirmed statically; no emulator frame capture was made. No binary or user asset changed.
- Full address-level analysis: `docs/RESOURCE120_PACKET_RING_OVERFLOW_2026-12-16.md`.

## 2026-12-18 — Event120 conditional in-loop glyph flush

- New technical note: `docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md`.
- **Confirmed:** Event120 context initialization sets `CTX+0x22=1` at `0x800194B8`. Generic `0x80020028 → 0x80020050` calls `0x8001EBDC` when this flag is 1, draining dirty glyph ranges after the wrapper's parser operation.
- **Confirmed:** Event120 repeat loop calls per-actor updater `0x80076AFC` twice per iteration at `0x80092724` and `0x80092764`. Its state-1 branch iterates up to `R+0x0A` actor-owned text entries and calls `0x80020028` at `0x80076C44`, passing the same Event120 context `G+0x142C`.
- **Open:** whether any of the six actor records has state `R+0x2B8=1` and nonzero text entry count during the user's opening combat dialogue. Queue overflow is therefore not established; flush is conditional on this actor state. Next trace producers/initializers for `+0x2B8`, `+0x0A`, `+0x0C`, `+0x2CA`.
- This finding supersedes the preceding broad inference that no in-loop flush route exists. No game files or assets changed and no patch was produced.

## 2026-12-18 — actor text constructor and Event120 same-context producer path

- Detailed checkpoint: `docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md`.
- **Confirmed:** `0x80077170` constructs actor records at `S=G+0x21E8+i*0x348`; Event120 updater `0x80076AFC` visits `R=S+8). The constructor writes descriptor pointer to `R+0x2B4`, state 1 to `R+0x2B8`, and per-entry child IDs to `R+0x2C2+j*2`.
- **Confirmed:** when actor state is 1, `0x80076AFC` loops descriptor count `D+0x0A), parses strings from `D+0x0C) via `0x80020028` with the same `CTX=G+0x142C`, updates child state through `0x800206DC`, then changes actor state to 2.
- **Confirmed:** original base EXE has eight JAL callsites to `0x80077170`: five state0 handler calls using descriptor `0x80069CC0`; one unit/status path using `0x80069CAC`; two calls from `0x8001E3E4` using `0x80069D10/0x80069D24`.
- **Confirmed indirect route:** main state8 handler `0x8001AC3C` dispatches through outer function table `0x8005A7B4); first table `0x8005A724) entry 5 (`0x8005A738`) targets `0x8001E3E4`. This callback creates two actor records and resets the actor cursor through `0x8001AEB4(1)` while global mode state is 8.
- **Open:** no evidence yet identifies which state1 descriptors are alive at the opening Resource120 scene. Trace global flags `0x80063AA8/0x80063AB6`, unit/status path conditions, and callback cursor/type before deciding whether actor text is actually competing with the dialogue.
- No executable, overlay, resource, seed, font, atlas, metrics or user asset changed. No patch produced.

## 2026-12-18 — constructor-gate global write audit

- Technical note: `docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md`.
- **Confirmed:** EXE startup `0x80012C00` clears global halfwords `0x80063AB6` (`0x80012C9C`) and `0x80063AA8` (`0x80012CA8`, delay slot).
- **Confirmed:** Resource3 `0x80071A64` performs a temporary mask of `0x80063AA8`: save original, write `value & 0x0FFF`, call `0x80070DBC`, restore original. These are not persistent writes.
- **Bounded negative result:** aligned scan of original EXE and Resource0–3 found no other persistent direct-immediate stores to `0x80063AA8`, and no Resource0–3 stores to `0x80063AB6`. Indirect pointers, DMA/controller input updates, callbacks, and other dynamic resources remain unexamined.
- Next: trace the input/service path or indirect pointer writes that populate the high bits; do not infer actor state in the opening Event120 from read sites alone. No game files changed and no patch produced.

## 2026-12-18 — Resource120 explicit opcode-2 flush ordering

- Technical note updated: `docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md`.
- **Confirmed raw sequence:** scenario 0 offsets `0x48,0x4C,0x50,0x54` contain opcode-`0x0A` text commands for indices 1–4; offset `0x58` contains opcode `0x02`.
- Opcode 2 maps to Resource-1 handler `0x80092F24`, which calls `0x80094458` at `0x80092F7C`. That helper calls `0x80020028` with empty NUL text pointer `0x8006C468`, selected child ID and `CTX=G+0x142C`; conditional upload/reset runs through `0x8001EBDC` because `CTX+0x22=1`.
- **Confirmed negative result:** the opcode-2 flush occurs after the contiguous text commands 1–4, not between text index 2 and index 3. This explicit script command is not the cause of the earlier intra-message overwrite. Actor-updater flush remains a separate conditional route.
- No game files changed and no patch produced.

## 2026-12-18 — expanded all-resource scan of actor-constructor gate words

- Updated technical note: `docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md`.
- Expanded aligned scan to all 702 extracted resources. Correct PS-X EXE payload mapping includes file offset `0x800`; only persistent direct stores to absolute `0x80063AB6` and `0x80063AA8` in the EXE are startup clears at `0x80012C9C` and `0x80012CA8`.
- Resource3 stores at `0x80071A84/0x80071A98` are the already-confirmed temporary mask/restore. Instruction-shaped hits in Resource28 and data banks 505/539/543 have no proven executable base-register/control-flow provenance; they are not accepted as setters.
- **Open:** computed-destination/bulk-copy/input/callback writes remain unexcluded. Next inspect startup memory-copy helpers called near `0x80012C00` and generic scenario commands that may change state flags. No game files changed and no patch produced.

## 2026-12-18 — correction: Event120 invokes the main render wrapper every repeat

- Updated technical note: `docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md`.
- **Confirmed:** Event120 repeat loop at `0x8009272C` calls `0x800929A0` on every iteration; `0x800929A0` calls `0x80019CE8` at `0x800929B0`. The earlier statement that this path ran only once before the loop is retracted.
- Base `0x80019CE8` refreshes CTX packets/callbacks via `0x8001E880`, then invokes `0x80012D80` and `0x80035250 → 0x80031690`.
- **Conditional flush candidate:** `0x80031690` invokes callback `[0x8006C270]` with `0x8001EBDC` when `byte[0x8006C276] >= 2). Runtime activation is unresolved because these addresses overlap Resource-1 text bytes under the current linear overlay mapping. Do not call this an active flush until the owner/mapping is resolved.
- Separate per-iteration callback dispatcher `0x80012D80 → 0x80012E94` remains to be mapped.
- No game files/assets modified; no patch produced.

## 2026-12-18 — confirmed per-render one-shot flush; retract 43-entry message overflow hypothesis

- Technical note updated: `docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md`.
- **Confirmed:** `0x8001E880` registers `0x8001EBDC` as one-shot callback via `0x80012F94` at `0x8001EB2C`; passes the saved CTX argument and flags 0. Registration stores status=1 in one of four 0x0C-byte descriptors at `0x80063A10`.
- **Confirmed:** each Event120 loop iteration calls `0x800929A0 → 0x80019CE8`; after `0x8001E880`, `0x80019CE8` calls `0x80012D80), which dispatches `0x80063A10` through `0x80012E94`. Dispatcher invokes status-bit0 callbacks, then clears status when bit1 is absent. Thus `0x8001EBDC(CTX)` drains the dirty glyph list before renderer backend submission.
- **Retract:** 84 parser fragments do not necessarily overflow the 43-entry queue; it is drained on each Event120 render iteration. A 44+ producer burst between successive drains is not shown.
- Focus returns to the independent 70-SPRT ring and exact cursor reset/persistence across consecutive Resource120 commands. No game files changed and no patch produced.

## 2026-12-18 — Resource120 scenario0 event-record selection and cumulative text load

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Confirmed:** opcode-0x0A handler 0x80092F98 passes command byte+1 as a1 and byte+2 as a2 to 0x800942F8. Resolver computes per-message record base G+0x14AC+24*a2, stores the text pointer at record+0, reads the child index at record+8 and passes it to 0x800206DC with shared CTX.
- Scenario0 uses second-byte indices 1,2,3,4 at offsets 0x48–0x57. Corresponding reference ZIP translated glyph counts are 41,82,54,100 (total 277). User's later four-line variant of index2 is 81, not the ZIP seed's 82.
- **Open:** the four per-message records' child-index ownership and reset/persistence of each event+0x12 packet cursor. The resolver's call to helper 0x800205A8 precedes storing the text pointer, and its state effects remain outside the prior allowed scope. Do not assume one shared ring or four independent rings yet.
- No game files changed and no patch produced.

## 2026-12-18 — correction to Resource120 scenario/text index mapping

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Confirmed:** opcode0x0A byte+1 selects a text pointer-table entry; byte+2 selects a separate event-state record. Resolver 0x800942F8 independently computes text pointer from a1 and event record base G+0x14AC+24*a2.
- User's tested block index2 is invoked by script3 command at Resource120 offset 0xAB, bytes 0A 02 05 00; it maps to event-state record5 (G+0x14AC+24*5).
- Scenario0 commands at offsets0x48/4C/50/54 select text indices0,1,0,0 and event-state records1,2,3,4. The earlier aggregate 277 glyph count is not the workload for scenario0; this is retracted.
- **Open:** child index at record5+8 and packet cursor at record5+0x12, plus reset/persistence policy. The implementation of 0x800205A8 remains excluded. No patch.

## 2026-12-18 — script event index 5 reaches the parser updater

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Confirmed:** opcode0x0A handler stores command byte+2 into interpreter+0x06 at 0x80093CA4–0x80093CAC. For script3 command 0A 02 05 00, this value is 5.
- **Confirmed:** updater 0x80093CE4 reads interpreter+0x06, computes event record G+0x14AC+24*5, and passes it to 0x800201D4. Resolver 0x800942F8 stores selected text pointer at that record+0 and reads child ID at record+8.
- **Confirmed auxiliary-image routing:** 0x800775CC receives event index5 and routes any nonzero index to the second VRAM image/CLUT target. This does not prove common child-row or cursor identity for all nonzero records.
- **Open:** record5+8 and record5+0x12 initialization remain dependent on excluded helper 0x800205A8. No patch.

## 2026-12-18 — parser packet cursor mechanics; event5 capacity boundary

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Confirmed:** 0x800201D4 selects row via event+8. If event+0x12 is -1, initializes it from child+0x02 and clears event+0x14/+0x16. After parsing, active packet count child+0x04 saturates at child+0x06; event+0x12 advances by glyph count and wraps to child+0x02 when reaching child+0x02+child+0x06.
- event+0x12 packet cursor is distinct from child+0x12 vertical-scroll displacement.
- **Confirmed 70 capacity only:** the two child rows allocated by Event120 setup calls 0x80092814 and 0x8009289C request 70 records each.
- **Open for user's actual block2:** script3 command 0A 02 05 00 selects event-state record5. Its child ID and capacity are not proven; resolver calls excluded 0x800205A8 and 0x80020734 before parser use. Do not assert this record has a 70-packet capacity yet.
- No game files changed and no patch produced.

## 2026-12-18 — confirmed overlapping child packet ranges in Event120

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Confirmed:** 0x800193C0 allocates auxiliary rows of 4 and 8 packets in the shared Event120 CTX; their IDs are stored at G+0x146C/+0x146E. On a fresh CTX their packet ranges are [0,4) and [4,12).
- Event120 setup 0x800927B8 calls 0x80081904 for auxiliary row146C, resets CTX+0x16 to zero at 0x80092804, then allocates two 70-record rows. Their ranges become [0,70) and [70,140). This creates an exact 12-record alias between auxiliary rows and Event120 first row.
- Event120 calls 0x800763E0 every iteration; it uses both auxiliary child IDs and updates them through 0x80020028 with the same CTX. 0x8001E880 renders all active child rows from the shared CTX+0x34 packet array.
- **Open:** target block2/event5 child ID and the auxiliary rows' active counts during the actual scene; excluded helper 0x800205A8 may still change child associations. Exact packet/OT refresh ordering remains to be verified.
- Candidate visual explanation for missing prefix up to 12 glyph records is Inferred only. No patch and no game-file changes.

## 2026-12-18 — auxiliary child row active-count and four-packet overwrite

- Technical doc updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Confirmed:** Event120 setup helper 0x80081904 parses string at 0x8007C134 into row G+0x146C. Original bytes are 46 1A A3 A6 44 1A A3 A6 22 00; only A3/A6 bytes create glyphs in 0x8001F1CC, exactly four. Child capacity is4, so active count=4.
- **Confirmed:** Event120 state=50 skips the state<32 update for row146C; the four packets remain active. Row146E is updated with static blank bytes 20 00 because state50 is not <5; parser count=0, so active count becomes0.
- **Confirmed:** 0x8001E880 traverses active child rows in descending outer order. On the fresh allocation path the final auxiliary row146C refresh rewrites XY fields in shared packet records0–3 after Event120 first-row refresh.
- **Inferred:** if event-state record5 resolves to packet base0, its first four glyphs are relocated to auxiliary coordinates. This can account for a short prefix loss but not all reported 11/12 glyphs.
- **Open:** record5+8 child-row ID still unresolved; no patch.

## 2026-12-18 — OT duplicate-insertion cycle consistency check

- Technical doc updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- Confirmed: 0x80033DA0 is addPrim: writes old OT head low24 into primitive tag and then makes primitive pointer the new head. No de-dup/unlink.
- Confirmed: 0x8001E880 uses one saved OT head pointer for glyph packets and DR_AREA of every active child row.
- Conditional consequence: if the target event5 child and auxiliary child146C both use packet base0 and are both active, the same P0–P3 addresses are inserted twice into one OT; the exact link operation creates a cycle. A toy simulation of the exact 24-bit link arithmetic reproduces the cycle.
- Consistency boundary: such a cycle may prevent normal GPU linked-list DMA termination, whereas user reports the game still renders. Therefore this is not accepted as the final cause; one of the premise conditions or backend assumptions must be tested. Event5 child ID, aux active status in the precise scene, OT rebuild/removal and actual DMA traversal remain Open.
- No game files changed and no patch produced.

## 2026-12-18 — correction: Resource120 block2 is event record0; auxiliary packet alias/OT cycle withdrawn

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- Opcode 0x0A reads args after the opcode. Scenario0+0x4C 0A 01 02 00 means actor1, text block2, event-state0. Scenario3+0xAB 0A 02 05 00 means actor2, text block5, event-state0. Earlier claim that block2 selects event record5 is retracted.
- Actual block2 pointer is Resource120+0x1A2 (base table 0xE6 + relative offset 0xBC), prefix 00 00 01.
- Event120 setup allocates record0's initial child row capacity70 at packet base0; second row capacity70 at base70.
- **Critical allocator correction:** auxiliary rows created by 0x800193C0 have packet bases 250 and 254 because CTX+0x16=250 is written in delay slot 0x800193F4 before first allocation. Their ranges are [250,254) and [254,262), distinct from Event120 [0,70) and [70,140). CTX draw-record capacity is 288. Child-row IDs at G+146C/G+146E are not packet bases.
- **Retract:** previously documented 4-/12-packet alias, inferred visible-prefix overwrite through auxiliary rows, and conditional OT-cycle consequence. These were based on overlooking the 250 cursor initialization.
- **Open:** 0x800205A8 may alter record0+8 child assignment and/or record0+12 packet cursor; keep implementation range closed. Conditional 81-over-70 packet wrap remains to be verified against these post-resolver fields. No patch.

## 2026-12-18 — renderer packet-index de-dup verification

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Confirmed:** 0x8001E880 clears 256-byte visited-index bitmap per refresh; checks each packet index at 0x8001E9B4 and skips duplicate indices before XY writes/addPrim; marks used after first insertion at 0x8001EA50–0x8001EA58.
- Corrected allocation map from preceding commit: aux ranges [250,254), [254,262); Event120 ranges [0,70), [70,140). No alias exists. Retract previous aux overwrite/cycle hypothesis.
- User's block2 is script0 offset0x4C, command 0A 01 02 00. Interpreter pointer is already past opcode, so payload args are actor1, text block2, event index0.
- Next: reconstruct event record0+0x12 cursor state and reset between the sequential messages in script0. No patch.

## 2026-12-18 — correction: renderer visited map is 1024 bytes

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- 0x8001E880 clears 256 words from sp+0x414 down to sp+0x18, using word stores and -4 stride: 1024 bytes total.
- The per-index byte at sp+0x18+packet_index is checked/marked; 288 packet records fit safely.
- Retract “256-byte bitmap”; correct as 1024-byte byte-addressed first-writer map. No game files changed and no patch produced.

## 2026-12-18 — scenario command gating and sequential event-state reuse

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- Confirmed: interpreter 0x80092E5C consumes opcodes only when state+8 bit0 is set; common tail after command clears bit0. During opcode-0x0A message state3, updater 0x80093CE4 continues parser work and re-arms bit0 only after parser returns -1 via common tail 0x800941CC.
- Scenario0 commands at +0x48/+0x4C/+0x50/+0x54 are consequently serialized, all using event-state index0. They reuse record0, but not simultaneously.
- Resolver re-calls 0x800205A8 on record0 before each new text pointer is stored. The helper's effect on record0+8 child association and record0+12 packet cursor is still Open; excluded range remains closed.
- Do not aggregate all four messages as one 81/82×4 glyph stream. 70-packet analysis applies per message until cross-message cursor persistence is proven. No patch.

## 2026-12-18 — ring overwrite refined: cursor reset not required

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- In 0x800201D4, cursor starts from child+2 only on event+12=-1, then advances by glyph count and wraps at child+2+capacity. After first use it remains inside the child range.
- For any in-range start and cap70, glyph71 reuses the starting packet for glyph1 of the current message. Thus 81 glyphs overwrite first11; 82 overwrite first12 independent of start cursor. Reset-to-base affects absolute packet index and pen reset, not the within-message wrap count.
- **Decisive open condition:** whether record0+8 still identifies initial capacity70 child after resolver's 0x800205A8 call. Cursor sentinel reset is secondary. Keep hidden implementation closed. No patch.

## 2026-12-18 — Event120 event-record cursor/child-ID writer census

- Technical doc updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Confirmed:** visible setup stores child-row ID into record0+8 at 0x80092820 and record1+8 at 0x800928AC. Resolver calls 0x800205A8 then reads selected record+8 at 0x800943E0.
- **Confirmed:** parser 0x800201D4 writes event+12 at 0x80020230 (sentinel initialization from child+2), 0x800204E8 (advance by glyph count), 0x80020510 (wrap to child+2). Child+12 is a different field: allocator initializes it at 0x8001FED8; scroll updates it at 0x8002029C.
- **Bounded negative:** aligned direct-store census over original EXE and Resource1 with 0x800205A8–0x8002077C omitted found no other direct Event120 record0+8/+12 writes in permitted paths.
- **Open:** excluded helper may still rebind the child ID or reset cursor; no assumption. No patch.

## 2026-12-18 — reference-ZIP encoder verification of translation glyph counts

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- Exact archived patch_ascii_compat.py and jp_text_tool.py extracted from the authoritative Library ZIP were run in a temporary directory; archived encode_game_text produced 167 bytes for both variants.
- User four-line text: 87 Unicode code points including six CR/LF bytes; exactly 81 glyph tokens (80 CP932 pairs + ASCII digit2).
- ZIP seed three-line text: 86 code points including four CR/LF bytes; exactly 82 glyph tokens (81 CP932 pairs + ASCII digit2).
- Custom 0x84 marker pairs for spaces and punctuation are glyph-producing. These counts independently confirm the 81/82 packet arithmetic. Row-capacity proof after resolver remains open; no patch.

## 2026-12-18 — renderer clip stays fixed during glyph scroll; ring does not hit next dialogue row

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Confirmed:** 0x8001E880 adds child+0x12 to each glyph SPRT Y (0x8001E9E4–0x8001E9F8), but builds DR_AREA separately from child+0x18/+0x1C (0x8001EAA8–0x8001EAF0). Only framebuffer page offset +0xF0 is applied to DR_AREA; text scroll does not move the clip.
- **Caller-side only:** Event120 passes rectangle-like (0,19,320,221) / (0,180,320,60) to excluded 0x8002077C; exact storage semantics remain Open.
- If slot0 top clip=19, speaker moves fromY19 toY3 and is clipped; next dialogue line movesY35→19.
- For 81 glyphs, 70-ring wraps and overwrites ordinals0–10 (speaker), not dialogue row ordinals19–40. Thus this ring alone cannot explain leading glyph loss in next visible dialogue row. Keep that user symptom unresolved; no patch.

## 2026-12-18 — original MIPS parser validates translated glyph count

- Updated technical note: `docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md`.
- Exact reference-ZIP encoder output for user's four-line text: 167 bytes, 80 CP932 double-byte tokens + ASCII digit `2` + 3 CRLF pairs = 81 glyphs. The original `0x8001F1CC` CP932 pair branch and ASCII single-byte lookup both call `0x8001EDF4`; LF and CR do not generate glyph packets. Literal ASCII space would be pen-only, but the ZIP patch encodes spaces as CP932 marker pairs `0x84 xx`, so they generate glyphs.
- Four line packet counts: 19/22/14/26. The 70-packet ring would overwrite current-message ordinals0–10 (speaker prefix), not next visible dialogue-row ordinals19–40. The reported first-visible-dialogue-row erasure is not explained by the ring alone and remains Open.
- No game files/assets changed; no patch produced.

## 2026-12-18 — correction: actor text descriptor pointers use signed ADDIU

- Technical note updated: `docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md`.
- **Correction:** `LUI 0x8006; ADDIU low=0x9CC0` resolves to `0x80059CC0`, not `0x80069CC0`; same correction for `0x80059CAC`, `0x80059D10), `0x80059D24`. All are inside the original EXE, at file offsets `0x4A4C0`, `0x4A4AC`, `0x4A510`, `0x4A524`.
- **Confirmed content:** `0x80059CC0` is a six-entry main menu descriptor (`部隊表, 全体ﾏｯﾌﾟ, ﾀｰﾝﾘｽﾄ, 作戦内容, ｼｽﾃﾑ, ｾｰブ`). `0x80059CAC) is a per-unit command menu descriptor whose text table varies among Move/Attack/Special/Info/Wait subsets. `0x80059D10/0x80059D24` are Save prompt and Yes/No entries.
- **Boundary:** shared Event120 actor updater can process these UI text records, but their active state and clip overlap in the user's opening scene are not proven. Shared CTX alone does not prove they erase dialogue glyphs. User's still-visible dialogue-row symptom remains Open.
- No game files/assets changed; no patch produced.

## 2026-12-18 — Event120 lifecycle hook caller audit (helper body kept closed)

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Confirmed:** Event120 setup calls 0x800205A8 with event-record pointers G+0x14AC and G+0x14C4 after allocating each 70-packet child row and before post-configuring via 0x80020734/0x8002077C.
- **Confirmed:** each opcode-0x0A resolver call 0x800942F8 computes selected event record, calls 0x800205A8(a0=ER), then stores new text pointer at ER+0 in delay slot; afterwards it reads ER+8 and calls 0x80020734. Scenario0 block1→2→3→4 reuses event record0 and passes size args 20→60→20→20 according to each block's prefix byte1.
- **Confirmed teardown:** 0x800926C8 calls 0x80092944 on exit; cleanup calls 0x800205A8 for both Event120 records, then calls 0x800205E0 on saved child IDs G+0x14B4/G+0x14CC to release rows.
- **Open:** helper effect on event+8 and event+0x12, child active count, pen/scroll and packet contents; semantics of size arg20/60. Keep helper body excluded. Visible-dialogue-row erasure remains unresolved; no patch.
- No game files/assets modified.

## 2026-12-18 — actual four-line text width excludes horizontal auto-wrap

- Technical doc updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- Reference ZIP's normal build passes RU_CP932_88_metrics.csv to apply_ru_font.py, which writes the 88 advances into ID5 and preserves the original 280 Latin metrics. ASCII '2' uses the original ID5 metric12; custom space/colon use2; game CTX+0x2A bias adds1 per glyph.
- **Confirmed line widths:** 118 / 121 / 82 / 156 px for the four user lines. Boundary is320px and wrap guard requires12px sprite cell, so no horizontal wrap can occur in this test.
- Three explicit CRLF pairs produce exactly four rows; fourth line Y67 is the only vertical threshold crossing. Visible-row glyph loss remains unresolved; no patch.
- No font BMP, metrics CSV or game data changed.

## 2026-12-18 — child translation semantics narrowed by 0x80020734 caller/consumer

- Technical doc updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Confirmed consumer:** 0x8001E880 reads child+0x10/+0x12 and adds them to every glyph packet's local X/Y before writing SPRT coordinates (0x8001E9E4–0x8001E9F8).
- **Confirmed caller values:** auxiliary row G+0x146C is passed to 0x80020734 with a0=41,a1=210 (0x80076814); another aux row gets X=0 and computed Y. Event120 initial rows get (60,0); each block resolver gets (20,0) or (60,0) depending on prefix byte1.
- **Inferred, not direct-store confirmed:** 0x80020734 sets child X/Y translation fields +0x10/+0x12. Its body remains within the excluded range. For block2, X=60 and Y=0; line width remains <=228 including full12px sprite cell, below 320.
- This provides a likely per-message Y-scroll reset at resolver time. Exact helper store and first-visible dialogue-row erasure remain Open. No patch.

## 2026-12-18 — Event120 page selector / double-buffer order

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- Confirmed: each Event120 iteration calls 0x80019CE8, which refreshes child SPRTs via 0x8001E880 (snapshots selector 0x8007019C), then calls 0x80012D80, then submits through 0x80035250.
- Confirmed: 0x80012D80 stores 1 to 0x80063ABC, immediately tests it and calls 0x800345F0 every normal invocation; flag clears after callback dispatch.
- Confirmed: 0x800345F0 updates old selector's display-start state via 0x800318CC, toggles 0x8007019C at 0x80034678, then rebuilds page environment with new selector via 0x80034570/0x80034460. The backend submit follows the toggle.
- Inferred candidate only: the OT references the pre-flip SPRT copy while environment changes to the post-flip selector. The two-copy mapping may intentionally compensate, so mismatch is not yet proven. Next inspect 0x80078100/104 values and per-copy local XY/UV from 0x8001EDF4.
- No game files/assets modified; no patch produced.

## 2026-12-18 — correction to page selector/global addresses

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Correction:** LUI 0x8007 plus signed displacement 0x819C resolves to 0x8006819C, not 0x8007019C. Likewise page-table accesses 0x8100/0x8104 resolve to 0x80068100/0x80068104; environment structures are 0x80068110/0x80068118/0x80068120/0x80068178/0x80068190.
- The page-flip ordering remains Confirmed, but page-table values and selected-SPRT-copy mapping must be reanalysed at corrected 0x8006xxxx addresses. The earlier 0x8007xxxx global labels are withdrawn.
- No game files/assets modified; no patch produced.

## 2026-12-18 — double-buffer page mapping confirmed; stale-copy theory withdrawn

- Technical note updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- **Confirmed initialization:** 0x80015E78/0x800190D4 set mode via 0x80034090(320,240,4,1) and page pairs via 0x80034A80(0,0,0,240): page0=(0,0), page1=(0,240); selector 0x8006819C starts at0.
- **Confirmed GPU environment:** 0x80034570/0x80034460 configure selected environment; 0x80031700→0x800321BC builds GP0 E3/E4 plus GP0 E5 drawing offset with 0x8003257C.
- **Confirmed sequence:** 0x800345F0 keeps old selector page displayed through GP1 DisplayStart opcode05, toggles selector, and configures the opposite page for drawing.
- **Confirmed mapping:** E880 selects copy0 and DR_AREA Y+240 when selector0; post-flip environment applies E5 Y=240, drawing copy0 into page1. Selector1 selects copy1/no DR_AREA offset; post-flip E5 Y=0 draws copy1 into page0.
- **Retract:** stale-copy/one-page mismatch hypothesis withdrawn; ping-pong buffer mapping is intentional. The visible first-dialogue-row glyph loss remains Open. No patch/game change.

## 2026-12-18 — Event120 side-panel graphics gated against interpreter flags

- Technical doc updated: docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.
- Event120 setup initializes interpreter state+8 to1. The seven stores in interpreter dispatch 0x80092E5C–0x80093CE4 only set/clear masks0x04 and0x02; no bit0x08 setter found. Scenario0 opcode0A sets bit0x04 and opcode02 clears it.
- 0x800929C8's side strips are left X16–56 or right X264–304; bit2 marker is 16×16 at X246/286. These do not overlap dialog horizontal span X60–216.
- Extra inner-side sprite path at 0x80092C64 is gated by flags&0x08; it is not enabled by the known scenario0 command stream. No external alias write has been globally excluded.
- This removes the known side panel paths as leading cause of visible-dialogue-row glyph loss; the symptom remains Open. No patch/game change.

## 2026-12-19 — Event120 resolver and auxiliary-row correction

- **Confirmed:** scenario0 command `0A 01 02 00` selects actor1, text block2, event-state record0.
- **Confirmed:** Event120 record0's child is allocated as the first 70-packet row at packet base0; 0x800205A8 preserves ER+0x08 and selects that same row, clears active count/Y translation, restores row geometry fields and sets ER+0x12=-1. The numeric child-slot value remains dynamic in ER+0x08; no literal slot ID is assumed.
- **Confirmed:** 0x80020734 directly stores a0/a1 to child+0x10/+0x12. Block2 sets (60,0).
- **Retraction:** the old four-active-auxiliary-glyph conclusion was based on unsigned ADDIU address arithmetic. 0x80081904 actually passes 0x8006C134 (NUL), so G+0x146C active count is reset to0; state50 skips its update. G+0x146E also has active count0. The auxiliary rows' packet ranges [250,254) and [254,262) remain disjoint from Event120 rows [0,70) and [70,140).
- The 81-glyph message can wrap the 70-record first row (indices0–10), but this still does not explain the missing start of the first dialogue line. The issue remains Open; next examine scroll threshold, DR_AREA/clip and per-child coordinates.
- Documentation only; no game binary, overlay, Resource120, translation, font, atlas, or build-kit file changed.

## 2026-12-19 — Exact Resource120 index2 prefix loss resolved for archived 82-glyph seed

- **Confirmed source input:** Library ZIP `seed/0120.json`, record2 has three lines and 82 glyph-generation tokens. This differs from the later four-line custom test with 81.
- **Confirmed widths:** 118/206/156 px; block2 X=60 and 12px cell guard keep widest row below 320, so no horizontal wrap.
- **Confirmed scroll logic:** record0 parameters threshold66, step2px, 8 ticks. Three rows at Y=19/35/51 do not scroll; fourth row at Y67 would trigger -16px.
- **Confirmed 70-ring effect:** Event120 record0 uses packet base0/capacity70. Tokens71–82 write records0–11 over tokens1–12. The exact overwritten prefix is `Имперский со`. First two rows use56 glyphs; row3 first14 fill the ring and last12 overwrite the prefix progressively.
- **81-token four-line variant:** row4 triggers scroll and only first11 glyphs `Имперский с` are overwritten by ring arithmetic. Keep this input distinct.
- **Ruled out as primary cause:** the 43-entry atlas-upload list is flushed each Event120 repeat before text tick by 0x929A0→0x763E0→blank 0x20028 wrapper→0x1EBDC; in fast mode there are at most four event glyph fragments per tick.
- **Updated diagnosis:** the exact disappearance of `Имперский со` is explained by packet-ring reuse for the archived three-line seed; no evidence here of auxiliary SPRT overlap or atlas-upload queue overflow.
- No executable, overlay, EPICA, Resource120, translation, font, texture, or kit change; documentation only.

## 2026-12-19 — Proportional Russian four-row text can overwrite row 2 during row 3

- User-confirmed condition: three explicit line breaks, four screen rows; earlier short 81-token example and archived seed are not the actual test string.
- **Confirmed metrics:** Russian Cyrillic metric advances are 4–9px before the +1 context bias (most common 5–6px ink/advance range); ordinary space is2px before bias. The 12px draw quad stays unchanged, and the wrap guard reserves that full 12px cell.
- **Confirmed horizontal budget:** block2 X offset60, clip right edge320, wrap guard12 => about248px of cumulative pen advance.
- **Estimated line capacity:** approximately39–43 Russian glyphs per full row versus about19 Japanese glyphs at original12px advance +1.
- **Confirmed ring/scroll separation:** record0 ring has70 packet slots; cursor advances across explicit newlines and wraps to base. Scroll changes child Y translation only; it does not change packet indices.
- **Derived condition:** row2 glyph1 at packet slot L1 is rewritten at global token L1+71, corresponding to row3 local position 71-L2. With row2 ~39–43 glyphs, this is row3 glyph28–32. For L2≈40 and L3≈40, about10 initial row2 glyphs are lost by end row3; row4 continues replacing the rest.
- The earlier 81-glyph four-row sample does not represent the user's reported full-width test and must not be used to rule out second-row ring overwrite.
- Exact per-row user text/count is absent from the reference archive; the worked 19/40/40/40 distribution is a model, not an asserted runtime dump.
- No game files/assets/code changed; docs-only update.

## 2026-12-19 — Event120 scroll cadence verified against original binary; atomic variant distinguished

- Re-extracted the original `SLPS_014.65` from the Library disc archive and verified SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- **Confirmed:** original Resource-1 sets scroll step=2 and count=8. In `0x800201D4`, each pending scroll call subtracts the step and decrements the count; while count remains nonzero, the updater returns before text parsing. The final step clears the counter and continues parsing in that same call.
- **Confirmed:** the optional atomic-scroll patch changes only Resource-1 immediates at offsets `0x26A70` and `0x26A80` from 2/8 to 16/1. It does not modify the EXE parser or the 70-slot packet ring.
- **Artifact check:** Library `EPICA_TRANSLATED.BIN` has 16/1 at these offsets; its accompanying report records the atomic patch as verified but `translated_records=0`. It is not proof of the exact EPICA used in the user's reported run.
- **Confirmed:** one custom `84 xx` CP932 marker generates one glyph packet; CR/LF advances/resets the text pen but consumes no packet slot. Event cursor `event+0x12` and screen-Y displacement `child+0x12` are separate fields.
- **Derived with estimated row widths:** for row2/row3 of about39–43 glyphs, row2 begins to be overwritten around row3 glyph28–32; approximately8–16 row2 glyphs are replaced by row3 completion. Row4 replaces the remainder after scrolling row2 to the top visible position.
- **Open:** exact user-tested four-row text/counts and identity of the precise runtime EPICA are absent from Library files. Do not report the estimates as exact runtime counts.
- No executable, EPICA, Resource120, translation, font, atlas, texture, or build-kit file was modified; documentation only.

## 2026-12-19 — Event120 renderer refresh precedes the next text-parser pass

- **Confirmed from original runner call order:** the repeat loop calls 0x800929A0 (0x800763E0 then 0x80019CE8) before it calls 0x80093CE4, which calls 0x800201D4.
- **Confirmed inside 0x80019CE8:** 0x8001E880 rebuilds active glyph SPRT copies and inserts OT primitives; 0x80012D80 dispatches the registered 0x8001EBDC glyph-upload callback; 0x80035250 enters the render-backend callback path. These steps precede the text updater in the same repeat iteration.
- **Confirmed:** text parsing therefore changes glyph records after the current iteration's SPRT refresh/backend path. The next repeat iteration refreshes from the updated records and dispatches the queued glyph upload. A replaced ring slot becomes visible on that next refresh, not retroactively in the already-prepared iteration.
- **Confirmed cadence bound:** the normal 0x80093CE4 branch calls 0x800201D4 once; the alternate branch at 0x80093E70–0x80093EC8 can call it up to four times before the next refresh.
- **Derived:** normal-path ring reuse can make an old glyph disappear progressively one slot per render iteration. This fits the reported gradual loss while row2 packet slots are reused; the exact four-row string and active normal/multi-pass branch are still unavailable.
- No game binary, EXE, Resource120, translation, font, atlas, texture, or build-kit file changed; docs only.

## 2026-12-19 — Actor updater uses separate child packet ranges; excludes it as dialogue-ring overwriter

- **Confirmed from original EXE:** CTX init clears CTX+0x16; context setup then calls 0x800193C0, which allocates auxiliary rows [250,254) and [254,262), leaving the allocator cursor at262.
- **Confirmed:** actor constructor 0x80077170 allocates each descriptor string as its own child row using glyph count from 0x8002084C; actor updater 0x80076AFC calls 0x80020028 with those per-entry child IDs from actor-record+0x2CA, not Event120 record0's child ID.
- **Concrete allocation:** main-menu descriptor 0x80059CC0 has six entries with 3/5/6/4/4/3 glyphs (25 total), root capacity0. If constructed after context setup and before Event120 resets the cursor, its child packet ranges are [262,265), [265,270), [270,276), [276,280), [280,284), [284,287).
- **Confirmed:** Event120 resets CTX+0x16 to0 at 0x80092804 and allocates its dialogue rows [0,70) and [70,140). This does not rewrite the earlier actor child rows' stored packet bases.
- **Confirmed:** 0x80076AFC is called once before Event120's repeat loop, then after the text tick each repeat. Its only 0x80020028 call is inside the actor-record state==1 branch; after its per-entry text processing, it sets state2. It has no second text-parser call in the rest of that function.
- **Conclusion:** the known actor-text updater cannot overwrite Event120 record0's 70 dialogue packets through its own child rows; shared CTX does not mean shared packet indices. It can still submit independent UI glyph sprites; exact screen geometry/state of every actor descriptor in the user's scene remains Open.
- No game files/assets/code changed; docs only.

## 2026-12-19 — Exact state-3 parser invocation count and scroll-stall return

- **Confirmed:** opcode 0A handler 0x80092F98 writes interpreter state code3; block2 command 0A 01 02 00 therefore enters the state-3 updater.
- **Confirmed:** 0x80093CE4 tests bit0x40 of the global 16-bit word at 0x80063AA8. If clear, it calls 0x800201D4 exactly once. If set, it calls once and loops up to three more times (maximum four), exiting early when the parser returns1.
- **Confirmed:** 0x800201D4 returns1 while the scroll counter remains nonzero, after one Y-step decrement and before any glyph parsing. When the final decrement reaches zero, it clears the scroll marker and continues into text parsing in that same call.
- **Derived cadence:** original 2px/8-step mode consumes seven parser calls doing scroll only; the eighth does the final scroll step and parses. Atomic 16px/1-step mode scrolls and parses in one call. In bit0x40 multi-pass mode, the final scroll call may be followed by up to three extra parse calls in the same repeat.
- **Visibility:** the text tick follows the current iteration's SPRT refresh; between one and four record changes become visible on the next renderer refresh. Total ring overwrite ordering does not change.
- **Open:** bit0x40's writer/meaning is unknown; no direct absolute store to 0x80063AA8 was located in the original EXE or Resource-1. Do not label it as a particular key or speed mode.
- No game files/assets/code changed; docs only.

## Correction — 0x80063AA8 has a confirmed startup zero store

- Re-read startup function 0x80012C40 in the original SLPS_014.65.
- **Confirmed:** delay slot 0x80012CA8 executes SH zero,0x3AA8(v0), with v0 established by LUI 0x8006 at0x80012CA0. This writes zero to the 16-bit word at 0x80063AA8 during startup.
- The same setup also clears 0x80063AAE at0x80012C94 and 0x80063AB6 at0x80012C9C.
- **Retraction:** the earlier statement that no direct static store to 0x80063AA8 had been identified was too broad.
- **Open:** later setter/indirect writer for bit0x40 remains unidentified. Do not infer the word stays zero at Event120 entry; do not identify bit0x40 as a key or speed mode.
- Helpers 0x80016DFC/0x80016E1C use a mask lookup table, but no link to 0x80063AA8 is proven until their callers' pointer arguments are traced.
- No game files/assets/code changed; docs only.

## Correction — state-3 multi-pass flag is controller port 0 Cross/X

- **Confirmed:** Event120's per-repeat render wrapper calls 0x80012D80 before text updater 0x80093CE4. Inside 0x80012D80, the controller-state decoder 0x80013190 is called with input structure 0x80063990 and pointer table 0x80053558; the first table entry is 0x80063AA8.
- **Confirmed:** digital controller ID0x41 takes the decode branch at 0x800131C4. The decoder forms its 16-bit state as ~((input[2]<<8)|input[3]) and writes active-high pressed bits to 0x80063AA8. The next pointer entry 0x80063AB6 receives newly pressed transition bits.
- **Confirmed byte mapping:** original input handler 0x8001C1C0 uses masks 0x1000/0x2000/0x4000/0x8000 as Up/Right/Down/Left in the high byte. With the game's byte swap, low-byte bit0x40 is bit6 of the second controller button-data byte.
- **Protocol mapping:** the standard digital pad's second button-data byte orders L2, R2, L1, R1, Triangle, Circle, Cross, Square; bit6 is Cross/X. All lines are active-low and the game decoder inverts them. Reference: https://www.gamesx.com/controldata/psxcont/psxcont.htm (controller data table, page3).
- **Conclusion:** state-3 parser checks of 0x80063AA8 & 0x40 mean Cross/X is held on controller port0. Not a D-pad direction. Without Cross it uses one parser call per repeat; while Cross is pressed it can use up to four calls, with scroll-in-progress return1 still breaking the loop.
- No game files/assets/code changed; docs only.

## 2026-12-19 — Cross fast mode emits up to four 0x84 marker glyphs per renderer interval

- **Confirmed from original normalizer 0x800201D4:** a lead byte in 0x80–0x9F reads one trail byte; except for Japanese 0x81 0x40, the fragment-stop flag is set. The 0x84 xx Russian marker therefore ends the fragment after exactly two source bytes.
- The next step calls CP932 parser 0x8001F1CC on this one-character fragment; the 0x84 xx branch calls glyph generator 0x8001EDF4 once. Thus each custom Cyrillic/space/punctuation marker pair produces one glyph packet per parser invocation.
- **Confirmed cadence:** state3 normal branch parses once/repeat when Cross is released; Cross-held branch parses up to four times/repeat, breaking early if any call returns1 during scroll. Parser runs after current SPRT refresh; next refresh consumes all changed packet records.
- **Derived:** for illustrative row lengths19/40/40/40, row2 replacement starts at row3 glyph31; 10 row2 packets are replaced by end of row3, remaining30 by row4 glyph30. Cross can produce up to four visible replacements per refresh interval outside scroll stalls; normal mode produces up to one.
- Original 8×2 scroll mode inserts seven no-glyph repeat intervals before fourth-row parsing resumes. Atomic 1×16 mode resumes parsing in the same call as the scroll.
- **Open:** exact per-row user token counts and whether Cross was held in the reported run.
- No game files/assets/code changed; docs only.

## 2026-12-19 — Refine row capacity from the saved Russian translation corpus

- Analysed all five translated seed files in the ID120 reference kit: 112 translated records, 256 nonempty lines.
- Applied actual 88-row metrics (66 Cyrillic +22 custom marker aliases), +1 context bias, and preserved ID5 default12px for raw ASCII quotes/digits.
- **Measured corpus:** 4,271 glyph tokens; effective weighted mean5.94px/token overall, 5.90px on lines >=20 glyphs, 5.86px on lines >=30 glyphs.
- Of33 corpus lines with >=30 glyphs, examples include41 glyphs/240px (fits the 248px budget) and42 glyphs/253–257px (too wide; 40 fit for those compositions).
- **Updated estimate:** a full-width Russian row typically carries about40–42 tokens. This is a sample-based estimate, not the user's exact runtime count; widths vary by character mix.
- For L2/L3=40–42, first row2 slot is replaced around row3 glyph29–31; by row3 completion about10–14 row2 slots are replaced; row4 erases the remainder around glyph28–30.
- All available archived kit variants inspected share the same old three-line/two-break seed for ID120 index2. None contains the user's reported three-break/four-row string.
- Cross/X held can generate up to four marker glyphs per renderer interval; released generates one (except scroll stall). This affects visual rate, not ring slot order.
- No game files/assets/code changed; docs only.

## 2026-12-19 — Fixed clip vs scrolling glyph layer: clip is not a selective row-prefix eraser

- **Confirmed in original 0x8001F1CC:** LF resets penX to CTX+0x24 and advances penY by CTX+0x28=16 at0x8001F34C–0x8001F364. It does not call the glyph constructor; CR also consumes no glyph packet.
- **Confirmed in renderer 0x8001E880:** child+0x10/+0x12 are added to each glyph packet's local XY before SPRT write; DR_AREA is constructed separately from child+0x18/+0x1C and does not receive child+0x12.
- **Conclusion:** the child glyph layer scrolls inside a stationary clip. The clip can reveal/hide full vertical rows as they move across its boundary, but does not mutate packet indices or selectively erase the first horizontal glyphs in row2.
- Record0 setup caller supplies (0,19,320,221) to helper0x8002077C. Its store semantics are not reopened; do not claim exact clip-edge mapping solely from caller arguments.
- Combined sequence: row pen origins19/35/51/67; row2 packets begin to be reused near row3 glyph29–31 for L2=40–42; 10–14 leading row2 slots replaced by row3 completion; row4 threshold atY67 scrolls row2 toY19, then ring overwrites the remainder around row4 glyph28–30.
- This clip audit does not replace the ring diagnosis; it explains which vertically shifted row is visible while packet reuse explains the missing leading characters.
- No game files/assets/code changed; docs only.

## 2026-12-19 — Active-child renderer traversal keeps child packet ranges independent

- **Confirmed:** 0x8001E644 initializes a fixed CTX child-list table; 0x8001FE88 allocates a child descriptor with its own packet base (+0x02), active count (+0x04), and capacity (+0x06), while separately recording child-slot mapping in list-entry+0x16.
- **Confirmed:** 0x8001E880 scans active-list entries from last to first, skips -1 mappings, resolves each child descriptor, and renders from that descriptor's own packet base and active count. List order/child ID is not a packet index.
- **Confirmed:** 0x80033DA0 prepends each new SPRT/DR_AREA to the common OT bucket; it does not de-duplicate or rewrite glyph data. Child order affects primitive ordering, not which packet records a child owns.
- Event120 block2 dialog row remains [0,70); second Event120 row [70,140); aux rows [250,262); actor text rows allocated after aux reservations start at index262 or later, until Event120 resets only the allocator cursor. Earlier actor child descriptors retain their stored high packet bases.
- **Conclusion:** active-child traversal cannot make known actor-text child rows rewrite the dialogue's 70 packet records. It may affect overlay order if an independent child is geometrically overlapping, but the exact active actor children/rectangles in the user's run remain Open.
- No game files/assets/code changed; docs only.

## 2026-12-19 — CR/LF controls preserve Event120 packet cursor; four-row ordinal matrix checked

- **Confirmed:** original 0x8001F1CC initializes glyph count0 and increments it only in branches that call 0x8001EDF4 (CP932 double-byte marker or single-byte glyph). LF at0x8001F34C–0x8001F364 resets penX and advances penY by CTX+0x28=16, returning no glyph. CR is non-glyph control and also returns no glyph.
- **Confirmed:** original 0x800201D4 advances event+0x12 by the returned glyph count after CP932 parse; cursor is initialized only on -1 sentinel and wraps only at child range end. 0x8001F1CC has no event pointer and cannot reset event+0x12 at CR/LF.
- **Conclusion:** all four explicit rows continue through one 70-slot packet ring; line breaks affect pen X/Y but do not reset packet indexing.
- With conditional L1=19 and corpus-based L2/L3=40–42: first row2 slot is replaced at global glyph90; local row3 position29–31; by row3 completion10–14 row2 packet slots are replaced; row4 erases the remainder around glyph28–30.
- This is a parameterized model, not an exact user-text count. The exact four-row text remains absent from Library reference inputs.
- No game files/assets/code changed; docs only.

## Current consolidated state — 2026-12-19 (later corrections supersede earlier entries)

**Confirmed**
- Resource120 scenario0 offset0x4C command 0A 01 02 00 selects block2/event-state record0. It is not record5. Record0's child has packet base0/capacity70 [0,70); 0x800205A8 preserves the child ID and sets event+0x12=-1.
- event+0x12 is the glyph packet cursor; child+0x12 is the screen-Y offset. The ring cursor advances only by the glyph count returned from 0x8001F1CC and wraps at the 70-slot boundary.
- Each custom 84 xx Russian marker is one glyph packet. CR/LF produces no glyph and does not reset or advance event+0x12; LF resets penX and advances penY by16.
- Row origins for three explicit breaks are19/35/51/67. Row4 crosses threshold66. Original scroll2×8 has seven scroll-only calls then parses on the eighth; atomic scroll16×1 scrolls and parses in one call. DR_AREA uses separate clip fields and is not translated with the glyph layer.
- Render refresh/backend precedes the text updater. Cross/X released produces one marker parse per repeat; Cross/X held up to four, except a scroll-in-progress return1 breaks the loop.
- Known packet ranges are dialog [0,70), second Event120 row [70,140), auxiliaries [250,262), and actor rows >=262 after auxiliary reservations. Actor updater uses separate child IDs and does not write dialogue packet slots.

**Derived, exact input unavailable**
- The saved Russian seed corpus has 4,271 counted glyphs; long-line weighted effective advance is5.86px, suggesting about40–42 tokens in a full row within the248px pen budget.
- For L2/L3=40–42, first row2 slot is replaced around row3 glyph29–31; about10–14 row2 slots are replaced by row3 completion; row4 erases the remainder around glyph28–30. If speaker row L1=19, first row2 replacement is global glyph90.
- The four-row user input and exact counts are not present in the Library archives. This is a supported mechanism/model, not a byte-exact runtime trace.

**Retractions / superseded**
- Block2 does not use event record5; the old script3/record5 interpretation was wrong.
- Auxiliary rows do not overlap dialog packets; the four-active-packet / first-12-alias / OT-cycle explanation is false.
- Stale double-buffer phase mismatch is false.
- 43-entry atlas queue overflow is not the observed cause; it drains each render iteration.
- The 81-token four-row sample is not the user's full-width test; archived 82-token seed is a distinct 3-row reference.
- State3 bit0x40 is controller0 Cross/X, not an unexplained/D-pad flag.
- Actor rows sharing CTX does not imply shared packet indices.

**Open**
- Exact four-row text/per-line token counts and the identity of the precise runtime EPICA are unavailable.
- Whether Cross was held in the reported run is unknown; it changes deletion pace, not ring slot order.
- Geometric overlay from some other independently active child is not globally excluded; runtime child rectangles are unavailable.
- 0x8002077C internal clip-field stores remain closed; do not infer exact clip edges from caller arguments alone.

No game code or assets changed. This checkpoint is documentation-only; prior dated entries remain as historical research with the corrections above controlling.

## 2026-12-19 — One 70-ring slot replaces both draw coordinates and atlas glyph image

- **Confirmed in 0x800201D4:** the event cursor is multiplied by44 and added to CTX+0x34; the result is stored as manager+0x04 current draw-record pointer. The same cursor is written as the start of the pending atlas-upload range.
- **Confirmed in 0x8001EDF4:** the selected glyph bitmap is staged through manager+0x08 (84 bytes/glyph); the current CTX pen X/Y are stored to draw-record+0/+2; manager+0x04 advances by44 bytes.
- **Confirmed in 0x8001EBDC:** uploader maps each queued start slot to atlas VRAM coordinates using quotient/remainder by18 and uploads the staged glyph data at 84 bytes/glyph. Thus the same ring slot selects its draw record and atlas tile.
- **Confirmed in 0x8001E880:** renderer reads draw-record local X/Y, adds child translation, writes selected SPRT copy at+8/+A and inserts it into OT. Renderer refresh precedes the text parser; next refresh consumes the replaced record, after the next atlas upload has been dispatched.
- **Conclusion:** ring wrap replaces both the old glyph's position record and bitmap tile. The new row3/row4 glyph appears at its later pen coordinates using the reused slot; the old row2 symbol disappears because its draw record and texture cell have been reassigned, not because of alpha fade or direct erase.
- Exact user-test lost-glyph count remains dependent on unavailable four-row text; use formula/range only.
- No game files/assets/code changed; docs only.

## 2026-12-19 — Screenshot inventory confirms only the old three-row index-2 reference

- Visually inspected saved screenshot images and the two screenshot archives in Library.
- Screenshot_5.webp and Screenshot_14.webp show the old three-row/two-break index-2 text (speaker plus two dialogue rows), not the user-reported four-row/three-break test.
- Screenshot_23.webp shows a separate two-row dialogue with overlaid glyphs; it does not depict the target block2 line sequence or the row3-to-row4 transition.
- Screenshot_13/21/22 are glyph/sample-sheet previews; Screenshot_.zip contains menu shots; Screenshot_20.zip contains a pixel-glyph close-up. None supplies the exact four-row text or runtime sequence.
- **Conclusion:** the exact tested per-line lengths remain unavailable. Do not assign the archived three-row text or 81-token example to the user's test; continue to use L2/L3 formulas and corpus-based bounds only.
- No game files/assets/code changed; docs only.

## 2026-12-19 — Native port project bootstrap created

- Corrected the project direction: EsVb is a native PS1 static-recompilation/port workspace; code and port project files are allowed to change. The translation-tool reference kits and original disc inputs remain untouched.
- Verified original Library source archive contents: four loose files (SLPS_014.65, EPICA.BIN, STELLA.XA, SYSTEM.CNF), not a sector-accurate BIN/CUE disc image.
- Verified PS-X EXE SHA-256 c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a, load 0x80010000, entry 0x80042D24, text size 0x54000, header stack 0x801FFFF0.
- SYSTEM.CNF confirms BOOT target SLPS_014.65 and separately lists STACK=801fff00; the difference from the EXE header stack remains an explicit open startup/Exec detail, not silently normalized.
- Verified 663 unique in-range direct JAL targets plus the EXE entry (664 first-pass seeds total). Added a reproducible local generator with exact-reference SHA/header checks and 3 passing unit tests.
- Added root game-project CMake/TOML, progressive symbols for confirmed EXE functions, pinned PSXRecomp submodule at b55dd44151ba76cc5c2d8ba8ee32cec34e527300, and bootstrap documentation. UI, netplay and rewind are disabled in the initial target; overlay capture/cache remains enabled.
- No translation tools, EPICA/EXE/XA binary, fonts, textures, or ZIP references were modified. The source inputs/, generated C, build outputs and seed output remain local/ignored.
- Open: full sector-accurate disc CUE/BIN is absent from the available loose-file ZIP; therefore no runtime boot/playability claim yet. The dynamic EPICA overlay map and Resource-1 load region still need runtime capture/validation against 0x8006BDB8.
- Next: initialize/build the pinned framework, generate the static game C from the verified EXE, then trace BIOS Exec startup to resolve the stack discrepancy before first boot. Capture the first runtime-loaded EPICA overlays and compare them with the existing Resource-1 map.

## 2026-12-19 — BOOT stack source resolved and generator hardened

- Confirmed the source archive byte-for-byte: SYSTEM.CNF is 68 bytes and contains BOOT=cdrom:\\SLPS_014.65;1, TCB=4, EVENT=16, STACK=801fff00. The PS-X EXE has s_addr (offset 0x30)=0x801FFFF0 and s_size (offset 0x34)=0. Its computed EXE initial stack value is 0x801FFFF0, but that is not the BOOT stack selected by BIOS.
- Confirmed from the PlayStation Operating System manual and PS-X EXE format references: SYSTEM.CNF STACK is the stack pointer when the BOOT file starts, and the BIOS uses that value instead of the boot EXE stack fields. The title's actual boot SP is therefore 0x801FFF00.
- Corrected root game.toml stack_base from 0x801FFFF0 to 0x801FFF00. This field is explicit to avoid the framework's EXE-only default path.
- Audited pinned PSXRecomp header parsing: its PS1ExeHeader names offset 0x34 initial_fp and 0x38 stack_base, while the PS-X EXE layout has s_size at 0x34 and the Exec register-shunt area at 0x38-0x4B. Config auto-read reads the shunt area as stack_base and falls back to 0x801FFFF0 when it is zero. No framework source is changed yet; the game config override avoids that path for this title.
- Updated tools/port/generate_seeds.py to validate the paired SYSTEM.CNF BOOT/STACK and record both EXE and boot stack values in its generated seed-file header. Added 4 tests for EXE s_addr/s_size, CNF parsing, first-duplicate-key precedence, and reference CNF validation; all 7 seed-generator tests pass.
- Next: trace the BIOS Exec register setup / initial CPU state in the pinned framework and compare the startup SP with 0x801FFF00; then continue into the EPICA overlay loader and runtime capture.

## 2026-12-19 — BootEntry stack override and InitHeap call proved

- Independently decoded original EXE bytes at 0x80042D24. BIOS enters with SYSTEM.CNF STACK=0x801FFF00, but BootEntry immediately computes and installs $sp=0x801FFFF8 from RAM-size constant 0x00200000 minus 8, OR KSEG0.
- Confirmed RAM constants: [0x80053544]=0x00200000 and [0x80053548]=0x00008000. BootEntry computes InitHeap arguments: A0=0x8006BDBC after the JAL delay slot, A1=0x0018C240; heap end is 0x801F7FFC.
- Confirmed 0x80042EA4 is a three-instruction A0:39 BIOS thunk (T2=0xA0; JR T2; delay slot T1=0x39), called by BootEntry. BIOS A0:39 is InitHeap(addr,size).
- BootEntry first clears [0x80063968,0x8006BDB8), exactly 0x8450 bytes. Semantic ownership remains Open; the PS-X EXE BSS fields are zero, so it is not labelled a standard header-declared BSS clear.
- After InitHeap and RA restore, BootEntry calls 0x80012B14. That routine has a 32-byte frame and 18 ordered direct call targets recorded in docs/BOOT_SP_TRACE_2026-12-19.md. No speculative function names are assigned to those targets yet.
- **Inferred:** excluding the top 0x8000 bytes from the heap is consistent with a reserved stack/system area; validate its consumers before asserting the purpose.
- Next: reverse 0x80012B14 and its callees, then trace the first EPICA load and overlay-window boundary.

## 2026-12-19 — Boot callback queues and stack-pattern fill decoded

- Decoded BIOS thunks inside 0x80012B14: 0x8002FBD0 = A0:9F SetMem, called with 2; 0x8002FBF0 = B0:5B ChangeClearPAD, called with 0. 0x8002FC00 returns the live SP in V0; BootInitialization stores the value in global 0x8006398C.
- Identified two four-entry callback queues at 0x800639E0 and 0x80063A10. Each entry is 12 bytes: callback, argument, state. Added confirmed register/remove/dispatch names for the respective routines and the callback pump at 0x80013AE4.
- State bit 0 gates dispatch. Bit 1 retains the entry after dispatch: registration writes state 1 (one-shot) or 3 (persistent). Removal compares callback pointer and clears the state word.
- 0x80013088 clears state fields in both queues, passes 0x80013AE4 into the method table, then writes repeating ASCII "SNEO" from 0x801F8000 up to $sp-8. At current SP 0x801FFFF8 that is [0x801F8000,0x801FFFF0), length 0x7FF0.
- The upper 32 KiB region is therefore demonstrably used by the game's startup as a pattern-filled stack region, not merely an uninitialized abstract reserve. The purpose of the marker remains Inferred/Open pending later readers.
- 0x800422C4, reached through the method table, resets I_MASK, acknowledges I_STAT and writes 0x33333333 to DPCR; it also populates method-table slot +0x14 with a callback pump pointer. The method table's higher-level subsystem name remains Open.
- Next: find all registrations/consumers for both callback queues and all later readers of SNEO, then follow the first EPICA resource load.

## 2026-12-19 — Queue B linked to deferred glyph upload

- Corrected 0x80012E94's label: it is a generic four-record queue dispatcher whose table base is supplied in A0. Queue A=0x800639E0 and Queue B=0x80063A10.
- Confirmed the glyph renderer at 0x8001EB2C registers callback 0x8001EBDC (UploadGlyphAtlasRanges) into Queue B through 0x80012F94. A2=0 selects state 1, so this is a one-shot deferred glyph-upload callback; its callback argument comes from 0x45C(sp).
- Confirmed 0x80012D80 calls the generic dispatcher with A0=0x80063A10 on its gated path. It has 17 direct JAL call sites in the main EXE; multiple call sites immediately follow 0x8001E880 (RefreshTextChildSprites), including 0x80019D3C, 0x8002A22C, 0x8002A9E0, 0x8002B540, 0x8002B5CC, 0x8002D588, 0x8002DBD8, 0x8002DCC0, 0x8002E24C, 0x8002EB2C and 0x8002EC30.
- Confirmed two persistent Queue-A registrations from 0x80014404 and 0x800144C0: callback 0x80013F88, argument zero, A2=1 -> state 3. The callback's semantic role remains Open.
- Next: reverse Queue-A callback 0x80013F88 and the Queue-B pump gate/state at 0x80063ABC, then trace how the glyph callback argument is produced by the 0x8001EB2C caller.

## 2026-12-19 — Glyph upload run-list producer decoded

- Reversed the descriptor constructor 0x8001E548: context is 0xC4 bytes; descriptor+0x34 is 44 bytes × child count; descriptor+0x38 is 64 bytes × record count; descriptor+0x3C is 84 bytes × glyph count.
- Context+4 is the current 44-byte child-record output cursor (set to descriptor+0x34 before parsing); context+8 is the 84-byte source buffer cursor; +0xC is its end pointer; +0x10 is glyph/placement state; +0x14 counts 16-bit run-list elements; +0x18 stores (startIndex,glyphCount) halfword pairs.
- Corrected prior count wording: context+0x14 counts halfwords, not run pairs. It is increased by 2 per completed pair. The initializer clears 64 halfwords, i.e. room for 32 pairs.
- Confirmed two run-pair producers: 0x80020050 and 0x800201D4. Both append a starting glyph index, call parser 0x8001F1CC, then append its returned decoded-glyph count. This explains the pair shape consumed by UploadGlyphAtlasRanges.
- Confirmed 0x8001EDF4 produces an 84-byte glyph tile and a 44-byte child record; source and child cursors advance by 84 and 44 bytes respectively.
- Confirmed the upload callback uses 3 VRAM words (=12 pixels) width and 14 rows per glyph, exactly 84 bytes at 4 bpp. Runs are split at the 18-slot atlas-row boundary before calling LoadImage (0x80031348).
- Next: trace which custom text controls create distinct run pairs, and reverse callback 0x80013F88 plus the Queue-B gate at 0x80063ABC.

## 2026-12-19 — Correction: dispatcher/pump addresses rechecked against raw instructions

- **Retraction:** the earlier callback note's attribution of 0x80012E94 as the generic dispatcher, 0x80013AE4 as the Queue-A pump, and 0x80012D80 as the Queue-B pump is incorrect. The earlier statement that 0x80012D80 drains Queue B immediately after RefreshTextChildSprites is withdrawn.
- Confirmed generic dispatcher entry is 0x80012EC0. It checks suppression byte 0x80063AA0, then walks four 12-byte records at the A0 table base and uses state bits 0/1 to call and retain/clear entries.
- 0x80012E94 is a shared 32-byte-frame exit epilogue: increments 0x80053550, restores RA/S1/S0 from +0x18/+0x14/+0x10, adds 0x20 to SP, returns. It ignores A0.
- 0x80013AE4 is a NOP entry in the delay slot after JR RA at 0x80013AE0; it falls through to JR RA at 0x80013AE8. The boot setup passes this empty stub through an indirect method-table call; it is not Queue-A dispatch.
- 0x80012D80 is a tail-cleanup entry reached by 17 direct JAL call sites, including the post-RefreshTextChildSprites call at 0x80019D68. It runs 0x80041ED4 and 0x80042224, then restores a 48-byte frame. It does not dispatch Queue B.
- A separate function begins at 0x80012DAC. It polls 0x80041F10/0x8003109C, uses transient halfword 0x80063ABC, may call 0x800345F0, and exits through 0x80012E94. The Queue-B base written into A0 in its delay slot is ignored by that epilogue.
- Queue registration facts remain intact: 0x8001EB2C registers UploadGlyphAtlasRanges (0x8001EBDC) into Queue B with a descriptor argument and state 1. The dispatcher caller/path remains **Open**; a static scan found no direct JAL, jump, branch or in-image materialized address to 0x80012EC0.
- Next: trace the indirect method-table at 0x80062E84/0x80062EA4 and IRQ/backend call paths, then find the actual caller of 0x80012EC0 before claiming the glyph callback is drained.

## 2026-12-19 — Restored correct callback dispatcher and queue pumps after raw-base recheck

- **Correction to 6abae46:** that commit's disassembly conclusions were wrong because the local instruction reader had used a shadowed RAM base and read shifted file offsets. Repeated the decode with EXE load base explicitly reset to 0x80010000.
- Confirmed 0x80012E94 is the generic four-entry dispatcher. 0x80012EC0 is only an internal ANDI instruction. A0 supplies the queue base; 0x80063AA0 suppresses the entire pass; state bit0 invokes, bit1 retains.
- Confirmed Queue A pump 0x80013AE4 calls 0x80012E94 with A0=0x800639E0, then increments 0x8005354C.
- Confirmed Queue B pump 0x80012D80 calls 0x80012E94 at 0x80012DF0 with A0=0x80063A10. It has 17 direct callers; 0x80019CE8 runs RefreshTextChildSprites (0x8001E880), 0x80014A98, then 0x80012D80. Thus the Queue-B one-shot glyph upload is serviced in the normal post-refresh pass.
- In the JAL delay slot 0x80012DF4, transient halfword 0x80063ABC is cleared before the generic dispatcher starts. The 0x63ABC latch is separate from the global queue-suppression byte at 0x63AA0.
- Confirmed 0x80013F88 is a real 64-byte-frame function, registered persistently in Queue A twice (0x80014404 and 0x800144C0). It reads state 0..26 from 0x80063AE4 and uses the 27-entry jump table at 0x8001002C; its high-level state domain remains open.
- Confirmed the second-level eight-slot registry: 0x800428C0 clears 0x80062EC4 and returns setter 0x80042984; 0x800422C4 installs that setter in object method slot +0x14; 0x800421C0 registers callback 0x80013AE4 at slot 4; 0x80042918 walks eight registry entries. The top-level IRQ/event invoking 0x80061E20[0] remains open.
- Next: trace the BIOS/IRQ source that invokes top-level callback table 0x80061E20, then reverse persistent Queue-A state switch 0x80013F88. Continue with the first EPICA load once callback timing/ownership is documented.

## 2026-12-19 — BIOS priority-1 interrupt chain recovered

- Confirmed raw C-vector thunks: 0x8002FF70 = C0:02 SysEnqIntRP; 0x8002FF80 = C0:03 SysDeqIntRP; 0x80042120 = C0:0A ChangeClearRCnt.
- 0x8002FDB4 constructs interrupt node at 0x80066730: link=0, function pointers at +4=0x8003FE64 and +8=0x8003FECC, reserved +0xC=0. Under a critical-section guard it dequeues (priority 1) then enqueues (priority 1) this exact node.
- 0x8002FE2C dequeues the same node at priority 1. 0x8002FD7C invokes that removal and clears 0x8006C174; wrapper 0x80041ED4 reaches 0x8002FD7C.
- Queue-B pump 0x80012D80 calls 0x80041ED4 at its start, so the node is removed before the Queue-B dispatcher 0x80012E94 runs.
- The eight-slot object callback registrar at 0x8004256C calls C0:0A ChangeClearRCnt for specific callback indices: index0→timer3 (plus B0:5B ChangeClearPAD), index4→timer0, index5→timer1, index6→timer2. This ties the eight-slot callback table to PAD/root-counter interrupt-clear policy.
- **Open:** the BIOS priority-chain order/contract for handler pointers 0x8003FE64/0x8003FECC, exact interrupt source invoking them, and re-install/re-enable timing after Queue B teardown.
- Next: trace the exact BIOS handler-pair contract and locate all reinsertion paths for node 0x80066730; then map interrupt sources to the 0x80061E20 callback-table indices.

## 2026-12-19 — Corrected BIOS node order and separated VBlank callback fanout from Queue A/B

- **Retraction:** Queue-B pump 0x80012D80 does not call 0x80041ED4 and does not remove the priority-1 node. Raw disassembly of 0x80012D80 shows only timing/helper calls and Queue-B dispatch via 0x80012E94. The only direct calls to 0x80041ED4 are 0x80012BC4, 0x80012C50 and 0x80012D58, all inside boot-initialization functions. Wrapper 0x80041ED4 calls 0x8002FD7C, which dequeues the node and clears 0x8006C174.
- Corrected BIOS SysEnqIntRP node layout using PSX-SPX: +0 is link; +4 is the SECOND function called only if the first returns V0!=0; +8 is the FIRST function. For node 0x80066730, 0x8003FECC runs first; 0x8003FE64 is conditional second. +0xC unused.
- Confirmed vtable method 0x8004256C writes callback pointers into 0x80061E20 and configures C0:0A: index0→timer3/VBlank (also B0:5B ChangeClearPAD), index4→timer0, index5→timer1, index6→timer2. Callback pointer non-null passes flag0; clearing it passes flag1, which BIOS docs define as automatic acknowledge + immediate exception return.
- Confirmed 0x800428C0 clears distinct subcallback table 0x80062EC4, resets 0x80062EE4, and registers fanout 0x80042918 into top-level slot0. It returns setter 0x80042984, stored into object vtable +0x14.
- Confirmed Boot 0x80013088 calls 0x800421C0 with callback 0x80013AE4 and subslot index4; 0x80042984 stores it in 0x80062EC4[4]. Fanout 0x80042918 increments 0x80062EE4 and calls all non-null subslots. Queue-A pump 0x80013AE4 dispatches table 0x800639E0 and increments 0x8005354C.
- **Open:** the base EXE has no separate direct reader of top-level table 0x80061E20 after its setter, so the exact BIOS/interrupt/overlay caller that invokes slot0 and fanout 0x80042918 remains unproven. Registration and VBlank association are confirmed; do not state the final ISR call chain yet.
- Next: trace external/BIOS callback invocation for 0x80061E20[0], inspect the two priority-chain handler bodies (0x8003FECC first, 0x8003FE64 conditional second), and map the dynamic users of root-counter slots 4–6.

## 2026-12-19 — Fixed-base EPICA code overlays made reproducible

- Verified EPICA.BIN directory: 768 little-endian {offset,size} slots, 702 nonzero payloads, one zero-size terminal entry (ID702 at 0x02BFC000), 65 empty slots. All nonzero payload ranges are in-bounds and non-overlapping.
- Resources 0–3 are four distinct code images mapped at 0x8006BDB8. Added tools/port/extract_epica_overlays.py with whole-archive identity gate, directory/range validation, per-resource offset/size/SHA checks, local-only extraction and JSON manifest. Local run extracted all four; every output hash matches the reference. The source archive and output blobs remain local/untracked under inputs/.
- Added five extractor tests covering directory parsing, valid terminal/empty records, directory overlap, out-of-bounds payload, overlapping payloads and archive identity rejection; all five pass.
- Aligned-word JAL census (candidate inventory, not reachability proof): Resource0 1,613 JAL / 312 unique targets / 404 intra-image / 1,189 boot-EXE / 20 other; Resource1 1,993 / 319 / 715 / 1,258 / 20; Resource2 757 / 183 / 94 / 483 / 180; Resource3 1,254 / 247 / 399 / 849 / 6.
- Confirmed seven direct overlay calls to main-EXE selector 0x800212D0: five in Resource1 (+0x03EAC, +0x18248, +0x18304, +0x19BDC, +0x19D28) and two in Resource3 (+0x09BE4, +0x0F1AC). Resource3 +0x09BE4 passes A0=lh(0x94(sp)), A1=0 after an alternate setup/wait path; the other six pass A1=1. Exact per-site instruction context is recorded in docs/EPICA_OVERLAY_INPUTS_2026-12-19.md.
- Next: reconstruct each overlay's callable entry roots from loader descriptors and same-image JAL evidence, then feed only identity-scoped roots into PSXRecomp overlay compilation. Keep same-base variants separate; unresolved code remains eligible for runtime capture/interpreter fallback.

## 2026-12-19 — EPICA resource-index loader and per-image Recompiler inputs recovered

- Reversed main-EXE wrapper 0x80014748: A0 indexes the halfword map at 0x800100B8 ([0,1,2,3]); it then calls raw EPICA loader 0x8001479C with resource ID and destination pointer. The base/end table at 0x80010000 was checked against the four explicit end addresses in the EXE.
- Exhaustively found all 21 direct JAL callers of the wrapper: 8 explicit ID0, 2 ID1, 3 ID2, 7 ID3 and one dynamic A0 site at 0x800275F4 that remains unassigned.
- Confirmed 16 unique overlay entry roots with explicit resource-load context and JR RA boundary in that resource's own bytes: ID0 six, ID1 one, ID2 two, ID3 seven. Root 0x800893EC is reached from two ID0 paths and is deduplicated.
- A further main-EXE call at 0x800176C4 targets 0x80096C50. It lies only inside Resource 1's interval and has a JR RA boundary, but its preceding load event was not proven; it remains a Resource-1 candidate. Total generated roots: 17 (16 confirmed + 1 candidate).
- Added tools/port/analyze_epica_overlay_loads.py and six tests. It checks EXE SHA/header, resource-index/base/end tables, all 21 wrapper callsites, A0 source words, overlay payload hashes, caller JALs and in-image function boundaries.
- The tool emits four image-specific seed lists, loader_manifest.json and four synthetic PS-X EXE analysis wrappers preserving raw payload bytes at 0x8006BDB8. These wrappers are Recompiler parser inputs only, not bootable replacements for the retail executable.
- Real-input local run validated 21 wrapper calls and wrote 17 seeds (ID0=6, ID1=2, ID2=2, ID3=7). All 11 port-tool tests pass.
- Open: run PSXRecomp --overlay code generation for each wrapper after framework build, then integrate the image-specific outputs with resource-ID-aware runtime dispatch. Actual compiler generation is not yet run; this container cannot clone/build the pinned framework. Keep runtime overlay cache/interpreter fallback enabled.

## 2026-12-19 — Dynamic-looking overlay loader call proven to be Resource 0

- Disassembled caller 0x800275A4 around wrapper JAL 0x800275F4. At 0x800275BC it executes addu s6,zero,zero, and at 0x800275C8 it copies s6 into a0; the loader call therefore passes index 0, not an inherited dynamic argument.
- After this load the same caller conditionally invokes Resource-0 entries 0x800811E0 (at 0x800276B4 and 0x80027748), 0x8008D484 (0x800276EC), and 0x800869C0 (0x8002785C). These entry roots were already byte-verified and are deduplicated; the new load path adds a second proven origin.
- Reclassified 0x800275F4 as explicit ID0, added both A0-provenance instructions to the analyzer's reference signature, and added the four post-load overlay calls to the root provenance list.
- All 21 direct loader-wrapper callsites now have statically proven IDs: ID0=9, ID1=2, ID2=3, ID3=7. No direct wrapper site remains unassigned. The unique seed total remains 17: ID0=6, ID1=2 (one candidate), ID2=2, ID3=7.
- Added a test that asserts the 0x800275F4 resource ID is 0 and its post-load roots retain the loader-call provenance. Local port-tool suite: 11 tests pass; the real Japanese EXE/EPICA run also passes.

## 2026-12-19 — EPICA overlays connected to PSXRecomp static variant compilation

- Rechecked the pinned PSXRecomp source at b55dd44151ba76cc5c2d8ba8ee32cec34e527300. Its compile_overlays.py --static input schema accepts four independent v3 overlay records with exact bytes and static_discovery_entry_pcs. The output is a dispatcher plus split C translation units, and the runtime validates each candidate against the live code-range CRC. This already resolves same-base variants; a project-specific resource-ID runtime dispatcher is unnecessary.
- Added tools/port/prepare_epica_overlay_captures.py. It validates the original PS-X EXE SHA/header, loader-manifest identity, all four payload sizes/hashes, and every entry's resource ID, image offset, alignment, direct-call evidence and preceding JR RA boundary. It emits four PSXRecomp v3 records using static discovery roots only; it deliberately does not invent executed_pcs or function_entry_pcs.
- Default static input contains 17 roots: ID0=6, ID1=2 (one candidate), ID2=2, ID3=7. The candidate can be excluded with --exclude-candidates.
- Ran the adapter against the original local EXE and EPICA payloads. It generated four records at load base 0x8006BDB8, with byte-for-byte payload identity and the above root counts.
- Added five portable unit tests. Full local port-tool suite: 16 tests pass.
- Updated root CMakeLists.txt to link generated/overlays/overlays_static.c through PSXRecomp's GAME_OVERLAY_STATIC_C hook; added the exact manual static compile command and input-generation workflow to docs/EPICA_OVERLAY_LOAD_ROOTS_2026-12-19.md.
- Not run: actual static code generation and final executable link. This environment still has no initialized/built pinned PSXRecomp submodule or psxrecomp-game binary. game.toml retains overlay cache/interpreter fallback until the static compile and runtime are verified.

## 2026-12-19 — Static EPICA variant dispatch path source-verified

- Confirmed at pinned PSXRecomp revision `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`: `static_discovery_entry_pcs` become validated static-discovery/function roots and are compiled; they need not be mislabeled as runtime-observed dispatch PCs.
- Confirmed the static compiler merges per-function variants from all captures into one dispatcher keyed by guest PC; same-PC occupants are distinguished by CRC over each compiled function's exact live RAM code ranges via `psx_overlay_static_code_matches`.
- Confirmed the upstream C dispatch test builds generated code and switches between two same-PC variants as the test CRC changes. This is a framework contract test, not yet a run of the four EsVb images.
- Confirmed the project `GAME_OVERLAY_STATIC_C` path matches the framework CMake helper's dispatcher + `overlays_static_NNNN.c` split-source discovery.
- Reverified the local original EXE, EPICA archive and four extracted overlay size/SHA identities; all match the adapter's reference constants. Original assets remain untracked and local-only.
- **Open / blocker:** actual `compile_overlays.py --static`, four-image C dispatcher exercise and final executable link remain unrun. Recursive clone fails because this environment cannot resolve `github.com`; there is no initialized pinned submodule or built `psxrecomp-game` binary. Build prerequisites (Python/CMake/GCC/Ninja) are present.
- Next: run the full documented compiler and link on a network-enabled host with the pinned submodule; add/perform a four-variant same-PC selection check using the actual generated C before claiming native overlay coverage.

## 2026-12-19 — Fixed analyzer/adapter manifest size-field mismatch

- Reproduced the exact integration failure with the tracked analyzer manifest schema: `analyze_epica_overlay_loads.py` writes `stored_payload_size`; the capture adapter previously accepted only `size` and stopped with `resource 0: manifest size mismatch`.
- Updated `prepare_epica_overlay_captures.py` to accept either `size` or the analyzer's `stored_payload_size`. If both are present and disagree, it rejects the manifest instead of silently choosing one.
- Added regression coverage for the analyzer field and conflicting dual fields. The adapter test file now has 7 tests.
- Executed the tracked analyzer and patched tracked adapter locally against the original extracted EPICA inputs. Analyzer validated all 21 loader-wrapper calls and wrote 17 roots. Adapter produced four v3 captures with root counts `[6, 2, 2, 7]`; `--exclude-candidates` produced `[6, 1, 2, 7]`. All four capture payloads round-trip byte-exactly to the four extracted files; runtime-observation fields remain absent.
- Local adapter regression tests: 7/7 PASS.
- Native `compile_overlays.py --static` and final executable link remain blocked by the unavailable pinned PSXRecomp checkout/build in this environment.

## 2026-12-19 — Static EPICA C generation and main EXE C generation passed

- Confirmed: exact pinned PSXRecomp b55dd44151ba76cc5c2d8ba8ee32cec34e527300 built successfully via Linux CI. Its psxrecomp-game binary passed the baked/runtime codegen hash guard (68ad6057).
- Confirmed: all four original EPICA overlay captures compiled with --static: image CRCs 459036E8, D13ABF96, B3545811, F347E144; per-image function bodies 190/170/55/109; 18,058 exact function identities after CPS resume wrappers; 0 compiler failures; 0 unsupported-instruction TODOs; 0 unknown/bad targets.
- Confirmed: generated dispatcher has 15,799 unique guest PCs; 2,126 PCs have multiple variants. C harness on generated code selected Resource 2 and Resource 1 at the same PC 0x8006C9D0 for CRCs 0x659EB669 and 0xCD4E8C61, respectively; unknown CRC fell back. Harness CRC matcher was a stub, so live runtime RAM/page-generation matching remains untested.
- Confirmed: main SLPS_014.65 generated from 664 local seeds into 1,316 functions, 32,866 basic blocks, 1,023 loops, 37 C shards / 1,373,397 lines, dispatch and code-range manifest.
- Confirmed: GCC syntax-checked all 37 main shards + main dispatcher + 5 overlay C units; GCC object-compiled all 43 generated units, 43/43 PASS (about 28 MiB object output).
- Port-tool unit tests: 25/25 PASS after the Resource-1 candidate-boundary fixture fix.
- Temporary artifact-fetch workflows were deleted from main; proprietary EXE/EPICA/overlay bytes and generated C/objects remain local-only.
- Not confirmed: root CMake runtime configure/link or a runnable EXE. Local workspace lacks full runtime sources and SDL3/OpenGL/Vulkan development files. The archive is extracted-file form, not a sector-accurate BIN/CUE, so no in-game boot/play test was run.
- Next: complete runtime source/dependency setup, link the generated game, and exercise the real RAM CRC/page-generation path for all four variants before claiming runtime native-overlay dispatch.

## 2026-12-19 — Pinned live-RAM CRC/page-generation implementation confirmed

- **Confirmed (source):** at pinned PSXRecomp revision `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`, `runtime/src/overlay_loader.c:866-960` implements `psx_overlay_static_code_matches`. It reads the live RAM pointer, resolves every generated {offset,length} range using `psx_ram_resolve`, and CRC32-hashes the resident bytes. Null/empty/oversized/unresolvable input fails closed.
- **Confirmed (source):** the static-match cache is keyed by range-array identity, count and expected CRC, and its result is reused only while the sum of page generations covering those ranges is unchanged. Before hashing, the matcher arms page watches for every range.
- **Confirmed (source):** `runtime/src/memory.c:1163-1195` provides watch arming and page-generation summation; the guest write path at `1250-1279` increments the watched page generation. A subsequent lookup therefore cannot keep using a stale match after a watched code page is modified.
- **Confirmed (generated EsVb data):** the two generated candidates at guest PC `0x8006C9D0` have different exact range lists: Resource 2 uses physical range `[0x0006C8B4, 0x144)` and expected CRC `0x659EB669`; Resource 1 uses `[0x0006C960, 0x88)` and expected CRC `0xCD4E8C61`. These values were read from the generated `overlays_static.c` variant/range tables.
- **Open:** the existing dispatcher test supplied a test CRC callback and did not execute the runtime's live-RAM matcher. The full runtime remains unlinked. Next, compile a focused host harness around the exact pinned matcher and page-watch implementation, feed it each real EsVb overlay image at `0x8006BDB8`, then change the resident image and verify the page-generation invalidation forces rehash and switches the same-PC result. Do not claim a full runtime or boot test from this harness.

- **Confirmed (raw bytes):** independent Python `zlib.crc32` checks over the four-range inputs for shared PC `0x8006C9D0` reproduced both generated expected CRCs from the actual local overlay payloads: Resource 2 slice offset `0xAFC`, length `0x144` → `0x659EB669`; Resource 1 slice offset `0xBA8`, length `0x88` → `0xCD4E8C61`. Load base is `0x8006BDB8`. This is a raw-payload cross-check, not yet a runtime matcher test.

## 2026-12-19 — Source-derived live-RAM CRC harness passed

- **Confirmed (focused host harness):** direct transcriptions of pinned `overlay_loader.c:866-960` and `crc32.c:74-91` were compiled with the generated EsVb `overlays_static.c` dispatcher and actual extracted Resource-1/Resource-2 payloads. Pinned `memory.c` watch-arm/pagegen-sum logic and watched-page generation increment branch were reproduced in the harness.
- Resource 2 resident at load base `0x0006BDB8`: range `0x0006C8B4 + 0x144` matched `0x659EB669`; Resource 1 range `0x0006C960 + 0x88` rejected `0xCD4E8C61`; generated same-PC dispatcher at `0x8006C9D0` selected Resource 2.
- After Resource 1 replacement and watched-page notification at `0x0006C960`, page generation incremented; the cached Resource-2 match was recomputed/rejected, Resource 1 matched, and the dispatcher selected Resource 1. After replacement back to Resource 2 and another watched-page notification, selection switched back.
- Unknown CRC, unresolved range crossing the retail 2 MiB RAM boundary, and range count 4097 all failed closed.
- GCC `-O2 -Wall -Wextra` PASS; GCC ASan+UBSan PASS. Output: 10 CRC rehashes, one unchanged-generation fast-path hit, seven CRC/range misses, three function-stub invocations.
- **Scope limit:** harness-local RAM; direct source transcriptions, page-watch helper copies and explicit watched-page notification after `memcpy`; generated function bodies are no-op stubs. It tests the live-byte CRC/cache and generated dispatcher decision path, not the actual `memory.c` write chokepoint, DMA path, full runtime link, or game boot.
- **Next:** inspect the pinned runtime's actual RAM-write and DMA destination paths to establish which operations reach `overlay_watch_note_write` and whether bulk-transfer writers trigger the same page generation. Then proceed to complete runtime link/build setup; keep interpreter fallback enabled.

## 2026-12-19 — DMA-to-RAM page-generation path source-confirmed

- **Confirmed:** all identified DMA destinations that write guest main RAM in pinned `dma.c` and `dma_source_bus.inc` call `psx_write_word` (CD-ROM, MDEC output, GPU readback, SPU input, OTC, and device-zero paths).
- **Confirmed:** `memory.c:2420` calls `overlay_watch_note_write(phys,4)` before the word store reaches `ram[phys..phys+3]` at 2425–2428. Halfword and byte stores also call the watch hook at 2557 and 3053. Thus the inspected DMA writes increment watched page generation, invalidating a stale static-CRC cache result on the next dispatch.
- The MDEC `mdec_dma_write_words(ram+addr,n)` fast path at `dma.c:675-695` is RAM-to-MDEC source reading, not a RAM destination write; the MDEC-to-RAM path stays on `psx_write_word`.
- **Open:** raw bulk writers that do not use `psx_write_*` still need separate audit for static-overlay page-generation invalidation. Source references are recorded in `docs/EPICA_OVERLAY_LOAD_ROOTS_2026-12-19.md`.

## 2026-12-19 — Savestate restore static-cache invalidation source-confirmed

- **Confirmed:** `boot_state.c:863-869` copies the complete live RAM section, then `boot_state.c:1527-1528` calls `overlay_watch_invalidate_after_ram_restore()` after the restore flow.
- **Confirmed:** `memory.c:1239-1247` increments all page-generation counters and invokes loader/text/kernel resynchronization. `overlay_loader.c:3460-3474` invalidates candidate validation epochs and zeroes the static matcher cache + victim array. Full savestate replacement cannot retain an old static CRC match.
- This is not done by `psx_kernel_bless_note_range`; that function updates kernel-bless state only. The distinction is relevant to the remaining raw RAM-writer audit.

## 2026-12-19 — Same-process rematch leaves stale static overlay matcher cache

- **Confirmed source lifecycle:** `main.cpp:21415` calls `overlay_loader_init` before `session_reboot:` at 22859. The lobby rematch goes to that label (25619) and calls `memory_init` again (22938), without re-running `overlay_loader_init`.
- **Confirmed source reset:** `memory_init` clears RAM and calls `dirty_ram_reset_for_boot`, which clears `overlay_watch_bitmap` and resets `overlay_page_gen` to 0. The independent static matcher cache arrays live in `overlay_loader.c`; loader init does not clear them. The only observed full static-cache reset is in savestate restore resync.
- **Confirmed focused reproduction:** Resource 2 positive matcher entry cached at pagegen=0; simulate rematch RAM/watch/pagegen reset while preserving the static cache; load Resource 1 at the same base. Resource-2 range's actual live CRC is `0xA4BCA935`, but stale generation-zero cache returns true and the generated same-PC dispatcher at `0x8006C9D0` invokes Resource 2. Explicitly clearing static cache restores correct Resource-1 selection. O2 and ASan/UBSan builds PASS.
- **Scope:** source-derived host harness models the memory/page-watch reset and transcribes the pinned matcher; it does not link full runtime/main or prove the specific overlay sequence happens in a live EsVb session. Conditional on a different overlay occupying the same range after in-process rematch, this cache can select the previous-session variant.
- **Recommended fix:** add a narrow overlay-loader validation reset on every guest-RAM lifecycle reset; do not rely on savestate-only invalidation. Do not disable static cache as a workaround; keep interpreter fallback active until retested.

## 2026-12-19 — CoSim raw RAM injection bypass

- **Confirmed source:** optional CoSim fault injection mutates `memory_get_ram_ptr()[phys]` directly and only informs CoSim hashing + kernel-bless tracking, not overlay page generation.
- **Confirmed focused reproduction:** raw XOR at Resource-2 function byte changes live CRC to `0xA74A6EDA` while pagegen remains unchanged and generated dispatcher keeps using the cached positive Resource-2 result.
- **Scope:** optional CoSim test/fault-injection path only. Notify overlay code-write tracking when injecting into guest RAM or explicitly invalidate overlay validation. No evidence that standard CPU/DMA RAM stores bypass the watcher.

## 2026-12-19 — Bulk rollback writer audit

- **Confirmed:** guest CPU memory callbacks are wired to psx_write_word/half/byte in pinned main.cpp:24263-24272; watched stores increment overlay page generation in memory.c.
- **Confirmed:** render-pass RAM rollback and overlay shadow-diff RAM restores use raw memcpy, but neither resets or decrements page generations. The interpreter/native guest store passes before those restores use the configured CPU write callbacks.
- **Harness control PASS:** changed a watched code byte via the watched-store path, restored its original byte via raw memcpy, and verified the generation remained incremented and the live matcher rehashed the restored range. O2 and ASan/UBSan both pass.
- **Classification:** these specific rollback copies do not independently stale the static match cache for ordinary CPU guest stores. The CoSim direct raw XOR injection and same-process memory_init page-generation reset remain separate confirmed bypasses.

## 2026-12-19 — Narrow upstream correction identified

- For the rematch reset, reuse the existing validation invalidator immediately after dirty_ram_reset_for_boot() resets watcher/page generations. It clears both dynamic-candidate validation epochs and static AOT matcher cache without invoking the savestate text-guard/kernel-bless resync path.
- For CoSim injection, route the changed byte through psx_write_byte so overlay page-watch and CoSim hash dirtiness both run. The existing byte-store path calls cosim_note_ram_write under PSX_COSIM; avoid duplicate notification. Preserve the facility's separate kernel-bless note unless source/test confirms it is redundant.
- These are correction points for the pinned submodule, not yet applied to that external source tree. The local harness has behaviorally modelled both controls; full runtime compilation remains outstanding.

## 2026-12-19 — Correction: active render-pass guest stores bypass overlay page watches

- **Correction to prior status:** the earlier classification that render-pass rollback was safe because guest stores used normal CPU callbacks is incorrect for an active pass. The `psx_write_word/half/byte` functions return through `render_pass_store` while `g_psx_render_pass_active`; `render_pass_store_to` writes RAM backing bytes directly and never calls the overlay watcher.
- **Confirmed source path:** memory.c:2308-2312 → render_pass_store (2290-2305) → render_pass_store_to (render_pass_plan.c:248-278). The latter directly assigns `t->ram[phys+i]` for guest RAM.
- **Confirmed caller:** `render_pass_sprite_scene.hpp:163-184` requires the active pass, restores a RAM snapshot, performs mod writes, and runs a guest span. `psx_mod_write_word` → `psx_host_write_word` → `psx_write_word` follows the intercepted render-pass branch.
- **Harness reproduction:** an active-render-pass model changed an exact byte in the cached Resource-2 function range. Live CRC changed; pagegen remained 4; actual generated dispatcher reused the stale positive match. GCC O2 and ASan/UBSan PASS.
- **Scope:** conditional on a pass store overlapping exact AOT code bytes and a dispatch occurring before rollback; no in-game EsVb event claimed. Shadow-diff outside the active pass remains separately classified safe for normal guest stores.
- The earlier `Bulk rollback writer audit` statement must be read with this correction; its blanket render-pass safety claim is superseded.

## 2026-12-19 — Raw writer audit scope refined

- **Confirmed:** sprite-scene active-pass stores use mod write APIs that route to `psx_write_*`, then the render-pass interception/direct RAM path. The concrete configured writes are actor/camera data and draw/OT packets; no exact overlap with compiled function bytes is currently evidenced.
- **Confirmed:** text_xlate's direct `gwb` writes patch glyph labels, text records/separators and temporary stack scratch, with kernel-bless/text-image notifications but no overlay-page notification. No exact AOT code-range collision is established; keep open if future patch targets can be executable bytes.
- **Confirmed test limitation:** pinned `test_raw_ram_writers.py` verifies kernel-bless bookkeeping, not overlay watcher generations or static CRC cache invalidation; its rule checks `psx_kernel_bless_note_range`, not `overlay_watch_note_write`.
- **Confirmed API nuance:** `psx_mod_write_code_word` has no in-tree call site at the pin; it adds executable marking after a host write, but that marking alone is not overlay page-generation invalidation. Outside active render pass normal host writes are watched; inside active render pass they take the direct-store bypass.

## 2026-12-19 — Unified overlay RAM-write observer contract

- **Confirmed:** all three `psx_write_word/half/byte` wrappers divert to the active render-pass direct-store path before the normal overlay watcher. Host byte writes and the proposed CoSim `psx_write_byte` workaround inherit that limitation.
- **Correction:** CoSim injection occurs at `cosim_state_hash` inside the instruction-count checkpoint path. Routing it only through `psx_write_byte` does not guarantee page-generation invalidation during an active render pass.
- **Candidate unified correction (not applied):** expose the current overlay watcher as a public write-observer API; pass it via an optional callback in both runtime and overlay-toolchain `RenderPassStoreTarget` copies; invoke from validated RAM branch in `render_pass_store_to`; call explicitly before CoSim raw XOR while preserving CoSim hash + kernel-bless notifications; call a neutral loader validation-cache invalidator after boot pagegen reset and during savestate restore.
- **Tests to add to pinned runtime:** extend production `static_match_cache_test` for gen-zero reset/explicit cache invalidation; extend `render_pass_plan_test` for observer ordering and RAM-only calls; CoSim raw injection test during active render pass; structural boot-reset ordering test. Existing `test_raw_ram_writers.py` does not test overlay pagegen.
- No upstream submodule changes applied; no full runtime build/boot claimed. Keep static overlay cache plus interpreter fallback enabled until the actual patch and tests pass.

## 2026-12-19 — Current upstream audit and narrowed patch point

- Checked upstream master `e59d6f7aceec6c230de94621d59306772884b955`; the pinned runtime in EsVb is still `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`. Current master retains the boot-reset stale-cache path, all three active-render-pass early returns, and the CoSim raw XOR without overlay page-generation notification. No upstream fix is ready to copy.
- Current master tests: `static_match_cache_test` has no gen-zero boot-reset regression; `test_render_pass_guards.py` explicitly pins the active-pass store diversion; `test_raw_ram_writers.py` still checks kernel-bless only.
- Render-pass AOT reachability is now bounded: span instructions themselves are interpreted; a call leaving the span returns to the normal backend; the mixed interpreter can enter compiled code and `dirty_ram_dispatch_inner` has the static overlay tier. Thus an AOT call during a pass is possible, but no concrete EsVb plugin write has been shown to overlap code bytes.
- **Narrower patch point:** `render_pass_store_to()` has one production caller, `memory.c::render_pass_store()`. Add the overlay write observer in that caller after mod-store and IsC decisions, for folded live-RAM targets only, before `render_pass_store_to`. Do not add a callback field to duplicate render-pass headers.
- Keep CoSim on an explicit observer call before raw XOR (not merely `psx_write_byte`, which is also diverted in an active pass). Keep the boot-reset cache invalidator. Regression plan remains static-cache gen-zero, render-pass source/behavior guard, CoSim active-pass raw injection, and boot-reset ordering.
- No upstream source patch or submodule bump made. Do not enable AOT-only behavior without interpreter fallback and runtime tests.

## 2026-12-19 — Pinned runtime correction patch implemented and focused tests passed

- Built a reproducible 13-file patch against exact PSXRecomp pin `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`. Separate local worktree commit: `8b0d4d9621a6c25f53170672f2a7c1c3d323b821`; source-export baseline: `ab4735259608f723546dc0c01c94a9935caed180`.
- Patch SHA-256: `4a91283e7f68acf865998bac2d12d23a1fd7b0f27bf6a44b841218aeccdfe594`. 13 runtime files, 254 insertions / 24 deletions. Fresh extraction of the same pinned source accepted `git apply --check`, `git apply`, and `git diff --check`.
- **Confirmed patch behavior:** public observer for watched guest-RAM mutation; boot reset + savestate invalidation of dynamic/static overlay validation caches; active render-pass live-RAM stores notify after mod-arena and IsC filtering; CoSim raw XOR notifies explicitly before mutation while retaining hash and kernel-bless side effects.
- **PASS:** static-match cache generation-zero reset; real memory/render-pass/DMA/savestate RAM-map test (2/8 MiB); render-pass plan; CoSim active-pass write; IsC; PGXP untracked-store; Python render-pass/raw-writer/debug-trace guards; Python syntax compile.
- **PASS under ASan/UBSan:** static matcher, RAM-map/savestate/render-pass integration, CoSim injection with active render-pass, and IsC stores.
- The new header is not part of overlay codegen hash inputs; RenderPassStoreTarget ABI is unchanged. No game assets, generated game C or binaries were included in EsVb.
- **Not done:** complete emulator runtime CMake build/link or game boot. No runtime patch is committed to EsVb and the submodule pin remains unchanged. Keep interpreter fallback enabled.
- **Next:** run the patch in a complete pinned upstream checkout and validate the supported root runtime configure/link; then publish/integrate the external patch and consider a submodule update only after full runtime tests pass.

## 2026-12-19 — Full pinned runtime CMake/link validation passed

- **Confirmed:** GitHub Actions checked out PSXRecomp exactly at `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`, applied the current 13-file patch (SHA-256 `1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5`), and ran the complete runtime CMake configure with the default SDL3 backend.
- **PASS:** all six production-linked test targets built, linked, and passed CTest: static matcher; RAM geometry/savestate/render pass/DMA; render-pass plan; CoSim raw observer; IsC; PGXP. CTest result 6/6, 0.17 sec.
- **PASS:** complete standalone framework `psx-runtime` built and linked; build log confirms `Linking CXX executable PSXRecomp`.
- Successful CI: [run 50499614068](https://github.com/metastigma-translations/EsVb/actions/runs/50499614068), temporary branch commit `018cfece648d1969ffad1f253d57a2b894de713f`.
- The current patch supersedes the old artifact hash `4a91283e...` with `1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5`; the follow-up added explicit C11 compile features for test targets that compile `dma.c`, resolving the first full-CMake build failure.
- **Scope:** framework CMake configure, six test executables and standalone PSXRecomp runtime link passed. No EsVb generated game executable link or in-game boot was attempted. Submodule pin in EsVb remains unchanged; no runtime source was committed to EsVb. Interpreter fallback remains enabled.
- **Next:** publish the patch in a dedicated PSXRecomp branch/PR if access permits; keep the EsVb submodule pointer unchanged until the upstream change is reviewable. Then validate EsVb-generated main EXE + four overlays in the complete runtime and boot from a full BIN/CUE.

## 2026-12-19 — Verified upstream patch artifact archived

- **Confirmed:** the exact base64+gzip patch used by successful CI run `50499614068` is now stored in EsVb at `patches/upstream/psxrecomp-overlay-validation-fix.patch.gz.b64`.
- Decompressed patch SHA-256: `1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5`; target pin `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.
- This patch passes the full pinned PSXRecomp CMake validation: six selected production-linked tests 6/6 and standalone runtime target link. It has not been applied to EsVb's submodule.
- **Access blocker:** connected GitHub identity has `push=false` on `RetroPortingToolKit/psxrecomp`; it cannot create the upstream branch/PR. The source artifact and exact apply/check commands are now durable in EsVb. Submodule pin unchanged.

## 2026-12-19 — Native-port BIOS initial stack contract confirmed

- **Confirmed:** this project runs the recompiled BIOS path (runtime bios_hle=false), beginning at reset vector 0xBFC00000; it does not inject the game entry PC or initial registers before BIOS execution.
- **Confirmed:** BIOS parses SYSTEM.CNF and passes its STACK=0x801FFF00 value to the BOOT executable. BootEntry then writes $sp=0x801FFFF8 at 0x80042D5C (see docs/BOOT_SP_TRACE_2026-12-19.md).
- **Correction:** the PS-X EXE header's stack field 0x801FFFF0 is not the initial stack under this BIOS boot path. Existing game.toml stack_base = 0x801FFF00 is correct; no config/code change is required.
- **Port priority:** the remaining major implementation milestone is linking the EsVb-generated main C and four static overlay variants into the game runtime, then booting from a complete sector-accurate disc image. Do not gate this on publishing the archived PSXRecomp patch as an upstream PR; the external fork/PR is not a port prerequisite.

## 2026-12-19 — Native-port inputs and static-overlay link contract rechecked

- Re-extracted the Library archive using Python ZIP support (the archive uses ZIP LZMA method 14, which the container's older unzip does not support). All four extracted-file hashes match the recorded baseline exactly: SLPS_014.65 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`; EPICA.BIN `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`; STELLA.XA `ce5e6ee801a40b1fc9c38bc3a53f3d2e84467e49ec1a22f5554bab1fee583c19`; SYSTEM.CNF `fd8824d670a3d4585ef027e048e09286404903e8133268c2f34af34d10214bc8`.
- Independently re-read the PS-X EXE header: entry PC `0x80042D24`, load address `0x80010000`, text size `0x54000`, header stack `0x801FFFF0`; SYSTEM.CNF contains STACK `0x801FFF00`. This supports the BIOS stack correction recorded above.
- **Confirmed at exact framework pin `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`:** `runtime.cmake` recognizes `GAME_OVERLAY_STATIC_C` in `psxrecomp_add_runtime_target`, forwards unparsed keywords through `psxrecomp_add_game_runtime`, and passes `GEN_FULL_GLOB` files plus the dispatcher marker into the runtime target. The current root CMake argument order (static-overlay path before multi-value GEN_FULL_GLOB) is intentional and consistent with that parser.
- **Open/blocker:** this tool container has only the extracted original input files; it has no EsVb checkout, no initialized pinned PSXRecomp source, and no ignored generated C output. Direct Git clone fails because shell DNS cannot resolve github.com. Therefore no EsVb root configure/link was run in this turn. Do not state that the game executable has linked.

## 2026-12-19 — First EsVb game executable linked from generated main + four static overlays

- Reconstructed a working source tree from EsVb main plus the exact pinned PSXRecomp submodule b55dd44151ba76cc5c2d8ba8ee32cec34e527300. The original Library ZIP was extracted with Python ZIP-LZMA support (ZIP method 14); all four input SHA-256 values match the recorded baseline.
- Re-ran port preparation on the original inputs: tools/port unit suite 25/25 PASS; the analyzer validated 21 overlay-loader calls; four resource overlay capture records were prepared with root counts [6, 2, 2, 7].
- Recompiled four EPICA overlays as static C: CRCs 459036E8, D13ABF96, B3545811, F347E144; per-image functions 190/170/55/109; 18,058 exact function identities, 15,799 unique guest PCs, 0 unsupported-instruction TODOs, 0 unknown/bad targets.
- Regenerated main PS-X EXE C from 664 seeds: 1,316 functions, 32,866 basic blocks, 1,023 loops, 37 generated full-C shards plus dispatcher. GCC Release build compiled all 37 main shards and all five overlay C translation units to objects.
- Root CMake configured the actual EsVb target with PSXRECOMP_REQUIRE_GAME_C=ON and reported 'linking generated game C (full runtime)' for SLPS_014.65_dispatch.c. System libwebp shim and explicit system OpenGL library were used only to bridge missing host development-package metadata; no project source code was changed for those host dependencies.
- **Confirmed full title link:** `cmake --build build --target psx-runtime --parallel 2` completed with exit code 0; Ninja linked `build/EsVb`. Output is ELF64 x86-64 PIE, 89,133,848 bytes, SHA-256 `a14072b0eff4a9cb72f5e1fc8f0a3738c14155beeaa106c1baf470acfc444732`. `ldd -r` returned 0 with no missing libraries or unresolved dynamic symbols; `EsVb --help` returned 0.
- **Runtime smoke boundary:** headless launch entered `main()`, loaded EsVb game.toml and refused to proceed only because no disc image was selected. `--audit-mod-plugins` separately reports 12 manifests/12 declared IDs/13 registered IDs, with `psx.rewind` undeclared; investigate independently, not a title-link failure.
- **Not yet confirmed:** no in-game boot or gameplay. The currently accessible Library archive contains extracted SLPS_014.65, EPICA.BIN, STELLA.XA and SYSTEM.CNF, but no sector-accurate CUE/BIN image. This build was configured with SDL_UNIX_CONSOLE_BUILD=ON because the build host lacks X11/Wayland development headers; SDL video drivers are dummy/offscreen, so no interactive desktop-window test is claimed.
- The temporary GitHub Actions source-handoff workflow used to bridge shell DNS restrictions was deleted after the source bundle was retrieved. Current main is verified after cleanup; no original game assets, generated C files, build objects or executable were committed. The archived upstream patch remains unrelated to this port milestone.
- **Next required input for actual boot:** a sector-accurate full disc image (`.cue` plus its referenced data/audio tracks, or an equivalent `.chd`). After that, build a desktop-enabled runtime and perform a real boot test. Do not try to synthesize original disc track layout from the extracted-file ZIP.

## 2026-12-19 — Delivery correction: Linux ELF is not a Windows build

- **Correction:** the previously linked `build/EsVb` is an ELF64 Linux executable, not a Windows executable. It was configured with `SDL_UNIX_CONSOLE_BUILD=ON` and dummy/offscreen video because the Linux build host lacks X11/Wayland development headers. It must not be presented as a playable Windows deliverable.
- The ELF and successful root `psx-runtime` link remain valid evidence that the game main C plus all four static overlay C units link against the pinned runtime. `--help` and dependency resolution pass; the headless runtime exits with `no_disc` when no disc image is supplied.
- **Next deliverable:** produce and validate a native Windows x86-64 `EsVb.exe` using a Windows-capable toolchain (the pinned framework documents MSYS2 MinGW-w64 or MSVC). The Windows build must use a window-capable SDL3 backend, not `SDL_UNIX_CONSOLE_BUILD`/dummy video. Verify PE format, DLL/runtime packaging, `--help`, and then boot with the full sector-accurate disc image.
- The current container has GCC/Clang for Linux but no MinGW cross toolchain or Wine. Do not instruct the user to run the Linux ELF directly on Windows or imply WSL provides a usable GUI build here.

## 2026-12-19 — Windows x64 EsVb executable linked

- **Confirmed:** root `psx-runtime` now produces a PE32+ AMD64 Windows GUI executable. Exact output, SHA-256, toolchain, CMake/SDL settings, import verification, package contents, and limitations are recorded in [WINDOWS_BUILD_2026-12-19.md](WINDOWS_BUILD_2026-12-19.md).
- `EsVb.exe` is 70,595,584 bytes; SHA-256 `a19ede8ad40f3576fdd76377493996a6a9aeb8d7fc73813a6575a2444355b380`. PE verification confirms AMD64 + Windows GUI subsystem and an `OPENGL32.dll` import. SDL3 is statically linked and its Windows video and controller backends were selected at configure time.
- The complete generated game C and four static overlays compiled and linked. Ninja's follow-up target validation exited successfully and re-verified the generated C and 12 bundled runtime mod manifests.
- **Not yet confirmed:** execution on a real Windows desktop, visible window presentation, physical controller behavior, or in-game boot. No Wine or physical Windows test environment is available in this container.
- The supplied archive has extracted game files but no sector-accurate CUE/BIN or CHD. The Windows package includes the extracted files; game startup still requires a full disc image selected with `--disc` or in the launcher.
- The Windows executable and ZIP remain local conversation artifacts; do not commit generated C, binaries, or proprietary inputs. Submodule remains pinned at `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.

## 2026-12-19 — Windows controller assignment bug isolated

- **Confirmed:** the reported `input.ini` maps SDL GameController controls to PSX pad buttons, but does not select which host input source drives Player 1.
- **Confirmed:** Release `player_device[0]` defaults to `keyboard` when `game.toml` and `settings.toml` do not supply a gamepad assignment. The launcher can override and persist the source.
- **Confirmed:** `input.ini [controller] device = 0` is read into `controller_device_index`, but no other runtime code references that variable; it does not currently select device index 0.
- **Fix:** `game.toml` now defaults `[controller] p1_device = "gamepad"`. The separately supplied Windows controller-fix overlay replaces the starter BAT and adds a PowerShell wrapper that passes run-only `--set controller.p1_device="gamepad"`, overriding an earlier saved keyboard source without editing `input.ini`.
- **Not yet confirmed:** Windows/SDL enumeration of the user's specific physical gamepad and button delivery. The host environment has no physical Windows controller.
- Evidence and next diagnostic branch: `docs/CONTROLLER_INPUT_DIAGNOSIS_2026-12-19.md`.

## Vader 4 Pro / SDL input path — confirmed source checkpoint (2026-12-19)

### Confirmed

- The user's `game.toml` key `[controller] p1_device = "gamepad"` is a recognized runtime key: the pinned PSXRecomp `recompiler/src/config_loader.cpp` reads it at lines 1256–1260 into `default_p1_device` and sets `has_default_p1_device`.
- Runtime applies that setting to Player 1 at `runtime/src/main.cpp` lines 20842–20845. `set_player_device()` maps `gamepad` to controller kind 2 at lines 6786–6791.
- `open_player()` scans `SDL_NumJoysticks()`, drops every entry for which `SDL_IsGameController(i)` is false, and then calls `SDL_GameControllerOpen()`. If no qualifying device is found, it returns silently. Its success path logs the opened controller name; the no-device/no-open paths have no equivalent diagnostic.
- On the normal Windows startup path, runtime sets `SDL_HINT_JOYSTICK_HIDAPI=1` and `SDL_HINT_JOYSTICK_RAWINPUT=0` before `SDL_Init(SDL_INIT_VIDEO | SDL_INIT_GAMECONTROLLER)`. It also enables HIDAPI Xbox and Steam subdrivers. In SDL 3.4.10, the Flydigi HIDAPI subdriver's enable predicate inherits `SDL_HINT_JOYSTICK_HIDAPI` when `SDL_HINT_JOYSTICK_HIDAPI_FLYDIGI` is unset, so the source-level default is enabled when this SDL source is actually linked.
- SDL 3.4.10 source contains the Flydigi HIDAPI driver and identifies Vader 4 Pro device IDs 85, 91 and 105 as `SDL_FLYDIGI_VADER4_PRO`.

### Corrected / still unproven

- The exact SDL version compiled into the supplied `EsVb.exe` has **not** been proven from the executable or retained build log. The pinned PSXRecomp CMake does `find_package(SDL3 3.4 CONFIG QUIET)` first and accepts an already available SDL3 package; when one is found it skips the pinned SDL3 FetchContent archive. Therefore the dependency manifest's SDL 3.4.10 pin does not, by itself, prove this particular EXE used 3.4.10.
- Windows device visibility in the OS does not establish that SDL enumerates the receiver as a GameController. No hardware observation from SDL exists yet.

### Next action

Build a standalone Windows x64 diagnostic executable against the exact SDL 3.4.10 source archive and identical SDL hints. It must report SDL runtime version, every joystick's name/path/VID/PID/GUID/type, `SDL_IsGamepad`, raw joystick open/counts, gamepad open result, and live button/axis events. Use that result to choose the runtime fix; do not alter the user's `input.ini`, `game.toml`, or keyboard bindings as an experiment.

## Vader 4 Pro XInput controller fix — 2026-12-19

- **Confirmed:** The user's P1 gamepad assignment in game.toml is valid and applied by the pinned framework. input.ini device=0 is not a player selector; input.ini mapping only maps controls after an SDL GameController is opened.
- **Confirmed:** Pinned runtime only opens SDL devices classified by SDL_IsGameController and silently returns when no candidate exists or open fails.
- **Confirmed:** SDL 3.4.10 includes Flydigi Vader 4 Pro HIDAPI support and a special Flydigi V2 exception that preserves the XInput interface. Do not claim the HIDAPI driver unconditionally hides XInput.
- **Implemented in repo:** Root CMake applies cmake/ApplyControllerInputPatch.cmake to pinned PSXRecomp main.cpp. It explicitly disables only SDL's Flydigi HIDAPI subdriver for this XInput-mode build and adds diagnostics to the controller-open path; global HIDAPI, Xbox and Steam subdrivers remain enabled. The patch fails closed if source anchors change.
- **Diagnostic:** tools/controller-probe builds SDL 3.4.10 with an A/B option (--flydigi-hidapi=0|1) and reports enumeration/classification/open/events. Windows CI verifies the PSXRecomp source patch is idempotent and builds an x64 PE.
- **Open:** No hardware telemetry from the user's receiver has been returned. The actual runtime fix is not hardware-verified; the rebuilt game EXE must be tested. If the probe still fails, use its stage-by-stage output to choose between XInput enumeration, GUID/mapping, and input-report branches.
- **Retracted:** Prior diagnosis text that described a portable START_ESVB.ps1 / replacement START_ESVB.bat overlay as already present was incorrect. No such files exist in the repository tree.
- Next: verify current Windows workflow run and artifact, then obtain the first actual SDL probe output from the user's receiver; no further Windows-side prerequisite checks are needed.

## Vader 4 Pro Windows probe — completed build checkpoint (2026-12-19)

- **Confirmed:** Windows x64 diagnostic artifact built successfully in Actions run 50526883001 for commit c7dd72b50e484780deef3fae14a731c5b8107d81. Both runtime patch application passes succeeded; the patch check, pinned SDL 3.4.10 configuration, compilation, PE32+ x86-64 check and artifact upload passed.
- Artifact 17324874436 includes the probe executable, XInput-first launcher, Flydigi-HIDAPI comparison launcher, and Russian readme. SHA-256 of the uploaded Actions artifact: 2b2ccae119b418eb972eba7a6230ccb13f0bb8fe7e1fabcc53e631fe716b606e.
- The runtime source patch now reports rejected SDL joysticks (VID/PID/GUID), missing GameController candidates, open errors, and resolved P1 source kind/GUID/preferred instance/open state/live instance. The CMake patch is idempotent: it does not rewrite an unchanged pinned runtime source on every configure.
- The current patch intentionally prefers Windows XInput for the user's declared XInput mode while retaining global HIDAPI/Xbox/Steam support; actual receiver behaviour remains unconfirmed until the A/B probe logs are examined.
- **Open:** No hardware telemetry from the user's Vader 4 Pro has been received. Hardware success is unverified. Next input needed is the pair of probe logs; the user should not be asked to repeat Windows detection or controller mode checks.
- Current main SHA after final CMake logging cleanup: ac74eeb87eca6d67fedca1ead05d40392d33e44b.

## SDL3 joystick API concern rejected — 2026-12-19

- **Disproved:** the index-vs-instance-ID mismatch hypothesis does not apply to pinned PSXRecomp because runtime/include/psx_sdl.h wraps the SDL2-style calls. On SDL3, index enumeration is translated through SDL_GetJoysticks() to SDL_JoystickID before calling SDL_IsGamepad and SDL_OpenGamepad.
- **Implemented:** controller patch logs every recognized GameController candidate with index, instance ID, VID/PID and GUID. Existing diagnostics log rejected SDL joysticks, missing candidate, failed open, and P1's resolved source/open state.
- **Open:** physical receiver enumeration and the device selected by EsVb require the probe logs. The current XInput-vs-Flydigi route comparison is provisional; don't assert hardware fix until input events are confirmed.

## Final controller probe package — 2026-12-19

- **Windows CI passed:** run 50528453607 / source a44241a2801d1c90acf2ec6335c7e9d8b95426b9. Verified patch application twice, source markers, SDL 3.4.10 configure, Windows x64 build, PE32+ x86-64 and artifact upload.
- Actions artifact ID 17326465311, SHA-256 d707481ef5a1f7bb01afb195cca9bb37c87959811c27f96043f5ab29839c8d4b. Packaged local file EsVb_Controller_Probe_Windows_x64.zip, SHA-256 eb8e09a4997cfd96e3ed087a2d7b7c54f341e38557ab212344ebf877046f7e9c; includes executable, two launchers and Russian guide with correct relative folder structure.
- **Open:** physical receiver telemetry is not available here. The XInput-first and Flydigi-HIDAPI comparison logs are required to establish which SDL path enumerates and reports input. No claim of hardware fix before event logs and rebuilt game verification.
- Full EsVb runtime/game target has not been linked as Windows x64; only the diagnostic executable has the Windows x64 build check.

## Physical Vader 4 Pro probe results — 2026-12-19

- **Confirmed from both uploaded logs:** SDL compile/runtime are 3.4.10. SDL enumerates two devices in both runs, both classified as GameController and both open successfully. Both are exposed as generic `Xbox 360 Controller` XInput devices; no separate native Flydigi HIDAPI device appears.
- **Confirmed active endpoint:** `XInput#0`, instance 4, GUID `0300fa675e0400008e02000014017801`, produces no button or axis events in either log. `XInput#2`, instance 3, GUID `03007ba65e0400008e02000004017801`, produces all observed button, hat and axis events. This is the endpoint actuated during the probe.
- **A/B result:** `SDL_JOYSTICK_HIDAPI_FLYDIGI=0` and `=1` produce the same two XInput candidates and the same active instance/GUID. The hint toggle does not explain the missing game input.
- **Confirmed runtime selection bug:** pinned `open_player()` chooses the first unclaimed candidate when the configured GUID is empty. `p1_device = "gamepad"` sets an empty GUID, so it selects the silent first candidate (instance 4), not the active endpoint (instance 3).
- **Game-specific constraint from the user:** EsVb supports the original digital PS1 pad only. The previous `game.toml` omitted the pad mode, leaving PSXRecomp's default analog mode in effect. PSXRecomp's game config accepts `default_mode = "digital"` and `lock_mode = true`; this pins every player slot to the supported digital pad type even if stale settings request analog.
- **Config correction committed:** `game.toml` now sets `default_mode = "digital"`, `lock_mode = true`, and P1's preferred device to active endpoint GUID `03007ba65e0400008e02000004017801`. If that exact GUID is absent on another host, PSXRecomp's existing fallback still opens the first available controller.
- **Remaining runtime verification:** launch the rebuilt EsVb executable and confirm its startup diagnostics show P1 opened with GUID `03007ba65e0400008e02000004017801` / live instance corresponding to `XInput#2`; then test movement and buttons in the game. Do not mark the game input fixed until that test succeeds.

## Built-in mod integration and local executable build — 2026-12-19

- Confirmed: `mods/bundled` is generated by pinned PSXRecomp CMake and consumed at runtime. The package manager scans the bundled root under `<exe-dir>/mods`; it is not supposed to be committed as source.
- Root EsVb previously disabled the shared UI and Rewind and omitted the `PGXP` runtime-target option. Main now pins `recomp-ui`, enables UI/Mods/Rewind by default, declares `PRELOADED_MODS_DIR`, and builds the single runtime with PGXP flavor 2.
- Local Linux x86-64 executable linked successfully (86,374,064 bytes; SHA-256 `4514bfc6f4b6e0dd1d3ba5afcade0f946125d767ff7352cddd410aa738aa125d`); `ldd -r` clean, `--help` exits 0. Verified compiler flags `PSX_PGXP=1` and `PSX_OVERLAY_FLAVOR=2`; internal-resolution and PGXP runtime objects are present.
- Framework staging test passes: 12 package manifests under `mods/bundled`, none in legacy `mods/packages`. Internal Resolution fresh-profile default = 4x; PGXP remains opt-in.
- Validation boundary: local source snapshot lacked root recomp-ui and nested rbengine checkouts, so the successful local build was configured UI/rewind OFF; it does not verify the new Mods UI or Rewind. The plugin audit flags only `psx.rewind` in that configuration; temporary addition of the excluded Rewind manifest yielded 13/13 PASS, then it was removed. A clean production build must initialize submodules recursively and run with UI/rewind ON.
- Not yet verified: Windows binary, actual GUI/Mods page, full-disc gameplay, or controller input in game. The no-launcher smoke test reads game.toml then correctly exits at `no_disc` because no sector-accurate disc image is available.
- See `docs/MOD_SYSTEM_BUILD_2026-12-19.md` for full proof and caveats.

## Full-feature Windows x64 runtime build — 2026-12-20

- **Confirmed build:** the real `psx-runtime` target was cross-compiled and linked to PE32+ AMD64 / Windows GUI. This supersedes the earlier preliminary Windows build record in which UI and Rewind were disabled.
- **Reproduction record:** `docs/WINDOWS_BUILD_2026-12-20.md` is authoritative. It records exact pins, required local/private generated-C inputs, the official llvm-mingw UCRT x86-64 toolchain artifact and compiler version, pinned dependency sources/hashes, CMake flags, build command, compile evidence and output hashes.
- **Pinned source revisions:** project root build configuration `020b554bd431ce08e0977c1e073150746318ba0e`; PSXRecomp `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`; `recomp-ui` `027080943a8df2a54e3162dce42f722389a8aa29`; nested rbengine Rewind backend `28a2a472986a7d692d0378a22e756b0936413507`.
- **PGXP:** compile database contains `PSX_PGXP=1`; PGXP implementation/session and built-in PGXP mod objects were compiled.
- **UI/Mods:** shared `recomp-ui` launcher, ImGui and SDL3 backend sources were compiled; compile database contains `RECOMP_UI_ENABLE_MODS=1`.
- **Rewind:** build compiled `psx_rewind.c`, `mod_builtin_rewind.c`, and the actual nested `rbe_snap_ring.c`; compile definitions include `RECOMP_UI_PSX_HAS_REWIND=1` and `PSX_HAS_RBENGINE_SNAP=1`.
- **Bundled catalog:** successful repeat build reported 13 framework-owned package manifests staged and verified under `mods/bundled`, zero game-owned manifests, and no use of legacy `mods/packages`. The portable package contains all 13 manifests, including Internal Resolution, PGXP and Rewind.
- **SDL/input/video:** SDL 3.4.10 configured for Windows with Windows video, OpenGL, DirectInput, HIDAPI, Raw Input, WGI and XInput. SDL3 is statically linked; PE imports `OPENGL32.dll` and has no `SDL3.dll` dependency. The game configuration locks the original digital pad mode and pins the P1 XInput endpoint from the supplied probe evidence.
- **Artifacts:** `EsVb.exe`, 54,817,280 bytes, SHA-256 `f7bc584904b2b035200e5fffd13a54baf726e2c81dbd6c22d868fdea96e48a2e`; `EsVb-Windows-x64.zip`, 16,735,922 bytes, SHA-256 `7b39a0252aa5fb946a5790c7deece90e661ce48a4045973b7414a1a91a5b8f13`.
- **Not confirmed:** running this PE on an actual Windows desktop, visually opening/navigating the Mods UI, physical controller input in the final executable, or gameplay boot. A full sector-accurate CUE/BIN or CHD is still required for the boot test.
- The old local Linux build note in `docs/MOD_SYSTEM_BUILD_2026-12-19.md` remains a historical record of that Linux validation run only; its earlier “not yet verified Windows/UI/Rewind” limitation is superseded by the Windows record. Do not treat it as the current build state.
- Overall reverse-engineering/port completion percentage is not changed by this build milestone; this entry records only the Windows x64 build scope and its explicit verification boundary.

## 2026-12-20 — Resource120 70-packet overflow claim downgraded pending child ownership

- **Confirmed:** seed translation for text block index 2 produces 82 glyph packets; script 3 command at Resource120 `+0xAB` is `0A 02 05 00`, selecting text-block index 2 and event-state record 5. The per-frame parser uses record 5 `+0x08` for the child row and `+0x12` for the current packet cursor.
- **Confirmed:** Event120 setup `0x800927B8` creates two event objects sharing `G+0x142C`, resets `CTX+0x16`, and calls allocator `0x8001FE88` twice with 70, yielding ranges `[0,70)` and `[70,140)`.
- **Confirmed:** constructor `0x8001E548` allocates 84 bytes per descriptor `+0x04`, 64 bytes per `+0x06`, and 44 bytes per `+0x08`. Initializers set `(128,32,288)` at `0x80016654` and `(160,32,288)` at `0x8001942C`. Therefore `+0x08=288` is not a 288-glyph packet pool.
- **Correction:** event record 5 child-row index, cursor base, and effective capacity remain Open; the existing evidence does not tie the 82 glyphs to either 70-entry range. The prior claim that the first 12 glyphs are certainly overwritten is downgraded to a candidate. The earlier 96+96 capacity suggestion is withdrawn because it could request 192 tile slots against a 160-slot descriptor buffer when both ranges share the context.
- No binary or game text changes. No packet-capacity patch applied. Continue caller-side tracing of record 5 `+0x08` / `+0x12`, preserving the existing analysis boundary around `0x800205A8–0x8002077C`.
- Details: `docs/RESOURCE120_CHILD_RING_OWNERSHIP_RECHECK_2026-12-20.md` and the appended correction in `docs/RESOURCE120_PACKET_RING_OVERFLOW_2026-12-16.md`.

## 2026-12-20 — Resource120 record-5 cursor reset paths confirmed

- For text block 2 / event record 5, the parser's cursor field is G+0x1536 (record base G+0x1524, offset +0x12).
- Confirmed: Resource-1 routine 0x80080368 loads G from 0x80066628 and clears G+0x1536 at 0x800803D4; main-EXE caller is 0x8001B5C4.
- Confirmed: Resource-1 routine 0x80094D28 loads the same G and clears G+0x1536 when A0 is 0 (0x80094DA4) or 1 (0x80094FD0). Caller 0x800937BC supplies a signed script-state byte.
- Open: resolver 0x800942F8 invokes excluded helper 0x800205A8 after writing the text pointer; its effect on cursor field and record-5 child index G+0x152C has not been inspected. The exact child row/capacity and parse-time cursor remain unproven. No packet-ring patch.
- See RESOURCE120_CHILD_RING_OWNERSHIP_RECHECK_2026-12-20.md and the follow-up in RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md.

## 2026-12-20 — Overlay-validation integration branch passed its complete CI gate

- Draft PR #2: https://github.com/metastigma-translations/EsVb/pull/2, branch codex/overlay-validation-patch-integration-20261220. The CMake integration is not merged into main yet; the main PSXRecomp gitlink remains the same pinned revision.
- Actions run 50543916474 for branch code commit 6afa45fe72912a4f72d6e35625a616ad5439063c completed successfully (job 155957697317).
- Recursive checkout and exact PSXRecomp pin b55dd44151ba76cc5c2d8ba8ee32cec34e527300 passed.
- Applicator tests 7/7 passed, including decoding the actual archived production patch and validating its SHA-256.
- The CMake hook reported the archived patch applied; the following two helper calls reported "already applied". Submodule git diff --check passed.
- Full standalone runtime CMake configure passed; all six production-linked runtime regression tests built and CTest reported 100% passed (6/6); standalone PSXRecomp psx-runtime linked successfully.
- Actions log artifact: 17332750570.
- **Not covered:** EsVb root configure/build with private generated game C, full-feature Windows game executable after patch integration, or gameplay/boot. Keep PR draft until a full EsVb target validation can be performed.

## 2026-12-20 — Port source/input restoration checkpoint

- Actions artifact 17319557052 / run 50512781207 was re-downloaded and SHA-256 verified as 9b78f3164c411fde37960f43681c4483c9134c0fe19f93245e268448ed127f05.
- Recovered PSXRecomp source files match exact pin b55dd44151ba76cc5c2d8ba8ee32cec34e527300 by five independent Git blob hash comparisons.
- Original input hashes are unchanged; committed preparation scripts were re-run successfully: 664 EXE seeds, 4 EPICA code images, 21 loader calls validated, and static overlay roots [6,2,2,7].
- The artifact does not include EsVb-generated game C; only OpenBIOS C is present in its generated/ directory.
- PSXRecomp Release recompiler configure passed; compile is in progress. Generation of game C and a root EsVb link remain pending.
- See docs/GENERATED_GAME_CODE_REBUILD_2026-12-20.md.

## 2026-12-20 — Game-specific C regenerated from the original binary inputs

- Exact-pin PSXRecomp recompiler targets built successfully; codegen hash 68ad6057.
- Main executable generation PASS: 1,316 functions, 32,866 basic blocks, 1,023 loops, 37 shards / 1,373,397 lines, dispatcher + ranges manifest.
- EPICA static pipeline PASS: all four code images built; 18,058 exact identities; 17 static-discovery roots [6,2,2,7]; dispatcher plus four translation units; zero failed/skipped images.
- This is actual game-specific generated C, not merely a PSXRecomp shell build. The fresh root runtime compile/link has not yet been completed and no gameplay is claimed.
- Local proprietary inputs/generated C remain uncommitted. Detailed evidence: docs/GENERATED_GAME_CODE_REBUILD_2026-12-20.md.

## 2026-12-20 — Resource120 cursor initialization branches further traced

- **Confirmed:** Resource-1 function 0x80080368 loads global G from 0x80066628; clears G+0x1536 at 0x800803D4; and conditionally writes 1 at 0x80080584 (helper 0x800800C8 returns 2, delta s2=0) or 0x8008065C (second helper call returns 1, delta s2=0).
- **Confirmed caller:** main EXE 0x8001B5C4 calls this routine only after helper 0x8007C83C returns zero, following actor/state updates. No link to the specific opening scene has been established.
- **Candidates only:** Resource-1 accesses at 0x8007AB70/ABA0/AD04 and stores at 0x80088224/88344 use non-G base registers whose identity is still Open.
- **Open:** final record-5 +0x12 value after resolver 0x800942F8 invokes the excluded helper 0x800205A8; the selected child row remains Open. No packet patch. See the Resource120 recheck and follow-up docs.

## 2026-12-20 — Resource120 current-case selector re-confirmed from raw archive bytes

- **Confirmed raw input:** Resource120 SHA-256 e9e2b0105e6580b24b5a543668489c0b814ba86c484cff42880757642dfcaae0; offset 0x4C bytes are 0A 01 02 00, selecting scenario-0 actor1 / text block2 / event record0. Offset 0xAB bytes 0A 02 05 00 are a separate script command and not the user's current block-2 message.
- **Confirmed setup:** scenario0 event record0 receives child range [0,70); record1 receives [70,140). The already documented narrow 0x800205A8 lifecycle path preserves record0's child ID and sets event cursor to -1; parser first-use then initializes from child packet base0.
- **Correction:** the 2026-12-20 trace of Resource-1 writes to G+0x1536 relates to record5 on the separate script path. It must not be used to infer current-case record0 cursor state.
- **Derived:** 81 glyph packets in the four-row case reuse 11 slots; the 82-glyph three-row reference seed is not an exact proxy for the user's text. Exact user row text/token count remains an input gap.
- **No game patch or resource changes.** Continue from record0 and preserve the broader 0x800205A8–0x8002077C analysis boundary.

## 2026-12-20 — Overlay-validation integration synchronized with current main

- **Implemented on the draft PR branch, not yet merged:** root CMake now invokes the pinned overlay-cache correction before PSXRecomp runtime CMake; the helper verifies exact PSXRecomp HEAD and decompressed patch SHA-256, rejects overlapping tracked edits, validates patch paths, and verifies idempotence.
- The implementation was previously exercised successfully by Actions run 50543916474: seven applicator tests, exact recursive PSXRecomp pin, CMake-driven first apply, repeat-apply checks, patch diff check, standalone runtime configure, six production-linked regression tests and standalone runtime link all passed.
- The PR branch had diverged from main after later Resource120 and generated-C evidence commits. It has now been synchronized while preserving both histories and current main's root CMake settings. A new CI run against the refreshed PR head remains the required next gate.
- **Not yet verified:** full EsVb generated-C root configure/build with private local inputs, Windows game executable rebuild after the correction, physical Windows launch, disc boot or gameplay. Do not equate standalone PSXRecomp runtime success with game-level overlay-cache validation.
- Exact dependency pins and patch digest remain documented in `docs/OVERLAY_VALIDATION_RUNTIME_PATCH_2026-12-20.md`; no change to the PSXRecomp gitlink.

## 2026-12-20 — Overlay-validation synchronized PR CI passed

- **Confirmed:** Actions run 50553574805 completed successfully for exact PR head `66d193f807288755d4ed4f5e9dad62fd91ca5600`.
- Recursive checkout, PSXRecomp pin check, seven applicator tests, first CMake-hook application, repeat/idempotence checks and submodule `git diff --check` passed.
- Standalone PSXRecomp runtime configure passed; all six production-linked regression targets built and passed CTest (6/6); standalone `psx-runtime` linked successfully.
- Artifact IDs: runtime logs `17336372210`; pinned libwebp source `17336401649`.
- **Still Open:** EsVb's root target with private generated game C and the overlay hook, rebuilt full-feature Windows executable, physical Windows launch, disc boot and gameplay. Do not equate standalone runtime success with full game validation. Keep PR #2 draft.

## 2026-12-20 — Local full-root build blocked by incomplete source export

- Recovered and hash-verified the prior PSXRecomp source-export artifact (ZIP SHA-256 `9b78f3164c411fde37960f43681c4483c9134c0fe19f93245e268448ed127f05`) and the LLVM-MinGW Linux-hosted Windows x64 toolchain artifact (ZIP SHA-256 `1f552e0854992fb50b8e9402d1b4fd96cfc264808ae828bac9ab4d6cdcd215f9`).
- Toolchain identity matches the earlier Windows build record (LLVM `3a4d2c195d1cb0c2c0096103ac5f68f42cdc1b3f`; mingw-w64 `d3ebccee8801867aaeb0fe8c0e813945392718e1`).
- The source export is not a recursive checkout: root `.gitmodules` and PSXRecomp Git metadata are absent, `recomp-ui` is absent, and nested `psxrecomp/lib/retcomm-rbengine` is empty. Therefore this local snapshot cannot satisfy the applicator's exact-HEAD guard or produce the full UI/Rewind build.
- Do not disable those features or weaken the pin to force a nominal build. The current PR CI already validates the actual recursive checkout, the patch and standalone runtime; the full EsVb product target remains Open pending a complete recursive checkout plus private generated-C inputs.

## 2026-12-20 — Overlay correction included in a successful full EsVb Windows root link

- **Confirmed:** after recursive source recovery, private input restoration and clean Windows x64 CMake configuration, the real EsVb `psx-runtime` root target built successfully (726/726 Ninja steps, exit 0).
- The automatic overlay patch helper applied the exact archived patch at configure time against PSXRecomp pin `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`; repeated configure identified it as already applied. Patch SHA-256: `1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5`.
- Output PE32+ AMD64 GUI: `EsVb.exe`, 54,901,248 bytes, SHA-256 `3a8be9023cc1dbee97cb3809a41cb66006c17ef68d41a240871017c15b4ef633`. All 37 main generated-C shards, main dispatcher, all four EPICA image shards and overlay dispatcher were compiled.
- UI/Mods, PGXP and Rewind were compiled; nested rbengine snapshot ring is present; 13 framework manifests were staged under `mods/bundled`. SDL3 is statically linked; PE has system `OPENGL32.dll` import and no `SDL3.dll` import.
- Build warning separately recorded: `psx_debug_menu_host_json()` reads `g_players[1].kind` although `PSX_MAX_PLAYERS=1`. No fix is mixed into the overlay patch.
- **Still Open:** physical Windows launch, Mods-page visual test, physical controller movement/button test, full-disc boot, gameplay, and actual overlay transition/reset/savestate exercise. Vulkan SDK was absent; Vulkan renderer is a software stub in this package.

 
## 2026-12-20 — Overlay-cache correction merged and full Windows target linked

- **Merged into main:** PR [#2](https://github.com/metastigma-translations/EsVb/pull/2), squash commit `b251401537a91d600d76bc0eeb42bf383a76548b`. The branch was current with main at merge time; no submodule gitlink update.
- Root CMake now applies the pinned overlay-cache correction after the controller-input patch and before PSXRecomp runtime CMake. Exact pin: `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`; decompressed patch SHA-256: `1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5`.
- CI verification: Actions run 50553574805 passed 7/7 applicator tests, six production-linked runtime regression tests (6/6), and standalone runtime link. The real EsVb Windows root target was also cross-built locally with all generated main and EPICA overlay units: Ninja 726/726, exit 0.
- PE32+ AMD64 GUI: 54,901,248 bytes, SHA-256 `3a8be9023cc1dbee97cb3809a41cb66006c17ef68d41a240871017c15b4ef633`. UI/Mods, PGXP and Rewind compiled; 13 bundled mod manifests were verified by `release_stage.py stage-mods`.
- Final portable package: `EsVb-Windows-x64-overlay-cache-validated.zip`, 39 files, includes the executable-bound `EsVb.execution.json` sidecar and 13 bundled manifests. `release_stage.py stage-execution` verified the embedded identity and bound the manifest to the executable. ZIP CRC and SHA-sum checks passed; ZIP SHA-256 `4ada0d9e59f5c4f852cf719c6d58e709dcc56f7b51268170fd98d272d9cec104`.
- Original game inputs and generated C stayed private/local and were not committed.
- **Open runtime gates:** physical Windows launch, physical controller verification, full-disc boot, gameplay, and actual overlay transitions/reset/savestate tests. No Wine or sector-accurate CUE/BIN/CHD was available in the build environment. Vulkan SDK was absent; the package uses OpenGL and the Vulkan renderer is a software stub.
- **Separate warning:** `psx_debug_menu_host_json()` reads `g_players[1].kind` at `psxrecomp/runtime/src/main.cpp:19445` despite `PSX_MAX_PLAYERS=1`; this unrelated OOB warning is not part of the overlay correction and remains a separate follow-up.

## 2026-12-20 — Resource120 block-2 ring state restored after documentation re-read

- Read the existing Resource120 research sections before resuming code search. A mistaken note briefly appended in this session that mapped the target to event record5 was withdrawn; it conflicted with the existing opcode-pointer analysis.
- Correct mapping: interpreter `0x80092E5C` consumes opcode and advances the script pointer before handler dispatch. Handler `0x80092F98` reads actor selector / text-block index / event index from the three argument bytes. Scenario-0 `+0x4C` command `0A 01 02 00` selects text index2 / event record0. Script-3 `+0xAB` command `0A 02 05 00` selects text index5 / event record0.
- Confirmed target: event record0, child packet range `[0,70)`, base0. The previously documented targeted `0x800205A8` lifecycle analysis preserves record0's child row and initializes the cursor to the child's base through the -1 sentinel. `0x800201D4` increments by produced glyph count and wraps at the child capacity. CR/LF does not reset or advance the packet cursor.
- The original vertical scroll begins when row4's pen Y=67 crosses event threshold66; it moves the child layer -16px but does not alter packet ring state. Atomic scroll only changes animation cadence, so unchanged glyph erasure in the user's test is expected.
- Confirmed mechanism: packet-slot reuse overwrites both the 44-byte draw record and matching atlas tile. This explains progressive loss of the upper visible row while scrolling. Exact tested four-row string counts remain an input limitation; do not borrow the separate 82-token three-row or 81-token short four-row fixture as exact runtime input.
- **Next:** work from the already-proven 70-slot ring and model a safe visible-row retention strategy. Respect the 160-entry glyph-tile source allocation, second Event120 70-entry range, other shared-context descriptors and 288 draw-record pool. No game code or capacity patch changed.
- Corrected record: `docs/RESOURCE120_BLOCK2_SELECTION_CORRECTION_2026-12-20.md`.

## 2026-12-20 — Resource120 glyph overwrite cause confirmed; obsolete Event120 attempts removed

- Pre-cleanup `main` baseline audited: `6eb3b55ff9c4b5efef74750655b3a74c30fcd6ca`.
- **Confirmed:** Scenario-0 Resource120 text-block index 2 / event record 0 uses `event+0x12` as a glyph-packet cursor over the original 70-entry first child range. LF/CR advances the pen but does not reset this cursor. On wrap, the same index selects both the 44-byte draw record and the atlas tile, so a later glyph replaces the earlier glyph's image and coordinates.
- **Confirmed:** the row-4 `-16px` child-layer shift is independent of packet-slot ownership. Changing scroll cadence or increasing the ring length does not implement visible-row retention/recycling.
- **Removed from the current build path:** both unsupported Event120 flags, both `verify-event120-*` calls, and all false `event120_*` PASS/capacity report fields. The workflow now uses the supported plain EPICA pack command and the normal 702-resource verification.
- Removed the orphaned atomic-scroll test that imported a missing module, the document that claimed a 160-slot retention fix was complete, and the old integration/success entries from this status history.
- The confirmed cursor/writer analysis remains; no Event120 capacity patch, scroll-cadence patch, or gameplay fix is included in the ordinary two-BAT build. No in-game test is claimed.
- The 43-entry dirty-atlas-range queue remains a separate potential risk, not the observed cause in the consolidated Resource120 trace.
- **Next:** design a safe packet-slot retention/recycling strategy for the visible three-row window; do not substitute another ring-size or animation-speed patch.
## 2026-12-20 correction — PR #1 raw extractor purpose verified

- Corrected prior audit after retrieving the complete PR file list: PR #1 adds `tools/epica/raw_dialogue_tool.py` (read-only extractor), its tests, a catalog update, and the raw-prefix research document. It is not docs-only.
- The current `jp_text_tool.py` already performs editable dump/import for the same ID120–175 BE16 event banks. It does not preserve repeated pointer entries as alias relationships; duplicate adjacent pointers become empty per-index intervals. The PR extractor instead deduplicates physical targets but preserves every table index mapping and exact raw_hex/prefix data.
- Therefore PR #1 is redundant for ordinary translation workflow but complementary for forensic/raw-byte and duplicate-pointer inspection. It remains open and is not included in current main.
- Corrected detail in `docs/RESOURCE120_RING_OVERWRITE_AND_TOOL_AUDIT_2026-12-20.md`; this entry supersedes the previous inaccurate PR description.


## 2026-12-20 — Git-based Event120 160-slot capacity build candidate

- Confirmed source map: Resource-1 +0x26A30 is the first child allocator immediate: 0x24040046 (70) to 0x240400A0 (160).
- Confirmed guards: allocator calls remain 0x0C007FA2 at +0x26A5C and +0x26AE4; second child capacity +0x26AD0 stays 0x24040046 (70).
- Implemented a standalone guarded patcher with tests and wired it into the two-BAT build. It patches decoded Resource 1, packs normally, and verifies the 160/70 state after the 702-resource unpack.
- Scroll cadence, EXE, text payloads, BMP and metrics are not altered by the capacity patch. This does not implement visible-row recycling; runtime effect remains an in-game test requirement.

## 2026-12-20 — Resource482 record 38: allocation-trace checkpoint and count correction

- **Canonical trace:** `docs/RESOURCE482_RECORD38_TEXT_ALLOCATION_TRACE_2026-12-20.md`. The technical record was first committed as `ee252bae2d555f9d2d37d1d980834d65de97859b`; the unsupported earlier conversational value of 58 Russian glyph packets has now been explicitly withdrawn in a follow-up documentation commit.
- **Confirmed identity:** Resource482 nested-bank record 38, record-relative offset `0x69D` (decimal 1693), original end 1745, 50 text bytes plus suffix `00 00`. The exact Japanese payload occurs once at absolute Resource482 payload offset `0x979`. These offsets use different bases and are not contradictory.
- **Confirmed counter:** main-EXE helper `0x8002084C` counts the Japanese source as 23 tokens under the recovered byte rules. The earlier 58-token estimate for the Russian text is unsupported and withdrawn. A static estimate of 51 is **conditional only** on the actual custom encoding assumptions; the user's actual emitted bytes have not been captured.
- **Confirmed separate Resource0 path:** overlay base `0x8006BDB8`; `0x80082F30` calls `0x8002084C`, passes the result to `0x8001FE88`, then passes the same current string pointer to `0x80020028`. Direct callers found: `0x80087504` and `0x800875E0`.
- **Not established:** neither direct caller has been connected to Resource482 record 38; it is not known whether the Russian bytes are already present when the counter runs; actual runtime allocation units/owner and the writer that makes «Кам» disappear are still Open.
- **Separate from Event120:** no evidence connects this record to the Resource120/Event120 70-entry or experimental 160-entry child ring. Do not revive `--event120-atomic-scroll` or `--event120-dialogue-ring-160`.
- **No implementation change:** no executable, resource payload, translation, font BMP, metrics, or game binary changed. This checkpoint is static analysis/documentation only; no gameplay reproduction or fix is claimed.
- **Next executable steps:** (1) trace callers `0x80087504` and `0x800875E0` backward to the selected string-set and resource; (2) recover runtime initialization of table `0x8006AB28` and map its key to the three resource IDs; (3) capture the actual imported bytes for record 38; (4) compare the counter input pointer, allocation result, and parser input at runtime; (5) reproduce the disappearing prefix while monitoring the owning buffer/packet index and draw/atlas writes.
- **Handoff synchronization:** the earlier handoff-only checkpoint was committed as `7734a002a80d1855a5e83dc1b5c93e98505cae87`; this status entry closes the missing `RESEARCH_STATUS.md` part of that checkpoint.

## 2026-12-20 — Resource482 lookup-path correction: static table 0x8005AB28

- **Retraction:** the earlier address `0x8006AB28` and the description of that address as a dynamically populated table were incorrect. Main-EXE helper `0x800210C8` calculates its table pointer with `lui v0,0x8006` then `addiu v0,v0,-21720`, yielding **`0x8005AB28`**.
- **Confirmed source mapping:** with EXE load address `0x80010000`, VA `0x8005AB28` maps to file offset `0x4B328`. The original EXE contains 32 consecutive LE16 resource-selector values there: `422,424,426,428,422,422,422,430,432,434,436,438,440,442,444,446,448,450,452,454,456,458,460,462,464,466,468,470,472,474,476,477`. The subsequent halfword is zero and the following data does not continue the resource-ID sequence.
- `0x800210C8` sign-extends A0, indexes that table by two bytes, and stores the selected ID plus IDs +1/+2 at `0x80066678/+2/+4`.
- **Caller evidence:** Resource0 `0x800882F8` supplies context byte `EB65` as A0 to `0x80082630`; `0x80082630` preserves it in S2 and calls `0x800210C8` with that index. The caller also loads `EB66` into A1, but `0x80082630` overwrites A1 before the table lookup.
- **Negative result:** this `0x882F8 → 0x82630 → 0x210C8` route selects from the static 422–477 table and has no Resource482 entry. It is not the path for record38. Do not spend further time looking for dynamic initialization of `0x8006AB28`.
- **Record-byte correction:** the user's original raw hex does include `82 EA` and matches the actual 50-byte record. The previous empty search was caused by an omitted pair in the local search literal, not a source/dump discrepancy. The verified absolute payload offset remains `0x979`.
- **Still Open:** which of `0x80087504` / `0x800875E0` supplies the record38 string-set; what runtime object base is held in `0x8008FC8C`; which entry in its `s7 + 0xF764 + 2*EB66` offset table selects the text data; and where the destination glyph buffer is owned.
- **Next:** inspect the five Resource0 stores to `0x8008FC8C` at `0x80081234`, `0x800840D8`, `0x80086A1C`, `0x8008943C`, `0x8008D4D0`; trace their `0x800300F0` return values; then resolve the selected `0xF764/0xF765` table entry and capture actual imported bytes. No implementation patch or game binary change.
- Technical trace correction committed as `885c9ff9751ab74d1ffbf7a6cb54ee8316b20057`.

## 2026-12-20 — Resource0 loader table confirms Resource482 at selector index 1

- **Confirmed:** Resource0 VA `0x8008EF64` (overlay offset `0x231AC`) is an LE16 resource-ID table. Index 0 selects ID 481; **index 1 selects ID 482**; index 2 selects ID 483.
- **Confirmed:** companion mode-byte table at Resource0 VA `0x8008F064` (overlay offset `0x232AC`) has byte 1 = `01`. Resource0 loader `0x8008173C` reads this mode byte and selects `0x800148FC` for nonzero (internal LZSS) or `0x8001479C` for zero (raw).
- **Confirmed loader edge:** `0x8008173C` loads table entry 482 for selector index 1 and routes it through `0x800148FC`. `0x800811E0` passes its incoming A0 selector into `0x8008173C`; therefore calling `0x800811E0` with A0=1 loads Resource482 through the compressed resource loader.
- **Open:** which of the five callers of `0x800811E0` supplies selector 1; whether `0x80081854` copies the loaded Resource482 text data into the exact context offset table used by `0x80082F30`; and how record38 becomes the string pointer later counted/allocated.
- **Next:** inspect call argument setup at `0x800276B4`, `0x80027748`, `0x800278BC`, `0x80027A74`, and `0x8002FB24`; isolate the invocation with A0=1; then trace `0x80081854` copy ranges into the `s7+0xF764` string-set table and follow the selected record38 pointer.
- Detailed trace added in `docs/RESOURCE482_RECORD38_TEXT_ALLOCATION_TRACE_2026-12-20.md`, commit `5412125e373f592475ba49229789c90916bd7022`. No code patch or game binary change.

## 2026-12-20 — Main-EXE row-0 selector links the initializer to Resource482

- Main EXE table VA `0x8005BB84` (file offset `0x4C384`) is indexed as 7-byte rows using the value at `s0+8`. Row 0 bytes are `00 FF FF 00 00 FF 01`.
- At main-EXE `0x80027A74`, column 6 is loaded into A0 and passed to Resource0 `0x800811E0` when not `0xFF`. For row 0, that selector is **1**.
- Selector 1 maps through Resource0 `0x8008EF64` to resource ID 482, and mode byte `0x8008F065 = 1` routes it through `0x800148FC`.
- **Confirmed chain:** `0x8005BB84[row0][col6] = 1 → 0x80027A74 → 0x800811E0(1) → 0x8008173C → Resource482 → LZSS loader`.
- **Still Open:** whether the user's actual in-game scene is using row 0; how `0x80081854` copies the nested segment and its pointer table into the working context; and which exact runtime path resolves record38 into the pointer passed to the renderer.
- **Next:** trace `0x80081854` copies and parser expectations against Resource482's actual nested LE16 pointer table; inspect the caller context/row selection; then identify record38's renderer path and buffer owner. Technical trace commit: `622d4d5a93735cdd90787409020e19a66bed22d8`.

## 2026-12-20 — Resource482 segment copies mapped; grouped-string parser is not proven renderer

- **Confirmed copy map:** `0x80081854` copies source `+0x2C` length `0x2B0` to current context `+0xEB64` (command/state segment), and source `+0x2DC` length `0x7E4` to context `+0xF764` (nested LE16 text segment).
- **Confirmed record pointer:** the copied text segment begins with a 46-entry LE16 pointer table (table size `0x5C`). Entry 38 points to `+0x69D`; its bytes `83 4A 83 82...` match the CP932 beginning of `カモーシュ`.
- **Negative constraint:** `0x80082F30` treats the first byte at a selected pointer target as a count of NUL-terminated strings, then begins parsing at target+1. If passed A0=38 while this Resource482 text segment is active, it sees count `0x83` (131) and begins in the middle of CP932 `83 4A`. Thus the current static evidence does not support `0x80082F30` as the direct record38 renderer. Its actual callers `0x80087504` and `0x800875E0` remain real but are not associated with record38.
- **Command dispatcher:** Resource482's command segment starts `4F 00 46 07 64 13...`. Opcode `0x4F` dispatches to `0x800885A0` (sound-bank mode call) and advances two bytes. Opcode `0x46` dispatches to `0x800882BC` (three-resource group selection via EB65) and advances three bytes. This is not yet a full script decode or proof of the text-show command.
- **Next:** locate the consumer of the 46-entry LE16 text table that treats its targets as ordinary CP932 strings rather than count-prefixed groups. Trace subsequent script handlers from the actual Resource482 command segment, and determine whether any command resolves entry 38; only then trace the owning glyph/draw buffer. No runtime patch.
- Detailed technical record: `docs/RESOURCE482_RECORD38_TEXT_ALLOCATION_TRACE_2026-12-20.md`, commit `6e4f39029ef143bc17ca47fe4be38fabe974f4a3`.

## 2026-12-20 — Resource482 command selects record 38 at runtime

- **Confirmed command bytes:** command starts at segment-relative offset `0x22D` (absolute decoded Resource482 offset `0x259`) and contains `01 01 00 26 00`. The five-byte handler advances the next-command cursor to `0x232` (absolute `0x25E`).
- **Confirmed dispatch:** opcode `0x01` maps to Resource0 handler `0x800870F8`. Its operands are EB65=1, EB66=0, EB67=38, EB68=0; the command cursor advances by five.
- **Confirmed pointer resolution:** handler `0x800870F8` resolves LE16 table entry 38 from `context+0xF764`; it obtains offset `0x069D` and forms the raw CP932 pointer `context+0xF764+0x069D`. The two-byte prefix is `83 4A`, matching the source speaker label.
- **Confirmed runtime storage:** the handler initializes the two child descriptors through EXE `0x800205A8` and stores the resolved text pointer in a 24-byte per-context record at `context+0xEA80+24*n), field +0.
- **Open:** the consumer of that stored pointer, actual pointer/count/renderer call values, buffer owner/capacity, and why the visible «Кам» prefix is overwritten/hidden.
- **Next:** xref the per-context record and child descriptors to the frame/update consumer; then determine where text is parsed into glyph packets and the effective capacity. No fix is applied.
- Detailed trace: `docs/RESOURCE482_RECORD38_TEXT_ALLOCATION_TRACE_2026-12-20.md`, commit `5ff8d71ca4d0e1029a6fa3ddff0020f346d4bfe2`.

## 2026-12-20 — Resource0 EA80/EA98 descriptor allocation: confirmed 54-slot ranges

- `0x80081EBC` initializes the parent child-slot allocator. Resource0 initializer `0x8008085C..0x80080884` allocates the EA80 descriptor family with main-EXE `0x8001FE88(A0=54)`; `0x8008091C..0x80080934` allocates EA98 with a separate A0=54 range.
- Allocator `0x8001FE88` stores A0 in child-slot record `+6`, uses parent `+0x16` as the start cursor, advances it by A0, and returns a child index. The child record stride is 64 bytes.
- Parser `0x800201D4` uses descriptor `+8` to select the 64-byte slot, initializes its cursor from slot `+2`, and bounds/wraps against slot `+6`. Therefore the EA80/EA98 descriptors allocated by this initializer have **54 glyph-packet slots each**.
- Resource0 tail `0x8007DA00) calls `0x800201D4` for EA80/EAB0 descriptors; `0x800870F8` stores the record38 raw pointer into the EA80 descriptor selected by its selector/mapping logic. This makes the EA80 path relevant, but exact live EAE0/EAE2 indices remain Open.
- **Do not call 54 the root cause yet:** conditional Russian count 51 is below 54. Actual importer bytes, initial cursor values, additional glyph work, parallel descriptor writes, and runtime state selection still need proof. No capacity patch was made.
- Detailed trace: `docs/RESOURCE482_RECORD38_TEXT_ALLOCATION_TRACE_2026-12-20.md`, commit `2b6f069343de7302c6eee39eccfc6636baaa33d3`.

## 2026-12-20 — Resource482 record38 command-coordinate correction

- Correct command start: segment offset `0x228`, absolute decoded payload offset `0x254`, bytes `01 01 00 26 00`.
- Handler `0x800870F8` consumes five bytes, so cursor after command is `0x22D), absolute decoded offset `0x259`. Previous text mislabeled the resulting cursor as the command start.
- This is an address-label correction only: opcode1, selector1, zero flags, text index38, handler, and resolved pointer `context+0xF764+0x69D` remain confirmed.
- Technical correction commit: `d53cc1258949483730adbacf400412bfaf233815`.

## 2026-12-20 — Retraction of erroneous command-offset correction

- Direct indexed byte inspection confirms `01 01 00 26 00` begins at command-segment offset `0x22D), absolute decoded Resource482 offset `0x259`. The previous proposed `0x228 / 0x254` address was a manual hexdump alignment error and is withdrawn.
- Handler `0x800870F8` consumes five bytes; next-command cursor is `0x232 / 0x25E`.
- Index38 and pointer resolution `context+0xF764+0x069D` remain unchanged. Technical retraction: `4896c72aef6b23769477ac445858e0a533ce5a11`.

## 2026-12-20 — Resource482 record38 direct renderer found; LF consumes two following bytes

- **Offset correction:** command bytes `01 01 00 26 00 00` are at expanded Resource482 absolute offset `0x259), but command-segment-relative offset is `0x22D` because the command segment begins at `0x2C`.
- **Confirmed command:** Resource0 handler `0x800870F8` parses opcode `01`; operands identify actor 1, record index 38, slot selector 0. It resolves the LE16 pointer `0x069D` from context `+0xF764) and writes the direct string pointer into the actor text descriptor at `+0xEA80 + 24*(actor + EAE0[actor])).
- **Confirmed renderer path:** update scheduler `0x80081B38` resolves that descriptor and calls main-EXE `0x800201D4`. The renderer reads descriptor `+0` as the direct string pointer, `+4` as owner/context, and `+8` as child slot index; per-glyph work calls `0x8001F1CC`. This is the direct renderer for the Resource482 record38 command. The grouped-string parser `0x80082F30` is not used by this command.
- **Confirmed LF parser behavior:** `0x800201D4` consumes LF plus the next two source bytes (three bytes total) into a temporary token. `0x8001F1CC` interprets the first byte as LF and applies line movement; the two operand bytes are not rendered as glyphs.
- **Conditional translation incompatibility:** original Japanese bytes after LFs are two-byte CP932 tokens `81 75` and `81 40`. The supplied Russian text places one-byte ASCII `22` (quote) and `20` (space) immediately after the LFs. If following Cyrillic characters are encoded as two-byte custom tokens, LF processing consumes the ASCII byte plus the Cyrillic lead byte, leaving the trail byte misparsed. Actual imported bytes are still needed to confirm this on the user's build.
- **Important boundary:** this demonstrates a line-break token mismatch that can damage the first glyph after each newline. It does **not yet** prove the separate reported deletion of the already-rendered speaker prefix «Кам» by the end of line two.
- **Next:** capture actual translated bytes at the LFs; determine the supported two-byte LF operand semantics; then trace descriptor owner `+4`, pool manager `+0x30`, draw array `+0x34`, child pool `+0x38), cursor `+0x14), and owner capacity `+0x06) to locate packet reuse. No code, game binary, font BMP, or metrics changed.
- Full disassembly evidence appended to `docs/RESOURCE482_RECORD38_TEXT_ALLOCATION_TRACE_2026-12-20.md`; commit `5bbd4df00e96ebb222fe818b226848fdc1e91132`.

## 2026-12-20 — Correction: LF is one byte; owner draw-pool capacities mapped

- **Retraction:** the previous Resource482 trace incorrectly stated that the parser consumes bytes after LF. In `0x800201D4`, LF (`0x0A`) takes the direct one-byte branch at `0x80020370–0x80020378`. The three-byte operand branch at `0x80020388–0x800203C8` belongs to `#` (`0x23`), not LF. ASCII quote and space after LF are not swallowed. The LF-related suspected encoding bug is withdrawn.
- **Confirmed owner configuration:** Resource0 `0x800807D8` initializes parent owner `context+0xE9C0` via `0x80081EBC`; resulting fields are `+0x04=9`, `+0x06=5`, `+0x08=217`.
- **Confirmed meanings from `0x8001E5F0`:** `owner+0x06` governs five 64-byte child state slots; `owner+0x08` governs 217 initialized 44-byte draw records. The owner pointers are `+0x30` manager, `+0x34` draw-record array, `+0x38` child slots, `+0x3C` glyph scratch/upload buffer.
- **Confirmed descriptor setup:** `0x80080700` creates text descriptors at `context+0xEA80` and `+0xEA98` pointing to owner `context+0xE9C0`. `0x8001FE88` receives A0=54 as a horizontal bound in each descriptor's child slot; this is not the draw-record capacity.
- **Confirmed flush:** `0x800201D4` accumulates per-token draw data in manager cursor `+0x14`. If `owner+0x22=1`, it calls `0x8001EBDC`, which processes queued glyphs in slices of up to 18 cells, uploads via `0x80031348`, then resets the cursor and scratch pointer. 18 is not a total buffer size.
- **Capacity implication:** a single string estimated conditionally at 51 tokens is below 217 draw records, so current evidence does not support a simple one-message 217-record overflow. Exact imported token count remains unverified; cross-descriptor reuse, cursor lifetime, draw-array indexing, and atlas ownership remain open.
- **Next:** trace manager cursor and child/atlas addressing across multiple descriptor updates; determine whether the draw index is reset before another visible line/descriptor reuses those records. Do not patch LF handling, Event120 capacity, BMP, or metrics.
- Full trace correction and owner-capacity findings committed in `807d4feb9b3bae5324c5bc6deea4b4a1df96bcc8`.

## 2026-12-20 — Root cause confirmed: 58 game glyph packets wrap a 54-slot Resource0 ring

- **Correction to prior count:** current `tools/japanese/jp_text_tool.py` encodes ordinary spaces as custom pair `84 9F`, not ASCII `20`. The renderer `0x8001F1CC` treats `84 9F` as one glyph call to `0x8001EDF4`; counter `0x8002084C` also counts it. The exact translation re-encoded with current `CUSTOM_GAME_TEXT_BYTES` is 119 bytes (SHA-256 `2bfa667fc35b48b430dc4239002649a9857d2b4108d1f0f842f83566731012c1`) and counts **58**: speaker=6, first line=26, second line=26. The older estimate 51 omitted seven custom spaces; the temporary withdrawal of 58 is superseded by this exact tool reproduction.
- **Confirmed ring:** Resource0 parent context `E9C0` has 217 44-byte draw records in the first two init paths. EA80 and EA98 each reserve 54 records; `0x8001FE88` stores ring base at child descriptor +2, capacity at +6, and advances the parent reservation cursor by capacity. `0x800201D4` wraps when cursor reaches base+capacity.
- A third init path at `0x8008C8xx` reserves two 54-entry EA80 ranges but allocates only 109 backing draw records; its parent +8 count comes from caller immediate `0x6C` at `0x8008C910`.
- **Exact failure simulation:** with 58 packets and a 54-slot ring, token writes 55–58 wrap to slots 0–3 and replace speaker glyphs `Камо` with `дут.`. This matches the user-observed disappearing name. Event120 70/160 changes cannot affect this Resource0 ring.
- **Safe patch shape identified, not yet applied:** set all six 54-capacity immediates at `0x8008085C`, `0x8008091C`, `0x80086264`, `0x80086324`, `0x8008C960`, `0x8008CA38` to 64. Also raise the third path's `desc+8) backing draw-record count from 109 to 128 by changing caller immediate at `0x8008C910` from `0x6C` (callee adds one) to `0x7F`. Then both 64-entry rings occupy [0,64) and [64,128), exactly fitting the 128-entry/44-byte backing array. The first two paths already allocate 217 entries. Descriptor-metadata capacity stays five, of which two records are used.
- **Next:** implement a guarded/idempotent Resource0 patcher, tests for exact six capacity sites plus the backing-size dependency, verify decoded Resource0 changes only at seven intended instructions, integrate after EPICA unpack and before normal pack in the two-BAT workflow, run full resource round-trip verification, then hand the patched build to the user for in-game test. No code change/game patch is yet committed at this checkpoint.
- Full evidence: `docs/RESOURCE482_RECORD38_TEXT_ALLOCATION_TRACE_2026-12-20.md`, commit `703a863d4e0f06ed3758ea5238f486d08ffd8a86`.

## 2026-12-20 — Resource0 58→64 dialogue-ring patch implemented and wired into two-BAT build

- Added `tools/epica/resource0_text_ring.py`: guarded, atomic, idempotent patch of Resource0 ID0. Six EA80/EA98 capacity immediates change 54→64; the third constructor's 44-byte draw-record backing capacity changes 109→128. The patch checks six exact JAL call guards and rejects mixed/unknown states.
- Added `tools/epica/tests/test_resource0_text_ring.py` (11 tests): exact seven-byte footprint, idempotence, wrong call/word guards, partial state rejection, old backing rejection, short payload, malformed manifest and unsafe paths.
- Integrated into `workflow_two_bat.py`: apply to final decoded workdir before EPICA pack; verify after pack/unpack and inner-resource decode; include explicit Resource0 capacity/backing metadata in BUILD_REPORT_RU.json and final build message. Event120's separate 160-slot change remains separately reported.
- CI workflow updated to run the new module/tests on Windows and Linux. Removed the old missing-archive extraction step and checks the tracked `tools/japanese/jp_text_tool.py` instead.
- **Local PASS:** 11/11 new tests. The exact original decoded Resource0 payload (147,336 bytes; SHA `d75fcaa72eba7ebed44565663aa4dc2a41d7d35ea65f911b080a81330a3a0424`) was patched in a temporary directory. Exactly seven byte positions changed, at `14AA4,14B64,1A4AC,1A56C,20B58,20BA8,20C80`. Patched payload SHA `890e598936b7f50fa56798db57e03aba59c8b5da861994953abd4090b488cf8e`. Patch+verify passed; repeat patch returned unchanged.
- **CI caveat:** initial workflow run `50591756654` failed at the earlier extraction step because `tools/Japanese_Text_Tools_0.4.0.zip` is absent from the repository. Neither runner reached tests. The workflow now uses the checked-in Python source; wait for its replacement run before recording CI PASS.
- **Not yet validated:** full 702-resource pack/unpack through the end-user build pipeline and actual gameplay/emulator output. No claim of in-game fix yet.
- Implementation commits: workflow `e47e1bc4e4066195c064bc6e4882b87d1361b219`; patcher `fedf501eda6e3f2f72b49fa9a6a7f0d43457fd4f`; tests `8d0c06428439b3fd675ed7eaf2feb470f6519f1d`; CI test filter `e66a6185aecf30e1155f98b8225d15e3ec2ae6b5`; missing-archive CI correction `e2bfd268f4ffa7f6eec5421b242eef5467952b19`.

## 2026-12-20 — Resource0 64-slot fix: CI and packaged build kit PASS

- Corrected Japanese/EPICA CI run `50592132428`: **PASS** on Ubuntu and Windows, Python 3.11. Each runner passed EPICA discovery 57/57 (including Resource0's 11 regression tests), dialogue-dumper 3/3, CP932 Cyrillic 3/3, and nested pipeline 9/9.
- Updated tests now align with the raw-block-only texture import contract: preview.png and indices.png are visual-only; raw image/CLUT/decoded data are the inputs. The prior failures were stale test API/fixture expectations, not production importer regressions.
- Build-kit workflow run `50592263581`: **PASS**. Package validator now requires the Resource0 patcher and user-facing 64-slot note, and verifies both Resource0 patch and verify stages in the two-BAT workflow.
- Packaged artifact `EsVb_RU_FULL_BUILD_KIT_160.zip`, 62 files, SHA-256 `a06ab4194b113e3843c4331d7322ad8fcef1b643a811f7638f35cd6d2dbbc834`. ZIP inspection confirmed exactly two root BAT files, inclusion of Resource0 patcher/docs/workflow, and exclusion of tests, pyc, original game binaries and translated binary outputs.
- **Remaining runtime gates:** run the 02 build BAT against the user's full local working directory and confirm the 702-resource round trip; then launch the game and test record38 plus the following message. No in-game pass is claimed yet.
- Detailed trace `docs/RESOURCE482_RECORD38_TEXT_ALLOCATION_TRACE_2026-12-20.md`, CI+package result entries and kit usage note are saved in main.

## 2026-12-20 — Resource0 build-kit artifact independently retrieved and verified

- Retrieved GitHub Actions artifact `17351214770` (`EsVb_RU_FULL_BUILD_KIT_160.zip`) from successful packaging run `50592263581`.
- Independent local verification: file size `265,228` bytes; SHA-256 `a06ab4194b113e3843c4331d7322ad8fcef1b643a811f7638f35cd6d2dbbc834`; ZIP CRC/testzip **PASS**; 62 entries.
- Exactly two root BAT entry points are present: `01_UNPACK_AND_DUMP.bat` and `02_BUILD_PATCH_REPACK.bat`.
- The archive contains `tools/epica/resource0_text_ring.py`, `workflow_two_bat.py`, and `docs/RESOURCE0_DIALOGUE_RING_64_BUILD_2026-12-20.md`. It does not contain original `EPICA.BIN`, original `SLPS_014.65`, or a translated output binary.
- This is a build kit, not a prebuilt translated game. The remaining gates are the user's complete local two-BAT build (including 702/702 resource verification) and in-game validation of Resource482 record38 followed by the next dialogue message.


## 2026-12-20 — Remove unvalidated Resource1/Event120 capacity experiment after runtime hang

- **User runtime report:** the combined `EsVb_RU_FULL_BUILD_KIT_160.zip` build hung at the first dialogue file. This is a reported in-game observation; it has not been independently reproduced in this environment.
- **Confirmed source behavior:** the old workflow modified decoded Resource1 at relative offset `0x26A30`, changing instruction `0x24040046` (70) to `0x240400A0` (160), then required that changed value during post-pack verification. The old kit also shipped `event120_first_ring.py` and its experiment document.
- **Decision/action:** remove that Resource1/Event120 patch stage, its verification stage, build-report entry, patcher, test, experiment document, and all package-workflow requirements. The new two-BAT workflow applies only the separate Resource0 64-slot dialogue-ring patch. Resource1 receives no dedicated capacity instruction patch; its original 70/70 state is not rewritten.
- **Evidence boundary:** this removal is an isolation step requested by the user. It does not yet prove that the Resource1 patch caused the hang. The Resource0 patch remains in the kit and still requires runtime validation.
- **Package identity:** the replacement artifact is named `EsVb_RU_FULL_BUILD_KIT_64_NO_EVENT120.zip`; the previous `..._160.zip` is superseded and must not be reused for testing.
- **Next:** verify the updated GitHub package workflow, run its CI/package checks, retrieve and inspect the new ZIP, then validate the user's standard two-BAT build and first-dialogue runtime behavior.


## 2026-12-20 — Resource1/Event120 removed; replacement build kit independently validated

- Removal commit: `83dc211e9a679903f6958d160eab6a34d1be59b5`; verified as `main` before this validation checkpoint.
- Packaging workflow run `50635387961`: **success**. The package job completed all steps, including the Resource0-only package validator and artifact upload.
- Replacement artifact: `EsVb_RU_FULL_BUILD_KIT_64_NO_EVENT120`, artifact ID `17369422801`; ZIP size **261,509 bytes**; SHA-256 `d24a1cc015def1ba318e150ef63a5151c280d0006d1f94d3b2b440a308f97dac`; ZIP integrity test PASS; **60 files**.
- Archive audit: exactly the two supported root BAT entry points; no Event120 patcher, test or standalone Event120 experiment note; no `event120` filename; zero `event120` references in packaged `workflow_two_bat.py`; both Resource0 patch and verify calls retained. No original or translated game binaries are included.
- Local source-input check used the original `EPICA.BIN` SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e` and original executable SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- Original EPICA self-test: **PASS**, 73 known outer-LZSS resources. Unpack: **702/702** resources. Inner-LZSS decoder: **192** resources.
- Applied new Resource0-only patch to a fresh original unpack: patch **PASS**, verify **PASS**; Resource0 output SHA-256 `890e598936b7f50fa56798db57e03aba59c8b5da861994953abd4090b488cf8e`.
- Isolation fact: Resource1 `+0x26A30` remains original instruction `0x24040046` (70); the removed 160-slot experiment is absent. Resource482 remains byte-identical to the original extracted payload in this patch-only check.
- **Not yet done:** full translation/font merge + complete two-BAT output build on the user's actual working directory; 702-resource post-pack round trip of that translated output; in-game first-dialogue test. CI package validation and patch-only original-resource validation are not gameplay validation.


## 2026-12-20 — Correct Resource0 ring/backing-pool mismatch identified and repaired

- Previous patch error: first two constructor loops were counted once instead of twice. Each iteration creates both EA80 and EA98, so each path uses four rings.
- At 64 slots each path reserves 256 records, but previous backing capacity was 217: a 39-record overrun.
- owner+8 is the record count: 0x80081EBC stores arg+1; 0x8001E548 allocates 44×count bytes; 0x8001E644 initializes count records; 0x8001FE88 increments the shared reservation cursor.
- Correct backing counts: path1 217→257 (argument 0x800807D0: 216→256); path2 217→257 (0x800861D8: 216→256); path3 109→129 (0x8008C910: 108→128). Six ring capacities remain 54→64.
- Local tests 14/14 PASS. Original EPICA Resource0 patch/verify, 702-resource repack/unpack and 192-resource inner-LZSS scan PASS. Resource1 and Resource482 unchanged.
- Gameplay test of the corrected package remains OPEN.


## 2026-12-20 — Corrected Resource0 pool patch: CI, package and EPICA round-trip PASS

- Commit `394962382a484f6e87df75213db1faef99619d15` verified on main.
- Corrected package CI run `50639017161`: PASS. Artifact `EsVb_RU_FULL_BUILD_KIT_64_POOLFIX.zip`, ID `17371486402`, size 261,144 bytes, SHA-256 `df97eed6fd64b4f53ff0e453a350a05c0cf4f233a0c155afbae531e04592bf05`.
- Archive: 60 files; only two root BATs; no Event120 file or workflow reference; Resource0-only patch and verification retained.
- Japanese/EPICA test run `50639017168`: Ubuntu and Windows PASS (Python 3.11).
- Exact downloaded package patcher verified on fresh original EPICA input. All 702 outer resources repacked/unpacked; 73 external and 192 internal LZSS resources decoded; Resource0 changed at 11 intended offsets only; Resource1 and Resource482 stayed byte-identical; Resource1 +0x26A30 remains 70.
- Rebuilt EPICA SHA-256 `8907a850cca8b48d36711d3adddeddbc2e5888b87260edb55a9755c9251333cb`.
- **Gameplay gate remains OPEN:** user must test the corrected translated build, specifically first dialogue, Resource482 record 38, and following message.


## 2026-12-20 — Resource0 story dialogue expanded to 128 packets

- Available Russian seed snapshot: Resource482 46 records/max 91 packets/8 above 64; Resource483 15 records/max 90/4 above 64; Resource481 max57; Resource647 max42. Current story banks 0482+0483 have 12/61 records above 64.
- Allocator 0x8001FE88 masks ring capacity to 8 bits at 0x8001FF10; 128 is valid, 256 is not. Renderer capacity/cursor fields are halfwords.
- Backing pools now 513/513/257 records for 4/4/2 ring instances. Parent caller args 512/512/256. Added memory is 28,160 bytes total compared with 64-slot pools.
- Patcher guards all six ring immediates, three parent backing immediates, eight allocator/parent calls and three loop back-edges. Exactly 12 changed byte positions. Local focused tests 14/14 PASS.
- Original EPICA: patch/repack/self-test/unpack PASS; 702 resources, 73 external LZSS, 192 internal LZSS. Resource1 and Resource482 unchanged. Patch-only output SHA b365423a872afd0551eec53a9460b4adaa43fbe7b7726ccea8a408dc7713f243.
- In-game test of longest Resource482/483 story records remains OPEN; 64-slot package is superseded.


## 2026-12-20 — 128-slot CI integration correction

- First CI attempt identified two workflow/test harness issues, not Resource0 patch-word mismatches:
  - package validator correctly requires zero Event120 references in workflow_two_bat.py, but the build completion banner itself mentioned the removed subsystem; the banner now says only that no Resource1 capacity patch is applied.
  - test_resource0_text_ring.py initially added its own test directory to sys.path, so the top-level resource0_text_ring module was not found on GitHub Actions. The path now points to tools/epica, matching the test package layout.
- Re-run both Windows/Linux tests and the Resource0-only build-kit package validator before issuing the 128-slot artifact.


## 2026-12-20 — Resource0 story-dialogue 128-slot kit: CI and exact-package EPICA round-trip PASS

- Current implementation commit `afa901ab3fca288dc4a4b5b39d95713eba5f0451`; CI correction commit `bc5fc62cf16ac2e623e054a9e7b11f10226b8097`.
- Package CI `50644928129`: PASS. Artifact `EsVb_RU_FULL_BUILD_KIT_128_POOLFIX.zip`, ID `17374055812`, 261,942 bytes, SHA-256 `163f457f9b83a42e3b070fdcfc466f577b5757a4a20b87f3e992a5eccc1ad982`.
- Japanese/EPICA test CI `50644928030`: Windows and Ubuntu PASS, Python 3.11. Fourteen Resource0 patcher tests are included in EPICA test discovery.
- Exact downloaded package patcher verified on original EPICA. Six rings = 128; pools = 513/513/257; exact 12-byte-offset footprint; Resource1 and Resource482 unchanged.
- Complete EPICA pack/self-test/unpack: 702 resources, 73 external LZSS, 192 internal LZSS. Rebuilt container SHA-256 `b365423a872afd0551eec53a9460b4adaa43fbe7b7726ccea8a408dc7713f243`.
- Gameplay test of long 0482/0483 story entries remains OPEN. This package is a build kit, not a prebuilt translated game.


## 2026-12-20 — Runtime regression report on 128-slot Resource0 build; 96-slot target

- **Confirmed user report:** testing the 128-slot package broke rendering and graphics. The 128-slot package is rejected for runtime use; the earlier static allocation and EPICA round-trip checks do not override this gameplay result.
- **Open root cause:** the report does not yet isolate whether corruption comes from larger parent draw-record arrays, heap layout/ownership, renderer assumptions, or an interaction with graphics work. No one mechanism is claimed as confirmed.
- Target reduced to 96 packets per ring: six ring immediates 0x24040060; parent draw-record pools 385/385/193; each record 44 bytes; total backing allocation 42,372 bytes.
- 96 reduces allocation by 14,080 bytes relative to 128 and adds 14,080 bytes relative to 64. The longest inspected story seed is 91 packets, leaving only five packets of margin.
- Patcher transition rules: accept exact stock 54, previous 64, rejected 128, or target 96 layouts; normalize to 96; reject mixed/unknown layouts. Verify requires 96.
- Scope remains Resource0-only. No Resource1/Event120, EXE, TIM, graphics payload, font BMP, or translation change is part of this adjustment.
- Static package/EPICA checks are necessary but not sufficient. Runtime acceptance remains OPEN pending the user's test of dialogue rendering, general renderer stability, and graphics integrity on the 96-slot build.
- Details: docs/RESOURCE0_DIALOGUE_RING_96_BUILD_2026-12-20.md; 128-slot note marked superseded.


## 2026-12-20 — 96-slot patcher footprint check corrected per input layout

- First CI run for commit `22897a0d8f4ba8bddec2a9396be532c950394c0a`: package workflow PASS; Japanese/EPICA test workflow failed in the Resource0 unit test's expected-byte list, on Windows and Ubuntu.
- **Confirmed test-harness mistake:** the patcher correctly rewrote the nine guarded instruction words, but the test/validator assumed a fixed 12 changed bytes. The actual number depends on the source immediate: original 54→96 changes 11 bytes; 64→96 changes 9; 128→96 changes 12.
- Fix: compute the expected changed-byte set by comparing before/after bytes only within the six ring and three backing instruction words, then compare it with the complete Resource0 diff. Any change outside those nine words remains rejected. Tests assert 11/9/12 bytes for the three source layouts.
- This correction changes only the patcher's byte-footprint validator and tests; target instructions/pool counts remain 96 and 385/385/193. Re-run both platforms before calling the kit verified.


## 2026-12-20 — Resource0 96-slot package, CI and original-EPICA round-trip verified

- Corrected 96-slot CI commit: `e74ba549939d00f9f4ca99a6d4b9908875942c00`.
- Japanese/EPICA workflow run `50647976018`: **PASS** on Ubuntu and Windows, Python 3.11. The LZSS decoder, Japanese dialogue dumper, 66-letter Cyrillic CP932 check, and nested text insertion pipeline all passed.
- Build-kit package workflow run `50647976014`: **PASS**. Artifact ID `17374717071`, `EsVb_RU_FULL_BUILD_KIT_96_POOLFIX.zip`, 261,912 bytes, SHA-256 `71e61d768fec700982e95a42205c3c67bc0e6afee6ef897ccdff54d537108a31`.
- Artifact inspection: ZIP integrity PASS; 60 files; exactly the two supported root BAT entry points; no nested BAT, test directories, or Event120 artifacts. Packaged patcher has target ring 96 and pools 385/385/193.
- The exact patcher extracted from that artifact was applied to a fresh copy of the original EPICA unpack. Patch and verify both PASS. The original source work directory was not modified.
- The patched original EPICA container was repacked, self-tested, and unpacked. All 702 resources returned; 73 external LZSS resources and 192 internal LZSS resources decoded successfully.
- Byte-level comparison of all 702 decoded resource payloads found **only Resource0 changed**. Resource0 changed in 11 byte positions for retail 54→96; Resource1 and Resource482 are byte-identical to their source payloads. Patched Resource0 SHA-256: `443a719ab299097cc7cd9c83d890e840b390e59c70ae5892cb6e6cbd3e30de0c`.
- Repacked original-based EPICA: 46,120,960 bytes; SHA-256 `d70664331e42c96bfc3e0ce441c75644e4a8b9c59335e619f8486118e328cb25`.
- **Runtime gate remains OPEN.** This is an original-EPICA Resource0 capacity test container, not the user's complete Russian translated game and not proof that graphics/rendering are fixed. The 96-slot target has only five packets of margin above the longest inspected 91-packet seed. User must test story dialogue, general rendering and graphics before this variant is accepted.


## 2026-12-20 — Resource0 scratch-buffer calculation error found after 96-slot graphics regression

- **Confirmed user runtime report:** the 96-slot package also leaves graphics/rendering broken. The 96-slot output is not accepted.
- **Confirmed omitted capacity:** owner allocation `0x8001E548` creates an independent glyph staging buffer of `84 * owner+4` bytes at owner+0x3C, separate from the 44-byte draw-record array `44 * owner+8` at owner+0x34 and the 64-byte child-state array `64 * owner+6` at owner+0x38.
- Resource0 first-owner constructor inputs resolve to owner+4 = 9 for Paths 1/2 and 5 for Path 3. Their staging capacities are only 756 and 420 bytes, respectively.
- **Confirmed write path:** the Resource0 renderer splits input at LF and passes the current line to `0x8001F1CC`; each glyph branch calls `0x8001EDF4`. That routine writes one 84-byte tile at manager+8 and advances manager+8 by 84; the glyph loop has no comparison against the staging allocation count before continuing to the line terminator. The upload routine `0x8001EBDC` is a separate consumer/reset step.
- Re-encoded saved Russian seed snapshot with current `encode_game_text`: Resource482 max line 42 glyphs (64/110 lines >9); Resource483 max line 42 (24/31 >9); Resource481 max32; Resource647 max33. A 42-glyph line needs 3,528 bytes, not 756 bytes.
- Therefore the earlier 44-byte ring/backing arithmetic was correct but incomplete. It did not account for the separate 84-byte glyph-staging pool; 96/128 ring sizing does not repair that buffer overflow.
- Do not produce another ring-size-only kit. Next step is a separate guarded Resource0-only correction of the first-owner staging input values, with ring and backing sizes treated as independent parameters.
- Evidence and exact addresses/counts: `docs/RESOURCE0_GLYPH_SCRATCH_OVERFLOW_2026-12-20.md`.


## 2026-12-20 — Resource0 glyph staging count re-audited; 48-tile candidate wired

- Confirmed allocation chain: `0x8001E548` allocates the independent glyph staging source array as `84 * owner+0x04`, draw records as `44 * owner+0x08`, and 64-byte child state rows as `64 * owner+0x06`.
- First-owner capacities in three Resource0 constructors are 9, 9 and 5. Per-glyph decoder `0x8001EDF4` writes 84 bytes at the current manager+8 pointer and advances it by84; the parser loop has no compare with the owner+4 allocation limit before finishing its current text chunk.
- Saved translation snapshot line audit, using current `encode_game_text`: Resource482 110 lines/max42/64 lines >9; Resource483 31 lines/max42/24 lines >9; Resource481 max32; Resource647 max33. This is separate from the 44-byte ring pool.
- Candidate target: first-owner staging counts 48/48/48 = 4,032 bytes each, with +10,164 bytes total relative to 9/9/5. Six ring sites remain 96 and draw record pools remain 385/385/193.
- Path1/path2 patch sequences restore s1=8 after their first parent initialization before secondary owner setup; Path3 changes only the first-owner argument. No secondary owner capacity, EXE, Resource1/Event120, graphics asset, font BMP, or translation bytes are changed.
- Aggregate staging usage before callback reset remains an Open runtime question; 48 only covers the saved maximum single line of42 plus six tiles of margin. No claim of final graphics fix yet.


## 2026-12-20 — Corrected text staging count and unresolved path3 scratch ownership

- The 48-glyph candidate is insufficient. Directly reproducing the accepted byte classes of `0x8001F1CC` on the exact saved seed ZIP yields max87 glyph packets in Resource482 and Resource483; max single line41. LF and opening quote following LF are controls/ignored, not glyph uploads. The previous 88 estimate is withdrawn.
- 4/8/12 in the Resource0 update loops are sequential chunks/lines of one descriptor, not a multiplier for independent messages; do not allocate 87×12 on that basis.
- A 96-glyph staging buffer can hold one complete 87-glyph record with nine slots of margin.
- Path3 update `0x8007DA6C` calls 201D4 on EAB0 first and EA80 second before testing the second call result. EA80/EA98 rings belong to owner E9C0; EAB0+4 still needs exact owner pointer tracing. Path3 also initializes a parent at EA40 with owner+4=49 / +6=4 / +8=49, but the association to EAB0 is not yet proven.
- Final scratch size and whether path3 requires one shared 174-tile staging array or two independent 87-tile arrays remain OPEN. No further build package should be delivered before the owner/callback topology is resolved.


## 2026-12-21 — Resource0 atlas VRAM boundary recalculated; 94-slot candidate replaces 96

- Confirmed source geometry: owner initializer `0x80081EBC` sets atlas base X=960 VRAM words and Y=256 pixels. Allocator `0x8001FE88` assigns sequential child slot ranges from owner+0x16. Uploader `0x8001EBDC` maps each slot into18 rows per column; each column is3 VRAM words wide, each glyph row14 pixels.
- PS1 VRAM width is1024 words. From X=960 only64 words remain; `floor(64/3)=21` columns, `21×18=378` physically addressable slots per owner.
- First two Resource0 constructors each allocate four rings. C=96 needs384 slots: slots378–383 start at X=1023 with width3 and overrun the VRAM edge. C=128 needs512 slots; 134 exceed the limit. These capacities are rejected regardless of their correct44-byte RAM-pool arithmetic.
- Uniform per-ring maximum under the four-ring owner is `floor(378/4)=94`. C94 uses376 slots (two spare). Path3's two rings use188.
- Correct draw-record pools for C94: 377/377/189 records at44 bytes each; allocations16,588/16,588/8,316; total41,492 bytes. Ring immediate `0x2404005E`; backing caller args376/376/188.
- Scratch-48 experiment retracted: `0x80081EBC` sets `owner+0x22=1`; `0x800201D4` calls `0x8001EBDC` after each glyph-producing parse chunk; uploader resets manager+8 to owner+0x3C. The84-byte source buffer is not required to hold an entire text line. Restore original9/9/5 owner+4 counts; the seven-instruction 48/48/48 edit is removed.
- The corrected patcher accepts only fully matching known layouts (54,64,96,94,128), allows old96/128 to be downgraded to94, and checks that the target stays within the378-slot atlas bound.
- Technical record: `docs/RESOURCE0_VRAM_ATLAS_SLOT_LIMIT_2026-12-21.md`. This is a geometry-bounded candidate; runtime graphics acceptance remains OPEN until tested in the game. Do not claim a gameplay fix from CI or EPICA round-trip alone.



## 2026-12-21 — Downloaded 94-slot package independently checked against retail EPICA

- Exact artifact from package workflow run 50819503039: EsVb_RU_FULL_BUILD_KIT_94_VRAMFIT.zip, artifact ID 17445259142, 267,598 bytes, SHA-256 bef342ede87c522ddca5bfd20b3d6b459834ab58baba7294f40a831521e67b1d.
- ZIP integrity PASS: 61 files, exactly the two expected root BAT entry points, no nested BAT, no test directories. Atlas-limit document and scratch-hypothesis retraction are included.
- Applied the exact downloaded kit's patcher to a fresh retail EPICA unpack. Patch+verify PASS. Resource0 words read back as six 0x2404005E ring instructions and pool instructions 0x24020178 / 0x24020178 / 0x240200BC.
- Packed the patched container, ran EPICA self-test, unpacked all 702 resources, and decoded the same 73 external LZSS and 192 internal LZSS resources.
- Correct apples-to-apples payload comparison: created a second clean unpack of the original EPICA with the same package toolchain, then applied the identical outer/inner LZSS decode stages to both original and patched containers. All 702 resource filenames and payload sizes aligned.
- Exactly one resource differs: Resource0 (0000.bin), unchanged size 147,336 bytes. The exact changed offsets are 0x14A18, 0x14A19, 0x14AA4, 0x14B64, 0x1A420, 0x1A421, 0x1A4AC, 0x1A56C, 0x20B58, 0x20BA8, 0x20C80 (11 bytes).
- Resource0 SHA-256: retail d75fcaa72eba7ebed44565663aa4dc2a41d7d35ea65f911b080a81330a3a0424; patched e13dea80787659161f4ca0f61314d930c1a93fdab77fb6eec16bccf04961a983.
- Resource1 and Resource482 are byte-identical across the two decoded trees. By construction this Resource0 patch does not touch TIM/P0/P1/P2 resources, the font BMP, metrics, EXE, or translation text.
- This validates the artifact's Resource0-only container scope, not runtime rendering. The 94-slot target is still a geometry-bounded gameplay candidate and requires the user's in-game graphics/dialogue test.


## 2026-12-21 — Restore user-confirmed Resource0 64_POOLFIX as the only normal build

- **User runtime confirmation:** the user explicitly reports that `EsVb_RU_FULL_BUILD_KIT_64_POOLFIX.zip` works. This is now the controlling known-good reference for Resource0 story dialogue. Do not replace it with a new capacity/atlas design.
- Exact archived Actions artifact: run `50639017161`, artifact `17371486402`, name `EsVb_RU_FULL_BUILD_KIT_64_POOLFIX`. ZIP size 261,144 bytes; SHA-256 `df97eed6fd64b4f53ff0e453a350a05c0cf4f233a0c155afbae531e04592bf05`.
- Restored the exact four source files from commit `394962382a484f6e87df75213db1faef99619d15`: Resource0 patcher, its tests, `workflow_two_bat.py`, and the package workflow. Restore commit: `4005b11fff2003c252097e596a01c6ee4a019f2e`.
- The restored patcher writes six 64-slot ring values and the matching 44-byte pools `257/257/129`; the normal two-BAT build does not alter Resource1/Event120.
- The 96-, 94- and 128-slot variants are rejected for use. The 48/48/48 glyph-staging experiment is withdrawn. Do not continue atlas-layout or scratch-capacity experiments in the normal build path.
- Keep this exact package/source combination as the baseline. Any future investigation must be separate, opt-in and must never overwrite this working kit.
- Exact archive audit: ZIP integrity PASS; 60 files; only the two expected root BATs; no nested BAT. The packaged patcher contains `NEW_RING_WORD = 0x24040040` and `NEW_BACKING_COUNTS = (257, 257, 129)`.


## 2026-12-25 — Native-port roadmap and external cutscene runtime focus

- **User-confirmed:** the port has already been launched. First boot is not an outstanding task.
- New active roadmap: [PORT_ROADMAP_2026-12-25.md](PORT_ROADMAP_2026-12-25.md).
- The next implementation is host playback of externally supplied H.264/AAC MP4 cutscenes, bridged to proven game call sites. The user handles conversion/restoration; no converter is required in the repository.
- Confirmed sidecar facts remain: three STR/MDEC A/V sequences in extent entries 3–5, 1380/1380/584 complete frames at 304×208, with interleaved XA audio-sector counts 1725/1725/730.
- **Open:** MDEC register/DMA call chain, selectors/clip IDs, frame cadence, game-level start/stop/skip/completion semantics, and the pinned runtime's decoder/render/audio integration points.
- **Next executable action:** search the complete PS-X EXE/generated code for MDEC register accesses and DMA channel setup; trace each caller to selection data. In parallel inspect pinned host render/audio APIs. Do not assume extent order is the movie ID.

## 2026-12-25 — External cutscene runtime interface map confirmed

- Detailed record: [EXTERNAL_FMV_RUNTIME_INTEGRATION_2026-12-25.md](EXTERNAL_FMV_RUNTIME_INTEGRATION_2026-12-25.md).
- **Confirmed video route:** the pinned PSXRecomp FMV presenter consumes `FmvHdTimeline` with guest cycle/frame, execution epoch, CD SetLoc/delivered LBA, stream generation, and MDEC decode serial. `FMVHD003` maps inclusive stream LBA ranges and per-frame signatures/LBAs to the existing replacement-frame worker/RGBA ring.
- **Confirmed audio route:** `PSXModPCMCallback` runs after SPU/shadow synthesis on the emulation thread for 44.1-kHz stereo S16 and is wired through `spu_set_pcm_overlay()`. Cursor state must be snapshot/rewind/rollback-safe.
- **Confirmed XA gate:** `cdrom.c::maybe_deliver_xa_audio(raw_data,lba,delivery)` is called with sector identity before XA decode and `spu_cd_audio_push()`. This can be extended to suppress only matching movie sectors once an external replacement is active.
- **Inferred implementation:** retain the existing FMVHD003/LBA/signature binding; add an in-process MP4 H.264 frame provider and AAC PCM provider. A separate playback window or external player is not the target.
- **Open:** Media Foundation availability in the actual LLVM-MinGW toolchain, exact movie trigger/skip/stop callers, robust XA suppression activation, and audio cursor reconciliation after restoring a save/rewind timeline.
- No original EXE/EPICA/XA, generated game C, or user MP4 assets were changed or added to Git.
## 2026-12-25 — External MP4 cutscene implementation added on feature branch

- Branch: feature/external-fmv-mp4 (based on de942fef).
- Added a pinned PSXRecomp patch to extend the current MDEC FMV replacement provider and supply AAC PCM slices at the exact CD/XA sector callback. The branch also adds a Media Foundation provider, CMake hook, Mod manifest, Linux FMV regression coverage and a Windows UCRT64 compile/link workflow.
- Expected external pack: executable-directory fmv_hd/liste.txt, and for every listed pack index.bin (FMVHD003) plus movie.mp4. The index keeps the existing signature and CD-LBA identity; no converter/index tool is added.
- Video retains the game's own MDEC presenter matching; AAC slices are selected by matching LBA and the confirmed 7-MDEC/1-XA interleave, 4,704 stereo frames per eligible sector.
- Missing/failed MP4 video falls back to the existing replacement-image pack/native scanout. Missing/failed AAC falls back to original XA. Non-Windows builds retain the plugin identity but do not enable replacement.
- Verification pending: Linux runtime tests and Windows Media Foundation compile/link are added to CI but have not yet run on this feature commit. Full Windows EsVb relink and in-game playback remain open.
- User already launched the game; initial boot is not a remaining task.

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

Code checkpoint: `2a3ef2bd289f40dd04a6331236b8110dde5077af` on `feature/external-fmv-mp4`, PR #6 draft. The implementation now includes the opt-in FMVHD003 writer consuming the published `MDECDecodeSourceRange` at guest-side depth24 scanout.

- `memory_init()` enables the on-demand host RAM provenance sidecar only when `PSX_FMV_HD_CAPTURE_DIR` is set before process launch. Unset preserves the normal no-capture path.
- The writer stores the scanout's current `delivered_lba` into the FMVHD003 per-frame LBA table, matching existing `gpu_fmv_hd_lookup()`; it separately validates the actual MDEC source interval `first_lba..last_lba`.
- Fail-closed checks cover stream generation/epoch, colour decode serial order, consumed-halfword provenance, non-overlapping source intervals, strictly increasing scanout LBA, repeated serial pixel/signature identity, and matching XA EOF/stream-end. Pre-roll with no proven source is ignored only before the first captured frame.
- The patch was structurally linted: 19 file sections, 80 hunks, no malformed hunk headers, no old/new count mismatches, and no new-side offset mismatches.
- New tests cover overlap rejection, repeated-serial image mutation, non-monotonic delivered-LBA, pre-roll handling, delivered-LBA index contents and opt-in memory-sidecar activation.
- Current-head CI is pending: Linux `51836068739`; Windows Media Foundation compile/link `51836068888`. Earlier green CI `51805876053` / `51805875971` covers the prior provenance code, not this recorder revision.

Still open: successful CI on this exact code, full Windows EsVb product relink, index capture/replay against the three actual streams, real MP4/AAC playback and content-level A/V sync, and pause/skip/stop/save/rewind lifecycle. No real-disc capture or in-game playback success is claimed.


## 2026-12-25 — Capture abort on restored execution epoch

A final lifecycle edge was found after the recorder's first CI-green checkpoint. XA EOF can be observed before the first proven scanout, leaving a pending EOF while the capture state is still idle. If a savestate/rollback then restores the same CD stream generation, generation comparison alone is not enough to distinguish the old EOF from the restored execution timeline.

The pinned-runtime patch now calls `gpu_fmv_hd_capture_abort()` immediately after `s_fmv_timeline_epoch` increments in both `psx_frontend_on_savestate_loaded()` and `psx_frontend_on_rb_snap_loaded()`. This clears any in-progress frames and pending EOF without changing guest state or normal rendering. The patch-applicator regression asserts that both callbacks contain the abort. The full diff was re-linted after adding the two hunks: 19 file sections, 82 hunks, all declared counts and new-side offsets consistent.

The immediately preceding recorder checkpoint `2a3ef2bd289f40dd04a6331236b8110dde5077af` passed Linux run [51836068739](https://github.com/metastigma-translations/EsVb/actions/runs/51836068739) (patch application, production-linked regression build/CTest, standalone runtime link) and Windows run [51836068888](https://github.com/metastigma-translations/EsVb/actions/runs/51836068888) (external patch application and Media Foundation provider compile/link). Those runs predate this epoch-abort refinement.

Current code checkpoint: `c74eeed077d6ad5c1121efd438ff329f9820ce84`. Windows [51836544391](https://github.com/metastigma-translations/EsVb/actions/runs/51836544391): **PASS** — exact patch application and Media Foundation provider compile/link. Linux [51836544353](https://github.com/metastigma-translations/EsVb/actions/runs/51836544353): **PASS** — patch-applicator tests, exact patch application, complete runtime configure, production-linked regression build/CTest, and standalone `psx-runtime` link. These runs validate the pinned runtime patch and provider build; they do not replace the remaining full EsVb product/gameplay and real-stream capture checks.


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


## Confirmed finding — 2026-12-25: FMV CD DMA patch applies on both platforms

Checkpoint `a70b4d8ae9419bbd5890be0c8991cbda79a5e8a7` (`feature/external-fmv-mp4`, PR #6 draft). Actions Linux run `51844673622` passed the patch-applicator test set (20/20) and the CMake runtime-patch application step. Windows run `51844673610` also passed the external-FMV patch-application step. Both used the pinned PSXRecomp revision `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.

The CD DMA wrapper diff is again a standalone, context-rich hunk matching the earlier successful layout. The generation-pending helper is inserted separately before `cdrom_dma_sector_word_count()`. All 20 hunks in the `cdrom.c` patch pass the local structural audit (old/new counts, context, sequential source matching, and new-side offsets). Applicator tests now also reject zero-context hunks, count mismatches, and bare blank lines before hunk headers.

This finding proves patch application only. At the time of this checkpoint, Linux configure/build/CTest/link and Windows UCRT64 / Media Foundation compile-link had not completed. Three real FMV streams and automatic index finalization remain outstanding. Keep PR #6 draft; do not merge or alter `main` or the accepted `64_POOLFIX` baseline.
