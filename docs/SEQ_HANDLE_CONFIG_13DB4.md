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


## 9. Detailed 0x800435E4 progression, termination and 0x8004C474 writes

### Decrement and hard-expiration branch

At the start of 0x800435E4:
- computes the current record address from handle/slot pointer and subrecord index*0xB0;
- loads the dword at record+0xA0;
- subtracts one and stores the result back at 0x8004364C–0x80043654.

If the signed result is negative, branch at 0x80043650 jumps to 0x80043934:
- reads record+0x98;
- ANDs with 0xFFFFFFDF, clearing only bit 0x20;
- stores the updated flag word at 0x80043934–0x80043940;
- calls 0x8004C9F8 to retrieve the current +0x58/+0x5A pair into the caller's supplied output pointers (0x80043944–0x8004395C);
- returns.

This path disables only updater bit 0x20. It does not release the stream slot and does not clear the whole record flag word.

### Additional boundary-exhaustion branches

Before the hard-expiration branch, the updater also examines +0x4C, +0x4A and the current +0x58/+0x5A pair.

- If +0x4C is positive, it uses the decremented +0xA0 value in a division/remainder test. When the relevant +0x4A countdown reaches its negative branch, control goes to 0x800438A4.
- The +0x438A4 path calls 0x8004C474 with both halfword arguments zero and a3=1. It then clears record+0x98 bit 0x20 at 0x800438CC–0x800438DC.
- A separate path at 0x80043794/0x800437A8 adds +0x4C to the current +0x58 and +0x5A values. If neither updated value is positive, it calls 0x8004C474(handle,index,0,0,1) at 0x800437B4–0x800437C0 and clears bit 0x20 at 0x800437D0–0x800437DC.
- If at least one boundary remains positive, the progression path at 0x80043878–0x80043898 advances both boundary values by +0x4C and passes the updated pair to 0x8004C474 with a3=1.
- The remaining branch paths compare the selected boundary and the +0x4A countdown before returning through the common state/flag checks around 0x800438E0–0x8004395C.

Thus bit 0x20 can end either because +0xA0 underflows or because the +0x58/+0x5A progression has exhausted its active boundary. The disassembly does not establish a real-world name or time unit for +0x4A, +0x4C, +0x58 or +0x5A.

### Setter 0x8004C474: exact subrecord writes and per-index fan-out

At entry 0x8004C474:
- packs the handle and subrecord index in the same format as the 0x8004C9F8 getter;
- computes the current record pointer from 0x8006A9C8 and index*0xB0;
- writes a1 to record+0x58 and a2 to record+0x5A (0x8004C4D4–0x8004C4E8);
- clamps either field to 0x7F if the unsigned stored value is >=0x7F (0x8004C4DC–0x8004C508).

After changing the two record halfwords, the function iterates global per-index entries:
- signed loop limit is read from global byte 0x8006BA54;
- active entries are selected by bit tests against global word 0x80062F58 (0x8004C550–0x8004C564);
- for each active index, it calls 0x8004CAEC and derives two 16-bit outputs using current record +0x58/+0x5A and the per-index descriptor values;
- the resulting halfwords are stored at 0x8006B790 + 0x10*index and 0x8006B792 + 0x10*index (stores at 0x8004C960 and 0x8004C978);
- it ORs bits 0x03 into byte 0x8006B770 + index (0x8004C984–0x8004C998).

These are confirmed address/data relationships only. The semantic names of the per-index global tables and their output halfwords remain unassigned.

### What this proves about 0x28 / 0x26

The values passed at 0x80017454 and 0x80017468 are copied unchanged to record+0x9C and +0xA0 by the unguarded 0x80048384 path. The bit-0x20 updater decrements +0xA0 once each time it is dispatched and also uses +0x9C/+0xA0 in its progression arithmetic. This proves these values are updater parameters/countdown inputs. It does not prove whether one dispatch corresponds to a rendered frame, audio callback, fixed update tick, or another cadence.

### Caller cadence boundary

The two direct callers of the common update traversal 0x80043064 are wrapper functions:
- 0x80013B3C tests halfword 0x80063ABC. If it equals 1, the wrapper first calls 0x800345F0; it then calls 0x80043064 unconditionally and clears 0x80063ABC in the delay slot.
- 0x80013F50 first calls 0x80044854 and then calls 0x80043064.

A full direct-JAL scan of the base executable did not find direct callers of 0x80013B3C or 0x80013F50. Their upstream indirect/callback scheduling, and therefore the exact cadence of each bit-0x20 updater invocation, remain open. No temporal unit is assigned to 0x28/0x26.

## 10. Updated conclusion and next action

Closed: the bit-0x20 handler decrements +0xA0; clears bit 0x20 on negative +0xA0; also clears bit 0x20 when the +0x58/+0x5A progression reaches the zeroed-boundary terminal branches; writes updated/zero boundaries through 0x8004C474; and updates per-index output arrays at the addresses above.

Open: scheduler/callback cadence of 0x80043064; names/units for +0x4A/+0x4C/+0x48/+0x58/+0x5A/+0x9C/+0xA0; meaning of derived arrays at 0x8006B770 and 0x8006B790.

Next: trace the upstream registration and indirect invocations of 0x80013B3C/0x80013F50, and the per-index descriptor/table writers consumed by 0x8004C474/0x8004CAEC. Preserve numeric values and field offsets until dataflow proves names.



## 11. Registered callback path and updater dispatch cadence (2026-12-10)

Input executable used for this pass:
- SLPS_014.65, PS-X EXE code load base 0x80010000, code size 0x54000.
- SHA-256: c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a.
- Resources 476/477 were not re-extracted, rescanned, or reinterpreted in this pass.

### 11.1 Correct function boundaries

The earlier wording that called 0x80013B3C and 0x80013F50 wrapper-function entries was imprecise. Both addresses are JAL instruction addresses inside their owning functions:

- 0x80013B18 is the callback function entry. It checks signed halfword latch 0x80063ABC. If it equals 1, it calls 0x800345F0 at 0x80013B34; regardless of that branch, it calls update traversal 0x80043064 at 0x80013B3C. The delay slot at 0x80013B40 clears latch 0x80063ABC.
- 0x80013F40 is the second update wrapper entry. It calls 0x80044854 at 0x80013F48, then calls 0x80043064 at 0x80013F50.
- 0x80043064 still has exactly these two direct base-EXE JAL sites. The owning function for each site is now identified.

### 11.2 Callback pointer installation

Setup function 0x80013B58 has two direct callers, at 0x80012B84 and 0x80012D18. In both initialization paths:
- the caller first invokes 0x80042C80(0) (0x80012B3C or 0x80012CD0), and 0x80042C80 stores zero to global halfword 0x80062F24;
- the caller then invokes 0x80013B58 with a0=2, a1=4, a2=2;
- 0x80013B58 calls 0x80047E24(5) and then passes callback address 0x80013B18 to 0x80047F74 (0x80013BD0, with the address formed in the delay slot at 0x80013BD4).

Because 0x80047E24 reads the value returned by 0x80042C94, and the verified initialization has just set that value to zero, its case-5 path writes 50 to global 0x80062F98 (0x80047EA8–0x80047EC8). It also writes 50 to 0x8007A9B4.

Setter 0x80047F74 uses global word 0x80062FA0 as the stored callback pointer. It compares the new pointer with the existing value and stores the new pointer when they differ (0x80047F74–0x80047F90). Therefore the callback installed by the verified setup path is 0x80013B18, not the interior call-site address 0x80013B3C.

### 11.3 Scheduler registration path selected by mode 50

0x80013C0C calls 0x800476C4; 0x800476C4 calls 0x80047494 with a0=1. One verified caller is 0x80017648, which is followed by the fixed-load routine 0x80017D3C. Other direct callers are 0x8002A32C, 0x8002AA88 and 0x8002E2E4.

For the mode-50 state established above, 0x80047494 follows its <70 branch:
- it reads 0x80062F98 as 50;
- divides constant 0x00204CC0 by 50, yielding exactly 42336 (0xA560);
- increments byte 0x80062FA9 from zero to one;
- forms slot selector 0xF2000002 and calls 0x800477A4 with a1=42336, a2=0x1000;
- 0x800477A4 masks the selector to its low halfword, so the selected slot index is 2. It stores 42336 at offset +0x08 of slot 2 in the table pointed to by global pointer 0x80062FBC. For this argument combination it writes 0x0258 (600) at that slot's +0x04 field. These are field values, not assigned time units.
- 0x80047494 then selects callback wrapper address 0x80047750 and calls thunk 0x80042160 with a0=6, a1=0x80047750 (0x80047688–0x800476A0).

Thunk 0x80042160 loads the runtime function-table pointer from global 0x80062EA4, reads the function pointer at table offset +0x08, and invokes it with jalr (0x80042160–0x80042188). Thus the registration call's observed arguments are ID 6 and callback 0x80047750, but the actual API implementation is supplied dynamically through 0x80062EA4; its name and clock basis are not present as a static target in this EXE.

### 11.4 Alternating callback wrapper

0x80047750 reads global word 0x80062FAC:
- when it is zero, the function writes 1 and returns without calling the stored callback;
- when it is nonzero, it loads the callback pointer from 0x80062FA0, calls it indirectly at 0x80047780, and clears 0x80062FAC in the jalr delay slot.

Therefore 0x80047750 calls the installed 0x80013B18 on every other invocation of the registered wrapper, with phase determined by the current latch value. On each such callback, 0x80013B18 calls 0x80043064 exactly once; its optional 0x800345F0 call is controlled separately by latch 0x80063ABC.

0x80047704 is a distinct alternative dispatcher: it optionally calls the pointer stored at 0x80062FA4, then calls the pointer at 0x80062FA0. It is not the callback selected by the verified mode-50 branch above.

### 11.5 Independent synchronous update route

The second owner function 0x80013F40 is not the registered 0x80047750 callback. It has five direct base-EXE callers:
- 0x80012C38
- 0x80017784
- 0x8002A394
- 0x8002AB3C
- 0x8002E35C

Each direct invocation executes 0x80044854 and then 0x80043064. These are additional update-traversal invocations independent of the alternating callback route. The exact upstream timing of those five caller contexts is not established by this trace.

### 11.6 What is now established, and what remains open

Established:
- The callback stored at 0x80062FA0 is 0x80013B18.
- The verified setup path configures slot index 2 with field +0x08 = 42336 and field +0x04 = 600, then registers wrapper 0x80047750 using API-table thunk ID 6.
- The wrapper invokes 0x80013B18 on every other wrapper invocation; the callback calls 0x80043064 once.
- A separate synchronous route through 0x80013F40 also calls 0x80043064, with five direct callers in the base EXE.
- Consequently, updater field +0xA0 is decremented once per actual 0x800435E4 dispatch, but the total dispatch cadence can include both the registered callback route and the independent direct route.

Still open:
- The concrete runtime target behind *(u32*)0x80062EA4 + 0x08, including the exact timer/API implementation.
- The clock/time unit represented by slot-2 fields +0x04 and +0x08, and the scheduling rate at which 0x80047750 is invoked.
- The calling conditions and cadence of the five 0x80013F40 callers.
- Semantic names/units for the previously listed subrecord fields and per-index output tables.

Do not convert 42336, 600, 0x28 or 0x26 to frames, milliseconds, samples or seconds. The EXE proves stored numeric values and callback structure, but not the external API's time base. The values 0x28/0x26 remain updater parameters copied to +0x9C/+0xA0; their decrement count is the number of handler dispatches, not a proven wall-clock duration.

**Next:** identify who populates the function table referenced by 0x80062EA4 (especially entry +0x08) and trace the five callers of 0x80013F40 to their outer scheduling/event contexts. In parallel, continue producer/consumer tracing for 0x8006B770, 0x8006B790 and 0x8006B792.



## 12. Hardware Timer 2 source and actual callback cadence (2026-12-10)

This section supersedes the open item in §11.6 that described the implementation behind 0x80062EA4 as unknown. The implementation is present in the supplied base executable.

### 12.1 Resolve the function table used by thunk 0x80042160

The initialized data in SLPS_014.65 contains these exact words:

| Address | Initial value |
|---:|---:|
| 0x80062EA4 | 0x80062E84 |
| 0x80062E84 | 0x800127A0 |
| 0x80062E88 | 0x00000000 |
| 0x80062E8C | 0x8004256C |
| 0x80062E90 | 0x800422C4 |
| 0x80062E94 | 0x800426B4 |
| 0x80062E98 | 0x00000000 |
| 0x80062E9C | 0x80042754 |
| 0x80062EA0 | 0x80061E1C |

Thunk 0x80042160 loads [0x80062EA4], reads its +0x08 entry and uses JALR. The actual target is therefore 0x8004256C.

Function 0x8004256C is an interrupt-callback registrar:
- Computes callback-table entry 0x80061E20 + 4*ID.
- Compares the existing pointer with the supplied callback; updates the entry and associated active-bit state when they differ.
- For ID 6 it calls 0x80042120 with a0=2 and a1=(callback == NULL).
- 0x80042120 executes the BIOS call convention with t2=0xC0 and t1=0x0A. This is BIOS C(0Ah), ChangeClearRCnt(2, flag).
- A non-null callback therefore registers the game callback for root counter 2 and passes flag 0; clearing the callback passes flag 1. BIOS documentation defines this flag as controlling whether the kernel's timer IRQ handler automatically acknowledges the interrupt and immediately returns.

The previously unknown dynamic target is now resolved: the call goes to in-game function 0x8004256C, which registers the callback and configures BIOS handling for Timer 2. It is not itself the function that writes the hardware timer's TARGET/MODE registers.

### 12.2 Prove the hardware register block and Timer 2 configuration

The initialized word at 0x80062FBC is 0x1F801100, the base address of the three PS1 root-counter register blocks.

Function 0x800477A4 receives:
- a0 = 0xF2000002 (root-counter event / slot selector 2);
- a1 = 42336 (0xA560);
- a2 = 0x1000.

It takes the low halfword of a0, obtains index 2, and computes base + index*0x10. With base 0x1F801100, the addresses used are:
- 0x1F801120: Timer 2 COUNT;
- 0x1F801124: Timer 2 MODE;
- 0x1F801128: Timer 2 TARGET.

The write sequence is:
1. Store zero to Timer 2 MODE at 0x1F801124. The hardware resets COUNT to zero when MODE is written.
2. Store a1 = 0xA560 (42336) to Timer 2 TARGET at 0x1F801128.
3. Build and store MODE = 0x0258 at 0x1F801124.

MODE 0x0258 has these bits set:
- bit 3, ZRET: reset COUNT when TARGET is reached;
- bit 4, CMP: request an interrupt when COUNT reaches TARGET;
- bit 6, REPT: repeat the target interrupt;
- bit 9, PSCL: divide Timer 2's system-clock input by 8.

The code's mode construction is independently consistent with the PS1 register specification: the Timer 2-specific branch starts from 0x0248, then ORs 0x0010 because the supplied 0x1000 flag requests target IRQ. No overflow IRQ bit 5 or toggle bit 7 is set.

### 12.3 Timer period and registered callback frequency

Nominal PS1 system clock: 33,868,800 Hz.

Timer 2 input after PSCL divide-by-8:
33,868,800 / 8 = 4,233,600 ticks/second.

With ZRET enabled and TARGET = 42,336:
4,233,600 / 42,336 = 100 target events/second.
Therefore the configured Timer 2 target interval is nominally 0.010 seconds = 10 ms.

The root-counter event selector 0xF2000002 corresponds to Timer 2 (IRQ6). The callback registered under internal ID 6 is associated by 0x8004256C with BIOS ChangeClearRCnt timer index 2, matching the hardware register block configured by 0x800477A4.

Wrapper 0x80047750 is the callback installed for that event. It alternates:
- first invocation: sets 0x80062FAC to 1 and returns;
- next invocation: calls pointer 0x80062FA0 (0x80013B18) and clears 0x80062FAC in the JALR delay slot.

Thus the registered callback 0x80013B18 runs once per two Timer 2 IRQs: nominally 50 calls/second, or 20 ms between calls. It invokes 0x80043064 once, so the bit-0x20 updater path reached through this regular Timer 2 callback receives one traversal every 20 ms.

Conditional arithmetic, for this regular callback path only:
- 0x28 = 40 updater dispatches = nominally 0.80 s;
- 0x26 = 38 updater dispatches = nominally 0.76 s.

These are not unconditional real-time lifetimes for every instance: the independent 0x80013F40 route below can add extra traversals. Keep the distinction between the regular registered callback cadence and total updater dispatch count.

### 12.4 Independent direct update route: five call sites

The other owner of an update-traversal JAL is function 0x80013F40. Each invocation calls 0x80044854 and then 0x80043064 once. It has five direct base-EXE call sites:

| Call site | Immediate code context | Classification supported by this pass |
|---:|---|---|
| 0x80012C38 | 0x80012BE4 initialization path | Initialization/setup sequence |
| 0x80017784 | 0x80017530 object/resource setup path | Object/sequence setup |
| 0x8002A394 | Function 0x8002A34C, called from 0x80029C24 | Separate state/event handler; outer trigger not yet classified |
| 0x8002AB3C | Function 0x8002AB00 | Separate state/event handler; no direct JAL caller of 0x8002AB00 found in the base EXE |
| 0x8002E35C | Function 0x8002E340, reached from 0x8002E164 in the 0x8002E0E0 state loop | State-machine branch; not proven to be a fixed-rate callback |

The first two contexts are initialization/setup paths. The last three belong to separate state/event handling paths. Their conditions and maximum invocation rates are not yet established. They must not be added as a fixed frequency to the Timer 2 rate.

### 12.5 Updated conclusion and remaining work

Closed for the registered callback route:
- 0x80062EA4 -> 0x80062E84; the +0x08 API-table entry is 0x8004256C.
- 0x8004256C registers callback ID 6 and calls BIOS C(0Ah) for Timer 2 (index 2).
- 0x80062FBC initially points to 0x1F801100; 0x800477A4 programs Timer 2 COUNT/MODE/TARGET.
- TARGET=42336, MODE=0x0258: Timer 2 generates a nominal 100 Hz target interrupt.
- 0x80047750 invokes registered callback 0x80013B18 every other Timer 2 interrupt; this regular path calls 0x80043064 at nominal 50 Hz.

Still open:
- Trigger/cadence conditions for the five direct callers of 0x80013F40, especially the three state/event paths.
- Whether any indirect caller or another scheduler path adds further invocations not visible in the direct-JAL census.
- Semantic names/units for the subrecord fields and per-index output tables already listed in §§9–10.

Do not state that all 0x800435E4 dispatches occur at 50 Hz. The exact statement is: the registered Timer 2 callback contributes one dispatch every 20 ms nominally; the independent 0x80013F40 route contributes additional dispatches when its owning code paths run. Consequently 0x28/0x26 correspond to 0.80/0.76 seconds only when counting solely the regular Timer 2 callback path, not as universal lifetimes.

Hardware/API references:
- PS1 Root Counter registers, Timer 2 /8 prescaler, ZRET/CMP/REPT/PSCL bits: https://psx-spx.consoledev.net/ps1/system/timers/
- BIOS C(0Ah) ChangeClearRCnt(t,flag): https://psx-spx.consoledev.net/ps1/kernelbios/timer-functions/
- Root Counter event F2000002 / Timer 2 IRQ6: https://psx.wiki/system/bios/events/
- Nominal PS1 system clock 33.8688 MHz: https://www.psdevwiki.com/ps1/CPU




## 13. Closed the missing IRQ-to-callback dispatch path (2026-12-10)

This section supplies the machine-code link between the Timer 2 interrupt and callback slot ID 6. It upgrades the §12 50 Hz conclusion from a timer/configuration inference to a statically traced IRQ-dispatch path.

### 13.1 Exception hook installed by 0x800422C4

