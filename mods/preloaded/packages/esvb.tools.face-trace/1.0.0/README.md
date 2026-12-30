# Original Face Frame Trace

This is an opt-in, read-only diagnostic plugin for the original EPICA portrait path.

## Use

1. Enable **Original Face Frame Trace** in the EsVb Mods page.
2. Enable the framework's **TCP Debug Server** package.
3. Query the local debug server with:

   `{"cmd":"mod_cmd","name":"esvb_face_trace","args":"12"}`

The command returns the latest selector calls. It reports the per-character index, FaceNN index/resource IDs, logical selector, descriptor offset, selected frame slot and guest-memory addresses. The latest 128 calls are retained; the query returns at most 12.

The server listens on localhost according to the framework's TCP Debug Server settings. Keep it local; it is a debugging interface, not a remote network service.

## Safety boundary

The hook reads guest state only. It does not modify CPU registers, guest RAM, VRAM, draw packets, the original Face selector or animation cadence. The feature is disabled by default. It is a capture tool for validating the native frame path before the HD replacement renderer is attached.
