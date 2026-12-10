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


## 9. Mode-0x90 cursor walk reaches the closing B9 63 1E command

After the cached-B0 selector-0x06 command returns at cursor 0x36, the stream enters mode 0x90.

### Cursor grammar recovered from the parser

- A fresh high-bit 0x9? control is handled by the 0x80043EB0 path. It writes cached mode 0x90 to record+0x16, reads two argument bytes from the current cursor at 0x80043ED0 and 0x80043EDC, then calls the 7-bit helper 0x80044144 at 0x80043EE4. The next cursor is therefore control + two arguments + one helper value.
- In cached mode 0x90, the 0x80043FB8 switch takes branch 0x80044004. It consumes one helper value after the current command byte, calls slot-0 handler pointer 0x8006A928 through 0x8004404C, and supplies the current command byte and helper's raw first byte as its arguments. The next cursor is current byte + helper varint.
- The 7-bit helper consumes additional bytes while the high bit is set and returns decoded_value*10. Each continuation byte is included in the cursor walk.

### Reproducible walk from 0x36 to 0x1C89

Input: expanded resource 0x1A6, 12,468 bytes, SHA-256 3b6080079a8589bd92e540463d8f9b3a6d954334d59c7aec4792ba75551477d.

The bounded parser-cursor walk starts at offset 0x36 with cached mode 0xB0. The first byte 0x99 is a fresh high-bit 0x90 control, so it switches mode to 0x90. From there, every high-bit control before the target is 0x9? and every intervening low-bit byte is consumed using cached mode 0x90. The walk rejects any other high-bit mode, a cached command outside mode 0x90, a truncated helper, or a command that overruns the target.

| Parsed form | Count |
|---|---:|
| Fresh high-bit 0x90 controls (control + two operands + helper) | 793 |
| Cached-mode 0x90 commands (current byte + helper) | 1,923 |
| Total parser commands | **2,716** |
| Multi-byte helper varints | 233 |

Cursor examples:
- First command at 0x36: 99 23 73 00, next cursor 0x3A.
- Next cached commands: 2E 6F (next 0x3C), 00 36 (next 0x3E), 6B 00 (next 0x40).
- Last command before target at 0x1C85: 92 31 00 01, next cursor **exactly 0x1C89**.

At offset 0x1C89 the next bytes are B9 63 1E 00. The sequential parser therefore reaches the final raw selector-c/argument-0x1E candidate. This is a cursor proof using the recovered high-bit-90 and cached-90 consumption paths, not a byte-pattern-only match. The slot-0 leaf routine side effects for all 2,716 calls are not fully emulated; the claim here is specifically that the parser reads/dispatches the commands with these exact operand/helper boundaries.

### Closing selector-c/argument-0x1E handler

At 0x1C89 the high-bit B9 control switches cached mode back to 0xB0; selector 0x63 is read at 0x1C8A, then argument 0x1E at 0x1C8B routes to 0x800456D4. The helper byte at 0x1C8C is 0x00.

The handler's argument-0x1E branch at 0x80045764 reads record+0x1D:
- if the value is 0..0x7E, it decrements the byte, calls 0x80044144, and either continues at the current cursor or clears record+0x15 when the counter reaches zero;
- if the value is at least 0x7F, it takes the special branch at 0x800457B8: calls 0x80044144, sets record+0x90 to zero, and restores record+0 from the saved cursor record+8 at 0x800457C0–0x800457CC.

The previously traced selector-0x06 argument 0x7F wrote record+0x1D=0x7F and saved cursor 0x33 in record+8. The 2,716 intervening mode-0x90 parser commands reach the closing selector-c/0x1E handler; a full transitive side-effect audit of all lower-level slot-0 callees against record+0x1D is still open, so the exact current counter value at the final handler entry must be treated as an open dependency. **If the value remains 0x7F**, the >=0x7F branch consumes helper byte 0x00, writes record+0x90=0, and rewinds the parser cursor from 0x1C8D to saved cursor 0x33.

