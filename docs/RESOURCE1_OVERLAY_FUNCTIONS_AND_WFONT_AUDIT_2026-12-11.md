# Resource-1 overlay function and W_FONT consumer audit

Date: 2026-12-11  
Scope: Resource-1 overlay functions at runtime VAs 0x8006D010, 0x8006DDC4, 0x8006DF88 and 0x80080F10; cross-overlay use of W_FONT / indexed EPICA resource 6.  
Evidence standard: **Confirmed** means the original EPICA/PS-X EXE bytes and the corresponding MIPS instruction flow were checked. Semantic names are not assigned where only structural behavior is established.

## 1. Overlay identity is mandatory for these VAs

The four code overlays are different byte images mapped to the same fixed runtime base, 0x8006BDB8. A VA is not a unique function identity without its overlay ID.

Original EPICA directory entries and exact raw-payload hashes:

| Resource ID | EPICA file offset | Stored size | SHA-256 |
|---:|---:|---:|---|
| 0 | 0x1800 | 0x23F88 | d75fcaa72eba7ebed44565663aa4dc2a41d7d35ea65f911b080a81330a3a0424 |
| 1 | 0x25800 | 0x2C648 | 75e138f35a9a7ba83654eb0fda7cec96b009fc9e3f1c5545878e01e6a45c20d2 |
| 2 | 0x52000 | 0x15C74 | e6d10cd04cfa54ae4d960a9f81539991b39601ef4dcd88602aee8a333ce9b618 |
| 3 | 0x68000 | 0x1A438 | ee7a8a03d5e09b1f3aad94a4379e11b41b391d872e915ced7ce85f3bf13dee5a |

Input EPICA.BIN size is 46,120,960 bytes; SHA-256 is cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e. Resource-1 code/file offsets below are relative to the 0x8006BDB8 load base / the resource-1 payload at EPICA file offset 0x25800. Absolute EPICA position = 0x25800 + (runtime VA - 0x8006BDB8).

For comparison, the same VA does **not** identify this helper in the other images:
- Resource 0: 0x80080F10 is an instruction inside another routine (`move a0,s0`), not the map-cell pointer helper.
- Resource 2: bytes at 0x80080F10 are `0C 00 FF 03` and form data/invalid code rather than this function.
- Resource 3: 0x80080F10 is an `addu a0,a0,v0` instruction inside a routine beginning at 0x80080DBC; it is not the map-cell pointer helper.

Thus the map-cell helper at 0x80080F10 is specifically **Resource 1, overlay ID 1**. The different Resource-3 instruction at the same VA is an address collision caused by overlay reuse, not evidence that the map helper belongs to Resource 3.

## 2. Resource-1 function 0x8006D010

- Entry/prologue: 0x8006D010 (`addiu sp,sp,-0x38`).
- Return: 0x8006D198 (`jr ra`), delay slot 0x8006D19C.
- Resource-1 payload offset: 0x1258; absolute EPICA file offset: 0x26A58.
- Its direct Resource-1 caller is 0x8006CA70, in setup routine 0x8006C9E8. The caller has just created/cleared the 0x8814-byte global block, stores its descriptor pointer at global-block offset 0 in the JAL delay slot, then calls this function.

Let G = *(0x80098398) be the resource-1 global block and D = *(G+0) be the input descriptor. At entry, the helper keeps G in s0 and D in s1.

### 2.1 Direct call to 0x8006DF88

At 0x8006D02C it calls Resource-1 function 0x8006DF88. Delay slot 0x8006D030 sets a0 = G+0x130. This is the only direct JAL to 0x8006DF88 in the Resource-1 disassembly.

### 2.2 Pointer normalization

The helper reads two table-root pointers from D and turns each root's first three word-offset entries into absolute pointers stored in G:

| Source root | Source dword | Destination |
|---|---:|---:|
| T0 = *(D+0) | word[T0+0] | G+0x1430 = T0 + 4*word[T0+0] |
| T0 | word[T0+4] | G+0x1434 = T0 + 4*word[T0+4] |
| T0 | word[T0+8] | G+0x1438 = T0 + 4*word[T0+8] |
| T1 = *(D+4) | word[T1+0] | G+0x3810 = T1 + 4*word[T1+0] |
| T1 | word[T1+4] | G+0x3814 = T1 + 4*word[T1+4] |
| T1 | word[T1+8] | G+0x3818 = T1 + 4*word[T1+8] |

The stores are at 0x8006D04C, 0x8006D060, 0x8006D074, 0x8006D09C, 0x8006D0B0, and the delay slot 0x8006D0C8. Existing interpreter objects are O0=G+0x288 and O1=G+0x2668, so G+0x1438 aliases O0+0x11B0 and G+0x3818 aliases O1+0x11B0. This is the pointer-normalization writer already traced in the resource-1 command-table investigation.

The function also calls Resource-1 helpers 0x8006D8D4 and 0x8006DAAC to initialize per-slot state. It then reads the halfword at D+0x3A. If it equals 2, the branch at 0x8006D0E8 loads raw EPICA resource IDs 0x197 and 0x198 into G+0x1E68 and G+0x4248, calls 0x8001433C with arguments (2, 0x6AC8, 2, 1), waits until 0x80014618 returns 2, and calls 0x800144E8. Otherwise it constructs the local descriptor and calls 0x80015148. This branch is the Resource-1 consumer side of the D+0x3A value produced by the boot map-cell path.

## 3. Resource-1 function 0x8006DF88

- Entry/prologue: 0x8006DF88 (`addiu sp,sp,-0x20`).
- Return: 0x8006E020 (`jr ra`), delay slot 0x8006E024.
- Resource-1 payload offset: 0x21D0; absolute EPICA file offset: 0x279D0.
- Direct caller: 0x8006D02C from 0x8006D010; the delay slot supplies a0=G+0x130. No other direct JAL call to this entry occurs in the Resource-1 image.

Confirmed data flow:
1. It reloads G from 0x80098398 and D from G+0.
2. It reads a base pointer from word[D+0x1C], adds 4, and passes that intermediate pointer to helper 0x80034BA0.
3. It reads signed halfword[D+0x2C]. The value passed onward is normalized from -1 to 0; the pointer used for the next call is advanced by a further 8 bytes.
4. It calls 0x80036530 with a0 = word[D+0x1C]+0x0C, a1 = incoming a0 (G+0x130), and a2 = (signed halfword[D+0x2C], except -1 becomes 0).
5. It calls 0x8003654C with a0 = incoming a0 and a1 = the old pointer at G+0x1F0, then stores the returned pointer at G+0x1F0.
6. It writes a two-word node at the incoming a0 (G+0x130): node+0 = 0 and node+4 = G+0x144; it then calls 0x800346C0 with (G+4, G+0x144).

The helper callees' full semantic contracts are not inferred here. The documented behavior is the traced pointer/argument flow and explicit writes; do not rename this routine as a particular allocator, event-list manager, or gameplay subsystem without separately tracing those callees.

## 4. Resource-1 function 0x8006DDC4 and W_FONT / resource ID 6

- Entry/prologue: 0x8006DDC4 (`addiu sp,sp,-0x18`).
- Return: 0x8006DE5C (`jr ra`), delay slot 0x8006DE60.
- Resource-1 payload offset: 0x200C; absolute EPICA file offset: 0x2780C.
- Direct caller: 0x8006D1E4, in routine 0x8006D1A0. The caller sets a1=0x38 and a2=0xBE at 0x8006D1A4/0x8006D1A8 and sets a0=G+0x240 in the JAL delay slot at 0x8006D1E8.

The function fills a descriptor rooted at a0. Confirmed nonzero fields:
- +0: global pointer loaded from 0x80066598;
- +4 = 0x39; +6 = 4; +8 = 0x39;
- +0x0A = 0x3C0; +0x0C = 0x100;
- +0x10 = 0x1FF; +0x12 = 0x200; +0x14 = 0xF0;
- +0x18 = incoming a1 (0x38); +0x1A = incoming a2 (0xBE);
- +0x1E = 1; +0x22 = 1; +0x28 = 0x10.
It explicitly zeroes +0x0E, +0x16, +0x1C, +0x20, +0x24, +0x26, +0x2A, and +0x2C.

At 0x8006DE4C it calls Resource-1 function 0x80085EB8 with a0=descriptor; the delay slot 0x8006DE50 stores the global resource-6 pointer at descriptor+0. This is a real overlay read of global 0x80066598, even though a scan limited to PS-X EXE instructions sees only the startup store to that global.

### 4.1 Descriptor allocator/initializer 0x80085EB8 → 0x80085FAC

Function 0x80085EB8 (Resource-1 payload offset 0x1A100; absolute EPICA offset 0x3B900) allocates and records:
- 0xC4 bytes at descriptor+0x30;
- 112 * signed_halfword[descriptor+4] bytes at descriptor+0x3C;
- 44 * signed_halfword[descriptor+8] bytes at descriptor+0x34;
- 64 * signed_halfword[descriptor+6] bytes at descriptor+0x38.
It then calls 0x80085FAC with the descriptor pointer.

Function 0x80085FAC (payload offset 0x1A1F4; absolute EPICA offset 0x3B9F4) initializes the allocated working arrays. At 0x8008611C–0x80086140 it reads the source-resource pointer from descriptor+0, reads the first two dwords from that resource, and—if the first dword is nonnegative—adds the resource base to both dword offsets and stores the relocated pointers back to resource offsets +0 and +4.

The source is EPICA indexed resource ID 6, loaded during PS-X EXE startup:
- startup allocates a 0x7800-byte expanded buffer;
- calls 0x800148FC with a0=6;
- stores the returned pointer at global 0x80066598.

Independent decode of the original EPICA resource 6 confirms:
- directory file offset 0x8C800, stored size 0x33D2;
- expanded size 0x6FF4 (28,660 bytes);
- expanded SHA-256 a89563368059102fe8edd29567121afe7e3f0aa847f91512b1624902a24e7ba8;
- first six little-endian dwords: [0x18, 0x3818, 0x6FF4, 0x6FF4, 0x6FF4, 0x6FF4].
The first two offsets are positive, so the 0x80085FAC relocation branch is taken for this resource. The resource format is already documented as a 7,168-entry halfword table at +0x18 and 550 26-byte glyph bitmaps from +0x3818. This establishes that Resource 1 consumes the W_FONT buffer and relocates its first two resource-relative offsets.

**Boundary of the conclusion at this point in the investigation:** this closes the earlier claim that resource ID 6 had no runtime consumer. The downstream glyph-table/bitmap consumers and VRAM upload are now traced in §7. This still does **not** prove that this is the game's only or primary text renderer, nor identify the particular screen/message served by every caller; those semantic/draw-submission questions remain open.

## 5. Resource-1 map-cell pointer helper 0x80080F10

- Resource-1 helper entry: 0x80080F10; payload offset 0x15158; absolute EPICA file offset 0x3A958.
- It is a 16-instruction leaf routine, with no stack frame. Its instructions read the state pointer from global 0x80066628; read signed row at state+0x18E, unsigned row width at state+0x13BE, and signed column at state+0x18C; compute row*width+column; multiply by ten; and return:
  `state + 0x469C + 10*(s16[state+0x18E]*u16[state+0x13BE] + s16[state+0x18C])`.
- Resource-1 internal direct call sites found: 0x800767C4, 0x800768CC, 0x8007BEEC, and 0x80094534.
- The boot EXE calls the same loaded Resource-1 helper at 0x8001715C and 0x80017190 inside boot routine 0x80017098. In the disassembly line bookmark `boot.dis:7190–7470`, the decisive sequence is lines 7239–7253: first call at VA 0x8001715C, read the returned record's signed byte at 0x8001717C, apply the selected row lookup, then the second call at 0x80017190 with the D+0x3A store in its delay slot at 0x80017194. This is the map-cell producer documented in `SEQ_MAP_CELL_D3A_AUDIT_2026-12-10.md`.

**Ownership correction:** the map-cell helper at 0x80080F10 belongs to Resource 1 (overlay ID 1). The identical VA in Resource 3 is a different instruction inside routine 0x80080DBC; Resource 2 has data/non-code bytes at that VA. Do not attribute this helper to Resource 3 merely because the same virtual address appears in its overlay image.

## 6. Confirmed vs open

**Confirmed:** Resource-1 function boundaries and direct callers listed above; D010's two root-pointer normalization sets; DF88's traced argument and node writes; DDC4's W_FONT descriptor construction and call chain; resource-6 global consumption through Resource 1; 85FAC's two-offset relocation; Resource-1 ownership and dataflow of the map-cell helper at 0x80080F10; the relevant boot disassembly bookmark.

**Open:** semantic labels for descriptor fields beyond the proved values; full meanings of callees 0x80034BA0, 0x80036530, 0x8003654C, and 0x800346C0; downstream use of W_FONT-derived structures and any actual draw/VRAM upload path; runtime writers for the cell coordinates and semantic names for D+0x3A values 0–3.


## 7. W_FONT glyph decode, glyph cache, and VRAM upload path (2026-12-11)

The earlier boundary in §4 ("downstream use ... remains open") is now narrowed: the Resource-1 overlay contains a directly traced W_FONT glyph reader, cache builder, string sequencer, and a VRAM upload routine. This closes the claim that resource 6 is only loaded/relocated; the actual text-glyph path is visible in the overlay. It still does not by itself identify every screen/UI caller or prove the origin/meaning of every string.

### 7.1 Descriptor/cache allocation

Resource-1 `0x80085EB8` allocates four descriptor-owned objects:
- descriptor+0x30: fixed 0xC4-byte working/control structure;
- descriptor+0x3C: `112 * s16[descriptor+4]` bytes;
- descriptor+0x34: `44 * s16[descriptor+8]` bytes;
- descriptor+0x38: `64 * s16[descriptor+6]` bytes.

For the concrete descriptor built by `0x8006DDC4`, the arguments/fields are +4=0x39 (57), +6=4, +8=0x39 (57). Therefore:
- glyph-byte pool at +0x3C is 112×57 = 6,384 bytes;
- 44-byte records at +0x34 occupy 2,508 bytes;
- 64-byte records at +0x38 occupy 256 bytes.

`0x80085FAC` initializes the working structure. Its pointer at working+8 starts at descriptor+0x3C; its record/cache fields are initialized, and its final two source-resource-relative pointers are relocated at `0x8008611C–0x80086140`. This joins the W_FONT resource base and the 112-byte-per-glyph destination pool to the glyph decoder below.

### 7.2 Character-to-glyph lookup and 26-byte bitmap expansion: 0x80086508

- Function range: `0x80086508–0x800866A0`.
- Resource-1 payload offset: `0x1A750`; absolute EPICA file offset: `0x3CF50`.
- Direct callers in Resource 1: `0x8008674C` and `0x800867B0`, both from string parser/sequencer `0x800866A4`.

Inputs are two unsigned bytes in a0/a1 and the descriptor in a2. The routine:
1. Calls `0x8001ED68` with the two byte values; returned v0 is used as a 16-bit-table index.
2. Reads the relocated table pointer from W_FONT resource+0 and the relocated bitmap-base pointer from resource+4.
3. Loads glyph ID = `u16[table + 2*index]`.
4. Locates bitmap = `bitmap_base + 26*glyph_id`.
5. Reads 13 little-endian halfwords (26 source bytes). For each source halfword it extracts 8 pairs of low bits and writes one output byte as `bit0 | (bit1 << 4)`. Thus each source halfword emits 8 bytes; 13 iterations emit 104 bytes.
6. Clears the next 8 bytes and advances the working cache pointer by 112 bytes. The 112-byte allocation stride is exact: 104 decoded bytes plus 8 cleared bytes.
7. If descriptor halfword +0x1E bit 0 is set, it runs an additional 0x34-halfword post-processing pass over the cached result. The mode's semantic name is not assigned here.
8. Copies descriptor +0x18/+0x1A metadata into the working record and advances its record pointer by 0x2C (44) bytes.

This is direct proof that the W_FONT first two relocated pointers are consumed as a glyph-index table and glyph-bitmap base. The 26-byte source glyph is expanded into a fixed 112-byte cache cell; this is not an inference from the resource header alone.

### 7.3 String sequencing and placement: 0x800866A4 → 0x80086A3C/0x80086A64

- Parser/sequencer `0x800866A4`: range `0x800866A4–0x800868BC`; Resource-1 payload offset `0x1A8EC`; absolute EPICA offset `0x3D0EC`.
- Entry wrapper `0x80086A3C`: range `0x80086A3C–0x80086A60`; payload offset `0x1AC84`; absolute EPICA offset `0x3D484`.
- Layout/record builder `0x80086A64`: range `0x80086A64–0x80086B9C`; payload offset `0x1ACAC`; absolute EPICA offset `0x3D4AC`.

`0x800866A4` walks a NUL-terminated byte string. For lead bytes whose `byte & 0xE0` is 0x80 or 0xE0, it reads a second byte; special pair `0x81 0x40` takes a spacing/position adjustment branch rather than calling the glyph decoder. Other two-byte pairs go to `0x80086508`. The single-byte route normalizes the byte and indexes the two adjacent byte tables based at `0x8006A8C8/0x8006A8C9`, then calls the same glyph decoder. ASCII space, line-feed, and control cases update layout state without creating a glyph. The routine returns the number of decoded glyphs/entries it accumulated. The exact character encoding name is not assigned solely from these branches.

`0x80086A3C` sign-extends its second argument and tail-calls the internal layout worker `0x80086A64` with mode argument a3=0. `0x80086A64`:
- selects a **64-byte slot/state record** from descriptor+0x38 using the signed position/index argument (`slot_record = *(descriptor+0x38) + 64*index`);
- reads `lh[slot_record+2]` as an index into the separate **44-byte per-string/layout-record array** at descriptor+0x34 (`layout_record = *(descriptor+0x34) + 44*lh[slot_record+2]`);
- points working-structure+4 at that 44-byte record;
- takes the string pointer and descriptor as input, calls `0x800866A4` to parse the string and populate glyph-cache entries, then stores the returned glyph count/index in the working list;
- updates the 44-byte record's length/placement fields from the slot record and descriptor coordinates;
- when descriptor halfword +0x22 equals 1, calls the upload routine `0x8008638C`.

Resource-1 call sites of wrapper `0x80086A3C` are `0x8006C840`, `0x8006C850`, `0x8006EC98`, `0x8006EDD8`, and `0x8006F054`. For the first two, the caller passes the string from its local table and position from object halfwords `+0x1768` or `+0x3B48`; all pass descriptor pointer G+0x240. These are concrete runtime users of the W_FONT-backed string path, though their individual UI/message semantic labels are not assigned here.

### 7.4 Glyph atlas upload to VRAM: 0x8008638C

- Function range: `0x8008638C–0x80086504`.
- Resource-1 payload offset: `0x1A5D4`; absolute EPICA file offset: `0x3BDD4`.
- Called directly by `0x80086A64` at `0x80086B70`, when descriptor halfword +0x22 is 1. `0x80086178` also registers `0x8008638C` through callback-registration helper `0x80012F94` at `0x8008634C–0x80086354`.

