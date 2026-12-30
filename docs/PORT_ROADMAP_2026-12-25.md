# Native port roadmap — 2026-12-25

## Goal and current state

The native Windows x64 port has already been launched successfully by the user. Primary boot/launch is **complete**, not an outstanding task. The work below concerns reverse-engineering coverage, fidelity, replacement-media playback, and product-quality improvements.

The previous FMV-only focus has not produced a working external movie in EsVb and must no longer block the rest of the port. The immediate priority is a real, game-integrated **16:9 widescreen mode**: the HD texture replacement path already works in the user's setup, but its benefit is limited while the game remains 4:3. Next come wide-format HD resource validation and external high-poly model replacement. External MP4 playback remains required, but is resumed as a bounded one-movie vertical slice rather than an open-ended investigation that monopolizes development.

A separate comparison build is reported by the user to play at least one externally replaced movie. Its regional executable/media mapping is not interchangeable with this source build. Keep those observations separate: this archive has three complete candidate A/V extents, whose game-facing event IDs still need proof.

Original game inputs and generated proprietary assets remain outside Git. Public documentation must continue using neutral technical names and must not identify the original commercial title, publisher, disc serial, or original media basename.

## Priority order

### P0 — Native 16:9 widescreen for EsVb (active priority)

**Why this is first**

The user's HD texture replacements already work in the current setup, but the game still presents a 4:3 playfield. Texture replacement alone does not provide the wide composition the user expects. Stop spending the whole development cycle on FMV until this priority has a playable result.

**Confirmed framework capabilities**

- The pinned PSXRecomp revision already contains a native-wide compositor, separate wide render surfaces, GTE/display-aspect control, and 16:9 presentation paths in the OpenGL and Vulkan renderers.
- The framework exposes the title/mod-owned aspect controls, including `psx_mod_set_fixed_display_aspect(16, 9)`.
- Native-wide is not simply stretching a 320-pixel image. It renders and presents a wider game view while preserving a canonical 4:3 path.
- FMV, BIOS and classified full-2D/menu frames have separate 4:3 presentation policy.
- 21:9 is not a target for this phase. Establish 16:9 first.

**Current EsVb gap**

- `game.toml` currently selects `aspect_ratio = "4:3"`.
- EsVb has no title-owned widescreen feature/package and no completed title-specific culling, backdrop-generation, HUD or scene qualification.
- Merely changing the aspect value or calling the aspect API is not acceptance: game-side object culls and 2D background generators may still limit the visible world.

**Implementation sequence**

1. Audit the exact pinned framework APIs and renderer support in the EsVb submodule revision. Do not update the framework pin as a shortcut.
2. Trace EsVb's 3D scene, map/backdrop and actor rendering paths. Identify the game's real screen-X culls, object participation tests, background/parallax generation limits, sprite-tag/anchor functions, and HUD/menu packet paths. Record every address with instruction-word guards and overlay identity; do not copy addresses from Tomba or other games.
3. Add a title-owned Widescreen feature in the existing Mods system. The first selectable modes are **Original 4:3** and **Widescreen 16:9**. Keep the 4:3 path the default and preserve it as the faithful reference.
4. Opt EsVb into native-wide 16:9 and widen only proven game-specific culling/generation bounds. Keep character models, sprites, portraits, HUD and text at correct proportions; correct the title's backdrop/parallax coverage rather than stretching a finite 4:3 background.
5. Validate both OpenGL and Vulkan wide presentation, including window resize, scene transitions, map screens, battle scenes, dialogue, title/menu, and savestate load. Keep internal resolution and PGXP independently configurable.
6. Compare side-by-side against 4:3 and the original game. Log unresolved edge voids, pop-in and clipping rather than hiding them by stretching or indiscriminately disabling culling.

**Acceptance gates**

- A real EsVb gameplay scene renders a genuinely wider field of view at 16:9.
- Characters, ATACs, portraits, text and HUD are not horizontally distorted.
- Background/parallax layers cover the revealed area without persistent empty edges or missing objects.
- Map, battle, dialogue, menus and scene transitions remain usable.
- Original 4:3 remains correct and selectable.
- OpenGL and Vulkan each pass the title-level visual check; any backend limitation is stated explicitly.

### P1 — HD texture packs in the widescreen game

**Current state**

- The pinned framework already ships the `psx.enhancement.hd-textures` package and runtime texture replacement/dump implementation.
- The user reports that texture replacements already work in EsVb. Do not rebuild a second texture-pack system or treat this as an unimplemented feature.
- Texture replacement and native-wide are separate mechanisms. The existing texture pack must be checked against the new 16:9 scenes and rendering paths.

**Implementation sequence**

1. Preserve the current working texture-pack setup and capture the exact working backend/settings as a regression baseline.
2. Validate existing replacements after P0: character textures, portraits, maps, ATAC/UI elements and effects must continue matching when wide rendering is enabled.
3. Use the existing dump workflow to identify missing texture identities only where needed. Keep replacement filenames/keys stable and assets outside generated build output.
4. Package a title-specific texture pack under the existing writable texture-pack location; do not add user artwork to `mods/bundled` or commit proprietary/source artwork.
5. Check backend support against the pinned source: the pinned upstream guide documents replacement display as OpenGL-only and Vulkan dumping without displaying replacements. The user's working result takes precedence for the tested build, but record the actual renderer used and resolve any discrepancy before claiming Vulkan HD replacement support.

**Acceptance gates**

- Existing working replacements still display after switching between 4:3 and 16:9.
- No texture matching regressions in maps, battles, dialogue or menus.
- Original artwork remains the fallback when a replacement is absent or invalid.
- Texture replacement does not modify native VRAM/save compatibility or require changing the original disc.

### P2 — External high-poly model replacement

**Goal**

Add genuinely higher-detail external 3D models. Internal Resolution and PGXP are not model replacement: they improve rendering precision/resolution but do not add vertices, topology, detail or new model silhouettes.

**Confirmed framework building blocks / limits**

- The framework provides trusted opt-in native function replacements and host-generated GPU draw packets.
- These are potential integration primitives, not a finished general-purpose PS1 model loader.
- No EsVb-specific external mesh/rig/animation replacement pipeline is currently established.

**Implementation sequence**

1. Reverse the original model/actor path for one representative character or ATAC: model data load, vertex/index source, bone/skeleton hierarchy, animation pose, transform, lighting/material setup, texture/CLUT, transparency, depth and draw submission.
2. Choose one visible, repeatable model as the proof of concept. Do not begin with a global replacement of every actor.
3. Define an external model asset format/manifest with explicit game/model identity, mesh/material/texture references, skeleton mapping, scale/origin and compatibility/version checks.
4. Build an in-process asset loader and GPU submission path that can render replacement geometry through the existing renderer backends. Preserve original simulation, collision, targeting, hitboxes, actor state and animation timing.
5. Map the original skeleton/animation to replacement geometry, or provide an explicit replacement rig/animation mapping. A static mesh that does not follow the original pose is not an acceptable replacement.
6. Test the prototype in multiple poses, camera distances, lighting conditions, transparency cases, save/load and both 4:3/16:9. Keep an option to fall back to the original model.
7. Only after one model is accepted, expand to the remaining actors and ATACs.

**Acceptance gates**

- At least one real in-game character/ATAC uses external higher-detail geometry.
- Animation, pose, scale, facing, lighting, sorting and scene transitions remain correct.
- Gameplay collision, targeting and battle logic remain native and unchanged.
- Missing/invalid model assets fall back safely to original geometry.
- The feature works in 4:3 and 16:9, with explicit backend coverage.

### P2b — HD character portraits with facial animation

**Goal**

Provide high-definition character portraits without reducing them to static one-image replacements. The feature must preserve the visible facial animation and expression changes associated with dialogue.

**Requirements**

- Preserve the original character/portrait/dialogue mapping.
- Provide an explicit **Original** / **HD** portrait-category switch. The original category remains available as a faithful fallback.
- HD portraits must support the animation actually used by the source data, including any confirmed expression, blink, and lip-related updates.
- Keep dialogue speaker selection, expression changes, animation timing, and scene transitions synchronized with the game's state.
- A static portrait per character is not an acceptable final result.
- Do not select a frame-strip, layered-part, skeletal, or other animation representation until the source record format and runtime update path are established.

**Implementation sequence**

1. Continue the bounded binary analysis recorded in [FACE_ANIMATION_PIPELINE_RESEARCH_2026-12-28.md](FACE_ANIMATION_PIPELINE_RESEARCH_2026-12-28.md): map executable string references to code, decode the small resource records, and identify the runtime update cadence.
2. Recover the mapping from original portrait IDs and dialogue speaker/expression commands to the enhanced portrait records.
3. Determine whether animation is represented as frame sequences, layers/parts, skeletal data, timed state records, or another structure. Base the decision on observed data and runtime code.
4. Define an external HD portrait manifest/package with stable character IDs, original-resource mapping, animation state data, timing, and safe fallback behavior.
5. Implement a single dialogue portrait as a vertical slice, including at least one real expression transition and the animation behavior confirmed by the source.
6. Add the Original/HD category switch and verify it across dialogue entry/exit, speaker changes, repeated lines, save/load, and scene transitions.
7. Expand to the remaining mapped characters only after the single-character vertical slice is stable.

**Acceptance gates**

- A real dialogue portrait displays HD artwork and animates; it is not a static replacement.
- Expression, blink/lip updates (where present in the source), speaker changes, and timing stay synchronized with dialogue.
- The Original/HD category switch reliably selects the corresponding portrait path.
- Missing or invalid HD data falls back to the original portrait without affecting dialogue progression.
- Character/dialogue mapping remains correct through scene transitions and save/load.

**Current evidence checkpoint (2026-12-29)**

- The complete 50-pack survey confirms a shared six-slot container: 8 LE16 offsets, a 64-byte palette candidate, six payload blocks, and the common block prefix `05 80 07 00`.
- Exact block-reuse patterns are now known across all 50 packs. 35 packs have six distinct payloads; other packs repeat two to five payload identities.
- `Face29.pack` is byte-identical to `Game/Content/Effects/Pack410.lz`, an isolated cross-directory duplicate; the other 63 resources in the inspected `Effects/Pack357.lz`–`Pack420.lz` range have different top-level structures.
- A global block comparison found no exact payload-block reuse between different unique Face pack files; all cross-file equality is explained by the Face23/Face25/Face32 exact duplicate group.
- The 32-word region is still only a palette/CLUT candidate; the six payloads are not yet proven to be animation frames or blink/lip states.
- PE XREF automation is prepared but not yet run: the private repo's automatic workflow runs failed before hosted-runner allocation, so no decoded code references or function ownership are claimed.
- The active P0 16:9 priority is unchanged; this remains a separate P2b research track. See [FACE_ANIMATION_PIPELINE_RESEARCH_2026-12-28.md](FACE_ANIMATION_PIPELINE_RESEARCH_2026-12-28.md).

- The slot-0 sample has high Shannon entropy (7.624223 bits/byte); across all 300 payloads the range is 7.35974–7.69756. Generic compression decoders reject it.
- Direct FM2 mixed RLE/LZS token interpretation fails at an invalid `0x299F` back-reference after only 68 output bytes; the sample prefix also differs from the documented FM2 `PB 00 00` signature. No frame or image decode has been accepted.
- The next decisive step remains obtaining decoded code references to the resource loader; Actions attempts on the private repository have not obtained a hosted runner.

**P2b evidence update — 2026-12-29 (EXE decoder recovered)**

The earlier checkpoint above is historical and has been superseded by direct static analysis of the user-supplied executable. The analyzed PE32+ AMD64 EXE SHA-256 is `b00c052b5a68b5aae679e635230d7884d3ce7a947afdb32c2ecd0e3331b8e469`. The uploaded ZIP differs from the ZIP currently stored in the VBRBC repository; conclusions are tied to the analyzed EXE hash.

**Confirmed**
- The Face pack parser/decoder is at EXE RVA `0x0278DD70`.
- All 50 `FaceNN.pack` files contain six payload slots, and all 300 blocks decode successfully with the game’s custom bitstream.
- The block grammar is a six-bit literal (`0 + 5-bit palette index`) or a 13-bit back-reference (`1 + 8-bit ring source + 4-bit length code`, copy length = code + 3).
- The history is a zero-initialized 256-byte ring with destination index `(output_position + 0xEE) & 0xFF`; the bit reader consumes MSB-first bits from little-endian 32-bit words.
- Each block produces 1,920 indices for a 40×48 canvas. The 32 little-endian RGB555 words at `[0x10,0x50)` are the palette. The engine crops a 2-pixel edge to 36×44, expands to RGBA8888, and caches images using an FNV-1a key.
- Corpus validation: 300/300 blocks produced exactly 1,920 indices, each in the 0..31 palette range, without bitstream underflow. Face00's six images are recognizable facial pictures.
- A standard-library decoder and report are committed in VBRBC: `inputs/tools/face_pack_decode.py` and `inputs/reports/face_codec_and_exe_xref_2026-12-29.md`.

