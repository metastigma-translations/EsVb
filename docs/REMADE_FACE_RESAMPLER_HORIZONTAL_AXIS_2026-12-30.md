# Remade Face resampler: horizontal axis and caller-register boundary — 2026-12-30

## Binary identity

The Remade executable used for this focused disassembly has SHA-256:

b00c052b5a68b5aae679e635230d7884d3ce7a947afdb32c2ecd0e3331b8e469

The inspected function is at VA 0x14278F210. Its common mode-1/5 per-pixel loop occupies code around 0x142790183..0x1427905xx. This is a source-assembly result for that exact executable, not a native DIB pixel comparison.

## Confirmed horizontal addressing in the common mode-1/5 loop

The function consumes two packed rectangle-like values from incoming SIMD registers:

- 0x14278FFBF: movd %xmm1, %r11d — low DWORD of XMM1.
- 0x14278FFC4: movd %xmm3, %ecx — low DWORD of XMM3.
- 0x14278FFCD: pshufd $0x55, %xmm1, %xmm0; 0x14278FFDC copies the selected DWORD to R14D.
- 0x14278FFD2: pshufd $0x55, %xmm3, %xmm0; 0x14278FFD7 copies the selected DWORD to R8D.

The loop initializes its current column from the low-XMM1 value:

- 0x1427901DD: movq %r11, %r10.
- At 0x1427902F5, it writes the result at output_row_base + R10*4.
- At 0x1427902F9, it increments R10; 0x1427902FC..2FF stops at the low-XMM3 bound.

For each output pixel, the recovered vertical sampler computes row0 and row1, then reads:

    0x1427904F3  EAX = source_stride * row0
    0x1427904F8  EAX += R10D
    0x142790505  source[row0 * stride + x]
    0x142790508  row1 = row0 + 1
    0x14279050A  EDX = source_stride * row1
    0x14279050D  EDX += R10D
    0x14279051D  source[row1 * stride + x]

Both source reads use the same current X (R10D), and the destination store also uses that same X. The fractional blend is between adjacent rows only. Therefore, this common mode-1/5 path performs vertical resampling without horizontal interpolation or X-coordinate warping inside the pixel loop. Horizontal coverage is a bounded integer-column range.

This finding is intentionally limited to the inspected common mode-1/5 loop. The alternate path beginning at 0x1427909D7 and other modes must be assessed separately before generalizing it to every transform mode.

## Important caller-register uncertainty

The outer caller at 0x14278E989 calls 0x14278F210. Immediately before that call it makes these API calls:

- 0x14278E945: IAT 0x1431A9B98, CreateDIBSection.
- 0x14278E963: IAT 0x1431A9C70, GdiFlush.
- 0x14278E995: IAT 0x1431A9BE8, SelectObject (after the resampler call).

The caller clears XMM0 at 0x14278E8DB, but does not reload XMM0, XMM1 or XMM3 immediately before 0x14278E989. The callee later reads:

- XMM0 at 0x14278FFA8 into the neutral row_slope_xmm0 value used by the vertical formula.
- XMM1/XMM3 as the packed column/row bounds described above.

Under the Windows x64 calling convention XMM0–XMM5 are volatile across calls. Consequently, the earlier PXOR XMM0 does not prove that the callee receives a zero row slope, and the initial XMM1/XMM3 values cannot be asserted from this static sequence. The imported GDI routines may leave useful values in practice, but that is a runtime observation, not an ABI guarantee. Capture XMM0/XMM1/XMM3 at the actual call boundary in WinDbg before assigning their values or semantic meaning.

## Consequence for the reference renderer

- Do not add a guessed horizontal interpolation stage.
- Preserve the exact X column through the common mode-1/5 per-pixel loop while blending the vertically adjacent source rows.
- Treat the incoming X bounds and row_slope_xmm0 as runtime-captured inputs until measured at the real call boundary.
- The complete image renderer is still open: profile selection/order, alternate mode branches, full-raster composition and native DIB equality have not been completed.

