# SEQ handle configuration and update scheduling through 0x80013DB4

Date: 2026-12-10  
Executable: SLPS_014.65

## 1. Direct callers and argument values

The base-EXE disassembly contains four direct JAL call sites to 0x80013DB4:

| Call site | a0 (handle source) | a1 | Context |
|---:|---|---:|---|
| 0x80017454 | signed halfword object+0x13C4 | 0x28 | existing sequence handle in 0x80017098 |
| 0x80017468 | signed halfword object+0x13C8 | 0x28 or 0x26 | newly opened pQES handle in 0x80017098; selected by subrecord +0x1C8 |
| 0x80029EB8 | signed halfword at 0x0A($s20) | 0x14 | separate state path |
| 0x8002A8B4 | signed halfword at 0x10($s17) | 0x14 | separate state path |

Thus 0x28/0x26 are caller-specific numeric parameters, not universal names for the operation.

## 2. Wrapper 0x80013DB4

At 0x80013DB4:
1. a0 is sign-extended to a 16-bit handle and retained in s0 (0x80013DC0–0x80013DC8); a1 is retained in s1.
2. It calls 0x8004812C(handle, 0, sp+0x10, sp+0x12) at 0x80013DDC.
3. It reads two returned unsigned halfwords from sp+0x10 and sp+0x12.
4. It compares them unsigned. If the first is less than the second, it replaces the first with the second (0x80013DF0–0x80013DFC). The value passed onward is therefore max(first, second).
5. It calls 0x8004481C(handle, 0, selected_halfword, original_a1); original a1 is forwarded in the delay slot at 0x80013E0C.

## 3. Lookup helper 0x8004812C and data source 0x8004C9F8

0x8004812C packs a lookup key with the handle in its low byte and the subrecord index in its high byte. It forwards that key and the two output pointers to 0x8004C9F8.

0x8004C9F8:
- uses the low key byte to index the SEQ slot-base pointer array at 0x8006A9C8;
- multiplies the high key byte by the 0xB0 subrecord stride;
- reads unsigned halfwords at current subrecord offsets +0x58 and +0x5A;
- writes those values to the two output pointers.

For 0x80013DB4, the subrecord index is zero, so the lookup is current-record u16(+0x58) and u16(+0x5A).

The subrecord reset path 0x80044354 initializes both fields to 0x7F (stores at 0x8004449C and delay slot 0x800444BC). Setter 0x8004C474 writes supplied values to these two halfwords and clamps them to at most 0x7F. Their semantic names/units remain unassigned.

## 4. Wrapper 0x8004481C and configurator 0x800446C4

0x8004481C sign-extends its 16-bit arguments and forwards them to 0x800446C4 (JAL at 0x80044838). The forwarded tuple is handle, subrecord index zero, selected halfword and original parameter.

0x800446C4 performs a second lookup through 0x8004C9F8 for the same handle/index. It compares the selected value with both returned halfwords and applies a second bound-selection check. It then calls 0x80048384(handle, index, effective_value, original_parameter) at 0x80044768.

After that call, 0x800446C4 updates the target subrecord flag word at +0x98:
- sets bit 0x20 at 0x800447A4–0x800447A8;
- clears bit 0x10 at 0x800447BC–0x800447C4;
- tail path 0x80048368 clears bit 0x80 at 0x8004836C–0x80048374.

## 5. Writes performed by 0x80048384

0x80048384 computes the selected subrecord address from the handle-indexed pointer at 0x8006A9C8 and subrecord_index*0xB0.

It returns without its configuration writes if the current +0x98 flag word has bit 0x04 or 0x100 set, or if the selected halfword is zero (0x800483B8–0x800483D8).

Otherwise it:
- stores effective_value at +0x48;
- copies original a3 unchanged to +0x9C;
- stores effective_value at +0x4A;
- copies original a3 unchanged to +0xA0;
- calculates a signed ratio from effective_value and a3 and stores it at +0x4C (divide paths 0x80048404–0x80048468).

For the two calls in 0x80017098, the original a3 values 0x28, 0x28 or 0x26 are copied unchanged to +0x9C and +0xA0, unless the 0x48384 guard suppresses the writes.

## 6. Bit-0x20 updater consumes the configured value

The SEQ record-update traversal begins at 0x80043064. For each allocated slot and each 0xB0-byte subrecord, it checks record+0x98:
- bit 0x10 dispatches to 0x800432D4;
- bit 0x20 dispatches to 0x800435E4 (0x80043178–0x80043188);
- other bits dispatch to separately documented update routines.

At entry, 0x800435E4 loads record+0xA0, subtracts one and stores it back (0x80043644–0x80043654). If the signed result remains nonnegative, the routine continues through the +0x4C/+0x4A and +0x58/+0x5A progression path. If it becomes negative, it branches to the later transition path at 0x80043934.

The active path also reads +0x9C and +0xA0 together at 0x800437E0–0x800437F4 and uses their difference with the derived +0x4C value against +0x48 at 0x800437F8–0x80043808. Therefore the original a3 value copied to +0x9C/+0xA0 is consumed by the update logic; +0xA0 acts as a decrementing update counter, while +0x9C is retained as its reference value.

The two direct callers of traversal 0x80043064 are 0x80013B3C and 0x80013F50. This establishes that the bit-0x20 state is consumed by the ordinary SEQ update traversal.

Evidence boundary: the disassembly proves that +0xA0 is decremented on each dispatch of handler 0x800435E4 and that +0x9C/+0xA0 feed its progression arithmetic. It does not establish the real-world unit (frames, samples, ticks, or another cadence). Do not label 0x28/0x26 as frames or milliseconds.

## 7. Closed findings and remaining questions

Closed:
- 0x80013DB4 has four direct base-EXE callers; two pass 0x28/0x26 in the resource-476/477 path, two separate callers pass 0x14.
- It queries current subrecord +0x58/+0x5A through 0x8004812C → 0x8004C9F8 and selects the unsigned maximum as the first requested value.
- It forwards that value and the original numeric parameter through 0x8004481C → 0x800446C4 → 0x80048384.
- On the unguarded path, the original parameter is copied unchanged to +0x9C/+0xA0; selected value is copied to +0x48/+0x4A; derived ratio is written to +0x4C.
- The flag transition selects updater bit 0x20; updater 0x800435E4 decrements +0xA0 and uses +0x9C/+0xA0/+0x4C/+0x48 in its progression logic.

Open:
- Semantic names/units for +0x58, +0x5A, +0x48, +0x4A, +0x4C, +0x9C and +0xA0.
- Exact cadence represented by one invocation of 0x800435E4.
- Full meaning of the later 0x800435E4 → 0x8004C474 side effects and how they eventually reach terminal/stop paths.

## 8. Next action

Continue through the 0x800435E4 update path and its 0x8004C474 callee, tracing writes to +0x58/+0x5A and the state/flag transition after +0xA0 becomes negative. Then compare that path for the two sequence handles in the 476/477 setup without assigning names to 0x28/0x26 prematurely.
