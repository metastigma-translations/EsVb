# Original Face selector runtime trace hook — 2026-12-30

## Confirmed function ABI

The Resource-3 image is loaded at 0x8006BDB8. At resource offset 0xE3E4, the function entry is 0x8007A19C. A fresh little-endian MIPS disassembly confirms:

- $a0 / gpr[4]: per-character object index.
- $a1 / gpr[5]: logical selector index.
- The manager pointer is loaded from guest global 0x80086148.
- Per-character object base is manager + 0x4D48 + index * 0x5C00.
- The selector descriptor is at object +0x1C00.
- The native code reads a BE16 relative offset from descriptor + selector*2; it swaps the halfword, sign-extends it, then reads the frame-slot byte at descriptor + offset.
- The selected Face pack is at object +0x2C00. The native call to 0x80081E1C forwards the pack pointer in $a0, slot byte in $a1, and character index in $a2.
- The selected Face index is stored at object +0x22CE as a signed halfword (LH / SH confirmed in other Resource-3 paths).

The 50 paired resources and all 3,400 selector entries were independently checked against the exact Japanese EPICA SHA-256. The observed descriptor-offset range is 0x0088..0x065B; all values resolve to frame slots 0..5.

## Implemented diagnostic hook

src/face_trace_plugin.cpp registers a function-entry callback at 0x8007A19C under optional plugin id esvb.face-trace. It:

1. Reads $a0 and $a1 without changing the CPU.
2. Bounds-checks the manager and character object in PS1 main RAM.
3. Resolves the selector's BE16 offset exactly as the MIPS routine does.
4. Reads the selected Face slot and current +0x22CE Face index.
5. Stores the last 128 records in a mutex-protected host-side ring.
6. Exposes esvb_face_trace through the trusted-plugin debug command API.

It uses only psx_mod_read_* and psx_mod_counter_add; it does not write CPU registers, guest RAM, VRAM, draw packets or animation state. The optional package is disabled by default.

The pinned runtime overlay loader checks psx_mod_function_entry_has_hook() and routes an active hooked entry away from a cached native overlay shard, so a prebuilt static shard cannot silently bypass this observer. The interpreter then runs the original function with the hook at its entry. The address is also listed in game.toml so overlay generation carries the same function-entry instrumentation contract.

## Build and use

- Root CMake compiles src/face_trace_plugin.cpp through the framework's EXTRAS_SOURCES.
- game.toml lists 0x8007A19C under mod_function_entry_funcs.
- The title-local package appears as Original Face Frame Trace in Mods, disabled by default.
- Enable it together with the framework's TCP Debug Server package.
- Query the local server with {"cmd":"mod_cmd","name":"esvb_face_trace","args":"12"}. The reply returns up to 12 recent entries; the in-process ring retains 128.
- {"cmd":"mod_counters"} provides total/valid calls and per-slot totals.

## Tests and verification boundary

The local C++11 harness passes with Clang using -Wall -Wextra -Werror. It verifies plugin registration, the selector byte swap and slot resolution, resource-ID derivation, out-of-range selector rejection, and that the observer leaves CPU registers and simulated guest RAM unchanged. A matching GitHub Actions workflow runs that same harness on push/PR.

This is source and host-harness validation, not a full EsVb Windows build or in-game capture. The actual mod still needs to be enabled in the built executable and queried during gameplay with the TCP Debug Server enabled. No native DIB equality or HD replacement is claimed.

## Next step

Capture live traces for more than one character and multiple logical selectors. Correlate slot changes with the actual 0x80081E1C uploads and presentation cadence. Then attach the HD expression renderer to the verified frame selection rather than introducing an independent timer.

 
## Confirmed original VRAM upload geometry — 2026-12-30

A fresh disassembly around Resource-3 entry 0x8007A19C and helper 0x80081E1C resolves the upload path:

- 0x8007A19C explicitly copies its original $a0 character index to $a2 before calling 0x80081E1C. The helper uses this argument only as a zero/nonzero placement selector.
- Character index 0 uses the indexed frame rectangle (x=0x388, y=0xC8, w=0x14 VRAM words, h=0x30 rows) and palette rectangle (x=0x380, y=0xF8, w=0x20 words, h=1).
- Any nonzero character index uses frame x=0x39C and palette x=0x3A0; the other rectangle dimensions remain unchanged. These are two VRAM placement lanes; do not infer actor names or left/right semantics from the branch alone.
- The frame block offset is read from the Face pack's offset table at 2 + 2*slot, and the compressed bytes are passed to main-EXE function 0x80015770. The decoded output is staged at manager+0x4D58C or manager+0x4DD0C, alternating by the flag at 0x80085EB4 (the flag is XORed with 1 after choosing the buffer). These are two 0x780-byte staging buffers, not two expression states.
- The subsequent LoadImage at 0x80031348 uploads the staged frame. A second LoadImage uploads the palette from the pack's first offset (0x10) using the lane-specific palette rectangle.