**Separate paths / still open**
- `cast/%02d.png` is a distinct numbered PNG image-loading path; it is not the Face pack decoder.
- `VB_PORTRAITS`, `VB_ANIME_FACES`, and `VB_FACE28_LOG` are runtime configuration flags.
- The six Face slots are confirmed as distinct decoded portrait variants, but their semantics are not yet proven to be chronological frames or specific blink/lip/expression states.
- The mapping from Face00–Face49 to original portrait/speaker IDs, and the runtime slot-selection/update link to `[Act28]` telemetry, remain open.
- No animated HD portrait implementation is accepted yet. P2b must stay open until one real dialogue sequence is mapped and a correctly synchronized visible expression/animation transition is demonstrated.

**Next P2b action:** trace the slot-selection state from dialogue/action processing into the Face cache, correlate one character's six slots with `[Act28]` events, then implement a single-character vertical slice. Do not select an animation representation or assign slot names before that mapping is confirmed.

**P2b follow-up — Act28/PNG feature link (2026-12-29)**

A second XREF pass found that `VB_ANIME_FACES` is read at RVA `0x027D045C` and stored in global byte `0x1694A57BB`. The same byte gates both the Act28 glyph/action handler (`0x1426C83CC`, `0x1426C84B4`) and the numbered cast-PNG loader (`0x14278F2C4`). This confirms that the per-glyph/action processing path and `cast/%02d.png` overrides are controlled by the same anime-face feature flag.

