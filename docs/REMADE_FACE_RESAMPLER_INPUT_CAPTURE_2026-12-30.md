# Capture the actual Remade Face resampler inputs — 2026-12-30

## Why this capture is needed

The exact Remade executable used for this analysis has SHA-256:

\`b00c052b5a68b5aae679e635230d7884d3ce7a947afdb32c2ecd0e3331b8e469\`.

At the common mode-1/5 resampler (VA 0x14278F210), the horizontal loop takes its starting column from the low DWORD of XMM1 and its end column from the low DWORD of XMM3. The other DWORD in each packed XMM register supplies the row bounds. The row-slope input is read from XMM0.

The caller reaches the resampler at VA 0x14278E989, after calls to CreateDIBSection (0x14278E945) and GdiFlush (0x14278E963). It does not reload XMM0/XMM1/XMM3 immediately before the call. Under Windows x64 these are volatile across calls, so the earlier PXOR XMM0 is not evidence that the callee receives zero. The actual register values must be captured at the call boundary.

## Capture

1. Run the exact executable above and verify its SHA-256. A different binary must be logged with its own hash and not labelled as this build.
2. Attach 64-bit WinDbg.
3. Load \`tools/port/windbg/set_face_resampler_input_breakpoint.wds\`. It sets a deferred breakpoint at RVA 0x0278E989.
4. Reproduce the portrait operation until WinDbg stops at the call instruction to 0x14278F210.
5. While stopped, load \`tools/port/windbg/dump_face_resampler_inputs_here.wds\`.
6. The script writes \`C:\\VBRBC_Capture\\face_resampler_inputs.log\`. Preserve the WinDbg transcript and record the portrait fingerprint/ordinal, transform mode, source pack, and exact EXE SHA-256.

The dump includes:
- RCX, EDX, R8D, R9D and outgoing stack args at +0x20/+0x28;
- XMM0, the row-slope input consumed by the vertical formula;
- XMM1, whose low DWORD is the loop's left X bound and whose selected upper DWORD is a row bound;
- XMM3, whose low DWORD is the loop's right X bound and whose selected upper DWORD is the other row bound.

## How to interpret it

The common mode-1/5 inner loop is now statically confirmed to use the same integer X for both source-row reads and the destination store. This capture resolves the dynamic rectangle values and row-slope input; it does not change the established fact that the loop is vertically resampling only.

Do not infer a DIB size or a semantic profile from these registers alone. The parent renderer still has profile setup, alternate mode branches, ordered composition and full-image assembly to complete. Keep the captured values tied to the exact fingerprint/ordinal/mode so they can be compared with the native DIB at RVA 0x0279514A.

This is a capture aid, not a result: no live WinDbg values have been recorded in Git yet.