### Reproducibility

New tool: tools/japanese/trace_seq_mode90.py.

Run against the expanded resource 0x1A6:

~~~powershell
py -3 tools/japanese/trace_seq_mode90.py --input EPICA_work_61_v102/resources/0422.bin --csv SEQ_1A6_MODE90_TRACE.csv --report SEQ_1A6_MODE90_TRACE.txt
~~~

The tool validates the exact cursor boundary 0x1C89 and target bytes B9 63 1E 00. It reproduces 2,716 commands, 793 fresh-90 controls, 1,923 cached-90 commands and 233 multi-byte helpers.

### Updated open/closed ledger and next action

- **Closed:** sequential parser cursor from 0x36 reaches 0x1C89 exactly; the closing B9 63 1E candidate is reached and dispatched as secondary selector-c/argument-0x1E.
- **Open:** full transitive side effects of the slot-0 callees on record+0x1D; whether the 0x1E handler takes the repeat/rewind branch on this pass; behavior of the next pass from 0x33 when +0x1C=0 and +0x15=1; eventual repeat count/termination.
- **Next:** audit the lower-level slot-0 call graph for writes to record+0x1D/+0x1C/+0x15; then emulate the first replay from cursor 0x33, especially the selector-0x06 alternate branch at 0x80044E78 onward. Do not claim a confirmed rewind until the current +0x1D value is proved.


## 10. Slot-0 call-graph audit: the 2,716 mode-0x90 commands do not change the SEQ loop fields

The earlier closing-handler note left the final record+0x1D value conditional because the 2,716 slot-0 calls between the first selector-0x06 command and the closing c/0x1E command had not yet been audited. That dependency is now closed for the traced slot-0 call graph.

### Entry handler 0x80046A84

- It computes the current subrecord pointer from table base 0x8006A9C8, slot index and 0xB0 record stride (0x80046ABC–0x80046AC8).
- It reads the current record's index at +0x17, indexed parameter at +0x27+index, selector/state byte at +0x26, and indexed data at +0x37+index.
- It chooses one of two audio leaf paths:
  - normal path: calls 0x8004A9E4 at 0x80046B18;
  - alternate/zero-or-mask path: calls 0x8004AF58 at 0x80046B40.
- The current subrecord pointer is not passed in a0–a3; leaf arguments are scalar slot/index/value fields and stack arguments.

### Normal leaf 0x8004A9E4

- The function independently obtains the subrecord pointer from 0x8006A9C8 at 0x8004AA68–0x8004AA80, leaving it in callee-saved register $s21.
- The only loads through $s21 are:
  - lbu 0x17($s21) at 0x8004AAB0;
  - lbu 0x17($s21) at 0x8004ADC4;
  - lh 0x60($s21) at 0x8004AAC0 after deriving the indexed address.
- There are no sb/sh/sw stores through $s21. The subrecord flag/counter bytes +0x15, +0x1C, +0x1D, +0x1E, +0x1F are not written.
- The numerous stores through $s16 are to the audio scratch descriptor initialized in this function to fixed global address 0x8006BA5D, not the current subrecord.
- Direct call edges are 0x8004D234, 0x8004CBA4, 0x800497A4, 0x80049A34, 0x8004B4B4, 0x8004B1F4 and 0x8004BB44; it can also enter 0x8004AF58.
- These calls receive scalar values, pointers to local stack buffers, or audio scratch/global-state handles. The current subrecord pointer $s21 is not passed as an argument.

### The only nested subrecord-table read: 0x8004BB44

- 0x8004BB44 reconstructs a subrecord pointer from table base 0x8006A9C8 at 0x8004BC0C.
- Through that pointer it reads +0x58 and +0x5A for audio scaling/calculation.
- It performs no store through the reconstructed subrecord pointer and has no nested call that receives it.
- Its stores target separate global audio state/lookup locations (including the 0x8006B2xx region), not the SEQ subrecord fields.

### Alternate leaf 0x8004AF58