The `VB_FACE28_LOG` variable controls a diagnostic branch in handler RVA `0x026C43D0). Its format exposes `f`, `lane`, `key`, `n`, `glyph`, `new`, `choice`, `blink`, and `lip`. The handler has one identified direct caller at VA `0x1425A85A6`.

**Revised next action:** trace how the Act28 handler's `glyph/new/choice/blink/lip` values produce a selected numbered cast image, then correlate that selection with the six decoded Face-pack slots. This is now a narrower target than a generic scan of all UI or portrait code. The exact slot mapping remains open; the shared feature flag is not proof that the Face pack slots and cast PNG indices are interchangeable.

**Confirmed Face → cast override call (2026-12-29):** the Face-pack loader at VA `0x14278E989` directly calls the `cast/%02d.png` helper at VA `0x14278F210`, after creating the base decoded-frame DIB. It passes a metadata/key value carried in its sixth argument (loaded by the caller from `[rdi + 4*r12 + 0x6B0]`); this is separate from the decoder's six-slot loop counter. The helper checks `VB_ANIME_FACES` and returns a status that selects an optional override-image path or fallback. Thus `cast/%02d.png` is integrated into the Face-pack loading route, although the computed PNG number is not yet proven to equal a Face pack index or one of slots 0–5.

**Revised next action:** trace the caller's per-entry metadata key into the cast helper's numbered PNG lookup, then connect that key to the Act28 `glyph/choice/blink/lip` event record. Do not equate any current indices until the mapping is demonstrated.


A further static pass recovered the Act28 event fields. The handler at RVA `0x026C43D0` selects a value from an 11-entry `blink` lookup table at VA `0x142F608B0` (values `1,4,8,10,10,9,7,5,3,2,1`), computes a separate `lip` value, and packs them into bits 0–7 and 8–15 of an event dword at VA `0x1426C8A31`; another interpolated component occupies bits 16–23 and bit 24 is set. The same values are passed to the `[Act28]` diagnostic.

This confirms separate blink/lip state fields and a compact per-item update record. It does **not** establish the units or timing semantics of the 11-value lookup, nor a mapping to the six Face pack slots. The next step remains tracing how the Act28 event values reach a selected image/slot.



### P3 — External MP4 cutscenes (bounded vertical slice; no longer blocks P0–P2)

**Current diagnosis**

- The previous FMV-only workstream did not produce a working external movie in EsVb. Do not describe the task as implemented or nearly complete.
- The existing `gpu_fmv_hd` / `FMVHD003` path is a **frame-image replacement** mechanism: it loads numbered JPEG/PNG frames and matches them against native MDEC scanout using signatures, guest timeline and CD LBA. It does **not** by itself decode MP4/H.264 or provide a separate external AAC soundtrack.
- Its guest-cycle/LBA identity and frame-presenter integration are useful foundations, but they are not the requested external MP4 player.
- A separate comparison build is reported to play at least one external movie, but that report does not prove that its event IDs, sector mapping, sequence count or assets match this build. Do not transfer those identifiers without direct evidence.
- The EsVb source archive contains three complete candidate MDEC/XA A/V extents (1,380 / 1,380 / 584 frames at 304×208). They are not yet proven to be the game's three movie event IDs.

**Implementation sequence — one working movie first**

1. Stop broad reverse-engineering that does not unlock a first end-to-end movie. Identify only the real game-facing start/wait/skip/stop path and exact CD stream identity needed for one candidate sequence.
2. Build one minimal in-process MP4/H.264 + AAC playback slice inside the EsVb window. Do not launch an external media player. Use the existing guest LBA/cycle timeline as a synchronization reference where it is valid.
3. Decode video on a worker and publish bounded frames to the existing presentation path. Route AAC through the runtime audio mix path, with playback cursor/state that remains deterministic across pause and savestate/rewind.
4. Suppress original XA movie audio only for the exact matched movie stream while replacement audio is active. Never mute unrelated XA, SPU voices, BGM or SFX.
5. Preserve the original game's start, wait-for-completion, skip, stop and transition semantics. Missing/bad replacement media must fall back safely to original playback.
6. Make one complete candidate movie work first, including audio synchronization and skip/return. Then add the other confirmed EsVb movies one by one using explicit event/LBA mappings.
7. Keep user-supplied restored MP4 files external to Git. The user handles conversion/restoration; no converter/editor is part of this task.

**Acceptance gates**

- One real EsVb movie event starts and plays a user-supplied MP4 through the port's own window.
- Video and replacement audio remain synchronized for the full clip.
- Skip, completion, stop, scene transition, pause and savestate/load do not hang or corrupt the guest.
- Only the matched movie's original XA audio is suppressed.
- The other original playback path remains safe as fallback.
- After the first vertical slice works, expand to the remaining EsVb movie events. Do not keep the entire port roadmap blocked by incomplete mapping of every movie.

### P4 — BIOS / IRQ / VBlank completion

- Trace the top-level BIOS interrupt path that invokes the callback table, including the VBlank slot at 0x80061E20.
- Close the 0x80042918 callback fan-out and Queue A path end-to-end.
- Verify timer/frame cadence and asynchronous CD/SPU completion effects in runtime.

### P5 — Dynamic overlays, audio replacement and port quality

- Instrument native dispatcher hits, interpreter fallback, unresolved indirect targets and selected overlay variant.
- Exercise transitions among all four EPICA overlay images sharing guest base 0x8006BDB8.
- Verify code-cache invalidation after boot RAM reset and savestate restore.
- Finish mapping XA/VAB selectors and runtime events to game-facing audio identities; record loop, start/stop/pause, gain, pan, channel, concurrency and overlap semantics.
- Use external OGG (record Vorbis vs Opus) or AAC assets. Keep multi-stem playback where simultaneous BGM/voice/SFX are required.
- Do not implement XA-ADPCM or VAB decoding unless a separate requirement is established.
- Verify controller hotplug and common Windows gamepad profiles beyond the current device-specific configuration.
- Fix the one-player debug JSON out-of-bounds access (g_players[1] while PSX_MAX_PLAYERS=1).
- Keep dialogue Auto/Skip, Undo, Quicksave/Quickload, mouse usability and release/update/repair work behind the core visual deliverables above.

## Working rules

- Continue the project's required loop: analyze → document the first confirmed finding → commit → verify main → continue.
- Keep **Confirmed**, **Inferred**, and **Open** evidence separate.
- Never commit original EXE, EPICA, XA, generated game C, restored media, or user-supplied MP4s.
- Keep experiments isolated from the accepted Resource0 64_POOLFIX translation baseline.
- The user has already launched the port; do not ask for a first boot test again.

## Active next action — P0 widescreen, not FMV

Resume with EsVb's pinned native-wide 16:9 integration. First inspect the exact pinned PSXRecomp widescreen config/API and renderer gates, then use the existing EsVb executable analysis/generated-C and overlay evidence to locate the first proven world-view cull or backdrop-generation path. Record guarded addresses and overlay identity before patching. Build a title-owned 4:3 / 16:9 feature and qualify one real gameplay scene, then extend to maps, battles, HUD and transitions. Do not change the accepted translation baseline or copy another game's widescreen addresses.

After P0 is visibly functional, validate the already-working HD texture replacements in 16:9. Then begin the one-model external high-poly proof of concept. Resume FMV as P3 with a single complete external MP4 movie vertical slice; the current FMVHD003 image-sequence matcher is not itself an MP4 player. A first working film is the gate before mapping every remaining movie.


**P2b metadata lookup resolved (2026-12-29):** the cast helper scans a 232-entry unique DWORD key table at VA `0x142F5D040`. A matched key's ordinal (0–231) is divided by 10 to produce shared image number 0–23. A missing key falls back through ordinal 236, which also yields image 23. The same number is used to request both `ink/%02d.png` and `cast/%02d.png`; the ink path builder receives the `VB43_INK` configuration key. This mapping is separate from FaceNN pack index and the six-slot counter. Current VBRBC assets include `ink/00.png`–`ink/11.png`, but no tracked cast PNGs.

**Next implementation-relevant research:** determine what the 232 metadata keys correspond to in the caller's source table, inspect the available 12 ink PNGs against the image loader's expected dimensions/layer format, and trace the generated image-number pair into the Act28 update/render path. The ten keys per image number are grouping only, not evidence of ten animation frames.


**P2b key derivation resolved (2026-12-29):** the 232-entry table at VA `0x142F5D040` contains 32-bit image fingerprints. EXE helper VA `0x1426F90D0` calculates a 36×44 visible-region FNV-1a hash (seed `0x811C9DC5`, multiplier `0x01000193`, each RGB555 word masked with `0x7FFF`). This is the same fingerprint construction used by the Face renderer/cache.

The state-preparation function at VA `0x1426BA320` writes a primary fingerprint to per-item field `+0x6A0`; it conditionally calculates an alternate mode-1 fingerprint into `+0x6B0` when descriptor byte `[r8+0x08]` is greater than `[r8+0x10]`, otherwise copies the primary key. Face wrapper VA `0x1427808D0` tries `+0x6B0` first and retries `+0x6A0` if the Face load/override path fails. The alternate flag's exact semantic name remains unknown.

This means the cast/ink mapping is keyed by original image content, not opaque sequential metadata. The 232 hashes are divided into 24 numbered asset groups via floor(ordinal/10).

**Full corpus comparison completed — 2026-12-29:** 286 of the 300 FaceNN slot occurrences matched an embedded key. The 14 unmatched occurrences are only five distinct fingerprints:
- Face47 slots 1 and 5: EB39D16C.
- Face48 slots 0, 2, 3, 4: 780CB83D; slots 1 and 5: 9CC05FBD.
- Face49 slots 0, 2, 3, 4: 64742C08; slots 1 and 5: 3FF1429A.

All slots in Face00–Face46 match. Face47 has four matches; Face48 and Face49 have none. **Only `3FF1429A` is explicitly accepted as an unmatched-key exception**: the helper assigns ordinal 236, which maps to asset number 23. The other four unmatched fingerprints (`EB39D16C`, `780CB83D`, `9CC05FBD`, `64742C08`) return false from the helper when passed as the key. The wrapper then retries the alternate/primary fingerprint field (`+0x6A0` / `+0x6B0`); the result for those records depends on their descriptor-specific second key, which has not yet been exhaustively computed. This comparison checks the base slot fingerprints against table membership; it does not prove that every one of the 232 table entries occurs in the Face corpus.

**Narrowed next action:** determine the meaning of the final three packs and the five unlisted fingerprints, inspect the cast/ink fallback asset 23 and available ink assets, and trace the Act28 condition that selects the alternate fingerprint. Then map the six slots' actual expression/animation semantics before implementing an HD replacement.


**P2b fingerprint mode clarified (2026-12-29):** helper VA 0x1426F90D0 samples a PSX-style 8bpp texture from the EXE's 1 MiB VRAM mirror at VA 0x1446B4230 (initialized/cleared at VA 0x140029B30; accessor 0x14002A9E0). It takes U/V and CLUT data from the descriptor at +0x08, and texture-page fields from +0x10; it reads 8-bit texel indices from 16-bit VRAM words, resolves them through the CLUT to RGB555, and hashes the visible 36×44 crop. Mode 0 samples from the minimum of the two U coordinates; mode 1 adds exactly one texel to that starting U. The caller chooses mode 1 only when descriptor byte [+0x08] exceeds byte [+0x10], otherwise +0x6B0 duplicates +0x6A0. This is a one-texel coordinate/sample offset in the same texture, **not evidence of an adjacent animation plane or a second chronological frame**.

The exact semantic names of the descriptor fields and the reason for selecting U+1 remain open. P2b should now trace the producer of this descriptor and correlate U ordering with the associated action/Face state before assigning any animation semantics.

**P2b override-path order clarified (2026-12-29):** the Face helper requests the indexed ink/%02d.png resource first through resolver VA 0x1427959E0, stores it in the per-group cache, then tests the cached object's qword at +0x08 (VA 0x14278F607). A nonzero field skips the cast/%02d.png load; a zero field triggers cast/%02d.png as fallback. This is evidence for an ink-first/cast-fallback path, not two proven composited layers. The exact meaning of cached-object +0x08 and the VB43_INK configuration key remain open. The resolver also loops over ink IDs 00–11, but that does not cap the common hash-derived asset namespace, which is 00–23.


**P2b U+1 alternate-key test (2026-12-29):** the helper's mode-1 coordinate adjustment was applied to the five distinct base fingerprints missing from the 232-entry table. The resulting keys are:
- Face47 slots 1/5: base EB39D16C → U+1 DE59402A.
- Face48 slots 0/2/3/4: base 780CB83D → U+1 3FF7EDD3.
- Face48 slots 1/5: base 9CC05FBD → U+1 FDFFA0A2.
- Face49 slots 0/2/3/4: base 64742C08 → U+1 5FD502E7.
- Face49 slots 1/5: base 3FF1429A → U+1 2983CC30.

None of the five U+1 keys matches the 232-entry table or the special no-match key 3FF1429A. Therefore mode 1 does not recover the four other missing base images, and does not create an alternate route for the special Face49 key. The only established number-23 exception remains the base fingerprint 3FF1429A. The actual field selected per Face record still depends on the descriptor comparison (byte +0x08 greater than byte +0x10); no runtime capture for every Face slot is available.

**Next P2b blocker:** identify the descriptor producer and its U ordering for Face47–Face49, then inspect the special asset-23 path and correlate those records with Act28 state. Do not equate U+1 with blink/lip or a second animation frame.


**P2b special cast-hash aliases (2026-12-29):** the cast helper has eight explicit fingerprint aliases before the 232-entry table scan. `EAAC5137` and `7E5DAF0A` remap to table word `B5C1AFAA` (ordinal 203 → asset group 20) with stored tag 1. `04E761AC` and `B944E9C2` remap to `91F1913F` (ordinal 210 → group 21) with stored tag 0. `A605B56B` and `16587F3B` remap to the same entry 210/group 21 with stored tag 3. `2509567E` and `6D5761E0` remap to entry 210/group 21 with stored tag 2. These are explicit remaps; tag 0–3 is stored independently of the asset group. The later branch at VA `0x14278F6EC` tests only its sign (`-1` ordinary path vs. nonnegative alias tag); it does not branch separately on 0/1/2/3 here. Do not call these tag values frame/pose/crop modes.


**P2b VB_BASTION_FACE is a real portrait selector (2026-12-29):** the file parser accepts exactly 12 bytes `Bastion/1 N\n`, N=0..6, polls every 180 ms, and retains the parsed value in the Act28 handler. This value is not only diagnostic: it is written to global `0x1695451F8` (VA `0x1426C8F22`). The cast helper at VA `0x14278F210` recognizes sentinel key `0xF2C60660` and substitutes the DWORD at `0x142F5D040 + 4*N` using that global.

The first seven table entries have exact FNV-1a matches to decoded source images: N0–5 = Face00 slots 0–5; N6 = Face01 slot 0. All seven keys resolve to asset group `00` via ordinal/10, while the original ordinal is retained for per-key metadata and source-region setup through the 28-byte table at VA `0x142F90DB0`. The Face wrapper also includes the current Bastion state in its cache identity. This supersedes the earlier "diagnostic-only" interpretation.

**Confirmed:** file-driven Bastion values select one of seven image-content keys and affect the cast/ink asset resolution path. **Still open:** semantic names for the seven states, the exact source rectangles/atlas layout, and whether these states correspond to a timed animation or manual expression selection.

**Revised next P2b blocker:** reverse the per-key region metadata and crop math for ordinals 0–6 (plus one non-Bastion table group) so the ink/00.png and cast/00.png lookup can be tied to the exact rendered source region. Then connect those selected images to the Act28 glyph/blink/lip update cadence. Do not equate Bastion state N with a named expression or Face slot without further evidence.


**P2b path configuration clarified (2026-12-29):** `VB43_INK` is not a boolean. Path builder VA `0x14273FDC0` creates `ink/%02d.png`, queries the runtime configuration accessor with UTF-16 key `VB43_INK` (VA `0x142F60C06`), and, when the returned string is nonempty, inserts that string at position 0 via helper VA `0x142861F10`. Therefore it supplies a text prefix to the ink resource path. The exact source/provider of that setting remains unknown. `cast/%02d.png` is a separate literal fallback template and is not shown to consume the same prefix.


**P2b ink fallback condition resolved (2026-12-29):** the 0x30-byte bitmap wrapper returned by resolver VA `0x1427959E0` stores its DIB pixel pointer at `+0x00`, HDC at `+0x08`, HBITMAP at `+0x10`, width/height at `+0x18/+0x1C`. `+0x08` is the HDC returned by `CreateCompatibleDC(NULL)`; `+0x10` is the HBITMAP from `CreateDIBSection`. The Face helper tests the ink wrapper's HDC: if non-null it skips `cast/%02d.png`; if null it tries cast fallback. Thus the branch tests successful creation of an ink memory DC, not an unexplained flag. The resolver converts source RGB to a 32-bit DIB and forces alpha to `0xFF`; that still does not prove a simultaneous layer/compositing role.


**P2b VB43_INK callback status (2026-12-29):** the indirect callback slot at VA `0x1432CF450` points in the uploaded EXE to stub `0x142842380` (`xor eax,eax; ret`), which always returns null. A full-disassembly scan found 21 indirect calls through the slot and no in-image store replacing it. The path-prefix insertion code exists but is inactive by default in this binary; an external runtime hook/patch would be required to supply a nonempty prefix. There is no evidence that the EXE reads `VB43_INK` directly from an environment variable or normal config file.


**P2b per-key region metadata recovered (2026-12-29):** after the cast helper derives the shared resource group `floor(ordinal/10)`, it retains the original 232-table ordinal and indexes a separate 28-byte record at VA `0x142F90DB0 + 28*ordinal`. The record includes five floats, a DWORD mode field at `+0x14` (values 0–5 across the table), and a final float at `+0x18`. The mode field gates a renderer branch; semantic names remain unknown. The ordinal is also used to derive source-region coordinates: `column = ordinal % 5`, `row = floor((ordinal % 20)/5)`; source X uses a `resource_width/10` stride and Y bounds use quarter-height row boundaries.

For Bastion N0–6, group is 00, with derived (column,row) values (0,0), (1,0), (2,0), (3,0), (4,0), (0,1), (1,1); the +0x14 mode values are 1,3,2,3,4,2,1. This proves that the image group lookup does not erase the selected portrait identity: the ordinal carries per-key transform/region metadata into rendering. It does **not** yet prove that the resulting positions correspond to named expressions or a chronological animation strip.

**Next P2b action:** establish the exact source rectangle and role of the 28-byte record by following the image-to-output buffer routine and checking the expected asset dimensions. Then compare one Bastion value change across the generated source region and the Act28 choice/blink/lip event data. Keep the existing Original/HD requirement; do not implement a static replacement as completion.


**P2b ink resolver/corpus follow-up (2026-12-29):** all 12 tracked `Game/assets/ink/00.png`–`11.png` files are 1920×1844, 8-bit RGB, non-interlaced, with no alpha channel. This is a shared canvas/encoding observation only; visual role remains unconfirmed. The resolver at VA `0x1427959E0` compares against `ink/00..11.png` through a dedicated pre-indexed fast path. If none matches, it proceeds to its generic full-path cache/loader path; that branch is not a hard cap on groups 12–23. The generic path routine at VA `0x1426FA730` normalizes the caller path and builds a module-relative path via `GetModuleFileNameW` (IAT `0x1431A9F90`) before general resource handling. Higher IDs can therefore continue through the generic route, subject to file availability.


**P2b shared path-hook clarification (2026-12-29):** the generic path normalizer at VA `0x1426FA730` also queries the same null callback slot (`0x1432CF450`) using key `VB43_ART` (string VA `0x142F5CC7C`) and has a conditional rewrite branch for paths containing the `next43art` component. `VB43_INK` is queried by the ink path builder. Both keys use the same callback, whose uploaded-EXE target is the null stub `0x142842380`; neither prefix hook is active in the unmodified binary. The actual provider or external hook is still unidentified.


**P2b source rectangle geometry recovered (2026-12-29):** the 28-byte per-key metadata lookup at `0x142F90DB0` is followed by explicit source-region arithmetic. For ordinal `n`, `column=n%5`, `row=floor((n%20)/5)`. For image width W and height H, the base source rectangle is X=`column*floor(W/10)`, Y=`ceil(row*H/4)`, width=`floor(W/10)`, height=`ceil((row+1)*H/4)-ceil(row*H/4)` (implemented as `(value+3)>>2` for nonnegative dimensions). On the verified 1920×1844 ink canvas this is 192×461 px; X positions 0/192/384/576/768 and Y positions 0/461/922/1383. The downstream function copies/repackages these pixels and uses additional record transforms; this is the input selection region, not yet a proof of final screen output or semantic atlas cells.

**Bastion/helper control-flow detail:** sentinel `0xF2C60660` is replaced from global `0x1695451F8` before the cast helper checks `VB_ANIME_FACES` at `0x14278F2C4`. The normal 232-key lookup occurs in either branch; the flag-on branch additionally processes eight hard-coded key aliases. This is separate from Bastion key selection.


**P2b cast-helper branch order (2026-12-29):** the special Bastion sentinel `0xF2C60660` is substituted from global `0x1695451F8` before the `VB_ANIME_FACES` branch at VA `0x14278F2C4`. With the flag off, the helper still performs the ordinary 232-key fingerprint lookup; with the flag on, it additionally processes eight explicit hard-coded key aliases. This is separate from Bastion selection.

**P2b output transform boundary:** the helper reads the ordinal-selected base region (192×461 px on the verified 1920×1844 ink canvas), but that is not copied straight to the final display. It uses repeated band/row copy operations and then consumes the per-key float fields and mode from the 28-byte record. The source rectangle formula is now confirmed; the final transform/output mapping and semantic labels for the record are still open.

## P2b downstream transform update — 2026-12-29

The PNG override resource object and the transform after source-region selection are now partly decoded:

- The 0x30-byte bitmap wrapper has `+0x00` DIB bits pointer, `+0x08` HDC (`CreateCompatibleDC` / `DeleteDC`), `+0x10` HBITMAP (`CreateDIBSection` / `DeleteObject`), and loaded width/height at `+0x18/+0x1C`. Thus ink-first/cast-fallback is specifically based on whether the ink image produced a memory DC.
- After selecting the ordinal crop, the code calls `GdiFlush` and uses CRT `memmove` to repack four source rows into four scratch bands at offsets `0`, `0x600`, `0xC00`, `0x1200`, advancing the destination base by `0x1800` every four source rows.
- The next pass (`0x14278FAEA`–`0x14279166B`) evaluates floating-point source coordinates from all five float fields at record `+0x00..+0x10` and the trailing float at `+0x18`, uses the mode at `+0x14` to select a transform branch, interpolates RGB values from neighboring source pixels, and forces output alpha to `0xFF`.
- The internal destination row pitch is `0x600` bytes (384 32-bit pixels). This is an intermediate work-surface pitch, not a confirmed final on-screen width.
- Mode counts are 0→33, 1→63, 2→41, 3→79, 4→9, 5→7. Modes 1 **and 5** both enter the dedicated branch (`mode|4 == 5`); mode 2 has a separate setup branch with coefficient 0.26; mode 4 selects coefficient 0.43; modes 0/1/3/5 start from the common 0.36 coefficient, with 1/5 then taking their additional branch. All 33 mode-0 records have all six float fields zero.

**Evidence boundary:** we now know this is a per-key spatial remap/resampling pipeline, not a direct crop-and-display. The fields' semantic names, complete output bounds, and the temporal/visual meaning of each mode are still unresolved. Do not equate any mode to a named expression, blink/lip state or Face slot.

**Next P2b action:** derive the formulas represented by the record's five floats and trailing float (first establish which values feed source X/Y and curvature/weight), recover the destination work-surface bounds and the four-band scratch layout, then correlate one known Bastion state change with Act28 choice/blink/lip values. Keep a single-character end-to-end trace as the implementation gate; do not mark P2b complete on the basis of static transform recovery alone.

**P2b source-row arithmetic correction (2026-12-29):** the instruction sequence at `0x14278F803` uses `0xCCCCCCCD >> 36` to compute `q20=floor(ordinal/20)`, then `rem20=ordinal-20*q20=ordinal%20`; `row=floor(rem20/5)` is calculated by `rem20*0x34 >> 8`. The column is `ordinal%5`, derived independently. Therefore the source-coordinate system is 5 columns × 4 row bands per 20-ordinal cycle, not 5×2. The shared asset number is still `floor(ordinal/10)`, so each 10-key image group occupies two adjacent row bands: even groups use rows 0–1, odd groups use rows 2–3. On 1920×1844 the four possible Y positions are 0, 461, 922 and 1383. The preceding `%10`/5×2 note was an arithmetic misread. Bastion indices 0–6 are unchanged.

**P2b 28-byte transform record algebra (2026-12-29):** the 232-entry table has layout `<5 floats, uint32 mode, float F5>`. F0/F1 are center/anchor coordinates in canonical 144×173 space; F2 gives horizontal half-extent `0.7*F2`; vertical half-extent is `F3+18+abs(F4)`. The renderer forms center±extent, scales X by source width/144 and Y by source height/173, then clips/truncates to the selected source region. F5 participates in the quadratic per-pixel term `base + F5*t²`. It is nonzero only for modes 1 and 5 (mode1: 59/63 nonzero, -3.66…3.94; mode5: 7/7 nonzero, -1.40…2.31); modes 0/2/3/4 have zero F5. All 33 mode-0 records have all six float values zero. The fields' visual semantics (eye/mouth etc.) remain unassigned. The mode-1/5 branch also reads bits 16–23 of a DWORD at `[rsp+0x668]`, divides the byte by 10, and uses it in clamped interpolation parameters (including `0.09*v+0.29` and `0.85*v+0.12`). Wrapper VA `0x1427808D0` reads that DWORD from the current entry's `+0x6C4` field and forwards it through the Face loader as the cast helper's sixth argument. This field is now identified as a snapshot of global renderer/config revision counter `0x1432CF18C`, not an animation selector or Act28 blink/lip value. The counter starts at 1 and advances on actual changes to `VB_HUD` (key VA `0x142F5664A`), `VB43_MIXES` (key VA `0x142EACF96`, parsed with `" %d@%u%n"`), and `VB43_CLASSIC` (key VA `0x142E95E19`, parsed via `atoi` when its associated enable state is active), as well as shared renderer/object-registry mutation. `VB_HUD` uses setter `0x1426A7AB0` and increments only when its boolean changes; the `VB43_MIXES` and `VB43_CLASSIC` paths invoke wrapper `0x1426D1400`, which atomically increments the counter and clears revision sentinels. Therefore the high byte consumed in mode 1/5 is a byte of the configuration/resource generation token, not animation time, a blink phase, or lip state.


## P2b second profile table and special ordinal dispatch — 2026-12-29

The previous 28-byte transform table is only one part of the Cast pipeline. A second table at VA `0x142F927A0` contains 232 records of 40 bytes (`<10f>`), i.e. two optional five-float profiles per fingerprint ordinal.

Each profile is independently active when its third float is nonzero:
- A = `G0..G4`, activation `G2 != 0`.
- B = `G5..G9`, activation `G7 != 0`.

For either active tuple `(P0..P4)`, the code forms center `(P0,P1)` and half-extent `(0.78*P2, P3+4+abs(P4))`, then scales/clips the bounds against the selected image region and sends them into the next per-pixel mapping pass. This is separate from the 28-byte record's `0.7*F2` and `F3+18+abs(F4)` formula.

Out of 232 records, profile A is enabled for 143, B for 148, both for 140, only A for 3, only B for 8, and neither for 81. These counts span every 28-byte mode, including mode 0, so the mode field alone does not describe the complete portrait transform. Do not assign named facial-part semantics to the two profiles yet.

**Geometric clue (hypothesis, not a decoded label):** among the 140 ordinals where both profiles are active, profile A has median canonical center `(40.78,69.31)` and profile B `(91.41,67.62)`. Their median horizontal separation is `47.81` and vertical offset `-1.69` in 144×173 coordinates. This resembles a bilateral pair of same-height facial-feature regions, plausibly left/right eye or eyelid zones. The disassembly does not name these features and no final bitmap overlay has confirmed the interpretation; treat this as a testable hypothesis only.

### Ordinal-specific setup dispatch

At VA `0x142790F60`, two switch tables provide extra per-image setup:
- `0x142F534B0`: ordinal range 42–90, with 9 real special targets.
- `0x142F53574`: ordinal range 164–205, with 6 real special targets.
- All other switch slots use common continuation VA `0x142791674`; this is not a failure/invalid-image branch.
- The 15 special ordinals are all mode-0 entries in the 28-byte table. Their code branches load hard-coded .rdata constants and rejoin common processing.

Exact Face-frame mapping:
- 42 / BDDEB497 → Face07 slot 0
- 44 / 9B2C2EBA → Face07 slot 2
- 54 / 86BBC2B2 → Face09 slot 0
- 56 / 4CCD3FBA → Face09 slot 2
- 66 / 9CF504E1 → Face11 slot 0
- 68 / 6797A2D0 → Face11 slot 2
- 85 / AA333AB5 → Face14 slot 1
- 87 / C2543005 → Face14 slot 3
- 90 / 524EA385 → Face15 slots 0/3/4 (identical decoded image)
- 164 / D26A275A → Face29 slot 0
- 170 / AD7F46CF → Face30 slot 0
- 172 / 09F8865E → Face30 slot 2
- 194 / CA6A5E3D → Face35 slots 0/3/4 (identical decoded image)
- 197 / DCFB4850 → Face36 slots 0/2/3/4 (identical decoded image)
- 205 / 8FDB7CD1 → Face40 slots 0–5 (all six decode identically)

Three cases (44, 56, 172) have both 40-byte profiles disabled too; their custom setup therefore comes from the hard-coded handler branch. The other twelve special ordinals have at least one active 40-byte profile as well. This combination of table profiles and ordinal-specific constants must be retained in any replacement implementation.

### Reproducibility

VBRBC now has the standard-library tool `inputs/tools/face_transform_table_dump.py`. It exports the fingerprint keys, both per-key transform tables, and special switch-table targets as CSV/JSON. The built-in self-test passed. Running it against the uploaded EXE SHA-256 `b00c052b5a68b5aae679e635230d7884d3ce7a947afdb32c2ecd0e3331b8e469` generated 232 rows which matched the independent extraction field-for-field. The manual `portrait-forensics.yml` workflow now runs the self-test and exports both table reports.

**Next P2b action:** derive the remaining per-pixel mapping driven by each active G profile (including how the two passes write/read the intermediate raster), symbolically recover the 15 hard-coded presets, and compare the resulting regions against actual PNG output. Then trace one mapped portrait state through Act28 update timing. P2b remains open until an end-to-end animated portrait transition is demonstrated; do not mark a static HD replacement as completion.

## P2b mode RGB-control table and final GDI presentation — 2026-12-29

A final mode-indexed table follows the ordinal-specific spatial profiles:

- VA `0x142F94CB0`, six mode rows × nine DWORDs, 36-byte row stride.
- Selected by the 28-byte record's mode at VA `0x142793BAF`.
- The per-pixel pass extracts low-24-bit RGB components from selected entries and blends R/G/B independently using floating-point weights. The high byte is not used by this interpolation; output alpha is forced to `0xFF`.
- Modes 0–3 each have nine populated RGB values; mode 4 has four populated entries (indices 1/3/5/7); mode 5 has five (0/2/4/6/8). This is a separate color-control mechanism from the 28-byte and 40-byte spatial records. Do not assign named artistic/semantic regions to the nine values yet.

The final GDI output sequence is confirmed: `GDI32!SetStretchBltMode(hdc, 4)` (`HALFTONE`) at VA `0x14279514A`, `SetBrushOrgEx(hdc,0,0,NULL)` at `0x142795170`, then `StretchBlt` at `0x1427951FB` with `SRCCOPY` (`0x00CC0020`) using computed source and destination rectangles. This proves that the internal raster is finally scaled into a caller-provided destination HDC rectangle; 36×44 is not necessarily the final displayed size.

VBRBC's standard-library extractor `inputs/tools/face_transform_table_dump.py` now exports the six × nine RGB control words in JSON and `face_mode_rgb_controls.csv` (54 rows). Its 36-byte record/RGB extraction self-test passes; the uploaded EXE SHA-256 run recovered all 232 transform records, 15 special ordinal handlers and all 54 mode-control values. The workflow now emits the mode CSV in its artifact.

**Next P2b action:** derive the exact coordinate-to-control selection function that chooses/blends the nine RGB controls for each pixel, then map the special mode4/5 sparse patterns and confirm them against output bitmaps. Retain the GDI HALFTONE destination scaling in any replacement path. The current evidence reconstructs the native pixel pipeline more completely, but does not yet prove the relationship between those control values and live Act28 blink/lip updates or establish an end-to-end animated HD replacement.
**P2b next action after mode RGB controls:** derive the coordinate-selection function that walks the shared 13-knot table at `0x142F94D40`, determine how its three doubles per entry control the normalized per-pixel weight, and identify which of the nine mode RGB values are blended at each position. The 13 entries have an 0x18 stride and range from `(31,39,13)` through `(146,139,19)`; field semantics remain deliberately unnamed. VBRBC's extractor exports the values as `face_path_knots.csv` and JSON `path_knots`, with neutral field names. This should produce a reproducible mapping from each output pixel to its RGB-control pair before assigning artistic semantics or porting the effect.

**P2b 13-knot pixel-pass structure recovered (2026-12-29):** the 13 triples are evaluated as piecewise-linear tapered contour controls. For knot `(v0,v1,v2)`, the main path derives `t=scan/(v2*scale)`, requires `0<=t<1`, interpolates `curve=v0+(v1-v0)*t`, and computes transverse offset `d=pixel_cross-curve`. Its main accepted band is `-5.8*(1-t) <= d <= 4.1*(1-t)`, with additional mode/edge clamps. The scale is selected from one of two pairs (`0.68/1.08` or `1.0/0.63`) according to `v0<95`. Accepted pixels get a local blend weight and interpolate RGB controls from the selected 9-entry mode row.

This confirms the 13 knots form a 13-segment piecewise-linear tapered contour/ribbon mask in canonical raster coordinates; it does not identify the feature as eyes, mouth, eyelids or hairline. Next: derive the branch-specific clamps and exact blend-weight mapping from the knot strip to RGB-control indices, then validate against rendered bitmap samples. P2b remains open until an end-to-end synchronized expression transition is verified.

## P2b next-step correction — 2026-12-29

The 13-knot pass has progressed beyond the previous high-level contour description. The exact mode-dependent scales, transverse warp, principal signed band, one-sided positive extension and intermediate knot scalar are now documented in [the VBRBC pixel-pass report](https://github.com/metastigma-translations/VBRBC/blob/main/inputs/reports/face_knot_pixel_pass_2026-12-29.md) and mirrored in the EsVb face-pipeline research.

**The next blocker is no longer merely discovering the knot equations.** It is to:
1. Recover the remaining mode/edge clamps around the native pixel-pass branches and the exact routing of `knot_value` plus `channel_scalar = 0.3R+0.6G+0.1B`.
2. Derive which endpoint indices from the nine-entry mode row are selected for each pixel, and the precise interpolation weights, including sparse modes 4/5.
3. Build a deterministic reference renderer/trace for one known fingerprint, compare generated intermediate DIB pixels against the native output, and only then port the colour/contour pass.
4. Continue the single-character trace from the selected fingerprint/Bastion state into Act28 choice/blink/lip update timing.

Do not assign facial-part names to the contour or profile groups without bitmap/runtime correlation. Do not mark P2b complete based on a static HD portrait; synchronized animated expression change remains the acceptance gate.


## P2b RGB-row routing correction — 2026-12-29

The nine mode-row DWORDs are not a single nine-stop palette. Current disassembly separates them into the main luminance ramp (indices 0–4), a green-dominant first-stage route (5–6), and a blue-dominant route (7–8). The five-control ramp uses scalar `L=0.3R+0.6G+0.1B` with pair transitions at 67, 146 and 209; the lower image portion has explicit channel-dominance dispatch and additional mode/edge gates.

The branch equations and thresholds are now recorded in [the VBRBC pixel-pass report](https://github.com/metastigma-translations/VBRBC/blob/main/inputs/reports/face_knot_pixel_pass_2026-12-29.md) and mirrored in the face-pipeline research. The blue route and the post-interpolation shaping of both secondary routes are still incomplete.

**Next P2b sequence:** fully reduce blue entries 7/8 transform; finish the later shaping after green entries 5/6; enumerate the mode/edge bypass gates; then build a one-fingerprint reference renderer and compare the DIB pixel-for-pixel before porting. Live Act28 synchronization remains a separate acceptance gate.


**Further secondary-route reduction (2026-12-29):** the green route's two-stage equation is now partly explicit: entries 5/6 are blended with clamp((L-27)/(37 for mode 1, otherwise 65)), then mixed against constant RGB (29,21,33) using clamp((L-9)/29). The blue route transforms entry 7 by an affine RGB map, uses clamp((L-25)/(60 for mode 1, otherwise 34)), and has a narrow entry-8 assist selected by a spatial scalar; the s >= 1.9 continuation is still open. See the linked VBRBC report for formulas and constants.

**Immediate next action:** finish the blue route's s >= 1.9 continuation and the mode-0 green geometry gate, then encode all three colour routes as a pure reference function with synthetic boundary tests. Only after that, compare the function with native DIB output for an actual fingerprint.


**2026-12-29 closure of two branch questions:** the blue route now has both outcomes documented: s < 1.9 uses the 14% entry-7-stage / 86% entry-8 mix; s >= 1.9 mixes the entry-7 stage toward (23,15,24) with clamp((L-9)/23). Mode 0's green route also has a specific lower-region patch: scan>156 and 40<cross<79, then g=abs(cross-62)+1.45*abs(scan-166); g<6.8 selects fixed RGB (54,29,32) for g>5.1, fixed RGB (255,237,158) for g<2.2, or entry 8 between those boundaries. See the report for the strict comparisons.

**Next P2b action:** implement these proven pixel-class equations as a deterministic reference model, enumerate the still-unresolved shared contour/mode-1 edge guards, and compare the model's full DIB against the native helper. Then connect the selected fingerprint and output update to Act28 timing. Do not mark the portrait port complete before the animated HD expression transition is verified.


## CI status note — 2026-12-29

The VBRBC portrait-forensics workflow now has a narrow push trigger in addition to manual dispatch. The first triggered run, [52582142283](https://github.com/metastigma-translations/VBRBC/actions/runs/52582142283), concluded failure before a runner was assigned: job 162701531968 has runner_id 0, no runner name, zero steps and no artifacts/log output. No test command executed, so this is not evidence that the extractor tests failed, but it is also not a passing CI run. The platform-side startup cause remains unknown. Keep CI validation open until a run produces step-level results.


## Partial reference-model implementation — 2026-12-29

VBRBC now has a standalone, dependency-free partial model at `inputs/tools/face_pixel_reference.py`. It covers centered canonical coordinates, the mode-specific knot scan/warp formulas, the main luminance ramp, the known green and blue colour routes, the mode-0 patch and channel/route classification. Its synthetic self-test and `py_compile` pass locally. The VBRBC workflow now invokes both, in addition to the existing decoder/table tests.

This is not yet a full image renderer and has not been compared against a native Cast-helper DIB. The exact final composition of all knot passes and the remaining common mode/edge gates remain open. The next acceptance gate is a one-fingerprint DIB fixture and pixel-for-pixel comparison. Do not treat local self-test as native-output validation or CI PASS. The first run after enabling the new CI step is [52583041438](https://github.com/metastigma-translations/VBRBC/actions/runs/52583041438); it was queued at the last check.

**Supersedes earlier interim next-step notes in this roadmap:** the blue s>=1.9 continuation and mode-0 green patch are already reduced and recorded in the later 2026-12-29 sections. The current blocker is reference-vs-native DIB equivalence, then Act28 synchronization.


**Additional shared guard recovered (2026-12-29):** after the knot pass, the native helper preserves the original pixel when `L=0.3R+0.6G+0.1B > 241` and `R-B < 19` (both strict). This bypass is implemented as `high_luma_preserve()` in the partial VBRBC reference module and has synthetic boundary checks. It is not a full renderer or native-DIB validation.


## CI status update — 2026-12-29

The retry of run [52583041438](https://github.com/metastigma-translations/VBRBC/actions/runs/52583041438) (attempt 2) and the newer push run [52583408783](https://github.com/metastigma-translations/VBRBC/actions/runs/52583408783) both failed before runner allocation: runner_id 0, empty runner name, zero steps, no artifacts; the log endpoint returned no retrievable log. No workflow tests executed. The exact platform-side reason is unknown. The local Python compile and synthetic reference self-test pass, but CI PASS remains open. Do not change working code based solely on these runner-allocation failures.


## P2b control-flow correction — direct register trace — 2026-12-29

The latest direct disassembly pass supersedes contradictory interim notes:

- The 13-knot loop entry is `scan>21 && mode!=1 && cross>32`, **not** `scan<21`.
- Its scalar starts at `2*scan+117`; each matching knot overwrites it in table order, so the last match wins.
- The positive extension requires `v2>13` and `d<=6.8*(1-t)`; the former `13*(1-t)` bound was wrong.
- The mode-0 independent geometry/color override is `scan>156 && 40<cross<79`; the earlier `cross<85` correction was a misattribution. It is not part of the green-dominance route.
- The blue affine branch adds the upstream XMM13 state, which is 0.5 on one direct edge entry or the transverse warp after the knot-coordinate setup. It must not be reconstructed unconditionally from the pixel coordinates. The affine stage uses truncation and no explicit byte clamp.

These corrections are recorded in the VBRBC pixel-pass report and reflected in `face_pixel_reference.py`. The current model is still partial, and its 58 authored synthetic assertions have not yet been run against the latest GitHub file; the available Actions attempts have failed before runner allocation. The next acceptance gate remains native DIB capture/fixture and pixel-for-pixel differential validation, followed by Act28 timing correlation.



**Blue secondary mix direction corrected (2026-12-29):** for s>=1.9 the exact operation is `stage*(1-w) + (21,15,24)*w`, with `w=clamp((L-9)/23)`. Low luminance retains the entry-7 stage; high luminance tends to the constant baseline. The reference implementation's prior blend direction was reversed and has been corrected. The s<1.9 route remains 14% stage +86% row[8]. XMM13 is now an explicit upstream affine-offset argument because its value differs between direct-edge and knot-prepared entries.


**Green-branch nesting clarified (2026-12-29):** the mode-0 colour patch is inside the green-dominant route, not a standalone pixel class. Entry requires either `G>R+4 && G>B+3`, or (for modes other than 1) `G>R+3 && G>=B-2`. Only then does mode 0 run the `scan>156 && 40<cross<79` local override. VBRBC's reference module now mirrors that nesting. This supersedes the earlier note calling the patch independent of green classification.



## P2b shared fallback guard recovery — 2026-12-29

The post-knot shared guard block at `0x142794619`–`0x142794785` is now reduced. Modes 0/2/3/4/5 use a chained S/X/L/RGB predicate, a B<23 conditional allow flag, a lower-right B<33 rescue, and a narrow preserve-original island at scan 65–89 / cross 123–133 with an R/G brightness relationship. Mode 1 has a separate path with scan thresholds 64/85/135, cross bounds 26/108 and 39/111, and channel-order/luminance checks. Exact formulas are in the VBRBC report and mirrored in the face research.

The reference module now exposes both guard functions and has 79 synthetic boundary assertions. Its local `py_compile` and self-test pass on the synchronized copy. The newly triggered GitHub Actions run 52587980294 was queued at the last check; CI PASS is not yet established.

**Next P2b actions:**
1. Resolve the alternate spatial/color route at `0x142794790` and how its table-row interpolation differs from the shared main path.
2. Finish the blue-helper's remaining output and routing details, including entry-context/XMM13 handling.
3. Capture the native intermediate/final DIB for one fingerprint on Windows and compare pixel-for-pixel against the reference.
4. Continue the same fingerprint into Act28 choice/blink/lip updates and demonstrate a synchronized HD expression transition.



## Native DIB fixture acquisition route — 2026-12-29

The native helper's intermediate 32-bit surface now has an exact static capture recipe. It writes each pixel to `base + row*0x600 + column*4`; row pitch is 0x600 bytes (384 pixels), alpha is forced to FF, and the base pointer is stored in `[rsp+0x208]`. The row count is saved at `[rsp+0x230]`; the column loop bound is `ebp`.

For a native fixture, break at VA `0x14279514A` immediately before `GDI32!SetStretchBltMode(hdc,4)`, then dump `row_count*0x600` bytes from `[rsp+0x208]`. Valid pixel bytes per row are `column_count*4`; little-endian DWORD output is BGRA bytes. This breakpoint is after the pixel loops and before final HALFTONE/StretchBlt scaling.

This is a recipe, not an actual fixture: the present Linux analysis session cannot execute the Windows GDI helper. The next comparison must pair the dump with its exact fingerprint/ordinal/mode/source identity and compare the unscaled DIB pixel-for-pixel against the reference model.



## P2b alternate ramp and output conversion correction — 2026-12-29

Direct register-flow tracing resolved two previous ambiguities:

- The alternate branch at `0x142794790` is selected by `G<B`, or `scan<16 && L<40`, or the literal SIMD mask product. Its second factor is `clamp(0.22*(0.29*scan-scan),0,1)`, which is always zero for normal nonnegative raster scan coordinates. This route uses the same five-control row0..4 luminance ramp, not a separate palette.
- XMM13 is temporarily set to the warped cross coordinate for the 13-knot calculation, but is unconditionally reset to 0.5 at VA `0x14279457B` before the final color paths. Every final output RGB blend, including blue's entry-7 affine stage, therefore uses +0.5 before `CVTTSD2SI`. The reference's previous variable output-offset parameter has been removed.
- Mode 1's initial scan threshold is 76, not 64: scan<76 routes directly to the normal ramp; scan>=76 enters the edge/channel/preserve tests.

The VBRBC partial reference module includes these corrections and 85 authored synthetic assertions. The synchronized local copy passes `py_compile` and `--self-test`. The Actions runner has previously failed before allocation, so CI PASS is not inferred. Native DIB capture remains the next acceptance gate.



**Latest CI check (2026-12-29):** push run [52589782653](https://github.com/metastigma-translations/VBRBC/actions/runs/52589782653) ended before runner allocation (job 162727984190: runner_id 0, no runner name, zero steps). No tests executed. The local synchronized reference copy passes `py_compile` and 85 synthetic assertions, but CI PASS remains open. Do not treat this environment failure as a code-test failure.



## Next concrete action: run native DIB capture on Windows — 2026-12-29

The VBRBC capture kit and exact procedure are committed in [face_native_dib_capture_guide_2026-12-29.md](https://github.com/metastigma-translations/VBRBC/blob/main/inputs/reports/face_native_dib_capture_guide_2026-12-29.md). This is now the next external operation, not another speculative formula task.

Acceptance for the capture handoff:
1. Break at `VanguardGame+0x279514A` while the selected portrait helper call is active.
2. Dump `rows*0x600` bytes from `[rsp+0x208]`, with row count from DWORD `[rsp+0x230]` and width from `ebp`.
3. Run `face_dib_capture.py` to validate the raw byte count and BGRA alpha and produce PNG/JSON hashes.
4. Preserve the exact runtime EXE hash and fingerprint/ordinal/mode/source-pack identity.

Do not use a final window screenshot instead of the internal DIB. No native fixture has been produced yet; once the raw dump and identity metadata are available, the next model operation is a coordinate-exact pixel comparison. P2b remains open.



**Capture exporter CI:** the workflow now includes `face_dib_capture.py --self-test`, but run [52593243795](https://github.com/metastigma-translations/VBRBC/actions/runs/52593243795) failed before runner allocation (runner_id 0, no steps). The local synthetic exporter prototype passed compile/self-test; neither GitHub CI PASS nor a real Windows DIB capture is established.

## P2b direction update — continue repository-side Act28 reconstruction — 2026-12-29

The previous "Next concrete action: run native DIB capture on Windows" is superseded as the immediate next step. It describes a possible later acceptance test, not a task to hand back to the user while the repository contains the EXE and complete resource corpus.

### Newly confirmed from static disassembly

- Act28 parses two structural record families, `0x140` and `0x200`, with strict field-difference and selector checks.
- Those checks route accepted records into four 48-byte state lanes (lane IDs 0–3) in a thread-local table at `TEB-slot + 0x113220`.
- Family `0x140` selectors `0x10/0x14/0x1A` route to lane 0; `0xB0/0xB2` route to lane 1.
- Family `0x200` with selector field `0x0C` routes to lane 2; selector `0x1B4` routes to lane 3.
- Each event item selects a nonzero candidate fingerprint from its `+0x1B10` array, falling back to `+0x1B00`, then validates it against the same 232-entry fingerprint table used by the Face/cast/ink image path.
- These four Act28 lanes are **not** Face pack slots 0–5. The lane-to-Face-slot mapping and temporal meaning remain open.

### Current next actions — repository-side, no user operation

1. Trace the producer of the four parallel Act28 record arrays and identify where their fields originate.
2. Trace the consumers of the 48-byte lane record (`+0x00..+0x2C`) and map how blink/lip scalars update between frames.
3. Join the resulting image keys to the already decoded 300 Face slot fingerprints and 232-entry cast/ink key table. Preserve explicit unknowns rather than guessing slot semantics.
4. Keep a native DIB fixture as the later pixel-exact acceptance gate. Do not request a new EXE upload or make a Windows debugger session the next step.

P2b remains open: the four-lane event parser is now better constrained, but a complete reference-renderer/native-DIB comparison and a verified Act28-to-HD-expression transition are still not established.


## P2b producer/layout findings — 2026-12-29

The previous next action to “trace the producer of the four parallel arrays” is complete at the record-appender level, and the “parallel arrays” description is corrected: the consumer reads a 16-byte array-of-structures record.

### Confirmed

- Producer helper VA `0x1426BA320`, called from `0x1426B73B1` and `0x1426B745E`, receives the destination object in `RCX` and a command packet in `R8`.
- It extracts two signed 16-bit coordinate pairs from packet offsets `+0x04` and `+0x1C), forming `{x1,y1,x2,y2}`.
- The append filter requires an X span of `0x28` or `0x40`, a Y span of `0x30`, and `([r8+0x10] & 0x01800000) == 0x00800000`. The object counter at `+0x3CC` limits the list to four records, written at `+0x538 + index*0x10`.
- Consumer VA `0x1426C8550) computes `base + item*0x10` and loads the four DWORD fields contiguously. This is AoS, not four SoA arrays.
- TLS `+0x1131F0) is a distinct two-entry, 24-byte descriptor/match block. Its `+0x0C` field can provide a candidate image key and `+0x14` is the float used by the descriptor-matching interpolation path.
- The four animation state lanes start separately at TLS `+0x113220), with a 48-byte stride. Their observed state includes clock/counter values, the validated key at `+0x10), current/target doubles at `+0x18/+0x20), and a mode-dependent value at `+0x28). No facial-part names are justified by these offsets.

