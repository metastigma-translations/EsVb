# Battle HUD ASCII font atlas — EPICA resource 7 — 2026-12-11

## Summary

The English 8×8-style sprite lettering used by the status HUD is sampled from EPICA resource ID7. Its standard TIM header declares 8bpp (so the generic TIM dumper exports 128×200), while the battle ASCII sprite bank selects a 4bpp TPAGE and interprets the same uploaded bytes as a 256×200 nibble atlas. It is not either of the two glyph-bank renderers previously extracted as SCSFONT (ID5) or W_FONT (ID6).

Resource-1 text renderer 0x80081060 emits the character sprites. The state-7 handler at 0x8007858C calls that renderer for AP, TP, HP, and a formatted numeric ratio. The renderer's texture page and CLUT both point into the two rectangles uploaded from ID7. This establishes the battle status HUD's English ASCII source.

## Source and hashes

- Original PS-X EXE SLPS_014.65: SHA-256 c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a.
- Original EPICA container: SHA-256 cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e.
- Decoded EPICA resource ID7: 26,400 bytes; SHA-256 f32cdcb9d0a7fe5a26557741f66faad4327255a44bfc146f2106eb4e597a2241.

## 1. Resource 7 standard TIM layout and VRAM upload blocks

The boot EXE startup routine 0x80016E6C loads ID7 into the image buffer and calls 0x80013560. That wrapper advances past the 4-byte TIM magic and calls the TIM/LoadImage block parser 0x80035330, then submits the two returned RECT/data pairs to the LoadImage wrapper 0x80031348.

Decoded resource ID7 is a standard TIM container:
- dword at resource+0: 0x10 (TIM magic);
- dword at resource+4: 0x09 (TIM mode 1 = 8bpp; bit 3 = embedded CLUT present);
- dword at resource+8: 0x30C (total size of the first CLUT block, including its 12-byte block header);
- CLUT RECT at resource+0x0C: (x=896, y=250, w=64 VRAM words, h=6 rows);
- CLUT data begins at +0x14, length 64*6*2 = 768 bytes;
- image block begins immediately at resource+0x314; its size dword is 0x640C;
- image RECT at resource+0x318: (x=896, y=0, w=64 VRAM words, h=200 rows);
- image data begins at +0x320, length 64*200*2 = 25,600 bytes.

The block boundaries are exact: CLUT block starts at +0x08 and ends at +0x314; image block starts at +0x314 and ends at +0x6720. The decoded resource therefore ends exactly at 26,400 bytes.

Under the TIM header's 8bpp mode, 64 VRAM words represent 128 pixels per row, so the generic TIM dumper's image is **128×200**. The battle HUD later selects DR_TPAGE 0xE100022E (TPF=0 /4bpp) and samples those same uploaded VRAM words as **256×200** packed nibbles. These are separate representations of the same image bytes; see the correction section below.

## 2. ASCII sprite renderer and exact page/CLUT

Resource-1 function 0x80080F50 prepares two alternating banks of 96 ASCII sprite records. Each bank uses the backing pointers selected from EXE globals 0x80066630 / 0x80066634; character records begin at bank+0x9FD4, with 20-byte stride. It prepares the associated draw-mode packet at bank+0xA754.

The exact instruction-derived settings are:

- 0x80033ED0 is called with a1=0, a2=1, a3=0x2E. Its implementation sets packet length byte +3 to 1 and stores 0xE1000200 | (a3 & 0x9FF), giving GP0 DR_TPAGE = 0xE100022E.
- Decode of 0xE100022E: TBX=14, TBY=0, ABR=1, TPF=0 (4bpp). TBX 14 means VRAM X = 14*64 = 896 words. This selects the texture page uploaded by resource ID7 at X=896,Y=0.
- Each character record is initialized through 0x80033E90 as a GP0 0x64 textured-sprite (SPRT) packet; its RGB vertex values are set to 0x80,0x80,0x80.
- The packet's CLUT base is set to 0x3F38 and the draw-size halfwords are set to 7×7. CLUT 0x3F38 decodes to VRAM X=(0x38)*16=896, Y=0xFC=252.
- ID7's palette RECT is (896,250,64,6), so this exact CLUT lies within the uploaded rectangle at row 252. Its first 16-color palette starts at resource offset 0x114 (data start 0x14 plus two rows ×128 bytes), 32 bytes long.
- Thus both the selected 4bpp texture page and selected CLUT belong to the same ID7 upload.

