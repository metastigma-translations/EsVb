# SEQ selector table tail and resource-format validation

Date: 2026-12-10  
Source executable: SLPS_014.65  
Scope: the full audio-selector lookup at 0x8005AB28, static caller values, and table entries 0x11..0x1F.

## 1. Complete selector table

The table is 32 little-endian halfwords at PS-X EXE VA 0x8005AB28, file offset 0x4B328. Function 0x800210C8 reads base and returns three consecutive resource IDs: [base, base+1, base+2].

| Selector | Base | Triplet |
|---:|---:|---|
| 0x00 | 0x1A6 | 0x1A6, 0x1A7, 0x1A8 |
| 0x01 | 0x1A8 | 0x1A8, 0x1A9, 0x1AA |
| 0x02 | 0x1AA | 0x1AA, 0x1AB, 0x1AC |
| 0x03 | 0x1AC | 0x1AC, 0x1AD, 0x1AE |
| 0x04 | 0x1A6 | 0x1A6, 0x1A7, 0x1A8 |
| 0x05 | 0x1A6 | 0x1A6, 0x1A7, 0x1A8 |
| 0x06 | 0x1A6 | 0x1A6, 0x1A7, 0x1A8 |
| 0x07 | 0x1AE | 0x1AE, 0x1AF, 0x1B0 |
| 0x08 | 0x1B0 | 0x1B0, 0x1B1, 0x1B2 |
| 0x09 | 0x1B2 | 0x1B2, 0x1B3, 0x1B4 |
| 0x0A | 0x1B4 | 0x1B4, 0x1B5, 0x1B6 |
| 0x0B | 0x1B6 | 0x1B6, 0x1B7, 0x1B8 |
| 0x0C | 0x1B8 | 0x1B8, 0x1B9, 0x1BA |
| 0x0D | 0x1BA | 0x1BA, 0x1BB, 0x1BC |
| 0x0E | 0x1BC | 0x1BC, 0x1BD, 0x1BE |
| 0x0F | 0x1BE | 0x1BE, 0x1BF, 0x1C0 |
| 0x10 | 0x1C0 | 0x1C0, 0x1C1, 0x1C2 |
| 0x11 | 0x1C2 | 0x1C2, 0x1C3, 0x1C4 |
| 0x12 | 0x1C4 | 0x1C4, 0x1C5, 0x1C6 |
| 0x13 | 0x1C6 | 0x1C6, 0x1C7, 0x1C8 |
| 0x14 | 0x1C8 | 0x1C8, 0x1C9, 0x1CA |
| 0x15 | 0x1CA | 0x1CA, 0x1CB, 0x1CC |
| 0x16 | 0x1CC | 0x1CC, 0x1CD, 0x1CE |
| 0x17 | 0x1CE | 0x1CE, 0x1CF, 0x1D0 |
| 0x18 | 0x1D0 | 0x1D0, 0x1D1, 0x1D2 |
| 0x19 | 0x1D2 | 0x1D2, 0x1D3, 0x1D4 |
| 0x1A | 0x1D4 | 0x1D4, 0x1D5, 0x1D6 |
| 0x1B | 0x1D6 | 0x1D6, 0x1D7, 0x1D8 |
| 0x1C | 0x1D8 | 0x1D8, 0x1D9, 0x1DA |
| 0x1D | 0x1DA | 0x1DA, 0x1DB, 0x1DC |
| 0x1E | 0x1DC | 0x1DC, 0x1DD, 0x1DE |
| 0x1F | 0x1DD | 0x1DD, 0x1DE, 0x1DF |

The list above is the literal table content. The existence of a table entry is not itself proof that a runtime caller supplies that selector.

## 2. Static lookup call sites and actual selector domain

A direct-JAL scan of the supplied boot EXE finds exactly three calls to 0x800210C8:

| Call site | Selector source | Selector |
|---:|---|---:|
| 0x800185B8 | halfword at row pointer +0x08 | dynamic |
| 0x8002A450 | immediate loaded into a0 | 0x03 |
| 0x8002ABBC | zero loaded into a0 | 0x00 |

At 0x800185B8 the instructions immediately before the call are:
- 0x800185A8: lhu a0, 0x08(s3);
- 0x800185B0 / 0x800185B4: sign-extend selector to a0;
- 0x800185B8: JAL 0x800210C8;
- delay slot 0x800185BC stores selector at object+0x13C2.

