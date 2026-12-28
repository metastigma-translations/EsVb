# STELLA MP4 source timeline and guest display cadence — 2026-12-28

## Confirmed source facts

The first built-in movie (55409) contains 1,380 MP4 video frames. MediaInfo reports AVC at 15.000 FPS (VFR range 14.927–15.148) and a duration of about 92 seconds. The original game stream also contains 1,380 MDEC frames, but presents those frames at the 15/2 (7.5 FPS) guest cadence.

These are two different clocks:

- Encoded MP4 source cadence: approximately 15 frames per second, or 66.7 ms per frame.
- Guest presentation cadence: 7.5 frames per second, or 133.3 ms per MDEC frame.

The MP4 is not missing half of its video. Its ~92-second source timeline is correct for 1,380 frames at 15 FPS. The game takes about 184 seconds to present those same 1,380 frame ordinals because each decoded MP4 image is held for one guest frame interval.

## Confirmed old mapping defect

The previous provider calculated MP4 target PTS directly from the index's guest FPS:

target_pts = frame_ordinal × 10,000,000 × fps_den / fps_num

For the STELLA header 15/2 this advanced the MP4 reader by 133.3 ms per ordinal, even though the MP4 source advances by about 66.7 ms per encoded frame. The reader therefore consumed the source at twice the intended rate and reached the end around guest frame 690, halfway through the 1,380-frame stream.

Do not change the guest header away from 15/2 to compensate. It describes the game's display cadence; it is not the MP4's encoded frame rate. Retiming the MP4 container to 7.5 FPS is also not a valid workaround.

## Additional seek defect found in the trace

The provider also accepted the first sample satisfying only sample_time >= target_pts. The trace shows requests where the target was around 4.1 seconds but the selected sample timestamp was 12.466 seconds, followed by many requests returning that same timestamp. A frame many seconds later than requested was incorrectly counted as a successful decode.

The updated provider derives target PTS from the MP4's probed first-sample timestamp, presentation duration, and expected frame count. It flushes queued samples before seeking, rejects a seek result more than two source-frame intervals (with a 100 ms floor) after the requested timestamp, and reopens/decodes sequentially from the beginning instead of presenting a grossly late sample.

## Startup AAC preflight

The previous preload decoded 4,060,022 AAC output frames while the XA source span required 8,114,400 frames, then discarded the short AAC track and used native XA. The provider now compares the audio presentation duration with the duration required by the XA sector count before decoding PCM. A track more than one XA sector shorter is rejected immediately and native XA is retained.

This avoids the known unnecessary full-track decode. The trace has no wall-clock stage timings, so the exact contribution of this work to the user's initial visible delay is not measured.

## Runtime acceptance status — 2026-12-28

**Closed for the original 15 FPS playback mode:** the user has now tested the build in-game and confirmed that the movie plays. The previously reported accelerated playback / premature return to native video is no longer an open issue for this 15 FPS path. The last FMV-side code checkpoint before controller hotplug work is commit `3def4a57dbbfd8407f817f5dcd7092cb54bc452a` (`revert(fmv): drop worker and FIFO experiments after CFR playback fix`); the subsequent controller work did not reopen or change the FMV timeline.

**Still open:** the game runtime has not yet been tested at **30 FPS** or **60 FPS** while playing the 15 FPS source FMV. These are runtime frame-rate modes, not a change to the MP4's encoded source cadence. Do not treat the 15 FPS acceptance as proof for those modes. Broader acceptance items (other movie streams, full A/V sync, and pause/skip/stop/restore lifecycle) remain separate unless independently verified.

## Validation boundary

The source-level mapping and provider corrections are retained. The user's in-game result now closes the original 15 FPS playback issue; the remaining validation scope is explicitly limited to 30/60 FPS and the separate stream/lifecycle acceptance items above.