The sprite UV grid is 8×8 cells; the 7×7 packet draw size and six-pixel text advance leave the expected one-pixel cell spacing/overlap. The renderer creates 96 positions, corresponding to three rows ×32 ASCII code positions.

## 3. Character-to-UV mapping

Resource-1 text renderer 0x80081060 parses a NUL-terminated format string (including %d, %x, and %s expansions) and emits character SPRT records into the selected ordering table. For each visible byte c >= 0x20, it computes:

    i = c - 0x20
    U = (i % 32) * 8
    V = 184 + (i // 32) * 8

ASCII space (0x20) advances the pen by 6 pixels without emitting a sprite. Line feed advances Y by 8 and resets X. A visible glyph advances X by 6.

The first two atlas rows are therefore:
- V=184: ASCII 0x20–0x3F (space, punctuation, digits);
- V=192: ASCII 0x40–0x5F (@, uppercase A–Z, and punctuation).

ID7's image RECT ends at Y=199 (height 200), so these first two 8-pixel rows are fully present in the resource. The third renderer row (0x60–0x7F, V=200–207) is outside the ID7 image upload and is explicitly left open; do not infer lowercase glyph art from this extraction.

## 4. Direct battle-HUD callsites

The Resource-1 state handler at 0x8007858C is dispatched as state-table entry 7 by the executable's state dispatcher 0x8001C480. Within this handler:

- 0x80078E70 calls 0x80081060 with the format string %2d/%2d (VA 0x8006C034).
- 0x80078ED0 calls 0x80081060 with AP (VA 0x8006C03C).
- 0x80078EE8 calls 0x80081060 with TP (VA 0x8006C040).
- 0x80078F00 calls 0x80081060 with HP (VA 0x8006C044).

The ratio formatter produces digit/space/slash glyphs; all three status labels use uppercase. Those characters are in the two ID7 rows just extracted. This is the concrete state-7 status/HUD use of the ASCII texture; the semantic label “battle” is supported by AP/TP/HP content and the user's observed battle context, while the repository retains state number 7 as the exact binary dispatch identifier.

## 5. Lossless export

Focused archive: EsVb_Battle_ASCII_Font_Extract.zip
- Size: 61,447 bytes; ZIP integrity test passed (15 files).
- SHA-256: d53f6ffa05fe5c964cd275a4db665c1d49980f8d633dc83a9baa1828d60869f0.
- Contains the complete decoded ID7 resource, exact 25,600-byte image upload, exact 768-byte CLUT rectangle, exact 2,048-byte 4bpp font slice (V=184–199), 32-byte active CLUT palette, PNG previews, per-codepoint UV/offset CSV, and manifest.

The PNG preview applies the exact CLUT. The raw binary exports preserve original packed 4bpp pixel indices and bytes. The EXE and EPICA source bytes were not modified.

## Confirmed / open

**Confirmed:** ID7 upload RECTs and source offsets; 4bpp texture page E100022E at VRAM X=896; selected CLUT 3F38 at X=896/Y=252; 96-slot ASCII sprite-bank initialization; 0x80081060 UV formula; state-7 calls for AP/TP/HP and numeric ratio; exact first two ASCII font rows extracted losslessly.

**Open:** source of ASCII 0x60–0x7F row at V=200–207 (not in ID7's image RECT); exact runtime colour/transparency interaction under the selected CLUT is represented directly in the palette-applied preview but not yet tested by an emulator capture; additional non-battle callsites that use other ASCII subsets/page states.

Next: trace the third ASCII row and any other texture pages loaded at the same VRAM coordinates; keep this ID7 battle-HUD source independent from SCSFONT and W_FONT.


## 6. Additional Resource-1 menu/list strings using the same ASCII renderer

A second group of direct calls to 0x80081060 uses uppercase menu/status strings stored in the same Resource-1 image. These calls use the same ID7 page/CLUT path; their exact text is confirmed from the ELF data and their callsite pointer calculations. The top-level state dispatcher identity for this second group has not yet been established, so it is recorded separately from the directly confirmed state-7 HUD.

| Renderer callsite | String address | Exact string |
|---|---:|---|
| 0x8007E474 | 0x8006C350 | NAME       AP  TP |
| 0x8007E4B0 | 0x8006C364 | ATTACK |
| 0x8007E4C8 | 0x8006C36C | RANGE |
| 0x8007E4E0 | 0x8006C374 | HIT |
| 0x8007E4F8 | 0x8006C378 | TYPE |
| 0x8007F270 | 0x8006C350 | NAME       AP  TP |
| 0x8007F2AC | 0x8006C3A8 | ABILITY |
| 0x8007F2C4 | 0x8006C36C | RANGE |
| 0x8007F2DC | 0x8006C378 | TYPE |

Together with state-7 HUD strings, the currently proven visible glyph set across the battle-status and related menu/list labels is 27 unique ASCII characters:
- space and slash;
- decimal digits 0–9;
- uppercase A, B, C, E, G, H, I, K, L, M, N, P, R, T, Y.

The formatter tokens %2d and %3d are consumed as formatting commands and are not displayed as percent/d glyphs. The 27-cell raw subset is 864 bytes (27×32 bytes) in original 4bpp tile order. Its CSV preserves each original codepoint, UV coordinate, byte offset in ID7, and offset within the subset.

Expanded archive: `EsVb_Battle_ASCII_Font_Extract_v3.zip`
- 86,575 bytes; 33 files; ZIP CRC test passed.
- SHA-256: `56bf841b1d0cbd1bcbd7f550fda09d4a5ed6f449c4a890038600e518f42e2375`.
- Adds `battle_menu_subset/` with the 27-glyph raw set, exact CLUT, codepoint/UV map, callsite/string inventory, preview sheets, README and manifest; retains the original full ID7 extraction and the 16-glyph state-7 HUD-only subset.

**Confirmed:** all listed direct string callsites, string contents, shared renderer address 0x80081060, and glyph UV positions in ID7.

**Inferred:** the NAME/AP/TP and ATTACK/RANGE/HIT/TYPE/ABILITY group belongs to a battle/action/status menu based on its labels and surrounding state/record fields.

**Open:** identify the top-level dispatcher/state entry for the second group and finish enumerating any further strings submitted by that screen. Do not treat this 27-glyph set as a complete font for every screen or every possible battle message.


## 7. Additional stat-panel labels LV: and ST:

A further direct callsite pass found a third related status-panel group using the same 0x80081060 renderer and ID7 page/CLUT:

| Renderer callsite | String address | Exact string |
|---|---:|---|
| 0x8007C230 | 0x8006C28C | LV: |
| 0x8007C248 | 0x8006C290 | ST: |
| 0x8007C264 | 0x8006C03C | AP |
| 0x8007C280 | 0x8006C040 | TP |
| 0x8007C29C | 0x8006C044 | HP |
| 0x8007C2C0 | 0x8006C048 | %3d/100 |
| 0x8007C2E0 | 0x8006C048 | %3d/100 |
| 0x8007C300 | 0x8006BFE8 | %3d/%3d |

This adds three visible characters to the previously confirmed menu/HUD set: uppercase S, uppercase V, and colon. The expanded visible codepoint set is now 30 unique characters: space, slash, colon, digits 0–9, and uppercase A/B/C/E/G/H/I/K/L/M/N/P/R/S/T/V/Y. The format token percent-d remains formatter syntax and does not render a percent or lowercase d.

The state/dispatcher identity of this third stat-panel caller group is still open; the string and callsite data are confirmed but its semantic screen label is not being promoted to Confirmed.

Latest focused package: `EsVb_Battle_ASCII_Font_Extract_v4.zip`
- 101,318 bytes; 41 files; ZIP CRC test passed.
- SHA-256: `1832821e88066b7320da37ce3fa8f871f7d44c1248635f5d9395d92697b2239d`.
- Adds `battle_status_subset/`: 960 raw 4bpp bytes (30×32-byte tiles), exact 32-byte CLUT, source/index/UV CSV, 24 direct text-callsite strings, previews, README and manifest. Previous 16- and 27-glyph subsets and complete ID7 raw exports remain included.

**Confirmed:** all eight callsite/string pairs above, exact text contents and the visible added glyphs S/V/colon.

**Open:** identify the top-level dispatcher/state for this third status-panel group, finish mapping all direct renderer callers with dynamic string pointers, and establish whether any other texture resource supplies additional ASCII codes beyond the ID7 first two rows.


## 2026-12-13 independent revalidation against the original Japanese disc archive

Source: `Epica Stella (Japan).zip`; the EPICA.BIN and SLPS_014.65 hashes match the source integrity values in the repository.

- Original `EPICA.BIN`: 46,120,960 bytes; SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- Directory entry ID7: stored offset `0x90000`, stored length `0x273A`; stored-payload SHA-256 `d7a2c7829ca3f6a88ea2a270757d341fe3c7199de59ee93697995ca4bb409bdd`.
- Re-decoded from that original stored interval with the tracked game LZSS decoder: `0x6720` = **26,400 bytes**, consumed `0x273A) = 10,042/10,042 compressed bytes; decoded SHA-256 `f32cdcb9d0a7fe5a26557741f66faad4327255a44bfc146f2106eb4e597a2241` (matches the earlier extraction).
- Header: dword[0] = `0x10`; flags = `0x09` (dual-RECT descriptor flag); secondary descriptor relative offset = `0x30C`.
- First RECT at resource `+0x0C`: `(x=896,y=250,w=64,h=6)` in PS1 VRAM words/rows; data at `+0x14), exact length `64×6×2 = 768` bytes.
- Second RECT at resource `+0x318`: `(x=896,y=0,w=64,h=200)` in PS1 VRAM words/rows; image data at `+0x320), exact length `64×200×2 = 25,600` bytes.
- The second payload ends exactly at `0x320+0x6400=0x6720`; no trailing or missing decoded bytes.

**Size conclusion (independent of texture bpp):** the upload descriptor describes a 64-word ×200-row VRAM transfer. Its texel width depends on the runtime TPAGE mode; the 25,600-byte payload alone does not distinguish 4bpp/8bpp/16bpp. The runtime DR_TPAGE check is recorded in the next section below; do not infer bitness solely from transfer size.



## 2026-12-13 independent runtime proof of ID7 texture bpp and pixel dimensions

The 4bpp result is determined by the runtime DR_TPAGE packet, not inferred from the 25,600-byte transfer length.

### Resource-1 initializer callsite

- Resource-1 image is loaded at runtime base `0x8006BDB8`; function VA `0x80080F50) is at resource-1 offset `0x15198`.
- At resource-1 offsets `0x151F0–0x15204`, the initializer:
  - sets `a0 = s3 + 0xA754` (the draw-mode packet);
  - sets `a1=0`;
  - sets `a2=1`;
  - calls boot-EXE helper `0x80033ED0`;
  - sets `a3=0x2E` in the JAL delay slot.
