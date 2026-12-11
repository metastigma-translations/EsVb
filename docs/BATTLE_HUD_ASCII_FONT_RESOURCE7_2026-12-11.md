# Battle HUD ASCII font atlas — EPICA resource 7 — 2026-12-11

## Summary

The English 8×8-style sprite lettering used by the status HUD is a separate 4bpp ASCII texture page loaded from EPICA resource ID7. It is not either of the two glyph-bank renderers previously extracted as SCSFONT (ID5) or W_FONT (ID6).

Resource-1 text renderer 0x80081060 emits the character sprites. The state-7 handler at 0x8007858C calls that renderer for AP, TP, HP, and a formatted numeric ratio. The renderer's texture page and CLUT both point into the two rectangles uploaded from ID7. This establishes the battle status HUD's English ASCII source.

## Source and hashes

- Original PS-X EXE SLPS_014.65: SHA-256 c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a.
- Original EPICA container: SHA-256 cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e.
- Decoded EPICA resource ID7: 26,400 bytes; SHA-256 f32cdcb9d0a7fe5a26557741f66faad4327255a44bfc146f2106eb4e597a2241.

## 1. Resource 7 upload rectangles

The boot EXE startup routine 0x80016E6C loads ID7 into the image buffer and calls 0x80013560. That wrapper advances the resource pointer by 4 and calls descriptor parser 0x80035330, then submits each returned RECT/data pair to the LoadImage wrapper 0x80031348.

Decoded resource ID7 contains:
- dword at resource+0: 0x10;
- descriptor flags at resource+4: 9 (dual-rectangle flag bit 3 set);
- relative secondary-descriptor offset at resource+8: 0x30C;
- first rectangle at resource+0x0C: (x=896, y=250, w=64 words, h=6 rows);
- first rectangle data begins at 0x14, length 64*6*2 = 768 bytes;
- secondary rectangle descriptor at 0x318: (x=896, y=0, w=64 words, h=200 rows);
- second rectangle data begins at 0x320, length 64*200*2 = 25,600 bytes.

The two payloads exactly fill ID7: 0x320 + 25,600 = 26,400 bytes. The first rectangle is the CLUT block; the second is the texture image. A VRAM word is 16 bits; at 4bpp each word carries four horizontal texels, so the 64-word image row is 256 pixels wide.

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
