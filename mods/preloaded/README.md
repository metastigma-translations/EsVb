# Title-local mod packages

Add EsVb-specific packages below `packages/<package-id>/<version>/manifest.toml`.
The PSXRecomp build stages these together with framework-owned packages into
the executable's `mods/bundled` catalog. Do not copy packages to the build
output manually; CMake owns that staging step.

Framework packages such as Internal Resolution and PGXP remain upstream-owned
and should be configured through the Mods page rather than forked here.