The dynamic row pointer is based on the 55-row state descriptor table at VA 0x80057DAC, file offset 0x485AC, stride 0x1C. The selector halfword is row+0x08. All 55 values are in 0x08..0x10; histogram:

| Selector | Rows |
|---:|---:|
| 0x08 | 7 |
| 0x09 | 2 |
| 0x0A | 5 |
| 0x0B | 6 |
| 0x0C | 5 |
| 0x0D | 13 |
| 0x0E | 7 |
| 0x0F | 7 |
| 0x10 | 3 |
| **Total** | **55** |

Therefore, in the examined boot EXE paths, dynamic selectors are limited to 0x08..0x10; the other two direct call sites use literal selectors 0 and 3. No selector 0x11..0x1F occurs in the 55-row source table. This is a static caller boundary, not a proof against overlay-generated calls, aliases, or runtime-generated selectors outside the inspected boot-EXE call sites.

For the dynamic call, triplet[0] is passed to compressed loader 0x800148FC; triplet[1] goes to raw loader 0x8001479C. The decoded triplet[0] supplies the pBAV header offset and pQES sequence pointer to 0x80013C58 and 0x80013CC8.

## 3. Correction: resources 0x1C2..0x1DA are LZSS pQES/pBAV containers

The EPICA manifest marks resources 0x1C2..0x1DA (even IDs) as raw. This is another manifest codec-classification false negative: the lookup caller's first triplet item is passed to 0x800148FC, the compressed loader.

The game-compatible LZSS decoder was applied to all 13 stored payloads. For every resource:
- the 12-byte decoded prefix declares kind 3;
- the declared expanded length is exactly dword[+0x08] × 4;
- the complete stored payload is consumed by LZSS;
- pQES is present at resource offset +0x0C;
- pBAV is present at 4 × dword[+0x04];
- initializer branch byte +0x11 is zero;
- initial helper at +0x1F is one byte, so the first parser cursor is +0x20.

| Selector | Resource | Stored bytes | Expanded bytes | pBAV offset | Parser items | c/14 | c/1E | cached-B0 / 06 | d | e | c other | Terminal |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 0x11 | 0x1C2 | 4,040 | 12,652 | 0x194C | 2,114 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x1945 |
| 0x12 | 0x1C4 | 3,840 | 13,164 | 0x194C | 2,168 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x193A |
| 0x13 | 0x1C6 | 8,085 | 18,736 | 0x2F10 | 4,206 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x2F0D |
| 0x14 | 0x1C8 | 3,905 | 11,416 | 0x1878 | 2,345 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x1874 |
| 0x15 | 0x1CA | 7,806 | 18,908 | 0x31BC | 4,369 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x31B7 |
| 0x16 | 0x1CC | 4,967 | 14,592 | 0x20E0 | 2,968 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x20DB |
| 0x17 | 0x1CE | 6,896 | 18,372 | 0x31A4 | 4,469 | 0 | 0 | 0 | 0 | 0 | 0 | F0 / @ 0x319E |
| 0x18 | 0x1D0 | 2,014 | 12,684 | 0x1F6C | 2,952 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x1F68 |
| 0x19 | 0x1D2 | 4,448 | 19,944 | 0x33C8 | 4,221 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x33C1 |
| 0x1A | 0x1D4 | 4,052 | 11,068 | 0x171C | 2,057 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x1713 |
| 0x1B | 0x1D6 | 7,084 | 17,176 | 0x2CF8 | 3,778 | 1 | 1 | 1 | 0 | 0 | 0 | c/1E @ 0x2CF1 |
| 0x1C | 0x1D8 | 3,235 | 10,476 | 0x10CC | 1,390 | 0 | 0 | 0 | 0 | 0 | 0 | F0 / @ 0x10C7 |
| 0x1D | 0x1DA | 5,830 | 16,788 | 0x2774 | 3,403 | 1 | 0 | 1 | 0 | 0 | 0 | F0 / @ 0x276F |
| **Total** | | **66,202** | **195,976** | | **40,440** | **11** | **5** | **11** | **0** | **0** | **0** | |

The sequential walker starts at initializer-derived cursor 0x20, validates each pQES/pBAV boundary, and stops at the actual first c/1E or F0 '/' terminal. The parser item counts therefore do not come from scanning arbitrary B? bytes.

