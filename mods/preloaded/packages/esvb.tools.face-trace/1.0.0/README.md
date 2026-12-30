# Original Face Frame Trace

This is an opt-in, read-only diagnostic plugin for the original EPICA portrait path.

## Use

1. Enable **Original Face Frame Trace** in the EsVb Mods page.
2. Enable the framework's **TCP Debug Server** package.
3. Query the local debug server with:

   `{"cmd":"mod_cmd","name":"esvb_face_trace","args":"12"}`

The command returns interleaved SELECT, UPLOAD, FRAME and CLUT events. SELECT reports the descriptor-selected slot; UPLOAD reports the actual pack/slot passed to the native helper; FRAME and CLUT confirm the following LoadImage calls by matching both the staging/palette source pointer and the exact VRAM RECT. The latest 128 calls are retained; the query returns at most 12.

The server listens on localhost according to the framework's TCP Debug Server settings. Keep it local; it is a debugging interface, not a remote network service.

## Safety boundary

The hook reads guest state only. It does not modify CPU registers, guest RAM, VRAM, draw packets, the original Face selector or animation cadence. The feature is disabled by default. It is a capture tool for validating the native frame path before the HD replacement renderer is attached.


## Optional texture-key capture

For a runtime dump-to-FaceNN correlation pass, also enable the framework HD Texture Packs package, turn on Dump textures and leave Load replacements off while capturing. Keep this Face trace package enabled alongside TCP Debug Server. The default PNG output folder is mods/texture-packs/SLPS-01465/dumps beside EsVb.exe. After exiting the game cleanly, run tools/port/correlate_face_texture_dumps.py against the original EPICA.BIN and that dumps folder. See docs/FACE_TEXTURE_DUMP_CORRELATION_2026-12-30.md.