- This path is selected when the original slot-0 callback argument is zero or its per-index flag test selects the alternate branch.
- It does not reference subrecord table base 0x8006A9C8 and does not receive the current subrecord pointer.
- It updates global/audio work state and calls 0x8004BA34, 0x8004BA74, and in one branch 0x8004A9E4 again. The recursive normal path has the same read-only $s21 behavior.
- Thus both possible slot-0 leaf branches are covered; neither writes the current subrecord's +0x15/+0x1C/+0x1D/+0x1E/+0x1F fields.

### Consequence for the closing c/0x1E command

The sequence state before the 2,716 mode-0x90 commands was:
- record+0x1D = 0x7F;
- record+0x1C = 0;
- record+0x15 = 1;
- record+0x1E = 0;
- record+0x1F = 0.

The slot-0 call-graph audit establishes that none of those 2,716 callbacks changes these fields. Therefore, when the parser reaches B9 63 1E 00 at 0x1C89, the c/0x1E handler definitely sees record+0x1D = 0x7F and takes its >=0x7F branch at 0x800457B8–0x800457CC:
- consumes helper byte 00 at 0x1C8C;
- stores record+0x90 = 0 at 0x800457C4;
- restores record+0 from saved record+8 = 0x33 at 0x800457CC.

The cursor rewind to 0x33 is now confirmed, not conditional.

## 11. First replay at 0x33: selector-0x06 alternate path falls through without changing the loop fields

After the confirmed rewind, the parser starts again at 0x33 with cached mode B0 and state:
(+0x15,+0x1C,+0x1D,+0x1E,+0x1F) = (1,0,0x7F,0,0).

At 0x33, byte 06 dispatches under cached B0 mode to 0x80044DB4; argument 7F is read at 0x34.

- The initial transition branch is bypassed because +0x1C != 1 (and +0x15 is 1).
- At 0x80044E78, it tests record+0x1E == 2. The actual value is 0, so it branches to 0x80044FE4.
- At 0x80044FE4, it tests record+0x1F == 2. The actual value is 0, so it branches to 0x800451BC.
- The common tail 0x800451BC–0x800451D0 calls 0x80044144 at 0x800451C8, consumes byte 01 at 0x35, returns 10, and stores it in record+0x90 at 0x800451D0.
- This alternate path does not write +0x15, +0x1C, +0x1D, +0x1E or +0x1F; the next input cursor is 0x36.

The following mode-0x90 segment therefore begins with the same five loop fields. The 2,716 slot-0 callbacks again leave them unchanged; the closing c/0x1E command again takes the >=0x7F branch and rewinds to 0x33.

### Bounded conclusion

For the traced selector-0 resource 0x1A6, the internal sequence state forms a repeatable cycle:

0x33 (cached-B0 selector 06) -> 0x36 (mode-90 stream) -> 0x1C89 (c/1E) -> 0x33.

The cycle does not contain an internal counter decrement or a state transition that terminates it. The 0x06 alternate branch has two explicit exit/alternate gates: record+0x1E == 2 and record+0x1F == 2. Their producers and any external event that changes them remain open; do not conclude that the complete game process loops forever without checking those external state paths, reset/stop handlers and lifecycle code.

### Next action

Trace the producers of record+0x1E and record+0x1F, beginning with handlers 0x8004584C and 0x800458BC, then map their secondary-selector table entries and identify whether any other runtime path can set either field to 2 for this subrecord.

## 12. Confirmed producers for the selector-0x06 exit counters +0x1E and +0x1F

The two equality gates in 0x80044DB4 now have concrete producer routes.

### Secondary selector 0x64 (d) -> handler 0x80045814 (slot 13)

The dispatcher 0x80046684 compares the incoming secondary selector:
- 0x64 passes the <0x65 branch at 0x80046768 and reaches 0x80046834;
- 0x80046834-0x80046840 loads handler pointer at 0x8006A95C (slot 13);
- common call at 0x8004685C invokes it; delay slot 0x80046860 supplies the following stream byte as a2.

