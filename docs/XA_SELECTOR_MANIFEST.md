# XA selector-to-sidecar manifest

## Evidence and formulas

This manifest joins the 57-row selector tables in the boot executable to the actual sidecar sector bytes. Inputs: `SLPS_014.65`, `EPICA.BIN`, and `STELLA.XA` from the supplied archive.

- Selector start/length table: executable VA `0x8005ABD0`, file offset `0x4B3D0`, 57 records of two little-endian halfwords.
- Selected XA channel table: executable VA `0x8005AB94`, file offset `0x4B394`, 57 bytes.
- For selector row `i`: `sector_offset=(start_unit-1)*8`; `sector_span=length_unit*8-32`. Sidecar interval is zero-based, half-open `[sector_offset, sector_offset+sector_span)`.
- The selector calls `0x80015578(0)`, which resolves the first extent's base LBA. All 53 positive selector intervals fit inside resource-ID-4 extent 0 (3,120 sectors). Four rows produce a negative span (-24) and are retained as invalid/sentinel entries, not treated as playable ranges.
- The sidecar has a 44-byte RIFF/CDXA wrapper followed by 2,352-byte sectors. File byte offset for a sidecar sector boundary `s` is `44 + s*2352`.
- XA audio sectors in these windows use file number 1, submode `0x64` (audio + Form 2 + real-time), coding `0x01` (stereo, 37.8 kHz, 4-bit ADPCM). `0xE4` is the same audio submode with EOF set. The “non-audio/zero” column counts every sector in the interval that is not one of those audio-submode sectors.

## Resource-ID-4 extent map

Resource ID 4 is a raw 292-record table; the first seven extents partition the 80,501-sector sidecar. Extent sector intervals below are zero-based and half-open.

| Extent | Stored start (1-based) | Length | Sidecar sectors |
|---:|---:|---:|---:|
| 0 | 1 | 3,120 | [0, 3,120) |
| 1 | 3,121 | 1,904 | [3,120, 5,024) |
| 2 | 5,025 | 27,672 | [5,024, 32,696) |
| 3 | 32,697 | 13,800 | [32,696, 46,496) |
| 4 | 46,497 | 13,800 | [46,496, 60,296) |
| 5 | 60,297 | 5,840 | [60,296, 66,136) |
| 6 | 66,137 | 14,365 | [66,136, 80,501) |
| 7 | 80,502 | 0 | terminal |

## All 57 selector rows, cross-checked against sidecar bytes

“Selected audio” counts only audio sectors whose channel matches the selector row. “All audio” counts audio sectors on every channel within the same interval. EOF identifies an audio EOF sector anywhere in the interval; the EOF channel is shown explicitly. A negative span is invalid and has no sector scan.

| Selector | Ch | Start unit | Length unit | Offset | Span | Selected audio | All audio | Non-audio/zero | EOF |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | 0 | 1 | 13 | 0 | 72 | 9 | 45 | 27 | — |
| 1 | 0 | 14 | 30 | 104 | 208 | 26 | 130 | 78 | — |
| 2 | 0 | 44 | 28 | 344 | 192 | 24 | 120 | 72 | — |
| 3 | 0 | 72 | 24 | 568 | 160 | 20 | 100 | 60 | — |
| 4 | 0 | 96 | 23 | 760 | 152 | 19 | 95 | 57 | — |
| 5 | 0 | 119 | 13 | 944 | 72 | 9 | 45 | 27 | — |
| 6 | 0 | 132 | 1 | 1048 | -24 | — | — | — | invalid |
| 7 | 0 | 133 | 40 | 1056 | 288 | 36 | 180 | 108 | — |
| 8 | 0 | 173 | 42 | 1376 | 304 | 38 | 190 | 114 | — |
| 9 | 0 | 215 | 1 | 1712 | -24 | — | — | — | invalid |
| 10 | 0 | 216 | 1 | 1720 | -24 | — | — | — | invalid |
| 11 | 0 | 217 | 18 | 1728 | 112 | 14 | 70 | 42 | — |
| 12 | 0 | 235 | 14 | 1872 | 80 | 10 | 50 | 30 | — |
| 13 | 0 | 249 | 1 | 1984 | -24 | — | — | — | invalid |
| 14 | 1 | 1 | 21 | 0 | 136 | 17 | 85 | 51 | — |
| 15 | 1 | 22 | 31 | 168 | 216 | 27 | 135 | 81 | — |
| 16 | 1 | 53 | 36 | 416 | 256 | 32 | 160 | 96 | — |
| 17 | 1 | 89 | 46 | 704 | 336 | 42 | 210 | 126 | — |
| 18 | 1 | 135 | 12 | 1072 | 64 | 8 | 40 | 24 | — |
| 19 | 1 | 147 | 34 | 1168 | 240 | 30 | 150 | 90 | — |
| 20 | 1 | 181 | 27 | 1440 | 184 | 23 | 115 | 69 | — |
| 21 | 1 | 208 | 12 | 1656 | 64 | 8 | 40 | 24 | — |
| 22 | 1 | 220 | 29 | 1752 | 200 | 25 | 125 | 75 | — |
| 23 | 1 | 249 | 31 | 1984 | 216 | 27 | 109 | 107 | EOF: ch 0 @ 1984 |
| 24 | 2 | 1 | 31 | 0 | 216 | 27 | 135 | 81 | — |
| 25 | 2 | 32 | 49 | 248 | 360 | 45 | 225 | 135 | — |
| 26 | 2 | 81 | 44 | 640 | 320 | 40 | 200 | 120 | — |
| 27 | 2 | 125 | 44 | 992 | 320 | 40 | 200 | 120 | — |
| 28 | 2 | 169 | 44 | 1344 | 320 | 40 | 200 | 120 | — |
| 29 | 2 | 213 | 40 | 1696 | 288 | 36 | 180 | 108 | — |
| 30 | 2 | 253 | 44 | 2016 | 320 | 40 | 147 | 173 | EOF: ch 1 @ 2225 |
| 31 | 2 | 297 | 44 | 2368 | 320 | 40 | 120 | 200 | — |
| 32 | 2 | 341 | 17 | 2720 | 104 | 13 | 39 | 65 | — |
| 33 | 2 | 358 | 31 | 2856 | 216 | 27 | 79 | 137 | EOF: ch 4 @ 3052 |
| 34 | 3 | 1 | 40 | 0 | 288 | 36 | 180 | 108 | — |
| 35 | 3 | 41 | 33 | 320 | 232 | 29 | 145 | 87 | — |
| 36 | 3 | 74 | 53 | 584 | 392 | 49 | 245 | 147 | — |
| 37 | 3 | 127 | 51 | 1008 | 376 | 47 | 235 | 141 | — |
| 38 | 3 | 178 | 46 | 1416 | 336 | 42 | 210 | 126 | — |
| 39 | 3 | 224 | 33 | 1784 | 232 | 29 | 142 | 90 | EOF: ch 0 @ 1984 |
| 40 | 3 | 257 | 48 | 2048 | 352 | 44 | 155 | 197 | EOF: ch 1 @ 2225 |
| 41 | 3 | 305 | 28 | 2432 | 192 | 24 | 72 | 120 | — |
| 42 | 3 | 333 | 29 | 2656 | 200 | 25 | 75 | 125 | — |
| 43 | 3 | 362 | 29 | 2888 | 200 | 25 | 71 | 129 | EOF: ch 4 @ 3052 |
| 44 | 4 | 1 | 29 | 0 | 200 | 25 | 125 | 75 | — |
| 45 | 4 | 30 | 44 | 232 | 320 | 40 | 200 | 120 | — |
| 46 | 4 | 74 | 21 | 584 | 136 | 17 | 85 | 51 | — |
| 47 | 4 | 95 | 44 | 752 | 320 | 40 | 200 | 120 | — |
| 48 | 4 | 139 | 27 | 1104 | 184 | 23 | 115 | 69 | — |
| 49 | 4 | 166 | 34 | 1320 | 240 | 30 | 150 | 90 | — |
| 50 | 4 | 200 | 34 | 1592 | 240 | 30 | 150 | 90 | — |
| 51 | 4 | 234 | 10 | 1864 | 48 | 6 | 30 | 18 | — |
| 52 | 4 | 244 | 25 | 1944 | 168 | 21 | 90 | 78 | EOF: ch 0 @ 1984 |
| 53 | 4 | 269 | 23 | 2144 | 152 | 19 | 68 | 84 | EOF: ch 1 @ 2225 |
| 54 | 4 | 292 | 30 | 2328 | 208 | 26 | 78 | 130 | — |
| 55 | 4 | 335 | 11 | 2672 | 56 | 7 | 21 | 35 | — |
| 56 | 4 | 346 | 37 | 2760 | 264 | 33 | 99 | 165 | — |

## Confirmed direct selector call sites

These are direct MIPS `JAL 0x800212D0` instructions in the fixed-base resource overlays. Runtime address is computed from destination base `0x8006BDB8` plus payload offset.

| Resource | Payload offset | Runtime VA | Selector argument | Flags ($a1) |
|---:|---:|---:|---|---:|
| 1 | +0x03EAC | 0x8006FC64 | signed byte from current event record, `lb -1($s2)` | 1 |
| 1 | +0x18248 | 0x80084000 | 36 | 1 |
| 1 | +0x18304 | 0x800840BC | event/state table byte from `0x8007DBDC + 4*index` | 1 |
| 1 | +0x19BDC | 0x80085994 | 56 | 1 |
| 1 | +0x19D28 | 0x80085AE0 | 52 | 1 |
| 3 | +0x09BE4 | 0x8007599C | signed halfword from stack `+0x94` | 0 |
| 3 | +0x0F1AC | 0x8007AF64 | signed byte from current event record, `lb -1($s2)` | 1 |

### Detailed sector verification for fixed selectors 36, 52, and 56

All three direct fixed-ID calls are in resource 1 and pass flags `1`. Their values are:

| Selector | Filter channel | Sidecar sectors | Span | Sidecar byte range (end exclusive) | Audio sectors on selected channel | All audio sectors in range | Other/zero sectors |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 36 | 3 | [584, 976) | 392 | [1,373,612, 2,295,596) | 49 | 245 | 147 |
| 52 | 4 | [1944, 2112) | 168 | [4,572,332, 4,967,468) | 21 | 90 | 78 |
| 56 | 4 | [2760, 3024) | 264 | [6,491,564, 7,112,492) | 33 | 99 | 165 |

- Selector 36: audio exists on channels 0–4, 49 sectors per channel; selected channel 3 occupies sidecar sectors 587, 595, …, 971 (one selected audio sector every 8 sectors).
- Selector 52: 89 regular `0x64/0x01` audio sectors and one `0xE4/0x01` EOF sector occur in the range. The EOF sector is at sidecar sector 1984, file 1/channel 0. Selected channel 4 has 21 regular audio sectors (1948, 1956, …, 2108); the EOF belongs to the interleaved channel 0, not selected channel 4.
- Selector 56: 99 regular audio sectors occur on channels 2, 3, and 4 (33 each); selected channel 4 occupies sectors 2764, 2772, …, 3020.
- For all three IDs, flag bit 0 makes the first pass use the selector's seek path. The overlay waits until `0x80063AE0==2`, then calls `0x800144E8`, which clears flag bit 0 and rearms the callback at phase 7 (the `CdlReadS` path). This is a preparatory seek/rearm stage, not the loop flag (loop control is bit 1).
- No logical song/track names are assigned here: selector index and XA substream are confirmed, but audio-content naming is a separate mapping task.

## Aggregate check

- 53 selector rows have positive spans; four rows (6, 9, 10, 13) calculate to -24 sectors and are invalid/sentinel entries unless another caller-specific interpretation is proven.
- The 53 positive ranges lie within extent 0 (3,120 sectors); the largest half-open end is sector 3,088. The 57 rows select a total of 1,459 audio sectors across their configured channels: channel 0 = 205, channel 1 = 239, channel 2 = 348, channel 3 = 350, channel 4 = 317.
- The selected audio count is a count of physical XA sectors, not duration or decoded sample count. Do not equate these counts to milliseconds without accounting for the XA coding/block structure and playback rate.


## Runtime caller-source trace checkpoint — 2026-12-09

### Confirmed: two selector calls consume operand byte 27 of a 32-byte runtime command record

- Resource 1 call at runtime VA 0x8006FC64 and resource 3 call at 0x8007AF64 are reached through separate 36-entry opcode dispatch tables. In each table, entry 3 (one-based) points to the local handler immediately before the selector call: resource 1 table at 0x8006BE7C maps opcode value 3 to 0x8006FC48; resource 3 table at 0x8006DBDC maps opcode value 3 to 0x8007AF60.
- Both interpreters read the opcode from byte 26 of a 32-byte record. The selected handler then executes a signed byte load from record offset 27 and passes that value as selector index to 0x800212D0. Both calls pass flags 1. The record index is multiplied by 32 before the byte-26 dispatch; the actual runtime record contents and their higher-level event labels remain unresolved.
- This confirms a common operand format for the two call sites; it does not identify a song, scene, or script label. Keep the operand values as runtime data until the corresponding record array is recovered.

### Confirmed: resource-1 state lookup resolves to nine concrete selector IDs

- Runtime VA 0x800840BC loads the selector as: index = little-endian halfword at global-object offset 0x13B4; selector = unsigned byte at 0x80097BAC + index; flags = 1. The global-object pointer is loaded from 0x80066628. This call is reached after a 72-count timer path in the containing routine at 0x80083CC4; the exact semantic name of the field and the allowed index range are not established.
- The first nine bytes at 0x80097BAC are: 23, 23, 23, 29, 50, 54, 31, 49, 52. Joined to the verified selector manifest, they resolve as follows. Repeated entries are intentional observed bytes, not deduplicated.

| Lookup index | Selector ID | Channel | Sidecar sectors | Selected-channel audio sectors |
|---:|---:|---:|---:|---:|
| 0 | 23 | 1 | [1984, 2200) | 27 |
| 1 | 23 | 1 | [1984, 2200) | 27 |
| 2 | 23 | 1 | [1984, 2200) | 27 |
| 3 | 29 | 2 | [1696, 1984) | 36 |
| 4 | 50 | 4 | [1592, 1832) | 30 |
| 5 | 54 | 4 | [2328, 2536) | 26 |
| 6 | 31 | 2 | [2368, 2688) | 40 |
| 7 | 49 | 4 | [1320, 1560) | 30 |
| 8 | 52 | 4 | [1944, 2112) | 21 |

- The global-object field at offset 0x13B4 is written in the scanned boot EXE at 0x8001A9E8, 0x8001AACC and 0x8001B8E0 from helper return values; resource 1 also writes constant 4 at 0x80094D64 and 0x80094F98. The helper-return domain and complete ownership semantics are still open. No bounds check occurs at the 0x800840BC lookup itself.

### Confirmed: resource-3 stack-derived selector is actually selector 0 on this path

- The 0x8007599C call is inside the 312-byte stack frame established at 0x8007557C. The seven-entry dispatch table at 0x8006CF20 maps slot 2 to handler 0x80075980, which contains the stop/wait sequence followed by the selector call with flags 0.
- The stack halfword read at 0x80075998 is [sp+0x94]. That field is explicitly zeroed at 0x8007569C. A scan of the same function frame from its prologue through the call found no other store to [sp+0x94]. Therefore the selector argument at this call site is 0, not an unresolved dynamic selector.
- Selector 0 is channel 0, sidecar sectors [0,72), with 9 selected-channel audio sectors; the call passes flags 0.

### Open

- Recover the runtime 32-byte command-record arrays feeding resource-1/resource-3 opcode-3 handlers and map each operand byte to its record owner/event. Do not assign logical names from selector values alone.
- Establish the allowed value range and semantic meaning of global-object field 0x13B4, then trace the helper return values from 0x8007DC90 and 0x8007EAE0 to their producers.


## Runtime command-record buffer trace — 2026-12-09

### Confirmed: resource-1 interpreter resolves records through an object-owned pointer table

- Interpreter entry: resource-1 runtime VA `0x8006F53C`. Its argument `a0` is the stream slot (callers pass 0 or 1). The global block pointer is `*(0x80098398)`; per-slot object base is `global_block + 0x288 + slot*0x23E0`.
- At the object, the handler reads the 32-bit pointer at `object+0x11B0` and the signed halfword selector at `object+0x148A`. It loads a 32-bit element from `table + 4*lh(object+0x148A)`, multiplies that element by 4, and adds it to `table`. The resulting command block begins at that computed address plus `0x40`.
- Current record index is `lh(object+0x1486)`; each record is 32 bytes. Therefore:
  `record = table + 4*table[lh(object+0x148A)] + 0x40 + 32*lh(object+0x1486)`.
  Byte 26 is the one-based opcode (validated against the 36-entry dispatch table); signed byte 27 is passed to `0x800212D0` by opcode-3 handler at `0x8006FC64`. The separate pointer-normalization call `0x80071FD4(object, object+8)` occurs after the table base is saved and before the record scan.
- Setup function `0x8006C9E8` allocates a zeroed `0x8814`-byte block through `0x80015FCC`, stores its pointer in global `0x80098398`, and clears it with `0x800300F0`. The command interpreter's per-slot objects are addressed inside this block. The pointer stored at each object's `+0x11B0` is read by the interpreter; a direct store to that field has not yet been located.
- Resource-1 update caller at `0x80071248` calls the interpreter unconditionally for slot 0, then slot 1 (`0x80071250`). It can call slot 0 again when bit 0 of object field `+0x1706` is set (`0x8007126C`), and slot 1 again when bit 0 of `+0x3AE6` is set (`0x80071288`). This confirms two separately advanced command streams; it does not identify their event or media names.

### Confirmed: resource-3 interpreter resolves records from two partitioned command areas in a zeroed heap block

- Interpreter entry: resource-3 runtime VA `0x8007A8F4`. Its `a0` argument is slot 0 or 1; the global heap pointer is `*(0x80086148)`.
- The per-slot object base is `heap + 0x40D48 + slot*0x5C00`. The command-area base is `heap+0x26C` for slot 0, or `heap+0x1126C` for slot 1, plus `0x440*lh(object+0x1482)`.
- Current record index is `lh(object+0x147E)`; record stride is 32 bytes. Thus:
  `record = heap + (slot==0 ? 0x26C : 0x1126C) + 0x440*lh(object+0x1482) + 0x40 + 32*lh(object+0x147E)`.
  Byte 26 is the one-based opcode; signed byte 27 is the operand read by opcode-3 handler `0x8007AF60` before `JAL 0x800212D0` at `0x8007AF64`. That call passes flags 1.
- Resource-3 setup at `0x8007FC38` allocates `0x5CEF8` bytes via `0x80015FCC`, stores the pointer in global `0x80086148`, then zero-fills the full region with `0x800300F0`. The interpreter's command areas are addressed inside this allocation.
- Resource-3 update caller at `0x8007FFEC` invokes slot 0 then slot 1 unconditionally. It invokes slot 0 again when bit 0 at caller-object offset `0x21BE` is set (`0x80080010)), and slot 1 again when bit 0 at offset `0x7DBE` is set (`0x8008002C`). These are two distinct streams in the same interpreter routine.

### Open: command-record content producers

- The address formulas identify where the runtime records are read, but the record bytes themselves are not yet mapped to a static resource range or a specific file-read/copy routine.
- For resource 1, locate the writer/populator of `object+0x11B0` and trace the descriptors/blocks it points to. The zero-filled 0x8814-byte state allocation is not itself proof that the eventual command data comes from a particular resource ID.
- For resource 3, trace the producers that populate command areas at heap offsets `0x26C` and `0x1126C`; do not equate nearby loaded resources with these areas until an actual copy/parse path is demonstrated.

## Container directory count correction — 2026-12-09

- The `EPICA.BIN` directory begins at file offset `0x0000`; each entry is an 8-byte little-endian `(offset,size)` pair. The first resource payload begins at `0x1800`, so the directory contains `0x1800/8 = 768` slots (IDs 0–767).
- Direct parsing confirms 702 payload entries with nonzero sizes (IDs 0–701). Entry 702 is a separate EOF marker with offset equal to the container size (0x2BFC000) and size zero. The remaining 65 slots (IDs 703–767) are all zero. Every nonempty payload is 0x800-aligned and lies within the container file.
- Resource ID 4 is a separate payload at offset `0x82800`, size `0x920`; `0x920/8 = 292` records. The phrase “292 records” belongs to the internal extent table stored in resource ID 4; it is not the total number of `EPICA.BIN` directory entries. Earlier status wording that called this a 292-entry resource index is corrected by this note.


## Full container instruction-xref sweep — 2026-12-09

### Confirmed

- Re-parsed the directory from file offset `0x0000`: 768 entries of 8 bytes each, with 702 nonempty payload IDs (0–701), one EOF marker at ID 702 (offset `0x2BFC000`, size zero), and 65 all-zero slots (703–767). Every nonempty payload start is 0x800-aligned, so scanning each payload at 4-byte offsets covers aligned MIPS instruction locations.
- Re-scanned every aligned 32-bit word in all 702 nonempty payloads, not merely the first 292 directory slots. The exact instruction word for `JAL 0x800212D0` (`0x0C0084B4`) occurs exactly seven times: resource 1 offsets `+0x03EAC`, `+0x18248`, `+0x18304`, `+0x19BDC`, `+0x19D28`; resource 3 offsets `+0x09BE4`, `+0x0F1AC`.
- The same complete sweep finds exactly eight `JAL 0x8001433C` words and eleven `JAL 0x80014550` words, all in resources 0–3 at the caller offsets already listed in the handoff/status.
- The sweep finds no direct `J 0x800212D0` word (`0x080084B4`) and no aligned literal pointer word `0x800212D0` in the populated payloads.

### Scope boundary

- This confirms that the seven direct selector `JAL` sites and the 8/11 direct alternate-setup/stop `JAL` inventories are exhaustive across the 702 nonempty resource payloads at aligned instruction-word locations.
- It does not rule out an indirect `jalr` path whose function address is assembled or loaded dynamically, nor does it replace a complete indirect call-graph analysis. Treat the direct-call census as exhaustive; keep indirect dispatch as a separate question.
- This resolves the earlier count ambiguity: the 292 count is the number of 8-byte records inside resource ID 4, while the top-level `EPICA.BIN` directory has 768 slots.


## Resource-3 command-stream population path — 2026-12-09

### Confirmed: command-pool selector and destination pointer

- Resource-3 routine `0x8007C23C` loads the heap pointer from global `0x80086148` into `$s3`.
- It writes the selected command-pool base into pointer slot `heap+0x2226C`: default is `heap+0x26C`; when halfword `heap+0x1D6 == 1`, it instead writes `heap+0x1126C`. This exactly matches the two command-area bases used by interpreter `0x8007A8F4`.
- The long routine entered at `0x8007C23C` remains active through the data-load/copy code at `0x8007E494–0x8007E6A8`; no `jr ra` exit occurs in the interval. The interpreter and loader therefore use the same heap base and selected-pool pointer, rather than similarly named unrelated allocations.

### Confirmed: path-based staging read and 64-block copy

- The path selector is signed halfword `heap+0x222C4`. Resource-3 runtime VA `0x800858AC` contains 36 consecutive pointers into the resource-3 image; each points to a NUL-terminated string. String contents are intentionally not duplicated in this generic research note. The next word is not a pointer into the image, so the validated pointer table has 36 entries.
- The selected pointer is loaded from `0x800858AC + 4*index`. The staging destination is:
  `staging = heap + 0x222D8 + index*0x6000`.
- At `0x8007E608`, the code calls `0x80015D40(path_pointer, staging, 0, 0x6000)`. The wrapper at `0x80015D40` forwards path, destination, flags, and the 0x6000 size to internal helper `0x800519B8`, then obtains operation status through `0x80052028`. Nonzero status takes the error branch; success is followed by `0x80015BC4`. This proves a path-based data-acquisition operation and its destination/size, without assigning a public filename or an unsupported media-layer label.
- The source block-offset directory begins at `staging+0x180). The loader loops over exactly 64 32-bit entries. For each entry, it computes `source_block = (staging+0x180) + 4*offset[i]`, reads the signed halfword count at the block start, and copies `0x40 + 0x20*count` bytes to the selected command pool.
- Before copying, `0x800300F0(pool, 0x11000, 0)` zero-fills the full pool. The loop advances destination by `0x440` for each of the 64 blocks. `0x80030120` is confirmed byte-copy (`memcpy`) with destination `$a0`, source `$a1`, length `$a2`.
- Consequently the pool geometry is exact: `64 * 0x440 = 0x11000`. Each copied block has a `0x40`-byte header followed by `count` command records of 32 bytes. The arithmetic capacity of each slot is 32 command records; no explicit count-versus-slot-size guard is visible in the copy loop.

### Confirmed / inferred boundary

- Confirmed: the resource-3 command records interpreted by `0x8007A8F4` are populated from the 64-block staging data through this path; the selected pool pointer is exactly one of the two command areas already mapped by the interpreter.
- Inferred only: the 36 path pointers identify alternative command-data sources. The semantic names of those paths, which source is chosen in a particular run, and the logical event labels of individual byte-27 XA operands remain open.
- Still open: exact producer of resource-1 object field `+0x11B0`; actual command-block contents for the selected path index; and any indirect selector path beyond the exhaustive direct-JAL census.


## Resource-1 command-table pointer investigation — 2026-12-09

### Confirmed: initialization context and adjacent fields

- Resource-1 setup entry at payload offset `0x0C30` (runtime VA `0x8006C9E8`) receives an input descriptor in `a0`, saves it in `s3), allocates a zeroed `0x8814)-byte global block through `0x80015FCC`, stores the block pointer at global `0x80098398`, and zero-fills it with `0x800300F0`.
- The setup calls helper `0x8006D010` with the input descriptor pointer in the delay slot of the call. `0x8006D010` obtains that descriptor from global-block offset 0 and reads its two pointer fields at descriptor offsets 0 and 4, plus signed/unsigned halfwords at offsets `0x36`, `0x38`, `0x32), `0x34), `0x3A), `0x3C), `0x3E), `0x40), and a pointer at `0x44`. It constructs slot-0 and slot-1 object state at global-block offsets `0x288` and `0x2668`. The specific semantic labels of the descriptor fields are not established.
- Resource-1 runtime routine `0x800728D0` (payload offset `0x6D18`) stores two adjacent pointers in its `a0)-based object: `object+0x11A8 = a1 + 4*word[a1+0]` and `object+0x11AC = a1 + 4*word[a1+4]`. It then consumes those two derived pointers in its processing loops. It does **not** store to `object+0x11B0`. No direct JAL caller of this routine was identified in the resource-1 disassembly; its call/dispatch relationship to the main initialization path remains open.
- Resource-1 helper `0x8006D010` calls `0x8006D8D4` for the two object bases after constructing other pointer state. `0x8006D8D4` reads `object+0x11A8` and `object+0x11AC`; it does not initialize `object+0x11B0`.

### Confirmed: all direct reads and direct immediate-store census

- The resource-1 payload has exactly three direct load instructions using immediate offset `0x11B0`:
  - payload offset `0x2850), runtime VA `0x8006E608`: reads the pointer while selecting a block via `object+0x148A`, then extracts header/record metadata at block offsets beginning `0x1D).
  - payload offset `0x35CC), runtime VA `0x8006F384`: reads the pointer while selecting a block via a caller-supplied index.
  - payload offset `0x37E4), runtime VA `0x8006F59C`: reads the pointer in the interpreter that advances the 32-byte command records.
- Across the boot PS-X executable and all 703 populated `EPICA.BIN` payloads, a full aligned-instruction scan for direct memory-store instructions (`SW/SWL/SWR/SH/SB)) with immediate `0x11B0) found no hit.
- The same scan found resource-1 direct stores only to the adjacent offsets `+0x11A8` at payload offset `0x6D58` (runtime `0x80072B10`) and `+0x11AC` at payload offset `0x6D7C` (runtime `0x80072B34`). These belong to the routine at `0x800728D0` described above. No `+0x11B0) store is present alongside them.
- Therefore the direct-instruction evidence does not establish who populates the pointer consumed by the interpreter. A whole-structure copy, a generic copy/helper, a computed pointer alias, or a store through an indirect destination remains possible; none has yet been proven.

### Inferred

- `object+0x11B0) is a command-table base pointer: all three reads use it as the base of a 32-bit offset table whose selected entry points to a 0x40-byte block header and then 32-byte command records. This role is supported by the read-side arithmetic and interpreter, but the write-side source remains unknown.
- The adjacent `+0x11A8)/`+0x11AC) fields are a distinct pair of indexed data pointers used by the initializer at `0x800728D0); their proximity does not prove that the command-table pointer shares their producer.

### Open

- Identify the writer or whole-object source that provides `object+0x11B0). Start from the descriptor passed to `0x8006C9E8`, global slot-object construction, and any generic memory-copy calls; do not infer this field from the adjacent `+0x11A8)/`+0x11AC) pair.
- Establish how resource-1 routines at `0x8006E608), `0x8006F384), and `0x8006F59C` are reached, and which runtime object instance owns the pointer.


## Resource-1 command-table pointer writer resolved — 2026-12-09

### Confirmed: apparent missing +0x11B0 store is a global-block-relative alias

- Resource-1 global block pointer is `G = *(0x80098398)`. The two slot-object bases are `O0 = G+0x288` and `O1 = G+0x2668`.
- Therefore `O0+0x11B0 = G+0x1438` and `O1+0x11B0 = G+0x3818`. These are the exact addresses written by helper `0x8006D010); the earlier scan for an immediate store offset `0x11B0) missed the aliases because the instructions are based on `G`, not on `O0/O1`.
- In `0x8006D010), the input descriptor pointer is read from `G+0`. It reads the first table pointer from `descriptor+0`; for this table base `T0), it writes:
  - `G+0x1430 = T0 + 4*word[T0+0]`;
  - `G+0x1434 = T0 + 4*word[T0+4]`;
  - `G+0x1438 = T0 + 4*word[T0+8]` (the command-table pointer at `O0+0x11B0`).
- It then reads the second table pointer from `descriptor+4`; for base `T1), it writes:
  - `G+0x3810 = T1 + 4*word[T1+0]`;
  - `G+0x3814 = T1 + 4*word[T1+4]`;
  - `G+0x3818 = T1 + 4*word[T1+8]` (the command-table pointer at `O1+0x11B0`).
- Exact write instructions are resource-1 payload offset `0x12BC` / runtime VA `0x8006D074` for `G+0x1438), and payload offset `0x1310` / runtime VA `0x8006D0C8` for `G+0x3818`. The latter is the delay-slot instruction following `JAL 0x8006DAAC`.
- This resolves the actual writer of both `object+0x11B0) fields: the descriptor's third offset entry for each slot's source table, normalized to an absolute pointer by `0x8006D010).

### Confirmed: where the second descriptor table pointer is supplied

- Resource-1 setup `0x8006C9E8) calls `0x8006CCF8) before calling `0x8006D010). The first routine receives the descriptor pointer unchanged and allocates a `0x30000)-byte block, then a `0x1D000)-byte block.
- The first allocation result is stored at global `0x80098394). The second allocation result is stored into `descriptor+4` at resource-1 payload offset `0x0FB8` (runtime VA `0x8006CDD0`). Thus `descriptor+4` is not left null when `0x8006D010) dereferences it; it points to the second allocated table region.
- The first descriptor table pointer at `descriptor+0` is supplied by the caller of the main-executable routine at runtime VA `0x80017098). That routine stores its incoming `$a1` at `[sp+0x10]`, initially clears `[sp+0x14]`, then passes `sp+0x10` to resource-1 entry wrapper `0x8006C7C0) at `0x8001745C). The called setup helper `0x8006CCF8) fills descriptor+4 before pointer normalization. The upstream producer/value domain for the incoming `$a1` remains to be traced.

### Inferred

- `descriptor+0` and `descriptor+4` are the per-slot source-table roots for the two command streams. The third 32-bit entry in each root is the source of the interpreter's command-table base pointer; the first two derived pointers are separate per-slot data tables.
- The descriptor+4 pointer is allocated internally by `0x8006CCF8`, whereas descriptor+0 is provided by the caller through incoming `$a1`. The exact content-production path for both table regions is not yet fully described.

### Open

- Trace the producer of incoming `$a1` at the sole direct caller of `0x80017098` (boot EXE VA `0x8001B5DC`); resolve the data/table addressed by descriptor+0.
- Inspect how `0x8006CCF8` fills or initializes its `0x1D000)-byte descriptor+4 allocation; resolve the second command stream's data contents.
- Read concrete command blocks from both resulting table pointers and map byte-27 values to XA selector rows; do not assign event labels without source evidence.


## Resource-1 descriptor roots and second command-area population — 2026-12-09

### Corrected: the caller's incoming $a1 is not descriptor+0

- The direct caller at boot-EXE VA `0x8001B5DC` does call `0x80017098`, but its incoming `$a1` is not the source of the first descriptor root.
- Inside `0x80017098`, `$s1` is loaded from `*(0x80066628)`. Instructions `0x80017198–0x800171CC` construct `$a1 = $s1 + 0x53FB4`; `0x800171F4` stores this pointer in the local setup descriptor at `[sp+0x10]`. Descriptor+4 is initialized to zero at `0x800171F8`; descriptor+8 receives `*(state+0x138C)` at `0x800171FC`.
- The wrapper call is `0x8001745C → 0x8006C7C0`, with `a0=sp+0x10` in the delay slot. Therefore the source address of descriptor+0 is confirmed as `*(0x80066628)+0x53FB4`; the incoming register value at `0x8001B5DC` should not be chased. The writer/populator of the bytes at that state-relative address remains open.

### Confirmed: second descriptor allocation is populated by the generic indexed CD/decompression path

- Resource-1 setup `0x8006CCF8` allocates the second `0x1D000)-byte destination and stores its pointer at descriptor+4 (`0x8006CD70`). It also prepares a type-2 registration record whose resource index is the descriptor halfword at `+0x2E`, plus one.
- `0x80015148` registers the pointer/index/type record in the global descriptor list rooted at `0x80066458`; the registered-entry count is at `0x800664D8`. The type-2 entry is later dispatched by `0x80014F18` to `0x800148FC(index,destination)`.
- `0x800148FC` first calls `0x80015388(destination)`, which initializes the decoder and sets global output pointer `0x80066450) to the supplied destination. It then reads the 8-byte entry at `0x80063AF8 + 8*index`: dword[0] is converted to a sector-relative offset by `>> 11` and added to base LBA `*(0x80065AF8)`; dword[1] is the compressed byte length.
- The CD input is transferred in sector-sized chunks through `0x8003E2B8` / low-level routine `0x8003F950` into a temporary input buffer. The decompressor `0x800153C8` expands those bytes into the destination set by `0x80015388`. Its literal-output path writes each byte with `sb $a2,0($t2)` at `0x800154B4` and advances the destination pointer. Thus the `0x1D000) allocation is an actual decompressed resource buffer, not an uninitialized scratch region.

### Confirmed: the 8-byte index table is runtime-loaded

- Boot-EXE routine `0x8001464C` prepares CD mode/position, obtains and stores the base position in `0x80065AF8` (`0x80014698–0x800146A4`), then configures the next read position (`0x800146A8–0x800146B8`).
- At `0x800146C0–0x800146D0`, it calls `0x80040C90` with destination `0x80063AF8` and byte count `0x80`. This is the runtime fill of the 128-byte table. Since each lookup consumes an 8-byte pair, the table has capacity for 16 entries.
- In `0x80040C90`, the first argument (4) is saved as the CD wrapper's operation/callback selector via `0x8003DEB4`; it is not shown to be the absolute disc LBA. The absolute position is prepared separately by the preceding CD command sequence. Do not label argument 4 as a sector number.
- The 128-byte read is polled through `0x80040A0C`. The table's physical source position is not yet assigned to a named file/track; keep that separate from the proven runtime destination and layout.

### Open

- Find the writer/source that populates the first descriptor root at `*(0x80066628)+0x53FB4`; do not trace the ignored incoming `$a1` at `0x8001B5DC`.
- Decode the runtime 128-byte table at `0x80063AF8` and tie its 16 potential entries to actual disc locations without assuming that callback selector 4 is an LBA.
- Recover concrete command-block bytes from both per-stream roots and map byte-27 operands to XA selectors; event labels remain unassigned until the records prove them.


## Correction and resolved first-root population — 2026-12-09

This section supersedes two incorrect inferences in the preceding checkpoint: (1) the incoming `$a1` at `0x8001B5DC` is not the first-root source; (2) `a2=0x80` at the `0x800146CC → 0x80040C90` call is **not evidence of a 128-byte transfer**, and therefore does not establish a 16-entry limit for `0x80063AF8`.

### Actual producer of `state+0x53FB4`

- EXE routine `0x80017C64` is called from `0x80019BE4`; the caller passes the current state slot from `lhu a0,372(s0)`. The callee stores that slot in `$s1`.
- At `0x80017C84–0x80017CA8`, if `state+0x138C` has not been allocated, it allocates `0x8400) bytes and stores the result there.
- At `0x80017CAC–0x80017D14`, it builds two contiguous 8-byte descriptors on its stack:
  1. `{ destination = *(state+0x138C), resource_index = n, type = 2 }`
  2. `{ destination = state+0x53FB4, resource_index = n+1, type = 2 }`
- The current object's code byte is loaded from the object instance addressed by `state + slot*132 + 0x1B8`, through the pointer at that field plus `0x10`; the byte is read at `0x80017CE0`. It indexes the halfword mapping table at `0x80053868 + 2*code`; `0x80017CF0` loads `n), and `0x80017D0C` makes the second descriptor's index `n+1`.
- The two descriptor type halfwords are set to 2 at `0x80017CF8` and `0x80017D00`; a zero type at the next record terminates the descriptor array. `0x80017D10` calls `0x80015148` with the two-entry array and registration flag zero.
- `0x80015148` copies the destination/index/type records into the global pending list rooted at `0x80066458`, incrementing its count at `0x800664D8). It enqueues; it does not synchronously populate either destination.
- The scheduler reaches the queue through `0x80019D34 → 0x80014A98 → 0x800150DC → 0x80014F18`. The type-2 branch in `0x80014F18` dispatches the selected record to `0x800148FC(index,destination)`.
- `0x800148FC` installs the destination via `0x80015388` (global output pointer `0x80066450`), resolves the 8-byte resource record at `0x80063AF8 + 8*index`, obtains CD data through `0x8003E2B8/0x8003F950`, and expands it through `0x800153C8`. The decompressor writes output bytes through the pointer in `$t2`, including `sb $a2,0($t2)` at `0x800154B4). Therefore the second queued descriptor loads resource `n+1` into `state+0x53FB4`.
- This independently explains why `0x80017098` derives the same pointer and passes it to resource-1 setup: it is the destination buffer for the decoded resource, not a pointer supplied by the caller's incoming `$a1`. The later resource-1 routine at `0x80072AD0` parses/relocates the loaded structure; it is not its producer.

### Correction: the size/mode passed to `0x80040C90`

- At EXE `0x800146CC`, the call is `0x80040C90(4, 0x80063AF8, 0x80)`. The same `a2=0x80` pattern also occurs at `0x800405B8).
- Inside `0x80040C90`, `a2` is stored in the CD control structure at offset `+12` (`0x80040CA8`) and its bits `0x30` are tested to choose a configuration (`0x80040CB4–0x80040CF0`). The destination pointer is separately stored at `+4), and the operation selector is separately stored at `+0). Thus `0x80` is a mode/flags value, not a demonstrated transfer-byte count.
- Consequently, the earlier statement that `0x80063AF8` is exactly 128 bytes / 16 records is withdrawn. The table is indexed with 8-byte entries by `0x800148FC`; its true extent and the read length/source that populates it remain unconfirmed.
- The EXE halfword map at `0x80053868` includes early the 46 primary entries are exactly `0x0109, 0x010B, …, 0x0163`. The adjacent 46-entry secondary map starts at `0x800538C4` and has seven zero sentinels. The maps are indexed by two different bytes (Q[0] and Q[1]) and must not be merged.

### Current open items

1. Establish the exact source/read contract and full extent of the runtime resource-index table at `0x80063AF8`; do not interpret `a2=0x80` as a byte count.
2. Bound the reachable byte domains for both `0x80053868` and `0x800538C4`, then map their resource IDs to actual records.
3. For each loaded resource, recover the actual command blocks and join opcode-3 byte-27 operands to XA selector IDs/channels/ranges. Do not assign event labels without record evidence.


## Boot executable EPICA.BIN directory preload — exact sector count confirmed — 2026-12-09

### Confirmed: complete directory read and geometry

- Boot routine `0x8001464C` searches for path `\\EPICA.BIN;1` through wrapper `0x8003FC80`. It converts the returned three-byte MSF position with `0x8003E440` and stores the file's base LBA at `0x80065AF8`.
- It sets the CD read position with command 2, then calls `0x80040C90(4, 0x80063AF8, 0x80)` at `0x800146C0–0x800146D0`, waits through `0x80040D90(0,0)`, and retries on failure.
- The first argument is a sector count, not a callback label: generic wrapper `0x8004057C(count, start_lba, destination)` saves the count, converts/sets the start LBA, then calls `0x80040C90(count,destination,0x80)` and `0x80040D90`. Other callers pass count 1. Thus the direct boot call requests exactly four sectors.
- For mode `0x80`, `0x80040C90` chooses transfer size 512 32-bit words. Its sector callback checks that value and copies 512 words per sector, advancing the destination by `0x800` bytes. Four sectors therefore fill `0x2000) bytes at `0x80063AF8`.
- The destination interval `[0x80063AF8,0x80065AF8)` is exactly `0x2000) bytes; `0x80065AF8` holds the separately computed EPICA.BIN base LBA.
- The logical `EPICA.BIN` directory is 768 eight-byte entries = `0x1800) bytes. The four-sector read covers the entire directory plus the next `0x800) bytes. Archive-byte parsing confirms IDs 0–702 populated and IDs 703–767 zero; the first resource payload begins at file offset `0x1800). This supersedes the earlier open question about the directory's read extent. The `0x80` argument is not a byte count.

### Correction: two adjacent 46-entry lookup maps, not one 92-entry map

- The EXE halfword map begins at `0x80053868) and occupies 92 entries / `0xB8) bytes, ending at `0x80053920). It is indexed by the unsigned code byte read in `0x80017CC0–0x80017CE0`; `0x80017CF0` loads the mapped resource ID `n`.
- Seven entries are zero sentinels (indices `0x3C, 0x43, 0x46, 0x51, 0x52, 0x56, 0x57`). The 85 nonzero entries map to populated directory records. Values fall in `0x00B0–0x00D6` and `0x0109–0x0163`; all observed nonzero `n` and `n+1` records exist in the 768-slot directory.
- `0x80017C64` registers two type-2 loads: resource `n` to `*(state+0x138C)`, and resource `n+1` to `state+0x53FB4`. Scheduler dispatch and decompression path for the second descriptor are recorded above.

### Open

- The table has 92 static halfwords, but `0x80017C64` contains no local bounds check for the object's code byte. The legal runtime code-byte domain still needs to be established from object construction/data, rather than assuming every byte value 0–91 occurs.
- Extract actual selected resource-pair command blocks and map their opcode-3 byte-27 operands to XA selectors; event labels remain unassigned until the records prove them.


## Static object-list code-byte cross-reference — 2026-12-09

### Confirmed: actual producer of the main object's code byte

- Boot routine `0x80017D3C` selects a 28-byte descriptor row from fixed-data base `0x80057DAC`, using the index loaded from the first word of the current pointer at global-state offset `+0x1380`. The row's object count is the halfword at `row+0x0C`; its main object-descriptor array pointer is the dword at `row+0x10`.
- For each main descriptor, the array stride is 12 bytes (confirmed by the loop's `addiu a0,a0,12` at `0x800184C4` and corresponding 12-byte stepping in the earlier descriptor-collection loop). The first dword of each 12-byte descriptor is a pointer `P`.
- At `0x80018418`, the loader writes `P` to the current 132-byte global object slot's field `+0x1B8`; destination slots advance by `0x84` bytes in the loop. This is the writer used by the later slot-based lookup.
- Selector lookup `0x80017C64` loads `P=*(object+0x1B8)`, then `Q=*(P+0x10)`, then reads `code_byte=*(uint8_t*)Q` at `0x80017CD0–0x80017CE0`. That byte indexes the 46-halfword primary resource map at `0x80053868`.
- Independent enumeration of the 56 fixed-data descriptor rows beginning at `0x80057DAC) and each row's main 12-byte descriptors recovered 34 distinct code-byte values. All entries were readable pointers within the loaded EXE; none of these 34 primary code bytes is outside the 46-entry primary map. Their map values and counts across the enumerated main descriptor arrays are:

| Code byte | Resource pair (n / n+1) | Occurrences |
|---:|---:|---:|
| 0x01 | 0x010B / 0x010C | 8 |
| 0x04 | 0x0111 / 0x0112 | 5 |
| 0x05 | 0x0113 / 0x0114 | 31 |
| 0x06 | 0x0115 / 0x0116 | 48 |
| 0x07 | 0x0117 / 0x0118 | 8 |
| 0x08 | 0x0119 / 0x011A | 7 |
| 0x09 | 0x011B / 0x011C | 11 |
| 0x0A | 0x011D / 0x011E | 12 |
| 0x0B | 0x011F / 0x0120 | 22 |
| 0x0C | 0x0121 / 0x0122 | 8 |
| 0x0D | 0x0123 / 0x0124 | 51 |
| 0x0F | 0x0127 / 0x0128 | 105 |
| 0x10 | 0x0129 / 0x012A | 4 |
| 0x11 | 0x012B / 0x012C | 4 |
| 0x12 | 0x012D / 0x012E | 5 |
| 0x13 | 0x012F / 0x0130 | 15 |
| 0x14 | 0x0131 / 0x0132 | 6 |
| 0x16 | 0x0135 / 0x0136 | 37 |
| 0x17 | 0x0137 / 0x0138 | 4 |
| 0x19 | 0x013B / 0x013C | 3 |
| 0x1A | 0x013D / 0x013E | 3 |
| 0x1B | 0x013F / 0x0140 | 6 |
| 0x1C | 0x0141 / 0x0142 | 4 |
| 0x1D | 0x0143 / 0x0144 | 51 |
| 0x1E | 0x0145 / 0x0146 | 8 |
| 0x1F | 0x0147 / 0x0148 | 26 |
| 0x20 | 0x0149 / 0x014A | 14 |
| 0x21 | 0x014B / 0x014C | 27 |
| 0x22 | 0x014D / 0x014E | 1 |
| 0x25 | 0x0153 / 0x0154 | 3 |
| 0x26 | 0x0155 / 0x0156 | 16 |
| 0x2B | 0x015F / 0x0160 | 5 |
| 0x2C | 0x0161 / 0x0162 | 62 |
| 0x2D | 0x0163 / 0x0164 | 7 |

- Across these 56 descriptor rows, the enumerated main arrays contain 706 pointer records in total; the 34 distinct code bytes above account for all 706. The pair IDs resolve to nonzero/populated EPICA directory entries.

### Important boundary: this is not yet the complete runtime code-byte domain

- The same initializer has a second/additional-object path. It reads a separate pointer list from the current runtime descriptor (saved at stack `sp+0x11C)); optional objects receive their `object+0x1B8` pointer at `0x80018510`. Their extra attributes come from a separate table at `row+0x18`.
- Those optional pointers are not part of the 706-entry static main-array enumeration above. Their data source and complete code-byte set are still open. Therefore 34 values are confirmed for the main static arrays, not a proof that no other code-byte value can ever reach `0x80017C64`.
- The selector-map lookup itself still has no local bounds check. Do not promote the 34-value subset to a global validity guarantee until the optional-object source and runtime descriptor domain are established.

### Next

1. Trace the optional-object pointer list at `sp+0x11C` back to its producer and enumerate its possible `P → *(P+0x10) → code_byte` values.
2. Select one proven pair from the main arrays (for example code byte `0x0F` → resources `0x0127/0x0128`) and inspect its actual decompressed command blocks. Keep resource IDs separate from XA selector IDs.


## LZSS 1 KiB dictionary wrap semantics resolved — 2026-12-09

### Confirmed directly from the decoder instructions

- Decoder initialization at `0x80015388` zeroes 256 words beginning at `0x1F800000` (the 1 KiB dictionary), sets the output pointer at `0x80066450`, initializes the dictionary write cursor `0x80066444=958`, clears decoder state `0x80066440`, and clears the read cursor `0x80066448`.
- Back-reference source index is assembled at `0x800154E4–0x800154F4`: low byte plus `((second_byte & 0xC0) << 2)`; length is `(second_byte & 0x3F)+3` at `0x800154F8–0x800154FC`.
- Crucially, `0x80015500` executes `andi $t1,$t1,0x3FF` **inside the per-byte copy loop**, immediately before forming the dictionary source address at `0x80015504). The source cursor increments at `0x80015508`; each loop returns to `0x80015500`. Thus the read cursor wraps modulo 1024 on every copied byte, not merely once at the beginning of each back-reference.
- The write cursor also wraps per byte: `andi $t0,$t0,0x3FF` at `0x80015514` is inside the loop, then the current byte is copied to dictionary memory at `0x8001552C`. The literal path does the equivalent at `0x800154B0–0x800154C0`.
- Flag handling is LSB-first: `0x80015464` shifts the saved flag word right one; bit 0 is tested at `0x80015470`; 0 selects the literal path and 1 selects the two-byte back-reference path. When the marker bit `0x100` expires, the next flag byte is loaded and ORed with `0xFF00` at `0x80015488`.
- Decoder state and cursors persist across calls through globals `0x80066440–0x80066450`. The resource reader feeds consecutive compressed chunks without reinitializing the dictionary for each chunk. Treat the resource as one continuous LZSS stream.

### Independent output validation

A local decoder implementing the per-byte mask now matches already documented expanded sizes and recognizable structure:

| Resource ID | Compressed bytes | Expanded bytes | Independent check |
|---:|---:|---:|---|
| 6 | `0x33D2` | `0x6FF4` | header length field at +8 is exactly `0x6FF4` |
| 13 | `0x3A20` | `0xC3B1` | starts with `VABp` signature |
| 14 | `0x53360` | `0x304E1A` | decoded body structure |
| `0x127` | `0x6320` | `0x39C6E` | decoded image/descriptor block; content mapping still open |
| `0x128` | `0x1B630` | `0x6E86A` | companion decoded data block; content mapping still open |

- Resource 6's decoded header reports `0x6FF4` at offset +8, an exact length match.
- Resource 13's decoded payload begins with bytes `42 41 56 07` (`VABp` signature + version byte). This independently validates the literal/reference order and ring-buffer handling against a structured resource.
- The earlier concern that `0x80015500` did not mask the read cursor inside the loop was a missed instruction; the boundary anomaly is closed. Do not retain the old non-wrapping decoder variant.

### Open

- The meaning and event ownership of the code-byte-selected resource pairs remain open. The sample pair `0x127/0x128` is now decoded to exact output lengths, but must be structurally mapped before assigning it a semantic category or linking it to XA.


## Critical correction: queue type 2 is raw CD transfer, type 3 is LZSS — 2026-12-09

This section supersedes the earlier statements in this manifest that type-2 queue descriptors are dispatched to `0x800148FC` and decompressed. Those statements missed the MIPS delay-slot values in the comparisons at `0x80014F88` and `0x80014FA4`.

### Confirmed queue dispatcher with delay slots accounted for

- Queue records at `0x80066458` are 8 bytes: destination pointer at +0, index at +4, signed type at +6. `0x80014F18` dispatches them as follows:
  - type 1 → `0x8001479C` (raw indexed resource helper);
  - type 3 → `0x800148FC` (compressed indexed resource helper, LZSS);
  - type 2 → `0x80014FDC` (asynchronous raw CD-sector copy using callback `0x80014D18`);
  - type 4 → `0x80014E14` / generic range-reader setup path.
- The decisive MIPS delay-slot instructions are:
  - `0x80014F88: bne a0,v1,0x80014FA4`; delay slot `0x80014F8C: addiu v0,zero,3`. Thus the next compare checks type 3.
  - `0x80014FA4: bne a0,v0,0x80014FD4`; delay slot `0x80014FA8: addiu v0,zero,2`. Thus the next compare checks type 2.
  - `0x80014FD4: bne a0,v0,0x8001507C`; delay slot `0x80014FD8: addiu v0,zero,4`. Thus type 2 falls through to `0x80014FDC`, while type 4 branches to the type-4 path at `0x8001507C`.
- Type-2 setup at `0x80014FDC–0x80015078`:
  - callback pointer is `0x80014D18`;
  - queue index is sign-extended and saved at `0x8006642C);
  - destination is saved at `0x80066438` and `0x8006643C);
  - directory entry at `0x80063AF8 + 8*index` supplies dword[0] (shift right 11, add EPICA base LBA `*(0x80065AF8)`) and dword[1] (raw byte length at `0x800664E8`);
  - it registers callback `0x80014D18` and sets read state 6.
- Type-2 callback `0x80014D18` reads/validates current CD position, copies full sectors through `0x8003E2B8(destination,512)` (512 words = `0x800` bytes), advances destination by `0x800`, and subtracts `0x800` from the remaining byte count. The final partial sector uses `(remaining+3)>>2` words. It then issues command 9 and clears the remaining-byte count. There is no call to `0x80015388` or `0x800153C8` on this path.
- Type 3 at `0x800148FC` remains the compressed path: it initializes the 1 KiB LZSS dictionary with `0x80015388`, reads the indexed compressed payload, and feeds input through `0x800153C8`. The per-byte dictionary wrap findings above apply to type 3, not to the type-2 raw path.

### Corrected resource-pair interpretation

- Boot routine `0x80017C64` allocates destination capacity `0x8400` for `state+0x138C` when needed, then queues two type-2 records:
  1. `{destination=*(state+0x138C), index=n, type=2}`;
  2. `{destination=state+0x53FB4, index=n+1, type=2}`.
- The scheduler `0x80019D34 → 0x80014A98 → 0x800150DC → 0x80014F18` therefore raw-copies directory payloads `n` and `n+1` into their destinations. It does **not** LZSS-decompress either resource.
- Resource-1 setup `0x8006CCF8` also registers its `0x1D000)-byte second table buffer as type 2, using resource index `descriptor[0x2E]+1`. Its contents are raw CD bytes copied by the same type-2 path, not decompressed bytes.
- Resource-pair example for main-list code byte `0x0F`: map gives `n=0x127), companion `0x128`. EPICA directory records have raw payload lengths `0x6320` and `0x1B630`; these fit the corresponding `0x8400) and `0x1D000) destination capacities. The earlier LZSS-decoded output sizes `0x39C6E` / `0x6E86A` were generated by applying the wrong resource loader to these records and are **not** runtime output lengths or meaningful asset validation. Do not use them to identify these resources.
- The real consumer path is now demonstrated: resource-1 runtime VA `0x80079B84` calls parser `0x80072AD0` with `a1 = state+0x53FB4`. That parser reads the first two dwords of the raw block as word offsets, then writes the derived pointers to its object at `+0x11A8) and `+0x11AC` (`0x80072B00–0x80072B34`). The interpreter's `+0x11B0` pointer is separately formed by `0x8006D010` from the third table root entry; this is the already documented third-pointer path. This confirms the raw loaded pair is a structured object/table input, not an LZSS stream.

### Open after correction

1. Inspect the raw structures in a selected `n/n+1` pair (beginning with `0x127/0x128`) and map their internal offset/count tables to the object/parser fields without assigning filenames or gameplay labels.
2. Enumerate optional-object code bytes through the separate pointer list at stack `sp+0x11C`; the 34 observed static main-list codes are not the complete runtime domain.
3. Continue the independent XA selector-command record mapping and extent 1–6/Form-1 path.

The previous type-2 → LZSS claims and the prior calculated LZSS output sizes for `0x127/0x128` are withdrawn. The LZSS ring-wrap result remains confirmed for actual type-3 resources such as startup resource 6.


## Raw pair structure and optional-object descriptor producer — 2026-12-09

### Confirmed: optional-object pointer list is built by EXE code, not an unknown external table

- Direct caller at boot-EXE VA `0x80029050` passes a stack descriptor at `sp+0x10` to `0x80019B7C`. In its delay slot it stores the first descriptor dword from its saved `$s2` at `[sp+0x10]`; this is the row index consumed later by `0x80017D3C`.
- `0x80029050` initializes eleven following dwords to zero, then scans 12 records with 0x38-byte stride. For record `R_i = s0 + i*0x38`, it tests byte `R_i+0x56`. Only value 1 adds an optional-object pointer:
  `optional_ptr = R_i + 0x7C`.
  It writes that pointer sequentially at `descriptor+4+4*k`; the remaining zero word terminates the list.
- `0x80019B7C` saves this descriptor pointer as the setup argument and calls `0x80017530`. Setup stores it in global-state `+0x1380`; `0x80017650` then invokes `0x80017D3C`.
- In `0x80017D3C`, the first descriptor dword selects one of the static rows at `0x80057DAC`; the separate pointer list begins at descriptor+4 and is scanned until a null pointer. For each optional pointer the initializer writes it into the next object slot's `+0x1B8` field at `0x80018510`, and copies optional attributes from the selected static row's `+0x18` table.
- Therefore the previously open optional-list **producer and record layout** are now established: 12 candidate records, stride `0x38`, active marker at `+0x56`, pointer target at `+0x7C`, packed as a null-terminated pointer list. The code-byte values stored in the optional records themselves have not yet been enumerated; this does not close the overall map domain.

### Confirmed raw structure example: code byte 0x0F → resource 0x127 / 0x128

- EPICA directory records are raw byte extents for the type-2 path: ID `0x127` starts at file offset `0x756800`, length `0x6320`; ID `0x128` starts at `0x75D000`, length `0x1B630`.
- Resource `0x128` begins with dwords `[4, 0x1EDE, 0x593C, 0x6D8C, ...]`. When passed as `a1` to parser `0x80072AD0`, the first two dwords produce internal pointers at relative offsets `+0x10` and `+0x7B78`; these are stored to object fields `+0x11A8` and `+0x11AC` respectively (`0x80072B00–0x80072B34`).
- At relative offset `+0x7B78`, the first halfword is `0x014A` (330). Parser code `0x80072B3C–0x80072B54` uses that as a halfword-table index and reads `0x001E` (30) from `+0x7E0C), storing the result as object halfword `+0x58`. The next parser loop at `0x80072B6C–0x80072BB4` consequently handles 30 entries from the first internal table.
- The parser at `0x80072AD0) is reached from resource-1 runtime VA `0x80079B84`, with `a1=state+0x53FB4`; the latter is the raw companion resource `n+1`. Its third internal root pointer (object `+0x11B0`) remains independently normalized by `0x8006D010` as already documented. Do not equate any of these raw offsets with XA selector IDs.
- This is a structure-layout proof only. The semantic names of the 30 records, their referenced blocks, and the role of companion raw resource `0x127` remain open.

### Open

1. Read the actual code-byte values from optional pointers emitted by the `0x80029050` path and join them to the separate 46-entry primary and secondary maps; the source record can vary with the runtime object.
2. Follow the remaining fields in raw resource `0x128` through `0x80072AD0` / its helper calls, and determine which sub-blocks consume raw companion `0x127`.
3. Recover actual 32-byte command blocks for selected roots and map opcode-3 byte-27 values to XA selector IDs; event labels remain unassigned until the records prove them.


## Raw command blocks from resource-pair 0x127/0x128 joined to XA selectors — 2026-12-09

### Confirmed command-table root and 64-block layout

- For main-list code byte `0x0F`, the static map at `0x80053868` selects raw resource pair `0x127/0x128`. The second resource is loaded into `state+0x53FB4`; its third root word is `0x593C`.
- Resource-1 helper `0x8006D010` normalizes this third word as `T = raw_resource_0x128 + 4*0x593C`, and stores `T` at object slot `+0x11B0` (global aliases `G+0x1438` / `G+0x3818`).
- At raw-relative offset `T=0x164F0`, 64 consecutive little-endian dwords form the block-offset table. Each entry is a word offset. For table index `j`, the interpreter's block header is `H_j = T + 4*table[j]`; the 32-byte command records begin at `H_j+0x40`.
- All 64 offsets are increasing and the 64 blocks fit within the raw `0x1B630)-byte resource. The header's first halfword is the record count (range 0–21); summing all counts gives 514 records. Every record is exactly 32 bytes; byte 26 is the one-based opcode, and signed byte 27 is its operand. No record crosses the next block header or the resource end.
- This is the same address formula used by interpreter `0x8006F53C`: `record = T + 4*table[lh(object+0x148A)] + 0x40 + 32*lh(object+0x1486)`.

### Confirmed runtime selection of a block index

- Resource-1 helper `0x8006F338` receives the object/stream slot in `a0` and the selected table-block index in `a1`; it stores `a1` in the per-slot object field `+0x148A` at instruction `0x8006F438`.
- It also resolves the selected block metadata through the table pointer at object `+0x11B0` and initializes the corresponding per-block state. The interpreter later reads the same `+0x148A` field at `0x8006F598`.
- Thus the 64 raw blocks are selectable substreams; do not assume the runtime always executes all 64. Direct callsites to `0x8006F338` include fixed indices 3, 4 and 7 plus data-derived indices in the resource-1 command handlers. The selected index is runtime state, not the XA channel.

### Confirmed opcode-3 records and physical XA ranges

The full 64-block scan found exactly 10 records with byte-26 opcode `3`. Each signed byte-27 value matches a valid row in the 57-entry selector table at EXE `0x8005ABD0/0x8005AB94`:

| Table block | Record index | Raw offset in resource 0x128 | Selector ID | XA channel | Sidecar sectors | Selected-channel audio sectors |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 3 | `0x168B0` | 41 | 3 | [2432, 2624) | 24 |
| 20 | 1 | `0x179D0` | 14 | 1 | [0, 136) | 17 |
| 21 | 10 | `0x17C70` | 15 | 1 | [168, 384) | 27 |
| 50 | 0 | `0x1A1F0` | 44 | 4 | [0, 200) | 25 |
| 53 | 0 | `0x1A730` | 3 | 0 | [568, 728) | 20 |
| 57 | 1 | `0x1AD30` | 14 | 1 | [0, 136) | 17 |
| 58 | 1 | `0x1AE90` | 15 | 1 | [168, 384) | 27 |
| 59 | 0 | `0x1AFF0` | 15 | 1 | [168, 384) | 27 |
| 60 | 1 | `0x1B190` | 30 | 2 | [2016, 2336) | 40 |
| 61 | 2 | `0x1B370` | 41 | 3 | [2432, 2624) | 24 |

- Selector operand IDs are stored as signed bytes, but all ten values above are positive and in the valid 0–56 selector-table range.
- The opcode-3 handler at resource-1 VA `0x8006FC64` passes the signed operand to `0x800212D0` with flags 1. Therefore this is a direct data-to-callchain join: concrete 32-byte command records → opcode 3 → XA selector ID → configured channel and physical sidecar sector interval.
- Repeated selectors in different blocks are retained as separate observed command records. Do not deduplicate them into a single logical event.

### Still open

1. Trace which runtime object/state paths select each of the ten blocks; block index is stored at object `+0x148A` by `0x8006F338`.
2. Continue parsing the other opcode records in these blocks and the remaining resource pairs; do not attach song/scene names without evidence.
3. Enumerate optional-object code bytes through the pointer list built by `0x80029050`; 34 main-list code values are not the complete runtime domain.


## All 34 static main code-byte pairs: common 64-block layout and XA operand census — 2026-12-09

### Confirmed common schema across the full static main-descriptor set

- The 34 distinct code bytes in the 706 main descriptor records map through `0x80053868` to 34 unique raw companion resources `n+1`. Every one was parsed from the supplied EPICA directory; none is a zero/missing record.
- For every companion resource, dword[2] at raw offset +8 resolves the third root pointer `T=raw+4*dword[2]` used as object `+0x11B0`. At all 34 roots, 64 sorted word offsets are present and each points to a block header inside that resource.
- The common format is: header at `T+4*offset[j]`, count in its first halfword, 0x40-byte header, then count × 32-byte command records. Every block fits before the next block header or resource end. All 34 resources expose 64 table entries.
- Across those 34 resources are 16,777 command records. A byte-26 scan finds 272 opcode-3 records. All their signed byte-27 operands are valid selector IDs from the 57-entry selector map. Across the 34 pairs there are 11 distinct selector IDs: `0,3,14,15,30,32,33,41,44,48,50`.
- Two pairs (code bytes `0x0C` and `0x2C`) have no opcode-3 records in their 64 static blocks. This is a confirmed absence in those blocks, not proof that those objects never use XA through another path.

### Code byte → raw pair → command/XA census

| Code byte | Resource pair (n/n+1) | Raw bytes in n+1 | Records across 64 blocks | Opcode-3 records | Selector IDs observed |
|---:|---:|---:|---:|---:|---|
| 0x01 | 0x10B/0x10C | 0x19E68 | 487 | 6 | 0,14,15,41,44,50 |
| 0x04 | 0x111/0x112 | 0x1AF48 | 525 | 10 | 14,15,30,41,44,48 |
| 0x05 | 0x113/0x114 | 0x1C408 | 525 | 10 | 14,15,30,41,44,48 |
| 0x06 | 0x115/0x116 | 0x1B6D0 | 525 | 10 | 14,15,30,41,44,48 |
| 0x07 | 0x117/0x118 | 0x1AADC | 525 | 10 | 14,15,30,41,44,48 |
| 0x08 | 0x119/0x11A | 0x1BEA4 | 525 | 10 | 14,15,30,41,44,48 |
| 0x09 | 0x11B/0x11C | 0x18040 | 453 | 4 | 0,44,48 |
| 0x0A | 0x11D/0x11E | 0x1CDB8 | 465 | 5 | 0,30,33,41,44 |
| 0x0B | 0x11F/0x120 | 0x1B998 | 525 | 10 | 14,15,30,41,44,48 |
| 0x0C | 0x121/0x122 | 0x142E4 | 321 | 0 | — |
| 0x0D | 0x123/0x124 | 0x1BA88 | 525 | 10 | 14,15,30,41,44,48 |
| 0x0F | 0x127/0x128 | 0x1B630 | 514 | 10 | 3,14,15,30,41,44 |
| 0x10 | 0x129/0x12A | 0x1B3BC | 464 | 4 | 14,15,41,44 |
| 0x11 | 0x12B/0x12C | 0x1B320 | 527 | 10 | 14,15,30,41,44,48 |
| 0x12 | 0x12D/0x12E | 0x1BA10 | 525 | 10 | 14,15,30,41,44,48 |
| 0x13 | 0x12F/0x130 | 0x1B39C | 525 | 10 | 14,15,30,41,44,48 |
| 0x14 | 0x131/0x132 | 0x19EF4 | 463 | 7 | 14,15,41,44 |
| 0x16 | 0x135/0x136 | 0x19A88 | 526 | 10 | 14,15,30,41,44,48 |
| 0x17 | 0x137/0x138 | 0x198F8 | 360 | 3 | 30,41 |
| 0x19 | 0x13B/0x13C | 0x1A9D8 | 465 | 7 | 14,15,41,44 |
| 0x1A | 0x13D/0x13E | 0x1A5D4 | 525 | 10 | 14,15,30,41,44,48 |
| 0x1B | 0x13F/0x140 | 0x18CF0 | 620 | 10 | 14,15,30,41,44,48 |
| 0x1C | 0x141/0x142 | 0x1A2DC | 466 | 5 | 14,15,41,44,48 |
| 0x1D | 0x143/0x144 | 0x18DD8 | 526 | 10 | 14,15,30,41,44,48 |
| 0x1E | 0x145/0x146 | 0x14760 | 344 | 1 | 32 |
| 0x1F | 0x147/0x148 | 0x1A310 | 525 | 10 | 14,15,30,41,44,48 |
| 0x20 | 0x149/0x14A | 0x1A4C8 | 525 | 10 | 14,15,30,41,44,48 |
| 0x21 | 0x14B/0x14C | 0x19A18 | 526 | 10 | 14,15,30,41,44,48 |
| 0x22 | 0x14D/0x14E | 0x19244 | 528 | 10 | 14,15,30,41,44,48 |
| 0x25 | 0x153/0x154 | 0x19A18 | 526 | 10 | 14,15,30,41,44,48 |
| 0x26 | 0x155/0x156 | 0x1A4C8 | 525 | 10 | 14,15,30,41,44,48 |
| 0x2B | 0x15F/0x160 | 0x1BA88 | 525 | 10 | 14,15,30,41,44,48 |
| 0x2C | 0x161/0x162 | 0x142E4 | 321 | 0 | — |
| 0x2D | 0x163/0x164 | 0x1BA88 | 525 | 10 | 14,15,30,41,44,48 |

### Selector IDs observed across all 34 pairs

| Selector | XA channel | Sidecar sectors | Selected-channel audio sectors |
|---:|---:|---:|---:|
| 0 | 0 | [0, 72) | 9 |
| 3 | 0 | [568, 728) | 20 |
| 14 | 1 | [0, 136) | 17 |
| 15 | 1 | [168, 384) | 27 |
| 30 | 2 | [2016, 2336) | 40 |
| 32 | 2 | [2720, 2824) | 13 |
| 33 | 2 | [2856, 3072) | 27 |
| 41 | 3 | [2432, 2624) | 24 |
| 44 | 4 | [0, 200) | 25 |
| 48 | 4 | [1104, 1288) | 23 |
| 50 | 4 | [1592, 1832) | 30 |

- Selector occurrence counts across the 272 records, retaining repeats across different resource pairs: `0=3, 3=1, 14=53, 15=78, 30=25, 32=1, 33=1, 41=54, 44=31, 48=24, 50=1`.
- These are selector invocations encoded in data, not named songs or scene events. The resource-pair rows preserve which code-byte family contains each selector; the earlier table preserves exact block/record/raw offsets for code byte `0x0F`.

### Runtime block selection boundary

- `0x8006F338` stores its `a1` argument into per-slot object field `+0x148A` at `0x8006F438`; the interpreter reads it at `0x8006F598`. Therefore the command table is indexed by a runtime-selected block ID.
- Within the interpreter, header byte +2 is examined at `0x8006F688`. Values 1 or 2 route through state-driven block selections (indices 5/6, optionally +36 for an additional slot); zero follows a separate block-41/42 fallback check. The ten XA-bearing block indices identified for code byte `0x0F` are data records, but their exact game-state selection conditions remain a separate task.
- Other `0x8006F338` callers include handler addresses `0x8006FE3C/0x8006FE54` (fixed block indices 3/4), `0x8006FF80` (index from the current command record's signed byte 27), and `0x80070234` (index obtained from a per-object halfword table). The object-specific inputs must be followed before assigning high-level names.

### Open

1. Trace the data producers for the per-object index list at `+0x14D8/+0x14DC` used by the block-selection logic and determine which of the 64 blocks are reachable for each object state.
2. Enumerate optional-object code bytes through the pointer list built by `0x80029050`; the 34 main-list codes remain a subset of runtime objects.
3. Continue mapping other command opcodes and raw companion resource blocks; do not infer song/scene names from selectors or table offsets.


## Resource-1 command-block transition table pointers: exact writer resolved — 2026-12-09

### Confirmed pointer wiring

- Resource-1 setup `0x8006C9E8` receives descriptor pointer `D=a0`, allocates/initializes global state block `G=*(0x80098398)`, then writes four per-stream transition-table pointers from `D+0x44`:
  - `G+0x1760 = *(D+0x44) + 0x00`;
  - `G+0x1764 = *(D+0x44) + 0x10`;
  - `G+0x3B40 = *(D+0x44) + 0x20`;
  - `G+0x3B44 = *(D+0x44) + 0x30`.
- Exact stores: `0x8006CAA8` → `G+0x1760`; `0x8006CAB8` → `G+0x1764`; `0x8006CAC8` → `G+0x3B40`; `0x8006CAD8` → `G+0x3B44`.
- Per-slot resource-1 object bases are `O0=G+0x288` and `O1=G+0x2668`. Hence these are exact aliases of:
  - `O0+0x14D8 = D+0x44+0x00`;
  - `O0+0x14DC = D+0x44+0x10`;
  - `O1+0x14D8 = D+0x44+0x20`;
  - `O1+0x14DC = D+0x44+0x30`.
- The source of descriptor+0x44 is now confirmed in boot-EXE function `0x80017098`: it constructs `v0 = $s1 + 0x14EE` at `0x80017378` (`$s1=*(0x80066628)`) and stores that pointer at `[sp+0x54]`, which is `D+0x44) because the descriptor passed at `0x8001745C` begins at `sp+0x10`.
- Therefore the four object fields point into four consecutive 16-byte regions in the main state block:
  - stream slot 0, table A: state+`0x14EE`;
  - stream slot 0, table B: state+`0x14FE`;
  - stream slot 1, table A: state+`0x150E`;
  - stream slot 1, table B: state+`0x151E`.
- Resource-1 readers: `0x8006F730` reads a signed halfword from table A at index `2*object+0x148C`; `0x8006F75C` reads an unsigned halfword from table B at the same index. Equivalent paths appear at `0x80070208/0x80070224` and update routine `0x800711A0/0x800711A4`. Table-A value `-1` is an explicit no-next-block sentinel at `0x8006F744` / `0x8007021C`. The two values are passed as block-selection arguments to `0x8006F338`; the current index at object `+0x148A` is advanced when the call succeeds.
- The four pointer fields are now closed. Their pointed-to halfword contents and their producers remain open; the static scan found no direct immediate-offset store to the four state-relative table bases.

### Important separation from resource 3

- Resource 3 also contains stores to offsets `+0x14D8/+0x14DC`, at `0x80081AB8` and `0x80081AE4`, but these are **halfword value stores** into the resource-3 object/heap layout while calculating per-frame geometry. They are not pointer writes and are not aliases of resource-1 `G+0x1760/+0x1764) fields. Do not merge the two overlay structures merely because the field offsets coincide.

### Open

1. Find the writer/populator of the four halfword lists at main-state offsets `0x14EE–0x152D`; confirm the valid list index range (reader indexes by `2*lh(object+0x148C)`).
2. Trace the object/state conditions that select each list and block ID; keep block IDs distinct from XA selector IDs.
3. Continue optional-object code-byte enumeration separately; the 34 static main code-byte values do not prove the full runtime set.


## Resource-1 transition arrays: first-entry writer and next-block consumer resolved — 2026-12-09

### Confirmed write sites and branch condition

- Resource-1 update path at runtime VAs `0x80071180–0x80071244` uses object slot pointer `O) in `$s4` and per-stream transition state in `$s5=O+0x288`.
- After checking update/active flags, it loads the parent pointer at `*(O+0)` and tests its halfword at `+0x3A`:
  - If this halfword is zero, it reads the next transition from the two pointed-to arrays using `idx=lh(O+0x148C)`.
  - If nonzero, it calls `0x8006F338` for stream 0 with arguments `(slot=0, block_index=1, initial_parameter=1)` at `0x800711F0`, then for stream 1 with `(1,1,1)` at `0x80071200`. It then resets the first elements of the four lists.
- Exact writes through the descriptor-installed pointers:
  - `0x8007120C`: load pointer `*(O+0x1760)` (slot 0 table A);
  - `0x8007121C`: store signed halfword `-1` to `A0[0]`;
  - `0x80071220`: load pointer `*(O+0x3B40)` (slot 1 table A);
  - `0x80071228`: store `-1` to `A1[0]`;
  - `0x8007122C`: load pointer `*(O+0x1764)` (slot 0 table B);
  - `0x80071234`: store halfword `1` to `B0[0]`;
  - `0x80071238`: load pointer `*(O+0x3B44)` (slot 1 table B);
  - `0x80071240`: store `1` to `B1[0]`.
- Therefore the first entry in each per-stream list is explicitly initialized/reset as `A[0]=-1` (no next-block sentinel) and `B[0]=1` (initial parameter value) in this branch. This proves these four pointers are not passive descriptor metadata; the overlay writes through them at runtime.
- The four pointer fields themselves were previously resolved in `0x8006C9E8`: slot 0 A/B point to `state+0x14EE/+0x14FE`; slot 1 A/B to `state+0x150E/+0x151E`.

### Confirmed consumer path

- When the parent halfword test is zero, the updater reads `idx=lh(O+0x148C)`, then signed `A[idx]` through `O+0x14D8` and unsigned `B[idx]` through `O+0x14DC` at `0x800711A0–0x800711B8`.
- It calls `0x8006F338(slot=0, block_index=A[idx], initial_parameter=B[idx])` at `0x800711BC`. If that call returns zero/success, it increments `O+0x148C` at `0x800711CC–0x800711D8`. Thus the table index is consumed sequentially and advances only on a successful block selection.
- Other readers of the same pointer pair are `0x8006F730/0x8006F75C` and `0x80070208/0x80070224`; none of the immediate field references in resource 1 imply stores to the four arrays besides the runtime pointer writes at `0x8007121C/0x80071228/0x80071234/0x80071240` found in this pass.
- Do not confuse these arrays with the resource-1 object fields at its own offsets `+0x14EE/+0x14FE` written by `0x8006E68C` / `0x8006F08C`; those are distinct addresses (object base differs from global-state base).

### Open

1. Determine whether any code path writes entries beyond index 0 in the four 8-halfword lists at `state+0x14EE–0x152D`, or whether other table sources are copied through generic helpers.
2. Establish what parent header halfword `*(O+0)+0x3A` represents and which runtime conditions drive the sentinel-reset branch. Keep the field unnamed until proven.
3. Continue optional-object code-byte and command-state selection work; do not treat the first-entry reset as a complete description of the list.

## Correction: the two adjacent 46-entry maps and executable-resident optional templates — 2026-12-09

### Exact map boundaries from the original PS-X EXE bytes

The supplied SLPS_014.65 was extracted from the user-provided Epica Stella (Japan).zip. Address conversion uses load address 0x80010000 and the 0x800-byte PS-X EXE header.

| Map | Runtime VA | EXE file offsets | Entries | Contents |
|---|---:|---:|---:|---|
| Primary resource map | 0x80053868 | 0x44068–0x440C3 | 46 halfwords | all 46 nonzero: 0x0109, 0x010B, …, 0x0163 |
| Secondary resource map | 0x800538C4 | 0x440C4–0x4411F | 46 halfwords | 39 nonzero values 0x00B0–0x00D6; 7 zero sentinels |

- The primary map ends immediately before the secondary map begins. The combined byte span is 0xB8, but it is not one 92-entry map.
- Secondary zero indexes (zero-based): 0x0E, 0x15, 0x18, 0x23, 0x24, 0x28, 0x29. The primary map has no zero entries.
- Primary index is byte Q[0], where Q=*(P+0x10); runtime read is at 0x80017CD8–0x80017CF0.
- Secondary index is byte Q[1]; lookup through 0x800538C4 is visible at 0x80017F8C–0x80017FA4 and for the optional pointer-array path at 0x80018028–0x80018048.
- Earlier notes that called 0x80053868 a 92-halfword table and assigned seven zero sentinels at indexes 0x3C, 0x43, 0x46, 0x51, 0x52, 0x56, 0x57 were incorrect. Those sentinels are actually in the secondary map at 0x800538C4; the former 92-entry description accidentally concatenated two independent arrays.

### Separate optional-record helpers and their real template addresses

Effective addresses have been recomputed from MIPS lui 0x8006 + signed addiu instruction pairs. Negative low immediates move the address back into 0x8005xxxx; these template bytes are in the boot EXE, not in resource 1.

- 0x80029180 is called directly 29 times in the boot EXE. It searches 24 marker bytes at object+0x62+i for the first zero, marks the selected slot, copies a six-byte template into the selected record at object+0x31C+6*i, and invokes helper 0x80029530 using template bytes 3 and 4.
- One confirmed caller at 0x80027D34 sets template pointer to 0x8005BEB0; the next call at 0x80027D5C uses 0x8005BEB6 (base + 6). Actual EXE bytes:
  - 0x8005BEB0: 03 03 03 10 12 03
  - 0x8005BEB6: 20 20 20 10 00 20
- Another confirmed template address used by this helper is 0x8005BEEC, bytes 00 00 00 00 1B 00 (caller around 0x80028F8C).
- 0x80029080 is called directly 21 times. It independently searches 12 marker bytes at object+0x56+i, marks the selected slot, and copies a 20-byte/five-dword template into the selected record at object+56*i+0x7C; it can then call 0x80029530 using template byte 4.
- At caller 0x80027D50, template pointer is 0x8005BD0C; at 0x80027D70, it is 0x8005BD20. Both are boot-EXE data, not resource-1 addresses. Their first 20 bytes:
  - 0x8005BD0C: 00 03 F4 01 00 00 18 00 04 04 04 04 04 04 00 00 00 00 00 00
  - 0x8005BD20: 09 0A F4 01 00 09 2D 00 08 0A 06 06 08 07 00 00 00 00 00 00
- These helpers manipulate different object lists: do not merge the 24 six-byte records (+0x62 marker / +0x31C data) with the 12 wider records (+0x56 marker / +0x7C data). They are distinct from the main 56-row descriptor-array path at 0x80057DAC.

### Still open

1. Enumerate all 29 0x80029180 callsites and the exact six-byte template address/value used at each site.
2. Enumerate all 21 0x80029080 callsites and the exact 20-byte template address/value used at each site.
3. Trace the two template record types into the optional descriptor list consumed by 0x80017D3C, and determine which pointer byte is used for the primary map versus which Q[1] value is used for the secondary map.
4. Keep primary and secondary map IDs separate when analysing optional objects; do not extend the main primary-map domain with secondary-map byte values.


## Complete static callsite/template census for the two optional-record helpers — 2026-12-09

The complete boot EXE was scanned for direct JAL targets. These counts are from the supplied SLPS_014.65 bytes, not estimates.

- 29 JAL callsites target 0x80029180. Each template is six bytes. Some callsites intentionally reuse the same address.
- 21 JAL callsites target 0x80029080. Each template is 20 bytes. Some callsites intentionally reuse the same address.
- Template effective addresses include signed low immediates and register offsets. All entries below are normalized runtime VAs in the boot EXE.


### 0x80029180 — 29 six-byte template arguments

| JAL callsite | Template VA | Template bytes |
|---:|---:|---|
| 0x80027BDC | 0x8005BF04 | 11 11 11 16 09 11 |
| 0x80027D3C | 0x8005BEB0 | 03 03 03 10 12 03 |
| 0x80027D5C | 0x8005BEB6 | 20 20 20 10 00 20 |
| 0x80027E8C | 0x8005BEBC | 20 20 20 10 00 20 |
| 0x80027EAC | 0x8005BEC2 | 22 22 22 14 06 22 |
| 0x80027F58 | 0x8005BEC8 | 13 13 13 10 0C 13 |
| 0x80027F78 | 0x8005BECE | 13 13 13 10 06 13 |
| 0x80028264 | 0x8005BED4 | 17 17 17 09 17 17 |
| 0x80028284 | 0x8005BEDA | 04 04 04 10 0D 04 |
| 0x800282E0 | 0x8005BEE0 | 1B 1B 1B 1D 14 1B |
| 0x80028478 | 0x8005BEE0 | 1B 1B 1B 1D 14 1B |
| 0x80028498 | 0x8005BEE6 | 1A 1A 1A 1D 07 1A |
| 0x8002862C | 0x8005BEF2 | 1C 1C 1C 0B 05 1C |
| 0x800287C0 | 0x8005BEF8 | 07 07 07 03 15 07 |
| 0x800287E8 | 0x8005BEFE | 10 10 10 07 0A 10 |
| 0x80028818 | 0x8005BF0A | 19 19 19 0A 10 19 |
| 0x8002884C | 0x8005BF10 | 0A 0A 0A 05 16 0A |
| 0x80028870 | 0x8005BF16 | 0B 0B 0B 10 13 0B |
| 0x80028890 | 0x8005BF16 | 0B 0B 0B 10 13 0B |
| 0x800288B0 | 0x8005BF1C | 2A 2A 0F 10 12 0F |
| 0x800288E0 | 0x8005BF22 | 2D 2D 0D 12 0E 0D |
| 0x80028914 | 0x8005BF28 | 1A 1A 1A 1D 08 1A |
| 0x80028920 | 0x8005BEE0 | 1B 1B 1B 1D 14 1B |
| 0x800289BC | 0x8005BF2E | 02 02 02 01 0B 02 |
| 0x800289DC | 0x8005BEFE | 10 10 10 07 0A 10 |
| 0x80028AF4 | 0x8005BF10 | 0A 0A 0A 05 16 0A |
| 0x80028F64 | 0x8005BEEC | 00 00 00 00 1B 00 |
| 0x80028F8C | 0x8005BEEC | 00 00 00 00 1B 00 |
| 0x80028FB8 | 0x8005BEEC | 00 00 00 00 1B 00 |


### 0x80029080 — 21 twenty-byte template arguments

| JAL callsite | Template VA | Template bytes |
|---:|---:|---|
| 0x80027BF0 | 0x8005BDFC | 1C 0C F4 01 06 1C 33 00 0B 08 0A 09 09 04 00 00 00 00 00 00 |
| 0x80027D50 | 0x8005BD0C | 00 03 F4 01 00 00 18 00 04 04 04 04 04 04 00 00 00 00 00 00 |
| 0x80027D70 | 0x8005BD20 | 09 0A F4 01 00 09 2D 00 08 0A 06 06 08 07 00 00 00 00 00 00 |
| 0x80027EA0 | 0x8005BD34 | 14 05 F4 01 00 14 1E 00 06 06 06 04 05 03 00 00 00 00 00 00 |
| 0x80027EC0 | 0x8005BD48 | 0C 04 F4 01 00 0C 1B 00 05 06 04 05 03 04 00 00 00 00 00 00 |
| 0x80027F6C | 0x8005BD5C | 0D 05 F4 01 00 0D 1E 00 05 07 04 04 06 04 00 00 00 00 00 00 |
| 0x80027F8C | 0x8005BD70 | 0E 04 F4 01 00 0E 1B 00 05 05 04 04 06 03 00 00 00 00 00 00 |
| 0x80028278 | 0x8005BD84 | 06 09 F4 01 00 06 2A 00 09 0A 07 04 07 05 00 00 00 00 00 00 |
| 0x80028298 | 0x8005BDAC | 0A 0A F4 01 00 0A 2D 00 0E 09 05 05 07 05 00 00 00 00 00 00 |
| 0x800282F4 | 0x8005BDC0 | 16 0C F4 01 04 16 33 00 08 0A 08 0E 06 05 00 00 00 00 00 00 |
| 0x8002848C | 0x8005BDC0 | 16 0C F4 01 04 16 33 00 08 0A 08 0E 06 05 00 00 00 00 00 00 |
| 0x80028640 | 0x8005BDD4 | 21 06 F4 01 02 21 21 00 04 06 06 08 05 04 00 00 00 00 00 00 |
| 0x800287FC | 0x8005BDE8 | 08 14 F4 01 09 08 4B 00 0B 0D 11 0E 0D 07 00 00 00 00 00 00 |
| 0x8002882C | 0x8005BE10 | 07 19 F4 01 00 07 5A 00 10 13 10 0F 0F 09 00 00 00 00 00 00 |
| 0x80028860 | 0x8005BE24 | 03 06 F4 01 00 03 21 00 07 05 07 05 05 04 00 00 00 00 00 00 |
| 0x80028884 | 0x8005BE38 | 1E 09 F4 01 00 1E 2A 00 09 09 07 07 05 05 00 00 00 00 00 00 |
| 0x800288A4 | 0x8005BE4C | 10 0A F4 01 00 10 2D 00 09 0A 08 07 06 05 00 00 00 00 00 00 |
| 0x800288C4 | 0x8005BE60 | 1B 07 F4 01 0A 1B 24 00 06 08 06 07 05 04 00 00 00 00 00 00 |
| 0x800288F4 | 0x8005BE74 | 12 0D F4 01 02 12 36 00 08 0E 0A 09 08 05 00 00 00 00 00 00 |
| 0x800289F0 | 0x8005BE88 | 1C 13 F4 01 09 1C 48 00 0F 0C 0E 0D 0C 06 00 00 00 00 00 00 |
| 0x80028B08 | 0x8005BE9C | 03 0D F4 01 09 03 36 00 0B 08 0B 09 0B 04 00 00 00 00 00 00 |


No semantic labels are assigned to individual template bytes. The table is a byte-accurate index for tracing each callsite's optional-record construction into the state/object lists. Next, determine how the created records reach the two map lookups at Q[0]/Q[1] and the object initialization paths; do not identify their purpose from byte patterns alone.


## Optional-record bridge is now closed: 6-byte records feed both 46-entry maps — 2026-12-09

### Confirmed producer/consumer chain

- 0x80029180 selects one of 24 six-byte record slots. It searches marker bytes at object+0x62+i, marks the selected slot, writes the six-byte template at object+0x31C+6*i, and returns the selected index (or -1 when no slot is free).
- 0x80029080 selects one of 12 wider optional-object slots. It searches marker bytes at object+0x56+i, copies its 20-byte template to R+0x7C…R+0x8C for R=object+56*i, and stores the incoming a2 value (the selected 0x80029180 index) as a halfword at R+0x90 (instruction 0x8002912C).
- The caller's construction loop at 0x80028FF0–0x80029040 joins the two structures. For each active wider slot R:
  - it loads idx=lh(R+0x90);
  - calculates Q=object+0x31C+6*idx;
  - stores Q at R+0x8C (instruction 0x80029024);
  - appends P=R+0x7C to the stack optional-pointer array (instruction 0x80029028).
- It then calls 0x80019B7C with the descriptor containing the row index and this null-terminated pointer array. The setup path 0x80019B7C → 0x80017530 → 0x80017650 → 0x80017D3C consumes it.
- In the resource-1 initializer, optional pointer P is installed into object+0x1B8. The lookup structure pointer is Q=*(P+0x10); since P=R+0x7C and 0x28FF0 wrote Q at R+0x8C, this is exactly the selected six-byte record.
- Q[0] indexes primary map 0x80053868; Q[1] indexes secondary map 0x800538C4. The 24-slot records are therefore the actual two-byte map-key records used by optional objects. The 12-slot records are wrappers that bind one of those six-byte records to the optional-object list.
- This is the proven relationship between the two helpers; the earlier uncertainty about whether their layouts were linked is closed.

### Optional-template map census

- Across all 29 direct callsites of 0x80029180, there are 19 distinct six-byte template values. In every observed template, byte 0 equals byte 1; therefore Q[0]=Q[1] for this template set.
- These 19 code indexes resolve through both maps to 19 primary resource IDs n, companion IDs n+1, and secondary-map values. Every n/n+1 record is populated in EPICA.BIN; raw directory lengths are included below.
- Four optional code indexes (0x00, 0x02, 0x03, 0x2A) are not in the 34-value main static descriptor set. The combined observed primary-map index set therefore grows from 34 to 38 distinct values. This is a static construction-site census; runtime branch execution frequencies are not claimed.
- Secondary results are recorded as secondary-map values, not given an asset/audio meaning without a demonstrated consumer.

| Code index Q[0]=Q[1] | Primary resource pair n/n+1 | Secondary map result | Raw sizes n / n+1 |
|---:|---:|---:|---:|
| 0x00 | 0x109 / 0x10A | 0x0B0 | 0x078A0 / 0x1BB54 |
| 0x02 | 0x10D / 0x10E | 0x0B2 | 0x07620 / 0x198F0 |
| 0x03 | 0x10F / 0x110 | 0x0B3 | 0x04FA0 / 0x1B428 |
| 0x04 | 0x111 / 0x112 | 0x0B4 | 0x065A0 / 0x1AF48 |
| 0x07 | 0x117 / 0x118 | 0x0B7 | 0x07220 / 0x1AADC |
| 0x0A | 0x11D / 0x11E | 0x0BA | 0x07E20 / 0x1CDB8 |
| 0x0B | 0x11F / 0x120 | 0x0BB | 0x075A0 / 0x1B998 |
| 0x10 | 0x129 / 0x12A | 0x0BF | 0x07EA0 / 0x1B3BC |
| 0x11 | 0x12B / 0x12C | 0x0C0 | 0x06B20 / 0x1B320 |
| 0x13 | 0x12F / 0x130 | 0x0C2 | 0x06D02 / 0x1B39C |
| 0x17 | 0x137 / 0x138 | 0x0C5 | 0x08220 / 0x198F8 |
| 0x19 | 0x13B / 0x13C | 0x0C6 | 0x07620 / 0x1A9D8 |
| 0x1A | 0x13D / 0x13E | 0x0C7 | 0x05F20 / 0x1A5D4 |
| 0x1B | 0x13F / 0x140 | 0x0C8 | 0x05CA0 / 0x18CF0 |
| 0x1C | 0x141 / 0x142 | 0x0C9 | 0x07C60 / 0x1A2DC |
| 0x20 | 0x149 / 0x14A | 0x0CD | 0x05BC8 / 0x1A4C8 |
| 0x22 | 0x14D / 0x14E | 0x0CF | 0x069A0 / 0x19244 |
| 0x2A | 0x15D / 0x15E | 0x0D3 | 0x06320 / 0x1B630 |
| 0x2D | 0x163 / 0x164 | 0x0D6 | 0x066A0 / 0x1BA88 |

### Closed / still open

Closed: source of the optional pointer list, the 12-slot-to-24-slot association, both map keys, and all 29/21 direct helper callsite template arguments.

Still open: determine the downstream consumer and meaning of the secondary-map result, and trace the gameplay/state branches that select each optional template. Do not assign semantic names to either map from the numeric values alone.


## Secondary map semantics resolved: compressed-resource loader — 2026-12-09

### Two map results have different proven load paths

- Primary map 0x80053868 is consumed by the type-2 descriptor builder in 0x80017C64. Its result n and companion n+1 are queued as type 2 and loaded by raw CD-sector copy into the per-object data buffers.
- Secondary map 0x800538C4 is not merely metadata. The initializer at 0x80017F8C–0x80017FA4 and optional path at 0x80018028–0x80018048 read Q[1], index the secondary map, and store the resulting resource ID in the second local descriptor list at sp+0x90.
- The consumer is in 0x8001828C–0x80018338. It reads the mapped ID from halfword +2 of each record in that list. When the ID differs from the currently loaded ID in s6, it passes that ID in a0 and the destination buffer s4 in a1 to 0x800148FC at 0x80018338. This is the type-3 indexed compressed-resource loader; it initializes the 1 KiB LZSS decoder and expands the selected secondary resource.
- The decoded buffer is then parsed/installed through 0x80073E20 (call at 0x8001834C) and the associated data-table setup. Thus secondary map values 0x00B0–0x00D6 are compressed resource IDs, not opaque labels.
- Repeated secondary IDs are loaded once per grouping: the previous ID is kept in s6, and the per-object structure is associated with the existing decoded buffer. The list is processed over the fixed local entries produced during initialization.
- This confirms separate resource classes:
  - primary map result n: raw type-2 pair n/n+1;
  - secondary map result m: compressed type-3 resource m.
- For optional templates in the current census, Q[0] and Q[1] are equal, so a single 6-byte record index chooses both a raw pair and its compressed companion. Do not assume Q[0]==Q[1] for every main descriptor until all original structures have been enumerated.

### Open

1. Decompress and structurally classify the 39 populated secondary resources (0x00B0–0x00D6 excluding sentinels), tying their parsed blocks to 0x80073E20 consumers.
2. Establish why some secondary map indexes are zero and how the initializer handles/skips them.
3. Join the secondary resources with their primary raw pairs and command-table families; keep the two resource-loading paths distinct.


## Secondary graphics-resource family decoded and joined to VRAM upload consumer — 2026-12-09

### Confirmed runtime consumer

- In 0x8001828C–0x80018338 the initializer walks the per-object secondary-resource list. When it sees a new secondary map result m, it calls 0x800148FC(m, destination=s4) at 0x80018338. This is the type-3 indexed compressed-resource loader.
- It then forms a pointer inside the expanded resource: a0 = s4 + 4*lh(s4), and passes that pointer with a1=s5 to resource-1 helper 0x80073E20 at 0x8001834C.
- Helper 0x80073E20 constructs image rectangle/transfer descriptors and calls 0x80031348, the established LoadImage wrapper. It performs one initial upload submission at 0x80073EA8 and then a 16-iteration upload loop at 0x80073EE0–0x80073F48 (call at 0x80073F34). Thus the secondary map selects compressed graphics/image-set resources consumed by the VRAM image-upload path.
- All 39 nonzero IDs represented in the secondary map (0x00B0–0x00D6) exist in the EPICA directory and decode completely with the confirmed 1 KiB LZSS decoder. Their decoded payloads share the same initial six-byte descriptor prefix 03 00 88 04 8B 04; expanded lengths range from 0x1E80 to 0x247C.
- This identifies the class of data (graphics/image-set descriptors/payloads) but does not yet identify individual textures, object names, palettes, or scene use. The seven zero entries in the secondary map remain separate from the 39 populated resource IDs; their runtime skip/default behavior is not yet asserted.

### Complete secondary resource size table

| Resource ID | EPICA file offset | Compressed bytes | LZSS-expanded bytes |
|---:|---:|---:|---:|
| 0x0B0 | 0x4EF000 | 0x1663 | 0x2164 |
| 0x0B1 | 0x4F0800 | 0x1980 | 0x2404 |
| 0x0B2 | 0x4F2800 | 0x16E4 | 0x22A8 |
| 0x0B3 | 0x4F4000 | 0x1515 | 0x217C |
| 0x0B4 | 0x4F5800 | 0x1598 | 0x21D0 |
| 0x0B5 | 0x4F7000 | 0x154C | 0x2234 |
| 0x0B6 | 0x4F8800 | 0x1566 | 0x2228 |
| 0x0B7 | 0x4FA000 | 0x1564 | 0x216C |
| 0x0B8 | 0x4FB800 | 0x1711 | 0x2294 |
| 0x0B9 | 0x4FD000 | 0x161F | 0x224C |
| 0x0BA | 0x4FE800 | 0x19F4 | 0x247C |
| 0x0BB | 0x500800 | 0x1385 | 0x20D0 |
| 0x0BC | 0x502000 | 0x0FEC | 0x20F8 |
| 0x0BD | 0x503000 | 0x157D | 0x2280 |
| 0x0BE | 0x504800 | 0x165C | 0x2288 |
| 0x0BF | 0x506000 | 0x16DC | 0x22C4 |
| 0x0C0 | 0x507800 | 0x15F9 | 0x21D4 |
| 0x0C1 | 0x509000 | 0x1794 | 0x2240 |
| 0x0C2 | 0x50A800 | 0x15C3 | 0x226C |
| 0x0C3 | 0x50C000 | 0x16CC | 0x2214 |
| 0x0C4 | 0x50D800 | 0x1507 | 0x221C |
| 0x0C5 | 0x50F000 | 0x1247 | 0x219C |
| 0x0C6 | 0x510800 | 0x15E1 | 0x22C8 |
| 0x0C7 | 0x512000 | 0x1670 | 0x2268 |
| 0x0C8 | 0x513800 | 0x1269 | 0x2090 |
| 0x0C9 | 0x515000 | 0x1644 | 0x225C |
| 0x0CA | 0x516800 | 0x1744 | 0x22A0 |
| 0x0CB | 0x518000 | 0x0CB3 | 0x1E80 |
| 0x0CC | 0x519000 | 0x13D8 | 0x20C8 |
| 0x0CD | 0x51A800 | 0x15F3 | 0x21B8 |
| 0x0CE | 0x51C000 | 0x147A | 0x2234 |
| 0x0CF | 0x51D800 | 0x159A | 0x223C |
| 0x0D0 | 0x51F000 | 0x147A | 0x2234 |
| 0x0D1 | 0x520800 | 0x15F3 | 0x21B8 |
| 0x0D2 | 0x522000 | 0x157D | 0x2280 |
| 0x0D3 | 0x523800 | 0x165C | 0x2288 |
| 0x0D4 | 0x525000 | 0x157D | 0x2280 |
| 0x0D5 | 0x526800 | 0x0FEC | 0x20F8 |
| 0x0D6 | 0x527800 | 0x157D | 0x2280 |

### Open

1. Parse the shared internal descriptor format consumed by 0x80073E20, including its 16 repeated image-transfer records, source offsets, dimensions and VRAM destinations.
2. Determine how secondary-map zero sentinels are handled before the 0x8001828C load path.
3. Correlate each secondary graphics resource ID with the primary raw pair/object family that references it; don't infer visible asset names from IDs alone.

## Secondary graphics payload format and per-object auxiliary pointers resolved — 2026-12-09

### Six-halfword root header, all 39 resources

Every decoded secondary-map resource has a 12-byte root header. Across IDs 0xB0–0xD6, all 39 satisfy:

| Halfword | Meaning proven by caller | Example ID 0xB0 |
|---:|---|---:|
| +0x00 | image-section start, in 32-bit words | 0x0003 |
| +0x02 | image-section length, in 32-bit words | 0x0488 |
| +0x04 | auxiliary-section start, in 32-bit words | 0x048B |
| +0x06 | auxiliary-section length, in 32-bit words | 0x03CE |
| +0x08 | total expanded resource length, in 32-bit words | 0x0859 |
| +0x0A | reserved/zero | 0 |

Arithmetic and callsite proof:
- image section begins at byte offset 3*4 = 0x0C and has length 0x488*4 = 0x1220 bytes;
- auxiliary section begins at 0x48B*4 = 0x122C and has length 0x3CE*4 = 0x0F38;
- 0x48B + 0x3CE = 0x859, and 0x859*4 exactly equals expanded size 0x2164.
- The code at boot EXE 0x80018340–0x80018370 passes the first section to the VRAM uploader and the second section to byte-copy helper 0x80030120. Helper 0x80030120 is a byte-for-byte copy loop, not another decoder.

### Image-section layout consumed by 0x80073E20

- Caller 0x80018340–0x80018350 computes image_ptr = expanded_buffer + 4*header[0], and passes the per-resource ordinal in a1.
- 0x80073E20 submits its first rectangle as width 16, height 1, with source pointer at image-section start. The call is 0x80031348(rect,data), the established LoadImage wrapper.
- It then advances the source pointer by 0x20 bytes and submits 16 further rectangles, each width 6 and height 24, advancing the source pointer by 0x120 bytes per iteration. Thus the image section is exactly:
  0x20 + 16*0x120 = 0x1220 bytes.
- The first transfer is a 16×1 strip (possibly a palette/lookup strip; semantic identification is not proven). The remaining data are 16 fixed 6×24 image blocks. No texture/sprite names are assigned.
- The destination RECT coordinates are computed from the unique-resource ordinal passed in a1; do not confuse this ordinal with the secondary resource ID or a raw resource-map index.

### Auxiliary section: three relative subtable roots

- After VRAM upload, EXE 0x80018354–0x80018370 calls 0x80030120 with:
  - destination G + 0x863C + unique_ordinal*0x125C;
  - source expanded_buffer + 4*header[2];
  - byte count 4*header[3].
  Here G=*(0x80066628). The ordinal is incremented once for each new secondary resource ID; duplicate object references reuse the already-copied block.
- Maximum auxiliary-section length among all 39 resources is 0x1250 bytes (resource 0xBA). The destination slot stride is 0x125C, leaving 12 bytes of padding.
- The first three halfwords of each copied auxiliary section are relative offsets (p0,p1,p2). EXE 0x800183A4–0x800183D4 adds each to the copied section's base and writes the resulting pointers into the 132-byte object slot:
  O = G + 0x1A8 + 0x84*object_index.
  Stores are at O+0, O+4, and O+8; O+0x14 stores the unique-resource ordinal. This is the exact relation between the auxiliary block and the per-object structure.
- Five root-layout variants occur across the 39 resources:

| Resource IDs | Relative pointer roots (p0,p1,p2) |
|---|---|
| 0xB0–0xBB, 0xBD–0xBF, 0xC0–0xC4, 0xC6–0xC7, 0xCA, 0xCC–0xD4, 0xD6 (33 IDs) | (0x08, 0x68, 0x1D0) |
| 0xBC, 0xC9, 0xD5 | (0x08, 0x68, 0x260) |
| 0xC5 | (0x08, 0x4C, 0x1B4) |
| 0xC8 | (0x08, 0x74, 0x240) |
| 0xCB | (0x08, 0x64, 0x1CC) |

### Third subtable has a common offset-directory shape

- At relative offset p2, all 39 resources contain exactly 29 nonzero, strictly increasing 16-bit values followed by a zero terminator.
- The first value is 0x3C in every resource. The 29th nonzero value equals the byte length of the p2 subregion (end-of-region sentinel). The 28 preceding intervals therefore partition the data after the offset directory.
- This is consistent with a 28-entry relative byte-offset directory. Until the consumers of O+8 are traced, do not assign semantic names to these entries or assume they are animation frames.
- Subtables at p0 and p1 have variable boundaries/contents across the five root layouts; their semantic field names remain open. The p1 region often begins with a sequence of (offset,length)-shaped halfword pairs, but their use is not yet demonstrated.

### Remaining

1. Trace consumers of the three per-object pointers O+0/O+4/O+8 and establish which subtable records are used by rendering/animation/state logic.
2. Determine how the 16×1 strip and 16 6×24 image blocks map to actual VRAM rectangles and visual assets; keep "palette" as an unconfirmed possibility.
3. Trace the seven zero secondary-map sentinels through the initializer's default/skip path.
4. Correlate auxiliary subtable records back to the primary raw command-table families without inventing asset names.

## First post-load object-slot pass: boot helper 0x8001965C — 2026-12-09

### Call path confirmed

- In the boot initializer, after secondary graphics resources have been uploaded and their auxiliary blocks copied, loop at 0x80018650–0x80018698 visits the object slots.
- Slot base is O = G + 0x1A8 + 0x84*object_index; the loop starts at offset 0x1A8 and advances by 0x84 per slot.
- At 0x80018674 it calls 0x8001965C(O,0). Thus this is a direct post-load consumer of the same 132-byte slots into which 0x800183A4–0x800183D4 wrote auxiliary pointers at O+0/O+4/O+8 and the unique-resource ordinal at O+0x14.

### What 0x8001965C does (confirmed from full function body)

- Sets s3=O, loads s4=*(O+0x10)=P (the original object descriptor pointer), then Q=*(P+0x10).
- It does not dereference O+0/O+4/O+8 anywhere in this function body. Therefore it is not yet the consumer of the three auxiliary subtables.
- It uses P[4], P[8..13] and Q[3], Q[4], Q[5] to derive six per-object byte fields at O+0x28..O+0x2D. The four indexed lookup regions are:
  - 0x80068D58 + 16*Q[5];
  - 0x80068FB8 + 20*P[4];
  - 0x80069148 + 16*Q[3];
  - 0x80069348 + 16*Q[4].
- Each derived value is clamped to at most 32 before storing in O+0x28..O+0x2D. Their sum is stored as halfword O+0x26.
- It derives O+0x1A from selected dimensions using 0xFA + 4*O[0x28] + 24*O[0x2B].
- It builds a byte list at O+0x64: a seed list is selected from 0x80069B40 using Q[5], then candidate values are filtered by helper 0x800194E0; candidates 12..49 are also tested and appended. The list ends with byte -1.
- It builds a second byte list at O+0x70 from a nine-entry descriptor table at 0x80068D3C; candidates are filtered against P[4], derived O+0x28, and per-class data at 0x80069348. This list also ends with byte -1.
- It constructs an object attribute mask at O+0x7C, using Q[0] (primary-map key), a bitmask table at 0x8006996C and bitfields derived from Q/P attributes.
- Helper 0x800194E0 is a predicate over a candidate byte and the descriptor/derived-size fields; it checks class table bounds/limits and the candidate's three-byte row at 0x80068ADC + 10*candidate. It returns 1 only when all checks pass.

### Boundary

This function proves that O+0x10 retains the source descriptor and that an explicit post-load pass derives object dimensions, attribute bits and two per-object candidate lists. It does not prove any semantics for the three auxiliary subtable pointers at O+0/O+4/O+8.

### Next

1. Find later routines that receive O or compute the O = G+0x1A8+0x84*i slot base, then dereference its O+0/O+4/O+8 pointers.
2. Follow the use of O+0x64/O+0x70 lists and O+0x7C mask to identify the next stage after this normalizer.
3. Continue the seven zero-secondary-map sentinel path independently; do not assume O+0/+4/+8 are consumed by this initializer just because it runs immediately afterward.

## First confirmed consumer of auxiliary pointer P1 = object slot O+4 — 2026-12-09

### Consumer function and data flow

- Resource-1 overlay function at runtime VA 0x8007809C computes the boot object slot from its first argument (object index):
  - 0x800780A4–0x800780B4: index × 0x84 + 0x1A8;
  - 0x800780B0: loads global base G=*(0x80066628);
  - 0x800780E0: forms O=G+0x1A8+0x84*index.
- At 0x800780E4, it reads P1=*(O+4). It reads the first two halfwords of P1 at 0x800780EC and 0x8007810C:
  - halfword[0] is multiplied by two and added to P1 to form the first record-payload pointer (instruction 0x8007810C);
  - halfword[1] is the number of 4-byte records to consume (saved from 0x8007810C to stack +0x24).
- The loop 0x80078150–0x8007836C consumes exactly that many 4-byte records, advancing its source pointer by four bytes each iteration. For every record it reads all four bytes:
  - byte 0 is sign-extended at 0x80078150–0x8007815C;
  - byte 1 is sign-extended at 0x80078154–0x8007816C;
  - byte 2 is tested/XORed against object flags at O+0x48 (0x80078194–0x800781D8);
  - byte 3 is read as signed at 0x80078188/0x800781F8 and selects a bounded variant path.
- The two signed coordinate bytes are combined with the caller's input x/y arguments and object mirror/flip bits 0x40/0x80 at O+0x48. The routine writes four XY pairs plus four sets of per-corner auxiliary values into a 0x28-byte temporary packet at 0x800781D8–0x80078340.
- It uses the object slot's unique-secondary-resource ordinal at O+0x14 (0x8007820C/0x80078238/0x80078280) to calculate per-resource atlas/VRAM placement fields. It calls boot helpers 0x80033E30 (sets packet bytes +3=0x09 and +7=0x2C) and 0x80033DA0 for packet setup/copy at 0x800782F4–0x80078354.
- This establishes that P1 is a geometry/quad-record subtable used to construct textured four-corner primitive packets. The exact semantic names of each tuple byte and the individual visual object/asset are not yet proven. Direct JAL callsites for 0x8007809C were not found in the extracted boot EXE or overlays; its runtime entry/callback path remains to be traced.

### P1 directory format checked across all 39 secondary resources

- At P1 root, each 4-byte directory entry is {u16 offset_in_halfwords, u16 record_count}. The entry's payload address is P1 + 2*offset; each payload is record_count consecutive 4-byte tuples.
- The first directory entry is also the header consumed by 0x8007809C: its offset determines the start of tuple data and its count determines how many tuples this function expands.
- The first offset determines directory byte length: directory_bytes = 2*first_offset, so directory entry count is first_offset/2.
- Across all 39 decompressed resources, every directory and every referenced tuple range stays within the P1-to-P2 region:
  - 38 resources contain 18 directory entries;
  - resource 0xC8 contains 25 entries;
  - the first group contains four tuples in 35 resources, six tuples in 0xBC, 0xC9, 0xD5, and five tuples in 0xC8;
  - across all P1 directories there are 709 group descriptors; record counts range from 1 to 6.
- Example resource 0xB0: P1 root 0x68, first entry {offset=0x24,count=4}; tuple payload begins at auxiliary-relative 0x68 + 2*0x24 = 0xB0. Its four byte records are FC E6 00 03, F6 DE 00 00, F6 F0 00 04, EF E2 00 02; bytes 0 and 1 therefore yield signed offsets (-4,-26), (-10,-34), (-10,-16), (-17,-30).
- Example resource 0xBC: P1 first entry {0x24,6}; resource 0xC8: {0x32,5}. Their referenced tuple ranges also fit before P2.
- This identifies the P1 table's structure and one concrete consumer. Do not equate its 18/25 groups with animation frames or label byte 3 as a frame ID until another caller or state path proves that.

### Current auxiliary-pointer status

| Slot field | Status |
|---|---|
| O+0 / P0 | writer and five root layouts known; downstream consumer not yet identified |
| O+4 / P1 | first consumer at 0x8007809C; 4-byte geometry tuple directory schema established |
| O+8 / P2 | 28-entry relative offset directory shape known; downstream consumer not yet identified |

### Next

1. Find the runtime dispatch/callback path into 0x8007809C and identify which P1 directory groups are requested.
2. Continue searching for consumers of P0 and P2; keep them separate from the now-confirmed P1 quad-geometry path.
3. Correlate P1 geometry groups with the 16 6×24 image blocks only when record/consumer indices prove the mapping.

## Secondary-map zero entries: no skip branch; none of 38 observed keys selects them — 2026-12-09

### Loader behavior is explicit

- The post-map list consumer begins at 0x8001828C. It reads the first halfword of each local record as an object-slot index (signed) at 0x80018298; only a negative object index branches to the skip/terminator path at 0x800183D8.
- It reads the second halfword as the secondary resource ID with lhu at 0x800182A8. It does not test that ID for zero.
- If the ID differs from the previously processed ID (previous value starts at -1, set at 0x80018270), the routine calls type-3 loader 0x800148FC with that ID at 0x80018338, then calls graphics parser/uploader 0x80073E20 at 0x8001834C.
- Therefore a secondary-map result of 0 is not a special skip value in this consumer. If reached in a valid object record, it would be treated as resource ID 0 and sent to the compressed-resource loader.

### No observed main/optional descriptor key selects a zero entry

- The fully enumerated 34 main-descriptor keys plus the 19 optional-template keys yield 38 distinct observed Q[1] indices. Their union is:
  0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0F, 0x10, 0x11, 0x12, 0x13, 0x14, 0x16, 0x17, 0x19, 0x1A, 0x1B, 0x1C, 0x1D, 0x1E, 0x1F, 0x20, 0x21, 0x22, 0x25, 0x26, 0x2A, 0x2B, 0x2C, 0x2D.
- None equals the seven zero-valued secondary map indexes 0x0E, 0x15, 0x18, 0x23, 0x24, 0x28, or 0x29.
- This is consistent with those map positions being unused/reserved in the currently enumerated object/template corpus, not runtime sentinels that the initializer intentionally skips. Do not claim global unreachability until all dynamic descriptor sources are closed; the important confirmed fact is that the loader itself has no zero-ID skip check.

### Updated boundary

The secondary map's 39 populated IDs 0xB0–0xD6 are the ones reached by all 38 currently observed descriptor keys (some duplicate resource IDs can be shared). The seven zero slots are not selected by any of these keys. Keep the distinction between an unused map slot and a branch sentinel.


## Mandatory research workflow rule — document at first opportunity

This is a hard project rule, not a preference:

1. As soon as a new binary fact, corrected interpretation, confirmed address/data flow, or useful negative result is established, stop the current analysis and write it immediately to all three canonical documents:
   - `docs/XA_SELECTOR_MANIFEST.md` — detailed evidence, addresses, data layouts, and limits;
   - `docs/RESEARCH_STATUS.md` — current progress, closed items, and remaining work;
   - `docs/HANDOFF.md` — concise next-session continuation point.
2. Do not accumulate several findings before documenting them. One confirmed finding is enough to trigger a checkpoint.
3. After writing, verify the resulting `main` HEAD and record its full commit SHA in the user-facing update. Only then resume analysis.
4. If a finding is provisional, document it as `Open` or `Inferred`, with the exact missing proof. Do not delay documentation merely because its interpretation is incomplete.
5. If a correction invalidates an earlier statement, explicitly mark the old statement as superseded/withdrawn in the same checkpoint; do not silently append contradictory claims.
6. If a GitHub write fails or the branch moves, do not claim the result was saved. Retry against the current HEAD or report the blocker before doing more analysis.

The next research task must never take priority over recording the result just established.


### Direct caller of P1 geometry helper found — correction to the former open item

- Direct JAL callsite is in resource-1 code at raw image offset 0xD034, runtime VA 0x80078DEC: `jal 0x8007809C`.
- The target prologue is at raw offset 0xC2E4, runtime VA 0x8007809C. This is the same function that reads P1=*(O+4) at runtime VA 0x800780E4.
- The caller obtains the object index from a local descriptor at stack sp+0xC90 (raw offset 0xD01C), places it in a0, and calls the helper. The helper independently computes O=G+0x1A8+0x84*object_index.
- This supersedes the earlier statement that direct JAL callers to 0x8007809C were not found. At least one direct callsite is confirmed; this does not claim it is the only indirect or dynamic entry.



### Resource-1 negative-result checkpoint: do not mistake the static 0x18E94 copy loop for P0/P1/P2 access

- A targeted scan of resource-1 instructions that form boot object-slot bases `O=G+0x1A8+0x84*i` found the confirmed P1 consumer at `0x8007809C`; the other inspected paths read descriptor fields or per-object dimensions/flags.
- A superficial candidate appeared at raw offset `0x18E94`, where the code loads words at offsets 0, 4 and 8. Register/data-flow inspection shows this is **not** an object-slot pointer: `$6` is set at raw `0x18E90` to the static table address `0x80097924`; the loop copies 16-byte records from that static table into a temporary buffer. The same loop then copies the final 12-byte tail. Do not classify these loads as `O+0/O+4/O+8`.
- Result of this pass: no P0 or P2 consumer has yet been confirmed in the inspected resource-1 object-slot paths. This is a scoped negative result, not proof that no consumer exists: P0/P2 may be consumed by other overlays, boot code, or helper paths reached indirectly.
- Next search should pivot to other overlays/boot paths and use proven object-slot base aliases; do not repeat the raw-`0x18E94` static-copy false lead.



## P0 auxiliary subtable: four-entry relative-offset directory shape validated across all 39 resources — 2026-12-09

### Byte-level structure (semantics still open)

- The copied auxiliary block has P0 base at its first relative root, stored as object slot pointer O+0. Define P0 as the byte interval from its root offset up to P1's root offset.
- In every one of the 39 decoded secondary resources, the first four little-endian halfwords at P0 are four strictly increasing byte offsets relative to P0 base.
- The four section starts and their inferred interval ends (next start; final end = P1 root) all lie within the P0 region. Thus the first four halfwords form a four-entry relative-offset directory for four contiguous P0 subregions.
- Validated layouts:
  - 35 resources use P0 length 0x60 and offsets (0x08,0x1B,0x2E,0x47) — this group includes the common layout.
  - Resource 0xC5 uses P0 length 0x44 and offsets (0x08,0x18,0x28,0x35).
  - Resource 0xC8 uses P0 length 0x6C and offsets (0x08,0x1B,0x2E,0x4D).
  - Resource 0xCB uses P0 length 0x5C and offsets (0x08,0x1B,0x2E,0x44).
- The first subregion begins at P0+8, immediately after the four halfword directory. Example resource 0xB0: P0=0x08, P1=0x68, P0 length=0x60, offsets (8,27,46,71), giving subregion boundaries [8,27), [27,46), [46,71), [71,96).
- This establishes a four-subregion directory, but does not yet identify whether its contents are render parameters, material/texture associations, collision metadata, or another class. Do not assign semantic names or record types until a consumer is found.
- The previous generic statement "P0 has variable boundaries/contents" is refined: its top-level boundary and four relative subregion starts are now known across all 39 resources. The actual field formats inside each of the four subregions and all consumers remain open.

### Current auxiliary status

| Pointer | Structural result | Runtime consumer |
|---|---|---|
| O+0 / P0 | four relative-byte-offset subregions; 39/39 bounded | not yet confirmed |
| O+4 / P1 | 4-byte directory to 4-byte signed-coordinate tuples | 0x8007809C; textured-quad packet builder |
| O+8 / P2 | 28-entry relative byte-offset directory | not yet confirmed |

## Overlay address correction: remove the erroneous +8 bias from resource-1 runtime VAs — 2026-12-09

This correction supersedes the earlier resource-1 VA labels for the P1 geometry helper and its caller. The disassembly's offsets are relative to the beginning of `resource1.bin`, and the overlay is loaded at `0x8006BDB8`; no extra 8-byte header bias is applied to instruction addresses.

Direct proof:
- Resource-1 raw offset `0xD034` contains the MIPS instruction `jal 0x7809C`; its absolute runtime target is `0x8007809C).
- Resource-1 raw offset `0xC2E4` is exactly `0xC2E4-0xD034) bytes away from that call's target mapping, and `0x8006BDB8 + 0xC2E4 = 0x8007809C). Raw offset `0xC2E4` begins the P1 geometry helper's stack-frame prologue.
- Within that helper, the `lw P1,4(O)` instruction at raw offset `0xC32C` maps to runtime `0x800780E4), not `0x800780EC).
- The direct caller at raw offset `0xD034` maps to runtime `0x80078DEC), not `0x80078DF4`.

Corrected values:
| Meaning | Earlier incorrect VA | Correct VA |
|---|---:|---:|
| P1 helper entry (raw 0xC2E4) | 0x800780A4 | 0x8007809C |
| P1 pointer load O+4 (raw 0xC32C) | 0x800780EC | 0x800780E4 |
| direct JAL callsite (raw 0xD034) | 0x80078DF4 | 0x80078DEC |

The raw offsets and data-flow conclusions remain unchanged: the helper computes `O=G+0x1A8+0x84*object_index`, loads P1 from `O+4), and parses the first P1 directory entry into 4-byte geometry tuples. Only the absolute runtime VA labels are shifted back by 8 bytes. Future overlay VAs must use `runtime_VA = 0x8006BDB8 + raw_offset` for this image.


## Additional resource-1 candidate triage: two more false leads ruled out for P0/P2 — 2026-12-09

### Candidate A: raw overlay offset 0x15B80 / runtime 0x80081938

- Nine direct JAL callsites in resource1 target raw offset 0x15B80: raw callsites 0x0C164, 0x0D498, 0x102C0, 0x10DD8, 0x10E00, 0x14978, 0x14A24, 0x14D74, 0x14EFC.
- The helper receives a0 as a small geometry descriptor and a2 as a four-byte output pointer. It reads signed bytes at a0+0x2E and a0+0x2F, rounds/scales them, then writes four rectangle-bound bytes at a2+0..a2+3. It tests the resulting bounds against 0x0F and emits a small mode value.
- It does not load the boot object slot base G+0x1A8+0x84*i, nor dereference a slot's O+0/O+4/O+8. Its nine direct callers are in local rectangle/packet setup paths.
- Classification: a small rectangle-bounds helper, **not** a P0/P2 consumer. Do not treat its input descriptor's +0x2E/+0x2F as auxiliary-subtable fields.

### Candidate B: raw overlay offset 0x1A100 / runtime 0x80085EB8

- There is one direct JAL caller, at raw offset 0x02094. The caller initializes a distinct local/heap descriptor at a0:
  - fields +0x04 and +0x08 are set to 0x39;
  - +0x06 is set to 4;
  - +0x0A/+0x0C are set to 0x3C0/0x100;
  - +0x10/+0x12/+0x14 are set to 0x1FF/0x200/0x0F0;
  - other halfwords through +0x2C are explicitly initialized.
  - The delay slot of the JAL stores the global pointer from 0x80066598 to descriptor +0.
- The callee at 0x1A100 saves this pointer, allocates four buffers through allocator helper 0x80013418 using sizes derived from descriptor halfwords +0x04, +0x08 and +0x06, and stores pointers at descriptor +0x30, +0x3C, +0x34; it then creates/stores a fourth helper-managed pointer at +0x38.
- Its companion destructor at raw 0x1A1A0 releases those four pointer fields. The constructor/destructor pair operates on this descriptor-owned heap state. The only caller creates this descriptor inline at raw 0x0200C–0x02098; no boot-slot pointer O is passed.
- Classification: a separate allocator-backed resource-1 internal object, **not** evidence that O+0/O+4/O+8 are read. Keep these fields unrelated unless a further dataflow edge proves aliasing.

### Search boundary updated

The inspected resource-1 candidates now include:
- confirmed P1 geometry consumer at raw 0x0C2E4 / runtime 0x8007809C;
- false-positive static table copy at raw 0x18E94 (base = 0x80097924, not O);
- independent rectangle helper at raw 0x15B80;
- independent allocator-backed descriptor constructor at raw 0x1A100.

No P0/O+0 or P2/O+8 consumer is confirmed by these paths. The current negative result is scoped to the inspected resource-1 functions; continue with boot initialization/callback routing and other overlay images. Do not reopen these three ruled-out candidates without new alias evidence.


## P0 auxiliary subtable: first concrete runtime consumer found in resource 1 — 2026-12-09

### Function and exact slot alias

- Resource-1 raw offset `0xA628` is a function entry; runtime VA is `0x800763E0` using the fixed overlay base `0x8006BDB8`.
- At raw `0xA634` it loads `G=*(0x80066628)` into `$s1`.
- In its per-object loop, raw `0xA7C8` sets `$s16=G), and raw `0xA7F8` forms `$a1 = $s16+0x1A8). The loop advances `$s16` by `0x84` at raw `0xA8F8`; therefore for iteration i, `O=G+0x1A8+0x84*i).
- At raw `0xA854` the instruction `lw $a0,0x1A8($s16)` reads exactly `P0=*(O+0)`. This is a confirmed pointer dereference of the boot object slot's P0 field, not a local descriptor or unrelated offset-0 load.

### Four-way P0 directory selection and consumed bytes

- Raw `0xA804` loads a global halfword from `G+0x5C`; sign-normalization/shift at `0xA810–0xA820` yields a 2-bit phase value. It is combined with object byte `O+0x42` at `0xA804), then masked to `0..3` at `0xA828`.
- Raw `0xA854–0xA860` uses that 0..3 index to load the corresponding halfword offset from the four-entry directory at P0: `offset=P0[phase]`; raw `0xA870` forms `record=P0+offset`.
- The selected subregion is parsed bytewise:
  - `record[0]` is copied to `O+0x44` at `0xA874–0xA884`;
  - if its continuation/count field `O+0x45` is zero, code reads `record[3]`, increments it by 3, then reads `record[that_index]` and extracts its upper bits into `O+0x45` at `0xA898–0xA8C0`;
  - `record[2]` is copied to `O+0x48` at `0xA8C4–0xA8D4`;
  - another byte at `record + O[0x46] + O[0x45]` is read into `O+0x47` at `0xA8D8–0xA8F0`.
- The object loop continues for 32 slots; if the object byte at `O+0x1C6` is below 0x10, this P0 path is skipped. When the path runs, the selected 2-bit phase explicitly chooses one of four P0 subregions.
- A per-object follow-up helper is called from raw `0xA8F0` (`jal 0x73F74`; absolute runtime target `0x80073F74`). Its internal semantic role remains to be traced.

### What this closes and what remains open

- Closed: P0/O+0 is read by resource-1 runtime code; the four relative offsets in the P0 root are directly used as a 0..3 indexed directory, not just a structural coincidence.
- Still open: exact meaning of the phase sources, the record fields O+0x44..O+0x48, and the per-object helper at `0x80073F74`. Do not label these as animation frames/material records until their consumers are proven.
- P2/O+8 remains unconfirmed at this checkpoint; do not infer it from adjacent P0/P1 use.



## P2 auxiliary subtable: first confirmed consumer found in P0 follow-up helper — 2026-12-09

### Exact object-slot dereference and conditional index path

- Resource-1 helper entry is raw offset 0x81BC, runtime VA 0x80073F74 (overlay base 0x8006BDB8 + raw offset). The P0 reader calls this helper with the current boot object-slot pointer O in a0; its prologue saves it in register $s4 ($20).
- At raw 0x81F4 it establishes $s4=O. It also reads P1=*(O+4) at raw 0x8200 (the P1 tuple source used by the same helper).
- It positions a pointer to a 4-byte P1 tuple at raw 0x8620 and reads its fourth signed byte at raw 0x8740 into $a2/$6.
- If tuple byte 3 is less than 0x10, branch at raw 0x8748 skips the P2 lookup. If it is at least 0x10, raw 0x8778 executes lw $3,0x8($20), directly loading P2=*(O+8). Runtime VA of this instruction is 0x80074530.
- It computes the P2 halfword address as P2 + 2*tuple_byte3 - 0x20, then loads the u16 relative offset at raw 0x8784. Since this branch requires tuple_byte3 >= 16, the effective P2 directory index is tuple_byte3-16.
- At raw 0x8788–0x8790 it forms record_ptr = P2 + loaded_u16_offset and passes this pointer in a0, together with a destination/scratch pointer in a1, to helper raw 0x15604 (call instruction raw 0x878C). The downstream record format is not yet established.
- This is the first confirmed runtime consumer of O+8/P2. It shows P2 is selected by P1 tuple byte 3 for variant values >=16 and yields a pointer to a further record/subrecord.

### Relationship to the earlier P0/P1 stages

- P0 reader raw 0xA628 / runtime 0x800763E0 selects one of four P0 subregions and decodes fields into O+0x44..O+0x48.
- It calls helper runtime 0x80073F74 (raw 0x81BC), which reads the P1 tuple directory at O+4 and, for P1 tuple byte-3 values >=16, additionally reads P2 at O+8.
- Therefore the three auxiliary pointers are used as a linked object-description chain in this path: P0 phase selection → P1 geometry tuple processing → conditional P2 subrecord lookup. This is a data-flow relation, not yet a full semantic naming of the contained records.

### Open

1. Inspect helper raw 0x15604 and its callers/callee chain to determine how the P2-selected record is copied or interpreted.
2. Enumerate P1 tuple byte-3 values across all 39 resources and map which values take the P2 branch; bound the actual P2 indices reached.
3. Do not assign semantics such as animation frame, material, or model variant until raw 0x15604 proves its use.


## Correction: P2-selected pointer calls base-EXE helper 0x80015604, not resource1+0x15604

This corrects the target-address interpretation in the preceding P2 checkpoint; the P2 dereference and offset lookup remain valid.

- Resource-1 raw instruction at offset 0x878C is encoded as bytes 81 55 00 0C, i.e. MIPS JAL word 0x0C005581.
- MIPS J-format target uses the high address bits of the calling PC and the 26-bit instruction field shifted left two. Since this overlay executes in the 0x8xxxxxxx address region, the absolute target is base-EXE VA 0x80015604.
- It is **not** a call to resource1 raw offset 0x15604. The bytes located at offset 0x15604 in resource1.bin are a coincidental overlay-local address and must not be used to interpret this call.
- Arguments at the call: a0 is the P2 subrecord pointer formed as P2 + selected_u16_relative_offset; a1 is the destination/scratch pointer held in $s16.
- Therefore the confirmed facts are: tuple byte 3 >= 16 selects P2 directory halfword index byte3-16, the selected u16 is added to P2, and the resulting pointer is passed to the base EXE helper 0x80015604. The helper's actual semantics must be decoded from boot.dis at VA 0x80015604.

The earlier phrase “helper raw 0x15604” is withdrawn and superseded by this correction.


## P2 selected subrecords are compressed 6×24 image payloads — base-EXE decoder resolved — 2026-12-09

### Correct callee and decoder behavior

- Resource-1 raw callsite 0x878C encodes JAL target 0x80015604 in the boot EXE (boot load base 0x80010000, EXE code offset 0x5604). It is not an overlay-local call.
- Base-EXE function 0x80015604 has a real prologue at code offset 0x5604: it reserves 0x6000 bytes of stack workspace, receives source stream in a0 and output pointer in a1, processes a bit-coded input stream, and emits decoded bytes to the supplied output buffer. The implementation uses PS1 scratchpad address 0x1F800000 as part of its working state and returns after the bitstream terminates.
- In the P2 caller, the source pointer is the selected P2 subrecord (P2 + u16 relative offset); the output pointer is the per-upload buffer allocated by the caller. This is a distinct decoder from the LZSS resource loader 0x800153C8; do not identify the P2 codec as the resource-directory LZSS stream solely by the common concept of decompression.

### Decoded bytes are uploaded as 6×24 VRAM images

- Resource-1 raw 0x8754 loads the current upload-slot counter from global G+0x13D8.
- Values must be less than 0x15 (21); otherwise the P2 upload branch is skipped at raw 0x8760.
- Output buffer is computed at raw 0x8764–0x8774 as `G + 0x6E9C + 0x120*counter`. The 0x120 stride is exact: 21 output buffers occupy 21 × 0x120 bytes.
- The P2 directory lookup is at raw 0x8778–0x8790: tuple byte 3 >= 16 loads P2=*(O+8), indexes halfword `tuple_byte3-16`, adds the selected u16 relative offset to P2, then calls the base decoder 0x80015604(source=P2+offset,destination=G+0x6E9C+0x120*counter).
- After the decoder returns, raw 0x87A0–0x87F0 constructs a RECT at stack+0x10 with width 6 and height 24 (halfwords at +0x14/+0x16), computes its destination coordinates from the upload-slot counter, and calls LoadImage wrapper 0x80031348 with the decoded output buffer.
- It increments G+0x13D8 and updates the per-object/stream state before continuing. This demonstrates that P2-selected records are compressed image payloads staged in a bounded 21-slot buffer and uploaded as 6×24 VRAM rectangles.
- The P1→P2 chain is now:
  1. P1 tuple byte 3 below 16: no extra compressed-image upload.
  2. P1 tuple byte 3 at least 16: index P2 directory by byte3-16.
  3. Decode the selected P2 subrecord with base function 0x80015604.
  4. Upload the decoded 6×24 image with 0x80031348.

### Semantic limits

- The decoder's precise token grammar and the graphic pixel encoding are not fully named yet. The evidence supports “bit-coded compressed image payload” and 6×24 upload geometry, not a particular compression brand or color depth.
- The P2 table has 28 offset intervals globally; actual reachable indices from tuple byte 3 still need enumeration across the 39 resource families.


## P1 tuple byte-3 census across all 39 secondary resources — 2026-12-09

### Static dataset coverage

- Re-decompressed and parsed all 39 secondary graphics resources (IDs 0xB0–0xD6) using the P1 roots already recorded for the five auxiliary-layout variants.
- Parsed every P1 directory and every referenced four-byte tuple block, not only the first entry. The combined set contains 2,934 tuples across the 39 resources; all tuple spans remain within P1-to-P2 bounds.
- Signed tuple byte 3 spans values 0x00–0x27 (0–39). Distribution by byte-3 value:
  - 0–15: 2,053 tuples;
  - 16–39: 881 tuples.
- For the helper at resource-1 raw 0x81BC, values below 16 skip P2. Values 16–39 select P2 directory index byte3-16, so the static tuple corpus references indices 0–23.
- The P2 directory has 28 relative-offset intervals (indices 0–27). No P1 tuple in any of the 39 resources references P2 indices 24–27. Treat these four as unused by the currently parsed P1 tuple corpus, not globally unreachable until all alternate/dynamic sources are excluded.
- First directory group (P1 table entry 0) has 163 tuples across the 39 resources and byte-3 values only 0–9; it never takes the P2 branch. The P2-producing values 16–39 occur in later P1 groups.
- The helper selects its P1 group using object field O+0x47: raw 0x8208–0x8220 indexes the P1 directory by that byte, then obtains the tuple count and offset. The P0 reader sets O+0x47 from the selected P0 record at raw 0xA8D8–0xA8F0. Thus the P0 record controls which P1 group is processed; group 0 alone is not representative of the whole P2 path.

### Exact frequency for P2-producing tuple byte values

| tuple byte 3 | P2 index (byte3-16) | Occurrences |
|---:|---:|---:|
| 0x10 | 0 | 39 |
| 0x11 | 1 | 40 |
| 0x12 | 2 | 41 |
| 0x13 | 3 | 42 |
| 0x14 | 4 | 40 |
| 0x15 | 5 | 40 |
| 0x16 | 6 | 39 |
| 0x17 | 7 | 37 |
| 0x18 | 8 | 39 |
| 0x19 | 9 | 39 |
| 0x1A | 10 | 41 |
| 0x1B | 11 | 36 |
| 0x1C | 12 | 37 |
| 0x1D | 13 | 37 |
| 0x1E | 14 | 39 |
| 0x1F | 15 | 39 |
| 0x20 | 16 | 35 |
| 0x21 | 17 | 32 |
| 0x22 | 18 | 33 |
| 0x23 | 19 | 33 |
| 0x24 | 20 | 30 |
| 0x25 | 21 | 30 |
| 0x26 | 22 | 32 |
| 0x27 | 23 | 31 |

- These are static occurrence counts in all tuple directories, not runtime execution counts. The actual selected group depends on the P0-derived O+0x47 value and current object phase.


## P0 initial records mapped to the P1 group index — 2026-12-09

### Exact initialization rule recovered

- Resource-1 P0 consumer raw 0xA628 selects a P0 subregion using the two-bit phase already described above.
- On the initialization branch where object bytes O+0x44 and O+0x45 are both zero, raw 0xA874–0xA884 loads the first P0 subregion byte into O+0x44 and sets O+0x46=0xFE, O+0x45=0.
- Raw 0xA898–0xA8C0 increments O+0x46 by three (byte wrap: 0xFE→1), reads the P0 record byte at index 1, sets O+0x45 = record[1] >> 1, and raw 0xA8C4–0xA8D4 reads record[2] into O+0x48 and decrements O+0x44.
- Raw 0xA8D8–0xA8F0 then computes O+0x47 = record[1 + (record[1] >> 1)] and decrements O+0x45. This byte is the group index subsequently used by the P1 helper at raw 0x8208–0x8220.
- Thus, for the initial zero-state path, the P0 root subregion start determines a P1 directory index via the exact byte formula above.

### Census across 39 P0 payloads

- Evaluated all four P0 subregion starts for all 39 secondary resources: 156 initial P0 records.
- All 156 computed P1 group indices are in bounds for their resource's P1 directory. The observed group-index distribution is:
  - group 0: 109 starts;
  - group 2: 4;
  - group 4: 3;
  - group 6: 1;
  - group 8: 2;
  - group 10: 33;
  - group 15: 4.
- No out-of-bounds group index or truncated P0 record occurred in this corpus.
- Parsing the corresponding P1 groups gives 648 four-byte tuples. Their tuple byte-3 distribution includes 109 entries with values >=16, so these initial P0-selected groups contain actual P2-branch records. The P2 indices used in this subset are:
  `1,3,5,6,7,9,10,11,13,14,15,16,17,19,21,23`.
- This ties initial P0 choices to real P1 groups and the P2-selected compressed-image path. It is scoped to the first-record initialization branch. Later P0 cursor/state updates can select additional P1 groups and are not represented by this 156-record census.

### Open

1. Trace the nonzero O+0x44 / O+0x45 branch and sequential P0 record advancement to enumerate all P1 groups reachable over subsequent updates.
2. Decode P2-selected compressed payloads and compare output size/content against the 6×24 LoadImage rectangle (staging slot size 0x120).
3. Identify the semantic meaning of the P0 phase and P1/P2 tuple bytes only after downstream consumers establish it.


## Correction: P0 initial P1 group index is record[1], not record[1+(record[1]>>1)] — 2026-12-09

The preceding “P0 initial records mapped to P1 groups” section used an incorrect byte-index formula. Its group histogram and derived P2 subset are withdrawn and superseded here.

### Instruction-level correction

- In the zero-initialized P0 branch, raw 0xA898–0xA8C0 computes O+0x45 from P0 record byte 2: it reads record[2] at raw 0xA8B4, shifts right one, and stores the result. It also reads record[3] into O+0x48 at raw 0xA8C8.
- Raw 0xA8D8–0xA8E4 then loads O+0x46 (=1 on the initial path), adds it to the P0 record base, and reads byte 0 at that adjusted pointer. That is exactly P0 record byte 1.
- Raw 0xA8E8 decrements O+0x45; raw 0xA8F0 stores the already-read P0 record byte 1 into O+0x47.
- Therefore the initial P1 directory group index is simply `O+0x47 = P0record[1]`. O+0x45 is a separate countdown/state field derived from P0record[2]>>1; it is not part of the P1 group-index address.
- Supersede the previously recorded formula `P0record[1 + (P0record[1] >> 1)]`. The latter was a mistaken interpretation of the use of O+0x45.

### Recomputed initial P0→P1 census

Using the correct P0record[1] value for all four P0 subregion starts in all 39 secondary resources:

| P1 group index | Initial P0 subregion starts |
|---:|---:|
| 0 | 72 |
| 2 | 1 |
| 4 | 3 |
| 5 | 1 |
| 8 | 3 |
| 9 | 2 |
| 13 | 36 |
| 14 | 2 |
| 15 | 1 |
| 17 | 33 |
| 21 | 2 |

- All 156 initial group indexes are within the P1 directory bounds of their respective resources.
- These selected P1 groups contain 649 four-byte tuples. Only 11 have byte 3 >= 16, and thus enter the P2 branch in helper 0x80073F74.
- Correct P2 index distribution for this initial-record-only subset: index 1 (1 occurrence), 5 (1), 10 (2), 11 (2), 12 (1), 14 (2), 15 (2).
- This is not a full dynamic reachability census: nonzero O+0x44/O+0x45 state and later P0-record advancement remain to be traced.

The earlier distribution (groups 0,2,4,6,8,10,15 and 109 P2-branch tuples) is withdrawn in full.


## Full P0 subregion record stream decoded across all 39 resources — 2026-12-09

This expands and supersedes the earlier census of only the first P0 record from each subregion. All 156 P0 subregions were parsed using their leading count byte and the resource-1 reader's sequential cursor logic.

### Confirmed record grammar from the consumer

For each of the four P0 subregions:

`[record_count:u8][record_count × {p1_group:u8, packed_hold:u8, flags:u8}][optional zero padding]`

- Raw resource-1 reader at 0xA874–0xA884 loads the first P0 subregion byte into object O+0x44 as the number of records remaining.
- The triplet cursor starts at byte offset 1 (the code initializes O+0x46 to 0xFE, then increments by 3 before reading).
- When O+0x45 reaches zero, the next triplet is selected:
  - triplet byte 0 is copied directly to O+0x47 at raw 0xA8E4–0xA8F0; this is the P1 group index;
  - triplet byte 1 is shifted right by one and stored in O+0x45, then decremented once; all observed values are even, so the low bit is zero in this corpus;
  - triplet byte 2 is copied to O+0x48 at raw 0xA8C8–0xA8D4.
- O+0x44 is decremented when a new triplet is entered. This matches the leading record_count: the reader consumes the declared number of three-byte entries and does not parse the trailing pad.
- The P1 group key is therefore exactly triplet[0]. The earlier incorrect expression involving triplet[1] was withdrawn in the immediately preceding correction and remains invalid.

### Exact whole-corpus validation

- All 39 resources × 4 P0 subregions = 156 subregions checked.
- Every subregion's leading count agrees exactly with its number of complete three-byte records.
- 154 subregions end immediately after the final triplet. Two have exactly two trailing zero bytes:
  - resource 0xC5, subregion 3: count 4, four triplets, two zero pad bytes;
  - resource 0xCB, subregion 3: count 7, seven triplets, two zero pad bytes.
- No truncated triplet, nonzero trailing data, invalid P0 boundary, or P1 group index outside that resource's P1 directory was found.
- Total across all 156 subregions: **1,084 three-byte P0 records**.

### Complete P1 group-key distribution from the P0 record stream

| P1 group index | P0 records selecting it |
|---:|---:|
| 0 | 105 |
| 1 | 77 |
| 2 | 79 |
| 3 | 41 |
| 4 | 5 |
| 5 | 74 |
| 6 | 41 |
| 7 | 70 |
| 8 | 40 |
| 9 | 73 |
| 10 | 39 |
| 11 | 75 |
| 12 | 39 |
| 13 | 75 |
| 14 | 76 |
| 15 | 73 |
| 16 | 44 |
| 17 | 38 |
| 18 | 4 |
| 19 | 2 |
| 20 | 4 |
| 21 | 2 |
| 22 | 2 |
| 23 | 2 |
| 24 | 4 |

- All P1 group indices 0–24 occur in the corpus. Index 24 is used only by resources whose P1 directory has at least 25 entries; every individual resource reference is in bounds.
- Triplet byte-1 values across the 1,084 records are 0x02 (34), 0x04 (432), 0x06 (516), 0x08 (18), and 0x0A (84). Triplet byte 2 is zero in all 1,084 records. These observations are recorded as byte facts; semantic labels such as frame delay or render flag are not assigned yet.

### Full P0→P1→P2 selection coverage

- Expanding each selected P1 group for every P0 triplet occurrence (retaining repeated references) yields **4,510 P1 geometry tuples**.
- Of those, **1,318 tuples** have P1 tuple byte 3 >= 16 and therefore enter the P2 compressed-image lookup.
- P2 directory indices selected by these tuples cover **all 24 indices 0–23**. No tuple in this fully selected corpus references P2 indices 24–27.
- P2 index occurrence counts, retaining repeated group selections: 0=74, 1=38, 2=75, 3=38, 4=74, 5=38, 6=72, 7=36, 8=78, 9=47, 10=77, 11=40, 12=77, 13=44, 14=76, 15=43, 16=69, 17=35, 18=68, 19=36, 20=60, 21=30, 22=62, 23=31.
- This is static corpus coverage with multiplicity; it is not a runtime frequency/timing profile. Actual execution depends on object state and the P0 phase selected at runtime.

### Interpretation boundary

P0 is now proven to be a four-way directory of counted sequences of three-byte records. Each record selects a P1 group and carries two additional per-object bytes. The exact high-level meaning of those bytes and the visual semantics of the P2 images remain open. The two trailing zero bytes are padding/unused tail after the declared count; do not treat them as extra P0 records.


## Base-EXE P2 image codec reconstructed and validated against all 1,092 subrecords — 2026-12-09

### Bitstream and dictionary format from boot function 0x80015604

- Base-EXE function entry VA 0x80015604 (PS-X EXE load base 0x80010000; code offset 0x5604) receives compressed source in a0 and output destination in a1.
- The function reads input as little-endian 32-bit words, tests bits from mask 0x80000000 downward, and shifts the bit mask right. Therefore each 32-bit word is consumed most-significant bit first; source words are loaded by aligned MIPS `lw` operations.
- Initial code width is 9 bits. The initial next-dictionary code is 0x103 (259); codes 0x000–0x0FF are literal byte values.
- Control codes:
  - 0x100: end of stream;
  - 0x101: increase code width by one bit (the width mask is shifted left);
  - 0x102: reset dictionary and restore 9-bit width / next code 0x103.
- Ordinary codes index an LZW-style prefix/suffix dictionary. The decoded phrase is emitted to a reverse scratch area, then copied in forward order to the caller's output buffer. New entries are formed from the previous phrase plus the first byte of the current phrase. A code equal to the next free dictionary index uses the standard previous-phrase-plus-first-byte special case.
- The function reserves 0x6000 bytes of stack working space and uses scratchpad RAM beginning at 0x1F800000 for its compact phrase/working state. It is distinct from the resource-directory LZSS decoder at 0x800153C8.
- The P2 stream family does not use a reset or width-increase command in any of the 1,092 tested records; all observed codes in this family are 9 bits. The general decoder still has both control paths.

### Exact end-to-end output validation

- All 39 secondary resources contain a P2 directory with 28 valid data intervals. (The following halfword is the terminal P2-region size; a final zero terminates the offset directory.)
- Each interval is passed to 0x80015604 when referenced by a P1 tuple whose byte 3 is at least 16.
- Full offline decode of all 39 × 28 = **1,092** P2 intervals produced exactly **0x120 (288) bytes per interval**. There were zero malformed codewords, zero premature input exhaustion, and zero output-size mismatches.
- The compressed interval sizes across this complete set range from 0x20 (32) to 0xD4 (212) bytes. All 1,092 output lengths are exactly 0x120.
- This matches the caller's staging allocation and VRAM upload precisely:
  - destination = G + 0x6E9C + 0x120*counter;
  - counter must be < 0x15 (21);
  - LoadImage RECT is width 6, height 24;
  - 6 × 24 × 2 bytes/pixel = 288 = 0x120 bytes.
- Therefore the P2 payload is a compressed image block transferred as a 6×24 VRAM-word rectangle. LoadImage width counts 16-bit VRAM words, not texture texels; the byte count proves 6 halfwords ×24 scanlines = 0x120 bytes, but does not prove a 16bpp texture.
- Example: resource 0xB0, P2 index 0, compressed bytes 188, expands to 288 bytes; all 28 P2 records in that resource and all 28 in each of the other 38 resources pass the same exact-size check.

### Interpretation boundary

- The evidence establishes 16-bit VRAM transfer words accepted by LoadImage; it does not establish texture texel depth/TPF, CBA/CLUT source, image names, object identities, or palette relationships.
- The earlier 16×1 strip plus 16 6×24 uploads in the common graphics section are a separate upload path. Do not equate the P2 images with the 16 6×24 blocks until the VRAM coordinate formulas/ordinals prove their placement relationship.


## P2 decoded-image VRAM atlas coordinates recovered — 2026-12-09

### Per-upload ordinal is distinct from the P2 directory index

- At resource-1 raw 0x8754, helper 0x80073F74 reads the global P2 upload counter from G+0x13D8 into s1.
- The P2 upload path is allowed only while counter < 0x15 (21); raw 0x875C–0x8760 branches around decompression/LoadImage when the counter is >=21.
- Output staging address is computed at raw 0x8764–0x8774:
  `G + 0x6E9C + 0x120*counter`.
  The arithmetic is `(counter*9)<<5 = counter*0x120`.
- The selected P2 subrecord index remains `P1_tuple_byte3-16`; it chooses a compressed stream inside this object's P2 directory. It does **not** determine the VRAM coordinate directly. The independent global counter assigns the next upload slot/atlas ordinal.
- After 0x80015604 returns, raw 0x8794–0x87E8 calculates destination coordinates from the counter:
  - quotient `row = floor(counter/6)` via the 0x66666667 multiply-high sequence;
  - remainder `column = counter - 6*row`;
  - RECT.x = `0x1C0 + 6*column` (raw 0x87B8–0x87D8);
  - RECT.y = `0x100 + 24*row` (raw 0x87DC–0x87E8).
- RECT width=6 and height=24 were set earlier at raw 0x8228–0x8230. The call at raw 0x87EC submits this RECT and the decoded 0x120-byte buffer to base-EXE LoadImage wrapper 0x80031348.
- Counter increments after the upload at raw 0x87F4–0x87FC and is written back to G+0x13D8.
- Thus the slots tile a 6-column grid:
  - X starts: 0x1C0, 0x1C6, 0x1CC, 0x1D2, 0x1D8, 0x1DE;
  - Y starts: 0x100, 0x118, 0x130, 0x148 for rows 0–3;
  - allocated capacity: 21 images (three complete rows plus three cells of row four), covering a 36×96 VRAM rectangle beginning at (0x1C0,0x100).
- The ordinal is global to the current initialization pass and can differ from both the resource-local P2 index (0–27) and object-slot index. The P2 directory selects image content; G+0x13D8 controls its VRAM atlas cell.

### What is now closed

- Closed: P2 compressed stream grammar, output size (0x120), 6×24 VRAM-word transfer rectangle, staging slot stride, VRAM atlas origin, row/column formula, and the 21-upload guard. P2 texture TPF/texel depth remains open.
- Still open: exact mapping between this P2 atlas and the separate root image section's 16×1 + 16×6×24 uploads, and the visual identity/semantics of individual images. Do not equate the two paths by rectangle size alone.


## Root 16x1 + 16-tile image upload atlas compared against the separate P2 atlas — 2026-12-09

### Root image uploader and ordinal provenance

- The root image-section uploader is resource-1 raw offset `0x8068`, runtime VA `0x80073E20` (overlay load base `0x8006BDB8`). The caller is boot EXE VA `0x8001834C`.
- Boot initializer starts the unique-secondary-resource ordinal `$s5=0` at boot raw offset `0x81C0` / VA `0x800181C0`. It passes `$s5` as argument `a1` to `0x80073E20` at `0x80018344). It increments the ordinal only when a new secondary resource ID is loaded, at boot raw `0x83CC` / VA `0x800183CC`; duplicate object references reuse the existing ordinal. The initializer's local object list is bounded to 32 entries (`sltiu ...,0x20` at boot raw `0x83DC`).
- Root image section is `expanded_buffer+0x0C). Its first `0x20) bytes are uploaded as one `16x1` rectangle; the following `16*0x120=0x1200) bytes are uploaded as 16 consecutive `6x24` blocks. Each block is 288 bytes, matching 6×24 16-bit transfer words.
- The 16×1 rectangle is not labelled as a palette here. It contains 16 16-bit words, but no consumer evidence proves it is a CLUT or palette.

### Exact root-image RECT formulas from the MIPS arithmetic

Let `N` be the unique-resource ordinal passed in `a1`.

**Initial 16×1 strip** (overlay raw `0x80A8–0x80F0`, LoadImage call at `0x80F0` / runtime `0x80073EA8`):

```text
q12 = floor(N / 12)
RECT = {
  x = 0x2C0 + 16*(N - 12*q12),
  y = 0x0F0 + q12,
  w = 16,
  h = 1
}
```

This lays 12 strips per row, at `y=0xF0+row`. For the 39 possible secondary IDs in the static corpus, rows are `0xF0–0xF3`.

**Sixteen 6×24 blocks** (overlay raw `0x8100–0x8190`, repeated LoadImage call at `0x817C` / runtime `0x80073F34`):

```text
q6 = floor(N / 6)
r6 = N - 6*q6
for k in 0..15:
    z = 16*r6 + k
    column = z % 10
    row = floor(z / 10)
    RECT.x = 0x2C0 + 64*q6 + 6*column
    RECT.y = 24*row
    RECT.w = 6
    RECT.h = 24
    source = image_section + 0x20 + 0x120*k
```

- The quotient/remainder operations are directly visible in the multiply-high sequences: `0x2AAAAAAB` for the divide-by-12/divide-by-6 quotient, then `0x66666667` for the divide-by-10 row/column decomposition.
- Each six-ordinal band (`q6`) spans 10 columns of 6 pixels (60 used pixels, 4 pixels gap before the next 64-pixel band) and up to 10 rows of 24 pixels. The 16 tiles for one ordinal occupy 16 consecutive cells in that 10-column band.
- The boot initializer can process at most 32 object-list entries in one pass, so an individual pass has at most 32 unique ordinals (0–31); the 39 IDs are the static corpus across possible objects, not a claim that all 39 are loaded in one pass.
- For ordinals 30–31, the raw computed X starts enter the `0x400) band. The RECT is passed to the PSYQ/graphics `LoadImage` wrapper without masking in this overlay helper. Exact hardware/library handling of X bits beyond `0x3FF` is not inferred here; retain that as an open command-packing detail.

### Comparison with the P2 image atlas

P2 upload placement remains driven by its independent global counter `G+0x13D8` (guarded to 0–20), not the root-resource ordinal:

```text
P2 RECT = {
  x = 0x1C0 + 6*(counter % 6),
  y = 0x100 + 24*floor(counter / 6),
  w = 6,
  h = 24
}
```

- P2 atlas bound: `x=[0x1C0,0x1E4)`, `y=[0x100,0x160)` (21 occupied cells in a 6-column layout).
- Root 16×24 image blocks use `y=[0,0xF0)`; the root 16×1 strips use `y=[0xF0,0xF4)`. Thus the nominal programmed rectangles of the two upload paths do not overlap vertically; their X regions are also distinct for the in-range bands.
- Both paths upload 288-byte 6×24 payloads, but they are different source collections, use different selection indices, counters and RECT formulas. Same dimensions alone did not establish equivalence.

### Byte-for-byte source comparison across the full corpus

- Decoded all 39 root image sections: `39*16=624` raw 6×24 blocks, each `0x120) bytes. These contain 512 unique byte sequences.
- Independently decoded all 1,092 P2 intervals: each output is `0x120) bytes; these contain 716 unique byte sequences.
- Exact byte equality across the two collections produced **one shared unique payload**:
  - root image section: resource `0xC8`, tile index 13;
  - P2 data: resource `0xC8`, P2 indices 21, 23, 26 and 27 (four occurrences of that same payload).
- SHA-256 of that shared 288-byte payload: `0ec9d0b0be6020eb2eb68df77a895341ee89e72d3f9ff89812aaf4f37b9385cb`.
- This exact comparison supports the conclusion that the root section and P2 are separate upload/data families with one reused image payload in the static corpus. It does not assign visual asset names or semantic roles to either image set.

### Closed / open

Closed: root image RECT arithmetic, ordinal source/increment behavior, P2-vs-root nominal atlas separation, and full byte-level comparison.

Open: inspect how the graphics library packs RECT X values for ordinals 30–31; identify the role of the 16×1 strip from an actual consumer; identify visual object names only after matching rendered assets/geometry.


## P0 triplet repeat count/XOR field and base LoadImage dispatch boundary — 2026-12-09

### P0 triplet byte 1 is the P1-helper repeat count encoding

Resource-1 P0 reader raw offsets 0xA888–0xA8F0:
- When object field O+0x45 is nonzero, the parser skips loading a new P0 triplet and proceeds directly to the P1/P2 helper call at raw 0xA8F0.
- When O+0x45 is zero, it advances P0 cursor O+0x46 by 3, reads the next triplet byte 1 at raw 0xA8B4, shifts it right by one at 0xA8BC, and stores the result in O+0x45 at 0xA8C0.
- Before calling helper raw 0x81BC / runtime VA 0x80073F74, it decrements O+0x45 at 0xA8E8–0xA8EC. The helper is called on both the newly selected record and subsequent repeat updates.
- Therefore byte1 encodes the number of P1-helper passes as byte1 >> 1 for the current P0 triplet: the initial pass happens immediately, and the remaining countdown causes the subsequent passes before another P0 triplet is consumed. In the static corpus all byte1 values are even, so the low bit carries no observed information.
- Observed byte1 counts across 1,084 records: 0x02=34, 0x04=432, 0x06=516, 0x08=18, 0x0A=84; corresponding helper pass counts are 1,2,3,4,5. Do not call this a frame duration or animation delay without higher-level scheduling proof.

### P0 triplet byte 2 is an XOR modifier consumed by P1 geometry helper

- P0 parser reads triplet byte 2 at raw 0xA8C8 and stores it in object slot O+0x48 at raw 0xA8D4.
- P1/P2 helper raw 0x81BC reads object byte O+0x49 at raw 0x8310 and O+0x48 at raw 0x8340, XORs them at raw 0x8348, and saves the result for subsequent per-tuple branch/geometry processing.
- Thus P0 triplet byte 2 is not unused padding: it acts as an XOR modifier on the per-object flag byte O+0x49 in the helper. Across all 1,084 P0 triplets in the 39-resource static corpus, byte 2 is zero, so it leaves O+0x49 unchanged for every currently observed resource record.
- Keep the field semantically unnamed beyond the proven XOR-modifier role; byte-level evidence does not establish a named animation/material meaning.

### Base EXE LoadImage wrapper leaves RECT coordinates to a runtime callback

- Resource-1 helper 0x80073E20 calls base-EXE VA 0x80031348 (boot image offset 0x21348) with a0=RECT*, a1=image_data*.
- Wrapper 0x80031348 stores these pointers unchanged in s0/s1, calls 0x80031104 at boot offset 0x21368 with a static descriptor pointer 0x80011E68 and the original RECT pointer, then loads an indirect function pointer from global dispatch structure at 0x8005C26C+8. The dispatch context is loaded from 0x8005C26C+0x20; the original RECT pointer is passed as a1 and the image data pointer as a3 to the indirect callback.
- No coordinate mask such as andi x,0x3FF, saturation, or wrap is present in wrapper 0x80031348. The routine forwards the original RECT pointer to the runtime callback.
- 0x80031104 performs a mode-dependent bounds/rectangle check against a runtime state structure and may branch to its failure/error path; it does not rewrite the caller's RECT in the inspected instructions. The current callback pointer and its implementation were not resolved from the static boot image.
- Consequently, root ordinals 30–31 produce mathematical RECT X values in/above the 0x400 band, and the static wrapper contains no explicit X mask. Whether the runtime callback rejects, masks, wraps or otherwise handles those coordinates remains Open. Do not claim that such uploads succeed or wrap.

### Open

1. Resolve initialization and target of the indirect LoadImage callback at global structure 0x8005C26C+8; determine actual behavior for root ordinal 30–31.
2. Identify the semantic role of P0 triplet byte1/repeat count and byte2/XOR modifier from a caller/state context; do not overname the fields.
3. Continue tracing O+0/P0 subregions and O+8/P2 records to object/update consumers; current helper confirms the linked P0→P1→P2 chain.



## LoadImage RECT validator uses static EXE diagnostic callback and global bounds block

**Confirmed address correction and static data**

- In `0x80031104`, `lui a0,0x8006; addiu a0,-0x3D8A` forms **`0x8005C276`**, not an address in the `0x8006xxxx` segment. This is the global RECT-validation mode byte.
- The same validator reads max-width at `0x8005C278` and max-height at `0x8005C27A`; these are also the maxima used by the final LoadImage handler `0x80032940).
- On its error path, `lui v0,0x8006; lw v0,-0x3D90(v0)` loads the diagnostic callback pointer from **`0x8005C270`**.
- The original PS-X EXE static data at file offset `0x4CA70` (VA `0x8005C270`) contains the fixed pointer **`0x80030310`**. Adjacent static words: `0x8005C26C = 0x8005C22C` (LoadImage dispatch-structure pointer); `0x8005C274 = 0`; `0x8005C278 = 0); `0x8005C27C = 0` at file load before runtime initialization.
- Thus this validator does not call an unknown dynamically registered logger; its static callback target is the EXE function at `0x80030310`. The current global mode/maxima still require runtime initialization tracing before deciding whether the ID9/ID10 RECTs take the error path.

**Confirmed checks in mode 1**

When byte `[0x8005C276]` equals 1, the validator accepts only if:
- `RECT.w > 0`, `RECT.h > 0`;
- `RECT.x >= 0`, `RECT.y >= 0`;
- `RECT.x + RECT.w <= *(s16*)0x8005C278`;
- `RECT.y + RECT.h <= *(s16*)0x8005C27A`.

On failure it invokes `0x80030310` first with the diagnostic string at `0x80011E2C` and the literal operation label at `0x80011E68` ("LoadImage"); it then invokes the same callback with the formatted coordinate string at `0x80011E38` and RECT values. Mode 2 takes a separate diagnostic path using `0x80011E4C`; other modes skip this validator logic.



## ID9/ID10 startup LoadImage calls occur while RECT validation mode remains zero

**Confirmed call order**

- Conditional reload routine `0x80012BE4` calls `0x80030D20` at `0x80012BF4). This initializes/clears the LoadImage state block, leaving mode byte `0x8005C276=0).
- Before the resource loads, `0x80012BE4` calls `0x80031220` at `0x80012C20` and `0x8003109C` at `0x80012C28). The former invokes RECT validation `0x80031104` then the LoadImage dispatch; the latter reads the current mode and calls the static dispatch-structure method at `0x8005C22C+0x3C = 0x80033570`. Neither writes the mode byte.
- The routine then calls `0x8001464C`, its CD/setup helpers, and `0x80017070` at `0x80012D40`.
- `0x80017070` calls `0x80016E6C`. In `0x80016E6C), ID9 is raw-loaded at `0x80016FD4` and passed to `0x80013560` at `0x80016FDC`; ID10 is raw-loaded at `0x80016FF0` and passed to `0x80013560` at `0x80016FF8`. Both parsers invoke `0x80031348), which invokes `0x80031104` before queueing each LoadImage RECT.
- `0x80016E6C` invokes `0x8003109C` between resource operations; that helper checks mode but does not store to `0x8005C276). The static target it calls (`0x80033570)) also has no write to the mode field in its full body.
- The only identified code function that writes the mode byte is `0x80030E94` (`sb a0,0(v1)` where `v1=0x8005C276`). A full aligned direct-JAL scan of the original EXE found no direct caller of `0x80030E94`; a raw aligned-word scan found no static literal pointer to that function address.
- After `0x80017070` returns, `0x80012BE4` calls `0x80030D20` again at `0x80012D48`, so the second initialization occurs after ID9/ID10 were already processed.

**Conclusion scoped to this startup sequence**

For ID9 and ID10 in this `0x80012BE4 → 0x80017070 → 0x80016E6C` path, `0x8005C276` remains zero from the pre-load `0x80030D20` initialization through both calls to `0x80031104). Consequently, the validator bypasses both its mode-1 coordinate/bounds checks and mode-2 diagnostic path for these startup RECTs. The final LoadImage handler `0x80032940` still applies its independent width/height clamp against `0x8005C278/0x8005C27A`; that separate behavior is not disabled by mode 0.

**Boundary:** this does not prove that every later use of IDs9/10, or every other caller of `0x80013560`, runs with mode 0. The setter `0x80030E94` may be reached through an unobserved computed/indirect path outside the traced startup sequence.

## LoadImage mode/bounds initializer: initial validator mode is zero

**Confirmed from the original boot EXE**

- Boot routine `0x80030D20` forms state-block base `S=0x8005C274) at `0x80030D88–0x80030D8C`.
- At `0x80030D90–0x80030D9C`, it calls `0x80033D04(S,0,0x80)`. The callee writes byte `a1) across `a2) bytes, so this clears `0x8005C274..0x8005C2F3` inclusive.
- It then calls backend method `0x80042130`, calls `0x80033420` with the requested display argument, and stores the returned mode/index byte at `S+0` = `0x8005C274` (`0x80030DCC)).
- The next byte `S+1) is set to 1 at `0x80030DD8`.
- It looks up two halfwords from tables indexed by that returned value and stores them at `S+4) and `S+6`: maximum width at `0x8005C278`, maximum height at `0x8005C27A` (`0x80030DE0–0x80030E10)).
- The RECT validation mode byte at `0x8005C276) is not overwritten after the 0x80-byte clear in this function; it is therefore **zero immediately after this initializer**. In `0x80031104`, mode 1 selects the strict bounds/positive-size tests and mode 2 selects the alternate diagnostic path; mode 0 falls through to return without either branch.

**Boundary**

- This establishes the state immediately after `0x80030D20), not the value after all later display-mode operations. Other code can change `0x8005C276); its later writers and the call order relative to startup resources 9/10 remain Open.
- Do not infer the ID9/ID10 error-path outcome from this initial zero alone.

## LoadImage indirect callback chain resolved to two static EXE handlers — 2026-12-09

- The global dispatch pointer read by base wrapper 0x80031348 is stored at boot-EXE VA 0x8005C26C. The original executable bytes at file offset 0x4CA6C contain pointer 0x8005C22C, so this is a pointer to a static dispatch structure, not the function pointer itself.
- At structure base 0x8005C22C:
  - +0x08 contains 0x80032F10;
  - +0x20 contains 0x80032940.
  The values are present in the supplied PS-X EXE data (file offsets 0x4CA34 and 0x4CA4C respectively).
- Base wrapper 0x80031348 loads the structure pointer from global 0x8005C26C, loads callback 0x80032F10 from +8, loads handler/context 0x80032940 from +0x20, and invokes 0x80032F10 with a0=0x80032940, a1=original RECT*, a2=8, a3=image data pointer.
- Handler 0x80032F10 begins at boot image offset 0x22F10. It stores a0 in s3, RECT* in s0, image data in s2, performs queue preparation through 0x800336AC, waits for the transfer queue to become available, then calls the saved s3 pointer indirectly with a0=RECT* and a1=image data. In this routine the RECT pointer is passed through unchanged; no X mask or coordinate rewrite appears before the indirect call.
- Thus the previously unresolved callback is an EXE-resident scheduler/queue wrapper, and the next concrete target is the statically referenced handler 0x80032940. This does not yet resolve how the final handler packs RECT.x into the GPU command.

### Open

1. Disassemble base-EXE handler 0x80032940 and its helpers; track RECT x/y/w/h down to the GPU command/DMA parameter stores.
2. Determine how command packing handles X values 0x400 and above for root upload ordinals 30–31; do not infer wrap from the 10-bit GPU field alone.


## Final LoadImage handler confirms hardware X wrap for root ordinals 30–31 — 2026-12-09

### Base handler and direct GPU-port writes

- The final handler is boot-EXE VA 0x80032940 (code offset 0x22940), reached through the dispatch structure 0x8005C22C+0x20. It receives a0=RECT* and a1=image-data pointer from scheduler 0x80032F10.
- It reads RECT.w at +4 and RECT.h at +6 (raw 0x2296C and 0x229A8), compares them to runtime maxima at global halfwords 0x8005C278 and 0x8005C27A, and may clamp/write back only those size fields (stores at raw 0x229B4 and 0x229F4). The x/y coordinate word at RECT+0 is not clamped in this path.
- It emits the CPU→VRAM transfer command, then at boot raw 0x22ABC loads the original 32-bit word RECT[0] (packed x/y) and stores it directly to the GPU data port obtained from global pointer slot 0x8005C378. It next reads RECT+4 (possibly clamped w/h) and writes that word directly to the same port at raw 0x22AD8. There is no software ANDI/mask of the x field between RECT input and GP0 write.
- Therefore the complete game-side chain now resolves: resource-1 formula writes X into RECT; wrapper 0x80031348 forwards the RECT; queue handler 0x80032F10 forwards it unchanged; final handler 0x80032940 writes RECT.x/y unchanged into the GP0 CPU-to-VRAM transfer stream.

### Hardware field width determines the result

- PS1 GP0 CPU→VRAM blit uses a packed destination coordinate word. X is masked to 10 bits (Xpos AND 0x3FF), Y is masked independently to 9 bits (Ypos AND 0x1FF); X overflow does not carry into Y. This is specified in the PSX GPU memory-transfer command documentation (PSX-SPX).
- Thus raw X values 0x400–0x43C produced by root ordinals 30–31 are interpreted by the GPU as X=0x000–0x03C. The Y halfword remains the separately computed RECT.y; there is no X→Y carry.
- Root ordinal 30: 16 images start at X values 0x400, 0x406, …, 0x436; hardware interprets these as 0x000, 0x006, …, 0x036. Their Y rows remain 0 and 24.
- Root ordinal 31: the 16 raw X values range from 0x400 through 0x436 in the order dictated by z=16*r+k; hardware maps them to 0x000–0x036 while keeping the helper's independently calculated Y rows (24, 48, 72). These two ordinals therefore upload into the leftmost 60-pixel VRAM band, not into a new X band beyond the 1024-pixel boundary.
- This confirms hardware wrap for these coordinates, not a software clamp. Whether the resulting left-edge uploads are intended, unused, or overwritten later is a separate content/lifecycle question.

### Superseded open items

- Supersede the preceding statement that the final callback's X handling was unknown. The callback chain and final GP0 write are now located.
- The narrower question “does the game mask X in software?” is answered: no, not in 0x80032940. The GPU's fixed 10-bit X field supplies the wrap.

### Sources

- PSX-SPX, “GPU Memory Transfer Commands”: https://psx-spx.consoledev.net/dev/ps1/gpu/memory-transfer-commands/ (GP0 CPU-to-VRAM coordinate layout, 10-bit X/9-bit Y masking, and no carry between axes).


## Root image strip definitively identified as the per-resource 4bpp CLUT — 2026-12-09

### The object renderer writes standard FT4 CBA and TPAGE fields

Resource-1 P1 geometry helper entry is raw offset 0xC2E4 (runtime 0x8007809C). In the FT4 packet-construction loop:
- At raw 0xC394 it sets `$18 = packet_base + 6` (`$20` is the FT4 packet base).
- At raw 0xC4C4 it stores the computed 16-bit value to `0x8($18)`, which is packet offset +0x0E: the standard FT4 CBA/CLUT field.
- At raw 0xC47C it stores the computed 16-bit value to `0x10($18)`, which is packet offset +0x16: the standard FT4 TPAGE/TPage field.
- The packet's GP0 code is set to 0x2C by base helper 0x80033E30 (boot offset 0x23E30), confirming the textured four-vertex polygon/FT4 packet path.

### CBA calculation exactly matches the uploaded 16×1 strip

Let N be the unique-secondary-resource ordinal in object slot O+0x14.

The MIPS sequence at raw 0xC480–0xC4C4 calculates:
- `q12 = floor(N/12)` using reciprocal multiply by 0xAAAAAAAB and shift 3;
- `r12 = N - 12*q12`;
- `clut_x_words = (0x2C0 + 16*r12)/16 = 44 + r12`;
- `clut_y = 0xF0 + q12`;
- `CBA = (clut_y << 6) | clut_x_words`.

This is the PS1 CBA encoding: CLUT X in units of 16 VRAM halfwords in bits 0–5, CLUT Y in bits 6–14. The calculated coordinates exactly equal the root image-section's first LoadImage rectangle for the same ordinal N:
`x = 0x2C0 + 16*(N mod 12), y = 0xF0 + floor(N/12), w=16, h=1`.

The match is not approximate: the renderer builds the FT4 CBA from the same N and the same X/Y formula used by the image uploader. Therefore the 16×1 strip is conclusively the 16-entry CLUT for that resource's textured polygons, not an unknown lookup strip.

### TPAGE calculation establishes 4bpp root textures

The MIPS sequence at raw 0xC454–0xC47C calculates:
- `q6 = floor(N/6)`;
- `TBX = (0x2C0 + 64*q6)/64 = 11 + q6`;
- stores `TPAGE = TBX` in packet +0x16.

The value contains only TBX bits (0–3); TBY (bit 4), ABR (bits 5–6), and TPF (bits 7–8) are zero in this path. PS1 TPage TPF=0 means 4-bit indexed texture. Its page X base in VRAM is `64*TBX = 0x2C0 + 64*q6`, exactly the six-ordinal band used by the root 6×24 tile uploader. Page Y base is zero.

Each uploaded root tile is 6 VRAM halfwords wide by 24 rows. At 4bpp, each 16-bit VRAM halfword carries four 4-bit texels, so the logical tile is 24×24 texels, with 16 possible palette indices resolved by the ordinal's 16-entry CLUT. The 0x120-byte source size is 6×24×2 VRAM bytes and remains consistent with that storage representation.

### Scope boundary: do not automatically apply 4bpp to P2

- This proof comes from the root P1/FT4 path and its TPAGE/CBA fields for tuple byte3 < 16.
- The P2 upload path is selected when tuple byte3 >= 16 and follows a different branch before the CBA/TPAGE calculations above. Although P2 records also expand to 0x120-byte 6×24 LoadImage payloads, that size alone does not establish their color depth or CLUT. P2 format must be determined from the P2 draw path/packet state separately.

### Sources

- PSX-SPX GPU rendering attributes specifies CBA CLX as X/16 and CLY as Y, and TPage TPF bits 7–8 as 0=4bpp, 1=8bpp, 2=15bpp: https://psx-spx.consoledev.net/dev/ps1/gpu/rendering-attributes/ .
- PSX-SPX VRAM documentation specifies a 16×1 CLUT for 4bpp textures and four 4-bit texel indices per 16-bit word: https://psx-spx.consoledev.net/dev/ps1/gpu/video-memory-vram/ .


## P2 tuple branch bypasses the root CBA/TPAGE stores — 2026-12-09

- In the FT4 packet builder at resource-1 raw entry 0xC2E4 (runtime VA 0x8007809C), tuple byte 3 is loaded at raw 0xC440 into `$6`.
- The comparison at raw 0xC448 (`slti $2,$6,0x10`) and branch at 0xC44C (`beqz $2,0xC500`) split root and P2 tuple cases.
- For byte3 < 16, the fall-through performs the root texture-page calculation and writes TPAGE at raw 0xC47C (packet+0x16), then calculates/writes CBA at raw 0xC4C4 (packet+0x0E).
- For byte3 >= 16, execution jumps directly to raw 0xC500. It bypasses both the TPAGE store at 0xC47C and the CBA store at 0xC4C4, and proceeds through the common UV/quad-coordinate calculation and FT4 packet emission.
- Therefore the previously proven root CBA/TPAGE formula does not describe the P2 tuple branch. This helper itself does not assign a new CBA or TPAGE for the P2 case. It does **not** prove those packet fields are zero or uninitialized: an earlier template/setup path may have populated them, and that packet-state producer remains to be found.
- This is a scoped negative result from the full function body, not a claim that the P2 branch is untextured or uses a particular pixel depth.

### Open

1. Trace packet memory at the helper's a3 destination and determine who initializes packet+0x0E (CBA) and packet+0x16 (TPAGE) for tuples with byte3 >= 16.
2. Follow the P2 upload atlas and draw packet together to determine P2's TPF, CLUT and texture-page base independently from the root path.


## P2 FT4 output buffer selection is a two-bank toggle — CBA/TPAGE producer still unresolved — 2026-12-09

### Confirmed buffer selector

- Resource-1 initializer function beginning at raw 0xC7D4 (overlay base 0x8006BDB8) calls boot-EXE helper 0x80034450 at raw 0xCA7C. This helper is a getter: it returns signed halfword at boot RAM VA 0x8006819C.
- Boot setup routine at VA 0x80033F00 (raw 0x23F00) explicitly resets 0x8006819C to zero at instruction 0x80033F44.
- Boot toggle path at VA 0x80034600–0x80034678 reads the current value at 0x8006819C and stores `current < 1` back at 0x80034678. This toggles the selector between 0 and 1; it is not an unbounded allocation index.
- Caller at resource-1 raw 0xCFFC–0xD020 computes:
  `packet_bank_base = sp + 0xD38 + 0x140*selector`.
  Since selector is 0/1, the two packet-bank bases are:
  - bank 0: `sp+0xD38`;
  - bank 1: `sp+0xE78`.
- The P1/FT4 helper call is at resource-1 raw 0xD034 (runtime VA 0x80078DEC); it receives the selected bank pointer in `a3`. Inside helper raw 0xC2E4, each emitted combined packet advances by 0x28 bytes at raw 0xC590. One bank is exactly eight packets: 0x140 / 0x28 = 8.
- The per-bank pointer is selected by a 0/1 toggle. This is consistent with a double-buffered packet staging area. Do not label it a frame number or a resource ordinal.

### CBA/TPAGE state on the P2 tuple branch

- Combined packet command initialization at base helper 0x80033E30 sets only byte +3 to 0x09 and byte +7 to 0x2C. It does not initialize the CBA halfword at combined-packet +0x0E or TPAGE at +0x16.
- In the P1 helper raw 0xC2E4, tuple byte3 < 16 writes root CBA at raw 0xC4C4 and root TPAGE at raw 0xC47C. Tuple byte3 >= 16 branches to raw 0xC500 and bypasses both stores.
- The caller's bank-base arithmetic contains no store to packet-relative +0x0E or +0x16 before the helper call. The P2 branch therefore leaves those fields untouched by both this caller and the common command-header initializer.
- Because two banks are alternated and stack memory is reused, an earlier use may leave bytes in those positions. Static evidence here does **not** show whether the P2 branch relies on retained packet contents, a separate writer not yet found, or another runtime initialization path. Do not call the fields zero/uninitialized or assign P2's TPF yet.

### Next proof target

1. Trace the full lifetime of the two packet banks and determine whether any prior writer populates +0x0E/+0x16 for the same packet slots before the P2 branch.
2. Follow the toggle/reset call path around 0x80034600 and the overlay's invocation cadence; keep the label "two-bank selector" until its lifecycle is established.
3. Once the actual P2 TPAGE/CBA source is found, compute TPF and VRAM page/CLUT independently from the root 4bpp path.


## Boot caller address correction — preserve .text offsets, correct runtime VAs

The direct-call census and stack-frame sizes were right, but the caller addresses were reported as if the `.text` offsets were runtime VAs. The original boot disassembly labels show the required +`0x80010000` image base:

- Caller function `.text+0x18F2C` is runtime VA **`0x80028F2C`**; its prologue allocates 0x60 bytes.
- The direct JAL is at `.text+0x19050`, runtime VA **`0x80029050`**; bytes `DF 66 00 0C` target `0x80019B7C`.
- Runtime VA `0x80019050` is a different instruction (`bgez $a0,0x8001905C`), not this callsite.
- The call at `0x80029050` is inside the 0x60-byte frame established by `0x80028F2C). Therefore define **C as SP immediately before runtime call `0x80029050 → 0x80019B7C`**.

**Important:** this is an address-label correction, not a change to the relative stack arithmetic. C remains the exact pre-call SP used in the existing derivations; downstream frames and relative positions (`C−0x20`, dispatcher `C−0x38`, state-35 handler `C−0x1038`, candidate banks `C−0x300/C−0x1C0`) remain valid for the proven dynamic state-35 path. The earlier blanket withdrawal was based on the separate dispatcher-index error and has already been superseded by the proven state0→35 route; this correction only fixes the caller's runtime VA.

## Correction — Resource-1 P1/FT4 handler is dispatcher index 35 (0x23), not index 7

This corrects the dispatcher-table interpretation recorded below and in older checkpoints. The original PS-X EXE table and the instruction at its selected target establish the correct index.

### Original table bytes and control flow

- Dispatcher entry `0x8001C480` reads signed state value from `G+0x16C` at `0x8001C494`, checks it is below `0x2A` at `0x8001C49C`, and loads a function pointer from table base `0x800111F4` using `state*4` at `0x8001C4A8–0x8001C4B4`. It jumps through that pointer at `0x8001C4BC`.
- The original `SLPS_014.65` bytes confirm:
  - index 7: entry VA `0x80011210`, pointer `0x8001C674` (shared return/epilogue); it does **not** dispatch to Resource-1 P1/FT4 code.
  - index 35 (0x23): entry VA `0x80011280`, pointer `0x8001C514`; instruction at `0x8001C514` is MIPS JAL `0x0C01E163`, targeting Resource-1 runtime VA `0x8007858C`.
  - index 40: entry `0x80011294`, pointer `0x8001C620`.
  - index 41: entry `0x80011298`, pointer `0x8001C65C`.
- Resource-1 VA `0x8007858C` is overlay raw offset `0xC7D4` at overlay base `0x8006BDB8`. It allocates a 0x1000-byte frame and eventually calls the P1/FT4 packet builder at raw `0xD034` / runtime `0x80078DEC`. The P1 packet bank pointer is constructed inside that handler frame as `sp+0xD38+0x140*selector`.

### Consequences for the previously analysed 0x80019B7C path

- The known preparation/wait path is `0x80028F2C → 0x80029050 → 0x80019B7C`. The latter repeatedly calls dispatcher `0x8001C480` from its wait loop at `0x80019C0C).
- The same-object wait-loop state lifecycle is already independently documented at “0x80019B7C resolution: the wait loop itself advances object state 40 → 0 → 41” (later in this manifest): setup writes state 40 at `0x80017688`; handler `0x8001C620` clears it to 0; `0x8001E094` may advance it to 41; handler `0x8001C65C` completes the latch.
- Therefore this known `0x80019B7C` wait loop dispatches states 40, 0 and 41 as proven by that state lifecycle. It does **not** provide evidence that dispatcher index 35 / `0x8007858C` is invoked. The earlier label “state-7 Resource-1 handler” was wrong.
- Any invocation of the P1/FT4 builder must be tied to a separate proven path that sets `G+0x16C=35` and enters dispatcher `0x8001C480), or to a different proven caller. The current `0x80019B7C` preparation sequence alone does not establish that entry.

### Selector facts retained, but invocation timing remains open

- `0x80034450` reads shared halfword `0x8006819C`; setup `0x80033F00` initializes it to zero; toggle helper `0x800345F0` stores `old_selector<1` and toggles 0/1.
- The five static direct toggle callsites remain `0x80012DE0`, `0x80013B34`, `0x80016208`, `0x80017A08`, and `0x80017C28`. These facts do not yet identify the selector value at the actual index-35 handler entry.
- **Open:** find the actual producer/path that places state 35 in `G+0x16C), and prove the call chain and stack anchor to `0x8007858C`. Only then calculate the active bank’s absolute stack addresses or revisit prior stack-overlap observations.

**Superseded:** the preceding claim that table index 7 at `0x80011210` calls `0x8007858C` is withdrawn.

## Caller/cadence boundary — known 0x80019B7C loop does not establish the index-35 P1/FT4 entry

### Confirmed known path

- Boot function `0x80019B7C` has a 0x20-byte frame and is directly called from `0x80019050`. It performs object/resource setup, then calls dispatcher `0x8001C480` at `0x80019C0C` within its wait loop.
- The loop lifecycle is separately confirmed: state 40 (`0x28`) is set at `0x80017688); handler `0x8001C620` clears it to 0; on a qualifying next iteration `0x8001E094` writes 41 (`0x29`); handler `0x8001C65C` sets completion latch `object+0x19E=1`.
- Therefore the documented wait-loop dispatches 40, 0 and 41. It is not a proven invocation of dispatcher index 35.

### Open

1. Find an instruction-level writer of `G+0x16C = 35` or another callsite that enters Resource-1 runtime `0x8007858C`.
2. Establish that caller’s SP before `0x8007858C` and derive the actual stack bank addresses from that call chain.
3. Re-evaluate the P2 CBA/TPAGE source only against those live handler-local packet addresses.

Do not reuse the `C` anchor from runtime call `0x80029050` as a P1 packet-bank anchor unless a call to `0x8007858C` is actually proven on that path.

## Direct caller of 0x80019B7C — object setup and wait loop, not a proven index-35 P1/FT4 dispatch

- Full direct-JAL scan finds one callsite to `0x80019B7C`, at boot raw offset `0x19050`. Its caller begins at `0x18F2C), allocates a 0x60-byte frame and builds the null-terminated optional-object pointer list.
- The setup path is `0x80028F2C → 0x80029050 → 0x80019B7C`. The latter calls dispatcher `0x8001C480` repeatedly within its wait loop, but the known object-state sequence is 40→0→41. This does not establish state 35.
- Correct table interpretation: index 35 at table entry `0x80011280` points to thunk `0x8001C514`, which calls `0x8007858C`. Index 7 at `0x80011210` points to generic epilogue `0x8001C674`.
- The object setup, optional pointer-list grammar and wait-loop state lifecycle remain confirmed. The former statement “For state 7, the table resolves to 0x8007858C” is superseded.
- **Open:** callers or producers of dispatcher index 35 and their precise stack anchor. The old `C=SP at 0x80019050` value cannot be used to assign absolute P1-bank addresses to this wait loop.

## 2026-12-09 checkpoint: auxiliary handlers 0x80081904 and 0x800819C0 are separate from P2 FT4 field initialization

The two functions reached during the state-7 resource-1 handler were decoded from the original resource-1 overlay (runtime base 0x8006BDB8).

### 0x80081904 — script/state updater, not a graphics-packet initializer

- Overlay raw entry: 0x15B4C. The function loads the global object pointer from 0x80066628, sets a0=0x8006C134, a1=halfword at G+0x146C, and a2=G+0x142C, then calls boot-EXE helper 0x80020028.
- The script bytes at resource-1 raw 0x037C begin with the text `NOW LOADING` and include `%s` / `%2d` fields. The call has no pointer to the P1 output banks and performs no CBA/TPAGE store.
- Direct resource-1 JAL callers found at raw offsets 0xBC88, 0xC8C8, 0xD62C, 0x17F58, and 0x26A28. The state-7 caller is raw 0xC8C8.

### 0x800819C0 — separate GT4 packet with its own explicit CBA/TPAGE

- Overlay raw entry: 0x15C08. It takes the source geometry/state pointer in a0 and saves a1/a2 as parameters. It builds corner/UV data and then addresses a separate packet at `fp+0xA9FC`, where `fp=*(G+0x1384)`.
- It calls boot helper 0x80033E70 to initialize the GT4 command. It then writes the packet fields directly:
  - CBA = 0x7C80 at packet+0x0E (runtime store 0x80081E9C);
  - TPAGE = a2−16 at packet+0x16 (runtime store 0x80081E04).
- The state-7 callsite is overlay raw 0xD094 / runtime 0x80078E44–0x80078E50 and passes a1=128 and a2=0x2E. For this invocation TPAGE is therefore 0x001E. Other callers pass different a2 values.
- Direct callers found at overlay raw offsets 0xD094, 0xE5C0, and 0x10594.
- This is a separate GT4 record in the global object area. Its destination is not either P1 FT4 staging bank (`sp+0xD38` or `sp+0xE78`). The fact that it is called after the P1 helper does not establish that its CBA/TPAGE values are copied into or inherited by P2 FT4 packets.

### P2 FT4 status — still open

- The P2 branch in 0x8007809C (overlay raw 0xC2E4) skips the only local FT4 CBA/TPAGE stores at raw 0xC4C4 and 0xC47C. Its common tail does not write packet+0x0E or packet+0x16.
- The command helper 0x80033E30 and link/tag helper 0x80033DA0 also do not initialize those two fields.
- 0x80081904 is unrelated to texture packets; 0x800819C0 initializes a different GT4 packet. Neither is proven to be the missing P2 FT4 field source.
- Continue by finding an actual writer/copy for the selected P1 bank's +0x0E/+0x16 positions or by establishing the packet-bank reuse lifetime. Do not copy 0x7C80/0x001E from the separate GT4 record into the P2 FT4 description.

### Transfer-size correction

LoadImage RECT width is measured in 16-bit VRAM words, not texture texels. The P2 transfer width 6 and height 24 therefore describe 6 halfwords per row ×24 rows = 0x120 bytes. This byte count does not prove 16bpp texture pixels. The root path's TPF=0 proves 4bpp only for the root branch; P2 TPF/texel depth remains unresolved.


## 2026-12-09 checkpoint: auxiliary rectangle classifier 0x80081938 and corrected P1-bank stack overlay

### 0x80081938 is a rectangle-classification helper, not a P2 packet-field writer

- Overlay raw entry 0x15B80 (runtime VA 0x80081938) is a leaf routine: it allocates no stack frame and makes no calls.
- It reads signed geometry bytes at object+0x2E (Y-like extent) and object+0x2F (X-like extent). It computes:
  - `qx = (signed(object[0x2F]) + 8) >> 4`;
  - `qy = (signed(object[0x2E]) + 8) >> 4`;
  - output[0] = qy + 9 - qx;
  - output[1] = 9 - qy - qx;
  - output[2] = qy + 9 + qx;
  - output[3] = qx - qy + 9.
- It returns a small class value 0..3 from the thresholds output[0] < 15, output[1] < 15 and output[2] < 15. It writes the four calculated bytes to the supplied output pointer.
- Nine direct callers in resource-1: raw 0xC164, 0xD498, 0x102C0, 0x10DD8, 0x10E00, 0x14978, 0x14A24, 0x14D74 and 0x14EFC. These sites are geometry/state classification; they do not pass the P1 output-bank pointer as a packet template.
- Keep this helper separate from 0x80081904 (script/state call) and 0x800819C0 (separate GT4 packet builder).

### Stack-depth correction: exact P1 bank addresses relative to the state-7 caller

This section supersedes the earlier speculative statement that a saved return address landed on a P2 CBA halfword. The prior calculation omitted the 0x18-byte state dispatcher frame.

Define **C** as SP immediately before the direct JAL at runtime VA 0x80029050 (`.text+0x19050`, caller function runtime VA 0x80028F2C).

Confirmed frame sizes and call path before state dispatch:
- 0x80019B7C: 0x20-byte frame;
- 0x80017530, called by 0x80019B7C: 0x28-byte frame;
- 0x80017D3C, called from 0x80017530 at VA 0x80017650: 0x150-byte frame;
- 0x800148FC, called repeatedly by 0x80017D3C: 0x848-byte frame.

The 0x800148FC SP during its deepest nested execution is therefore `C - 0x9E0`. It is called from 0x80017D3C at boot raw offsets 0x7DB4, 0x7DD4, 0x7DEC, 0x7E30, 0x7E74, 0x7EB8, 0x8338, 0x85D4, 0x8630 and 0x8644. The final direct call in this function is raw 0x8644; MIPS JAL sets RA=0x8001864C.

State-7 stack:
- After 0x80017530 returns, 0x80019B7C calls dispatcher 0x8001C480.
- Dispatcher prologue at boot raw 0xC480 subtracts 0x18 bytes. It then calls resource-1 state-7 handler VA 0x8007858C.
- Handler prologue at overlay raw 0xC7D4 subtracts 0x1000 bytes.
- Therefore handler SP is `C - 0x1038`, not `C - 0x1020`.
- Its two P1 output-bank bases are:
  - bank 0: `handler_sp + 0xD38 = C - 0x300`;
  - bank 1: `handler_sp + 0xE78 = C - 0x1C0`.
- First FT4 packet CBA/TPAGE addresses:
  - bank 0: CBA `C-0x2F2`, TPAGE `C-0x2EA`;
  - bank 1: CBA `C-0x1B2`, TPAGE `C-0x1AA`.

### Corrected C-relative bank anchor — conditional state-0 → state-35 path is now proven

The earlier withdrawal of all C-relative bank observations was too broad. The original handler-index correction is valid, but the same `0x80019B7C` wait loop **can** enter index 35 through its state-0 handler when the conditions below are met. On that exact branch, the old C anchor is in fact the correct stack anchor.

Define `C` as SP immediately before runtime call `0x80029050 → 0x80019B7C`, inside caller `0x80028F2C`.

#### Exact state-0 → state-35 transition and stack unwind

- `0x80028F2C` owns the 0x60-byte frame at the call; `0x80019B7C` subtracts 0x20, so its wait-loop SP is `C−0x20`.
- At loop callsite `0x80019C0C`, dispatcher `0x8001C480` subtracts 0x18; dispatcher SP is `C−0x38`.
- When object state is 0, table index 0 enters thunk `0x8001C4C4`, which calls `0x8001AF04`. That function subtracts 0x20, so its SP is `C−0x58`. Its frame is fully restored before the dispatcher’s shared epilogue restores the 0x18-byte dispatcher frame.
- If `0x8001AF04` reaches its state-35 store at `0x8001AFCC`, it writes `0x23` to `G+0x16C`. The current wait-loop iteration returns to `0x80019B7C); the next iteration starts again at `0x80019BF4). `0x8001E094` sees nonzero state 35 and takes its early exit, then `0x80019C0C` calls the dispatcher again.
- On that next iteration, dispatcher SP is again `C−0x38`. Table index 35 selects thunk `0x8001C514), whose JAL at `0x8001C514` calls Resource-1 `0x8007858C) without allocating another thunk frame. Thus the callee entry SP is `C−0x38`.
- The Resource-1 handler subtracts 0x1000 at raw entry `0xC7D4`; its actual frame SP on this conditional path is therefore **`C−0x1038`**.

#### Re-established handler-relative and C-relative packet positions

For this proven conditional path only:

- bank 0 base = handlerSP+0xD38 = `C−0x300`; first packet CBA/TPAGE = `C−0x2F2 / C−0x2EA`.
- bank 1 base = handlerSP+0xE78 = `C−0x1C0`; first packet CBA/TPAGE = `C−0x1B2 / C−0x1AA`.
- Bank size is 0x140, packet stride 0x28, eight packets per bank.
- Selector `0x8006819C` still decides which bank pointer is passed to the P1 helper. The selector at the state-35 entry has not yet been established.

#### Status of the previously found stack overlaps

The earlier raw memory observations remain real. With the conditional C-anchored state-35 entry now proven, their address overlap with the candidate P1 banks is again a valid geometric observation, but it does not make their contents final:

- `0x8001965C` saves `s1=0` over bank-1 CBA and `s3=O` over bank-1 TPAGE during the object-normalizer loop. These are intermediate callee-save values.
- Resource477’s retained LZSS input tail bytes `E7 40 / 5A 00` overlap candidate bank-0 CBA/TPAGE after its load; Resource8’s tail bytes `99 99 / 02 BC / DD 94 / 17 44` overlap the two candidate banks after its conditional load. These are intermediate input-buffer contents, not proven material fields.
- The queued LoadImage branch’s `0x80041F28` saved-`s17` store can overlap candidate bank-1 TPAGE if that deeper polling branch executes. Whether its GPU-status condition occurs remains Open.
- The later nested reload, LoadImage queue/poll, selector toggles and P1 helper’s own P2 path still need to be ordered against this dynamic branch.

**Correction to the immediately preceding withdrawal:** do not treat the C anchor as invalid for every path. It is now valid for the specific state-0 → state-35 transition inside the documented `0x80019B7C` wait loop. The old assumption that index 7 invokes `0x8007858C` remains withdrawn; the correct index is 35. Do not assign final P2 CBA/TPAGE/TPF from intermediate overlaps.

## 2026-12-09 checkpoint: CD helper parameters do not write P2 bank-1 CBA/TPAGE aliases

**Confirmed:**

- In boot function `0x800148FC` (frame size `0x848`), the P2 bank-1 first-packet CBA and TPAGE aliases are at this function's current `sp+0x82E` and `sp+0x836`, respectively. This follows the previously documented common caller-SP reference and bank layout.
- The call at `0x80014938` invokes `0x8003E14C` with command `0x0E`, `a1=sp+0x828`, and `a2=0`; its delay slot stores the Setmode parameter byte `0xA0` at `sp+0x828`. `0x8003E14C` forwards the arguments to `0x8003EF64`. The latter handles command `0x0E` by **reading** `a1[0]` and storing that byte to global `0x8006197C`; it does not write to the pointed-to stack buffer.
- The command-`0x02` call at `0x80014980` passes `a1=sp+0x810`, `a2=0`. `0x8003EF64` copies four bytes **from** that parameter block to globals `0x80061978..0x8006197B`; it does not write back to the stack block.
- The remaining calls to `0x8003E14C` in this loader pass `a2=0). The lower dispatcher’s optional seven-byte output copy is guarded by the captured `a2) pointer and is skipped when it is null. The command-`0x06`/`0x09` calls therefore provide no destination pointer for a stack write.
- Consequently, this particular `0x800148FC → 0x8003E14C → 0x8003EF64` path does **not** overwrite the aliased bytes at `sp+0x82E` or `sp+0x836`. The address overlap with the helper's parameter area is real, but this helper path is not the writer that supplies the P2 CBA/TPAGE values.

**Still open:**

- Audit the other loader operations and the subsequent setup calls in `0x80017530` / `0x80019B7C` for stores to the exact bank-0 and bank-1 CBA/TPAGE addresses. This negative result excludes only the traced `0x8003E14C) path; it does not prove the bytes are never overwritten.

## 2026-12-09 checkpoint: conditional post-loader path re-enters 0x800148FC and its packet banks alias earlier P1 buffers

**Confirmed:**

- After the original `0x80017D3C` loader chain returns, boot function `0x80019B7C` calls `0x80012D80` at `0x80019BEC`. In `0x80012D80`, the branch at `0x80012E38` calls `0x80012BE4` when all three conditions hold: global `0x80063AA4 == 1`; `(*(u16*)0x80063AA8 & 0x010F) == 0x010F`; and `(*(u16*)0x80063AB6 & 0x0800) != 0`.
- `0x80012BE4` calls `0x80017070` at `0x80012D40`; `0x80017070` calls `0x80016E6C` at `0x80017078`.
- `0x80016E6C` makes repeated calls to the same `0x800148FC` loader used in the original P1 path: resource IDs 5 and 6 at `0x80016EE0` and `0x80016F04), then IDs 7 and 8 at `0x80016F9C` and `0x80016FB8`. It also calls `0x8001479C` for IDs 9–12.
- Relative to original anchor C (SP immediately before boot call `0x80029050 → 0x80019B7C)), the nested call frames are: `0x80019B7C` = `C−0x20`; `0x80012D80` = `C−0x40`; `0x80012BE4` = `C−0x70`; `0x80017070` = `C−0x88`; `0x80016E6C` = `C−0xB0`; nested `0x800148FC` = `C−0x8F8`.
- Applying the already-proven `0x800148FC` packet-bank layout to this second invocation gives bank 0 at `C−0x218) and bank 1 at `C−0xD8). The nested bank 0/bank 1 packet ranges therefore intersect the earlier P1 bank ranges `[C−0x300,C−0x80)`.
- The earlier packet bank-1 CBA/TPAGE aliases `C−0x1B2` and `C−0x1AA` map into nested invocation bank 0, packet index 2, at packet offsets `+0x16` and `+0x1E), respectively. These are addresses within the nested 0x28-byte packet slot.

**Not yet proven:**

- Address overlap does not by itself prove a store to those exact bytes. The precise nested resource tuple/packet contents and whether this conditional branch executes before the state-7 handler consumes the original P2 packet bank remain to be established.
- The earlier CD helper result remains valid: the `0x800148FC → 0x8003E14C → 0x8003EF64` command path reads the stack parameter blocks and does not itself write the old CBA/TPAGE aliases. The newly identified repeated `0x800148FC` path is a separate possible writer and must be audited.

**Next:** establish the runtime conditions/order for the `0x80012D80` branch, then trace nested `0x80016E6C` calls through `0x800148FC` to determine whether nested packet 2 writes FT4 fields at `C−0x1B2/C−0x1AA`.

## 2026-12-13 checkpoint — raw resources 9–12 transfer into caller-owned graphics workspace, not loader stack

**Confirmed call path and destination ownership**

- In boot function `0x80016E6C`, the shared graphics workspace pointer is held in `s0`. The ID9 call at `0x80016FD4) passes `a0=9` and `a1=s0` (delay slot `0x80016FD8)); ID10 at `0x80016FF0) passes `a0=10`, `a1=s0`; ID11 at `0x8001700C) passes `a1=*(0x800665A4)`; ID12 at `0x80017018) passes `a1=s0`.
- Raw loader entry `0x8001479C` allocates a 0x50-byte frame, saves resource ID `a0) in `s4` and caller destination `a1) in `s5`; at `0x800147C4` it sets `s2=s5`. Its local transfer descriptor is separately at `s3=sp+0x18).
- The loader reads the stored length from the resource directory and advances the destination pointer in `s2` when issuing full 0x800-byte chunks (`0x80014894–0x800148A8`). The final partial read at `0x800148AC–0x800148C0) also passes `a0=s2` to CD transfer helper `0x8003E2B8`. Thus resource payload bytes are transferred to the caller-owned `s0)/destination workspace, not into the `0x8001479C` local frame.
- For IDs9 and 10, immediately after each raw load `0x80016E6C` calls graphics-descriptor parser `0x80013560` with `a0=s0`; IDs11/12 do not use that immediate parser call at these callsites.
- The parser `0x80013560` builds its two RECT structures in its own local frame at `sp+0x14) and, when flag bit 3 is set, `sp+0x20); it invokes `0x80031348` with those RECT pointers and data pointers returned by descriptor parser `0x80035330`.

**Consequence and boundary**

- The raw payload DMA destination for IDs9–12 is a caller-provided graphics workspace, not the state-7 FT4 bank stack addresses `C−0x2F2/C−0x2EA/C−0x1B2/C−0x1AA`. Therefore the raw resource bytes themselves do not directly overwrite those bank fields through the loader's payload destination.
- This is a scoped result only. It does **not** yet exclude stack writes by nested command/transfer helpers below `0x8001479C), or callbacks in the `0x80013560 → 0x80031348` LoadImage path. Those callees must be checked against the exact four aliases before ruling out the ID9–12 phase.
- No conclusion about P2 TPF, colour depth, CLUT, or final FT4 packet values follows from this destination fact.



**Confirmed callback-slot lifetime in the conditional reload path**

- The conditional branch in boot routine 0x80012D80 calls 0x80012BE4 at 0x80012E38. Inside 0x80012BE4, the fixed callback registration through 0x8001464C occurs at 0x80012CF8, before the resource reload helper 0x80017070 at 0x80012D40.
- Inside 0x8001464C, callback setup first calls 0x8003DC20 at 0x80014658. Later, it calls 0x80040C90 at 0x800146CC with a0=4, a1=0x80063AF8 and a2=0x80.
- In 0x80040C90, the two setter calls are unconditional on this path:
  - a0 is explicitly set to zero at 0x80040D00; 0x80040D10 calls 0x8003DEB4, so its delay-slot store writes zero to 0x8006195C.
  - a0 is explicitly set to zero again at 0x80040D18; 0x80040D1C calls 0x8003DEC8, so its delay-slot store writes zero to 0x80061960.
- Thus the fixed callback values registered earlier by 0x8003DC20 are cleared again by 0x80040C90 **before** 0x8001464C returns and before 0x80017070 enters the ID5–12 loader phase.
- The later 0x8003EA1C callback branch is guarded by each global slot being nonzero. At the hand-off from 0x80012BE4 to 0x80017070, both tested slots have just been set to NULL.
- Confidence boundary: this establishes the values at this exact pre-reload point. Continue checking whether any later setter inside 0x80017070 / 0x80016E6C / nested loader descendants repopulates either slot; do not extend the NULL claim beyond the traced range without checking.

**Correction — callback target address arithmetic and target-body effect (supersedes the preceding target values)**

The preceding note incorrectly added the negative addiu displacement to the high-half literal. The exact MIPS arithmetic is:

- lui a0,0x8004 followed by addiu a0,-9052 (-0x235C) yields **0x8003DCA4**, not 0x8004DCA4.
- lui a0,0x8004 followed by addiu a0,-9012 (-0x2334) yields **0x8003DCCC**, not 0x8004DCCC.

Thus the registration branch actually stores:
- 0x8006195C = 0x8003DCA4;
- 0x80061960 = 0x8003DCCC.

**Confirmed callback target bodies**

- Target 0x8003DCA4 begins a 0x18-byte function frame. It saves only RA at sp+0x10, sets a0=0xF0000003, sets a1=0x20, and calls the common BIOS trampoline 0x8003DD20.
- Target 0x8003DCCC likewise creates a 0x18-byte frame and saves RA at sp+0x10; it sets a0=0xF0000003, a1=0x40, and calls 0x8003DD20.
- 0x8003DD20 executes BIOS call vector B0:07 (sets t2=0xB0, delay slot t1=7, then jr t2). The two callback wrappers overwrite their incoming a0/a1 arguments before that call; their input byte and global-buffer pointer from 0x8003EA1C are not forwarded.
- In the raw-loader stack chain, 0x8003EA1C has SP=C−0x1B0; either callback's frame SP becomes C−0x1C8. Its only stack write is sw ra,0x10(sp), at C−0x1B8..C−0x1B5. This does **not** overlap bank-1 CBA C−0x1B2 or TPAGE C−0x1AA. The wrappers make no further game-code calls beyond the BIOS trampoline.
- These callback targets therefore do not write the bank-1 CBA/TPAGE aliases in this raw-loader path. No inference is made here about undocumented BIOS internals or other BIOS/event activity.

The previous 0x8004DCA4/0x8004DCCC target values are withdrawn and superseded by 0x8003DCA4/0x8003DCCC.


**Confirmed static boundary — no direct callback re-registration in the ID5–12 load descendant graph**

A full aligned direct-JAL scan of the original PS-X EXE found:

- `0x8003DEB4` (setter for global `0x8006195C`): six direct callsites: `0x8003DC48`, `0x800408BC`, `0x8004099C`, `0x80040A24`, `0x80040C3C`, `0x80040D10`.
- `0x8003DEC8` (setter for global `0x80061960`): thirteen direct callsites: `0x80014B14`, `0x80014CE0`, `0x80014E8C`, `0x8001503C`, `0x8003DC54`, `0x800408C8`, `0x800409A8`, `0x80040A2C`, `0x80040B90`, `0x80040C48`, `0x80040D1C`, `0x80040EEC`, `0x80040FE4`.

Cross-reference to the conditional reload path:

- After `0x80040C90` clears both slots in the `0x80012BE4` setup sequence, the ID5–12 path is `0x80017070 → 0x80016E6C`. The latter calls compressed loader `0x800148FC` for IDs5–8, raw loader `0x8001479C` for IDs9–12, and `0x80013560` parses IDs9/10.
- None of those loader/parser functions contains a direct JAL to either setter. The direct setters at `0x80014B14/0x80014CE0/0x80014E8C/0x8001503C` are in the separate `0x80014AF8` / `0x80014B48) service family, which is called by `0x80017530` at `0x80017758` and `0x80017C7C` before the conditional `0x80012D80) branch. It is not a callee of `0x80017070) or `0x80016E6C).
- The only known indirect callback calls in the loader descendants are the two guarded `jalr` branches in `0x8003EA1C`, loading pointers from `0x80061960` and `0x8006195C`. Those slots were set to zero immediately before `0x80017070); no direct setter in the descendant graph repopulates them before the checks.

**Confidence boundary:** this excludes direct static setter calls and the known `0x8003EA1C` indirect callbacks under the NULL-slot precondition. It does not prove that no asynchronous BIOS/event path or arbitrary function-pointer side effect can modify the globals during the load. The static code path itself does not reinstall the two callback pointers.

**Confirmed callback registration path and fixed targets**

- Boot routine entry `0x8001464C) calls `0x8003DC20) at `0x80014658`. The latter makes up to four attempts to call `0x8003DD6C(1)` (call at `0x8003DC30), and registers callbacks only on a successful return value of 1.
- On that success branch:
  - `0x8003DC48) calls setter `0x8003DEB4` with `a0=0x8004DCA4`; the setter's delay-slot store at `0x8003DEC4) writes this pointer to global slot `0x8006195C`.
  - `0x8003DC54) calls setter `0x8003DEC8` with `a0=0x8004DCCC`; its delay-slot store at `0x8003DED8` writes this pointer to global slot `0x80061960`.
  - It then calls `0x80040E58` and `0x80040E6C(0)` before returning success.
- The retry counter in `0x8003DC20` starts at four and decrements after a failed `0x8003DD6C(1)`; after four failures it takes the diagnostic path and returns zero without installing these two callback pointers.
- These are the exact fixed callback values used later by `0x8003EA1C` when their global slots are nonzero. Their high-level semantic labels are not assigned here.

**Additional confirmed boundary — 0x8003EA1C global callbacks receive global buffers, not FT4 bank pointers**

- In `0x8003EF64`, the raw-loader command path reaches `0x8003F024` when the status branch falls through or the caller's command-parameter pointer `s0) is nonzero. Its delay slot sets `a0=0) at `0x8003EFE4`; the call delay slot at `0x8003F028` sets `a1=0). Thus the nested call to `0x8003EA1C` receives exactly `a0=0, a1=0` for this path.
- `0x8003EA1C` saves those values as `s6=a0) and `s7=a1) at `0x8003EA24/0x8003EA2C`. It conditionally loads global callback pointers:
  - `0x8003EBA4`: `lw v0,0x80061960`; if nonzero, `jalr v0` at `0x8003EBBC` with `a0=lbu(s5)` and `a1=0x800784B8` in the delay slot.
  - `0x8003EBD4`: `lw v0,0x8006195C`; if nonzero, `jalr v0` at `0x8003EBEC` with `a0=lbu(s2)` and `a1=0x800784B0` in the delay slot.
- Neither indirect callback receives the raw-loader argument blocks (`sp+0x28` / `sp+0x10`) or either FT4 bank pointer. Their explicit output argument is one of two global buffers.
- **Confidence boundary:** callback implementations can still mutate global state or other memory through their own code; the callback targets themselves and their broader side effects remain to be resolved. This only proves no FT4-bank pointer is passed as an argument in the raw-loader invocation.

**Additional confirmed negative result — raw-loader command helper does not copy output into its stack parameters**

- Every raw-loader call to `0x8003E14C` supplies `a2=0):
  - command `0x0E` at `0x800147D8) with `a1=sp+0x28), `a2=0);
  - command `0x02` at `0x80014820) with `a1=sp+0x10), `a2=0);
  - command `0x06` at `0x80014838) with `a1=0), `a2=0);
  - command `0x09` at `0x800148CC) with `a1=0), `a2=0).
- `0x8003E14C` preserves this value as its `s2) argument when it calls `0x8003EF64`; `0x8003EF64` preserves it as `s6).
- In `0x8003EF64), the optional seven-byte copy from the global output buffer `0x800784B0) occurs only in the nonzero-`a2` branch at `0x8003F308–0x8003F320). With `s6=0), execution branches to `0x8003F324` and skips every `sb ...,0(a2)` in that copy loop.
- The `0x8003EA1C` call made inside `0x8003EF64` is invoked with `a0=0), `a1=0) at `0x8003F024–0x8003F028); it does not receive the raw-loader stack parameter pointer `sp+0x28) or `sp+0x10).
- **Scope:** this closes only the optional output-copy-back path for raw-loader commands. It does not yet rule out writes made by global CD callbacks, their indirect handlers, or other branches of the command service.

**Additional confirmed negative result — CD transfer control helper**

- Raw loader data reads call `0x8003E2B8` with `a0=s2` (current caller-owned payload destination). The wrapper at `0x8003E2B8` allocates only 0x18 bytes, saves RA at `sp+0x10`, and calls `0x8003F950`.
- `0x8003F950` has no stack-frame prologue, no JAL/JALR calls, and no stack-relative stores. Its writes are through pointers loaded from global CD control/descriptor fields `0x80061C24), `0x80061C30), `0x80061C34), `0x80061C58), `0x80061C5C), `0x80061C60), `0x80061C64), and `0x80061C68`.
- In the nested raw-loader call, `0x8001479C` SP is `C−0x100`; `0x8003E2B8` SP is `C−0x118`. The bank1 CBA/TPAGE aliases are still 0x9A/0x92 bytes below that wrapper SP; bank0 aliases are farther below. This helper path cannot hit them with its local frame, and the leaf control routine does not use the caller stack as a destination.
- Scope: this excludes the `0x8003E2B8 → 0x8003F950` control path only. It does not exclude CD IRQ/DMA completion writes to the caller's payload destination (which is the intended workspace), nor the separate command setup chain `0x8003E14C → 0x8003EF64` or LoadImage callback path.



> **Correction to this historical subsection:** the EPICA ID8 read-tail bytes and their values are confirmed, but the C-relative destinations previously called FT4 bank fields are not live packet-bank aliases on the known 0x80019B7C path. The path’s dispatcher sequence is 40→0→41; P1/FT4 handler 0x8007858C is table index 35, not 7. Retain the byte observations only as loader-buffer facts until a real index-35 caller proves the same stack anchor.

## 2026-12-13 checkpoint — conditional nested reload ID8 leaves exact intermediate bytes in both FT4 packet banks

**Confirmed conditional path and stack mapping**

- The main preparation path calls `0x80012D80` at boot VA `0x80019BEC` before dispatching state 7. Inside `0x80012D80`, the nested resource reload is taken only when:
  - `lw(0x80063AA4) == 1`;
  - `(lhu(0x80063AA8) & 0x010F) == 0x010F`;
  - `(lhu(0x80063AB6) & 0x0800) != 0`.
- On that branch: `0x80012D80 → 0x80012BE4 → 0x80017070 → 0x80016E6C`. The latter loads compressed resources 5, 6, 7 and 8 through `0x800148FC`; its ID8 call is at `0x80016FB8`.
- Relative to anchor C (SP immediately before `0x80029050 → 0x80019B7C`), this nested ID8 loader invocation has SP `C−0x8F8`; its 0x800-byte input buffer is `SP+0x10 = C−0x8E8`.
- The two previously mapped FT4 banks are still at bank0 CBA/TPAGE `C−0x2F2 / C−0x2EA`, and bank1 `C−0x1B2 / C−0x1AA`. Relative to this nested ID8 input buffer, those four addresses are buffer offsets `0x5F6`, `0x5FE`, `0x736`, and `0x73E`.

**Confirmed ID8 input-buffer contents at the end of its final read/decode**

- Original EPICA directory entry ID8: stored payload offset `0x92800`, stored size `0x32E8`.
- Loader `0x800148FC` reads full `0x800)-byte chunks into the same local input buffer while more than `0x800) bytes remain, then performs one final partial read. For `0x32E8), six full chunks are followed by a final `0x2E8)-byte read.
- The final partial read overwrites buffer offsets `0x000–0x2E7`; it does not clear the remaining tail. Therefore offsets `0x5F6`, `0x5FE`, `0x736`, and `0x73E` retain bytes from the preceding full chunk, which was stored-resource range `0x2800–0x2FFF).
- Exact bytes from the original EPICA ID8 payload:
  - resource offset `0x2DF6` / absolute EPICA offset `0x955F6`: `99 99` → LE16 `0x9999`;
  - resource offset `0x2DFE` / absolute `0x955FE`: `02 BC` → `0xBC02`;
  - resource offset `0x2F36` / absolute `0x95736`: `DD 94` → `0x94DD`;
  - resource offset `0x2F3E` / absolute `0x9573E`: `17 44` → `0x4417`.
- Thus immediately after ID8's last input read, and still after the decoder because `0x800153C8` reads the input pointer in `a0) while writing decoded bytes to its separate global ring/output state, the intermediate bank fields are:
  - bank0 CBA=`0x9999`, TPAGE=`0xBC02`;
  - bank1 CBA=`0x94DD`, TPAGE=`0x4417`.

**Confidence boundary**

- These values are **intermediate contents after the ID8 loader invocation on the conditional branch**, not proven values at state-7 packet emission. The subsequent raw loads of IDs 9–12 in `0x80016E6C`, its trailing setup, the return through `0x80017070), and later preparation calls still need to be checked for writes to the same addresses.
- This is not a P2 material/CLUT/TPF interpretation. Do not label these residual words as intended texture state.
- If the three gate conditions are false, this nested ID8 overwrite path is not taken; the prior main-load stack contents remain subject to the other already documented writers.

## 2026-12-09 checkpoint: resource-3 payload contains a temporary mask of global 0x80063AA8

**Confirmed from static payload bytes:**

- In EPICA directory resource ID 3, raw payload offset `0x5CAC` begins a function-like MIPS block with `addiu sp,-0x20`, sets `$s2=0x80060000`, and loads the halfword at `$s2+0x3AA8` (`0x80063AA8`).
- At resource-3 raw offset `0x5CCC`, it writes `$s0 & 0x0FFF` to `0x80063AA8`; at raw offset `0x5CD8` it calls target VA `0x80070DBC`; at raw offset `0x5CE0` it restores the original `$s0` halfword.
- The conditional entry test in boot `0x80012D80` checks `(0x80063AA8 & 0x010F) == 0x010F`. The temporary `& 0x0FFF` preserves all those tested bits; the payload block neither sets nor clears that tested low-bit pattern during its temporary mask.

**Address/base correction:**

- The runtime load base for resource ID 3 and the caller path for this raw block have not been proven. Do **not** label raw offset `0x5CAC` as runtime VA `0x80075CAC` without independent relocation/load-base evidence.
- Under the separately documented resource-1 mapping (base VA `0x8006BDB8`), VA `0x80075CAC` corresponds instead to resource-1 raw offset `0x9EF4`, which contains different instructions. This demonstrates why the two address spaces must not be conflated.
- Target VA `0x80070DBC` is not yet resolved to a confirmed runtime function for this resource-3 payload. The earlier statement that this is a scoped mask around a known runtime call is withdrawn.

**Open:** establish resource-3's actual runtime base/caller; resolve target VA `0x80070DBC`; identify the actual writer/provisioning path for `0x80063AA8 & 0x010F` and `0x80063AB6 & 0x0800`; determine whether the target/callback path can re-enter boot `0x80012D80` while the temporary mask is active.

## 2026-12-09 checkpoint: direct stores to selector-gate globals are limited to boot reset and resource-3 temporary mask

**Confirmed by a 4-byte-aligned instruction sweep of the full boot EXE and extracted EPICA code payloads 0–3:**

- Boot EXE `0x80012BE4` clears global halfword `0x80063AB6` at `0x80012C9C` and global halfword `0x80063AA8` at `0x80012CA8`. The two clears are in the same initialization routine, before its call to `0x80017070` at `0x80012D40`.
- The only overlay direct-store pair found to global `0x80063AA8` is in EPICA resource ID 3 raw offsets `0x5CCC` and `0x5CE0`. The base register is explicitly initialized with `lui $s2,0x8006` at raw `0x5CB4`; the stores are the temporary `& 0x0FFF` mask and restoration of the saved halfword.
- No direct immediate-offset store to global `0x80063AB6` was found in the four extracted overlay payloads 0–3. No other direct immediate-offset store to global `0x80063AA8` was found in payloads 0–2.
- Numerous reads of `0x3AA8` and `0x3AB6` occur in the boot/overlay payloads; the sweep distinguishes those reads from the above writes.

**Scope boundary:** this is a static sweep for aligned MIPS store instructions using the direct displacement fields observed for these globals in the inspected images. It does not exclude indirect writes through a computed pointer, DMA/memory-copy routines, a runtime-generated address, or code outside the boot EXE and extracted code-bearing payloads 0–3. It also does not establish resource ID 3's runtime load base/caller.

**Implication:** the boot routine `0x80012BE4` resets both gate fields together. The overlay's observed resource-3 path only temporarily masks/restores `0x80063AA8`; it does not set the tested `0x010F` pattern or the `0x0800` bit in `0x80063AB6`. The producer of the gate values therefore remains open.

**Next:** inspect callers/state around the writes to global word `0x80063AA4`, and trace the boot-side object/state path that can populate `0x80063AA8` and `0x80063AB6` between the reset and the later `0x80012D80` test.

## 2026-12-09 checkpoint: global 0x80063AA4 is re-armed only after resource-5–12 setup; one caller explicitly gates out the nested reload

**Confirmed:**

- Boot function `0x80016E6C` builds/loads the secondary resource set: IDs 5 and 6 through `0x800148FC` at `0x80016EE0` and `0x80016F04`; IDs 7 and 8 through `0x800148FC` at `0x80016F9C` and `0x80016FB8`; IDs 9 and 10 through `0x8001479C` at `0x80016FD4` and `0x80016FF0`; and IDs 11 and 12 through `0x8001479C` at `0x8001700C` and `0x80017018`.
- After loading/preparing these resources, the function calls `0x80013C58` at `0x80017028`, writes the returned handle into global `0x800665B0`, prepares additional global fields, and stores the literal value 1 into global word `0x80063AA4` at `0x80017054` (the delay slot of `jal 0x800134F8`).
- Boot wrapper `0x80017070` calls `0x80016E6C` at `0x80017078`, then calls `0x80029898`, and returns. Boot initializer `0x80012BE4` clears `0x80063AB6` and `0x80063AA8` at `0x80012C9C/0x80012CA8` before calling `0x80017070` at `0x80012D40`. Therefore that initialization path clears both gate halfwords, reloads resources 5–12, and only then re-arms `0x80063AA4` to 1.
- A separate boot function beginning at `0x8002A808` explicitly clears global word `0x80063AA4` at `0x8002A850`, then calls the gate checker `0x80012D80` at `0x8002A854`. The checker reads the word and requires it to equal 1 at `0x8002DFFC/0x8002E004`; for this call site the check is guaranteed false. The caller later restores the global word to 1 at `0x8002A910`, after its intermediate update path.

**Interpretation boundary:** `0x80063AA4` behaves as a gate/phase latch for the conditional secondary-resource path; the code proves its set/reset order, not a higher-level source name. Its value alone does not establish that the `0x3AA8/0x3AB6` halfword conditions are set.

**Open:** identify the producers of the `0x010F` pattern in `0x80063AA8` and the `0x0800` bit in `0x80063AB6`; audit the other `0x80012D80` callers to distinguish those which can enter the resource-5–8 reloader from those which explicitly force `0x80063AA4=0` first.

## 2026-12-09 checkpoint: three boot-side update loops force the secondary-loader gate off during their checker call

**Confirmed:**

- In addition to the loop at `0x8002A808`, boot function `0x8002D3E0` clears global word `0x80063AA4` in the delay slot of `jal 0x80052014` at `0x8002D414`, calls `0x80012D80` at `0x8002D41C`, and later restores `0x80063AA4=1` at `0x8002D4C0` before returning.
- The separate boot-side loop containing `0x8002E0D4` uses the same order: clear `0x80063AA4` at `0x8002E0D4`, call `0x80012D80` at `0x8002E0D8`, then restore `0x80063AA4=1` at `0x8002E184` before returning.
- Since `0x80012D80` tests `lw(0x80063AA4)==1` before checking `0x80063AA8`/`0x80063AB6`, the secondary-loader branch is guaranteed not to run on these three call sites (`0x8002A854`, `0x8002D41C`, `0x8002E0D8`).

**Scope boundary:** this excludes the nested resource-5–8 reloader only for these three specific caller paths. Other `0x80012D80` call sites may enter with `0x80063AA4==1` and remain to be classified.

**Next:** classify the remaining boot and resource-1 calls to `0x80012D80`, prioritizing the main caller at `0x80019BEC` and the overlay call at `0x800737D4`; determine whether either can enter the conditional resource-5–8 path before state 7.

## 2026-12-09 checkpoint: resource-3 internal absolute-call graph strongly identifies the shared overlay base

**Strongly inferred — not yet confirmed from the loader destination field:**

- Resource ID 3 raw offset `0x5CAC` contains `JAL 0x80070DBC` at raw `0x5CD8`. If this overlay uses the established resource-1 overlay base `0x8006BDB8`, the target VA `0x80070DBC` is exactly resource-3 raw offset `0x5004`.
- Resource-3 raw `0x5004` begins with a normal function prologue (`addiu sp,-0x10`). Its fixed-address calls target `0x80071A64`, `0x80071B50`, and `0x80071F90`; subtracting base `0x8006BDB8` gives resource-3 raw offsets `0x5CAC`, `0x5D98`, and `0x61D8`, each of which begins another valid function prologue in this same payload. The `0x5CAC` function also calls back to `0x80070DBC`.
- This closed internal call graph is strong evidence that the resource-3 payload is intended to execute at the same `0x8006BDB8` overlay base as resource 1. At that base, its raw `0x5CAC` mask wrapper is runtime VA `0x80071A64`, and its raw `0x5004` state/update helper is runtime VA `0x80070DBC`.
- The same VA `0x80070DBC` maps to resource-1 raw `0x5004`, which is a zero instruction followed by a function epilogue, not the resource-3 function body. This is consistent with resource 1 and resource 3 being alternative overlays occupying the same runtime window.

**Confirmed behavior inside the strongly mapped resource-3 code:**

- The candidate function at raw `0x5004` reads global halfword `0x80063AB6`; bit `0x0100` controls writes to fields `+0x908`, `+0x91E`, and `+0xBBA` of the object pointer loaded from `0x80085EF8`; bit `0x0800` toggles object field `+0x924`.
- It also reads global `0x80063AA8` and tests bits `0x0004`, `0x0008`, `0x0001`, and `0x0002` while updating object fields beginning at `+0x90A`/`+0x90C` and associated counters. It does not directly store to either global flag halfword in the inspected function.
- The mask wrapper at raw `0x5CAC` temporarily strips the upper nibble of `0x80063AA8` around this function and restores the original value. The boot gate's `0x010F` mask and the separate `0x80063AB6 & 0x0800` test are not changed by that operation.

**Resolved:** the boot loader/dispatcher path is directly documented in `docs/RESEARCH_STATUS.md` under “resource 0–3 fixed-base overlay loading confirmed” and is restated in the following correction. The `0x8006BDB8` mapping for resource 3 is confirmed, not merely inferred. Remaining input-side work concerns the producer of raw records `0x80063990` / `0x800639B2`, not the overlay base.

## 2026-12-09 checkpoint: indirect input mapper is the confirmed writer of 0x80063AA8 and 0x80063AB6

**Confirmed:**

- Boot checker `0x80012D80` runs the input-record dispatcher `0x80012E94`, evaluates the secondary-resource gate, and then calls input mapper `0x80013190` twice: at `0x80012E50` with `a0=0x80063990`, `a1=0x80053558`; and at `0x80012E60` with `a0=0x800639B2`, `a1=0x80053574`.
- The first 0x38 bytes of the descriptor table at `0x80053558` contain pointer fields: `+0x00 → 0x80063AA8`, `+0x04 → 0x80063AB6`, `+0x08 → 0x80063AAE`, `+0x0C → 0x80063AAC`, `+0x10 → 0x80063AB4`, `+0x14 → 0x80063ABA`, `+0x18 → NULL`, then additional pointer fields at `+0x1C..+0x30`. The second table at `0x80053574` begins with `0x80063AAA`, `0x80063AB8`, `0x80063AB2`, `0x80063AB0`, `0x80063AB5`, `0x80063ABA`, then NULL.
- In `0x80013190`, when the input record byte 0 is nonzero it follows the reset/disconnect path: writes `0xFF` to the table's `+0x14` target and clears the pointed-to halfword fields at `+0x00`, `+0x04`, and `+0x08`.
- For input-record type nibble `4` (`record[1] >> 4 == 4`), it reads the prior halfword through `*(table+0)`, saves it at `table+0x18`, constructs the new 16-bit state as `~((record[2] << 8) | record[3])`, and writes that value through the pointer at `table+0` (for slot 0, this is global `0x80063AA8`). It computes `new & (old ^ new)` and writes that rising-edge mask through the pointer at `table+4` (for slot 0, global `0x80063AB6`).
- For input-record type nibble `1`, it updates the same pointer pair using the restricted `~record[3] & 0x000C` mask and also writes record bytes 4 and 5 through the table's `+0x0C` and `+0x10` pointer fields. Type nibble and transition state are retained via the table's `+0x14` pointer.
- Thus the earlier direct-store sweep was incomplete for these globals because it only counted direct absolute-address stores: `0x80013190` writes via a runtime pointer loaded from the descriptor table. This is the confirmed writer path for slot-0 `0x80063AA8` current state and `0x80063AB6` newly-active edge bits.

**Still open:** identify where the two input records at `0x80063990` and `0x800639B2` are filled/refreshed, what hardware/API input type nibble 1 vs 4 represents, and whether the gate check at `0x80012D80` observes the previous or just-refreshed input sample in the full dispatcher cadence.

## 2026-12-09 checkpoint: second input accessor confirms two 34-byte raw slots and extracts fields 4–5

**Confirmed:**

- Boot helper `0x80013340` chooses the raw input slot from argument `a0`: slot 0 base is `0x80063990`; any nonzero slot selects `0x800639B2` (`base + 0x22`, i.e. 34 bytes).
- It checks raw record byte `+0` for zero, then checks the upper nibble of byte `+1` for the value 1. Only when both conditions pass does it copy raw bytes `+4` and `+5` into two consecutive 16-bit words at caller output pointer `a1`; otherwise both output halfwords are zeroed.
- This independently confirms the 34-byte slot spacing and that both buffers hold structured raw input records whose first two bytes are status/type fields. It does not by itself identify the external device/protocol or which runtime callback writes the records.
- A full aligned direct-call scan of the current boot disassembly and overlay payload disassemblies found no `JAL 0x80013340`; the helper may be reached indirectly or from an image/path not covered by this direct-call list.
- The only two direct callers of `0x80013190` remain the slot-0 and slot-1 mapper calls inside `0x80012D80`. Its current-state/edge-state writes are indirect through descriptor table `0x80053558` / `0x80053574`.

**Next:** trace who fills `0x80063990` and `0x800639B2`, starting from input/SIO-related initialization and callback registration; identify the role of helper `0x80013340` via indirect xrefs. Avoid naming a controller model or protocol until its producer is identified.

## 2026-12-09 checkpoint: the known 0x80063A10 callback registrations are one-shot data-transfer callbacks, not raw-input acquisition

**Confirmed:**

- Boot caller at VA `0x8001EB2C` registers callback `0x8001EBDC`, argument pointer `sp+0x45C`, and `a2=0` through `0x80012F94`. Since `0x80012F94` stores state 1 when `a2 != 1`, this is a one-shot registration, not a persistent callback.
- The callback `0x8001EBDC` iterates a list/count at `*(arg+0x30)` and, for each populated entry, builds a small transfer descriptor on its stack and calls `0x80031348`. That helper calls `0x80031104` for setup and then calls a method at `(*(0x8006C26C)+0x08)` with the saved backend/context pointer and transfer descriptor. This is a queued backend transfer operation; the examined body does not reference or write the raw input buffers `0x80063990` / `0x800639B2`.
- Resource-1 caller VA `0x80086350` registers callback `0x8008638C` with `a1=sp+0x454`, `a2=0`. This is also a one-shot entry. Its examined loop similarly invokes `0x80031348` for repeated transfer descriptors; it does not reference the two raw input buffers.
- A direct-call search across the inspected boot EXE and extracted overlay payloads 0–3 finds these as the two visible direct registration sites for `0x80012F94`. This does not exclude calls in unexamined payload IDs or computed callback registration.
- Therefore the two currently known registrations in the `0x80063A10` callback table do not explain who fills `0x80063990` / `0x800639B2`. The callback dispatcher runs before the AA8/AB6 gate test, but its known registered callbacks are not the raw-input producer.

**Next:** inspect SIO/device initialization around `0x80030D20`, the BIOS call wrapper `0x80033D30` (`t2=0xA0,t1=0x49`), and the backend object/vtable stored at `0x80062EA4`; trace whether initialization configures a serial/PAD transfer DMA/IRQ path to the two 34-byte buffers. Do not assign a device label based solely on packet size.

## 2026-12-09 checkpoint: A0(0x49) in 0x80030D20 is GPU GP0 command output, not controller initialization

**Confirmed from the binary and external BIOS call reference:**

- Boot `0x80030D20` loads the object pointer from global `0x8006C26C`, masks it with `0x00FFFFFF`, and passes it as `$a0` to helper `0x80033D30`.
- `0x80033D30` loads `$t2=0xA0`, jumps to BIOS vector `0xA0`, and places `$t1=0x49` in the delay slot. Thus it invokes BIOS A-function `A0(0x49)` with the masked object value as the argument.
- The PSX-SPX BIOS GPU-function reference identifies `A(49h)` as `GPU_cw(gp0cmd)`, which writes the command word to GP0 register `0x1F801810` after GPU synchronization. The PSXDev kernel-call table independently lists `A0:49` as `GPU_cw`.
- Therefore the `0x80030D20 → 0x80033D30 → BIOS A0(0x49)` sequence is an explicit GPU-command path, not evidence for pad/SIO controller setup. Do not pursue it as the producer of `0x80063990` / `0x800639B2` unless a separate data-flow edge is found.

**External references:**

- PSX-SPX, BIOS GPU functions, A(49h) GPU_cw: https://psx-spx.consoledev.net/ps1/kernelbios/gpu-functions/
- PSXDev, Playstation Kernel Calls, A0:49 GPU_cw: https://psxdev.narod.ru/docs/syscall.html

**Next:** continue from the unresolved 34-byte raw input buffers, and locate the independent producer through direct/indirect references to the serial I/O registers, event handlers, or input-driver state. Do not confuse the GPU callback transfer table with input acquisition.


## Correction: resource-3 overlay base is confirmed by the boot loader/dispatcher

**Confirmed from the boot EXE:**

- Fixed overlay destination is `0x8006BDB8`, stored at `0x80010000`; the resource selector table at `0x800100B8` contains `[0,1,2,3]`.
- `0x80014748(index,destination)` selects the resource ID from that table and forwards to raw loader `0x8001479C`.
- Overlay state dispatcher `0x80015DE0` indexes its 13-entry handler table at `0x800101D4`; the resource-1/2/3 handlers load their corresponding images at `0x8006BDB8` and call mapped entry points within them.
- Resource-3 mapped entry points already verified in the loader trace include `0x80074B18`, `0x80070A24`, `0x800700B0`, `0x8007FC38`, `0x80074578`, `0x8007557C`, and `0x800748DC`; each maps to an in-bounds code offset in resource 3 and begins with a MIPS function prologue.
- Therefore `runtime_VA = 0x8006BDB8 + raw_offset` is **confirmed for resource 3**, not just inferred from internal JAL consistency. Raw `+0x5004` is runtime `0x80070DBC`; raw `+0x5CAC` is runtime `0x80071A64`.

**This supersedes** the earlier proof-gap notes that asked to recover resource 3's loader base. Keep raw payload offsets and runtime VAs distinct; do not apply this overlay formula to boot EXE offsets or resources loaded through other loaders.


## 2026-12-09 checkpoint: input mapper distinguishes digital PAD reports from mouse reports

### Confirmed — BIOS buffer fields and supported ID1 classes

- The BIOS PAD buffer format is `status@+0`, `ID1@+1`, then payload data at `+2..`. The low nibble of ID1 gives the number of following 16-bit data words; the high nibble is the device/type class. The BIOS PAD API documentation gives `0x41` for a digital pad, `0x73` for an analog pad, and `0x12` for a mouse.
- Correct API names for the executable calls are `B0:12 InitPAD2(buf1,size1,buf2,size2)` and `B0:13 StartPAD2()`; the earlier shorthand “InitPad/StartPad” is superseded.
- In `0x80013150`, after registering the two buffers with `InitPAD2` and starting the service with `StartPAD2`, the code calls `B0:5B ChangeClearPAD(0)`. The call and argument are confirmed; no further interpretation of the flag is assigned here.
- `InitPAD2` zero-fills each supplied buffer. `StartPAD2` enqueues the PAD/Card IRQ handler, which reads both ports on VBlank while PAD handling is enabled. Thus the raw slots are BIOS-maintained snapshots, not game-authored packet buffers. The BIOS ROM's internal SIO0 byte-transfer routine is not part of this executable and is not claimed to have been disassembled.

### Confirmed — type nibble 4: digital-pad buttons

- `0x80013190` checks `record[1] >> 4`. For value 4, it builds the 16-bit application state as `~((record[2] << 8) | record[3])` and writes it through descriptor `+0`.
- This matches BIOS `ID1=0x41`: a standard digital pad report with one 16-bit data word at bytes `+2/+3`. Controller button bits are active-low in the raw report; the EXE complements them into active-high game state.
- The code tests only the upper nibble. It does not check the complete ID1 byte or branch for the analog-mode IDs `0x53` / `0x73`; those do not enter this type-4 path. An analog-capable pad in digital mode reports `0x41` and follows this branch.

### Confirmed — type nibble 1: mouse buttons and motion

- For type nibble 1, `0x80013190` reads `record[3]`, computes `~record[3] & 0x000C`, and writes this active-high two-button mask through descriptor `+0`. In the PS1 mouse report, the first data word is the button word; bits 10 and 11 (bits 2 and 3 of its high byte at record `+3`) are Right and Left respectively.
- The same branch copies `record[4]` and `record[5]` to the per-port byte destinations supplied in descriptor fields `+0x0C` and `+0x10`. For port 1 these are `0x80063AAC` (X) and `0x80063AB4` (Y); for port 2 they are `0x80063AB0` (X) and `0x80063AB5` (Y). The bytes are copied without sign conversion in this function; signed interpretation by any later consumer remains to be traced.
- This matches mouse `ID1=0x12`, whose low nibble indicates two 16-bit data words: button word at `+2/+3`, then X/Y motion bytes at `+4/+5`.
- Independent corroboration: helper `0x80013340` selects one of the same two PAD buffers, requires status byte `+0 == 0` and ID1 upper nibble 1, then returns bytes `+4` and `+5` as two 16-bit outputs; otherwise it writes zero to both outputs. A complete aligned direct-call scan still found no `JAL 0x80013340`; its runtime caller remains open.

### Confirmed — edge/reset behavior retained

- Both recognized types save the prior current-state halfword at descriptor `+0x18`, update the current state via descriptor `+0`, and compute newly pressed bits as `new & (old ^ new)` into descriptor `+4`. For the first port these destinations are current state `0x80063AA8` and edge state `0x80063AB6`; the second port uses `0x80063AAA` and `0x80063AB8`.
- Any nonzero status byte enters the reset/disconnect branch: the mapper writes `0xFF` to the per-port type byte at descriptor `+0x14`, clears the current, edge, and repeat/state halfwords through descriptor pointers `+0`, `+4`, `+8`, and clears the saved prior-state halfword at `+0x18`.
- The mapper's type test is only on ID1's high nibble. For unknown type classes it clears the descriptor `+8` output but does not parse a device-specific payload.

**References:** PSX-SPX, BIOS Joypad Functions (buffer offsets, ID1 layout, InitPAD2/StartPAD2, VBlank handling): https://psx-spx.consoledev.net/ps1/kernelbios/joypad-functions/ ; PSX-Wiki, Controller Protocol (ID values and mouse/digital report fields): https://psx.wiki/hardware/controller/protocol/ ; PSX-SPX, Controllers and Memory Cards (mouse button and motion word): https://psx-spx.consoledev.net/controllersandmemorycards/ .

**Next:** trace consumers of the per-port mouse X/Y bytes and the descriptor `+8` repeat/state outputs; resolve their signedness and update cadence. Separately search for any actual `B0:15 PAD_init2` / `B0:16 PAD_dr` call sites rather than assuming this program uses them. Keep direct EXE behavior separate from BIOS ROM implementation.

**Progress:** overall technical documentation remains **76%**. The report-type distinction is now documented, but downstream mouse consumers and the complete PAD input track are still open.


## 2026-12-09 checkpoint: PAD repeat output, mouse-coordinate consumers, and unused PAD helper wrappers

### Confirmed — repeat/state output at descriptor +8

- In `0x80013190`, descriptor field `+8` is cleared at the beginning of each valid-status mapper pass. If the current active-high button state differs from the saved prior state at descriptor `+0x18`, the mapper copies the new state to the `+8` destination immediately, loads the initial countdown from `0x80053554` (`0x10`), and clears the second counter.
- If the button state stays unchanged, the first counter is decremented once per mapper invocation. After it reaches zero, the mapper emits the current button state through descriptor `+8` and loads the repeat counter from `0x80053555` (`0x04`). Subsequent unchanged invocations decrement that counter; after it expires, the state is emitted again and the counter is reloaded. This is a delayed, periodic repeat-state output, not the raw current-state or rising-edge field.
- For PAD 1, descriptor `+8` points to `0x80063AAE`. Direct consumer reads occur at `0x8001AC98` and `0x8001AD74`; the former checks `0x80063AAE & 0x0040` as a repeat condition and separately checks `0x80063AB6 & 0x0020` for a newly pressed edge. Under the standard digital-pad bit map, these correspond to Cross-held/repeat and Circle-new-press respectively.
- PAD 2's `+8` destination is `0x80063AB2`; no direct absolute read of that halfword was found in the complete PS-X EXE scan. Preserve this as a negative static-xref result, not proof it is never accessed indirectly.
- The timer units are mapper invocations. The exact wall-clock/frame duration depends on how often the boot checker runs; do not convert the 0x10/0x04 counters into milliseconds without a separately proven cadence.

### Open — mouse X/Y bytes

- The mapper writes mouse X/Y bytes indirectly through the descriptor table to `0x80063AAC` / `0x80063AB4` (PAD 1) and `0x80063AB0` / `0x80063AB5` (PAD 2). The values are copied unchanged from raw bytes `record[4]` / `record[5]`, so the mapper itself does not sign-extend them.
- A full direct absolute-address scan found no code load from these four coordinate globals; the only literal occurrences are their pointer values in the descriptor table. Their downstream consumer and signed interpretation therefore remain unproven.
- The alternate accessor `0x80013340` reads raw `record[4]` / `record[5]` and stores them into two 16-bit output words only when the status is zero and ID1's high nibble is 1. It has no direct `JAL` caller or aligned literal function pointer in the inspected PS-X EXE. It is consistent with a mouse-motion accessor, but a live caller is not established.

### Confirmed — BIOS PAD_init2 / PAD_dr wrappers are not used by a found static caller

- `0x8002FF48` is the BIOS `B0:15 PAD_init2` wrapper; `0x80041F08` is the BIOS `B0:16 PAD_dr` wrapper. Neither has a direct `JAL` caller or aligned literal function pointer in the supplied executable.
- The `B0:14 StopPAD2` wrapper at `0x8002FF38` likewise has no direct `JAL` caller or aligned literal pointer in the scanned image.
- Consequently, the confirmed active input setup remains `B0:12 InitPAD2` followed by `B0:13 StartPAD2` inside `0x80013150`; do not attribute the application's parsed buffer fields to the hidden `PAD_init2/PAD_dr` API.

**References:** PSX-SPX, BIOS Joypad Functions (B0:12–B0:16 and ChangeClearPAD): https://psx-spx.consoledev.net/ps1/kernelbios/joypad-functions/ ; PSX-Wiki, Controller Protocol (digital button bit assignments and active-low convention): https://psx.wiki/hardware/controller/protocol/ .

**Next:** trace the cadence/callers of `0x80012D80` to express the 0x10/0x04 debounce/repeat counters in update cycles; investigate whether the mouse coordinate fields or `0x80013340` are reached through computed pointers outside the direct-call census. Do not assign signed-coordinate behavior or claim mouse support is live until a consumer/caller is identified.

**Progress:** overall technical documentation remains **76%**. The PAD report formats and repeat logic are resolved; mouse-motion use/reachability and the full polling cadence remain open.


## 2026-12-09 correction: resource-3 code consumes mouse motion through PAD slot 2

**Confirmed from the loaded resource-3 payload:**

- Resource-3 raw offset `0xA0C4` (runtime VA `0x80075E7C` under the confirmed overlay base `0x8006BDB8`) contains `JAL 0x80013340`. This is a direct caller in the resource overlay, missed by the earlier base-PS-X-EXE-only call census.
- The containing routine starts at resource-3 raw `+0xA0AC`, runtime VA `0x80075E64`. It sets `a0=1`, passes `sp+0x10` as the output structure, and calls `0x80013340`. Since any nonzero selector chooses `0x800639B2`, this routine reads PAD slot 2.
- After the helper returns, the routine loads the two output halfwords with signed `lh` instructions and adds them to object fields `+0x1B8` and `+0x1BC` of the object pointer loaded from global `0x80086148`. It stores the updated values back to those fields. This is a concrete mouse-motion coordinate-accumulation consumer for PAD slot 2.
- **Signedness correction:** `0x80013340` loads each raw motion byte with `lbu` and stores the zero-extended value with `sh`. The caller's later `lh` therefore reads a value in `0..255`, not a sign-extended `int8_t`. For standard PS1 mouse motion bytes (signed `-128..+127`), raw values `0x80..0xFF` arrive at the accumulator as positive `128..255`. No correction instruction appears in the inspected producer/consumer sequence. Treat this as the executable's observed behavior; do not silently “fix” it in a port without deciding whether reproducing this quirk or correcting it is intended.
- This supersedes the earlier statement that the mouse-motion helper had no direct caller: it has a direct caller in resource 3. It also supersedes the statement that mouse X/Y downstream use was wholly unknown.

**Reachability boundary:**

- A complete aligned `JAL` and literal-pointer scan of all 703 populated EPICA payloads found no direct caller or aligned literal pointer to the containing routine `0x80075E64`. The routine and its internal call to `0x80013340` are confirmed, but a static path that invokes `0x80075E64` has not yet been identified. Do not claim mouse-coordinate accumulation is runtime-active until that outer caller or computed dispatch is found.
- The global mouse-coordinate bytes written by `0x80013190` remain without a direct absolute load in the inspected code; the demonstrated consumer reads the raw PAD2 buffer through `0x80013340` instead.

**Next:** find an indirect/computed entry to resource-3 routine `0x80075E64` and determine its cadence. In parallel, classify direct callers of boot input checker `0x80012D80` across the executable and all code-bearing resource overlays, distinguishing per-update callers from one-off state paths.

**Progress:** overall documentation remains **76%**. The PAD2 mouse coordinate transformation and signedness quirk are now established; routine reachability and polling cadence remain open.


## 2026-12-09 correction: resource-3 mouse callback is persistently registered and removed at overlay teardown

**Confirmed registration/lifetime path in resource 3:**

- Resource-3 entry function `0x8007FC38` (raw offset `0x13E80`) is already established as a loader-mapped entry point for the overlay.
- At `0x8007FD3C`, the delay slot of `jal 0x80080C2C` sets `s6=1`. The value is preserved through the following setup calls.
- At `0x8007FD6C–0x8007FD7C`, the entry function constructs callback address `0x80075E64`, sets argument `a1=0`, passes `a2=s6=1`, and calls `0x80012F1C`.
- `0x80012F1C` registers this callback in the deferred callback queue at `0x800639E0`. Under the already verified helper semantics, `a2=1` sets active + persistent flags (value 3); this is not a one-shot callback.
- The same resource-3 entry function later waits on `0x80014618` in the loop at `0x80080168–0x80080170`, then calls `0x8001300C(0x80075E64)` at `0x80080174–0x8008017C`. This is the explicit teardown/removal of the persistent callback.
- DMA callback dispatch chain is already confirmed: CPU IRQ dispatcher `0x80042A2C` dispatches DMA channel 4 through slot `0x80062EF8+4*4`; slot 4 contains `0x80013AE4`; this handler invokes `0x80012E94(0x800639E0)`. Therefore `0x80075E64` is scheduled for delivery on DMA4 completion events during the interval in which the resource-3 entry has it registered.
- This supersedes the previous statement that the containing function `0x80075E64` had no established outer entry/reachability. It has no direct `JAL` caller, but its runtime scheduling path is now explicitly demonstrated through callback registration and removal.
- Execution on a particular frame still depends on a DMA4 completion arriving while the registration is active; do not relabel this as a VBlank callback or claim one invocation per frame.

### PAD mapper cadence census

- An aligned MIPS `JAL` census of the complete boot PS-X EXE found 17 direct call sites to `0x80012D80`.
- The four code-bearing overlay payloads contain another 62 direct sites: resource 0 = 23, resource 1 = 8, resource 2 = 14, resource 3 = 17. Total across boot EXE + overlays 0–3 = 79 direct call sites.
- The sites are distributed across multiple initialization, object/state, and overlay paths rather than one unique central update loop. Example: resource-3 entry `0x8007FC38` calls `0x80012D80` at `0x8007FD88` after registering the mouse callback; the boot helper chain `0x800278DC → 0x80028F2C → 0x80029050 → 0x80019B7C` reaches another checker call at `0x80019BEC`.
- Consequently the `0x10` initial-repeat and `0x04` repeat counters in `0x80013190` decrement per mapper invocation, and the invocation cadence depends on which of these caller paths execute. There is no evidence for a fixed one-call-per-VBlank cadence. Keep the units as **mapper calls** until a concrete caller is traced to a frame-synchronous loop with a proven call count.
- Census scope: direct aligned `JAL` instructions in the boot executable and the four code overlays. It does not count computed calls, and it does not prove that every static site executes in every scene.

**Next:** trace the DMA4-producing operation(s) during the lifetime of the resource-3 callback to determine when the mouse-motion callback is actually delivered; then inspect consumers of the accumulated object fields `+0x1B8/+0x1BC` and preserve the signed-byte quirk in the port decision record.

**Progress:** overall documentation remains **76%**. The mouse callback reachability and its lifecycle are now established; actual event cadence and downstream coordinate-field consumers remain open.


## 2026-12-09 correction: mouse delta sign is restored by the coordinate consumer

**Supersedes the preliminary signedness concern in the preceding PAD2 mouse trace.**

- Mouse accessor `0x80013340` loads raw report bytes `record[4]` and `record[5]` with `lbu` and stores zero-extended halfwords to its output structure. Resource-3 caller `0x80075E64` loads those halfwords with `lh` and adds them to 32-bit accumulators at object offsets `+0x1B8` and `+0x1BC`.
- The downstream coordinate update routine `0x80075EC0` loads the low byte of each accumulator with `lbu`, then applies `sll value,24` followed by `sra value,12`. This sign-extends the low 8-bit two's-complement mouse delta and converts it to the routine's fixed-point scale before multiplying by sensitivity at object `+0x22E`.
- Therefore an individual raw delta such as `0xFF` is ultimately interpreted as `-1` by `0x80075EC0`, not as positive 255. The earlier conclusion that negative motion is turned positive at the final consumer was based only on the intermediate zero-extension and is withdrawn.
- The accumulator is a 32-bit word, but the consumer reads only its low byte. If multiple callbacks add motion before `0x80075EC0` consumes it, the effective delta is the signed interpretation of the sum modulo 256. Whether this causes loss/wrap in actual operation depends on callback frequency and consumer cadence; it is an open timing/accumulation question, not a confirmed per-sample sign bug.
- `0x80075EC0` clears the full 32-bit accumulators at `+0x1B8/+0x1BC` after consumption. Its currently identified direct call from the resource-3 entry is `0x8007FDA0`; any additional/computed call path and repeated cadence remain to be established.

**Next:** determine whether `0x80075EC0` is invoked repeatedly while the persistent mouse callback is active, and bound the maximum number of PAD2 motion callbacks that can accumulate before its low-byte consumption. Do not mark the signed mouse input as broken on the basis of the `lbu` at the accessor alone.


## 2026-12-09 reachability correction: resource-3 handler-table entries are not yet runtime-proven

**This corrects the earlier handoff wording that treated the 0x80015DE0 handler table as proof that its resource-3 branches execute. The earlier statements describe static code mapping; they do not prove the dispatcher is entered or that its selector chooses those entries.**

### Confirmed static structure

- Boot routine 0x80015DE0 is a 13-entry indirect dispatcher. It calls 0x80013AD4 at 0x80015E04 with a0=0x80010104, stores the return in s1, checks s1 < 13, then indexes the handler table at 0x800101D4.
- In this executable, 0x80013AD4 is exactly jr ra with delay-slot addu v0,zero,zero; it returns constant zero. No write to its code address was found in the inspected boot EXE or overlays 0–3.
- The 13 table entries are:
  - 0 → 0x80015E30
  - 1 → 0x80015F9C
  - 2 → 0x80015F9C
  - 3 → 0x80015E4C
  - 4 → 0x80015F9C
  - 5 → 0x80015EAC
  - 6 → 0x80015EC8
  - 7 → 0x80015EE4
  - 8 → 0x80015F00
  - 9 → 0x80015F1C
  - 10 → 0x80015F38
  - 11 → 0x80015F54
  - 12 → 0x80015F88
- Case 7 performs 0x80014748(3, *(u32*)0x80010000) and then calls resource-3 VA 0x8007FC38.
- Case 9 performs the same resource-3 load and then calls resource-3 VA 0x8007557C.
- The fixed destination word at 0x80010000 contains 0x8006BDB8, and the resource-3 internal addresses map to valid in-bounds code offsets under that base. This confirms the static overlay address arithmetic and table contents.

### Reachability boundary / superseded claims

- The static selector value from 0x80013AD4 is zero. Therefore, if 0x80015DE0 is entered with the supplied unmodified EXE and no runtime patch to the selector stub, the dispatcher selects only case 0 (0x80015E30); cases 7 and 9 are not reached through the observed selector result.
- A complete direct J/JAL, aligned-literal, and LUI 0x8001 + matching low-immediate scan across the boot EXE and code-bearing overlays 0–3 found no reference to dispatcher entry 0x80015DE0. No external or computed caller has yet been established. This is a static-reference boundary, not proof that no indirect/runtime entry can exist.
- Consequently, the case-7 call to 0x8007FC38 is not currently proven to execute. The callback registration of 0x80075E64 inside that function, its persistent queue flags, its PAD2 reads, and its teardown removal are confirmed instructions, but the outer dispatch path that would enter the function remains open.
- Likewise, case 9 contains a call to 0x8007557C, whose body calls 0x80013C58 at 0x80075A28; 0x80013C58 enters the VAB body-transfer route through 0x8004D7F4 and then the DMA4 transfer/wait code. This is a confirmed static DMA4-producing code path in the resource-3 payload, but it is not proven to execute because the dispatcher entry and case-9 selection are unresolved.
- The earlier wording that these table entries establish active runtime loader calls or active resource-3 callback/VAB paths is superseded. Use **static branch present / runtime reachability open** until an actual caller or selector source is demonstrated.
- Do not use the VAB call in case 9 as proof that the DMA4 mouse callback registered by case 7 is delivered during the same lifetime. The case-7 entry removes its callback before returning; the relationship between the separate case-7 and case-9 branches is not established.

**Next:** locate a real entry to 0x80015DE0 or another caller/computed entry to 0x8007FC38; determine whether 0x80013AD4 is ever patched or bypassed. Independently search for another runtime reference to 0x8007557C/0x80013C58. Do not infer activity from the internal table alone.

**Progress:** overall documentation remains **76%**. The PAD report parsing and mouse coordinate conversion are understood statically, but entry/reachability of the relevant resource-3 handlers is now explicitly marked open.


## 2026-12-09 checkpoint: unique resource-data literal for PAD2 accessor found in EPICA resource 699

**Confirmed byte-level evidence:**

- EPICA.BIN directory entry 699 resolves to file offset 0x2BBB800, payload size 0x22CB3.
- At resource-relative offset 0x1260C, the aligned little-endian dword is exactly 0x80013340 (bytes 40 33 01 80).
- 0x80013340 is a real boot-EXE function entry. Its instructions select PAD slot 0 or slot 1 from argument a0, require status byte zero and ID1 high nibble 1 (mouse), then copy raw report bytes +4/+5 to caller output halfwords.
- A complete four-byte-aligned scan of the supplied EPICA.BIN found this exact dword only once: resource 699 raw +0x1260C. No second aligned occurrence exists in the container.
- A direct aligned JAL scan of resource 699 does not show a call to 0x80013340; the occurrence is a data literal, not a MIPS JAL instruction.
- Other values in the numeric range 0x80010000..0x8008FFFF occur within this same payload, including unaligned values and values that map to data/mid-instruction locations. Therefore do not treat every pointer-shaped word in the block as a verified function pointer.

**Interpretation boundary:**

- The unique exact literal is a strong candidate for a stored callback/function address, relocation-like value, or command parameter referring to the PAD2 accessor. Its containing record/field type, resource-699 loader, destination memory address, and consuming code have not yet been identified.
- This occurrence does not establish a second InitPAD2 registration, an active callback, or runtime mouse use. The only proven direct JAL call to 0x80013340 remains resource-3 raw +0xA0C4 (runtime VA 0x80075E7C under the confirmed resource-3 mapping); the outer resource-3 entry reachability is separately marked open because the 0x80015DE0 selector stub returns 0 and its dispatcher entry has no identified caller.
- The raw payload around +0x1260C contains structured/script-like binary data; no format conclusion is assigned from this single literal.

**Next:** classify the resource-699 container format and locate its loader/consumer. Determine whether raw +0x1260C is copied into a runtime callback table or parsed as a scalar/operand. Search for references to resource ID 699 through the generic raw/compressed resource queues and trace any code that performs jalr through the resulting record. Do not mark this as another active PAD caller until those steps prove it.

**Progress:** overall documentation remains 76%. This is a new cross-resource xref lead, not a closed PAD/runtime-reachability track.


## 2026-12-09 statistical correction: the resource-699 0x80013340 word is not evidence of a pointer table

**Supersedes the preceding description of the resource-699 literal as a “strong candidate” stored callback/function address.**

- Resource 699 is 142,515 bytes long (0x22CB3), or 35,628 aligned 32-bit words.
- It contains 21 aligned words whose values fall in the broad KSEG-like numerical interval 0x80010000–0x8008FFFF. Of these, nine are 4-byte-aligned values.
- Using the observed byte frequencies within this payload as an independent-byte baseline, the expected count of aligned words in that broad interval is approximately 21.53. The observed count is 21. Thus the payload is not enriched for pointer-shaped values relative to this simple baseline; these values can arise naturally in its high-entropy/packed data.
- The exact word 0x80013340 at raw +0x1260C remains a confirmed byte sequence, and 0x80013340 remains a valid PAD/mouse helper address in the boot EXE. However, the word's presence alone does not establish a stored pointer, callback, relocation, or code reference. Under the observed global byte frequencies, an independent-byte model predicts roughly 0.215 occurrences of this exact four-byte sequence among all aligned words in the supplied 46 MB container; a single match is therefore not statistically decisive.
- Resource 699 still has no direct aligned JAL to 0x80013340. No code has yet been shown to read raw +0x1260C as an address or call through it.

**Interpretation boundary:** reclassify this item as an **unclassified exact literal / likely chance match until a reader proves otherwise**. It is not an xref, not a second mouse callback, and not a proven function pointer. Do not spend further effort tracing it as a callback unless the resource format or consuming code shows that the field is interpreted as an address.

**Next:** prioritize a positive code/data-flow route from the resource-699 loader and its parsed record consumer. If no such route can be tied to +0x1260C, keep the literal out of the PAD caller graph and resume the documented reachability investigation for 0x80015DE0 / resource-3 entrypoints.

**Progress:** overall documentation remains 76%.


## 2026-12-09 correction: resource-566 apparent J-to-dispatcher word is data, not a proven code xref

**Withdraw the preliminary report that resource ID 566 contains a new executable entry to 0x80015DE0.**

- Directory entry 566 points to file offset 0x2008000 and has size 0x2F682. Its leading bytes form a structured data header/table; the payload contains Japanese CP932 dialogue strings and mixed binary records. It is not established as an executable MIPS overlay.
- At raw offset 0x2A174 the four bytes are 08 00 57 78, little-endian word 0x08005778. If incorrectly disassembled as MIPS code at the hypothetical overlay VA 0x80095F2C, that word decodes as J 0x80015DE0.
- The surrounding bytes from raw 0x2A0F4 through 0x2A274 do not form a plausible MIPS function/control-flow region. They are high-entropy resource data. No MIPS function prologue or coherent neighboring instruction sequence establishes that this word is executable.
- Under the observed per-byte frequencies of this payload, an independent-byte baseline predicts approximately 0.000468 occurrences of the exact four-byte sequence 08 00 57 78 in aligned words of this file. The single occurrence is a data coincidence candidate, not enough to promote the record to code.
- Therefore the RID566 word is **not a code xref** and must not be added to the dispatcher call graph. The prior progress message reporting a new entry from RID566 is withdrawn.
- The all-payload raw-byte scan is useful only as a candidate generator. Any apparent J/JAL hit in payload IDs outside the established code overlays must first be classified by the containing resource's format and execution/loading path. The earlier no-caller result for 0x80015DE0 in the boot EXE and code-bearing overlays 0–3 remains unchanged.

**Next:** continue from the genuine code-bearing images and their verified entry/callback tables. Keep arbitrary instruction-shaped words inside script, dialogue, texture, or compressed resources out of the executable xref graph unless an executable consumer proves they are code.

**Progress:** overall documentation remains 76%.


## 2026-12-09 checkpoint: the PAD mapper has a concrete boot path and a variable 0–12-call batch

### Confirmed boot-entry chain

- The PS-X entry routine at 0x80042D24 calls primary initializer 0x80012B14 at 0x80042DC0 (entry path previously documented).
- 0x80012B14 performs PAD/DMA callback setup (0x80013088 at 0x80012B54), registers the two BIOS PAD buffers through 0x80013150 at 0x80012B5C, runs CD/audio setup and sound-pool initialization, then calls 0x80017070 at 0x80012BAC.
- 0x80017070 calls 0x80016E6C at 0x80017078, then calls 0x80029898 at 0x80017080.
- 0x80029898 is a directly reached initialization/state-processing routine. In its later branch it calls 0x800275A4 at 0x80029B88.
- 0x800275A4 calls 0x80028F2C at 0x800278DC; 0x80028F2C calls 0x80019B7C at 0x80029050; 0x80019B7C calls the PAD checker/mapper 0x80012D80 at 0x80019BEC.
- Thus there is a statically direct, boot-reachable call chain from the PS-X entry's primary initializer into 0x80012D80. This is a real startup/state-processing path, not a proof of one-call-per-VBlank input polling.

### Confirmed batching semantics inside the PAD-checker caller

- 0x80028F2C sets a record pointer to s0, a parallel output pointer to sp+0x10, then iterates exactly 12 records with stride 0x38: index counter a0 starts at 0, increments at 0x80029034, and the loop terminates when it is no longer <12 at 0x80029038–0x80029040.
- For each record, it checks byte record+0x56 at 0x80028FF0–0x80028FFC. Only records with that byte equal to 1 take the active branch and append a pair of context pointers to the local array.
- After the 12-record scan, the function calls 0x80019B7C once at 0x80029050, passing the local context array at sp+0x10; the callee iterates the contexts prepared by the scan.
- Inside 0x80019B7C, the only PAD mapper call is at 0x80019BEC. It executes once per 0x80019B7C invocation. The subsequent inner retry/update loop (0x80019BF4–0x80019C44) repeats object processing but does not call 0x80012D80 again.
- Therefore, for one 0x80028F2C pass, the number of PAD-mapper invocations is the number of its 12 records whose +0x56 byte equals 1: 0 through 12. The mapper repeat counters (0x10 initial delay / 0x04 repeat interval) count these invocations, not frames and not necessarily one tick per outer state pass.
- 0x800275A4 reaches 0x80028F2C only along its selected record/state branch. Its parent 0x80029898 is called by 0x80017070 on the confirmed primary boot chain and can revisit its state-processing path while waiting for the resource/state result. This explains why the observed mapper call frequency is data/state dependent; do not convert the counters to time without a frame-synchronous caller and proven cadence.
- The other direct 0x80012D80 sites in boot loops that clear gate 0x80063AA4 remain separate. Those calls still update PAD mapping but specifically cannot enter the conditional secondary-resource branch while their local gate is forced to zero.

**Conclusion:** the repeat/debounce unit is definitively a PAD-mapper invocation. A representative boot path batches up to 12 active per-record contexts into one checker pass; neither “one per frame” nor a fixed rate is supported.

**Next:** continue classifying the remaining direct checker call sites by outer owner and gate state, then inspect whether any proven steady-state update caller supplies a frame-synchronous cadence. Keep the 76% overall project progress unchanged until the input research track itself closes.


## 2026-12-09 correction: the 0x80019B7C retry loop calls the PAD mapper again through 0x80019CE8

**Supersedes the preceding statement that the 0x80019BF4–0x80019C44 retry/update loop does not invoke 0x80012D80 again.**

- The initial invocation of 0x80019B7C calls 0x80012D80 at 0x80019BEC.
- After the object-update helpers, 0x80019B7C reads halfword object+0x19E at 0x80019C2C and compares it with value 1 in s1. If equal, it exits the loop. If not equal, it calls 0x80019CE8 at 0x80019C3C, then jumps back to 0x80019BF4 at 0x80019C44.
- Helper 0x80019CE8 itself calls 0x80012D80 at 0x80019D3C, after its reset/setup and 0x80014A98 call. Therefore each retry pass contributes another PAD-mapper invocation.
- The jump target is 0x80019BF4, not the function entry at 0x80019B7C. The initial 0x80019BEC call occurs once per 0x80019B7C invocation; each subsequent not-yet-complete retry adds one call through 0x80019CE8 / 0x80019D3C.
- 0x80028F2C still scans 12 records and includes a context only when that record's byte +0x56 equals 1. It then invokes 0x80019B7C once for the prepared context array. For each included context, total mapper calls are therefore 1 + the number of retry passes taken before object halfword +0x19E becomes 1.
- The previously reported 0–12 count describes only the initial 0x80019BEC entries for the 0–12 prepared contexts. It is not the total mapper-call count for one 0x80028F2C pass. No fixed retry bound or wall-clock/frame duration has been established.
- The reliable unit remains **one invocation of 0x80012D80 / 0x80013190**, not one frame. A single outer context pass may incur multiple mapper ticks while its object state is still pending.
- No high-level meaning is assigned to object+0x19E; its tested value and loop condition are confirmed, but the semantic state name is still open.

**Next:** determine what writes object+0x19E and what event/state transition makes it equal 1; then bound the retry loop and its relation to the input sampling cadence. Keep the 12-slot batch count separate from per-context retries.


## 2026-12-09 checkpoint: 0x80019B7C retry completion is gated by object state 40→41, not a frame timer

### Confirmed — state 40 setup and state-machine completion latch

- In the object initialization path, caller 0x80017684 invokes 0x800137B4 with a0=2, a1=8; its delay slot at 0x80017688 writes 0x28 (40) to the current object state halfword at object+0x16C.
- The 0x80019B7C update loop calls 0x8001C480 at 0x80019C0C. That dispatcher reads the same object+0x16C field and selects one of 42 handlers through the table at 0x800111F4.
- State 40 selects handler 0x8001C620. It obtains *(object+0x1384)+4, calls 0x8001383C, and when the returned value is zero checks *(object+0x1380)+0x38. If that field is zero it calls 0x80086C80, then returns without setting the completion latch.
- State 41 selects handler 0x8001C65C. It calls the same 0x8001383C test; when the return is zero, it writes halfword 1 to object+0x19E at 0x8001C670.
- 0x80019B7C checks object+0x19E at 0x80019C2C. If it is not 1, it calls 0x80019CE8, which invokes the PAD mapper 0x80012D80 at 0x80019D3C, then the loop repeats at 0x80019BF4. Once state 41's handler sets +0x19E=1, the loop exits through 0x80019C4C.
- Therefore object+0x19E is a completion latch for this wait/update loop. The repeat mapper's extra calls are bounded by the time/state it takes the object's state field to advance to 41 and for handler 41's 0x8001383C test to pass; they are not a fixed number of frames.

### Confirmed — state 40→41 transition checks in 0x8001DE98

- 0x8001DE98 is called from 0x8001B600. The caller 0x8001B4B8 contains that call; 0x8001B4B8 itself is called at 0x8001B960 when the selected object/event record passes the caller's validity/change checks.
- 0x8001DE98 reads the current state from object+0x16C; if it is already 41, it takes its completion/cleanup path. Otherwise it reads the status word at *(object+0x1380).
- For status 11, it scans 32 object-associated records (stride 0x84), checking each record's byte +0x1C8 and byte +0x1C6. If it finds a record with +0x1C8==1 and +0x1C6>=16, it leaves state 40 pending; if no such record exists, it calls 0x80086CF8, configures the 0x800137B4(0,16) progress/display state, then writes state 41 and sets flag bit 0 at object+0x16E.
- For other status values, it performs the corresponding 32-record scan (active marker +0x1C8 != 0 and byte +0x1C6 >= 16). If no qualifying record remains, it follows the same 0x80086CF8 + 0x800137B4(0,16) path and sets state 41.
- Additional branches can also set state 41 based on the associated status word and helper results: 0x8008757C(0/3) for status 0x22; status values in 5..7, 0x1B, 0x1D, or 0x2C; status 0x1C with 0x80087518(17) == -1; and status 0x2C with bit 0x0100 set at object+0x1258. These are exact branch predicates; semantic labels for the status codes remain unassigned.
- The unique direct caller of 0x8001DE98 in the base executable is 0x8001B600. Its containing input/event update path is therefore a concrete source of state-41 progression; the exact top-level scheduling cadence of that path remains to be mapped.

### Interpretation boundary for 0x8001383C

- 0x8001383C computes from globals 0x80063A4C, 0x80063A4E, and flag word 0x80063A50, clears 0x80063A4C, conditionally updates the records rooted at 0x80063A60 / 0x80063A90, and returns the resulting halfword from 0x80063A4C.
- Its callers in state handlers 40/41 use a zero return as the gate for the associated action/latch. The exact source-level name and wall-clock units of these globals are not yet established. Do not call them milliseconds, frames, or a VBlank timer.
- The repeat counters 0x10 and 0x04 still count invocations of the PAD mapper. The object wait loop can add one further mapper invocation per not-yet-complete retry through 0x80019CE8; total retry count is governed by state-40/state-41 progress and the 0x1383C gate, not a fixed frame interval.

**Next:** trace the top-level caller/scheduler of 0x8001B4B8 / 0x8001B600, and identify the writer/producer of status word *(object+0x1380) and the relevant per-record +0x1C8/+0x1C6 fields. Also audit the two resource-0 stores to offset +0x19E (0x800733E4, 0x80073A10) as separate stack-derived record writes; do not merge them with the current object's completion latch until their pointer bases are proven identical.

**Progress:** overall documentation remains 76%. The retry exit predicate is now linked to the object state machine, but status-code semantics and the input/event update scheduler remain open.


## 2026-12-09 correction: state 40 is cleared to state 0; a direct 40-to-41 completion link is not yet proven

**This supersedes the preceding shorthand that described 0x8001DE98 as the direct state-40-to-state-41 transition responsible for the 0x80019B7C wait-loop latch.**

### Confirmed state-40 handler behavior

- State index 40 in the dispatch table at 0x800111F4 selects handler 0x8001C620.
- Handler 0x8001C620 calls 0x8001383C with *(object+0x1384)+4. If the result is nonzero, it returns without changing the state.
- If the result is zero, it writes halfword zero to object+0x16C at 0x8001C638. Only after clearing the state does it read the status word through *(object+0x1380) and test its field +0x38. If +0x38 is zero it calls 0x80086C80; otherwise it returns.
- Thus successful execution of the state-40 handler clears state 40 to state 0 before its subsequent status/action branch. It does not directly set state 41.

### Confirmed state-41 latch behavior

- State index 41 selects handler 0x8001C65C. This handler calls the same 0x8001383C gate; when that helper returns zero, it writes 1 to object+0x19E at 0x8001C670.
- The wait loop in 0x80019B7C tests object+0x19E at 0x80019C2C. If the latch is not 1, it calls 0x80019CE8, which invokes PAD mapper 0x80012D80 at 0x80019D3C, then repeats the state-processing loop. This latch/test/retry mechanism is confirmed.

### What 0x8001DE98 proves — and does not prove

- The direct base-EXE call to 0x8001DE98 is at 0x8001B600, inside 0x8001B4B8.
- The two code-context callers found for 0x8001B4B8 are base callsite 0x8001B960 and resource-1 runtime callsite 0x80082D60 (resource-1 raw +0x16FA8). The latter is reached from resource-1 routine 0x80082718, itself called at 0x8001B744 from handler 0x8001B6E0.
- Dispatcher table entry 1 at 0x800111F8 selects 0x8001C5F0, which calls 0x8001B6E0. Thus the directly mapped base and resource-1 caller paths for 0x8001B4B8 are within state-1 handler processing.
- 0x8001DE98 can write state value 41 at several status-dependent branches (including 0x8001DF98, 0x8001E064, 0x8001E138, 0x8001E18C, and 0x8001E1DC). That write behavior is confirmed.
- However, these caller contexts do not yet establish that 0x8001DE98 is invoked as the continuation of the state-40 wait loop. The state-40 handler first clears the state to 0; any subsequent route through state 0 / state 1, or any asynchronous/computed path that invokes 0x8001B4B8 while the same wait-loop object remains active, has not yet been proved.
- Therefore, the earlier statement that 0x8001DE98 directly explains the state-40 wait loop's transition to state 41 is too strong. Keep the following facts separate: (1) state 40 clears to 0 in handler 1C620; (2) state 41 sets latch +0x19E in handler 1C65C; (3) function 1DE98 can produce state 41 from its state-1 processing caller path. The path joining these three facts remains **Open**.
- 0x80086C80 calls 0x800926C8 under its status-dependent branches. 0x800926C8 temporarily writes state 50 into object+0x16C and restores the saved state at 0x8009278C; it is not itself a confirmed state-41 producer.

**Next:** trace state-0 handler 0x8001AF04 and the other 0–41 handlers for a proven state-0/state-1 progression of the same object during 0x80019B7C, or identify a separate event/indirect caller that reaches 0x8001B4B8 during the wait. Keep the completion latch's actual exit path open until this link is proved.

**Progress:** overall documentation remains 76%. PAD mapping, repeat-call sites, and the independent state-handler operations are documented; the wait-loop completion cause is not closed.


## 2026-12-09 checkpoint: resource-0 stores at +0x19E are coordinate/record fields, not the wait-loop completion latch

**The two resource-0 stores previously listed as possible +0x19E writers have now been traced to a separate data context.**

- Both stores are inside the resource-0 routine beginning at runtime VA 0x80071EB8 (resource-0 raw offset 0x6100), which allocates a 280-byte stack frame and loads a manager/context pointer from global address 0x8008FC5C.
- At 0x80071EEC–0x80071F08, the routine loads *(0x8008FC5C+4) and *(0x8008FC5C+0) into local stack slots sp+0xB8 and sp+0xBC.
- The store at 0x800733E4 uses the pointer from sp+0xB8 as its base and writes a computed value to structure offset +0x19E. The value is formed from the halfword at manager-context offset +0x1F4, shifted left four bits, then increased by 0x49: value = (u16(index) << 4) + 0x49.
- The second store at 0x80073A10 also uses the sp+0xB8 pointer and writes another computed value to the same structure offset +0x19E; its source is again the manager-context halfword at +0x1F4, scaled by 16 and combined with a coordinate/bounds constant.
- These stores operate on a structure pointer obtained from the separate global manager context 0x8008FC5C. They do not use the active object pointer loaded from 0x80066628 by the wait-loop state handlers. Their stored values are computed coordinate/record data, not boolean value 1.
- Therefore 0x800733E4 and 0x80073A10 are **not producers of the wait-loop completion latch** at object+0x19E. This resolves the earlier audit note that explicitly listed these two stack-derived writes as needing separation; exclude them from the latch writer graph.

**Next:** continue tracing how the wait-loop object moves from state 0 after handler 40 clears +0x16C toward state 41, and identify the actual state-41/latch producer path for the same object. Treat the state-1 caller path through 0x8001B4B8 → 0x8001DE98 as a candidate only after same-object progression is proved.

**Progress:** overall documentation remains 76%.


## 2026-12-09 resolution: the wait loop itself advances object state 40 → 0 → 41 and sets its completion latch

**This closes the previously open same-object path from the state-40 wait setup to the state-41 handler that writes object+0x19E. It supersedes the earlier hypothesis that 0x8001DE98 or an external asynchronous path must provide the transition.**

### Confirmed loop order and same-object identity

- 0x80019B7C obtains the active object pointer from global 0x80066628 at 0x80019B9C and stores it in s0.
- Each wait-loop iteration starts at 0x80019BF4. After helpers 0x80019C74 and 0x80019D6C, it calls 0x8001E094 at 0x80019C04, then calls the 42-state dispatcher 0x8001C480 at 0x80019C0C.
- 0x8001E094 independently loads the same object pointer from 0x80066628 at 0x8001E0A0. It reads object+0x16C and *(object+0x1380); this proves the state producer and the wait loop operate on the same global object, not a separate record.
- 0x8001E094 has one direct aligned JAL caller in the inspected boot EXE and populated code overlays 0–3: the wait-loop call at 0x80019C04. It is not the neighboring 0x8001DE98 routine.

### Confirmed state-40 clearing and state-41 production

- The wait setup creates the object in state 40 (0x28) at 0x80017688.
- While object+0x16C is nonzero, 0x8001E094 takes its early exit to 0x8001E1E8; it does not evaluate its state-zero status branches.
- In the same loop iteration, dispatcher 0x8001C480 selects state-40 handler 0x8001C620. That handler calls 0x8001383C; if the result is nonzero it leaves state 40 pending. If the result is zero, it writes zero to object+0x16C at 0x8001C638, then conditionally calls 0x80086C80 based on *(object+0x1380)+0x38.
- On the next loop iteration, 0x8001E094 now sees object+0x16C==0 and evaluates the status predicates below. When a predicate is met, it writes 41 (0x29) to object+0x16C and sets bit 0 of object+0x16E.
- The same iteration then reaches 0x8001C480, which dispatches state 41 to handler 0x8001C65C. That handler calls 0x8001383C; when its result is zero, it writes halfword 1 to object+0x19E at 0x8001C670.
- Returning to 0x80019B7C, the loop tests object+0x19E at 0x80019C2C. If it equals 1, it exits to 0x800176AC. If not, it calls 0x80019CE8, which performs another PAD mapper invocation at 0x80019D3C, and repeats. Thus the object-state transition and state-41 handler are the concrete in-loop mechanism that can satisfy the latch.

### Confirmed state-zero predicates in 0x8001E094

The routine first requires object+0x16C==0, then branches on the status word at *(object+0x1380):

- **Status 3:** reads object+0x13BE, derives an entry address as object + 0x469F + 10*(8*index+2), and loads a signed selector byte. If that byte is -1, no transition is made. Otherwise it derives object + 39*selector, checks byte +0x1C8, and proceeds only when that byte is zero. It calls auxiliary routine 0x80092518, calls 0x800137B4(0,16) with the observed delay-slot store clearing global 0x80066638, then writes state 41 and sets flag bit 0 at object+0x16E (0x8001E138–0x8001E140). The helper 0x80092518 performs additional status-3 record/sequence processing; its internal details are documented separately and are not needed to establish the state write.
- **Status 0x1C:** calls resource-1 routine 0x80087518(17). That helper scans the 32 records rooted at object+0x1A8 with stride 0x84; it considers records whose byte +0x1E is at least 16 and compares the first byte of the pointer stored at record +0x10 with the requested value 17. It returns the matching record index or -1. Only when it returns -1 does 0x8001E094 call 0x800137B4(0,16), set the observed global flag at 0x80066638, write state 41, and set bit 0 at object+0x16E (0x8001E15C–0x8001E194).
- **Status 0x2C:** checks object+0x1258 & 0x0100. If the bit is set, it calls 0x800137B4(0,16) (with the delay-slot store clearing global 0x80066638), writes state 41, and sets bit 0 at object+0x16E (0x8001E1B0–0x8001E1E4).

These are exact observed branch predicates. Higher-level names for status codes 3, 0x1C, and 0x2C, and the semantic meaning of global 0x80066638, remain unassigned.

### Corrections to prior state-handler notes

- The state-41 stores at 0x8001E138, 0x8001E18C, and 0x8001E1DC belong to function 0x8001E094, not 0x8001DE98. The earlier grouping of those addresses under 0x8001DE98 was a function-boundary error and is withdrawn.
- 0x8001DE98 remains a separate status/state handler reached through 0x8001B600 from the state-1 processing path. Its behavior must not be used as evidence for the 0x80019B7C wait-loop latch.
- The two resource-0 stores at 0x800733E4 and 0x80073A10 remain unrelated coordinate/record fields based on the separate context pointer from 0x8008FC5C; they are not writers of this boolean latch.
- The retry path is therefore no longer an open “who sets state 41?” question. The in-loop status/state producer is 0x8001E094; what remains open is the upstream production/meaning of its status word and the exact behavior/timing of gate helper 0x8001383C.

**Next:** trace writers and lifecycle of *(object+0x1380) and object field +0x13BE; identify the source of the status values and selected record index. Separately map the producer and cadence behind 0x8001383C globals 0x80063A4C/0x80063A4E/0x80063A50. Keep the mapper's 0x10/0x04 repeat counters in invocations, not frames.

**Progress:** overall documentation remains 76%. The wait-loop completion path is now closed at instruction level; status semantics and helper timing remain open.


## 2026-12-09 checkpoint: 55-row input-state dispatch table and source of object subrecord progress fields

### Correct address for the 55×7 state dispatch table

- In `0x800275A4`, the static table base is built as `lui v0,0x8006; addiu s3,v0,-17532`. The signed low immediate produces **`0x8005BB84`**, not `0x8006BB84`. This is loaded PS-X EXE data.
- The row address is `0x8005BB84 + state_index*7`. The index is read from halfword `record+8`; the function calculates `index*8 - index`.
- The table has exactly 55 seven-byte rows for indices 0–54. Every row's byte `+3` equals its own row index. This has been checked against the actual loaded EXE bytes; e.g. row 0 byte +3 = 0, row 11 byte +3 = 11, row 34 byte +3 = 34, and row 54 byte +3 = 54.
- This is not a freely varying external status value. The state value passed onward to `0x80028F2C` is the record's own current state index, confirmed both by the identity `table[index].byte[3] == index` and by the caller loading that byte immediately before the call.

### Table consumer and direct boot call path

- A complete aligned JAL census of the loaded PS-X EXE finds exactly one direct caller of `0x800275A4`: `0x80029B88`.
- `0x80029898` allocates and clears a 0x500-byte buffer at global `0x800666E0`, initializes its leading record bytes, builds/copies associated tables, then enters its state-processing loop at `0x80029B28`.
- In that loop, the code calls `0x8006CF94` to obtain a state/result value (`s1`), conditionally calls `0x8002A808` with flag 2 or 0 while the result is 1 or 2, then invokes `0x80016144` and calls `0x800275A4(0x800666E0, s1)` at `0x80029B88`. If the returned value differs from the loop's current comparison value, it repeats; otherwise it loads resource index 0 and calls `0x80077514` before restarting the outer loop.
- `0x80029898` is called by `0x80017070` at `0x80017080`; `0x80017070` is on the primary boot-initialization path from `0x80012B14`. Thus this state-table consumer is connected to the boot path, not merely an unreferenced helper.
- Inside `0x800275A4`, the seven row bytes are consumed in separate stages:
  - `+0`: if not 0xFF, passed as first argument to `0x800811E0(record)` in stage 0.
  - `+1`: if not 0xFF, passed to `0x8008D484(record)` in stage 1.
  - `+2`: if not 0xFF, passed to `0x800811E0(record)` in stage 2, with a special conditional remap of value 39 to 40 for one record-byte condition.
  - `+3`: copied state index, passed to `0x80028F2C(record, state_index, flag)`.
  - `+4`: passed to `0x800869C0(record)` in its later stage.
  - `+5`: conditionally passed to `0x800811E0(record)`.
  - `+6`: conditionally passed to `0x800811E0(record)`; observed special substitutions include 54→55 and 69→70 under record-byte conditions, and 17/19 remaps to 109/110 under a global flag test.
- The table's raw selectors and branch conditions are confirmed. High-level names for the seven columns and the external behavior of helper IDs are deliberately left unassigned until their helper bodies/callers are traced.

### The wait-loop context is a stack record carrying both state ID and caller flag

- `0x80028F2C` scans 12 input records at 0x38-byte stride, checking byte `+0x56 == 1`. For each active one it prepares a context containing pointers to the main object's corresponding 0x84-byte subrecord and to the relevant 0x38-byte source record.
- Immediately before calling `0x80019B7C`, it stores the state ID (`a1`, copied from table byte +3) at local context offset `+0`, the input-record base pointer at context offset `+0x34`, and the caller flag (`a2`) at context offset `+0x38`.
- `0x80019B7C` passes that context pointer to `0x80017530`; the latter stores it at `object+0x1380`. Thus `object+0x1380` is a pointer to this stack context, not a standalone status integer.
- `0x8001DE98` reads `*(object+0x1380)` and then its first word, which is the copied input/event state index (same as `record+8`). The state-40 handler's read of `context+0x38` is the caller flag, not a separate status table field. This supersedes any description that treats `*(object+0x1380)` as an opaque external status value.

### Proven producer of the 32 main-object subrecord fields +0x1C6/+0x1C8

- `0x80017530` is called only from `0x80019B8C` in the base EXE. It calls main object loader `0x80017D3C` at `0x80017650`.
- `0x80017D3C` obtains main-object base from global `0x80066628`, gets the current input/event state index from the context pointer saved at `object+0x1380`, and selects a 28-byte per-state descriptor row at `0x80057DAC + index*28`.
- In the primary subrecord population loop (count = halfword descriptor field +0x0C), each source pointer from descriptor field +0x10 is used to populate one object subrecord at stride 0x84:
  - source dword +0 → object subrecord +0x1B8;
  - source byte +4/+5 → +0x1D8/+0x1D9;
  - source byte +7 → +0x1C6;
  - high nibble of source byte +6 → +0x1C8;
  - source byte +6 low nibble → +0x1DB;
  - source byte +8/+9 → +0x20A/+0x20B;
  - +0x1C9 is initialized to 1.
- In the optional secondary subrecord population loop (count = halfword descriptor field +0x14, source pointer array at descriptor field +0x18), the code writes object +0x1B8/+0x1D8/+0x1D9, initializes +0x1C8 to 0, writes source byte +3 to +0x1C6, takes low nibble of source byte +2 into +0x1DB, and stores the high nibble of another referenced byte into +0x1C9.
- This proves +0x1C6 and +0x1C8 are seeded from per-state resource descriptors and source subrecords during object construction; they are not PAD report bytes and are not written by the BIOS PAD driver.
- The other apparent aligned writes found at `0x8004F7DC/0x8004F800` use the hardware SPU base pointer `*(0x800631E8)=0x1F801C00`, so their offsets 0x1C6/0x1C8 are SPU register addresses. They are **not** writes into the object's 0x84-byte records.

### Existing runtime updates to subrecord progress

- `0x8001D48C` scans the 32 object subrecords beginning at the index in `object+0x1A2`. It reads `+0x1C6`; values below 16 take the non-progress branch. For `+0x1C6 == 24`, it adds the halfword at `+0x1C2` to `+0x1BE`, clamping at 10000. Otherwise it subtracts `+0x1C2` from `+0x1C0`; when the signed result becomes negative it writes 16 back to `+0x1C6` and clears `+0x1C0`.
- The main-object event/state handler `0x8001DE98` tests these seeded/updated fields: for input state 11 it searches for subrecords with `+0x1C8 == 1` and `+0x1C6 >= 16`; for other state classes it searches for `+0x1C8 != 0` and `+0x1C6 >= 16`. These conditions govern whether its state-41 branch is allowed.
- This connects the previously unresolved +0x1C6/+0x1C8 fields to a concrete resource-driven per-object subrecord population path. The semantics of the original source bytes and the named meaning of the 16/24 thresholds remain open.

**Next:** decode the 28-byte per-state descriptor rows at `0x80057DAC + index*28` for the event-state indices used by the 55-row table; trace the producer of the primary/optional source-pointer arrays (+0x10/+0x18), then inspect helpers `0x800811E0`, `0x8008D484`, and `0x800869C0` without assigning semantic names from table values alone. The same-object 40→0→41 wait-loop transition is closed by the later instruction-level proof; keep only the upstream meaning of object+0x1380 and the timing/input behavior of 0x8001383C open.

**Progress:** overall documentation remains **76%**. The state-index source, boot call path, +0x1380 context layout, and +0x1C6/+0x1C8 resource producer are now established; state-table column semantics remain open; the same-object 40→0→41 progression is closed, while upstream object+0x1380 meaning and 0x8001383C timing remain open.


## 2026-12-09 checkpoint: 28-byte per-state descriptor format and resource/subrecord loading are recovered

### Confirmed layout of the 55-entry descriptor table at 0x80057DAC

Each descriptor is exactly 28 bytes (14 little-endian halfwords), indexed by the same state ID used by the 55×7 selector table at 0x8005BB84.

| Offset | Observed use |
|---:|---|
| +0x00 | Compressed resource ID; loaded by 0x800148FC |
| +0x02 | Compressed resource ID; loaded by 0x800148FC |
| +0x04 | Compressed resource ID; loaded by 0x800148FC |
| +0x06 | Compressed resource ID; loaded by 0x800148FC |
| +0x08 | Audio/VAB selector passed to 0x800210C8 |
| +0x0A | Raw indexed resource ID; loaded by 0x8001479C |
| +0x0C | Primary subrecord count |
| +0x0E | Zero in the inspected rows; no semantic use assigned |
| +0x10 | Pointer to primary descriptor array |
| +0x14 | Optional/additional subrecord count |
| +0x16 | Zero in inspected rows; no semantic use assigned |
| +0x18 | Pointer to optional/additional descriptor array |
| +0x1C | Zero in inspected rows; no semantic use assigned |

The disassembly of 0x80017D3C establishes each use: it computes row = 0x80057DAC + state_id*28; loads the four compressed resource IDs; loads the raw resource at +0x0A; reads counts and pointers at +0x0C/+0x10/+0x14/+0x18; and resolves the +0x08 value through 0x800210C8. That lookup returns a triplet: triplet[0] is loaded through 0x800148FC, triplet[1] through 0x8001479C, and the resulting header/body pair is passed to 0x80013C58. The returned VAB ID is saved at main-object +0x13C6. A second call 0x80013CC8 stores its result at +0x13C4. The loader then loads fixed compressed resources 476 and 477 into object-relative regions +0x8C3B4 and +0x913B4.

### Selected rows used by the state-40/state-41 event checks

The following values were read directly from the loaded EXE, not inferred from neighboring records:

| State index | Compressed IDs (+0/+2/+4/+6) | VAB selector (+8) | Raw ID (+A) | Primary count | Optional count |
|---:|---|---:|---:|---:|---:|
| 5 | 0x1A, 0x45, 0x58, 0x67 | 0x0B | 0x7D | 10 | 6 |
| 6 | 0x1C, 0x46, 0x56, 0x68 | 0x0D | 0x7E | 9 | 6 |
| 7 | 0x1E, 0x47, 0x57, 0x69 | 0x0E | 0x7F | 7 | 6 |
| 11 | 0x22, 0x49, 0x5C, 0x6B | 0x0C | 0x83 | 19 | 7 |
| 27 | 0x16, 0x43, 0x56, 0x65 | 0x0E | 0x93 | 12 | 5 |
| 29 | 0x32, 0x51, 0x5F, 0x73 | 0x0A | 0x95 | 5 | 5 |
| 34 | 0x1A, 0x45, 0x58, 0x67 | 0x0B | 0x9A | 10 | 6 |
| 44 | 0x22, 0x49, 0x5C, 0x6B | 0x0C | 0xA4 | 19 | 7 |

State 44 reuses the same primary/optional descriptor arrays as state 11 (0x800563F0 and 0x8005798C) and the same four compressed resource IDs / VAB selector, but has a different raw resource ID (0xA4 versus 0x83).

### Primary and optional subrecord array format

- The primary array at row +0x10 uses a 12-byte stride. The first dword of each entry is a pointer to a source record. The selected rows contain 5–19 such entries; a fixed 32-entry stack workspace is used during population/sorting.
- The optional array at row +0x18 uses a 4-byte stride. During population, its entries are followed through a secondary pointer to their source data; the count is limited by the row's +0x14 value.
- Both arrays feed the main object's 0x84-byte subrecords. The main object base is global 0x80066628. The loader clears/initializes the scratch workspaces, prepares and sorts 32-entry index/key arrays, populates primary entries, then appends optional entries.
- For each primary source record pointed to by a +0x10 array entry, the loader writes:
  - source-record pointer → subrecord +0x1B8;
  - byte +4 → +0x1D8; byte +5 → +0x1D9;
  - byte +7 → +0x1C6;
  - high nibble of byte +6 → +0x1C8; low nibble of byte +6 → +0x1DB;
  - byte +8/+9 → +0x20A/+0x20B;
  - sets +0x1C9 = 1.
- For each optional source record reached through a +0x18 descriptor, the loader writes its referenced pointer → +0x1B8; source bytes +0/+1 → +0x1D8/+0x1D9; sets +0x1C8 = 0; source byte +3 → +0x1C6; low nibble of source byte +2 → +0x1DB; high nibble of source byte +2 → +0x1C9.
- This validates the producer of the +0x1C6/+0x1C8 fields used by 0x8001DE98. These values come from event/state-specific resource descriptor records, not from either BIOS PAD buffer.

### Per-state helper dispatch in 0x800275A4

- Before dispatching, 0x800275A4 loads overlay selector index 0 through 0x80014748; this is resource 0, not resource 1. Its runtime contents therefore must be decoded from resource-0 payload.
- It uses bytes 0, 1, 2, 5, and 6 of the companion seven-byte table at 0x8005BB84 as helper selectors:
  - byte +0 → resource-0 helper 0x800811E0;
  - byte +1 → resource-0 helper 0x8008D484;
  - byte +2 → 0x800811E0, with the observed 39→40 conditional remap;
  - byte +5/+6 → 0x800811E0 with the state/flag-specific substitutions already listed in the selector-table checkpoint.
- Other branches call 0x800869C0, 0x80029BD8, or state-specific handlers. Those call targets are kept separate from the 28-byte descriptor loader until their input/output semantics are independently traced.
- Resource-0 helpers 0x800811E0, 0x8008D484 and 0x800869C0 each allocate/initialize their own working objects and call 0x80012D80 internally (0x800811E0 at 0x80081330 and conditionally 0x80081404; 0x8008D484 at 0x8008D598 and additional branch sites; 0x800869C0 at 0x80086B10). This confirms that the per-state helper stages themselves contribute PAD-mapper invocations; it does not define a frame cadence.

**Interpretation boundary:** the resource IDs, lookup, array counts/strides, field copies, and direct helper calls are confirmed. High-level names for the four compressed resources, the raw resource, the VAB selector values, the 7-byte table columns, and the byte meanings in source subrecords remain unassigned.

**Next:** inspect the loaded content/headers for the four compressed resources and raw resource for selected state IDs 11/34/5–7/27/29/44; trace 0x800210C8's returned triplets and identify whether the VAB mapping reuses the same audio assets; then resolve helper consumers of per-record +0x1C6/+0x1C8. Preserve raw resource IDs as IDs until actual file contents are identified.

**Progress:** overall documentation remains **76%**. The descriptor-table schema and the resource-driven subrecord source are now established; resource semantics remain open; the same-object state-40/state-41 completion path is closed by the later proof.


## 2026-12-09 checkpoint: audio selector table resolves to paired VAB + SEQ containers; compressed resource outputs validated

### Audio selector lookup and resource triplets

- The lookup used by `0x800210C8` is the halfword table at `0x8005AB28`. The function computes `table + selector*2`, reads the base resource ID, and returns three halfwords `[base, base+1, base+2]` in temporary structure `0x80066678`.
- The selector mappings actually present in the 55-row state descriptor table are:

| Selector | Returned triplet |
|---:|---|
| 0x08 | 0x1B0, 0x1B1, 0x1B2 |
| 0x09 | 0x1B2, 0x1B3, 0x1B4 |
| 0x0A | 0x1B4, 0x1B5, 0x1B6 |
| 0x0B | 0x1B6, 0x1B7, 0x1B8 |
| 0x0C | 0x1B8, 0x1B9, 0x1BA |
| 0x0D | 0x1BA, 0x1BB, 0x1BC |
| 0x0E | 0x1BC, 0x1BD, 0x1BE |
| 0x0F | 0x1BE, 0x1BF, 0x1C0 |
| 0x10 | 0x1C0, 0x1C1, 0x1C2 |

- In this specific caller, `0x80017D3C` consumes triplet[0] and triplet[1]. It loads triplet[0] through compressed-resource loader `0x800148FC` into object buffer `G+0x843B4`; triplet[1] through raw-resource loader `0x8001479C` into temporary buffer `s4`. Triplet[2] is returned by the lookup but is not read by this call sequence; its role remains unassigned.

### Embedded VAB and sequence headers in the compressed triplet[0] output

- The compressed triplet[0] resources were regenerated with the same LZSS implementation whose per-byte dictionary wrap was verified against resource 6's exact expanded length. The earlier scratch `/tmp/rid1b*.dec` files were stale intermediate outputs and are not used for this result.
- All nine selector resources have the same decoded container prefix:
  - dword `+0x00 = 3`;
  - dword `+0x04 = VAB header offset in 32-bit words`;
  - dword `+0x08 = total expanded length in 32-bit words`;
  - byte offset `+0x0C` begins with `pQES` (bytes `70 51 45 53`);
  - byte offset `4 * dword[+0x04]` begins with `pBAV` (bytes `70 42 41 56`) followed by version byte `0x07`.
- The output length exactly equals `4 * dword[+0x08]` for every tested selector. The calculated VAB header pointer is therefore not a guess: it lands on the required `pBAV` signature in the actual decoded resource.
- `0x80017D3C` uses these exact offsets:
  - `0x80013C58(header = decoded + 4*dword[+4], body = triplet[1], id = -1)`;
  - `0x80013CC8(sequence = decoded + 4*dword[+0], VAB handle returned by 0x80013C58, arg = 1)`.
- The VAB path is independently confirmed by the callee: `0x80013C58 → 0x8004D394 → 0x8004D424`; `0x8004D424` loads the first header dword, checks `(word >> 8) == 0x00564142` and low byte `0x70`, i.e. exact little-endian bytes `pBAV`. On successful validation, `0x80013C58` calls the VAB body-transfer path `0x8004D7F4`. The sequence call separately receives the `pQES` header at decoded +0x0C, the signed VAB handle returned by `0x80013C58`, and literal argument 1; it does not receive the raw companion body pointer.
- This resolves the apparent failure reported in the earlier scratch inspection: it had examined stale decode files, not the current output of the verified decoder. The actual current outputs contain both embedded signatures at the exact pointers constructed by the executable.

### Exact decoded VAB/SEQ container values

| Selector | Triplet[0] | Expanded bytes | VAB offset (words) | VAB header VA-relative offset | Sequence header offset |
|---:|---:|---:|---:|---:|---:|
| 0x08 | 0x1B0 | 0x50E8 | 0x0F32 | 0x3CC8 | 0x0C |
| 0x09 | 0x1B2 | 0x7CA8 | 0x1922 | 0x6488 | 0x0C |
| 0x0A | 0x1B4 | 0x6230 | 0x1304 | 0x4C10 | 0x0C |
| 0x0B | 0x1B6 | 0x6C48 | 0x150A | 0x5428 | 0x0C |
| 0x0C | 0x1B8 | 0x475C | 0x0BCF | 0x2F3C | 0x0C |
| 0x0D | 0x1BA | 0x5AD8 | 0x10AE | 0x42B8 | 0x0C |
| 0x0E | 0x1BC | 0x5054 | 0x0E8D | 0x3A34 | 0x0C |
| 0x0F | 0x1BE | 0x47E4 | 0x0B71 | 0x2DC4 | 0x0C |
| 0x10 | 0x1C0 | 0x30F0 | 0x0634 | 0x18D0 | 0x0C |

- Raw companion body IDs are respectively 0x1B1, 0x1B3, 0x1B5, 0x1B7, 0x1B9, 0x1BB, 0x1BD, 0x1BF, and 0x1C1. They are loaded by `0x8001479C`, not passed through the LZSS decoder.
- For the state rows already listed above, this gives direct mappings: state 5→selector 0x0B→VAB resource 0x1B6/body 0x1B7; state 6→0x0D→0x1BA/0x1BB; state 7 and 27→0x0E→0x1BC/0x1BD; state 11 and 44→0x0C→0x1B8/0x1B9; state 29→0x0A→0x1B4/0x1B5; state 34→0x0B→0x1B6/0x1B7.

### Distinction from the four state-specific compressed graphics/resource blocks

- The four row fields at offsets +0/+2/+4/+6 are separate compressed resources, not the VAB/SEQ triplet above. In `0x80017D3C`, each is loaded through `0x800148FC`; its decoded buffer is then passed to `0x80013560` at the descriptor section addressed by `buffer + 4*word[buffer+0]`.
- `0x80013560` calls `0x80035330` to build one or two VRAM rectangle descriptors, then submits them through `0x80031348` (the established `LoadImage` wrapper). This establishes an image/VRAM-upload role for these four resources; no specific sprite, UI, or texture names are assigned yet.
- After the image submission, `0x80017D3C` separately copies the resource's header-selected auxiliary section into state-specific object regions via byte-copy helper `0x80030120`. The actual semantic names for these auxiliary tables remain open.
- Therefore keep the data families distinct:
  1. row +0/+2/+4/+6 = compressed image/descriptor resources (LZSS + LoadImage);
  2. row +0x08 selector → triplet[0] compressed VAB/SEQ header container + triplet[1] raw audio body;
  3. row +0x0A = a separate raw indexed data resource.

**Next:** trace the remaining open SEQ payload grammar and the consumer(s) of the separate 37-entry table; inspect the auxiliary sections copied from the four state-specific graphics resources; then tie the VAB/SEQ object fields at +0x13C4/+0x13C6 to the state handler's use/stop paths. Keep the 55×7 state helper selector columns as a separate task. The third triplet element is now narrowed to “written, no direct consumer found in the three direct lookup callers”; indirect use and intended meaning remain open. The same-object 40→0→41 completion path is closed.


## 2026-12-09 checkpoint: static callers of audio triplet lookup consume only slots +0 and +2

### Complete direct-caller audit of 0x800210C8

The original PS-X EXE from the supplied archive was scanned and the three direct JAL call sites to `0x800210C8` were disassembled:

| Call site | Selector source | Triplet fields consumed |
|---:|---|---|
| `0x800185B8` | `lhu record+8` | `+0`, `+2` |
| `0x8002A450` | literal `3` | `+0`, `+2` |
| `0x8002ABBC` | literal `0` | `+0`, `+2` |

At each site, the returned pointer is retained in a register. The halfword at result `+0` is passed to compressed-resource loader `0x800148FC`; result `+2` is passed to raw-resource loader `0x8001479C`. The decoded resource from result `+0` then supplies the VAB header offset through its dword `+4` and the sequence header through its dword `+0`; these are passed respectively to `0x80013C58` and `0x80013CC8`.

Function `0x800210C8` itself:
- indexes the halfword table at `0x8005AB28`;
- writes the selected base resource ID to `0x80066678`;
- writes `base+1` to `0x8006667A`;
- writes `base+2` to `0x8006667C`;
- returns the address `0x80066678`.

**Confirmed boundary:** the result slot at `+4` is populated on every call, but none of the three direct callers reads that slot. The complete static scan found no other direct instruction reference to global output slot `0x8006667C` beyond the store in `0x800210C8`. This does **not** prove that no indirect alias or non-static access exists, and it does not assign an intended semantic name to the third value. Record it as **written / no direct consumer found**, not as globally unused.

A potentially confusing load in the `0x8002A450` path was checked: `lhu 0x4($s18)` reads from `$s18 = $s20+0x98`, the destination buffer for the separate raw resource loaded at `0x8002A42C`. It is not a read from the lookup result pointer held in `$s17`, and therefore is not evidence that triplet slot `+4` is consumed.

### Sequence-open call path checked against the third slot

- `0x80013CC8` is a wrapper that forwards its sequence pointer and two signed 16-bit arguments to `0x80044A24`; the wrapper's only direct call to that function is at `0x80013CDC`.
- `0x80044A24` reads the 32-slot busy/unavailable bitmap at `0x8006A9C0`, chooses the first clear slot, marks it busy, and calls `0x80046BD4` to initialize each subrecord in that slot. `0x80046BD4` reads setup bytes from the SEQ cursor; its returned byte count advances the cursor. A return value of `-1` takes the error path.
- At `0x80044CCC`, the arguments are the allocated slot index, the subrecord index within that slot, the forwarded subrecord count/parameter, and the current sequence-data cursor. The accumulated cursor advances by the byte count returned from `0x80046BD4`; it is not derived from triplet output slot `+4`.
- `0x8006A928` is a separate 37-entry code-pointer table written by `0x80044A24`; `0x80046BD4` instead resolves the per-slot base pointer through the independent array at `0x8006A9C8`. The direct consumer of the 37-entry table remains open.

### Corrected open/closed ledger

- **Closed:** all three direct callers of `0x800210C8` have been enumerated; their use of result slots `+0` and `+2` is confirmed.
- **Open:** intended meaning and any indirect use of result slot `+4`; direct consumers of the 37-entry code-pointer table at `0x8006A928`; SEQ subrecord byte grammar and meanings of the per-record flag bits at `record+0x98`.
- **Closed earlier, stale in older summary text:** the same-object wait loop advances state `40 → 0 → 41` and sets its completion latch. The proof is recorded in the earlier section titled “resolution: the wait loop itself advances object state 40 → 0 → 41”. Do not list the same-object transition itself as open again.
- **Still open in that state-machine area:** upstream producer/meaning of `*(object+0x1380)` and the detailed timing/input semantics of `0x8001383C`.

**Next executable analysis step:** trace direct/indirect consumers of the 37-entry pointer table at `0x8006A928`, then classify the SEQ subrecord bytes consumed by `0x80046BD4` and the update routines selected by `record+0x98`. Keep this VAB/SEQ work separate from the independent XA selector-to-sector manifest.

**Progress accounting:** the direct-caller audit of `0x800210C8` is **100% complete (3/3 direct JAL callers)**. Overall technical-documentation progress remains **76%** under the existing ten-area equal-weight formula; none of those ten area scores has been changed without a defined sub-area denominator. This is not a port/build/playability percentage.


## 2026-12-09 correction and checkpoint: SEQ mask is a 32-slot allocation bitmap, not a command-type mask

The prior checkpoint incorrectly described `0x8006A9C0` as a handler-selection mask and `0x80046BD4` as a selected command handler. The original executable disproves that interpretation. The mask is a **32-slot busy/unavailable bitmap** for SEQ stream instances; `0x80046BD4` initializes one record inside an allocated slot.

### Confirmed pool configuration

- `0x80047C04` stores the configured slot count at `0x8006B248` and the number of subrecords per slot at `0x8006B24A`.
- It fills the 32-entry slot-base pointer array beginning at `0x8006A9C8`. For group index `g`, the base pointer is the supplied pool base plus `g * subrecord_count * 0xB0`. The `0xB0`-byte stride is confirmed by the per-record loops in both the initializer and update routine.
- Slots with indices from the configured slot count through 31 are marked unavailable in bitmap `0x8006A9C0`. The configured slots begin as free. This is why a set bit means “not allocatable”; for in-range slots it denotes an allocated/busy stream, while out-of-range bits are permanently set to exclude nonexistent slots.

### Confirmed allocate → update → release lifecycle

- `0x800449D0` clears the bitmap at `0x8006A9C0` during subsystem reset.
- `0x80044A24` scans bits 0–31 and selects the first clear bit. It sets that bit in `0x8006A9C0`, then calls `0x80046BD4` for each requested sequence subrecord. The call at `0x80044CCC` passes:
  - `a0`: allocated slot index;
  - `a1`: subrecord index within the slot;
  - `a2`: requested subrecord count/parameter forwarded from the wrapper;
  - `a3`: current SEQ-data cursor.
- `0x80046BD4` resolves the slot base through `0x8006A9C8 + slot_index*4`, adds `subrecord_index*0xB0`, initializes that record, and reads its setup bytes from the supplied SEQ cursor. Its returned byte count is added to the cursor before the next record is parsed. The data grammar and semantics of the record fields are still open.
- The stream-update routine begins at `0x80043064`; its slot traversal begins at `0x800430C8`. It iterates the configured slot count, skips slots whose bitmap bit is clear, and for each allocated slot walks the configured subrecords at `0xB0`-byte intervals. It tests per-record flags at `record+0x98` and dispatches update routines. Confirmed branches include bit masks `0x01`, `0x02`, `0x04`, `0x08`, `0x10`, `0x20`, `0x40`, and `0x80`; the associated update addresses are `0x80043A24`, `0x80043984`, `0x80047914`, `0x800442F4`, `0x800432D4`, `0x800435E4`, and `0x80048164` (the last is used for both `0x40` and `0x80`). The `0x04` branch clears the record flags after its handler.
- `0x80044354` is the slot release/teardown routine: it performs lower-level per-slot shutdown calls, clears the corresponding bitmap bit, and resets the configured subrecord fields for that slot. It therefore makes an in-range slot allocatable again.
- The bitmap's direct lifecycle is now closed: reset → free-slot search/mark → per-frame active-slot update → slot release/clear. The precise semantic names of the per-record flags and the SEQ byte grammar remain open.

### Separate table at 0x8006A928

Function `0x80044A24` also writes 37 code pointers into a separate table spanning `0x8006A928` through `0x8006A9B8`. This table is distinct from the bitmap at `0x8006A9C0` and the slot-base pointer array at `0x8006A9C8`. Do not describe the 37-entry code-pointer table as the bitmap or as the slot pointer array. Its direct consumers have not yet been traced.

### Corrected open/closed ledger and next action

- **Closed:** selector lookup table and all nine previously documented selector/resource pairs; direct caller census for `0x800210C8` (3/3); VAB/SEQ container signatures and VAB/SEQ loader hand-off; 32-slot SEQ allocation, update gating, and release lifecycle.
- **Open:** meaning/indirect use, if any, of triplet output slot `+4`; the direct consumer(s) of the 37-entry table at `0x8006A928`; SEQ subrecord byte grammar and semantic meaning of the eight observed per-record flag bits; the state of the resource-specific graphics auxiliary tables and the 55×7 state dispatch columns.
- **State-machine correction:** the same-object wait loop's `40 → 0 → 41` transition and completion latch are already proved in the earlier “wait loop itself advances object state 40 → 0 → 41” section. They are **not open**. The upstream producer/meaning of `*(object+0x1380)` and the detailed timing/input semantics of `0x8001383C` remain open.
- **Next executable analysis step:** trace direct/indirect consumers of the 37-entry pointer table at `0x8006A928`, then classify the SEQ record data consumed by `0x80046BD4` and the update routines selected by `record+0x98`. Keep that work separate from the independent XA selector-to-sector mapping.

### Progress checkpoint

The SEQ stream-slot lifecycle subtask is **100% complete for the bounded lifecycle question** (configuration, allocation, update gating, and release all have instruction-level evidence). The broader SEQ payload interpretation is still open. The repository's aggregate **76%** remains the historical ten-area equal-weight score; this stream-lifecycle subtask was not a separately weighted row in that formula, so the aggregate cannot honestly be claimed to have increased from this finding alone. This is a documentation/reverse-engineering score, not a port or playability score.


## 2026-12-09 SEQ record-parser checkpoint: header prefix, timing field and 7-bit continuation cursor

### Record initializer 0x80046BD4

Directly confirmed from the PS-X EXE:

- It resolves the configured slot base from pointer array `0x8006A9C8`, then selects a `0xB0`-byte subrecord using the subrecord index.
- For subrecord index 0 only, the first input byte is checked as either ASCII `p` or `S`. The `p` branch advances the cursor by 2 bytes. The `S` branch checks the byte at input offset +5; it accepts zero and advances the cursor by 8 bytes, otherwise it takes the error path and returns `-1). Other subrecord indices skip 2 bytes without this prefix check.
- It reads a two-byte big-endian value and stores it at record +`0x50`.
- It then reads a three-byte big-endian value. The code divides constant `0x03938700` (60,000,000 decimal) by that value and stores the quotient/remainder-derived timing values in the record (including +`0x8C`, +`0x94`, +`0x52`, and +`0x54`). A zero divisor reaches the explicit MIPS divide-by-zero break path.
- The parser next consumes additional per-record bytes, saves its evolving input cursor at record +0, and calls helper `0x80044144). The exact semantic names of these fields and the meaning/units of the 60,000,000 divisor remain open.

### Variable-length cursor helper 0x80044144

A direct JAL scan finds 24 call sites to `0x80044144`, including the call from `0x80046BD4). Its exact behavior is now bounded:

1. It reads one unsigned control byte from the current cursor stored at the subrecord's +0 and advances that cursor by one.
2. A zero byte returns zero without changing the secondary pointer at subrecord +`0x88).
3. If bit 7 is clear, the byte itself is the value.
4. If bit 7 is set, the low seven bits are accumulated with subsequent bytes as a 7-bit continuation integer: each prior value is shifted left by 7 and combined with the next byte's low seven bits; reading continues while the current byte has bit 7 set.
5. The helper multiplies the decoded value by 10 and adds that byte distance to the secondary pointer at subrecord +`0x88). The returned value is the same `10 × decoded_value` distance.

This proves a 7-bit continuation encoding and a 10-byte unit for this cursor operation. It does **not** yet prove whether the unit counts event records, commands, or another fixed-width data item; keep that name unassigned until the callers and pointed-to blocks are decoded.

### Bounded SEQ/VAB workstream progress

The VAB/SEQ workstream now has an explicit six-item denominator:

| Item | Completion | Evidence boundary |
|---|---:|---|
| Selector lookup and resource triplets | 100% | All documented selector rows mapped |
| Direct lookup caller census | 100% | 3/3 direct JAL callers and consumed fields traced |
| pBAV/pQES signatures and loader hand-off | 100% | Header checks, offsets, VAB transfer and SEQ open traced |
| 32-slot pool configuration/allocation/update/release | 100% | Configure, choose-free, mark-busy, update gating and release proven |
| SEQ record initializer/field grammar | 25% | Prefix alternatives, BE16/BE24 fields, timing arithmetic and helper call mapped; remaining fields/meaning open |
| Triplet output +4 intended/indirect use | 0% | No direct caller read found; indirect use and intent unresolved |

**VAB/SEQ workstream: 70.8%** (4.25 of 6 equally weighted items). This is separate from the XA sector/event-name workstream.

The previous aggregate of 76.0% averaged 10 areas and omitted VAB/SEQ as a separately weighted area. Adding this distinct 11th area (70.8%) gives a **rebased aggregate of 75.5%**: `(760.0 + 70.8) / 11 = 75.5`. The lower normalized number is a denominator correction, not lost work. Use 75.5% as the current aggregate from this checkpoint onward; preserve earlier 76.0% entries as historical snapshots.


## 2026-12-09 checkpoint: 37-entry SEQ dispatch table has two confirmed parser consumers

### Table construction and exact slot contents

The original PS-X EXE was re-disassembled from the supplied `SLPS_014.65`. Function `0x80044A24` builds the function-pointer table at `0x8006A928`. Its stores cover offsets `+0x00` through `+0x90) with a 4-byte stride: exactly 37 entries.

| Slot | Table VA | Handler VA |
|---:|---:|---:|
| 0 | 0x8006A928 | 0x80046A84 |
| 1 | 0x8006A92C | 0x80046B64 |
| 2 | 0x8006A930 | 0x800465D4 |
| 3 | 0x8006A934 | 0x800468B4 |
| 4 | 0x8006A938 | 0x80046684 |
| 5 | 0x8006A93C | 0x80044D34 |
| 6 | 0x8006A940 | 0x80044DB4 |
| 7 | 0x8006A944 | 0x80045204 |
| 8 | 0x8006A948 | 0x800452D4 |
| 9 | 0x8006A94C | 0x800453A4 |
| 10 | 0x8006A950 | 0x80045494 |
| 11 | 0x8006A954 | 0x800455D4 |
| 12 | 0x8006A958 | 0x800456D4 |
| 13 | 0x8006A95C | 0x80045814 |
| 14 | 0x8006A960 | 0x80045884 |
| 15 | 0x8006A964 | 0x80045544 |
| 16 | 0x8006A968 | 0x800458F4 |
| 17 | 0x8006A96C | 0x800459B4 |
| 18 | 0x8006A970 | 0x80045A44 |
| 19 | 0x8006A974 | 0x80045B04 |
| 20 | 0x8006A978 | 0x80045B94 |
| 21 | 0x8006A97C | 0x80045C24 |
| 22 | 0x8006A980 | 0x80045DD4 |
| 23 | 0x8006A984 | 0x80045E94 |
| 24 | 0x8006A988 | 0x80045F44 |
| 25 | 0x8006A98C | 0x80045FF4 |
| 26 | 0x8006A990 | 0x800460A4 |
| 27 | 0x8006A994 | 0x80046164 |
| 28 | 0x8006A998 | 0x80046214 |
| 29 | 0x8006A99C | 0x800462C4 |
| 30 | 0x8006A9A0 | 0x800463A4 |
| 31 | 0x8006A9A4 | 0x80046444 |
| 32 | 0x8006A9A8 | 0x800464E4 |
| 33 | 0x8006A9AC | 0x80046514 |
| 34 | 0x8006A9B0 | 0x80046544 |
| 35 | 0x8006A9B4 | 0x80046574 |
| 36 | 0x8006A9B8 | 0x800465A4 |

### Consumer 1: control-byte high-nibble dispatcher 0x80043D94

- Direct caller: `0x80043B04`.
- It reads the next input byte, stores it at record +`0x16`, masks the high nibble with `0xF0`, and dispatches through the pointer table:
  - high nibble `0x90` → slot 0 → `0x80046A84`;
  - `0xB0` → slot 4 → `0x80046684`;
  - `0xC0` → slot 1 → `0x80046B64`;
  - `0xE0` → slot 2 → `0x800465D4`;
  - `0xF0` → slot 3 → `0x800468B4`, except the observed following-byte `0x2F) branch, which calls `0x80043B50` instead.
- These are actual indirect calls through the pointer values loaded from `0x8006A928), `+4`, `+8`, `+0xC`, and `+0x10`; the dispatch is not inferred from adjacency.

### Consumer 2: secondary selector dispatcher 0x80046684

Slot 4 points to `0x80046684`. This handler reads the next selector byte and dispatches through additional table entries:

| Selector byte | Character / value | Slot | Handler VA |
|---:|---|---:|---:|
| 0x06 | control byte | 6 | 0x80044DB4 |
| 0x07 | control byte | 7 | 0x80045204 |
| 0x0A | control byte | 8 | 0x800452D4 |
| 0x0B | control byte | 9 | 0x800453A4 |
| 0x40 | `@` | 10 | 0x80045494 |
| 0x5B | `[` | 15 | 0x80045544 |
| 0x62 | `b` | 11 | 0x800455D4 |
| 0x63 | `c` | 12 | 0x800456D4 |
| 0x64 | `d` | 13 | 0x80045814 |
| 0x65 | `e` | 14 | 0x80045884 |
| 0x79 | `y` | 16 | 0x800458F4 |

Unmatched selectors take the local fallback path through `0x80044144`, which advances the record's secondary cursor according to the already documented 7-bit continuation value and 10-byte scale.

### Static-reference boundary

- The direct absolute pointer-load sites found in the complete executable disassembly reference slots 0–4 and 6–16.
- Slot 5 and slots 17–36 are initialized with concrete code addresses, but no direct absolute-load reference to those table cells was found in the current static scan. Do not label those entries unused: computed aliases or another non-obvious consumer remain possible.
- This closes the claim “no consumers of the 37-entry table are known”: two independent parser paths are now proven. It does **not** close the semantic interpretation of the handlers or the bytes they consume.

### Progress and next action

- **Closed:** table construction and all 37 slot values (37/37); primary high-nibble dispatch mapping (5 routes); secondary selector dispatch mapping (11 routes); direct parser call chain `0x80043B04 → 0x80043D94` and table callback chain `slot 4 → 0x80046684`.
- **Open:** behavior and data layout inside the 16 handlers reached by the observed routes; any consumers of slots 5 and 17–36; payload meanings and playback/update/stop semantics.
- **Next executable step:** trace one routed leaf at a time, starting with the 0xB0 → slot 4 → secondary selector path, and record each handler's exact input reads, record writes, return value, and cursor advancement before assigning semantic names.


## 2026-12-09 checkpoint: secondary SEQ dispatch bank is dynamically indexed by record+0x1A

This refines the previous static-reference boundary. Slots 17–36 are not merely “without direct references”: the parser uses them through a computed base-plus-index access in handler `0x80044DB4`.

### Producer of the dynamic selector

- The secondary selector dispatcher `0x80046684` routes selector byte `0x62` (`b`) through table slot 11 to function `0x800455D4`.
- `0x800455D4` resolves the same record using the passed slot and subrecord indices. Under the branch where the existing `record+0x1B` value is not `0x1E`, `0x14`, or `0x28`, it copies the incoming `$a2) byte into `record+0x1A` at `0x80045690), clears `record+0x1C`, and increments `record+0x1F`.
- This proves that the value later used as an indirect-dispatch index is populated by the parsed `b` selector path; it is not an index invented by the disassembler or inferred from table adjacency.

### Dynamic consumer in 0x80044DB4

- The function resolves the selected `0xB0`-byte record from the slot-base pointer array `0x8006A9C8), then reads `record+0x1A`.
- It constructs the second-bank base as `0x8006A96C), which is exactly table slot 17 (the entry at `0x8006A928 + 17*4)).
- The computed address is `0x8006A96C + 4 * record[0x1A]`; the function loads the pointer and calls it indirectly at `0x800450C8) in the repeated path or `0x80045194) in the single-dispatch path.
- If `record+0x1B == 0x10` and the parsed count at local `sp+0x38` is nonzero, the handler repeats this indirect call for the parsed count, incrementing the loop index at `sp+0x30`. Otherwise it follows the other branch and dispatches once.
- Thus the 20-entry region in table slots 17–36 is a real second-level callback bank selected by the one-byte field at `record+0x1A). The exact allowed range of that byte is **not yet proven**: no range clamp was seen on the two indirect paths traced here, so do not assume every possible byte value is safe or valid.

### Resulting route and updated reference boundary

The verified route is:

`0x80043D94` high-nibble `0xB0` → table slot 4 → `0x80046684` → selector `b` / slot 11 → `0x800455D4` writes `record+0x1A` → slot-6 handler `0x80044DB4` indexes table slots 17–36 and calls the selected second-level callback.

- **Closed:** dynamic use of the slots 17–36 bank; producer of its index through the `b` selector path; single-call versus repeated-call branch predicate `record+0x1B == 0x10` plus the parsed count.
- **Open:** validated range/meaning of `record+0x1A`; field/payload semantics of the 20 second-level callbacks; how/when the same record reaches `0x80044DB4` in the complete parse/update lifecycle.
- **Corrected boundary:** the previous checkpoint's “no direct absolute-load reference” note applied only to fixed absolute-load patterns. The computed `0x8006A96C + 4*record+0x1A` access proves dynamic use of slots 17–36. Slot 5 remains without a consumer identified in the paths inspected so far; it is not declared globally unused.

### Next executable step

Trace the first second-bank callback, table slot 17 → `0x800459B4`, including its callees `0x80048734` and `0x80049404`. Resolve its exact input fields, output bytes, cursor changes and return behavior; then compare against the other indices only after the index source and valid range are established.


## 2026-12-09 checkpoint: second-bank slot 17 is a guarded 24-byte record read/modify/write callback

### Route and callback body

The dynamic second-bank index established in the previous checkpoint can select table slot 17, whose pointer is `0x800459B4`. Its body is now traced through both callees.

- `0x800459B4` receives the slot index, subrecord index, third index/selector argument, and a caller-provided pointer. It makes a 0x28-byte local stack frame and reserves a 24-byte working record beginning at local `sp+0x34).
- It calls `0x80048734(slot, subrecord, third_argument, local_buffer)` to read the selected global record into the local buffer.
- It then writes the low byte of a caller-stack value read at this function's `sp+0x58) into `local_buffer[0]`.
- It calls `0x80049404(slot, subrecord, third_argument, local_buffer)` to write the local record back.
- The second helper returns zero; `0x800459B4` restores its registers and returns that result.

### Guard and backing-buffer address

Both `0x80048734` and `0x80049404` perform the same guard:

- They read byte global `0x8006BA78`.
- Only value 1 enters the buffer-transfer path. Otherwise the helper returns `-1` without doing the record transfer.
- On the active path, both call `0x8004D234` with the slot and subrecord indices.
- The backing base pointer is loaded from `0x8006BA50`; the byte offset is calculated from the third argument plus the byte global `0x8006BA5F`, scaled by 32 (`<< 5`). No higher-level name for this buffer or either global has been assigned.

### Exact transferred fields

The two helpers transfer the following record layout between the global backing buffer and the local working record:

| Record offsets | Transfer |
|---|---|
| `0x00–0x05` | Six bytes, same offsets |
| `0x06–0x07` | Same offsets preserved; the read/write helpers process +7 before +6, but do not swap the bytes |
| `0x08–0x0D` | Six bytes, same offsets |
| `0x0E–0x0F` | Not transferred by these helpers |
| `0x10, 0x12, 0x14, 0x16` | Four 16-bit values, same offsets |

The local representation therefore contains 24 bytes at offsets 0x00–0x0D and 0x10–0x17, with the two bytes at 0x0E–0x0F omitted; all copied byte offsets are preserved. The backing buffer uses a 0x20-byte record stride.

Because `0x800459B4` changes only `local_buffer[0]` between the read and write calls, its verified effect is: **read the selected 24-byte record, replace byte 0 with the caller-stack low byte, then write the record back**. The two helper routines preserve the remaining transferred fields at the same offsets, including bytes +6 and +7. The intended semantic name of this record remains open.

### Current bounded callback progress

- **Closed:** slot 17 callback route; guard global; backing base and 0x20 stride; 24-byte field map; slot-17 read/modify/write effect; helper return behavior.
- **Open:** semantic identity of the backing pool and its records; interpretation of the caller-stack replacement byte; remaining second-bank callback slots 18–36 and their field maps.
- **Next:** trace the producer and lifecycle of `0x8006BA78`, `0x8006BA50), and `0x8006BA5F`; then compare slot 18 (`0x80045A44`) to determine whether it uses the same backing record layout or a different operation.


## 2026-12-09 checkpoint: VAB slot-state lifecycle and current-bank context behind the SEQ callback buffer

### VAB slot state array at 0x8006BA78

Directly confirmed from the executable:

- `0x8004A740` clears the 16 bytes beginning at `0x8006BA78) during subsystem initialization/reset.
- The VAB-header path `0x8004D424` supports a slot index from 0 through 15. When allocating a new slot (requested index `-1`), it scans the state bytes for a zero entry and reserves the first available slot by writing 1. A specified slot is checked against the same 16-entry array.
- After the header has been accepted and its per-slot structures allocated/initialized, `0x8004D424` writes state value 2 to the selected slot at `0x8004D7C8).
- Body-transfer routine `0x8004D7F4` proceeds only when the selected slot's state is 2. On the success path it writes state value 1 at `0x8004D880).
- Close routine `0x8004D314` checks the slot state, closes/frees the associated bank allocation through `0x8004ECC4`, clears the selected state byte to zero, and decrements the active-bank counter at `0x8006B4D0).

**Observed lifecycle:** `0` = free; `1` = temporarily reserved during header setup and, after successful body transfer, ready/available; `2` = header accepted and body transfer pending. Do not collapse state 1 into “ready” during the transient allocation interval.

### Current VAB/subrecord context binder 0x8004D234

This helper explains how the slot-17/slot-18 callbacks reach the backing buffer:

- Inputs are a VAB slot index and a subrecord index. It rejects slot indices outside 0–15, any slot whose `0x8006BA78[slot]` state is not 1, and subrecord indices not below the configured count halfword at `0x8006BA42`.
- For the selected slot, it loads three independent pointer values from arrays:
  - `0x8006B9B8 + slot*4`;
  - `0x8006B978 + slot*4`;
  - `0x8006BA00 + slot*4`.
- It binds these into current-context globals `0x8006BA4C`, `0x8006BA44), and `0x8006BA50), respectively.
- It writes the active slot byte to `0x8006BA59), the subrecord index to `0x8006BA5E), and the source record's byte at `(pointer_from_0x8006B978 + subrecord_index*0xB0 + 8)` to `0x8006BA5F`. The 0xB0 stride is directly formed in the function; it is not the 0x20-byte backing-record stride used by the second-bank transfer helpers.
- The selected pointer at `0x8006BA50` is the base used by `0x80048734` / `0x80049404`. Those helpers calculate the per-record byte offset from the third argument plus 16 times the signed context byte at `0x8006BA5F`, then scale the result by 0x20. The precise semantic name of that byte and the backing data structure remains open.

### Consequence for second-bank callbacks

- The slot-17 read/modify/write helpers are not operating on a free-floating global buffer: they first bind a validated, body-transferred VAB slot and one of its configured subrecords through `0x8004D234`.
- The VAB-slot state, the VAB subrecord array with 0xB0 stride, the current-bank pointer at `0x8006BA50), and the 0x20-stride transfer records are now linked at instruction level.
- This does not yet identify the semantic meaning of the 0x20-stride record or the fields copied by slot 17.

### Updated bounded status and next action

- **Closed:** VAB slot-state reset/reserve/header/body-ready/close transitions; the 0–15 slot range; validation performed by `0x8004D234); source of current-context pointers and byte at `0x8006BA5F`; link from VAB subrecords (0xB0 stride) to the second-bank callback backing region (0x20 stride).
- **Open:** semantic labels for the three per-slot pointer arrays; intended meaning of the byte at `0x8006BA5F`; semantics of the 0x20-stride records; whether slot 18's post-transfer mode switch is a general VAB/voice setting or a narrower callback action.
- **Next:** finish comparing slot 18 (`0x80045A44`) with slot 17, then trace writers/readers of the pointer arrays `0x8006B9B8`, `0x8006B978`, and `0x8006BA00` to identify their initialization and storage ownership.


## 2026-12-09 checkpoint: slot 18 performs guarded SPU-enable control; VAB per-slot pointer arrays have concrete sources

### Slot 18 callback 0x80045A44 compared with slot 17

Both callbacks use the same read → modify local record → write sequence through `0x80048734` and `0x80049404), but change different bytes:

- Slot 17 (`0x800459B4`) replaces local record byte `+0) with the low byte of its caller stack argument.
- Slot 18 (`0x80045A44`) replaces local record byte `+1) with the low byte of its caller stack argument.
- After writing the updated record, slot 18 masks that value to 8 bits:
  - value `0` calls `0x800493C4`, which calls `0x8004F084(0));
  - value `4` calls `0x800493E4`, which calls `0x8004F084(1));
  - all other values return without calling either wrapper.

### Exact effect of 0x8004F084

The hardware pointer at `*(0x800631E8)` is the SPU register base `0x1F801C00). Offset `+0x1AA) is the SPU control register `SPUCNT` at `0x1F801DAA).

- Argument 0:
  - writes zero to software state global `0x8006317C);
  - reads SPUCNT and clears bit 7 (`AND 0xFF7F));
  - writes the modified halfword back to SPUCNT.
- Argument 1:
  - if global `0x80063180` already equals 1, it takes the direct enable path;
  - otherwise it calls `0x8004F1D4(0x80063184)` as a range guard;
  - if the guard returns 0, it writes 1 to `0x8006317C) and sets SPUCNT bit 7;
  - if the guard returns 1, it writes 0 to `0x8006317C) and leaves SPUCNT bit 7 cleared.

The guard `0x8004F1D4` scans 8-byte address/length entries rooted at pointer global `0x80063250`, with iteration/shift configuration from `0x80063210`. It returns 1 when the queried address lies inside one of the checked ranges (after excluding entries with the observed `0x80000000` or `0x40000000` high-bit classes), otherwise 0. Initialization at `0x8004D95C–0x8004D988` sets `0x80063184 = *(0x80063658)`, and clears `0x8006317C` and `0x80063180`.

**Confirmed effect:** slot 18's second record byte selects a guarded SPU-control operation: 0 disables SPU control bit 7; 4 requests enabling it, subject to the range guard. The higher-level meaning of the encoded byte values in the SEQ stream remains unassigned.

### Producer of the three per-slot pointer arrays

Inside VAB header setup `0x8004D424), after a slot is chosen and the `pBAV` header is accepted, the function writes these three slot-indexed pointer arrays:

| Global array entry | Stored value | Evidence |
|---|---|---|
| `0x8006B9B8 + slot*4` | Original `pBAV` header pointer (`a0` at entry) | store at `0x8004D544` |
| `0x8006B978 + slot*4` | Header pointer + `0x20` | store at `0x8004D5D4` |
| `0x8006BA00 + slot*4` | Header pointer + `0x20` + `capacity*0x10` + `header_u16[0x12]*0x200` | store at `0x8004D634` |

The capacity stored at `0x8006BA42` is 0x40 when the header version field at +4 is below 5, otherwise 0x80. Setup rejects a header whose halfword at +0x12 exceeds this capacity. These are exact pointer derivations and bounds checks; semantic names for the regions after header+0x20 remain open.

VAB setup also stores an allocated working-buffer pointer in the separate per-slot array `0x8006BAD8 + slot*4` (store at `0x8004D724`). This allocation size is calculated from 256 halfword entries read from the table following the per-slot header regions; the format meaning of the entries is not assigned here.

The context binder `0x8004D234` later loads the three arrays above and binds them to `0x8006BA4C`, `0x8006BA44`, and `0x8006BA50`, respectively. This confirms the producer → current-context consumer relationship for all three arrays.

### Updated bounded status and next action

- **Closed:** slot-18 byte offset and value dispatch; SPUCNT bit-7 effect; memory-range guard behavior and its configured pointer; exact producer expressions for the three per-slot pointer arrays; relationship between those arrays and current context globals.
- **Open:** semantic labels for the SEQ byte values 0 and 4; meaning of the two regions addressed by the derived pointers; format meaning of the 256 halfword table and the allocated buffer; initialization/ownership of the range list at `0x80063250`; remaining second-bank handlers.
- **Next:** trace the lifecycle and writers/readers of the range-list globals `0x80063210` / `0x80063250`, then compare slot 19 (`0x80045B04`) to determine whether it uses another SPU control bit or a different record side effect.


## 2026-12-09 correction: 0x80063250 is the SPU sound-RAM range allocator, not a DMA-range list

The previous slot-18 checkpoint called the structure at `0x80063250` an “active DMA list”. That label was incorrect. Its initializer and allocator prove that it tracks free/allocated ranges inside the PS1 SPU sound RAM address space.

### Initializer and exact initial free range

- Subsystem initializer `0x8004A694` calls `0x8004E694(0x20, 0x8006BB20)`.
- `0x8004E694` stores the list base pointer at `0x80063250`, capacity 32 at `0x80063248`, current split/index `0` at `0x8006324C), and uses scale shift 3 from `0x80063210`.
- Its initial free-range entry is:
  - tagged base `0x40001010` (free marker bit `0x40000000`, SPU RAM byte offset `0x1010`);
  - size `0x7EFF0`;
  - exact end `0x1010 + 0x7EFF0 = 0x80000).
- Thus the initial managed SPU sound-RAM region spans byte offsets `0x1010–0x7FFFF` (exclusive end `0x80000)); the address/length table uses 8-byte units where converted by the allocator.
- `0x8004E6F4` is the allocation routine called from VAB setup `0x8004D6A0`. It rounds/scales the requested size, searches the tagged range entries, splits a fitting free range, and returns the selected SPU RAM offset. `0x8004E9C4` performs range-list coalescing/compaction used by the allocator.
- The allocation pointer is stored per VAB slot at `0x8006BAD8 + slot*4` by `0x8004D724`.

### Correct interpretation of 0x8004F1D4

- The helper receives a SPU RAM offset in 8-byte address units and converts it to byte units with the configured shift (`0x80063210 = 3)).
- It scans the range entries through `0x80063250). Entries tagged with `0x80000000` are skipped; a `0x40000000)-tagged free entry terminates the search with result 0. For untagged allocated entries, it masks the marker bits and tests whether the converted address lies strictly inside `[base, base+size)).
- It returns 1 when the queried SPU RAM offset lies in a currently allocated block, otherwise 0.
- Therefore the function is an **SPU sound-RAM allocation membership test**, not a DMA-range overlap checker.

### Source of the queried SPU address

- Static data at VA `0x80063658` is a ten-entry halfword-scale SPU RAM offset table. Direct reads occur in `0x8004F2F8`; the same table's first value is loaded into `0x80063184` at `0x8004D95C–0x8004D988`.
- The first ten little-endian 16-bit values at file offset `0x53E58) are:
  `FFFE, FB28, FC18, F6F8, F204, EA44, E128, CFF8, CFF8, F880`.
- `0x8004F264) selects an entry by index 0–9, passes it through `0x8004F1D4), and rejects the path when the queried offset is already within an allocated SPU RAM block. This provides an independent consumer of the same allocator.
- No static store to the ten-entry table was identified in the complete disassembly; treat its values as loaded EXE data unless a non-static writer is found.

### Corrected slot-18 interpretation

Slot 18 still calls `0x8004F084(0/1)) after updating record byte +1:
- argument 0 writes zero to `0x8006317C` and clears SPUCNT bit 7;
- argument 1 checks `0x80063184) through the SPU RAM allocation membership test; it sets the software flag and SPUCNT bit 7 only on the allowed path, otherwise leaves them cleared.
The exact higher-level meaning of the SEQ values 0 and 4 remains open. What is now confirmed is that the gate is based on SPU RAM allocation state, not DMA activity.

### Updated open/closed ledger and next action

- **Closed:** the range structure's identity as the SPU sound-RAM allocator; its 32-entry table, initial free interval, 8-byte unit conversion, VAB allocation caller, and membership-test semantics; source and first ten values of the SPU address table.
- **Open:** semantic labels for the ten SPU address entries; relationship of the special `0xFFFE` value to the slot-18 gate; full meaning of the SPU-control mode transitions; remaining second-bank callbacks.
- **Next:** trace slot 19 (`0x80045B04`) and compare its modified record byte and side effects with slots 17/18. Separately trace the writers/callers that assign the ten-entry SPU address table if any non-static producer is reachable.


## 2026-12-09 correction and checkpoint: slots 19 and 20 patch record bytes +6 and +7; the transfer helpers do not swap offsets

### Correction to the slot-17 transfer-layout note

The read helper `0x80048734` reads global record byte +7 into local byte +7 first, then reads global +6 into local +6. The write helper `0x80049404` writes local +7 back to global +7 first, then local +6 back to global +6. The instruction order is reversed relative to natural ascending order, but **the byte offsets are preserved; no 6/7 permutation occurs**.

The earlier table entry claiming “global +7 → local +6” / “global +6 → local +7” and an inverse write permutation was incorrect and is superseded here. The other transferred offsets remain unchanged: bytes 0–0x0D and halfwords +0x10/+0x12/+0x14/+0x16; +0x0E/+0x0F are omitted.

### Slots 19 and 20: exact byte effects

Both functions call the same guarded read/write pair and differ only in which byte of the local 24-byte record they replace:

| Table slot | Handler | Local byte overwritten | Backing record byte changed | Additional side effect |
|---:|---:|---:|---:|---|
| 19 | `0x80045B04` | `+6` at function stack `sp+0x3A` | `+6` | None observed after write |
| 20 | `0x80045B94` | `+7` at function stack `sp+0x3B` | `+7` | None observed after write |

Evidence in the handler bodies:
- `0x80045B04`: saves the caller-supplied stack byte from function `sp+0x58), reads the record through `0x80048734`, calls `0x80049404` with the local buffer, and stores the byte at `sp+0x3A) in the delay slot of the write call.
- `0x80045B94): same call sequence, but stores the caller byte at `sp+0x3B), i.e. local buffer byte +7.
- Neither function performs a conditional helper call after the record write; they restore registers and return.

### Current second-bank callback map

For the handlers traced so far, the exact byte effects are:
- slot 17 / `0x800459B4` → backing record byte +0;
- slot 18 / `0x80045A44` → backing record byte +1, then guarded SPUCNT bit-7 control for byte values 0 and 4;
- slot 19 / `0x80045B04` → backing record byte +6;
- slot 20 / `0x80045B94` → backing record byte +7.

All four operate on the selected VAB subrecord's current-context backing entry through `0x80048734` / `0x80049404`. The 0x20-byte backing-record stride and VAB slot/subrecord context binding remain as previously documented.

**Next executable step:** trace slot 21 (`0x80045C24`), which uses a larger local buffer and invokes two additional helpers before writing the record back. Record its exact fields, branch conditions, and any SPU register effects before assigning meaning.


## 2026-12-09 checkpoint: second-bank slot 21 repacks caller parameters; backing VAB record is unchanged

### Route and record access

- Dynamic second-bank selector value 4 resolves to table slot 21, handler `0x80045C24`.
- The handler reads the selected VAB subrecord's 24-byte backing entry through `0x80048734` into a local buffer at its frame `sp+0x4C).
- It later calls `0x80049404` with that same local buffer. No instruction between those calls changes any byte in the local record buffer. Therefore the backing record is written back unchanged; this callback's observable data transformation is on its caller-stack parameter pair, not the 0x20-stride backing record.

### Two packed 16-bit caller parameters

The handler reads the two halfwords at its incoming stack locations `sp+0x5C` and `sp+0x5E` and passes them to `0x80045CD4`. That helper decomposes them into fields in an intermediate structure at `sp+0x10):

| Intermediate offset | Extracted source |
|---:|---|
| +0x00 | `(A >> 8) & 0x7F` |
| +0x02 | `(A >> 4) & 0x0F` |
| +0x04 | `A & 0x0F` |
| +0x06 | `(B >> 6) & 0x7F` |
| +0x08 | `B & 0x1F` |
| +0x0A | `A & 0x8000` |
| +0x0C | `B & 0x8000` |
| +0x0E | `B & 0x0020` |
| +0x10 | `B & 0x4000` |

Here A is the incoming halfword at `sp+0x5C` and B is the incoming halfword at `sp+0x5E`. The output flag fields are stored as halfwords (zero or the corresponding bit mask), not as a normalized Boolean integer.

The handler then performs two explicit changes to that intermediate structure:
- it sets intermediate +0x0A to 1 (the sign/bit-15 flag for reconstructed A);
- it replaces intermediate +0x00 with the low byte of its caller's additional stack argument (the byte loaded into `$s3` from incoming `sp+0x70`).

### Repacking and exact caller-stack writes

Helper `0x80045D30` repacks the intermediate fields and writes the two resulting halfwords back to the same incoming stack locations, via pointers passed as its second and third arguments:

- New A is `((replacement_byte & 0x7F) << 8) | ((field_+0x02 & 0x0F) << 4) | (field_+0x04 & 0x0F) | 0x8000`.
- New B preserves the decomposed B fields: `((field_+0x06 & 0x7F) << 6) | (field_+0x08 & 0x1F)`, with bit 15 from field +0x0C, bit 14 when field +0x10 is nonzero, and bit 5 when field +0x0E is nonzero.
- It stores new A at the caller's `sp+0x5C) location and new B at `sp+0x5E).

The observable callback effect is therefore:
1. preserve the low 7-bit and low-nibble fields of A while replacing A's 7-bit field at bits 8–14 from the extra caller byte and forcing bit 15;
2. reconstruct B from its extracted bit fields, preserving its encoded flags;
3. write both packed values back into the caller's stack argument pair;
4. round-trip the selected VAB backing entry unchanged through the standard guarded helpers.

No SPU register write or other hardware side effect is observed in this handler. Do not assign semantic names to A, B, or the extracted fields yet; this checkpoint establishes only the bit-level transformation and storage destinations.

### Updated callback map and next action

- Slots 17–20: backing-byte edits already documented for +0, +1, +6 and +7; slot 18 additionally performs guarded SPUCNT bit-7 control.
- **Slot 21 / `0x80045C24`:** packed caller-parameter decode/replace/re-encode; backing VAB entry is unchanged.
- **Next:** trace slot 22 (`0x80045DD4`) and compare its record reads/writes and any caller-stack parameter changes with slot 21. Continue to retain raw bit fields until their consumers establish semantics.


## 2026-12-09 checkpoint: second-bank slot 22 updates the same packed A field but preserves its bit-15 flag

### Slot 22 / handler 0x80045DD4

The function at `0x80045DD4` follows the same packed-parameter path as slot 21:

1. Reads the selected VAB subrecord into local buffer `sp+0x4C` through `0x80048734`.
2. Reads the incoming caller-stack halfwords A at `sp+0x5C` and B at `sp+0x5E).
3. Decomposes A/B through `0x80045CD4` into the intermediate structure at `sp+0x10).
4. Loads the caller's extra byte from `sp+0x70) and writes it into intermediate field `+0x00` in the delay slot of the `0x80045D30` call.
5. Calls `0x80045D30` to repack A/B and write them back through pointers to the original caller-stack halfwords.
6. Writes the local VAB record back through `0x80049404`. No instruction modifies the local record buffer between read and write, so the 0x20-stride backing entry is unchanged.

### Difference from slot 21

- Slot 21 / `0x80045C24` additionally writes value 1 to intermediate field `+0x0A` before repacking. This forces bit 15 in reconstructed A.
- Slot 22 / `0x80045DD4` does **not** write intermediate field `+0x0A`. It therefore preserves A's original bit-15 value extracted by `0x80045CD4`.
- Both callbacks replace A's 7-bit field at bits 8–14 with the low seven bits of the extra caller byte; both preserve A's bits 4–7 and 0–3 and preserve B's decomposed fields/flags.
- Neither callback performs a post-write SPU register action.

### Confirmed effects so far

| Slot | Handler | Caller-stack data effect | Backing VAB entry |
|---:|---:|---|---|
| 21 | `0x80045C24` | Replace A bits 8–14; force A bit 15 | Unchanged |
| 22 | `0x80045DD4` | Replace A bits 8–14; preserve A bit 15 | Unchanged |

A and B remain raw packed fields; no semantic names are assigned.

**Next:** trace slot 23 / `0x80045E94`, which writes the incoming byte into intermediate field +0x02 instead of +0x00, then compare the affected A bit range and any flag writes.


## 2026-12-09 checkpoint: second-bank slot 23 replaces A's 4-bit field at bits 4–7

### Slot 23 / handler 0x80045E94

- Reads the selected VAB subrecord into local buffer `sp+0x4C` through `0x80048734`.
- Loads caller halfwords A/B from incoming stack locations `sp+0x5C` and `sp+0x5E`, then calls `0x80045CD4` to decompose their packed fields into the intermediate structure at `sp+0x10`.
- Loads the extra caller byte from `sp+0x70) into intermediate offset `+0x02` in the delay slot of `0x80045D30`.
- The intermediate offset +0x02 is the extracted `(A >> 4) & 0x0F` field. The repacker therefore replaces A bits 4–7 with the low four bits of the extra caller byte.
- It does not write intermediate flag +0x0A; A bit 15 is preserved from the original A value.
- All other decomposed fields are reconstructed unchanged, and the two halfwords are written back to caller-stack locations `sp+0x5C` and `sp+0x5E).
- The local VAB record buffer is not modified between `0x80048734` and `0x80049404); the backing entry is written back unchanged. No SPU-register side effect is observed.

### Current packed-field callback matrix

| Slot | Handler | Replaced packed field | Flag behavior |
|---:|---:|---|---|
| 21 | `0x80045C24` | A bits 8–14 | Force A bit 15 = 1 |
| 22 | `0x80045DD4` | A bits 8–14 | Preserve A bit 15 |
| 23 | `0x80045E94` | A bits 4–7 | Preserve A bit 15 |

**Next:** trace slot 24 / `0x80045F44`, which writes the incoming byte into intermediate +0x04 (A bits 0–3), then continue with the B-side field handlers.


## 2026-12-09 checkpoint: second-bank slot 24 replaces A's low nibble

### Slot 24 / handler 0x80045F44

- Uses the same guarded VAB record read/write pair as slots 21–23: `0x80048734` reads the selected 24-byte logical entry into local `sp+0x4C), and `0x80049404` writes it back unchanged.
- Reads the packed caller halfwords A/B at incoming stack locations `sp+0x5C` and `sp+0x5E`, decomposes them with `0x80045CD4`, and repacks them through `0x80045D30`.
- Its delay-slot store writes the extra caller byte from `$s3` (loaded from incoming `sp+0x70)) to intermediate offset `+0x04`.
- Offset +0x04 is `A & 0x0F`; consequently the callback replaces A bits 0–3 with the low nibble of the extra caller byte.
- It does not override intermediate flag +0x0A; A bit 15 is preserved. All other A/B fields and B flags are reconstructed from their extracted values.
- No additional SPU hardware side effect is observed.

### Updated packed-field callback matrix

| Slot | Handler | Replaced packed field | A bit-15 behavior |
|---:|---:|---|---|
| 21 | `0x80045C24` | A bits 8–14 | Force 1 |
| 22 | `0x80045DD4` | A bits 8–14 | Preserve |
| 23 | `0x80045E94` | A bits 4–7 | Preserve |
| 24 | `0x80045F44` | A bits 0–3 | Preserve |

**Next:** trace slot 25 / `0x80045FF4`, which writes a replacement value into B bits 6–12 and clears B bit 15; compare with slot 26, which appears to set that flag.


## 2026-12-09 checkpoint: second-bank slots 25 and 26 replace B bits 6–12 with opposite bit-15 modes

### Slot 25 / handler 0x80045FF4

- Reads the selected VAB subrecord into local `sp+0x4C` through `0x80048734`.
- Decomposes caller halfwords A/B from incoming stack locations `sp+0x5C` and `sp+0x5E` with `0x80045CD4`.
- Stores the low seven bits of the extra caller byte from `sp+0x70) into intermediate field `+0x06`, which is `(B >> 6) & 0x7F`.
- Explicitly clears intermediate field `+0x0C` (the extracted B bit-15 flag), so reconstructed B has bit 15 clear.
- The other packed fields/flags are reconstructed unchanged by `0x80045D30`; both packed halfwords are written back to the caller's stack argument pair.
- The selected VAB backing entry is round-tripped unchanged through `0x80049404`. No SPU hardware side effect is observed.

### Slot 26 / handler 0x800460A4

- Uses the same VAB record read and packed A/B decomposition.
- Replaces the same intermediate field `+0x06) with the low seven bits of the extra caller byte (B bits 6–12).
- Unlike slot 25, it sets intermediate field `+0x0C` to 1 before calling `0x80045D30`, forcing B bit 15 set.
- Reconstructs B and writes the packed A/B pair back to caller-stack locations `sp+0x5C`/`sp+0x5E`; the VAB backing entry is written back unchanged.
- No SPU hardware side effect is observed.

### Updated packed-field callback matrix

| Slot | Handler | Replaced field | Forced flag |
|---:|---:|---|---|
| 21 | `0x80045C24` | A bits 8–14 | A bit 15 = 1 |
| 22 | `0x80045DD4` | A bits 8–14 | Preserve |
| 23 | `0x80045E94` | A bits 4–7 | Preserve |
| 24 | `0x80045F44` | A bits 0–3 | Preserve |
| 25 | `0x80045FF4` | B bits 6–12 | B bit 15 = 0 |
| 26 | `0x800460A4` | B bits 6–12 | B bit 15 = 1 |

All six handlers preserve the selected 0x20-stride backing VAB entry; their verified data effect is to transform the caller's packed A/B halfword pair. Do not assign semantic names to A, B or the subfields without evidence from the calling code.

**Next:** trace slot 27 / `0x80046164`, which replaces B's low five-bit field and clears B bit 5; compare with slot 28 / `0x80046214`, which sets that flag.


## 2026-12-09 checkpoint: slot 27 clears B bit 5; slot 28 has an uninitialized repacker-input anomaly

### Slot 27 / handler 0x80046164 — confirmed packed-field update

- Reads the selected VAB subrecord into the local 24-byte buffer through `0x80048734); it does not modify that buffer.
- Calls `0x80045CD4` to initialize the intermediate structure at `sp+0x10) from caller halfwords A/B.
- Writes the extra caller byte from `sp+0x70) into intermediate `+0x08`, corresponding to B's low five-bit field `B & 0x1F`.
- Explicitly writes zero to intermediate `+0x0E`, corresponding to B bit 5. The repacker `0x80045D30` therefore replaces B bits 0–4 and clears bit 5, while preserving all other decoded A/B fields and flags.
- Writes the reconstructed A/B halfwords back to caller-stack `sp+0x5C)/`sp+0x5E). The selected VAB backing entry is written back unchanged; no SPU register side effect is observed.

### Slot 28 / handler 0x80046214 — confirmed anomaly, semantic effect remains open

This handler has the same frame shape and calls `0x80048734` to read the selected VAB backing record. However, unlike slots 21–27:

- It does **not** call `0x80045CD4` to initialize the intermediate packed-field structure at `sp+0x10).
- Before calling `0x80045D30`, it explicitly writes only:
  - value 1 to intermediate `+0x0E) (the B bit-5 flag);
  - the extra caller byte to intermediate `+0x08) (the B low-five-bit field).
- The repacker `0x80045D30` reads all of intermediate fields +0x00, +0x02, +0x04, +0x06, +0x08, +0x0A, +0x0C, +0x0E, and +0x10. This function initializes only +0x08 and +0x0E in its own frame before the call. The other fields are not initialized in the visible function body.
- It then calls `0x80049404` to write the selected VAB backing buffer back unchanged; no code modifies that buffer between the read and write.

**Confirmed boundary:** the function attempts to repack two words after setting the B low-five field and bit-5 flag, but most repacker inputs are uninitialized stack contents in this function's own frame. Therefore it is not safe to classify this as a clean “set B bit 5” operation: the resulting A/B pair depends on unspecified prior stack contents unless the runtime path is proven unreachable or an external stack initialization is demonstrated. Do not infer the callback's intended purpose.

### Updated callback map and next action

- **Closed:** slot 27 replaces B bits 0–4 and clears bit 5; its VAB backing record remains unchanged.
- **Open/anomalous:** slot 28 has no local call to the packed-field decoder, initializes only two repacker fields, and then passes the incomplete structure to `0x80045D30`. The valid range of selector byte `record+0x1A` is not yet known, so reachability of slot 28 is also unproven.
- **Next:** trace all producers/callers of `record+0x1A` and establish its possible runtime values. This determines whether slot 28 is reachable before its undefined-looking repacker input can have runtime significance. Then inspect slot 29 / `0x800462C4` separately; it is a distinct handler with its own local bounds/flag logic.


## 2026-12-09 correction: record+0x1A is the raw byte immediately following selector 'b'; no index-range guard exists in the dispatch path

### Exact parser-to-record producer chain

The previous note described the +0x1A source as the incoming selector value but did not identify precisely which stream byte it is. The caller chain now establishes the exact source:

1. `0x80043D94` routes a high-nibble `0xB0` control byte to table slot 4 / `0x80046684`.
2. `0x80046684` reads the next stream byte through the current cursor stored at the selected subrecord +0, advances that cursor by one, then dispatches based on the selector byte passed in `a2`.
3. For selector byte `0x62` (ASCII `b`), it loads the function pointer at table slot 11 (`0x800455D4`) and calls it with:
   - `a0`: VAB slot index;
   - `a1`: subrecord index;
   - `a2`: the just-read byte following the `b` selector.
4. `0x800455D4` stores the low byte of `a2) into the selected record +`0x1A` at `0x80045690), unless the record's +`0x1B` mode selects one of its other branches.

This confirms that record +0x1A is a one-byte value embedded immediately after the `b` selector in the SEQ stream. It is not an index synthesized from the subrecord number or table slot.

### Dynamic use and missing bounds validation

- The repeated path in `0x80044DB4` reads record +`0x1A` at `0x80045028` and uses it to form `0x8006A96C + index*4`; the loaded function pointer is called via `jalr` at `0x800450C8`.
- The alternate path reads record +`0x1A` at `0x800450EC`, forms the same base-plus-index address at `0x80045180–0x8004518C), and calls via `jalr` at `0x80045194`.
- Neither branch checks that the byte is below 20 before reading the pointer. The producer `0x800455D4` also stores the byte without a range comparison in the normal assignment branch.
- The second-bank pointer array occupies exactly 20 entries (slots 17–36, `0x8006A96C–0x8006A9B8`). Thus values 0–19 select those entries; larger byte values would address beyond the documented array unless another input-level restriction is present. No such restriction is established in the traced parser/callback path.

### Consequence for slot 28 reachability

- Slot 28 is selected by index 11 (table address `0x8006A998), handler `0x80046214`.
- The parser/callback machinery can route to this entry if the byte immediately following selector `b` is 11. The static code contains no bounds guard that rejects it.
- Whether any actual VAB/SEQ payload uses index 11 has **not** yet been proven. Do not mark the slot runtime-reachable from real content until the source SEQ streams are decoded and scanned for `b, 0x0B` pairs in the relevant grammar.
- This remains the next evidence requirement for resolving whether slot 28's incomplete local repacker input is an executable content path or a dormant/invalid table entry.

### Updated open/closed ledger and next action

- **Closed:** exact source byte for record +0x1A; parser cursor advance; sole confirmed producer store; both dynamic consumers; exact pointer arithmetic; absence of local 0–19 range validation.
- **Open:** actual byte values following selector `b` in the nine loaded SEQ payloads; whether index 11 occurs in valid content; behavior of out-of-range values; semantic meaning of the 20 second-bank callbacks.
- **Next:** extract/decode the nine SEQ payloads referenced by selectors 0x08–0x10 and scan the actual command stream to collect every `b` argument value. Use that corpus to establish the valid index set and determine the runtime reachability of slot 28 before labeling the anomaly as live or dormant.


## 2026-12-09 correction: 0x80013CC8 receives the opened VAB handle, not the raw companion body pointer

The previous VAB/SEQ checkpoint described the second argument to `0x80013CC8` as the raw companion-body pointer. This is disproved by all three complete call-site sequences in the original executable.

### Exact arguments at all three sequence-open call sites

- `0x80017D3C` call at `0x80018618):
  - `a0`: decoded compressed resource + `4*dword[+0]` (the `pQES` header; `dword[+0]=3), therefore decoded +0x0C;
  - `a1`: signed 16-bit VAB handle returned by the immediately preceding `0x80013C58` call, saved in the main object at +0x13C6;
  - `a2`: literal 1.
  - The return from `0x80013CC8` is saved separately at main-object +0x13C4.
- `0x8002A450` call at `0x8002A4B0`: same pattern; `a1) is the VAB handle returned by `0x80013C58`, `a2=1).
- `0x8002ABBC` call at `0x8002AC1C`: same pattern; `a1) is the VAB handle returned by `0x80013C58`, `a2=1).

The wrapper `0x80013CC8` sign-extends a1 and a2 to 16 bits before calling `0x80044A24`. This is consistent with the VAB slot handle and literal mode/parameter 1, not a 32-bit pointer.

### Correct division of the resource triplet

- triplet[0] is the compressed container with both `pQES` and `pBAV) structures.
- triplet[1] is the raw companion VAB body resource. It is passed to `0x80013C58` for VAB body transfer, not to the sequence parser.
- `0x80013C58` returns the VAB handle. That handle, together with the `pQES` pointer and argument 1, is passed to `0x80013CC8`.
- triplet[2] remains written by the lookup but has no direct consumer found in the three lookup callers.

This correction supersedes the earlier sentence claiming that the SEQ call receives “the same raw companion body pointer”. The sequence parser is linked to the already-open VAB through its returned handle; the raw companion body belongs to the VAB-loading step.

### Consequence for the pending SEQ scan

For selectors 0x08–0x10, the actual SEQ command stream to scan is the expanded triplet[0] resource beginning at its `pQES` offset +0x0C. The raw triplet[1] resource is a VAB body and must not be scanned as if it were the SEQ command stream. The opened VAB handle is runtime state, not an input buffer pointer.


## 2026-12-10 checkpoint — SEQ selector-c handler dataflow and subrecord field lifecycle

### Confirmed selector dispatch and handler arguments

- In 0x80043D94, a control byte with high nibble 0xB0 enters the secondary-selector path. The dispatcher reads the following byte from the current record+0 cursor at 0x80043F1C, advances/stores the cursor at 0x80043F20–0x80043F24, loads the slot-4 pointer at 0x8006A938 (0x80043F2C), then calls it indirectly through 0x80044110.
- Secondary dispatcher 0x80046684 reads one additional byte from record+0 at 0x800466D4, advances/stores the cursor at 0x800466D8–0x800466DC, and routes according to its incoming selector byte:
  - selector 0x06 loads table entry 0x8006A940 (slot 6 / handler 0x80044DB4) at 0x8004679C–0x800467A0;
  - selector 0x63 ('c') loads table entry 0x8006A958 (slot 12 / handler 0x800456D4) at 0x80046824–0x80046828.
- Both indirect handlers are called at 0x8004685C; delay slot 0x80046860 moves the byte read by 0x800466D4 into a2. Therefore the byte immediately after the secondary selector is the handler's third argument. This is an instruction-level call-argument proof; it does not make every raw byte-pattern match a proven executed command.

### Handler 0x800456D4 (slot 12 / selector 'c')

The handler computes the subrecord address from the configured slot base (0x8006A9C8 + slot*4) and a 0xB0-byte subrecord stride (0x800456EC–0x80045720). It masks the incoming selector argument to one byte and branches:

- Argument 0x14:
  - 0x80045748: stores the input argument to record+0x1B;
  - 0x80045750 (delay slot of the helper call at 0x8004574C): sets record+0x1C = 1;
  - calls 0x80044144, stores its returned value at record+0x90 (0x80045758);
  - saves the post-helper input cursor record+0 to record+8 (0x80045760).
- Argument 0x1E:
  - 0x80045764 reads record+0x1D; 0x80045770 stores the input argument to record+0x1B;
  - if the counter is zero, it clears record+0x15 (0x8004577C), calls 0x80044144, and stores the result at record+0x90;
  - if the counter is 1–126, it decrements record+0x1D (0x80045790), calls 0x80044144, stores the return at record+0x90, then:
    - if the decremented counter remains nonzero, restores record+0 from the saved record+8 cursor (0x800457A4–0x800457AC);
    - if it reached zero, clears record+0x15 (0x800457B4);
  - if the counter is at least 127, it calls 0x80044144, sets record+0x90 = 0 (0x800457C4), and restores record+0 from record+8 (0x800457CC).
- Other arguments store the input byte at record+0x1B, increment record+0x1F, call 0x80044144, and store the result at record+0x90 (0x800457D8–0x800457F4).

### Cross-handler lifecycle of record+0x1C, +0x1D, and +0x15

- The subrecord initializer 0x80046BD4 initializes record+0x15, record+0x1C, and record+0x1D to zero at 0x80046C44, 0x80046C60, and 0x80046C64.
- Selector 0x06 maps to handler 0x80044DB4. In its branch at 0x80044E44–0x80044E74, it tests record+0x1C == 1 and record+0x15 == 0; only when both conditions hold does it:
  - store its incoming selector argument to record+0x1D (0x80044E68);
  - clear record+0x1C (0x80044E6C);
  - set record+0x15 to the prior record+0x1C value (which is 1) in the branch delay slot at 0x80044E74;
  - continue through the helper call at 0x800451C8, storing its return at record+0x90 (0x800451D0).
- This gives a confirmed structural dataflow: selector-c argument 0x14 can set record+0x1C; a later selector-0x06 handler can transfer its argument into record+0x1D and move the two flag bytes from (1,0) to (0,1). Field semantics remain unnamed.
- The reset/reinitialization path 0x80047914 clears record+0x1C at 0x80047A10 and 0x80047A34, clears record+0x1D at 0x80047A38, and clears record+0x15 at 0x80047A3C.
- These are the confirmed writes in the traced SEQ-subrecord paths; similarly numbered offsets found in unrelated functions use different base objects and are not merged into this lifecycle.

### Initialized pQES cursor and bounded byte-pattern census

- The first-subrecord initializer 0x80046BD4 starts at the pQES header at resource offset 0x0C. Its observed pQES branch consumes a fixed 12-byte prefix/descriptor region through offset 0x17, then calls 0x80044144 at resource offset 0x18 to consume the initial 7-bit continuation value. The next input cursor is therefore 0x18 + encoded_varint_length.
- Across the nine selectors 0x08–0x10, the initial encoded bytes and resulting first command-area cursor are:
  - resource 0x1B0: E2 02, first cursor 0x1A;
  - resources 0x1B2, 0x1B4, 0x1B8, 0x1BA, 0x1BC: one-byte initial values 1B, 1B, 1E, 1E, 1B, first cursor 0x19;
  - resources 0x1B6, 0x1BE: 20, first cursor 0x19;
  - resource 0x1C0: 4A, first cursor 0x19.
- The updated reproducible scanner searches only from this initializer-derived cursor to the validated embedded pBAV boundary. It reports 25 raw 0xB? candidates, all followed by selector 0x63; there are zero raw selector-0x62 ('b') candidates and zero raw selector-0x06 candidates in these nine command areas.
- The 25 raw c candidates are followed by helper bytes 00 or 01 for the argument-0x14 cases (helper return amounts 0 or 10); all nine argument-0x1E cases are followed by 00 (helper return amount 0). The scanner validates expanded sizes, SHA-256 values, pQES and pBAV signatures before scanning.
- Evidence boundary: the raw candidates are within the command-area interval computed from the initializer, but a full sequential emulation of every preceding command/handler has not yet been done. Do not claim that every raw candidate is dynamically executed. The instruction-level dispatch and handler dataflow above are confirmed independently.

### Updated open/closed ledger and next action

- Closed: selector-c handler branch behavior; static field dataflow across handlers 0x800456D4 and 0x80044DB4; reset writes in 0x80047914; initial pQES cursor formula for the nine p-prefixed containers; zero b and zero 0x06 raw candidates within these nine initialized command areas.
- Open: full sequential parser alignment/reachability of the 25 raw c candidates; meaning of record+0x15, +0x1B, +0x1C, +0x1D, +0x1F fields; whether other sequence-resource families carry selector b or 0x06.
- Next: inspect the audio selector lookup table and all literal callers (including selectors 0 and 3) to identify additional VAB/SEQ resource triplets, then run the same boundary-validated census on those streams. After the corpus expands, emulate command cursor alignment for one sequence from its first command to the first c candidate before calling the raw candidates executed commands.

Progress: this is a bounded handler/dataflow checkpoint, not a weighted project-completion increase.


## 2026-12-10 correction — early selector resources 0x1A6..0x1AE are compressed pQES/pBAV LZSS containers

### Selector-table mapping and call-site evidence

- 0x800210C8 indexes the halfword table at PS-X EXE VA 0x8005AB28 (file offset 0x4B328) by selector*2 and constructs [base, base+1, base+2] in 0x80066678, +2 and +4.
- The first 17 table entries are:

| Selector | Base | Returned triplet |
|---:|---:|---|
| 0x00 | 0x1A6 | 0x1A6, 0x1A7, 0x1A8 |
| 0x01 | 0x1A8 | 0x1A8, 0x1A9, 0x1AA |
| 0x02 | 0x1AA | 0x1AA, 0x1AB, 0x1AC |
| 0x03 | 0x1AC | 0x1AC, 0x1AD, 0x1AE |
| 0x04 | 0x1A6 | 0x1A6, 0x1A7, 0x1A8 |
| 0x05 | 0x1A6 | 0x1A6, 0x1A7, 0x1A8 |
| 0x06 | 0x1A6 | 0x1A6, 0x1A7, 0x1A8 |
| 0x07 | 0x1AE | 0x1AE, 0x1AF, 0x1B0 |
| 0x08 | 0x1B0 | 0x1B0, 0x1B1, 0x1B2 |
| 0x09 | 0x1B2 | 0x1B2, 0x1B3, 0x1B4 |
| 0x0A | 0x1B4 | 0x1B4, 0x1B5, 0x1B6 |
| 0x0B | 0x1B6 | 0x1B6, 0x1B7, 0x1B8 |
| 0x0C | 0x1B8 | 0x1B8, 0x1B9, 0x1BA |
| 0x0D | 0x1BA | 0x1BA, 0x1BB, 0x1BC |
| 0x0E | 0x1BC | 0x1BC, 0x1BD, 0x1BE |
| 0x0F | 0x1BE | 0x1BE, 0x1BF, 0x1C0 |
| 0x10 | 0x1C0 | 0x1C0, 0x1C1, 0x1C2 |

- Complete direct callers remain the three already enumerated: 0x800185B8 passes a dynamic halfword from record+8; 0x8002A450 passes literal selector 3; 0x8002ABBC passes literal selector 0.
- The 55-row static state descriptor table uses only selector values 0x08..0x10. Selectors 0x00 and 0x03 are separately proven by their literal call sites. Table entries 0x01, 0x02 and 0x07 are decoded here because they address this same resource family, but this census does not claim an independent runtime call site for each of those values.
- At the literal selector-0 and selector-3 call sites, triplet[0] is passed to compressed loader 0x800148FC; triplet[1] is passed to raw loader 0x8001479C. The resulting pQES pointer and VAB handle are linked by 0x80013CC8. Triplet[2] is still written by 0x800210C8 but no static direct caller read has been found.

### Correction to EPICA resource codec classification

The unpacker previously left resource IDs 0x1A6, 0x1A8, 0x1AA, 0x1AC and 0x1AE marked raw. This was a false negative in the tool's automatic codec presets, not the game's runtime format: their actual first-triplet callers use 0x800148FC, the compressed-resource loader.

All five stored payloads decode with the same game LZSS dictionary/token format and u32x4@0x08 expanded-length rule. Full compressed input is consumed; the decoded container has:
- dword +0x00 = 3;
- dword +0x04 = VAB header offset in 32-bit words;
- dword +0x08 = total expanded length in 32-bit words;
- pQES at +0x0C;
- pBAV at 4*dword[+0x04].

| Resource ID | Stored bytes | Expanded bytes | pBAV offset | Initial helper bytes at +0x18 | First command cursor |
|---:|---:|---:|---:|---|---:|
| 0x1A6 | 3,896 | 12,468 | 0x1C94 | 1B | 0x19 |
| 0x1A8 | 6,139 | 16,156 | 0x26FC | 9A 01 | 0x1A |
| 0x1AA | 5,784 | 16,076 | 0x28AC | 1B | 0x19 |
| 0x1AC | 7,004 | 20,040 | 0x3828 | 4E | 0x19 |
| 0x1AE | 7,604 | 20,292 | 0x3724 | 58 | 0x19 |

These are the five newly classified resources. Together with the nine already decoded containers 0x1B0..0x1C0 (even IDs), the complete inspected set is 14 unique pQES/pBAV streams. Their combined original stored size is 106,008 bytes; combined expanded size is 283,532 bytes.

### Expanded command-area byte-pattern census

For all 14 streams, the scan starts at the initializer-derived command cursor (0x18 + length(initial 7-bit value)) and stops at the validated embedded pBAV offset.

| Resource | Selector-table values mapping to resource | pBAV | Initial helper | Command start | Bytes scanned | Raw 0xB? candidates | b (0x62) | c (0x63) | 0x06 |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| 0x1A6 | 0, 4, 5, 6 | 0x1C94 | 1B | 0x19 | 7,291 | 2 | 0 | 2 | 0 |
| 0x1A8 | 1 | 0x26FC | 9A 01 | 0x1A | 9,954 | 2 | 0 | 2 | 0 |
| 0x1AA | 2 | 0x28AC | 1B | 0x19 | 10,387 | 2 | 0 | 2 | 0 |
| 0x1AC | 3 | 0x3828 | 4E | 0x19 | 14,351 | 2 | 0 | 2 | 0 |
| 0x1AE | 7 | 0x3724 | 58 | 0x19 | 14,091 | 2 | 0 | 2 | 0 |
| 0x1B0 | 8 | 0x3CC8 | E2 02 | 0x1A | 15,534 | 2 | 0 | 2 | 0 |
| 0x1B2 | 9 | 0x6488 | 1B | 0x19 | 25,711 | 2 | 0 | 2 | 0 |
| 0x1B4 | 10 | 0x4C10 | 1B | 0x19 | 19,447 | 2 | 0 | 2 | 0 |
| 0x1B6 | 11 | 0x5428 | 20 | 0x19 | 21,519 | 2 | 0 | 2 | 0 |
| 0x1B8 | 12 | 0x2F3C | 1E | 0x19 | 12,067 | 2 | 0 | 2 | 0 |
| 0x1BA | 13 | 0x42B8 | 1E | 0x19 | 17,055 | 9 | 0 | 9 | 0 |
| 0x1BC | 14 | 0x3A34 | 1B | 0x19 | 14,875 | 2 | 0 | 2 | 0 |
| 0x1BE | 15 | 0x2DC4 | 20 | 0x19 | 11,691 | 2 | 0 | 2 | 0 |
| 0x1C0 | 16 | 0x18D0 | 4A | 0x19 | 6,327 | 2 | 0 | 2 | 0 |
| **Total** | | | | | **200,300** | **35** | **0** | **35** | **0** |

The 35 raw candidates have c as the secondary selector: 21 have handler argument 0x14, and 14 have argument 0x1E. The helper varint after those arguments decodes to 1 in 15 candidates and 0 in 20. Resource 0x1BA contributes nine candidates; the other 13 streams contribute two each.

### Interpretation boundary

- **Confirmed negative corpus result:** there is no raw 0xB? 0x62 sequence and no raw 0xB? 0x06 sequence in these 14 initialized pQES command intervals. This expanded known corpus provides no new candidate route to slot 28 and no selector-0x06 candidate.
- **Not claimed:** this does not prove that the candidates are all executed commands, nor that slot 28 is globally unreachable. The sequential parser cursor has not yet been emulated through all preceding commands, and selectors/resources beyond 0x10 have not yet been scanned.
- The c-handler branch/field effects are documented separately under the selector-c handler checkpoint. Do not assign new semantic names to the subrecord fields from these byte counts alone.

### EPICA tool correction and validation

- EPICA unpacker preset version 1.0.2 now marks all 14 even resource IDs 0x1A6..0x1C0 as LZSS u32x4@0x08 containers; other unproven resources remain raw.
- Self-test: 61 LZSS resources; 416,520 stored bytes → 853,595 expanded bytes; all decoder/recompressor round-trips passed.
- Full extraction: 702 resource entries; 61 LZSS decoded, 641 retained raw/stored.
- No-edit pack with the original container as base was byte-identical to the input, SHA-256 cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e.
- Updated archive: tools/EPICA_Unpacker.zip, CRC check passed. The previous preset's 56-resource count is superseded.

### Next exact action

Emulate the actual command cursor, not a byte-pattern search, in the smallest direct-call stream: selector 0x00, resource 0x1A6. Its initialized command cursor is 0x19; its first raw c candidate is B9 63 14 at resource offset 0x2F. Trace every byte consumption from 0x19 through that candidate using the parser at 0x80043B04, the B-family dispatch at 0x80043D94, the secondary dispatch at 0x80046684, and the selected handlers. This will establish whether the raw candidate at 0x2F is actually reached as a command and whether the selector-c field transition is exercised. Then repeat for the closing c candidate at 0x1C89, using the proven cursor after the preceding commands.

**Progress:** this expands the validated corpus; no aggregate research percentage is changed without a defined new denominator.


## 2026-12-10 correction — pQES initializer command cursor and first executed c-route

The earlier scanner treated resource +0x18 as the initial 7-bit value. This is corrected by the full first-subrecord initializer 0x80046BD4: for the validated pQES variant, byte +0x11=0 selects the p branch; the input cursor advances to +0x14, reads BE16 +0x14..15, BE24 +0x16..18, consumes six descriptor bytes +0x19..1E, and only then calls 0x80044144 at +0x1F. The first command cursor is +0x1F + encoded_varint_length. All 14 streams in the 0x1A6..0x1C0 census have a one-byte varint at +0x1F, so every first command cursor is 0x20.

The corrected census scans 200,204 bytes; it still finds 35 raw B-family candidates, all followed by selector 0x63, with no selector 0x62 or 0x06. The earlier 200,300-byte range is superseded.

The sequential parser trace in docs/SEQ_COMMAND_PARSER_TRACE.md proves the first candidate in resource 0x1A6: five C-family commands consume through 0x2E, then the cursor is 0x2F; the next eligible parser pass reads B9 63 14, dispatches through 0x80046684 to 0x800456D4, consumes helper byte 01 at 0x32, and saves cursor 0x33. This is a confirmed executed command rather than a raw byte match.


## 2026-12-10 selector table tail — entries 0x11..0x1F and pQES format checks

The full 32-entry table and static direct-call domain are documented in docs/SEQ_SELECTOR_TABLE_TAIL_2026-12-10.md. The remaining selector entries map 0x11..0x1D to bases 0x1C2..0x1DA (even IDs), 0x1E to 0x1DC, and 0x1F to 0x1DD.

The 13 resources 0x1C2..0x1DA all decode from the manifest's raw/stored bytes using the verified game LZSS decoder and validate as kind-3 pQES/pBAV containers. Their sequential command walk totals 40,440 parser items; it finds 11 c/14, 5 c/1E, 11 cached-B0 selector06, and zero d/e/c-other counter producers. Ten raw B?63 byte pairs are parser-alignment false positives inside cached-0x90 helper/command bytes; the actual secondary-c call count is 16.

Resources 0x1DC/0x1DD are manifest-decoded LZSS outputs with pQES at +0x0C but no pBAV signature anywhere; their declared VAB offsets land on CRLF. They are excluded from the pQES/pBAV corpus. Separate fixed loads at 0x80018630/0x80018644 write them to $23+0x8C3B4 and $23+0x913B4; those buffers remain semantically unassigned pending consumer tracing.

## Resource-1 command tuple audit — both slots per record (2026-12-10)

The resource-1 interpreter does not have a separate three-byte stream. Each 32-byte command record contains two three-byte tuples at offsets +0x1A and +0x1D.

- At runtime VA 0x8006FC00, the interpreter sets the opcode cursor to record+0x1A and the third-byte cursor to record+0x1C.
- Dispatch table at 0x8006BE7C maps opcode 1 to 0x8007036C and opcode 3 to 0x8006FC48.
- Opcode 1 reads u8[cursor-1] and writes it to object+0x14B5 at 0x80070374. It reads u8[cursor]+1 and writes the countdown to object+0x14B6 at 0x80070388.
- Opcode 3 reads s8[cursor-1] and calls 0x800212D0 with flags 1 at 0x8006FC60–0x8006FC68. It skips that call when the input descriptor D+0x3A equals 2.
- Common tail 0x80070570–0x80070580 advances both cursors by 3 and repeats while the two-slot loop counter is below 2. Thus the two tuples are [record+0x1A,+0x1B,+0x1C] and [record+0x1D,+0x1E,+0x1F].

The new scanner `tools/japanese/scan_seq_command_tuples.py` validates the EPICA directory, all 64 block offsets, every 0x40-byte header, record count, 32-byte stride, block boundary, and both opcode slots for the 34 static main code-byte families. It cross-checks each family against the record count already documented in the table above. Synthetic tests are in `tools/japanese/tests/test_seq_command_tuples.py`.

### Full two-slot static census

- Original EPICA.BIN SHA-256: cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e.
- 34 static main code-byte families; 16,777 records; 33,554 three-byte command slots.
- Opcode 1: 2,867 tuples (slot 0: 2,505; slot 1: 362). The unsigned event-index byte written to +0x14B5 is never 0x1C in these tuples. This excludes selector 28 only from the enumerated static main command blocks; optional objects and any other runtime-generated path remain outside this census.
- Opcode 3: 467 tuples (slot 0: 272; slot 1: 195). All signed operands are valid indices 0..56 in the 57-row XA selector table.

| XA selector ID | Occurrences in opcode-3 tuples |
|---:|---:|
| 0 | 3 |
| 3 | 31 |
| 11 | 1 |
| 14 | 53 |
| 15 | 78 |
| 16 | 2 |
| 19 | 1 |
| 23 | 25 |
| 25 | 24 |
| 30 | 49 |
| 32 | 26 |
| 33 | 4 |
| 37 | 1 |
| 41 | 54 |
| 42 | 24 |
| 44 | 64 |
| 48 | 24 |
| 49 | 1 |
| 50 | 1 |
| 56 | 1 |

This supersedes the earlier first-slot-only opcode-3 census of 272 tuples: that count remains correct for slot 0, but slot 1 contributes another 195. The static scan counts stored tuples, not runtime executions; opcode-3 has the parent-state guard above, and the 34 static main families are not the complete optional-object domain. Do not assign song names from selector IDs.

## Resource-1 optional/main union command tuple census — 2026-12-10
The previous 34-family report covered only the main descriptor arrays. The 19 optional-template Q[0]/Q[1] keys are listed in the optional bridge section above; their union with the 34 main values is 38 unique primary-map code bytes. Four optional-only families (00, 02, 03, 2A) add raw pairs 109/10A, 10D/10E, 10F/110, 15D/15E.

The full union has 18,828 records / 37,656 three-byte tuple slots. Opcode 1 occurs 3,224 times (2,808 first slot / 416 second slot); the DSE event-index parameter 0x1C occurs zero times. Opcode 3 occurs 525 times (305 first slot / 220 second slot), with 24 observed XA selector IDs, all valid in 0..56. The complete per-family table and histogram are in [SEQ_OPTIONAL_COMMAND_TUPLE_AUDIT_2026-12-10.md](SEQ_OPTIONAL_COMMAND_TUPLE_AUDIT_2026-12-10.md).

Corrections: the former 272 opcode-3 total was only the first tuple position for the 34 main families; their full two-slot count is 467. Adding the four optional-only pairs contributes 58 more, yielding 525. Main families 0C and 2C each have two opcode-3 tuples in slot 1 even though slot 0 has none. This is a static corpus census, not proof every command executes or that no other dynamic family exists.

## Resource-1 runtime block-selector paths and tuple opcode-20 census — 2026-12-10

The 36-entry interpreter dispatch subtracts one from the stored opcode and indexes the table at `0x8006BE7C`. Entry 19 (stored opcode 20) points to `0x8006FF48`. That handler reads the signed second byte of the current three-byte tuple and passes it as A1/block ID to `0x8006F338` with A2=1. The updated command scanner includes opcode 20 and enforces a valid block ID in 0..63. Across the 38 main/optional resource families and 37,656 tuple positions, opcode 20 occurs zero times. Thus the explicit tuple-encoded arbitrary block-ID command is absent from the current static corpus.

A separate state-driven path reads the current block header byte +2 at `0x8006F688`: value 1 selects mode 5, value 2 selects mode 6; a per-slot descriptor halfword can add 0x24, yielding 41/42. The interpreter then calls `0x8006F338` for the current slot and performs an opposite-slot lookup through byte table `0x800975A8 + object+0x14B2` at `0x800707F4`. The proven relevant table entries are mode 5→block 0, mode 6→block 0, mode 41→block 32, mode 42→block 0.

Other directly observed F338 block arguments are 0, 1, 3, 4, 7, 24 and 25, in addition to the current-slot modes 5/6/41/42 and secondary block 32. The detailed branch gates, exact call sites, command-tuple census and transition-array writer boundary are in [SEQ_BLOCK_REACHABILITY_2026-12-10.md](SEQ_BLOCK_REACHABILITY_2026-12-10.md).

The four transition lists at main-state offsets `0x14EE`, `0x14FE`, `0x150E`, and `0x151E` are zero-initialized with the `0x9B164)-byte state allocation. Resource-1 reads them through object+`0x14D8/+0x14DC` at three sites per pointer and only resets first entries A[0]=-1/B[0]=1 at `0x8007121C/28/34/40`. Boot's direct immediate-offset scan found no data stores to those regions. This negative result is bounded to direct boot references and resource-1 pointer references; higher entries remain open against generic or other-overlay writes.

## Map-cell descriptor mode source is now proven — D+0x3A (2026-12-10)

Resource-1's `lh(*(O+0)+0x3A)` reads **input descriptor D+0x3A**, not a parent-object halfword. Boot function `0x80017098` obtains the current ten-byte map-cell record from `0x80080F10`, reads its signed first byte, uses row-indexed lookup pointer `0x80059658 + 4*row_index`, and stores the resulting byte at D+0x3A (delay slot `0x80017194`).

The exhaustive map census across all 56 boot descriptor rows confirms nonempty cell codes `0..6,8..11` (0xFF is empty; code 7 absent) and actual D+0x3A outputs 0/1/2/3 with counts 10,890 / 3,558 / 759 / 297. Values 2 and 3 are present in actual source maps. See `docs/SEQ_MAP_CELL_D3A_AUDIT_2026-12-10.md` and tool `tools/japanese/scan_map_cell_codes.py`.

This closes the producer and static value-domain questions, not the semantic labels of 0..3 or the runtime coordinate selection path. Keep D+0x3A distinct from state arrays, resource-1 object fields at +0x14EE, and the unrelated structure that stores to +0x3A through global base 0x800665B8.


## 2026-12-13 checkpoint — queued LoadImage polling can overlap the bank-1 TPAGE word

### Confirmed stack and callback path

Use the existing anchor **C**: SP immediately before runtime call `0x80029050 → 0x80019B7C`. On the conditional ID9/ID10 startup reload path, the current object loader has SP `C−0xB0) at `0x80016E6C`.

For an ID9/ID10 descriptor passed to the image parser:

| Function | Frame | SP relative to C |
|---|---:|---:|
| `0x80016E6C` caller | existing | `C−0xB0` |
| `0x80013560` descriptor parser | `0x38` | `C−0xE8` |
| `0x80031348` LoadImage wrapper | `0x20` | `C−0x108` |
| `0x80032F10` scheduler | `0x28` | `C−0x130` |
| `0x800331C0` queue consumer, if used | `0x20` | `C−0x150` |
| `0x80032940` final LoadImage handler, queued path | `0x30` | `C−0x180` |

- Parser `0x80013560` constructs RECT #1 at its `sp+0x14` and optional RECT #2 at `sp+0x20`; those pointers are passed unchanged through `0x80031348`.
- `0x80031348` obtains handler `0x80032940` and scheduler `0x80032F10` from the static table at `0x8005C22C). The scheduler stores callback, RECT pointer and image-data pointer in the queue record when taking its queue branch.
- The queue branch reaches `0x800331C0` at scheduler instruction `0x80033180`; the consumer calls the stored callback at `0x80033310`. Thus the queued callback enters `0x80032940` with the original RECT pointer in `a0`.
- At handler instruction `0x80032948`, `s17` is set to that RECT pointer and remains the saved callee-register value while the handler runs.

### Conditional TPAGE alias write

- In the final handler, `0x80032A40` branches around the polling call when bit `0x400` is set in the value read through global pointer slot `0x8005C37C). If the bit is clear, `0x80032A4C` calls `0x800336E0`.
- `0x800336E0` allocates `0x20) bytes and calls `0x80041F10`; the latter allocates `0x28) bytes. On the queued callback path, `0x80041F10` therefore has SP `C−0x1C8`.
- At `0x80041F28`, its ordinary callee-save instruction `sw s17,0x1C(sp)` writes four bytes at `C−0x1AC..C−0x1A9`. The bank-1 FT4 TPAGE halfword is at `C−0x1AA..C−0x1A9`; it is exactly the upper halfword of this saved RECT pointer. The intermediate bytes written to TPAGE are therefore `high16(RECT*)`, not an explicitly assigned texture-page value.
- In the same `0x80041F10` frame, the other nearby stores are `sw v0,0x10(sp)` at `C−0x1B8..C−0x1B5`, `sw s16,0x18(sp)` at `C−0x1B0..C−0x1AD`, and `sw ra,0x20(sp)` at `C−0x1A8..C−0x1A5`. None covers bank-1 CBA at `C−0x1B2..C−0x1B1`; this particular overlap writes TPAGE only.
- **Direct-submit contrast:** when `0x80032F10` calls `0x80032940` directly without going through `0x800331C0`, the corresponding `0x80041F10` SP is `C−0x1A8`; its `sw s17,0x1C(sp)` is at `C−0x18C..C−0x189` and does not overlap either bank-1 field.

### Runtime-condition boundary

- In the current startup setup, `0x80030D20` sets queue mode `0x8005C275=1` and clears the `0x8005C274..0x8005C2F3` state block, including queue indices and optional callback `0x8005C280`. `0x80032F10` takes its queued path when its ring/GPU/callback tests require it; otherwise it can call `0x80032940` directly.
- Before calling the queued handler, `0x800331C0` polls the same `0x8005C37C` status bit `0x400` and reaches the callback only after the bit is observed set. The final handler tests it again at `0x80032A40`. Therefore the stack-overlap write is a **confirmed conditional code path**, but whether the bit can become clear again between the consumer's poll and the handler's poll in the target startup execution is **Open**.
- This is not a final P2 texture-state result. Do not assign P2 TPF/CLUT or treat `high16(RECT*)` as an intended TPAGE. The final selected bank and actual packet-at-submission state remain unresolved.


### Timeout diagnostic descendant audit — no further writes to the FT4 bank aliases

- In the queued-handler frame, when `0x800336E0` times out, its diagnostic call at `0x8003377C` enters `0x80030310` with that routine's SP at `C−0x1B8`.
- `0x80030310` allocates 0x18 bytes. Its stack stores are at offsets +0x10, +0x18 and +0x1C, while the bank-1 CBA/TPAGE aliases are at +0x06..+0x07 and +0x0E..+0x0F relative to this diagnostic frame. No store targets either alias. Its pointer `sp+0x1C` is passed to the formatter as a read-only varargs source.
- Formatter `0x80030350` allocates 0x78 bytes and stores only within its own local frame (largest saved-register/RA offset +0x74). The bank aliases are at +0x7E/+0x86 relative to that formatter SP, outside its frame. Its output path calls `0x80030AB0`, which appends bytes to global buffer `0x80066770`; flush helper `0x80030BAC` sends that global buffer through `0x80030D10`. Neither receives the FT4 bank pointer.
- The rest of `0x800336E0` recovery resets global ring indices, saves/restores I_MASK through `0x800422AC`, and writes DMA2/GP1/GPU control registers through global pointers. No further stack destination aliases the bank fields.
- **Confirmed boundary:** the diagnostic and recovery descendants do not add another CBA/TPAGE stack writer. The conditional `sw s17,0x1C(sp)` at `0x80041F28` remains the only identified overlap in this LoadImage poll chain.
- **Open remains:** whether the queued path can see bit `0x400` clear again after `0x800331C0` has observed it set; this requires runtime/hardware state evidence, not another static stack-size calculation.



## 2026-12-13 checkpoint — state-0 dispatcher handler can set state 35 and re-enter the P1/FT4 handler

This extends the corrected state-table finding: although state 7 does not dispatch the P1/FT4 handler, the known `0x80019B7C` wait loop can reach state 35 through its state-0 handler.

### Exact dispatcher and state-0 handler path

- Dispatcher `0x8001C480` reads `G+0x16C` and jumps through table `0x800111F4`.
- Table index 0 selects thunk `0x8001C4C4`; that thunk directly calls `0x8001AF04` and then returns through `0x8001C674`.
- In `0x8001AF04`, after initial per-object / state checks, the branch at `0x8001AF88–0x8001AF8C` requires `(lhu(G+0x3AA8) & 0x0010) != 0). The path then tests `(lhu(G+0x3AB6) & 0x1000)` at `0x8001AF9C–0x8001AFA0`.
- When both bits are set, the path calls `0x80077170` at `0x8001AFA8`, then calls `0x80077370` at `0x8001AFBC`; it loads literal `0x23` at `0x8001AFC4` and stores it to `G+0x16C` in the delay slot at `0x8001AFCC`.
- Thus the exact state-35 writer is `sh 0x23,0x16C(G)` at `0x8001AFCC`, reached from dispatcher index 0 when those two global bits are set and the function’s earlier guards have passed.

### How this reaches Resource-1 P1/FT4 handler 0x8007858C

- The already documented `0x80019B7C` loop calls `0x8001E094` first and dispatcher `0x8001C480` second on each iteration.
- The wait setup initially sets state 40. When handler `0x8001C620` completes it clears state to 0. If `0x8001E094` does not take one of its documented state-41 transition branches, the same iteration dispatches state 0, selecting `0x8001C4C4 → 0x8001AF04`.
- If the guards and both flag bits in `0x8001AF04` pass, that handler writes state 35. The next wait-loop iteration sees nonzero state 35 at `0x8001E094` and takes its early exit, then dispatcher `0x8001C480` selects table index 35.
- Index 35 entry `0x80011280` points to `0x8001C514`; that thunk calls Resource-1 runtime `0x8007858C`, which is the P1/FT4 packet builder entry path.

### Evidence boundary

- **Confirmed:** a static state-0 → state-35 path exists in the same `0x80019B7C` wait loop; `0x8001AFCC` is an explicit writer of state 35, and index 35 is the table entry for `0x8007858C`.
- **Open:** the full earlier guard conditions inside `0x8001AF04`, the runtime production/lifetime of bits `G+0x3AA8.bit4` and `G+0x3AB6.bit12`, whether the state-35 branch is reached in the specific startup execution, and the live incoming SP at `0x8007858C` after this dynamic transition.
- The old C-relative bank aliases remain withdrawn. This establishes a route to the handler, but the exact SP at its actual entry must be recomputed from the state-0 handler and wait-loop frame, not borrowed from earlier loader-time stack contents.



### Confirmed input-refresh timing for the state-35 trigger

- In the `0x80019B7C` wait loop, if the completion latch is still false after the dispatcher, the branch at `0x80019C3C` calls `0x80019CE8` and then repeats the loop at `0x80019BF4`.
- `0x80019CE8` clears the transient fields at object offsets `+0x4680/+0x4684/+0x4686), performs its update helpers, and calls input checker `0x80012D80` at `0x80019D3C`. Therefore the PAD refresh happens before the next iteration's `0x8001E094 → 0x8001C480` dispatch.
- Inside `0x80012D80`, the secondary-resource gate reads `0x80063AA8) and `0x80063AB6` at `0x80012E0C–0x80012E30` **before** it invokes mapper `0x80013190` for port 1 at `0x80012E50` and port 2 at `0x80012E60`.
- For a digital PAD report (input type nibble 4), `0x80013190` writes current active-high state `~((record[2]<<8)|record[3])` through descriptor `0x80053558+0` to `0x80063AA8), then writes rising-edge mask `new & (old ^ new)` through descriptor `+4` to `0x80063AB6`.
- Consequently, after `0x80019CE8 → 0x80012D80` returns, the next state-0 dispatcher handler `0x8001AF04` reads the newly mapped current/edge fields. Its trigger bits `AA8&0x0010` and `AB6&0x1000` are sourced from the first PAD slot's current state and newly pressed edge, respectively.
- This identifies the state-35 branch as an input-conditioned route. The bit labels remain numeric here; no physical button names are assigned.



## 2026-12-13 checkpoint — Resource-1 graphics setup routine 0x80017974 normalizes selector 0x8006819C to zero before state 40

### Exact call and path

- Boot routine `0x80017098` has a direct JAL to `0x80017974` at `0x80017494`; this call occurs after the primary resource loads and before its later setup tail, including the state-40 write at `0x80017688`.
- At entry to `0x80017974`, it calls getter `0x80034450` at `0x800179AC`; the return value is saved in `s18`.
- The first toggle call is conditional: at `0x800179F8` it calls `0x8003109C(0)`; at `0x80017A00` it branches when the saved entry selector `s18 != 0). Only an entry selector of zero falls through to `0x80017A08`, which calls `0x800345F0`.
- A second `0x800345F0` call is unconditional at `0x80017C28), after the routine’s graphics/queue preparation.

### Toggle truth table

- `0x800345F0` reads the current selector at `0x800345F4`; at `0x8003466C` it computes `selector < 1`, and the delay-slot store at `0x80034678` writes that Boolean to `0x8006819C`. For the established 0/1 selector domain this is exactly a toggle: 0→1 and 1→0.
- If the selector entering `0x80017974` is 0: the conditional call at `0x80017A08` changes 0→1; the unconditional call at `0x80017C28` changes 1→0.
- If the selector entering `0x80017974` is 1: the conditional call is skipped; the unconditional call changes 1→0.
- Therefore, assuming the established selector domain {0,1}, `0x80017974` returns with **`0x8006819C=0`** for either entry value. The startup initializer `0x80033F00` also resets it to zero at `0x80033F44`, but prior toggles do not affect the post-`17974` value.

### Boundary

- **Confirmed:** this normalization happens in the `0x80017098 → 0x80017974` initialization path, before `0x80017098` later writes object state 40 at `0x80017688`.
- **Not established:** that this normalized value survives until every later state-35 P1/FT4 invocation. The wait-loop's repeated `0x80012D80` calls can invoke another toggle at `0x80012DE0` when `0x80063ABC==1`; another direct site at `0x80013B34` also tests that transient field. The source of that return value and the relative order of these later toggle sites against the dynamic index-35 dispatch remain open.
- Do not yet label bank 0 as the bank used by the P2 path. The current fact gives a zero value after this particular setup routine, not a live selector snapshot at the P1 helper call.



## Correction — 0x80012D80 selector toggle is unconditional; 0x80063ABC is set by a constant delay-slot write

This supersedes the earlier hypothesis that the selector toggle in `0x80012DE0` depends on the return value of `0x8003109C`.

- At `0x80012D98`, `a0=0). The call `0x8003109C` occurs at `0x80012DA0`; its delay slot at `0x80012DA4` stores the pre-call `v0` value to `0x80063AC0`. It does **not** store the DrawSync return to `0x80063ABC`.
- At `0x80012DA8`, `a0=1). `0x80012DB0` copies this literal into `v0`. The call `0x80041F10` is at `0x80012DB4`; its delay slot `0x80012DB8` stores that already-loaded constant `1` to halfword `0x80063ABC`.
- At `0x80012DCC`, the result of the following `0x80041F10` call is stored to `0x80063AC4`. At `0x80012DD0`, code reloads `0x80063ABC`; since the immediately preceding delay-slot store set it to 1, the comparison at `0x80012DD8` is satisfied and `0x80012DE0` calls toggle helper `0x800345F0`.
- After the toggle, `0x80012DF0` calls input-record dispatcher `0x80012E94`; its delay slot `0x80012DF4` clears `0x80063ABC` back to zero.
- Function `0x8003109C` calls the method at static dispatch structure `0x8005C22C+0x3C), which is `0x80033570). This is the DrawSync/queued-LoadImage wait handler; its return value does not control the 12DE0 toggle.
- Therefore, each completed execution through this unbranched portion of `0x80012D80` performs **exactly one** selector toggle at `0x80012DE0`, independent of the return from `0x8003109C). The separate wrapper `0x80013B34` can test `0x80063ABC`, but after a full 12D80 pass the delay-slot clear at 12DF4 leaves that flag zero.

**Correction to prior handoff:** the description that `0x80063ABC` is “populated from the preceding 0x8003109C return” is withdrawn. It is set to literal 1 by the delay slot of `jal 0x80041F10` at 0x80012DB4. Do not interpret that flag as DrawSync status.


### Confirmed earlier object guards before the state-35 PAD-bit branch in 0x8001AF04

- `0x8001AF20–0x8001AF34` reads selected object index from `G+0x174` and computes the 0x84-byte slot address `O=G+0x1A8+0x84*index`.
- `0x8001AF38` loads signed byte `O+0x1C9`. If it is nonzero, branch at `0x8001AF40` goes to `0x8001AF48`, calls `0x80082024`, and jumps to shared exit `0x8001B178). Thus the state-35 branch requires **`(s8)O[0x1C9] == 0`**.
- If the byte is zero, `0x8001AF58` calls `0x8001A214`, followed by `0x8001AF60` calling `0x80080F10`. The latter return is kept in `s17`; no branch on either return value occurs before the next guard.
- `0x8001AF68–0x8001AF74` reads `G+0x16E), masks bit `0x0002), and branches to `0x8001B178` if set. Therefore the state-35 PAD trigger additionally requires **`(G+0x16E & 0x0002) == 0`**.
- Only after these two object guards does the handler test `G+0x3AA8 & 0x0010` at `0x8001AF7C–0x8001AF8C` and `G+0x3AB6 & 0x1000` at `0x8001AF90–0x8001AFA0`. If both are set, it calls 0x80077170/0x80077370 and writes state 35 at `0x8001AFCC`.

**Complete proven entry predicate so far:**
`(s8)O[0x1C9] == 0`
AND `(G+0x16E & 0x0002) == 0`
AND `(G+0x3AA8 & 0x0010) != 0`
AND `(G+0x3AB6 & 0x1000) != 0`.

The earlier helper calls at `0x8001A214` and `0x80080F10` are part of the guarded path, but no return-value predicate is observed before the state-35 flag tests.



### Confirmed fast-return of helper 0x8001A214 on the state-35 path

- `0x8001AF58` calls `0x8001A214` before the `G+0x16E.bit1` and PAD-edge guards.
- At entry to `0x8001A214`, instructions `0x8001A220–0x8001A230` read `G+0x3AA8`, mask `0x0010), and branch directly to `0x8001A644` when the bit is set.
- `0x8001A644–0x8001A650` is the function epilogue (restore RA, add back 0x38 to SP, return). It bypasses the rest of `0x8001A214`, including its state/coordinate updates.
- The later state-35 condition requires exactly that same `G+0x3AA8.bit4` to be set at `0x8001AF88). Thus every execution that passes the current-state bit test for state35 also takes the early-return branch in `0x8001A214`.
- **Confirmed consequence:** on the successful state-35 path, `0x8001A214` contributes only its entry check and early return; its large body does not run. The subsequent `0x80080F10` accessor still executes.



### Confirmed effects of the 0x80077170 → 0x80077370 state-35 side-effect pair

The two calls made by `0x8001AF04` are not selector toggles. They temporarily install and then restore an overlay object/state selection.

#### 0x80077170

- It receives the selected overlay descriptor in `a0`; reads its halfword at `+8` as the object index; computes the slot at `G+0x21E8+0x84*object_index`.
- If slot marker `+0x2C0` is already nonzero, it exits without installing another state.
- It saves the prior global state halfword `G+0x16C` and selection halfword `G+0x170` into slot fields `+0x2C4/+0x2C6).
- It sets slot `+0x2C0=1`, writes temporary global state `G+0x16C=8`, and sets `G+0x170` to descriptor halfword `+8`.
- It calls `0x800774AC(0)` to populate/update the per-slot geometry records. A separate nested `0x800774AC(1)` call is conditional on the prior global state already being 8 and a slot-specific count check.

#### 0x80077370 on the actual AF04 path

- AF04 calls `0x80077370` at `0x8001AFBC` with `a1=0`.
- It locates the same 0x84-byte slot, loops over its descriptor records, and calls `0x800205E0` for each per-record operation.
- It then restores `G+0x16C` from slot `+0x2C4`, restores `G+0x170` from slot `+0x2C6`, and writes `3` to slot marker `+0x2C0`.
- Because AF04 passes `a1=0`, `0x80077370` branches to its epilogue at `0x80077488`; the later `a1==1` path that can call `0x80077370(1)` or `0x800774AC(0)` is not executed.

#### 0x800774AC / base helper 0x80020814

- `0x800774AC` walks the selected slot's descriptor count and calls base helper `0x80020814` with mode 0 or 1, each tuple's halfword at `slot_descriptor+0x24B2`, and pointer `G+0x142C).
- `0x80020814` computes a fixed-point value from the mode and tuple halfword and stores it at `*(G+0x142C+0x38)+0x14`. The caller then writes `0x80` (mode0) or `0x40` (mode1) to slot field `+0x21F0`.
- The inspected bodies of `0x80077170`, `0x80077370`, `0x800774AC`, and `0x80020814` contain no direct access to selector global `0x8006819C).

**Confirmed boundary:** this pair temporarily changes/restores the main object's state/selection fields and per-slot geometry metadata; it is not itself a direct writer of `0x8006819C).

**Open:** callees `0x8001FE88` (called from 77170), `0x800206C0` (called from 77170), and `0x800205E0` (called from 77370) have not yet been audited for indirect/secondary effects on selector or the state-35 preconditions.

### Leaf-callee audit — 0x8001FE88, 0x800206C0 and 0x800205E0 have no further calls

The three direct callees used by the state-35 overlay save/restore path have been disassembled to their return instructions.

- **Boot helper `0x8001FE88`** (called from Resource-1 `0x80077264`):
  - It is a leaf: no JAL/JALR in its body; return at `0x8001FFB0`.
  - It follows the descriptor pointers supplied in its arguments (`arg+0x30` and `arg+0x38`) and edits the pointed-to per-object record: resets/updates its halfword geometry/state fields, copies tuple fields, and advances the descriptor's cursor/count fields. It contains no absolute reference to selector global `0x8006819C`.
- **Boot helper `0x800206C0`** (called from Resource-1 `0x80077284`):
  - It is a leaf: two stores at `0x800206D0/0x800206D8` write the supplied pair to offsets `+0x38/+0x3C` of the selected record, then it returns at `0x800206D4` (delay-slot store at 0x206D8).
  - No selector global reference and no further calls.
- **Boot helper `0x800205E0`** (called from Resource-1 `0x800773D4`):
  - It is a leaf: no JAL/JALR; returns at `0x800206B8`.
  - It removes/compacts a selected entry in the per-slot descriptor list: marks the current entry `-1`, shifts the remaining per-entry selector halfwords, and decrements the descriptor's active count at `+0x10). All writes are through the supplied list/descriptor pointers.
  - No selector global reference and no further calls.

**Confirmed boundary:** the direct helper tree beneath `0x80077170 → 0x80077370` has no further hidden call descendants through these three functions. The examined helpers modify descriptor/record/list data rather than `0x8006819C) directly.

**Open:** `0x8001FE88) and `0x800205E0) perform pointer-based writes; their caller-provided descriptor/list pointers have not been proven disjoint from every possible global alias. This is a bounded “no direct selector reference/no further calls” result, not a universal proof against a maliciously aliased pointer.

#### Confirmed — queued GPU consumer masks I_MASK around queue polling and callback execution

- The queued LoadImage scheduler `0x80032F10` calls consumer `0x800331C0` at `0x80033180` after restoring the prior I_MASK at `0x80033178`.
- At consumer entry, if GPU status bit `0x10000000` is clear, `0x800331EC` calls `0x800422AC(0)`. The helper saves prior I_MASK and writes zero; consumer saves the returned mask at global `0x8005C3A8` (`sw v0,-0x3C58($1)` at `0x8003320C`).
- While that mask is zero, consumer checks queue read/write indexes, polls GPU status bits `0x10000000` and `0x40000000`, calculates the next queue record, and invokes its stored callback through `jalr` at `0x80033310`.
- When the queue drains / consumer exits its protected section, `0x80033378` calls `0x800422AC` with the saved value from `0x8005C3A8), restoring the prior hardware interrupt mask.
- This is a bounded critical section in the queued path reached from `0x800345F0 → 0x80034570/0x80034460 → 0x80031700 → 0x80032F10 → 0x800331C0`. It can defer Timer-2 IRQ service while the consumer polls or runs a queued callback, but it does not keep interrupts disabled after `0x800331C0` returns.
- The consumer's early exit at `0x800331E4` (GPU status bit `0x10000000` already set) bypasses the mask. Thus actual masking is state-dependent, not unconditional for every call.
- **Boundary:** static code proves the mask stores/restores and the callback call occurs inside the protected region. It does not prove which queue callback is pending in the exact state-35 pass or how long the queue consumer remains masked in a target run.





#### Corrected — base helper 0x80033DA0 inserts a DMA/OT node at a shared link head

The bit-level operation (confirmed from 0x80033DA0) is a link splice, not a two-value swap. Let A=[a0] and B=[a1]:

- [a1] becomes (B & 0xFF000000) | (A & 0x00FFFFFF): the inserted node receives the previous low-24 successor of the head link.
- [a0] becomes (A & 0xFF000000) | (a1 & 0x00FFFFFF): the head link now points to the inserted node.
- The high 8-bit tag/length byte of each word is preserved. The a1 low-24 source is the node address itself, not the old contents of [a1].

#### Resource-2 five-record use — one shared head, five inserted nodes

The earlier wording that described a pointer read from record+4 was incorrect. The actual register base is constant across the loop:

- At 0x8006D3B0, the current object/context selects one of two 0x168-byte blocks allocated at context+4 and context+8. The chosen block pointer is stored in context+0.
- 0x8006D344 loads that selected block pointer into s17 from [context+0].
- The loop initializes s16=0x58. On each pass, a1 = s17+s16 (the current 0x28-byte record), then s16 advances by 0x28.
- Crucially, the load at 0x8006D378 is lw a0,4(s17), where s17 is the selected block base, not the current record address. It is the same block-level pointer on every iteration.
- Resource-2 builder 0x8006D62C initializes that block:
  - at 0x8006D674 it writes 4 to [base+0];
  - at 0x8006D678 it writes base+0x14 to [base+4] (the delay slot of the 0x80033E30 call);
  - it creates five records at base+0x58, +0x80, +0xA8, +0xD0, +0xF8, each 0x28 bytes, and sets their DMA tag/header and packet bytes.
- Therefore 0x8006D344 sets a0 = [base+4]+0x3C = base+0x50 on every pass; a1 is each successive record. It calls 0x80033DA0 five times, inserting those five records, one at a time, into the **same link head at base+0x50**.
- This is consistent with a PS1 DMA/ordering-table packet chain. The precise submission/consumer of this newly built list remains to be traced; do not infer draw order or high-level object names yet.

#### Confirmed — all five Resource-2 nodes carry a 9-word GP0 FT4 command

- In Resource-2 builder 0x8006D62C, each node starts at base+0x58+i*0x28 and is initialized by base helper 0x80033E30:
  - store byte 0x09 at node+0x03 (DMA tag's extra-word count);
  - store byte 0x2C at node+0x07 (GP0 command byte).
- The same builder writes RGB bytes 0x80, 0x80, 0x80 at node+0x04, +0x05, +0x06. Therefore the first GP0 word at node+0x04 is exactly 0x2C808080.
- DMA2 linked-list semantics: tag high byte 0x09 means nine additional 32-bit words follow the tag. These are one GP0 command word plus eight parameter words.
- PSX-SPX GP0 polygon opcode fields decode command 0x2C as:
  - polygon command class (top bits 001);
  - flat shading (IIP=0);
  - four vertices (VTX=1);
  - texture mapping enabled (TME=1);
  - semi-transparency off / opaque (ABE=0);
  - texture modulation enabled (TGE=0).
- Thus each of the five nodes starts with GP0 command word 0x2C808080: flat-shaded, textured, opaque, modulated quadrilateral (FT4). The DMA tag length 9 matches the nine GP0 words required for this textured quad.
- **Scope:** this identifies the primitive class and command flags. The remaining eight GP0 words still need to be decoded individually for XY, UV, CLUT, TPAGE and fourth-vertex data. It does not yet prove the actual pixel depth or which CBA/TPAGE region supplies the texture.

**Hardware reference:** PSX-SPX, Render Polygon Commands: https://psx-spx.consoledev.net/dev/ps1/gpu/render-polygon-commands/ and DMA Channels: https://psx-spx.consoledev.net/dev/ps1/system/dmachannels/.

#### Confirmed hardware semantics — Resource-2 list is a PS1 DMA2 linked-list transfer

PSX-SPX's GPU/DMA specification matches the exact values written by 0x80032E74:

- GP1(04h), at 0x1F801814, uses bits 0–1 for DMA direction. Value 2 selects CPU-to-GP0 DMA request mode.
- DMA channel 2 registers are MADR=0x1F8010A0, BCR=0x1F8010A4, CHCR=0x1F8010A8.
- CHCR=0x01000401 selects RAM-to-GPU direction, linked-list synchronization mode, and DMA start/enable.
- In DMA2 linked-list mode, BCR is unused; transfer follows node tags until an end marker. Each node header's bits 0–23 are the next-node address (or end marker), and bits 24–31 are the number of additional 32-bit words in that node.
- Thus 0x80032E74's writes GP1=0x04000002, MADR=list_head, BCR=0, CHCR=0x01000401 are an exact PS1 GPU DMA2 linked-list launch, not merely a generic queue callback.
- The scheduler path 0x80032F10 / queue consumer 0x800331C0 checks GPU readiness and runs the list handler. The low-level handler itself performs the final register writes.

**Sources**
- PSX-SPX, GPU/DMA channel overview and DMA2 linked mode: https://psx-spx.consoledev.net/graphicsprocessingunitgpu/
- PSX-SPX, DMA Channels / linked-list node header format: https://psx-spx.consoledev.net/dev/ps1/system/dmachannels/
- PSX-SPX, GP1(04h) DMA direction: https://psx-spx.consoledev.net/graphicsprocessingunitgpu/#gp1-04h

#### Confirmed — list-mode handler 0x80032E74 starts GPU channel-2 linked-list DMA

Original PS-X EXE initialized words at file offsets 0x4CB7C–0x4CB88 provide the hardware register pointers used by the handler:

- 0x8005C37C = 0x1F801814 (GPU GP1 control port);
- 0x8005C380 = 0x1F8010A0 (DMA channel 2 MADR);
- 0x8005C384 = 0x1F8010A4 (DMA channel 2 BCR);
- 0x8005C388 = 0x1F8010A8 (DMA channel 2 CHCR).

The list callback at 0x80032E74 performs four direct stores in this order:

1. 0x04000002 to *(0x8005C37C) = GP1 0x1F801814;
2. a0 (the linked-list head passed from Resource-2) to *(0x8005C380) = DMA2 MADR;
3. 0 to *(0x8005C384) = DMA2 BCR;
4. 0x01000401 to *(0x8005C388) = DMA2 CHCR, which starts the transfer using this linked-list head.

This closes the hardware handoff: Resource-2's five 0x28-byte packet nodes plus the per-index descriptor node are linked at the head at selected_block+0x50, passed through 0x80032F10 list-mode to callback 0x80032E74, and then used as the DMA2 linked-list source.

**Boundary:** the register writes and addresses are directly confirmed from the executable bytes and callback body. Exact GP1/CHCR bitfield names and the GPU-side packet opcodes/visual meaning remain separate interpretation work; no P2 texture-depth or CBA conclusion follows from this DMA-list proof.

#### Confirmed — backend table selects separate list and direct-RECT handlers

The original PS-X EXE dispatch structure at file offset 0x4CA2C (runtime base 0x8005C22C) contains:

| Offset | Function pointer | Role proven by call sites |
|---:|---:|---|
| +0x08 | 0x80032F10 | shared queue/scheduler entry |
| +0x18 | 0x80032E74 | handler passed for linked-list mode |
| +0x20 | 0x80032940 | handler passed for direct RECT/Image mode |

- Resource-2 path: 0x80031690 loads method [0x8005C22C+0x08] = 0x80032F10, passes context [0x8005C22C+0x18] = 0x80032E74 as a0, list_head as a1, and a2=a3=0.
- Direct LoadImage RECT path through base wrapper 0x80031348 instead passes handler [0x8005C22C+0x20] = 0x80032940 as a0, RECT* as a1, a2=8, and image-data pointer as a3.
- Thus both paths enter the same scheduler, but the callback selected by the scheduler differs by mode. Resource-2 DMA-list mode uses 0x80032E74, not 0x80032940.
- The table values are present verbatim in the original executable bytes at offsets +0x08/+0x18/+0x20 from structure base 0x8005C22C.

#### Confirmed — Resource-2 list head is passed to the base LoadImage scheduler in list mode

- Resource-2 0x8006D42C calls 0x80035250 with the selected 0x168-byte block as a0.
- 0x80035250 loads the list head pointer from [block+0x10] and passes it as a0 to 0x80031690.
- 0x80031690 resolves the base-EXE dispatch structure:
  - global pointer slot is at 0x8005C26C (calculated by lui 0x8006 plus signed displacement -0x3D94; it is **not** 0x8006C26C);
  - the pointer stored there is the static structure at 0x8005C22C;
  - method at structure+0x08 is 0x80032F10;
  - context at structure+0x18 is passed as a0.
- It invokes that method with a0=context, a1=list_head, a2=0, a3=0. This is a distinct call signature from direct image-RECT submission through 0x80031348, which invokes the same scheduler with a2=8 and a3=image_data.
- Therefore the five packet nodes plus the 16-byte descriptor inserted by 0x80034318 are handed as a linked list to base scheduler 0x80032F10 through the configured backend method.
- **Open:** the internal branch taken by 0x80032F10 when a2=0/a3=0, the actual queue/DMA transfer semantics for this list mode, and when its asynchronous work is considered complete.

#### Confirmed — the five packets and the 16-byte descriptor share one submitted DMA-list head

- Resource-2 helper 0x8006D3B0 selects one of the two allocated 0x168-byte blocks and stores the selected block pointer in context+0.
- Base helper 0x80035280 is called with a0=0, a1=0, a2=selected_block. It sets:
  - [block+0x08]=0;
  - [block+0x0C]=0;
  - reads [block+0]=4 and [block+4]=block+0x14;
  - computes [block+0x10] = [block+4] + (4 << [block+0]) - 4 = (block+0x14)+0x40-4 = block+0x50;
  - then calls 0x80031588 with a0=block+0x14 and a1=0x10.
- Therefore block+0x10 is the shared DMA-list head pointer, and the head/tag storage is at block+0x50.
- Resource-2 0x8006D344 inserts the five 0x28-byte packet records at block+0x58, +0x80, +0xA8, +0xD0, and +0xF8 into this head via 0x80033DA0.
- After the PAD/state check, 0x8006D42C calls base helper 0x80034318 with a3=selected_block; that helper builds/updates a 16-byte descriptor at global table address 0x800780E0 + 16*index and inserts it into the same list using a0=[block+0x10], a1=descriptor address, then 0x80033DA0.
- 0x8006D42C next calls 0x80035250(block). That helper loads [block+0x10] and passes this list head to 0x80031690. The latter resolves the runtime backend method at [*(0x8006C26C)+0x08] and calls it with a1=list_head (a0 is the backend's context at vtable+0x18).
- This proves the Resource-2 stage path builds a list of five packet nodes plus a separate per-index descriptor node, then submits that shared list through the configured backend method. The backend's final hardware/DMA behavior remains to be traced.

#### Resource-2 internal dispatcher — five-stage table can conditionally reach 0x8006C244

- Resource-2 function 0x8006CF94 is a five-stage indirect dispatcher. It initializes stage index s19=0 at 0x8006CFD0, checks s19<5 at 0x8006CFE0, calculates table entry address from s19*4, loads the handler pointer and jumps through jr at 0x8006CFF8.
- The five 32-bit handler pointers are stored at Resource-2 payload offset +0x34 (runtime base 0x8006BDB8 → VA 0x8006BDEC):
  | Stage | Handler VA |
  |---:|---:|
  | 0 | 0x8006D000 |
  | 1 | 0x8006D0D8 |
  | 2 | 0x8006D1B0 |
  | 3 | 0x8006D1E8 |
  | 4 | 0x8006D228 |
- The dispatcher calls setup helpers 0x8006D484, 0x8006D594, then 0x8006D2B0(4) before entering the stage loop. Handlers update s19 and can repeat earlier stages; this is a staged state machine, not a single straight-line call sequence.
- Stage-4 handler begins at 0x8006D228. It sets a0=5, a1=1, a2=0x23F and calls Resource-2 function 0x8006C6D0 at 0x8006D234.
- In function 0x8006C6D0, the direct call at 0x8006C77C enters initializer 0x8006C244. Thus if the five-stage dispatcher reaches handler 4, the call chain reaches the stream-object initializer whose prologue includes instruction 0x8006C270 (sw s3,0x2C(sp)).
- **Conditionality:** the current static disassembly proves the table, handler and nested call edges. It does not yet prove that a particular execution of 0x8006CF94 advances to stage 4, nor whether the stage-4 operation succeeds and completes the initializer. The external caller at 0x80029B34 supplies one confirmed entry to 0x8006CF94; the transition conditions inside stages 0–3 remain to be resolved.

#### Additional active Resource-2 entry — boot loader 0x80029B2C enters overlay function 0x8006CF94

- A separate base-EXE function around runtime VA 0x80029B04 does not use the 0x80015DE0 dispatch table. It loads Resource ID2 directly at:
  - 0x80029B24: a0=2;
  - 0x80029B28: a1=*(s19), the caller-owned resource/overlay destination;
  - 0x80029B2C: JAL 0x80014748, compressed-resource loader.
- Immediately after the loader returns, 0x80029B34 directly calls runtime VA 0x8006CF94 in the now-loaded Resource-2 overlay.
- The return value is saved in s17 at 0x80029B3C. The caller branches on it:
  - result 1 takes the successful/continuation path;
  - result 2 invokes base helper 0x8002A808 with a0=*(0x800666E0), a1=2, then returns to the loop;
  - other non-1 results follow the alternate state/continuation path and can also re-enter the loop.
- The back-edge at 0x80029B74 returns to 0x80029B28 while the secondary result in s16 is not 1. Once the loop exits, it calls 0x80016144 at 0x80029B7C and helper 0x800275A4 at 0x80029B88.
- A second independent Resource-2 load occurs at 0x80029B9C (a0=0, a1=*(s19)), followed by a direct call to overlay VA 0x80077514 at 0x80029BA4. 0x80077514 disassembles as a branch/dispatch table region rather than a conventional function prologue; its exact calling convention/role is Open.
- Therefore Resource 2 is **not globally unreachable** despite slot 3 of the 0x80015DE0 table being unselected by its current selector stub. The base path at 0x80029B2C is an independent confirmed load/entry route.
- **Open:** which outer state/event invokes the 0x80029B04 owner function, the internal overlay dispatch from 0x8006CF94, and whether that route reaches the 0x8006C244 stream-object initializer.

#### Dispatcher correction — the Resource-2 handler at table slot 3 is not selected by this base call

- The handler pointer table is at 0x800101D4; the first four entries in original PS-X EXE initialized data are:
  - slot 0 → 0x80015E30;
  - slot 1 → 0x80015F9C;
  - slot 2 → 0x80015F9C;
  - slot 3 → 0x80015E4C.
- In dispatcher 0x80015DE0, the indirect selector helper is called at 0x80015E04 with a0=0x80010104. The target 0x80013AD4 is a two-instruction stub: jr ra at 0x80013AD4 with delay-slot move v0,zero at 0x80013AD8. Thus this static call returns selector **0**.
- The bounds/index code at 0x80015E10–0x80015E28 therefore dispatches table slot 0 (0x80015E30), not slot 3 (0x80015E4C).
- Slot 0 loads Resource ID3 via 0x80014748 and calls Resource-3 runtime entry 0x80074B18. The Resource-2 path previously recorded at slot 3 (load ID2, then call 0x8006C6D0 twice) is valid code in the table but is **not reached by this dispatcher invocation with the current 0x13AD4 stub**.
- **Scope:** this does not prove Resource 2 is never loaded or that 0x8006C6D0 is globally unreachable. Other boot/overlay loaders, computed dispatches, or another version of the active executable may reach it. The next check is a whole-image scan for other ID2 loader calls and direct/indirect entries to Resource-2 runtime functions.

#### Resource-2 address mapping — 0x8006C270 is an instruction in the stream-object initializer

**Confirmed overlay identity and entry path**

- Base boot dispatcher function at runtime 0x80015DE0 obtains a selector value from helper 0x80013AD4, bounds it to 0..12, and dispatches through the 13-entry handler pointer table at base address 0x800101D4.
- One handler block begins at boot runtime 0x80015E4C. It calls resource loader 0x80014748 with resource ID **2** (argument in the JAL delay slot at 0x80015E54), placing that overlay into its fixed execution window at 0x8006BDB8.
- After the ID2 load returns, the same handler directly calls Resource-2 runtime 0x8006C6D0 twice:
  - first call at 0x80015E60, arguments a0=3, a1=1, a2=0x55F;
  - second call at 0x80015E70, arguments a0=4, a1=1, a2=0x55F.
- Resource-2 function 0x8006C6D0 makes the internal direct call to 0x8006C244 at 0x8006C77C, passing sign-extended a0, its saved a1 and a2.

**Meaning of the exact VA 0x8006C270 under Resource 2**

- Resource-2 function 0x8006C244 begins with addiu sp,sp,-0x38 at 0x8006C244.
- At 0x8006C26C it saves ra; at **0x8006C270** it executes sw s3,0x2C(sp). This is a local callee-save store in the initializer's stack frame, not a global variable address or callback pointer.
- In the same function, allocator 0x80013418 creates an object whose base is stored at global 0x80081A18 (store at 0x8006C2A0). The first three object dwords receive the three input arguments at +0x00/+0x04/+0x08; several further buffer pointers and fixed size/geometry fields are initialized.
- It obtains the current selector through 0x80034450 and stores it in object +0x38 at 0x8006C33C.
- It then calls 0x8006FCF4 and 0x8006FF90, calls 0x8003DBF0 with the allocated ring buffer, and calls 0x80041110 with the stream configuration. The subsequent loop invokes CD command helper 0x8003E14C (command 2, a2=0) and polls 0x80040E90(0x1E0); this is the same executable path family already identified as PsyQ streaming/CD service setup.
- A separate overlay-2 helper 0x8006C518 checks object/state at global 0x80081A1C, and the initializer ultimately clears that global at 0x8006C440 on its normal completion path.

**Scope**

- **Confirmed:** when Resource 2 is the active overlay, runtime VA 0x8006C270 is the stack-save instruction above. It is not a callback pointer.
- Resource 1 maps the same VA to static string bytes at payload +0x4B8; this remains true only while Resource 1 is active. The shared overlay window is context-dependent.
- **Open:** semantic labels for the three Resource-2 initializer arguments, the full meaning of the object at 0x80081A18, and whether any later function installs callbacks into this stream object. Do not call 0x8006C244 a callback initializer solely because it sets up the ring/stream.

#### Address-space correction — 0x8006C270 is Resource-1 static string data at overlay base 0x8006BDB8

- The original EPICA.BIN used for this analysis has SHA-256 cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e.
- Its ID1 directory entry is stored at absolute EPICA offset 0x25800, length 0x2C648.
- The already loader-confirmed Resource-1 overlay base is 0x8006BDB8. Therefore runtime VA 0x8006C270 maps to Resource-1 payload offset:
  0x8006C270 - 0x8006BDB8 = 0x4B8.
- Original ID1 bytes at payload offset 0x4B8 are:
  83 67 00 00 49 4E 44 45 58 20 45 52 52 4F 52 20 3E 20 4D 49 44 49 4E 46 4F 00.
  The ASCII portion beginning at +0x4BC is INDEX ERROR > MIDIINFO; the leading 83 67 00 00 belongs to the preceding encoded string/data.
- **Confirmed for Resource 1's active overlay image:** 0x8006C270 is inside this static string/data region, not a callback pointer slot in the Resource-1 payload as stored on disc.
- **Important scope limit:** resources 1 and 3 are alternative fixed-base overlays, so the same runtime VA can hold different bytes when another overlay is loaded. This finding does not rule out a different meaning for 0x8006C270 while Resource 3 or another image occupies the overlay window. Do not equate it with base-EXE diagnostic callback slot 0x8005C270 (which contains 0x80030310); they are separate addresses in separate address-space contexts.

#### Confirmed — diagnostic callback descendants do not mask IRQs or write selector state

- Fixed diagnostic target `0x80030310` has a 0x18-byte frame and makes a single direct call to formatter `0x80030350` at `0x80030334`.
- Formatter `0x80030350` uses its own 0x78-byte frame and a parser jump table for format tokens. Its only direct call targets are:
  - `0x80030AB0`, which appends bytes to global output buffer `0x80066770` and updates its global write cursor;
  - `0x80030BAC`, which flushes that buffer through `0x80030D10`.
- `0x80030BAC` calls only `0x80030D10`; the latter is a BIOS B(35h) trampoline (`t2=0xB0), `t1=0x35)), not an EXE callback pointer. No other direct JAL/JALR descendants are present in this formatter tree.
- The complete static range `0x80030310–0x80030D10` contains no call to `0x800422AC`, no COP0 Status read/write, no direct access to selector `0x8006819C`, and no direct call that registers/unregisters Timer-2 callback slot 6.
- **Scope:** this rules out explicit IRQ-mask changes and direct selector writes in the diagnostic callback/formatter tree. It does not prove BIOS B(35h)'s internal behavior, nor does it prove the diagnostic path is entered; that still depends on `0x8005C276 >= 2` and a runtime route to setter `0x80030E94`.

#### Confirmed correction — pre-store helpers have a mode-gated diagnostic callback

The previous statement that the pre-store helpers have no relevant indirect callbacks was too broad. Their mode-gated diagnostic route is now explicit:

- Global mode byte is `0x8005C276), formed in these functions as `0x80060000−0x3D8A`.
- In helper `0x800318CC):
  - `0x800318EC` reads `0x8005C276`; `sltiu` at `0x800318F4` skips the diagnostic path when mode is 0 or 1.
  - For mode >=2, `0x80031900–0x80031918` loads callback pointer from `0x8005C270` and invokes it indirectly at `0x80031914`, passing diagnostic format string `0x80011F04` and the helper's input descriptor.
  - It later calls the method pointer at `*(0x8005C22C+0x10)=0x80032DFC` through JALR at `0x80031948`.
- In helper `0x80031004):
  - `0x8003101C` reads the same mode byte; `0x80031024` skips the diagnostic path for modes 0/1.
  - For mode >=2, `0x80031030–0x80031048` loads the same callback `0x8005C270) and calls it indirectly at `0x80031044`, passing format string `0x80011E04` and its argument.
  - It then uses method pointer `*(0x8005C22C+0x10)=0x80032DFC` at `0x80031080`.
- The static callback pointer at `0x8005C270` is `0x80030310` (the LoadImage/RECT diagnostic formatter already identified above). This is not the GPU backend pointer at `0x80062EA4); the two callback families must remain distinct.
- **Mode-value boundary:** boot setup `0x80030D20` clears the state block `0x8005C274..0x8005C2F3` through `0x80033D04` at `0x80030D88–0x80030D9C`, so this initialization sets `0x8005C276=0`. The same EXE contains setter `0x80030E94), which can store its argument to this mode byte, but no direct JAL call to `0x80030E94` appears in the supplied base disassembly. Runtime/indirect setter use is not yet excluded.
- **Open:** whether any computed/indirect path changes `0x8005C276) to >=2 before the state-35 selector-toggle call. Until that is resolved, the diagnostic JALR remains a conditional path, not a proven active callback during this window.

#### Confirmed instruction ordering — 0x800345F0 is a non-atomic selector read/modify/write

- The helper first reads `0x8006819C` at `0x800345F4` to select the per-selector table entries used for its work.
- After preparatory calls `0x800318CC` (`0x80034628`) and `0x80031004(1)` (`0x80034630`), it reads the selector **again** at `0x80034660`.
- At `0x8003466C`, it computes `new_selector = (current_selector < 1)`. The store to `0x8006819C` is the delay-slot instruction at `0x80034678) of `jal 0x80034570` at `0x80034674). The value is therefore committed only after the second read and immediately before the callee begins.
- The VBlank callback `0x80013B18` invokes this same helper on the state-35 path, but it does so from the forced wait inside `0x80012D80`, after the mainline has set ABC and before the mainline selector test. The theoretical second-read/store re-entry analysis below applies to other call paths, not to the serialized per-refresh state-35 route. The pre-store callees `0x800318CC` / `0x80031004` and their statically resolved helpers `0x800321BC), `0x8003244C), `0x800324E4), `0x8003257C), `0x80033D04), and `0x80032DFC` have no direct `0x800422AC` or COP0 Status write in their bodies. (The later `0x80031700 → 0x80032F10 → 0x800331C0` path may mask IRQs, but it begins after the selector store.)
- **Historical RMW race cases for unrelated callers (not the normal successful-wait state-35 route; timeout remains open):**
  1. **Before the mainline second read at 0x80034660:** the callback can toggle first; the mainline then reads the callback's new value and toggles it again. The final selector can return to the original value.
  2. **After the mainline second read but before delay-slot store at 0x80034678:** the callback can toggle from the old value, then the mainline commits its stale pre-interrupt complement. The callback's selector write is overwritten; the final selector reflects only one net toggle from the original value.
  3. **After the mainline store at 0x80034678:** the callback reads the already-toggled selector and toggles it again. The final selector can return to the original value.
- Therefore the previous simplified statement that an IRQ before/after the mainline branch yields only a fixed one-or-two-toggle parity is **superseded**. The final selector depends on the exact interruption point inside the non-atomic helper, not just the number of callback entries.
- **Open for other callers only:** whether another IRQ path can pre-empt these helper intervals; the state-35 refresh callback path itself is serialized by the `0x80062EE4` wait. Do not assign a final selector value from static call counts alone.

### Confirmed — selector-toggle helper contains a nested, bounded I_MASK critical section

- In `0x800345F0`, the selector value is written at `0x80034678` (delay slot of `jal 0x80034570` at `0x80034674)). It then calls `0x80034460` at `0x8003467C` before returning.
- `0x80034570` calls `0x80031700` at `0x800345D0`; `0x80034460` also calls `0x80031700` at `0x800344D8`. In `0x80031700`, after building the GPU transfer descriptor, `0x8003178C` invokes the static dispatch-structure method at `0x8005C22C+0x08`, which is `0x80032F10`.
- `0x80032F10` has an explicit critical section:
  - `0x80032F7C` calls `0x800422AC` with `a0=0`; helper `0x800422AC` reads and returns the previous halfword at I_MASK pointer `*(0x80062EAC)`, then stores zero to that hardware register.
  - The prior mask is saved at global `0x8005C3A4` (store at `0x80032F90`).
  - In the direct-handler branch, `0x80033024` calls `0x800422AC` with that saved mask. In the queue branch, `0x80033178` performs the corresponding restore before entering `0x800331C0` at `0x80033180`.
- This proves that a selector toggle can enter GPU/queue code which temporarily masks hardware IRQ sources, then restores the previous mask. It does **not** make the entire `0x800345F0` invocation atomic: the selector is already stored at `0x80034678`, and the mask is restored before the helper returns. There are code intervals before/after the nested critical section in which an enabled IRQ may be serviced for other selector-helper callers.
- Those generic critical-section facts do not imply a Timer-2/VBlank nested toggle during the state-35 refresh route described in the correction below. The exact branch taken by `0x80032F10` depends on queue/GPU state; static evidence establishes the critical-section writer and restore points, not a real-time execution trace.

## Correction — MIPS JAL delay slots clear the shared latch before callback dispatch

This supersedes the earlier wording in the Timer-2/shared-latch checkpoint that said `0x80063ABC` is cleared only after `0x80012E94` returns.

- `0x80012DF0` is `jal 0x80012E94`; the instruction at `0x80012DF4` is its **delay slot** (`sh zero,0x3ABC(s0)`). Under MIPS control-transfer semantics, this store executes before the callee `0x80012E94` begins. Therefore the queue `0x80063A10` is dispatched only after the transient latch has already been cleared.
- Likewise, in Timer-2 callback `0x80013B18`, `0x80013B3C` is `jal 0x80043064` and `0x80013B40` is its delay-slot store clearing `0x80063ABC`. The callback clears the latch before entering the updater traversal, not after the traversal returns.
- Thus the queue callback bodies run outside this particular `ABC=1` interval. Their LoadImage/GPU waits, including `0x80032F10`'s temporary I_MASK critical section, cannot extend or protect the latch window in `0x80012D80`.
- **Correct latch interval:** it starts when `0x80012DB8` stores literal 1 and ends when `0x80012DF4` executes as the delay slot before `0x80012E94`. The only mainline read/test is `0x80012DD0/0x80012DD8`; the mainline toggle is `0x80012DE0).
- A Timer-2 interrupt during that short interval remains a possible race:
  - If the callback reads ABC=1 before the mainline `0x80012DD0` load, it may toggle at `0x80013B34` and clear ABC; the mainline then observes zero and skips `0x80012DE0` (one toggle total).
  - If it runs after the mainline has already read 1 and committed to the branch, the callback can toggle and clear ABC, after which the already-taken mainline branch still toggles at `0x80012DE0` (two toggles total).
  - If it runs after the mainline toggle but before `0x80012DF4`, it can also produce a second toggle.
  - After `0x80012DF4`, the callback sees ABC=0 and does not toggle.
- **Still Open:** whether interrupts are enabled for the complete `0x80012DB8–0x80012DF4` interval on the target path, and whether Timer-2 callback registration remains active there. Do not assign a deterministic selector parity yet.

## 2026-12-13 correction — state-35 refresh intentionally waits for VBlank and callback consumes ABC

- Setup `0x80017530` calls `0x80018748` at `0x80017660`. `0x80018748` writes literal 2 to `0x80063ABE` at `0x80018790`; this remains in force until the wait-loop exit cleanup at `0x80017804`.
- The third call to `0x80041F10` inside `0x80012D80` therefore has `a0=2`. Its second `0x80042088` call waits for `0x80062EE4+1), guaranteeing one further IRQ0/VBlank increment before it returns.
- Dispatcher `0x80042918` increments `0x80062EE4` at `0x80042944). Wrapper `0x80047704` calls the saved `0x80042918` handler first and then calls callback `0x80013B18` from `0x80062FA0`. The waiting mainline resumes only after the wrapper and callback return.
- The callback sees `0x80063ABC=1` (set in delay slot `0x80012DB8`), calls selector helper `0x800345F0` at `0x80013B34), and clears ABC in delay slot `0x80013B40`. Mainline then reads zero at `0x80012DD0` and does not take `0x80012DE0`.
- Therefore each normally completed `0x80012D80` counter wait on this state-35 route has one selector toggle through the VBlank callback. This is not a Timer-2/IRQ6 race and not a nested mainline/callback RMW race on the normal successful-wait path; the explicit counter wait serializes it. Timeout/late-IRQ behavior is not covered.
- Exact refresh count remains 33 by state-35 write and 34 at first state-35 handler entry. Including the pre-loop setup call `0x80017548 → 0x80016144 → 0x80016208`, total selector-helper calls are 34 and 35 respectively, relative to selector at setup entry.
- The second callback/next VBlank potentially required by the two waits sees ABC=0 and does not toggle again. Exit cleanup clears `0x80063ABE` at `0x80017804`.
- This supersedes the earlier Timer-2/shared-latch race sections for the state-35 route. Timer-2 remains a distinct supported mechanism elsewhere in the executable.

**Still open:** only the absolute selector value at setup entry (and alternate entry paths outside this proven caller chain); the relative call count on the stated route is closed.

## 2026-12-13 checkpoint — state-40 readiness timer lasts exactly 32 dispatcher calls

### Initialization on the 0x80017098 setup path

- At boot `0x80017678–0x80017684`, caller sets `a0=2), `a1=8), then calls `0x800137B4`; delay-slot at `0x80017688` writes state `0x28) (40) to `G+0x16C`.
- `0x800137B4` writes:
  - `0x80063A4E = a1 = 8` at `0x800137C8);
  - `0x80063A4C = 0x00FF` at `0x800137D0);
  - `0x80063A50 = a0 = 2` at `0x800137EC).
- The bit `0x0002` in `0x80063A50` selects the signed-counter return path in `0x8001383C` (test at `0x80013888)); with this call's value 2, the function returns the current signed `0x80063A4C` halfword.

### Countdown and dispatcher behavior

- State-40 table handler `0x8001C620` calls `0x8001383C`. If it returns nonzero, the handler returns without changing state. When it returns zero, the handler clears `G+0x16C` at `0x8001C638`.
- `0x8001383C` subtracts `0x80063A4E` from `0x80063A4C` and stores the result at `0x8001386C`. If the signed result is negative, it clamps the stored counter to zero at `0x8001387C`.
- Starting at 255 with decrement 8:
  - after 31 calls, the value is 7 (nonzero), so state 40 remains active;
  - on call 32, 7−8 is negative, so the value clamps to 0; `0x8001383C` returns 0 and `0x8001C620` clears state 40.
- While state remains 40, `0x8001E094` sees `G+0x16C != 0` at `0x8001E0A8) and branches directly to its epilogue at `0x8001E1E8`. It therefore does not take any of its state-0 → state-41 transition branches during the countdown.
- Direct-store census of these three globals in the EXE: initialization writes at `0x800137C8/137D0/137EC`; countdown update/clamp at `0x8001386C/1387C`. No additional direct constant-address writer was found in the inspected boot image.

### Selector-count boundary

- If the state-35 transition later succeeds through the 40→0→35 route, the 32 state-40 dispatcher calls themselves are now a fixed, proven count.
- This does **not** yet give the complete selector count. The later setup audit proves `0x80063ABE=2` and a VBlank counter wait in each `0x80012D80`; on normal successful waits the toggle is done by callback `0x80013B18` before the mainline `0x80012DE0` test. See the 2026-12-13 final state-35 refresh model below.



## 2026-12-13 checkpoint — exact mainline refresh count to the first state-35 dispatch

**Source:** original executable, SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.

- `0x80019B7C` enters the wait loop. Before its first dispatcher call, `0x80019BEC` unconditionally calls `0x80012D80` (initial refresh #1).
- Each iteration calls dispatcher `0x8001C480` at `0x80019C0C`, then tests the object halfword at `0x80019C2C` (object+0x19E). When it is not 1, `0x80019C3C` calls `0x80019CE8`; that function reaches exactly one `0x80012D80` call at `0x80019D3C`.
- On the immediate successful `state 40 → state 0 → state 35` route, the state-40 handler `0x8001C620` is dispatched 32 times. Its 32nd call clears state 40 at `0x8001C638`. Before state 41 is dispatched, the object+0x19E latch remains zero on this route, so each of those 32 dispatcher calls takes one refresh.
- The next dispatcher invocation is the state-0 handler `0x8001C4C4`, which calls `0x8001AF04`. On the successful guarded branch, state 35 is written at `0x8001AFCC`. The wait loop then performs one more `0x80019CE8 → 0x80012D80` refresh before its next dispatcher invocation reaches state-35 table entry `0x8001C514` and Resource-1 handler `0x8007858C`.
- **Exact count on this route:** at the instruction that writes state 35, 33 mainline `0x80012D80` passes have completed (1 initial + 32 after state-40 dispatches). At the first entry to the state-35 handler, 34 passes have completed (one additional refresh after the state-35 write).
- Each ordinary `0x80012D80` pass performs one mainline selector-toggle call at `0x80012DE0` when its latch test sees 1. Thus the no-interrupt baseline is 33 mainline toggles by the state-35 write and 34 by the first state-35 handler entry. This is a count of the mainline passes, **not** a final selector value or a guarantee against asynchronous Timer-2 interleaving.
- **Scope/condition:** 34 is for the immediate successful state-0 transition on the 40→0→35 route. If the state-0 guard/input check does not succeed at its first opportunity, every additional wait-loop retry adds another refresh pass.
- **Latch evidence:** the original base EXE's direct-offset census finds the only explicit store to object+0x19E at `0x8001C670`, in the state-41 handler. No direct +0x19E access was found in the four extracted resource overlays. This supports the zero-latch count above on the route before the first state-35 dispatch; it does not rule out every possible aliased pointer write.

**Still open:** Timer-2 registration/interrupt interleaving may add, replace, or overwrite selector toggles. The count above must not be used by itself to assign the selector value at state-35 entry.

## 2026-12-13 correction — callback lifetime and pre-loop selector toggle on the state-35 route

**Wait-loop route from the original EXE:**

- `0x80019B7C` calls setup `0x80017530` at `0x80019B8C`.
- Setup unconditionally calls `0x80016144` at `0x80017548`; `0x80016144` unconditionally calls selector helper `0x800345F0` at `0x80016208`. This is one confirmed pre-loop toggle call.
- Setup installs CPU IRQ0 wrapper `0x80047704` through `0x80013C0C → 0x80047494(1)` at `0x80017648`. The wrapper chains saved handler `0x80042918` and callback `0x80013B18` from `0x80062FA0`.
- Do not confuse the end of `0x80017530` (`0x800176A8`) with cleanup. The restore function is separate `0x800176AC`, called at wait-loop exit by `0x80019C4C` only after object+`0x19E == 1` (load at `0x80019C2C`, branch at `0x80019C34`). It calls `0x80013F40` at `0x80017784`, which reaches `0x80044854` and reinstalls the previous IRQ0 handler saved at `0x80062FA4`. Thus the callback remains installed through the incomplete-dispatch retry passes.
- VBlank/IRQ0 callback `0x80013B18` reads latch `0x80063ABC` at `0x80013B24`; when set it calls `0x800345F0` at `0x80013B34`, then clears the latch in delay slot `0x80013B40` before `0x80043064`. On normal completion of the `0x80041F10(2)` counter wait it is called synchronously before mainline resumes and consumes the latch; timeout/late-IRQ behavior remains separate.
- Mainline refresh count remains 33 passes at state-35 write and 34 at first state-35 handler entry. Including the pre-loop `17548 → 16144 → 16208` call gives a no-interrupt baseline of 34 direct selector-toggle calls at state-35 write and 35 at first handler entry, provided each refresh counter wait completes normally and invokes the chained VBlank callback. The callback can change the number/order, and calls are relative to the selector at entry to `0x80017530`.
- `0x80029058 → 0x80016144 → 0x80016208` is post-loop and excluded. `0x80017A08/0x80017C28` are on separate `0x8001B5DC → 0x80017098 → 0x80017974` path; they are not added without proof that this path feeds the current wait invocation.
- The GPU queue consumer at `0x800331C0` restores I_MASK before returning. It is reached in the graphics path after selector store `0x80034678`; this bounded mask does not protect the selector RMW itself.

**Supersedes all previous statements in this file that the state-35 wait-loop callback is Timer-2/IRQ6 or that wrapper `0x80047704` is removed before entering the retry loop.**

## 2026-12-13 final state-35 refresh model — forced VBlank callback per pass

The third `0x80041F10` call in `0x80012D80` is not a passive timer sample on this path:

- `0x80017530 → 0x80018748` sets `0x80063ABE=2` at `0x80018790`.
- `0x80012D80` stores ABC=1 in its delay slot at `0x80012DB8), then calls `0x80041F10(2)`.
- The argument-2 path in `0x80041F10` waits via `0x80042088` for `0x80062EE4+1`. IRQ0 dispatcher `0x80042918` increments that counter and the chained `0x80013B18` callback runs before IRQ return.
- `0x80013B18` consumes ABC, toggles via `0x800345F0`, and clears ABC in delay slot `0x80013B40`. The mainline resumes and sees ABC=0; it skips `0x80012DE0`.
- Thus one completed refresh equals one VBlank-callback selector toggle on the state-35 route. With 33/34 refreshes plus the one pre-loop selector toggle from `0x80017548 → 0x80016144 → 0x80016208`, total calls are 34/35 at the state-35 write/first handler entry. No extra nested toggle is added by the mainline branch.

## Final 2026-12-13 IRQ-mask qualification for the state-35 refresh

- CPU IRQ0 handler registration through 0x8004256C temporarily zeros I_MASK, sets bit0 for the non-null 0x80047704 handler, then restores the updated mask.
- Direct 0x800422AC calls exist at 0x80032F7C, 0x80033024, 0x80033178, 0x800331EC, 0x80033378, 0x80033430, 0x80033544, 0x80033784 and 0x80033800; none is in the pre-wait sequence 0x80012D80 → 0x80041F10 → 0x80042088. The 0x80063A10 queue is dispatched after the counter wait.
- The callback itself may enter GPU code that temporarily masks I_MASK, but it does so from within the already-running IRQ0 wrapper after dispatcher 0x80042918 has incremented 0x80062EE4; the mask is restored before the handler returns.
- 0x80042088 has a bounded 0x8000-iteration poll. One toggle per refresh and total 34/35 calls are therefore established for normal successful counter waits only. Timeout/late-IRQ fallback is not closed.

## STELLA.XA runtime SetLoc paths — 2026-12-26

The caller trace is recorded in `docs/STELLA_XA_RUNTIME_SETLOC_TRACE_2026-12-26.md`. Resource-2 contains two direct calls to `0x8006C6D0`: `0x8006D234` selects Resource ID 4 row 5, while `0x8006DF44` selects row 3 or row 4 depending on halfword `[s3+0x9A]`. Both paths reach `0x8006C244`, which calls `0x800155A4` to resolve the chosen extent's start LBA and then calls `0x8003E14C` with CD command `0x02` (SetLoc). The actual SetLoc starts are therefore confirmed by game code: row 3 = 55409, row 4 = 69209, row 5 = 83009.

The caller's `a2` values (1372 or 575) are stored in object field `+8` and later compared against asynchronous stream-record field `+8` returned by `0x800410AC`; their semantics remain open. The row lengths give source extent ends 69208, 83008, and 88848, but the caller trace does not yet prove the game reads all the way to those exact last LBAs. Keep actual runtime last-read LBA / Stop validation open.