- The original `SLPS_014.65` has load address `0x80010000); helper `0x80033ED0` maps to file offset `0x246D0`.

### Helper instruction proof

At `0x80033ED0), the exact words are:

| VA | Instruction word | Effect |
|---:|---:|---|
| 0x80033ED0 | `24020001` | `v0=1` |
| 0x80033ED4 | `A0820003` | packet byte +3 = 1 |
| 0x80033ED8 | `10C00002` | branch if a2==0; delay slot still executes |
| 0x80033EDC | `3C03E100` | `v1=0xE1000000` |
| 0x80033EE0 | `34630200` | `v1=0xE1000200` |
| 0x80033EE4 | `10A00002` | branch if a1==0; delay slot still executes |
| 0x80033EE8 | `30E209FF` | delay slot: `v0=a3 & 0x09FF = 0x002E` |
| 0x80033EEC | `34420400` | skipped because a1==0 |
| 0x80033EF0 | `00621025` | `v0 = 0xE1000200 | 0x002E` |
| 0x80033EF4 | `03E00008` | return |
| 0x80033EF8 | `AC820004` | delay slot: store v0 to packet+4 |

The result written to packet+4 is exactly **`0xE100022E`**. The second branch's delay-slot ANDI is essential; omitting MIPS delay-slot execution would produce the wrong result.