The routine consumes the pending glyph/run list at working structure+0x14/+0x18 and reads the glyph pixel bytes from descriptor+0x3C. It groups adjacent glyph slots without crossing the 18-row boundary:
- slot column = `floor(slot / 18)`;
- slot row = `slot % 18`;
- upload X = descriptor+0x0A + 4×column;
- upload Y = descriptor+0x0C + 14×row;
- RECT width = 4 (16-bit words);
- RECT height = 14×the contiguous run length (clamped to the remaining rows in that 18-row column);
- source advances by 112×run length bytes.

It calls `0x80031348` with the rectangle and glyph-cache source pointer. The already-documented wrapper dispatches the graphics backend's LoadImage operation. The dimensions match the per-glyph cache stride exactly: 4 words × 2 bytes × 14 rows = 112 bytes. Therefore W_FONT's glyphs are not merely decoded in RAM: the overlay issues actual rectangular LoadImage uploads for their atlas cells. The separate ordering-table insertion path is established in §7.7; the exact packet primitive type and texture-page/draw semantics remain unresolved.

### 7.5 Revised conclusion

**Confirmed:** Resource-1 reads W_FONT, uses its first relocated pointer as a 16-bit character/code-to-glyph-ID table, uses its second relocated pointer as the 26-byte-per-glyph bitmap base, expands each glyph to a 112-byte cache cell, sequences string bytes into glyph records, and uploads contiguous cached glyph runs with `LoadImage` rectangles. This is a real glyph-atlas preparation/upload path, not merely an allocated but unread resource.

**Still open:** the semantic names of descriptor fields and the special descriptor +0x1E mode; the exact text encoding label; the mapping from the five call sites to individual screens/messages; and the downstream OT traversal/display invocation and exact draw ordering; which named screens/messages correspond to each wrapper call site. The GPU packet type and the page bits are resolved in §7.8.


### 7.6 Byte-pair index arithmetic: PS-X EXE helper 0x8001ED68

Resource-1 glyph decoder `0x80086508` is the only direct JAL caller of boot-EXE helper `0x8001ED68` found across the boot EXE and four overlay disassemblies; the call is at Resource-1 VA `0x80086524`, with the delay-slot instruction masking the second byte to u8. The helper is an independent leaf routine at PS-X EXE VA `0x8001ED68–0x8001EDF0` (file offset `0xF568`, including the 0x800-byte PS-X EXE header). Do not confuse it with the adjacent descriptor-taking helper `0x8001EDF4`, which is called by the EXE's separate Resource-5 text path.

Let `lead = u8(a0)`, `trail = u8(a1)`. The instructions implement the following exact arithmetic:

If `lead < 0x88`:
```text
row = lead - 0x81
if trail & 0x80:
    index = 188*row + trail - 0x41
else:
    index =  47*row + trail - 0x40
```

If `lead >= 0x88`:
```text
mapped_lead = ((lead & 0x40) ? lead + 0x38 : lead + 0x78) & 0xFF
if trail & 0x80:
    index = 188*mapped_lead + trail - 1 + 0x252
else:
    index =  47*mapped_lead + trail + 0x252
```

The constants are instruction-derived: `47 = 3*16-1`; when the second byte has bit 7 set, the routine multiplies this stride by four to obtain `188`, decrements the second byte by one, and adds the branch-specific base correction. A direct numeric cross-check is `lead=0x82, trail=0xA0 → 188 + 0xA0 - 0x41 = 283`, matching the previously documented lookup example for code pair `0x82A0`.

This records the executable's exact index transform, **not an encoding-name assertion**. The parser accepts specific high-byte classes and handles `0x81 0x40` as a spacing control before calling the decoder; other input validity constraints and the semantic naming of the resulting code space are not assigned solely from this arithmetic. The returned index is multiplied by two and applied to the relocated 16-bit W_FONT table in Resource-1 `0x80086508`.


### 7.7 Ordering-table insertion and the two record arrays

The call at `0x80033DA0` is not a byte-swap helper. Its exact MIPS behavior, with `a0 = bucket_head_word*` and `a1 = packet_tag_word*`, is:

```text
old_head = *a0
old_tag  = *a1
*a1 = (old_tag  & 0xFF000000) | (old_head & 0x00FFFFFF)
*a0 = (old_head & 0xFF000000) | (a1      & 0x00FFFFFF)
```

It preserves the high byte in both words, copies the previous bucket link into the packet tag's low 24 bits, then writes the packet-tag address into the bucket head's low 24 bits. This is the PS1 ordering-table linked-list insertion operation. The helper's boot-EXE file offset is `0x245A0`; Resource-1 calls it from its text initializer at `0x800862F0` and `0x8008633C`.

Resource-1 text initializer `0x80086178` is called directly from `0x8006C9A0`. That caller supplies the same pointer derived as `*(parent+4)+4` to the earlier insertion at `0x8006C990` and then to `0x80086178`, with descriptor `G+0x240`. Inside `0x80086178`, the calls at `0x800862F0` and `0x8008633C` use the supplied bucket-head pointer as a0 and two separately computed packet-tag addresses as a1:
- first tag pointer: 44-byte record base at descriptor+0x34, plus `44*slot_index`, plus `20*selector_from_0x80034450 + 4`;
- second tag pointer: working-object base at descriptor+0x30, plus `0x9C + 8*selector_from_0x80034450`.

The array roles are distinct and now explicitly separated:
- descriptor+0x38: `64 * s16[descriptor+6]` bytes, addressed as 64-byte slot/state records. Function `0x8008690C` initializes one such record; `0x80086A64` selects it by signed index.
- descriptor+0x34: `44 * s16[descriptor+8]` bytes, addressed as 44-byte per-string/layout records. The selected slot record's halfword +2 chooses the corresponding 44-byte record; `0x80086A64` points working+4 at it and fills its count/placement fields.

**What this proves:** the W_FONT path does more than upload glyph pixels. The initializer links packet-tag words associated with the text records into an ordering-table chain, and the per-string records are connected to the OT head by the exact linked-list insertion primitive. This establishes ordering-table submission for the path. The exact packet words and their initialization are further resolved in §7.8: the 20-byte packets are GP0 `0x64` textured-sprite (`SPRT`) packets, and the 8-byte packets are `DR_TPAGE` commands. The later OT consumer/display timing is outside this static call-chain proof.


### 7.8 Exact GPU packet types, UV/CLUT, and texture-page setup

This section follows the packet bytes initialized by `0x80085FAC` and populated/linked by `0x80086178`. It closes the packet-type ambiguity left in §7.7.

#### 7.8.1 Two 20-byte GP0 0x64 sprite packets per 44-byte record

For each 44-byte record at descriptor+0x34, initializer `0x80085FAC` creates two 20-byte packets whose tag-start addresses are:
- record+0x04;
- record+0x18 (24 decimal).

The setup is split across helpers/caller stores:
- `0x80033E90` writes tag length byte 4 at packet+3 and GP0 command byte `0x64` at packet+7.
- The caller sets packet RGB bytes +4/+5/+6 to `0x80,0x80,0x80`.
- The caller sets packet width halfword at +0x10 to 16 and height halfword at +0x12 to 14.
- Later, `0x80086178` fills XY, UV, and CLUT fields for the selected packet.

The resulting 20-byte layout is:

| Packet offset | Field | Runtime source/value |
|---:|---|---|
| +0..+3 | OT tag | +3 length byte = 4; low 24 bits become previous OT link on insertion |
| +4..+6 | RGB | 0x80, 0x80, 0x80 |
| +7 | GP0 command | 0x64 |
| +8..+9 | XY X | selected 44-byte layout record halfword +0 plus slot-record halfword +0x10 |
| +10..+11 | XY Y | selected layout record halfword +2 plus slot-record halfword +0x12 |
| +12 | U | 16 × floor(index/18) |
| +13 | V | 14 × (index mod 18) |
| +14..+15 | CLUT | slot/state record halfword +0x14 |
| +16..+17 | width | 16 |
| +18..+19 | height | 14 |

GP0 command byte `0x64` is the variable-size textured rectangle/sprite command; with the 20-byte tag+command+XY+UV/CLUT+WH layout, these are `SPRT` packets. The two copies are separately initialized and one is selected at runtime by the value returned from `0x80034450`. That helper reads global halfword `0x8006819C`; its initializer `0x80033F44` sets it to 0, and function `0x80034630` toggles it with `sltiu old_value,1`, so the value domain is exactly 0/1 for this writer path. Its higher-level purpose remains unnamed.

The selected halfword at slot-record+2 is used both to select the corresponding 44-byte layout record and as the index for the atlas-cell coordinates:
`U = 16*floor(index/18)`, `V = 14*(index mod 18)`.
This gives 18 atlas rows per column. The CLUT value is copied from slot-record+0x14. The sprite rectangle is 16×14 pixels, matching the glyph tile dimensions and the 112-byte 4bpp cache cell (16×14 / 2 = 112).

#### 7.8.2 Two 8-byte DR_TPAGE packets

The 0xC4-byte working object contains two 8-byte command packets at working+0x9C and working+0xA4. During `0x80085FAC`:
1. It calls `0x80033D40` with `a0=0`, `a1=1`, `a2=descriptor+0x0A`, `a3=descriptor+0x0C`. The helper packs the page parameter:
   ```text
   page = ((a0 & 3) << 7)
        | ((a1 & 3) << 5)
        | ((a3 & 0x100) >> 4)
        | ((a2 & 0x3FF) >> 6)
        | ((a3 & 0x200) << 2)
   ```
2. For the concrete descriptor created by `0x8006DDC4`, descriptor+0x0A=0x3C0 and descriptor+0x0C=0x100. The helper therefore returns `0x3F`.
3. It calls `0x80033ED0` twice, once for each 8-byte packet, with `a1=0`, `a2=1`, and `a3=0x3F`. The helper sets tag length byte +3 to 1 and stores the command word:
   `0xE1000200 | (a3 & 0x9FF) = 0xE100023F`.
4. The two packets therefore each contain the GP0 `E1` draw-mode/texture-page command `0xE100023F`.

For the computed page parameter `0x3F`, the packed page fields correspond to X page index 15 (VRAM X=960), Y page 1 (VRAM Y=256), ABR field 1, and depth field 0. Bit `0x200` is also present in the stored command because the caller passes `a2=1` to `0x80033ED0`. The command's exact stored value is **`0xE100023F`**, not `0xE100003F`; the latter would omit the helper's explicit 0x200 bit.

`0x80086178` selects one of the two command packets using the same selector from `0x80034450`, computes its address as working+0x9C+8×selector, and inserts it into the OT with `0x80033DA0`. The sprite packet selected from the 44-byte record is inserted with the other call to the same OT helper. Thus the chosen `DR_TPAGE` packet and its `SPRT` packet are both linked to the supplied OT bucket/head.

#### 7.8.3 Revised rendering-path conclusion

**Confirmed from code:** W_FONT source table/bitmaps → 112-byte glyph cache cells → string/layout records → 16×14 GP0 0x64 SPRT packets with UV/CLUT/XY → selected GP0 E1 DR_TPAGE packet (`0xE100023F`) → both packet tags inserted into the ordering table.

**Still open:** the higher-level purpose of the binary selector at global `0x8006819C` (its observed value domain is 0/1 and it alternates); why two alternate sprite/TPage packet sets are maintained; which named screens/messages correspond to each wrapper call site. The downstream submission is now traced through the concrete backend method to GPU DMA2 linked-list mode in §7.11; the GPU performs linked-list traversal from the submitted OT tail. The GPU packet type and page bits are no longer open.


### 7.9 Alternating packet selector source and bounds

`0x80034450` is a leaf accessor: it returns signed halfword at global `0x8006819C`. The W_FONT initializer `0x80086178` saves this returned value and uses it in both pair offsets:
- sprite tag: `record+4 + 20*selector`;
- `DR_TPAGE` tag: `working+0x9C + 8*selector`.

The direct writer/initializer evidence in the boot EXE:
- `0x80033F44` stores zero to global `0x8006819C` during graphics-state initialization.
- Function `0x80034630–0x8003468C` reads the current value at `0x80034660`; `sltiu value,1` at `0x8003466C` produces 1 when the old value is 0 and 0 when the old value is 1 (and the same formula maps any unexpected nonzero value to 0). The result is stored back at `0x8006819C` at `0x80034678`.
- `0x80034450` reads the same global at `0x80034454`.

Thus the selector's initialized/recurrent value domain is exactly `{0,1}` and the two packet copies are selected alternately by a one-bit state. The call-sequence trace in §7.10 resolves its immediate purpose: the selector chooses one of two OT backing pointers at globals `0x8009839C` / `0x800983A0`, and the selected pointer is stored at `G+0x1E8`. This proves alternate OT-storage selection. It does not by itself prove a full display-frame/page flip.


### 7.10 OT selection, initialization, and DrawOTag execution

This section follows the packet tags from §7.8 through the actual Resource-1 render call. It establishes more than OT linkage: the selected OT object's tail is passed through the PS-X EXE DrawOTag wrapper to the active graphics backend.

#### 7.10.1 Selector chooses one of two OT backing pointers

Resource-1 `0x8006C8DC–0x8006C95C` (called from `0x8006C7F8`) does the following:
1. Calls EXE helper `0x80034450`; its return is stored at Resource-1 global-state offset `G+0x1FA`.
2. If the returned selector is zero, it loads the backing pointer from global `0x8009839C`; if nonzero, it retains the pointer loaded from global `0x800983A0`.
3. Stores the selected pointer at `G+0x1E8`.
4. Calls `0x80035280(0,0,selected)` and `0x80035280(0,0,selected+0x4014)`, initializing two OT objects at offsets 0 and `0x4014` within the selected backing block.
5. Calls `0x800354F0` with `selected+0x4E50`; the target function is a short global-pointer store, and no additional OT semantics are assigned to it here.

Combined with §7.9, the selector domain is exactly 0/1. This is now proven to select **one of two OT backing pointers**, not merely two alternate sprite/TPage command copies. The code does not by itself establish that the same selector is a display framebuffer/page flip; keep that separate.

#### 7.10.2 OT object layout and tail pointer

EXE helper `0x80035280` has entry/range `0x80035280–0x800352D4`. For an OT object pointer `OT` and 16-bit arguments `a0/a1`, it:
- stores `a0` at `OT+8` and `a1` at `OT+0x0C`;
- reads the pre-existing OT depth/log field from `OT+0`;
- reads the OT bucket-array base pointer from `OT+4`;
- computes and stores `OT+0x10 = *(OT+4) + (4 << *(OT+0)) - 4`;
- calls `0x80031588` (the `ClearOTagR` wrapper) with the bucket base and count `1 << a1`.

Resource-1 passes `a0=0,a1=0` for both OT objects, so the ClearOTagR count passed by this initialization is exactly 1. This does not assign a value to the pre-existing depth/log field at OT+0; its value is read from the OT structure and is the exponent used in the tail formula.

EXE helper `0x80035250` (range `0x80035250–0x80035270`) is a small DrawOTag adapter: it loads the computed end/tail pointer from `OT+0x10` into a0, then calls `0x80031690`.

#### 7.10.3 The DrawOTag wrapper and backend dispatch

EXE function `0x80031690–0x800316FC` is identified by its debug string at PS-X EXE file offset `0x26BC` (runtime VA `0x80011EBC`): `DrawOTag(%08x)...`. It performs an indirect call through a statically initialized interface table:

- It loads the pointer from global `0x8005C26C`; the original EXE data word at file offset `0x4CA6C` is `0x8005C22C`.
- The table begins at VA `0x8005C22C` (EXE file offset `0x4CA2C`). Its slot at +8 is `0x80032F10`; its slot at +0x18 is `0x80032E74`.
- The wrapper loads `a0 = [interface+0x18]`, retains the OT tail pointer in `a1`, sets `a2=0`, loads the method from `[interface+8]`, and calls it indirectly at `0x800316E8`; the delay slot sets `a3=0`. Thus the actual method target and callback are both recoverable from the original EXE's initialized table.
- The adjacent global `0x8005C270` is a separate diagnostic callback pointer initialized to `0x80030310` (file offset `0x4CA70`). It is used only by the conditional `DrawOTag` log path at `0x800316B0–0x800316C8`; it is not the backend method slot.

The concrete method/callback behavior is traced in §7.11. The corresponding ClearOTagR wrapper is EXE function `0x80031588–0x80031630`; its debug string is at file offset `0x26A4`, `ClearOTagR(%08x,%d)...`. It dispatches through the same interface object, using method pointer at `interface+0x2C`, with the OT base and requested count. The helper also maintains the tag-link sentinel words used by the OT API.

#### 7.10.4 Resource-1 call sequence that submits W_FONT packets

Resource-1 render routine `0x8006C960–0x8006C9E4` (called from `0x8006C8A4`) performs the actual W_FONT submission sequence:
1. Loads selected OT object pointer `s1 = *(G+0x1E8)`.
2. Inserts its own packet tag `s1+0x50EC` into the bucket at `*(s1+4)+4` using `0x80033DA0` at `0x8006C990`.
3. Calls the W_FONT initializer `0x80086178` at `0x8006C9A0`, passing the same bucket head `*(s1+4)+4` and descriptor `G+0x240`. The initializer inserts the selected `SPRT` and `DR_TPAGE` packet tags into that OT chain, as shown in §§7.7–7.8.
4. Calls `0x80014A98` and `0x80012D80` (these remain separately documented callback/dispatch operations; no further semantics are inferred here).
5. Calls `0x80035250(s1+0x4014)` at `0x8006C9B8`, then `0x80035250(s1)` at `0x8006C9C0`. Thus both OT objects are submitted to DrawOTag, with the object containing the W_FONT packet chain submitted second.

The two DrawOTag calls go through `0x80035250 → 0x80031690 → (*(interface+8))(interface+0x18, OT_tail, 0, 0)`. This closes the static code path from W_FONT packet construction through OT insertion to the backend DrawOTag entry point.

#### 7.10.5 Confirmed / open boundary

**Confirmed:** binary selector 0/1 chooses one of two OT backing pointers; selected storage contains OT objects at offsets 0 and 0x4014; object+0x10 is computed as the last bucket/tag address from its base and depth exponent; Resource-1 links W_FONT SPRT and DR_TPAGE tags to the selected object's bucket head; Resource-1 invokes DrawOTag for both OT objects; the EXE wrapper calls the runtime graphics-backend DrawOTag method.

**Open:** the runtime value of each OT depth/log field and full backing-buffer layout; why the selected storage contains two OT objects and the purpose of the +0x4014 split; the internal queue/synchronization semantics of `0x800336AC` and `0x800336E0`; the complete lifecycle/priority semantics of DPCR beyond the confirmed DMA2 enable-bit set; whether the selector also flips display buffers; and which named screens/messages correspond to each Resource-1 call site. The I_MASK read/replace operation is documented in §7.13. The backend method target and GPU DMA2 linked-list submission are no longer open.


### 7.11 Concrete DrawOTag backend and GPU DMA2 linked-list submission

This section resolves the indirect method left open at the end of §7.10. The original PS-X EXE contains a statically initialized interface table and the concrete method/callback pair; the callback's MMIO writes match the PlayStation GPU DMA2 linked-list submission sequence.