Handler 0x80045814:
- computes the current subrecord pointer from 0x8006A9C8 and the 0xB0 record stride (0x80045844-0x80045854);
- reads record+0x1E at 0x80045858;
- stores incoming a2 at record+0x18 (0x8004585C);
- increments the counter and, in the delay slot of the helper call at 0x80045864, stores the incremented value at record+0x1E (0x80045860-0x80045868);
- consumes a 7-bit helper value through 0x80044144 and saves the returned amount at record+0x90 (0x8004586C).

### Secondary selector 0x65 (e) -> handler 0x80045884 (slot 14)

The dispatcher:
- compares selector 0x65 at 0x80046760-0x80046764;
- 0x80046848-0x80046854 loads pointer at 0x8006A960 (slot 14);
- common call at 0x8004685C invokes it and delay slot 0x80046860 supplies following byte as a2.

Handler 0x80045884:
- computes the same current-subrecord pointer (0x800458B4-0x800458C4);
- reads record+0x1E at 0x800458C8;
- stores incoming a2 at record+0x19 (0x800458CC);
- increments and stores record+0x1E in the helper-call delay slot (0x800458D0-0x800458D8);
- consumes the helper value and stores its result at record+0x90 (0x800458DC).

Therefore each executed d or e command increments the shared record+0x1E counter by one. Two such commands can make the +0x1E == 2 test at 0x80044E80 true, subject to any intervening reset/handler path.

### Secondary selector 0x63 (c) other-argument path -> record+0x1F

The c handler 0x800456D4 has dedicated branches for arguments 0x14 and 0x1E. All other arguments reach 0x800457D0-0x800457F4:
- reads record+0x1F (0x800457D8);
- stores incoming argument to record+0x1B (0x800457E0);
- increments and stores record+0x1F (0x800457E4-0x800457E8);
- calls helper 0x80044144, storing its result at record+0x90 (0x800457EC-0x800457F4).

Thus two executed c commands with arguments other than 0x14 and 0x1E can make the record+0x1F == 2 test at 0x80044FEC true, subject to the downstream +0x1B check and resets.

### Related reset paths

- The subrecord initializer 0x80046BD4 clears record+0x1E and record+0x1F at 0x80046C68 and 0x80046C6C.
- The reset/update path 0x80047914 clears them at 0x80047A1C and 0x80047A28.
- The alternate +0x1E == 2 branch of 0x80044DB4 clears record+0x1E in delay slot 0x80044FE0, after its guarded alternate work.
- The alternate +0x1F == 2 branch can clear record+0x1F in delay slot 0x800451B8.

### Relevance to resource 0x1A6

The already-proven repeat segment in resource 0x1A6 contains:
- one c/0x14 command at 0x2F (sets +0x1C, does not increment +0x1F);
- one cached-B0 selector-0x06 command at 0x33 (does not increment +0x1E);
- the mode-0x90 slot-0 commands through 0x1C88 (call-graph audit established they do not write these subrecord counters);
- one c/0x1E command at 0x1C89 (does not increment +0x1F).

Thus this observed cycle does not itself call d, e or c/other-argument producers. The two terminal-count gates exist and have confirmed producers, but this stream segment does not activate them. Their presence in other SEQ streams and/or external paths remains to be established.

### Next action

Search all 14 decoded pQES command areas using the recovered parser cursor grammar for actual d/e secondary-selector calls and c calls whose argument is neither 0x14 nor 0x1E. Include cached-B0 secondary selectors, not just adjacent 0xB? pairs. First record raw candidates and offsets; then sequentially emulate any candidate streams before calling them executed commands.

## 12. Confirmed producer routes for the selector-0x06 exit counters

The alternate branches in handler 0x80044DB4 test current-subrecord counters +0x1E and +0x1F. Both now have identified producers.

### Secondary selector 0x64 ('d') -> handler 0x80045814, table slot 13

