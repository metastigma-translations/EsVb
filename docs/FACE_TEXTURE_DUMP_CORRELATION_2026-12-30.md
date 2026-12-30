# Original Face frames to DuckStation texture dumps — 2026-12-30

## Purpose

The pinned EsVb HD texture path tracks CPU-to-VRAM uploads, then matches them against live texture-page, CLUT and UV information during textured draws. The original Face selector and frame-upload helper can therefore remain authoritative; the replacement pack only supplies artwork for the frame currently sampled by the game. EsVb's Vulkan resolver patch also exposes the HD resolver on Vulkan, while OpenGL uses the standard path.

The original Face block decoder produces 1,920 palette indices in a 40x48 canvas, with indices 0..31 and a 32-word RGB555 palette. The native helper uploads 20x48 VRAM words (two P8 texels per word) and uploads the palette separately.

## Workflow

1. Enable the framework HD Textures package and its Dump textures option in the EsVb Mods page.
2. Keep Original Face Frame Trace enabled and enable the framework TCP Debug Server. The command esvb_face_trace records SELECT, UPLOAD, FRAME and CLUT events.
3. Play sequences showing several FaceNN packs and different expressions.
4. Exit the game cleanly so the dumper flushes all remaining PNGs.
5. Run:

\`\`\`powershell
py -3 tools\\port\\correlate_face_texture_dumps.py "path\\to\\original\\EPICA.BIN" --dump-dir "path\\to\\mods\\dumps" --json-out "FaceTextureMatches.json" --csv-out "FaceTextureMatches.csv"
\`\`\`

The correlator checks the original EPICA SHA-256, decodes all 300 Face blocks, parses DuckStation texupload-P8/STP8 dump names, and compares each exact rendered source crop against the dumped PNG pixels. It preserves the runtime-generated 64-bit texture/palette hashes from the filenames; it does not invent or recalculate those keys.

## Output

Each match maps Face index, EPICA resource ID and frame slot to the exact runtime PNG filename, texture hash, palette hash, source geometry, crop rectangle, palette range and alpha mode. Multiple matches are retained when a source slot was observed under different draw rectangles or transparency use.

The script only correlates originals with runtime dumps. It does not create HD artwork or claim native DIB/pixel acceptance. A zero-match result means no compatible P8 upload was dumped, the frame was not drawn during the session, or capture settings/UV usage differed.

## Verification boundary

The synthetic self-test validates the 0x78005 decoder, 32-entry RGB555 expansion, P8/STP8 alpha, DuckStation filename parsing, PNG decoding and exact crop matching. The next acceptance step remains a real Windows EsVb capture; the tool itself makes no in-game or scanout claim.


## Verified capture-key scope — 2026-12-30

- The pinned DuckStation texture format stores source geometry in VRAM words and P8 crop offsets/width in expanded texels. The parser treats 20x48 as the source upload and the filename's x/y/w/h as a crop in the 40x48 P8 pixel space.
- Pmin-max is the palette range used by the recorded draw footprint, not necessarily every index present in the full 40x48 upload. The correlator does not reject a candidate based on the full-frame min/max; the exact crop pixel comparison is authoritative.
- The script does not recalculate the 64-bit hashes. It copies them from the runtime-produced filename after exact pixel matching, so there is no local hash implementation that could drift from the pinned runtime.
- GitHub Actions correlator run #2 (52679409162) passed both py_compile and the Face/P8/STP8/PNG/crop self-test.
- Independently against the actual original Japanese EPICA.BIN (verified SHA-256), the 0x78005 decoder decoded 50 packs / 300 frame blocks, with all source indices in 0..31 and 237 unique decoded frame payloads. No real game dump has yet been supplied/captured, so the exact runtime match count remains open.

