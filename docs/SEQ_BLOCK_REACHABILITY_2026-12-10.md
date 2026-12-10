# Resource-1 command block selection — 2026-12-10

## 1. Resource-1 opcode dispatch and the explicit block-ID command

The command interpreter at runtime VA `0x8006F53C` uses two three-byte tuples per 32-byte command record:

- `0x8006FC00`: tuple/opcode cursor = record+`0x1A`.
- `0x8006FC04`: third-byte cursor = record+`0x1C`.
- The common loop advances each cursor by three and processes the second tuple at record+`0x1D`.

Dispatch is not an implicit opcode number lookup:
- At `0x8006FC14–0x8006FC24`, the interpreter subtracts one from the stored opcode, sign-extends the result, and accepts indexes 0..35.
- At `0x8006FC2C–0x8006FC40`, it indexes the 36-entry function table at `0x8006BE7C` and jumps to the selected handler.
- Dispatch table index 19 (stored opcode 20) points to `0x8006FF48`.

Opcode 20 is the one explicit tuple command found in the resource-1 interpreter that can supply an arbitrary block ID directly:
- Handler `0x8006FF48` reads signed byte `lb -1($s18)`, i.e. the second byte of the current three-byte tuple.
- At `0x8006FF80`, it calls `0x8006F338` with A0=current slot, A1=that signed byte, A2=1.
- `0x8006F338` uses A1 as the command-table block index and stores it in object+`0x148A`. This is a block ID, not an XA selector and not the DSE event index written by opcode 1.

The updated `tools/japanese/scan_seq_command_tuples.py` now records opcode-20 tuples as well as opcode 1 and opcode 3, validates the signed block ID against the 64-entry command table (0..63), and reports per-slot counts/IDs.

**Corpus result:** across all 38 documented main/optional primary-map code families, all 64 blocks per family and both tuple positions (37,656 tuples), opcode 20 occurs **zero times**. Therefore the explicit tuple-encoded arbitrary block-ID path at `0x8006FF48` is absent from this static corpus. This does not exclude dynamic tuple construction or a code family not represented by the enumerated static descriptors/templates.

## 2. State-driven cross-slot block selection

A second block-selection mechanism is independent of opcode 20:

1. Interpreter `0x8006F688` reads byte +2 of the current command-block header.
2. Header value 1 selects mode 5; header value 2 selects mode 6 (branches at `0x8006F694–0x8006F6A0`).
3. For the selected slot, the descriptor halfword at `G+0x280+20*slot+8` is checked. When it equals 1, the mode is increased by `0x24`, producing mode 41 or 42 (`0x8006F6A4–0x8006F6D0`).
4. The interpreter calls `0x8006F338` at `0x8006F6D4` to select block 5/6 or 41/42 for the current slot.
5. At `0x800707E0–0x800707F8`, it selects the opposite slot, reads a byte from `0x800975A8 + lh(object+0x14B2)`, and calls `0x8006F338` with that byte as the opposite slot's block ID and the selected mode as A2.

The exact lookup bytes from the original resource-1 image at `0x800975A8` give:

| Mode index (object+0x14B2) | Lookup byte / opposite-slot block ID |
|---:|---:|
| 5 | `0x00` |
| 6 | `0x00` |
| 41 | `0x20` (32) |
| 42 | `0x00` |

Consequently, this state-driven path can select block IDs 5, 6, 41, and 42 in the current slot, then block 0 in the opposite slot for modes 5/6/42, or block 32 for mode 41. The lookup is a byte table; this note only assigns the four indexes proven by the preceding interpreter logic and does not claim that all 64 table entries are valid modes.

## 3. Other block IDs with direct call-site evidence

The resource-1 disassembly also contains these fixed/conditional arguments to `0x8006F338`:

| Block ID | Evidence / condition |
|---:|---|
| 0 | Interpreter fallback at `0x8006F7A8`; also the state-driven lookup above. |
| 1 | Initial block selection for slots 0 and 1 at `0x800711F0` and `0x80071200`. |
| 3 | Geometry-delta branch at `0x8006F4D0`; opcode-14 handler branch at `0x8006FE3C`. |
| 4 | Geometry-delta branch at `0x8006F4EC`; opcode-14 handler branch at `0x8006FE54`. |
| 5 / 6 | Header-byte +2 state selection at `0x8006F6D4`. |
| 7 | Opposite-slot fallback at `0x8006F718`, gated by current block 41/42 and input descriptor D+0x3A being zero. |
| 24 / 25 | Recursive transition in `0x8006F3FC`, selected from the current block-header byte +3. |
| 32 | Opposite-slot lookup result for mode 41 at `0x800707F4`. |
| 41 / 42 | Header-byte +2 mode values plus 0x24 when the per-slot descriptor halfword is 1. |

These are directly observed call arguments, not a proof that every listed branch is reached in every game state. The remaining selection inputs are the per-object transition arrays below.

## 4. Transition arrays at main-state offsets 0x14EE..0x152D