- Dispatcher 0x80046684 routes selector 0x64 through pointer slot 0x8006A95C at 0x80046834-0x80046840.
- Common indirect call is 0x8004685C; delay slot 0x80046860 supplies the following stream byte as a2.
- Handler 0x80045814 computes the current record pointer from 0x8006A9C8 and the 0xB0 stride, reads +0x1E at 0x80045858, stores a2 at +0x18 at 0x8004585C, increments +0x1E, and stores the incremented byte in the helper-call delay slot at 0x80045860-0x80045868.
- It then consumes a 7-bit helper through 0x80044144 and stores its result at +0x90.

### Secondary selector 0x65 ('e') -> handler 0x80045884, table slot 14

- Dispatcher routes selector 0x65 through pointer slot 0x8006A960 at 0x80046848-0x80046854.
- Handler 0x80045884 reads +0x1E at 0x800458C8, stores incoming a2 at +0x19 at 0x800458CC, increments +0x1E in the helper-call delay slot at 0x800458D0-0x800458D8, then stores helper result at +0x90.
- Thus each executed d/e command increments shared +0x1E. Two such commands can satisfy the +0x1E==2 gate at 0x80044E80, subject to intervening resets and the later branch guards.

### Secondary selector 0x63 ('c') with other arguments -> +0x1F

- The c handler 0x800456D4 reserves arguments 0x14 and 0x1E for dedicated branches.
- Other arguments reach 0x800457D0-0x800457F4: read +0x1F at 0x800457D8; store argument to +0x1B at 0x800457E0; increment and store +0x1F at 0x800457E4-0x800457E8; consume helper and store result at +0x90.
- Thus two c commands with arguments other than 0x14/0x1E can satisfy +0x1F==2 at 0x80044FEC, subject to the downstream +0x1B test and resets.

### Reset paths

- Initializer 0x80046BD4 clears +0x1E/+0x1F at 0x80046C68/0x80046C6C.
- Reset/update path 0x80047914 clears them at 0x80047A1C/0x80047A28.
- Alternate +0x1E path clears +0x1E in delay slot 0x80044FE0; alternate +0x1F path can clear +0x1F at 0x800451B8.

### Scope against the already-traced 0x1A6 repeat segment

The 0x1A6 cycle contains c/0x14 at 0x2F, cached-B0 selector06 at 0x33, the mode-0x90 slot-0 segment, and c/0x1E at 0x1C89. It contains no identified d/e or c/other-argument producer. The 0x1A6 internal cycle therefore does not itself increment either exit counter. Whether other pQES streams contain those producer commands remains open.

### Next action

Scan the 14 decoded pQES resources for selector 0x64/0x65 and selector 0x63 with other arguments, accounting for cached-B0 dispatch as well as fresh B-family introducers. Separate raw candidates from sequentially proven commands.

## 12. Confirmed producer routes for the selector-0x06 exit counters

The alternate branches in 0x80044DB4 have identified producers.

### Secondary selector 0x64 ('d') -> handler 0x80045814, table slot 13
- Dispatcher 0x80046684 routes selector 0x64 through pointer slot 0x8006A95C at 0x80046834-0x80046840.
- Common indirect call is 0x8004685C; delay slot 0x80046860 supplies the following stream byte as a2.
- Handler 0x80045814 computes the current record pointer from 0x8006A9C8 and the 0xB0 stride, reads +0x1E at 0x80045858, stores a2 at +0x18 at 0x8004585C, increments +0x1E and stores it in the helper-call delay slot at 0x80045860-0x80045868, then stores helper result at +0x90.

### Secondary selector 0x65 ('e') -> handler 0x80045884, table slot 14
- Dispatcher routes selector 0x65 through pointer slot 0x8006A960 at 0x80046848-0x80046854.
- Handler 0x80045884 reads +0x1E at 0x800458C8, stores incoming a2 at +0x19 at 0x800458CC, increments +0x1E in the helper-call delay slot at 0x800458D0-0x800458D8, then stores helper result at +0x90.

Each executed d/e command increments shared +0x1E. Two such commands can make the +0x1E==2 gate at 0x80044E80 true, subject to intervening reset/handler paths.