#### 7.11.1 Interface table contents

PS-X EXE file-to-VA mapping is `VA = 0x80010000 + (file_offset - 0x800)`.

- The global pointer at VA `0x8005C26C` (file offset `0x4CA6C`) contains `0x8005C22C`.
- The table at VA `0x8005C22C` (file offset `0x4CA2C`) contains `0x80032F10` at +8 and `0x80032E74` at +0x18.
- The separate diagnostic global at `0x8005C270` (file offset `0x4CA70`) contains `0x80030310`; this is the formatter/logger callback used by the optional diagnostic branch in `0x80031690`, not the DrawOTag method.
- The table values are present in the original executable image, so no runtime method registration or overlay-dependent interpretation is required for this dispatch pair.

#### 7.11.2 Backend method 0x80032F10

- Entry: `0x80032F10`, PS-X EXE file offset `0x23710`; return: `0x800331B8`, delay slot `0x800331BC`.
- The DrawOTag wrapper supplies `a0=0x80032E74` (callback), `a1=OT tail`, `a2=0`, `a3=0`.
- The method saves these as `s3=callback`, `s0=OT tail`, `s1=0`, and `s2=0`. It initializes the shared timer window through `0x800336AC` (§7.14) and polls the GPU queue/recovery helper `0x800336E0` (§7.15). It also reaches the 16-bit I_MASK read/replace helper `0x800422AC` (§7.13) on its recovery branch.
- At `0x80033010–0x80033018`, it sets `a0=s0` (the OT tail), calls `s3` through `jalr` at `0x80033014`, and sets `a1=s2=0` in the delay slot. The callback is therefore invoked with `(OT tail, 0)`.
- The routine then continues its queue bookkeeping and returns a masked queue-index difference. The queue-slot state machine is still a separate open target; this is not treated as a software traversal of OT packet links.

#### 7.11.3 Callback 0x80032E74 programs GPU linked-list DMA

- Entry: `0x80032E74`, PS-X EXE file offset `0x23674`; return: `0x80032EB4`, delay slot `0x80032EB8`.
- The callback dereferences four hardware-register pointers stored in the EXE data region:
  - global `0x8005C37C` → `0x1F801814` (GP1);
  - global `0x8005C380` → `0x1F8010A0` (DMA channel 2 MADR);
  - global `0x8005C384` → `0x1F8010A4` (DMA channel 2 BCR);
  - global `0x8005C388` → `0x1F8010A8` (DMA channel 2 CHCR).
- Its exact writes are:
  1. `0x04000002` to GP1: command GP1(04h), DMA direction value 2 (CPU-to-GPU / GP0 write-FIFO-empty request mode).
  2. Callback argument `a0` (the OT tail pointer) to DMA2 MADR.
  3. Zero to DMA2 BCR (unused for linked-list mode).
  4. `0x01000401` to DMA2 CHCR (start, RAM-to-GPU, DMA2 linked-list mode).
- A second direct call to the same callback exists at `0x8003291C`; its delay slot supplies `a0=0x80066790`. This is a separate static-list submission path and confirms that the callback is reusable outside the DrawOTag interface call.
- The callback itself does not write DPCR. In queue helper `0x800336E0`, the code performs two distinct register operations: `0x800337B0` loads global `0x8005C388` → `0x1F8010A8` (DMA2 CHCR), and `0x800337B8` writes `0x00000401` to CHCR; separately, `0x800337C0` loads global `0x8005C398` → `0x1F8010F0` (DPCR), `0x800337C8` reads DPCR, `0x800337D0` ORs `0x00000800`, and `0x800337D4` writes it back. The DPCR operation sets bit 11 (DMA2 enable) and retains the other bits read from DPCR.