### Raw B?63 correction within the 13-resource tail

The byte-pattern scan finds 26 raw adjacent B?63 pairs. The parser reaches 16 as secondary selector-c calls; ten are inside cached-0x90 helper/command bytes and are not selector-c dispatches:

| Resource | Unexecuted raw pair offset |
|---:|---:|
| 0x1C6 | 0x2F09 |
| 0x1C8 | 0x186C |
| 0x1CA | 0x31B3 |
| 0x1CC | 0x20D7 |
| 0x1CE | 0x181B |
| 0x1CE | 0x319A |
| 0x1D0 | 0x1F64 |
| 0x1D8 | 0x003C |
| 0x1D8 | 0x10BF |
| 0x1DA | 0x276B |

For each, the pair lies inside a variable-length helper or the following cached-mode command. It must not be counted as an executed c call.

Across the earlier selector-table corpus 0x00..0x10 and this tail:
- 27 distinct pQES/pBAV containers;
- 110,179 sequential parser items;
- 32 c/0x14 calls, 14 c/0x1E calls, 25 cached-B0 selector-0x06 calls;
- zero parser-reached d, e, or c-other counter producers;
- 61 raw B?63 pairs, of which 46 are parser-dispatched c calls and 15 are parser-alignment false positives.

The 13 tail resources are table-compatible structural candidates; no known direct boot-EXE caller supplies selector values 0x11..0x1D. Do not equate this expanded structural census with runtime reachability of every table entry.

## 4. Selector entries 0x1E and 0x1F are not pQES/pBAV containers

Resources 0x1DC and 0x1DD are marked LZSS in the manifest and their expanded payloads were verified by the manifest's decoded size and SHA-256. Both contain pQES bytes at +0x0C, but neither contains a pBAV signature anywhere.

| Selector | Resource | Stored bytes | Expanded bytes | Declared VAB offset | Bytes at offset | pBAV signatures found |
|---:|---:|---:|---:|---:|---|---:|
| 0x1E | 0x1DC | 9,650 | 17,192 | 0x4324 | 0D 0A 0D 0A | 0 |
| 0x1F | 0x1DD | 11,660 | 19,960 | 0x4DF4 | 0D 0A 0D 0A | 0 |

Decoded SHA-256:
- 0x1DC: eaa3748b821d928244711d8441a3bdfc75ccbbec92d56af49b7aaccb81e8598b
- 0x1DD: 5867605f843c37f6583344d8dfe3357c656eb6675d7b95c2a23c2f5e3c36e0f2

They are therefore excluded from the pQES/pBAV sequential parser census. They are also loaded independently by fixed resource-ID calls in the same object setup function:
- 0x80018630: resource 0x1DC, destination pointer $23 + 0x8C3B4;
- 0x80018644: resource 0x1DD, destination pointer $23 + 0x913B4.

Their destination data structures and role remain **Open**. These fixed loads are not evidence that the selector-table lookup was called with indices 0x1E or 0x1F.

## 5. Reproduction

After unpacking EPICA with the repository tool:

~~~powershell
py -3 tools/japanese/scan_seq_selector_table_tail.py --work EPICA_work_61_v102 --manifest EPICA_work_61_v102/manifest.json --report SEQ_SELECTOR_TABLE_TAIL_11_1F.txt --csv SEQ_SELECTOR_TABLE_TAIL_11_1F.csv
~~~

The scanner imports the verified decoder and parser walker from the neighbouring research tools. It validates stored hashes for raw-manifest resources, full LZSS input consumption, expanded size, pQES/pBAV signatures, parser cursor boundaries and the separate pQES-only 0x1DC/0x1DD cases.

## 6. Evidence boundary and next action

**Confirmed:** all 32 lookup halfwords; the three direct boot-EXE JAL call sites; the 55-row dynamic selector histogram; 13 additional valid LZSS pQES/pBAV containers; and the pQES-only/no-pBAV status of 0x1DC/0x1DD.

**Not claimed:** that selectors 0x11..0x1F are dynamically called; that the 0x1DC/0x1DD payloads have been semantically named; or that no overlay or generated runtime path can call the lookup with other selector values.

**Next:** trace the consumer and writers/readers of the fixed LZSS destinations $23+0x8C3B4 and $23+0x913B4, beginning at the subsequent call 0x800134F8. Preserve field/asset names as Open until dataflow proves them.
