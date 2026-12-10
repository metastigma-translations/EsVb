# Resource map cell → resource-1 descriptor D+0x3A audit

Date: 2026-12-10

## 1. Exact producer in the boot executable

The value at **resource-1 setup descriptor D+0x3A** is selected from the current map cell. This closes the producer and the static input domain; it does not assign a semantic name to values 0–3.

At boot function `0x80017098`:

- `0x800170E8` calls map-cell helper `0x8001783C`.
- `0x8001715C` calls `0x80080F10`, which returns a pointer to the current 10-byte cell record.
- `0x80017164–0x80017178` reads the current descriptor row index from `*(state+0x1380)`, multiplies it by four, and resolves a row pointer from the 56-entry pointer table at VA `0x80059658`.
- `0x8001717C` reads the signed first byte of the selected cell record.
- `0x80017180–0x8001718C` adds that signed cell code to the row lookup pointer and reads one unsigned byte from the selected 12-byte lookup array.
- The delay-slot store at `0x80017194` writes that byte to stack field `D+0x3A` (D is the boot-created resource-1 input descriptor).

Exact dataflow:

```text
row_index = *(state+0x1380)
cell_ptr  = 0x80080F10(state)
cell_code = s8[cell_ptr+0]
lookup    = *(u32 *)(0x80059658 + 4*row_index)
D[0x3A]   = u8[lookup + cell_code]
```

This is not the separate map/resource lookup at `0x800665B8`, nor a field in EPICA resource 6. The pointer table and the selected cell record are the two proven inputs to D+0x3A.

## 2. Source of the current cell record

Boot scene setup at `0x80017D3C` selects the map EPICA resource using the low halfword of the 56-row descriptor at VA `0x80057DAC`, then loads it through `0x800148FC`.

The resource-6/map payload header fields used by the loader are:

- dword[0] = 6 (map resource kind);
- dword[2] = copied source offset in 32-bit words;
- dword[3] = copied size in 32-bit words.

At `0x80017E10–0x80017E28`, the byte-copy helper `0x80030120` copies:
- source = expanded map resource + `4*dword[2]`;
- length = `4*dword[3]`;
- destination = `state+0x4698`.

The copied subrange begins with two little-endian 16-bit grid dimensions. Ten-byte cell records start at `state+0x469C`. Helper `0x80080F10` calculates the current cell pointer from these ten-byte records.

## 3. Exhaustive static scan of all 56 boot descriptor rows

