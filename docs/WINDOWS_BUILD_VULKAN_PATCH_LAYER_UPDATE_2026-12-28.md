# Windows configure failure: safe upgrade of the previous Vulkan-FMV layer — 2026-12-28

## User-visible failure

CMake stopped in `ApplyExternalFMVVulkanPatch.cmake` before configure/generate or C++ build. The patcher reported all three owned target files as modified:

- `runtime/include/gpu_vk_renderer.h`
- `runtime/src/gpu_vk_renderer.c`
- `runtime/src/main.cpp`

This was not an unrelated source edit. Those files held the previously installed Vulkan-FMV layer. The current patch revision changed the Vulkan `main.cpp` hunk to publish `MDECDecodeSourceRange` / `FmvHdCaptureSource` before the shared FMV lookup. Consequently, reverse-checking only the new patch correctly failed against the old installed revision. The patcher knew how to tolerate the independent FMV + Controller modifications to `main.cpp`, but did not yet recognize its own previous Vulkan layer on the other two targets.

## Safe upgrade implementation

- Archived the exact prior patch as `patches/upstream/psxrecomp-external-fmv-vulkan-previous.patch`. Its pinned SHA-256 is `895822b007edc54d7600bde999989e2c19ee3c546617960dcee519a3ad9e211e`.
- The current patcher attempts an upgrade only when the modified target path set is exactly the three Vulkan allow-listed files and the complete archived patch passes `git apply --reverse --check`.
- It reverses only that verified prior patch, confirms the two Vulkan renderer files return to the pinned base content while allowing the checkout's CRLF/LF convention, and confirms the independent FMV + Controller markers remain in `main.cpp`.
- It then checks/applies the current patch and verifies the current reverse-check and `git diff --check`.
- If a renderer file contains an additional local code edit, it is not treated as an old patch layer. The previous patch is restored and the patcher refuses the update. The regression appends an unrelated edit, verifies the refusal and preservation, then removes only its fixture edit and verifies the normal upgrade path.

No PSXRecomp pin, Vulkan rendering code, MDEC validity guard, FMV LBA mapping, CUE/BIN file or CMake cache was changed to address this configure failure.

## Verification

Current branch: `feature/external-fmv-mp4`  
Current HEAD: `332e1d1cddb354f9da3428ae406f8ecacb4d9e5f`

GitHub Actions [run 52192813267](https://github.com/metastigma-translations/EsVb/actions/runs/52192813267) completed SUCCESS on this exact HEAD:

- Linux: 87 tests passed. The pinned-runtime integration applies Overlay → FMV → Controller → Vulkan and verifies repeat-configuration idempotence.
- Windows: 80 tests passed. The archived-patch digest and previous-layer upgrade/refusal regression passed; the complete PowerShell helper parser passed.

The failed user invocation stopped during CMake configure, before a new product build. **A fresh local configure/build/install after this repair has not yet been observed.**

## Next step

Rerun the same `02_GENERATE_GAME_C_AND_BUILD.bat` / Windows build helper against this branch. Retain the existing Ninja/CMake cache and generated C/overlay outputs. The expected patcher result is `upgraded previous version`, followed by the normal configure/build path. Do not mark the new executable installed until the helper confirms installation and the installed EXE hash matches the freshly built EXE.
