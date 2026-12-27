# Windows portable install stopped by inline Python argument quoting — 2026-12-28

## Confirmed build result

The user's latest Windows run completed:
- CMake/Ninja built `main.cpp.obj` and linked `EsVb.exe`.
- Runtime DLL staging completed; the manifest reported zero non-system DLLs (static runtime).
- The Vulkan backend check passed, and the isolated Windows loader test passed.
- The build's execution sidecar and 14-package bundled-mod catalogue were staged.

## Exact installation failure

The helper entered `Install-BuiltProduct`, backed up the prior package executable as `EsVb.exe.backup-20261228-023720-446`, backed up the existing `game.toml`, preserved it, and wrote the normalized single-`[video]` config. Before it copies the new executable to `GAME\\EsVb.exe`, it calls Python with a `-c` source string containing Python double-quoted literals.

The actual Windows transcript shows those quotes stripped by native argument forwarding:
`read_text(encoding=utf-8-sig)` and `print(TOML syntax OK)`.
Python consequently raised a syntax error. This failure is in the helper's command-line transport, not proof that the normalized TOML is malformed.

The old portable EXE had already been backed up. The installation order places the new EXE copy after TOML validation, so the new build remained in `build-indexless-win64\\EsVb.exe` and the existing GAME executable was not replaced.

## Repair

The helper now invokes a dedicated `validate_portable_toml.py` file by path. The validator opens the config in binary mode and uses Python 3.11+ `tomllib`; it reports a clear parse error and nonzero exit on invalid TOML. Regression coverage checks valid TOML, duplicate-table rejection, and that the installer uses the script path instead of inline `-c`. The shipped SHA256 manifest and README are updated.

## Remaining verification

Windows CI must pass before the user is asked to run the helper again. The next helper run should reuse CMake/Ninja outputs and proceed through installation; full portable installation is not complete until the new EXE hash matches the linked build artifact in GAME.
