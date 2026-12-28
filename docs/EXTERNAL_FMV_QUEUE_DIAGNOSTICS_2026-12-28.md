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

## Status

- **Confirmed:** the pinned image worker, slot states, LBA/signature recognition,
  fallback-to-previous-frame behaviour, and uncounted native fallback on an
  empty/not-ready external slot.
- **Not implemented:** the additional diagnostic counters and FFmpeg backend.
- **Next FMV action:** instrument and test the fallback categories first. Do
  not claim that a decoder replacement fixes the stutter until the underflow
  counters show the change.
- This FMV work remains separate from the roadmap's active P0 widescreen task.