### DR_TPAGE decode and texture dimensions

For `DR_TPAGE=0xE100022E`, lower TPAGE field is `0x022E`:

- `TPF = (0x022E >> 7) & 3 = 0` → PS1 **4bpp**.
- `TBX = 0x022E & 0x0F = 14` → VRAM X = `14×64 = 896) words.
- `TBY = (0x022E >> 4) & 1 = 0` → VRAM Y = 0.
- The ID7 image upload is `(x=896,y=0,w=64 VRAM words,h=200 rows)`, exactly the selected page origin and horizontal page width.

One 16-bit VRAM word stores four 4bpp texels. Therefore:
- pixel width = `64×4 = 256` texels;
- pixel height = `200` rows;
- image dimensions = **256×200 pixels**;
- raw bytes = `256×200÷2 = 25,600`, exactly equal to the original RECT payload.

The focused export's `ID7_page_256x200_CLUT_3F38.png` is also `256×200` RGBA; it is a decoded preview, while the TPAGE instruction above is the runtime proof of 4bpp.

**Corrected conclusion:** the standard TIM header declares 8bpp, so a TIM-aware dumper exports the 64-word ×200-row image block as **128×200 pixels**. Separately, the battle ASCII renderer selects TPF=0 (4bpp) and samples those same uploaded VRAM words as a **256×200 4bpp atlas**. These are two interpretations of the same 25,600 source bytes; the TIM header depth and the runtime sampling depth must not be conflated. The earlier statement that the resource is not 128×200 8bpp is withdrawn.



## 2026-12-13 correction — TIM dumper 128×200 versus runtime 4bpp atlas 256×200

The user's observation that the standard dumper exports **128×200** is correct. The previous section conflated the TIM storage descriptor with the runtime texture-sampling mode.

### Confirmed original TIM fields

Directly re-read and decompressed ID7 from the original Japanese disc archive:

- Resource ID7: EPICA stored offset 0x90000, stored size 0x273A; decoded size 0x6720 = 26,400 bytes; decoded SHA-256 f32cdcb9d0a7fe5a26557741f66faad4327255a44bfc146f2106eb4e597a2241.
- Standard TIM header: magic 0x10; flags 0x09. The low three mode bits are 1 (8bpp); bit 3 indicates an embedded CLUT.
- CLUT block: size 0x30C, rectangle (896,250,64,6), 768 bytes at resource offset 0x14.
- Image block begins at resource offset 0x314, size 0x640C. Its rectangle at +0x318 is (896,0,64,200); pixel bytes begin at +0x320, length 25,600.
- Under standard TIM 8bpp geometry, one 16-bit VRAM word contains two 8-bit pixels: 64×2 = 128 pixels per row. Thus the TIM-aware dumper's **128×200** dimensions are correct for the stored TIM flag.

### Confirmed separate runtime sampling mode

The battle ASCII sprite initializer 0x80080F50 creates DR_TPAGE 0xE100022E through helper 0x80033ED0. Its TPF bits are zero, i.e. **4bpp**. The sprite renderer maps the ASCII atlas over U=0..255, and the same 64-word VRAM row then spans 64×4 = 256 texels.

This means the uploaded bytes are reused under a different sampling interpretation:

| View | Depth used | Width | Height | Meaning |
|---|---:|---:|---:|---|
| Standard TIM dumper | 8bpp (TIM flags 0x09) | **128 px** | 200 px | TIM-format pixel interpretation |
| Battle ASCII renderer | 4bpp (TPF=0) | **256 px** | 200 px | Runtime nibble interpretation of the same VRAM words |

The raw row stride is 128 bytes in both views: 128 one-byte 8bpp pixels, or 256 packed 4bpp pixels. No bytes are added, removed, or converted by the game when the LoadImage rectangle is uploaded.

### Visual/raw validation

- Decoding the raw image block according to TIM flags gives a 128×200 8bpp image.
- Splitting each byte into low/high nibbles gives the 256×200 4bpp interpretation used by the runtime font preview and the 8×8 ASCII UV grid.
- The runtime 4bpp view is the one that aligns with the sprite draw-mode packet 0xE100022E, CLUT CBA 0x3F38, and ASCII U positions through 248.
- The 8bpp TIM interpretation remains the correct output of the standard TIM dumper. It must not be silently relabelled 256×200 in the generic TIM catalogue.

**Withdrawn:** the earlier unqualified claim “ID7 is a 256×200 4bpp texture and not 128×200 8bpp” was too broad and wrong for the standard TIM/dumper representation.



## 2026-12-13 generic TIM exporter source audit

The actual tracked exporter inside tools/epica/epica_texture_tool.pyz was inspected (ZIP payload source epica_texture_tool.py; source file is 33,000 bytes). Its behavior confirms that the generic dumper's 128×200 result is intentional and correct for the TIM header:

- parse_tim() reads mode = flags & 7. For mode 1 it explicitly sets bpp=8 and pixel_width=image["w_words"]*2 (source lines 197–199 and 230–235).
- For ID7, flags=0x09 so mode=1; with image w_words=64 and height=200 this yields bpp=8, pixel_width=128, height=200.
- render_tim_preview() mode 1 copies the image data bytes directly to the indexed 128×200 image (source lines 326–342); it does not split nibbles.
- Generic preview palette is taken from the start of the CLUT data block (source lines 343–355). It is not the battle renderer's selected CBA palette.
- export writes image_data.bin unchanged and stores parser metadata (including bpp, pixel_width, height and image RECT) in metadata.json (source lines 519–531).
- import_indices_png() enforces exactly (pixel_width,height), so ID7's generic TIM indices PNG must be 128×200; for mode 1 it returns the per-pixel bytes unchanged (source lines 541–550).

The separate tools/font/build_battle_ru_atlas.py is deliberately not the generic TIM exporter: it reads each byte at row stride 128 and splits low/high nibbles, constructing a 256×200 page preview. That is a runtime 4bpp interpretation to match DR_TPAGE 0xE100022E, not a TIM-format export.

### CLUT preview distinction

- The TIM CLUT block begins at resource +0x14 and contains 768 bytes (384 words).
- Generic TIM preview mode 1 takes the first 256 CLUT words beginning at +0x14.
- The battle ASCII sprite's CBA 0x3F38 selects a 16-word 4bpp CLUT at VRAM (896,252), corresponding to resource offset +0x114 (two 128-byte CLUT rows after +0x14). The focused font preview uses this selected 16-word palette, not the generic TIM preview's initial 256 colors.
- Consequently, the generic 128×200 TIM preview is not expected to look like the in-game ASCII font atlas. Use raw image_data.bin for the exact TIM image bytes and the separate runtime 4bpp preview for HUD interpretation.

**Confirmed:** no defect is indicated in generic TIM exporter dimensions/import validation. Do not change its ID7 geometry to 256×200. Preserve both representations explicitly.



## 2026-12-13 structural correction — ID7 header is standard TIM, not a custom dual-RECT descriptor

The original top-level description above has been corrected. The fields at ID7+0/+4/+8 are the standard TIM magic, flags and first block byte-size:

- ID7+0 = 0x10 (TIM magic).
- ID7+4 = 0x09 (mode=1 / 8bpp, plus bit3 has-CLUT).
- ID7+8 = 0x30C (CLUT block total bytes), not a relative offset.
- First block: CLUT header at +0x08, RECT at +0x0C, data at +0x14, ends at +0x314.
- Second block: image size at +0x314, RECT at +0x318, data at +0x320, ends at +0x6720.

Thus the two rectangles are the standard CLUT and image blocks of one TIM. The prior phrases “dual-rectangle flag” and “relative secondary-descriptor offset” are withdrawn. The game's 4bpp HUD interpretation is a separate runtime TPAGE choice and does not change the stored TIM header mode.



## 2026-12-13 editing boundary — generic TIM import is not the HUD-font editing path

The two representations have different import semantics, not just different preview dimensions:

- Generic TIM import reads a 128×200 mode-1 indexed PNG. In the actual exporter source, import_indices_png() returns its 25,600 one-byte pixels as the 25,600 image bytes unchanged for mode=1.
- The runtime HUD uses each byte as two independent 4bpp texels: low nibble = even U, high nibble = odd U. Its 256×200 runtime page has the same 128-byte row stride.
- The dedicated tools/font/build_battle_ru_atlas.py reads/writes pixels with offset 0x320 + y*128 + x//2 and updates only the selected low/high nibble. It validates the original decoded resource SHA-256 and checks that all pixels outside target glyph cells remain unchanged.
- Therefore generic 128×200 8bpp PNG import is **not interchangeable** with the 256×200 4bpp HUD atlas edit path. A generic 8bpp pixel edit changes a whole byte (both runtime 4bpp nibble indices), whereas a glyph edit must preserve the neighboring nibble.
- Do not use the standard TIM PNG importer to patch battle ASCII glyphs. Preserve exact raw image_data.bin for normal TIM work; use the nibble-aware, hash-pinned font builder for a specifically approved runtime font edit.

No edit/import was run in this analysis; original EPICA, ID7 and atlas pixels remain unchanged.

