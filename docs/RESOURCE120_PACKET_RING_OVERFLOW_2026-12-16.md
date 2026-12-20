# Resource120: exact 70-packet overflow in the three-line combat message — 2026-12-16

## Finding

**Confirmed static explanation for the disappearing prefix `Имперский со`: the selected Resource120 event child has a 70-entry glyph-SPRT packet ring, while the exact translated block contains 82 glyph-producing characters. The final 12 characters reuse packet slots 0–11 and replace the first 12 characters of the same string.**

This is a packet-buffer overwrite, not a proportional-font width limit and not the separate gradual whole-row Y-scroll.

## Exact source text and count

The supplied build-kit file `seed/0120.json`, record `index: 2`, contains:

- `Имперский солдат 2:`
- `Похоже, в этой деревне из Нейро-мехов`
- `есть только эти две машины`

Counts include every ordinary glyph-producing character, including punctuation and spaces:

| Line | Glyph-producing characters |
|---|---:|
| Speaker | 19 |
| Dialogue row 1 | 37 |
| Dialogue row 2 | 26 |
| **Total** | **82** |

The exact game-text encoder in `tools/japanese/patch_ascii_compat.py` maps ordinary space to the custom two-byte marker `84 9F`. This is not the parser's ASCII-space pen-only branch: it is consumed through the two-byte glyph path and generates a glyph packet. The other translated letters and punctuation also resolve as glyphs. CR is ignored and LF moves the pen to the next line; neither creates a glyph packet.

Encoding this exact record with the kit's `encode_game_text` produces 167 bytes. Parsing the encoded stream using the confirmed CP932 path gives 82 glyph packets and four CR/LF control bytes.

## Fixed packet capacity and overwrite order

The original Resource-1 Event120 setup at `0x800927B8`:

- resets the shared packet allocator cursor `CTX+0x16` to zero at `0x80092804`;
- makes two child allocations of `0x46` records (70): calls at `0x80092814` and `0x8009289C`;
- therefore assigns slot 0 `[0,70)` and slot 1 `[70,140)`.

The allocator `0x8001FE88` stores the current cursor in child+0x02 and the requested count in child+0x06, then advances the context cursor. During parsing, `0x800201D4` increments the active count and clamps it to child+0x06. The packet cursor wraps inside that same child range. Text pen X/Y is stored separately, so wrapping the packet cursor does not restart the text at the beginning.

For this 82-glyph string:

- packets 0–69 initially occupy the 70 allocated records;
- packet 70 wraps to record 0; packets 71–81 reuse records 1–11;
- the reused packets are the final 12 characters **`и две машины`**;
- records 0–11 previously held **`Имперский со`**.

Thus the first twelve speaker-line glyphs are replaced by the last twelve glyphs on the third row. The surviving speaker suffix is `лдат 2:`. This is an exact count match for the reported visual symptom.

## Why this is not the separate vertical-scroll animation

The Event120 context uses a 320-pixel right boundary (`CTX+0x26=0x140`) and a 16-pixel line pitch (`CTX+0x28=0x10`). The 82-character count is a packet count, not a measure of width. The translated rows fit within the 320-pixel line width; in particular the two dialogue rows are well below that boundary with the current proportional metrics.

The distinct vertical-scroll condition in `0x800201D4` compares saved pen Y plus child Y displacement against the per-slot threshold. The slot-0 initial Y is 19, its threshold is 66, and two LF controls place the third row at Y=51. This three-row block does not reach the fourth-line Y=67 trigger. Accordingly, the established 2-pixel × 8 whole-child scroll is not needed to explain this screenshot. That mechanism remains real for later lines/overflow, but it is independent from the 70-packet ring overwrite described here.

## Capacity implication (not patched here)

The renderer descriptor has 288 draw records. Raising each of the two Event120 child allocations from 70 to 96 would reserve 192 records total, within that 288-record pool, and would hold this 82-glyph message without wrapping. This is a candidate correction only; verify all descriptor users and both child call paths before changing the immediate values. A shorter translation of at most 70 glyph-producing characters is a content workaround, not a renderer fix.

The current integrated Event120 atomic-scroll parameter patch changes scroll timing (2 px × 8 to 16 px × 1); it does not change the child packet capacity and therefore cannot fix this overflow.

## Evidence boundary

**Confirmed statically:** the exact seed text; encoder's space marker; exact 82-glyph count; 70-record per-child allocation; parser count clamp and cyclic packet cursor; 12-packet overwrite arithmetic.