The function reached through API thunk 0x80042130 is 0x800422C4. Its initialization path:
- Calls 0x80042840 with a0=0x80061E54. That helper saves ra, gp, sp, fp and s16-s23 into the supplied context structure and initially returns zero.
- Passes the same context address 0x80061E54 to BIOS B(19h), HookEntryInt, through local BIOS trampoline 0x80042830.
- The saved return address in the context is 0x8004232C (the return address of the call at 0x80042324).
- On a completed exception, the BIOS hook resumes through that saved context with a nonzero return value. The branch at 0x8004232C therefore falls through to 0x80042334 and enters 0x8004239C.

The BIOS HookEntryInt contract is explicit: the hook runs after the exception handler has completed, unless that handler returned early through ReturnFromException. This is the hook mechanism that reaches the game's post-IRQ dispatcher; 0x8004239C is not being inferred from a timer-related function name.

### 13.2 Exact IRQ-to-callback table dispatch in 0x8004239C

At entry 0x8004239C:
- s17 is set to 0x80061E1C.
- lhu 0x30(s17) reads the callback-enable bitmap at 0x80061E4C.
- The two global pointers are read:
  - [0x80062EA8] = 0x1F801070 (I_STAT, interrupt status);
  - [0x80062EAC] = 0x1F801074 (I_MASK, interrupt mask).
- It intersects the callback-enable bitmap with the enabled and pending hardware IRQ bits.
- It walks up to 11 entries from 0x80061E20 in 4-byte steps. For each set bit, it clears that pending I_STAT bit and calls the matching non-null callback pointer with JALR.
- Entry i is therefore 0x80061E20 + 4*i, with IRQ bit i selecting that callback slot.

The register values above are present in the executable's initialized data at 0x80062EA8/0x80062EAC; the callback table and active bitmap are in the same 0x80061E1C control block.

### 13.3 ID 6 is concretely Timer 2 IRQ

Function 0x8004256C is the setter used by thunk 0x80042160:
- It stores a non-null callback at 0x80061E20 + 4*ID.
- It sets bit 1<<ID in the callback-enable bitmap at 0x80061E4C.
- It also sets the corresponding bit in the hardware interrupt mask at [0x80062EAC], restoring the prior mask after the protected update.
- For ID 6, the special branch calls BIOS C(0Ah), ChangeClearRCnt, with a0=2 and a1=0 for a non-null callback (a1=1 when removing it). Thus the BIOS timer index is 2, matching IRQ bit 6 / Timer 2.

The initialization in 0x800422C4 and the setter in 0x8004256C therefore form one coherent route: the BIOS post-exception hook resumes at the game's dispatcher, and the dispatcher's bit 6 selects callback slot 6 after a Timer 2 interrupt.

### 13.4 Exact cadence for the registered callback path

The mode-50 setup documented in §12 passes callback wrapper 0x80047750 to thunk 0x80042160 with ID 6. The setter puts that pointer in slot:
0x80061E20 + 4*6 = 0x80061E38.

Consequently:
1. Each enabled Timer 2 target interrupt reaches the post-exception hook.
2. The dispatcher 0x8004239C sees pending+enabled IRQ bit 6 and calls the slot-6 pointer, 0x80047750, once.
3. 0x80047750 alternates: one IRQ sets 0x80062FAC=1 and returns; the next IRQ calls 0x80062FA0 (0x80013B18) and clears the latch.
4. 0x80013B18 invokes 0x80043064 once.

The Timer 2 register setup is:
- Timer 2 register block: base 0x1F801100 + 2*0x10 = 0x1F801120.
- COUNT at 0x1F801120, MODE at 0x1F801124, TARGET at 0x1F801128.
- 0x800477A4 writes MODE=0, then TARGET=0xA560 (42336), then MODE=0x0258.
- MODE bits in 0x0258: ZRET (bit 3), target compare interrupt CMP (bit 4), repeat REPT (bit 6), and Timer 2 prescaler /8 (bit 9).

Using the nominal CPU/system clock 33.8688 MHz and Timer 2's /8 clock:
33,868,800 / 8 / 42,336 = 100 target IRQs/second.

Therefore the registered path contributes:
- 100 calls/second to 0x80047750;
- 50 calls/second to 0x80013B18, because of its two-IRQ alternation;
- one 0x80043064 traversal per 0x80013B18 call.

This proves the nominal 50 Hz cadence for the registered Timer 2 route. It does not impose a 50 Hz ceiling on all calls to 0x80043064: the independent 0x80013F40 path still supplies additional traversals from its own five call sites.

### 13.5 Recomputed numeric meaning, with its scope

For the registered Timer 2 callback path only, if no independent 0x80013F40 traversal occurs between callback ticks:
- argument 0x28 copied to +0xA0 means 40 dispatches, nominally 40 / 50 = 0.80 seconds;
- argument 0x26 copied to +0xA0 means 38 dispatches, nominally 38 / 50 = 0.76 seconds.

These are not unconditional lifetimes. Any extra dispatch through 0x80013F40 consumes the same +0xA0 counter and shortens wall-clock time to its terminal state. Keep the evidence labels separate: parameter value, updater-dispatch count, and nominal time under the regular Timer 2 path.

### 13.6 Evidence boundary

Closed:
- BIOS B(19h) HookEntryInt installation and post-exception return into 0x8004239C.
- 0x8004239C's pending/enabled IRQ test and callback-table JALR dispatch.
- Callback slot ID 6 mapped to IRQ bit 6 and BIOS timer index 2.
- Slot 6 pointer 0x80047750 is invoked on Timer 2 IRQ; it calls 0x80013B18 every other IRQ.
- Nominal 100 Hz Timer 2 IRQ and nominal 50 Hz registered SEQ update traversal.

Still open:
- Runtime variation from hardware oscillator tolerances; 100/50 Hz are nominal calculations based on the documented nominal system clock.
- The precise trigger conditions and cadence of the five direct 0x80013F40 callers.
- Semantic names/units for the remaining subrecord fields and per-index output tables.

References:
- BIOS B(19h) HookEntryInt and its post-exception semantics: https://psx-spx.consoledev.net/ps1/kernelbios/interrupt-exception-handling/
- BIOS C(0Ah) ChangeClearRCnt: https://psx-spx.consoledev.net/ps1/kernelbios/timer-functions/
- Timer 2 register block and /8 prescaler: https://psx-spx.consoledev.net/ps1/system/timers/
- Nominal CPU/system clock: https://psx-spx.consoledev.net/ps1/pinouts/clk-pinouts/




## 14. Outer state/event conditions for the additional updater routes (2026-12-10)

This section extends §12–§13 by tracing the five direct 0x80013F40 call sites to the state logic that owns them. It also corrects the earlier shorthand that used 0x8002AB00 as a function entry.

### 14.1 Route through 0x8002A34C

Direct call chain:
- 0x800275A4 contains the JAL at 0x80027848 to 0x80029BD8.
- 0x80029BD8 calls 0x8002A34C at 0x80029C24.
- 0x8002A34C calls 0x80013F40 at 0x8002A394, which in turn calls 0x80043064 once.

The 0x80027848 call site is in the state-dispatch branch of 0x800275A4. The branch reaches this call when its local dispatch state is 3, the two compared saved values differ, and the current object's signed halfword at +0x08 is nonzero. The code tests +0x08 values 0x2A, 0x2E and 0x32 and adjusts local argument/flag values for those cases before the shared 0x80029BD8 call. Those three values are parameter-selection cases, not a proof that they are the only states capable of reaching 0x80029BD8.

The five-call-site classification therefore becomes more precise:
- 0x8002A394 is a state-dispatch completion path reached through 0x800275A4 -> 0x80029BD8 -> 0x8002A34C.
- This remains event/state driven, not a fixed-rate timer callback.

### 14.2 Correction: function entry is 0x8002AAFC, not 0x8002AB00

The earlier report called the routine at 0x8002AB00 a function entry. The prologue actually begins at 0x8002AAFC; 0x8002AB00 is its second instruction.

Confirmed direct chain:
- 0x8002A808 calls 0x8002AAFC at 0x8002A8F0.
- 0x8002AAFC loads the current object pointer from global 0x80066700.
- It calls 0x8003109C(0), passes object+0x10 through 0x80013D64 and 0x80013E28, passes object+0x12 through 0x80013ED0, calls 0x80013F40 at 0x8002AB3C, then performs the object+0x18 call through 0x8001E5F0 and calls 0x80016044.
- It clears global halfword 0x80063ABE before returning.

The branch to 0x8002AAFC in owner 0x8002A808 is gated by both:
- object halfword +0x14 == 0;
- object halfword +0x0A == 1.

When +0x14 is zero but +0x0A is not 1, the owner instead checks halfword +0x0C. If +0x0C is nonzero, it decrements and stores it. If that decrement reaches zero, it writes 1 to +0x0A and calls 0x80013DB4 with the object's handle at +0x10 and parameter 0x14. The loop then continues through its other state calls. On a later pass where +0x14 remains zero and +0x0A is 1, it takes the 0x8002AAFC terminal branch.

Thus the 0x8002AB3C call to 0x80013F40 is part of the +0x0C countdown / +0x0A state transition flow, not a direct Timer 2 callback. The exact outer scheduling of the owner 0x8002A808 remains separate from the 50 Hz registered callback path.

### 14.3 Five state codes that enter 0x8002E098

The five direct JAL sites to 0x8002E098 are all in the handler selected through 0x80028C94:
- 0x80028E08
- 0x80028E30
- 0x80028E88
- 0x80028EBC
- 0x80028EE4

At 0x80028C94, the dispatcher takes the object's signed halfword +0x08, subtracts 2, bounds-checks the result against 0x36, and indexes a function-pointer table at 0x8001148C. Reading the actual 54-entry table maps these five target branches to the following input values:

| Object +0x08 | Table target | Call to 0x8002E098 |
|---:|---:|---:|
| 0x16 | 0x80028DFC | 0x80028E08 |
| 0x17 | 0x80028E24 | 0x80028E30 |
| 0x28 | 0x80028E7C | 0x80028E88 |
| 0x2B | 0x80028EB0 | 0x80028EBC |
| 0x33 | 0x80028ED8 | 0x80028EE4 |

Each branch ORs flags into byte +0x103 of the object before calling 0x8002E098:
- four branches OR 0x03;
- the 0x33 branch ORs 0x07.
After 0x8002E098 returns, the respective branch calls 0x800893EC with selector-like first arguments 0, 1, 0, 0 or 2, then advances the object's +0x08 state to 0x63 through the common path. These numeric values are retained without assigning names to the flags or selector.

### 14.4 Inner completion condition for 0x8002E340

0x8002E098 is the owning routine for the state-loop branch that calls 0x8002E340:
- it calls setup 0x8002E278;
- loads the current object from global pointer 0x80066720;
- initializes local comparison value s17=1;
- enters the loop beginning at 0x8002E0E0.

Within that loop:
1. It calls 0x8002E1A0.
2. It reads signed halfword object+0x0A. If nonzero, it skips the completion test.
3. If +0x0A is zero, it compares signed halfword +0x06 with s17 (=1).
4. Only when +0x0A==0 and +0x06==1 does it branch to 0x8002E164 and call 0x8002E340.
5. Otherwise, nonzero +0x08 is decremented; when that decrement reaches zero, +0x06 is set to 1 and 0x800137B4 is called with (0,0x0C). The loop then executes its other state helpers and returns to 0x8002E0E0.

Thus 0x8002E340 is a state-completion action inside the 0x8002E098 loop. It is not independently scheduled at 50 Hz. It calls 0x80013F40 once at 0x8002E35C, then performs its object completion calls and clears global halfword 0x80063ABE.

### 14.5 Updated direct-route classification

The three previously unclassified 0x80013F40 sites are now bounded as follows:

| Call site | Owning function | Newly confirmed condition/context |
|---:|---:|---|
| 0x8002A394 | 0x8002A34C | Reached through 0x800275A4 -> 0x80029BD8; state-dispatch branch |
| 0x8002AB3C | 0x8002AAFC | Owner branch requires object +0x14==0 and +0x0A==1; +0x0C countdown can set +0x0A=1 |
| 0x8002E35C | 0x8002E340 | Owner loop 0x8002E098 reaches it when object +0x0A==0 and +0x06==1 |

The other two direct 0x80013F40 sites remain the previously established setup paths:
- 0x80012C38
- 0x80017784

No fixed dispatch rate is assigned to these additional state-driven calls. They can add 0x80043064 traversals outside the regular Timer 2 callback path, so the 0x28/0x26 nominal wall-clock conversions remain conditional on no additional traversals.

### 14.6 Remaining work

Closed in this pass:
- Corrected function entry 0x8002AAFC versus interior instruction 0x8002AB00.
- Established the +0x14/+0x0A gate and +0x0C countdown progression for that branch.
- Mapped all five state codes which directly invoke 0x8002E098 through the actual table at 0x8001148C.
- Established the inner +0x0A==0 / +0x06==1 transition that invokes 0x8002E340.
- Bounded the 0x8002A34C call to its state-dispatch owner chain without claiming the three special +0x08 values are its sole callers.

Still open:
- The upstream event/loop cadence of owners 0x800275A4, 0x8002A808 and 0x80028C94.
- The complete data/meaning of the object flags at +0x103 and the selector values passed to 0x800893EC.
- Producers/consumers for per-index output arrays 0x8006B770, 0x8006B790 and 0x8006B792.

**Next:** trace the registration/outer invocation path for 0x800275A4 and 0x80028C94, then trace the producers and consumers of 0x8006B770/0x8006B790/0x8006B792. Keep the Timer 2 route and independent state-driven update routes separate.




## 15. Corrected per-index flag layout and queue consumer (2026-12-10)

This section corrects the stride previously stated for the byte flags at 0x8006B770. The old expression 0x8006B770 + 0x10*i was wrong for this byte array. The instruction-level address calculation uses the unscaled index for flags and the index multiplied by 0x10 for the halfword payload rows.

### 15.1 Exact layout from writer 0x8004C474

The indexed loop inside 0x8004C474 maintains two distinct address calculations:
- payload row offset: index shifted left by 4, used for halfwords at 0x8006B790 + 0x10*index and 0x8006B792 + 0x10*index;
- flag offset: the sign-extended index itself, used for byte 0x8006B770 + index.

At 0x8004C934–0x8004C940, the code derives both the signed index and scaled index. The stores at 0x8004C960 and 0x8004C978 write the two derived halfwords to the +0x00 and +0x02 fields of the 16-byte row. The load/OR/store at 0x8004C97C–0x8004C998 uses the unscaled index to read and update byte 0x8006B770 + index, ORing bits 0x03.

### 15.2 Independent writers confirm the split stride

Function 0x80049610 validates the index against 0x18 (24), then:
- writes halfwords to 0x8006B792 + 0x10*index and 0x8006B790 + 0x10*index;
- reads and writes the flag byte at 0x8006B770 + index;
- ORs 0x03 into that byte.

Function 0x80049720 independently performs the same address split:
- computes index*0x10 for the two halfword fields at row offsets +0x00/+0x02;
- uses the unscaled index for the flag byte at 0x8006B770 + index;
- ORs 0x03 into the selected byte.

These functions validate the 24-entry bounds and independently corroborate that the two arrays do not share a stride.

### 15.3 Main queue consumer at 0x8004A204

Function 0x8004A204 has two direct base-EXE callers:
- 0x800430A8, at the beginning of the normal traversal 0x80043064;
- 0x8004A9AC, in a separate setup/reset path.

At 0x80043064, global word 0x8006A9BC is checked first. If it already equals 1, the traversal branches around the queue consumer to 0x800432A4. Otherwise, it stores 1 to 0x8006A9BC and calls 0x8004A204. Thus the usual traversal consumes pending indexed actions before walking the allocated SEQ slots/subrecords, while the guard prevents re-entering this queue-consumption section.

The queue-consumer loop begins at 0x8004A460:
- flag pointer starts at 0x8006B770;
- payload pointers start at 0x8006B790 and offsets +0x02, +0x04, +0x06, +0x08, +0x0A;
- it iterates 24 indices, incrementing the flag pointer by 1 and each payload pointer by 0x10.

For each selected index, it examines these flag bits and copies numeric fields from that index's 16-byte payload row into a stack packet:
- flag 0x01: ORs 0x03 into packet action mask at stack+0x14; copies row +0x00 and +0x02 to packet +0x18 and +0x1A;
- flag 0x04: ORs 0x10 into the action mask; copies row +0x04 to packet +0x24;
- flag 0x08: ORs 0x80 into the action mask; copies row +0x06, shifted left by 3, to packet +0x2C;
- flag 0x10: ORs 0x00060000 into the action mask; copies row +0x08 and +0x0A to packet +0x3A and +0x3C (stack offsets +0x4A/+0x4C with packet base stack+0x10).

When the constructed action mask is nonzero, it calls 0x80050524 with the packet address (stack+0x10). It then clears the current flag byte at 0x8006B770 + index and advances to the next index.

This proves that 0x8006B770 is a 24-byte dense pending-flag array, while the data rows beginning at 0x8006B790 have a 0x10 stride. The action bits and payload fields are preserved as numeric fields; semantic names are still open.

### 15.4 Downstream packet consumer 0x80050524

At entry, 0x80050524 receives the stack packet produced by 0x8004A204. It reads:
- packet +0x00 as an index/channel selection bitmap;
- packet +0x04 as an action mask;
- fields at +0x08 and onward as action-specific values.

It walks selected indices, uses the action-mask bits to choose which packet fields to consume, and writes mapped values into the structure reached through global pointer 0x800631E8. Several branches call conversion helpers 0x80050BB0 and 0x8004E3D4 before writing converted halfwords. Section 16 identifies the pointed-to structure as the SPU voice-register block; §19 confirms the complete row mapping including ADSR1/ADSR2 through action bits 0x20000/0x40000.

The proven relationship is therefore:
0x8004C474 and other indexed writers -> dense flags plus 16-byte payload rows -> 0x8004A204 -> packet -> 0x80050524 -> structure via [0x800631E8].

The downstream structure is identified in §16 as the PS1 SPU voice-register block; only the mappings proven there should be assigned semantic names.

### 15.5 Corrected address summary

| Array / row | Address for index i | Stride |
|---|---|---:|
| Pending flag byte | 0x8006B770 + i | 1 byte |
| Payload halfword 0 | 0x8006B790 + 0x10*i | 0x10 |
| Payload halfword 1 | 0x8006B792 + 0x10*i | 0x10 |
| Payload halfword 2 | 0x8006B794 + 0x10*i | 0x10 |
| Payload halfword 3 | 0x8006B796 + 0x10*i | 0x10 |
| Payload halfword 4 | 0x8006B798 + 0x10*i | 0x10 |
| Payload halfword 5 | 0x8006B79A + 0x10*i | 0x10 |

The 24 flag bytes occupy 0x8006B770..0x8006B787. The 16-byte payload rows begin at 0x8006B790.

### 15.6 Next action

Trace the downstream writer/consumer chain for the structure reached through [0x800631E8], starting from 0x80050524 and its helper calls. Then map all additional producers of the six payload halfwords and the four observed pending bits (0x01/0x04/0x08/0x10), keeping numeric names until consumers prove their meaning.




## 16. SPU voice-register mapping confirmed for the indexed queue (2026-12-10)

The structure pointer used by 0x80050524 is now identified from the executable's initialized data:
- File offset 0x539E8 (PS-X EXE load base 0x80010000 plus file header 0x800) is VA 0x800631E8.
- The initial 32-bit value stored there is 0x1F801C00.
- 0x1F801C00 is the PS1 SPU voice-register base. The register map contains 24 voice blocks, each 0x10 bytes; per voice, offsets +0x00/+0x02 are left/right volume, +0x04 pitch, +0x06 sample start address, +0x08/+0x0A ADSR1/ADSR2.