Inputs:
- `SLPS_014.65` size **346,112 bytes including the 0x800-byte PS-X EXE header**; SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`. The header at file offset `0x1C` declares text size `0x54000` (344,064 bytes) loaded at `0x80010000`; the earlier 338,944-byte size was incorrect and is corrected here.
- `EPICA.BIN` size 46,120,960 bytes; SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.

Added reproducible scanner: `tools/japanese/scan_map_cell_codes.py`. It validates the EPICA directory/EOF marker, decodes every unique referenced map resource using the verified game LZSS routine, verifies the type-6 map header, checks that the copy subrange ends exactly at decoded EOF, validates the grid byte count `4 + width*height*10`, and applies the actual row-specific 12-byte lookup pointed to by the executable. It processes all 56 row references, including repeated resource IDs, because each row can have its own lookup table.

Results:
- 56 descriptor rows; 24 unique map resource IDs.
- 19,060 cell records summed across all 56 row/resource combinations; 15,504 nonempty, 3,556 empty.
- Every map's copied extent and every 10-byte record passed the exact size/bounds checks.
- Nonempty first-byte cell-code domain: `0..6, 8..11`. Code 7 does not occur in any of the 56 maps.
- Empty-cell byte: `0xFF` (loaded by MIPS `lb` as -1); excluded from the nonempty cell-code histogram and from the D+0x3A result histogram.
- Every nonempty cell code indexes the 12-byte lookup without going outside it.
- D+0x3A result domain from the actual row-specific lookup and actual nonempty map-cell data is exactly **0, 1, 2, 3**. Values 2 and 3 are present in actual source maps, not merely in unused lookup entries.

### Global histograms

Cell first-byte codes (including 0xFF empty marker):

| Cell code | Count |
|---:|---:|
| 0 | 5,623 |
| 1 | 1,352 |
| 2 | 1,823 |
| 3 | 210 |
| 4 | 1,810 |
| 5 | 860 |
| 6 | 960 |
| 8 | 1,296 |
| 9 | 600 |
| 10 | 743 |
| 11 | 227 |
| 0xFF (empty) | 3,556 |

D+0x3A outputs for nonempty cells:

| D+0x3A | Count |
|---:|---:|
| 0 | 10,890 |
| 1 | 3,558 |
| 2 | 759 |
| 3 | 297 |

The counts above sum to 15,504 nonempty cells.

### Row-by-row validation

`D+0x3A counts` are calculated using the lookup array selected by that specific row pointer, not a shared assumed table.

| Descriptor row | Map resource | Grid | Cell records | Nonempty cell codes | D+0x3A output counts |
|---:|---:|---:|---:|---|---|
| 0x00 | 0x010 | 20x14 | 280 | 0 | 0:190 |
| 0x01 | 0x012 | 24x10 | 240 | 0,4,8 | 0:90,1:150 |
| 0x02 | 0x014 | 24x10 | 240 | 0,8,11 | 0:153,1:3,2:28 |
| 0x03 | 0x016 | 32x18 | 576 | 0,11 | 0:335,1:43 |
| 0x04 | 0x018 | 18x16 | 288 | 0,4 | 0:185 |
| 0x05 | 0x01a | 16x20 | 320 | 6 | 0:320 |
| 0x06 | 0x01c | 18x22 | 396 | 0,4,5,8 | 0:203,1:181 |
| 0x07 | 0x01e | 22x20 | 440 | 0,8 | 0:236 |
| 0x08 | 0x020 | 16x20 | 320 | 6 | 0:320 |
| 0x09 | 0x01c | 18x22 | 396 | 0,4,5,8 | 0:203,1:181 |
| 0x0a | 0x01c | 18x22 | 396 | 0,4,5,8 | 0:203,1:181 |
| 0x0b | 0x022 | 20x20 | 400 | 0,1,4,11 | 0:194,1:71,2:73,3:16 |
| 0x0c | 0x024 | 20x14 | 280 | 9,10 | 0:144,1:52 |
| 0x0d | 0x026 | 12x24 | 288 | 0,4,5 | 0:144,1:22,2:92 |
| 0x0e | 0x028 | 16x22 | 352 | 0,1,5,8,9 | 0:107,1:18,2:83,3:84 |
| 0x0f | 0x02a | 20x20 | 400 | 0,4,8,10 | 0:91,1:159,3:81 |
| 0x10 | 0x02c | 20x17 | 340 | 0,4,8 | 0:250 |
| 0x11 | 0x02e | 24x16 | 384 | 3,4 | 0:70,1:286 |
| 0x12 | 0x030 | 17x16 | 272 | 2,8,11 | 0:179,1:26,2:1 |
| 0x13 | 0x032 | 20x17 | 340 | 2 | 0:263 |
| 0x14 | 0x034 | 18x13 | 234 | 0,1,4,8,10 | 0:211 |
| 0x15 | 0x036 | 28x20 | 560 | 0,8 | 0:200,1:240 |
| 0x16 | 0x038 | 24x13 | 312 | 0,8,10 | 0:200,1:82 |
| 0x17 | 0x038 | 24x13 | 312 | 0,8,10 | 0:200,1:82 |
| 0x18 | 0x030 | 17x16 | 272 | 2,8,11 | 0:179,1:26,2:1 |
| 0x19 | 0x018 | 18x16 | 288 | 0,4 | 0:185 |
| 0x1a | 0x024 | 20x14 | 280 | 9,10 | 0:144,1:52 |
| 0x1b | 0x016 | 32x18 | 576 | 0,11 | 0:335,1:43 |
| 0x1c | 0x016 | 32x18 | 576 | 0,11 | 0:335,1:43 |
| 0x1d | 0x032 | 20x17 | 340 | 2 | 0:263 |
| 0x1e | 0x02e | 24x16 | 384 | 3,4 | 0:70,1:286 |
| 0x1f | 0x026 | 12x24 | 288 | 0,4,5 | 0:144,1:22,2:92 |
| 0x20 | 0x01c | 18x22 | 396 | 0,4,5,8 | 0:203,1:181 |
| 0x21 | 0x01e | 22x20 | 440 | 0,8 | 0:236 |
| 0x22 | 0x01a | 16x20 | 320 | 6 | 0:320 |
| 0x23 | 0x022 | 20x20 | 400 | 0,1,4,11 | 0:194,1:71,2:73,3:16 |
| 0x24 | 0x03a | 20x10 | 200 | 0,4,5 | 0:62,1:86,2:33 |
| 0x25 | 0x030 | 17x16 | 272 | 2,8,11 | 0:179,1:26,2:1 |
| 0x26 | 0x032 | 20x17 | 340 | 2 | 0:263 |
| 0x27 | 0x034 | 18x13 | 234 | 0,1,4,8,10 | 0:211 |
| 0x28 | 0x038 | 24x13 | 312 | 0,8,10 | 0:200,1:82 |
| 0x29 | 0x034 | 18x13 | 234 | 0,1,4,8,10 | 0:211 |
| 0x2a | 0x034 | 18x13 | 234 | 0,1,4,8,10 | 0:211 |
| 0x2b | 0x038 | 24x13 | 312 | 0,8,10 | 0:200,1:82 |
| 0x2c | 0x022 | 20x20 | 400 | 0,1,4,11 | 0:194,1:71,2:73,3:16 |
| 0x2d | 0x03a | 20x10 | 200 | 0,4,5 | 0:62,1:86,2:33 |
| 0x2e | 0x016 | 32x18 | 576 | 0,11 | 0:335,1:43 |
| 0x2f | 0x02e | 24x16 | 384 | 3,4 | 0:70,1:286 |
| 0x30 | 0x03c | 16x20 | 320 | 0,2,4,8 | 0:127,1:52 |
| 0x31 | 0x026 | 12x24 | 288 | 0,4,5 | 0:144,1:22,2:92 |
| 0x32 | 0x028 | 16x22 | 352 | 0,1,5,8,9 | 0:107,1:18,2:83,3:84 |
| 0x33 | 0x030 | 17x16 | 272 | 2,8,11 | 0:179,1:26,2:1 |
| 0x34 | 0x024 | 20x14 | 280 | 9,10 | 0:144,1:52 |
| 0x35 | 0x032 | 20x17 | 340 | 2 | 0:263 |
| 0x36 | 0x03e | 17x16 | 272 | 0,1,4,5 | 0:229,1:43 |
| 0x37 | 0x038 | 24x13 | 312 | 0,8,10 | 0:200,1:82 |

## 4. Resource-1 consumers and evidence boundary

The descriptor field is consumed by multiple distinct resource-1 branches:

- `0x8006CC40`: branch when D+0x3A equals 2, skipping a call to `0x80021100`.
- `0x8006D0E0`: the value 2 selects the path loading raw resources `0x197/0x198` instead of the alternative descriptor path.
- `0x8006F704`: a nonzero value bypasses the block-7 fallback.
- `0x8006FC50`: value 2 suppresses the opcode-3 call to `0x800212D0`.
- `0x80071188`: nonzero selects the reset path; zero consumes the per-slot A/B transition arrays.

The numeric states 0–3 are now fully grounded in actual map-cell source data. Their high-level semantic names are **not** assigned here. In particular, do not rename them “map type”, “cutscene”, “no audio”, or similar without tracing the call-specific behavior to a demonstrated game concept.

The census covers every static descriptor row and every cell in its associated copied map. It does not claim that every map cell becomes the active cell at runtime; `0x80080F10` returns the one current cell selected by runtime coordinates. The input-domain and output-domain proof is exhaustive for the static map corpus.
