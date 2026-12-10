# Fixed-loaded pQES-only streams — EPICA resources 476 and 477

Date: 2026-12-10  
Executable: SLPS_014.65  
Inputs: decoded EPICA resources 476 / 477 from the supplied archive.

## 1. Correction to the previous handoff

The call at 0x800134F8 is not a consumer of either fixed-loaded resource. It is the allocator release/coalescing routine: it receives a previously allocated buffer pointer and reconnects adjacent free-list blocks using the metadata at pointer-0x18 and pointer-0x14. The resource consumers occur earlier in 0x80017098.

The two files are not ordinary standalone pQES/pBAV containers. Both have pQES at +0x0C but have no pBAV signature anywhere. The sequence-open call receives a separately opened VAB handle from global halfword 0x8006659C.

## 2. Fixed-load and consumer dataflow

### Fixed loads

In object loader 0x80017D3C:

- 0x80018620–0x8001862C forms destination $23 + 0x8C3B4 and resource ID 0x1DC (476).
- JAL 0x800148FC at 0x80018630 decodes resource 476 into that object-relative buffer; the delay slot stores the earlier sequence-open result at object+0x13C4.
- 0x80018638–0x80018648 forms destination $23 + 0x913B4 and resource ID 0x1DD (477).
- JAL 0x800148FC at 0x80018644 decodes resource 477 into that second buffer.

The loader uses the game LZSS path. Manifest-decoded payload sizes and SHA-256 values match the original stored resources and the current EPICA manifest.

### Actual sequence consumer

Function 0x80017098 reads the current primary subrecord index from object+0x174 and computes its 0x84-byte subrecord address. It tests that subrecord's byte +0x1C8 at 0x800173D0–0x800173D8:

- If +0x1C8 is zero, it selects buffer object+0x8C3B4 (resource 476).
- If +0x1C8 is nonzero, it selects buffer object+0x913B4 (resource 477).

In either branch, the code:

1. Loads dword[buffer+0] at 0x800173F4 / 0x8001742C.
2. Multiplies it by four at 0x800173FC / 0x80017434.
3. Uses buffer + 4*dword[buffer+0] as the sequence-data pointer in the delay slot of JAL 0x80013CC8 at 0x80017400 / 0x80017438.
4. Loads signed halfword global 0x8006659C into a1 at 0x800173F8 / 0x80017430.
5. Passes a2=1 (set in the branch delay slot at 0x800173DC).
6. Stores the returned sequence handle at object+0x13C8 (0x80017408 / 0x80017440).

Both resources have dword[+0]=3, so the sequence pointer is exactly buffer+0x0C, where the pQES signature begins. The code does not read dword[+4] to find a VAB header on this path.

Immediately afterward, 0x80017098 calls 0x80013DB4 on the existing sequence handle at object+0x13C4 with numeric argument 0x28 (0x80017450–0x80017454), then on the new handle at object+0x13C8 with:
- 0x28 when +0x1C8 was zero (0x80017464–0x80017468);
- 0x26 when +0x1C8 was nonzero (0x80017464–0x8001746C).

The meanings of 0x28 and 0x26 are not assigned here.

### Where the VAB handle comes from

The setup path at 0x80017530 calls 0x80020C50 with a0=1 at 0x8001759C. In 0x80020C50, selector/mode 1 chooses raw VAB resources 13 and 14, loads them, and opens the VAB through 0x80013C58. The returned signed handle is stored at global halfword 0x8006659C at 0x80020D08; the selected mode is stored at 0x8006659E in the same delay slot.

A separate direct caller at 0x8002790C invokes 0x80020C50 with mode 0, which selects resources 420 and 421. Therefore 0x8006659C is a mutable current VAB handle, not a hard-coded ID. The 0x80017098 consumer uses whichever handle is currently stored there; the mode-1 call from 0x80017530 is the observed setup path that opens resources 13/14.

This makes the relationship explicit: resources 476/477 provide the pQES sequence stream; the VAB body/header was opened separately and is supplied as a signed handle through 0x8006659C.

### Direct caller of 0x80017098

The full base-EXE disassembly contains one direct JAL caller of 0x80017098: 0x8001B5DC. The caller checks the return from 0x8008DB4C at 0x8001B5D4 and skips the 0x80017098 call when that value is nonzero. When it calls, the delay slot sets a0=0. No semantic name is assigned to the guard or that zero argument.

## 3. Decoded resource structure and parser trace

Both resources:

- have dword[+0]=3;
- have pQES at +0x0C;
- have +0x11=0, selecting the established pQES initializer branch;
- have the one-byte initial helper 0x01 at +0x1F, returning 10;
- start the first command at +0x20;
- contain no pBAV signature anywhere in the expanded file.

| Resource | Expanded bytes | SHA-256 | dword[+4] × 4 | Bytes at that offset | First command |
|---:|---:|---|---:|---|---:|
| 476 (0x1DC) | 17,192 | eaa3748b821d928244711d8441a3bdfc75ccbbec92d56af49b7aaccb81e8598b | 0x4324 | 0D 0A 0D 0A | 0x20 |
| 477 (0x1DD) | 19,960 | 5867605f843c37f6583344d8dfe3357c656eb6675d7b95c2a23c2f5e3c36e0f2 | 0x4DF4 | 0D 0A 0D 0A | 0x20 |