The queue consumer 0x8004A204 scans exactly 24 indices and passes each selected index to 0x80050524. That function computes voice register addresses using index*0x10 from the pointer [0x800631E8]. This proves that the 24 indexed rows correspond to the 24 SPU voice slots, rather than a generic unnamed per-index array.

### 16.1 Confirmed payload-field mappings

The following mappings are supported by both sides of the queue and by the actual SPU stores:

| Pending flag bit | Payload row field | Packet/action | SPU destination | Established meaning |
|---:|---:|---|---|---|
| 0x01 | +0x00 and +0x02 | packet +0x08/+0x0A; action mask 0x03 | SPU +0x00/+0x02 + 0x10*voice | VOLL / VOLR |
| 0x04 | +0x04 | packet +0x14; action mask 0x10 | SPU +0x04 + 0x10*voice | PITCH |
| 0x08 | +0x06 | packet +0x1C; action mask 0x80 | SPU +0x06 + 0x10*voice | SSA input, converted by 0x8004E3D4 |

Instruction-level links:
- 0x8004A4A0–0x8004A4C4 tests pending bit 0x01 and copies the first two row halfwords to packet +0x08/+0x0A, setting action mask 0x03. In 0x80050524, action-mask bits 0/1 route the two values to halfword stores at voice-row offsets +0x00 and +0x02 (0x800506C4–0x800506D8 and 0x800507A4–0x800507B8).
- 0x8004A4D0–0x8004A4F4 tests pending bit 0x04 and copies row +0x04 to packet +0x14, setting action mask 0x10. 0x80050524 writes that value at SPU voice-row offset +0x04 (0x80050588–0x8005059C).
- 0x8004A500–0x8004A528 tests pending bit 0x08 and copies row +0x06 to packet +0x1C, setting action mask 0x80. 0x80050524 routes it through 0x8004E3D4 with argument voice_index*8+3. That helper doubles the selector and writes the converted result to [0x800631E8] + 2*(voice_index*8+3), i.e. SPU_BASE + 0x10*voice_index + 0x06. Its conversion uses the game's SPU address-configuration globals 0x80063210, 0x80063214 and 0x80063218; do not interpret the source field as a raw hardware address without that conversion.

### 16.2 Flag 0x10 queue transfer

The queue's flag-0x10 path is fully matched to the consumer: LUI $3,0x6 produces action mask 0x00060000; row +0x08/+0x0A are copied to packet +0x3A/+0x3C; 0x80050524 tests bits 0x20000/0x40000 and writes the values to SPU voice +0x08/+0x0A. These are ADSR1/ADSR2 low-nibble updates. Full instruction-level comparison and independent direct-caller confirmation are in §19.

### 16.3 Corrected interpretation of the indexed arrays

- 0x8006B770 + index is the pending flag byte for SPU voice index 0..23 (stride 1).
- 0x8006B790 + 0x10*index begins the payload row for that SPU voice (stride 0x10).
- Row +0x00/+0x02 feed VOLL/VOLR.
- Row +0x04 feeds PITCH.
- Row +0x06 is a source value converted and written to SSA.
- Row +0x08/+0x0A are VAB-derived ADSR1/ADSR2 low-nibble values; §19 confirms their queue transfer through packet +0x3A/+0x3C.

This closes the earlier semantic uncertainty for the first four halfwords but does not rename the entire row or all pending bits.

### 16.4 SPU register references

The executable establishes the runtime pointer value and actual writes. The hardware register map independently identifies 0x1F801C00 as the SPU voice-register base, with 24 voices and 0x10-byte stride:
- https://psx-spx.consoledev.net/dev/ps1/system/iomap/
- https://psx.wiki/hardware/spu/registers/

### 16.5 Next action

Trace the VAB-derived source record producers behind 0x8006BA44/0x8006BA50 to identify the origin of row +0x08/+0x0A source halfwords. The packet and SPU destination mapping is closed in §19.




## 17. Effective-address correction and additional SPU queue producers (2026-12-10)

### 17.1 Critical correction: the queue arrays are in the 0x8006Bxxx region

Earlier versions of this trace wrote the array bases as 0x8007B770 / 0x8007B790. That was an arithmetic error in interpreting signed 16-bit MIPS displacements after LUI. The actual effective addresses are 0x8006B770 / 0x8006B790. This correction applies to every prior mention of those queue arrays in this document and the handoff/status files.

Direct machine-code calculations:
- At 0x8004C53C–0x8004C540, LUI $fp,0x8007 followed by ADDIU $fp,$fp,-0x4870 sets $fp = 0x8006B790.
- At 0x8004C940–0x8004C944, LUI $8,0x8007 followed by ADDIU $8,$8,-0x486E sets $8 = 0x8006B792.
- At 0x8004C97C–0x8004C984 and 0x8004C990–0x8004C998, LUI 0x8007, add the unscaled index, then use signed displacement -0x4890; the effective byte address is 0x8006B770 + index.
- At queue consumer 0x8004A460–0x8004A480, the same signed-displacement arithmetic initializes the flag pointer to 0x8006B770 and payload pointers to 0x8006B790 plus row offsets 0,2,4,6,8,0xA. The loop increments flags by one byte and row pointers by 0x10.
- At 0x8005058C–0x80050590, LUI $3,0x8006 plus positive 0x31E8 independently confirms the distinct pointer variable at 0x800631E8; its stored value is 0x1F801C00. This SPU-base pointer was not part of the 0x10000 queue-array correction.

Corrected extents:
- 24 pending-flag bytes: 0x8006B770..0x8006B787.
- 24 payload rows, 0x10 bytes each: 0x8006B790..0x8006B90F.
- For voice index i, pending byte = 0x8006B770+i; row base = 0x8006B790+0x10*i.

The stride findings remain valid; only the high address nibble changes from 7 to 6.

### 17.2 Additional confirmed writers for VOLL/VOLR and PITCH

Function 0x8004B4B4 has three direct JAL sites: 0x80048C74, 0x80049120 and 0x8004AECC.

Two paths in this function write the queue:
- At 0x8004B804–0x8004B83C, it computes index*0x10, writes two halfwords to 0x8006B792+0x10*index and 0x8006B790+0x10*index, then ORs 0x03 into byte 0x8006B770+index. This is another paired volume update.
- At 0x8004BE6C–0x8004BEB8, it computes index*0x10, writes halfwords to row offsets +0x04, +0x00 and +0x02 (bases 0x8006B794, 0x8006B790, 0x8006B792), then ORs 0x07 into 0x8006B770+index. This path publishes the +0/+2/+4 group together.

Function 0x8004C014 writes another pitch value:
- direct caller 0x8004C288 is inside 0x8004C210;
- 0x8004C210 is called by parser handler at 0x80046654;
- at 0x8004C1CC–0x8004C1F8 it computes index*0x10, writes a halfword to 0x8006B794+0x10*index, reads byte 0x8006B770+index, ORs bit 0x04 and stores it back.

These independent sites corroborate the effective-address correction and the row +0/+2/+4 mappings. They do not change the SPU mapping already established in §16.

### 17.3 Additional writer for row offsets +0x06/+0x08/+0x0A

Function 0x80049A34 has direct JAL callers at 0x80048C5C, 0x80049108 and 0x8004AEB0. Its descriptor pointer is formed at 0x80049AC0–0x80049AC4 as 0x8006BA70; the neighboring halfwords used by the function are at 0x8006BA6E, 0x8006BA70, 0x8006BA72 and 0x8006BA74.

Confirmed stores and flag updates:
- At 0x80049B40–0x80049B6C, it writes to 0x8006B796 + 2*u16[0x8006BA74] and ORs 0x08 into flag byte 0x8006B770 + u16[0x8006BA72]. The routine has already set BA74 = 8*BA72, so the row stride is 0x10 per voice.
- At 0x80049B98–0x80049BAC, it writes to 0x8006B798 + 2*halfword[0x8006BA70].
- At 0x80049BC8–0x80049BE8, it writes to 0x8006B79A + 2*halfword[0x8006BA70], adding a value read from the separate indexed source selected by the descriptor's signed-byte fields.
- At 0x80049BEC–0x80049C10, it ORs 0x30 into flag byte 0x8006B770 + u16[0x8006BA72]. BA6E is a constant 0x21 set by 0x80048974, not the voice index.

This establishes that the function produces values in the row +0x06/+0x08/+0x0A address family and sets pending masks 0x08 and 0x30. BA72 is now confirmed as the resolved voice index; BA74 is its 8x intermediate, and 2*BA74 yields the 0x10-byte row stride. The VAB source selector remains numeric. Likewise, do not assume that the full 0x30 mask is consumed by the four queue branches already mapped in §15.

### 17.4 ADSR destination branches distinguished by exact action bits

The 0x80050524 action-mask paths are now separated precisely:
- mask 0x2000 reads packet +0x34, clamps the value to 0..0x7F and combines it with packet +0x28 before updating SPU voice +0x0A;
- mask 0x4000 reads packet +0x36, clamps to 0..0x1F and combines it with packet +0x2C before updating SPU voice +0x0A;
- mask 0x8000 reads packet +0x38 and updates SPU voice +0x08.

The separate 0x2000/0x4000 branches read packet +0x34/+0x36 and alter ADSR2 timing fields. The 0x20000/0x40000 branches read packet +0x3A/+0x3C and write the low nibbles of SPU ADSR1/ADSR2 at voice offsets +0x08/+0x0A. The queue sets the latter action bits, not 0x2000/0x4000; §19 traces the exact match.

### 17.5 Remaining work

- Trace the VAB-derived source records behind pointers 0x8006BA44/0x8006BA50 and compare the direct 0x80050524 packet builders. BA72/BA74 arithmetic is now resolved in §18.
- Trace VAB-derived source record producers behind 0x8006BA44/0x8006BA50 and identify the metadata semantics of source halfwords at record +0x10/+0x12.
- Preserve the corrected 0x8006Bxxx effective addresses in all subsequent work. Do not restore the superseded 0x8007Bxxx labels.




## 18. VAB-derived row producer: voice index and corrected descriptor arithmetic (2026-12-10)

This section resolves the descriptor/index source previously left open in §17.3 and corrects its two incorrect address expressions.

### 18.1 Scratch fields at 0x8006BA58..0x8006BA76

Function 0x80048974 builds a scratch descriptor around base 0x8006BA62. The fields relevant to 0x80049A34 are not interchangeable:

| Address | Proven source/use |
|---:|---|
| 0x8006BA6E | Set to constant 0x0021 at 0x80048A08; not a voice index |
| 0x8006BA70 | u16 loaded from a VAB-derived metadata record at offset +0x16 |
| 0x8006BA72 | Caller argument 7, stored at 0x80048BD0; resolved voice index in the traced 0x80020D38 paths |
| 0x8006BA74 | Derived by 0x80049A34 as 8 * u16[0x8006BA72] at 0x80049A64–0x80049A70 |
| 0x8006BA76 | Derived scratch halfword from signed byte 0x8006BA5F and signed byte 0x8006BA64 |

The specific 0x80020D38 caller paths at 0x8001BE28 and 0x8001C140 pass -1 for arguments 1 and 2. In the corresponding mode-0 path, 0x80020D38 resolves these values from byte lookup table 0x8005AAD0 + input index. The resolved second byte is passed as argument 7 to 0x80048974, where it is stored at 0x8006BA72.

Function 0x80048974 also calls 0x8004D234 with the active VAB handle and a selector/index. That helper validates the handle and selector, then installs VAB-derived source pointers:
- 0x8006BA44 receives a pointer taken from the handle-indexed pointer table based at 0x8006B978;
- 0x8006BA50 receives a pointer taken from the handle-indexed pointer table based at 0x8006BA00;
- another handle-indexed pointer is retained at 0x8006BA4C.

Thus the row producer's +0x06/+0x08/+0x0A values are generated from the currently selected VAB data, not from arbitrary constants.

### 18.2 Corrected SPU voice-index arithmetic in 0x80049A34

At entry 0x80049A34:
- $5 is set to 0x8006BA74;
- $10 is set to 0x8006BA72;
- the function reads voice index u16[0x8006BA72];
- it writes 8 * voice_index back to 0x8006BA74;
- it uses 2 * u16[0x8006BA74] as the byte offset into the per-voice payload rows.

Therefore all row writes from this function target the same voice index already used by the dense pending-flag array:
- row base: 0x8006B790 + 0x10*voice_index;
- flag byte: 0x8006B770 + voice_index.

The exact row +0x06 source:
- inspect u16[0x8006BA70];
- compute (BA70 - 1) / 2;
- when BA70 is odd, read the selected VAB-derived row at 0x8006BA44 + 16*selector + 0x0C;
- when BA70 is even, read the same row at 0x8006BA44 + 16*selector + 0x0E;
- store the value at 0x8006B796 + 2*BA74, which simplifies to 0x8006B796 + 0x10*voice_index;
- OR 0x08 into 0x8006B770 + voice_index.

The exact row +0x08/+0x0A sources:
- derive a VAB record selector from signed bytes s8[0x8006BA5F] and s8[0x8006BA64] using (BA5F << 4) + BA64;
- use the base pointer at 0x8006BA50 and a 0x20-byte record stride;
- read the source halfwords at record offsets +0x10 and +0x12;
- store them at 0x8006B798 + 2*BA74 and 0x8006B79A + 2*BA74, i.e. row offsets +0x08/+0x0A for the same voice;
- the +0x0A value additionally adds the halfword at 0x8006B9F8;
- OR 0x30 into 0x8006B770 + voice_index.

This corrects §17.3:
- the +0x06 row address is 0x8006B796 + 2*BA74, not 2*halfword[BA74+4];
- the 0x30 flag address is 0x8006B770 + BA72, not 0x8006B770 + BA6E;
- BA72 is the resolved voice index; BA6E is the constant 0x21.

### 18.3 What can and cannot be named

Confirmed:
- Row +0x06 is consumed by the proven SSA conversion/write path in 0x80050524/0x8004E3D4.
- Row +0x08/+0x0A are VAB-derived halfwords for the same SPU voice index.
- These two fields are published together with pending mask 0x30; bit 0x10 is what the currently traced 0x8004A204 queue consumer tests.

Still unresolved:
- The source halfwords at VAB record offsets +0x10/+0x12 have not been independently named from their VAB producer.
- The queue consumer builds action mask 0x00060000 for flag 0x10 because LUI $3,0x6 yields 0x00060000; it places row +0x08/+0x0A at packet +0x3A/+0x3C. The 0x80050524 branches for action bits 0x20000/0x40000 read those exact fields and write SPU voice ADSR1/ADSR2.
- No packet-offset or action-mask discrepancy remains for the queue path: flag 0x10 sets 0x00060000 and passes row +0x08/+0x0A at +0x3A/+0x3C to the matching ADSR1/ADSR2 consumer branches. The proof and direct-call comparison are in §19.

### 18.4 Next action

Trace the VAB-derived source record producers behind 0x8006BA44/0x8006BA50 and identify the source metadata represented by row +0x08/+0x0A; retain the queue-to-ADSR mapping proven in §19.




## 19. Flag 0x10 queue-to-ADSR transfer verified; prior 0x6000 reading corrected (2026-12-10)

This section closes the packet-offset question raised in §§16–18. The error was reading a MIPS LUI immediate as a complete 16-bit value. The instruction at 0x8004A53C is LUI $3,0x6, which produces 0x00060000, not 0x00006000.

### 19.1 Exact queue producer value at 0x8004A204

For pending flag 0x10:
- 0x8004A53C executes LUI $3,0x6, setting $3=0x00060000.
- 0x8004A540 loads the current packet action mask from stack+0x14 (packet+0x04).
- 0x8004A548 ORs that mask with $3; therefore this path adds exactly 0x00060000.
- 0x8004A550 reads the payload row halfword at row+0x08 and stores it at stack+0x4A, which is packet+0x3A because the packet base is stack+0x10.
- 0x8004A55C reads row+0x0A and stores it at stack+0x4C, packet+0x3C.
- At 0x8004A578 the function calls 0x80050524 with packet base stack+0x10.

Thus flag 0x10 queues both action bits 0x20000 and 0x40000, not bits 0x2000 and 0x4000. The destination packet fields are +0x3A and +0x3C exactly.

### 19.2 Matching consumer branches in 0x80050524

The two relevant consumer tests are independent:
- At 0x80050800–0x80050820, LUI $2,0x2 followed by AND with the action mask tests 0x00020000. When set, it reads packet+0x3A, limits the value to 0x0F, and writes the low nibble to SPU voice-register offset +0x08.
- At 0x80050824–0x8005084C, LUI $2,0x4 followed by AND tests 0x00040000. When set, it reads packet+0x3C, limits the value to 0x0F, and writes the low nibble to SPU voice-register offset +0x0A.

Those are the PS1 SPU ADSR1 and ADSR2 registers, respectively. Therefore:
- payload row +0x08 -> packet +0x3A -> SPU voice +0x08, ADSR1 low nibble;
- payload row +0x0A -> packet +0x3C -> SPU voice +0x0A, ADSR2 low nibble.

The packet bases, action bits, offsets and final SPU stores all match. There is no six-byte producer/consumer discrepancy for this path.

### 19.3 Independent callers confirm the packet layout

The executable has exactly three direct JAL sites to 0x80050524:
- 0x8004855C, owner 0x80048474;
- 0x8004A578, queue consumer 0x8004A204;
- 0x8004A90C, owner 0x8004A694.

Both non-queue setup callers independently construct the same ADSR packet layout:
- action mask is built by LUI 0x6 followed by ORI 0x93, yielding 0x00060093;
- packet+0x3A is initialized from 0x80FF;
- packet+0x3C is initialized from 0x4000;
- packet base passed to 0x80050524 is stack+0x10.

Because 0x00060093 includes both bits 0x00020000 and 0x00040000, these calls independently confirm that packet +0x3A/+0x3C are the two ADSR nibble inputs. The queue path uses the same packet offsets and those same two action bits.

### 19.4 Corrected meaning of the complete per-voice row

The indexed queue now has these supported field mappings:

| Pending flag | Row field | Packet field | SPU voice-register destination | Meaning |
|---:|---:|---:|---:|---|
| 0x01 | +0x00 | +0x08 | +0x00 | VOLL |
| 0x01 | +0x02 | +0x0A | +0x02 | VOLR |
| 0x04 | +0x04 | +0x14 | +0x04 | PITCH |
| 0x08 | +0x06 | +0x1C, through 0x8004E3D4 | +0x06 | SSA |
| 0x10 | +0x08 | +0x3A, action bit 0x20000 | +0x08 | ADSR1 low nibble |
| 0x10 | +0x0A | +0x3C, action bit 0x40000 | +0x0A | ADSR2 low nibble |

The row +0x08/+0x0A sources remain VAB-derived values as established in §18; their originating VAB record fields at +0x10/+0x12 have not been independently named. Their destination semantics and queue transfer are now proven.

### 19.5 Superseded claims and updated next action

The following earlier statements are superseded:
- §16.2's claim that flag 0x10 builds action mask 0x6000;
- §17.4's claim that the queue's packet offsets +0x3A/+0x3C do not match its consumer;
- §18.3's claim of two numeric mismatches in the queue hand-off.

All were caused by misreading LUI $3,0x6 as 0x6000 rather than 0x60000. The instruction-derived value and the direct-caller packet comparisons settle the question.

Next:
- trace the VAB-derived source record producers behind pointers 0x8006BA44 and 0x8006BA50 to identify the origin and interpretation of the source halfwords;
- keep the confirmed queue destination mappings VOLL/VOLR/PITCH/SSA/ADSR1/ADSR2 closed;
- continue any unrelated remaining producer paths without reopening the corrected queue transfer.




## 20. Final effective-address correction for the SEQ queue re-entry guard (2026-12-10)