**Not claimed:** a live emulator frame or console capture. The visual mapping follows directly from the packet arithmetic and matches the reported removed prefix, but an emulator capture is still the final runtime confirmation.

No game binary, EXE, seed, font bitmap, metrics CSV or runtime patch was changed for this investigation.


## 2026-12-20 correction — block 2 child-ring ownership is not yet proven

**Status correction:** the earlier headline conclusion that this 82-glyph block is proven to overwrite the first 12 glyphs of a 70-entry ring is too strong. The 82-glyph encoder count and the two 70-entry ranges created by Event120 are confirmed, but the tested text block's event-state record does not yet have a proven child-row index or initial packet cursor. The exact overwrite sequence is therefore an **unresolved candidate**, not a confirmed explanation.

### Correct event-state record for text block index 2

The later caller-side trace in `docs/RESOURCE120_GLYPH_PIPELINE_REVIEW_2026-12-18.md` establishes the actual route:

- Resource120 script 3, command at resource offset `0x00AB`, is `0A 02 05 00`.
- Command byte `+1` is text-block index `2`; command byte `+2` is event-state record index `5`.
- Resolver `0x800942F8` stores the selected text pointer in event record `G + 0x14AC + 24*5`.
- The per-frame updater later reads the same event-state index from interpreter state and passes that record to `0x800201D4`.
- The parser reads event-record `+0x08` as the child-row index and `+0x12` as the packet cursor.

This supersedes any interpretation that the JSON text-block index 2 is itself event-state record 2.

### What the two 70-entry allocations actually prove

Resource-1 setup `0x800927B8` creates two 24-byte event objects at `G+0x14AC` and `G+0x14C4`. Both store the same context pointer `G+0x142C`. The setup resets `CTX+0x16` to zero, then calls `0x8001FE88` twice with `A0=70` at `0x80092814` and `0x8009289C`.

At `0x8001FE88`, the requested count is stored in child-record `+0x06`; the current `CTX+0x16` value is stored as child-record `+0x02`, then `CTX+0x16` advances by the requested count. Therefore these two calls create ranges `[0,70)` and `[70,140)` in the shared tile/packet index space. They do **not** by themselves prove that event-state record 5 uses either range.

### Parent descriptor capacities; why 96+96 is not a safe proposal

The original descriptor constructor `0x8001E548` allocates three arrays from descriptor counts:

- `84 * descriptor+0x04` bytes for glyph tile source storage;
- `64 * descriptor+0x06` bytes for child records;
- `44 * descriptor+0x08` bytes for child-entry metadata.

Two confirmed descriptor initializers set these count triples:

| Initializer | `+0x04` tile capacity | `+0x06` 64-byte child records | `+0x08` 44-byte entries |
|---|---:|---:|---:|
| `0x80016654` | 128 | 32 | 288 |
| `0x8001942C` | 160 | 32 | 288 |

The allocator's `CTX+0x16` cursor advances by each child ring's requested count. The value 288 is the number of 44-byte child-entry metadata records, **not** 288 glyph SPRT packets. For the 160-tile descriptor, changing both 70-entry ranges to 96 would request 192 tile slots, exceeding the descriptor's 160-entry glyph tile source allocation if both belong to that same context. The earlier recommendation to raise both allocations to 96 based on a 288-record pool is withdrawn.

### Remaining proof required before changing the game

Still Open:

1. The value written to event record 5 `+0x08` (which child-record index it uses).
2. The initial value written to event record 5 `+0x12` (fresh ring base or preserved cursor).
3. Whether either selected child record's `+0x06` capacity is exactly 70 at the time block 2 is parsed.
4. Whether other allocations or resets alter `CTX+0x16` between Event120 setup and the block-2 parser call.

The known evidence places assignment/reset work in helper `0x800205A8` and the adjacent range `0x800205A8–0x8002077C`, which remains outside the scope of this pass. Continue from caller-side stores, resource tables, and other call paths without reopening that range. Do not patch either 70 immediate until the selected child and cursor are established.

**No EXE, EPICA payload, generated C, translation, font, or user asset was changed.**


## 2026-12-20 follow-up — record 5 cursor reset writes found, parse-time state still open

The direct reset-path scan found that Resource-1 0x80080368 loads the global state pointer from 0x80066628 and stores zero at G+0x1536 (0x800803D4). The main EXE calls this routine at 0x8001B5C4.