### Secondary selector 0x63 ('c') with other arguments -> +0x1F
The c handler 0x800456D4 reserves arguments 0x14 and 0x1E for dedicated branches. Other arguments reach 0x800457D0-0x800457F4: read +0x1F at 0x800457D8; store argument at +0x1B at 0x800457E0; increment and store +0x1F at 0x800457E4-0x800457E8; call helper 0x80044144 and store result at +0x90. Two such commands can make the +0x1F==2 gate at 0x80044FEC true, subject to the downstream +0x1B check and resets.

### Reset paths
- Initializer 0x80046BD4 clears +0x1E/+0x1F at 0x80046C68/0x80046C6C.
- Reset/update path 0x80047914 clears them at 0x80047A1C/0x80047A28.
- Alternate +0x1E path clears +0x1E at 0x80044FE0; alternate +0x1F path can clear +0x1F at 0x800451B8.

### Scope against the already-traced 0x1A6 repeat segment
The 0x1A6 cycle contains c/0x14 at 0x2F, cached-B0 selector06 at 0x33, the mode-0x90 slot-0 segment, and c/0x1E at 0x1C89. It contains no identified d/e or c/other-argument producer. The 0x1A6 internal cycle therefore does not itself increment either exit counter. Whether other pQES streams contain these commands remains open.

### Next action
Scan the 14 decoded pQES resources for selector 0x64/0x65 and selector 0x63 with other arguments, accounting for cached-B0 dispatch as well as fresh B-family introducers. Separate raw candidates from sequentially proven commands.


## 13. Sequential counter-producer census across the 14 loaded selector resources

A parser-cursor walker now covers all 14 unique pQES containers selected by table values 0x00..0x10. It follows fresh and cached modes through 0x80043D94 / 0x80043FB8, the secondary dispatcher 0x80046684, and helper 0x80044144. It validates pQES/pBAV and the expanded-size field, starts at initializer-derived cursor 0x20, and stops at the first actual c/0x1E terminal or F0 '/' marker.

| Resource | Parser items | c/14 | c/1E | cached-B0 selector06 | d | e | c/other | Terminal |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 0x1A6 | 2,724 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x1C89 |
| 0x1A8 | 3,399 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x26F2 |
| 0x1AA | 3,381 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x289E |
| 0x1AC | 4,730 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x3817 |
| 0x1AE | 5,390 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x371A |
| 0x1B0 | 5,334 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x3CBF |
| 0x1B2 | 9,026 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x6483 |
| 0x1B4 | 6,605 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x4C0B |
| 0x1B6 | 7,260 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x5414 |
| 0x1B8 | 4,317 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x2F37 |
| 0x1BA | 5,516 | 8 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x42B4 |
| 0x1BC | 5,652 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x3A2F |
| 0x1BE | 4,206 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x2DBB |
| 0x1C0 | 2,199 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x18C0 |
| **Total** | **69,739** | **21** | **9** | **14** | **0** | **0** | **0** | |

No parser-reached selector d/0x64, selector e/0x65, or c command with another argument exists in these 14 first-pass paths. The +0x1E==2 and +0x1F==2 alternate gates in 0x80044DB4 therefore receive no increment from these loaded subrecord command streams. This is bounded to selector resources 0x00..0x10; it is not a global proof against external state writes or other selector families.

### Correction: 35 raw B?63 pairs, only 30 parser-dispatched c calls

Five raw matches at 0x1B2@0x647F, 0x1B4@0x4C03, 0x1B8@0x2F33, 0x1BA@0x42AC and 0x1BC@0x3A2B are consumed inside cached-mode-0x90 helper varints. At each location B9 63 is a continuation value, while 1E 00 is the next cached-90 command and its helper. These are not secondary selector-c calls. Executed secondary c calls total 30 (21 c/14 + 9 c/1E), not the former raw-match count 35.

