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

**Boundary of the conclusion:** this closes the earlier claim that resource ID 6 had no runtime consumer. It does **not** yet prove that this descriptor is the game's primary text renderer, that the second pointer is used for a particular screen, or that its derived tables are eventually uploaded to VRAM. Those are downstream semantic/draw-path questions and remain open.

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