The MMIO address/value interpretation matches the PlayStation GPU/DMA register definitions and the documented DMA2 linked-list send sequence: [PSX-SPX — sending the OT via DMA2 linked-list mode](https://psx-spx.consoledev.net/psx-spx.pdf#page=51), [DMA channel linked-list mode](https://psx-spx.consoledev.net/dev/ps1/system/dmachannels/). In particular, the reference sequence identifies GP1(04h)=`04000002h`, D2_MADR=OT list start, D2_BCR=0, and D2_CHCR=`01000401h`.

#### 7.11.4 Updated boundary

**Confirmed:** Resource-1 W_FONT sprite and texture-page packets are linked into the selected OT; Resource-1 submits the two OT objects through EXE `0x80035250`; `0x80031690` dispatches to static method `0x80032F10` with callback `0x80032E74`; the method calls that callback with the OT tail; and the callback programs GP1 plus DMA2 MADR/BCR/CHCR for GPU linked-list mode.

**Still open:** queue-cursor producer/consumer semantics and synchronization across other queue helpers called by `0x80032F10`; the Timer 1 mode/clock calibration behind the `0xF0` delta; the full DPCR priority policy beyond enabling DMA2 in the recovery path; runtime values for OT depth and exact backing-buffer allocation; whether the alternating OT selector also controls display-buffer flipping; and the named UI screens/messages represented by the Resource-1 callsites. The I_MASK read/replace operation is documented in §7.13, the timer window in §7.14, and the GPU timeout/recovery branch in §7.15. GPU hardware, rather than an additional CPU-side packet walker at this point, consumes the linked list.



### 7.12 DMA2 enable bit is set by the DrawOTag queue helper

A follow-up pass over the helper called by backend method `0x80032F10` found the DPCR write that is not present in the low-level GPU callback.

- Register pointer global `0x8005C398` (EXE file offset `0x4CB98`) contains `0x1F8010F0`, the DMA control register (DPCR).
- In helper `0x800336E0`, the writes are distinct: `0x800337B8` writes `0x00000401` to DMA2 CHCR through global `0x8005C388` → `0x1F8010A8`; `0x800337C8` reads DPCR through global `0x8005C398` → `0x1F8010F0`, `0x800337D0` ORs `0x00000800`, and `0x800337D4` writes the result. Thus DPCR bit 11 (DMA2 enable) is set by the queue helper, but the `0x401` value belongs to CHCR, not DPCR.
- This is consistent with the callback `0x80032E74` starting DMA2 through CHCR only after the queue/backend path has ensured the channel enable bit is set.
- The callback itself remains a pure GP1/DMA2 MADR/BCR/CHCR setup path; do not attribute DPCR programming to it.
- **Boundary:** the exact reason for the initial `0x401` write, the full priority policy for other DMA channels, and all other DPCR writers/initializers have not yet been exhaustively audited. The DMA2 enable-bit producer in this path is no longer open.



### 7.13 0x800422AC reads and replaces the PS1 I_MASK register

The helper called by the DrawOTag queue path is not a GPU/DMA register helper. Its data pointer resolves to the PlayStation interrupt-mask register.

- Function entry `0x800422AC`, PS-X EXE file offset `0x323AC`; leaf routine, no stack frame.
- At `0x800422AC–0x800422B0`, it loads the dword pointer from global `0x80062EAC`. The original EXE data word is at file offset `0x536AC` and equals `0x1F801074`.
- At `0x800422B8`, it reads an unsigned halfword from [pointer] into `v0`; at `0x800422BC` it returns, with delay slot `0x800422C0` storing incoming `a0` as a halfword to the same address. Therefore it returns the previous I_MASK value and replaces I_MASK with the caller-supplied low 16 bits. Do not describe this as an atomic exchange: it is a separate halfword load followed by a halfword store in the return delay slot.
- PS1 hardware mapping identifies `0x1F801074` as I_MASK, a read/write interrupt-mask register. Reference: [PSX-SPX — Interrupts / I_MASK](https://psx-spx.consoledev.net/ps1/system/interrupts/).
- In `0x800336E0`, callsite `0x80033784` supplies `a0=0` in the delay slot at `0x80033788`. The returned previous mask is saved at global `0x8005C3AC` (store at `0x800337A0`). Before returning from the error/recovery path, callsite `0x80033800` reloads the saved value into `a0` from `0x8005C3AC` and calls `0x800422AC`, restoring the previous I_MASK.
- A complete aligned-word JAL scan of the original PS-X EXE finds nine direct callers: `0x80032F7C`, `0x80033024`, `0x80033178`, `0x800331EC`, `0x80033378`, `0x80033430`, `0x80033544`, `0x80033784`, and `0x80033800`. This is a static direct-call census; computed/indirect references are not claimed absent.

**Confirmed:** `0x800422AC` is an I_MASK read-and-replace leaf helper. In the DrawOTag queue recovery branch, setting I_MASK to zero is paired with saving the old value and restoring it after GPU/DPCR recovery writes.

**Open:** the precise semantics and interrupt-state context of its other seven direct caller sites; whether other code uses the same helper by indirect or function-pointer dispatch.



### 7.14 0x800336AC initializes the queue time window

Resource-1's DrawOTag backend method calls `0x800336AC` before the queue path. This short helper initializes a timer-derived deadline and clears a shared count field.

- Entry `0x800336AC`, return `0x800336D8`; PS-X EXE file offset `0x23EAC`.
- At `0x800336B4`, it calls `0x80041F10`; delay slot `0x800336B8` passes `a0=-1`.
- For this negative argument, `0x80041F10` takes its direct-return path: it reads the pointer at global `0x80061DB0` (original data at file offset `0x525B0`) which equals `0x1F801110`, the PS1 Timer 1 COUNT register; obtains a stable counter sample; subtracts the low-16-bit baseline at global `0x80061DB4`; masks the result to 16 bits; and returns it in `v0`. The timer register identity and its H-blank clock source are documented by [PSX-SPX — Timers](https://psx-spx.consoledev.net/ps1/system/timers/).
- `0x800336BC` adds `0xF0` to the returned 16-bit delta and `0x800336C4` stores the result at global `0x8005C3B0` (file offset `0x4CBB0`).
- `0x800336CC` clears global `0x8005C3B4` (file offset `0x4CBB4`) to zero.
- The consumer `0x800336E0` calls the same `0x80041F10(-1)` and compares its result with `0x8005C3B0`; it increments `0x8005C3B4` while the deadline has not expired, and enters its GPU timeout/recovery branch when the deadline has passed or the count cap is exceeded. Exact branches, diagnostic arguments, register writes and return values are detailed in §7.15.
- Direct EXE JAL callers of `0x800336AC` in the original image: `0x800326A0`, `0x80032964`, `0x80032B9C`, `0x80032F34`, and `0x80033580`.

**Confirmed:** `0x800336AC` samples the Timer 1-based elapsed counter through `0x80041F10(-1)`, sets a deadline at current delta + `0xF0`, and resets the associated retry/iteration count to zero.

**Open:** the exact unit/elapsed-time calibration of the Timer 1 delta (its counter source can be configured through Timer 1 mode); why callers share this timing state; and how each caller's work loop interacts with `0x800336E0`.



### 7.15 0x800336E0 GPU timeout detection and recovery

Function `0x800336E0` consumes the Timer 1 delta/deadline initialized by §7.14. Its own diagnostic string explicitly names the failure as a GPU timeout, and the recovery path stops DMA2, acknowledges the GPU IRQ, resets the GP0 command buffer, and restores the previous interrupt mask.

#### 7.15.1 Deadline and retry-count checks

- Entry `0x800336E0`, return `0x8003381C`, delay slot `0x80033820`; PS-X EXE file offset `0x23EE0`.
- At `0x800336E8`, it calls `0x80041F10` with `a0=-1` supplied in the delay slot at `0x800336EC`.
- It loads global `0x8005C3B0` at `0x800336F4`; `slt` at `0x800336FC` and branch `0x80033700` test whether the stored deadline is less than the current 16-bit Timer 1 delta. If so, it jumps directly to the recovery block at `0x80033734`.
- If the time limit has not expired, it loads the pre-increment value from global `0x8005C3B4`, increments it, and stores the incremented value back at `0x80033720`.
- The limit constant is `0x000F0000`: the `lui $2,0xF` at `0x80033724` forms that value, and `slt $2,$2,$4` at `0x80033728` checks whether the **old** counter value exceeds `0x000F0000`. If it does not, branch `0x8003372C` goes to the normal return block `0x80033810`; if it does, execution falls through to recovery. Thus the counter is a secondary bounded-poll guard, not a `0xF000` limit.
- Normal path returns `v0=0` at `0x80033810`. Recovery path sets `v0=-1` in the delay slot of the jump at `0x8003380C`, then returns through the common epilogue. This matches direct callers that branch on nonzero as an error/recovery result.

#### 7.15.2 Timeout diagnostic

- Diagnostic format string: VA `0x80011F1C`, file offset `0x271C`: `GPU timeout:que=%d,stat=%08x,chcr=%08x,madr=%08x\n`.
- Recovery code at `0x80033734–0x80033780` loads:
  - queue/cursor difference: global `0x8005C39C` minus global `0x8005C3A0`, masked to 6 bits (`& 0x3F)) in the delay slot at `0x80033780`;
  - GPU status: 32-bit read through global `0x8005C37C` → `0x1F801814`;
  - DMA2 channel control: read through global `0x8005C388` → `0x1F8010A8`;
  - DMA2 memory address: read through global `0x8005C380` → `0x1F8010A0`, saved at stack+0x10 as the fourth argument.
- It calls the logger/formatting entry `0x80030310` at `0x8003377C` with the format string and these four values. This is direct evidence that the branch treats the condition as a GPU timeout and records the queue position, GPUSTAT, DMA2 CHCR and DMA2 MADR.

#### 7.15.3 DMA/GPU recovery and interrupt-mask restoration

1. At `0x80033784`, it calls `0x800422AC` with `a0=0`; §7.13 establishes that this saves the old I_MASK and writes zero to `0x1F801074`. The old mask is stored at global `0x8005C3AC` at `0x800337A0`.
2. It clears both queue indices: producer/write index `0x8005C39C` is set to zero at `0x800337A8`, and consumer/read index `0x8005C3A0` is set to zero at `0x8003378C`. Global `0x8005C3A4` is not a queue index; it stores the previous I_MASK in the producer's critical section (store at `0x80032F90`, restore through `0x800422AC` at `0x80033024`).
3. It writes `0x00000401` to DMA2 CHCR via `0x8005C388` → `0x1F8010A8` at `0x800337B8`. This is a CHCR write, not a DPCR write.
4. It reads DPCR via `0x8005C398` → `0x1F8010F0`, ORs `0x00000800`, and writes the result at `0x800337D4`. This sets the DMA2 enable bit while preserving the other current DPCR bits.
5. It writes `0x02000000` to GP1 (`0x1F801814)) at `0x800337E4`: GP1(02h), acknowledge GPU IRQ1.
6. It writes `0x01000000` to GP1 at `0x800337F4`: GP1(01h), reset command buffer / clear FIFO and CLUT cache. This is **not** GP1(00h) full GPU reset.
7. At `0x80033800`, it reloads the saved I_MASK from `0x8005C3AC` and calls `0x800422AC` to restore it.

The GP1 command meanings are cross-checked against [PSX-SPX — GPU Display Control Commands](https://psx-spx.consoledev.net/graphicsprocessingunitgpu/) and the [PS1 Wiki GP1 command table](https://psx.wiki/hardware/gpu/gp1/).

#### 7.15.4 Direct callers and boundary

An aligned-word scan of the original PS-X EXE finds eleven direct JAL callers of `0x800336E0`: `0x800326CC`, `0x80032A4C`, `0x80032C80`, `0x80032D2C`, `0x80032F44`, `0x80033598`, `0x800335CC`, `0x8003391C`, `0x80033A08`, `0x80033AFC`, and `0x80033C4C`.

**Confirmed:** a Timer 1 delta past the stored limit or a retry counter already greater than `0x000F0000` triggers the diagnostic GPU-timeout branch; it logs queue/status/CHCR/MADR, saves and masks I_MASK, normalizes two queue-state words, writes DMA2 CHCR `0x401`, enables DMA2 in DPCR, acknowledges GPU IRQ1, resets the GPU command buffer, restores I_MASK, and returns `-1`. The non-timeout path returns zero.

**Open:** the runtime allocator/owner of queue storage beginning at `0x800668E0); semantic identity of auxiliary callback structure `0x8005C274–0x8005C280); complete DPCR priority policy and other writers; Timer 1 mode/clock configuration and physical duration represented by `0xF0`; caller-specific queue behavior and other backend helper routines. Producer/read indices and the 64-slot ring layout are now documented in §7.16.



### 7.16 DrawOTag queue producer/consumer and 64-slot ring

The dispatch method `0x80032F10` is the producer/submitter for a shared 64-position ring; `0x800331C0` is the consumer/drain routine. The globals previously left as anonymous timeout fields are now separated into producer index, consumer index, and interrupt-mask save slots.

#### 7.16.1 Ring indices and slot address formula

- Producer/write index: global `0x8005C39C`; initial EXE data word at file offset `0x4CB9C` is zero.
- Consumer/read index: global `0x8005C3A0`; initial EXE data word at file offset `0x4CBA0` is zero.
- Both indices are advanced modulo 64 by `(index+1)&0x3F`; producer does this at `0x8003316C–0x8003317C`, consumer at `0x80033324–0x80033330`.
- Slot stride is `0x60` bytes. Producer computes `index*3 << 5` (= `index*0x60`) and accesses each entry at:
  `0x800668E0 + 0x60*index`.
- The fixed slot fields are:
  - +0x00: callback/function pointer;
  - +0x04: first callback argument, either original caller pointer or a pointer to copied payload;
  - +0x08: second callback argument;
  - +0x0C: beginning of optional copied payload when producer argument a2/length is nonzero.
- For payload-bearing requests, producer copies `ceil(length/4)` words from the source pointer into slot+0x0C and stores that slot payload address in +0x04. For the DrawOTag call, third argument is zero, so it stores the OT tail pointer directly at +0x04 and does not copy an additional payload.
- Full condition is tested before insertion: `next_write=(write+1)&0x3F`; if `next_write==read`, the ring is full. One slot is deliberately left unused to distinguish full from empty. Thus the index arithmetic encodes 63 usable pending entries, not 64.
- Queue depth returned by `0x80032F10` and `0x800331C0` is `(write-read)&0x3F`.

**Memory boundary:** computed slot zero is at VA `0x800668E0`, beyond the PS-X EXE load image end `0x80064000` (base `0x80010000` + declared image size `0x54000`). The PS-X EXE header has zero BSS start/size fields. The binary therefore proves this address and access pattern, but does **not** by itself prove which runtime allocator or owner reserves the region. Do not label it standard EXE BSS or infer the allocation contract from the address alone.

#### 7.16.2 Producer 0x80032F10

- Entry/return: `0x80032F10–0x800331BC`; EXE file offset `0x22F10`.
- Argument preservation: a0 callback pointer → s3; a1 callback first argument/source → s0; a2 optional payload byte length → s1; a3 callback second argument → s2.
- It begins by calling `0x800336AC` (timer deadline/counter setup, §7.14).
- It first tests the direct-submit conditions associated with auxiliary globals `0x8005C274–0x8005C280`. Byte `0x8005C275` is tested at `0x80032F94`; on the zero branch, the routine writes 1 to `0x8005C27C` in the branch delay slot and continues to the GPU-ready wait. On the nonzero branch, it requires producer and consumer indices equal, DMA2 CHCR busy bit clear, and word `0x8005C280` zero to take the same direct path. Otherwise it falls through to the ring queue. The semantic names/owner of this auxiliary structure remain open.
- Direct path at `0x80032FF0–0x80033018`: polls GPUSTAT bit 26 until it is set, then calls the supplied callback directly with (source/OT pointer, second argument). It does not enqueue a slot in this branch.
- Ring-full path: computes `(write+1)&0x3F`. If it equals read, it calls timeout checker `0x800336E0`; nonzero return becomes producer return `-1`. If timeout checker returns zero, it calls drain routine `0x800331C0` and retries the index/full test.
- Enqueue critical section: calls `0x800422AC(0)` at `0x80032F7C`, saves the previous I_MASK in global `0x8005C3A4` at `0x80032F90`; fills slot fields described in §7.16.1; stores next producer index at `0x8003317C` (delay slot of the I_MASK restore call); restores the saved mask through `0x800422AC` at `0x80033178`.
- Immediately calls `0x800331C0` at `0x80033180` after insertion and returns `(write-read)&0x3F`.

#### 7.16.3 Consumer/drain 0x800331C0

- Entry/return: `0x800331C0–0x8003341C`; EXE file offset `0x231C0`.
- First reads DMA2 CHCR through global `0x8005C388` and tests bit 24 (`0x01000000`, transfer active/busy). If set, it returns immediately without consuming another entry.
- Otherwise it calls `0x800422AC(0)` at `0x800331EC` and saves the previous I_MASK in global `0x8005C3A8` at `0x8003320C`.
- If write and read indices are equal, it skips the slot loop and restores I_MASK.
- If an entry is pending, it tests CHCR bit 18 (`0x00040000`). When that bit is clear, it polls GPUSTAT bit 26 (`0x04000000`) until the GPU reports “ready to receive command word”; when CHCR bit 18 is set, this particular GPUSTAT polling branch is bypassed. The role of the CHCR bit-18 condition is not semantically assigned here.
- It computes the current read slot using the same `0x800668E0 + 0x60*read` address, loads callback/+0, arg0/+4, and arg1/+8, then performs the indirect call at `0x80033310`.
- After callback completion it advances the consumer index modulo 64. If entries remain, it checks DMA2 CHCR bit 24 and loops to another entry while the DMA channel is not active; otherwise it stops draining and restores I_MASK from `0x8005C3A8` through `0x800422AC` at `0x80033378`.
- On the empty-queue path, it optionally checks the auxiliary object rooted at `0x8005C274` and may call a function pointer at its +4 field (the call at `0x800333E8)). The meaning of this path remains open.
- Return value is queue depth `(write-read)&0x3F`.

#### 7.16.4 Queue-state globals corrected and named

| Global | Role established from instruction-level reads/writes |
|---|---|
| `0x8005C39C` | producer/write index |
| `0x8005C3A0` | consumer/read index |
| `0x8005C3A4` | saved I_MASK in producer critical section |
| `0x8005C3A8` | saved I_MASK in consumer/drain critical section |
| `0x8005C3AC` | saved I_MASK in GPU timeout recovery |
| `0x8005C3B0` | Timer 1-based deadline/delta threshold |
| `0x8005C3B4` | timeout polling/retry counter |

The three I_MASK save slots are used in different code paths; do not treat C3A4/C3A8/C3AC as ring indices or as one shared global variable.

**Confirmed:** 64-slot ring arithmetic; 0x60-byte stride; callback/argument record; optional payload-copy path; 63 usable entries; producer and consumer index roles; modulo-64 increments; I_MASK critical sections; direct-submit and ring-enqueue paths; drain's callback dispatch and depth return.

**Open:** runtime allocation/ownership of storage beginning at `0x800668E0` (the reset path clears its 0x1800-byte range but does not expose an allocator); source/setter of C277 (reverse); registrations/callers of DrawSyncCallback setter `0x80030FA4`; meaning of consumer's CHCR bit-18 gate; full call-context of other producers/consumers; how Timer 1's mode affects the deadline calibration. C275 SetGraphQueue, C276 SetGraphDebug, C27C DrawSync pending, and C280 DrawSyncCallback are documented in §§7.19–7.21.



### 7.17 0x80033420 mode-dependent DMA/GPU reset routine

The system setup path `0x80030D20` invokes EXE helper `0x80033420` with its incoming mode value. This routine resets the shared queue indices under I_MASK, then selects one of three concrete hardware-reset behaviors from the low three bits of that argument.

- Entry `0x80033420`, return `0x8003356C`; PS-X EXE file offset `0x23420`.
- At `0x80033430`, it calls `0x800422AC(0)` and saves the previous I_MASK in global `0x8005C3AC` at `0x8003344C`.
- It clears consumer/read index C3A0 at `0x80033438`, and copies that zero to producer/write index C39C at `0x80033458`.
- Mode test is `mode = a0 & 7` at `0x8003345C`. The branch partition is:
  - mode 0 or 5 → full-GPU-reset branch at `0x80033490`;
  - mode 1 or 3 → GP1 command-buffer recovery branch at `0x800334F0`;
  - modes 2, 4, 6, or 7 → neither hardware-reset block is executed; the helper restores I_MASK and proceeds to its final return/post-reset dispatch.
- **Mode 0/5 branch**:
  1. writes `0x00000401` to DMA2 CHCR through global C388 → `0x1F8010A8` at `0x8003349C`;
  2. reads DPCR through C398 → `0x1F8010F0`, ORs `0x800`, writes it back at `0x800334BC`;
  3. zero-fills `0x100` bytes at VA `0x800667D8` using memset helper `0x80033D04` (call at `0x800334CC));
  4. writes zero to GP1 through C37C → `0x1F801814` in the delay slot at `0x800334D0`, i.e. GP1(00h), full GPU reset;
  5. zero-fills the full queue-storage range `0x800668E0–0x800680DF` (size `0x1800`) through `0x80033D04` at `0x800334E0`.
- **Mode 1/3 branch**:
  1. writes `0x00000401` to DMA2 CHCR at `0x800334FC`;
  2. ORs `0x800` into DPCR and stores at `0x80033518`;
  3. writes `0x02000000` to GP1 at `0x80033528`, GP1(02h) acknowledge GPU IRQ1;
  4. writes `0x01000000` to GP1 at `0x80033538`, GP1(01h) reset command buffer.
  This branch does not issue GP1(00h) full GPU reset and does not clear the 0x1800-byte queue storage.
- At `0x80033544`, it restores the saved I_MASK from C3AC via `0x800422AC`. If `mode != 0`, it then calls helper `0x80033824` at `0x80033558`; that helper's GPU readback/TPage side effects are not semantically assigned here and remain a separate follow-up.
- Direct JAL caller of `0x80033420` found in the original EXE: `0x80030DC0`. In addition, the static dispatch table at `0x8005C22C` has `0x80033420` in slot +0x34; setup routine `0x80030D20` indirectly calls that slot at `0x80030E78` with a0=1 after initializing the C274 record. The parent setup routine is called directly from `0x80012BB4`, `0x80012BF4`, `0x80012D48`, and `0x80033FC4`.

Hardware command meanings are cross-checked against [PSX-SPX — GPU Display Control Commands](https://psx-spx.consoledev.net/graphicsprocessingunitgpu/): GP1(00h) full GPU reset; GP1(01h) reset command buffer; GP1(02h) acknowledge GPU IRQ.

**Confirmed:** this is a distinct mode-driven reset/setup helper, not the timeout-only path in §7.15. Its mode 0/5 path issues a full GP1(00h) reset and clears ring memory; its mode 1/3 path only acknowledges IRQ and resets the GP0 command buffer after DMA2/DPCR setup; both clear queue indices and preserve/restore I_MASK.

**Open:** semantic labels for reset-mode values as passed by higher-level callers; complete owner/allocator of queue storage (only the zero-fill extent is proved); remaining initialization and lifecycle of auxiliary callback structure `0x8005C274–0x8005C280`. GPU-version detection and the optional GP1(09h) VRAM-size setting in `0x80033824` are documented in §7.18.



### 7.18 0x80033824 detects GPU version and optional 2 MB VRAM support

The helper called by 0x80033420 after reset is a GPU-version probe. Its command/read sequence matches the documented PS1 GPU detection routine.

- Entry 0x80033824, return 0x800338C0; EXE file offset 0x23824.
- Register pointers in the original EXE data:
  - global 0x8005C378 (file offset 0x4CB78) → 0x1F801810 (GP0 / GPUREAD port);
  - global 0x8005C37C (file offset 0x4CB7C) → 0x1F801814 (GP1 write / GPUSTAT read).
- It first writes 0x10000007 to GP1 at 0x80033834, which is GP1(10h,index 7), request GPU version. It then reads GPUREAD through 0x1F801810 at 0x80033844 and masks to 24 bits.
- If the read value equals 2, it takes the GPU-v2 path:
  - tests input flag a0 & 8 at 0x80033894–0x80033898;
  - if clear, returns 1;
  - if set, writes 0x09000001 to GP1 at 0x800338B4 (GP1(09h), enable 512–1023 Y coordinates / second 512-line VRAM half) and returns 2.
- If the version read is not 2, it takes the older/unknown-GPU path:
  - reads GPUSTAT through GP1 at 0x80033868;
  - builds 0xE1001000 | (GPUSTAT & 0x3FFF) and writes it through GP0 at 0x80033878, restoring the GPU's GP0(E1h) rendering-attribute state from status bits;
  - performs a dummy GPUREAD read at 0x80033888;
  - returns 0.
- This helper's return value is used by setup routine 0x80030D20: it stores the return byte at 0x8005C274+0, sets byte +1 to one, and indexes two halfword lookup tables using the returned 0/1/2 value to initialize descriptor fields +4/+6.
- The helper is called only from 0x80033420 at 0x80033558 in the direct call graph examined. Its input is the original mode value passed to 0x80033420; bit 3 controls whether GP1(09h) is issued on a v2 GPU.

The observed commands and flow match the GPU-detection example in [PSX-SPX — GPU Detection (and optional VRAM size switching)](https://psx-spx.consoledev.net/psx-spx.pdf#page=49) and the [GP1(10h) / GP1(09h) command reference](https://psx-spx.consoledev.net/graphicsprocessingunitgpu/). In particular, GP1(10h,index 7) is the GPU-version query, a GPUREAD value of 2 identifies v2 in this routine, and GP1(09h) enables the second VRAM half on v2 hardware.

**Confirmed:** 0x80033824 is a GPU version probe and optional VRAM-size configuration helper, not a generic post-reset callback. Its return states 0/1/2 are consumed by the setup initializer to select table-driven descriptor values.

**Open:** why higher-level reset mode callers set bit 3; whether additional GPU versions or hardware variants need another fallback; semantic names of the descriptor halfword table entries selected by returned GPU state. The concrete lookup values and auxiliary C27C/C280 callback fields are expanded in §7.19.



### 7.19 DrawSyncCallback pending flag C27C and GPU-status lookup fields

The 0x8005C274 graphics-state record is initialized by 0x80030D20. Its C275/C276 control bytes are identified by their API diagnostic strings as SetGraphQueue and SetGraphDebug state; C27C/C280 are the pending marker and DrawSyncCallback pointer used when the queue drains.

#### 7.19.1 C274 initialization and lookup values

- Setup routine 0x80030D20 takes an incoming mode in a0 and uses base 0x8005C274.
- It zero-fills the full 0x80-byte record at 0x80030D90–0x80030D9C.
- It calls the mode-dependent reset helper 0x80033420; the returned GPU status 0/1/2 is written to byte C274+0 at 0x80030DCC.
- It writes byte value 1 to C274+1 at 0x80030DD8.
- It indexes two EXE halfword tables using status*4:
  - table A at VA 0x8005C2F4 / file offset 0x4CAF4; status 0/1/2 gives 0x0400 / 0x0400 / 0x0400; values are written to C274+4;
  - table B at VA 0x8005C300 / file offset 0x4CB00; status 0/1/2 gives 0x0200 / 0x0200 / 0x0400; values are written to C274+6.
- It fills C274+0x10 through C274+0x7F with 0xFF (0x5C bytes from +0x10 and 0x14 bytes from +0x6C). It does not assign semantic names to the table values or the other record bytes.

#### 7.19.2 Pending notification flag and callback pointer

- In producer 0x80032F10, the base pointer is C274. The instruction at 0x80032F94 reads byte C274+1; the conditional branch at 0x80032F9C has delay slot 0x80032FA0, which writes value 1 to C274+8 (= global C27C). This pending marker is written before the subsequent direct-submit/queued-submit split.
- In producer fallback conditions, word C274+0xC (= global C280) is loaded at 0x80032FE0; if it is nonzero, the producer bypasses the eligible direct callback path and follows the queue path. The identity/signature of the pointer is not inferred solely from this condition.
- At the end of consumer 0x800331C0, after the queue is empty and DMA2 is no longer active, it reads C27C at 0x800333C4. If zero, it skips the auxiliary callback.
- If C27C is nonzero, it reads the function pointer at C280 at 0x800333D4. If the pointer is null, it skips the callback and leaves the pending flag unchanged.
- If both are nonzero, it clears C27C at 0x800333E4 before calling the function pointer through jalr at 0x800333E8. This is a one-shot pending-callback dispatch after the consumer reaches its empty-queue tail.
- The function's diagnostic string at VA 0x80011DE8 / file offset 0x25E8 is DrawSyncCallback(%08x)... . This positively identifies the C280 setter/field as the DrawSync callback pointer, not an unnamed generic queue notification. Setter 0x80030FA4 logs the incoming callback pointer, returns the previous C280 value, and stores the incoming pointer at C280. Consumer 0x800331C0 clears C27C before its indirect jalr through C280 after the ring becomes empty. No explicit callback arguments are loaded immediately before that call.

#### 7.19.3 Confirmed / inferred / open

**Confirmed:** C274+0 is the GPU type/status result; C274+1 is initialized to 1; C274+4/+6 hold the exact table-derived rectangle limits; C27C is the pending DrawSyncCallback flag; C280 is the callback pointer set by 0x80030FA4 and called by the queue consumer after draining.

**Inferred:** C27C is a one-shot completion marker for DrawSyncCallback scheduling. The exact user-installed callback identity and its caller-side event policy remain unknown.

**Open:** all registrations/callers of 0x80030FA4; semantic reason C274+1 changes the producer path; source/setter of C277 (reverse); higher-level meaning of GPU lookup values beyond the hardware status result; callback registration call-context and external users.



### 7.20 Static dispatch-table call adds a second reset pass in setup

The indirect caller of 0x80033420 is not an unknown runtime-only target. It is an entry in the static function table used by the DrawOTag/backend wrappers.

- Global pointer 0x8005C26C (EXE file offset 0x4CA6C) contains 0x8005C22C.
- The table begins at 0x8005C22C (file offset 0x4CA2C). Relevant entries from the original executable image:
  - +0x08 = 0x80032F10 (queue/DrawOTag producer method);
  - +0x18 = 0x80032E74 (GPU DMA callback);
  - +0x24 = 0x800331C0 (queue drain/consumer);
  - +0x34 = 0x80033420 (mode-dependent GPU reset routine).
- The DrawOTag wrapper's method/callback extraction from this table is documented in §7.11. This section records the +0x34 consumer and its call context.
- In setup function 0x80030D20, the first reset call is a direct JAL at 0x80030DC0, preserving the incoming mode argument. After the C274 status/flags and lookup halfwords are initialized, instructions 0x80030E64–0x80030E7C load the same dispatch object through global C26C, load table slot +0x34, and JALR the method at 0x80030E78. The delay slot supplies a0=1.
- Therefore setup executes a second mode-1 reset pass through the table after its mode-dependent direct reset pass. By §7.17, mode 1 clears both queue indices, writes DMA2 CHCR 0x401, enables DMA2 in DPCR, acknowledges GPU IRQ1 through GP1(02h), and resets the GP0 command buffer with GP1(01h). It does not issue GP1(00h) full GPU reset or clear the 0x1800-byte ring memory.
- Static direct-call census remains one JAL site (0x80030DC0); the second call is indirect through the statically initialized slot +0x34. Do not report the direct JAL count as the total number of call paths.

**Confirmed:** table address and relevant entries; setup's indirect JALR through +0x34; fixed argument 1; position after C274 setup; second mode-1 DMA/GPU reset sequence.

**Open:** any additional callers of this slot through other dynamic interface copies; semantic names of other table methods not yet traced.



### 7.21 Graphics API state names resolved from original diagnostic strings

The short wrappers around the C274 record contain their own API diagnostic strings. This provides stronger semantic labels than inference from field tests alone.

#### 7.21.1 SetGraphDebug and SetGraphQueue

- VA 0x80011DA8, EXE file offset 0x25A8, contains "SetGraphDebug:level:%d,type:%d reverse:%d". Setter 0x80030E94 reads old byte C276, stores incoming a0 to C276, and on nonzero input logs (C276, C274+0, C277) using this string. The fields therefore map to debug level, GPU type/status, and reverse flag respectively. Getter 0x80030F94 returns C276.
- The known renderer rectangle validator 0x80031104 reads C276: level 1 enables explicit rectangle-bound checks against C274+4/+6; level 2 takes a separate diagnostic path; other levels bypass those two paths. This supports C276's role as a graph-debug level.
- VA 0x80011DD4, file offset 0x25D4, contains "SetGrapQue(%d)..." (the literal spelling in the binary is GrapQue). Setter 0x80030EF0 logs the incoming value when GPU type/status is at least 2, compares the requested value with C275, and returns the previous value. When the value changes it first invokes the reset-dispatch slot C22C+0x34 with a0=1, calls interface helper 0x80042190(2,0), then stores the new byte at C275.
- The queue producer 0x80032F10 tests C275 at 0x80032F94: zero takes the direct GPU-ready/callback path; nonzero enters the ring-queue eligibility/insertion path. Therefore C275 is the SetGraphQueue mode byte, with zero selecting direct submission and nonzero enabling queued submission. Setup initializes it to 1.

#### 7.21.2 DrawSyncCallback, SetDispMask, and DrawSync

- VA 0x80011DE8, file offset 0x25E8, contains "DrawSyncCallback(%08x)...". Setter 0x80030FA4 logs the incoming callback pointer, returns the old pointer from C280, and writes the new pointer to C280. This is the named API corresponding to the queue-empty callback invocation described in §7.19.
- VA 0x80011E04, file offset 0x2604, contains "SetDispMask(%d)...". Function 0x80031004 logs the input and sends GP1(03h) with display-enable bit 0/1 through dispatch slot C22C+0x10 (target 0x80032DFC, which writes the command to the GP1 pointer). Its only direct EXE JAL caller is 0x80034630, which supplies value 1.
- VA 0x80011E18, file offset 0x2618, contains "DrawSync(%d)...". Function 0x8003109C logs its input when GPU type/status is at least 2 and calls dispatch slot C22C+0x3C (target 0x80033570) with that value. Its direct EXE JAL callers include 0x80012C28, 0x80012DA0, 0x800160D8, 0x80016200, 0x80016218, 0x80016EA8, 0x80016FAC, 0x80016FC8, 0x80016FE4, 0x80017000, 0x800174B0, 0x800179F8, 0x80017C08, 0x8001898C, 0x80019118, 0x80019268, 0x80023710, 0x8002A0E8, 0x8002A534, 0x8002AB10, 0x8002AC4C, 0x8002ACCC, 0x8002D688, 0x8002D6F8, 0x8002E354, 0x8002E3F4, and 0x8002E46C.

#### 7.21.3 Bounded xref result for state setters and C277

- Aligned-word JAL and raw pointer scans of the original EXE find no direct call/reference to setters/getter 0x80030E94, 0x80030EF0, 0x80030F94, or 0x80030FA4.
- The same function-entry JAL/raw-word scans and standard MIPS LUI+ADDIU/ORI reference-pair scans were run against the four code overlays at their shared load base 0x8006BDB8; no matches were found for these four routines.
- A byte-exact search for their little-endian function-entry VAs across all 702 expanded EPICA resources also found no occurrences. This is a bounded negative result, not proof that no computed, external, dynamically relocated, or unexamined call can reach them.
- C277 (reverse) is read by SetGraphDebug at 0x80030ECC but no static address pair for C277 or store to C274+3 was found in the PS-X EXE or the four code overlays. C274 initialization zeroes the entire 0x80-byte record, so all currently proven initialization paths leave reverse at zero unless an unlocated external/dynamic writer changes it.
- The callback pointer setter 0x80030FA4 is therefore present and named by its diagnostic string, but its registration caller has not been located in the examined static code/data.

**Confirmed:** API labels are taken from the original executable's literal diagnostics; C275 is the graph-queue mode tested by the producer; C276 is the graph-debug level used by the rectangle checker; C280 is the DrawSyncCallback slot; C277 is the logged reverse byte; SetDispMask writes GP1(03h); DrawSync dispatches through the static interface table.

**Open:** caller/registration path for SetGraphDebug, SetGraphQueue, and DrawSyncCallback setters; all non-static writers of C277; runtime call arguments at the 27 DrawSync sites; exact behavior of the auxiliary method installed at C2EA4+4 and the purpose of its setup-time BIOS A(72h) return; callback invocation arguments beyond the observed zero-argument drain call.



### 7.22 DrawSync method 0x80033570: blocking wait and nonblocking status query

The DrawSync wrapper at 0x8003109C dispatches through the static interface table C22C+0x3C to method 0x80033570. The argument selects a blocking wait or a nonblocking completion query.

#### 7.22.1 Blocking form: a0 = 0

- Entry 0x80033570; function range 0x80033570–0x800336A8 (PS-X EXE file offset 0x23570).
- Calls 0x800336AC at 0x80033580 to initialize the Timer 1 deadline and retry counter.
- Repeating loop:
  1. calls queue consumer 0x800331C0 at 0x80033590;
  2. calls GPU timeout/recovery check 0x800336E0 at 0x80033598;
  3. a nonzero timeout result branches to the common exit at 0x8003369C, with delay-slot return value -1;
  4. compares producer/write C39C and consumer/read C3A0; if they differ it loops to drain/timeout-check again;
  5. after the ring becomes empty, reads DMA2 CHCR through C388 -> 0x1F8010A8 and tests busy bit 24 (mask 0x01000000); while DMA2 remains active, it repeats timeout checks;
  6. reads GPUSTAT through C37C -> 0x1F801814 and tests bit 26 (mask 0x04000000); if the GPU is not ready to receive a GP0 command word, it loops to timeout-check again.
- Successful completion sets v0=0 at 0x80033618 and returns via the common epilogue.
- Therefore blocking DrawSync(0) drains software entries, waits for DMA2 to stop, waits for GPUSTAT ready, and returns 0; the shared timeout/recovery path returns -1.

#### 7.22.2 Nonblocking form: a0 != 0

- The function snapshots queue depth (C39C-C3A0)&0x3F into s0 at 0x80033638–0x8003363C.
- If the initial depth is nonzero, calls consumer 0x800331C0 once at 0x80033648.
- It then checks DMA2 CHCR bit 24. If active, the return value is the initial queue depth s0 (delay-slot move at 0x8003368C).
- If DMA2 is inactive, it checks GPUSTAT bit 26:
  - when bit 26 is set (GPU ready), it returns s0; if the initial queue depth was zero, the result is 0;
  - when bit 26 is clear (GPU not ready), it returns s0 if s0 is nonzero, otherwise returns 1.
- Thus the nonblocking status convention is **0 = complete/idle; nonzero = work still pending or GPU not ready**. The nonzero value is the original ring depth if that depth was nonzero, or 1 when the ring was empty but GPUSTAT was not ready. It does not enter the timer-based blocking loop.
- The function's return is not a pure queue depth in every case: the value 1 is also the sentinel for "no queued entries, but GPUSTAT not ready".

#### 7.22.3 Direct callers and confirmed boundary

The DrawSync wrapper 0x8003109C has 27 direct EXE JAL callsites, listed in §7.21.2. The method is also called through the static interface table from other internal paths; caller-specific argument values have not yet been exhaustively classified.

**Confirmed:** a0=0 selects blocking wait with timer watchdog; a0!=0 selects one drain attempt plus status poll; both check the producer/consumer ring, DMA2 CHCR bit 24, and GPUSTAT bit 26; completion returns 0, pending returns nonzero, timeout returns -1 only through the blocking path.

**Open:** argument values at individual DrawSync callsites and the API's caller-level synchronization policy; exact meaning of DMA2 CHCR bit 18 in the consumer; semantics of the A(72h) return stored in C2EA4+4 and whether the method pointer is in fact an alias of 0x80042BAC; why callers use DMA callback index 7 despite the hardware/dispatcher covering only channels 0..6.



### 7.23 DMA interrupt callback table and the C2EA4+4 initialization anomaly

This section separates the fully resolved DMA callback setter in interface slot +0x14 from the unresolved method pointer in slot +4. Both are called through wrappers in the 0x80042160–0x80042220 range, but only +0x14 has a statically established method target.

#### 7.23.1 Constructor and interface table slot +0x14

- The secondary interface object pointer is global C2EA4 at PS-X EXE file offset 0x536A4; its initial value is 0x80062E84.
- Constructor 0x800422C4 calls helper 0x800429E0 and stores its V0 result to table+0x14 at 0x8004236C.
- Helper 0x800429E0:
  1. clears eight callback words at 0x80062EF8 using helper 0x80042C58 with count 8;
  2. calls wrapper 0x80042160 with event number 3 and handler 0x80042A2C;
  3. the wrapper dispatches through table slot +8 (method 0x8004256C); its delay slot clears DICR at 0x1F8010F4;
  4. returns function address 0x80042BAC in V0 at 0x80042A14.
- Thus table slot +0x14 is statically and positively identified as method 0x80042BAC. This is separate from slot +4.

#### 7.23.2 Method 0x80042BAC: DMA channel callback setter

- Entry 0x80042BAC; returns at 0x80042C50. Arguments: a0 = DMA channel index, a1 = callback pointer (zero removes callback).
- Callback table base is 0x80062EF8; slot address is 0x80062EF8 + 4*channel.
- It reads and retains the old callback pointer as the return value.
- If the new callback is nonzero:
  - stores it in the indexed callback slot;
  - reads DICR through global 0x80062EF4 -> 0x1F8010F4;
  - masks with 0x00FFFFFF, then sets bit 16+channel and bit 23 (master interrupt enable), and writes DICR back.
- If the new callback is zero:
  - clears the indexed callback slot;
  - masks DICR with 0x00FFFFFF, sets bit 23, clears bit 16+channel, and writes it back.
- It returns the previous callback pointer in V0.
- The hardware register layout confirms DICR bits 16–22 are channel 0–6 interrupt enables, bit 23 is master enable, and bits 24–30 are per-channel completion flags. Hardware DMA channels are 0–6 only: 0 MDEC-in, 1 MDEC-out, 2 GPU, 3 CD-ROM, 4 SPU, 5 PIO, 6 OTC. References: [PSX-SPX DMA channels/DICR](https://psx-spx.consoledev.net/dmachannels/) and [PS1 Wiki DMA controller](https://psx.wiki/hardware/dma/).

#### 7.23.3 Call argument shape through the separate +4 wrapper

Wrapper 0x80042190 loads table slot +4 and calls it with incoming a0/a1 unchanged. Eleven direct callers were found; argument pairs are:

| Callsite | a0 (channel/type) | a1 (callback) |
|---|---:|---|
| 0x80030F70 | 2 | 0 |
| 0x8003303C | 2 | 0x800331C0 |
| 0x8003326C | 2 | 0 |
| 0x80033974 | 2 | 0x80033CDC |
| 0x80033A60 | 2 | 0x80033CDC |
| 0x80033B54 | 2 | 0x80033CDC |
| 0x80033CA4 | 2 | 0x80033CDC |
| 0x80033CEC | 2 | 0x800331C0 |
| 0x8003E304 | 3 | incoming a0 |
| 0x8004E5D0 | 4 | incoming a0 |
| 0x8005352C | 3 | incoming a0 |

This argument distribution is highly consistent with the DMA callback setter: the named hardware channels 2, 3, and 4 correspond to GPU, CD-ROM, and SPU. In particular, channel 2 is registered with the ring drain routine 0x800331C0 or its re-registration wrapper 0x80033CDC, and is explicitly unregistered with a null callback when switching queue modes.

#### 7.23.4 Why slot +4 is still not statically resolved

- Constructor 0x800422C4 calls BIOS stub 0x800427F8 at 0x80042370; the delay slot 0x8004237C stores returned V0 to table+4.
- The stub is:
  - 0x800427F8: addiu t2,zero,0xA0
  - 0x800427FC: jr t2
  - 0x80042800 (delay slot): addiu t1,zero,0x72
  This is BIOS A(72h).
- Immediately before calling that stub, helper 0x800429E0 returned V0 = 0x80042BAC; no PS-X EXE instruction between the helper return and the BIOS call overwrites V0. Therefore, if the BIOS A(72h) routine leaves V0 unchanged, slot+4 will become the same 0x80042BAC method already installed at +0x14.
- However, A(72h) is documented as void _96_remove(void) and is explicitly listed as non-working because it calls the buggy SysDeqIntRP routine. A void BIOS call has no specified return value; the EXE's use of its V0 as a function pointer is therefore not guaranteed by the published API contract. References: [PSX-SPX BIOS CD-ROM functions](https://psx-spx.consoledev.net/dev/ps1/kernelbios/cdrom-functions/) and [BIOS function summary](https://psx-spx.consoledev.net/dev/ps1/kernelbios/function-summary/).
- Aligned-word JAL and raw pointer scans of the original EXE, function-entry pointer/standard MIPS address-pair scans of overlays 0–3, and exact-byte scans of all 702 expanded EPICA resources found no additional store/reference that establishes another slot+4 target. The only statically found write is the V0 store at 0x8004237C.
- **Confirmed:** slot+4 is initialized from A(72h)'s V0; its intended runtime value is not statically proven. The eleven callers pass arguments that match the SetDMACallback(channel,callback) ABI and channel IDs 2/3/4.
- **Inferred, not confirmed:** slot+4 may alias 0x80042BAC because that address is the last defined EXE value in V0 before the void BIOS call. This explains the call patterns, but depends on the BIOS A(72h) implementation preserving V0.
- **Open:** exact V0 behavior for A(72h) on the relevant BIOS revision; whether runtime code overwrites the table slot through an unobserved computed pointer; why channel index 7 is used by a separate direct +0x14 caller even though the hardware/dispatcher channel range is 0..6.



### 7.24 DMA callback index 7 is outside the hardware dispatch loop

The registration call in the asynchronous subsystem at 0x80050F64 passes channel index 7 and callback 0x8005254C through wrapper 0x800421F4 to the established setter 0x80042BAC. The setter accepts the index arithmetically, but the hardware dispatcher has no corresponding channel-7 completion source.

- Registration path:
  - 0x80050F2C initializes the asynchronous request state at global 0x8006BC68 and calls 0x80052BB4 to set up its request buffers.
  - At 0x80050F5C–0x80050F68 it passes a0=7 and a1=0x8005254C to wrapper 0x800421F4.
  - Stop/wait path 0x80050F7C waits while the request-state word remains nonzero, then calls the same wrapper with a0=7 and a1=0 to unregister that pointer.
  - The wrapper 0x800421F4 dispatches through table+0x14, whose statically initialized target is 0x80042BAC (§7.23.1–7.23.2).
- In setter 0x80042BAC, the channel index is not range-checked. For channel=7 it computes slot address 0x80062EF8 + 4*7 = 0x80062F14, stores/clears the supplied callback there, and computes interrupt-enable bit 16+7 = bit 23. Bit 23 is also the DICR master-enable bit, so channel index 7 does not select an independent per-channel enable bit.
- The interrupt dispatcher 0x80042A2C extracts DICR channel-completion flags with (DICR >> 24) & 0x7F, then its loop condition is index < 7. It reads callback slots for indexes 0 through 6 only. It never loads slot address 0x80062F14.
- A search for references to the callback-table base 0x80062EF8 found only three code sites: constructor clear (0x800429E4), the bounded dispatcher (0x80042A78), and the setter (0x80042BB0). The dispatcher is the only callback-table consumer located; its index range excludes slot 7.
- A direct aligned-word JAL and pointer scan finds no other direct call/reference to callback function 0x8005254C; the only located address formation is the registration at 0x80050F5C–0x80050F68.
- Hardware DICR defines seven channel enables at bits 16–22 and completion flags at bits 24–30, plus master enable bit 23 and master flag bit 31. There is no hardware DMA channel 7. References: [PSX-SPX DICR register](https://psx-spx.consoledev.net/dmachannels/) and [PS1 Wiki DMA controller](https://psx.wiki/hardware/dma/).

**Confirmed:** code registers and later unregisters 0x8005254C in software slot 7; setter maps index 7 to 0x80062F14 and DICR bit 23; the only located hardware DICR dispatcher loops indexes 0–6 and does not read slot 7.

**Open:** whether slot 7 is intentionally used as a non-hardware software sentinel by some unexamined/dynamic path, whether the callback can be invoked via an external path, and why this request subsystem pairs it with an event callback whose only located dispatcher ignores that slot. Do not describe it as a seventh hardware DMA channel.



### 7.25 Callback 0x8005254C is an asynchronous request completion pump

The function registered by the asynchronous request setup at software callback slot 7 has its own internal work queue and completion-notification logic. It is not a hardware DMA channel handler. Its control flow is directly visible in the original PS-X EXE.

#### 7.25.1 Separate four-entry callback stack

- Global counter/index: 0x80063950. Initializer 0x800529D0 stores -1 there. Helper 0x80052AD4 returns the sign bit of this word, i.e. 1 when the counter is negative/empty and 0 while it is nonnegative.
- Function-pointer table: 0x8006BD38, four dwords. Record/context table: 0x8006BCF8, four records of 0x10 bytes each.
- Enqueue helper 0x800529E0 increments the global index; it rejects values for which the new index is >=4, reports the error through the diagnostic logger, and returns without adding work. For a valid index `i`, it stores `i` in 0x80063950, writes the incoming callback pointer once to `0x8006BD38 + 4*i`, and zeroes all four dwords of only the new 16-byte context at `0x8006BCF8 + 0x10*i`. The reset loop starts at context+0x0C, decrements the destination by 4 in the branch delay slot, and clears context words +0x0C, +0x08, +0x04, and +0x00. Existing callback-table entries at indexes below `i` are not rewritten.
- Instruction-level confirmation in the original `SLPS_014.65` (SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`): 0x80052A1C–0x80052A24 computes the new context address and its +0x0C field; 0x80052A30–0x80052A34 computes callback-table base+4*i; 0x80052A3C is the sole callback-pointer store; 0x80052A40 plus the 0x80052A4C delay-slot decrement iterates over the four context dwords. The earlier statement that the loop rewrites callback pointers for every active slot is retracted.
- Processing helper 0x80052A60 returns immediately if the global index is negative. Otherwise it loads the callback pointer from 0x8006BD38 + 4*index and calls it indirectly with A0 = 0x8006BCF8 + 0x10*index (the corresponding 16-byte context record). If that callback returns nonzero, the helper decrements the global index by one; if it returns zero, the current slot remains active for another processing pass.
- Therefore the structure is a bounded four-slot LIFO work stack whose callbacks are stepped until each returns a nonzero completion result. Do not conflate this with the GPU/DMA callback table at 0x80062EF8.

#### 7.25.2 Completion pump 0x8005254C

- Entry 0x8005254C, return 0x800525D0.
- It calls 0x80052AD4 first; if the four-slot work stack is empty, it returns immediately.
- Otherwise it calls 0x80052A60 once, then checks 0x80052AD4 again. If work remains, it returns without completing the outer request.
- When the work stack becomes empty:
  - sets global request flag 0x8006BC70 (C068+8) to 1;
  - copies global request state 0x8006BC68 (C068+0) to 0x8006BCB8;
  - copies 0x8006BC6C (C068+4) to 0x8006BCBC;
  - clears C068+0 and C068+4;
  - reads user completion callback pointer at 0x8006BCA8;
  - if nonzero, loads the values stored at 0x8006BCB8 and 0x8006BCBC and passes those values in A0 and A1, respectively (not the addresses of the storage words).
- This is a completion-notification pump: one internal work callback is advanced per invocation, and the outer async operation is marked complete only after the four-slot stack is empty. The outer user callback is optional.

#### 7.25.3 Relationship to software callback slot 7

- Setup 0x80050F2C initializes request state, builds its request resources through 0x80052BB4, then registers 0x8005254C with callback index 7 via 0x800421F4.
- Stop/wait helper 0x80050F7C waits for C068+0 to become zero, unregisters index 7, and calls cleanup 0x80052DCC.
- The callback function's work is now established as asynchronous stack pumping and completion notification. However, the only hardware DMA dispatcher located so far processes indexes 0..6 and does not read DMA callback slot 7 (§7.24).
- Consequently, the callback's semantic role is clear, but the path that actually invokes it is still unresolved. Do not claim that the hardware DICR dispatcher calls it. This keeps the slot+4 A(72h) method-pointer anomaly and software index-7 anomaly distinct.

**Confirmed:** four-entry callback stack addresses and stride; counter semantics; enqueue limit of four; callback-step return convention; 0x8005254C's empty-stack completion path, state transfers, the by-value optional callback arguments, and the getter/setter and static writers for the optional callback slot (see §7.26).

**Open:** writer/producer of each 16-byte task context beyond the enqueuer's zero-initialization and exact meanings of its four words; what the internal callback functions do; the runtime path that invokes 0x8005254C despite the hardware DMA dispatcher excluding slot 7; semantic ownership of the callbacks installed in the optional slot.



### 7.26 Optional completion callback slot C068+0x40: getter/setter 0x80052014

This section resolves the previous open question about who writes the optional completion callback pointer consumed by 0x8005254C. All addresses below refer to the original Japanese PS-X EXE, loaded at 0x80010000.

#### 7.26.1 Exact getter/setter contract

Function entry 0x80052014 consists of:

| VA | Instruction | Effect |
|---|---|---|
| 0x80052014 | `lui v1,0x8007` | forms the 0x80070000 high half |
| 0x80052018 | `addiu v1,v1,-17304` | v1 = 0x8006BC68 (C068 base) |
| 0x8005201C | `lw v0,0x40(v1)` | loads previous callback pointer from 0x8006BCA8 |
| 0x80052020 | `jr ra` | returns |
| 0x80052024 | `sw a0,0x40(v1)` | delay slot: stores incoming A0 as the new pointer |

Thus 0x80052014 is a getter/setter: A0=0 clears the callback slot; A0=nonzero installs a function pointer; V0 returns the previous pointer. This confirms that C068+0x40 / 0x8006BCA8 is a callback storage slot, not merely an unlocated global read by the completion pump.

#### 7.26.2 Static callers and lifecycle

Direct JAL references to 0x80052014 in the original EXE establish these callsites:

| Callsite | A0 value | Effect |
|---|---:|---|
| 0x8002A84C | 0x8003B654 | installs pointer 0x8003B654 |
| 0x8002A8F8 | 0 | clears slot |
| 0x8002D414 | 0 | clears slot |
| 0x8002E0D0 | 0x8002ECC0 | installs pointer 0x8002ECC0 |
| 0x8002E16C | 0 | clears slot |
| 0x80050E9C | 0 | wrapper 0x80050E94 clears and saves old V0 at 0x8006BCC4 |
| 0x80050EC8 | value loaded from 0x8006BCC4 | wrapper 0x80050EB8 restores saved pointer |

Additional lifecycle evidence:

- At 0x80050EF4 the initializer calls 0x80052B84; its delay slot at 0x80050EF8 stores zero directly to 0x8006BCA8.
- Wrapper 0x80050E94 calls 0x80052014 with A0=0 and saves the returned previous pointer to 0x8006BCC4.
- Wrapper 0x80050EB8 loads the saved pointer from 0x8006BCC4 and passes it back through 0x80052014, restoring the prior callback.
- The two nonzero installed pointer values above are confirmed from their LUI+ADDIU argument construction. Their callback semantics and the outer object/lifecycle that owns them are not assigned without tracing those targets.

#### 7.26.3 Corrected argument contract in completion pump 0x8005254C

At the empty-stack completion path, 0x8005254C copies the two request words into 0x8006BCB8 and 0x8006BCBC, then loads the optional callback pointer from 0x8006BCA8. The call sequence loads the word at 0x8006BCB8 into A0 and the word at 0x8006BCBC into A1 before the indirect call. Therefore the callback receives the **two copied values**, not pointers to those words. This corrects the former statement in §7.25.2 and earlier handoff/status text that described pointer arguments.

**Confirmed:** callback slot address and getter/setter behavior; previous-pointer return; both nonzero pointer values installed by static callsites; three static clear callsites; wrapper save/restore; direct initialization clear; by-value A0/A1 contract at the indirect callback.

**Inferred/Open:** the intended semantic names of 0x8003B654 and 0x8002ECC0 and which outer operation owns each installation; runtime invocation route to 0x8005254C remains unresolved because the only located static address formation for that callback is still the registration argument at 0x80050F5C/0x80050F68, and the hardware DICR dispatcher still excludes index 7.


### 7.27 Memory Card BIOS event layer and asynchronous file workers

The original `SLPS_014.65` confirms that the asynchronous stack described in §7.25 belongs to the Memory Card file/device layer. The following is based on instruction-level tracing of the retail EXE, not only on imported SDK names.

#### 7.27.1 Eight BIOS event descriptors created by 0x80052BB4

The setup routine calls the wrapper at 0x8004DA64, which jumps to BIOS B(08h) `OpenEvent(class,spec,mode,func)`. It creates these eight event descriptors:

| Handle global | Class | Spec | Mode | Callback |
|---|---:|---:|---:|---:|
| 0x8007BD48 | 0xF4000001 | 0x0004 | 0x1000 | 0x80052AE4 |
| 0x8007BD4C | 0xF4000001 | 0x8000 | 0x1000 | 0x80052AF8 |
| 0x8007BD50 | 0xF4000001 | 0x0100 | 0x1000 | 0x80052B0C |
| 0x8007BD54 | 0xF4000001 | 0x2000 | 0x1000 | 0x80052B20 |
| 0x8007BD58 | 0xF0000011 | 0x0004 | 0x1000 | 0x80052B34 |
| 0x8007BD5C | 0xF0000011 | 0x8000 | 0x1000 | 0x80052B48 |
| 0x8007BD60 | 0xF0000011 | 0x0100 | 0x1000 | 0x80052B5C |
| 0x8007BD64 | 0xF0000011 | 0x2000 | 0x1000 | 0x80052B70 |

Each returned descriptor is then passed to the wrapper at 0x8004DA74, which jumps to BIOS B(0Ch) `EnableEvent`. Class 0xF4000001 is the higher-level Memory Card file/device event class; 0xF0000011 is the lower-level Memory Card hardware-I/O event class. The BIOS event table documents mode 0x1000 as callback execution, and the class/spec meanings listed below. References: [PSX-SPX Event Functions](https://psx-spx.consoledev.net/ps1/kernelbios/event-functions/), [BIOS Event Summary](https://psx-spx.consoledev.net/ps1/kernelbios/event-summary/).

- For class 0xF4000001, specs 0x0004, 0x0100, 0x2000, and 0x8000 denote success, busy, card eject/unformatted, and write/general error respectively.
- For class 0xF0000011, the corresponding registered specs denote lower-level completion, busy, and I/O error results.
- The eight callbacks at 0x80052AE4–0x80052B80 are deliberately tiny: each writes the value 1 to its matching flag word from 0x8007BD68 through 0x8007BD84, then returns zero. They do not call the four-entry task pump 0x8005254C.

#### 7.27.2 Event polling and flag consumption

- 0x80052E84 calls BIOS B(0Bh) `TestEvent` on all eight event handles and then clears all eight callback flag words at 0x8007BD68–0x8007BD84.
- 0x80052F74 waits until at least one of the four high-level flags at 0x8007BD68, 0x8007BD6C, 0x8007BD70, or 0x8007BD74 is set. It then tests the four lower-level handles at 0x8007BD58–0x8007BD64 and clears the high-level flags.
- 0x80053040 performs the complementary wait: it waits for one of the lower-level flags at 0x8007BD78–0x8007BD84, tests the four high-level handles at 0x8007BD48–0x8007BD54, and clears the lower-level flags.
- 0x8005310C and 0x80053148 construct the four-bit values from the respective flag groups. The event callbacks set the individual bits; the polling routines consume/reset the flags. This explains why the workers use both the callback-written words and TestEvent handles.
- The B(0Bh) return values in these cleanup/acknowledgement callsites are not used as the worker's status result; the status is derived from the callback flag words.

#### 7.27.3 Asynchronous open/read/write state machines

The file wrappers use BIOS B(32h) `open` with access mode 0x8001. Bit 15 is the documented asynchronous Memory Card access flag. BIOS documentation states that read/write continue at interrupt level and completion is reported through events. Reference: [PSX-SPX BIOS File Functions](https://psx-spx.consoledev.net/ps1/kernelbios/file-functions/) and [asynchronous Memory Card access](https://psx-spx.consoledev.net/psx-spx.pdf#page=772).

- Read orchestration callback 0x80051AD8:
  - state 0 enqueues the common event/card-status callback 0x80051028 and clears the read-operation counter at 0x80063948;
  - state 10 opens the constructed `buXX:<filename>` path using B(32h), mode 0x8001, and stores the descriptor at 0x8006BC78 (C068+0x10); open failure is recorded as status 5 at C068+4;
  - state 11 enqueues the read worker 0x80051694;
  - state 20 closes the descriptor with B(36h) and sets it to -1.
- Write orchestration callback 0x80051D00 mirrors this sequence, using counter 0x8006394C and write worker 0x80051880.
- Read worker 0x80051694 uses B(33h) `lseek` with origin 0 and the requested offset at C068+0x14, then calls B(34h) `read(fd,buffer,length)`. It advances through its state machine while the relevant event callbacks arrive; the high-level event counter is bounded at four.
- Write worker 0x80051880 uses the same seek pattern and calls B(35h) `write(fd,buffer,length)`; its corresponding low-level/high-level event counter is also bounded at four.
- Both workers are stepped by the four-entry LIFO callback stack in §7.25. The read/write worker entry is not itself a hardware DMA callback.

**Confirmed:** the exact eight OpenEvent class/spec/mode/callback tuples; EnableEvent callsites; eight one-store event callbacks; high/low flag groups and polling helpers; asynchronous open mode 0x8001; read and write state-machine callback linkage.

**Open:** precise BIOS-specific immediate return semantics for repeated B(34h)/B(35h) calls in this particular async mode; exact ownership of the request words copied by 0x8005254C; and, most importantly, the runtime invocation path for 0x8005254C. Its only located direct registration remains `SetDMACallback(7,0x8005254C)` from 0x80050F5C–0x80050F68. The hardware DICR dispatcher at 0x80042A2C scans only indexes 0–6, so do not claim that it invokes index 7. The eight BIOS event callbacks listed above only set event flags and do not resolve this gap.

### 7.28 Direct producer map for the four-entry callback stack

A scan of the original EXE found eleven direct calls to enqueue helper 0x800529E0. The callback pointer is supplied in A0 at each callsite:

| Enqueue callsite | Callback installed | Role established from its body |
|---|---:|---|
| 0x80050FF8 | 0x80051028 | common Memory Card/event-state worker |
| 0x80051214 | 0x80051244 | state-table event/result worker |
| 0x800512A4 | 0x80051028 | common Memory Card/event-state worker |
| 0x80051664 | 0x80051694 | asynchronous read worker |
| 0x80051850 | 0x80051880 | asynchronous write worker |
| 0x80051A88 | 0x80051AD8 | open/read/close orchestration |
| 0x80051B38 | 0x80051028 | nested common event-state worker |
| 0x80051B90 | 0x80051694 | nested asynchronous read worker |
| 0x80051CB0 | 0x80051D00 | open/write/close orchestration |
| 0x80051D60 | 0x80051028 | nested common event-state worker |
| 0x80051DB8 | 0x80051880 | nested asynchronous write worker |

The producer map confirms the LIFO stack is used by Memory Card status, read, and write operations, with orchestration callbacks enqueueing subordinate workers as they advance. It does not establish a separate invocation source for the outer pump 0x8005254C; that remains an explicit open item.



### 7.29 Public Memory Card file API wrappers and directory operations

This checkpoint maps the user-facing EXE wrappers to the internal asynchronous workers and BIOS file operations. All addresses below were decoded from the original `SLPS_014.65` in the supplied archive; its SHA-256 is `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.

#### 7.29.1 BIOS wrapper stubs

The small MIPS stubs load BIOS table base A0h/B0h into T2, jump through T2, and place the BIOS function number in T1 in the JR delay slot:

| EXE entry | BIOS call | Verified role |
|---|---:|---|
| 0x80052630 | B(32h) | `open(filename, accessmode)` |
| 0x80052640 | B(33h) | `lseek(fd, offset, seektype)` |
| 0x80052650 | B(34h) | `read(fd, dst, length)` |
| 0x80030D10 | B(35h) | `write(fd, src, length)` |
| 0x80052660 | B(36h) | `close(fd)` |
| 0x80052670 | B(41h) | `format(devicename)` |
| 0x80052940 | B(42h) | `firstfile2(filename, direntry)` |
| 0x80052680 | B(43h) | `nextfile(direntry)` |
| 0x80052690 | B(45h) | `erase(filename)` |
| 0x80052950 | A(ABh) | `_card_info(port)` |
| 0x80052960 | A(ACh) | `_card_load(port)` |

The B-function names are cross-checked against the PSX BIOS file-function reference: https://psx-spx.consoledev.net/ps1/kernelbios/file-functions/ . The lower-level A(ABh/ACh) assignments are cross-checked against the BIOS memory-card reference: https://psx-spx.consoledev.net/ps1/kernelbios/ .

#### 7.29.2 Public wrapper → worker edges

Direct JAL sites in the original executable establish the following call graph:

| Public EXE entry/callsite | Internal target | Confirmed operation |
|---|---:|---|
| 0x80015D64 | 0x800519B8 | submits file-read request |
| 0x80015DB4 | 0x80051BE0 | submits file-write request |
| 0x80015C58 → 0x80015C6C | 0x80052138 | file-open probe / optional create-mode retry |
| 0x80015CA8 and 0x80015D28 | 0x80051E08 | directory enumeration |
| 0x80015C84 → 0x80015C90 | 0x800522A4 | file deletion |
| 0x80015C38 → 0x80015C40 | 0x800523C0 | device/file-system format request |

- Read request 0x800519B8 stores request state 3, records the caller's filename/buffer/length/offset parameters in the C068 block, then enqueues orchestrator 0x80051AD8. The orchestrator queues the shared status worker 0x80051028, opens with B(32h) mode 0x8001, queues read worker 0x80051694, then closes with B(36h).
- Write request 0x80051BE0 stores request state 4 and records the corresponding arguments, then queues orchestrator 0x80051D00. It follows the same open/close structure and queues write worker 0x80051880.
- File-open probe 0x80052138 first attempts B(32h) with mode 0; if that does not return a valid descriptor, it retries with a mode formed as `(caller_arg << 16) | 0x0200`. Successful descriptors are closed using B(36h). The precise caller-visible meaning of all status values returned by this wrapper remains open.
- Directory worker 0x80051E08 prepares a search entry using helper 0x800526A0, whose first-search path reaches B(42h) through helper 0x80052814/0x80052940. Subsequent entries are fetched through B(43h) at 0x80051F48. The worker copies 40-byte directory records into the caller's output buffer and updates the result count. The semantic names of all record fields remain open.
- Delete worker 0x800522A4 calls B(45h) at 0x80052324, then checks the corresponding asynchronous completion/event state before returning.
- Format worker 0x800523C0 calls B(41h) at 0x80052408 and checks the lower-level event group before returning.

#### 7.29.3 Boundary and next trace

**Confirmed:** all BIOS stub numbers in §7.29.1; direct public call edges in §7.29.2; read/write orchestrator and worker connections; firstfile2/nextfile directory enumeration; erase and format callsites.

**Open:** all caller-visible status-code meanings for the public wrappers; semantic names and exact byte layout of the 40-byte directory record; how the special firstfile2 path installs/uses the indirect entry callback at global 0x8007BCC8; and the invocation path for completion pump 0x8005254C.

A bounded code-pointer formation scan for 0x8005254C found only the registration argument at 0x80050F5C–0x80050F68. It found no direct JAL to 0x8005254C and no additional LUI+ADDIU/ORI code-pointer construction. The only hardware DICR dispatcher already identified (0x80042A2C) still processes indexes 0–6, while the request setup registers the pump at software slot 7. Do not claim that the DICR dispatcher invokes it.


### 7.30 Directory DCB firstfile hook and trampoline at 0x8007BCC8

The directory enumeration path temporarily hooks the BIOS DCB `firstfile` function for the device named by the path prefix. This is a match-based trampoline, not a fallback for a nonmatching DCB record.

#### 7.30.1 Table scan and temporary hook installation

- Function 0x800526A0 extracts the device prefix from the supplied path into global 0x8007BCD0 (stopping at the colon), then reads the BIOS Table-of-Tables DCB entry at address 0x00000150. Its first dword is the runtime DCB-array pointer; the second dword at 0x00000154 is the table byte size. The EXE computes count = size / 0x50 (multiply-high by 0xCCCCCCCD followed by a right shift of 6) and walks 0x50-byte DCB records.
- For each record with a non-null name pointer at +0, the code calls 0x800405F0 with A0=record name and A1=the extracted device prefix. The helper is a byte-string comparator: it returns zero when strings are equal and returns a nonzero character difference when they are not.
- At 0x80052754 the instruction word is `0x1040000A`, which decodes as `beq v0,zero,0x80052780`. Therefore the first pass branches on **equality**. At 0x80052780–0x80052788 it loads the matching record's +0x34 dword and saves it to global 0x8007BCC8. There is no separate null check of that +0x34 pointer in this block.
- Finding an equal record sets the local found flag to 1 at 0x8005278C and enters a second DCB scan. At 0x800527FC the instruction word is `0x1040FFE5`, also `beq v0,zero,0x80052794`: the second pass selects the equal-name record. It loads wrapper VA 0x8005283C at 0x80052794–0x80052798 and writes that address into the matched record's +0x34 slot in the delay slot at 0x800527A0.
- After installing the temporary hook, 0x800526A0 calls BIOS B(42h) `firstfile2` via stub 0x80052940 at 0x80052818. If the first scan finds no equal DCB name, the found flag remains zero and the function returns without entering the second scan or calling B(42h).

The BIOS DCB schema assigns +0x34 to `firstfile` and +0x38 to `nextfile`; the BIOS Memory Card device routine is A(69h) `dev_card_firstfile`. References: https://psx-spx.consoledev.net/ps1/kernelbios/control-blocks/ ; https://psx-spx.consoledev.net/ps1/kernelbios/function-summary/ ; Table-of-Tables entry: https://psx-spx.consoledev.net/ps1/kernelbios/memory-map/.

#### 7.30.2 Trampoline restores and chains the original device callback

- Entry 0x8005283C receives A0/A1/A2 and preserves them in S2/S4/S5. If the first dword at the A0 structure is zero, 0x80052874–0x80052878 writes 1 there. The application-specific meaning of this FCB first word is not assigned yet.
- It scans the same 0x50-byte DCB array and compares each non-null DCB name with the extracted device prefix. At 0x800528DC the word is `0x14400003`, decoding as `bne v0,zero,0x800528EC`. A nonzero comparator result continues the scan; equality falls through to the restore at 0x800528E8, which writes the saved original S3 pointer from 0x8007BCC8 back to the matching record's +0x34 slot.
- It then reloads the saved original callback from 0x8007BCC8 at 0x80052908 and calls it indirectly at 0x80052910 (`jalr ra,v0`), passing the original A0/A1/A2 through (A2 is restored in the JALR delay slot).
- Thus 0x8005283C is a temporary firstfile trampoline: it makes the FCB first dword nonzero if needed, restores the matched DCB's original +0x34 pointer, then chains the original firstfile callback. The runtime callback address is read from the BIOS-populated DCB and is not embedded as a fixed pointer in the game EXE.

**Confirmed:** equality polarity at both selection branches and at the trampoline restore loop; saved pointer source 0x8007BCC8; temporary write of 0x8005283C to the matched DCB +0x34; restoration before indirect chaining; original A0/A1/A2 passed through.

**Open:** runtime value/identity of the original DCB firstfile pointer and the BIOS DCB name/order for the active device; plus the independent invocation path for completion pump 0x8005254C. The FCB+0 status field and its conditional 0→1 change are established in §7.34; the anti-reuse purpose of that write is an inference from the documented BIOS firstfile2 bug.

### 7.31 Memory Card initialization order and DIRENTRY layout

#### 7.31.1 Initialization call chain in the game EXE

The original binary calls the standard Memory Card initialization sequence from both startup paths:

- Direct callers 0x80012B8C and 0x80012D20 call wrapper 0x80050EE0; each JAL delay slot sets A0=1.
- 0x80050EE0 clears global state at 0x8007BC5C and clears the optional completion callback at 0x8007BCA8, then calls 0x80052B84.
- 0x80052B84 calls, in order:
  1. 0x80053194 — initialization wrapper whose call at 0x800531C8 invokes BIOS B(4Ah) `InitCARD2` through stub 0x80053264.
  2. 0x80053200 — start wrapper whose call at 0x80053210 invokes BIOS B(4Bh) `StartCARD2` through stub 0x80053274.
  3. 0x80053184 — BIOS A(70h) `_bu_init` through the A0-vector stub.
- In 0x80053194, incoming A0 is first saved. After helper 0x8002FC1C, a zero result forces the InitCARD2 argument to zero; otherwise the original argument (1 at both observed startup callers) is passed through. The semantics of this gate remain open.
- This is the documented sequence: initialize the Memory Card BIOS, start it, then initialize the Memory Card file system. Psy-Q documents that `_bu_init` is required before Memory Card file operations; PSX-SPX identifies B(4Ah), B(4Bh), and A(70h) as InitCARD2, StartCARD2, and _bu_init respectively. References: https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=176 ; https://psx-spx.consoledev.net/psx-spx.pdf#page=773.

BIOS C(12h) `InstallDevices` runs during BIOS boot and initializes the FCB/DCB tables, adding the TTY, CD-ROM, and Memory Card device via the corresponding device-install routines. The BIOS reference identifies A(97h) as `AddMemCardDevice`. This is a BIOS boot path, not a writer found in the game's PS-X EXE. References: https://psx-spx.consoledev.net/dev/ps1/kernelbios/internal-boot-functions/ ; https://psx-spx.consoledev.net/ps1/kernelbios/more-internal-functions/.

#### 7.31.2 DCB firstfile/nextfile slots versus BIOS functions

The DCB schema assigns +0x34 to the `firstfile` function pointer and +0x38 to `nextfile`. The BIOS Memory Card device-function list identifies A(69h) as `dev_card_firstfile(fcb,path,direntry)` and A(6Ah) as `dev_card_nextfile(fcb,direntry)`. This establishes the slot semantics, but the EXE does not contain the runtime DCB contents; do not state that the exact active pointer value was read from the static binary. References: https://psx-spx.consoledev.net/ps1/kernelbios/control-blocks/ ; https://psx-spx.consoledev.net/ps1/kernelbios/function-summary/.

#### 7.31.3 Exact 40-byte directory record copied by 0x80051E08

Psy-Q's Kernel Library defines `DIRENTRY` as:

| Offset | Size | Field |
|---:|---:|---|
| 0x00 | 20 | `name[20]` |
| 0x14 | 4 | `attr` |
| 0x18 | 4 | `size` |
| 0x1C | 4 | `next` pointer |
| 0x20 | 8 | `system[8]` |
| | **40 (0x28)** | **Total** |

The structure is documented in the Psy-Q Run-Time Library Reference, Kernel Library `DIRENTRY` definition. The 0x80051E08 copy loop copies exactly 40 bytes per record: 32 bytes in the 16-byte loop and an additional 8 bytes after it. This closes the field layout of the records copied to the caller; it does not assign application-specific meaning to the attribute bits or the eight reserved system bytes. Reference: https://psx.arthus.net/sdk/Psy-Q/DOCS/LibRef47.pdf#page=176.

**Confirmed:** 0x80050EE0 initialization callsites; InitCARD2 → StartCARD2 → _bu_init order; A0 gate at 0x8002FC1C; BIOS DCB slot roles; SDK DIRENTRY field offsets and 40-byte copy.

**Open:** the return-value semantics of the 0x8002FC1C gate; the exact runtime DCB record selected by the non-equality scan and its callback pointer; application-specific interpretation of DIRENTRY.attr/system; and 0x8005254C's actual scheduler/invocation path.


### 7.32 Memory Card event-code reduction and public status propagation

This section separates three values that were previously easy to conflate: BIOS event specs, the bit-weighted flag result returned by the event-group polling helpers, and the normalized application status stored in the shared C068 request block.

#### 7.32.1 Exact event-group reduction

The four high-level event callbacks correspond, in order, to specs 0x0004, 0x8000, 0x0100, and 0x2000 and set flag words at 0x8007BD68, 0x8007BD6C, 0x8007BD70, and 0x8007BD74.

- 0x80052F74 waits until the sum of those four flag words is nonzero. Its arithmetic is:
  `sum = flag[0] + (flag[1] << 1) + (flag[2] << 2) + (flag[3] << 3)`.
  It then calls BIOS B(0Bh) TestEvent for the four low-level event handles at 0x8007BD58–0x8007BD64, clears the four high-level flag words, and returns `sum >> 1`.
- 0x80053040 performs the complementary operation on the low-level flag words 0x8007BD78, 0x8007BD7C, 0x8007BD80, and 0x8007BD84, using the same weights and arithmetic right shift. It tests the four high-level handles at 0x8007BD48–0x8007BD54 and clears the low-level flags.
- Consequently these helpers return a compact code derived from a weighted flag set. It is not the original BIOS spec value. The single-event mapping below is exact; simultaneous event flags are reduced arithmetically and their separate semantic meaning is not established by this code alone.

| One raised event flag | Weighted sum | Event helper return (`sum >> 1`) |
|---|---:|---:|
| spec 0x0004 | 1 | 0 |
| spec 0x8000 | 2 | 1 |
| spec 0x0100 | 4 | 2 |
| spec 0x2000 | 8 | 4 |

#### 7.32.2 Normalizer 0x800524F8

The function at 0x800524F8 maps an input status/code in A0 to V0:

| A0 | V0 |
|---:|---:|
| 0 | 0 |
| 1 | 2 |
| 2 | 1 |
| 4 | 3 |
| Any other value | A0 OR 0x8000 |

Instruction-level proof:

- 0x800524FC sends A0=1 to the result-2 path at 0x80052540.
- 0x80052504 tests signed A0<2. A0=0 returns 0; a nonzero value in that branch returns A0 OR 0x8000.
- 0x80052520 tests A0=2 and returns 1.
- 0x8005252C tests A0=4 and returns 3; other values take the A0 OR 0x8000 path.
- The function returns V0 from V1 in the JR delay slot at 0x80052548.

For a **single** raised event flag, combining §§7.32.1 and 7.32.2 gives this observed normalized result:

| BIOS event spec | Event-group return | Normalized value from 0x800524F8 |
|---|---:|---:|
| 0x0004 (completion) | 0 | 0 |
| 0x8000 (error) | 1 | 2 |
| 0x0100 (busy) | 2 | 1 |
| 0x2000 (new device / card eject or unformatted, depending on class) | 4 | 3 |

The class still matters: the 0xF4000001 event group represents higher-level file/device events; 0xF0000011 represents lower-level Memory Card hardware I/O. In particular, do not rename normalized value 3 as “card ejected” for the lower-level class, whose spec 0x2000 is documented as a hardware I/O error. PSX Wiki BIOS event table: https://psx.wiki/system/bios/events/ ; PSX-SPX Event Summary: https://psx-spx.consoledev.net/dev/ps1/kernelbios/event-summary/ .

#### 7.32.3 Call sites and storage

A fresh aligned-instruction scan of the original `SLPS_014.65` found exactly seven direct JAL callsites to 0x800524F8:

`0x800510FC`, `0x800511A8`, `0x80051430`, `0x80051794`, `0x80051928`, `0x80051EF4`, and `0x80052418`.

- The common Memory Card state worker 0x80051028 uses the normalizer at 0x800510FC and 0x800511A8 and stores the result into C068+4 at 0x8005110C / 0x800511B8.
- The state-result worker at 0x80051430 stores V0 to C068+4 at 0x80051440.
- The read worker 0x80051694 path normalizes at 0x80051794 and stores C068+4 at 0x800517A4.
- The write worker 0x80051880 path normalizes at 0x80051928 and stores C068+4 at 0x80051938.
- Directory worker 0x80051E08 collects the low-level group with 0x80053040 at 0x80051EEC, passes its result to 0x800524F8 at 0x80051EF4, and branches on the normalized value at 0x80051EFC. Its retry/error completion path calls the shared result/wait helper 0x80052028 at 0x80051F1C.
- Format worker 0x800523C0 collects low-level flags with 0x80053040 at 0x80052410 and normalizes at 0x80052418; the normalized result is returned from the worker.
- The other state-machine branches may call 0x800524F8 with explicit state/status values rather than a raw event-helper result. Do not equate every A0 passed to this function with an event spec.

#### 7.32.4 Propagation to public read/write return values

- Function 0x80052028 is the common completion/result accessor. With A0=0 it waits until request completion flag C068+8 is nonzero. It then copies C068+4 to the caller's A2 output pointer (if non-null), copies C068+0 to the caller's A1 output pointer (if non-null), clears C068+8, and returns 1. If there is no active request and no completed request, it returns -1.
- The public read wrapper 0x80015D40 calls the request submitter 0x800519B8 at 0x80015D64, then calls 0x80052028 at 0x80015D74 with A0=0 and A2=&stack+0x1C. It returns the dword at stack+0x1C at 0x80015D7C.
- The public write wrapper 0x80015D90 similarly calls 0x80051BE0 at 0x80015DB4, calls 0x80052028 at 0x80015DC4 with A0=0/A2=&stack+0x1C, and returns that dword at 0x80015DCC.
- Thus the C068+4 normalized result is observably propagated as the public read/write wrapper's return value. The directory/format result branches are documented above; exact public semantic names for every numeric status remain bounded by the BIOS event table and the observed call paths.

**Confirmed:** event-flag order and arithmetic for both collectors; 0x800524F8's exact five-way mapping; all seven direct normalizer callsites; stores into C068+4; 0x80052028 wait/copy/clear behavior; direct public read/write return propagation.

**Open:** application-level naming/handling for every numeric status across all public wrappers; combinations of simultaneously raised event flags; the full meaning of the separate C068+0 result word; and the runtime invocation path of completion pump 0x8005254C.


### 7.32 Memory Card event-code reduction and public status propagation

This section distinguishes BIOS event specs, the weighted flag result returned by event-group polling helpers, and the normalized application status stored in the shared C068 request block.

#### 7.32.1 Event-group reduction

High-level callback flags at 0x8007BD68, 0x8007BD6C, 0x8007BD70, and 0x8007BD74 correspond, in order, to BIOS specs 0x0004, 0x8000, 0x0100, and 0x2000.

- 0x80052F74 waits until the sum of those flags is nonzero, computes `sum = f0 + (f1 << 1) + (f2 << 2) + (f3 << 3)`, calls B(0Bh) TestEvent for the four low-level handles at 0x8007BD58–0x8007BD64, clears its high-level flags, and returns `sum >> 1`.
- 0x80053040 applies the same weights and arithmetic shift to low-level flags 0x8007BD78, 0x8007BD7C, 0x8007BD80, and 0x8007BD84; it tests the high-level handles at 0x8007BD48–0x8007BD54 and clears its low-level flags.
- These functions return a compact code derived from a weighted flag set, not the original BIOS spec. The table below applies when exactly one flag is raised. Simultaneous flags are arithmetically combined; their independent semantic meaning is not established by this code alone.

| One raised event flag | Weighted sum | Event helper return (`sum >> 1`) |
|---|---:|---:|
| spec 0x0004 | 1 | 0 |
| spec 0x8000 | 2 | 1 |
| spec 0x0100 | 4 | 2 |
| spec 0x2000 | 8 | 4 |

#### 7.32.2 Normalizer 0x800524F8

The function at 0x800524F8 maps A0 to V0 exactly as follows:

| A0 | V0 |
|---:|---:|
| 0 | 0 |
| 1 | 2 |
| 2 | 1 |
| 4 | 3 |
| Any other value | A0 OR 0x8000 |

Instruction proof: the branch at 0x800524FC sends A0=1 to the result-2 path; 0x80052504 tests signed A0<2 (zero returns zero, other values in that range use A0|0x8000); 0x80052520 tests A0=2 and returns 1; 0x8005252C tests A0=4 and returns 3; fallback paths return A0|0x8000. The return is copied from V1 in the JR delay slot at 0x80052548.

For one raised event flag, combining §§7.32.1 and 7.32.2 yields:

| BIOS event spec | Event-group return | Normalized value |
|---|---:|---:|
| 0x0004 | 0 | 0 |
| 0x8000 | 1 | 2 |
| 0x0100 | 2 | 1 |
| 0x2000 | 4 | 3 |

Class remains significant: 0xF4000001 is the higher-level file/device event group; 0xF0000011 is the lower-level Memory Card hardware-I/O group. Do not label normalized value 3 as “card ejected” for the lower-level class, where spec 0x2000 is documented as a hardware I/O error. References: https://psx.wiki/system/bios/events/ ; https://psx-spx.consoledev.net/ps1/kernelbios/event-summary/ .

#### 7.32.3 Callsites and storage

A fresh aligned-instruction scan of the original `SLPS_014.65` found exactly seven direct JAL callsites to 0x800524F8: `0x800510FC`, `0x800511A8`, `0x80051430`, `0x80051794`, `0x80051928`, `0x80051EF4`, and `0x80052418`.

- Common worker 0x80051028 uses it at 0x800510FC and 0x800511A8, storing results into C068+4 at 0x8005110C/0x800511B8.
- State-result worker 0x80051430 stores V0 to C068+4 at 0x80051440.
- Read worker 0x80051694 normalizes at 0x80051794 and stores C068+4 at 0x800517A4.
- Write worker 0x80051880 normalizes at 0x80051928 and stores C068+4 at 0x80051938.
- Directory worker 0x80051E08 collects low-level flags with 0x80053040 at 0x80051EEC, normalizes at 0x80051EF4, and branches on the result at 0x80051EFC. Its retry/error completion path calls 0x80052028 at 0x80051F1C.
- Format worker 0x800523C0 collects low-level flags at 0x80052410 and normalizes at 0x80052418; the normalized value is returned from the worker.
- Some normalizer callers supply explicit state/status values rather than a raw event-helper result. Do not equate every A0 value with an event spec.

#### 7.32.4 Propagation to public read/write return values

- Function 0x80052028 is the common completion/result accessor. With A0=0 it waits until C068+8 is nonzero, copies C068+4 to caller A2 (if non-null) and C068+0 to caller A1 (if non-null), clears C068+8, and returns 1. If there is no active or completed request it returns -1.
- Public read wrapper 0x80015D40 calls submitter 0x800519B8 at 0x80015D64, then calls 0x80052028 at 0x80015D74 with A0=0 and A2=&stack+0x1C. It returns stack+0x1C at 0x80015D7C.
- Public write wrapper 0x80015D90 similarly calls 0x80051BE0 at 0x80015DB4, calls 0x80052028 at 0x80015DC4 with A0=0/A2=&stack+0x1C, and returns that dword at 0x80015DCC.
- Thus C068+4 is observably propagated as the public read/write wrapper's return value. The exact application-level names for every numeric status remain bounded by the event references and call paths.

**Confirmed:** flag order and arithmetic for both collectors; exact 0x800524F8 mapping; seven direct normalizer callsites; C068+4 stores; 0x80052028 wait/copy/clear behavior; public read/write return propagation.

**Open:** application-level naming/handling for every numeric status; simultaneous-event combinations; meaning of C068+0; and runtime invocation path for completion pump 0x8005254C.


### 7.33 C068+0 is an active asynchronous-operation tag, not an error status

C068+0 (global 0x8006BC68) has two linked roles: zero means that the shared Memory Card request slot is idle; a nonzero value prevents a second request from starting and identifies which asynchronous worker/request family is active. It is not the normalized error status; the latter is C068+4.

#### 7.33.1 Lifecycle evidence

- Initializer 0x80050F2C writes zero to C068+0, C068+4, and C068+8; it sets the open-file descriptor at C068+0x10 to -1.
- Completion pump 0x8005254C, only after the four-entry callback stack becomes empty, copies C068+0 to 0x8006BCB8 and C068+4 to 0x8006BCBC, sets C068+8 to 1, then clears C068+0 and C068+4. If the optional completion callback at C068+0x40 is non-null, it receives the saved C068+0 value in A0 and saved C068+4 value in A1.
- Wait/unregister routine 0x80050F7C spins while C068+0 is nonzero before unregistering software callback slot 7 and cleaning request resources.
- Read submitter 0x800519B8 and write submitter 0x80051BE0 reject entry while C068+0 is nonzero. The open/create probe 0x80052138, delete worker 0x800522A4, and format worker 0x800523C0 also guard their operation against an already active shared request.

This establishes C068+0 as the shared active-operation/tag word, while C068+4 is the normalized status and C068+8 is the completed-result flag.

#### 7.33.2 All nonzero tags found in the original EXE

The bounded scan of direct stores to C068+0 finds values 1 through 6. Each store occurs with the listed callback function being enqueued:

| Tag | Store site | Callback enqueued | Role confirmed from callback body / caller |
|---:|---:|---:|---|
| 1 | 0x80050FEC | 0x80051028 | common Memory Card status/event worker; public caller 0x80015C20 |
| 2 | 0x80051208 | 0x80051244 | table-driven Memory Card state worker; called through 0x800511E0 |
| 3 | 0x80051A70 | 0x80051AD8 | read-operation orchestrator; public caller 0x80015D64 |
| 4 | 0x80051C98 | 0x80051D00 | write-operation orchestrator; public caller 0x80015DB4 |
| 5 | 0x80051650 | 0x80051694 | lower-level read worker; scheduled by helper 0x800515E0 |
| 6 | 0x8005183C | 0x80051880 | lower-level write worker; scheduled by helper 0x800517D0 |

Additional exact caller census:
- 0x80050FC4 (tag 1) has one direct JAL caller: 0x80015C20.
- 0x800511E0 (tag 2) has direct JAL callers: 0x80015BEC, 0x8005150C, 0x80051F1C, 0x80052208, and 0x8005233C.
- 0x800519B8 (tag 3) is directly called at 0x80015D64.
- 0x80051BE0 (tag 4) is directly called at 0x80015DB4.
- The tag-5 and tag-6 stores occur in the enqueue helpers 0x800515E0 and 0x800517D0 respectively; their actual nested scheduling contexts are reached through the task-worker chain, not through direct JAL references to those helper entries.

The numerical values are therefore confirmed request/worker tags by their stores and associated enqueues; do not rename tags 1, 2, 5, or 6 into higher-level application operations without additional evidence. The exact meanings of the user callback's A0 tag values remain bounded to this table.

#### 7.33.3 Separation of fields

| C068 field | Address | Established role |
|---|---:|---|
| +0x00 | 0x8006BC68 | zero = idle; nonzero = active request/worker tag 1–6 |
| +0x04 | 0x8006BC6C | normalized completion/error status |
| +0x08 | 0x8006BC70 | completion-ready flag consumed by 0x80052028 |
| +0x10 | 0x8006BC78 | open file descriptor (initialized to -1) |
| +0x40 | 0x8006BCA8 | optional completion callback pointer |

**Confirmed:** all six nonzero tag store sites and their paired enqueue callback values; idle/busy guard behavior; tag/status/result-flag separation; tag and status copied by value to completion callback.

**Open:** application-facing semantic names for callback tags 1, 2, 5, and 6; the precise external callback contract expected at C068+0x40; and the runtime invocation source for 0x8005254C.


### 7.34 FCB status repair in the Memory Card firstfile trampoline

This closes the structural meaning of the first dword read and conditionally written by trampoline 0x8005283C. It does **not** make the intention of the original game programmer a confirmed fact.

#### 7.34.1 FCB field identification

The code at the entry of 0x8005283C performs:

| VA | Instruction | Effect |
|---|---|---|
| 0x80052864 | `lw v0,0(s2)` | read FCB+0 |
| 0x8005286C | `bne v0,zero,0x8005287c` | leave any nonzero status unchanged |
| 0x80052874 | `addiu v0,zero,1` | prepare status/access mode = 1 |
| 0x80052878 | `sw v0,0(s2)` | write 1 to FCB+0 only if it was zero |

The BIOS FCB schema identifies offset +0 as `status`: zero means a free FCB; any nonzero value is the access mode. Offset +0x04 is the device port number for Memory Card FCBs. The FCB array contains sixteen records of 0x2C bytes each. Reference: PSX-SPX, BIOS Control Blocks: https://psx-spx.consoledev.net/ps1/kernelbios/control-blocks/ .

Thus the instruction-level fact is **confirmed**: the trampoline changes a free FCB to status/access mode 1 and leaves an already allocated FCB unchanged. The ordinary open access-mode definition uses bit 0 for read and bit 1 for write; the trampoline's literal value 1 is the read-mode value. Reference: PSX-SPX, BIOS File Functions: https://psx-spx.consoledev.net/ps1/kernelbios/file-functions/ .

#### 7.34.2 Relation to the documented firstfile2 FCB bug

The PSX-SPX BIOS documentation records a specific `firstfile2/nextfile` defect:

- On the first `firstfile2` call, the BIOS searches for a free FCB and uses it as the search FCB.
- It does not mark that FCB as allocated.
- It remembers the selected search FCB; subsequent searches may continue using the same FCB without checking whether another file operation has since claimed it.
- Therefore another file function can accidentally allocate/use the same still-free FCB during directory enumeration.

Reference: PSX-SPX, BIOS File Functions, `B(42h) firstfile2` notes: https://psx-spx.consoledev.net/ps1/kernelbios/file-functions/ . The same defect is summarized in the PlayStation Wiki BIOS File I/O reference: https://psx.wiki/system/bios/file-io/ .

#### 7.34.3 Confirmed fact versus inferred purpose

**Confirmed from the original EXE:**
- DCB+0x34 for the path-selected device is temporarily replaced by trampoline 0x8005283C during B(42h) `firstfile2`.
- The trampoline receives the FCB pointer in A0, reads FCB+0, and writes status/access mode 1 only when it was zero.
- It restores the original DCB+0x34 pointer and chains that original device `firstfile` callback with the same A0/A1/A2 arguments.

**Inferred from the documented BIOS defect:**
- The conditional 0→1 write is a workaround that reserves the `firstfile2` search FCB so normal file operations do not mistake it for a free FCB while a directory search is active. The code action matches the BIOS bug exactly, but the EXE contains no explanatory symbol/comment proving programmer intent.
- The write uses the BIOS read access mode value (1), which makes the FCB non-free while preserving the original firstfile call.

**Open:**
- The exact runtime FCB index chosen by the BIOS, the actual DCB firstfile function pointer for the active device, and whether every BIOS revision used by the game has the same firstfile2 defect. These require runtime/BIOS-version evidence and are not encoded as constants in the game EXE.



### 7.35 Single-entry directory existence probe 0x80015CA8

The wrapper at 0x80015CA8 is a specialized “does exactly one entry match?” probe built on the general directory worker 0x80051E08. Its return convention is intentionally different from the worker's ordinary success return.

#### 7.35.1 Exact arguments and return construction

At entry 0x80015CA8:
- A0 (path) is copied to A1 for worker 0x80051E08.
- A0 is set to zero.
- A2 is set to a local 40-byte DIRENTRY buffer at SP+0x18.
- A3 is set to the local result-count dword at SP+0x40; that dword is explicitly initialized to zero.
- Stack argument 5 is zero; stack argument 6 is one. The worker therefore starts at index 0 and is asked for exactly one result.
- After the worker returns, the wrapper reads the result count. If count equals 1, it overwrites V0 with -1; otherwise it preserves the worker's V0.

Therefore, on the ordinary successful worker path:
- One matching directory entry → result count 1 → wrapper returns **-1**.
- No matching entry → result count 0 → wrapper returns **0**.
- A worker error is preserved when the count is not 1.

This is not the generic “enumerate files” return convention. It is an existence probe with the counterintuitive sentinel `-1 = one matching entry found`.

#### 7.35.2 Direct callers

The original `SLPS_014.65` contains exactly five direct JAL callers of 0x80015CA8:

| Callsite | Path pointer passed | Following use |
|---|---:|---|
| 0x8002BFB8 | 0x80011730 | On -1, reads 0x180 bytes into object buffer |
| 0x8002C47C | 0x80011730 | On -1, reads 0x180 bytes into object buffer |
| 0x8002CE54 | 0x80011730 | On -1, reads 0x180 bytes into object buffer |
| 0x8002DE18 | 0x800118D4 | On -1, reads 0x180 bytes into object buffer |
| 0x8002F2E0 | 0x800119E0 | On -1, reads 0x180 bytes into object buffer |

At all five callers, the immediate branch compares V0 against -1; only the -1 path enters the associated B(34h) read wrapper 0x80015D40. This independently confirms the sentinel interpretation from the callsites, not just from the callee.

A direct aligned-word JAL scan found no callers of the general forwarding wrapper 0x80015D00. It remains a statically exposed forwarding entry but its call path, if any, is indirect or supplied by external code/data.

**Confirmed:** 0x80015CA8 sets a one-result limit and returns -1 only when exactly one entry was copied; its five direct callers compare against -1 and then read the file. The no-entry path returns the worker's ordinary zero result when no error occurs.

**Open:** application-level names/content of the three path strings and whether the general 0x80015D00 wrapper is reached indirectly.


### 7.36 Memory Card filename composition and port selector

The directory/file workers do not receive a fully qualified `buXX:` path from their callers. They construct the device prefix from the port value, then append the supplied filename.

#### 7.36.1 Prefix builder 0x800525D4

- Entry 0x800525D4 receives the numeric port selector in A0 and a destination buffer in A1.
- It copies six bytes from the NUL-terminated constant at VA 0x80012AF0, whose exact contents are `bu00:` followed by NUL, into the destination.
- It converts the port selector into two uppercase hexadecimal ASCII digits and overwrites destination bytes +2/+3. The other prefix characters remain `bu` and `:`.
- Therefore A0=0 produces `bu00:`; A0=0x10 produces `bu10:`. The BIOS FCB documentation identifies Memory Card port 0x00 as slot 1 and 0x10 as slot 2. Reference: https://psx-spx.consoledev.net/ps1/kernelbios/control-blocks/ .
- Function 0x800301D0 then appends the supplied NUL-terminated filename to this prefix. It obtains both string lengths through helper 0x800302D0 and copies the second string at the end of the first; this is concatenation, not replacement.

#### 7.36.2 Exact filenames used by the five existence probes

The five callers of 0x80015CA8 documented in §7.35 pass these filename pointers:
- 0x80011730, 0x800118D4, and 0x800119E0 each point to the exact NUL-terminated ASCII string `BISLPS-01465 SNEO` (bytes: `42 49 53 4C 50 53 2D 30 31 34 36 35 20 53 4E 45 4F 00`).
- The first three existence checks use pointer 0x80011730; the fourth uses 0x800118D4; the fifth uses 0x800119E0.
- Since 0x80015CA8 supplies A0=0 as the port selector, the actual constructed BIOS path for these checks is `bu00:BISLPS-01465 SNEO`.
- After a -1 existence result, each of the five callers reads 0x180 (384) bytes through public wrapper 0x80015D40.

The string's exact byte content and its use as the filename argument are confirmed. Its semantic expansion/meaning (including the `SNEO` suffix) is not inferred.

#### 7.36.3 General listing wrapper 0x80015D00

- This wrapper forwards the caller's filename, output entry buffer, output count pointer, and maximum-result value to worker 0x80051E08.
- It sets the port selector A0=0 and the starting entry index (stack arg 5) to zero; its last stack argument is copied from caller A3.
- No direct JAL caller of 0x80015D00 was found in the complete original EXE image. Its indirect/external use remains open.

**Confirmed:** prefix constant `bu00:`; port-to-two-hex-digit transformation; FCB port values 00/10 for slot 1/slot 2; 0x800301D0 concatenates the filename; five existence-probe filename pointers and exact string bytes; 384-byte reads after the -1 sentinel.

**Open:** the semantic identity of the filename `BISLPS-01465 SNEO`; actual use of slot 2 in the remaining public wrapper paths; and any indirect caller of 0x80015D00.


### 7.37 Open-or-create and format return paths

This checkpoint maps the direct return values from the public create/open and format wrappers to the exact branch behaviour in the original executable. Numeric values are recorded as code values; a semantic label is assigned only where the callee/caller proves it.

#### 7.37.1 File open-or-create helper 0x80052138

The public wrapper 0x80015C58 calls 0x80052138 with:
- A0=0 as the Memory Card port selector (slot 1);
- A1=filename;
- A2=the requested allocation size in Memory Card blocks.

The helper executes this sequence:

1. Build `bu00:` + filename using 0x800525D4 and 0x800301D0.
2. First call B(32h) `open` with access mode 1 (read-existing).
   - If the returned descriptor is nonnegative, close it with B(36h) and return **6**.
3. If the read-open fails, call B(32h) again with mode `(A2 << 16) | 0x0200`: bit 9 requests creation; upper 16 bits specify Memory Card allocation blocks.
   - If creation succeeds, close the descriptor and return **0**.
   - If it fails, wait for the lower-level event group and reduce/normalize its result. A normalized event value 3 re-enters the create attempt; value 2 increments a bounded retry counter (four attempts); zero is converted to **5**; otherwise the normalized value is returned unchanged. The separate no-event/default branch returns **7**.

The two direct game callers demonstrate the requested allocation size:
- 0x8002C820 calls `open-or-create(filename=0x80011730, blocks=2)`.
- 0x8002F63C calls `open-or-create(filename=0x800119E0, blocks=2)`.

Both callers treat return value 0 as the branch that writes the new file contents. A nonzero value takes an alternate/error branch. The observed return value 6 means the file already existed and was successfully opened/closed for the existence check; return 0 means the file was newly created and closed. Other values are the retry/error results above, not independently assigned user-facing names.

#### 7.37.2 Format wrapper and caller state transitions

- Public wrapper 0x80015C38 passes port selector A0=0 (slot 1) to format worker 0x800523C0 and returns its V0 unchanged.
- Worker 0x800523C0 rejects a competing active Memory Card request with -1. Otherwise it builds the port path via 0x800525D4, clears pending events, calls BIOS B(41h) `format`, gathers the low-level event group with 0x80053040, then returns the exact normalized result from 0x800524F8. It does not apply an additional translation after that normalizer.
- Direct callers are 0x8002C6C4 and 0x8002F500. Both route the result identically: result 0 sets the relevant state halfword to 0; result 1 stores 1; any other result enters the state-5 error path. This is the caller's observed state dispatch, not a claim that format succeeded for every code in either branch.
- The BIOS B(41h) function's documented return is 1=success, 0=failure, but this EXE worker's returned V0 is the post-event normalizer result; it is not simply the BIOS B(41h) return register. Reference: https://psx-spx.consoledev.net/ps1/kernelbios/file-functions/.

**Confirmed:** read-existing/close branch returns 6; create-with-block-count branch returns 0; both direct creators request two blocks; create failure retry/result mapping; public format wrapper passes slot 1 and returns worker result; two format callers' 0/1/other state branches.

**Open:** exact user-facing meanings of open/create codes 5 and 7 and normalized nonzero event results; whether the direct callers represent all file-create entry paths; any public format path for slot 2.


### 7.38 Revalidated DICR callback dispatch bound and EPICA callback-pointer census

#### 7.38.1 Original-executable DMA callback handler, full function boundary

The original `SLPS_014.65` was re-read from the supplied archive (SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`). The DMA callback dispatcher is a bounded hardware-channel consumer:

| VA | Instruction | Proven effect |
|---|---|---|
| 0x80042A5C | `srl v0,v0,24` | shifts DICR completion flags into low bits |
| 0x80042A60 | `andi s1,v0,0x7F` | retains hardware channel completion bits 0–6 |
| 0x80042A84 | `addu s0,zero,zero` | starts channel index at 0 |
| 0x80042A8C | `slti v0,s0,7` | tests channel index below 7 |
| 0x80042A90 | `beq v0,zero,0x80042AE4` | exits at index 7 |
| 0x80042A98 | `andi v0,s1,1` | tests the current channel completion bit |
| 0x80042ABC | `lw v0,0(s2)` | loads callback from current table slot |
| 0x80042ACC | `jalr ra,v0` | invokes non-null callback |

The table pointer is formed as `0x80062EF8` at 0x80042A78; each iteration advances the callback pointer by four bytes at 0x80042AD4. It therefore consumes only `0x80062EF8 + 4*n` for `n = 0..6`.

After servicing completion bits, the diagnostic path checks DICR's master flag. Its print loop independently tests `s0 < 7` at 0x80042B7C–0x80042B80 and reads the same seven callback slots. It does not call slot 7.

Setter 0x80042BAC has no range check: it computes `base + 4*A0`. Thus the registration at 0x80050F5C–0x80050F68 with A0=7 writes callback pointer 0x8005254C to slot address 0x80062F14. For this index the setter's enable calculation sets DICR bit 23 (master enable); bit 23 is not a hardware-channel completion bit. The dispatcher extracts completion bits 24–30 only and its loop bound is seven channels.

**Confirmed:** the only located DICR callback consumer is bounded to indexes 0–6; slot 7 is written by the setter but not read by this consumer. This does not prove that no separate software scheduler calls the registered function.

#### 7.38.2 Fresh full-container cross-reference against the original EPICA bytes

Original container:
- File size: 46,120,960 bytes.
- SHA-256: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- Directory: 768 slots; 702 nonempty payloads, IDs 0–701; EOF marker ID 702 with offset 0x2BFC000 and size zero; 65 zero slots IDs 703–767.

The following scans were repeated over all 702 nonempty stored payload byte ranges:

| Search target | Result |
|---|---|
| Literal LE32 pointer `0x8005254C` | 0 occurrences |
| Direct `JAL 0x8005254C` | 0 |
| Direct `J 0x8005254C` | 0 |
| `LUI reg,0x8005` then within eight words `ADDIU/ORI reg,reg,0x254C` | 0 |
| Direct `JAL 0x800212D0` | 7 (resource 1: five; resource 3: two) |
| Direct `JAL 0x8001433C` | 8 |
| Direct `JAL 0x80014550` | 11 |

This also revalidates the older direct-call inventories in `docs/XA_SELECTOR_MANIFEST.md`. The no-pointer result is scoped to the stored bytes; a compressed payload could conceal a pointer after decoding, and this scan does not rule out code assembled through arbitrary arithmetic or runtime data.

#### 7.38.3 Confirmed / open boundary

**Confirmed:**
- DICR hardware dispatcher `0x80042A2C` does not consume callback slot 7.
- EPICA has 702 nonempty payloads plus a separate zero-size EOF marker at directory ID 702; the former 703-payload count is corrected.
- No literal or direct static reference to `0x8005254C` was found in the 702 stored resource payloads.

**Open:**
- The actual caller/scheduler of `0x8005254C`, if any, remains unknown.
- The full static callback/call graph across dynamically decoded resources and BIOS/runtime-populated tables is not closed. Do not equate absence of a direct stored pointer with proof of non-invocation.




### 7.39 Completion-pump direct call graph and scheduler boundary

A fresh instruction scan of the original `SLPS_014.65` separates pump internals from its still-unidentified entry source.

#### 7.39.1 Pump body and its internal call edges

- `0x8005254C` first calls stack-empty test `0x80052AD4` at 0x80052554. If the stack is empty, it returns through 0x800525C4.
- If work exists, it calls worker-step helper `0x80052A60` at 0x80052564, tests emptiness again with `0x80052AD4` at 0x8005256C, then either returns while work remains or marks the request complete.
- Once the four-slot stack is empty it sets C068+8, copies C068+0 and C068+4 to 0x8006BCB8/BCBC, clears C068+0/+4, and optionally performs `jalr ra,a2` at 0x800525BC through the user completion callback stored at C068+0x40. This indirect call is the outgoing user callback, not an incoming call to the pump.
- Direct JAL census in the original executable: `0x80052A60` has exactly one caller, 0x80052564; `0x80052AD4` has exactly two callers, 0x80052554 and 0x8005256C; `0x8005254C` itself has zero direct JAL callers.
- The wait/unregister routine `0x80050F7C` only spins on C068+0 until it becomes zero, then calls the callback setter wrapper with channel/index 7 and NULL, followed by cleanup `0x80052DCC`. It does not step `0x80052A60` or directly call the pump.

#### 7.39.2 The sole static entry-address construction

Across the original EXE, the only standard MIPS address construction for function `0x8005254C` is:

| VA | Instruction | Effect |
|---|---|---|
| 0x80050F5C | `lui a1,0x8005` | upper address half |
| 0x80050F68 | `addiu a1,a1,0x254C` | completes 0x8005254C |
| 0x80050F64 | `jal 0x800421F4` | installs the pointer through the interface +0x14 method |
| 0x80050F60 | `addiu a0,zero,7` | selects callback-table index 7 |

An aligned instruction scan found no direct `J` or `JAL` to 0x8005254C in the original EXE. The same address-pair scan found no other `LUI 0x8005` → `ADDIU/ORI +0x254C` formation. Across all 702 nonempty stored EPICA payloads, there are also no direct `J`/`JAL` references or literal LE32 pointer words for 0x8005254C (scope and compression boundary in §7.38.2).

#### 7.39.3 Confirmed / open boundary

**Confirmed:**
- The task-step helper 0x80052A60 is only called directly from the pump.
- The pump itself has no direct static caller in the boot EXE.
- Its only statically found address construction is the `SetDMACallback(7,0x8005254C)` registration.
- The registered slot 7 is not read by the known DICR handler (see §7.38.1).

**Open:**
- A separate runtime/software scheduler may still call the pump indirectly, but no concrete caller or dispatch table has been found.
- It remains unproven whether this path is dynamically supplied by BIOS/device code, a runtime table, or whether the slot-7 registration is an ineffective/obsolete path. Do not label the pump unreachable or dead until the external/dynamic boundary is resolved.