Nine resources terminate via c/1E; five terminate via F0 '/'. All 14 execute c/14 and cached-B0 selector06 argument7F before their terminal. Resource 0x1BA contains eight executed c/14 calls.

Reproducer: tools/japanese/scan_seq_counter_producers.py. Detailed per-resource results: docs/SEQ_COUNTER_PRODUCER_SCAN.md.

### Next action

Inspect selector-table entries 0x11..0x1F from the actual executable table, identify their first triplet resource IDs and loader paths, then test each resource for codec, pQES and pBAV before including it in any SEQ corpus.


## 14. Selector-table tail validation — resources 0x1C2..0x1DD

The actual 32-halfword selector table at 0x8005AB28 and the complete direct boot-EXE call-site audit are recorded in docs/SEQ_SELECTOR_TABLE_TAIL_2026-12-10.md. The only three direct JAL callers are 0x800185B8 (row+8 dynamic), 0x8002A450 (literal3), and 0x8002ABBC (literal0). The 55-row dynamic source table uses selectors 0x08..0x10 only.

Thirteen additional table bases 0x1C2..0x1DA are genuine LZSS pQES/pBAV containers despite raw manifest labels. Their command-cursor walker reaches 40,440 parser items: c/14=11, c/1E=5, cached-B0 selector06=11, and no d/e/c-other producers. Ten raw B?63 pairs are false cached-mode-0x90 helper/command matches; only 16 are parser-dispatched c calls.

The next table bases 0x1DC and 0x1DD are different: they are decoded LZSS resources with pQES at +0x0C but no pBAV signature. Their declared VAB offsets point to 0D 0A 0D 0A. Fixed loads at 0x80018630/0x80018644 place them at $23+0x8C3B4 and $23+0x913B4. The destination consumers remain Open.


## 15. Fixed-loaded pQES-only streams 476/477 use the current VAB handle

Resources 476 and 477 are loaded by 0x80017D3C into object+0x8C3B4 and object+0x913B4. Their actual consumer is 0x80017098, not 0x800134F8.

The consumer uses the current primary subrecord's +0x1C8 byte to choose one of those two buffers. It reads dword[buffer+0], multiplies by four and calls 0x80013CC8 with sequence pointer buffer+4*dword[+0], signed global halfword 0x8006659C, and literal 1. Both files have dword[+0]=3, so their pQES pointer is +0x0C. The returned sequence handle is saved at object+0x13C8. The next 0x80013DB4 calls pass 0x28 or 0x26 according to the same +0x1C8 branch; these numeric parameters are not named.

The VAB handle is populated separately: the 0x80017530 setup path calls 0x80020C50 with mode 1, which selects raw VAB resources 13/14, opens them through 0x80013C58 and writes the handle to 0x8006659C. The other direct 0x80020C50 caller uses mode 0 and resources 420/421; 0x8006659C is therefore a mutable current handle, not a fixed resource ID.

Both 476 and 477 have pQES at +0x0C and no pBAV signature. Their initial helper at +0x1F is 01, command cursor +0x20. A sequential first-pass parse reaches:
- 476: c/14 at 0x1933; cached-B0 selector06 / argument7F at 0x1937; c/1E at 0x431A. 5,285 parser items.
- 477: c/14 at 0x1BD6; cached-B0 selector06 / argument7F at 0x1BDA; c/1E at 0x4DED. 5,991 parser items.

The parser's unsupported 0x80 high-nibble controls consume one byte and leave cached mode unchanged: five such bytes occur in each stream. After c/1E, physical F0-/ markers appear at 0x431E and 0x4DF1 respectively, but their execution is not claimed because c/1E may rewind depending on +0x1D.

Full evidence and reproducer: docs/SEQ_PQES_ONLY_FIXED_RESOURCES_476_477.md and tools/japanese/trace_seq_fixed_resources.py.


## 16. Sequence-handle configuration via 0x80013DB4

The function 0x80013DB4 is the next operation after sequence-open calls in 0x80017098. It has four direct base-EXE call sites: 0x80017454 and 0x80017468 pass 0x28 / 0x28-or-0x26 in the resource-476/477 path; 0x80029EB8 and 0x8002A8B4 pass 0x14 in separate paths.

