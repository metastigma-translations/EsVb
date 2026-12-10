# Sequential SEQ counter-producer census — selectors 0x00..0x10

Date: 2026-12-10  
Corpus: 14 unique triplet[0] pQES/pBAV resources selected by table values 0x00..0x10.  
Method: sequential parser-cursor walk, not a whole-file byte-pattern search.

## Parser and boundary model

The walker starts at resource offset 0x20, derived from initializer 0x80046BD4:
pQES at +0x0C; byte +0x11 selects the pQES branch; BE16 at +0x14, BE24 at +0x16,
six descriptor bytes +0x19..+0x1E; helper 0x80044144 at +0x1F. It validates
the expanded word count and pBAV at 4*dword[+4], and stops at the actual
first subrecord terminal command: selector-c/argument-0x1E or F0 '/' marker.

It follows fresh and cached modes from 0x80043D94/0x80043FB8, including cached-B0
secondary selectors. It only counts d/e/c-other as producers when
0x80046684 dispatches to them after the parser cursor reaches those bytes.

## Results

| Resource | pBAV | Parser items | c/14 | c/1E | cached B0 / 06 | d | e | c other | Terminal |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 0x1A6 | 0x1C94 | 2,724 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x1C89 |
| 0x1A8 | 0x26FC | 3,399 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x26F2 |
| 0x1AA | 0x28AC | 3,381 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x289E |
| 0x1AC | 0x3828 | 4,730 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x3817 |
| 0x1AE | 0x3724 | 5,390 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x371A |
| 0x1B0 | 0x3CC8 | 5,334 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x3CBF |
| 0x1B2 | 0x6488 | 9,026 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x6483 |
| 0x1B4 | 0x4C10 | 6,605 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x4C0B |
| 0x1B6 | 0x5428 | 7,260 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x5414 |
| 0x1B8 | 0x2F3C | 4,317 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x2F37 |
| 0x1BA | 0x42B8 | 5,516 | 8 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x42B4 |
| 0x1BC | 0x3A34 | 5,652 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x3A2F |
| 0x1BE | 0x2DC4 | 4,206 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x2DBB |
| 0x1C0 | 0x18D0 | 2,199 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x18C0 |
| **Total** | | **69,739** | **21** | **9** | **14** | **0** | **0** | **0** | |

### Counter-producer conclusion

**Confirmed for this corpus and first-pass parser paths:** no executed selector-d (0x64), selector-e (0x65), or selector-c with an argument other than 0x14/0x1E was found. Consequently these 14 passes do not produce the increments needed to reach the alternate selector-06 tests +0x1E==2 or +0x1F==2 in handler 0x80044DB4.

This is not a global unreachability proof. It does not exclude external/runtime writes, other SEQ subrecord update paths, or selector resources outside 0x00..0x10.

## Correction to the old B? 0x63 raw census

The older byte scan counted 35 raw adjacent B-family/selector-c pairs. The parser walk reaches only **30** of those as secondary selector-c calls. Five raw hits are not commands: their bytes are consumed inside a cached-mode-0x90 helper varint, where B9 63 is a continuation value and 1E 00 is a following cached-0x90 command and helper.

| Resource | False raw pair offset | Actual consumption |
|---:|---:|---|
| 0x1B2 | 0x647F | cached-0x90 helper continuation B9 63; then cached command 1E + helper 00 |
| 0x1B4 | 0x4C03 | cached-0x90 helper continuation B9 63; then cached command 1E + helper 00 |
| 0x1B8 | 0x2F33 | cached-0x90 helper continuation B9 63; then cached command 1E + helper 00 |
| 0x1BA | 0x42AC | cached-0x90 helper continuation B9 63; then cached command 1E + helper 00 |
| 0x1BC | 0x3A2B | cached-0x90 helper continuation B9 63; then cached command 1E + helper 00 |

Thus raw B?63 count 35 is superseded as a count of executed c calls. Executed secondary c calls are 30 (21 c/14 and 9 c/1E).

## Terminal paths and evidence boundary

Nine streams reach an actual c/1E terminal route: 0x1A6, 0x1A8, 0x1AA, 0x1AC, 0x1AE, 0x1B0, 0x1B6, 0x1BE, 0x1C0. Five terminate at an actual F0 '/' marker: 0x1B2, 0x1B4, 0x1B8, 0x1BA, 0x1BC.

All 14 execute a c/14 setup command followed by cached-B0 selector06 argument0x7F. The earlier call-graph audit established that the intervening slot-0 commands do not write the current subrecord counter fields; no d/e/c-other producer is encountered before the terminal route.

The walker validates resource hashes/boundaries via the sibling loader; it proves parser input consumption and secondary dispatch. It does not emulate unrelated lower-level audio/SPU side effects. Run after EPICA unpack:

~~~powershell
py -3 tools/japanese/scan_seq_counter_producers.py --work EPICA_work_61_v102 --manifest EPICA_work_61_v102/manifest.json --report SEQ_COUNTER_PRODUCERS.txt --csv SEQ_COUNTER_PRODUCERS.csv
~~~