The same signed-displacement issue that corrected the SPU queue arrays also affected the queue-consumer re-entry guard.

At entry to 0x80043064:
- 0x80043068: LUI $v0,0x8007 -> upper base 0x80070000.
- 0x8004306C: LW $v0,-0x5644($v0) -> effective address 0x8006A9BC.
- 0x80043098 compares the loaded word with 1 and bypasses the queue consumer at 0x800432A4 when equal.
- 0x800430A0: LUI $at,0x8007.
- 0x800430A4: SW $v1,-0x5644($at) -> writes 1 to 0x8006A9BC before calling 0x8004A204.
- At the common exit, 0x8004329C/0x800432A0 store zero to the same effective address 0x8006A9BC.

Therefore the correct re-entry guard is global word 0x8006A9BC, not 0x8007A9BC. This is a separate address from:
- SEQ slot-base pointer array at 0x8006A9C8;
- dense SPU queue flags at 0x8006B770;
- SPU queue payload rows at 0x8006B790;
- SPU hardware-base pointer variable at 0x800631E8, whose value is 0x1F801C00.

The old 0x8007A9BC label in the queue-consumer description is superseded. No other queue or SPU pointer is changed by this correction.




## 20. VAB ToneAttr source confirmed; ADSR2 addend traced (2026-12-10)

### 20.1 Where per-handle ToneAttr pointers come from

Function 0x8004D424 parses the VAB-backed header/data block for a handle. On the valid VABp path:
- It advances the supplied header pointer by 0x20 bytes, to the Program Attribute region (0x8004D560 delay slot).
- It reads the u16 program-count field at header+0x12.
- At 0x8004D5C0 it saves the Program Attribute base in s2. At 0x8004D5D8 it advances the working pointer by program_count * 0x10, the size of one 16-byte program record, to the first Tone Attribute record.
- At 0x8004D634 it stores this ToneAttr base in the per-handle pointer table at 0x8006BA00 + 4*handle.

Function 0x8004D234 retrieves that per-handle pointer from 0x8006BA00 + 4*handle and stores it in scratch global 0x8006BA50. The same function retrieves the Program Attribute base from 0x8006B978 + 4*handle and stores it in 0x8006BA44.

This is direct producer-to-consumer evidence that [0x8006BA50] points at the Tone Attribute region used by 0x80049A34, rather than at the VAG size table or waveform data. The pointer is established by the VAB parser before the scratch setup uses it.

### 20.2 Exact ToneAttr record selection in 0x80049A34

The address calculation in 0x80049A34 uses:
- signed byte at 0x8006BA5F as the program-side index;
- signed byte at 0x8006BA64 as the tone index;
- ToneAttr base pointer [0x8006BA50];
- record stride 0x20 bytes.

The effective source record is:
ToneAttrBase + ((s8[0x8006BA5F] * 16 + s8[0x8006BA64]) * 0x20).

The function reads:
- u16 at record+0x10 and stores it to the voice payload row +0x08;
- u16 at record+0x12, adds the global halfword at 0x8006B9F8, and stores the result to payload row +0x0A.

The VAB Tone Attribute record is 0x20 bytes per tone and places ADSR1 at +0x10 and ADSR2 at +0x12. This agrees with the executable's pointer arithmetic and exact two halfword loads. Consequently:
- row +0x08 is sourced from the selected VAB ToneAttr ADSR1 field;
- row +0x0A is sourced from the selected VAB ToneAttr ADSR2 field plus the game-side addend at 0x8006B9F8.

The queue consumer mapping is already closed in §19: these are committed to SPU voice ADSR1 (+0x08) and ADSR2 (+0x0A), respectively, through pending flag 0x10 and action mask 0x00060000.

### 20.3 Global ADSR2 addend at 0x8006B9F8

The effective address is 0x8006B9F8 (LUI 0x8007 followed by signed displacement -0x4608). The complete direct write census in the supplied base EXE finds:
- 0x8004A1E4 stores zero to this halfword.
- 0x8004A1F4 stores the halfword value 2.
- 0x8004A694 initializes it to zero at 0x8004A6CC.
- 0x80045494 selects between the two setters based on its third argument's low byte:
  - argument <0x40: calls 0x8004A1E4, so addend=0;
  - argument >=0x40: calls 0x8004A1F4, so addend=2.
- Other direct zero-setter calls occur at 0x80045944 and 0x800479DC.

Function 0x80045494 is handler slot 10 in the 37-entry SEQ dispatch table constructed at 0x80044A24. This proves that a SEQ handler can select the global ADSR2 addend using the a2 byte threshold above. It does not by itself establish the musical meaning of that parameter or why the nonzero addend is 2.

Thus the row +0x0A store is not a byte-for-byte copy of VAB ADSR2 in all states: it is VAB_ToneAttr.ADSR2 + global_addend, with the addend set to 0 or 2 by the code paths listed above.

### 20.4 Closed and open points

Closed:
- [0x8006BA50] is the per-handle ToneAttr base installed by the VAB parser path.
- The selected ToneAttr record uses 0x20-byte stride and the offsets +0x10/+0x12.
- VAB ADSR1 feeds queue row +0x08; VAB ADSR2 plus u16[0x8006B9F8] feeds row +0x0A.
- Queue flag 0x10 transfers both fields to the corresponding SPU voice ADSR registers; see §19.
- 0x8006B9F8 has a small direct-writer set and the handler-10 threshold behavior is mapped.

Still open:
- The semantic name of the program-side byte at 0x8006BA5F and its origin in the selected Program Attribute record's +0x08 byte. Do not equate it with the outer program argument without proof.
- Why handler slot 10 uses the a2 < 0x40 threshold and why the alternate addend is exactly 2.
- Whether VAB source ADSR2 values plus this adjustment are subsequently transformed elsewhere before the final hardware register store (the queue path itself is proven).

References for the VAB record layout:
- PSX Reverse Engineering Wiki VAB structure: https://reverseengineering.wiki/index.php/Format:VAB
- PSX.Wiki VAB format overview: https://psx.wiki/formats/vab/
- Sony Psy-Q File Formats reference, VAB Tone Attribute table (32-byte tone record / ADSR pair): https://psx.arthus.net/sdk/Psy-Q/DOCS/Filefrmt.pdf

**Next:** trace producers of the program-side byte at 0x8006BA5F and its Program Attribute +0x08 source; identify which parser command contexts pass a2 to handler slot 10. Keep the 0/2 addend and its exact threshold as numeric behavior until that context supplies a proven name.




## 21. ToneAttr VAG-number field and exact resource-13 VAB layout (2026-12-10)

This section identifies the numeric value staged at scratch halfword 0x8006BA70 and records a byte-verified layout for the VAB header/body pair selected by the mode-1 setup path.

### 21.1 0x8006BA70 is the selected ToneAttr VAG number

The instruction path in 0x80048974 establishes the selected ToneAttr record pointer in v0:
- 0x80048B0C–0x80048B18 forms the selected 0x20-byte ToneAttr record address from [0x8006BA50] and the signed program/tone index terms.
- 0x80048B28 executes lhu a0,0x16(v0).
- 0x80048B30 stores that halfword to scratch address 0x8006BA70 (sh a0,0x0E(s0), where s0=0x8006BA62).

The VAB ToneAttr layout defines offset +0x16 as vag, the referenced VAG number (u16). This establishes 0x8006BA70 as the selected tone's VAG number, not an arbitrary selector. The same value is later read by 0x80049A34 at 0x80049AC8, tested for parity at 0x80049AD0, and used to choose ProgramAttr halfword +0x0C or +0x0E.

### 21.2 Byte-verified structure of resource 13

The decoded resource file resources/0013.bin is 14,880 bytes (0x3A20). Its header begins:
- +0x00: 70 42 41 56 (VABp);
- +0x04: version 7;
- +0x0C: total VAB size 0x00056D80 (355,712);
- +0x10: reserved 0xEEEE;
- +0x12: program count 24;
- +0x14: tone count 40;
- +0x16: VAG count 32.

With VAB version 7, the executable's capacity rule chooses 128 fixed ProgramAttr records (16 bytes each). The resulting offsets are:
- header: 0x0000..0x001F;
- ProgramAttr base: 0x0020;
- ToneAttr base: 0x0820 (0x20 + 128*0x10);
- VAG-size table base: 0x3820 (0x820 + 24*16*0x20);
- end of header resource: 0x3A20 (0x3820 + 0x200).

These offsets match the pointer arithmetic in 0x8004D424: it advances from header+0x20 by capacity*0x10 to the ToneAttr table, then advances the ToneAttr pointer by program_count*0x200 to the VAG-size table.

Resource 14 is the paired VAB body. Its decoded size is 340,832 bytes (0x53460); adding it to the resource-13 header size gives 355,712 (0x56D80), exactly the total size recorded in resource-13 header +0x0C. The split header/body relationship is therefore consistent at the byte-count level as well as the runtime load path in 0x80020C50 / 0x80013C58.

### 21.3 ProgramAttr +0x08 byte remains semantically open

Function 0x8004D234 reads byte +0x08 from the selected 16-byte ProgramAttr record at 0x8004D2E0 and stores it in scratch byte 0x8006BA5F at 0x8004D2E8. Later, 0x80049A34 sign-extends BA5F and uses it in the ToneAttr record-index calculation:
(s8[0x8006BA5F] * 16 + s8[0x8006BA64]) * 0x20.

The standard ProgAtr definition labels its +0x08..+0x0F dword as system-reserved (reserved1), not as a named program/tone index. Direct inspection of all 24 active ProgramAttr records in resource 13 shows bytes +0x08..+0x0F are all FF FF FF FF FF FF FF FF; in particular the byte copied to BA5F is 0xFF, which the later signed-byte load interprets as -1.

Do not rename BA5F as a program number or tone number from this evidence. The fact that it is read from the documented reserved area and is 0xFF in this VAB must remain explicit. Its role in the later index expression is confirmed; its semantic purpose is still open.

### 21.4 Updated field conclusions

Confirmed:
- BA70 = selected VAB ToneAttr.vag (u16 at ToneAttr+0x16).
- ToneAttr base pointer BA50 and 0x20 record stride are established by the VAB parser and the consumer's address calculation.
- Resource 13 has a fixed v7 layout with ProgramAttr at +0x20, ToneAttr at +0x820 and VAG-size table at +0x3820; resource 14 is the matching body by the declared total size.
- ProgramAttr+0x08 is copied to BA5F and treated as signed in the later ToneAttr address expression; for resource 13 its byte value is 0xFF.

Open:
- Semantic role, if any, of ProgAtr reserved1's first byte as used by this game.
- Why the selected VAG number's parity chooses ProgramAttr +0x0C or +0x0E.
- Runtime role of ProgramAttr +0x0C/+0x0E is resolved in §22: the raw .VH contains 0xFFFF placeholders, but 0x8004D424 overwrites these entries with computed SPU sample-start addresses before the SSA path reads them.

References:
- VAB ToneAttr offset +0x16 (vag): https://psx-spx.consoledev.net/ps1/cdr/cdromfileformats/audio/
- Sony VAB header/program/tone table organization: https://psx.wiki/formats/vab/
- Psy-Q Runtime Library Overview defines ProgAtr +0x08..+0x0F as system-reserved: https://psx.arthus.net/sdk/Psy-Q/DOCS/Libovr.pdf

**Next:** trace the origin and use of ProgramAttr reserved1 byte BA5F, and establish why the VAG-number parity selects ProgramAttr +0x0C or +0x0E before address conversion to SPU SSA. Do not assign semantics to those fields until their source and consumer establish them.




## 22. VAB loader builds the per-VAG SPU sample-start lookup in ProgramAttr reserved2 (2026-12-10)

This section closes the VAG-parity / ProgramAttr +0x0C/+0x0E question left open in §21. The values are not left at the 0xFFFF found in the raw .VH file. VAB loader 0x8004D424 overwrites these fields with computed SPU sample-start addresses before the voice-update path reads them.

### 22.1 VAG-size table and SPU body allocation

In 0x8004D424:
- The ProgramAttr base is header+0x20, stored in the per-handle pointer table at 0x8006B978+4*handle.
- ToneAttr starts after the fixed capacity*0x10 ProgramAttr region and is stored at 0x8006BA00+4*handle.
- The VAG size table begins after program_count*16*0x20 bytes of ToneAttr records.
- VAG count is read from VAB header +0x16.
- For each of the 256 possible size-table entries, the loader reads a u16. Entries below the VAG count are converted to byte sizes: versions <5 multiply by 4; versions >=5 multiply by 8. The converted sizes are cached in a stack array and summed.
- In the ordinary load mode (a2=0), the total byte requirement is passed to 0x8004E6F4 to obtain the SPU-side base address. The returned base is retained in the per-handle sample-memory table at 0x8006BAD8+4*handle.

The version-7 source header uses 8-byte VAG-size units. Resource 13's 32 size entries sum to 40,258 units, or 322,064 bytes, which is below the declared VAB body size 340,832 bytes; the loader's 8x conversion is consistent with the header version and byte counts.

### 22.2 Exact ProgramAttr +0x0C/+0x0E writer

After obtaining the SPU body base, 0x8004D424 loops over VAG indices i from 0 to VAG_count-1. The relevant instructions are 0x8004D738–0x8004D79C:
1. It adds the converted byte size for entry i to the running cumulative size.
2. It computes the sample boundary address as SPU_body_base + cumulative_size.
3. It shifts that address right by 3 to convert it to the SPU address unit.
4. It computes the ProgramAttr row as ProgramAttrBase + (i >> 1)*0x10.
5. If i is even, it stores the halfword at row +0x0C; if i is odd, at row +0x0E.

Thus the table is a pair-packed map of VAG sample-start addresses:
- VAG number n is 1-based in ToneAttr.
- ProgramAttr row index = (n-1) >> 1.
- Destination offset = 0x0C for odd n, 0x0E for even n.
- Value = (SPU_body_base + cumulative VAG byte size through entry n-1) >> 3.

The raw ProgramAttr +0x0C/+0x0E fields are part of the ProgAtr reserved2 dword. They are initially 0xFFFF in the original resource-13 .VH, but the loader replaces the relevant pairs with runtime SPU sample-start addresses. This supersedes §21's earlier statement that these remain 0xFFFF for the runtime SSA path.

### 22.3 Consumer mapping is now closed end-to-end

The read side in 0x80049A34:
- reads the selected ToneAttr.vag value previously staged at 0x8006BA70;
- uses (vag-1)/2 to select ProgramAttr row;
- uses vag parity to choose row +0x0C or +0x0E;
- stores the selected SPU sample-start value into the voice payload row +0x06;
- sets pending bit 0x08 for the resolved voice index.

The queue path already documented in §§15–16 consumes row +0x06. Function 0x80050524 calls 0x8004E3D4 with the voice's SSA selector; 0x8004E3D4 converts the supplied SPU address unit and writes the result at SPU voice register +0x06.

The closed data path is therefore:
VAB ToneAttr.vag -> paired ProgramAttr +0x0C/+0x0E start-address entry -> SPU queue row +0x06 -> pending bit 0x08 -> 0x8004A204 -> 0x80050524 -> 0x8004E3D4 -> SPU voice SSA.

### 22.4 Resource-13 byte validation

The actual resource-13 VAG size table at offset 0x3820 contains 32 u16 entries:
0, 718, 1410, 1566, 1952, 1928, 1266, 756, 996, 1510, 1066, 2256, 3164, 532, 2830, 850, 792, 1448, 2232, 3178, 346, 796, 718, 900, 874, 390, 98, 594, 2250, 234, 1924, 684.

For version 7 each size unit is 8 bytes. The sum is 40,258 units = 322,064 bytes. The paired body resource 14 is 340,832 bytes, leaving 18,768 bytes beyond the sum of the 32 table sizes; the loader's actual allocation request is based on the sum, not the declared whole-body size.

The mapping rule follows the loader's actual loop and is not inferred solely from the raw table. The first VAG entry has size zero; the first packed ProgramAttr slot receives the resulting initial start value, and subsequent VAG entries advance the cumulative address.

### 22.5 Updated closed/open list

Closed:
- BA70 is ToneAttr.vag (u16 +0x16), 1-based for the ProgramAttr sample-start lookup.
- 0x8004D424 computes runtime sample-start addresses from the VAG size table and allocated SPU body base.
- It writes one address per VAG into ProgramAttr reserved2 halves, paired by VAG number: odd -> +0x0C, even -> +0x0E.
- 0x80049A34 retrieves the matching address and publishes it as voice payload row +0x06.
- Queue consumer and 0x8004E3D4 commit it to SPU voice SSA +0x06.

Still open:
- The source/semantic role of ProgramAttr reserved1 byte +0x08 copied to BA5F; it remains a separate input to ToneAttr index calculation.
- The exact purpose of the 18,768 bytes not covered by the VAG size table sum in resource-14 body; the loader's requested sample allocation total is still the measured 322,064 bytes.

**Next:** trace ProgramAttr reserved1 +0x08 / BA5F separately, and inspect how the source ToneAttr/program/tone arguments are formed by the callers of the indirect VAB attribute access path. Do not reopen the now-closed VAG-to-SSA mapping.



## 23. BA64 provenance: signed index byte from a 0x36-byte runtime record (2026-12-10)

This section records the executable-level source of scratch byte 0x8006BA64. It does not assign a semantic field name to the source record.

### 23.1 Writer in 0x8004C014

The only direct code path currently traced to the absolute scratch destination 0x8006BA64 is inside 0x8004C014:

- At 0x8004C188–0x8004C1A0, the function sign-extends its first argument and calculates its record displacement:
  - `sll index,3`;
  - subtract `index`, producing 7*index;
  - shift left by 2, producing 28*index;
  - subtract `index`, producing 27*index;
  - shift left by 1, producing **54*index (0x36*index)**.
- At 0x8004C1A4–0x8004C1AC it adds that displacement to the LUI-derived base and executes `lbu` with displacement -0x4D8A. The effective source address is:
  `0x8006B260 + 0x36*index + 0x16`.
- At 0x8004C1B0–0x8004C1B4 it forms the absolute scratch address 0x8006BA64.
- At 0x8004C1C4 it calls 0x8004B2C8; the delay-slot instruction at 0x8004C1C8 is `sb`, which stores the byte just loaded from the record to [0x8006BA64].

Therefore the proven source expression is:

`BA64 = u8[0x8006B260 + 0x36*index + 0x16]`.

The stride is 0x36 (54 decimal), not 42. The arithmetic above is the instruction-level derivation; no 42-byte interpretation is supported by this sequence.

### 23.2 Record selection and related fields

The same 0x8004C014 path checks the indexed record against three caller-supplied signed halfwords before using its metadata byte:

- 0x8004C054 reads record+0x10 and compares it with argument 1.
- 0x8004C06C reads record+0x18 and compares it with argument 2.
- 0x8004C088 reads record+0x14 and compares it with argument 3.
- 0x8004C0AC reads the unsigned halfword at record+0x16 for the following ToneAttr-dependent calculation.
- The later byte load at 0x8004C1AC reads the same record offset +0x16 and stages it in BA64.

The loop caller 0x8004C210 invokes 0x8004C014 at 0x8004C288 with the loop counter as argument 0. Its loop bound is the signed count byte at 0x8006BA54. This confirms that the first argument selects successive 0x36-byte records; it does not, by itself, name the record type or the +0x16 field.

### 23.3 Use of BA64 in the ToneAttr address

In 0x80048974, scratch base register $16 is set to 0x8006BA62. The code at 0x80048AE0 loads byte +0x02, i.e. BA64, and sign-extends it with shift-left/right by 24. It separately sign-loads BA5F at 0x80048AF4, multiplies that term by 16, and adds the signed BA64 term. The resulting signed index is scaled by 0x20 and added to the ToneAttr base [0x8006BA50] at 0x80048B0C–0x80048B18.

