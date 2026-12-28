# External FMV queue fallback diagnostics — 2026-12-28

## Scope and pinned source

This audit is against the project's pinned PSXRecomp submodule revision
`b55dd44151ba76cc5c2d8ba8ee32cec34e527300`, specifically
`runtime/src/gpu_fmv_hd.c` and `runtime/include/gpu_fmv_hd.h`.

The pinned `gpu_fmv_hd` implementation is a frame-image replacement presenter.
Its worker opens numbered `frames/NNNNNN.jpg` files (falling back to PNG),
decodes them through stb_image, and publishes RGBA images into a 32-slot ring.
The presenter keeps the guest-cycle / CD stream-generation / SetLoc-LBA /
delivered-LBA / MDEC-decode-ordinal contract. It is not an MP4 decoder API and
does not contain FFmpeg or Media Foundation integration.

## Confirmed fallback behaviour

The current lookup path has two different kinds of failure:

1. **Recognition miss.** The presented native MDEC image cannot be matched
   against a movie signature for the current delivered-LBA interval. The code
   increments `s_misses`, resets movie tracking, and returns the native image.
2. **External-frame not ready.** A native frame was successfully matched to a
   source frame, but the corresponding decoded image slot is not in state
   `2 = ready`. The presenter then searches backward for a previously decoded
   image, within a limit of `sub * 2` frames. If it finds one, that older image
   is displayed. If it finds none, the lookup returns `0` and the renderer
   displays the native MDEC image.

Only case 1 increments `s_misses`. Case 2 can therefore produce visible
native-video fallback or a stale repeated external frame while the existing
`misses` counter remains unchanged.

The worker slot states are `1 = requested`, `4 = in progress`,
`2 = ready`, and `3 = failed`. The public stats/debug JSON exposes queries,
HD frames, recognition misses and timeline identity, but it does not expose
queue occupancy, decode failure counts, exact-frame readiness, backward-frame
fallbacks, or native fallback caused by an underflow.

## Consequence for backend evaluation

Changing the decoder (for example, Media Foundation to FFmpeg) before measuring
case 2 would not isolate the cause. The existing diagnostic can report no
recognition misses while the external frame decoder is late or has failed.

The next diagnostic change must preserve the existing public presentation
contract and add separate counters for at least:

- native signature/LBA recognition misses;
- exact requested external frame ready and presented;
- previous external frame reused because the exact frame was late;
- native MDEC fallback because no acceptable external frame was ready;
- frame decode/file failure;
- frame request dropped because no ring slot was available.

Also expose a snapshot of requested / in-progress / ready / failed slots and
the current requested movie/frame. Update worker-owned counters under the
existing mutex, and keep presentation-thread counters on the presenter thread.
Do not infer underflow from FPS or from the current `misses` value.

## Fair MF-versus-FFmpeg comparison

After the fallback counters exist, compare both backends using the same MP4,
clip-to-LBA/source-frame mapping, presentation interface, ring budget, and
guest timeline. Record decoded-frame PTS/order, decode latency, queue depth,
exact-frame underflows, previous-frame reuse, native fallbacks, and recognition
misses separately. Keep the existing MDEC/LBA/signature matching unchanged
during this comparison.

FFmpeg should initially be a second in-process frame-source backend, not a
replacement for the guest-timeline presenter. Its decode context should be
driven by a controlled worker and publish bounded frames to the same selection
path. MP4 PTS must be retained for diagnostics and mapped explicitly to source
frame identity; host wall-clock time must not become the playback clock.

## Implemented diagnostic instrumentation — 2026-12-28

The diagnostic instrumentation is now implemented through
`tools/port/apply_fmv_diagnostics_patch.py`. The EsVb root CMake build applies
it through `cmake/ApplyFmvDiagnosticsPatch.cmake` before including the pinned
runtime project. The patcher refuses a different PSXRecomp revision, refuses
overlapping local changes to its two target files, and is idempotent.

The runtime debug JSON now reports these cumulative counters:

- `exact_ready`: the requested external slot was ready;
- `previous_reuses`: the requested slot was not ready and an older decoded
  slot was selected;
- `native_underflows`: no usable external slot was available, so the caller
  must keep the native MDEC image;
- `decode_failures`: a worker could not read/decode an external frame;
- `request_drops`: a new worker request could not claim a ring slot;
- `copy_failures`: the presenter could not allocate its held-frame copy.

It also reports the current slot counts (`queue_requested`,
`queue_decoding`, `queue_ready`, `queue_failed`) and `target_frame`.
The original `misses` statistic remains the native signature/LBA recognition
miss counter; it must not be interpreted as a complete external-frame
underflow count.

### Verification

GitHub Actions workflow
[`EsVb external FMV queue diagnostics`](https://github.com/metastigma-translations/EsVb/actions/runs/52223812420)
completed successfully on 2026-12-28:

- exact recursive submodules checked out; pinned PSXRecomp revision verified;
- patcher passed Python syntax validation, applied successfully, and passed
  its second idempotence run;
- `git diff --check` passed;
- standalone pinned runtime CMake configure succeeded;
- `gpu_fmv_hd_test` compiled and linked;
- CTest: `1/1` passed, `100% tests passed`, total test time 0.09 seconds.

The FMV regression now asserts exact-slot readiness, a failed requested frame
falling back to the previous decoded image, and a failed first frame causing a
counted native underflow with a failed queue slot. Existing malformed-index,
worker lifecycle, guest-clock, seek/LBA mapping, state-load and rollback tests
remain in the same test executable.

### Remaining limits

- **Renderer scope:** at the pinned PSXRecomp revision, the actual
  `gpu_fmv_hd_lookup()` call is in `gpu_gl_renderer.c`; no equivalent call is
  present in `gpu_vk_renderer.c`. The existing debug-server `fmv_hd`
  command delegates to `gl_renderer_fmv_hd_debug_json()`. These counters
  therefore cover the OpenGL image-presenter route only. They do **not** prove
  anything about a Vulkan-side MP4 provider or a local EsVb patch that is not
  present in the pinned public tree.
- **Not implemented:** the FFmpeg MP4/H.264 + AAC backend. The currently
  compiled worker still reads numbered JPEG/PNG frames.
- **Not yet runtime-measured:** real-game underflow rates with the user's MP4
  clip, and a same-asset Media Foundation versus FFmpeg comparison.
- `request_drops` and `copy_failures` are exposed in telemetry but are not
  specifically forced by this regression test.
- No FPS, ring depth, worker count, guest-clock mapping, or MDEC presenter
  policy was changed by this patch.
- This FMV work remains separate from the roadmap's active P0 widescreen task.

## Status

- **Confirmed:** recognition misses and queue underflows are now instrumented
  as separate categories and the focused runtime regression passes.
- **Next FMV action:** first identify which renderer/provider actually
  handles the user's current MP4 path. If it is the pinned OpenGL image
  presenter, collect `fmv_hd` counters during the problematic movie. If it is
  Vulkan or a separate local Media Foundation patch, instrument that exact
  provider instead; do not treat the OpenGL counters above as evidence for it.
  Then compare MF and FFmpeg behind the same guest-timeline presenter.
