# Vulkan runtime validation — 2026-12-27

**Status: CONFIRMED BY USER — Vulkan launches and works in the installed Windows x64 build.**

## Build provenance

- Source branch: `feature/external-fmv-mp4`.
- Source/helper revision used by the build: `b11e965d49121b92859e2f7f3a4e27ae5b4204f4`.
- Windows helper completed generation and the full 313-step product build successfully.
- CMake configured the product with `PSX_ENABLE_VULKAN=ON`; Vulkan SDK 1.4.370.0 and `glslc` were detected, and embedded SPIR-V shaders were generated.
- The helper verified the portable dependency closure and passed its isolated Windows loader test.
- Installed executable SHA-256: `9d0e8a8a7391df546d6a508b0c14dc1392b0d632285a7a2fd905bd68649c72d4`.

## Runtime confirmation

After installation, the user launched `EsVb.exe`, selected Vulkan in the launcher, and confirmed: **Vulkan works**. This upgrades the prior status from build-time/backend verification to a successful user-confirmed runtime test.

The portable `game.toml` was preserved and validated by the helper: exactly one `[video]` table, `offer_vulkan=true`, and `renderer="opengl"` as the safe default. Vulkan is offered by the launcher and was tested by selecting it there.

## Scope

- Confirmed: the installed executable starts with Vulkan selected and the user reports that Vulkan works.
- Not claimed by this check: exhaustive GPU/driver compatibility, long-duration stability, every display mode, or performance benchmarking.
- FMV/MP4 replacement acceptance remains a separate test track. This Vulkan confirmation does not close the outstanding FMV provenance/playback checks.

## Reproduction reference

Build log supplied by the user on 2026-12-27 records:
- helper fast-forward to `b11e965d49121b92859e2f7f3a4e27ae5b4204f4`;
- `PSX_ENABLE_VULKAN=ON` and successful SPIR-V generation;
- `GENERATION AND BUILD SUCCESS`;
- installation of the executable with the SHA-256 listed above;
- TOML validation with one `[video]` table and `offer_vulkan=true`.

The final runtime confirmation was supplied by the user after launching that executable and selecting Vulkan.
