# External FMV Vulkan patch baseline audit — 2026-12-28

## Confirmed failure boundary

The user's Windows configure reaches the Vulkan-specific patch only after the external-FMV patcher reports `already applied (controller patch layered)`. Configure then stops in `ApplyExternalFMVVulkanPatch.cmake`, before compilation, because `git apply --check` rejects:

- `runtime/src/gpu_vk_renderer.c` at patch line 1;
- `runtime/src/main.cpp` at patch line 11581.

The pinned PSXRecomp revision reported by the build is the expected
`b55dd44151ba76cc5c2d8ba8ee32cec34e527300`. This is a patch-baseline/application failure, not a compiler or linker failure.

## Exact source mismatches found in the pinned source

### `runtime/src/gpu_vk_renderer.c`

The pinned file starts with a 19-line explanatory comment. Its first include,
`#include "gpu.h"`, is at line 20. The archived Vulkan-FMV patch places the
corresponding hunk at `@@ -1,4 +1,5 @@`, so its line coordinate is not based on
this pinned file layout.

The real Vulkan implementation of `vk_renderer_shutdown()` starts at line
1447. Before `pp_destroy_all()`, the pinned function already contains:

```c
    if (!s_dev) return;
    p_vkDeviceWaitIdle(s_dev);
```

The current Vulkan-FMV shutdown hunk expects `pp_destroy_all()` immediately
after the function opening and does not model those two existing lines. Merely
changing the hunk line number cannot make that hunk apply; the hunk body must be
rebased against the pinned shutdown sequence while preserving the device-wait
and no-device cleanup semantics.

Other Vulkan-renderer hunk coordinates also differ from their exact context
locations in the pinned source and must be re-based as a set, not just the first
reported hunk.

### `runtime/src/main.cpp`

The Vulkan-FMV patch's main hunk is authored at `@@ -11581,24 +11581,37 @@`,
but its first context line occurs at pinned source line 11578. Before this
hunk, the already-applied FMV patch adds six net lines to `main.cpp`, and the
Controller CMake layer adds 41 net lines before this location (the filter,
no-device, and controller-open diagnostic replacements). Therefore the
layered-file location is not the original patch coordinate. The corrected
Vulkan hunk must be based on the actual post-FMV + post-Controller position and
must continue to change only the Vulkan presentation branch.

## Safe repair requirements

1. Rebase all Vulkan patch hunks against PSXRecomp pin
   `b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.
2. Rebase the `main.cpp` hunk against the exact output of the existing FMV
   patch followed by `ApplyControllerInputPatch.cmake`.
3. Make the shutdown hunk account for the pinned early-return and device-idle
   lines, releasing FMV resources safely even when the Vulkan device is absent.
4. Add an integration regression that copies the three pinned target files,
   applies the FMV main.cpp layer and Controller CMake layer, then verifies
   Vulkan patch dry-run, application, and reverse-check.
5. Update the Vulkan patch digest and verify the full CMake patch sequence twice
   for idempotence.

## Validation boundary

At the time of this note, the above source mismatches are confirmed by the
pinned GitHub source and the user's CMake error log. The repair, regression
suite, full Windows configure, and full EsVb.exe build are not yet verified.
No local PSXRecomp files, CMake cache, generated game C, or CUE/BIN files were
modified during this audit.