This resolves the local record producer and distinguishes the two TLS structures, but does not yet explain how upstream code constructs the command packet or how a lane/event maps to FaceNN slots 0–5.

### Next repository-side work

1. Trace the upstream writer and lifetime of the command packet passed in `R8), plus the owner/initialization path of the destination object passed in `RCX`.
2. Trace the source of the two TLS descriptor entries at `+0x1131F0) and correlate their neutral fields/key/float with the 232-entry fingerprint namespace.
3. Continue the four 48-byte lane records from their state writes through the event-word consumer, then correlate resulting keys and events with the already decoded 300 Face blocks and the original/Remade portrait mapping.
4. Keep native DIB capture as the later pixel-exact acceptance gate; do not make a user debugger session or another EXE upload the next task.

P2b remains open: static structure is better constrained, but native DIB equivalence and a verified Act28-driven HD portrait expression transition are still not established.


## P2b Act28 64-byte descriptor and filter signatures — 2026-12-29

The bounded GPR1 reader `0x1400338E0` populates a full 64-byte global descriptor, not just an eight-DWORD prefix: source offsets `+0x90..+0xCC` (16 DWORDs) are copied to `0x1446A53E0..0x1446A541C`. Initialization clears exactly the 64-byte region as four 16-byte vectors.

The filter `0x1426AD560` receives this pointer and has several proven raw-field signatures:

