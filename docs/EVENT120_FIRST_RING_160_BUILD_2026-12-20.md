# Event120 first-child 160-slot build — 2026-12-20

## Scope

This is a bounded Resource-1 capacity experiment integrated into the two-BAT build path from Git main. It is not a general visible-row recycling implementation and is not an in-game-confirmed fix.

| Item | Resource-1 relative offset | Instruction | Meaning |
|---|---:|---|---|
| First child capacity | `0x26A30` | `0x24040046` → `0x240400A0` | 70 → 160 |
| First allocator call guard | `0x26A5C` | `0x0C007FA2` unchanged | Exact callsite guard |
| Second child capacity | `0x26AD0` | `0x24040046` unchanged | Remains 70 |
| Second allocator call guard | `0x26AE4` | `0x0C007FA2` unchanged | Exact callsite guard |

The patch is applied to decoded Resource 1 in the unpacked work directory before packing. It rejects unexpected instructions, shifted callsites, a modified second capacity, an incorrect manifest, unsafe paths and truncated resources. It is idempotent and verifies its output.

The patch changes exactly one byte in the Resource-1 payload (`0x46` to `0xA0` at `+0x26A30`). It does not modify the EXE, text records, font BMP, metrics, second child allocation, or scroll cadence. The original scroll remains eight 2-pixel steps.

## Current Git source and original inputs

- Build tools, workflow, BMP, metrics and patch implementation are taken from the repository at the commit that includes this document.
- Original game inputs: `EPICA.BIN` SHA-256 `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`; `SLPS_014.65` SHA-256 `c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a`.
- The Git tree intentionally does not store those original binaries.

## Build and verification

`workflow_two_bat.py build` applies the capacity patch after the text/font merge, packs the EPICA container using the ordinary `epica_tool.py pack` command, then unpacks it and verifies the 160/70 capacities and both original allocator callsites. `merge_ru_font.py verify-packed` independently compares all 702 unpacked resources and the merged Russian ID5 overlay.

The package CI validates the checked-in `jp_text_tool.py` source directly; it does not try to invoke the absent `extract_jp_text_tool.py`.

The automated patch tests cover the exact one-instruction diff, idempotency, both callsite guards, unchanged second capacity, unknown instructions, truncated data, unsafe manifest paths, and verify-before-patch rejection.

## Runtime boundary

A passing source/packer/test gate confirms the resource patch is applied to the packed EPICA container and survives the 702-resource round trip. It does not prove that the user's exact long dialogue renders correctly. In-game verification is still required.