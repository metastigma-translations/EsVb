# Sequential SEQ command-cursor trace — resource 0x1A6

Date: 2026-12-10  
Scope: the first actual command dispatch in the selector-0 pQES resource.  
Evidence labels: Confirmed means instruction/dataflow traced in the original executable and checked against decoded resource bytes; Open means not yet emulated beyond the stated boundary.

## 1. Correction: the first command cursor is 0x20, not 0x19

The earlier scan incorrectly treated resource offset 0x18 as the initial 7-bit helper value. The initializer at 0x80046BD4 proves a longer setup path for this pQES variant:

- pQES begins at resource offset 0x0C.
- The first byte is p (0x70); the initializer checks byte +0x11. For this 14-resource family that byte is zero, so the 0x80046BD4 branch at 0x80046CE8–0x80046D20 advances the input pointer to +0x14.
- It reads a BE16 field at +0x14..+0x15 and a BE24 field at +0x16..+0x18.
- It then consumes six descriptor bytes at +0x19..+0x1E.
- Only after that setup does it call 0x80044144 at +0x1F, consuming the initial 7-bit value.

For resource 0x1A6, the exact bytes are:

| Offset | Bytes | Initializer use |
|---:|---|---|
| 0x0C..0x0F | 70 51 45 53 | pQES signature |
| 0x10..0x13 | 00 00 00 00 | pQES prefix/branch bytes |
| 0x14..0x15 | 01 E0 | BE16 = 0x01E0 |
| 0x16..0x18 | 06 8A 1B | BE24 = 0x068A1B |
| 0x19..0x1E | 01 05 00 00 1C 75 | six descriptor bytes |
| 0x1F | 01 | initial 7-bit helper input; returns 10 |
| 0x20 | C9 | first command control byte |

All 14 decoded containers 0x1A6..0x1C0 have zero at +0x11 and a one-byte initial helper at +0x1F (00 or 01). Therefore all 14 first command cursors are exactly 0x20.

The scanner now uses INITIAL_DELTA = 0x1F, verifies the +0x11 == 0 initializer branch, and scans from 0x20. The prior +0x18 scanner start and its 0x19/0x1A cursor claims are superseded.

## 2. First command sequence in resource 0x1A6

The original expanded resource is EPICA_work_61_v102/resources/0422.bin, decoded size 12,468 bytes. Its first command bytes and cursor transitions are:

| Input offset | Bytes consumed | Executed path | Resulting cursor |
|---:|---|---|---:|
| 0x20 | C9 00 00 | control C9 selects C0 handler family, low nibble 9; operand 00; helper byte 00 | 0x23 |
| 0x23 | C0 02 00 | control C0; operand 02; helper byte 00 | 0x26 |
| 0x26 | C1 03 00 | control C1; operand 03; helper byte 00 | 0x29 |
| 0x29 | C2 01 00 | control C2; operand 01; helper byte 00 | 0x2C |
| 0x2C | C3 04 39 | control C3; operand 04; helper byte 39 (= 57, helper return 570) | 0x2F |

### Instruction-level proof for the C-family commands

- 0x80043D94 reads the control byte, increments record+0, and stores its low nibble at record+0x17 (0x80043DFC–0x80043E04, 0x80043E64).
- For a high-nibble 0xC0 control, the handler path at 0x80043F38–0x80043F60 reads the next input byte as its operand and calls the table entry at 0x8006A92C, which is handler 0x80046B64.
- 0x80046B64 uses record+0x17 as an index, writes the operand byte to record+0x37+index (0x80046BA8–0x80046BB8), calls 0x80044144, and stores that helper's result at record+0x90 (0x80046BB4–0x80046BBC).
- 0x80044144 consumes a 7-bit continuation value and returns its decoded value multiplied by 10. Thus helper bytes 00 return zero; byte 39 decodes to 57 and returns 570.

The five commands therefore make these confirmed writes:

| Control | Operand | Destination | Helper input | Return |
|---:|---:|---|---:|---:|
| C9 | 00 | record+0x40 | 00 | 0 |
| C0 | 02 | record+0x37 | 00 | 0 |
| C1 | 03 | record+0x38 | 00 | 0 |
| C2 | 01 | record+0x39 | 00 | 0 |
| C3 | 04 | record+0x3A | 39 | 570 |

## 3. Why the B9 at 0x2F is an executed command, not payload data

After the C3 command, the helper has consumed byte 0x39 at resource offset 0x2E. The stored input cursor is now 0x2F; it has not consumed the next byte.

The caller around 0x80043B04 adds each nonzero helper result to its local elapsed accumulator. When the accumulator reaches the subrecord threshold record+0x54, it stores the remainder back at record+0x90 and returns without changing record+0 (the stream cursor). The scheduler wrapper 0x80043A54 handles the remaining elapsed amount on later updates; those wait branches update the timing remainder and return without reading or advancing the stream cursor. The next eligible parser pass therefore resumes at 0x2F.

At resource offset 0x2F, the bytes are B9 63 14 01:

1. 0x80043D94 reads B9, stores high-nibble mode B0 at record+0x16, low nibble 9 at record+0x17, and advances the cursor to 0x30.
2. Its B-family path (0x80043F14–0x80043F34) reads selector 63 at 0x30 and advances to 0x31, then dispatches to 0x80046684.
3. 0x80046684 reads argument 14 at 0x31, advances to 0x32, and routes selector 63 to slot 12 / handler 0x800456D4.
4. 0x800456D4 takes its confirmed argument-0x14 branch: it writes 14 to record+0x1B, sets record+0x1C = 1, calls 0x80044144 at the current cursor 0x32, stores the return at record+0x90, and saves the cursor in record+8 (0x80045744–0x80045760).
5. The helper consumes 01 at 0x32, returns 10, and leaves the stream cursor at 0x33.

This confirms the first B9 63 14 candidate at 0x2F is reached by the real sequential parser and dispatches to 0x800456D4. It is not merely a raw byte-pattern match.

## 4. Timing calculation for the default 60-Hz initializer

The startup path 0x80044904 initializes global 0x8006A9C4 to 60 at 0x800449C0; other mode-setting paths can override it, so this is specifically the default-rate calculation.

For resource 0x1A6:
- record+0x50 = 480 from BE16 0x01E0.
- record+0x8C = 140 from 60,000,000 / 0x068A1B (quotient; remainder 60).
- 0x80046BD4 calculates record+0x54 = 187 at the default rate 60.
- The initial helper at 0x1F sets the starting elapsed amount to 10.
- The C3 helper at 0x2E returns 570; the parser accumulator therefore reaches 580 and leaves a timing remainder of 580 - 187 = 393.
- With the initial negative record+0x52 state, 0x80043A54 reduces the stored remainder on later calls without moving record+0. The values progress 393 → 206 → 19; on the next eligible call the parser resumes at the unchanged cursor 0x2F.

The cursor/dispatch proof does not depend on assuming that every later resource uses the default 60-Hz mode; the 187-tick value is documented only for the default initialized rate.

## 5. Updated census

With the corrected setup cursor at 0x20, the 14-resource byte-pattern scan covers 200,204 bytes. It finds 35 raw 0xB? candidates: 35 secondary 0x63 ('c') and zero 0x62 ('b') / 0x06. The previous total of 200,300 bytes came from the invalid +0x18 start and is superseded. The candidate count is unchanged.

This is a raw census for the complete 14-resource family; only the first selector-c route in resource 0x1A6 has now been proven by a sequential instruction/dataflow trace. Other 34 candidates remain unclassified as executed vs embedded/payload bytes until sequentially emulated.

## 6. Next action

Continue from the confirmed post-handler cursor 0x33 in resource 0x1A6. Emulate each next control/operand/helper transition, including timing remainder handling, until the closing raw candidate at 0x1C89 is reached. Record every byte consumed and each direct handler call. Do not infer reachability from raw matches alone.


## 7. Confirmed cached-B0 selector-0x06 dispatch at resource 0x1A6