The exact address formula remains:

`ToneAttrBase + ((s8[BA5F] * 16 + s8[BA64]) * 0x20)`.

Thus BA64 is confirmed as the signed low-order index component in the selected ToneAttr record address, and its immediate source is the +0x16 byte of the indexed 0x36-byte runtime record described above.

### 23.4 Evidence boundary and next action

**Confirmed:**
- BA64 receives the byte at `0x8006B260 + 0x36*index + 0x16` in 0x8004C014.
- The runtime record stride is 0x36 (54 bytes), derived from the exact MIPS multiply-by-54 sequence.
- 0x8004C210 supplies a zero-based loop counter as the record index and uses [0x8006BA54] as the loop bound.
- 0x80048974 sign-extends BA64 and uses it as the low-order index term in the 0x20-byte ToneAttr address calculation.

**Open:**
- The overall semantic name of the 0x36-byte cache-row structure at 0x8006B260 remains open; its producer and the role of +0x16 are resolved in §26.
- Field +0x16 is resolved in §26 as the cached zero-based ToneAttr ordinal.
- The higher-level caller contexts and supplied index arguments for all five direct calls to 0x80048974.

**Next:** trace writers/initializers of the 0x36-byte records at 0x8006B260, especially offset +0x16, then map all five callers of 0x80048974 to their argument sources. Keep the VAG-to-SSA chain in §22 closed.



## 24. BA64 is the ToneAttr zone ordinal; BA70 carries the VAG number (2026-12-10)

This section resolves the semantic origin of BA64 at the attribute-selection path. It supplements §23: §23 documents a separate cached-record reload path through 0x8004C014; this section establishes what the selected value represents when 0x8004A9E4 constructs it.

### 24.1 ToneAttr zone search in 0x8004CBA4

Function 0x8004A9E4 calls 0x8004CBA4 at 0x8004AB88. The call's first argument is sp+0x90, and the delay-slot instruction supplies the second argument as sp+0x10. The two output arrays are distinct:
- sp+0x90: selected ToneAttr ordinal list (A0);
- sp+0x10: matching ToneAttr VAG-number list (A1).

In 0x8004CBA4:
- The signed loop bound is s8[0x8006BA58] (0x8004CBB4). 0x8004A9E4 sets BA58 at 0x8004AB3C from byte +0 of the selected ProgramAttr record.
- At 0x8004CBC4, register $8 is initialized once to 0x8006BA5F. The loop does **not** advance $8. Each iteration therefore reads the same signed byte s8[BA5F] at 0x8004CBD0.
- The loop ordinal i is held in $6 and sign-extended at 0x8004CBCC–0x8004CBD4. The candidate ToneAttr index is exactly 16*s8[BA5F] + i, not 16*s8[BA5F+i] + i. The candidate address is [0x8006BA50] + index*0x20 (0x8004CBD8–0x8004CBEC).
- The input key value is also fixed for the whole scan: at 0x8004CBF4, lb $3,-5($8) reads s8[BA5A]. Since $8 stays at BA5F, this is not BA5A+i.
- The candidate is rejected only when the input key is below ToneAttr+0x06 or above ToneAttr+0x07 (0x8004CBF0–0x8004CC14). Both endpoints are inclusive.
- On a match, it copies ToneAttr+0x16 to the second output list [A1+match_count] (0x8004CC30–0x8004CC38), while it copies the current zero-based ordinal i to the first output list [A0+match_count] (0x8004CC3C).

The two arrays must not be conflated: the second result is the VAG number; the first result is the ToneAttr ordinal.

### 24.2 Copy to BA70 and BA64 by 0x8004A9E4

After the call, 0x8004A9E4 loops over the match count returned in V0:
- At 0x8004ABB8–0x8004ABC0, it loads sp+0x10+i and stores the result as a halfword at [BA70+0x13*i].
- At 0x8004ABC8–0x8004ABE4, it loads sp+0x90+i and stores that byte at [BA64+0x13*i].

Thus, for each selected zone, **BA64 receives the zero-based ToneAttr ordinal i**, while **BA70 receives ToneAttr+0x16 (the VAG-number reference)**. BA64 is not the VAG number.

### 24.3 Why the distinction matters

Function 0x80048974 sign-extends BA5F and BA64 and forms:
ToneAttrBase + ((s8[BA5F] * 16 + s8[BA64]) * 0x20).

The high component is the dense active-ProgramAttr ordinal written by the VAB loader to ProgramAttr+0x08 and copied to BA5F by 0x8004D234; the low component is the zero-based ToneAttr zone ordinal selected by 0x8004CBA4. Together they address the matching 0x20-byte ToneAttr record. The physical ProgramAttr slot index supplied as A1 to 0x80048974 is a separate value; see §28. The separate BA70 VAG number is used by the already-closed VAG-to-SSA path in §22.

Section §23 remains a distinct reload route: 0x8004C014 copies byte +0x16 of its 0x36-byte runtime record into BA64. The runtime record's producer and its relationship to the above selection cache still require tracing; do not assume that source is a raw ToneAttr record.

### 24.4 Evidence boundary and next action

**Confirmed:**
- 0x8004CBA4 scans a signed count from BA58 for one fixed input key s8[BA5A].
- It uses one fixed signed ProgramAttr-derived offset s8[BA5F] and candidate index 16*s8[BA5F]+i; BA5F is not incremented in the loop.
- The input key must fall inclusively between ToneAttr+0x06 and +0x07.
- Each match emits ToneAttr+0x16 (VAG number) and zero-based ordinal i into separate arrays.
- 0x8004A9E4 stores the VAG-number output to BA70+0x13*i and the ordinal output to BA64+0x13*i.
- BA64 is the low-order ToneAttr index component in the 0x80048974 flattened-index formula; BA70 is a different field.

**Open:**
- ProgramAttr+0x08 / BA5F is resolved in §28 as the dense ordinal among active ProgramAttr records; A1 to 0x80048974 is the physical ProgramAttr slot index, not this compact ordinal.
- The producer and complete role of the 0x36-byte cached records read by 0x8004C014 remain open.
- The five direct 0x80048974 call sites still need their per-call argument sources mapped.

**Correction:** the preceding version of §24 incorrectly described BA5F and BA5A as arrays indexed by i. The machine code holds both source pointers constant during the loop. The correct formula is 16*s8[BA5F]+i, and the fixed input key is s8[BA5A].

**Next:** trace ProgramAttr+0x08/BA5F semantics and the writers of the cached 0x36-byte records; then map each 0x80048974 caller. Do not reopen §22's closed VAG-to-SSA chain.


## 25. Direct 0x80048974 callers: argument sources and dispatch modes (2026-12-10)

A full text disassembly search finds five direct JAL sites to 0x80048974: 0x80020DB8, 0x80020E4C, 0x80020EFC, 0x80020F30 and 0x800212B8. Their argument roles are consistent with the routine body.

### 25.1 Callee argument roles

At 0x80048974:
- A0 is passed to 0x8004D234 as the VAB handle index.
- A1 is passed as the physical ProgramAttr slot index; 0x8004D234 selects ProgramAttr record base + 0x10*A1, then reads that record's +0x08 dense ordinal into BA5F.
- A2 is stored at BA64 (0x80048A28) and is the selected ToneAttr ordinal / low-order record index.
- A3 is stored at BA5A (0x80048A1C); 0x8004CBA4 compares this input key against ToneAttr+0x06/+0x07.
- Caller stack argument 5 is loaded from caller SP+0x10, saved in $23, and stored at BA5B. All five direct call sites set it to zero.
- Caller stack arguments 6 and 7 are loaded from caller SP+0x14/+0x18 into $16/$17. The routine uses them in its subsequent scaling/derived-field calculations; their semantic labels are not assigned here.

This makes the first four arguments concrete: handle slot, ProgramAttr index, ToneAttr ordinal, and key byte. It does not infer a semantic name for the two trailing scalar arguments.

### 25.2 Call site 0x80020DB8

Wrapper 0x80020D38, branch when [0x8006659E] == 0 and selector A0 < 0x18:
- A0 = halfword [0x8006659C] (handle slot).
- A1/A2 = bytes at [0x8005AA5C + 2*selector] and +1.
- A3 = 0x3C.
- stack arg5 = 0; stack args 6/7 = sign-extended wrapper inputs A1/A2.

The wrapper is called directly at 0x8001BE28 and 0x8001C140. Both call sites pass selector in A0 and -1/-1 in wrapper A1/A2. The selector at 0x8001BE28 is the value prepared in $23 at 0x8001BDEC; the equivalent $23 path is used at 0x8001C140.

### 25.3 Call site 0x80020E4C

The same wrapper 0x80020D38 has a second branch when [0x8006659E] == 1 and selector A0 < 0x22:
- A0 = [0x8006659C].
- A1/A2 = bytes from [0x8005AA8C + 2*selector] and +1.
- A3 = byte [0x8005AAF4 + selector].
- stack arg5 = 0.
- stack args 6/7 = sign-extended wrapper inputs. If either is -1, the wrapper replaces that input with byte [0x8005AAD0 + selector] before the call.

The two direct incoming calls to the wrapper remain 0x8001BE28 and 0x8001C140; this second call site is a mode-dependent branch within it.

### 25.4 Call sites 0x80020EFC and 0x80020F30

Wrapper 0x80020E78 reaches these only in mode [0x8006659E] == 0:
- At 0x80020EFC, it requires selector A0 < 7; A0 = [0x8006659C], A1/A2 = bytes from [0x8005AB18 + 2*selector] and +1, A3 = 0x3C, stack arg5 = 0, and stack args 6/7 are sign-extended wrapper A1/A2.
- At 0x80020F30, a second attribute lookup is performed only when the wrapper selector equals 3. A0 = [0x8006659C], A1 = 0x17, A2 = 1, A3 = 0x3C, stack arg5 = 0, and stack args 6/7 are the same sign-extended wrapper A1/A2.

The boot EXE itself contains no direct JAL or literal 32-bit pointer to 0x80020E78. A later census of the code-bearing overlays found two direct JAL sites, documented in §30. Their code-level argument sources are now known; the runtime entry/reachability boundaries are kept separate there.

### 25.5 Call site 0x800212B8

Wrapper 0x8002124C calls 0x80048974 when selector A0 < 8:
- A0 = halfword [0x800665B0] (handle slot).
- A1/A2 = bytes from [0x8005AB68 + 2*selector] and +1.
- A3 = byte [0x8005AB7C + selector].
- stack arg5 = 0.
- stack args 6/7 both equal the selected value in $8: wrapper A1 unless it is -1, in which case $8 is loaded from [0x8005AB88 + selector].

This wrapper has numerous direct callers; examples include 0x8001A63C (selector 5, input -1), 0x8001ACC0 (selector 0, input -1), 0x8001AD94 (selector 2, input -1) and 0x8001B070 (selector 0, input -1). The caller-specific table values are fixed bytes in the loaded EXE image; their exact byte contents and file offsets are recorded in §27.

### 25.6 Confirmed / inferred / open

**Confirmed:**
- There are five direct JAL sites to 0x80048974 in the executable.
- The argument roles are handle slot, physical ProgramAttr slot index, ToneAttr ordinal, input key, followed by three stack arguments.
- Every call site supplies zero as stack argument 5.
- The exact constant and table-derived sources for A1/A2/A3 and the conditional paths are listed above.

**Inferred, not named:** the two stack scalars are additional runtime controls consumed by 0x80048974; their source values are traced, but their high-level meaning is not.

**Open:**
- The incoming dispatch path for wrapper 0x80020E78.
- Semantic names and initialization sources for the runtime lookup tables at 0x8005AA5C, 0x8005AA8C, 0x8005AAF4, 0x8005AAD0, 0x8005AB18, 0x8005AB68, 0x8005AB7C and 0x8005AB88.
- The semantic meaning of stack arguments 6/7.

**Next:** the 0x36-byte row producer and +0x16 field are resolved in §26; ProgramAttr+0x08 is resolved in §28. Continue with lookup-table initializers and runtime values. Keep §§21–22's VAG header/sample-start/SSA mapping closed.


## 26. 0x8004A9E4 produces the 0x36-byte cache rows; row+0x16 is ToneAttr ordinal (2026-12-10)

This closes the producer/consumer path first recorded in §23 without assigning an unsupported overall type name to the row structure.

### 26.1 Selected ordinal in the per-zone temporary descriptor

After 0x8004CBA4 returns parallel lists, 0x8004A9E4 iterates the match count:
- The temporary descriptor pointer $16 is initialized to BA5D at 0x8004AAF8 and incremented by 0x13 at 0x8004ABA0 before each match is materialized.
- At 0x8004ABC8 it loads the ordinal from sp+0x90+i; at 0x8004ABE4 it stores that byte at -0x0C($16). For the first result, $16 is BA70, so the destination is BA64. For later results, it is BA64+0x13*i.
- Separately, at 0x8004ABB8–0x8004ABC0 it loads the VAG-number list from sp+0x10+i and stores a halfword at 0($16), i.e. BA70+0x13*i.

Therefore the temporary result descriptor carries two non-interchangeable values: zone ordinal at descriptor-0x0C and VAG number at descriptor+0.

### 26.2 Runtime cache-row allocation and field write

For each result, 0x8004A9E4 calls 0x800497A4 at 0x8004AC54. The returned $2 value is stored as a halfword at 2($16) by the delay-slot instruction at 0x8004AC58. That value is then used as the row index in the repeated 54-byte row-address calculation:
- 0x8004AC78–0x8004AC88 calculates 54*index.
- Other stores in 0x8004AC98–0x8004AE84 populate fields in the row at base 0x8006B260 + 0x36*index.
- At 0x8004AE00, the code loads a byte from -0x0C($16), which is the saved zone ordinal at BA64+0x13*i, and sign-extends it.
- At 0x8004AE04–0x8004AE20 it independently calculates 54*index.
- At 0x8004AE2C it stores the sign-extended ordinal as a halfword at row offset +0x16. The effective destination is exactly 0x8006B260 + 0x36*index + 0x16.

Thus the field read by 0x8004C014 in §23 is written by 0x8004A9E4 and is a cached ToneAttr zone ordinal, not a VAG reference.

### 26.3 Consumer closes the round trip

Function 0x8004C014 receives the row index as argument 0, searches the 0x36-byte rows using halfword values at +0x10, +0x18 and +0x14 against arguments 1–3, then loads the byte at +0x16 and writes it to BA64. The loop in 0x8004C210 supplies row indices and uses the signed row-count byte BA54 as its bound.

The resulting proven chain is:

1. 0x8004CBA4 selects a ToneAttr zone and emits its ordinal i separately from ToneAttr.vag.
2. 0x8004A9E4 stores i at BA64+0x13*i and the VAG number at BA70+0x13*i.
3. 0x8004A9E4 writes the same i as a halfword to cache-row +0x16 at 0x8006B260 + 0x36*index.
4. 0x8004C014 reloads row+0x16 into BA64 after matching the row's three halfword selector fields.

This resolves the apparent discrepancy in §23: its source is a runtime cache row, but the cached byte's meaning is the selected ToneAttr ordinal. It does not make the entire 0x36-byte structure a ToneAttr record.

### 26.4 Confirmed / open

**Confirmed:**
- Writer of the 0x36-byte cache rows: 0x8004A9E4.
- Row stride: 0x36.
- Writer of row+0x16: 0x8004AE2C; source: descriptor-0x0C, i.e. BA64+0x13*match.
- row+0x16 is stored as a halfword and consumed by 0x8004C014 as a byte.
- Semantics: cached zero-based ToneAttr zone ordinal.
- VAG number remains separate at BA70 and continues to feed the VAG-to-SSA chain in §22.

**Open:**
- Overall semantic name/layout of the 0x36-byte cache row beyond the identified selectors and ToneAttr ordinal field.
- Semantic names and initialization paths for the runtime lookup tables used by the five 0x80048974 callers.
- The full semantic layout of the 0x36-byte cache rows beyond the fields resolved in §26.

**Next:** trace the initializers/data sources for the lookup tables and validate the legal values/meaning of ProgramAttr+0x08 against all active VAB program records. Do not reopen the now-closed BA64/BA70 distinction or VAG-to-SSA chain.


## 27. Address correction: attribute lookup tables are static EXE bytes at 0x8005AAxx (2026-12-10)

The previous version of this section incorrectly treated the wrapper lookup addresses from §25 as 0x8006AAxx runtime addresses inside the callback-table clear range. That conclusion omitted the signed 16-bit immediate semantics of MIPS ADDIU. It is withdrawn and superseded here.

### 27.1 Effective address calculation

The wrapper instructions use LUI 0x8006 followed by ADDIU with an immediate whose high bit is set. ADDIU sign-extends that immediate before adding it. For example:

- 0x80020D7C: LUI $3,0x8006 -> 0x80060000.
- 0x80020D80: ADDIU $3,$3,0xAA5C, encoded immediate 0xAA5C = -0x55A4 signed.
- Effective address: 0x80060000 - 0x55A4 = **0x8005AA5C**, not 0x8006AA5C.

The same applies to every table base used by the five-call-site wrapper paths in §25:

| Effective VMA | ADDIU signed displacement | PS-X EXE file offset |
|---:|---:|---:|
| 0x8005AA5C | -0x55A4 | 0x4B25C |
| 0x8005AA8C | -0x5574 | 0x4B28C |
| 0x8005AAD0 | -0x5530 | 0x4B2D0 |
| 0x8005AAF4 | -0x550C | 0x4B2F4 |
| 0x8005AB18 | -0x54E8 | 0x4B318 |
| 0x8005AB68 | -0x5498 | 0x4B368 |
| 0x8005AB7C | -0x5484 | 0x4B37C |
| 0x8005AB88 | -0x5478 | 0x4B388 |

The loaded PS-X EXE image begins at VMA 0x80010000 with text size 0x54000, ending at 0x80064000. All addresses in this table lie inside that loaded image. The file-offset conversion used here is 0x800 + (VMA - 0x80010000).

### 27.2 Exact static bytes consumed by the wrappers

The wrapper bounds establish these read lengths:
- 0x80020D38 mode 0: 0x18 selectors, reading 24 pairs from 0x8005AA5C (48 bytes).
- 0x80020D38 mode 1: 0x22 selectors, reading 34 pairs from 0x8005AA8C (68 bytes); fallback bytes from 0x8005AAD0 and key bytes from 0x8005AAF4.
- 0x80020E78 mode 0: 7 pairs from 0x8005AB18 (14 bytes).
- 0x8002124C: 8 pairs from 0x8005AB68 (16 bytes), key bytes from 0x8005AB7C and fallback bytes from 0x8005AB88.

Raw pair values are shown as (A1 physical ProgramAttr slot, A2 ToneAttr ordinal):

- 0x8005AA5C, 24 pairs:
  (0,0), (0,1), (1,0), (2,0), (3,0), (4,0), (5,0), (6,0),
  (8,0), (9,0), (10,0), (11,0), (11,1), (13,0), (13,1), (13,2),
  (13,3), (14,0), (16,0), (17,0), (18,0), (19,0), (20,0), (27,0).

- 0x8005AA8C, 34 pairs:
  (0,0), (0,1), (0,2), (1,0), (1,1), (2,0), (2,1), (2,2), (2,3),
  (2,4), (3,0), (3,1), (4,0), (4,1), (4,2), (5,0), (5,0), (6,0),
  (6,0), (7,0), (8,0), (9,0), (10,0), (11,0), (12,0), (3,0),
  (5,0), (8,0), (11,1), (3,1), (3,0), (13,0), (14,0), (15,0).

- 0x8005AAD0, 34 fallback bytes:
  72 72 72 7F 7F 7F 7F 7F 7F 7F 5C 7F 5F 5F 7F 57 20 57 7F 60 7F 7F 48 7F 58 64 6E 7F 7F 48 2E 7F 72 72.
