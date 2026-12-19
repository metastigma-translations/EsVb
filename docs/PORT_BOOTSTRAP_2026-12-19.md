# Native port bootstrap — 2026-12-19

## Scope

This is the first game-project layer for the native PS1 static-recompilation port. It does not replace the translation workflow, patch the reference binary, or include proprietary game/BIOS data. The original PS-X EXE is an ignored local input under inputs/.

## Confirmed original inputs

Source: Epica Stella (Japan).zip from the user's Library. The ZIP contains four extracted files (SLPS_014.65, EPICA.BIN, STELLA.XA, SYSTEM.CNF); it is not a sector-accurate BIN/CUE disc image.

| Input | Size | SHA-256 |
|---|---:|---|
| SLPS_014.65 | 346,112 | c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a |
| EPICA.BIN | 46,120,960 | cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e |
| STELLA.XA | 189,338,396 | ce5e6ee801a40b1fc9c38bc3a53f3d2e84467e49ec1a22f5554bab1fee583c19 |
| SYSTEM.CNF | 68 | fd8824d670a3d4585ef027e048e09286404903e8133268c2f34af34d10214bc8 |

SYSTEM.CNF identifies cdrom:\\SLPS_014.65;1. The executable header independently confirms:

| PS-X EXE field | Value | Evidence |
|---|---:|---|
| Load address | 0x80010000 | header offset 0x18 |
| Entry PC | 0x80042D24 | header offset 0x10, also SYSTEM.CNF boot target |
| Loaded text size | 0x00054000 | header offset 0x1C |
| Header stack base | 0x801FFFF0 | header offset 0x30 |

SYSTEM.CNF contains STACK=801fff00, while the PS-X EXE header stack field at offset 0x30 is 0x801FFFF0. These values serve different startup stages. With the configured bios_hle=false path, the runtime begins at the BIOS reset vector 0xBFC00000; the BIOS parses SYSTEM.CNF and passes 0x801FFF00 as the BOOT executable's initial stack. The game's BootEntry then overwrites $sp with 0x801FFFF8 at 0x80042D5C. Therefore game.toml correctly uses stack_base = 0x801FFF00; do not replace it with the EXE header value. See BOOT_SP_TRACE_2026-12-19.md for the instruction-level trace.

## Framework and first-pass function seeds

- Framework: RetroPortingToolKit/psxrecomp, pinned to exact commit b55dd44151ba76cc5c2d8ba8ee32cec34e527300 (the revision already recorded in PSXRECOMP_REFERENCE.md; the repository has since moved from Alexbeav to RetroPortingToolKit).
- Initial project uses the framework runtime/runtime.cmake and psxrecomp_add_game_runtime; optional launcher UI, netplay and rewind are disabled.
- tools/port/generate_seeds.py scans the loaded EXE image in four-byte steps and writes seeds/ghidra_funcs.txt: 663 unique in-range direct JAL targets plus the entry PC, 664 first-pass seeds total. This exact output was generated and checked locally. The seed file is derived and Git-ignored; regenerate it after cloning. This is a seed set, not a proof of 664 function boundaries; indirect dispatches and non-JAL entry points remain to be discovered.
- symbols.toml labels only functions that already have direct instruction-level evidence. emit=false is retained for every function; no host hook or override is claimed.
- The seed scanner has 3 passing unit tests for unique in-range JAL targets, invalid EXE rejection and reproducible output.

## Overlay strategy

The main EXE is the static Tier-1 input. EPICA resources loaded into reused RAM windows are not part of the main EXE text image. The first run should keep PSXRecomp's runtime overlay capture/cache enabled and let uncovered runtime-loaded code fall back to the framework's interpreter until the exact loaded bytes and executed ranges are captured. The already documented Resource-1 overlay base 0x8006BDB8 is a candidate mapping to validate against runtime capture; it is not yet a complete overlay recipe.

## Build prerequisites and current limit

1. Put the original SLPS_014.65 at inputs/SLPS_014.65 locally. Keep EPICA.BIN and STELLA.XA alongside it for subsequent asset/overlay work; inputs/ is Git-ignored.
2. Generate the seed list: py -3 tools/port/generate_seeds.py. The script checks the reference EXE SHA-256 and header before writing.
3. Initialize the pinned framework: git submodule update --init --recursive.
4. Build the framework recompiler, generate the game C from game.toml, regenerate the bundled OpenBIOS backend, and configure/build the root game runtime as described in the pinned framework docs/BUILDING.md and docs/GAME_PROJECT_SETUP.md.
5. Runtime playback still requires a sector-accurate legal disc image (.cue + associated data/audio tracks). The available ZIP contains extracted files only, so no successful boot or gameplay claim is made from this bootstrap.

No translation tool, original EXE, EPICA resource, XA file, texture, font, or user ZIP was modified. Only the native-port project scaffolding and its first-pass input/seed metadata are added.


See the detailed runtime/entry-code stack and heap trace in [BOOT_SP_TRACE_2026-12-19.md](BOOT_SP_TRACE_2026-12-19.md).