The dword[+4] values are preserved as raw header values. They are not used by the 0x80017098 sequence-open call and their landing on CRLF bytes does not justify naming them as a VAB offset.

### Sequential parser results

The new walker uses the same byte-consumption paths previously recovered from 0x80043D94 and 0x80043FB8. It stops at the first parser-reached c/0x1E route because that handler may rewind based on record+0x1D. Counts include the five single-byte unsupported-high-nibble fall-through controls which the parser consumes without changing the cached mode.

| Parser item | Resource 476 | Resource 477 |
|---|---:|---:|
| Total consumed parser items through first c/0x1E | 5,285 | 5,991 |
| Fresh 0x90 controls | 3,080 | 3,702 |
| Cached 0x90 commands | 2,190 | 2,274 |
| Fresh 0xC0 commands | 7 | 7 |
| Ignored one-byte 0x80-family controls | 5 | 5 |
| Fresh B-family commands | 2 | 2 |
| Cached B0 selector commands | 1 | 1 |

Actual secondary routes in resource 476:

| Offset | Form | Selector | Argument | Helper | Next cursor |
|---:|---|---:|---:|---|---:|
| 0x1933 | fresh B0 | 0x63 ('c') | 0x14 | 01 | 0x1937 |
| 0x1937 | cached B0 | 0x06 | 0x7F | 01 | 0x193A |
| 0x431A | fresh B0 | 0x63 ('c') | 0x1E | 00 | 0x431E |

Actual secondary routes in resource 477:

| Offset | Form | Selector | Argument | Helper | Next cursor |
|---:|---|---:|---:|---|---:|
| 0x1BD6 | fresh B0 | 0x63 ('c') | 0x14 | 01 | 0x1BDA |
| 0x1BDA | cached B0 | 0x06 | 0x7F | 01 | 0x1BDD |
| 0x4DED | fresh B0 | 0x63 ('c') | 0x1E | 00 | 0x4DF1 |

The five ignored controls in each stream are one-byte high-bit controls in the unsupported 0x80 family. In 0x80043D94, the input cursor has already advanced past the control byte before the unsupported high-nibble branch returns; the cached mode in record+0x16 is not replaced and no operands/helper are consumed. Exact offsets and byte values:

- Resource 476: 81@0x0D0C, 81@0x1687, 81@0x2A89, 81@0x3737, 81@0x40B2.
- Resource 477: 82@0x0048, 81@0x20EA, 81@0x2172, 81@0x21FB, 82@0x2306.

### Repeat/terminal boundary

Each stream follows the same observed first-pass sequence pattern:

1. c/0x14 sets up the subrecord and saves the cursor immediately after its helper.
2. Cached-B0 selector 0x06 / argument 0x7F performs the already-confirmed +0x1C/+0x1D/+0x15 transition.
3. The intervening mode-0x90 segment routes through the same slot-0 handler path audited in the prior SEQ trace.
4. The first-pass cursor reaches c/0x1E.

The c/0x1E handler's >=0x7F branch can restore the saved cursor from record+8. Therefore the following physical bytes are recorded, but not claimed to execute on this first pass:

- Resource 476: FF 2F at 0x431E.
- Resource 477: FF 2F at 0x4DF1.

Those bytes are the F0-/ marker form in the parser. Whether execution eventually proceeds beyond c/0x1E to that marker depends on the subrecord state/exit path; this report does not claim that transition occurs.

## 4. Reproducer

New tool: tools/japanese/trace_seq_fixed_resources.py.

Run after EPICA unpack:

~~~powershell
py -3 tools/japanese/trace_seq_fixed_resources.py --work EPICA_work_61_v102 --manifest EPICA_work_61_v102/manifest.json --report SEQ_FIXED_476_477.txt --csv SEQ_FIXED_476_477.csv
~~~

The tool validates the two manifest-decoded SHA-256/size pairs, pQES initializer branch, pBAV absence, first command cursor, parser route offsets, ignored high controls, and the physical F0-/ markers after the first c/0x1E.

## 5. Evidence boundary and next action

Confirmed: fixed resource destinations; branch condition from subrecord+0x1C8; pQES pointer calculation; use of current signed VAB handle global 0x8006659C; mode-1 VAB source pair 13/14 in the setup path; sequence handle storage at object+0x13C8; first-pass command cursor/secondary-selector trace in both resources.

Still open: semantic names for the +0x1C8 source state and the numeric 0x28/0x26 parameters passed to 0x80013DB4; conditions that eventually allow the F0-/ marker to be reached rather than rewinding at c/0x1E; possible overlay aliases beyond the audited base-EXE references.

Next: trace 0x80013DB4 and its callees for the sequence handles returned from 0x80013CC8. Keep the 0x28/0x26 values numeric until the callee dataflow supplies an actual meaning.