- 0x8005AAF4, 34 key bytes:
  3C repeated for selectors 0..24, then 28 32 28 28 3C 3C 3C 3C 3C.
- 0x8005AB18, 7 pairs:
  (15,0), (21,0), (22,0), (23,0), (24,0), (25,0), (26,0).
- 0x8005AB68, 8 pairs:
  (0,0), (0,1), (1,0), (2,0), (3,0), (3,0), (4,0), (4,1).
- 0x8005AB7C, 8 key bytes: 41 3C 3C 3C 3C 3A 3C 3C.
- 0x8005AB88, 8 fallback bytes: 50 48 30 3C 32 28 50 50.

The bytes are read directly by the wrapper instructions described in §25. This section records their values and call-argument role; it does not infer a higher-level name for every selector row or fallback byte.

### 27.3 The separate runtime callback table really is at 0x8006AA48

There is a different address calculation for the callback table:

- At 0x80044990, LUI $3,0x8007 forms 0x80070000.
- At 0x80044994, ADDIU $3,$3,-0x55B8 yields **0x8006AA48**.
- 0x80044904's initialization clears 32 rows x 0x40 bytes in [0x8006AA48,0x8006B248).
- 0x80045640 uses that same base as [0x8006AA48 + 0x40*A0 + 4*A1], loading a dword callback pointer and invoking it with JALR if nonzero.

This callback dispatch area is a separate runtime RAM table. It is not the storage for any of the wrapper lookup arrays at 0x8005AAxx.

### 27.4 Corrected evidence boundary

**Confirmed:**
- All eight wrapper lookup bases from §25 are 0x8005AAxx static EXE-image addresses after correct ADDIU sign extension.
- Their exact file offsets and values are listed in §27.1–§27.2.
- The 0x8006AA48..0x8006B248 interval is separately cleared and read as a 32x16 callback-pointer table by 0x80044904/0x80045640.
- The previous claim that the §25 lookup arrays were cleared at initialization, or needed post-init repopulation, was false and is withdrawn.

**Open:**
- High-level semantic names for each selector group and the meaning of its fallback scalar/key values beyond their machine-code argument roles.
- The dispatch source that reaches wrapper 0x80020E78 remains open as noted in §25.

**Next:** use the now-confirmed static selector pairs to cross-check active physical ProgramAttr slots and ToneAttr ordinals against each VAB header loaded by the relevant wrapper paths. Do not search for a runtime initializer for 0x8005AAxx; those values are already present in the EXE image. Keep the separate callback table and the closed VAG-to-SSA chain distinct.


## 28. ProgramAttr+0x08 is loader-generated compact active-program ordinal (2026-12-10)

This section resolves the BA5F source and corrects the A1 argument label in §25. The critical distinction is between a physical ProgramAttr slot and the compact ordinal stored inside that slot.

### 28.1 VAB slot capacity selected by the loader

Function 0x8004D424 validates the VAB signature and derives a ProgramAttr slot capacity:
- 0x8004D578–0x8004D5A4 checks the low magic byte 0x70, then tests header word +0x04 against 5.
- For standard VAB magic 0x70 with version word >=5, it sets capacity 0x80 (128 slots) at 0x8004D59C.
- For version <5, or the alternate path that does not match the standard magic byte, the capacity is 0x40 (64 slots).
- The capacity is stored in halfword 0x8006BA42. Header nPrograms at +0x12 is checked against this capacity at 0x8004D5A8–0x8004D5BC.

All three raw VAB headers found in the supplied EPICA.BIN (resources 11, 13 and 420) have version word 7, so this path chooses 128 ProgramAttr slots.

### 28.2 Dense ordinal written at ProgramAttr+0x08

At 0x8004D5C0, $18 is set to ProgramAttrBase. The loader then:
- initializes physical slot counter $5 to zero at 0x8004D5E0;
- initializes compact active-program counter $16 to zero in the delay slot at 0x8004D5E8;
- copies capacity to $6 and scans one 16-byte ProgramAttr slot at a time (pointer $3 advances by 0x10 at 0x8004D614);
- reads the slot's byte +0x00 at 0x8004D5F4;
- the conditional branch at 0x8004D5FC is BEQZ, and the instruction at 0x8004D600 is its delay slot. The SW at +0x08 therefore executes for every physical slot, whether +0x00 is zero or nonzero;
- if +0x00 is nonzero, control falls through to 0x8004D604 and increments the compact ordinal;
- if +0x00 is zero, the branch skips that increment, but the delay-slot SW has still written the current compact ordinal to this empty slot.

For active slots, the stored value follows physical order but is compact: first nonempty ProgramAttr record receives ordinal 0, second receives 1, and so on. Empty slots are also written, but receive the current counter value without advancing it; their +0x08 bytes are not meaningful program ordinals and can duplicate the next active slot's ordinal. For example, an empty slot 7 and active slot 8 in resource 420 both receive 7.

The same function computes ToneAttrBase as ProgramAttrBase + capacity*0x10 at 0x8004D5D8–0x8004D5DC and stores that pointer by VAB handle at 0x8004D620–0x8004D634. For the 128-slot VAB path, the ToneAttr table begins 0x800 bytes after ProgramAttrBase.

### 28.3 BA5F copy and corrected 0x80048974 argument roles

Function 0x8004D234 has the following dataflow:
- A0 is the VAB handle slot; it is validated against 16 at 0x8004D238–0x8004D240.
- A1 is sign-extended as a ProgramAttr physical slot index. It is checked against the selected VAB capacity at 0x8004D268–0x8004D27C.
- The selected ProgramAttr record address is ProgramAttrBase + 0x10*A1.
- At 0x8004D2E0 it loads byte +0x08 from that selected record; at 0x8004D2E8 it stores the byte to scratch BA5F (0x8006BA5F).

The exact chain is:

A1 (physical ProgramAttr slot) -> ProgramAttrBase + 0x10*A1 -> u32[record+0x08] -> low byte BA5F

The loader's dense ordinal is the value in that +0x08 word. The byte is later sign-extended in 0x8004CBA4 and 0x80048974, then combined with the selected ToneAttr ordinal:

ToneAttr index = 16 * denseProgramOrdinal + toneOrdinal

ToneAttr record = ToneAttrBase + ToneAttrIndex * 0x20.

Thus A1 in §25 must not be called a dense program ordinal: it selects the physical ProgramAttr slot. BA5F is the loader-generated dense ordinal. BA64 is the zero-based ToneAttr zone ordinal; BA70 remains the distinct VAG number.

### 28.4 Raw VAB cross-check against the supplied EPICA.BIN

The EPICA.BIN directory contains exactly three raw resources whose first four bytes are the VAB magic sequence 70 42 41 56: IDs 11, 13 and 420. Parsing their 128 16-byte ProgramAttr slots gives:

| Resource | Header nPrograms (+0x12) | Nonzero ProgramAttr +0 count | Active physical slots |
|---:|---:|---:|---|
| 11 | 5 | 5 | 0–4 |
| 13 | 24 | 24 | 0–23 |
| 420 | 26 | 26 | 0–6, 8–11, 13–27 |

In all active records of all three raw headers, dword ProgramAttr+0x08 is FFFFFFFF before loading. The loader therefore replaces the disk placeholder with a valid dense ordinal at runtime.

Resource 420 also proves why physical slot and dense ordinal cannot be conflated: physical slot 8 is the eighth active entry but receives dense ordinal 7; physical slot 13 receives ordinal 11; physical slot 27 receives ordinal 25. Empty slots are also written by the branch delay slot: slot 7 receives the current ordinal 7, and slot 12 receives 11, duplicating the next active slot's ordinal. This matches the loader's write-every-slot / increment-only-on-active algorithm.

This raw-data validation is bounded to the three VAB headers embedded as direct raw resources in the supplied EPICA.BIN. It is independent of, and does not assume, the run-time contents of other dynamically loaded VABs.

### 28.5 Confirmed / open

**Confirmed:**
- ProgramAttr capacity is 64 slots for the legacy path and 128 for the standard VAB magic/version>=5 path.
- Loader 0x8004D424 rewrites the +0x08 dword for each nonempty ProgramAttr slot with a zero-based compact active-record ordinal.
- 0x8004D234 A1 is a physical ProgramAttr slot index; it reads that slot's +0x08 word and copies the low byte to BA5F.
- BA5F is therefore the dense active-ProgramAttr ordinal used as the high component of the ToneAttr table index.
- BA64 is the ToneAttr zone ordinal; BA70 is the VAG number. Their roles remain separate.

**Open:**
- Exact semantic labels and producer phases for the byte/halfword lookup views inside [0x8006AA48,0x8006B248), and whether their storage overlaps the callback table view found in §27.
- The purpose of handler-slot-10's a2 threshold and its ADSR2 addend 0/2, which is a separate question from BA5F.

**Correction to §§21, 24, 25 and 27:** earlier notes treated raw ProgramAttr+0x08 = FFFFFFFF as evidence that BA5F remained an unexplained signed reserved byte, and used “ProgramAttr ordinal” as shorthand for A1. That was incomplete. Raw +0x08 is a load-time placeholder; the VAB loader overwrites it with the dense ordinal. A1 is the physical slot, and BA5F is the compact ordinal. The corrected argument and index semantics above supersede those earlier provisional labels.

**Next:** trace post-initialization writers for the runtime lookup views and determine their field layout. Do not reopen the now-resolved BA5F/BA64/BA70 relationship or the closed VAG-to-SSA chain.


## 29. Static selector families mapped to their actual VAB handles and resources (2026-12-10)

This section closes the resource/handle identity for all four selector-pair families from §27. It also checks the pairs against the actual raw ProgramAttr and ToneAttr regions in EPICA.BIN.

### 29.1 Handle at 0x8006659C: mode selects VAB resources 420/421 or 13/14

Function 0x80020C50 receives its mode in A0. When the saved mode at 0x8006659E differs, it allocates/reuses the two I/O buffers, loads a header resource and a body resource through 0x8001479C, then opens the VAB through 0x80013C58 with requested slot -1 (automatic handle allocation).

The mode branches are explicit:
- Mode 0 at 0x80020CBC–0x80020CC0 selects header resource ID 0x1A4 (420) and body resource ID 0x1A5 (421).
- Mode 1 at 0x80020CD0–0x80020CD4 selects header resource ID 0x0D (13) and body resource ID 0x0E (14).
- The returned VAB handle is written to halfword 0x8006659C at 0x80020D08; the selected mode is written to 0x8006659E at 0x80020D10.

The two executable callers constrain the actual uses:
- 0x8001759C calls 0x80020C50 with A0=1, selecting VAB 13/14.
- 0x8002790C calls 0x80020C50 with A0=0, selecting VAB 420/421.

Therefore the wrappers reading [0x8006659C] use the VAB selected by this mode state; this is not inferred from the selector contents.

### 29.2 Independent startup handle at 0x800665B0: VAB resources 11/12

The startup routine beginning at 0x80016E6C creates the other handle used by 0x8002124C:
- At 0x80017008 it calls 0x8001479C with resource ID 11 in the delay slot and destination buffer [0x800665A4].
- At 0x80017018 it loads resource ID 12 into the separate body buffer.
- At 0x80017028 it calls 0x80013C58 with the two buffers and requested VAB slot -1.
- The returned handle is stored to 0x800665B0 at 0x80017038.

A whole-executable reference search finds one writer to 0x800665B0 (0x80017038) and one reader (0x800212A8). The 0x8002124C wrapper therefore always addresses the VAB opened from resources 11/12.

### 29.3 Selector-family to VAB mapping

Combining the wrapper handle reads in §25 with the loader calls above gives the concrete map:

| Static pair base | Pair count | Wrapper/direct caller | Handle global | Loaded VAB header/body |
|---:|---:|---|---:|---|
| 0x8005AA5C | 24 | 0x80020D38 / JAL 0x80020DB8, mode 0 | 0x8006659C | 420 / 421 |
| 0x8005AA8C | 34 | 0x80020D38 / JAL 0x80020E4C, mode 1 | 0x8006659C | 13 / 14 |
| 0x8005AB18 | 7 | 0x80020E78 / JAL 0x80020EFC, mode 0 | 0x8006659C | 420 / 421 |
| 0x8005AB68 | 8 | 0x8002124C / JAL 0x800212B8 | 0x800665B0 | 11 / 12 |

For the special second call at 0x80020F30, the wrapper still uses handle 0x8006659C in mode 0, with physical ProgramAttr slot 0x17 and ToneAttr ordinal 1.

### 29.4 ToneAttr table extent and VAG-size-table boundary

The VAB loader at 0x8004D424 uses the selected 128-slot capacity to place ToneAttrBase immediately after the 128 physical ProgramAttr records:
- ProgramAttrBase = VAB header + 0x20.
- ProgramAttr capacity = 0x80 slots, each 0x10 bytes.
- ToneAttrBase = ProgramAttrBase + 0x800 = VAB file offset 0x820.

At 0x8004D638–0x8004D648, the loader reads header nPrograms (+0x12), shifts it left by 9 (multiplies by 0x200), and adds that extent to ToneAttrBase. This gives the following reserved ToneAttr-area lengths and VAG-size-table positions in the three raw VABs:

| Resource | nPrograms | Reserved ToneAttr slots (nPrograms × 16) | ToneAttr-area bytes | VAG-size table file offset |
|---:|---:|---:|---:|---:|
| 11 | 5 | 80 | 0x0A00 | 0x1220 |
| 13 | 24 | 384 | 0x3000 | 0x3820 |
| 420 | 26 | 416 | 0x3400 | 0x3C20 |

These offsets are computed from 0x820 + nPrograms*0x200 and match the resource layout: the raw resource lengths are 0x1420, 0x3A20 and 0x3E20 respectively. The header nTones field (+0x14) is a separate count (8, 40 and 32); it is not the reserved slot-area extent used by this loader calculation.

### 29.5 Pair-to-record validation against the raw VABs

For each pair (physical ProgramAttr slot p, local ToneAttr ordinal t), calculate the ProgramAttr dense ordinal by scanning physical slots in order and incrementing only when ProgramAttr+0 is nonzero. The ToneAttr record index is then 16*dense(p)+t, not 16*p+t. Its raw file position is 0x820 + 0x20*(16*dense(p)+t).

The validation results are:
- 0x8005AA5C against resource 420: all 24 rows select active ProgramAttr slots, t is below the slot's declared tone count, and the addressed ToneAttr records are populated. The last row uses physical slot 27, whose dense ordinal is 25; it selects ToneAttr record 400 at file offset 0x3A20, with VAG reference 25.
- 0x8005AB18 against resource 420: all 7 rows select active ProgramAttr slots and populated, in-range ToneAttr records.
- 0x8005AB68 against resource 11: all 8 rows select active ProgramAttr slots and populated, in-range ToneAttr records.
- 0x8005AA8C against resource 13: all ProgramAttr physical slots referenced by the 34 rows are active. One row is exceptional: selector 28 is pair (11,1), while ProgramAttr slot 11 declares one ToneAttr. This pair addresses dense-program group 11, ToneAttr ordinal 1 (record 177, file offset 0x1E40). The record has key bounds +0x06/+0x07 = 0/0 and VAG reference +0x16 = 0. The regular tone 0 of the same program is record 176 (file offset 0x1E20), key bounds 0/0x78 and VAG reference 12.

The selector-28 row is therefore a real, in-bounds reserved ToneAttr slot but not a declared active tone: the routine's VAG-reference check skips the subsequent 0x800497A4 allocation path when +0x16 is zero. It may be a deliberate silent/dummy mapping or an unreachable stale selector. The binary alone does not distinguish those explanations, so reachability remains open.

### 29.6 Confirmed / open

**Confirmed:**
- Handle 0x8006659C is opened from 420/421 in mode 0 and 13/14 in mode 1.
- Handle 0x800665B0 is opened from 11/12 at startup and has one writer and one reader.
- All four static selector-pair families are now associated with their actual VAB headers/bodies.
- ToneAttrBase is at VAB file offset 0x820; reserved ToneAttr area is nPrograms*0x200 bytes; the loader computes the VAG-size-table boundary accordingly.
- The three pair families for resources 420 and 11 validate against active ProgramAttr slots and populated ToneAttr records.
- One pair in the resource-13 family (selector 28 = 11/1) targets a reserved zero-VAG ToneAttr slot outside the declared one-tone count.

**Open:**
- Whether selector 28 is reachable in mode 1 or is a deliberate silent/dummy selector.
- High-level names for the selector groups and fallback bytes beyond their exact call arguments.
- Two overlay JAL sites to wrapper 0x80020E78 are documented in §30. Resource 3's branch is locally unreachable because its selector variable remains zero; resource 0's containing function has no identified direct/pointer caller, so outer reachability remains open.

**Next:** trace the value that reaches the selector argument at the two callers of 0x80020D38 and the selector input to 0x80020E78; specifically establish selector-28 reachability. Keep the four VAB resource mappings, BA5F/BA64/BA70, and VAG-to-SSA chain closed unless new contradictory machine-code evidence appears.


## 30. Overlay callers of DSE sound wrappers and the first reachable 0x20E78 paths (2026-12-10)

Previous callsite audits covered only the base PS-X EXE. A complete aligned JAL scan of the four extracted overlay code resources (EPICA IDs 0–3) adds direct callers in overlay code.

### 30.1 Direct-JAL census across base EXE and overlays

Direct calls to 0x80020D38:
- Base EXE: 0x8001BE28, 0x8001C140 (two sites, already traced).
- EPICA resource 0: 0x80079ECC, 0x8008836C (two sites).
- EPICA resource 1: 0x800708E0, 0x800712B8, 0x800840E4, 0x80084B5C, 0x8008570C, 0x800858C0, 0x80085BD0, 0x8009354C, 0x800935C8, 0x800936D0, 0x800937A0, 0x80094824, 0x80094B3C (13 sites).
- EPICA resource 2: no direct site.
- EPICA resource 3: 0x80075B0C, 0x8007B978, 0x8008007C (three sites).

Total: 20 direct JAL sites to 0x80020D38 in the base EXE plus the four extracted overlays.

Direct calls to 0x80020E78:
- Base EXE: none found.
- EPICA resource 0: 0x800883E4.
- EPICA resource 1 and 2: none found.
- EPICA resource 3: 0x80075B20.

Thus 0x80020E78 is not an unreferenced helper: there are two direct overlay JALs. This establishes code-level reachability into its wrapper, but not that either branch is reached for a particular runtime input.

### 30.2 Resource-0 cursor-driven sound records

The two adjacent resource-0 helpers use a runtime object pointer loaded from word [0x8008FC8C]. The event cursor is the halfword at object+0x8000+0x6B52.

At 0x8008836C:
- A0, A1 and A2 are bytes at object+cursor+0xEB65, +0xEB67 and +0xEB68, respectively.
- It calls 0x80020D38, then advances the cursor by 5 at 0x8008837C–0x80088380.

At 0x800883E4:
- It reads the same three byte positions from the current cursor and calls 0x80020E78.
- It then reads a fourth byte at object+cursor+0xEB69, uses it as an index into a pointer table at object+0x18B6C, and stores the returned value from 0x80020E78 at that pointer slot (0x800883EC–0x80088414).
- It advances the cursor by 6 at 0x80088420–0x80088424.

The neighboring calls therefore share a cursor-indexed record layout but use distinct wrapper paths and record lengths (5 versus 6 bytes). The bytes are runtime-object data; their individual values and producer are not named by this caller trace.

### 30.3 Resource-3 split between DSE event-index families