A second reset routine, Resource-1 0x80094D28, also loads the same global state pointer and stores zero to G+0x1536 on its A0==0 path (0x80094DA4) and its A0==1 path (0x80094FD0). Its caller 0x800937BC supplies the sign-extended byte from the current script-state pointer.

With event record 5 base G+0x1524, this exact address is record +0x12, the packet cursor. This confirms that the packet cursor is cleared on those reset paths. It does not close the parse-time cursor question: the text-block resolver later calls 0x800205A8 on record 5 after storing its string pointer, and the behavior of that excluded helper is not inspected here. Event record 5 +0x08 (child-row index) also remains Open. Thus no claim is made that the 82 glyph packets necessarily target the first or second 70-entry ring.


## 2026-12-20 follow-up — cursor clear is followed by conditional value 1 stores

Resource-1 function 0x80080368 loads global state G from 0x80066628, clears G+0x1536 at 0x800803D4, but later in the same function can write 1 to that field at 0x80080584 or 0x8008065C. The former branch requires helper 0x800800C8 to return 2 and computed delta s2 to equal zero; the latter requires the second 0x800800C8 call to return 1 and s2 to equal zero. The routine is called by main-EXE site 0x8001B5C4 after 0x8007C83C returns zero. This confirms a conditional cursor initialization, not an unconditional final zero.

Other immediate matches at Resource-1 0x8007AB70/ABA0/AD04 use s0/s1 pointers derived from s2+v1, and 0x80088224/88344 use t0; those pointer identities are not established as G or event record 5 and remain candidates only. The final parse-time value after the resolver's call to excluded helper 0x800205A8 remains Open. Do not infer the 82-glyph overwrite or patch capacity from the early clear.


## 2026-12-20 scope correction — actual block-2 event is record 0, not record 5

The user-relevant Resource120 command is scenario 0 at resource offset 0x4C: bytes 0A 01 02 00 (actor selector 1, text block 2, event record 0). The resource itself is SHA-256 e9e2b0105e6580b24b5a543668489c0b814ba86c484cff42880757642dfcaae0. The separate command 0A 02 05 00 at offset 0xAB belongs to a different script path and must not be used to identify the user's message.

For scenario 0, setup assigns event record 0 the first 70-packet child range [0,70), and record 1 the second range [70,140). The relevant resolver selects event record 0. The already-documented narrow lifecycle analysis of 0x800205A8 confirms it preserves the selected child ID and sets the packet cursor to the -1 first-use sentinel; the parser initializes from child+0x02, so record 0 begins at packet base 0. The 2026-12-20 record-5 cursor-store trace is valid only for the separate script, not for this case.

CR/LF does not reset the packet cursor. Consequently an 81-glyph four-row message reuses 11 slots, while the archived 82-glyph three-row fixture reuses 12. Do not attribute the user's exact symptom to the archived fixture's exact count; the user's actual four-row text is still not in the archived kit.

## 2026-12-20 implementation — first visible dialogue ring extended to 160

The prior “No 70-capacity patch was made” research notes describe the earlier analysis-only state. The fix is now applied in the EPICA packer and existing two-BAT build:

- First Event120 allocation immediate at Resource-1 +0x26A30 changes70→160; exact first/second allocator JAL guards are checked; second capacity at +0x26AD0 stays70.
- Resulting packet ranges are [0,160) and [160,230), total230 of288 persistent draw-record/atlas slots. This remains disjoint from auxiliary [250,254) and [254,262) rows and actor allocations from262.
- Measured workload for this layout is about19 glyph tokens for the speaker prefix plus three Russian rows of about40–42 tokens each: roughly139–145 packet slots, leaving15–21 within the160-slot ring. Under that estimate the four-row message completes without wrapping over its opening glyphs; the row4 vertical movement also moves the oldest line offscreen. Exact later test text is not archived.
- Atomic scroll is still only a cadence optimization; the new capacity is the part that prevents premature visible-row replacement.
- Local validation: 5/5 focused ring tests, 4/4 packed model tests, EPICA36/36, font18/18, 73/73 known LZSS profiles and 702/702 resource round-trip. GitHub Actions run 50559534181 passed package and Windows-smoke jobs.
- Latest kit artifact 17338297038, 76 files, SHA-256 6d7379d8b1facd98fa486705f857a1fea8c36405362119c606626b7cb6741d7d.
- Final gameplay confirmation remains open; the change is statically and build-pipeline verified, not physically exercised in the game yet.

See docs/RESOURCE120_VISIBLE_WINDOW_RING_FIX_2026-12-20.md.
