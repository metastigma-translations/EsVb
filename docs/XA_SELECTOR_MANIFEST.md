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