At 0x80075B00, resource-3 code compares signed halfword [SP+0x9C] against 0x18:
- If it is below 0x18, 0x80075B0C calls 0x80020D38 with that value unchanged.
- Otherwise, it subtracts 0x18 at 0x80075B1C and calls 0x80020E78 at 0x80075B20.
- Both calls pass A1=A2=0x7F (the move in the delay slot at 0x80075B24).
- Since 0x80020E78 itself accepts only selector values 0..6, its caller-side input for the second branch must be 0x18..0x1E inclusive. The call site therefore implements a distinct selector band mapped to 0..6.

The containing function begins at 0x8007557C. It initializes [SP+0x9C] to zero at 0x80075690. The subsequent path to the comparison is confirmed, but whether any later operation or indirect callback writes a nonzero value into that stack slot is not yet established. Do not mark the 0x18..0x1E branch as runtime-reached solely from the presence of the direct JAL.

### 30.4 Confirmed / open

**Confirmed:**
- There are 20 direct JAL call sites to 0x80020D38 across the base EXE and overlays 0, 1 and 3.
- There are two direct overlay JAL call sites to 0x80020E78: resource-0 0x800883E4 and resource-3 0x80075B20.
- Resource-0 call 0x800883E4 takes a three-byte selector/parameter tuple from a cursor-indexed object record, reads a fourth table-index byte, stores the returned value in a pointer table, and advances the cursor by six.
- Resource-3 call 0x80075B20 is selected by a signed input value at least 0x18; it maps the value down by 0x18 and calls wrapper selector 0..6, with A1/A2=0x7F.

**Open:**
- The semantic names and runtime contents of resource-0 cursor bytes +0xEB65..+0xEB69 and pointer table +0x18B6C; their resource-load producer is traced in §31.
- Whether resource-3 function 0x8007557C ever changes its initialized local [SP+0x9C] before the 0x18 threshold check.
- The other overlay event-index producers and whether any path sends selector 28 to 0x80020D38 while DSE mode 1 is active.

**Next:** resource-0 cursor-record loading is traced in §31; the resource-3 [SP+0x9C]>=0x18 route is locally unreachable in its containing function (see the newer overlay caller audit in HANDOFF). Continue with resource-1 0x80020D38 selector/mode sources and global selector-28 reachability. Keep §§21–22's closed VAG-to-SSA chain fixed.


## 31. Resource-0 cursor buffer is copied from an indexed EPICA payload (2026-12-10)

This section closes the producer path for the cursor stream read by the resource-0 calls at 0x8008836C and 0x800883E4. The semantic names of individual event bytes, the runtime selector chosen by the constructor and the source of each runtime event remain separate open questions.

### 31.1 Runtime object allocation and cursor address

The resource-0 constructor begins at 0x800811E8:
- It preserves constructor argument A0 in $21 (0x800811E8), so the argument is retained as the selector/index passed to the loader later.
- It requests a 0x18BBC-byte object from 0x80081F78 at 0x80081218, passing allocator descriptor 0x8007C8D0.
- The allocator checks the 32-entry table at 0x8008FC90 and allocates through 0x80013418 when a free entry is available.
- It clears the returned object with 0x800300F0 (length 0x18BBC) at 0x80081230; the delay-slot store at 0x80081234 installs the pointer in [0x8008FC8C]. Call this object pointer G.

The event cursor used by the reader is the halfword at G+0xEB52: the caller forms G+0x8000 and reads halfword +0x6B52. The first-partition destination is G+0xEB64. Therefore the event tuple addresses read by 0x80088398 are G+0xEB64+cursor+1/+3/+4/+5:
- selector byte: G+0xEB65+cursor;
- argument byte 1: G+0xEB67+cursor;
- argument byte 2: G+0xEB68+cursor;
- result-slot index: G+0xEB69+cursor.

Function 0x80088398 passes the first three values to 0x80020E78, uses the fourth to select a pointer slot in G+0x18B6C, stores the returned value there, then advances the cursor by six. The adjacent 0x8008836C event reader calls 0x80020D38 and advances the same cursor by five.

### 31.2 Selector-to-resource lookup and load mode

The constructor calls 0x8008173C at 0x800812DC with the original constructor selector/index in A0. The loader:
- allocates a 0x61000-byte work buffer through 0x80013418 (A0=0x61000, descriptor 0x8007C8F0);
- if the selector is not -1, reads a signed mode byte from 0x8008F064+selector;
- reads a signed halfword resource ID from 0x8008EF64+2*selector;
- mode byte 0 calls raw resource loader 0x8001479C; nonzero calls compressed resource loader 0x800148FC;
- passes the resulting work-buffer pointer to 0x80081854 at 0x800817D0.

For selector -1, 0x8008173C uses the separate built-in descriptor at 0x8007C8F8 via helper 0x80015A98, then calls the same 0x80081854 parser. After that, it loads additional built-in sections using descriptors at 0x8007C914, 0x8007C93C and 0x8007C964 to G+0x1BC, G+0xEB64 and G+0xF764. This is a separate built-in/default path, not a row in the indexed resource table.

The two selector tables are embedded in the resource-0 ELF PT_LOAD segment:
- ID table base 0x8008EF64, ELF file offset 0x241AC; entries are read as signed BE16 halfwords.
- mode table base 0x8008F064, ELF file offset 0x242AC; entries are signed bytes (zero=raw, nonzero=compressed).
- The first six entries are: index0→RID0x1E2/mode1; index1→RID0x1E1/mode1; index2→RID0x1E4/mode1; index3→RID0x1E3/mode1; index4→RID0x1E6/mode0; index5→RID0x1E5/mode1.
- The values are big-endian in the MIPS overlay image. The lookup tables are not part of the base EXE and are not the runtime callback table at 0x8006AA48.

### 31.3 Four-offset partition parser and destination ownership

Function 0x80081854 interprets the loaded work buffer as a block with four leading dword offsets. It uses byte-copy helper 0x800300B0:
- source interval [buffer+offset0, buffer+offset1) → G+0xEB64;
- [buffer+offset1, buffer+offset2) → G+0xF764;
- [buffer+offset2, buffer+offset3) → G+0x1BC.

It then treats buffer+offset3 as a nested descriptor. This is a separate destination object: pointer H is loaded from [0x8008FC78], not [0x8008FC8C]. It copies:
- nested interval [nested+offset0, nested+offset1) → H+0xD9D4;
- nested interval [nested+offset2, nested+offset3) → H+0xC8.

Between those copies it calls 0x80013560 on the nested interval beginning at nested+offset1. It then invokes helper 0x80081100 on H+0xD8D8. Do not merge H's nested-section destinations with G's first three partitions.

The first partition destination G+0xEB64 exactly matches the source region consumed by 0x80088398 / 0x800883E4. Thus the cursor-event bytes are copied from the selected EPICA resource; they are not generated by the key-on wrappers or synthesized by the cursor reader.

### 31.4 Confirmed / inferred / open

**Confirmed:**
- G at [0x8008FC8C] is allocated as 0x18BBC bytes and cleared before use.
- The constructor selector is passed to 0x8008173C at 0x800812DC.
- resource_id = signed_BE16[0x8008EF64 + 2*selector].
- load_mode = signed_byte[0x8008F064 + selector]; 0 selects raw loader 0x8001479C, nonzero selects compressed loader 0x800148FC.
- 0x80081854 copies the first loaded partition into G+0xEB64, the exact base used by the cursor-event reader.
- The other two top-level partitions go to G+0xF764 and G+0x1BC; the nested descriptor's sections go to separate object H=[0x8008FC78] at +0xD9D4 and +0xC8.

**Open:**
- Which callers/dispatch paths reach constructor 0x800811E8 and which selector/index they supply.
- The semantic names and runtime values of cursor bytes +0xEB65..+0xEB69 and the result pointer table +0x18B6C.
- Which resource IDs in the full 64-entry lookup are selected in actual states, and how the first partition's record grammar maps to audio/event names.
- Resource-1 D38 caller selector/mode values and global reachability of mode-1 selector28. Resource-3's >=0x18 branch to E78 is locally unreachable in the containing function, as confirmed in the latest caller audit.

**Next:** trace incoming callers/values for constructor 0x800811E8, then parse only the first partitions of the selected EPICA resource IDs and identify the cursor record grammar. Continue resource-1 0x80020D38 selector/mode analysis. Do not reopen §22 VAG-to-SSA, §28 ProgramAttr ordinals, §29 bank mappings or §30 overlay call-site census without new contradictory evidence.


## 32. Resource-1 dynamic DSE selector is restricted by a stack-template byte lookup (2026-12-10)

This section traces the two resource-1 calls to 0x80020D38 inside function 0x8009467C. It resolves the selector calculation for this function only; it does not close the other resource-1 callsites or the global selector-28 question.

### 32.1 Lookup index and signed displacement

At 0x8009467C the function allocates a 0x58-byte stack frame and copies three short instruction templates from the resource-1 PT_LOAD image:
- Source 0x8007C530, 8 bytes, copied to SP+0x10..SP+0x17 by LWL/LWR and SWL/SWR at 0x800946B8–0x800946D0.
- Source 0x8007C538, 12 bytes, copied to SP+0x18..SP+0x23 at 0x800946E0–0x80094724.
- Source 0x8007C548, 4 bytes plus two individual bytes, copied to SP+0x28..SP+0x2D at 0x80094728–0x8009474C.

The third source fragment is exactly:
`00 00 00 00 27 BD FF C8`
at resource-1 ELF file offset 0x11790. After the copy, the six stack bytes SP+0x28..SP+0x2D are therefore:
`00 00 00 00 27 BD`.

The selector calculation then proceeds:
- At 0x800947CC, it reads a byte from the selected object/subrecord pointer at +0x05.
- At 0x800947D4, it shifts this byte left by four, selecting a 16-byte row.
- Register $6 was initialized to 0x80058D58 at 0x80094774. This is a static base-EXE data table; its file offset is 0x49558.
- At 0x800947DC, it sign-loads the byte at row+0x09 from this table.
- At 0x800947E4, it adds that signed displacement to SP.
- At 0x800947E8, it loads the selector byte from [SP + displacement + 0x28] into $23.

The exact expression is:

`selector = u8[SP + s8[0x80058D58 + 16*rowIndex + 9] + 0x28]`

### 32.2 All observed row displacements and resulting selector bytes

The 24 consecutive 16-byte rows at 0x80058D58 were extracted from the base EXE. Their signed byte +0x09 values are:

`00 02 00 00 00 00 00 05 00 01 05 05 02 00 00 00 00 01 00 00 00 00 00 03`

Every observed displacement is in {0,1,2,3,5}; there is no displacement 4. Applying these to the copied six-byte stack fragment yields:
- displacement 0, 1, 2 or 3 → one of SP+0x28..SP+0x2B → byte 0x00;
- displacement 5 → SP+0x2D → byte 0xBD.

Therefore, for any row index in this 24-row table, the computed selector $23 is **0x00 or 0xBD**, never 0x1C (28). The 0xBD value is outside both accepted DSE-mode selector ranges in wrapper 0x80020D38 (mode 0: 0..0x17; mode 1: 0..0x21), so that branch returns -1 without creating a voice. Selector 0 is the valid event mapped by the static DSE pair table.

### 32.3 The two D38 calls in this function

- At 0x80094814, the function branches around the first sound call when object byte +0x1421 is nonzero. On the non-branch path, 0x80094824 calls 0x80020D38 with A0=$23 and A1=A2=-1 (A2 is set in the JAL delay slot).
- A later call at 0x80094B3C also uses A0=$23 and A1=A2=-1. There is no intervening write to $23; the register is callee-saved and restored at function exit.
- Both callsites therefore use the same restricted selector value produced by the table/template lookup above.

### 32.4 Confirmed / open

**Confirmed:**
- Function 0x8009467C's selector is fetched from a 24-row static table at 0x80058D58 using row stride 0x10 and signed byte +0x09.
- The selected displacement indexes a stack template copied from resource-1 address 0x8007C548; the stack fragment bytes at +0x28..+0x2D are 00 00 00 00 27 BD.
- Across all 24 inspected rows, the selector resolves only to 0x00 or 0xBD; it cannot resolve to 0x1C.
- Both resource-1 D38 callsites 0x80094824 and 0x80094B3C reuse this same $23 value.

**Open:**
- Whether the runtime row index selected from the object field at +0x05 is always within 0..23. The 24-row static table and every row in that range are verified; no upper-bound guard for this particular lookup has yet been documented.
- The remaining 11 resource-1 D38 callsites and their object-field selectors.
- Global reachability of mode-1 selector28 from other overlays/paths. This section excludes only the two D38 calls in function 0x8009467C.

**Next:** map the two resource-1 object-field selector sources and finish the other 11 resource-1 D38 callers. In parallel inspect the first partitions loaded by resource-0 selector IDs. Do not reopen VAG-to-SSA, VAB table mappings or the already-resolved selector expression in this function.


## 33. Resource-1 D38 caller at 0x800712B8 uses a 44-row static event map (2026-12-10)

This section resolves the second dynamic A0 source in the resource-1 caller census. It excludes selector 28 for this table-backed path, while leaving the separate stream-byte path at 0x800708E0 open.

### 33.1 Five-byte row table and writer 0x8006F13C

Function 0x8006F13C:
- receives an index in A3/$6 and returns without table access when signed $6 is not below 0x2C (44) at 0x8006F150–0x8006F158;
- forms row pointer `0x8009742C + 5*$6` at 0x8006F294–0x8006F2A4;
- loads signed row byte +0 at 0x8006F2A8 and passes it to helper 0x8002327C;
- loads signed row byte +1 at 0x8006F2C0. If it equals -1, the selector/timer/parameter fields are not written. Otherwise:
  - row+1 is stored as halfword at object+0x23A (0x8006F2D0);
  - row+3 is sign-extended and stored at object+0x23C (0x8006F2E4);
  - row+2 is sign-extended and stored at object+0x23E (0x8006F2F8).
- If row+4 is not -1, it sets object+0x22A to 2 and calls helper 0x80073014 with three scalar arguments all set to 0x1F.

The table is embedded in the resource-1 PT_LOAD at VA 0x8009742C, ELF file offset 0x2C674. It contains 44 rows of five bytes (220 bytes total). The reader's upper-bound guard matches that row count; the signed lower-bound of $6 has not yet been independently established.

### 33.2 Reader 0x800712B8 and countdown

The function at 0x80070DE8 reads the active object pointer in $20:
- At 0x80071290–0x800712A0 it tests and decrements signed halfword object+0x23C.
- If the decremented result is nonzero, it skips the sound call.
- When it reaches zero, 0x800712B0 loads A1 from object+0x23E and 0x800712B4 loads A0 from object+0x23A.
- It calls 0x80020D38 at 0x800712B8; the delay-slot instruction copies A1 to A2. Thus the call signature is `D38(selector=object+0x23A, arg1=object+0x23E, arg2=object+0x23E)`.

The object fields are populated by 0x8006F13C from one row of the five-byte static map. The D38 selector is therefore exactly the signed row byte+1.

### 33.3 Exhaustive selector-byte values in the 44 rows

The signed +1 bytes for rows 0..43 at VA 0x8009742C are:

`FF 01 00 FF FF 05 00 FF FF 09 02 FF FF 0D 00 FF FF 0F 00 FF FF 13 00 FF FF 17 00 FF FF 1B 00 FF FF 1F 00 FF FF 23 00 FF FF 27 00 FF`

Here FF is the -1 sentinel that suppresses the selector-field write. The non-sentinel selector bytes are:
`00, 01, 02, 05, 09, 0D, 0F, 13, 17, 1B, 1F, 23, 27`.

As signed decimal selectors these are:
`0, 1, 2, 5, 9, 13, 15, 19, 23, 27, 31, 35, 39`.

Selector 0x1C (28) does **not** occur in any of the 44 rows. Consequently, any nonnegative row index 0..43 passed through this table cannot cause the D38 call at 0x800712B8 to issue selector28. Values 35 and 39 exceed the mode-1 DSE table bound and are rejected by D38 in mode1; they remain within the wrapper's upper-mode-0 range check only if selector is below 24, so they are rejected in mode0 as well. (The mode-specific limits remain those documented in §25.)

### 33.4 Separate stream-byte path remains open

This table is not the source of the other resource-1 dynamic selector:
- 0x800708E0 calls D38 with A0=u8[object+0x14B5] when countdown byte object+0x14B6 expires.
- The sole direct writer to object+0x14B5 found so far is 0x80070374, which stores the byte at `u8[$18-1]`; the adjacent 0x80070388 stores `u8[$18]+1` to object+0x14B6.
- In the same parser/update function, $18 is a cursor into a three-byte command stream; it advances by three at the common loop tail 0x80070570. The source stream's producer and the legal value range of this particular byte remain open.

### 33.5 Confirmed / open

**Confirmed:**
- Writer 0x8006F13C maps a row index to the three object fields +0x23A/+0x23C/+0x23E.
- The table row stride is five bytes and the guarded upper row count is 44.
- Reader 0x800712B8 calls D38 with selector from row+1 and repeats row+2 as A1/A2 after the signed row+3 countdown expires.
- None of the 44 nonnegative in-range rows contains selector28.

**Open:**
- The lower-bound/range invariant for the row index supplied in $6 to 0x8006F13C.
- Resource-1 caller 0x800708E0 can receive the previous byte of its three-byte command stream through +0x14B5. Need trace that stream's data source and actual byte distribution before excluding selector28.
- The remaining resource-1 D38 selector sources outside these two dynamic paths are already classified as constants or the §32 stack-template result; global selector28 reachability still depends on the +0x14B5 stream path and the other overlay data.

**Next:** trace the source buffer that feeds the $18 cursor in the 0x8006F53C command interpreter and parse the command records at the relevant opcode boundary. Keep this table-backed path and §32's stack-template selector bounded; do not reopen closed VAG-to-SSA or VAB slot mappings.

## 34. Resource-1 opcode-1 three-byte tuple source resolved (2026-12-10)

### 34.1 The apparent stream is the tail of each 32-byte command record

At 0x8006FC00 the interpreter calculates the current 32-byte record from the command-table block and record index, then sets:
- opcode cursor = record + 0x1A;
- third-byte cursor = record + 0x1C.

The loop counter starts at zero and the shared tail at 0x80070570 advances both cursors by three. It repeats while the counter is less than two. The two command tuples are therefore record bytes +0x1A..+0x1C and +0x1D..+0x1F. This is the same command record array already traced through object+0x11B0, block index +0x148A, and record index +0x1486; it is not a separate unknown stream buffer.

### 34.2 Opcode 1 writes the DSE event selector

The dispatch table at 0x8006BE7C has 36 entries. Opcode value 1 (the stored one-based opcode byte) dispatches to 0x8007036C:
- 0x8007036C loads unsigned byte cursor-1, which is the second byte of the current three-byte tuple.
- 0x80070374 stores that byte to object+0x14B5.
- 0x80070378 loads unsigned byte cursor, the third tuple byte.
- 0x80070380 adds one; the delay-slot store at 0x80070388 writes it to object+0x14B6.

The separate reader at 0x800708E0 uses object+0x14B5 when the countdown at +0x14B6 expires and calls 0x80020D38. That wrapper is the previously traced DSE/VAB event dispatcher, not the XA selector routine.

### 34.3 Two-slot scan across the 34 static main resource families

Added `tools/japanese/scan_seq_command_tuples.py` and synthetic regression tests `tools/japanese/tests/test_seq_command_tuples.py`. The scanner verifies the EPICA directory, 64-entry command block table, all block boundaries and record counts, both three-byte slots, the 36-entry opcode range, and signed opcode-3 operands.

