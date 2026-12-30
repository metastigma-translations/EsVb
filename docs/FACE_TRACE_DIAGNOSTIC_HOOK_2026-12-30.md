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