At 0x80013DB4, the handle and second parameter are sign-extended to 16 bits. It calls 0x8004812C(handle,0,&sp+0x10,&sp+0x12), which builds a packed handle/index key and calls 0x8004C9F8. That helper resolves the slot-base table at 0x8006A9C8, adds index*0xB0 and reads u16 subrecord fields +0x58/+0x5A. The wrapper compares the returned values unsigned and passes their maximum to 0x8004481C with the original parameter.

0x8004481C forwards to 0x800446C4. The latter re-reads the two halfwords, applies a second bound-selection check, and calls 0x80048384(handle,0,effective_value,original_parameter). On the unguarded path, 0x80048384 writes effective_value to subrecord +0x48/+0x4A, copies the original parameter unchanged to +0x9C/+0xA0, and computes a signed ratio in +0x4C. The guard bypasses those configuration writes if record+0x98 has bits 0x04 or 0x100 set, or if effective_value is zero.

Afterward 0x800446C4 sets flag bit 0x20 at record+0x98, clears bit 0x10, and tail path 0x80048368 clears bit 0x80. The ordinary SEQ update traversal 0x80043064 dispatches bit 0x20 to 0x800435E4. That updater decrements +0xA0 on each invocation and uses +0x9C/+0xA0 together with +0x4C/+0x48 for its progression logic. Thus 0x28/0x26 are copied unchanged into the subrecord's active updater parameters; their unit/cadence is not yet established.

Subrecord +0x58/+0x5A are initialized to 0x7F by reset path 0x80044354 and can be set/clamped by 0x8004C474. Their semantic names remain open. Detailed instruction-level trace: docs/SEQ_HANDLE_CONFIG_13DB4.md.


## 17. Bit-0x20 updater termination and boundary output path

Function 0x800435E4 decrements current subrecord +0xA0 at 0x80043644–0x80043654. If the signed result is negative, it branches directly to 0x80043934, clears only flag bit 0x20 in +0x98 with mask 0xFFFFFFDF, calls getter 0x8004C9F8 to return the current +0x58/+0x5A pair, and exits.

The same updater has two boundary-exhaustion paths:
- If both +0x58 and +0x5A are nonpositive after adding +0x4C, it calls 0x8004C474 with both boundaries zero, then clears bit 0x20 at 0x800437D0–0x800437DC.
- If the +0x4A branch reaches its negative terminal at 0x800438A4, it likewise writes both boundaries zero through 0x8004C474 and clears bit 0x20 at 0x800438CC–0x800438DC.

On the continuing path, the updater adds +0x4C to both current boundary halfwords and calls 0x8004C474 with the updated pair and a3=1 at 0x80043878–0x80043898.

At entry, 0x8004C474 stores a1/a2 at record+0x58/+0x5A, clamps them individually to at most 0x7F, then iterates active global indices selected by bitmask 0x80062F58 up to the signed count byte 0x8006BA54. For each active index it calls 0x8004CAEC, writes two derived halfwords to 0x8006B790+0x10*i and 0x8006B792+0x10*i, and sets bits 0x03 in byte 0x8006B770+i (stride 1). The payload rows use stride 0x10; the pending-flag bytes use stride 1. Full writer/consumer address proof: docs/SEQ_HANDLE_CONFIG_13DB4.md, §§15–17.

The two wrappers directly calling 0x80043064 are 0x80013B3C and 0x80013F50. The first conditionally invokes 0x800345F0 when global halfword 0x80063ABC==1, then always invokes the updater and clears the latch; the second invokes 0x80044854 before the updater. No direct JAL references to these wrappers were found in the base executable, so the real update cadence remains unknown. Consequently 0x28/0x26 are confirmed updater countdown values, but not confirmed frame counts or milliseconds.

Full detail: docs/SEQ_HANDLE_CONFIG_13DB4.md.