This is a second actual handler path immediately following the proven selector-c command. It also explains why the raw scan for adjacent 0xB? 0x06 patterns reported zero even though selector 0x06 is executed here.

### Input bytes and cursor

After the B9 63 14 command at 0x2F:
- 0x2F = B9 sets cached command mode record+0x16 = 0xB0.
- 0x30 = 63 is the secondary selector c.
- 0x31 = 14 is passed as selector-c argument.
- 0x32 = 01 is consumed by helper 0x80044144; cursor advances to 0x33.

The next stream bytes are:
- 0x33 = 06;
- 0x34 = 7F;
- 0x35 = 01.

### Cached-mode dispatch

The byte at 0x33 is 0x06, whose high bit is clear. Therefore 0x80043D94 branches to its cached-mode dispatcher at 0x80043FB8 rather than treating 0x06 as a new high-nibble control byte.

At 0x80043FB8, the parser reads record+0x16. It is still 0xB0, set by B9 at 0x2F. The B0 cached-mode branch at 0x8004405C–0x80044078:
- loads the secondary dispatcher pointer from table slot 4 at 0x8006A938;
- jumps to the common jalr at 0x80044110;
- passes the current byte 0x06 as a2 in the delay slot at 0x80044078.

Thus selector 0x06 reaches 0x80046684 through the cached-B0 path. There is no immediately preceding 0xB? byte at 0x32; that byte was already consumed as the selector-c helper.

### Secondary handler and state transition

At 0x80046684:
- 0x800466D4 reads the next input byte 0x7F at resource offset 0x34 into the local argument register;
- 0x800466D8–0x800466DC advances and stores the stream cursor to 0x35;
- incoming selector a2=0x06 selects pointer-table slot 6 at 0x8006A940;
- common dispatch at 0x8004685C calls the handler, and delay slot 0x80046860 moves 0x7F into a2.

The selected handler is 0x80044DB4. Its exact branch:
- 0x80044E44–0x80044E4C: tests record+0x1C == 1;
- 0x80044E54–0x80044E5C: tests record+0x15 == 0;
- both conditions are satisfied because the immediately preceding executed c/0x14 branch set +0x1C=1, while +0x15 was initialized to zero and has not been changed in between;
- 0x80044E68: writes incoming argument 0x7F to record+0x1D;
- 0x80044E6C: clears record+0x1C;
- 0x80044E70: tail-jumps to 0x800451C8;
- delay slot 0x80044E74: writes the previously read +0x1C value (1) to record+0x15.

At 0x800451C8, helper 0x80044144 consumes byte 0x01 at resource offset 0x35, returns 10, and the handler stores that return to record+0x90 at 0x800451D0. The cursor is now 0x36.

### Result and scanner limitation

This confirms the following actual sequence in resource 0x1A6:

1. B9 63 14 01 at 0x2F..0x32 executes selector-c/argument-0x14 handler 0x800456D4.
2. The next byte 06 at 0x33, under cached mode record+0x16 == 0xB0, executes the secondary selector-0x06 handler 0x80044DB4.
3. Its argument 7F is read at 0x34, causing the confirmed field transition:
   - before: record+0x1C=1, record+0x15=0;
   - after: record+0x1D=0x7F, record+0x1C=0, record+0x15=1.
4. The helper byte 01 at 0x35 returns 10; the next cursor is 0x36.

The prior byte-pattern census searched for secondary selector 0x06 only when it immediately followed a raw high-nibble 0xB? introducer. It therefore did not count this valid cached-mode form. Its zero 0xB? 0x06 result remains accurate for that exact byte pattern, but it is not evidence that selector-0x06 is absent from executed command paths. Future scans must distinguish fresh B-family introducers from secondary selectors dispatched by the cached mode in record+0x16.

### Next action

Continue the sequential trace from resource offset 0x36, where the next control byte is 0x99 and cached mode remains 0xB0. Trace the 0x90 high-nibble mode switch, its operands/helpers, and every subsequent cursor update until the closing B9 63 1E candidate at 0x1C89 is reached or disproved.