- Family `0x200), subtype `9`: a broad predicate checks descriptor `+0x00`, `+0x04), `+0x08), `+0x10), and `+0x1C`. A stricter variant checks an exact pattern through WORD `+0x20): `2C808080 / 00D000D0 / 3F39A0A0 / 00D0012F / 000EA0FF / 00E000D0 / B0A0 / 00E0012F / B0FF`.
- Family `0x200), subtype `5`: one branch requires `+0x00=2A101010), `+0x04=0), an aligned `+0x08<0x141), `+0x0C=3*(+0x08<<14)`, and `+0x10=(+0x0C|+0x08)). Its alternate form uses `+0x08=0x140), `+0x0C=0x00F00000), and `+0x10=0x00F00140), with additional context/time checks.

The reader wrapper keeps GPR1 validation and GSQ1 validation as distinct calls; the 16 descriptor DWORDs are confirmed as input offsets but are not semantically classified as GSQ1 fields. The reader is also used during state restoration. Two handler sites can overwrite descriptor DWORD `+0x00` from ESI; a pre-filter update adds the current value from `0x144810C3C` to the low word of DWORD `+0x04`.

### Next repository-side work

1. Recover semantic roles of all 16 descriptor DWORDs by tracing their GPR1 producer, all filter branches and both ESI rewrite paths. Preserve raw offsets where meaning is unproven.
2. Trace the appender input packet and relate its packed rectangle coordinates/selectors to the 64-byte descriptor.
3. Continue the four 48-byte lane records through the packed event-word consumer, then correlate keys and event changes with decoded FaceNN blocks and the 232-entry fingerprint namespace.
4. Keep native DIB capture as the later pixel-exact acceptance gate. P2b remains open until both native pixel equivalence and one end-to-end Act28-driven HD-expression transition are demonstrated.


## P2b descriptor length and second writer — 2026-12-29

The GPR1 wrapper is selected by external resource-dispatch selector **7**. The common dispatcher decrements the selector, and table index 6 resolves to thunk `0x14230A7BD), which tail-jumps to wrapper `0x140033430). Keep this as a numeric dispatch fact; do not assign a semantic animation name.

There is also a second, independent writer of descriptor base `0x1446A53E0`:
- Initialization registers callback `0x140029790` at global function pointer `0x144A76E20).
- Pump routines `0x140048640` and `0x140049280` invoke it with pending record `0x144A770A8` when the record's first DWORD is nonzero.
- The record layout used by the callback is selector `+0x00`, DWORD count `+0x04`, payload `+0x08`. It copies `count*4` bytes to descriptor base, updates count globals `0x1447EC9A8/0x1447EC9A4), and dispatches selector values 1..4.
- This is not the GPR1 reader: it is a separate pending-record callback path, with multiple queue producers not yet fully mapped.

The cache helper `0x140028A50` reads count at `0x1447EC9A8` and hashes exactly `count*4` bytes from descriptor base. Hash basis is `0x14650FB0739D0383`, byte step is XOR then multiply by `0x100000001B3`, followed by XOR with count and one final multiply. It is an FNV-prime-style custom hash, not standard FNV-1a. The cache uses 0x38-byte entries at `0x1444C1310` and probes up to eight entries.

GPR1 reader source offset `+0xD4` sets the current count; pending-record callback uses its record `+0x04` value. The 64-byte descriptor allocation is therefore distinct from its variable hash prefix. Preserve the count/length explicitly in the port.

### Next repository-side work

1. Trace the pending-record producers that populate `0x144A770A8..+`, map each raw selector 1..4 to its exact writes, and determine whether any selector path feeds portrait-specific state or a broader shared graphics subsystem.
2. Recover the GPR1 input producer/resource contents at selector 7 and align the 16 descriptor DWORDs with the filter's raw pattern checks.
3. Continue the descriptor cache-hit/miss path through the graphics consumers and the four 48-byte Act28 lanes; establish the link to FaceNN slots/fingerprints without assigning unproven feature names.
4. Keep native DIB capture as the later pixel-exact acceptance gate. P2b remains open until native pixel equivalence and one end-to-end Act28-driven HD-expression transition are demonstrated.


## P2b callback selector -> mode dispatcher -> Act28 filter — 2026-12-29

The pending-record callback selector mapping is now confirmed:
- selector 1: class/flag parsing plus local conversion structure (not identified as face-specific);
- selector 2: counter update, then helper `0x1400358C0(payload,0));
- selector 3: optional diagnostic log of descriptor, then `0x1400358C0(payload,1));
- selector 4: first payload DWORD enters mode dispatcher `0x14002E830`.

The callback first copies `record[+4]*4` bytes from `record+8` to descriptor base `0x1446A53E0`, setting both current index `0x1447EC9A4` and target count `0x1447EC9A8` to the record count.

The shared dispatcher selects modes 1..4 through `0x142B49A60`. Mode 1 appends its argument DWORD at descriptor base + current-index*4, increments the index, and when the target count is reached clears the primary mode global and jumps to finalizer `0x140035FC0`. Since callback has set index and target to the same count, selector 4 during active mode 1 appends one additional DWORD before immediately taking the complete/finalizer branch. The semantic role of this additional word remains unknown.

Finalizer `0x140035FC0` performs descriptor/class checks and reaches Act28 filter `0x1426AD560` on a qualified path, with descriptor base in R9. This closes a static conditional path from callback selector 4 through state assembly to the Act28 filter, but does not show that every callback selector or dispatcher mode is a portrait operation.

The separate scheduled replay function `0x14002E190` also calls the same dispatcher while draining three parallel queues at `0x1446B1520/0x1446B1560/0x1446B15A0` (count `0x1446B15E0`). Keep it distinct from the Act28 rectangle-record AoS.

### Next repository-side work

1. Trace the producers of pending record `0x144A770A8` and correlate raw selectors 1..4 and their payload shapes with the descriptor patterns accepted by the Act28 filter.
2. Determine how the extra mode-1 DWORD at index=target is used by finalizer/filter and whether this path populates a GPR1-style 64-byte descriptor or a separate variable-length command packet.
3. Keep the GPR1 finalizer/filter path separate from the framebuffer/Act28 handler. The accepted return at `0x140037041` is not a call edge to the four lane records; trace only its own downstream consumer until a direct xref proves otherwise.
4. Keep the native DIB capture as the later pixel-exact acceptance gate. P2b remains open until native pixel equivalence and one end-to-end Act28-driven HD-expression transition are both demonstrated.


## P2b per-entry Face rendering bridge confirmed — 2026-12-30

The per-entry object now has a directly traced writer-to-renderer path.

- Writer `0x1426BA320` populates a shared per-entry object. For index `i = object[+0x3CC]`, it writes a primary fingerprint to `+0x6A0+4*i`, alternate fingerprint to `+0x6B0+4*i), alternate-needed flag to `+0x6F8+4*i), and rectangle `{x1,y1,x2,y2}` to `+0x538+16*i). It then increments the same count.
- Consumer `0x142768B00` iterates that count, checks the matching rectangle row and per-entry suppression bit, and calls `0x1427808D0(render_context, object, i)` for that same index.
- Face wrapper `0x1427808D0` tries `+0x6B0+4*i` first and then `+0x6A0+4*i` through loader/override helper `0x14278DD70`. On success it draws via `0x14277AFE0` and marks the render context as having drawn.
- Four direct callers of the consumer have been found: `0x1427473A2`, `0x14274C7C5`, `0x142755655`, and `0x142759E89`.