Against original EPICA.BIN (SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`):
- 34 static main code-byte families, 16,777 records, 33,554 command tuples.
- Opcode 1: 2,867 tuples (2,505 in slot 0 and 362 in slot 1). The event-index byte 0x1C occurs zero times.
- Opcode 3: 467 tuples (272 in slot 0 and 195 in slot 1). Every signed operand is within the 57-row XA selector map.
- This corrects the former first-slot-only opcode-3 census: 272 was the slot-0 count, not the total across both tuple positions.

The 0x1C absence is bounded to these 34 static main families. It does not yet exclude optional-object blocks or other paths. Opcode-3 execution is also conditional: handler 0x8006FC48 skips its selector call when the input descriptor D+0x3A equals 2. Static counts are not runtime playback counts.

### 34.4 Confirmed / open

**Confirmed:** the +0x14B5 byte is supplied by the second byte of opcode-1 tuples in the already-known 32-byte command records; no separate stream producer is needed for this path. Its value is unsigned. The third tuple byte supplies countdown+1.

**Open:** enumerate optional-object code-byte families and their command blocks; trace which of the 64 blocks are actually selected for each runtime state; classify opcode-1 event indices to DSE table entries without inventing track names. The global reachability of mode-1 selector 28 is not closed by the static-main scan alone.

## 35. Full resource-1 main + optional command-family census (2026-12-10)

### 35.1 Close the optional-family gap from §34

The optional-record bridge was already resolved by the 19 optional-template keys in `XA_SELECTOR_MANIFEST.md`. These keys are `00,02,03,04,07,0A,0B,10,11,13,17,19,1A,1B,1C,20,22,2A,2D`; each observed six-byte template has equal Q[0] and Q[1]. The union with the 34 main-list values is 38 distinct code bytes. The four optional-only families are 00 → 109/10A, 02 → 10D/10E, 03 → 10F/110, and 2A → 15D/15E.

This closes the optional-family enumeration for the currently documented 29 direct six-byte-template callsites. It does not claim that arbitrary indirect template construction is impossible.

### 35.2 Scan result

Expanded `tools/japanese/scan_seq_command_tuples.py` from 34 to 38 families. It validates the 64-block table and every record boundary in all 38 companion resources, then scans both tuples at record+0x1A and record+0x1D.

Original EPICA.BIN SHA-256: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.

| Measure | Count |
|---|---:|
| Families / companion resources | 38 |
| 64-entry blocks | 2,432 |
| Command records | 18,828 |
| Three-byte tuple positions | 37,656 |
| Opcode 1 | 3,224 (2,808 slot 0 / 416 slot 1) |
| Opcode-1 event parameter 0x1C | **0** |
| Opcode 3 | 525 (305 slot 0 / 220 slot 1) |

All opcode-3 operands are valid signed indexes 0..56. The observed selector histogram is: `0:3, 3:36, 11:1, 14:59, 15:86, 16:2, 19:2, 23:27, 25:27, 26:1, 27:1, 30:54, 32:28, 33:6, 35:1, 37:1, 38:1, 41:60, 42:27, 44:74, 48:25, 49:1, 50:1, 56:1`.

The four optional-only families add 2,051 command records, 357 opcode-1 tuples and 58 opcode-3 tuples. The first-slot-only total 272 previously quoted for the 34 main families is superseded as a whole-command total: those 34 contain 467 opcode-3 tuples across both slots; the union of 38 contains 525.

Notable correction: main families 0C and 2C each contain two opcode-3 tuples in slot 1, though their first tuple slot has zero opcode-3 commands.

Detailed per-family records and selector IDs are in `docs/SEQ_OPTIONAL_COMMAND_TUPLE_AUDIT_2026-12-10.md`.

### 35.3 Confirmed / open

**Confirmed:** all 19 observed optional-template keys have their companion pair command tables included in the 38-family scan; no opcode-1 tuple carries DSE event index 0x1C in this static main/optional corpus. The 525 opcode-3 operands all fit the 57-entry selector map.

**Open:** whether any dynamically synthesized or indirect code family lies outside these 38 static values; which of the 64 blocks are actually selected for each runtime state; which opcode-1 event indices reach the DSE dispatcher under their countdown/parent-state guards. The absence of 0x1C in this corpus narrows those questions but does not prove global unreachability.

## 36. Resource-1 block selector paths and transition-array write boundary (2026-12-10)

### 36.1 Opcode-20 is the explicit tuple block-ID command, but absent from the static corpus

The interpreter at `0x8006FC00` decodes the stored opcode as one-based: it subtracts one, checks index < 36, and dispatches through the function table at `0x8006BE7C`. Table entry 19 (stored opcode 20) targets `0x8006FF48`. This handler reads signed byte `lb -1($s18)` (the tuple's second byte) and calls `0x8006F338` with it as block ID, A2=1 at `0x8006FF80`.

The updated scanner `tools/japanese/scan_seq_command_tuples.py` now records opcode-20 operands and validates them as signed block IDs in 0..63. It reports zero opcode-20 tuples across the 38 documented main/optional code families and both tuple positions (37,656 total positions). Thus no static tuple in this corpus exercises the direct arbitrary-block command.

### 36.2 Header-driven paired-slot selection

The main interpreter reads block-header byte +2 at `0x8006F688`:
- value 1 sets mode `$s21=5`;
- value 2 sets mode `$s21=6`.
A per-slot descriptor halfword read through the array at `G+0x280+20*slot+8` adds 0x24 when it equals 1, yielding mode 41 or 42. The current slot is passed to `0x8006F338` at `0x8006F6D4`.

After that call, `0x800707E0–0x800707F8` selects the opposite slot, reads `u8[0x800975A8 + lh(object+0x14B2)]`, and calls `0x8006F338`. Original table bytes at the proven mode indices are:
- index 5 → block 0;
- index 6 → block 0;
- index 41 → block 32;
- index 42 → block 0.

Therefore the state-driven path can select blocks 5/6 or 41/42 in the current slot and block 0 or 32 in the opposite slot. This does not assign semantic names to these modes.

### 36.3 Other direct F338 arguments

Additional observed constant/conditional block IDs:
- 0: fallback handler at `0x8006F7A8`;
- 1: initial selection for both slots at `0x800711F0/0x80071200`;
- 3 and 4: geometry-dependent branches at `0x8006F4D0/0x8006F4EC), and opcode-14 handler branches `0x8006FE3C/0x8006FE54`;
- 7: opposite-slot fallback at `0x8006F718`, gated by current block 41/42 and input descriptor D+0x3A == 0;
- 24/25: recursive transition at `0x8006F3FC`, selected from current block-header byte +3;
- 5/6/41/42: state-driven current-slot selection above;
- 32: opposite-slot lookup result for mode 41.

These are call-argument observations, not a proof all branches run in a given state. The remaining block-ID inputs come from transition arrays at main-state +0x14EE..+0x152D.

### 36.4 Transition-array initialization and writer boundary

Boot allocates a `0x9B164)-byte main-state block at `0x800175A4–0x800175B0`; `0x800175BC–0x800175CC` calls `0x800300F0` to zero it and stores the returned pointer at global `0x80066628`. Descriptor construction sets D+0x44 = state+0x14EE at `0x80017378` and D+0x48 = state+0x152E at `0x80017380`.

Resource-1 setup installs the four A/B pointers:
`O0+0x14D8 → state+0x14EE`,
`O0+0x14DC → state+0x14FE`,
`O1+0x14D8 → state+0x150E`,
`O1+0x14DC → state+0x151E`.
Each region is 8 halfwords.

In resource-1, the three direct A-pointer loads are at `0x8006F730/0x80070208/0x800711A0`; the three B-pointer loads are at `0x8006F75C/0x80070224/0x800711A4`. The only stores through these pointer fields found in resource-1 are A0[0]=-1 at `0x8007121C`, A1[0]=-1 at `0x80071228`, B0[0]=1 at `0x80071234`, and B1[0]=1 at `0x80071240`.

The boot executable has only two direct instruction references to immediates 0x14EE..0x152E, both ADDIU pointer constructions at 0x80017378/0x80017380; no direct data store to the list region was found. This is a bounded negative result, not a whole-program no-writer proof. Generic memory copies, computed aliases, and other overlays remain possible sources for list indexes 1..7.

### 36.5 Confirmed / open

**Confirmed:** opcode-20 dynamic block command target and its absence in the 38-family static corpus; state-driven current/opposite-slot mapping for modes 5/6/41/42; the directly observed block IDs listed in §36.3; zero-initialized state storage and resource-1's only four pointer-based writes to index zero.

**Open:** any writer to transition-array indexes 1..7 through generic/indirect paths or other overlays; full valid domain of `object+0x14B2` beyond the four proven state modes; and global reachability of all 64 command-table blocks. Keep block IDs separate from XA selector IDs and opcode-1 DSE event indexes.

## 37. Boot producer and full map-cell domain for resource-1 input descriptor D+0x3A (2026-12-10)

### 37.1 Exact writer and lookup

The value tested by resource-1 at `lh(*(O+0)+0x3A)` is **input descriptor D+0x3A**. During setup, `*(O+0)` is the descriptor pointer D saved at global block offset 0; therefore this read is not an object-header field.

Boot writer is function `0x80017098`:
- `0x8001715C` calls `0x80080F10` to obtain the current 10-byte map-cell pointer.
- `0x80017164–0x80017178` uses row index `lw(*(state+0x1380))` to select one pointer from the 56-entry array at `0x80059658`.
- `0x8001717C` sign-loads the map-cell first byte; `0x80017180–0x8001718C` adds it to the row pointer and loads the unsigned lookup result.
- Delay-slot instruction `0x80017194` writes that value to descriptor stack offset `D+0x3A`.

The selected cell pointer from `0x80080F10` is:
`state+0x469C + 10*(s16[state+0x18E]*u16[state+0x13BE] + s16[state+0x18C])`.

### 37.2 Map loading and full static corpus

The boot scene loader at `0x80017D3C` uses the row's map resource ID from the 56-row descriptor table at `0x80057DAC`. It loads that EPICA map resource through `0x800148FC` and copies the subrange `expanded+4*dword[2]` of length `4*dword[3]` to `state+0x4698` via `0x80030120`. The copied bytes begin with u16 width/height; cell records begin at `state+0x469C), stride 10.

Added `tools/japanese/scan_map_cell_codes.py` and tested it against:
- PS-X EXE SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`;
- EPICA.BIN SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.

All 56 descriptor rows pass the type-6 map header, decoded source/copy boundary, grid-size and 10-byte record checks. There are 24 unique map resources, 19,060 cell records summed across the 56 rows; 15,504 are nonempty and 3,556 carry empty sentinel 0xFF. The actual nonempty cell-code domain is `0,1,2,3,4,5,6,8,9,10,11`; code 7 is absent. Each row's pointer from `0x80059658` selects a 12-byte lookup whose output values are all 0..3.

Applying the exact row-specific lookup to all nonempty source cells yields D+0x3A histogram `0:10890, 1:3558, 2:759, 3:297`. Both values 2 and 3 are used by nonempty map data; they are not merely unused bytes in the lookup arrays. Complete per-row breakdown and cell-code counts are in `docs/SEQ_MAP_CELL_D3A_AUDIT_2026-12-10.md`.

### 37.3 Confirmed / open

**Confirmed:** D+0x3A writer, row-pointer selection, current-cell calculation, map-resource source format and all static map-cell code/output domains. Existing resource-1 branch conditions must be read as D+0x3A: value 2 gates the opcode-3 sound call and several alternate paths; any nonzero value takes the transition-array reset branch.

**Open:** semantic labels for numeric control values 0..3; which current-cell coordinate/state paths select each map cell at runtime; and whether a given value has the same high-level meaning in every resource-1 consumer. Do not call this field a parent object or invent semantic names.


### 37.4 Overlay identity and related Resource-1 functions (2026-12-11)

The runtime VA `0x80080F10` is confirmed as a **Resource-1 overlay** function, not a Resource-3 function. All four code overlays are mapped at the same fixed base `0x8006BDB8`; the overlay ID must accompany an address. In Resource 1, the helper is a 16-instruction leaf function at payload offset `0x15158` (absolute EPICA offset `0x3A958`) and computes the formula above. Resource 3 has a different instruction at that VA inside function `0x80080DBC`; Resource 2 has non-code bytes there. The exact byte comparison and Resource-1 internal caller list are in `docs/RESOURCE1_OVERLAY_FUNCTIONS_AND_WFONT_AUDIT_2026-12-11.md`.

The same Resource-1 function/caller audit closes the other three outstanding address bookmarks:
- `0x8006D010`: entry at payload offset `0x1258`, called from `0x8006CA70`; calls `0x8006DF88` and normalizes two descriptor table roots into the six global-block pointers at `G+0x1430..0x1438` and `G+0x3810..0x3818`.
- `0x8006DF88`: entry at payload offset `0x21D0`, called from `0x8006D02C`; receives `G+0x130`. Its descriptor reads, helper call arguments, pointer store at `G+0x1F0`, and two-word node writes are documented instruction by instruction.
- `0x8006DDC4`: entry at payload offset `0x200C`, called from `0x8006D1E4`; builds the descriptor at `G+0x240`, reads global `0x80066598` (W_FONT), and calls `0x80085EB8 → 0x80085FAC`. The latter relocates the first two offsets of the expanded resource-6 buffer. This also supersedes any EXE-only conclusion that W_FONT has no runtime reader.

Source bookmark for the boot writer: `boot.dis:7190–7470`; exact call/lookup/store sequence is `boot.dis` lines 7239–7253. Full evidence and remaining semantic limits: `docs/RESOURCE1_OVERLAY_FUNCTIONS_AND_WFONT_AUDIT_2026-12-11.md`.

## 14. Corrected callback lifetime and cadence on the state-35 wait-loop (2026-12-13)

This section supersedes the earlier conclusion that `0x80013B18` is delivered by the every-other-IRQ Timer-2 wrapper during the state-35 route. The correct setup is a temporary wrapper on CPU IRQ0/VBlank, retained until the wait-loop exit cleanup.

### 14.1 Installation and removal

1. `0x80019B7C` calls `0x80017530` at `0x80019B8C`.
2. `0x80017530` calls `0x80013C0C` at `0x80017648`; the latter reaches `0x800476C4 → 0x80047494(1)`. This installs `0x80047704` at CPU IRQ0 and chains the saved previous handler with callback `0x80013B18`.
3. `0x80017530` returns at `0x800176A8`; it does not call `0x80013F40` and does not restore IRQ0.
4. The wait loop checks object+`0x19E` at `0x80019C2C` and branches to exit when it is 1 at `0x80019C34`. Exit at `0x80019C4C` calls separate function `0x800176AC`.
5. `0x800176AC` calls `0x80013F40` at `0x80017784`; `0x80013F40` calls `0x80044854`, which restores the previously saved IRQ0 handler from `0x80062FA4`. Therefore the VBlank wrapper is active throughout the retry loop and is removed on loop exit.

### 14.2 Selector-toggle accounting

- Setup call 0x80017548 → 0x80016144 → 0x80016208 is one unconditional selector-helper call before VBlank wrapper installation.
- The actual per-refresh ordering is established by §15: 0x80017530 → 0x80018748 sets 0x80063ABE=2; the third 0x80041F10 call polls 0x80062EE4+1. On normal successful completion, IRQ0 dispatcher 0x80042918 increments the counter and wrapper 0x80047704 calls 0x80013B18 before returning to mainline.
- Callback 0x80013B18 consumes 0x80063ABC, calls 0x800345F0, and clears the latch before mainline reaches 0x80012DD0; therefore mainline 0x80012DE0 is skipped on that normal path.
- Counter wait helper 0x80042088 uses a bounded 0x8000-iteration poll. If it times out before IRQ0 arrives, the serialized callback ordering is not established; the mainline fallback and any late interrupt require separate timing analysis.
- Relative normal-path count: 33 refreshes at state-35 write / 34 at first handler entry, plus the single pre-loop selector call = 34 / 35 selector-helper calls. The post-loop 0x80029058 call remains excluded.

## 15. State-35 refresh is VBlank-paced; callback consumes the latch before mainline resumes (2026-12-13)

This closes the remaining cadence question for the specific `0x80019B7C` wait-loop route. Sections 12–13 describe the executable's separate Timer-2 API/hardware branch; they are not the callback route used by this state-35 setup.

### 15.1 The wait parameter is initialized by the exact setup caller

- `0x80019B7C` calls `0x80017530`.
- `0x80017530` calls `0x80018748` at `0x80017660`.
- At `0x8001878C`, `0x80018748` loads literal 2; at `0x80018790`, it stores that value to global halfword `0x80063ABE`.
- The value remains 2 during the retry loop. Cleanup function `0x800176AC`, reached after object+`0x19E==1`, clears it at `0x80017804`.

### 15.2 Third 0x80041F10 call guarantees a new IRQ0/VBlank dispatch

- The first two calls from `0x80012D80` pass argument 1 and take the fast-return branch at `0x80041F84`.
- The third call loads `0x80063ABE`, which is 2. In `0x80041F10`, argument 2 takes the positive-wait path: it first calls `0x80042088` with target `0x80061DB8+1` and wait parameter 1, then calls `0x80042088` again with target `0x80062EE4+1` (delay-slot add at `0x80041FE8`) and wait parameter 1.
- `0x80042088` polls `0x80062EE4` until it reaches the supplied target. The second call polls for at least one further increment after the current counter value is sampled, with the helper's bounded 0x8000-iteration timeout.
- The only active increment path for the counter on this route is IRQ0 software dispatcher `0x80042918`: it increments `0x80062EE4` at `0x80042944`. The installed wrapper `0x80047704` calls saved IRQ0 handler `0x80042918` first and callback `0x80013B18` second.
- When the counter reaches its target by IRQ0, the CPU cannot resume the polling caller until the complete interrupt wrapper returns. Thus `0x80013B18` runs before a successful counter wait ends.

### 15.3 Toggle ordering and final relative count

- `0x80012DB8` sets `0x80063ABC=1` before the third `0x80041F10(2)` call.
- On the VBlank interrupt that satisfies the counter wait, callback `0x80013B18` sees ABC=1, calls `0x800345F0` at `0x80013B34`, and clears ABC in delay slot `0x80013B40` before updater entry.
- After IRQ return, mainline reaches the ABC test at `0x80012DD0`, sees zero and skips the mainline toggle at `0x80012DE0`. Any additional VBlank required by the first target wait sees ABC=0 and does not toggle.
- Therefore every normally completed `0x80012D80` refresh contributes exactly one selector-helper call through the VBlank callback on this route; it is not an uncertain IRQ pre-emption of a mainline read/modify/write.
- Existing refresh count: 33 at state-35 write, 34 at first state-35 handler entry. Add the pre-loop call `0x80017548 → 0x80016144 → 0x80016208` (before VBlank wrapper installation): total relative selector-helper calls are **34 at state-35 write and 35 at first state-35 handler entry**.
- This count is relative to selector value at entry to `0x80017530`; it does not assert whether that starting selector is 0 or 1. The post-loop call at `0x80029058` remains excluded.

**Closed for the normal successful-wait path:** VBlank callback presence, active lifetime through retry loop, counter-wait ordering, latch consumption before mainline resumes, and relative toggle count. The bounded timeout/late-IRQ fallback remains open. The separate Timer-2 configuration remains valid as another executable mechanism but is not the state-35 route.

## Final 2026-12-13 IRQ-mask and timeout qualification

- Registration of IRQ0 wrapper 0x80047704 through 0x8004256C sets I_MASK bit0 after its temporary mask-clear/update sequence.
- The direct-call census for I_MASK helper 0x800422AC has nine callers, all in GPU queue-consumer paths; none is in the wait chain 0x80012D80 → 0x80041F10 → 0x80042088. Queue 0x80063A10 is processed after the counter wait.
- Therefore the static path supports a normally serviced VBlank increment and callback execution before the mainline resumes. However 0x80042088 caps its poll at 0x8000 iterations; a timeout can leave ABC set for the mainline branch, with a possible late IRQ. The relative 34/35 selector-helper count is scoped to the normal successful-wait path.