The trace command now prints lane=0|1 plus both exact VRAM rectangles. The host test checks both index-zero and nonzero placement branches. This remains source-disassembly plus host-harness verification; no live game capture or pixel-equality result is claimed.


## Independent decoder-entry cross-check — 2026-12-30

The plugin now registers a second read-only function-entry callback at Resource-3 address 0x80081E1C. Its verified ABI is a0=Face pack pointer, a1=resolved frame slot and a2=character index. The hook reconstructs the per-character base from the global manager and index, checks that a0 equals character+0x2C00, reads the current Face index, and records the actual slot/lane passed into the decoder/upload helper.

The command emits adjacent SELECT and UPLOAD event lines. This lets a live trace compare the selector table's result with the helper's actual arguments, instead of trusting only the duplicated observer calculation. It also exposes a separate upload counter set. The test harness calls both entries for index 0 and index 2 and verifies that the observed pack, slot and VRAM lane agree while CPU registers and guest RAM remain unchanged.

game.toml now opts in both function entries (0x8007A19C and 0x80081E1C). This is still a host-harness and disassembly checkpoint; no actual gameplay capture or GPU scanout sample is claimed.


## Actual LoadImage transfer observation — 2026-12-30

The original Face helper calls main-EXE function 0x80031348 twice. Its MIPS entry saves a0 as the RECT pointer and a1 as the source pointer before dispatching the upload request. The plugin now registers a third read-only callback at that function entry.

On entry to 0x80081E1C, the plugin snapshots the source-buffer choice implied by global toggle 0x80085EB4:
- flag 0 -> manager + 0x4D58C;
- flag 1 -> manager + 0x4DD0C.
The helper toggles the flag after selecting its 0x780-byte staging buffer. The pending trace also records the palette source as FacePack + 0x10 and the lane-specific frame/palette X coordinates.

At LoadImage entry, the callback only records a transfer when both the source pointer and all four RECT fields match the pending Face operation:
- FRAME: lane-specific X, Y=0xC8, W=0x14, H=0x30, source is the expected ping-pong staging buffer.
- CLUT: lane-specific X, Y=0xF8, W=0x20, H=1, source is FacePack+0x10.

A non-matching RECT with one of the pending source pointers increments a mismatch counter; unrelated LoadImage calls are ignored. The pending Face context is cleared after the matching CLUT transfer. The host regression harness exercises both lanes and both staging buffers and verifies the event sequence SELECT -> UPLOAD -> FRAME -> CLUT, with no CPU-register or guest-RAM mutation.

game.toml now lists all three opt-in function entries: 0x8007A19C, 0x80081E1C and 0x80031348. This confirms the arguments handed to LoadImage at the host-hook boundary; it is not yet a capture of GPU completion, VRAM contents after the transfer, present/scanout timing, or HD replacement output.


### CI confirmation — 2026-12-30

- Face trace workflow run #8 (source commit 814fd261fc4600517cbb8d758d7200c83da482a8) completed success.
- Face trace workflow run #9 (test commit 554ecb0b5e63d80f99d7b39eb96c4cfa3b2aef02) completed success. The job step "Compile and run the read-only hook harness" passed.
- The checked GitHub blobs include the three callbacks at 0x8007A19C, 0x80081E1C and 0x80031348; game.toml opts in all three. Test coverage includes both lanes, both 0x780-byte staging buffers, expected frame/CLUT RECTs, source pointers, event order and read-only state checks.
- This remains an automated host harness. No Windows runtime build, in-game mod activation, live game trace, GPU VRAM readback or scanout capture is claimed.


## Face-to-DuckStation dump correlation tool — 2026-12-30

Added tools/port/correlate_face_texture_dumps.py. It decodes the original EPICA FaceNN packs, accepts the native 20x48-word P8/STP8 upload family, parses the runtime texture/palette hash and crop from the DuckStation filename, then exact-compares RGBA pixels using the original 32-word RGB555 palette. It supports partial draw crops and the force-alpha capture option; it does not invent or recalculate texture keys.

Default EsVb capture folder: mods/texture-packs/SLPS-01465/dumps beside EsVb.exe. See docs/FACE_TEXTURE_DUMP_CORRELATION_2026-12-30.md for capture and invocation steps. Correlator CI run #2 passed. Live dump correlation remains pending.