This establishes a concrete per-entry Face path with shared indexing of fingerprints and rectangles. It is an implementation-relevant bridge, not yet an end-to-end Act28 animation transition.

### Correct separation of evidence tracks

1. **Per-entry Face render path:** `0x1426BA320 -> object (+0x6A0/+0x6B0/+0x6F8 and +0x538) -> 0x142768B00 -> 0x1427808D0 -> 0x14278DD70 -> 0x14277AFE0`.
2. **Framebuffer/Act28 path:** `0x1425A78F0 -> 0x1426C43D0`; caller passes framebuffer-derived scalar arguments and a stack output pointer, not the per-entry object pointer.
3. **GPR1 path:** `0x140033430 / 0x140032A20 -> 0x1400338E0 -> 64-byte descriptor -> 0x1426AD560`; no direct edge to the other two paths is established.

### Next repository-side work

1. Trace whether the renderer's per-entry context/object is consumed by a caller that also invokes the framebuffer/Act28 handler; preserve call-stack/data-flow evidence rather than joining paths by shared image hashes.
2. Trace the Face loader's success/failure return semantics and determine what the alternate-needed flag and metadata at `+0x6C4` change in the load call.
3. Correlate the 4-lane handler's 232-key validation and emitted event words with the just-confirmed indexed Face draw path; establish whether an event causes a particular indexed draw or whether it is a separate overlay path.
4. Keep native DIB capture as the later pixel-exact acceptance gate. P2b remains open until a frame-matched Act28-driven expression change is demonstrated.


## P2b shared graphics-object validator — Act28/per-entry connection narrowed — 2026-12-30

A common helper at `0x1426CE240` is called by both Act28 and the per-entry renderer, but callsite arguments show that the object instances differ.

- Act28 calls with global working area `0x1432C0494` at `0x1426C56A2` and `0x1426C5A96`, and with local stack scratch `rsp+0x1460` at `0x1426C7FBB` and `0x1426C8F47`.
- Per-entry renderer `0x142768C40` calls it at `0x142768CBE` with its actual object pointer (original RDX).
- Additional callers `0x142747A26`, `0x142759EEF`, `0x1426AC300), and `0x1426F12BB` establish that this is a shared graphics helper, not a portrait-specific function.
- CE240 checks a constrained object layout: `+0x9D0` nonzero, `+0x67C=0x140), counts `+0x3C8/+0x3CC=1), bounds at `+0x618..+0x624) with spans `0x58/0x12), a 16-byte constant at `+0x458), and fields `+0x538/+0x53C) matching `0x10|0x108` and `0xB3`. It also validates the lists at `+0x790) (6-byte rows) and `+0x6510) (24-byte records).
- The helper is read-only with respect to its input object and returns Boolean. Per-entry renderer uses a true result to continue processing the same `+0x790) list and call `0x1427BB820`. Act28 uses the result to gate separate global/local scratch branches.

This is a real common-code integration, but not proof that Act28 directly mutates the Face-render per-entry object or its `+0x6A0/+0x6B0` fingerprint entries. The object identity/data-flow join remains open.

### Next repository-side work

1. Trace writers for the 6-byte list `+0x790) and the 24-byte records `+0x6510) in the Act28 global object, local scratch object, and per-entry Face object. Look for actual copies/aliases and compare row layouts.
2. Trace the population and lifetime of global working area `0x1432C0494` and the local Act28 scratch at `rsp+0x1460`; determine which events populate each list and when CE240 is called.
3. Join the Act28 lane event/fingerprint-key path to the per-entry renderer only where the same row/key/index is demonstrated. Do not equate lane IDs, Face pack slots, or CE240 predicate success.
4. Keep native DIB capture as the later pixel-exact acceptance gate. P2b remains open until a frame-matched Act28-driven HD-expression transition and native pixel comparison are both demonstrated.


## P2b Act28 temporal object baseline confirmed — 2026-12-30

The special family-0x140 Act28 branch maintains a previous-valid-object snapshot:

- Candidate local object: `rsp+0x1460).
- Branch gate: `[rsp+0x199C] == 0xB3), `[rsp+0x1998] == 0x108 or 0x10), and gate byte `0x1695451F0 != 0). This gate is not the `VB_ANIME_FACES` global (`0x1694A57BB)); its semantic name remains unknown.
- The handler calls CE240 on the local object. On success, it copies `0xA110` bytes into saved global baseline `0x16953B0E0` using imported `memcpy`.
- On failure, it calls CE7D0. CE7D0 first requires the saved global baseline to pass CE240, then filters/compacts the current object's 24-byte records (`+0x6510), normalizes its 6-byte rows (`+0x790)), updates counts/bounds, and rechecks the local object with CE240.
- TLS `TEB-slot+0x10F5F0` is only a temporary compaction buffer; the filtered 24-byte records are moved back to the current object using `memmove`.

This is a concrete previous-frame/previous-valid-object continuity mechanism for the Act28 structured geometry state. It is not yet a FaceNN slot mapping and does not by itself prove a visible facial change.

### Next repository-side work

1. Trace the lifecycle/reset of global snapshot `0x16953B0E0` and identify consumers beyond CE240/CE7D0; determine whether snapshot refresh is once per event, per frame, or tied to a specific control-file state.
2. Correlate CE7D0's 24-byte tag-`0x0F` records and 6-byte normalized rows with the same per-entry object lists written by `0x1426BA320`; prove matching row values or producer callsites rather than inferring from the shared layout.
3. Identify the semantic owner of gate byte `0x1695451F0` and its relationship, if any, to `VB_BASTION_FACE` and `VB_ANIME_FACES`.
4. Continue the join from the normalized Act28 object to the four 48-byte lane states and the 232-entry fingerprint table. Do not equate state lanes with FaceNN slots until the exact key/index transition is visible.
5. Keep native DIB capture as the later pixel-exact acceptance gate. P2b remains open until a frame-matched Act28-driven HD-expression transition and native pixel comparison are both demonstrated.


## P2b direct Act28-to-Face key bridge confirmed — 2026-12-30

The Act28 handler now has a directly proven state-to-image-key path through the existing Bastion sentinel:

- Accepted `VB_BASTION_FACE` ordinal 0..6 is kept at `[rsp+0x13C]).
- Handler compares it with global `0x1695451F8`, checks previous Bastion object snapshot `0x169530FC0` (current object prefix through `+0x6510+24*count`), and on refresh copies the full `0xA110)-byte current object to that snapshot before storing the new ordinal.
- Face helper `0x14278F210` sees sentinel `0xF2C60660), loads the ordinal from `0x1695451F8`, and replaces the sentinel with entry `N` from fingerprint table `0x142F5D040`.
- Exact table matches: N0..5 -> Face00 slots0..5; N6 -> Face01 slot0. All seven map to asset group 00, while N remains available to select per-key image-region metadata.
- Face wrapper cache identity includes the current Bastion ordinal at per-entry `+0x08).

Two snapshots must remain distinct: `0x169530FC0` is the Bastion object/cache snapshot associated with ordinal updates; `0x16953B0E0` is the prior-valid-object baseline used by CE7D0 geometry normalization.

### What remains for P2b closure

1. Confirm exact frame ordering from Act28 ordinal update through the subsequent Face draw/cache refresh, including whether the update is visible in the same frame or next frame.
2. Trace the seven ordinal-specific image-region calculations and compare the actual source rectangles used for Face00 slots 0..5 / Face01 slot0.
3. Produce the later native DIB/reference comparison; this is still the pixel-exact acceptance gate, not a prerequisite for the static key bridge.
4. Keep expression labels neutral: the ordinal-to-slot mapping is exact, but semantic labels for states 0..6 are not proven.


## P2b named per-entry Face fallback resolver — fixed key ordinals and source slots — 2026-12-30

The per-entry renderer's text fallback path is resolved to function `0x1427BB3C0` (range `0x1427BB3C0..0x1427BB813`), distinct from adjacent geometry/cache helper `0x1427BB820`.

Parent `0x142768C40` calls the named resolver at `0x142769E71` and `0x14276AC80`. It passes a key array, an 0x18-byte-stride string-metadata array and a render context/object pointer. The resolver first tries the indexed fingerprint key through Face loader `0x14278DD70`; if the key is zero or load fails, it resolves the exact text tag from its metadata record and chooses a fallback fingerprint.

| Tag | Fallback key | 232-table ordinal | Exact source FaceNN slot |
|---|---:|---:|---|
| Bastion N0..N6 | dynamic sentinel | 0..6 | Face00 slots0..5; Face01 slot0 |
| Kamorge | `86BBC2B2` | 54 | Face09 slot0 |
| Reyna | `A670FCF5` | 74 | Face12 slot2 |
| Devlin | `7CA55E9A` | 79 | Face13 slot1 |
| Barlow | `1C7D3C24` | 88 | Face14 slot4 |
| Ione | `E5DBF936` | 119 | Face20 slot2 |

The four previously unmapped source slots were resolved by recalculating the exact engine RGB555 FNV-1a key over every 36x44 visible crop from all 50 FaceNN packs (300 slots total). Every fixed name key has exactly one source-slot match. Compressed-block FNV64 values were not used. Bastion remains dynamic: sentinel `0xF2C60660` is replaced by the current ordinal in global `0x1695451F8`.

The exact per-entry text resolver is `0x1427BB3C0); geometry/cache helper `0x1427BB820` is separate and processes accepted object geometry. The named resolver's 0x18-stride string metadata is not the same as the object's 6-byte `+0x790` rows.

The full-corpus result is machine-readable at `VBRBC/inputs/reports/face_named_fallback_source_map_2026-12-30.json`. A reproducible mapper is committed at `VBRBC/inputs/tools/face_fingerprint_slot_map.py`; local `py_compile` and self-test pass. CI run 23 failed before runner allocation (`runner_id=0`, empty runner name, `steps=[]`), so the CI artifact was not produced in that attempt; the direct 50-pack analysis above was completed in this session.

### Remaining P2b work

1. Confirm frame ordering from Act28 ordinal changes through Face cache refresh and visible draw.
2. Compare the seven Bastion atlas source-region calculations against an actual render.
3. Produce the native DIB/reference pixel-for-pixel comparison.
4. Keep expression labels neutral: exact source pixels are mapped, but artistic meanings and timing remain unproven.


## P2b fixed name-key atlas profile coordinates — 2026-12-30

The fixed fallback ordinals also select concrete Remade HD atlas positions and transform modes:

| Tag | Ordinal | Group | Cell | Mode | Special handler |
|---|---:|---:|---:|---:|---|
| Kamorge | 54 | 05 | (4,2) | 0 | `0x142791092` |
| Reyna | 74 | 07 | (4,2) | 1 | shared |
| Devlin | 79 | 07 | (4,3) | 3 | shared |
| Barlow | 88 | 08 | (3,1) | 3 | shared |
| Ione | 119 | 11 | (4,3) | 2 | shared |

Coordinates are from `group=N//10`, `column=N%5), `row=(N%20)//5`. They reproduce the HD atlas key placement and must not be mistaken for original FaceNN pack IDs/slots. The 28-byte mode and separate 40-byte transform profiles still apply even where the special-handler target is the common continuation.

### Source-mapping task — complete

Ordinals 74, 79, 88, and 119 were matched against all 300 decoded FaceNN frames using the exact engine RGB555 FNV-1a key from the 36x44 crop. No compressed-block FNV64 values were used. The result is recorded in `VBRBC/inputs/reports/face_named_fallback_source_map_2026-12-30.json`.


## P2b name-fallback source mapping complete — 2026-12-30

The four previously unresolved fixed fallback keys have now been joined to exact FaceNN source blocks by recalculating the executable's engine cache key from the decoded RGB555 crop across all 300 slots (50 packs × 6). No compressed-block FNV64 values were used.

| Tag | Fingerprint / ordinal | Source FaceNN slot |
|---|---|---|
| Bastion N0..N6 | dynamic 0..6 | Face00 slots0..5; Face01 slot0 |
| Kamorge | `86BBC2B2` / 54 | Face09 slot0 |
| Reyna | `A670FCF5` / 74 | Face12 slot2 |
| Devlin | `7CA55E9A` / 79 | Face13 slot1 |
| Barlow | `1C7D3C24` / 88 | Face14 slot4 |
| Ione | `E5DBF936` / 119 | Face20 slot2 |

Each fixed name key has one exact source match in the complete 300-slot corpus. Bastion's seven dynamic key values reproduce the previously known Face00/Face01 mapping; Kamorge also matches the independent special-handler mapping.

The Remade HD atlas group/cell placements are separate: Kamorge group05 cell(4,2), Reyna group07 (4,2), Devlin group07 (4,3), Barlow group08 (3,1), Ione group11 (4,3).

A reproducible mapper is committed at VBRBC `inputs/tools/face_fingerprint_slot_map.py`; it writes every ordinal-to-source match to JSON and checks the verified EXE SHA. Local `py_compile` and self-test pass. CI workflow run 23 (ID `52620543270`) did not execute: job runner_id=0, no runner name, zero steps. The direct full corpus analysis was completed in this session and saved in `inputs/reports/face_named_fallback_source_map_2026-12-30.json`.

Source pixel identity is confirmed; semantic expression labels and frame-order behaviour are still not established.


## P2b Bastion ordinal cache rekey confirmed — frame timing remains open — 2026-12-30

The Face wrapper's cache key includes the dynamic ordinal from `0x1695451F8`:
- pre-search sample at `0x14278E846) is compared with cache entry `+0x08`;
- sentinel resolution at `0x14278F210) reads the current ordinal again;
- successful load stores a fresh ordinal at cache entry `+0x08) at `0x14278E9AF);
- another read at `0x14278EA08) is folded into the 64-bit cache identity.

This prevents a prior cached Face presentation for one Bastion N from satisfying the cache lookup for a different N. The source mapping and cache rekey are statically confirmed.

### Remaining frame-order question

The static paths do not yet prove that Act28's write to `0x1695451F8` at `0x1426C8F22` precedes the Face wrapper's next draw in the same rendered frame. The wrapper samples a live global at multiple points, but there is no verified shared top-level call sequence/native capture yet. Continue by tracing the two parent render/update entry points and their frame dispatch order; keep the same-frame vs next-frame result explicitly open until proven.


## P2b update — six-byte geometry rows are now known to be produced — 2026-12-30

VBRBC's executable report now records a writer at `0x1426BAC54..0x1426BAC6A`: it increments object count `+0x9D0) and writes a six-byte row at `object+0x790+6*i` (DWORD +0, WORD +4). This closes the question of whether the list is dynamically built. The producer's source operands and the object-ownership/copy edge to Act28's local/global state are still open.

Do not conflate the independent counters:
- `+0x9D0`: six-byte rows at `+0x790`;
- `+0x3CC`: per-entry Face fingerprint/rectangle count;
- `+0x3C8`: separate CE240 state gate.

### Frame ordering

The call order is now statically closed for the qualifying Act28 branch: it writes the accepted ordinal at `0x1426C8F22`, then calls `0x142741310` at `0x1426C9177` with the same local candidate pointer. That parent preserves `RDX` and calls `0x142768C40` at `0x14274F60A`; downstream named fallback/Face resolution reads the live ordinal. The renderer can therefore observe the update in the same synchronous invocation, subject to CE240 and downstream branch guards. Monitor scanout/present timing remains a runtime question.

### Native comparison status

The WinDbg capture path is documented at VBRBC `inputs/reports/face_native_dib_capture_guide_2026-12-29.md`; breakpoint RVA `0x0279514A`, raw BGRA32 DIB pitch `0x600). The exporter is not a renderer or pixel-diff test. `face_pixel_reference.py` remains partial and must first be completed across all mode/edge exits and ordered composition. No native raw DIB or pixel-for-pixel pass is currently recorded.

**P2b status:** source-slot map, Bastion cache rekey, six-byte producer inputs, Act28 table-object copy, and same-invocation renderer ordering are statically established. Remaining: complete reference renderer, capture native DIB for a known ordinal/mode, run pixel diff, and optionally trace final present/scanout timing. No user EXE re-upload is required.


### Native DIB pixel comparator — 2026-12-30

VBRBC now contains `inputs/tools/face_dib_compare.py` (tool commit `fb5a198cef6b044a45115950032c8b2da38adeb4`, blob `b6e2e142b47f8b82ae32df6026d42edf84b0f29e`). It compares raw BGRA32 DIB active pixels at row pitch `0x600` with an 8-bit RGB/RGBA PNG and reports exact pixels, per-channel errors, mean absolute error, hashes and mismatch coordinates. The VBRBC workflow includes syntax compilation and a self-test (workflow commit `ec9151d3152b5cb1b9df7c85f391c64fe47cd2b0`).

Run 24 (`52625398343`) was queued at last check; no runner step or CI result is confirmed. The comparator is not the renderer and does not replace the required native capture or complete reference model. P2b remains open.


### Superseding static integration closure — 2026-12-30

- The previous `source operands/object ownership/frame order open` status is superseded by the VBRBC correction report commit `8bd0841cbebeb17748261a7c02d40815bec6a308` (report blob `7e825b71dd948106daef4697f79b36bbc966a531`).
- Exact static chain: `0x1426AD560 -> 0x1426BA320` (two callsites); table-backed object `0x1694A87D0 + slot*0x43520 + 4`; Act28 copies `0xA110` bytes to local `rsp+0x1460`; writes Bastion ordinal to `0x1695451F8`; calls `0x142741310`; that parent passes the same object to `0x142768C40`; conditional Face fallback resolves the sentinel using the current ordinal.
- `+0x790` rows are `{packet DWORD, geometry-cache WORD 0..6}`; this WORD is not the Bastion ordinal. The object counters `+0x9D0`, `+0x3CC`, and `+0x3C8` remain independent.
- Static same-invocation order is closed; visible monitor timing and pixel equality are not.
- Remaining hard gates: finish `face_pixel_reference.py`; capture raw native DIB + matching WinDbg identity/log; compare with the complete reference render. CI run 24 remains infrastructure-failed before steps (`runner_id=0`, `steps=[]`), not a code-level failure and not a PASS.


### Unified per-pixel reference candidate — 2026-12-30

VBRBC `inputs/tools/face_pixel_reference.py` now embeds the exact 13-knot table (`0x142F94D40`) and all six 9-DWORD RGB control rows (`0x142F94CB0)), then composes the recovered per-pixel routes in `reference_pixel(rgb, mode, scan, cross)`.