### Address and initialization facts

Boot setup allocates a `0x9B164)-byte main-state block:
- `0x800175A4–0x800175B0` requests the allocation.
- `0x800175BC–0x800175CC` calls `0x800300F0` to zero the full `0x9B164)-byte block and stores its pointer in global `0x80066628` in the call delay slot.

Boot descriptor construction then supplies:
- `D+0x44 = state+0x14EE` at `0x80017378`.
- `D+0x48 = state+0x152E` at `0x80017380`.

Resource-1 setup `0x8006C9E8` installs the following per-slot pointers:
- slot 0 A: object+`0x14D8` → state+`0x14EE`;
- slot 0 B: object+`0x14DC` → state+`0x14FE`;
- slot 1 A: object+`0x14D8` → state+`0x150E`;
- slot 1 B: object+`0x14DC` → state+`0x151E`.

Each region is 16 bytes (eight halfwords). A is read signed; B is read unsigned. The current list index is object+`0x148C`. A value `-1` is the no-next-block sentinel.

### Proven reads and writes in resource 1

The complete resource-1 instruction-reference scan finds three direct reads of each pointer field:
- A pointer object+`0x14D8`: `0x8006F730`, `0x80070208`, `0x800711A0`.
- B pointer object+`0x14DC`: `0x8006F75C`, `0x80070224`, `0x800711A4`.

The only stores through these pointer fields in resource 1 are in the reset branch at `0x80071180–0x80071244`:
- `0x8007121C`: slot 0 A[0] = -1;
- `0x80071228`: slot 1 A[0] = -1;
- `0x80071234`: slot 0 B[0] = 1;
- `0x80071240`: slot 1 B[0] = 1.

When input descriptor D+0x3A is zero, the updater reads A[index]/B[index], calls `0x8006F338`, and increments object+`0x148C` only if that call succeeds. When input descriptor D+0x3A is nonzero, it selects block 1 for both slots and resets only entry zero as listed above.

### Negative scan boundary

- In the boot executable, aligned instruction words with immediate halfword fields `0x14EE`, `0x14FE`, `0x150E`, `0x151E`, or `0x152E` occur only at `0x80017378` and `0x80017380`, both ADDIU pointer construction; no direct store to the list contents was found.
- In the resource-1 image, no other direct pointer-field read beyond the three sites above was found, and no store beyond the four first-entry resets was found.
- This is not a global no-writer proof: it does not exclude a generic copy, computed alias, indirect pointer write, or another overlay writing the main-state block. Therefore the contents of indexes 1..7 remain unresolved; the initial block zero-fill is confirmed, but later runtime values cannot be inferred from this scan alone.

## 5. Next unresolved boundary

The current evidence narrows direct command-table block selection, but does not yet prove the contents or writer of transition-array indexes 1..7, nor every path through the 64-entry table. Continue by tracing generic/indirect writes to the four state arrays and the the map-cell producer of input descriptor D+0x3A. Keep block IDs, XA selector IDs, and DSE event indexes distinct.

## Resource-1 descriptor D+0x3A source: current map cell and 56-row census (2026-12-10)
The resource-1 updater's `lh(*(O+0)+0x3A)` is a read of **input descriptor D+0x3A**, because `*(O+0)` is the D pointer saved at global block G+0 during setup. It is not a halfword embedded in the parent object.

Its writer is in boot function `0x80017098`: it selects the current map cell via resource-1 helper `0x80080F10`, reads signed cell byte 0, selects a 12-byte lookup array through the 56-entry boot pointer table at `0x80059658`, and stores the lookup result to stack descriptor offset `0x3A` at the delay-slot instruction `0x80017194`.

The map loader at `0x80017D3C` loads map resources selected by the 56-row descriptor table at `0x80057DAC`, then copies a 4-byte grid header plus ten-byte records to `state+0x4698`; cells start at `state+0x469C`. Helper `0x80080F10` calculates:
`cell_ptr = state + 0x469C + 10*(s16[state+0x18E]*u16[state+0x13BE] + s16[state+0x18C])`.

Added and ran `tools/japanese/scan_map_cell_codes.py` against the original EXE/EPICA (hashes and all row details in `docs/SEQ_MAP_CELL_D3A_AUDIT_2026-12-10.md`). It validates all 56 rows, 24 unique map resources, 19,060 10-byte cells, 15,504 nonempty cells and every row-specific lookup pointer/range. Actual nonempty cell codes are `0..6,8..11`; 0xFF is the empty-cell sentinel; code 7 does not occur. Applying the correct row lookup yields D+0x3A values `0,1,2,3` with counts `0:10890, 1:3558, 2:759, 3:297`. Values 2 and 3 occur in real map data.

This resolves the source and static input/output domain of D+0x3A. It does not assign semantic names to 0–3, and the static census does not claim every map cell becomes the active runtime cell. The current-coordinate selection path must still be kept distinct from the exhaustive map-cell inventory.
