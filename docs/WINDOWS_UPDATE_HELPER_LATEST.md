# EsVb Windows Build Helper — fresh bootstrap

The portable `EsVb-Windows-x64` directory is the only required user-provided
folder. The helper derives a sibling source checkout named
`EsVb-indexless-build-src`; it clones `feature/external-fmv-mp4` recursively
when the checkout is absent. No user-specific drive letter or absolute path is
required.

The helper validates the local CUE and its FILE tracks, resolves Python 3.11+
(or installs isolated CPython 3.14.11 using the signed Python installer), then
runs the pinned PSXRecomp CLI:

- `generate` extracts the boot executable from the disc when the portable
  package does not contain `inputs/SLPS_014.65`, builds the recompiler emitters,
  and generates the game's C shards.
- `rebuild` fetches/activates `cmake-clang-v1` when needed and builds the
  `psx-runtime` target with the CLI's production Release/LTO settings and PGO
  disabled.

A CMake cache is **not downloaded**. If the selected build directory has no
`CMakeCache.txt`, CMake configures a new Ninja Release build there. If a valid
cache already exists, the CLI reuses it. The helper does not delete cache files,
perform `git reset` / `git clean`, or overwrite a non-empty non-Git directory.

Static EPICA overlay C is optional. When it is absent, CMake reports the
existing dirty-RAM interpreter fallback; the helper does not create placeholder
overlay sources.

The portable executable is replaced only after PE32+ AMD64, GUI subsystem and
Media Foundation import checks pass. The previous executable is backed up,
only `mods/bundled` is updated, the user's installed mods and settings remain,
and CUE/BIN tracks are excluded from the generated ZIP.