The model covers green/blue route processing, mode-0 green patch, preserve exits, high-luma bypass, exact knot gate/default K, mode-specific shared guards and the two five-control ramps. Shared output uses `lerp(ramp(L), ramp(K), alpha)`, where `L=0.3R+0.6G+0.1B`, `K) is the last accepted knot scalar or `2*scan+117`, and `alpha=clamp(.2*(cross-32))*clamp(.22*(21-scan))).

The exact knot gate is `scan<21 && mode!=1 && cross>32`; positive extension is bounded by `6.8*q` and separately requires `v2>13`. Earlier contradictory intermediate formulas are withdrawn.

**Status:** this is now a unified per-pixel candidate, not a fully integrated asset renderer. Upstream per-key spatial/profile sampling still needs to feed the source RGB stream, and native DIB pixel comparison remains outstanding. The independent 21-case local gate fixture passed; no GitHub Actions PASS is claimed because recent jobs failed before runner allocation.


## P2b — original selector-to-frame bridge closed — 2026-12-30

The original EPICA now has a complete paired mapping for all 50 Face packs: resource `215+n` is the six-frame pack and `357+n` is its 68-entry big-endian selector descriptor. Native `0x8007A19C` maps a logical selector through this descriptor to a concrete frame slot 0..5, then calls `0x80081E1C` for the original decoder/VRAM upload. All 3,400 descriptor entries were validated against the original EPICA SHA-256. See `docs/ORIGINAL_FACE_SELECTOR_TO_FRAME_MAP_2026-12-30.md` and `tools/port/audit_epica_face_selector_maps.py`.

This closes the static resource/selector/decode bridge, not the runtime proof of visible animation timing. Next: add a read-only runtime hook at `0x8007A19C` (or its callers), record per-character index, selector, Face index, resolved slot, and VRAM placement, then correlate with presentation. HD pixel replacement remains open.


## P2b — read-only original Face selector hook implemented — 2026-12-30

src/face_trace_plugin.cpp now registers an optional function-entry hook at original Resource-3 address 0x8007A19C. It resolves the per-character object, 68-entry BE16 selector table, current Face index (+0x22CE) and selected slot exactly as the MIPS path does, then keeps a 128-record host-side trace. It performs guest reads only. The package is disabled by default and exposes esvb_face_trace through the framework TCP Debug Server.

The local C++11 read-only harness passes (registration, endian/offset arithmetic, slot lookup, selector bounds, unchanged CPU/RAM). GitHub Actions and full Windows/gameplay validation remain unverified. Next: collect live traces and match them to 0x80081E1C uploads/presentation cadence; only then attach the HD expression renderer.


## P2b — original Face VRAM lanes resolved — 2026-12-30

The native Face uploader at 0x80081E1C uses character index (copied to $a2 by 0x8007A19C) to choose between two VRAM placement lanes. Lane 0 uploads frame at (0x388,0xC8,0x14,0x30) and palette at (0x380,0xF8,0x20,1); nonzero index uses frame x=0x39C and palette x=0x3A0 with the same dimensions. The compressed frame data is decoded by main-EXE function 0x80015770 into alternating 0x780-byte scratch buffers manager+0x4D58C / manager+0x4DD0C, toggled by 0x80085EB4. The trace command records the lane and rectangles, and its host harness tests both branches. See docs/FACE_TRACE_DIAGNOSTIC_HOOK_2026-12-30.md.

Next: add an upload-entry observation at 0x80081E1C or LoadImage 0x80031348 and compare it with the selector-entry log; then use the resolved placement lanes as the interface for the HD frame renderer. Live in-game capture remains open.


## P2b — selector-to-decoder argument cross-check added — 2026-12-30

The face trace plugin now also observes original Resource-3 entry 0x80081E1C. It independently records the helper's actual a0 Face-pack pointer, a1 frame slot and a2 character index, validates the pack pointer against the manager-derived per-character object, and prints interleaved SELECT and UPLOAD events. Both original entry addresses are opted into game.toml.

The local C++11 harness passes for both VRAM placement lanes and validates that the selector-table slot equals the slot received by the upload helper, with CPU registers and guest RAM unchanged. GitHub Actions result for this latest change is not yet confirmed. Next: collect live pairs, then trace the 0x80031348 LoadImage arguments / GPU write path before choosing the HD replacement seam.


## P2b — actual Face LoadImage transfer arguments traced — 2026-12-30

The read-only Face trace now observes the original main-EXE LoadImage entry at 0x80031348 in addition to selector lookup 0x8007A19C and Face decoder/upload helper 0x80081E1C. For each valid pending Face helper call, the third observer records only:
- FRAME when a1 equals the flag-selected ping-pong buffer (manager+0x4D58C or manager+0x4DD0C) and RECT equals the expected lane-specific (x,0xC8,0x14,0x30);
- CLUT when a1 equals FacePack+0x10 and RECT equals (palette_x,0xF8,0x20,1).

The hook list in game.toml now covers all three guest entries. The standalone harness passes for both lanes and both scratch buffers, including SELECT -> UPLOAD -> FRAME -> CLUT order and read-only state checks. GitHub Actions on this third-hook revision is not yet confirmed. This is LoadImage argument capture, not GPU completion/VRAM readback or present/scanout proof.

Next: validate CI, capture live traces in Windows EsVb, and compare the actual source pointers/RECTs against the frame/CLUT model before integrating HD replacement.


### CI confirmation — 2026-12-30

- Face trace workflow run #8 (source commit 814fd261fc4600517cbb8d758d7200c83da482a8) completed success.
- Face trace workflow run #9 (test commit 554ecb0b5e63d80f99d7b39eb96c4cfa3b2aef02) completed success. The job step "Compile and run the read-only hook harness" passed.
- The checked GitHub blobs include the three callbacks at 0x8007A19C, 0x80081E1C and 0x80031348; game.toml opts in all three. Test coverage includes both lanes, both 0x780-byte staging buffers, expected frame/CLUT RECTs, source pointers, event order and read-only state checks.
- This remains an automated host harness. No Windows runtime build, in-game mod activation, live game trace, GPU VRAM readback or scanout capture is claimed.


## P2b — original Face runtime dump correlator implemented — 2026-12-30

The native Face texture upload is 20x48 VRAM words carrying a 40x48 byte-index canvas with indices 0..31 and a 32-word RGB555 palette upload. The exact Japanese EPICA source was decoded locally: 50 Face packs, 300 blocks and 237 unique index payloads.

Added tools/port/correlate_face_texture_dumps.py and CI workflow face-texture-dump-correlator.yml. The script reads original EPICA, decodes FaceNN slots and exact-compares RGB555-expanded source crops with DuckStation texupload-P8/STP8 PNG dumps. It reads the 64-bit texture and palette hashes, upload geometry, crop and used palette range from the runtime filenames; it does not invent the keys. The crop comparison respects that Pmin-max can be narrower than the full uploaded canvas.

CI run #2 (52679409162) passed the Python compile and full synthetic codec/PNG/crop test. The expected dump directory is mods/texture-packs/SLPS-01465/dumps beside EsVb.exe, unless the pack folder is customized.

Remaining gate: obtain a real gameplay dump and the corresponding SELECT/UPLOAD/FRAME/CLUT trace. Then the decoded Remade HD renderer output can be emitted under those exact dynamic keys. No live match count or HD visual acceptance is claimed.


## Remade resampler horizontal-address result — 2026-12-30

- Exact Remade EXE SHA-256: b00c052b5a68b5aae679e635230d7884d3ce7a947afdb32c2ecd0e3331b8e469.
- In the common mode-1/5 path at 0x14278F210, X starts from the low DWORD of XMM1 and ends at the low DWORD of XMM3. The loop increments integer X one column at a time; it reads source[row0*stride+x] and source[row1*stride+x], then writes output at the same X. There is no horizontal interpolation in this loop; interpolation is vertical between adjacent source rows.
- Higher DWORDs of XMM1/XMM3 are loaded into the row-bound registers. The alternate path at 0x1427909D7 and other transform modes remain separate.
- Open runtime boundary: caller 0x14278E989 reaches the resampler after CreateDIBSection and GdiFlush; it does not reload XMM0/XMM1/XMM3 immediately before the call. Since they are volatile under Windows x64, the earlier PXOR XMM0 does not prove a zero row slope. Capture XMM0/XMM1/XMM3 at the actual call boundary before assigning values.
- Technical record: docs/REMADE_FACE_RESAMPLER_HORIZONTAL_AXIS_2026-12-30.md.

This closes horizontal interpolation/addressing only for the inspected common mode-1/5 loop. It does not complete the full-image renderer, the alternate branch, native DIB pixel diff, or HD replacement acceptance.


## Remade resampler live-input capture prepared — 2026-12-30

- Added WinDbg breakpoint/dump scripts under tools/port/windbg for the call boundary at VA 0x14278E989 (RVA 0x0278E989), immediately before the call into 0x14278F210.
- The dump records RCX/EDX/R8D/R9D, outgoing stack args +0x20/+0x28 and XMM0/XMM1/XMM3. These are the exact inputs needed to resolve the vertical row-slope value and the packed source/output bounds after the preceding GDI API calls.
- Added docs/REMADE_FACE_RESAMPLER_INPUT_CAPTURE_2026-12-30.md. Scripts are capture instructions only; no live WinDbg values have been captured or checked into Git.
- Keep the existing finding bounded: same-X vertical interpolation is confirmed for the common mode-1/5 inner loop only. Alternate mode branches and whole-DIB composition remain open.


## Remade resampler call-boundary capture tooling — 2026-12-30

WinDbg capture support is committed in `metastigma-translations/VBRBC` main:
- pre-call breakpoint at `VanguardGame+0x278E989` / RVA `0x0278E989`;
- full XMM0–XMM5 and caller GPR/stack dump before entering `0x14278F210`;
- guide that pairs this with the existing native DIB capture breakpoint at `VanguardGame+0x279514A`.

The exact capture procedure is documented in `inputs/reports/face_resampler_call_boundary_capture_guide_2026-12-30.md`. This is tooling, not runtime evidence. Next gate: produce a same-invocation register log and raw DIB from the exact executable, then validate the mode-1/5 reference. Other modes and the Act28 blink/lip consumer remain separate open questions.


## 2026-12-30 — call-boundary capture completeness correction

VBRBC's `capture_face_resampler_inputs_here.wds` now records every x64 GPR (RAX–R15), full XMM0–XMM5, raw caller-stack qwords and a separate symbolized stack view before the call to `0x14278F210`. The EsVb technical note was synchronized. Source blobs were re-read from GitHub and checked for all required register/stack commands.

This closes only a capture-tool completeness issue. There is still no live WinDbg capture, no matched native DIB, and no pixel-diff result. The next acceptance gate remains one exact-binary, same-invocation input+DIB capture followed by the reference comparison; alternate mode paths and the Act28 blink/lip consumer remain separate.

VBRBC commits: `a286fa819e54a5568708795ad08b2bc2ec0fd7be`, `b515c291d0055f9061c4e6893050e9057d49db7f`, `4441718dfe3143909600948f7c54c360b5d89022`. EsVb note commit: `a6b1cce39cd6d587804e254a21651beba4dc2dde`.


## Capture script regression guard — 2026-12-30

- Corrected the symbolized-stack separator in `capture_face_resampler_inputs_here.wds` to use the WinDbg `$$` comment syntax; re-fetched source confirms no malformed single-dollar comment lines.
- VBRBC correction commit: `1d093d3ea1113e9e5d5c6d21efdc3a5310ea04b3` (blob `1c983ba24dd35195342581393fe8ffa3aa78ac87`).
- Added a push-triggered contract check in `act28-state-model.yml` for every GPR, XMM0–XMM5, raw/symbolized stack commands, call instruction and comment syntax. Workflow commit: `ef29fcecc235d3127cc19ac716710d1a72166ea5`; run `52682742110` ended before runner allocation (`runner_id=0`, empty runner name, `steps=[]`); this is an infrastructure failure, not a code-level failure or a PASS.
- This validates capture-script content only. It does not execute WinDbg or produce live XMM/DIB data.

**Current gate remains:** a same-invocation call-input log and native DIB from the exact-hash Remade executable, followed by the mode-1/5 reference render and pixel comparison.