This closes one address-generation question in the common loop. It does not complete P2b or establish HD replacement acceptance.


## Remade resampler live-input capture prepared — 2026-12-30

- Added WinDbg breakpoint/dump scripts under tools/port/windbg for the call boundary at VA 0x14278E989 (RVA 0x0278E989), immediately before the call into 0x14278F210.
- The dump records RCX/EDX/R8D/R9D, outgoing stack args +0x20/+0x28 and XMM0/XMM1/XMM3. These are the exact inputs needed to resolve the vertical row-slope value and the packed source/output bounds after the preceding GDI API calls.
- Added docs/REMADE_FACE_RESAMPLER_INPUT_CAPTURE_2026-12-30.md. Scripts are capture instructions only; no live WinDbg values have been captured or checked into Git.
- Keep the existing finding bounded: same-X vertical interpolation is confirmed for the common mode-1/5 inner loop only. Alternate mode branches and whole-DIB composition remain open.


## WinDbg call-boundary capture tooling added in Remade source repo — 2026-12-30

The unresolved caller-register boundary now has an executable capture procedure in `metastigma-translations/VBRBC` (main):

- `inputs/tools/capture_face_resampler_set_breakpoint.wds` stops at `VanguardGame+0x278E989` (RVA `0x0278E989`), immediately before the CALL to VA `0x14278F210`.
- `inputs/tools/capture_face_resampler_inputs_here.wds` records full XMM0–XMM5, all x64 GPRs (RAX–R15), raw caller-stack qwords plus a symbolized view, and the call instruction before execution.
- `inputs/reports/face_resampler_call_boundary_capture_guide_2026-12-30.md` explains how to pair this log with the existing DIB breakpoint `VanguardGame+0x279514A` and preserve outputs from the same portrait invocation.

The scripts and guide are committed and verified in VBRBC/main: capture-script updates `a286fa819e54a5568708795ad08b2bc2ec0fd7be`, `4441718dfe3143909600948f7c54c360b5d89022` and `1d093d3ea1113e9e5d5c6d21efdc3a5310ea04b3`; guide update `b515c291d0055f9061c4e6893050e9057d49db7f`. A workflow regression guard was added in VBRBC commit `ef29fcecc235d3127cc19ac716710d1a72166ea5` (run `52682742110` queued at last check). The call-input script captures all x64 GPRs, XMM0–XMM5, raw stack qwords and a symbolized stack view. This adds capture tooling only. No live XMM values or DIB capture have been observed yet.

**Next gate:** run the exact-hash Remade executable under WinDbg, collect one call-boundary log plus its matching native DIB, then use those real values to validate/fix the mode-1/5 reference. Keep the alternate path at `0x1427909D7`, other transform modes, and Act28 blink/lip consumer separate until each is independently traced.


## Capture script regression guard — 2026-12-30

- Corrected the symbolized-stack separator in `capture_face_resampler_inputs_here.wds` to use the WinDbg `$$` comment syntax; re-fetched source confirms no malformed single-dollar comment lines.
- VBRBC correction commit: `1d093d3ea1113e9e5d5c6d21efdc3a5310ea04b3` (blob `1c983ba24dd35195342581393fe8ffa3aa78ac87`).
- Added a push-triggered contract check in `act28-state-model.yml` for every GPR, XMM0–XMM5, raw/symbolized stack commands, call instruction and comment syntax. Workflow commit: `ef29fcecc235d3127cc19ac716710d1a72166ea5`; run `52682742110` ended before runner allocation (`runner_id=0`, empty runner name, `steps=[]`); this is an infrastructure failure, not a code-level failure or a PASS.
- This validates capture-script content only. It does not execute WinDbg or produce live XMM/DIB data.

**Current gate remains:** a same-invocation call-input log and native DIB from the exact-hash Remade executable, followed by the mode-1/5 reference render and pixel comparison.