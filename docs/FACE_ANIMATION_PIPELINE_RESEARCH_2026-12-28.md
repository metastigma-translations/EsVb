# Portrait and facial-state pipeline — evidence checkpoint (2026-12-28)

## Scope

This record captures a static binary/resource survey relevant to the port's portrait and character-face presentation requirements. It intentionally records only technical identifiers and observed bytes; it does not identify the provenance of the comparison executable or name the external product/build from which the observations were taken.

The executable itself and the large source archive are not stored in Git. Findings below come from a locally generated PE triage report and the separately available small resource file. Offsets printed by the triage report are **file offsets**; they have not yet been converted to PE RVAs or virtual addresses.

## Confirmed — executable string evidence

The local executable contains the following game-specific strings at the file offsets reported by the triage script:

| File offset | Exact string | What the string establishes |
|---:|---|---|
| `0x2EA6571` | `VB_PORTRAITS` | A portrait-specific identifier is present. |
| `0x2F4D008` | `VB_PORTRAITS` | Second occurrence of the identifier. |
| `0x30EFB3C` | `VB_PORTRAITS` | Third occurrence of the identifier. |
| `0x2F4D0AA` | `VB_ANIME_FACES` | An identifier explicitly naming animated faces is present. |
| `0x30EFA54` | `VB_ANIME_FACES` | Second occurrence of the identifier. |
| `0x2F4D0FD` | `VB_FACE28_LOG` | A face-related diagnostic label is present. |
| `0x2F5340F` | `VB_FACE_LOG` | A face-related diagnostic label is present. |
| `0x2F57186` | `VB_BASTION_FACE` (UTF-16LE) | A character-specific face identifier is present. |
| `0x2F4D10B` | `Dialogue` | A dialogue-related label is present in the same string cluster. |

Additional diagnostic format strings:

**`[Cast27]` at `0x2F53AAE`**
```text
[Cast27] f=%u slot=%d id=%08x cel=%08x view=%d action=%d phase=%d mirror=%d talk=%d walk=%d seq=%d ticksLeft=%d slotPhase=%d x=%d y=%d
```

The format exposes logged fields named `cel`, `action`, `phase`, `mirror`, `talk`, `walk`, `seq`, `ticksLeft`, and `slotPhase`. Their exact runtime semantics and ownership are not established by the string alone.

**`[Act28]` at `0x2F5726C`**
```text
[Act28] f=%u lane=%d key=%08x n=%d glyph=%d new=%d choice=%d blink=%u lip=%u
```

The format explicitly logs fields named `blink` and `lip`. This is strong evidence that the associated diagnostic path tracks blink- and lip-named values, but does not yet prove how those values drive visible animation.

Other relevant strings:

- `[Workshop] Bastion expression %u` at `0x2F57163`.
- `[Faces43] %d original portraits from the disc, %d different` at `0x2F876E4`.
- `[Box43] picture letters %d faces %d asks` at `0x2F57925`.

These establish that the executable has distinct portrait/face identifiers, expression-related diagnostics, counters referring to original portraits, and dialogue-adjacent face diagnostics. They do not independently establish the full settings/UI flow or the exact mapping between portrait records and dialogue commands.

## 2026-12-28 — expanded string-cluster context

The user supplied the surrounding output from a Select-String scan with 12 lines of context on each side. The windows overlap, so repeated printed excerpts are not additional occurrences. The notes below deduplicate the visible strings and preserve the report's file offsets.

### Cluster A — portrait/render packet and preview labels

- 0x2EA6571: VB_PORTRAITS.
- Nearby labels in the same reported string region: 0x2EA6915 VB43_PACKETS_ALL, 0x2EA6962 VB43_PACKETS, and 0x2EA6A39 [Preview43] mark %d not found: frame %u ... tone %u.
- 0x2EA6D14: vb-unit: no atlas.

This gives a concrete lead between portrait-related naming and a packet/preview/atlas vocabulary. Proximity in a strings report is not a code cross-reference; it does not yet prove that these labels are consumed by the same function or that the packet records contain portraits.

### Cluster B — dialogue, face identifiers, and scene assets

- 0x2F4D008 VB_PORTRAITS, 0x2F4D0AA VB_ANIME_FACES, and 0x2F4D0FD VB_FACE28_LOG occur in one reported neighborhood.
- 0x2F4D10B is the literal Dialogue.
- Nearby asset names include tactical_walk.png, tactical.png, empty-speech, and several assets/story26-*.png / assets/next43art/*.jpg paths.

This is evidence that the string region contains both face-related identifiers and dialogue/scene asset names. It does not by itself establish which assets are portraits, which are backdrops, or how the dialogue renderer selects them.

### Cluster C — face logging and cast-state telemetry

- 0x2F5340F: VB_FACE_LOG.
- The same reported neighborhood contains several assets/next43art/* paths and 0x2F53AAE [Cast27].

The complete [Cast27] format is:

    [Cast27] f=%u slot=%d id=%08x cel=%08x view=%d action=%d phase=%d mirror=%d talk=%d walk=%d seq=%d ticksLeft=%d slotPhase=%d x=%d y=%d

The field names make this a strong candidate for per-frame/per-slot cast presentation telemetry: it exposes an identity, cel/view, action/phase, mirror, talk/walk, sequence/tick state, and coordinates. Exact field meanings, update cadence, and whether this state drives a portrait, a map/battle actor, or both remain open.

### Cluster D — expression/face-state telemetry and cast image path

- 0x2F57163: [Workshop] Bastion expression %u.
- 0x2F57186: UTF-16LE VB_BASTION_FACE.
- 0x2F5726C: [Act28] f=%u lane=%d key=%08x n=%d glyph=%d new=%d choice=%d blink=%u lip=%u.
- Nearby strings: 0x2F5757A Eink/%02d.png and 0x2F57925 [Box43] picture letters %d faces %d asks.
- Later, 0x2F876E4 [Faces43] %d original portraits from the disc, %d different is followed nearby by 0x2F87722 cast/%02d.png.

The [Act28] fields explicitly include blink and lip, alongside lane/key/glyph/choice fields. The adjacent Bastion expression label makes an expression-related path a plausible interpretation, but only xrefs and runtime observations can establish ownership. The literal cast/%02d.png is a useful candidate path for cast imagery; its exact relation to the [Faces43] counter and the FaceXX.pack records is not yet proven. [Box43] is only a counter format at this stage; do not assume it is a portrait-selection UI.

### Cluster E — image-decoder boundary

- 0x30EFA54 VB_ANIME_FACES and 0x30EFB3C VB_PORTRAITS are followed by generic texture-image validation messages.
- One nearby decoder diagnostic is 0x30F01A4 animated WebP texture images are unsupported.

This confirms a generic image-decoding path rejects animated WebP. It does not yet prove that the portrait/face loader uses that decoder. Do not select animated WebP as the external portrait animation format until the actual loader and its accepted formats have been traced.

### Updated working model — still provisional

The contextual scan now suggests at least two observable state/reporting areas worth tracing separately:

1. Cast/cel presentation state: [Cast27], with slot/identity/cel/action/phase/talk/walk/sequence/tick/position fields, in the same string neighborhood as VB_FACE_LOG and scene-asset paths.
2. Expression/face activity: [Act28], with lane/key/glyph/choice plus blink and lip, near the Bastion expression/face labels.

Portrait/resource presentation has a further lead in VB_PORTRAITS, VB_ANIME_FACES, VB43_PACKETS, preview/atlas labels, [Faces43], and the cast/%02d.png path. These areas may be connected, but the strings alone do not prove a single shared animation system, a shared record format, or a direct FaceXX.pack mapping.

A nearby string %u model %d faces %u triangles %u at 0x2F4CF66 is explicitly model/triangle-oriented context; its word faces must not be conflated with character portraits without further evidence.

## Next analysis update

1. Read the PE section table from the local triage summary.json and convert each relevant file offset to its containing section and RVA. Keep file offsets, RVAs, and VAs distinct.
2. Recover xrefs to VB_PORTRAITS, VB_ANIME_FACES, VB_FACE_LOG, VB_FACE28_LOG, [Cast27], [Act28], [Faces43], and the cast/%02d.png path. Group xrefs by containing function rather than by string proximity.
3. Trace the value producers for Cast27's cel/action/phase/seq/ticksLeft and Act28's blink/lip; determine whether the update clocks and identity keys converge.
4. Trace the file-open/resource-lookup path for cast/%02d.png and FaceXX.pack; establish whether these are independent assets or alternate stages of one lookup.
5. Keep the current binary-format boundary: no claim that the six large Face00.pack intervals are frames, expressions, or tracks until their schema is decoded.
## Confirmed — small resource container

The available `Face00.pack` has:

- Size: **6,092 bytes**.
- SHA-256: `9f92c7e6bf4fe4165c124240911918eb0368bf613fe345b1adfe16616d97aae3`.
- Its first 16 bytes decode as eight little-endian 16-bit offsets:

```text
0x0010, 0x0050, 0x0424, 0x0834,
0x0BEC, 0x1020, 0x13EC, 0x17CC
```

The offsets are monotonic, in range, and the final value equals the file length. They delimit seven data intervals:

| Interval | Size | Observed bytes / notes |
|---|---:|---|
| `0x0010–0x0050` | 64 | 32 little-endian 16-bit values. Their meaning is unknown; do not label them a palette without further proof. |
| `0x0050–0x0424` | 980 | Begins `05 80 07 00`. |
| `0x0424–0x0834` | 1,040 | Begins `05 80 07 00`. |
| `0x0834–0x0BEC` | 952 | Begins `05 80 07 00`. |
| `0x0BEC–0x1020` | 1,076 | Begins `05 80 07 00`. |
| `0x1020–0x13EC` | 972 | Begins `05 80 07 00`. |
| `0x13EC–0x17CC` | 992 | Begins `05 80 07 00`. |

The six larger intervals therefore share a four-byte prefix but have different lengths and high measured byte entropy (approximately 7.55–7.65 bits/byte). This is consistent with structured or encoded payloads, but does not identify a codec or semantic record type.

The inventory file `made.json` lists paths `Portraits/Face00.pack` through `Portraits/Face49.pack`. That inventory is a path list only; it does not describe the internal records or prove that all 50 payloads have identical layout.

## 2026-12-28 — direct inspection of Face00.pack block 0

Re-read the available 6,092-byte resource directly and rechecked its SHA-256: `9f92c7e6bf4fe4165c124240911918eb0368bf613fe345b1adfe16616d97aae3`.

### Confirmed byte layout

- The eight little-endian 16-bit offsets are `0x0010, 0x0050, 0x0424, 0x0834, 0x0BEC, 0x1020, 0x13EC, 0x17CC`.
- All eight offsets are 4-byte aligned. The first interval is exactly 64 bytes and consists of 32 little-endian 16-bit words.
- Those 32 words contain 28 distinct values; the repeated values are `0x0460` (twice), `0x3400` (twice), and `0x0400` (three times).
- Interpreted as 15-bit PS1-style RGB555 (`R` in bits 0–4, `G` in bits 5–9, `B` in bits 10–14), the values form a visually coherent colour ramp/table: light neutral and warm skin-like tones, darker red/brown and green tones, and a few very dark blue/near-black values. No word has bit 15 set.
- This materially strengthens the hypothesis that the 64-byte interval is a colour lookup table/CLUT-like structure. It is still **not confirmed**: no loader xref, rendering use, or independent second resource has yet established that interpretation. Do not yet label it a proven palette in format documentation.

### Confirmed payload observations

- The six following intervals have sizes `980, 1040, 952, 1076, 972, 992` bytes; all sizes are multiples of four.
- Each begins with the identical four bytes `05 80 07 00`.
- Direct trials of zlib, gzip, bzip2, xz/lzma and raw DEFLATE at candidate starts within the first 16 bytes produced no successful decode. This only rules out those tested wrappers/streams at those offsets; it does not rule out LZ4, Zstandard, a custom codec, encryption, or an untested framing scheme.
- The common prefix and high entropy remain unexplained. Do not infer frame count, image dimensions, expression count, or codec from these observations.

### Evidence status

- **Confirmed:** a 32-word/64-byte table-like interval; 28 distinct 16-bit values; RGB555 interpretation produces plausible coherent colours; six aligned payload intervals with a shared four-byte prefix.
- **Inferred:** the first interval is likely a palette/CLUT or colour table.
- **Open:** exact colour packing/orientation and alpha semantics; who consumes the table; meaning of `05 80 07 00`; payload codec and record type; whether the six payloads represent frames, parts, expressions, or something else.

### Next

1. Continue with the PE section table and code cross-references; the actual `summary.json` output is not currently present in the accessible Library.
2. Get the local `summary.json` section rows (or the executable itself) so the relevant report offsets can be mapped to section/RVA/VA.
3. Obtain at least one more individual Face package before treating the Face00 layout as a family-wide invariant.

## Evidence boundaries

### Confirmed

- The executable contains identifiers for portraits, animated faces, face diagnostics, expressions, and dialogue-adjacent face reporting.
- The `[Act28]` diagnostic format logs `blink` and `lip` fields.
- The `[Cast27]` diagnostic format logs cel/action/phase/talk/walk/sequence/tick-related fields.
- `Face00.pack` has an eight-entry little-endian offset table delimiting seven intervals, one 64-byte interval followed by six larger intervals with the same four-byte prefix.

### Inferred — not yet accepted as format facts

- The identifiers suggest separate but related portrait and animated-face code paths.
- The `blink` and `lip` fields suggest face animation state is represented in a diagnostic data path.
- The six larger intervals may be records belonging to one portrait/face resource. They must **not** yet be called six frames, six expressions, or six animation tracks.

### Open

- Which functions reference the strings and which code paths emit the diagnostic records.
- Conversion of report file offsets to PE RVA/VA using the section table.
- Whether `VB_PORTRAITS` and `VB_ANIME_FACES` are feature names, package names, log categories, or a mixture.
- The exact binary schema of the seven `Face00.pack` intervals.
- Whether the first 64-byte interval is a palette, index table, descriptor table, or another structure.
- The role of the common `05 80 07 00` prefix.
- The relationship between face records, speaker/dialogue identifiers, expression selection, blink/lip updates, and timing.
- The mapping from the 50 inventory paths to character IDs and original source portrait/dialogue mapping.

## Next analysis steps

1. Read the PE section table from the local triage `summary.json` and map each listed file offset to its containing section and RVA. Do not treat raw file offsets as runtime addresses.
2. Locate code/data cross-references to `VB_PORTRAITS`, `VB_ANIME_FACES`, `VB_FACE_LOG`, `VB_FACE28_LOG`, and the `[Act28]` / `[Cast27]` format strings. Recover the containing functions and call sites before assigning semantics.
3. Inspect the local code around the `[Act28]` and `[Cast27]` emitters; trace producers of the logged `blink`, `lip`, `cel`, `action`, `phase`, and `seq` values.
4. Parse the seven `Face00.pack` intervals independently. Compare another individual Face package only if it is already present locally; no full archive upload is required.
5. Connect the executable's resource lookup and dialogue dispatch to the resource record schema. Only then choose an implementation representation (frame sequence, layered parts, skeletal animation, or other).
6. Keep the port requirement explicit: HD character portraits must retain animation and expression changes; a static one-image-per-character replacement is not sufficient. Preserve an original/HD category switch and the established character/dialogue mapping.

## Implementation constraint

Do not choose a portrait animation technology from the current evidence. First establish record boundaries, function references, runtime update cadence, and dialogue/character mapping. Treat the current findings as a reverse-engineering checkpoint, not an implemented feature.

## 2026-12-28 — PE file-offset to RVA/VA mapping

The user ran the report-derived section mapping against the same executable and supplied the complete section table. The relevant strings all fall inside `.rdata`; none of the listed offsets is in the overlay.

PE image base: `0x140000000`.

| File offset | Section | RVA | VA |
|---:|---|---:|---:|
| `0x2EA6571` | `.rdata` | `0x02EA7771` | `0x142EA7771` |
| `0x2EA6915` | `.rdata` | `0x02EA7B15` | `0x142EA7B15` |
| `0x2EA6962` | `.rdata` | `0x02EA7B62` | `0x142EA7B62` |
| `0x2EA6A39` | `.rdata` | `0x02EA7C39` | `0x142EA7C39` |
| `0x2EA6D14` | `.rdata` | `0x02EA7F14` | `0x142EA7F14` |
| `0x2F4D008` | `.rdata` | `0x02F4E208` | `0x142F4E208` |
| `0x2F4D0AA` | `.rdata` | `0x02F4E2AA` | `0x142F4E2AA` |
| `0x2F4D0FD` | `.rdata` | `0x02F4E2FD` | `0x142F4E2FD` |
| `0x2F4D10B` | `.rdata` | `0x02F4E30B` | `0x142F4E30B` |
| `0x2F5340F` | `.rdata` | `0x02F5460F` | `0x142F5460F` |
| `0x2F53AAE` | `.rdata` | `0x02F54CAE` | `0x142F54CAE` |
| `0x2F57163` | `.rdata` | `0x02F58363` | `0x142F58363` |
| `0x2F57186` | `.rdata` | `0x02F58386` | `0x142F58386` |
| `0x2F5726C` | `.rdata` | `0x02F5846C` | `0x142F5846C` |
| `0x2F5757A` | `.rdata` | `0x02F5877A` | `0x142F5877A` |
| `0x2F57925` | `.rdata` | `0x02F58B25` | `0x142F58B25` |
| `0x2F876E4` | `.rdata` | `0x02F888E4` | `0x142F888E4` |
| `0x2F87722` | `.rdata` | `0x02F88922` | `0x142F88922` |
| `0x30EFA54` | `.rdata` | `0x030F0C54` | `0x1430F0C54` |
| `0x30EFB3C` | `.rdata` | `0x030F0D3C` | `0x1430F0D3C` |
| `0x30F01A4` | `.rdata` | `0x030F13A4` | `0x1430F13A4` |

### Section layout relevant to the mapping

- `.text`: RVA `0x1000`, raw offset `0x400`, raw size `0x2B3EA00`, virtual size `0x2B3E966`.
- `.rdata`: RVA `0x02B40000`, raw offset `0x02B3EE00`, raw size `0x71C800`, virtual size `0x71C704`.
- ImageBase `0x140000000`; the displayed VA values are `ImageBase + RVA`.
- The target strings are therefore all mapped image data in `.rdata`, making RIP-relative code references and possible pointer-table indirections the next useful search targets.

### Evidence boundary

The mapping establishes the address translation and section membership only. It does **not** identify any referencing instruction, containing function, code path, or caller. Those require disassembly/xref evidence from the executable bytes.

### Next action

Run a read-only AMD64 string-xref scan over `.text` for the mapped `.rdata` addresses and check pointer-sized references in mapped data sections. Validate candidate instruction references with an x86-64 decoder before treating them as code xrefs. Keep the executable itself and raw report outside Git.

## 2026-12-29 — complete 50-pack survey and cross-resource identity

A complete binary survey was made of `Face00.pack` through `Face49.pack` from the connected private input corpus. All 50 files were read as actual binary blobs, not Git LFS pointer stubs. The detailed per-file inventory and Git blob IDs are recorded in `VBRBC/inputs/reports/face_pack_survey_2026-12-29.json`.

### Common container structure — confirmed in all 50 files

- File sizes range from 2,592 to 6,516 bytes.
- Bytes `0x00–0x0F` are eight little-endian 16-bit offsets.
- The first two offsets are always `0x10` and `0x50`.
- The interval `[0x10, 0x50)` is 64 bytes / 32 little-endian 16-bit values. This remains a palette/CLUT candidate; the pixel/index interpretation has not yet been decoded.
- The remaining table entries delimit exactly six payload blocks per file.
- All offset tables are monotonic, remain within the file, and end exactly at EOF.
- All 300 payload blocks begin with `05 80 07 00`.
- Payload lengths range from 404 to **1,132** bytes. (The earlier preliminary maximum of 1,116 bytes was incorrect; `Face09` contains a 1,132-byte block.)

### Six-block identity patterns

The pattern digits below label byte-identical payload groups in slot order 0–5. For example, `010001` means A,B,A,A,A,B. These are exact byte comparisons, not visual similarity estimates.

| Pattern | Unique payloads | Packs | Count |
|---|---:|---|---:|
| `012345` | 6 | All packs except those listed below | 35 |
| `012002` | 3 | `Face15`, `Face35` | 2 |
| `012304` | 5 | `Face27` | 1 |
| `010002` | 3 | `Face36` | 1 |
| `010001` | 2 | `Face37`, `Face39`, `Face41`, `Face47`, `Face48`, `Face49` | 6 |
| `000000` | 1 | `Face38`, `Face40` | 2 |
| `012001` | 3 | `Face43` | 1 |
| `012221` | 3 | `Face44` | 1 |
| `012341` | 5 | `Face46` | 1 |

Overall unique-payload distribution: 35 packs have six unique blocks; 2 have five; 5 have three; 6 have two; and 2 have one.

### Palette-candidate observations

- 46 packs contain 32 unique 16-bit words in the 64-byte candidate region.
- `Face00` contains 28 unique words.
- `Face23`, `Face25`, and `Face32` contain 17 unique words.
- The 32-word region is consistent with a small colour/index table, and the earlier RGB555 interpretation of `Face00` looks plausible, but it is not yet a decoded/confirmed CLUT. Keep that distinction in code and documentation.

### Exact duplicates and cross-directory identity

- `Face23.pack`, `Face25.pack`, and `Face32.pack` are byte-identical. Their Git blob SHA is `6b0b137bb34025546073e46ff63c9901c028268e`.
- `Face29.pack` is byte-identical to `Game/Content/Effects/Pack410.lz` (both 5,696 bytes; Git blob SHA `d6cdd5334259c6d5f29198d90a8f0026d1b8cee5`). This is an exact cross-directory resource identity, not merely a matching header or size.
- Comparing the 50 face-pack blob IDs against all 537 `.lz` files found exactly one cross-directory match: `Face29.pack` / `Effects/Pack410.lz`.

The `Pack410.lz` identity is a significant new lead: the six-slot container bytes are not exclusive to files named as portraits. It may be a generic six-payload visual-resource format reused by another content category. The path name alone does not establish semantic ownership.

### Codec status and evidence boundary

- The four-byte block prefix `05 80 07 00` is common to all 300 blocks, but its meaning is unknown: record magic, codec header, dimensions/format marker, or part of the compressed stream are all still possible.
- Common zlib/gzip/bzip2/xz/raw-DEFLATE attempts did not decode the inspected `Face00` block. No accepted pixel stream or image has yet been produced.
- Six payload slots and exact reuse patterns are confirmed. They are **not yet proven to be six animation frames**, named expressions, or blink/lip states.
- The cross-directory duplicate establishes byte identity and shared structure, not the role of `Pack410.lz`.

### Next actions

1. Decode one payload block from a six-unique pack and one from a fully repeated pack (`Face38` or `Face40`); try to identify the codec and output dimensions.
2. Test the 32-word region as RGB555/RGB5551 or another palette format only after obtaining an index/pixel plane.
3. Examine `Effects/Pack410.lz` in its surrounding effect-resource context; check whether its runtime path shares the same loader as the face-pack path.
4. Once a visual decode exists, correlate the six slots against `[Act28]` `blink`/`lip` telemetry. Do not assign semantics before that.
5. Continue to treat `[Cast27]` actor/cel state as a separate path until PE XREFs prove a relationship.

### Candidate relationship to the `[Faces43]` counter

The directory contains 50 numbered pack files but only 48 distinct complete-file byte sequences: `Face23`, `Face25`, and `Face32` are one exact duplicate group. This raises a testable hypothesis that the diagnostic `[Faces43] %d original portraits from the disc, %d different` may distinguish the number of original portrait IDs from the number of distinct underlying portrait records.

Do **not** record the expected counter values as confirmed. The second count may be based on decoded image identity or a different runtime key, and the face-pack byte identity has not yet been visually correlated with the counter implementation. Confirm through the `[Faces43]` function or a runtime log capture.

### 2026-12-29 — codec probes for the common block prefix

The leading bytes `05 80 07 00` invite one possible interpretation: a type/version byte `05` followed by a little-endian 24-bit target size `0x0780` (1,920 bytes). This is only a hypothesis. A trial against the six `Face00` blocks tested a common PSX LZS variant with a 4-KiB ring, initial fill `0x20`, write index `0xFEE`, LSB-first control bits, and the usual 12-bit reference-position / 4-bit length token.

With an artificial output stop at 1,920 bytes, the trial produced the following source consumption:

| Face00 slot | Bytes after prefix | Source consumed at 1,920 output | Bytes left |
|---:|---:|---:|---:|
| 0 | 976 | 551 | 425 |
| 1 | 1,036 | 569 | 467 |
| 2 | 948 | 558 | 390 |
| 3 | 1,072 | 557 | 515 |
| 4 | 968 | 551 | 417 |
| 5 | 988 | 554 | 434 |

The output under this variant is dominated by the ring's initial `0x20` fill (about 90.7–91.7% of the first 1,920 output bytes). Continuing through the whole source yields inconsistent output lengths (3,218–3,834 bytes) and each block ends with an incomplete instruction. A provisional 4bpp 64×60 rendering of slot 0 was incoherent stripe/noise, not a recognisable face image.

**Conclusion:** the standard LZS variant is not a valid complete decoder for this block format. Stopping at 1,920 bytes because `0x0780` suggests that size is circular reasoning, not proof. Do not mark the codec, dimensions, or palette as confirmed.

A second, deliberately provisional attempt used the mixed RLE/LZS control ranges discussed for Front Mission 2 portraits. It also failed to parse a complete block consistently. That other format is only a comparison lead, not evidence that these packs use the same codec.

Useful generic background references (not a format identification):

- PSX compression-format survey: https://psx-spx.consoledev.net/dev/ps1/cdr/cdromfileformats/compression/
- Front Mission 2 mixed RLE/LZS portrait-compression discussion: https://forums.qhimm.com/index.php?topic=7365.0

Full numeric trial results are in `VBRBC/inputs/reports/face_pack_survey_2026-12-29.json`, under `compression_trials`.

### 2026-12-29 — scope of the `Pack410.lz` cross-directory match

The surrounding Effects resources were inspected at the top level: `Game/Content/Effects/Pack357.lz` through `Pack420.lz` (64 files). Only `Pack410.lz` has the same eight-offset outer table and it is byte-identical to `Face29.pack` (5,696 bytes; identical Git blob SHA). The other 63 files have different leading structures (examples include `Pack358` `00 88 ...`, `Pack408` `00 A6 ...`, `Pack411` `00 58 ...`, and `Pack412` `4A 10 BB C0`).

This narrows the interpretation: there is one confirmed cross-directory duplicate, but the inspected Effects range does **not** show a broad family of the Face six-slot container. `Pack410.lz` may be a resource copied/reused in a second category; this one instance does not establish a generic Effects loader or common format usage across that directory.


### 2026-12-29 — global payload-block comparison across all 50 packs

A second pass indexed every one of the 300 payload blocks across the full `Face00`–`Face49` corpus. Each candidate fingerprint combines block length and 64-bit FNV-1a. The per-pack identity groups were already established by byte-for-byte comparison; the only cross-file fingerprint groups are accounted for by the known exact duplicate full-pack group.

- 50 packs / 300 payload blocks.
- 237 distinct block fingerprints.
- 31 repeated fingerprint groups total: 25 occur only within a single pack; the remaining 6 occur across three filenames.
- All six cross-file groups are the same slot numbers in `Face23.pack`, `Face25.pack`, and `Face32.pack`. Those three entire files are byte-identical (same Git blob SHA `6b0b137bb34025546073e46ff63c9901c028268e`).
- After collapsing that duplicate-file group, no exact payload block is shared between two different unique Face pack files.

This weighs against a design where common identical eye/mouth/face-part blocks are reused across many different character packs. It is consistent with the six payloads being character-specific states/frames or components, but does not tell us which. Do not assign semantics to slot 0–5 yet.

Full index: `VBRBC/inputs/reports/face_block_cross_index_2026-12-29.json`. Per-pack block fingerprints: `VBRBC/inputs/reports/face_block_hashes_00-09.json` through `face_block_hashes_40-49.json`.

### 2026-12-29 — entropy and direct FM2 codec rejection

A 980-byte raw sample extracted as `Face00.pack` slot 0 was supplied for byte-level inspection. Its SHA-256 is `86db8fb4a3feeda631b5b5f1f53d259ee8fc220bf039723e6b282946dd1a12de`; its 64-bit FNV-1a variant matches the Face00 slot-0 fingerprint `1fdaad74b426b417` in the global block index.

- Shannon byte entropy: 7.624223 bits/byte over the 980-byte block; 7.62791 bits/byte after excluding the four-byte prefix.
- 242 distinct byte values; one-bit fraction 0.43686. Lagged byte correlations for lags 1/2/4/8/16 were approximately −0.0176 / 0.0191 / −0.0201 / −0.0043 / −0.0316.
- Generic decompression probes rejected zlib, raw DEFLATE, gzip, bzip2, xz/LZMA auto, Brotli, LZ4 frame, and LZ4 block.
- Recompressing the sample did not reduce it: zlib level 9 produced 991 bytes, bzip2 1,233 bytes, and LZMA preset 6 produced 1,040 bytes.
- A separate entropy pass across all 300 payload blocks put the range at 7.35974–7.69756 bits/byte (`Face23` slot 2 minimum; `Face31` slot 2 maximum).

These figures support treating the stored blocks as already transformed/high-entropy data, but do not distinguish custom entropy coding from encryption or another packed representation.

#### Direct test of the published Front Mission 2 mixed RLE/LZS control rules

The published FM2 portrait-compression analysis describes a `PB 00 00` file marker and token ranges for literal, RLE, one-byte back-reference, and two-byte back-reference records. Applying those token rules after the Face block's 4-byte prefix gives:

1. First token `5D 97 24`: interpreted as an RLE run of 32 bytes of value `0x97`, followed by 36 literal bytes.
2. Next token begins at compressed offset `0x27`: control `C4`, following bytes `9F 29` → little-endian distance `0x299F` (10,655), while only 68 output bytes have been produced.
3. The back-reference is invalid and the stream cannot be decoded under that published scheme.

The sample prefix is `05 80 07 00`, not `50 42 00 00` (`PB` plus two zero bytes). This is an additional mismatch, not proof that no related derivative exists. Result: **direct FM2 codec reuse is rejected**; a modified derivative remains open only if later code evidence supports it.

Reference: https://forums.qhimm.com/index.php?topic=7365.0 (original control-range discussion and worked references).

Full numeric evidence: `VBRBC/inputs/reports/face_pack_survey_2026-12-29.json`, field `entropy_and_format_tests`.


## 2026-12-29 — original EXE XREF, Face codec recovered, all 300 blocks decoded

The user supplied `VanguardGame.exe.zip`; the ZIP was extracted with Python's standard-library `zipfile` module. The analyzed EXE is PE32+ AMD64, 54,985,728 bytes, SHA-256:

`b00c052b5a68b5aae679e635230d7884d3ce7a947afdb32c2ecd0e3331b8e469`

**Provenance:** this uploaded ZIP is not byte-identical to the ZIP currently stored in the connected VBRBC `main` branch. Findings below apply to the uploaded EXE hash above. The original executable and extracted binary remain outside Git.

### Confirmed Face loader and block format

Static disassembly of VA `0x14278DD70` (RVA `0x0278DD70`) located the Face pack reader/decoder. It validates the six-slot offset table and the common block marker `05 80 07 00`, then expands each payload to `0x780` (1,920) palette indices.

The token grammar recovered directly from the bit-extraction and back-reference branches is:

- **Literal:** `0` control bit followed by a 5-bit palette index (6 bits total).
- **Back-reference:** `1` control bit, 8-bit source position, then a 4-bit length code (13 bits total); decoded copy length is `length_code + 3`.
- Bits are read MSB-first from little-endian 32-bit words. The reader's upper bound is `(block_length & ~3) * 8 - 32`.
- The zero-initialized history is a 256-byte circular buffer. A decoded byte at output position `p` is written to `(p + 0xEE) & 0xFF`; a copy reads forward from `(source + i) & 0xFF`, including overlapping copies.

This is the game's own compact palette-index LZ-style stream. The earlier entropy, generic-compression, and direct FM2 codec probes were useful exclusions, but they are superseded as the primary format investigation: the real decoder is now identified. The FM2 format is not used as the decoder.

### Confirmed palette and image geometry

- `[0x10,0x50)` is a table of 32 little-endian RGB555 words, not merely a palette candidate.
- The decoder creates a 40×48 index canvas (`0x780` bytes).
- The renderer removes a 2-pixel border on each side, leaving 36×44 visible pixels.
- Each RGB555 component is expanded from 5 to 8 bits by `(v << 3) | (v >> 2)`; alpha is set to `0xFF`.
- The visible RGBA buffer is `0x18C0` bytes.
- The six Face00 slots were decoded and visually inspected. They are recognizable, distinct facial images.

The six slots are therefore six full portrait variants. Their exact semantics remain **open**: the static decode alone does not prove that they are six chronological animation frames rather than expression/action alternatives.

### Confirmed in-engine image cache

After creating the visible image, the EXE computes a 32-bit FNV-1a key with initial value `0x811C9DC5` and multiplier `0x01000193`, hashing the 15-bit palette word for each visible pixel (the high bit of the palette's second byte is masked with `0x7F`). Cache entries allocate `0x18E0` bytes, store the key at `+0x1C`, and place the `0x18C0` RGBA buffer at `+0x20`. Matching keys reuse an existing image. The loader's diagnostic format is:

`[Faces43] %d original portraits from the disc, %d different\n`

The code iterates 50 pack records and six payload slots per record. The diagnostic's second runtime value is produced by the image cache; do not infer its number from the 300 payload count.

### Optional numbered PNG override is called from the Face loader

- `cast/%02d.png` is loaded by a helper at RVA `0x0278F210`–`0x027956D1`. It is a separate PNG decoder/override routine, but the Face-pack loader calls it directly at VA `0x14278E989` after creating the decoded-frame DIB. The Face loader passes dimensions plus a metadata/key value carried in its sixth argument; the helper returns a status that controls whether the optional override branch is used.
- `VB_PORTRAITS`, `VB_ANIME_FACES`, and `VB_FACE28_LOG` are read in a configuration function at RVA `0x027D0120`–`0x027D0D02`; these are flags/configuration, not codec tokens.
- `VB43_INK` and `ink/%02d.png` are constructed by a helper at VA `0x14273FDC0` that is called from the same numbered cast-image helper. Both `ink/%02d.png` and `cast/%02d.png` use the same computed 00–23 asset number; their relationship to Face slots 0–5 is still not established.
- The Face loader → numbered cast-PNG override call is confirmed, and both Act28 and that helper are gated by the same `VB_ANIME_FACES` global. A direct call from the Act28 handler into either loader, or a mapping from its blink/lip values to Face slots 0–5, remains unproven. Do not assign blink, lip, or expression labels to slots 0–5 yet.

### Corpus validation

The recovered decoder was checked against the repository's full `Face00.pack`–`Face49.pack` set:

- 50 six-slot packs and 300 payload blocks inspected.
- All 50 outer offset tables passed validation.
- All 300 blocks passed the marker check and decoded without bitstream underflow.
- Every block emitted exactly 1,920 indices; every index was in `0..31`.
- For all blocks, consumed bits fit the executable's bound; the unused tail ranged from 0 to 31 bits.
- Face00's six visible outputs are recognizable portraits, confirming the index stream, palette expansion, and crop together.

A Python standard-library decoder was added at `VBRBC/inputs/tools/face_pack_decode.py`. Its built-in self-test covers literal tokens, overlapping back-references through the circular history, and PNG signature/dimensions; the equivalent synthetic token/PNG checks passed independently. The 300-block corpus check passed using the recovered decoder logic. The VBRBC report `inputs/reports/face_codec_and_exe_xref_2026-12-29.md` records the EXE identity, code addresses, format, cache, and remaining questions.

### Updated next actions

1. Recover the mapping from the 50 pack indices to original character/portrait IDs and dialogue speaker identifiers.
2. Trace the runtime state/command that selects each of the six slots; correlate it with `[Act28]` blink/lip telemetry before assigning semantics.
3. Establish whether `VB_ANIME_FACES`, `VB_FACE28_LOG`, and the numbered `cast/%02d.png` override path converge on the same display layer or remain separate features.
4. Capture the `[Faces43]` diagnostic at runtime and verify its two counts against the pack inventory and unique rendered-image cache.
5. Keep P2b as a research/implementation blocker until one real dialogue sequence is mapped end-to-end. The decoder alone is not an implemented HD animated-portrait replacement.


## 2026-12-29 follow-up — Act28 logger is gated by the same anime-face switch

A second XREF pass tied the diagnostic format and the feature flags to exact globals and code sites:

- `VB_PORTRAITS` is read at VA `0x1427D0268` and stored in global byte `0x1694A57AE`; the action/glyph processor and several related render paths check this global.
- `VB_ANIME_FACES` is read at VA `0x1427D045C` and stored in global byte `0x1694A57BB`. That same global gates branches in the Act28 processor at VAs `0x1426C83CC` and `0x1426C84B4`, and the numbered cast-PNG loader at VA `0x14278F2C4`.
- `VB_FACE28_LOG` is read at VA `0x1427D0B86` and stored in global byte `0x16952F6A4`; the Act28 handler tests that byte at VA `0x1426C8A39` immediately before emitting its diagnostic.

The diagnostic format is:

`[Act28] f=%u lane=%d key=%08x n=%d glyph=%d new=%d choice=%d blink=%u lip=%u\n`

It is emitted at VA `0x1426C8A82` inside the handler at VA `0x1426C43D0` (RVA `0x026C43D0`). One direct caller is at VA `0x1425A85A6`, in caller function RVA `0x025A78F0`–`0x025AC626`.

**Confirmed connection:** the same `VB_ANIME_FACES` feature flag controls an Act28 glyph/action-processing branch and the `cast/%02d.png` numbered image-loading path. The Act28 logger reports explicit `glyph`, `choice`, `blink`, and `lip` fields, so it is now the primary target for reconstructing state-to-image selection.

**Still open:** this shared feature gate does not prove a direct link between the Act28 values and slot 0–5 of the Face pack decoder. No definitive slot-to-state mapping or direct static call between the Face decoder and Act28 handler has been identified yet. Do not equate the six Face pack variants with blink/lip states until that mapping is traced.


## 2026-12-29 follow-up — Act28 blink/lip event packing

A deeper disassembly of the Act28 handler at RVA `0x026C43D0` identified an 11-entry DWORD lookup table in `.rdata` at VA `0x142F608B0`:

`[1, 4, 8, 10, 10, 9, 7, 5, 3, 2, 1]`

The handler calculates an index in the range 0–10 and loads the corresponding table value into `edi` at VAs `0x1426C89EB`–`0x1426C89F4`. That value is passed as the `blink` field of the `[Act28]` diagnostic at VA `0x1426C8A5E`.

A separate value is produced by converting a scaled double from `[r14+0x18]` and is retained in `r12d`; it is passed as the `lip` field at VA `0x1426C8A59`. Another independently calculated/interpolated value is shifted into bits 16–23. The handler builds an event dword in this layout:

- bits 0–7: the selected table value logged as `blink`;
- bits 8–15: the separately calculated value logged as `lip`;
- bits 16–23: another calculated/interpolated component;
- bit 24: set (`0x01000000`).

The dword is stored in the per-item event array at `[rsp + 4*r13 + 0x1B24]` (VA `0x1426C8A31`).

**Confirmed:** blink and lip are separate pieces of state in the Act28 handler's event record; the blink value is selected from an 11-entry lookup table, while lip is calculated separately.

**Still open:** the table's temporal units/phase meaning have not been verified at runtime, and its 11 values are not the six Face pack slots. No direct mapping from these event fields to Face slot 0–5 has yet been established. Do not equate the table or event fields with the Face pack slot index.


## 2026-12-29 follow-up — direct Face loader to cast-PNG call

The call at VA `0x14278E989` inside the Face-pack loader directly invokes the numbered PNG helper at VA `0x14278F210`. The call occurs after the base DIB has been created. The Face loader passes `esi` in `edx`, `r14d` in `r8d`, and `ebx` in `r9d`; `ebx` is the metadata/key value supplied in the Face loader's sixth stack argument. Its caller at VA `0x1427808D0` loads that value from `[rdi + 4*r12 + 0x6B0]`. It is distinct from the Face loader's own six-slot loop counter `r12d`.

The PNG helper takes the incoming key as `ebp`, checks `VB_ANIME_FACES` at VA `0x14278F2C4`, constructs `cast/%02d.png` using the lookup path, and returns a status consumed by the Face loader at VA `0x14278E99B`. The return selects between the override-image path and the fallback/cleanup path.

**Updated conclusion:** numbered cast PNG is an optional replacement/overlay hook integrated into the Face-pack loading route, not a fully independent portrait system. Its lookup key and numbered filename are computed by the helper; they are not established as the Face pack index or the six-slot number. The relation between the Act28 state record and that key is still open.


## 2026-12-29 follow-up — 232 metadata keys map to 24 paired cast/ink asset IDs

The numbered image helper's lookup now resolves as follows:

- A 232-entry DWORD key table is located at VA `0x142F5D040`; all 232 values are unique in the analyzed EXE.
- The helper scans four keys at a time and compares the incoming metadata value passed from the Face loader.
- On a match, it reconstructs the key's ordinal, `r10 = 0..231`.
- It computes `r11 = floor(r10 / 10)` with the reciprocal-multiply sequence (`0xCCCCCCCD`, shift `0x24`), yielding an asset ID `00..23`. Ten key ordinals map to each ID; the final bucket has two keys.
- If no key matches, the helper uses `r10 = 236`, which also resolves to asset ID `23`.
- The same `r11d` is used by both the `ink/%02d.png` path builder (VA `0x14273FDC0`) and the `cast/%02d.png` path formatter (format VA `0x142F90D92`). The ink path helper also receives the configuration lookup key `VB43_INK` (VA `0x142F60C06`).

**Confirmed:** Face metadata keys feed a shared 24-number namespace for the ink/cast PNG pair. This index is computed from a 232-entry lookup table and is distinct from both the FaceNN pack number and the Face loader's six-slot counter. The ten-key grouping does not, by itself, prove ten chronological animation frames.

The current VBRBC tree contains 12 tracked ink files, `Game/assets/ink/00.png`–`11.png`, and no tracked `cast/*.png` files. This is a useful corpus lead, but the exact runtime asset root and fallback behavior remain to be checked.


### Ink PNG sample metadata

The first tracked file `Game/assets/ink/00.png` is 1920×1844, 8-bit RGB (PNG color type 2), non-interlaced, with no alpha channel. This header check applies to `00.png` only; the other 11 tracked ink PNGs have not yet been individually inspected. No visual or compositing role is inferred from this metadata alone.


## 2026-12-29 follow-up — cast/ink lookup keys are image-content fingerprints

The 232-entry table at VA `0x142F5D040` is a table of 32-bit image fingerprints, not an arbitrary sequence of metadata IDs. The EXE helper at VA `0x1426F90D0` computes a 32-bit FNV-1a fingerprint with seed `0x811C9DC5`, multiplier `0x01000193`, over the 36×44 visible image region (source rows 2–45 and columns 2–37). It masks each little-endian RGB555 pixel word with `0x7FFF` before hashing. This is the same construction used by the Face renderer/cache.

The per-entry fingerprints are prepared by the function at VA `0x1426BA320`:
1. It calls `0x1426F90D0` and stores the returned image fingerprint at indexed field `+0x6A0`.
2. It compares descriptor byte `[r8+0x08]` against `[r8+0x10]`, storing the comparison result in indexed field `+0x6F8`.
3. If the bytes differ in the tested direction, it calls the fingerprint helper again in mode `1` and stores that result at `+0x6B0`; otherwise it copies `+0x6A0` to `+0x6B0`.
4. The Face draw/loader wrapper at VA `0x1427808D0` passes `+0x6B0` to the Face loader first; if that returns false, it retries with `+0x6A0`.

Consequently, `+0x6A0` and `+0x6B0` are primary/alternate image-content fingerprint keys, distinct from the FaceNN pack ID and its six-slot loop counter. The alternate key is computed only when the two descriptor bytes satisfy the comparison; the semantic names of those fields and the meaning of helper mode 1 remain unverified.

The numbered-image helper maps a matching fingerprint's ordinal in the 232-entry table to `floor(ordinal/10)`, yielding IDs `00`–`23`. Those same IDs are used for both `cast/%02d.png` and `ink/%02d.png`. This completes the code-level bridge from a decoded image's visual fingerprint to the optional numbered PNG assets.

**Full corpus comparison completed — 2026-12-29:** the FNV-1a key was independently calculated for all 300 decoded FaceNN slots (50 packs × 6 slots) and compared with the 232-entry EXE table:

- 286/300 slot occurrences matched an embedded key.
- The 14 non-matching occurrences collapse to five distinct image fingerprints:
  - EB39D16C: Face47 slots 1 and 5.
  - 780CB83D: Face48 slots 0, 2, 3, 4.
  - 9CC05FBD: Face48 slots 1 and 5.
  - 64742C08: Face49 slots 0, 2, 3, 4.
  - 3FF1429A: Face49 slots 1 and 5.
- All slots in Face00–Face46 match. Face47 has four matches and two misses; Face48 and Face49 have no matches.
- The unmatched-key branch at VA `0x14278F4B8`–`0x14278F4C4` sets ordinal 236 but accepts it only for the exact incoming fingerprint `3FF1429A`, which maps to asset number 23. Any other unmatched key jumps to VA `0x142795359`, where the helper returns false. Therefore the four other unmatched base fingerprints (`EB39D16C`, `780CB83D`, `9CC05FBD`, `64742C08`) are not generically assigned to number 23. The wrapper then retries the other per-entry fingerprint field (`+0x6A0` / `+0x6B0` ordering described above); whether that second key matches depends on the descriptor and has not yet been exhaustively computed for these 14 slot occurrences. `3FF1429A` is the only one of the five unmatched base hashes confirmed to take the number-23 exception path.

This confirms the fingerprint lookup against the complete Face corpus. It does not assign semantic roles to the final three packs or prove whether the PNG path is replacement artwork or a complementary layer.


## 2026-12-29 follow-up — fingerprint helper reads an 8bpp texture from the VRAM mirror

The exact routine at VA 0x1426F90D0 resolves the earlier uncertainty about the mode argument. It does **not** select a separate byte lane or prove a second animation plane.

- The EXE maintains a 0x100000-byte (1 MiB) VRAM mirror at VA 0x1446B4230. Initialization at VA 0x140029B30 clears exactly this size; accessor VA 0x14002A9E0 returns its base.
- The fingerprint helper accepts a packed descriptor pointer. It tests bits 23–24 of the descriptor DWORD at +0x10 with mask 0x01800000 and proceeds only when the value is 0x00800000, matching the 8bpp mode in PSX GPU texture-page encoding.
- From the descriptor at +0x08, it derives the U/V origin and CLUT base. From +0x10, it derives the second U coordinate, texture-page X base (64-word aligned), and texture-page Y bit.
- The initial U is the smaller low-byte U coordinate from the two descriptor DWORDs. The helper adds its mode argument to that U.
- For each visible output pixel (x=2..37, y=2..45), it locates the appropriate 16-bit word in the VRAM mirror, selects the low or high byte according to U parity, treats that byte as an 8-bit palette index, adds the descriptor's CLUT base, and reads the resulting RGB555 word.
- The 15-bit RGB555 word is fed into FNV-1a (seed 0x811C9DC5, multiplier 0x01000193). If an optional output pointer is supplied, the routine also calculates a second FNV-1a value over the selected 8-bit palette indices and writes that value through the pointer.

The caller at VA 0x1426BA320 calculates the primary fingerprint with mode 0. If descriptor byte [+0x08] is greater than byte [+0x10], it calculates the alternate fingerprint with mode 1; otherwise the alternate field duplicates the primary fingerprint.

**Confirmed:** mode 1 increments the starting U coordinate by exactly one 8bpp texel in the same texture/CLUT sampling path. It does not choose another VRAM plane, a second interleaved byte lane, or a separately established animation frame.

**Still open:** the exact semantic names of the descriptor fields and why the caller uses the U+1 sample when the first U coordinate exceeds the second. Treat this as a coordinate/sample variant until the descriptor producer and runtime presentation establish more. Do not label mode 0/1 as blink, lip, expression, or animation frames.


## 2026-12-29 follow-up — ink-first, cast-fallback override order

A focused disassembly of the Face loader's cache setup at VA 0x14278F5E1 shows that the numbered ink and cast paths are not proven to be two composited layers:

1. The helper first builds ink/%02d.png with the shared group number and calls resource resolver VA 0x1427959E0.
2. It stores that resource object in the per-group cache at VA 0x16957DEA0.
3. It tests the cached object's qword at +0x08 (VA 0x14278F607).
4. If +0x08 is nonzero, the code skips construction/loading of cast/%02d.png.
5. If +0x08 is zero, it formats cast/%02d.png at VA 0x142F90D92 and submits it to the same resolver.

Thus the observed order is ink-first, cast-fallback. The cached object's `+0x08` field is specifically its HDC: the resolver creates it with `CreateCompatibleDC(NULL)` at VA `0x142795EBC`, and cleanup releases it with `DeleteDC`; `+0x10` is the HBITMAP from `CreateDIBSection` and is released with `DeleteObject`. A non-null ink HDC therefore suppresses the cast fallback; a missing HDC causes the cast path to be attempted. There is no evidence that these two files are simultaneously alpha-composited as separate layers.

Resource resolver VA 0x1427959E0 has a 12-entry fast path: it constructs and compares the caller's full path against canonical ink/00.png through ink/11.png, then selects the corresponding pre-indexed resource/cache entry. If none matches, it proceeds to the generic full-path cache/loader path rather than rejecting the path. Thus the 00..11 loop is not a hard cap on the shared 00..23 namespace or proof that ink/12..23.png cannot load; higher names use the general path.

VB43_INK is consulted by the ink path builder at VA 0x14273FDC0. Whether the option is a path root, enable switch, or resolver hint remains unresolved.


## 2026-12-29 follow-up — U+1 alternate key does not recover the five unmatched images

The fingerprint helper's mode-1 behavior was tested against the five distinct base images absent from the 232-entry table. Mode 1 shifts the starting U coordinate one 8bpp texel to the right in the same texture/CLUT sample. Recomputing the visible 36×44 RGB555 FNV-1a key with that one-texel shift gives:

| Face source | Base U key | U+1 key | U+1 present in 232-key table? |
|---|---:|---:|---|
| Face47 slots 1/5 | `EB39D16C` | `DE59402A` | No |
| Face48 slots 0/2/3/4 | `780CB83D` | `3FF7EDD3` | No |
| Face48 slots 1/5 | `9CC05FBD` | `FDFFA0A2` | No |
| Face49 slots 0/2/3/4 | `64742C08` | `5FD502E7` | No |
| Face49 slots 1/5 | `3FF1429A` | `2983CC30` | No |

None of these alternate fingerprints occurs in the 232-entry table, and none equals the special no-match key `0x3FF1429A`. For Face00–Face09 and Face10–Face19, the base keys all match the embedded table (60/60 in each range), while none of the tested U+1 keys match. A full U+1 sweep of the remaining ordinary packs is unnecessary to explain the five missing base-image identities.

**Interpretation:** the mode-1 U+1 key does not rescue any of the five unmatched Face images through the normal 232-key lookup. The base key `3FF1429A` remains the only one of the five that can take the explicit ordinal-236 / asset-23 exception. However, the caller only populates `+0x6B0` with the U+1 value when descriptor byte `[+0x08]` is greater than `[+0x10]`; this exact condition has not been runtime-captured for each Face entry. Therefore this is a confirmed key-table comparison, not proof of which key field is selected on every individual slot.


## 2026-12-29 follow-up — eight hard-coded cast fingerprint aliases

Before scanning the 232-entry hash table, the cast helper checks eight additional incoming fingerprint values. Each is rewritten to one of two existing table entries, with a separate stored tag:

| Incoming fingerprint | Rewritten table entry | Table ordinal | Asset group | Stored tag |
|---|---:|---:|---:|---:|
| `EAAC5137`, `7E5DAF0A` | `B5C1AFAA` | 203 | 20 | 1 |
| `04E761AC`, `B944E9C2` | `91F1913F` | 210 | 21 | 0 |
| `A605B56B`, `16587F3B` | `91F1913F` | 210 | 21 | 3 |
| `2509567E`, `6D5761E0` | `91F1913F` | 210 | 21 | 2 |

The two target table words were read directly from the analyzed EXE's 232-entry table at VA `0x142F5D040`: entry 203 is `0xB5C1AFAA`; entry 210 is `0x91F1913F`. The helper resolves these to numbered asset groups 20 and 21. It carries the stored tag in a separate local value (the ordinary non-alias path starts with `r9d = -1`) and sets a separate alias flag in `dil`. The later branch at VA `0x14278F6EC` tests only this value's sign (`sets al`): it distinguishes ordinary `-1` from any nonnegative alias tag, but does not branch separately on 0/1/2/3 in this routine.

**Confirmed:** the eight alias values are hard-coded remapping cases for groups 20 or 21. The stored tag integers 0–3 are separate from the asset group, hash ordinal, FaceNN pack number, and six-slot index; this routine consumes their sign only as an alias/non-alias marker.

**Open:** the purpose of storing the exact tag values 0/1/2/3 is not established by this routine. Do not name them as animation frame, expression, orientation, or crop modes.


## 2026-12-29 follow-up — VB_BASTION_FACE directly selects a portrait fingerprint

The wide setting name `VB_BASTION_FACE` is read by the Act28/portrait handler at VA `0x1426C4540` (handler entry `0x1426C43D0`), gated by `VB_PORTRAITS`. Its value is a path to a control file, not a PNG filename.

The handler rate-limits polling with `GetTickCount64` to once per 0xB4 ticks (180 ms), opens the configured path with `CreateFileW`, and accepts only a 12-byte command in the exact ASCII form `Bastion/1 N\n`, where N is 0–6. On a changed value it emits `[Workshop] Bastion expression %u\n` (format VA `0x142F607C3`).

**Correction to the earlier diagnostic-only interpretation:** the parsed number is also used in portrait selection. It is retained in local `[rsp+0x13C]` (VA `0x1426C4AB1`), compared against current global `0x1695451F8` at VA `0x1426C8C2D`, and then written to that global at VA `0x1426C8F22`.

The cast helper at VA `0x14278F210` recognizes special incoming key `0xF2C60660`. When it sees this sentinel at VA `0x14278F2AB`, it reads N from global `0x1695451F8` (VA `0x14278F2B3`) and substitutes DWORD `table[N]` from the 232-entry FNV fingerprint table at VA `0x142F5D040`. The chosen fingerprint then passes through the normal key lookup. The Face wrapper also incorporates the current Bastion state into its per-entry cache key (read at VA `0x14278E846`, stored at `+0x08` around VA `0x14278E9AF`). The sentinel substitution is performed before the helper checks `VB_ANIME_FACES` at VA `0x14278F2C4`; the flag-off branch still performs the standard 232-key fingerprint lookup, while the flag-on branch additionally processes eight hard-coded key aliases. Thus Bastion's special sentinel path is not inside that eight-alias-only conditional.

The first seven table entries have exact matches among the decoded Face packs:

| Bastion N | Table DWORD / FNV-1a | Exact decoded source | Asset group |
|---:|---|---|---:|
| 0 | `F2C60660` | `Face00.pack` slot 0 | 00 |
| 1 | `B773CAF2` | `Face00.pack` slot 1 | 00 |
| 2 | `A3222765` | `Face00.pack` slot 2 | 00 |
| 3 | `59E732D1` | `Face00.pack` slot 3 | 00 |
| 4 | `CDBB4E65` | `Face00.pack` slot 4 | 00 |
| 5 | `A9224E20` | `Face00.pack` slot 5 | 00 |
| 6 | `39D1AE5A` | `Face01.pack` slot 0 | 00 |

The asset number is `floor(ordinal/10)`, so all seven Bastion states request group `00`. The ordinal N is retained after choosing the group cache: the helper indexes a 28-byte per-key metadata table at VA `0x142F90DB0` and uses N-derived row/column and image-dimension calculations in the subsequent source-region setup. Therefore Bastion N selects a content fingerprint and also participates in per-key image-region selection; it is not reduced to a cache group number alone.

**Confirmed:** `VB_BASTION_FACE` is a file-driven selector for one of seven exact image-content keys. The first six values match all six Face00 slots, and value 6 matches Face01 slot 0. The setting is therefore directly connected to portrait asset selection, not merely Workshop logging.

**Still open:** the semantic names for the seven Bastion states and their precise relationship to expressions or animation timing are not yet established. The exact atlas/source rectangle interpretation of the 28-byte table at `0x142F90DB0` also remains open; do not assign temporal blink/lip labels based only on key order.


## 2026-12-29 follow-up — Bastion ordinal selects per-key source-region metadata

The cast helper preserves the matched 232-table ordinal after using `floor(ordinal/10)` to select the shared ink/cast resource cache. It then uses the original ordinal to select a separate 28-byte per-key metadata record at VA `0x142F90DB0`:

- Record address: `0x142F90DB0 + 28 * ordinal`.
- The DWORD at record offset `+0x14` is read at VA `0x14278F6E7`; five preceding DWORDs are floats at offsets `+0x00..+0x10`, and the final DWORD at `+0x18` is also consumed as a float by the later transform path.
- The integer at `+0x14` has values 0–5 across the 232 records (counts: 0→33, 1→63, 2→41, 3→79, 4→9, 5→7). It is used in a renderer branch selector (including a check equivalent to `mode + 4 == 5`); the semantic name of this mode field is not yet known.
- The original ordinal also derives a base source region from the loaded image dimensions. It computes `column = ordinal % 5` and `row = floor((ordinal % 20) / 5)`. For image width W and height H, base source X is `column * floor(W/10)`, base source Y is `ceil(row*H/4)`, source width is `floor(W/10)`, and source height is `ceil((row+1)*H/4) - ceil(row*H/4)`. The code realizes vertical rounding with `(value + 3) >> 2` for nonnegative dimensions. The selected pixels are then copied/repacked by further buffer operations; this defines the input selection region, not the final displayed output geometry.

For the seven Bastion indices, the current mapping is therefore:

| Bastion N / ordinal | Asset group | Derived column | Derived row | Metadata +0x14 |
|---:|---:|---:|---:|---:|
| 0 | 00 | 0 | 0 | 1 |
| 1 | 00 | 1 | 0 | 3 |
| 2 | 00 | 2 | 0 | 2 |
| 3 | 00 | 3 | 0 | 3 |
| 4 | 00 | 4 | 0 | 4 |
| 5 | 00 | 0 | 1 | 2 |
| 6 | 00 | 1 | 1 | 1 |

**Confirmed:** all seven Bastion choices use group asset 00 but retain separate ordinal-indexed metadata and source-region calculations. The 28-byte record also supplies transform parameters to later rendering code.

**Base source rectangle now resolved:** for `ink/00.png` (1920×1844), the selection is 192×461 pixels. The five X positions are 0, 192, 384, 576, and 768; the four Y positions are 0, 461, 922, and 1383. This is the rectangle read from the resource before later copy/repack/transform operations, not a fully confirmed final atlas cell or screen-space output.

**Still open:** the semantic names for the five floats, integer mode, and last float need labels from the downstream renderer or asset inspection. Do not equate the computed source grid positions to named expressions or animation frames yet.


## 2026-12-29 follow-up — all twelve ink PNGs share the same 1920×1844 RGB canvas

The PNG IHDR headers of all tracked files `Game/assets/ink/00.png`–`11.png` were checked. Every file is 1920×1844, 8-bit RGB (PNG color type 2), non-interlaced, with no alpha channel. This proves matching canvas/encoding but does not establish the images' visual semantics or whether they replace the base Face image.

The `ink/00..11` loop in resolver VA `0x1427959E0` is a pre-indexed fast path: it constructs candidate names and compares them against the supplied full path. When no candidate matches, the function continues into a generic full-path cache/loader route. The generic path routine at VA `0x1426FA730` copies/normalizes the supplied path and constructs a module-relative path using `GetModuleFileNameW` (IAT VA `0x1431A9F90`) before continuing through general resource/file handling. Therefore the 12-entry fast path does not cap the hash-derived asset namespace at 11; higher IDs can continue through the generic path, subject to file availability.


## 2026-12-29 follow-up — shared null callback exposes both VB43_ART and VB43_INK path hooks

The generic path-normalization helper at VA `0x1426FA730` queries the same indirect configuration callback slot at VA `0x1432CF450`, but with UTF-16 key `VB43_ART` (string VA `0x142F5CC7C`). It scans path components for the literal `next43art` and contains a conditional prefix/path-rewrite branch when a nonempty string is returned. This is separate from the `VB43_INK` key used by the indexed ink path builder.

Both keys call through the same callback slot. In the uploaded EXE that slot points to the null stub at VA `0x142842380` (`xor eax,eax; ret`), so neither path hook supplies a prefix in the unmodified binary. These are extension points in the path code, not evidence that the EXE reads active environment variables or ordinary config-file entries. The external mechanism that could replace the callback has not been identified.

## 2026-12-29 follow-up — downstream portrait source warp and resampling recovered

The renderer after the ordinal-specific source crop has now been traced beyond the earlier "copy/repack" boundary.

### Bitmap wrapper object

The 0x30-byte wrapper initialized by resolver VA `0x1427959E0` has the following confirmed fields:

| Offset | Meaning | Evidence |
|---:|---|---|
| `+0x00` | DIB pixel-data pointer | Used as the base for pixel addressing |
| `+0x08` | HDC | Created with `CreateCompatibleDC(NULL)`; destroyed with `DeleteDC` |
| `+0x10` | HBITMAP | Created with `CreateDIBSection`; destroyed with `DeleteObject` |
| `+0x18` | Loaded image width | Used in source row addressing and crop calculations |
| `+0x1C` | Loaded image height | Used in vertical crop calculations |

This also makes the earlier fallback condition precise: `cast/%02d.png` is attempted only when the ink resource did not produce an HDC.

### Intermediate source repack

After selecting the ordinal's base crop, the code calls `GdiFlush` at VA `0x14278F897`, calculates the cropped source pointer, then calls the wrapper at VA `0x142B46720`. That wrapper is a direct thunk to CRT `memmove` (IAT VA `0x1431AAEE0`).

The code moves four source rows at a time into four destination bands at offsets `0x000`, `0x600`, `0xC00`, and `0x1200`; after each four-row group, it advances the destination base by `0x1800`. Each copied row is `4 * floor(image_width/10)` bytes. These are intermediate scratch-buffer bands, not four PNG layers.

### Per-pixel spatial mapping

The code at VAs `0x14278FAEA`–`0x14279166B` then evaluates floating-point coordinate functions for each destination pixel. It consumes all five leading floats from the 28-byte record (`+0x00..+0x10`), its mode DWORD at `+0x14`, and the final float at `+0x18`. The resulting coordinates select neighboring source 32-bit pixels; the routine interpolates their RGB channel values and writes a new 32-bit pixel. The write path ORs `0xFF000000` into every output word, forcing alpha opaque. The internal destination row pointer advances by `0x600` bytes (384 32-bit pixels) per row; this is a work-surface pitch, not a confirmed final screen size.

### Confirmed branches for the +0x14 mode

The integer mode controls actual resampling branches:

- Modes `1` and `5` both satisfy `mode | 4 == 5` and enter the dedicated branch at VA `0x142790034`.
- Mode `2` takes a separate setup branch at VA `0x14278FFA0` and loads coefficient `0.26` from VA `0x142F529E8`.
- Mode `4` selects coefficient `0.43` from the two-entry table near VA `0x142F529D8`.
- Modes `0`, `1`, `3` and `5` start with coefficient `0.36`; modes `1` and `5` then take their additional dedicated branch, while modes `0` and `3` remain on the common path.
- All 33 mode-0 records have all six floating-point fields equal to zero.

Mode counts across the 232 records are `0:33, 1:63, 2:41, 3:79, 4:9, 5:7`. The record fields feed source bounds and per-pixel spatial mapping/interpolation as detailed below; their semantic names as facial features remain unknown.

**Confirmed:** bitmap object layout, fallback condition on HDC, four-band memmove repack, 384-pixel internal row pitch, opaque-alpha RGB interpolation, and the mode-dependent transform branches.

**Still open:** the semantic names of the source-space center/extent values, exact final display bounds, and the artistic/temporal meaning of each mode. Do not equate a mode number or transform value with a specific FaceNN slot, blink phase or dialogue expression until those mappings are separately proven.

## 2026-12-29 correction — source-region row uses a 20-ordinal cycle

A final instruction-level check at VA `0x14278F7FD`–`0x14278F872` confirms that the reciprocal multiply `0xCCCCCCCD` followed by a 36-bit shift computes `q20 = floor(ordinal/20)`, not `floor(ordinal/10)`. The code then forms `rem20 = ordinal - 20*q20 = ordinal % 20` and calculates `row = floor(rem20/5)` via `rem20*0x34 >> 8`. The column is calculated separately as `ordinal % 5`. Therefore the source-coordinate system is five columns by four row bands over each 20-ordinal cycle.

The shared resource group remains `floor(ordinal/10)`, so each numbered 10-key image group occupies two rows of that four-row cycle: even groups use rows 0–1, odd groups use rows 2–3. For the 1920×1844 ink canvas, the four possible Y positions are 0, 461, 922, and 1383. The earlier `%10` row expression and “5×2 per ten-key group” wording were incorrect. Bastion ordinals 0–6 remain unchanged (rows 0 and 1).

## Scope

This record captures a static binary/resource survey relevant to the port's portrait and character-face presentation requirements. It intentionally records only technical identifiers and observed bytes; it does not identify the provenance of the comparison executable or name the external product/build from which the observations were taken.

The executable itself and the large source archive are not stored in Git. Findings below come from a locally generated PE triage report and the separately available small resource file. Offsets printed by the triage report are **file offsets**; they have not yet been converted to PE RVAs or virtual addresses.

## Confirmed — executable string evidence

The local executable contains the following game-specific strings at the file offsets reported by the triage script:

| File offset | Exact string | What the string establishes |
|---:|---|---|
| `0x2EA6571` | `VB_PORTRAITS` | A portrait-specific identifier is present. |
| `0x2F4D008` | `VB_PORTRAITS` | Second occurrence of the identifier. |
| `0x30EFB3C` | `VB_PORTRAITS` | Third occurrence of the identifier. |
| `0x2F4D0AA` | `VB_ANIME_FACES` | An identifier explicitly naming animated faces is present. |
| `0x30EFA54` | `VB_ANIME_FACES` | Second occurrence of the identifier. |
| `0x2F4D0FD` | `VB_FACE28_LOG` | A face-related diagnostic label is present. |
| `0x2F5340F` | `VB_FACE_LOG` | A face-related diagnostic label is present. |
| `0x2F57186` | `VB_BASTION_FACE` (UTF-16LE) | A character-specific face identifier is present. |
| `0x2F4D10B` | `Dialogue` | A dialogue-related label is present in the same string cluster. |

Additional diagnostic format strings:

**`[Cast27]` at `0x2F53AAE`**
```text
[Cast27] f=%u slot=%d id=%08x cel=%08x view=%d action=%d phase=%d mirror=%d talk=%d walk=%d seq=%d ticksLeft=%d slotPhase=%d x=%d y=%d
```

The format exposes logged fields named `cel`, `action`, `phase`, `mirror`, `talk`, `walk`, `seq`, `ticksLeft`, and `slotPhase`. Their exact runtime semantics and ownership are not established by the string alone.

**`[Act28]` at `0x2F5726C`**
```text
[Act28] f=%u lane=%d key=%08x n=%d glyph=%d new=%d choice=%d blink=%u lip=%u
```

The format explicitly logs fields named `blink` and `lip`. This is strong evidence that the associated diagnostic path tracks blink- and lip-named values, but does not yet prove how those values drive visible animation.

Other relevant strings:

- `[Workshop] Bastion expression %u` at `0x2F57163`.
- `[Faces43] %d original portraits from the disc, %d different` at `0x2F876E4`.
- `[Box43] picture letters %d faces %d asks` at `0x2F57925`.

These establish that the executable has distinct portrait/face identifiers, expression-related diagnostics, counters referring to original portraits, and dialogue-adjacent face diagnostics. They do not independently establish the full settings/UI flow or the exact mapping between portrait records and dialogue commands.

## 2026-12-28 — expanded string-cluster context

The user supplied the surrounding output from a Select-String scan with 12 lines of context on each side. The windows overlap, so repeated printed excerpts are not additional occurrences. The notes below deduplicate the visible strings and preserve the report's file offsets.

### Cluster A — portrait/render packet and preview labels

- 0x2EA6571: VB_PORTRAITS.
- Nearby labels in the same reported string region: 0x2EA6915 VB43_PACKETS_ALL, 0x2EA6962 VB43_PACKETS, and 0x2EA6A39 [Preview43] mark %d not found: frame %u ... tone %u.
- 0x2EA6D14: vb-unit: no atlas.

This gives a concrete lead between portrait-related naming and a packet/preview/atlas vocabulary. Proximity in a strings report is not a code cross-reference; it does not yet prove that these labels are consumed by the same function or that the packet records contain portraits.

### Cluster B — dialogue, face identifiers, and scene assets

- 0x2F4D008 VB_PORTRAITS, 0x2F4D0AA VB_ANIME_FACES, and 0x2F4D0FD VB_FACE28_LOG occur in one reported neighborhood.
- 0x2F4D10B is the literal Dialogue.
- Nearby asset names include tactical_walk.png, tactical.png, empty-speech, and several assets/story26-*.png / assets/next43art/*.jpg paths.

This is evidence that the string region contains both face-related identifiers and dialogue/scene asset names. It does not by itself establish which assets are portraits, which are backdrops, or how the dialogue renderer selects them.

### Cluster C — face logging and cast-state telemetry

- 0x2F5340F: VB_FACE_LOG.
- The same reported neighborhood contains several assets/next43art/* paths and 0x2F53AAE [Cast27].

The complete [Cast27] format is:

    [Cast27] f=%u slot=%d id=%08x cel=%08x view=%d action=%d phase=%d mirror=%d talk=%d walk=%d seq=%d ticksLeft=%d slotPhase=%d x=%d y=%d

The field names make this a strong candidate for per-frame/per-slot cast presentation telemetry: it exposes an identity, cel/view, action/phase, mirror, talk/walk, sequence/tick state, and coordinates. Exact field meanings, update cadence, and whether this state drives a portrait, a map/battle actor, or both remain open.

### Cluster D — expression/face-state telemetry and cast image path

- 0x2F57163: [Workshop] Bastion expression %u.
- 0x2F57186: UTF-16LE VB_BASTION_FACE.
- 0x2F5726C: [Act28] f=%u lane=%d key=%08x n=%d glyph=%d new=%d choice=%d blink=%u lip=%u.
- Nearby strings: 0x2F5757A Eink/%02d.png and 0x2F57925 [Box43] picture letters %d faces %d asks.
- Later, 0x2F876E4 [Faces43] %d original portraits from the disc, %d different is followed nearby by 0x2F87722 cast/%02d.png.

The [Act28] fields explicitly include blink and lip, alongside lane/key/glyph/choice fields. The adjacent Bastion expression label makes an expression-related path a plausible interpretation, but only xrefs and runtime observations can establish ownership. The literal cast/%02d.png is a useful candidate path for cast imagery; its exact relation to the [Faces43] counter and the FaceXX.pack records is not yet proven. [Box43] is only a counter format at this stage; do not assume it is a portrait-selection UI.

### Cluster E — image-decoder boundary

- 0x30EFA54 VB_ANIME_FACES and 0x30EFB3C VB_PORTRAITS are followed by generic texture-image validation messages.
- One nearby decoder diagnostic is 0x30F01A4 animated WebP texture images are unsupported.

This confirms a generic image-decoding path rejects animated WebP. It does not yet prove that the portrait/face loader uses that decoder. Do not select animated WebP as the external portrait animation format until the actual loader and its accepted formats have been traced.

### Updated working model — still provisional

The contextual scan now suggests at least two observable state/reporting areas worth tracing separately:

1. Cast/cel presentation state: [Cast27], with slot/identity/cel/action/phase/talk/walk/sequence/tick/position fields, in the same string neighborhood as VB_FACE_LOG and scene-asset paths.
2. Expression/face activity: [Act28], with lane/key/glyph/choice plus blink and lip, near the Bastion expression/face labels.

Portrait/resource presentation has a further lead in VB_PORTRAITS, VB_ANIME_FACES, VB43_PACKETS, preview/atlas labels, [Faces43], and the cast/%02d.png path. These areas may be connected, but the strings alone do not prove a single shared animation system, a shared record format, or a direct FaceXX.pack mapping.

A nearby string %u model %d faces %u triangles %u at 0x2F4CF66 is explicitly model/triangle-oriented context; its word faces must not be conflated with character portraits without further evidence.

## Next analysis update

1. Read the PE section table from the local triage summary.json and convert each relevant file offset to its containing section and RVA. Keep file offsets, RVAs, and VAs distinct.
2. Recover xrefs to VB_PORTRAITS, VB_ANIME_FACES, VB_FACE_LOG, VB_FACE28_LOG, [Cast27], [Act28], [Faces43], and the cast/%02d.png path. Group xrefs by containing function rather than by string proximity.
3. Trace the value producers for Cast27's cel/action/phase/seq/ticksLeft and Act28's blink/lip; determine whether the update clocks and identity keys converge.
4. Trace the file-open/resource-lookup path for cast/%02d.png and FaceXX.pack; establish whether these are independent assets or alternate stages of one lookup.
5. Keep the current binary-format boundary: no claim that the six large Face00.pack intervals are frames, expressions, or tracks until their schema is decoded.
## Confirmed — small resource container

The available `Face00.pack` has:

- Size: **6,092 bytes**.
- SHA-256: `9f92c7e6bf4fe4165c124240911918eb0368bf613fe345b1adfe16616d97aae3`.
- Its first 16 bytes decode as eight little-endian 16-bit offsets:

```text
0x0010, 0x0050, 0x0424, 0x0834,
0x0BEC, 0x1020, 0x13EC, 0x17CC
```

The offsets are monotonic, in range, and the final value equals the file length. They delimit seven data intervals:

| Interval | Size | Observed bytes / notes |
|---|---:|---|
| `0x0010–0x0050` | 64 | 32 little-endian 16-bit values. Their meaning is unknown; do not label them a palette without further proof. |
| `0x0050–0x0424` | 980 | Begins `05 80 07 00`. |
| `0x0424–0x0834` | 1,040 | Begins `05 80 07 00`. |
| `0x0834–0x0BEC` | 952 | Begins `05 80 07 00`. |
| `0x0BEC–0x1020` | 1,076 | Begins `05 80 07 00`. |
| `0x1020–0x13EC` | 972 | Begins `05 80 07 00`. |
| `0x13EC–0x17CC` | 992 | Begins `05 80 07 00`. |

The six larger intervals therefore share a four-byte prefix but have different lengths and high measured byte entropy (approximately 7.55–7.65 bits/byte). This is consistent with structured or encoded payloads, but does not identify a codec or semantic record type.

The inventory file `made.json` lists paths `Portraits/Face00.pack` through `Portraits/Face49.pack`. That inventory is a path list only; it does not describe the internal records or prove that all 50 payloads have identical layout.

## 2026-12-28 — direct inspection of Face00.pack block 0

Re-read the available 6,092-byte resource directly and rechecked its SHA-256: `9f92c7e6bf4fe4165c124240911918eb0368bf613fe345b1adfe16616d97aae3`.

### Confirmed byte layout

- The eight little-endian 16-bit offsets are `0x0010, 0x0050, 0x0424, 0x0834, 0x0BEC, 0x1020, 0x13EC, 0x17CC`.
- All eight offsets are 4-byte aligned. The first interval is exactly 64 bytes and consists of 32 little-endian 16-bit words.
- Those 32 words contain 28 distinct values; the repeated values are `0x0460` (twice), `0x3400` (twice), and `0x0400` (three times).
- Interpreted as 15-bit PS1-style RGB555 (`R` in bits 0–4, `G` in bits 5–9, `B` in bits 10–14), the values form a visually coherent colour ramp/table: light neutral and warm skin-like tones, darker red/brown and green tones, and a few very dark blue/near-black values. No word has bit 15 set.
- This materially strengthens the hypothesis that the 64-byte interval is a colour lookup table/CLUT-like structure. It is still **not confirmed**: no loader xref, rendering use, or independent second resource has yet established that interpretation. Do not yet label it a proven palette in format documentation.

### Confirmed payload observations

- The six following intervals have sizes `980, 1040, 952, 1076, 972, 992` bytes; all sizes are multiples of four.
- Each begins with the identical four bytes `05 80 07 00`.
- Direct trials of zlib, gzip, bzip2, xz/lzma and raw DEFLATE at candidate starts within the first 16 bytes produced no successful decode. This only rules out those tested wrappers/streams at those offsets; it does not rule out LZ4, Zstandard, a custom codec, encryption, or an untested framing scheme.
- The common prefix and high entropy remain unexplained. Do not infer frame count, image dimensions, expression count, or codec from these observations.

### Evidence status

- **Confirmed:** a 32-word/64-byte table-like interval; 28 distinct 16-bit values; RGB555 interpretation produces plausible coherent colours; six aligned payload intervals with a shared four-byte prefix.
- **Inferred:** the first interval is likely a palette/CLUT or colour table.
- **Open:** exact colour packing/orientation and alpha semantics; who consumes the table; meaning of `05 80 07 00`; payload codec and record type; whether the six payloads represent frames, parts, expressions, or something else.

### Next

1. Continue with the PE section table and code cross-references; the actual `summary.json` output is not currently present in the accessible Library.
2. Get the local `summary.json` section rows (or the executable itself) so the relevant report offsets can be mapped to section/RVA/VA.
3. Obtain at least one more individual Face package before treating the Face00 layout as a family-wide invariant.

## Evidence boundaries

### Confirmed

- The executable contains identifiers for portraits, animated faces, face diagnostics, expressions, and dialogue-adjacent face reporting.
- The `[Act28]` diagnostic format logs `blink` and `lip` fields.
- The `[Cast27]` diagnostic format logs cel/action/phase/talk/walk/sequence/tick-related fields.
- `Face00.pack` has an eight-entry little-endian offset table delimiting seven intervals, one 64-byte interval followed by six larger intervals with the same four-byte prefix.

### Inferred — not yet accepted as format facts

- The identifiers suggest separate but related portrait and animated-face code paths.
- The `blink` and `lip` fields suggest face animation state is represented in a diagnostic data path.
- The six larger intervals may be records belonging to one portrait/face resource. They must **not** yet be called six frames, six expressions, or six animation tracks.

### Open

- Which functions reference the strings and which code paths emit the diagnostic records.
- Conversion of report file offsets to PE RVA/VA using the section table.
- Whether `VB_PORTRAITS` and `VB_ANIME_FACES` are feature names, package names, log categories, or a mixture.
- The exact binary schema of the seven `Face00.pack` intervals.
- Whether the first 64-byte interval is a palette, index table, descriptor table, or another structure.
- The role of the common `05 80 07 00` prefix.
- The relationship between face records, speaker/dialogue identifiers, expression selection, blink/lip updates, and timing.
- The mapping from the 50 inventory paths to character IDs and original source portrait/dialogue mapping.

## Next analysis steps

1. Read the PE section table from the local triage `summary.json` and map each listed file offset to its containing section and RVA. Do not treat raw file offsets as runtime addresses.
2. Locate code/data cross-references to `VB_PORTRAITS`, `VB_ANIME_FACES`, `VB_FACE_LOG`, `VB_FACE28_LOG`, and the `[Act28]` / `[Cast27]` format strings. Recover the containing functions and call sites before assigning semantics.
3. Inspect the local code around the `[Act28]` and `[Cast27]` emitters; trace producers of the logged `blink`, `lip`, `cel`, `action`, `phase`, and `seq` values.
4. Parse the seven `Face00.pack` intervals independently. Compare another individual Face package only if it is already present locally; no full archive upload is required.
5. Connect the executable's resource lookup and dialogue dispatch to the resource record schema. Only then choose an implementation representation (frame sequence, layered parts, skeletal animation, or other).
6. Keep the port requirement explicit: HD character portraits must retain animation and expression changes; a static one-image-per-character replacement is not sufficient. Preserve an original/HD category switch and the established character/dialogue mapping.

## Implementation constraint

Do not choose a portrait animation technology from the current evidence. First establish record boundaries, function references, runtime update cadence, and dialogue/character mapping. Treat the current findings as a reverse-engineering checkpoint, not an implemented feature.

## 2026-12-28 — PE file-offset to RVA/VA mapping

The user ran the report-derived section mapping against the same executable and supplied the complete section table. The relevant strings all fall inside `.rdata`; none of the listed offsets is in the overlay.

PE image base: `0x140000000`.

| File offset | Section | RVA | VA |
|---:|---|---:|---:|
| `0x2EA6571` | `.rdata` | `0x02EA7771` | `0x142EA7771` |
| `0x2EA6915` | `.rdata` | `0x02EA7B15` | `0x142EA7B15` |
| `0x2EA6962` | `.rdata` | `0x02EA7B62` | `0x142EA7B62` |
| `0x2EA6A39` | `.rdata` | `0x02EA7C39` | `0x142EA7C39` |
| `0x2EA6D14` | `.rdata` | `0x02EA7F14` | `0x142EA7F14` |
| `0x2F4D008` | `.rdata` | `0x02F4E208` | `0x142F4E208` |
| `0x2F4D0AA` | `.rdata` | `0x02F4E2AA` | `0x142F4E2AA` |
| `0x2F4D0FD` | `.rdata` | `0x02F4E2FD` | `0x142F4E2FD` |
| `0x2F4D10B` | `.rdata` | `0x02F4E30B` | `0x142F4E30B` |
| `0x2F5340F` | `.rdata` | `0x02F5460F` | `0x142F5460F` |
| `0x2F53AAE` | `.rdata` | `0x02F54CAE` | `0x142F54CAE` |
| `0x2F57163` | `.rdata` | `0x02F58363` | `0x142F58363` |
| `0x2F57186` | `.rdata` | `0x02F58386` | `0x142F58386` |
| `0x2F5726C` | `.rdata` | `0x02F5846C` | `0x142F5846C` |
| `0x2F5757A` | `.rdata` | `0x02F5877A` | `0x142F5877A` |
| `0x2F57925` | `.rdata` | `0x02F58B25` | `0x142F58B25` |
| `0x2F876E4` | `.rdata` | `0x02F888E4` | `0x142F888E4` |
| `0x2F87722` | `.rdata` | `0x02F88922` | `0x142F88922` |
| `0x30EFA54` | `.rdata` | `0x030F0C54` | `0x1430F0C54` |
| `0x30EFB3C` | `.rdata` | `0x030F0D3C` | `0x1430F0D3C` |
| `0x30F01A4` | `.rdata` | `0x030F13A4` | `0x1430F13A4` |

### Section layout relevant to the mapping

- `.text`: RVA `0x1000`, raw offset `0x400`, raw size `0x2B3EA00`, virtual size `0x2B3E966`.
- `.rdata`: RVA `0x02B40000`, raw offset `0x02B3EE00`, raw size `0x71C800`, virtual size `0x71C704`.
- ImageBase `0x140000000`; the displayed VA values are `ImageBase + RVA`.
- The target strings are therefore all mapped image data in `.rdata`, making RIP-relative code references and possible pointer-table indirections the next useful search targets.

### Evidence boundary

The mapping establishes the address translation and section membership only. It does **not** identify any referencing instruction, containing function, code path, or caller. Those require disassembly/xref evidence from the executable bytes.

### Next action

Run a read-only AMD64 string-xref scan over `.text` for the mapped `.rdata` addresses and check pointer-sized references in mapped data sections. Validate candidate instruction references with an x86-64 decoder before treating them as code xrefs. Keep the executable itself and raw report outside Git.

## 2026-12-29 — complete 50-pack survey and cross-resource identity

A complete binary survey was made of `Face00.pack` through `Face49.pack` from the connected private input corpus. All 50 files were read as actual binary blobs, not Git LFS pointer stubs. The detailed per-file inventory and Git blob IDs are recorded in `VBRBC/inputs/reports/face_pack_survey_2026-12-29.json`.

### Common container structure — confirmed in all 50 files

- File sizes range from 2,592 to 6,516 bytes.
- Bytes `0x00–0x0F` are eight little-endian 16-bit offsets.
- The first two offsets are always `0x10` and `0x50`.
- The interval `[0x10, 0x50)` is 64 bytes / 32 little-endian 16-bit values. This remains a palette/CLUT candidate; the pixel/index interpretation has not yet been decoded.
- The remaining table entries delimit exactly six payload blocks per file.
- All offset tables are monotonic, remain within the file, and end exactly at EOF.
- All 300 payload blocks begin with `05 80 07 00`.
- Payload lengths range from 404 to **1,132** bytes. (The earlier preliminary maximum of 1,116 bytes was incorrect; `Face09` contains a 1,132-byte block.)

### Six-block identity patterns

The pattern digits below label byte-identical payload groups in slot order 0–5. For example, `010001` means A,B,A,A,A,B. These are exact byte comparisons, not visual similarity estimates.

| Pattern | Unique payloads | Packs | Count |
|---|---:|---|---:|
| `012345` | 6 | All packs except those listed below | 35 |
| `012002` | 3 | `Face15`, `Face35` | 2 |
| `012304` | 5 | `Face27` | 1 |
| `010002` | 3 | `Face36` | 1 |
| `010001` | 2 | `Face37`, `Face39`, `Face41`, `Face47`, `Face48`, `Face49` | 6 |
| `000000` | 1 | `Face38`, `Face40` | 2 |
| `012001` | 3 | `Face43` | 1 |
| `012221` | 3 | `Face44` | 1 |
| `012341` | 5 | `Face46` | 1 |

Overall unique-payload distribution: 35 packs have six unique blocks; 2 have five; 5 have three; 6 have two; and 2 have one.

### Palette-candidate observations

- 46 packs contain 32 unique 16-bit words in the 64-byte candidate region.
- `Face00` contains 28 unique words.
- `Face23`, `Face25`, and `Face32` contain 17 unique words.
- The 32-word region is consistent with a small colour/index table, and the earlier RGB555 interpretation of `Face00` looks plausible, but it is not yet a decoded/confirmed CLUT. Keep that distinction in code and documentation.

### Exact duplicates and cross-directory identity

- `Face23.pack`, `Face25.pack`, and `Face32.pack` are byte-identical. Their Git blob SHA is `6b0b137bb34025546073e46ff63c9901c028268e`.
- `Face29.pack` is byte-identical to `Game/Content/Effects/Pack410.lz` (both 5,696 bytes; Git blob SHA `d6cdd5334259c6d5f29198d90a8f0026d1b8cee5`). This is an exact cross-directory resource identity, not merely a matching header or size.
- Comparing the 50 face-pack blob IDs against all 537 `.lz` files found exactly one cross-directory match: `Face29.pack` / `Effects/Pack410.lz`.

The `Pack410.lz` identity is a significant new lead: the six-slot container bytes are not exclusive to files named as portraits. It may be a generic six-payload visual-resource format reused by another content category. The path name alone does not establish semantic ownership.

### Codec status and evidence boundary

- The four-byte block prefix `05 80 07 00` is common to all 300 blocks, but its meaning is unknown: record magic, codec header, dimensions/format marker, or part of the compressed stream are all still possible.
- Common zlib/gzip/bzip2/xz/raw-DEFLATE attempts did not decode the inspected `Face00` block. No accepted pixel stream or image has yet been produced.
- Six payload slots and exact reuse patterns are confirmed. They are **not yet proven to be six animation frames**, named expressions, or blink/lip states.
- The cross-directory duplicate establishes byte identity and shared structure, not the role of `Pack410.lz`.

### Next actions

1. Decode one payload block from a six-unique pack and one from a fully repeated pack (`Face38` or `Face40`); try to identify the codec and output dimensions.
2. Test the 32-word region as RGB555/RGB5551 or another palette format only after obtaining an index/pixel plane.
3. Examine `Effects/Pack410.lz` in its surrounding effect-resource context; check whether its runtime path shares the same loader as the face-pack path.
4. Once a visual decode exists, correlate the six slots against `[Act28]` `blink`/`lip` telemetry. Do not assign semantics before that.
5. Continue to treat `[Cast27]` actor/cel state as a separate path until PE XREFs prove a relationship.

### Candidate relationship to the `[Faces43]` counter

The directory contains 50 numbered pack files but only 48 distinct complete-file byte sequences: `Face23`, `Face25`, and `Face32` are one exact duplicate group. This raises a testable hypothesis that the diagnostic `[Faces43] %d original portraits from the disc, %d different` may distinguish the number of original portrait IDs from the number of distinct underlying portrait records.

Do **not** record the expected counter values as confirmed. The second count may be based on decoded image identity or a different runtime key, and the face-pack byte identity has not yet been visually correlated with the counter implementation. Confirm through the `[Faces43]` function or a runtime log capture.

### 2026-12-29 — codec probes for the common block prefix

The leading bytes `05 80 07 00` invite one possible interpretation: a type/version byte `05` followed by a little-endian 24-bit target size `0x0780` (1,920 bytes). This is only a hypothesis. A trial against the six `Face00` blocks tested a common PSX LZS variant with a 4-KiB ring, initial fill `0x20`, write index `0xFEE`, LSB-first control bits, and the usual 12-bit reference-position / 4-bit length token.

With an artificial output stop at 1,920 bytes, the trial produced the following source consumption:

| Face00 slot | Bytes after prefix | Source consumed at 1,920 output | Bytes left |
|---:|---:|---:|---:|
| 0 | 976 | 551 | 425 |
| 1 | 1,036 | 569 | 467 |
| 2 | 948 | 558 | 390 |
| 3 | 1,072 | 557 | 515 |
| 4 | 968 | 551 | 417 |
| 5 | 988 | 554 | 434 |

The output under this variant is dominated by the ring's initial `0x20` fill (about 90.7–91.7% of the first 1,920 output bytes). Continuing through the whole source yields inconsistent output lengths (3,218–3,834 bytes) and each block ends with an incomplete instruction. A provisional 4bpp 64×60 rendering of slot 0 was incoherent stripe/noise, not a recognisable face image.

**Conclusion:** the standard LZS variant is not a valid complete decoder for this block format. Stopping at 1,920 bytes because `0x0780` suggests that size is circular reasoning, not proof. Do not mark the codec, dimensions, or palette as confirmed.

A second, deliberately provisional attempt used the mixed RLE/LZS control ranges discussed for Front Mission 2 portraits. It also failed to parse a complete block consistently. That other format is only a comparison lead, not evidence that these packs use the same codec.

Useful generic background references (not a format identification):

- PSX compression-format survey: https://psx-spx.consoledev.net/dev/ps1/cdr/cdromfileformats/compression/
- Front Mission 2 mixed RLE/LZS portrait-compression discussion: https://forums.qhimm.com/index.php?topic=7365.0

Full numeric trial results are in `VBRBC/inputs/reports/face_pack_survey_2026-12-29.json`, under `compression_trials`.

### 2026-12-29 — scope of the `Pack410.lz` cross-directory match

The surrounding Effects resources were inspected at the top level: `Game/Content/Effects/Pack357.lz` through `Pack420.lz` (64 files). Only `Pack410.lz` has the same eight-offset outer table and it is byte-identical to `Face29.pack` (5,696 bytes; identical Git blob SHA). The other 63 files have different leading structures (examples include `Pack358` `00 88 ...`, `Pack408` `00 A6 ...`, `Pack411` `00 58 ...`, and `Pack412` `4A 10 BB C0`).

This narrows the interpretation: there is one confirmed cross-directory duplicate, but the inspected Effects range does **not** show a broad family of the Face six-slot container. `Pack410.lz` may be a resource copied/reused in a second category; this one instance does not establish a generic Effects loader or common format usage across that directory.


### 2026-12-29 — global payload-block comparison across all 50 packs

A second pass indexed every one of the 300 payload blocks across the full `Face00`–`Face49` corpus. Each candidate fingerprint combines block length and 64-bit FNV-1a. The per-pack identity groups were already established by byte-for-byte comparison; the only cross-file fingerprint groups are accounted for by the known exact duplicate full-pack group.

- 50 packs / 300 payload blocks.
- 237 distinct block fingerprints.
- 31 repeated fingerprint groups total: 25 occur only within a single pack; the remaining 6 occur across three filenames.
- All six cross-file groups are the same slot numbers in `Face23.pack`, `Face25.pack`, and `Face32.pack`. Those three entire files are byte-identical (same Git blob SHA `6b0b137bb34025546073e46ff63c9901c028268e`).
- After collapsing that duplicate-file group, no exact payload block is shared between two different unique Face pack files.

This weighs against a design where common identical eye/mouth/face-part blocks are reused across many different character packs. It is consistent with the six payloads being character-specific states/frames or components, but does not tell us which. Do not assign semantics to slot 0–5 yet.

Full index: `VBRBC/inputs/reports/face_block_cross_index_2026-12-29.json`. Per-pack block fingerprints: `VBRBC/inputs/reports/face_block_hashes_00-09.json` through `face_block_hashes_40-49.json`.

### 2026-12-29 — entropy and direct FM2 codec rejection

A 980-byte raw sample extracted as `Face00.pack` slot 0 was supplied for byte-level inspection. Its SHA-256 is `86db8fb4a3feeda631b5b5f1f53d259ee8fc220bf039723e6b282946dd1a12de`; its 64-bit FNV-1a variant matches the Face00 slot-0 fingerprint `1fdaad74b426b417` in the global block index.

- Shannon byte entropy: 7.624223 bits/byte over the 980-byte block; 7.62791 bits/byte after excluding the four-byte prefix.
- 242 distinct byte values; one-bit fraction 0.43686. Lagged byte correlations for lags 1/2/4/8/16 were approximately −0.0176 / 0.0191 / −0.0201 / −0.0043 / −0.0316.
- Generic decompression probes rejected zlib, raw DEFLATE, gzip, bzip2, xz/LZMA auto, Brotli, LZ4 frame, and LZ4 block.
- Recompressing the sample did not reduce it: zlib level 9 produced 991 bytes, bzip2 1,233 bytes, and LZMA preset 6 produced 1,040 bytes.
- A separate entropy pass across all 300 payload blocks put the range at 7.35974–7.69756 bits/byte (`Face23` slot 2 minimum; `Face31` slot 2 maximum).

These figures support treating the stored blocks as already transformed/high-entropy data, but do not distinguish custom entropy coding from encryption or another packed representation.

#### Direct test of the published Front Mission 2 mixed RLE/LZS control rules

The published FM2 portrait-compression analysis describes a `PB 00 00` file marker and token ranges for literal, RLE, one-byte back-reference, and two-byte back-reference records. Applying those token rules after the Face block's 4-byte prefix gives:

1. First token `5D 97 24`: interpreted as an RLE run of 32 bytes of value `0x97`, followed by 36 literal bytes.
2. Next token begins at compressed offset `0x27`: control `C4`, following bytes `9F 29` → little-endian distance `0x299F` (10,655), while only 68 output bytes have been produced.
3. The back-reference is invalid and the stream cannot be decoded under that published scheme.

The sample prefix is `05 80 07 00`, not `50 42 00 00` (`PB` plus two zero bytes). This is an additional mismatch, not proof that no related derivative exists. Result: **direct FM2 codec reuse is rejected**; a modified derivative remains open only if later code evidence supports it.

Reference: https://forums.qhimm.com/index.php?topic=7365.0 (original control-range discussion and worked references).

Full numeric evidence: `VBRBC/inputs/reports/face_pack_survey_2026-12-29.json`, field `entropy_and_format_tests`.


## 2026-12-29 — original EXE XREF, Face codec recovered, all 300 blocks decoded

The user supplied `VanguardGame.exe.zip`; the ZIP was extracted with Python's standard-library `zipfile` module. The analyzed EXE is PE32+ AMD64, 54,985,728 bytes, SHA-256:

`b00c052b5a68b5aae679e635230d7884d3ce7a947afdb32c2ecd0e3331b8e469`

**Provenance:** this uploaded ZIP is not byte-identical to the ZIP currently stored in the connected VBRBC `main` branch. Findings below apply to the uploaded EXE hash above. The original executable and extracted binary remain outside Git.

### Confirmed Face loader and block format

Static disassembly of VA `0x14278DD70` (RVA `0x0278DD70`) located the Face pack reader/decoder. It validates the six-slot offset table and the common block marker `05 80 07 00`, then expands each payload to `0x780` (1,920) palette indices.

The token grammar recovered directly from the bit-extraction and back-reference branches is:

- **Literal:** `0` control bit followed by a 5-bit palette index (6 bits total).
- **Back-reference:** `1` control bit, 8-bit source position, then a 4-bit length code (13 bits total); decoded copy length is `length_code + 3`.
- Bits are read MSB-first from little-endian 32-bit words. The reader's upper bound is `(block_length & ~3) * 8 - 32`.
- The zero-initialized history is a 256-byte circular buffer. A decoded byte at output position `p` is written to `(p + 0xEE) & 0xFF`; a copy reads forward from `(source + i) & 0xFF`, including overlapping copies.

This is the game's own compact palette-index LZ-style stream. The earlier entropy, generic-compression, and direct FM2 codec probes were useful exclusions, but they are superseded as the primary format investigation: the real decoder is now identified. The FM2 format is not used as the decoder.

### Confirmed palette and image geometry

- `[0x10,0x50)` is a table of 32 little-endian RGB555 words, not merely a palette candidate.
- The decoder creates a 40×48 index canvas (`0x780` bytes).
- The renderer removes a 2-pixel border on each side, leaving 36×44 visible pixels.
- Each RGB555 component is expanded from 5 to 8 bits by `(v << 3) | (v >> 2)`; alpha is set to `0xFF`.
- The visible RGBA buffer is `0x18C0` bytes.
- The six Face00 slots were decoded and visually inspected. They are recognizable, distinct facial images.

The six slots are therefore six full portrait variants. Their exact semantics remain **open**: the static decode alone does not prove that they are six chronological animation frames rather than expression/action alternatives.

### Confirmed in-engine image cache

After creating the visible image, the EXE computes a 32-bit FNV-1a key with initial value `0x811C9DC5` and multiplier `0x01000193`, hashing the 15-bit palette word for each visible pixel (the high bit of the palette's second byte is masked with `0x7F`). Cache entries allocate `0x18E0` bytes, store the key at `+0x1C`, and place the `0x18C0` RGBA buffer at `+0x20`. Matching keys reuse an existing image. The loader's diagnostic format is:

`[Faces43] %d original portraits from the disc, %d different\n`

The code iterates 50 pack records and six payload slots per record. The diagnostic's second runtime value is produced by the image cache; do not infer its number from the 300 payload count.

### Optional numbered PNG override is called from the Face loader

- `cast/%02d.png` is loaded by a helper at RVA `0x0278F210`–`0x027956D1`. It is a separate PNG decoder/override routine, but the Face-pack loader calls it directly at VA `0x14278E989` after creating the decoded-frame DIB. The Face loader passes dimensions plus a metadata/key value carried in its sixth argument; the helper returns a status that controls whether the optional override branch is used.
- `VB_PORTRAITS`, `VB_ANIME_FACES`, and `VB_FACE28_LOG` are read in a configuration function at RVA `0x027D0120`–`0x027D0D02`; these are flags/configuration, not codec tokens.
- `VB43_INK` and `ink/%02d.png` are constructed by a helper at VA `0x14273FDC0` that is called from the same numbered cast-image helper. Both `ink/%02d.png` and `cast/%02d.png` use the same computed 00–23 asset number; their relationship to Face slots 0–5 is still not established.
- The Face loader → numbered cast-PNG override call is confirmed, and both Act28 and that helper are gated by the same `VB_ANIME_FACES` global. A direct call from the Act28 handler into either loader, or a mapping from its blink/lip values to Face slots 0–5, remains unproven. Do not assign blink, lip, or expression labels to slots 0–5 yet.

### Corpus validation

The recovered decoder was checked against the repository's full `Face00.pack`–`Face49.pack` set:

- 50 six-slot packs and 300 payload blocks inspected.
- All 50 outer offset tables passed validation.
- All 300 blocks passed the marker check and decoded without bitstream underflow.
- Every block emitted exactly 1,920 indices; every index was in `0..31`.
- For all blocks, consumed bits fit the executable's bound; the unused tail ranged from 0 to 31 bits.
- Face00's six visible outputs are recognizable portraits, confirming the index stream, palette expansion, and crop together.

A Python standard-library decoder was added at `VBRBC/inputs/tools/face_pack_decode.py`. Its built-in self-test covers literal tokens, overlapping back-references through the circular history, and PNG signature/dimensions; the equivalent synthetic token/PNG checks passed independently. The 300-block corpus check passed using the recovered decoder logic. The VBRBC report `inputs/reports/face_codec_and_exe_xref_2026-12-29.md` records the EXE identity, code addresses, format, cache, and remaining questions.

### Updated next actions

1. Recover the mapping from the 50 pack indices to original character/portrait IDs and dialogue speaker identifiers.
2. Trace the runtime state/command that selects each of the six slots; correlate it with `[Act28]` blink/lip telemetry before assigning semantics.
3. Establish whether `VB_ANIME_FACES`, `VB_FACE28_LOG`, and the numbered `cast/%02d.png` override path converge on the same display layer or remain separate features.
4. Capture the `[Faces43]` diagnostic at runtime and verify its two counts against the pack inventory and unique rendered-image cache.
5. Keep P2b as a research/implementation blocker until one real dialogue sequence is mapped end-to-end. The decoder alone is not an implemented HD animated-portrait replacement.


## 2026-12-29 follow-up — Act28 logger is gated by the same anime-face switch

A second XREF pass tied the diagnostic format and the feature flags to exact globals and code sites:

- `VB_PORTRAITS` is read at VA `0x1427D0268` and stored in global byte `0x1694A57AE`; the action/glyph processor and several related render paths check this global.
- `VB_ANIME_FACES` is read at VA `0x1427D045C` and stored in global byte `0x1694A57BB`. That same global gates branches in the Act28 processor at VAs `0x1426C83CC` and `0x1426C84B4`, and the numbered cast-PNG loader at VA `0x14278F2C4`.
- `VB_FACE28_LOG` is read at VA `0x1427D0B86` and stored in global byte `0x16952F6A4`; the Act28 handler tests that byte at VA `0x1426C8A39` immediately before emitting its diagnostic.

The diagnostic format is:

`[Act28] f=%u lane=%d key=%08x n=%d glyph=%d new=%d choice=%d blink=%u lip=%u\n`

It is emitted at VA `0x1426C8A82` inside the handler at VA `0x1426C43D0` (RVA `0x026C43D0`). One direct caller is at VA `0x1425A85A6`, in caller function RVA `0x025A78F0`–`0x025AC626`.

**Confirmed connection:** the same `VB_ANIME_FACES` feature flag controls an Act28 glyph/action-processing branch and the `cast/%02d.png` numbered image-loading path. The Act28 logger reports explicit `glyph`, `choice`, `blink`, and `lip` fields, so it is now the primary target for reconstructing state-to-image selection.

**Still open:** this shared feature gate does not prove a direct link between the Act28 values and slot 0–5 of the Face pack decoder. No definitive slot-to-state mapping or direct static call between the Face decoder and Act28 handler has been identified yet. Do not equate the six Face pack variants with blink/lip states until that mapping is traced.


## 2026-12-29 follow-up — Act28 blink/lip event packing

A deeper disassembly of the Act28 handler at RVA `0x026C43D0` identified an 11-entry DWORD lookup table in `.rdata` at VA `0x142F608B0`:

`[1, 4, 8, 10, 10, 9, 7, 5, 3, 2, 1]`

The handler calculates an index in the range 0–10 and loads the corresponding table value into `edi` at VAs `0x1426C89EB`–`0x1426C89F4`. That value is passed as the `blink` field of the `[Act28]` diagnostic at VA `0x1426C8A5E`.

A separate value is produced by converting a scaled double from `[r14+0x18]` and is retained in `r12d`; it is passed as the `lip` field at VA `0x1426C8A59`. Another independently calculated/interpolated value is shifted into bits 16–23. The handler builds an event dword in this layout:

- bits 0–7: the selected table value logged as `blink`;
- bits 8–15: the separately calculated value logged as `lip`;
- bits 16–23: another calculated/interpolated component;
- bit 24: set (`0x01000000`).

The dword is stored in the per-item event array at `[rsp + 4*r13 + 0x1B24]` (VA `0x1426C8A31`).

**Confirmed:** blink and lip are separate pieces of state in the Act28 handler's event record; the blink value is selected from an 11-entry lookup table, while lip is calculated separately.

**Still open:** the table's temporal units/phase meaning have not been verified at runtime, and its 11 values are not the six Face pack slots. No direct mapping from these event fields to Face slot 0–5 has yet been established. Do not equate the table or event fields with the Face pack slot index.


## 2026-12-29 follow-up — direct Face loader to cast-PNG call

The call at VA `0x14278E989` inside the Face-pack loader directly invokes the numbered PNG helper at VA `0x14278F210`. The call occurs after the base DIB has been created. The Face loader passes `esi` in `edx`, `r14d` in `r8d`, and `ebx` in `r9d`; `ebx` is the metadata/key value supplied in the Face loader's sixth stack argument. Its caller at VA `0x1427808D0` loads that value from `[rdi + 4*r12 + 0x6B0]`. It is distinct from the Face loader's own six-slot loop counter `r12d`.

The PNG helper takes the incoming key as `ebp`, checks `VB_ANIME_FACES` at VA `0x14278F2C4`, constructs `cast/%02d.png` using the lookup path, and returns a status consumed by the Face loader at VA `0x14278E99B`. The return selects between the override-image path and the fallback/cleanup path.

**Updated conclusion:** numbered cast PNG is an optional replacement/overlay hook integrated into the Face-pack loading route, not a fully independent portrait system. Its lookup key and numbered filename are computed by the helper; they are not established as the Face pack index or the six-slot number. The relation between the Act28 state record and that key is still open.


## 2026-12-29 follow-up — 232 metadata keys map to 24 paired cast/ink asset IDs

The numbered image helper's lookup now resolves as follows:

- A 232-entry DWORD key table is located at VA `0x142F5D040`; all 232 values are unique in the analyzed EXE.
- The helper scans four keys at a time and compares the incoming metadata value passed from the Face loader.
- On a match, it reconstructs the key's ordinal, `r10 = 0..231`.
- It computes `r11 = floor(r10 / 10)` with the reciprocal-multiply sequence (`0xCCCCCCCD`, shift `0x24`), yielding an asset ID `00..23`. Ten key ordinals map to each ID; the final bucket has two keys.
- If no key matches, the helper uses `r10 = 236`, which also resolves to asset ID `23`.
- The same `r11d` is used by both the `ink/%02d.png` path builder (VA `0x14273FDC0`) and the `cast/%02d.png` path formatter (format VA `0x142F90D92`). The ink path helper also receives the configuration lookup key `VB43_INK` (VA `0x142F60C06`).

**Confirmed:** Face metadata keys feed a shared 24-number namespace for the ink/cast PNG pair. This index is computed from a 232-entry lookup table and is distinct from both the FaceNN pack number and the Face loader's six-slot counter. The ten-key grouping does not, by itself, prove ten chronological animation frames.

The current VBRBC tree contains 12 tracked ink files, `Game/assets/ink/00.png`–`11.png`, and no tracked `cast/*.png` files. This is a useful corpus lead, but the exact runtime asset root and fallback behavior remain to be checked.


### Ink PNG sample metadata

The first tracked file `Game/assets/ink/00.png` is 1920×1844, 8-bit RGB (PNG color type 2), non-interlaced, with no alpha channel. This header check applies to `00.png` only; the other 11 tracked ink PNGs have not yet been individually inspected. No visual or compositing role is inferred from this metadata alone.


## 2026-12-29 follow-up — cast/ink lookup keys are image-content fingerprints

The 232-entry table at VA `0x142F5D040` is a table of 32-bit image fingerprints, not an arbitrary sequence of metadata IDs. The EXE helper at VA `0x1426F90D0` computes a 32-bit FNV-1a fingerprint with seed `0x811C9DC5`, multiplier `0x01000193`, over the 36×44 visible image region (source rows 2–45 and columns 2–37). It masks each little-endian RGB555 pixel word with `0x7FFF` before hashing. This is the same construction used by the Face renderer/cache.

The per-entry fingerprints are prepared by the function at VA `0x1426BA320`:
1. It calls `0x1426F90D0` and stores the returned image fingerprint at indexed field `+0x6A0`.
2. It compares descriptor byte `[r8+0x08]` against `[r8+0x10]`, storing the comparison result in indexed field `+0x6F8`.
3. If the bytes differ in the tested direction, it calls the fingerprint helper again in mode `1` and stores that result at `+0x6B0`; otherwise it copies `+0x6A0` to `+0x6B0`.
4. The Face draw/loader wrapper at VA `0x1427808D0` passes `+0x6B0` to the Face loader first; if that returns false, it retries with `+0x6A0`.

Consequently, `+0x6A0` and `+0x6B0` are primary/alternate image-content fingerprint keys, distinct from the FaceNN pack ID and its six-slot loop counter. The alternate key is computed only when the two descriptor bytes satisfy the comparison; the semantic names of those fields and the meaning of helper mode 1 remain unverified.

The numbered-image helper maps a matching fingerprint's ordinal in the 232-entry table to `floor(ordinal/10)`, yielding IDs `00`–`23`. Those same IDs are used for both `cast/%02d.png` and `ink/%02d.png`. This completes the code-level bridge from a decoded image's visual fingerprint to the optional numbered PNG assets.

**Full corpus comparison completed — 2026-12-29:** the FNV-1a key was independently calculated for all 300 decoded FaceNN slots (50 packs × 6 slots) and compared with the 232-entry EXE table:

- 286/300 slot occurrences matched an embedded key.
- The 14 non-matching occurrences collapse to five distinct image fingerprints:
  - EB39D16C: Face47 slots 1 and 5.
  - 780CB83D: Face48 slots 0, 2, 3, 4.
  - 9CC05FBD: Face48 slots 1 and 5.
  - 64742C08: Face49 slots 0, 2, 3, 4.
  - 3FF1429A: Face49 slots 1 and 5.
- All slots in Face00–Face46 match. Face47 has four matches and two misses; Face48 and Face49 have no matches.
- The unmatched-key branch at VA `0x14278F4B8`–`0x14278F4C4` sets ordinal 236 but accepts it only for the exact incoming fingerprint `3FF1429A`, which maps to asset number 23. Any other unmatched key jumps to VA `0x142795359`, where the helper returns false. Therefore the four other unmatched base fingerprints (`EB39D16C`, `780CB83D`, `9CC05FBD`, `64742C08`) are not generically assigned to number 23. The wrapper then retries the other per-entry fingerprint field (`+0x6A0` / `+0x6B0` ordering described above); whether that second key matches depends on the descriptor and has not yet been exhaustively computed for these 14 slot occurrences. `3FF1429A` is the only one of the five unmatched base hashes confirmed to take the number-23 exception path.

This confirms the fingerprint lookup against the complete Face corpus. It does not assign semantic roles to the final three packs or prove whether the PNG path is replacement artwork or a complementary layer.


## 2026-12-29 follow-up — fingerprint helper reads an 8bpp texture from the VRAM mirror

The exact routine at VA 0x1426F90D0 resolves the earlier uncertainty about the mode argument. It does **not** select a separate byte lane or prove a second animation plane.

- The EXE maintains a 0x100000-byte (1 MiB) VRAM mirror at VA 0x1446B4230. Initialization at VA 0x140029B30 clears exactly this size; accessor VA 0x14002A9E0 returns its base.
- The fingerprint helper accepts a packed descriptor pointer. It tests bits 23–24 of the descriptor DWORD at +0x10 with mask 0x01800000 and proceeds only when the value is 0x00800000, matching the 8bpp mode in PSX GPU texture-page encoding.
- From the descriptor at +0x08, it derives the U/V origin and CLUT base. From +0x10, it derives the second U coordinate, texture-page X base (64-word aligned), and texture-page Y bit.
- The initial U is the smaller low-byte U coordinate from the two descriptor DWORDs. The helper adds its mode argument to that U.
- For each visible output pixel (x=2..37, y=2..45), it locates the appropriate 16-bit word in the VRAM mirror, selects the low or high byte according to U parity, treats that byte as an 8-bit palette index, adds the descriptor's CLUT base, and reads the resulting RGB555 word.
- The 15-bit RGB555 word is fed into FNV-1a (seed 0x811C9DC5, multiplier 0x01000193). If an optional output pointer is supplied, the routine also calculates a second FNV-1a value over the selected 8-bit palette indices and writes that value through the pointer.

The caller at VA 0x1426BA320 calculates the primary fingerprint with mode 0. If descriptor byte [+0x08] is greater than byte [+0x10], it calculates the alternate fingerprint with mode 1; otherwise the alternate field duplicates the primary fingerprint.

**Confirmed:** mode 1 increments the starting U coordinate by exactly one 8bpp texel in the same texture/CLUT sampling path. It does not choose another VRAM plane, a second interleaved byte lane, or a separately established animation frame.

**Still open:** the exact semantic names of the descriptor fields and why the caller uses the U+1 sample when the first U coordinate exceeds the second. Treat this as a coordinate/sample variant until the descriptor producer and runtime presentation establish more. Do not label mode 0/1 as blink, lip, expression, or animation frames.


## 2026-12-29 follow-up — ink-first, cast-fallback override order

A focused disassembly of the Face loader's cache setup at VA 0x14278F5E1 shows that the numbered ink and cast paths are not proven to be two composited layers:

1. The helper first builds ink/%02d.png with the shared group number and calls resource resolver VA 0x1427959E0.
2. It stores that resource object in the per-group cache at VA 0x16957DEA0.
3. It tests the cached object's qword at +0x08 (VA 0x14278F607).
4. If +0x08 is nonzero, the code skips construction/loading of cast/%02d.png.
5. If +0x08 is zero, it formats cast/%02d.png at VA 0x142F90D92 and submits it to the same resolver.

Thus the observed order is ink-first, cast-fallback. The cached object's `+0x08` field is specifically its HDC: the resolver creates it with `CreateCompatibleDC(NULL)` at VA `0x142795EBC`, and cleanup releases it with `DeleteDC`; `+0x10` is the HBITMAP from `CreateDIBSection` and is released with `DeleteObject`. A non-null ink HDC therefore suppresses the cast fallback; a missing HDC causes the cast path to be attempted. There is no evidence that these two files are simultaneously alpha-composited as separate layers.

Resource resolver VA 0x1427959E0 has a 12-entry fast path: it constructs and compares the caller's full path against canonical ink/00.png through ink/11.png, then selects the corresponding pre-indexed resource/cache entry. If none matches, it proceeds to the generic full-path cache/loader path rather than rejecting the path. Thus the 00..11 loop is not a hard cap on the shared 00..23 namespace or proof that ink/12..23.png cannot load; higher names use the general path.

VB43_INK is consulted by the ink path builder at VA 0x14273FDC0. Whether the option is a path root, enable switch, or resolver hint remains unresolved.


## 2026-12-29 follow-up — U+1 alternate key does not recover the five unmatched images

The fingerprint helper's mode-1 behavior was tested against the five distinct base images absent from the 232-entry table. Mode 1 shifts the starting U coordinate one 8bpp texel to the right in the same texture/CLUT sample. Recomputing the visible 36×44 RGB555 FNV-1a key with that one-texel shift gives:

| Face source | Base U key | U+1 key | U+1 present in 232-key table? |
|---|---:|---:|---|
| Face47 slots 1/5 | `EB39D16C` | `DE59402A` | No |
| Face48 slots 0/2/3/4 | `780CB83D` | `3FF7EDD3` | No |
| Face48 slots 1/5 | `9CC05FBD` | `FDFFA0A2` | No |
| Face49 slots 0/2/3/4 | `64742C08` | `5FD502E7` | No |
| Face49 slots 1/5 | `3FF1429A` | `2983CC30` | No |

None of these alternate fingerprints occurs in the 232-entry table, and none equals the special no-match key `0x3FF1429A`. For Face00–Face09 and Face10–Face19, the base keys all match the embedded table (60/60 in each range), while none of the tested U+1 keys match. A full U+1 sweep of the remaining ordinary packs is unnecessary to explain the five missing base-image identities.

**Interpretation:** the mode-1 U+1 key does not rescue any of the five unmatched Face images through the normal 232-key lookup. The base key `3FF1429A` remains the only one of the five that can take the explicit ordinal-236 / asset-23 exception. However, the caller only populates `+0x6B0` with the U+1 value when descriptor byte `[+0x08]` is greater than `[+0x10]`; this exact condition has not been runtime-captured for each Face entry. Therefore this is a confirmed key-table comparison, not proof of which key field is selected on every individual slot.


## 2026-12-29 follow-up — eight hard-coded cast fingerprint aliases

Before scanning the 232-entry hash table, the cast helper checks eight additional incoming fingerprint values. Each is rewritten to one of two existing table entries, with a separate stored tag:

| Incoming fingerprint | Rewritten table entry | Table ordinal | Asset group | Stored tag |
|---|---:|---:|---:|---:|
| `EAAC5137`, `7E5DAF0A` | `B5C1AFAA` | 203 | 20 | 1 |
| `04E761AC`, `B944E9C2` | `91F1913F` | 210 | 21 | 0 |
| `A605B56B`, `16587F3B` | `91F1913F` | 210 | 21 | 3 |
| `2509567E`, `6D5761E0` | `91F1913F` | 210 | 21 | 2 |

The two target table words were read directly from the analyzed EXE's 232-entry table at VA `0x142F5D040`: entry 203 is `0xB5C1AFAA`; entry 210 is `0x91F1913F`. The helper resolves these to numbered asset groups 20 and 21. It carries the stored tag in a separate local value (the ordinary non-alias path starts with `r9d = -1`) and sets a separate alias flag in `dil`. The later branch at VA `0x14278F6EC` tests only this value's sign (`sets al`): it distinguishes ordinary `-1` from any nonnegative alias tag, but does not branch separately on 0/1/2/3 in this routine.

**Confirmed:** the eight alias values are hard-coded remapping cases for groups 20 or 21. The stored tag integers 0–3 are separate from the asset group, hash ordinal, FaceNN pack number, and six-slot index; this routine consumes their sign only as an alias/non-alias marker.

**Open:** the purpose of storing the exact tag values 0/1/2/3 is not established by this routine. Do not name them as animation frame, expression, orientation, or crop modes.


## 2026-12-29 follow-up — VB_BASTION_FACE directly selects a portrait fingerprint

The wide setting name `VB_BASTION_FACE` is read by the Act28/portrait handler at VA `0x1426C4540` (handler entry `0x1426C43D0`), gated by `VB_PORTRAITS`. Its value is a path to a control file, not a PNG filename.

The handler rate-limits polling with `GetTickCount64` to once per 0xB4 ticks (180 ms), opens the configured path with `CreateFileW`, and accepts only a 12-byte command in the exact ASCII form `Bastion/1 N\n`, where N is 0–6. On a changed value it emits `[Workshop] Bastion expression %u\n` (format VA `0x142F607C3`).

**Correction to the earlier diagnostic-only interpretation:** the parsed number is also used in portrait selection. It is retained in local `[rsp+0x13C]` (VA `0x1426C4AB1`), compared against current global `0x1695451F8` at VA `0x1426C8C2D`, and then written to that global at VA `0x1426C8F22`.

The cast helper at VA `0x14278F210` recognizes special incoming key `0xF2C60660`. When it sees this sentinel at VA `0x14278F2AB`, it reads N from global `0x1695451F8` (VA `0x14278F2B3`) and substitutes DWORD `table[N]` from the 232-entry FNV fingerprint table at VA `0x142F5D040`. The chosen fingerprint then passes through the normal key lookup. The Face wrapper also incorporates the current Bastion state into its per-entry cache key (read at VA `0x14278E846`, stored at `+0x08` around VA `0x14278E9AF`). The sentinel substitution is performed before the helper checks `VB_ANIME_FACES` at VA `0x14278F2C4`; the flag-off branch still performs the standard 232-key fingerprint lookup, while the flag-on branch additionally processes eight hard-coded key aliases. Thus Bastion's special sentinel path is not inside that eight-alias-only conditional.

The first seven table entries have exact matches among the decoded Face packs:

| Bastion N | Table DWORD / FNV-1a | Exact decoded source | Asset group |
|---:|---|---|---:|
| 0 | `F2C60660` | `Face00.pack` slot 0 | 00 |
| 1 | `B773CAF2` | `Face00.pack` slot 1 | 00 |
| 2 | `A3222765` | `Face00.pack` slot 2 | 00 |
| 3 | `59E732D1` | `Face00.pack` slot 3 | 00 |
| 4 | `CDBB4E65` | `Face00.pack` slot 4 | 00 |
| 5 | `A9224E20` | `Face00.pack` slot 5 | 00 |
| 6 | `39D1AE5A` | `Face01.pack` slot 0 | 00 |

The asset number is `floor(ordinal/10)`, so all seven Bastion states request group `00`. The ordinal N is retained after choosing the group cache: the helper indexes a 28-byte per-key metadata table at VA `0x142F90DB0` and uses N-derived row/column and image-dimension calculations in the subsequent source-region setup. Therefore Bastion N selects a content fingerprint and also participates in per-key image-region selection; it is not reduced to a cache group number alone.

**Confirmed:** `VB_BASTION_FACE` is a file-driven selector for one of seven exact image-content keys. The first six values match all six Face00 slots, and value 6 matches Face01 slot 0. The setting is therefore directly connected to portrait asset selection, not merely Workshop logging.

**Still open:** the semantic names for the seven Bastion states and their precise relationship to expressions or animation timing are not yet established. The exact atlas/source rectangle interpretation of the 28-byte table at `0x142F90DB0` also remains open; do not assign temporal blink/lip labels based only on key order.


## 2026-12-29 follow-up — Bastion ordinal selects per-key source-region metadata

The cast helper preserves the matched 232-table ordinal after using `floor(ordinal/10)` to select the shared ink/cast resource cache. It then uses the original ordinal to select a separate 28-byte per-key metadata record at VA `0x142F90DB0`:

- Record address: `0x142F90DB0 + 28 * ordinal`.
- The DWORD at record offset `+0x14` is read at VA `0x14278F6E7`; five preceding DWORDs are floats at offsets `+0x00..+0x10`, and the final DWORD at `+0x18` is also consumed as a float by the later transform path.
- The integer at `+0x14` has values 0–5 across the 232 records (counts: 0→33, 1→63, 2→41, 3→79, 4→9, 5→7). It is used in a renderer branch selector (including a check equivalent to `mode + 4 == 5`); the semantic name of this mode field is not yet known.
- The original ordinal also derives a base source region from the loaded image dimensions. It computes `column = ordinal % 5` and `row = floor((ordinal % 20) / 5)`. For image width W and height H, base source X is `column * floor(W/10)`, base source Y is `ceil(row*H/4)`, source width is `floor(W/10)`, and source height is `ceil((row+1)*H/4) - ceil(row*H/4)`. The code realizes vertical rounding with `(value + 3) >> 2` for nonnegative dimensions. The selected pixels are then copied/repacked by further buffer operations; this defines the input selection region, not the final displayed output geometry.

For the seven Bastion indices, the current mapping is therefore:

| Bastion N / ordinal | Asset group | Derived column | Derived row | Metadata +0x14 |
|---:|---:|---:|---:|---:|
| 0 | 00 | 0 | 0 | 1 |
| 1 | 00 | 1 | 0 | 3 |
| 2 | 00 | 2 | 0 | 2 |
| 3 | 00 | 3 | 0 | 3 |
| 4 | 00 | 4 | 0 | 4 |
| 5 | 00 | 0 | 1 | 2 |
| 6 | 00 | 1 | 1 | 1 |

**Confirmed:** all seven Bastion choices use group asset 00 but retain separate ordinal-indexed metadata and source-region calculations. The 28-byte record also supplies transform parameters to later rendering code.

**Base source rectangle now resolved:** for `ink/00.png` (1920×1844), the selection is 192×461 pixels. The five X positions are 0, 192, 384, 576, and 768; the four Y positions are 0, 461, 922, and 1383. This is the rectangle read from the resource before later copy/repack/transform operations, not a fully confirmed final atlas cell or screen-space output.

**Still open:** the semantic names for the five floats, integer mode, and last float need labels from the downstream renderer or asset inspection. Do not equate the computed source grid positions to named expressions or animation frames yet.


## 2026-12-29 follow-up — all twelve ink PNGs share the same 1920×1844 RGB canvas

The PNG IHDR headers of all tracked files `Game/assets/ink/00.png`–`11.png` were checked. Every file is 1920×1844, 8-bit RGB (PNG color type 2), non-interlaced, with no alpha channel. This proves matching canvas/encoding but does not establish the images' visual semantics or whether they replace the base Face image.

The `ink/00..11` loop in resolver VA `0x1427959E0` is a pre-indexed fast path: it constructs candidate names and compares them against the supplied full path. When no candidate matches, the function continues into a generic full-path cache/loader route. The generic path routine at VA `0x1426FA730` copies/normalizes the supplied path and constructs a module-relative path using `GetModuleFileNameW` (IAT VA `0x1431A9F90`) before continuing through general resource/file handling. Therefore the 12-entry fast path does not cap the hash-derived asset namespace at 11; higher IDs can continue through the generic path, subject to file availability.


## 2026-12-29 follow-up — shared null callback exposes both VB43_ART and VB43_INK path hooks

The generic path-normalization helper at VA `0x1426FA730` queries the same indirect configuration callback slot at VA `0x1432CF450`, but with UTF-16 key `VB43_ART` (string VA `0x142F5CC7C`). It scans path components for the literal `next43art` and contains a conditional prefix/path-rewrite branch when a nonempty string is returned. This is separate from the `VB43_INK` key used by the indexed ink path builder.

Both keys call through the same callback slot. In the uploaded EXE that slot points to the null stub at VA `0x142842380` (`xor eax,eax; ret`), so neither path hook supplies a prefix in the unmodified binary. These are extension points in the path code, not evidence that the EXE reads active environment variables or ordinary config-file entries. The external mechanism that could replace the callback has not been identified.

## 2026-12-29 follow-up — downstream portrait source warp and resampling recovered

The renderer after the ordinal-specific source crop has now been traced beyond the earlier "copy/repack" boundary.

### Bitmap wrapper object

The 0x30-byte wrapper initialized by resolver VA `0x1427959E0` has the following confirmed fields:

| Offset | Meaning | Evidence |
|---:|---|---|
| `+0x00` | DIB pixel-data pointer | Used as the base for pixel addressing |
| `+0x08` | HDC | Created with `CreateCompatibleDC(NULL)`; destroyed with `DeleteDC` |
| `+0x10` | HBITMAP | Created with `CreateDIBSection`; destroyed with `DeleteObject` |
| `+0x18` | Loaded image width | Used in source row addressing and crop calculations |
| `+0x1C` | Loaded image height | Used in vertical crop calculations |

This also makes the earlier fallback condition precise: `cast/%02d.png` is attempted only when the ink resource did not produce an HDC.

### Intermediate source repack

After selecting the ordinal's base crop, the code calls `GdiFlush` at VA `0x14278F897`, calculates the cropped source pointer, then calls the wrapper at VA `0x142B46720`. That wrapper is a direct thunk to CRT `memmove` (IAT VA `0x1431AAEE0`).

The code moves four source rows at a time into four destination bands at offsets `0x000`, `0x600`, `0xC00`, and `0x1200`; after each four-row group, it advances the destination base by `0x1800`. Each copied row is `4 * floor(image_width/10)` bytes. These are intermediate scratch-buffer bands, not four PNG layers.

### Per-pixel spatial mapping

The code at VAs `0x14278FAEA`–`0x14279166B` then evaluates floating-point coordinate functions for each destination pixel. It consumes all five leading floats from the 28-byte record (`+0x00..+0x10`), its mode DWORD at `+0x14`, and the final float at `+0x18`. The resulting coordinates select neighboring source 32-bit pixels; the routine interpolates their RGB channel values and writes a new 32-bit pixel. The write path ORs `0xFF000000` into every output word, forcing alpha opaque. The internal destination row pointer advances by `0x600` bytes (384 32-bit pixels) per row; this is a work-surface pitch, not a confirmed final screen size.

### Confirmed branches for the +0x14 mode

The integer mode controls actual resampling branches:

- Modes `1` and `5` both satisfy `mode | 4 == 5` and enter the dedicated branch at VA `0x142790034`.
- Mode `2` takes a separate setup branch at VA `0x14278FFA0` and loads coefficient `0.26` from VA `0x142F529E8`.
- Mode `4` selects coefficient `0.43` from the two-entry table near VA `0x142F529D8`.
- Modes `0`, `1`, `3` and `5` start with coefficient `0.36`; modes `1` and `5` then take their additional dedicated branch, while modes `0` and `3` remain on the common path.
- All 33 mode-0 records have all six floating-point fields equal to zero.

Mode counts across the 232 records are `0:33, 1:63, 2:41, 3:79, 4:9, 5:7`. The record fields feed source bounds and per-pixel spatial mapping/interpolation as detailed below; their semantic names as facial features remain unknown.

**Confirmed:** bitmap object layout, fallback condition on HDC, four-band memmove repack, 384-pixel internal row pitch, opaque-alpha RGB interpolation, and the mode-dependent transform branches.

**Still open:** the semantic names of the source-space center/extent values, exact final display bounds, and the artistic/temporal meaning of each mode. Do not equate a mode number or transform value with a specific FaceNN slot, blink phase or dialogue expression until those mappings are separately proven.

## 2026-12-29 correction — source-region row uses a 20-ordinal cycle

The reciprocal multiply at VA `0x14278F803` uses `0xCCCCCCCD >> 36` to calculate `q20=floor(ordinal/20)`, then forms `rem20=ordinal-20*q20=ordinal%20`. The row is `floor(rem20/5)`, implemented with `rem20*0x34 >> 8`, yielding row indices 0–3. The column is calculated independently as `ordinal%5`.

This produces five columns × four row bands per 20-ordinal cycle. The shared asset number is still `floor(ordinal/10)`, so each numbered 10-key image group occupies two adjacent bands: even groups use rows 0–1, odd groups use rows 2–3. On the 1920×1844 ink canvas, the four possible Y positions are 0, 461, 922 and 1383. The earlier `%10` row expression and 5×2 statement were incorrect. Bastion ordinals 0–6 remain unchanged (rows 0 and 1).

## Scope

This record captures a static binary/resource survey relevant to the port's portrait and character-face presentation requirements. It intentionally records only technical identifiers and observed bytes; it does not identify the provenance of the comparison executable or name the external product/build from which the observations were taken.

The executable itself and the large source archive are not stored in Git. Findings below come from a locally generated PE triage report and the separately available small resource file. Offsets printed by the triage report are **file offsets**; they have not yet been converted to PE RVAs or virtual addresses.

## Confirmed — executable string evidence

The local executable contains the following game-specific strings at the file offsets reported by the triage script:

| File offset | Exact string | What the string establishes |
|---:|---|---|
| `0x2EA6571` | `VB_PORTRAITS` | A portrait-specific identifier is present. |
| `0x2F4D008` | `VB_PORTRAITS` | Second occurrence of the identifier. |
| `0x30EFB3C` | `VB_PORTRAITS` | Third occurrence of the identifier. |
| `0x2F4D0AA` | `VB_ANIME_FACES` | An identifier explicitly naming animated faces is present. |
| `0x30EFA54` | `VB_ANIME_FACES` | Second occurrence of the identifier. |
| `0x2F4D0FD` | `VB_FACE28_LOG` | A face-related diagnostic label is present. |
| `0x2F5340F` | `VB_FACE_LOG` | A face-related diagnostic label is present. |
| `0x2F57186` | `VB_BASTION_FACE` (UTF-16LE) | A character-specific face identifier is present. |
| `0x2F4D10B` | `Dialogue` | A dialogue-related label is present in the same string cluster. |

Additional diagnostic format strings:

**`[Cast27]` at `0x2F53AAE`**
```text
[Cast27] f=%u slot=%d id=%08x cel=%08x view=%d action=%d phase=%d mirror=%d talk=%d walk=%d seq=%d ticksLeft=%d slotPhase=%d x=%d y=%d
```

The format exposes logged fields named `cel`, `action`, `phase`, `mirror`, `talk`, `walk`, `seq`, `ticksLeft`, and `slotPhase`. Their exact runtime semantics and ownership are not established by the string alone.

**`[Act28]` at `0x2F5726C`**
```text
[Act28] f=%u lane=%d key=%08x n=%d glyph=%d new=%d choice=%d blink=%u lip=%u
```

The format explicitly logs fields named `blink` and `lip`. This is strong evidence that the associated diagnostic path tracks blink- and lip-named values, but does not yet prove how those values drive visible animation.

Other relevant strings:

- `[Workshop] Bastion expression %u` at `0x2F57163`.
- `[Faces43] %d original portraits from the disc, %d different` at `0x2F876E4`.
- `[Box43] picture letters %d faces %d asks` at `0x2F57925`.

These establish that the executable has distinct portrait/face identifiers, expression-related diagnostics, counters referring to original portraits, and dialogue-adjacent face diagnostics. They do not independently establish the full settings/UI flow or the exact mapping between portrait records and dialogue commands.

## 2026-12-28 — expanded string-cluster context

The user supplied the surrounding output from a Select-String scan with 12 lines of context on each side. The windows overlap, so repeated printed excerpts are not additional occurrences. The notes below deduplicate the visible strings and preserve the report's file offsets.

### Cluster A — portrait/render packet and preview labels

- 0x2EA6571: VB_PORTRAITS.
- Nearby labels in the same reported string region: 0x2EA6915 VB43_PACKETS_ALL, 0x2EA6962 VB43_PACKETS, and 0x2EA6A39 [Preview43] mark %d not found: frame %u ... tone %u.
- 0x2EA6D14: vb-unit: no atlas.

This gives a concrete lead between portrait-related naming and a packet/preview/atlas vocabulary. Proximity in a strings report is not a code cross-reference; it does not yet prove that these labels are consumed by the same function or that the packet records contain portraits.

### Cluster B — dialogue, face identifiers, and scene assets

- 0x2F4D008 VB_PORTRAITS, 0x2F4D0AA VB_ANIME_FACES, and 0x2F4D0FD VB_FACE28_LOG occur in one reported neighborhood.
- 0x2F4D10B is the literal Dialogue.
- Nearby asset names include tactical_walk.png, tactical.png, empty-speech, and several assets/story26-*.png / assets/next43art/*.jpg paths.

This is evidence that the string region contains both face-related identifiers and dialogue/scene asset names. It does not by itself establish which assets are portraits, which are backdrops, or how the dialogue renderer selects them.

### Cluster C — face logging and cast-state telemetry

- 0x2F5340F: VB_FACE_LOG.
- The same reported neighborhood contains several assets/next43art/* paths and 0x2F53AAE [Cast27].

The complete [Cast27] format is:

    [Cast27] f=%u slot=%d id=%08x cel=%08x view=%d action=%d phase=%d mirror=%d talk=%d walk=%d seq=%d ticksLeft=%d slotPhase=%d x=%d y=%d

The field names make this a strong candidate for per-frame/per-slot cast presentation telemetry: it exposes an identity, cel/view, action/phase, mirror, talk/walk, sequence/tick state, and coordinates. Exact field meanings, update cadence, and whether this state drives a portrait, a map/battle actor, or both remain open.

### Cluster D — expression/face-state telemetry and cast image path

- 0x2F57163: [Workshop] Bastion expression %u.
- 0x2F57186: UTF-16LE VB_BASTION_FACE.
- 0x2F5726C: [Act28] f=%u lane=%d key=%08x n=%d glyph=%d new=%d choice=%d blink=%u lip=%u.
- Nearby strings: 0x2F5757A Eink/%02d.png and 0x2F57925 [Box43] picture letters %d faces %d asks.
- Later, 0x2F876E4 [Faces43] %d original portraits from the disc, %d different is followed nearby by 0x2F87722 cast/%02d.png.

The [Act28] fields explicitly include blink and lip, alongside lane/key/glyph/choice fields. The adjacent Bastion expression label makes an expression-related path a plausible interpretation, but only xrefs and runtime observations can establish ownership. The literal cast/%02d.png is a useful candidate path for cast imagery; its exact relation to the [Faces43] counter and the FaceXX.pack records is not yet proven. [Box43] is only a counter format at this stage; do not assume it is a portrait-selection UI.

### Cluster E — image-decoder boundary

- 0x30EFA54 VB_ANIME_FACES and 0x30EFB3C VB_PORTRAITS are followed by generic texture-image validation messages.
- One nearby decoder diagnostic is 0x30F01A4 animated WebP texture images are unsupported.

This confirms a generic image-decoding path rejects animated WebP. It does not yet prove that the portrait/face loader uses that decoder. Do not select animated WebP as the external portrait animation format until the actual loader and its accepted formats have been traced.

### Updated working model — still provisional

The contextual scan now suggests at least two observable state/reporting areas worth tracing separately:

1. Cast/cel presentation state: [Cast27], with slot/identity/cel/action/phase/talk/walk/sequence/tick/position fields, in the same string neighborhood as VB_FACE_LOG and scene-asset paths.
2. Expression/face activity: [Act28], with lane/key/glyph/choice plus blink and lip, near the Bastion expression/face labels.

Portrait/resource presentation has a further lead in VB_PORTRAITS, VB_ANIME_FACES, VB43_PACKETS, preview/atlas labels, [Faces43], and the cast/%02d.png path. These areas may be connected, but the strings alone do not prove a single shared animation system, a shared record format, or a direct FaceXX.pack mapping.

A nearby string %u model %d faces %u triangles %u at 0x2F4CF66 is explicitly model/triangle-oriented context; its word faces must not be conflated with character portraits without further evidence.

## Next analysis update

1. Read the PE section table from the local triage summary.json and convert each relevant file offset to its containing section and RVA. Keep file offsets, RVAs, and VAs distinct.
2. Recover xrefs to VB_PORTRAITS, VB_ANIME_FACES, VB_FACE_LOG, VB_FACE28_LOG, [Cast27], [Act28], [Faces43], and the cast/%02d.png path. Group xrefs by containing function rather than by string proximity.
3. Trace the value producers for Cast27's cel/action/phase/seq/ticksLeft and Act28's blink/lip; determine whether the update clocks and identity keys converge.
4. Trace the file-open/resource-lookup path for cast/%02d.png and FaceXX.pack; establish whether these are independent assets or alternate stages of one lookup.
5. Keep the current binary-format boundary: no claim that the six large Face00.pack intervals are frames, expressions, or tracks until their schema is decoded.
## Confirmed — small resource container

The available `Face00.pack` has:

- Size: **6,092 bytes**.
- SHA-256: `9f92c7e6bf4fe4165c124240911918eb0368bf613fe345b1adfe16616d97aae3`.
- Its first 16 bytes decode as eight little-endian 16-bit offsets:

```text
0x0010, 0x0050, 0x0424, 0x0834,
0x0BEC, 0x1020, 0x13EC, 0x17CC
```

The offsets are monotonic, in range, and the final value equals the file length. They delimit seven data intervals:

| Interval | Size | Observed bytes / notes |
|---|---:|---|
| `0x0010–0x0050` | 64 | 32 little-endian 16-bit values. Their meaning is unknown; do not label them a palette without further proof. |
| `0x0050–0x0424` | 980 | Begins `05 80 07 00`. |
| `0x0424–0x0834` | 1,040 | Begins `05 80 07 00`. |
| `0x0834–0x0BEC` | 952 | Begins `05 80 07 00`. |
| `0x0BEC–0x1020` | 1,076 | Begins `05 80 07 00`. |
| `0x1020–0x13EC` | 972 | Begins `05 80 07 00`. |
| `0x13EC–0x17CC` | 992 | Begins `05 80 07 00`. |

The six larger intervals therefore share a four-byte prefix but have different lengths and high measured byte entropy (approximately 7.55–7.65 bits/byte). This is consistent with structured or encoded payloads, but does not identify a codec or semantic record type.

The inventory file `made.json` lists paths `Portraits/Face00.pack` through `Portraits/Face49.pack`. That inventory is a path list only; it does not describe the internal records or prove that all 50 payloads have identical layout.

## 2026-12-28 — direct inspection of Face00.pack block 0

Re-read the available 6,092-byte resource directly and rechecked its SHA-256: `9f92c7e6bf4fe4165c124240911918eb0368bf613fe345b1adfe16616d97aae3`.

### Confirmed byte layout

- The eight little-endian 16-bit offsets are `0x0010, 0x0050, 0x0424, 0x0834, 0x0BEC, 0x1020, 0x13EC, 0x17CC`.
- All eight offsets are 4-byte aligned. The first interval is exactly 64 bytes and consists of 32 little-endian 16-bit words.
- Those 32 words contain 28 distinct values; the repeated values are `0x0460` (twice), `0x3400` (twice), and `0x0400` (three times).
- Interpreted as 15-bit PS1-style RGB555 (`R` in bits 0–4, `G` in bits 5–9, `B` in bits 10–14), the values form a visually coherent colour ramp/table: light neutral and warm skin-like tones, darker red/brown and green tones, and a few very dark blue/near-black values. No word has bit 15 set.
- This materially strengthens the hypothesis that the 64-byte interval is a colour lookup table/CLUT-like structure. It is still **not confirmed**: no loader xref, rendering use, or independent second resource has yet established that interpretation. Do not yet label it a proven palette in format documentation.

### Confirmed payload observations

- The six following intervals have sizes `980, 1040, 952, 1076, 972, 992` bytes; all sizes are multiples of four.
- Each begins with the identical four bytes `05 80 07 00`.
- Direct trials of zlib, gzip, bzip2, xz/lzma and raw DEFLATE at candidate starts within the first 16 bytes produced no successful decode. This only rules out those tested wrappers/streams at those offsets; it does not rule out LZ4, Zstandard, a custom codec, encryption, or an untested framing scheme.
- The common prefix and high entropy remain unexplained. Do not infer frame count, image dimensions, expression count, or codec from these observations.

### Evidence status

- **Confirmed:** a 32-word/64-byte table-like interval; 28 distinct 16-bit values; RGB555 interpretation produces plausible coherent colours; six aligned payload intervals with a shared four-byte prefix.
- **Inferred:** the first interval is likely a palette/CLUT or colour table.
- **Open:** exact colour packing/orientation and alpha semantics; who consumes the table; meaning of `05 80 07 00`; payload codec and record type; whether the six payloads represent frames, parts, expressions, or something else.

### Next

1. Continue with the PE section table and code cross-references; the actual `summary.json` output is not currently present in the accessible Library.
2. Get the local `summary.json` section rows (or the executable itself) so the relevant report offsets can be mapped to section/RVA/VA.
3. Obtain at least one more individual Face package before treating the Face00 layout as a family-wide invariant.

## Evidence boundaries

### Confirmed

- The executable contains identifiers for portraits, animated faces, face diagnostics, expressions, and dialogue-adjacent face reporting.
- The `[Act28]` diagnostic format logs `blink` and `lip` fields.
- The `[Cast27]` diagnostic format logs cel/action/phase/talk/walk/sequence/tick-related fields.
- `Face00.pack` has an eight-entry little-endian offset table delimiting seven intervals, one 64-byte interval followed by six larger intervals with the same four-byte prefix.

### Inferred — not yet accepted as format facts

- The identifiers suggest separate but related portrait and animated-face code paths.
- The `blink` and `lip` fields suggest face animation state is represented in a diagnostic data path.
- The six larger intervals may be records belonging to one portrait/face resource. They must **not** yet be called six frames, six expressions, or six animation tracks.

### Open

- Which functions reference the strings and which code paths emit the diagnostic records.
- Conversion of report file offsets to PE RVA/VA using the section table.
- Whether `VB_PORTRAITS` and `VB_ANIME_FACES` are feature names, package names, log categories, or a mixture.
- The exact binary schema of the seven `Face00.pack` intervals.
- Whether the first 64-byte interval is a palette, index table, descriptor table, or another structure.
- The role of the common `05 80 07 00` prefix.
- The relationship between face records, speaker/dialogue identifiers, expression selection, blink/lip updates, and timing.
- The mapping from the 50 inventory paths to character IDs and original source portrait/dialogue mapping.

## Next analysis steps

1. Read the PE section table from the local triage `summary.json` and map each listed file offset to its containing section and RVA. Do not treat raw file offsets as runtime addresses.
2. Locate code/data cross-references to `VB_PORTRAITS`, `VB_ANIME_FACES`, `VB_FACE_LOG`, `VB_FACE28_LOG`, and the `[Act28]` / `[Cast27]` format strings. Recover the containing functions and call sites before assigning semantics.
3. Inspect the local code around the `[Act28]` and `[Cast27]` emitters; trace producers of the logged `blink`, `lip`, `cel`, `action`, `phase`, and `seq` values.
4. Parse the seven `Face00.pack` intervals independently. Compare another individual Face package only if it is already present locally; no full archive upload is required.
5. Connect the executable's resource lookup and dialogue dispatch to the resource record schema. Only then choose an implementation representation (frame sequence, layered parts, skeletal animation, or other).
6. Keep the port requirement explicit: HD character portraits must retain animation and expression changes; a static one-image-per-character replacement is not sufficient. Preserve an original/HD category switch and the established character/dialogue mapping.

## Implementation constraint

Do not choose a portrait animation technology from the current evidence. First establish record boundaries, function references, runtime update cadence, and dialogue/character mapping. Treat the current findings as a reverse-engineering checkpoint, not an implemented feature.

## 2026-12-28 — PE file-offset to RVA/VA mapping

The user ran the report-derived section mapping against the same executable and supplied the complete section table. The relevant strings all fall inside `.rdata`; none of the listed offsets is in the overlay.

PE image base: `0x140000000`.

| File offset | Section | RVA | VA |
|---:|---|---:|---:|
| `0x2EA6571` | `.rdata` | `0x02EA7771` | `0x142EA7771` |
| `0x2EA6915` | `.rdata` | `0x02EA7B15` | `0x142EA7B15` |
| `0x2EA6962` | `.rdata` | `0x02EA7B62` | `0x142EA7B62` |
| `0x2EA6A39` | `.rdata` | `0x02EA7C39` | `0x142EA7C39` |
| `0x2EA6D14` | `.rdata` | `0x02EA7F14` | `0x142EA7F14` |
| `0x2F4D008` | `.rdata` | `0x02F4E208` | `0x142F4E208` |
| `0x2F4D0AA` | `.rdata` | `0x02F4E2AA` | `0x142F4E2AA` |
| `0x2F4D0FD` | `.rdata` | `0x02F4E2FD` | `0x142F4E2FD` |
| `0x2F4D10B` | `.rdata` | `0x02F4E30B` | `0x142F4E30B` |
| `0x2F5340F` | `.rdata` | `0x02F5460F` | `0x142F5460F` |
| `0x2F53AAE` | `.rdata` | `0x02F54CAE` | `0x142F54CAE` |
| `0x2F57163` | `.rdata` | `0x02F58363` | `0x142F58363` |
| `0x2F57186` | `.rdata` | `0x02F58386` | `0x142F58386` |
| `0x2F5726C` | `.rdata` | `0x02F5846C` | `0x142F5846C` |
| `0x2F5757A` | `.rdata` | `0x02F5877A` | `0x142F5877A` |
| `0x2F57925` | `.rdata` | `0x02F58B25` | `0x142F58B25` |
| `0x2F876E4` | `.rdata` | `0x02F888E4` | `0x142F888E4` |
| `0x2F87722` | `.rdata` | `0x02F88922` | `0x142F88922` |
| `0x30EFA54` | `.rdata` | `0x030F0C54` | `0x1430F0C54` |
| `0x30EFB3C` | `.rdata` | `0x030F0D3C` | `0x1430F0D3C` |
| `0x30F01A4` | `.rdata` | `0x030F13A4` | `0x1430F13A4` |

### Section layout relevant to the mapping

- `.text`: RVA `0x1000`, raw offset `0x400`, raw size `0x2B3EA00`, virtual size `0x2B3E966`.
- `.rdata`: RVA `0x02B40000`, raw offset `0x02B3EE00`, raw size `0x71C800`, virtual size `0x71C704`.
- ImageBase `0x140000000`; the displayed VA values are `ImageBase + RVA`.
- The target strings are therefore all mapped image data in `.rdata`, making RIP-relative code references and possible pointer-table indirections the next useful search targets.

### Evidence boundary

The mapping establishes the address translation and section membership only. It does **not** identify any referencing instruction, containing function, code path, or caller. Those require disassembly/xref evidence from the executable bytes.

### Next action

Run a read-only AMD64 string-xref scan over `.text` for the mapped `.rdata` addresses and check pointer-sized references in mapped data sections. Validate candidate instruction references with an x86-64 decoder before treating them as code xrefs. Keep the executable itself and raw report outside Git.

## 2026-12-29 — complete 50-pack survey and cross-resource identity

A complete binary survey was made of `Face00.pack` through `Face49.pack` from the connected private input corpus. All 50 files were read as actual binary blobs, not Git LFS pointer stubs. The detailed per-file inventory and Git blob IDs are recorded in `VBRBC/inputs/reports/face_pack_survey_2026-12-29.json`.

### Common container structure — confirmed in all 50 files

- File sizes range from 2,592 to 6,516 bytes.
- Bytes `0x00–0x0F` are eight little-endian 16-bit offsets.
- The first two offsets are always `0x10` and `0x50`.
- The interval `[0x10, 0x50)` is 64 bytes / 32 little-endian 16-bit values. This remains a palette/CLUT candidate; the pixel/index interpretation has not yet been decoded.
- The remaining table entries delimit exactly six payload blocks per file.
- All offset tables are monotonic, remain within the file, and end exactly at EOF.
- All 300 payload blocks begin with `05 80 07 00`.
- Payload lengths range from 404 to **1,132** bytes. (The earlier preliminary maximum of 1,116 bytes was incorrect; `Face09` contains a 1,132-byte block.)

### Six-block identity patterns

The pattern digits below label byte-identical payload groups in slot order 0–5. For example, `010001` means A,B,A,A,A,B. These are exact byte comparisons, not visual similarity estimates.

| Pattern | Unique payloads | Packs | Count |
|---|---:|---|---:|
| `012345` | 6 | All packs except those listed below | 35 |
| `012002` | 3 | `Face15`, `Face35` | 2 |
| `012304` | 5 | `Face27` | 1 |
| `010002` | 3 | `Face36` | 1 |
| `010001` | 2 | `Face37`, `Face39`, `Face41`, `Face47`, `Face48`, `Face49` | 6 |
| `000000` | 1 | `Face38`, `Face40` | 2 |
| `012001` | 3 | `Face43` | 1 |
| `012221` | 3 | `Face44` | 1 |
| `012341` | 5 | `Face46` | 1 |

Overall unique-payload distribution: 35 packs have six unique blocks; 2 have five; 5 have three; 6 have two; and 2 have one.

### Palette-candidate observations

- 46 packs contain 32 unique 16-bit words in the 64-byte candidate region.
- `Face00` contains 28 unique words.
- `Face23`, `Face25`, and `Face32` contain 17 unique words.
- The 32-word region is consistent with a small colour/index table, and the earlier RGB555 interpretation of `Face00` looks plausible, but it is not yet a decoded/confirmed CLUT. Keep that distinction in code and documentation.

### Exact duplicates and cross-directory identity

- `Face23.pack`, `Face25.pack`, and `Face32.pack` are byte-identical. Their Git blob SHA is `6b0b137bb34025546073e46ff63c9901c028268e`.
- `Face29.pack` is byte-identical to `Game/Content/Effects/Pack410.lz` (both 5,696 bytes; Git blob SHA `d6cdd5334259c6d5f29198d90a8f0026d1b8cee5`). This is an exact cross-directory resource identity, not merely a matching header or size.
- Comparing the 50 face-pack blob IDs against all 537 `.lz` files found exactly one cross-directory match: `Face29.pack` / `Effects/Pack410.lz`.

The `Pack410.lz` identity is a significant new lead: the six-slot container bytes are not exclusive to files named as portraits. It may be a generic six-payload visual-resource format reused by another content category. The path name alone does not establish semantic ownership.

### Codec status and evidence boundary

- The four-byte block prefix `05 80 07 00` is common to all 300 blocks, but its meaning is unknown: record magic, codec header, dimensions/format marker, or part of the compressed stream are all still possible.
- Common zlib/gzip/bzip2/xz/raw-DEFLATE attempts did not decode the inspected `Face00` block. No accepted pixel stream or image has yet been produced.
- Six payload slots and exact reuse patterns are confirmed. They are **not yet proven to be six animation frames**, named expressions, or blink/lip states.
- The cross-directory duplicate establishes byte identity and shared structure, not the role of `Pack410.lz`.

### Next actions

1. Decode one payload block from a six-unique pack and one from a fully repeated pack (`Face38` or `Face40`); try to identify the codec and output dimensions.
2. Test the 32-word region as RGB555/RGB5551 or another palette format only after obtaining an index/pixel plane.
3. Examine `Effects/Pack410.lz` in its surrounding effect-resource context; check whether its runtime path shares the same loader as the face-pack path.
4. Once a visual decode exists, correlate the six slots against `[Act28]` `blink`/`lip` telemetry. Do not assign semantics before that.
5. Continue to treat `[Cast27]` actor/cel state as a separate path until PE XREFs prove a relationship.

### Candidate relationship to the `[Faces43]` counter

The directory contains 50 numbered pack files but only 48 distinct complete-file byte sequences: `Face23`, `Face25`, and `Face32` are one exact duplicate group. This raises a testable hypothesis that the diagnostic `[Faces43] %d original portraits from the disc, %d different` may distinguish the number of original portrait IDs from the number of distinct underlying portrait records.

Do **not** record the expected counter values as confirmed. The second count may be based on decoded image identity or a different runtime key, and the face-pack byte identity has not yet been visually correlated with the counter implementation. Confirm through the `[Faces43]` function or a runtime log capture.

### 2026-12-29 — codec probes for the common block prefix

The leading bytes `05 80 07 00` invite one possible interpretation: a type/version byte `05` followed by a little-endian 24-bit target size `0x0780` (1,920 bytes). This is only a hypothesis. A trial against the six `Face00` blocks tested a common PSX LZS variant with a 4-KiB ring, initial fill `0x20`, write index `0xFEE`, LSB-first control bits, and the usual 12-bit reference-position / 4-bit length token.

With an artificial output stop at 1,920 bytes, the trial produced the following source consumption:

| Face00 slot | Bytes after prefix | Source consumed at 1,920 output | Bytes left |
|---:|---:|---:|---:|
| 0 | 976 | 551 | 425 |
| 1 | 1,036 | 569 | 467 |
| 2 | 948 | 558 | 390 |
| 3 | 1,072 | 557 | 515 |
| 4 | 968 | 551 | 417 |
| 5 | 988 | 554 | 434 |

The output under this variant is dominated by the ring's initial `0x20` fill (about 90.7–91.7% of the first 1,920 output bytes). Continuing through the whole source yields inconsistent output lengths (3,218–3,834 bytes) and each block ends with an incomplete instruction. A provisional 4bpp 64×60 rendering of slot 0 was incoherent stripe/noise, not a recognisable face image.

**Conclusion:** the standard LZS variant is not a valid complete decoder for this block format. Stopping at 1,920 bytes because `0x0780` suggests that size is circular reasoning, not proof. Do not mark the codec, dimensions, or palette as confirmed.

A second, deliberately provisional attempt used the mixed RLE/LZS control ranges discussed for Front Mission 2 portraits. It also failed to parse a complete block consistently. That other format is only a comparison lead, not evidence that these packs use the same codec.

Useful generic background references (not a format identification):

- PSX compression-format survey: https://psx-spx.consoledev.net/dev/ps1/cdr/cdromfileformats/compression/
- Front Mission 2 mixed RLE/LZS portrait-compression discussion: https://forums.qhimm.com/index.php?topic=7365.0

Full numeric trial results are in `VBRBC/inputs/reports/face_pack_survey_2026-12-29.json`, under `compression_trials`.

### 2026-12-29 — scope of the `Pack410.lz` cross-directory match

The surrounding Effects resources were inspected at the top level: `Game/Content/Effects/Pack357.lz` through `Pack420.lz` (64 files). Only `Pack410.lz` has the same eight-offset outer table and it is byte-identical to `Face29.pack` (5,696 bytes; identical Git blob SHA). The other 63 files have different leading structures (examples include `Pack358` `00 88 ...`, `Pack408` `00 A6 ...`, `Pack411` `00 58 ...`, and `Pack412` `4A 10 BB C0`).

This narrows the interpretation: there is one confirmed cross-directory duplicate, but the inspected Effects range does **not** show a broad family of the Face six-slot container. `Pack410.lz` may be a resource copied/reused in a second category; this one instance does not establish a generic Effects loader or common format usage across that directory.


### 2026-12-29 — global payload-block comparison across all 50 packs

A second pass indexed every one of the 300 payload blocks across the full `Face00`–`Face49` corpus. Each candidate fingerprint combines block length and 64-bit FNV-1a. The per-pack identity groups were already established by byte-for-byte comparison; the only cross-file fingerprint groups are accounted for by the known exact duplicate full-pack group.

- 50 packs / 300 payload blocks.
- 237 distinct block fingerprints.
- 31 repeated fingerprint groups total: 25 occur only within a single pack; the remaining 6 occur across three filenames.
- All six cross-file groups are the same slot numbers in `Face23.pack`, `Face25.pack`, and `Face32.pack`. Those three entire files are byte-identical (same Git blob SHA `6b0b137bb34025546073e46ff63c9901c028268e`).
- After collapsing that duplicate-file group, no exact payload block is shared between two different unique Face pack files.

This weighs against a design where common identical eye/mouth/face-part blocks are reused across many different character packs. It is consistent with the six payloads being character-specific states/frames or components, but does not tell us which. Do not assign semantics to slot 0–5 yet.

Full index: `VBRBC/inputs/reports/face_block_cross_index_2026-12-29.json`. Per-pack block fingerprints: `VBRBC/inputs/reports/face_block_hashes_00-09.json` through `face_block_hashes_40-49.json`.

### 2026-12-29 — entropy and direct FM2 codec rejection

A 980-byte raw sample extracted as `Face00.pack` slot 0 was supplied for byte-level inspection. Its SHA-256 is `86db8fb4a3feeda631b5b5f1f53d259ee8fc220bf039723e6b282946dd1a12de`; its 64-bit FNV-1a variant matches the Face00 slot-0 fingerprint `1fdaad74b426b417` in the global block index.

- Shannon byte entropy: 7.624223 bits/byte over the 980-byte block; 7.62791 bits/byte after excluding the four-byte prefix.
- 242 distinct byte values; one-bit fraction 0.43686. Lagged byte correlations for lags 1/2/4/8/16 were approximately −0.0176 / 0.0191 / −0.0201 / −0.0043 / −0.0316.
- Generic decompression probes rejected zlib, raw DEFLATE, gzip, bzip2, xz/LZMA auto, Brotli, LZ4 frame, and LZ4 block.
- Recompressing the sample did not reduce it: zlib level 9 produced 991 bytes, bzip2 1,233 bytes, and LZMA preset 6 produced 1,040 bytes.
- A separate entropy pass across all 300 payload blocks put the range at 7.35974–7.69756 bits/byte (`Face23` slot 2 minimum; `Face31` slot 2 maximum).

These figures support treating the stored blocks as already transformed/high-entropy data, but do not distinguish custom entropy coding from encryption or another packed representation.

#### Direct test of the published Front Mission 2 mixed RLE/LZS control rules

The published FM2 portrait-compression analysis describes a `PB 00 00` file marker and token ranges for literal, RLE, one-byte back-reference, and two-byte back-reference records. Applying those token rules after the Face block's 4-byte prefix gives:

1. First token `5D 97 24`: interpreted as an RLE run of 32 bytes of value `0x97`, followed by 36 literal bytes.
2. Next token begins at compressed offset `0x27`: control `C4`, following bytes `9F 29` → little-endian distance `0x299F` (10,655), while only 68 output bytes have been produced.
3. The back-reference is invalid and the stream cannot be decoded under that published scheme.

The sample prefix is `05 80 07 00`, not `50 42 00 00` (`PB` plus two zero bytes). This is an additional mismatch, not proof that no related derivative exists. Result: **direct FM2 codec reuse is rejected**; a modified derivative remains open only if later code evidence supports it.

Reference: https://forums.qhimm.com/index.php?topic=7365.0 (original control-range discussion and worked references).

Full numeric evidence: `VBRBC/inputs/reports/face_pack_survey_2026-12-29.json`, field `entropy_and_format_tests`.


## 2026-12-29 — original EXE XREF, Face codec recovered, all 300 blocks decoded

The user supplied `VanguardGame.exe.zip`; the ZIP was extracted with Python's standard-library `zipfile` module. The analyzed EXE is PE32+ AMD64, 54,985,728 bytes, SHA-256:

`b00c052b5a68b5aae679e635230d7884d3ce7a947afdb32c2ecd0e3331b8e469`

**Provenance:** this uploaded ZIP is not byte-identical to the ZIP currently stored in the connected VBRBC `main` branch. Findings below apply to the uploaded EXE hash above. The original executable and extracted binary remain outside Git.

### Confirmed Face loader and block format

Static disassembly of VA `0x14278DD70` (RVA `0x0278DD70`) located the Face pack reader/decoder. It validates the six-slot offset table and the common block marker `05 80 07 00`, then expands each payload to `0x780` (1,920) palette indices.

The token grammar recovered directly from the bit-extraction and back-reference branches is:

- **Literal:** `0` control bit followed by a 5-bit palette index (6 bits total).
- **Back-reference:** `1` control bit, 8-bit source position, then a 4-bit length code (13 bits total); decoded copy length is `length_code + 3`.
- Bits are read MSB-first from little-endian 32-bit words. The reader's upper bound is `(block_length & ~3) * 8 - 32`.
- The zero-initialized history is a 256-byte circular buffer. A decoded byte at output position `p` is written to `(p + 0xEE) & 0xFF`; a copy reads forward from `(source + i) & 0xFF`, including overlapping copies.

This is the game's own compact palette-index LZ-style stream. The earlier entropy, generic-compression, and direct FM2 codec probes were useful exclusions, but they are superseded as the primary format investigation: the real decoder is now identified. The FM2 format is not used as the decoder.

### Confirmed palette and image geometry

- `[0x10,0x50)` is a table of 32 little-endian RGB555 words, not merely a palette candidate.
- The decoder creates a 40×48 index canvas (`0x780` bytes).
- The renderer removes a 2-pixel border on each side, leaving 36×44 visible pixels.
- Each RGB555 component is expanded from 5 to 8 bits by `(v << 3) | (v >> 2)`; alpha is set to `0xFF`.
- The visible RGBA buffer is `0x18C0` bytes.
- The six Face00 slots were decoded and visually inspected. They are recognizable, distinct facial images.

The six slots are therefore six full portrait variants. Their exact semantics remain **open**: the static decode alone does not prove that they are six chronological animation frames rather than expression/action alternatives.

### Confirmed in-engine image cache

After creating the visible image, the EXE computes a 32-bit FNV-1a key with initial value `0x811C9DC5` and multiplier `0x01000193`, hashing the 15-bit palette word for each visible pixel (the high bit of the palette's second byte is masked with `0x7F`). Cache entries allocate `0x18E0` bytes, store the key at `+0x1C`, and place the `0x18C0` RGBA buffer at `+0x20`. Matching keys reuse an existing image. The loader's diagnostic format is:

`[Faces43] %d original portraits from the disc, %d different\n`

The code iterates 50 pack records and six payload slots per record. The diagnostic's second runtime value is produced by the image cache; do not infer its number from the 300 payload count.

### Optional numbered PNG override is called from the Face loader

- `cast/%02d.png` is loaded by a helper at RVA `0x0278F210`–`0x027956D1`. It is a separate PNG decoder/override routine, but the Face-pack loader calls it directly at VA `0x14278E989` after creating the decoded-frame DIB. The Face loader passes dimensions plus a metadata/key value carried in its sixth argument; the helper returns a status that controls whether the optional override branch is used.
- `VB_PORTRAITS`, `VB_ANIME_FACES`, and `VB_FACE28_LOG` are read in a configuration function at RVA `0x027D0120`–`0x027D0D02`; these are flags/configuration, not codec tokens.
- `VB43_INK` and `ink/%02d.png` are constructed by a helper at VA `0x14273FDC0` that is called from the same numbered cast-image helper. Both `ink/%02d.png` and `cast/%02d.png` use the same computed 00–23 asset number; their relationship to Face slots 0–5 is still not established.
- The Face loader → numbered cast-PNG override call is confirmed, and both Act28 and that helper are gated by the same `VB_ANIME_FACES` global. A direct call from the Act28 handler into either loader, or a mapping from its blink/lip values to Face slots 0–5, remains unproven. Do not assign blink, lip, or expression labels to slots 0–5 yet.

### Corpus validation

The recovered decoder was checked against the repository's full `Face00.pack`–`Face49.pack` set:

- 50 six-slot packs and 300 payload blocks inspected.
- All 50 outer offset tables passed validation.
- All 300 blocks passed the marker check and decoded without bitstream underflow.
- Every block emitted exactly 1,920 indices; every index was in `0..31`.
- For all blocks, consumed bits fit the executable's bound; the unused tail ranged from 0 to 31 bits.
- Face00's six visible outputs are recognizable portraits, confirming the index stream, palette expansion, and crop together.

A Python standard-library decoder was added at `VBRBC/inputs/tools/face_pack_decode.py`. Its built-in self-test covers literal tokens, overlapping back-references through the circular history, and PNG signature/dimensions; the equivalent synthetic token/PNG checks passed independently. The 300-block corpus check passed using the recovered decoder logic. The VBRBC report `inputs/reports/face_codec_and_exe_xref_2026-12-29.md` records the EXE identity, code addresses, format, cache, and remaining questions.

### Updated next actions

1. Recover the mapping from the 50 pack indices to original character/portrait IDs and dialogue speaker identifiers.
2. Trace the runtime state/command that selects each of the six slots; correlate it with `[Act28]` blink/lip telemetry before assigning semantics.
3. Establish whether `VB_ANIME_FACES`, `VB_FACE28_LOG`, and the numbered `cast/%02d.png` override path converge on the same display layer or remain separate features.
4. Capture the `[Faces43]` diagnostic at runtime and verify its two counts against the pack inventory and unique rendered-image cache.
5. Keep P2b as a research/implementation blocker until one real dialogue sequence is mapped end-to-end. The decoder alone is not an implemented HD animated-portrait replacement.


## 2026-12-29 follow-up — Act28 logger is gated by the same anime-face switch

A second XREF pass tied the diagnostic format and the feature flags to exact globals and code sites:

- `VB_PORTRAITS` is read at VA `0x1427D0268` and stored in global byte `0x1694A57AE`; the action/glyph processor and several related render paths check this global.
- `VB_ANIME_FACES` is read at VA `0x1427D045C` and stored in global byte `0x1694A57BB`. That same global gates branches in the Act28 processor at VAs `0x1426C83CC` and `0x1426C84B4`, and the numbered cast-PNG loader at VA `0x14278F2C4`.
- `VB_FACE28_LOG` is read at VA `0x1427D0B86` and stored in global byte `0x16952F6A4`; the Act28 handler tests that byte at VA `0x1426C8A39` immediately before emitting its diagnostic.

The diagnostic format is:

`[Act28] f=%u lane=%d key=%08x n=%d glyph=%d new=%d choice=%d blink=%u lip=%u\n`

It is emitted at VA `0x1426C8A82` inside the handler at VA `0x1426C43D0` (RVA `0x026C43D0`). One direct caller is at VA `0x1425A85A6`, in caller function RVA `0x025A78F0`–`0x025AC626`.

**Confirmed connection:** the same `VB_ANIME_FACES` feature flag controls an Act28 glyph/action-processing branch and the `cast/%02d.png` numbered image-loading path. The Act28 logger reports explicit `glyph`, `choice`, `blink`, and `lip` fields, so it is now the primary target for reconstructing state-to-image selection.

**Still open:** this shared feature gate does not prove a direct link between the Act28 values and slot 0–5 of the Face pack decoder. No definitive slot-to-state mapping or direct static call between the Face decoder and Act28 handler has been identified yet. Do not equate the six Face pack variants with blink/lip states until that mapping is traced.


## 2026-12-29 follow-up — Act28 blink/lip event packing

A deeper disassembly of the Act28 handler at RVA `0x026C43D0` identified an 11-entry DWORD lookup table in `.rdata` at VA `0x142F608B0`:

`[1, 4, 8, 10, 10, 9, 7, 5, 3, 2, 1]`

The handler calculates an index in the range 0–10 and loads the corresponding table value into `edi` at VAs `0x1426C89EB`–`0x1426C89F4`. That value is passed as the `blink` field of the `[Act28]` diagnostic at VA `0x1426C8A5E`.

A separate value is produced by converting a scaled double from `[r14+0x18]` and is retained in `r12d`; it is passed as the `lip` field at VA `0x1426C8A59`. Another independently calculated/interpolated value is shifted into bits 16–23. The handler builds an event dword in this layout:

- bits 0–7: the selected table value logged as `blink`;
- bits 8–15: the separately calculated value logged as `lip`;
- bits 16–23: another calculated/interpolated component;
- bit 24: set (`0x01000000`).

The dword is stored in the per-item event array at `[rsp + 4*r13 + 0x1B24]` (VA `0x1426C8A31`).

**Confirmed:** blink and lip are separate pieces of state in the Act28 handler's event record; the blink value is selected from an 11-entry lookup table, while lip is calculated separately.

**Still open:** the table's temporal units/phase meaning have not been verified at runtime, and its 11 values are not the six Face pack slots. No direct mapping from these event fields to Face slot 0–5 has yet been established. Do not equate the table or event fields with the Face pack slot index.


## 2026-12-29 follow-up — direct Face loader to cast-PNG call

The call at VA `0x14278E989` inside the Face-pack loader directly invokes the numbered PNG helper at VA `0x14278F210`. The call occurs after the base DIB has been created. The Face loader passes `esi` in `edx`, `r14d` in `r8d`, and `ebx` in `r9d`; `ebx` is the metadata/key value supplied in the Face loader's sixth stack argument. Its caller at VA `0x1427808D0` loads that value from `[rdi + 4*r12 + 0x6B0]`. It is distinct from the Face loader's own six-slot loop counter `r12d`.

The PNG helper takes the incoming key as `ebp`, checks `VB_ANIME_FACES` at VA `0x14278F2C4`, constructs `cast/%02d.png` using the lookup path, and returns a status consumed by the Face loader at VA `0x14278E99B`. The return selects between the override-image path and the fallback/cleanup path.

**Updated conclusion:** numbered cast PNG is an optional replacement/overlay hook integrated into the Face-pack loading route, not a fully independent portrait system. Its lookup key and numbered filename are computed by the helper; they are not established as the Face pack index or the six-slot number. The relation between the Act28 state record and that key is still open.


## 2026-12-29 follow-up — 232 metadata keys map to 24 paired cast/ink asset IDs

The numbered image helper's lookup now resolves as follows:

- A 232-entry DWORD key table is located at VA `0x142F5D040`; all 232 values are unique in the analyzed EXE.
- The helper scans four keys at a time and compares the incoming metadata value passed from the Face loader.
- On a match, it reconstructs the key's ordinal, `r10 = 0..231`.
- It computes `r11 = floor(r10 / 10)` with the reciprocal-multiply sequence (`0xCCCCCCCD`, shift `0x24`), yielding an asset ID `00..23`. Ten key ordinals map to each ID; the final bucket has two keys.
- If no key matches, the helper uses `r10 = 236`, which also resolves to asset ID `23`.
- The same `r11d` is used by both the `ink/%02d.png` path builder (VA `0x14273FDC0`) and the `cast/%02d.png` path formatter (format VA `0x142F90D92`). The ink path helper also receives the configuration lookup key `VB43_INK` (VA `0x142F60C06`).

**Confirmed:** Face metadata keys feed a shared 24-number namespace for the ink/cast PNG pair. This index is computed from a 232-entry lookup table and is distinct from both the FaceNN pack number and the Face loader's six-slot counter. The ten-key grouping does not, by itself, prove ten chronological animation frames.

The current VBRBC tree contains 12 tracked ink files, `Game/assets/ink/00.png`–`11.png`, and no tracked `cast/*.png` files. This is a useful corpus lead, but the exact runtime asset root and fallback behavior remain to be checked.


### Ink PNG sample metadata

The first tracked file `Game/assets/ink/00.png` is 1920×1844, 8-bit RGB (PNG color type 2), non-interlaced, with no alpha channel. This header check applies to `00.png` only; the other 11 tracked ink PNGs have not yet been individually inspected. No visual or compositing role is inferred from this metadata alone.


## 2026-12-29 follow-up — cast/ink lookup keys are image-content fingerprints

The 232-entry table at VA `0x142F5D040` is a table of 32-bit image fingerprints, not an arbitrary sequence of metadata IDs. The EXE helper at VA `0x1426F90D0` computes a 32-bit FNV-1a fingerprint with seed `0x811C9DC5`, multiplier `0x01000193`, over the 36×44 visible image region (source rows 2–45 and columns 2–37). It masks each little-endian RGB555 pixel word with `0x7FFF` before hashing. This is the same construction used by the Face renderer/cache.

The per-entry fingerprints are prepared by the function at VA `0x1426BA320`:
1. It calls `0x1426F90D0` and stores the returned image fingerprint at indexed field `+0x6A0`.
2. It compares descriptor byte `[r8+0x08]` against `[r8+0x10]`, storing the comparison result in indexed field `+0x6F8`.
3. If the bytes differ in the tested direction, it calls the fingerprint helper again in mode `1` and stores that result at `+0x6B0`; otherwise it copies `+0x6A0` to `+0x6B0`.
4. The Face draw/loader wrapper at VA `0x1427808D0` passes `+0x6B0` to the Face loader first; if that returns false, it retries with `+0x6A0`.

Consequently, `+0x6A0` and `+0x6B0` are primary/alternate image-content fingerprint keys, distinct from the FaceNN pack ID and its six-slot loop counter. The alternate key is computed only when the two descriptor bytes satisfy the comparison; the semantic names of those fields and the meaning of helper mode 1 remain unverified.

The numbered-image helper maps a matching fingerprint's ordinal in the 232-entry table to `floor(ordinal/10)`, yielding IDs `00`–`23`. Those same IDs are used for both `cast/%02d.png` and `ink/%02d.png`. This completes the code-level bridge from a decoded image's visual fingerprint to the optional numbered PNG assets.

**Full corpus comparison completed — 2026-12-29:** the FNV-1a key was independently calculated for all 300 decoded FaceNN slots (50 packs × 6 slots) and compared with the 232-entry EXE table:

- 286/300 slot occurrences matched an embedded key.
- The 14 non-matching occurrences collapse to five distinct image fingerprints:
  - EB39D16C: Face47 slots 1 and 5.
  - 780CB83D: Face48 slots 0, 2, 3, 4.
  - 9CC05FBD: Face48 slots 1 and 5.
  - 64742C08: Face49 slots 0, 2, 3, 4.
  - 3FF1429A: Face49 slots 1 and 5.
- All slots in Face00–Face46 match. Face47 has four matches and two misses; Face48 and Face49 have no matches.
- The unmatched-key branch at VA `0x14278F4B8`–`0x14278F4C4` sets ordinal 236 but accepts it only for the exact incoming fingerprint `3FF1429A`, which maps to asset number 23. Any other unmatched key jumps to VA `0x142795359`, where the helper returns false. Therefore the four other unmatched base fingerprints (`EB39D16C`, `780CB83D`, `9CC05FBD`, `64742C08`) are not generically assigned to number 23. The wrapper then retries the other per-entry fingerprint field (`+0x6A0` / `+0x6B0` ordering described above); whether that second key matches depends on the descriptor and has not yet been exhaustively computed for these 14 slot occurrences. `3FF1429A` is the only one of the five unmatched base hashes confirmed to take the number-23 exception path.

This confirms the fingerprint lookup against the complete Face corpus. It does not assign semantic roles to the final three packs or prove whether the PNG path is replacement artwork or a complementary layer.


## 2026-12-29 follow-up — fingerprint helper reads an 8bpp texture from the VRAM mirror

The exact routine at VA 0x1426F90D0 resolves the earlier uncertainty about the mode argument. It does **not** select a separate byte lane or prove a second animation plane.

- The EXE maintains a 0x100000-byte (1 MiB) VRAM mirror at VA 0x1446B4230. Initialization at VA 0x140029B30 clears exactly this size; accessor VA 0x14002A9E0 returns its base.
- The fingerprint helper accepts a packed descriptor pointer. It tests bits 23–24 of the descriptor DWORD at +0x10 with mask 0x01800000 and proceeds only when the value is 0x00800000, matching the 8bpp mode in PSX GPU texture-page encoding.
- From the descriptor at +0x08, it derives the U/V origin and CLUT base. From +0x10, it derives the second U coordinate, texture-page X base (64-word aligned), and texture-page Y bit.
- The initial U is the smaller low-byte U coordinate from the two descriptor DWORDs. The helper adds its mode argument to that U.
- For each visible output pixel (x=2..37, y=2..45), it locates the appropriate 16-bit word in the VRAM mirror, selects the low or high byte according to U parity, treats that byte as an 8-bit palette index, adds the descriptor's CLUT base, and reads the resulting RGB555 word.
- The 15-bit RGB555 word is fed into FNV-1a (seed 0x811C9DC5, multiplier 0x01000193). If an optional output pointer is supplied, the routine also calculates a second FNV-1a value over the selected 8-bit palette indices and writes that value through the pointer.

The caller at VA 0x1426BA320 calculates the primary fingerprint with mode 0. If descriptor byte [+0x08] is greater than byte [+0x10], it calculates the alternate fingerprint with mode 1; otherwise the alternate field duplicates the primary fingerprint.

**Confirmed:** mode 1 increments the starting U coordinate by exactly one 8bpp texel in the same texture/CLUT sampling path. It does not choose another VRAM plane, a second interleaved byte lane, or a separately established animation frame.

**Still open:** the exact semantic names of the descriptor fields and why the caller uses the U+1 sample when the first U coordinate exceeds the second. Treat this as a coordinate/sample variant until the descriptor producer and runtime presentation establish more. Do not label mode 0/1 as blink, lip, expression, or animation frames.


## 2026-12-29 follow-up — ink-first, cast-fallback override order

A focused disassembly of the Face loader's cache setup at VA 0x14278F5E1 shows that the numbered ink and cast paths are not proven to be two composited layers:

1. The helper first builds ink/%02d.png with the shared group number and calls resource resolver VA 0x1427959E0.
2. It stores that resource object in the per-group cache at VA 0x16957DEA0.
3. It tests the cached object's qword at +0x08 (VA 0x14278F607).
4. If +0x08 is nonzero, the code skips construction/loading of cast/%02d.png.
5. If +0x08 is zero, it formats cast/%02d.png at VA 0x142F90D92 and submits it to the same resolver.

Thus the observed order is ink-first, cast-fallback. The cached object's `+0x08` field is specifically its HDC: the resolver creates it with `CreateCompatibleDC(NULL)` at VA `0x142795EBC`, and cleanup releases it with `DeleteDC`; `+0x10` is the HBITMAP from `CreateDIBSection` and is released with `DeleteObject`. A non-null ink HDC therefore suppresses the cast fallback; a missing HDC causes the cast path to be attempted. There is no evidence that these two files are simultaneously alpha-composited as separate layers.

Resource resolver VA 0x1427959E0 has a 12-entry fast path: it constructs and compares the caller's full path against canonical ink/00.png through ink/11.png, then selects the corresponding pre-indexed resource/cache entry. If none matches, it proceeds to the generic full-path cache/loader path rather than rejecting the path. Thus the 00..11 loop is not a hard cap on the shared 00..23 namespace or proof that ink/12..23.png cannot load; higher names use the general path.

VB43_INK is consulted by the ink path builder at VA 0x14273FDC0. Whether the option is a path root, enable switch, or resolver hint remains unresolved.


## 2026-12-29 follow-up — U+1 alternate key does not recover the five unmatched images

The fingerprint helper's mode-1 behavior was tested against the five distinct base images absent from the 232-entry table. Mode 1 shifts the starting U coordinate one 8bpp texel to the right in the same texture/CLUT sample. Recomputing the visible 36×44 RGB555 FNV-1a key with that one-texel shift gives:

| Face source | Base U key | U+1 key | U+1 present in 232-key table? |
|---|---:|---:|---|
| Face47 slots 1/5 | `EB39D16C` | `DE59402A` | No |
| Face48 slots 0/2/3/4 | `780CB83D` | `3FF7EDD3` | No |
| Face48 slots 1/5 | `9CC05FBD` | `FDFFA0A2` | No |
| Face49 slots 0/2/3/4 | `64742C08` | `5FD502E7` | No |
| Face49 slots 1/5 | `3FF1429A` | `2983CC30` | No |

None of these alternate fingerprints occurs in the 232-entry table, and none equals the special no-match key `0x3FF1429A`. For Face00–Face09 and Face10–Face19, the base keys all match the embedded table (60/60 in each range), while none of the tested U+1 keys match. A full U+1 sweep of the remaining ordinary packs is unnecessary to explain the five missing base-image identities.

**Interpretation:** the mode-1 U+1 key does not rescue any of the five unmatched Face images through the normal 232-key lookup. The base key `3FF1429A` remains the only one of the five that can take the explicit ordinal-236 / asset-23 exception. However, the caller only populates `+0x6B0` with the U+1 value when descriptor byte `[+0x08]` is greater than `[+0x10]`; this exact condition has not been runtime-captured for each Face entry. Therefore this is a confirmed key-table comparison, not proof of which key field is selected on every individual slot.


## 2026-12-29 follow-up — eight hard-coded cast fingerprint aliases

Before scanning the 232-entry hash table, the cast helper checks eight additional incoming fingerprint values. Each is rewritten to one of two existing table entries, with a separate stored tag:

| Incoming fingerprint | Rewritten table entry | Table ordinal | Asset group | Stored tag |
|---|---:|---:|---:|---:|
| `EAAC5137`, `7E5DAF0A` | `B5C1AFAA` | 203 | 20 | 1 |
| `04E761AC`, `B944E9C2` | `91F1913F` | 210 | 21 | 0 |
| `A605B56B`, `16587F3B` | `91F1913F` | 210 | 21 | 3 |
| `2509567E`, `6D5761E0` | `91F1913F` | 210 | 21 | 2 |

The two target table words were read directly from the analyzed EXE's 232-entry table at VA `0x142F5D040`: entry 203 is `0xB5C1AFAA`; entry 210 is `0x91F1913F`. The helper resolves these to numbered asset groups 20 and 21. It carries the stored tag in a separate local value (the ordinary non-alias path starts with `r9d = -1`) and sets a separate alias flag in `dil`. The later branch at VA `0x14278F6EC` tests only this value's sign (`sets al`): it distinguishes ordinary `-1` from any nonnegative alias tag, but does not branch separately on 0/1/2/3 in this routine.

**Confirmed:** the eight alias values are hard-coded remapping cases for groups 20 or 21. The stored tag integers 0–3 are separate from the asset group, hash ordinal, FaceNN pack number, and six-slot index; this routine consumes their sign only as an alias/non-alias marker.

**Open:** the purpose of storing the exact tag values 0/1/2/3 is not established by this routine. Do not name them as animation frame, expression, orientation, or crop modes.


## 2026-12-29 follow-up — VB_BASTION_FACE directly selects a portrait fingerprint

The wide setting name `VB_BASTION_FACE` is read by the Act28/portrait handler at VA `0x1426C4540` (handler entry `0x1426C43D0`), gated by `VB_PORTRAITS`. Its value is a path to a control file, not a PNG filename.

The handler rate-limits polling with `GetTickCount64` to once per 0xB4 ticks (180 ms), opens the configured path with `CreateFileW`, and accepts only a 12-byte command in the exact ASCII form `Bastion/1 N\n`, where N is 0–6. On a changed value it emits `[Workshop] Bastion expression %u\n` (format VA `0x142F607C3`).

**Correction to the earlier diagnostic-only interpretation:** the parsed number is also used in portrait selection. It is retained in local `[rsp+0x13C]` (VA `0x1426C4AB1`), compared against current global `0x1695451F8` at VA `0x1426C8C2D`, and then written to that global at VA `0x1426C8F22`.

The cast helper at VA `0x14278F210` recognizes special incoming key `0xF2C60660`. When it sees this sentinel at VA `0x14278F2AB`, it reads N from global `0x1695451F8` (VA `0x14278F2B3`) and substitutes DWORD `table[N]` from the 232-entry FNV fingerprint table at VA `0x142F5D040`. The chosen fingerprint then passes through the normal key lookup. The Face wrapper also incorporates the current Bastion state into its per-entry cache key (read at VA `0x14278E846`, stored at `+0x08` around VA `0x14278E9AF`). The sentinel substitution is performed before the helper checks `VB_ANIME_FACES` at VA `0x14278F2C4`; the flag-off branch still performs the standard 232-key fingerprint lookup, while the flag-on branch additionally processes eight hard-coded key aliases. Thus Bastion's special sentinel path is not inside that eight-alias-only conditional.

The first seven table entries have exact matches among the decoded Face packs:

| Bastion N | Table DWORD / FNV-1a | Exact decoded source | Asset group |
|---:|---|---|---:|
| 0 | `F2C60660` | `Face00.pack` slot 0 | 00 |
| 1 | `B773CAF2` | `Face00.pack` slot 1 | 00 |
| 2 | `A3222765` | `Face00.pack` slot 2 | 00 |
| 3 | `59E732D1` | `Face00.pack` slot 3 | 00 |
| 4 | `CDBB4E65` | `Face00.pack` slot 4 | 00 |
| 5 | `A9224E20` | `Face00.pack` slot 5 | 00 |
| 6 | `39D1AE5A` | `Face01.pack` slot 0 | 00 |

The asset number is `floor(ordinal/10)`, so all seven Bastion states request group `00`. The ordinal N is retained after choosing the group cache: the helper indexes a 28-byte per-key metadata table at VA `0x142F90DB0` and uses N-derived row/column and image-dimension calculations in the subsequent source-region setup. Therefore Bastion N selects a content fingerprint and also participates in per-key image-region selection; it is not reduced to a cache group number alone.

**Confirmed:** `VB_BASTION_FACE` is a file-driven selector for one of seven exact image-content keys. The first six values match all six Face00 slots, and value 6 matches Face01 slot 0. The setting is therefore directly connected to portrait asset selection, not merely Workshop logging.

**Still open:** the semantic names for the seven Bastion states and their precise relationship to expressions or animation timing are not yet established. The exact atlas/source rectangle interpretation of the 28-byte table at `0x142F90DB0` also remains open; do not assign temporal blink/lip labels based only on key order.


## 2026-12-29 follow-up — Bastion ordinal selects per-key source-region metadata

The cast helper preserves the matched 232-table ordinal after using `floor(ordinal/10)` to select the shared ink/cast resource cache. It then uses the original ordinal to select a separate 28-byte per-key metadata record at VA `0x142F90DB0`:

- Record address: `0x142F90DB0 + 28 * ordinal`.
- The DWORD at record offset `+0x14` is read at VA `0x14278F6E7`; five preceding DWORDs are floats at offsets `+0x00..+0x10`, and the final DWORD at `+0x18` is also consumed as a float by the later transform path.
- The integer at `+0x14` has values 0–5 across the 232 records (counts: 0→33, 1→63, 2→41, 3→79, 4→9, 5→7). It is used in a renderer branch selector (including a check equivalent to `mode + 4 == 5`); the semantic name of this mode field is not yet known.
- The original ordinal also derives a base source region from the loaded image dimensions. It computes `column = ordinal % 5` and `row = floor((ordinal % 20) / 5)`. For image width W and height H, base source X is `column * floor(W/10)`, base source Y is `ceil(row*H/4)`, source width is `floor(W/10)`, and source height is `ceil((row+1)*H/4) - ceil(row*H/4)`. The code realizes vertical rounding with `(value + 3) >> 2` for nonnegative dimensions. The selected pixels are then copied/repacked by further buffer operations; this defines the input selection region, not the final displayed output geometry.

For the seven Bastion indices, the current mapping is therefore:

| Bastion N / ordinal | Asset group | Derived column | Derived row | Metadata +0x14 |
|---:|---:|---:|---:|---:|
| 0 | 00 | 0 | 0 | 1 |
| 1 | 00 | 1 | 0 | 3 |
| 2 | 00 | 2 | 0 | 2 |
| 3 | 00 | 3 | 0 | 3 |
| 4 | 00 | 4 | 0 | 4 |
| 5 | 00 | 0 | 1 | 2 |
| 6 | 00 | 1 | 1 | 1 |

**Confirmed:** all seven Bastion choices use group asset 00 but retain separate ordinal-indexed metadata and source-region calculations. The 28-byte record also supplies transform parameters to later rendering code.

**Base source rectangle now resolved:** for `ink/00.png` (1920×1844), the selection is 192×461 pixels. The five X positions are 0, 192, 384, 576, and 768; the four Y positions are 0, 461, 922, and 1383. This is the rectangle read from the resource before later copy/repack/transform operations, not a fully confirmed final atlas cell or screen-space output.

**Still open:** the semantic names for the five floats, integer mode, and last float need labels from the downstream renderer or asset inspection. Do not equate the computed source grid positions to named expressions or animation frames yet.


## 2026-12-29 follow-up — all twelve ink PNGs share the same 1920×1844 RGB canvas

The PNG IHDR headers of all tracked files `Game/assets/ink/00.png`–`11.png` were checked. Every file is 1920×1844, 8-bit RGB (PNG color type 2), non-interlaced, with no alpha channel. This proves matching canvas/encoding but does not establish the images' visual semantics or whether they replace the base Face image.

The `ink/00..11` loop in resolver VA `0x1427959E0` is a pre-indexed fast path: it constructs candidate names and compares them against the supplied full path. When no candidate matches, the function continues into a generic full-path cache/loader route. The generic path routine at VA `0x1426FA730` copies/normalizes the supplied path and constructs a module-relative path using `GetModuleFileNameW` (IAT VA `0x1431A9F90`) before continuing through general resource/file handling. Therefore the 12-entry fast path does not cap the hash-derived asset namespace at 11; higher IDs can continue through the generic path, subject to file availability.


## 2026-12-29 follow-up — shared null callback exposes both VB43_ART and VB43_INK path hooks

The generic path-normalization helper at VA `0x1426FA730` queries the same indirect configuration callback slot at VA `0x1432CF450`, but with UTF-16 key `VB43_ART` (string VA `0x142F5CC7C`). It scans path components for the literal `next43art` and contains a conditional prefix/path-rewrite branch when a nonempty string is returned. This is separate from the `VB43_INK` key used by the indexed ink path builder.

Both keys call through the same callback slot. In the uploaded EXE that slot points to the null stub at VA `0x142842380` (`xor eax,eax; ret`), so neither path hook supplies a prefix in the unmodified binary. These are extension points in the path code, not evidence that the EXE reads active environment variables or ordinary config-file entries. The external mechanism that could replace the callback has not been identified.

## 2026-12-29 follow-up — downstream portrait source warp and resampling recovered

The renderer after the ordinal-specific source crop has now been traced beyond the earlier "copy/repack" boundary.

### Bitmap wrapper object

The 0x30-byte wrapper initialized by resolver VA `0x1427959E0` has the following confirmed fields:

| Offset | Meaning | Evidence |
|---:|---|---|
| `+0x00` | DIB pixel-data pointer | Used as the base for pixel addressing |
| `+0x08` | HDC | Created with `CreateCompatibleDC(NULL)`; destroyed with `DeleteDC` |
| `+0x10` | HBITMAP | Created with `CreateDIBSection`; destroyed with `DeleteObject` |
| `+0x18` | Loaded image width | Used in source row addressing and crop calculations |
| `+0x1C` | Loaded image height | Used in vertical crop calculations |

This also makes the earlier fallback condition precise: `cast/%02d.png` is attempted only when the ink resource did not produce an HDC.

### Intermediate source repack

After selecting the ordinal's base crop, the code calls `GdiFlush` at VA `0x14278F897`, calculates the cropped source pointer, then calls the wrapper at VA `0x142B46720`. That wrapper is a direct thunk to CRT `memmove` (IAT VA `0x1431AAEE0`).

The code moves four source rows at a time into four destination bands at offsets `0x000`, `0x600`, `0xC00`, and `0x1200`; after each four-row group, it advances the destination base by `0x1800`. Each copied row is `4 * floor(image_width/10)` bytes. These are intermediate scratch-buffer bands, not four PNG layers.

### Per-pixel spatial mapping

The code at VAs `0x14278FAEA`–`0x14279166B` then evaluates floating-point coordinate functions for each destination pixel. It consumes all five leading floats from the 28-byte record (`+0x00..+0x10`), its mode DWORD at `+0x14`, and the final float at `+0x18`. The resulting coordinates select neighboring source 32-bit pixels; the routine interpolates their RGB channel values and writes a new 32-bit pixel. The write path ORs `0xFF000000` into every output word, forcing alpha opaque. The internal destination row pointer advances by `0x600` bytes (384 32-bit pixels) per row; this is a work-surface pitch, not a confirmed final screen size.

### Confirmed branches for the +0x14 mode

The integer mode controls actual resampling branches:

- Modes `1` and `5` both satisfy `mode | 4 == 5` and enter the dedicated branch at VA `0x142790034`.
- Mode `2` takes a separate setup branch at VA `0x14278FFA0` and loads coefficient `0.26` from VA `0x142F529E8`.
- Mode `4` selects coefficient `0.43` from the two-entry table near VA `0x142F529D8`.
- Modes `0`, `1`, `3` and `5` start with coefficient `0.36`; modes `1` and `5` then take their additional dedicated branch, while modes `0` and `3` remain on the common path.
- All 33 mode-0 records have all six floating-point fields equal to zero.

Mode counts across the 232 records are `0:33, 1:63, 2:41, 3:79, 4:9, 5:7`. The record fields feed source bounds and per-pixel spatial mapping/interpolation as detailed below; their semantic names as facial features remain unknown.

**Confirmed:** bitmap object layout, fallback condition on HDC, four-band memmove repack, 384-pixel internal row pitch, opaque-alpha RGB interpolation, and the mode-dependent transform branches.

**Still open:** the semantic names of the source-space center/extent values, exact final display bounds, and the artistic/temporal meaning of each mode. Do not equate a mode number or transform value with a specific FaceNN slot, blink phase or dialogue expression until those mappings are separately proven.

## 2026-12-29 correction — source-region row uses a 20-ordinal cycle

A final instruction-level check at VA `0x14278F7FD`–`0x14278F872` confirms that the reciprocal multiply `0xCCCCCCCD` followed by a 36-bit shift computes `q20 = floor(ordinal/20)`, not `floor(ordinal/10)`. The code then forms `rem20 = ordinal - 20*q20 = ordinal % 20` and calculates `row = floor(rem20/5)` via `rem20*0x34 >> 8`. The column is calculated separately as `ordinal % 5`. Therefore the source-coordinate system is five columns by four row bands over each 20-ordinal cycle.

The shared resource group remains `floor(ordinal/10)`, so each numbered 10-key image group occupies two rows of that four-row cycle: even groups use rows 0–1, odd groups use rows 2–3. For the 1920×1844 ink canvas, the four possible Y positions are 0, 461, 922, and 1383. The earlier `%10` row expression and “5×2 per ten-key group” wording were incorrect. Bastion ordinals 0–6 remain unchanged (rows 0 and 1).

## Scope

This record captures a static binary/resource survey relevant to the port's portrait and character-face presentation requirements. It intentionally records only technical identifiers and observed bytes; it does not identify the provenance of the comparison executable or name the external product/build from which the observations were taken.

The executable itself and the large source archive are not stored in Git. Findings below come from a locally generated PE triage report and the separately available small resource file. Offsets printed by the triage report are **file offsets**; they have not yet been converted to PE RVAs or virtual addresses.

## Confirmed — executable string evidence

The local executable contains the following game-specific strings at the file offsets reported by the triage script:

| File offset | Exact string | What the string establishes |
|---:|---|---|
| `0x2EA6571` | `VB_PORTRAITS` | A portrait-specific identifier is present. |
| `0x2F4D008` | `VB_PORTRAITS` | Second occurrence of the identifier. |
| `0x30EFB3C` | `VB_PORTRAITS` | Third occurrence of the identifier. |
| `0x2F4D0AA` | `VB_ANIME_FACES` | An identifier explicitly naming animated faces is present. |
| `0x30EFA54` | `VB_ANIME_FACES` | Second occurrence of the identifier. |
| `0x2F4D0FD` | `VB_FACE28_LOG` | A face-related diagnostic label is present. |
| `0x2F5340F` | `VB_FACE_LOG` | A face-related diagnostic label is present. |
| `0x2F57186` | `VB_BASTION_FACE` (UTF-16LE) | A character-specific face identifier is present. |
| `0x2F4D10B` | `Dialogue` | A dialogue-related label is present in the same string cluster. |

Additional diagnostic format strings:

**`[Cast27]` at `0x2F53AAE`**
```text
[Cast27] f=%u slot=%d id=%08x cel=%08x view=%d action=%d phase=%d mirror=%d talk=%d walk=%d seq=%d ticksLeft=%d slotPhase=%d x=%d y=%d
```

The format exposes logged fields named `cel`, `action`, `phase`, `mirror`, `talk`, `walk`, `seq`, `ticksLeft`, and `slotPhase`. Their exact runtime semantics and ownership are not established by the string alone.

**`[Act28]` at `0x2F5726C`**
```text
[Act28] f=%u lane=%d key=%08x n=%d glyph=%d new=%d choice=%d blink=%u lip=%u
```

The format explicitly logs fields named `blink` and `lip`. This is strong evidence that the associated diagnostic path tracks blink- and lip-named values, but does not yet prove how those values drive visible animation.

Other relevant strings:

- `[Workshop] Bastion expression %u` at `0x2F57163`.
- `[Faces43] %d original portraits from the disc, %d different` at `0x2F876E4`.
- `[Box43] picture letters %d faces %d asks` at `0x2F57925`.

These establish that the executable has distinct portrait/face identifiers, expression-related diagnostics, counters referring to original portraits, and dialogue-adjacent face diagnostics. They do not independently establish the full settings/UI flow or the exact mapping between portrait records and dialogue commands.

## 2026-12-28 — expanded string-cluster context

The user supplied the surrounding output from a Select-String scan with 12 lines of context on each side. The windows overlap, so repeated printed excerpts are not additional occurrences. The notes below deduplicate the visible strings and preserve the report's file offsets.

### Cluster A — portrait/render packet and preview labels

- 0x2EA6571: VB_PORTRAITS.
- Nearby labels in the same reported string region: 0x2EA6915 VB43_PACKETS_ALL, 0x2EA6962 VB43_PACKETS, and 0x2EA6A39 [Preview43] mark %d not found: frame %u ... tone %u.
- 0x2EA6D14: vb-unit: no atlas.

This gives a concrete lead between portrait-related naming and a packet/preview/atlas vocabulary. Proximity in a strings report is not a code cross-reference; it does not yet prove that these labels are consumed by the same function or that the packet records contain portraits.

### Cluster B — dialogue, face identifiers, and scene assets

- 0x2F4D008 VB_PORTRAITS, 0x2F4D0AA VB_ANIME_FACES, and 0x2F4D0FD VB_FACE28_LOG occur in one reported neighborhood.
- 0x2F4D10B is the literal Dialogue.
- Nearby asset names include tactical_walk.png, tactical.png, empty-speech, and several assets/story26-*.png / assets/next43art/*.jpg paths.

This is evidence that the string region contains both face-related identifiers and dialogue/scene asset names. It does not by itself establish which assets are portraits, which are backdrops, or how the dialogue renderer selects them.

### Cluster C — face logging and cast-state telemetry

- 0x2F5340F: VB_FACE_LOG.
- The same reported neighborhood contains several assets/next43art/* paths and 0x2F53AAE [Cast27].

The complete [Cast27] format is:

    [Cast27] f=%u slot=%d id=%08x cel=%08x view=%d action=%d phase=%d mirror=%d talk=%d walk=%d seq=%d ticksLeft=%d slotPhase=%d x=%d y=%d

The field names make this a strong candidate for per-frame/per-slot cast presentation telemetry: it exposes an identity, cel/view, action/phase, mirror, talk/walk, sequence/tick state, and coordinates. Exact field meanings, update cadence, and whether this state drives a portrait, a map/battle actor, or both remain open.

### Cluster D — expression/face-state telemetry and cast image path

- 0x2F57163: [Workshop] Bastion expression %u.
- 0x2F57186: UTF-16LE VB_BASTION_FACE.
- 0x2F5726C: [Act28] f=%u lane=%d key=%08x n=%d glyph=%d new=%d choice=%d blink=%u lip=%u.
- Nearby strings: 0x2F5757A Eink/%02d.png and 0x2F57925 [Box43] picture letters %d faces %d asks.
- Later, 0x2F876E4 [Faces43] %d original portraits from the disc, %d different is followed nearby by 0x2F87722 cast/%02d.png.

The [Act28] fields explicitly include blink and lip, alongside lane/key/glyph/choice fields. The adjacent Bastion expression label makes an expression-related path a plausible interpretation, but only xrefs and runtime observations can establish ownership. The literal cast/%02d.png is a useful candidate path for cast imagery; its exact relation to the [Faces43] counter and the FaceXX.pack records is not yet proven. [Box43] is only a counter format at this stage; do not assume it is a portrait-selection UI.

### Cluster E — image-decoder boundary

- 0x30EFA54 VB_ANIME_FACES and 0x30EFB3C VB_PORTRAITS are followed by generic texture-image validation messages.
- One nearby decoder diagnostic is 0x30F01A4 animated WebP texture images are unsupported.

This confirms a generic image-decoding path rejects animated WebP. It does not yet prove that the portrait/face loader uses that decoder. Do not select animated WebP as the external portrait animation format until the actual loader and its accepted formats have been traced.

### Updated working model — still provisional

The contextual scan now suggests at least two observable state/reporting areas worth tracing separately:

1. Cast/cel presentation state: [Cast27], with slot/identity/cel/action/phase/talk/walk/sequence/tick/position fields, in the same string neighborhood as VB_FACE_LOG and scene-asset paths.
2. Expression/face activity: [Act28], with lane/key/glyph/choice plus blink and lip, near the Bastion expression/face labels.

Portrait/resource presentation has a further lead in VB_PORTRAITS, VB_ANIME_FACES, VB43_PACKETS, preview/atlas labels, [Faces43], and the cast/%02d.png path. These areas may be connected, but the strings alone do not prove a single shared animation system, a shared record format, or a direct FaceXX.pack mapping.

A nearby string %u model %d faces %u triangles %u at 0x2F4CF66 is explicitly model/triangle-oriented context; its word faces must not be conflated with character portraits without further evidence.

## Next analysis update

1. Read the PE section table from the local triage summary.json and convert each relevant file offset to its containing section and RVA. Keep file offsets, RVAs, and VAs distinct.
2. Recover xrefs to VB_PORTRAITS, VB_ANIME_FACES, VB_FACE_LOG, VB_FACE28_LOG, [Cast27], [Act28], [Faces43], and the cast/%02d.png path. Group xrefs by containing function rather than by string proximity.
3. Trace the value producers for Cast27's cel/action/phase/seq/ticksLeft and Act28's blink/lip; determine whether the update clocks and identity keys converge.
4. Trace the file-open/resource-lookup path for cast/%02d.png and FaceXX.pack; establish whether these are independent assets or alternate stages of one lookup.
5. Keep the current binary-format boundary: no claim that the six large Face00.pack intervals are frames, expressions, or tracks until their schema is decoded.
## Confirmed — small resource container

The available `Face00.pack` has:

- Size: **6,092 bytes**.
- SHA-256: `9f92c7e6bf4fe4165c124240911918eb0368bf613fe345b1adfe16616d97aae3`.
- Its first 16 bytes decode as eight little-endian 16-bit offsets:

```text
0x0010, 0x0050, 0x0424, 0x0834,
0x0BEC, 0x1020, 0x13EC, 0x17CC
```

The offsets are monotonic, in range, and the final value equals the file length. They delimit seven data intervals:

| Interval | Size | Observed bytes / notes |
|---|---:|---|
| `0x0010–0x0050` | 64 | 32 little-endian 16-bit values. Their meaning is unknown; do not label them a palette without further proof. |
| `0x0050–0x0424` | 980 | Begins `05 80 07 00`. |
| `0x0424–0x0834` | 1,040 | Begins `05 80 07 00`. |
| `0x0834–0x0BEC` | 952 | Begins `05 80 07 00`. |
| `0x0BEC–0x1020` | 1,076 | Begins `05 80 07 00`. |
| `0x1020–0x13EC` | 972 | Begins `05 80 07 00`. |
| `0x13EC–0x17CC` | 992 | Begins `05 80 07 00`. |

The six larger intervals therefore share a four-byte prefix but have different lengths and high measured byte entropy (approximately 7.55–7.65 bits/byte). This is consistent with structured or encoded payloads, but does not identify a codec or semantic record type.

The inventory file `made.json` lists paths `Portraits/Face00.pack` through `Portraits/Face49.pack`. That inventory is a path list only; it does not describe the internal records or prove that all 50 payloads have identical layout.

## 2026-12-28 — direct inspection of Face00.pack block 0

Re-read the available 6,092-byte resource directly and rechecked its SHA-256: `9f92c7e6bf4fe4165c124240911918eb0368bf613fe345b1adfe16616d97aae3`.

### Confirmed byte layout

- The eight little-endian 16-bit offsets are `0x0010, 0x0050, 0x0424, 0x0834, 0x0BEC, 0x1020, 0x13EC, 0x17CC`.
- All eight offsets are 4-byte aligned. The first interval is exactly 64 bytes and consists of 32 little-endian 16-bit words.
- Those 32 words contain 28 distinct values; the repeated values are `0x0460` (twice), `0x3400` (twice), and `0x0400` (three times).
- Interpreted as 15-bit PS1-style RGB555 (`R` in bits 0–4, `G` in bits 5–9, `B` in bits 10–14), the values form a visually coherent colour ramp/table: light neutral and warm skin-like tones, darker red/brown and green tones, and a few very dark blue/near-black values. No word has bit 15 set.
- This materially strengthens the hypothesis that the 64-byte interval is a colour lookup table/CLUT-like structure. It is still **not confirmed**: no loader xref, rendering use, or independent second resource has yet established that interpretation. Do not yet label it a proven palette in format documentation.

### Confirmed payload observations

- The six following intervals have sizes `980, 1040, 952, 1076, 972, 992` bytes; all sizes are multiples of four.
- Each begins with the identical four bytes `05 80 07 00`.
- Direct trials of zlib, gzip, bzip2, xz/lzma and raw DEFLATE at candidate starts within the first 16 bytes produced no successful decode. This only rules out those tested wrappers/streams at those offsets; it does not rule out LZ4, Zstandard, a custom codec, encryption, or an untested framing scheme.
- The common prefix and high entropy remain unexplained. Do not infer frame count, image dimensions, expression count, or codec from these observations.

### Evidence status

- **Confirmed:** a 32-word/64-byte table-like interval; 28 distinct 16-bit values; RGB555 interpretation produces plausible coherent colours; six aligned payload intervals with a shared four-byte prefix.
- **Inferred:** the first interval is likely a palette/CLUT or colour table.
- **Open:** exact colour packing/orientation and alpha semantics; who consumes the table; meaning of `05 80 07 00`; payload codec and record type; whether the six payloads represent frames, parts, expressions, or something else.

### Next

1. Continue with the PE section table and code cross-references; the actual `summary.json` output is not currently present in the accessible Library.
2. Get the local `summary.json` section rows (or the executable itself) so the relevant report offsets can be mapped to section/RVA/VA.
3. Obtain at least one more individual Face package before treating the Face00 layout as a family-wide invariant.

## Evidence boundaries

### Confirmed

- The executable contains identifiers for portraits, animated faces, face diagnostics, expressions, and dialogue-adjacent face reporting.
- The `[Act28]` diagnostic format logs `blink` and `lip` fields.
- The `[Cast27]` diagnostic format logs cel/action/phase/talk/walk/sequence/tick-related fields.
- `Face00.pack` has an eight-entry little-endian offset table delimiting seven intervals, one 64-byte interval followed by six larger intervals with the same four-byte prefix.

### Inferred — not yet accepted as format facts

- The identifiers suggest separate but related portrait and animated-face code paths.
- The `blink` and `lip` fields suggest face animation state is represented in a diagnostic data path.
- The six larger intervals may be records belonging to one portrait/face resource. They must **not** yet be called six frames, six expressions, or six animation tracks.

### Open

- Which functions reference the strings and which code paths emit the diagnostic records.
- Conversion of report file offsets to PE RVA/VA using the section table.
- Whether `VB_PORTRAITS` and `VB_ANIME_FACES` are feature names, package names, log categories, or a mixture.
- The exact binary schema of the seven `Face00.pack` intervals.
- Whether the first 64-byte interval is a palette, index table, descriptor table, or another structure.
- The role of the common `05 80 07 00` prefix.
- The relationship between face records, speaker/dialogue identifiers, expression selection, blink/lip updates, and timing.
- The mapping from the 50 inventory paths to character IDs and original source portrait/dialogue mapping.

## Next analysis steps

1. Read the PE section table from the local triage `summary.json` and map each listed file offset to its containing section and RVA. Do not treat raw file offsets as runtime addresses.
2. Locate code/data cross-references to `VB_PORTRAITS`, `VB_ANIME_FACES`, `VB_FACE_LOG`, `VB_FACE28_LOG`, and the `[Act28]` / `[Cast27]` format strings. Recover the containing functions and call sites before assigning semantics.
3. Inspect the local code around the `[Act28]` and `[Cast27]` emitters; trace producers of the logged `blink`, `lip`, `cel`, `action`, `phase`, and `seq` values.
4. Parse the seven `Face00.pack` intervals independently. Compare another individual Face package only if it is already present locally; no full archive upload is required.
5. Connect the executable's resource lookup and dialogue dispatch to the resource record schema. Only then choose an implementation representation (frame sequence, layered parts, skeletal animation, or other).
6. Keep the port requirement explicit: HD character portraits must retain animation and expression changes; a static one-image-per-character replacement is not sufficient. Preserve an original/HD category switch and the established character/dialogue mapping.

## Implementation constraint

Do not choose a portrait animation technology from the current evidence. First establish record boundaries, function references, runtime update cadence, and dialogue/character mapping. Treat the current findings as a reverse-engineering checkpoint, not an implemented feature.

## 2026-12-28 — PE file-offset to RVA/VA mapping

The user ran the report-derived section mapping against the same executable and supplied the complete section table. The relevant strings all fall inside `.rdata`; none of the listed offsets is in the overlay.

PE image base: `0x140000000`.

| File offset | Section | RVA | VA |
|---:|---|---:|---:|
| `0x2EA6571` | `.rdata` | `0x02EA7771` | `0x142EA7771` |
| `0x2EA6915` | `.rdata` | `0x02EA7B15` | `0x142EA7B15` |
| `0x2EA6962` | `.rdata` | `0x02EA7B62` | `0x142EA7B62` |
| `0x2EA6A39` | `.rdata` | `0x02EA7C39` | `0x142EA7C39` |
| `0x2EA6D14` | `.rdata` | `0x02EA7F14` | `0x142EA7F14` |
| `0x2F4D008` | `.rdata` | `0x02F4E208` | `0x142F4E208` |
| `0x2F4D0AA` | `.rdata` | `0x02F4E2AA` | `0x142F4E2AA` |
| `0x2F4D0FD` | `.rdata` | `0x02F4E2FD` | `0x142F4E2FD` |
| `0x2F4D10B` | `.rdata` | `0x02F4E30B` | `0x142F4E30B` |
| `0x2F5340F` | `.rdata` | `0x02F5460F` | `0x142F5460F` |
| `0x2F53AAE` | `.rdata` | `0x02F54CAE` | `0x142F54CAE` |
| `0x2F57163` | `.rdata` | `0x02F58363` | `0x142F58363` |
| `0x2F57186` | `.rdata` | `0x02F58386` | `0x142F58386` |
| `0x2F5726C` | `.rdata` | `0x02F5846C` | `0x142F5846C` |
| `0x2F5757A` | `.rdata` | `0x02F5877A` | `0x142F5877A` |
| `0x2F57925` | `.rdata` | `0x02F58B25` | `0x142F58B25` |
| `0x2F876E4` | `.rdata` | `0x02F888E4` | `0x142F888E4` |
| `0x2F87722` | `.rdata` | `0x02F88922` | `0x142F88922` |
| `0x30EFA54` | `.rdata` | `0x030F0C54` | `0x1430F0C54` |
| `0x30EFB3C` | `.rdata` | `0x030F0D3C` | `0x1430F0D3C` |
| `0x30F01A4` | `.rdata` | `0x030F13A4` | `0x1430F13A4` |

### Section layout relevant to the mapping

- `.text`: RVA `0x1000`, raw offset `0x400`, raw size `0x2B3EA00`, virtual size `0x2B3E966`.
- `.rdata`: RVA `0x02B40000`, raw offset `0x02B3EE00`, raw size `0x71C800`, virtual size `0x71C704`.
- ImageBase `0x140000000`; the displayed VA values are `ImageBase + RVA`.
- The target strings are therefore all mapped image data in `.rdata`, making RIP-relative code references and possible pointer-table indirections the next useful search targets.

### Evidence boundary

The mapping establishes the address translation and section membership only. It does **not** identify any referencing instruction, containing function, code path, or caller. Those require disassembly/xref evidence from the executable bytes.

### Next action

Run a read-only AMD64 string-xref scan over `.text` for the mapped `.rdata` addresses and check pointer-sized references in mapped data sections. Validate candidate instruction references with an x86-64 decoder before treating them as code xrefs. Keep the executable itself and raw report outside Git.

## 2026-12-29 — complete 50-pack survey and cross-resource identity

A complete binary survey was made of `Face00.pack` through `Face49.pack` from the connected private input corpus. All 50 files were read as actual binary blobs, not Git LFS pointer stubs. The detailed per-file inventory and Git blob IDs are recorded in `VBRBC/inputs/reports/face_pack_survey_2026-12-29.json`.

### Common container structure — confirmed in all 50 files

- File sizes range from 2,592 to 6,516 bytes.
- Bytes `0x00–0x0F` are eight little-endian 16-bit offsets.
- The first two offsets are always `0x10` and `0x50`.
- The interval `[0x10, 0x50)` is 64 bytes / 32 little-endian 16-bit values. This remains a palette/CLUT candidate; the pixel/index interpretation has not yet been decoded.
- The remaining table entries delimit exactly six payload blocks per file.
- All offset tables are monotonic, remain within the file, and end exactly at EOF.
- All 300 payload blocks begin with `05 80 07 00`.
- Payload lengths range from 404 to **1,132** bytes. (The earlier preliminary maximum of 1,116 bytes was incorrect; `Face09` contains a 1,132-byte block.)

### Six-block identity patterns

The pattern digits below label byte-identical payload groups in slot order 0–5. For example, `010001` means A,B,A,A,A,B. These are exact byte comparisons, not visual similarity estimates.

| Pattern | Unique payloads | Packs | Count |
|---|---:|---|---:|
| `012345` | 6 | All packs except those listed below | 35 |
| `012002` | 3 | `Face15`, `Face35` | 2 |
| `012304` | 5 | `Face27` | 1 |
| `010002` | 3 | `Face36` | 1 |
| `010001` | 2 | `Face37`, `Face39`, `Face41`, `Face47`, `Face48`, `Face49` | 6 |
| `000000` | 1 | `Face38`, `Face40` | 2 |
| `012001` | 3 | `Face43` | 1 |
| `012221` | 3 | `Face44` | 1 |
| `012341` | 5 | `Face46` | 1 |

Overall unique-payload distribution: 35 packs have six unique blocks; 2 have five; 5 have three; 6 have two; and 2 have one.

### Palette-candidate observations

- 46 packs contain 32 unique 16-bit words in the 64-byte candidate region.
- `Face00` contains 28 unique words.
- `Face23`, `Face25`, and `Face32` contain 17 unique words.
- The 32-word region is consistent with a small colour/index table, and the earlier RGB555 interpretation of `Face00` looks plausible, but it is not yet a decoded/confirmed CLUT. Keep that distinction in code and documentation.

### Exact duplicates and cross-directory identity

- `Face23.pack`, `Face25.pack`, and `Face32.pack` are byte-identical. Their Git blob SHA is `6b0b137bb34025546073e46ff63c9901c028268e`.
- `Face29.pack` is byte-identical to `Game/Content/Effects/Pack410.lz` (both 5,696 bytes; Git blob SHA `d6cdd5334259c6d5f29198d90a8f0026d1b8cee5`). This is an exact cross-directory resource identity, not merely a matching header or size.
- Comparing the 50 face-pack blob IDs against all 537 `.lz` files found exactly one cross-directory match: `Face29.pack` / `Effects/Pack410.lz`.

The `Pack410.lz` identity is a significant new lead: the six-slot container bytes are not exclusive to files named as portraits. It may be a generic six-payload visual-resource format reused by another content category. The path name alone does not establish semantic ownership.

### Codec status and evidence boundary

- The four-byte block prefix `05 80 07 00` is common to all 300 blocks, but its meaning is unknown: record magic, codec header, dimensions/format marker, or part of the compressed stream are all still possible.
- Common zlib/gzip/bzip2/xz/raw-DEFLATE attempts did not decode the inspected `Face00` block. No accepted pixel stream or image has yet been produced.
- Six payload slots and exact reuse patterns are confirmed. They are **not yet proven to be six animation frames**, named expressions, or blink/lip states.
- The cross-directory duplicate establishes byte identity and shared structure, not the role of `Pack410.lz`.

### Next actions

1. Decode one payload block from a six-unique pack and one from a fully repeated pack (`Face38` or `Face40`); try to identify the codec and output dimensions.
2. Test the 32-word region as RGB555/RGB5551 or another palette format only after obtaining an index/pixel plane.
3. Examine `Effects/Pack410.lz` in its surrounding effect-resource context; check whether its runtime path shares the same loader as the face-pack path.
4. Once a visual decode exists, correlate the six slots against `[Act28]` `blink`/`lip` telemetry. Do not assign semantics before that.
5. Continue to treat `[Cast27]` actor/cel state as a separate path until PE XREFs prove a relationship.

### Candidate relationship to the `[Faces43]` counter

The directory contains 50 numbered pack files but only 48 distinct complete-file byte sequences: `Face23`, `Face25`, and `Face32` are one exact duplicate group. This raises a testable hypothesis that the diagnostic `[Faces43] %d original portraits from the disc, %d different` may distinguish the number of original portrait IDs from the number of distinct underlying portrait records.

Do **not** record the expected counter values as confirmed. The second count may be based on decoded image identity or a different runtime key, and the face-pack byte identity has not yet been visually correlated with the counter implementation. Confirm through the `[Faces43]` function or a runtime log capture.

### 2026-12-29 — codec probes for the common block prefix

The leading bytes `05 80 07 00` invite one possible interpretation: a type/version byte `05` followed by a little-endian 24-bit target size `0x0780` (1,920 bytes). This is only a hypothesis. A trial against the six `Face00` blocks tested a common PSX LZS variant with a 4-KiB ring, initial fill `0x20`, write index `0xFEE`, LSB-first control bits, and the usual 12-bit reference-position / 4-bit length token.

With an artificial output stop at 1,920 bytes, the trial produced the following source consumption:

| Face00 slot | Bytes after prefix | Source consumed at 1,920 output | Bytes left |
|---:|---:|---:|---:|
| 0 | 976 | 551 | 425 |
| 1 | 1,036 | 569 | 467 |
| 2 | 948 | 558 | 390 |
| 3 | 1,072 | 557 | 515 |
| 4 | 968 | 551 | 417 |
| 5 | 988 | 554 | 434 |

The output under this variant is dominated by the ring's initial `0x20` fill (about 90.7–91.7% of the first 1,920 output bytes). Continuing through the whole source yields inconsistent output lengths (3,218–3,834 bytes) and each block ends with an incomplete instruction. A provisional 4bpp 64×60 rendering of slot 0 was incoherent stripe/noise, not a recognisable face image.

**Conclusion:** the standard LZS variant is not a valid complete decoder for this block format. Stopping at 1,920 bytes because `0x0780` suggests that size is circular reasoning, not proof. Do not mark the codec, dimensions, or palette as confirmed.

A second, deliberately provisional attempt used the mixed RLE/LZS control ranges discussed for Front Mission 2 portraits. It also failed to parse a complete block consistently. That other format is only a comparison lead, not evidence that these packs use the same codec.

Useful generic background references (not a format identification):

- PSX compression-format survey: https://psx-spx.consoledev.net/dev/ps1/cdr/cdromfileformats/compression/
- Front Mission 2 mixed RLE/LZS portrait-compression discussion: https://forums.qhimm.com/index.php?topic=7365.0

Full numeric trial results are in `VBRBC/inputs/reports/face_pack_survey_2026-12-29.json`, under `compression_trials`.

### 2026-12-29 — scope of the `Pack410.lz` cross-directory match

The surrounding Effects resources were inspected at the top level: `Game/Content/Effects/Pack357.lz` through `Pack420.lz` (64 files). Only `Pack410.lz` has the same eight-offset outer table and it is byte-identical to `Face29.pack` (5,696 bytes; identical Git blob SHA). The other 63 files have different leading structures (examples include `Pack358` `00 88 ...`, `Pack408` `00 A6 ...`, `Pack411` `00 58 ...`, and `Pack412` `4A 10 BB C0`).

This narrows the interpretation: there is one confirmed cross-directory duplicate, but the inspected Effects range does **not** show a broad family of the Face six-slot container. `Pack410.lz` may be a resource copied/reused in a second category; this one instance does not establish a generic Effects loader or common format usage across that directory.


### 2026-12-29 — global payload-block comparison across all 50 packs

A second pass indexed every one of the 300 payload blocks across the full `Face00`–`Face49` corpus. Each candidate fingerprint combines block length and 64-bit FNV-1a. The per-pack identity groups were already established by byte-for-byte comparison; the only cross-file fingerprint groups are accounted for by the known exact duplicate full-pack group.

- 50 packs / 300 payload blocks.
- 237 distinct block fingerprints.
- 31 repeated fingerprint groups total: 25 occur only within a single pack; the remaining 6 occur across three filenames.
- All six cross-file groups are the same slot numbers in `Face23.pack`, `Face25.pack`, and `Face32.pack`. Those three entire files are byte-identical (same Git blob SHA `6b0b137bb34025546073e46ff63c9901c028268e`).
- After collapsing that duplicate-file group, no exact payload block is shared between two different unique Face pack files.

This weighs against a design where common identical eye/mouth/face-part blocks are reused across many different character packs. It is consistent with the six payloads being character-specific states/frames or components, but does not tell us which. Do not assign semantics to slot 0–5 yet.

Full index: `VBRBC/inputs/reports/face_block_cross_index_2026-12-29.json`. Per-pack block fingerprints: `VBRBC/inputs/reports/face_block_hashes_00-09.json` through `face_block_hashes_40-49.json`.

### 2026-12-29 — entropy and direct FM2 codec rejection

A 980-byte raw sample extracted as `Face00.pack` slot 0 was supplied for byte-level inspection. Its SHA-256 is `86db8fb4a3feeda631b5b5f1f53d259ee8fc220bf039723e6b282946dd1a12de`; its 64-bit FNV-1a variant matches the Face00 slot-0 fingerprint `1fdaad74b426b417` in the global block index.

- Shannon byte entropy: 7.624223 bits/byte over the 980-byte block; 7.62791 bits/byte after excluding the four-byte prefix.
- 242 distinct byte values; one-bit fraction 0.43686. Lagged byte correlations for lags 1/2/4/8/16 were approximately −0.0176 / 0.0191 / −0.0201 / −0.0043 / −0.0316.
- Generic decompression probes rejected zlib, raw DEFLATE, gzip, bzip2, xz/LZMA auto, Brotli, LZ4 frame, and LZ4 block.
- Recompressing the sample did not reduce it: zlib level 9 produced 991 bytes, bzip2 1,233 bytes, and LZMA preset 6 produced 1,040 bytes.
- A separate entropy pass across all 300 payload blocks put the range at 7.35974–7.69756 bits/byte (`Face23` slot 2 minimum; `Face31` slot 2 maximum).

These figures support treating the stored blocks as already transformed/high-entropy data, but do not distinguish custom entropy coding from encryption or another packed representation.

#### Direct test of the published Front Mission 2 mixed RLE/LZS control rules

The published FM2 portrait-compression analysis describes a `PB 00 00` file marker and token ranges for literal, RLE, one-byte back-reference, and two-byte back-reference records. Applying those token rules after the Face block's 4-byte prefix gives:

1. First token `5D 97 24`: interpreted as an RLE run of 32 bytes of value `0x97`, followed by 36 literal bytes.
2. Next token begins at compressed offset `0x27`: control `C4`, following bytes `9F 29` → little-endian distance `0x299F` (10,655), while only 68 output bytes have been produced.
3. The back-reference is invalid and the stream cannot be decoded under that published scheme.

The sample prefix is `05 80 07 00`, not `50 42 00 00` (`PB` plus two zero bytes). This is an additional mismatch, not proof that no related derivative exists. Result: **direct FM2 codec reuse is rejected**; a modified derivative remains open only if later code evidence supports it.

Reference: https://forums.qhimm.com/index.php?topic=7365.0 (original control-range discussion and worked references).

Full numeric evidence: `VBRBC/inputs/reports/face_pack_survey_2026-12-29.json`, field `entropy_and_format_tests`.


## 2026-12-29 — original EXE XREF, Face codec recovered, all 300 blocks decoded

The user supplied `VanguardGame.exe.zip`; the ZIP was extracted with Python's standard-library `zipfile` module. The analyzed EXE is PE32+ AMD64, 54,985,728 bytes, SHA-256:

`b00c052b5a68b5aae679e635230d7884d3ce7a947afdb32c2ecd0e3331b8e469`

**Provenance:** this uploaded ZIP is not byte-identical to the ZIP currently stored in the connected VBRBC `main` branch. Findings below apply to the uploaded EXE hash above. The original executable and extracted binary remain outside Git.

### Confirmed Face loader and block format

Static disassembly of VA `0x14278DD70` (RVA `0x0278DD70`) located the Face pack reader/decoder. It validates the six-slot offset table and the common block marker `05 80 07 00`, then expands each payload to `0x780` (1,920) palette indices.

The token grammar recovered directly from the bit-extraction and back-reference branches is:

- **Literal:** `0` control bit followed by a 5-bit palette index (6 bits total).
- **Back-reference:** `1` control bit, 8-bit source position, then a 4-bit length code (13 bits total); decoded copy length is `length_code + 3`.
- Bits are read MSB-first from little-endian 32-bit words. The reader's upper bound is `(block_length & ~3) * 8 - 32`.
- The zero-initialized history is a 256-byte circular buffer. A decoded byte at output position `p` is written to `(p + 0xEE) & 0xFF`; a copy reads forward from `(source + i) & 0xFF`, including overlapping copies.

This is the game's own compact palette-index LZ-style stream. The earlier entropy, generic-compression, and direct FM2 codec probes were useful exclusions, but they are superseded as the primary format investigation: the real decoder is now identified. The FM2 format is not used as the decoder.

### Confirmed palette and image geometry

- `[0x10,0x50)` is a table of 32 little-endian RGB555 words, not merely a palette candidate.
- The decoder creates a 40×48 index canvas (`0x780` bytes).
- The renderer removes a 2-pixel border on each side, leaving 36×44 visible pixels.
- Each RGB555 component is expanded from 5 to 8 bits by `(v << 3) | (v >> 2)`; alpha is set to `0xFF`.
- The visible RGBA buffer is `0x18C0` bytes.
- The six Face00 slots were decoded and visually inspected. They are recognizable, distinct facial images.

The six slots are therefore six full portrait variants. Their exact semantics remain **open**: the static decode alone does not prove that they are six chronological animation frames rather than expression/action alternatives.

### Confirmed in-engine image cache

After creating the visible image, the EXE computes a 32-bit FNV-1a key with initial value `0x811C9DC5` and multiplier `0x01000193`, hashing the 15-bit palette word for each visible pixel (the high bit of the palette's second byte is masked with `0x7F`). Cache entries allocate `0x18E0` bytes, store the key at `+0x1C`, and place the `0x18C0` RGBA buffer at `+0x20`. Matching keys reuse an existing image. The loader's diagnostic format is:

`[Faces43] %d original portraits from the disc, %d different\n`

The code iterates 50 pack records and six payload slots per record. The diagnostic's second runtime value is produced by the image cache; do not infer its number from the 300 payload count.

### Optional numbered PNG override is called from the Face loader

- `cast/%02d.png` is loaded by a helper at RVA `0x0278F210`–`0x027956D1`. It is a separate PNG decoder/override routine, but the Face-pack loader calls it directly at VA `0x14278E989` after creating the decoded-frame DIB. The Face loader passes dimensions plus a metadata/key value carried in its sixth argument; the helper returns a status that controls whether the optional override branch is used.
- `VB_PORTRAITS`, `VB_ANIME_FACES`, and `VB_FACE28_LOG` are read in a configuration function at RVA `0x027D0120`–`0x027D0D02`; these are flags/configuration, not codec tokens.
- `VB43_INK` and `ink/%02d.png` are constructed by a helper at VA `0x14273FDC0` that is called from the same numbered cast-image helper. Both `ink/%02d.png` and `cast/%02d.png` use the same computed 00–23 asset number; their relationship to Face slots 0–5 is still not established.
- The Face loader → numbered cast-PNG override call is confirmed, and both Act28 and that helper are gated by the same `VB_ANIME_FACES` global. A direct call from the Act28 handler into either loader, or a mapping from its blink/lip values to Face slots 0–5, remains unproven. Do not assign blink, lip, or expression labels to slots 0–5 yet.

### Corpus validation

The recovered decoder was checked against the repository's full `Face00.pack`–`Face49.pack` set:

- 50 six-slot packs and 300 payload blocks inspected.
- All 50 outer offset tables passed validation.
- All 300 blocks passed the marker check and decoded without bitstream underflow.
- Every block emitted exactly 1,920 indices; every index was in `0..31`.
- For all blocks, consumed bits fit the executable's bound; the unused tail ranged from 0 to 31 bits.
- Face00's six visible outputs are recognizable portraits, confirming the index stream, palette expansion, and crop together.

A Python standard-library decoder was added at `VBRBC/inputs/tools/face_pack_decode.py`. Its built-in self-test covers literal tokens, overlapping back-references through the circular history, and PNG signature/dimensions; the equivalent synthetic token/PNG checks passed independently. The 300-block corpus check passed using the recovered decoder logic. The VBRBC report `inputs/reports/face_codec_and_exe_xref_2026-12-29.md` records the EXE identity, code addresses, format, cache, and remaining questions.

### Updated next actions

1. Recover the mapping from the 50 pack indices to original character/portrait IDs and dialogue speaker identifiers.
2. Trace the runtime state/command that selects each of the six slots; correlate it with `[Act28]` blink/lip telemetry before assigning semantics.
3. Establish whether `VB_ANIME_FACES`, `VB_FACE28_LOG`, and the numbered `cast/%02d.png` override path converge on the same display layer or remain separate features.
4. Capture the `[Faces43]` diagnostic at runtime and verify its two counts against the pack inventory and unique rendered-image cache.
5. Keep P2b as a research/implementation blocker until one real dialogue sequence is mapped end-to-end. The decoder alone is not an implemented HD animated-portrait replacement.


## 2026-12-29 follow-up — Act28 logger is gated by the same anime-face switch

A second XREF pass tied the diagnostic format and the feature flags to exact globals and code sites:

- `VB_PORTRAITS` is read at VA `0x1427D0268` and stored in global byte `0x1694A57AE`; the action/glyph processor and several related render paths check this global.
- `VB_ANIME_FACES` is read at VA `0x1427D045C` and stored in global byte `0x1694A57BB`. That same global gates branches in the Act28 processor at VAs `0x1426C83CC` and `0x1426C84B4`, and the numbered cast-PNG loader at VA `0x14278F2C4`.
- `VB_FACE28_LOG` is read at VA `0x1427D0B86` and stored in global byte `0x16952F6A4`; the Act28 handler tests that byte at VA `0x1426C8A39` immediately before emitting its diagnostic.

The diagnostic format is:

`[Act28] f=%u lane=%d key=%08x n=%d glyph=%d new=%d choice=%d blink=%u lip=%u\n`

It is emitted at VA `0x1426C8A82` inside the handler at VA `0x1426C43D0` (RVA `0x026C43D0`). One direct caller is at VA `0x1425A85A6`, in caller function RVA `0x025A78F0`–`0x025AC626`.

**Confirmed connection:** the same `VB_ANIME_FACES` feature flag controls an Act28 glyph/action-processing branch and the `cast/%02d.png` numbered image-loading path. The Act28 logger reports explicit `glyph`, `choice`, `blink`, and `lip` fields, so it is now the primary target for reconstructing state-to-image selection.

**Still open:** this shared feature gate does not prove a direct link between the Act28 values and slot 0–5 of the Face pack decoder. No definitive slot-to-state mapping or direct static call between the Face decoder and Act28 handler has been identified yet. Do not equate the six Face pack variants with blink/lip states until that mapping is traced.


## 2026-12-29 follow-up — Act28 blink/lip event packing

A deeper disassembly of the Act28 handler at RVA `0x026C43D0` identified an 11-entry DWORD lookup table in `.rdata` at VA `0x142F608B0`:

`[1, 4, 8, 10, 10, 9, 7, 5, 3, 2, 1]`

The handler calculates an index in the range 0–10 and loads the corresponding table value into `edi` at VAs `0x1426C89EB`–`0x1426C89F4`. That value is passed as the `blink` field of the `[Act28]` diagnostic at VA `0x1426C8A5E`.

A separate value is produced by converting a scaled double from `[r14+0x18]` and is retained in `r12d`; it is passed as the `lip` field at VA `0x1426C8A59`. Another independently calculated/interpolated value is shifted into bits 16–23. The handler builds an event dword in this layout:

- bits 0–7: the selected table value logged as `blink`;
- bits 8–15: the separately calculated value logged as `lip`;
- bits 16–23: another calculated/interpolated component;
- bit 24: set (`0x01000000`).

The dword is stored in the per-item event array at `[rsp + 4*r13 + 0x1B24]` (VA `0x1426C8A31`).

**Confirmed:** blink and lip are separate pieces of state in the Act28 handler's event record; the blink value is selected from an 11-entry lookup table, while lip is calculated separately.

**Still open:** the table's temporal units/phase meaning have not been verified at runtime, and its 11 values are not the six Face pack slots. No direct mapping from these event fields to Face slot 0–5 has yet been established. Do not equate the table or event fields with the Face pack slot index.


## 2026-12-29 follow-up — direct Face loader to cast-PNG call

The call at VA `0x14278E989` inside the Face-pack loader directly invokes the numbered PNG helper at VA `0x14278F210`. The call occurs after the base DIB has been created. The Face loader passes `esi` in `edx`, `r14d` in `r8d`, and `ebx` in `r9d`; `ebx` is the metadata/key value supplied in the Face loader's sixth stack argument. Its caller at VA `0x1427808D0` loads that value from `[rdi + 4*r12 + 0x6B0]`. It is distinct from the Face loader's own six-slot loop counter `r12d`.

The PNG helper takes the incoming key as `ebp`, checks `VB_ANIME_FACES` at VA `0x14278F2C4`, constructs `cast/%02d.png` using the lookup path, and returns a status consumed by the Face loader at VA `0x14278E99B`. The return selects between the override-image path and the fallback/cleanup path.

**Updated conclusion:** numbered cast PNG is an optional replacement/overlay hook integrated into the Face-pack loading route, not a fully independent portrait system. Its lookup key and numbered filename are computed by the helper; they are not established as the Face pack index or the six-slot number. The relation between the Act28 state record and that key is still open.


## 2026-12-29 follow-up — 232 metadata keys map to 24 paired cast/ink asset IDs

The numbered image helper's lookup now resolves as follows:

- A 232-entry DWORD key table is located at VA `0x142F5D040`; all 232 values are unique in the analyzed EXE.
- The helper scans four keys at a time and compares the incoming metadata value passed from the Face loader.
- On a match, it reconstructs the key's ordinal, `r10 = 0..231`.
- It computes `r11 = floor(r10 / 10)` with the reciprocal-multiply sequence (`0xCCCCCCCD`, shift `0x24`), yielding an asset ID `00..23`. Ten key ordinals map to each ID; the final bucket has two keys.
- If no key matches, the helper uses `r10 = 236`, which also resolves to asset ID `23`.
- The same `r11d` is used by both the `ink/%02d.png` path builder (VA `0x14273FDC0`) and the `cast/%02d.png` path formatter (format VA `0x142F90D92`). The ink path helper also receives the configuration lookup key `VB43_INK` (VA `0x142F60C06`).

**Confirmed:** Face metadata keys feed a shared 24-number namespace for the ink/cast PNG pair. This index is computed from a 232-entry lookup table and is distinct from both the FaceNN pack number and the Face loader's six-slot counter. The ten-key grouping does not, by itself, prove ten chronological animation frames.

The current VBRBC tree contains 12 tracked ink files, `Game/assets/ink/00.png`–`11.png`, and no tracked `cast/*.png` files. This is a useful corpus lead, but the exact runtime asset root and fallback behavior remain to be checked.


### Ink PNG sample metadata

The first tracked file `Game/assets/ink/00.png` is 1920×1844, 8-bit RGB (PNG color type 2), non-interlaced, with no alpha channel. This header check applies to `00.png` only; the other 11 tracked ink PNGs have not yet been individually inspected. No visual or compositing role is inferred from this metadata alone.


## 2026-12-29 follow-up — cast/ink lookup keys are image-content fingerprints

The 232-entry table at VA `0x142F5D040` is a table of 32-bit image fingerprints, not an arbitrary sequence of metadata IDs. The EXE helper at VA `0x1426F90D0` computes a 32-bit FNV-1a fingerprint with seed `0x811C9DC5`, multiplier `0x01000193`, over the 36×44 visible image region (source rows 2–45 and columns 2–37). It masks each little-endian RGB555 pixel word with `0x7FFF` before hashing. This is the same construction used by the Face renderer/cache.

The per-entry fingerprints are prepared by the function at VA `0x1426BA320`:
1. It calls `0x1426F90D0` and stores the returned image fingerprint at indexed field `+0x6A0`.
2. It compares descriptor byte `[r8+0x08]` against `[r8+0x10]`, storing the comparison result in indexed field `+0x6F8`.
3. If the bytes differ in the tested direction, it calls the fingerprint helper again in mode `1` and stores that result at `+0x6B0`; otherwise it copies `+0x6A0` to `+0x6B0`.
4. The Face draw/loader wrapper at VA `0x1427808D0` passes `+0x6B0` to the Face loader first; if that returns false, it retries with `+0x6A0`.

Consequently, `+0x6A0` and `+0x6B0` are primary/alternate image-content fingerprint keys, distinct from the FaceNN pack ID and its six-slot loop counter. The alternate key is computed only when the two descriptor bytes satisfy the comparison; the semantic names of those fields and the meaning of helper mode 1 remain unverified.

The numbered-image helper maps a matching fingerprint's ordinal in the 232-entry table to `floor(ordinal/10)`, yielding IDs `00`–`23`. Those same IDs are used for both `cast/%02d.png` and `ink/%02d.png`. This completes the code-level bridge from a decoded image's visual fingerprint to the optional numbered PNG assets.

**Full corpus comparison completed — 2026-12-29:** the FNV-1a key was independently calculated for all 300 decoded FaceNN slots (50 packs × 6 slots) and compared with the 232-entry EXE table:

- 286/300 slot occurrences matched an embedded key.
- The 14 non-matching occurrences collapse to five distinct image fingerprints:
  - EB39D16C: Face47 slots 1 and 5.
  - 780CB83D: Face48 slots 0, 2, 3, 4.
  - 9CC05FBD: Face48 slots 1 and 5.
  - 64742C08: Face49 slots 0, 2, 3, 4.
  - 3FF1429A: Face49 slots 1 and 5.
- All slots in Face00–Face46 match. Face47 has four matches and two misses; Face48 and Face49 have no matches.
- The unmatched-key branch at VA `0x14278F4B8`–`0x14278F4C4` sets ordinal 236 but accepts it only for the exact incoming fingerprint `3FF1429A`, which maps to asset number 23. Any other unmatched key jumps to VA `0x142795359`, where the helper returns false. Therefore the four other unmatched base fingerprints (`EB39D16C`, `780CB83D`, `9CC05FBD`, `64742C08`) are not generically assigned to number 23. The wrapper then retries the other per-entry fingerprint field (`+0x6A0` / `+0x6B0` ordering described above); whether that second key matches depends on the descriptor and has not yet been exhaustively computed for these 14 slot occurrences. `3FF1429A` is the only one of the five unmatched base hashes confirmed to take the number-23 exception path.

This confirms the fingerprint lookup against the complete Face corpus. It does not assign semantic roles to the final three packs or prove whether the PNG path is replacement artwork or a complementary layer.


## 2026-12-29 follow-up — fingerprint helper reads an 8bpp texture from the VRAM mirror

The exact routine at VA 0x1426F90D0 resolves the earlier uncertainty about the mode argument. It does **not** select a separate byte lane or prove a second animation plane.

- The EXE maintains a 0x100000-byte (1 MiB) VRAM mirror at VA 0x1446B4230. Initialization at VA 0x140029B30 clears exactly this size; accessor VA 0x14002A9E0 returns its base.
- The fingerprint helper accepts a packed descriptor pointer. It tests bits 23–24 of the descriptor DWORD at +0x10 with mask 0x01800000 and proceeds only when the value is 0x00800000, matching the 8bpp mode in PSX GPU texture-page encoding.
- From the descriptor at +0x08, it derives the U/V origin and CLUT base. From +0x10, it derives the second U coordinate, texture-page X base (64-word aligned), and texture-page Y bit.
- The initial U is the smaller low-byte U coordinate from the two descriptor DWORDs. The helper adds its mode argument to that U.
- For each visible output pixel (x=2..37, y=2..45), it locates the appropriate 16-bit word in the VRAM mirror, selects the low or high byte according to U parity, treats that byte as an 8-bit palette index, adds the descriptor's CLUT base, and reads the resulting RGB555 word.
- The 15-bit RGB555 word is fed into FNV-1a (seed 0x811C9DC5, multiplier 0x01000193). If an optional output pointer is supplied, the routine also calculates a second FNV-1a value over the selected 8-bit palette indices and writes that value through the pointer.

The caller at VA 0x1426BA320 calculates the primary fingerprint with mode 0. If descriptor byte [+0x08] is greater than byte [+0x10], it calculates the alternate fingerprint with mode 1; otherwise the alternate field duplicates the primary fingerprint.

**Confirmed:** mode 1 increments the starting U coordinate by exactly one 8bpp texel in the same texture/CLUT sampling path. It does not choose another VRAM plane, a second interleaved byte lane, or a separately established animation frame.

**Still open:** the exact semantic names of the descriptor fields and why the caller uses the U+1 sample when the first U coordinate exceeds the second. Treat this as a coordinate/sample variant until the descriptor producer and runtime presentation establish more. Do not label mode 0/1 as blink, lip, expression, or animation frames.


## 2026-12-29 follow-up — ink-first, cast-fallback override order

A focused disassembly of the Face loader's cache setup at VA 0x14278F5E1 shows that the numbered ink and cast paths are not proven to be two composited layers:

1. The helper first builds ink/%02d.png with the shared group number and calls resource resolver VA 0x1427959E0.
2. It stores that resource object in the per-group cache at VA 0x16957DEA0.
3. It tests the cached object's qword at +0x08 (VA 0x14278F607).
4. If +0x08 is nonzero, the code skips construction/loading of cast/%02d.png.
5. If +0x08 is zero, it formats cast/%02d.png at VA 0x142F90D92 and submits it to the same resolver.

Thus the observed order is ink-first, cast-fallback. The cached object's `+0x08` field is specifically its HDC: the resolver creates it with `CreateCompatibleDC(NULL)` at VA `0x142795EBC`, and cleanup releases it with `DeleteDC`; `+0x10` is the HBITMAP from `CreateDIBSection` and is released with `DeleteObject`. A non-null ink HDC therefore suppresses the cast fallback; a missing HDC causes the cast path to be attempted. There is no evidence that these two files are simultaneously alpha-composited as separate layers.

Resource resolver VA 0x1427959E0 has a 12-entry fast path: it constructs and compares the caller's full path against canonical ink/00.png through ink/11.png, then selects the corresponding pre-indexed resource/cache entry. If none matches, it proceeds to the generic full-path cache/loader path rather than rejecting the path. Thus the 00..11 loop is not a hard cap on the shared 00..23 namespace or proof that ink/12..23.png cannot load; higher names use the general path.

VB43_INK is consulted by the ink path builder at VA 0x14273FDC0. Whether the option is a path root, enable switch, or resolver hint remains unresolved.


## 2026-12-29 follow-up — U+1 alternate key does not recover the five unmatched images

The fingerprint helper's mode-1 behavior was tested against the five distinct base images absent from the 232-entry table. Mode 1 shifts the starting U coordinate one 8bpp texel to the right in the same texture/CLUT sample. Recomputing the visible 36×44 RGB555 FNV-1a key with that one-texel shift gives:

| Face source | Base U key | U+1 key | U+1 present in 232-key table? |
|---|---:|---:|---|
| Face47 slots 1/5 | `EB39D16C` | `DE59402A` | No |
| Face48 slots 0/2/3/4 | `780CB83D` | `3FF7EDD3` | No |
| Face48 slots 1/5 | `9CC05FBD` | `FDFFA0A2` | No |
| Face49 slots 0/2/3/4 | `64742C08` | `5FD502E7` | No |
| Face49 slots 1/5 | `3FF1429A` | `2983CC30` | No |

None of these alternate fingerprints occurs in the 232-entry table, and none equals the special no-match key `0x3FF1429A`. For Face00–Face09 and Face10–Face19, the base keys all match the embedded table (60/60 in each range), while none of the tested U+1 keys match. A full U+1 sweep of the remaining ordinary packs is unnecessary to explain the five missing base-image identities.

**Interpretation:** the mode-1 U+1 key does not rescue any of the five unmatched Face images through the normal 232-key lookup. The base key `3FF1429A` remains the only one of the five that can take the explicit ordinal-236 / asset-23 exception. However, the caller only populates `+0x6B0` with the U+1 value when descriptor byte `[+0x08]` is greater than `[+0x10]`; this exact condition has not been runtime-captured for each Face entry. Therefore this is a confirmed key-table comparison, not proof of which key field is selected on every individual slot.


## 2026-12-29 follow-up — eight hard-coded cast fingerprint aliases

Before scanning the 232-entry hash table, the cast helper checks eight additional incoming fingerprint values. Each is rewritten to one of two existing table entries, with a separate stored tag:

| Incoming fingerprint | Rewritten table entry | Table ordinal | Asset group | Stored tag |
|---|---:|---:|---:|---:|
| `EAAC5137`, `7E5DAF0A` | `B5C1AFAA` | 203 | 20 | 1 |
| `04E761AC`, `B944E9C2` | `91F1913F` | 210 | 21 | 0 |
| `A605B56B`, `16587F3B` | `91F1913F` | 210 | 21 | 3 |
| `2509567E`, `6D5761E0` | `91F1913F` | 210 | 21 | 2 |

The two target table words were read directly from the analyzed EXE's 232-entry table at VA `0x142F5D040`: entry 203 is `0xB5C1AFAA`; entry 210 is `0x91F1913F`. The helper resolves these to numbered asset groups 20 and 21. It carries the stored tag in a separate local value (the ordinary non-alias path starts with `r9d = -1`) and sets a separate alias flag in `dil`. The later branch at VA `0x14278F6EC` tests only this value's sign (`sets al`): it distinguishes ordinary `-1` from any nonnegative alias tag, but does not branch separately on 0/1/2/3 in this routine.

**Confirmed:** the eight alias values are hard-coded remapping cases for groups 20 or 21. The stored tag integers 0–3 are separate from the asset group, hash ordinal, FaceNN pack number, and six-slot index; this routine consumes their sign only as an alias/non-alias marker.

**Open:** the purpose of storing the exact tag values 0/1/2/3 is not established by this routine. Do not name them as animation frame, expression, orientation, or crop modes.


## 2026-12-29 follow-up — VB_BASTION_FACE directly selects a portrait fingerprint

The wide setting name `VB_BASTION_FACE` is read by the Act28/portrait handler at VA `0x1426C4540` (handler entry `0x1426C43D0`), gated by `VB_PORTRAITS`. Its value is a path to a control file, not a PNG filename.

The handler rate-limits polling with `GetTickCount64` to once per 0xB4 ticks (180 ms), opens the configured path with `CreateFileW`, and accepts only a 12-byte command in the exact ASCII form `Bastion/1 N\n`, where N is 0–6. On a changed value it emits `[Workshop] Bastion expression %u\n` (format VA `0x142F607C3`).

**Correction to the earlier diagnostic-only interpretation:** the parsed number is also used in portrait selection. It is retained in local `[rsp+0x13C]` (VA `0x1426C4AB1`), compared against current global `0x1695451F8` at VA `0x1426C8C2D`, and then written to that global at VA `0x1426C8F22`.

The cast helper at VA `0x14278F210` recognizes special incoming key `0xF2C60660`. When it sees this sentinel at VA `0x14278F2AB`, it reads N from global `0x1695451F8` (VA `0x14278F2B3`) and substitutes DWORD `table[N]` from the 232-entry FNV fingerprint table at VA `0x142F5D040`. The chosen fingerprint then passes through the normal key lookup. The Face wrapper also incorporates the current Bastion state into its per-entry cache key (read at VA `0x14278E846`, stored at `+0x08` around VA `0x14278E9AF`). The sentinel substitution is performed before the helper checks `VB_ANIME_FACES` at VA `0x14278F2C4`; the flag-off branch still performs the standard 232-key fingerprint lookup, while the flag-on branch additionally processes eight hard-coded key aliases. Thus Bastion's special sentinel path is not inside that eight-alias-only conditional.

The first seven table entries have exact matches among the decoded Face packs:

| Bastion N | Table DWORD / FNV-1a | Exact decoded source | Asset group |
|---:|---|---|---:|
| 0 | `F2C60660` | `Face00.pack` slot 0 | 00 |
| 1 | `B773CAF2` | `Face00.pack` slot 1 | 00 |
| 2 | `A3222765` | `Face00.pack` slot 2 | 00 |
| 3 | `59E732D1` | `Face00.pack` slot 3 | 00 |
| 4 | `CDBB4E65` | `Face00.pack` slot 4 | 00 |
| 5 | `A9224E20` | `Face00.pack` slot 5 | 00 |
| 6 | `39D1AE5A` | `Face01.pack` slot 0 | 00 |

The asset number is `floor(ordinal/10)`, so all seven Bastion states request group `00`. The ordinal N is retained after choosing the group cache: the helper indexes a 28-byte per-key metadata table at VA `0x142F90DB0` and uses N-derived row/column and image-dimension calculations in the subsequent source-region setup. Therefore Bastion N selects a content fingerprint and also participates in per-key image-region selection; it is not reduced to a cache group number alone.

**Confirmed:** `VB_BASTION_FACE` is a file-driven selector for one of seven exact image-content keys. The first six values match all six Face00 slots, and value 6 matches Face01 slot 0. The setting is therefore directly connected to portrait asset selection, not merely Workshop logging.

**Still open:** the semantic names for the seven Bastion states and their precise relationship to expressions or animation timing are not yet established. The exact atlas/source rectangle interpretation of the 28-byte table at `0x142F90DB0` also remains open; do not assign temporal blink/lip labels based only on key order.


## 2026-12-29 follow-up — Bastion ordinal selects per-key source-region metadata

The cast helper preserves the matched 232-table ordinal after using `floor(ordinal/10)` to select the shared ink/cast resource cache. It then uses the original ordinal to select a separate 28-byte per-key metadata record at VA `0x142F90DB0`:

- Record address: `0x142F90DB0 + 28 * ordinal`.
- The DWORD at record offset `+0x14` is read at VA `0x14278F6E7`; five preceding DWORDs are floats at offsets `+0x00..+0x10`, and the final DWORD at `+0x18` is also consumed as a float by the later transform path.
- The integer at `+0x14` has values 0–5 across the 232 records (counts: 0→33, 1→63, 2→41, 3→79, 4→9, 5→7). It is used in a renderer branch selector (including a check equivalent to `mode + 4 == 5`); the semantic name of this mode field is not yet known.
- The original ordinal also derives a base source region from the loaded image dimensions. It computes `column = ordinal % 5` and `row = floor((ordinal % 20) / 5)`. For image width W and height H, base source X is `column * floor(W/10)`, base source Y is `ceil(row*H/4)`, source width is `floor(W/10)`, and source height is `ceil((row+1)*H/4) - ceil(row*H/4)`. The code realizes vertical rounding with `(value + 3) >> 2` for nonnegative dimensions. The selected pixels are then copied/repacked by further buffer operations; this defines the input selection region, not the final displayed output geometry.

For the seven Bastion indices, the current mapping is therefore:

| Bastion N / ordinal | Asset group | Derived column | Derived row | Metadata +0x14 |
|---:|---:|---:|---:|---:|
| 0 | 00 | 0 | 0 | 1 |
| 1 | 00 | 1 | 0 | 3 |
| 2 | 00 | 2 | 0 | 2 |
| 3 | 00 | 3 | 0 | 3 |
| 4 | 00 | 4 | 0 | 4 |
| 5 | 00 | 0 | 1 | 2 |
| 6 | 00 | 1 | 1 | 1 |

**Confirmed:** all seven Bastion choices use group asset 00 but retain separate ordinal-indexed metadata and source-region calculations. The 28-byte record also supplies transform parameters to later rendering code.

**Base source rectangle now resolved:** for `ink/00.png` (1920×1844), the selection is 192×461 pixels. The five X positions are 0, 192, 384, 576, and 768; the four Y positions are 0, 461, 922, and 1383. This is the rectangle read from the resource before later copy/repack/transform operations, not a fully confirmed final atlas cell or screen-space output.

**Still open:** the semantic names for the five floats, integer mode, and last float need labels from the downstream renderer or asset inspection. Do not equate the computed source grid positions to named expressions or animation frames yet.


## 2026-12-29 follow-up — all twelve ink PNGs share the same 1920×1844 RGB canvas

The PNG IHDR headers of all tracked files `Game/assets/ink/00.png`–`11.png` were checked. Every file is 1920×1844, 8-bit RGB (PNG color type 2), non-interlaced, with no alpha channel. This proves matching canvas/encoding but does not establish the images' visual semantics or whether they replace the base Face image.

The `ink/00..11` loop in resolver VA `0x1427959E0` is a pre-indexed fast path: it constructs candidate names and compares them against the supplied full path. When no candidate matches, the function continues into a generic full-path cache/loader route. The generic path routine at VA `0x1426FA730` copies/normalizes the supplied path and constructs a module-relative path using `GetModuleFileNameW` (IAT VA `0x1431A9F90`) before continuing through general resource/file handling. Therefore the 12-entry fast path does not cap the hash-derived asset namespace at 11; higher IDs can continue through the generic path, subject to file availability.


## 2026-12-29 follow-up — shared null callback exposes both VB43_ART and VB43_INK path hooks

The generic path-normalization helper at VA `0x1426FA730` queries the same indirect configuration callback slot at VA `0x1432CF450`, but with UTF-16 key `VB43_ART` (string VA `0x142F5CC7C`). It scans path components for the literal `next43art` and contains a conditional prefix/path-rewrite branch when a nonempty string is returned. This is separate from the `VB43_INK` key used by the indexed ink path builder.

Both keys call through the same callback slot. In the uploaded EXE that slot points to the null stub at VA `0x142842380` (`xor eax,eax; ret`), so neither path hook supplies a prefix in the unmodified binary. These are extension points in the path code, not evidence that the EXE reads active environment variables or ordinary config-file entries. The external mechanism that could replace the callback has not been identified.

## 2026-12-29 follow-up — downstream portrait source warp and resampling recovered

The renderer after the ordinal-specific source crop has now been traced beyond the earlier "copy/repack" boundary.

### Bitmap wrapper object

The 0x30-byte wrapper initialized by resolver VA `0x1427959E0` has the following confirmed fields:

| Offset | Meaning | Evidence |
|---:|---|---|
| `+0x00` | DIB pixel-data pointer | Used as the base for pixel addressing |
| `+0x08` | HDC | Created with `CreateCompatibleDC(NULL)`; destroyed with `DeleteDC` |
| `+0x10` | HBITMAP | Created with `CreateDIBSection`; destroyed with `DeleteObject` |
| `+0x18` | Loaded image width | Used in source row addressing and crop calculations |
| `+0x1C` | Loaded image height | Used in vertical crop calculations |

This also makes the earlier fallback condition precise: `cast/%02d.png` is attempted only when the ink resource did not produce an HDC.

### Intermediate source repack

After selecting the ordinal's base crop, the code calls `GdiFlush` at VA `0x14278F897`, calculates the cropped source pointer, then calls the wrapper at VA `0x142B46720`. That wrapper is a direct thunk to CRT `memmove` (IAT VA `0x1431AAEE0`).

The code moves four source rows at a time into four destination bands at offsets `0x000`, `0x600`, `0xC00`, and `0x1200`; after each four-row group, it advances the destination base by `0x1800`. Each copied row is `4 * floor(image_width/10)` bytes. These are intermediate scratch-buffer bands, not four PNG layers.

### Per-pixel spatial mapping

The code at VAs `0x14278FAEA`–`0x14279166B` then evaluates floating-point coordinate functions for each destination pixel. It consumes all five leading floats from the 28-byte record (`+0x00..+0x10`), its mode DWORD at `+0x14`, and the final float at `+0x18`. The resulting coordinates select neighboring source 32-bit pixels; the routine interpolates their RGB channel values and writes a new 32-bit pixel. The write path ORs `0xFF000000` into every output word, forcing alpha opaque. The internal destination row pointer advances by `0x600` bytes (384 32-bit pixels) per row; this is a work-surface pitch, not a confirmed final screen size.

### Confirmed branches for the +0x14 mode

The integer mode controls actual resampling branches:

- Modes `1` and `5` both satisfy `mode | 4 == 5` and enter the dedicated branch at VA `0x142790034`.
- Mode `2` takes a separate setup branch at VA `0x14278FFA0` and loads coefficient `0.26` from VA `0x142F529E8`.
- Mode `4` selects coefficient `0.43` from the two-entry table near VA `0x142F529D8`.
- Modes `0`, `1`, `3` and `5` start with coefficient `0.36`; modes `1` and `5` then take their additional dedicated branch, while modes `0` and `3` remain on the common path.
- All 33 mode-0 records have all six floating-point fields equal to zero.

Mode counts across the 232 records are `0:33, 1:63, 2:41, 3:79, 4:9, 5:7`. The record fields feed source bounds and per-pixel spatial mapping/interpolation as detailed below; their semantic names as facial features remain unknown.

**Confirmed:** bitmap object layout, fallback condition on HDC, four-band memmove repack, 384-pixel internal row pitch, opaque-alpha RGB interpolation, and the mode-dependent transform branches.

**Still open:** the semantic names of the source-space center/extent values, exact final display bounds, and the artistic/temporal meaning of each mode. Do not equate a mode number or transform value with a specific FaceNN slot, blink phase or dialogue expression until those mappings are separately proven.

## 2026-12-29 correction — source-region row uses a 20-ordinal cycle

The reciprocal multiply at VA `0x14278F803` uses `0xCCCCCCCD >> 36` to calculate `q20=floor(ordinal/20)`, then forms `rem20=ordinal-20*q20=ordinal%20`. The row is `floor(rem20/5)`, implemented with `rem20*0x34 >> 8`, yielding row indices 0–3. The column is calculated independently as `ordinal%5`.

This produces five columns × four row bands per 20-ordinal cycle. The shared asset number is still `floor(ordinal/10)`, so each numbered 10-key image group occupies two adjacent bands: even groups use rows 0–1, odd groups use rows 2–3. On the 1920×1844 ink canvas, the four possible Y positions are 0, 461, 922 and 1383. The earlier `%10` row expression and 5×2 statement were incorrect. Bastion ordinals 0–6 remain unchanged (rows 0 and 1).

The exact arithmetic is `q20=floor(ordinal/20)` from the reciprocal multiply `ordinal*0xCCCCCCCD >> 36`, then `rem20=ordinal-20*q20=ordinal%20`; `row=floor(rem20/5)` via `rem20*0x34 >> 8`, and `column=ordinal%5` independently. This gives row indices 0–3. The shared image group remains `floor(ordinal/10)`, so even 10-key groups use rows 0–1 and odd groups use rows 2–3.

Each shared `ink/cast` group therefore selects from a 5-column × 2-row base grid. For the 1920×1844 ink canvas, X positions remain 0/192/384/576/768 and the only selected Y positions are 0 and 461. The earlier four-row list (0/461/922/1383) was wrong for this loader. The Bastion table for ordinals 0–6 remains unchanged because both expressions happen to agree over that initial range.

## 2026-12-29 follow-up — exact transform-record fields recovered

The 232 records at `0x142F90DB0` are 28 bytes each and parse as five floats, a DWORD mode at `+0x14`, and one trailing float at `+0x18`:

| Offset | Field | Use in the EXE |
|---:|---|---|
| `+0x00` | F0 | X center/anchor in canonical 144×173 coordinates |
| `+0x04` | F1 | Y center/anchor in canonical 144×173 coordinates |
| `+0x08` | F2 | Horizontal half-extent input, multiplied by 0.7 |
| `+0x0C` | F3 | Vertical half-extent input, added to 18 |
| `+0x10` | F4 | Absolute value added to that vertical half-extent |
| `+0x14` | mode | Chooses the resampling branch |
| `+0x18` | F5 | Quadratic warp coefficient in `base + F5*t²` |

The renderer builds canonical extents `E=(0.7*F2, F3+18+abs(F4))`, forms `C-E`/`C+E`, scales X by source width/144 and Y by source height/173, then truncates/clips the rectangle to the selected source region. This is the region processed by the warp; the fields do not yet identify named features such as eyes or mouth.

F5 is nonzero only in the two dedicated warp modes: mode 1 has 59/63 nonzero records (range -3.66…3.94), mode 5 has 7/7 (range -1.40…2.31). Modes 0, 2, 3, 4 have F5=0. All six floats in mode 0 are zero in all 33 records. The corrected source-row formula uses `(ordinal % 20)//5`, with four possible row bands; each 10-key image group uses one adjacent row pair.

The mode-1/5 branch additionally reads bits 16–23 of a DWORD argument at `[rsp+0x668]` (VA `0x142790034`), divides that byte by 10, and uses the normalized value in clamped interpolation parameters. The visible equations include `0.09*v + 0.29` and `0.85*v + 0.12`, followed by further clamps and scale factors. Its call-chain source is now identified: wrapper VA `0x1427808D0` reads the DWORD from the current per-entry field `+0x6C4`, passes it to the Face loader as a stack argument, and the Face loader forwards it as the Cast-helper's sixth argument. The producer and semantic name of `+0x6C4` remain unknown. This call site does not read the Act28 blink/lip event fields directly.

## 2026-12-29 follow-up — `entry +0x6C4` is a cache/config revision snapshot

The auxiliary DWORD consumed by the cast helper's mode-1/5 branch is not an unknown animation parameter after all. The wrapper at VA `0x1427808D0` reads it from the current per-entry `+0x6C4` field, forwards it to the Face loader, and the Face loader forwards it as the cast helper's sixth argument. The high byte (bits 16–23) is the value divided by 10 and used in the special interpolation equations.

The `+0x6C4` field itself is filled by the Act28 handler from global DWORD `0x1432CF18C`:

- VA `0x1426C4C50` reads the global into EAX; VA `0x1426C4C56` writes it to `[r13+0x6C4]`.
- The global is initialized to 1 in the PE `.data` image, but it is mutable. Atomic increments occur at VA `0x1426A7610` during shared renderer/object-registry mutation/cleanup; at VA `0x1426A7AC5` when the `VB_HUD` boolean at global `0x1694A579C` changes; and through wrapper VA `0x1426D1400` when the cached parsed values for `VB43_MIXES` or `VB43_CLASSIC` change (the increment instruction is at VA `0x1426D1401`).
- An independent consumer at VA `0x1426ABC04` compares this global with cached revision `0x169547108`. On mismatch, it stores the new revision and clears dependent cache pointers/fields at `0x169547110`, `0x169547118`, `0x169547120`, `0x1695470F8`, and `0x169547128`.
- The Act28 handler compares the entry snapshot with another cached revision at `0x16957E804` (VAs `0x1426C6D82` and `0x1426C6FEA`), then updates that cached version at VA `0x1426C70E1` and clears related state when the revision/cache branch requires it.

**Conclusion:** `+0x6C4` is a process-wide renderer/resource/configuration generation snapshot attached to each entry. It is not a FaceNN slot ID, character ID, `blink`, `lip`, or time counter. Modes 1/5 do consume its high byte in their interpolation path, but this is generation-dependent behavior; do not assign it animation semantics without new evidence.
### Exact configuration keys mapped to the revision counter

- `VB_HUD` is the key at VA `0x142F5664A`. The initializer at VA `0x1427D01D6` reads it and stores whether the first character is `'1'` into `0x1694A579C`. Runtime settings application calls setter `0x1426A7AB0` (call site `0x142547D37`); it atomically exchanges the boolean and increments revision only on a real value change.
- `VB43_MIXES` is read using key VA `0x142EACF96` and parsed with format `" %d@%u%n"` at VA `0x142EACFA1`. The selected parsed integer is compared with cached global `0x167D03B34`; on change, call site `0x1425426AB` invokes revision wrapper `0x1426D1400`.
- `VB43_CLASSIC` is read using key VA `0x142E95E19`. When its associated setting state at `0x167E4A388` is active, the value pointer at `0x167E4A380` is parsed through imported `atoi` (IAT VA `0x1431AAE20`). A changed parsed integer updates the same cached global `0x167D03B34` and calls wrapper `0x1426D1400` at `0x1425484F6`.

Wrapper `0x1426D1400` atomically increments `0x1432CF18C` and jumps to reset helper `0x142803FF0`, which clears sentinels `0x1432CF3A8`, `0x1432CF3AC`, `0x1432CF3B0` and writes `-1` to `0x1432CF3B4`.

**Interpretation:** entry `+0x6C4` is a broad renderer/configuration generation snapshot advanced by `VB_HUD`, `VB43_MIXES`, `VB43_CLASSIC` or shared registry mutation. The special warp branch's use of bits 16–23 is a byte of that generation token, not a blink/lip/frame parameter.

## 2026-12-29 follow-up — second per-key profile table and ordinal-specific handlers

A further pass after the 28-byte transform identified an independent 40-byte table and two ordinal dispatch tables.

### Second table at VA 0x142F927A0

The EXE reads a second 232-entry table at VA `0x142F927A0`, using a 40-byte stride. Each entry is exactly ten float32 values, interpreted as two consecutive five-float profiles:

- Profile A: `G0..G4`
- Profile B: `G5..G9`

The common continuation at VA `0x142791674` copies the 40-byte record into a local buffer and iterates twice with a 0x14-byte step (VA `0x142791960` onward). Profile A is skipped when `G2 == 0`; profile B is skipped when `G7 == 0`. The table scan found no cases where the activation float was zero while another float in that same profile was nonzero.

Each active profile feeds a separate source-space center/extent calculation. For a profile `(P0,P1,P2,P3,P4)`:

`center = (P0, P1)`

`half_extent = (0.78 * P2, P3 + 4 + abs(P4))`

For A, P0–P4 are G0–G4; for B they are G5–G9. The 0.78 factor is loaded from VA `0x142F52E60`; the vertical addition 4.0 is loaded from VA `0x142F52E50`. The calculated bounds are scaled against the selected source region/canonical coordinate dimensions (144×173), converted to integer coordinates and clipped before the subsequent pixel mapping. This is a separate profile scheme from the 28-byte table (0.7 horizontal factor and +18 vertical base).

Corpus counts across 232 records:

| Profile status | Count |
|---|---:|
| A active (`G2 != 0`) | 143 |
| B active (`G7 != 0`) | 148 |
| Both active | 140 |
| A only | 3 |
| B only | 8 |
| Neither active | 81 |

Activation by 28-byte mode:

| Mode | Records | A active | B active | Both | Neither |
|---:|---:|---:|---:|---:|---:|
| 0 | 33 | 18 | 17 | 17 | 15 |
| 1 | 63 | 37 | 37 | 37 | 26 |
| 2 | 41 | 27 | 30 | 25 | 9 |
| 3 | 79 | 48 | 50 | 48 | 29 |
| 4 | 9 | 6 | 7 | 6 | 2 |
| 5 | 7 | 7 | 7 | 7 | 0 |

This confirms that the six-field 28-byte record is not the full transform description: up to two independently enabled spatial profiles also exist for every fingerprint ordinal. Their exact visual semantics are not yet established; do not name them as eye/mouth/eyebrow regions without asset/runtime correlation.

**Geometric interpretation clue (hypothesis only):** across the 140 ordinals where both 40-byte profiles are active, profile A's median canonical center is `(40.78,69.31)` and profile B's is `(91.41,67.62)`. Their median horizontal separation is `47.81`, while median vertical offset is only `-1.69`. This strongly resembles a bilateral pair of same-height facial feature regions and is consistent with left/right eye or eyelid zones. The executable does not name these features, and no final bitmap overlay has confirmed the guess; preserve this as a testable hypothesis, not a label.

### Two ordinal dispatch tables: 15 hard-coded per-image presets

After the first transform pass, the Cast helper dispatches the original ordinal at VA `0x142790F60`:

- Jump table `0x142F534B0`: 49 slots for ordinals 42–90. Nine slots jump to individual setup handlers; the others go to common continuation VA `0x142791674`.
- Jump table `0x142F53574`: 42 slots for ordinals 164–205. Six slots jump to individual setup handlers; the others go to the same common continuation.
- The common target is not an error path. These ordinary slots continue through the shared second-table/profile processing.
- Each of the 15 unique special handlers loads hard-coded constants from .rdata and rejoins shared processing (principally at VA `0x142791253`).
- All 15 special ordinals have mode 0 and zero values in the six floats of the 28-byte table. Their specific parameters are supplied by hard-coded code branches and/or the second 40-byte profile table.

The 15 special ordinals were matched by exact image fingerprint to the decoded Face corpus:

| Ordinal | Key | Exact Face source | Special handler VA |
|---:|---|---|---:|
| 42 | `BDDEB497` | Face07 slot 0 | `0x142790FB8` |
| 44 | `9B2C2EBA` | Face07 slot 2 | `0x142791070` |
| 54 | `86BBC2B2` | Face09 slot 0 | `0x142791092` |
| 56 | `4CCD3FBA` | Face09 slot 2 | `0x142791009` |
| 66 | `9CF504E1` | Face11 slot 0 | `0x142791026` |
| 68 | `6797A2D0` | Face11 slot 2 | `0x1427910C1` |
| 85 | `AA333AB5` | Face14 slot 1 | `0x1427910E7` |
| 87 | `C2543005` | Face14 slot 3 | `0x14279111E` |
| 90 | `524EA385` | Face15 slots 0, 3, 4 (duplicate decoded image) | `0x142791052` |
| 164 | `D26A275A` | Face29 slot 0 | `0x142790FEB` |
| 170 | `AD7F46CF` | Face30 slot 0 | `0x14279121B` |
| 172 | `09F8865E` | Face30 slot 2 | `0x1427911B3` |
| 194 | `CA6A5E3D` | Face35 slots 0, 3, 4 (duplicate decoded image) | `0x1427911E7` |
| 197 | `DCFB4850` | Face36 slots 0, 2, 3, 4 (duplicate decoded image) | `0x14279117C` |
| 205 | `8FDB7CD1` | Face40 slots 0–5 (all six decode identically) | `0x14279114D` |

For ordinals 44, 56, and 172, both 40-byte profiles are also inactive (all ten G fields are zero). The other twelve special ordinals have at least one active profile in the 40-byte table as well as a hard-coded dispatch handler.

### Reproducible table extraction

A standard-library-only utility was added to VBRBC at `inputs/tools/face_transform_table_dump.py`. It extracts all 232 fingerprints, 28-byte records, 40-byte records and both switch tables. Its synthetic self-test passes, and its CSV output was compared with the independent local extraction: all 232 rows and all fields matched for EXE SHA-256 `b00c052b5a68b5aae679e635230d7884d3ce7a947afdb32c2ecd0e3331b8e469`. The manual forensic workflow now runs this self-test and exports the CSV/JSON when dispatched.

**Evidence boundary:** the record layouts, activation fields, geometric equations, special ordinal handlers and source fingerprint mappings are confirmed. The artistic semantics of the profiles/handler constants and their exact relationship to live Act28 state are still open. Keep P2b active; this is transform reconstruction, not yet proof of a synchronized animated-portrait replacement.

## 2026-12-29 follow-up — mode-indexed RGB controls and final HALFTONE transfer

The final shared per-pixel pass uses an additional mode-indexed control table at VA `0x142F94CB0`, selected by the same mode DWORD from the 28-byte per-key record.

- Six rows, modes 0–5.
- Nine DWORD entries per row; stride `0x24` (36 bytes). The row pointer is built at VA `0x142793BAF` as `base + mode*36`.
- The loop reads entries across offsets `+0x00..+0x20`; the first five are also retained as pointers for separate color-selection branches.
- The pixel code extracts bytes 16–23, 8–15 and 0–7 as R/G/B, blends the selected endpoint colors channel-by-channel using floating-point weights, converts the result back to integer channels and recombines a 24-bit RGB word.
- The upper DWORD byte is not used by those RGB calculations. The output path forces alpha to `0xFF` (`or 0xFF000000`).

This is a mode-specific set of nine packed RGB control values used by the final color interpolation path, separate from the 28-byte spatial record and the two 5-float profiles in the 40-byte table. It is not the Face00 RGB555 source palette. The exact geometric/semantic organization of the nine controls has not been proved; do not call it a 3×3 mesh, a named gradient, or an eye/mouth palette without further correlation.

### Raw PE DWORD values (`mode 0` through `5`)

| Mode | Entry 0 | Entry 1 | Entry 2 | Entry 3 | Entry 4 | Entry 5 | Entry 6 | Entry 7 | Entry 8 |
|---:|---|---|---|---|---|---|---|---|---|
| 0 | `00180D0C` | `0045201A` | `008B492B` | `00C2824E` | `00FFD392` | `00092447` | `00115593` | `00D7C395` | `00E7B343` |
| 1 | `00241108` | `00875317` | `00E8A42B` | `00FFDE72` | `00FFF7BB` | `00273415` | `0066793A` | `00C3995C` | `00F0D29A` |
| 2 | `00111322` | `00323447` | `0077839D` | `00BDC8DF` | `00F5F8FE` | `00302F32` | `00918164` | `00A74326` | `00E4A34D` |
| 3 | `00070920` | `000E1649` | `00223B8C` | `004A6AC2` | `0091A6FA` | `0073563C` | `00D5B67D` | `00F9EFD9` | `00FFE4A8` |
| 4 | `00000000` | `403F0000` | `00000000` | `40438000` | `00000000` | `402A0000` | `00000000` | `40450000` | `00000000` |
| 5 | `40488000` | `00000000` | `40330000` | `00000000` | `40498000` | `00000000` | `404D8000` | `00000000` | `402E0000` |

Modes 0–3 have nine nonzero low-24-bit RGB values each. Mode 4 has four nonzero values at indices 1/3/5/7; mode 5 has five at 0/2/4/6/8. In modes 4/5, populated DWORDs carry upper byte `0x40`, but the inspected RGB interpolator ignores that byte and the output alpha is later forced opaque.

### Final GDI output path

After the transformed scratch pixels have been built, the helper transfers the result into the destination DC:

- VA `0x14279514A` calls imported `GDI32!SetStretchBltMode` with mode 4 (`HALFTONE`).
- VA `0x142795170` calls `GDI32!SetBrushOrgEx` with origin (0,0).
- VA `0x1427951FB` calls `GDI32!StretchBlt` using the calculated source and destination rectangles and ROP `0x00CC0020` (`SRCCOPY`).

The imported function names were verified against the uploaded PE's GDI32 import table: IAT slots `0x1431A9CA0`, `0x1431A9C80`, and `0x1431A9CB8` respectively. The 36×44 decoded Face raster and 384-pixel scratch pitch are intermediate surfaces; the final presentation rectangle is supplied by the caller and is not established by those dimensions alone.

The VBRBC extractor `inputs/tools/face_transform_table_dump.py` now exports the six control rows into JSON plus `face_mode_rgb_controls.csv` (54 rows). Its 36-byte row / packed RGB self-test passes, and the extractor was rerun against the uploaded executable SHA-256 with 232 records, 15 special handlers and all 54 mode-control values.
## 2026-12-29 follow-up — shared 13-knot spatial control path

A further shared constant table is traversed by the same mode-dependent per-pixel pass:

- Base VA `0x142F94D40`.
- Exactly 13 triples, each `<3d>` / 24 bytes.
- The loop advances by `0x18` and stops at offset `0x148` after 13 iterations.
- The first two values enter coordinate difference/projection calculations. The third enters per-knot normalization/threshold math. That result participates in selecting/interpolating packed RGB controls from the mode row at `0x142F94CB0`. The register flow shows the outer destination-row coordinate is the scan/progress axis, while the inner pixel-column coordinate is transverse. For knot `(v0,v1,v2)`, the code computes `t=scan/(v2*scale)`; if `0<=t<1`, it interpolates `curve=v0+(v1-v0)*t` and tests the transverse offset `d=pixel_cross-curve`. The main tapered band is `-5.8*(1-t) <= d <= 4.1*(1-t)`, with additional mode/edge clamps. Accepted pixels get a local blend weight which selects/interpolates RGB controls from the mode row. The scale comes from one of two mode-dependent pairs, selected according to `v0<95`: `0.68/1.08` or `1.0/0.63`.
- This table is global to the renderer path, not per-Face ordinal metadata.

| Knot | value_0 | value_1 | value_2 |
|---:|---:|---:|---:|
| 0 | 31 | 39 | 13 |
| 1 | 42 | 49 | 19 |
| 2 | 51 | 59 | 15 |
| 3 | 59 | 66 | 11 |
| 4 | 67 | 70 | 18 |
| 5 | 75 | 74 | 14 |
| 6 | 82 | 79 | 18 |
| 7 | 91 | 85 | 11 |
| 8 | 99 | 91 | 16 |
| 9 | 110 | 99 | 13 |
| 10 | 120 | 112 | 20 |
| 11 | 133 | 124 | 16 |
| 12 | 146 | 139 | 19 |

The ordered first two components run from `(31,39)` to `(146,139)`; the third field is 11–20. Their code use is confirmed as part of the per-pixel coordinate/weight calculation, but their exact semantic interpretation is not yet resolved. Keep these names neutral; do not identify them as facial landmarks, radii, widths or mask feather values based only on their numeric shape.

VBRBC's `face_transform_table_dump.py` now exports this table as `path_knots` in JSON and `face_path_knots.csv` (13 rows). The self-test covers the 24-byte `<3d>` entry layout, and the manual forensic workflow exports the CSV.

### 13-knot loop reduced to a tapered contour calculation

The pixel pass now has a structural formula rather than only a table inventory. For each destination pixel, the routine derives a canonical scan coordinate from the outer raster-row loop and a transverse coordinate from the inner pixel-column loop. For knot `(v0,v1,v2)` it:

1. Selects a mode-dependent scan scale using the condition `v0 < 95` (the recovered pairs are `0.68/1.08` and `1.0/0.63`).
2. Calculates `t = scan / (v2 * scale)` and ignores that knot once `t >= 1`.
3. Interpolates the transverse center `curve(t)=v0+(v1-v0)*t`.
4. Computes `d=pixel_cross-curve(t)` and tests the main tapered band `-5.8*(1-t) <= d <= 4.1*(1-t)`.
5. Applies additional mode/edge clamps; accepted pixels receive a local normalized blend weight and interpolate packed RGB controls from the selected mode row.

Mathematically, the shared table defines a **13-segment piecewise-linear tapered contour/ribbon mask** in canonical raster coordinates. The first two values define the transverse center at the ends of each segment; the third controls the span along the scan axis. This is a structural description, not an artistic label: the EXE does not establish that the contour is an eye, mouth, eyelid, hairline or another named facial feature. Keep that mapping open until compared against actual output bitmaps.

## 2026-12-29 follow-up — exact shared 13-knot pixel gates

A second-pass disassembly of the verified EXE refines the earlier shorthand above. The previous description that the knot scale is chosen from two pairs by a single `v0 < 95` condition was incomplete. The exact dispatch is mode-dependent:

| 28-byte record mode | Knot scale |
|---:|---|
| 0 | 0.63 when `v0 < 70`, otherwise 1.0 |
| 1, 2, 4, 5 | 1.0 |
| 3 | 1.08 when `v0 < 95`, otherwise 0.68 |

The canonical raster coordinates are centered:
- `scan = (row_index + 0.5) * 173 / row_count`
- `cross = (column_index + 0.5) * 144 / column_count`

Before applying the knot contour, the transverse coordinate is warped:
```text
x_scale = 1.16 - 0.0115 * scan
cross_warped = (cross - 75) * x_scale + 75 + (18 - scan) * kappa[mode]
```
where `kappa` is 0.03 for modes 0,1,4,5; 0.23 for mode 2; and -0.56 for mode 3.

For each tuple `(v0,v1,v2)`:
```text
t = scan / (v2 * knot_scale)
q = 1 - t
curve = v0 + (v1 - v0) * t
d = cross_warped - curve
```
The knot is ignored when `t >= 1`. Its principal accepted strip is inclusive:
```text
-5.8*q <= d <= 4.1*q
```

There is a one-sided positive extension: where `d > 4.1*q`, the code continues only if `v2 > 13` and `d <= 13*q`; that branch writes intermediate value `165 + 18*q`. No symmetric extension below `-5.8*q` was found in the loop bodies.

Inside the principal strip the intermediate value is:
```text
side_coefficient = 13 if d <= 0 else -27
knot_value = (1 - d/(4.1*q)) * side_coefficient + 83 + 37*t
```
This is an intermediate value, not proven to be the final colour blend alpha or weight.

The source pixel also has a separate brightness-like scalar:
```text
channel_scalar = 0.3*R + 0.6*G + 0.1*B
```
The knot result and this RGB scalar feed subsequent mode/edge and colour-selection branches. They must not be collapsed into one assumed blend weight.

The detailed instruction-derived formula and constant addresses are recorded in [the VBRBC pixel-pass report](https://github.com/metastigma-translations/VBRBC/blob/main/inputs/reports/face_knot_pixel_pass_2026-12-29.md). The report is based on EXE SHA-256 `b00c052b5a68b5aae679e635230d7884d3ce7a947afdb32c2ecd0e3331b8e469`.

**Supersedes:** the earlier single-condition shorthand in the 13-knot section. The neutral semantic boundary remains unchanged: this is a shared 13-knot contour/coordinate and colour-control pass; no eye/mouth/eyelid label is established.

**Next P2b work:** reverse the remaining mode/edge clamps and the exact mapping from `knot_value` plus `channel_scalar` to selected endpoint indices/weights in the nine-DWORD mode row; then validate a predicted DIB pixel-for-pixel against the native helper. After that, trace a selected Bastion/fingerprint state through Act28 cadence. P2b remains open until a synchronized animated HD portrait transition is demonstrated.


## 2026-12-29 follow-up — nine RGB controls are routed by pixel class

The 9-DWORD mode row at `0x142F94CB0` is not one flat nine-stop palette. The disassembly uses its offsets in three distinct routes:

| Row indices | Native route | Confirmed use |
|---|---|---|
| 0–4 | Main luminance route | Four adjacent endpoint pairs for a five-control intensity ramp |
| 5–6 | Green-dominant route | Separate first-stage interpolation between two packed controls |
| 7–8 | Blue-dominant route | Separate transform route; it uses both controls but includes additional channel/spatial math not yet fully reduced |

The source pixel channels are extracted as `R=(pixel>>16)&255`, `G=(pixel>>8)&255`, `B=pixel&255`. The independent scalar used in these paths is `L=0.3R+0.6G+0.1B`.

### Main 0–4 luminance ramp

When execution reaches the shared ramp sub-branches, the selected pair and normalized parameter are:

| Scalar interval | Endpoint pair | Parameter before clamp |
|---|---|---|
| `L < 67` | `row[0] → row[1]` | `(L - 14) * 0.01887` |
| `67 <= L < 146` | `row[1] → row[2]` | `(L - 67) / 79` |
| `146 <= L < 209` | `row[2] → row[3]` | `(L - 146) / 63` |
| `L >= 209` | `row[3] → row[4]` | `(L - 209) / 25` |

Each branch clamps its parameter to `[0,1]`, then blends each RGB byte independently as `A*(1-w)+B*w` with integer conversion. The first interval uses the executable's literal multiplier `0.01887`; do not silently replace it with exact `1/53`.

These endpoint pairs are established by the saved row pointers and the loads at the common interpolation block around VA `0x142794D09`. There are still mode/edge gates which decide whether a pixel reaches a given ramp branch; the table above describes the selected ramp once that branch is entered, not an unconditional per-pixel rule.

### Green/blue routing for the lower image portion

The outer scan coordinate is compared with 127 before channel-dominance dispatch:

- `scan <= 127`: bypass the green/blue dominance classifier and continue to the contour path.
- `scan > 127`: test the source RGB channel relationships.

The green route (row entries 5 and 6) is entered when either:
- `G > R + 4` and `G > B + 3`; or
- `mode != 1`, `G > R + 3`, and `G >= B - 2`.

Its first-stage parameter is `wG = clamp((L - 27) / Dg, 0, 1)`, where `Dg=37` for mode 1 and `Dg=65` for the other modes. The code reads packed DWORDs at row offsets `+0x14` and `+0x18` (entries 5 and 6) and blends their RGB components with this parameter. This is a confirmed first stage; additional colour shaping later in the same branch is not yet fully documented.

If the green route is not selected, the blue route (row entries 7 and 8) is entered when both `B > G + 5` and `B >= R + 3`. Its initial normalized scalar is `wB = clamp((L - 25) / Db, 0, 1)`, with `Db=60` for mode 1 and `Db=34` for other modes. The branch reads entries 7 and 8 and applies additional affine RGB and spatial calculations. Do not reduce this branch to a simple linear interpolation yet; its full output equation remains open.

If neither channel-dominance route is selected in this lower portion, the helper skips the contour path for `scan >= 141`; otherwise it continues through the knot contour and subsequent mode/edge filters.

### Why modes 4 and 5 are sparse

The raw mode-4 row has nonzero values only at indices 1,3,5,7; mode 5 only at 0,2,4,6,8. The branch routing above explains why all nine slots must be retained and why the row cannot be treated as a conventional nine-stop gradient. The opposite parity of the sparse rows is consistent with the separate pair slots being used by branch-specific interpolation. Do not infer named artistic roles from this pattern alone.

**Still open:** the complete output equation for the blue branch (entries 7/8), the later shaping stage after the green 5/6 interpolation, and the remaining per-mode geometry/edge guards. The next verification target remains a deterministic DIB comparison against the native helper for one known fingerprint. P2b remains open.


## 2026-12-29 follow-up — secondary colour routes reduced further

### Green route: two-stage output

After the scan/channel dispatch described above, the green route first interpolates entries 5 and 6:
- Dg = 37 if mode == 1, otherwise 65.
- wG = clamp((L - 27) / Dg, 0, 1).
- C56 = lerp(RGB(row[5]), RGB(row[6]), wG).

It then applies a second mix toward a fixed low-level colour:
- wG2 = clamp((L - 9) / 29, 0, 1).
- Cout = lerp((29, 21, 33), C56, wG2).

The register sequence independently computes all three bytes and adds 0.5 before truncating to integer. Mode 0 has additional scan/cross geometry checks before the first interpolation; the equations above describe the common green-route colour math after that gate.

### Blue route: entry-7 normalization and entry-8 spatial assist

For the blue route, let C7 be RGB(row[7]). The code first constructs an affine-adjusted version:
- C7_affine = round(0.41*C7 + (16.52, 11.8, 16.52)).
- Db = 60 if mode == 1, otherwise 34.
- wB = clamp((L - 25) / Db, 0, 1).
- C7_stage = lerp(C7_affine, C7, wB).

It then computes a separate spatial selector using the same canonical coordinates:
- s = abs(cross + 0.29*scan - 66), if cross < 72.
- s = abs(cross - 0.29*scan - 77), otherwise.

When s < 1.9, the code performs an additional fixed blend of the intermediate result with RGB(row[8]): 14% of the current intermediate value plus 86% of entry 8, channel by channel. For s >= 1.9, execution takes a different continuation; that branch's full resulting equation is not yet reduced.

The blue-route constants are loaded from .rdata at 0x142F52990 (0.41), 0x142F53300 (16.52), 0x142F53308 (11.8), 0x142F53310 (-25), 0x142F53190 (0.14), and 0x142F52DA8 (0.86). The entry-8 spatial selector uses 0.29, -66, -77, 72 and 1.9 from the neighbouring constant pool.

This reduces substantial parts of both secondary routes but does not close every exit branch or the final DIB comparison. The neutral semantic rule still applies: these are pixel-class-dependent colour transforms, not yet identified facial features.


## 2026-12-29 follow-up — resolved blue continuation and mode-0 green special patch

### Blue route: both spatial outcomes

The continuation for the blue branch is now reduced. After the entry-7 affine stage and the weight wB described above, the code evaluates:

- s = abs(cross + 0.29*scan - 66), when cross < 72;
- s = abs(cross - 0.29*scan - 77), otherwise.

It chooses exactly one of two final colour paths:

1. If s < 1.9: output = 0.14*C7_stage + 0.86*RGB(row[8]).
2. If s >= 1.9: let wB2 = clamp((L - 9) / 23, 0, 1); output = lerp((23,15,24), C7_stage, wB2).

The equality case s == 1.9 takes the second path. The byte calculations add 0.5 before truncation. This closes the blue branch's previously unknown s >= 1.9 continuation.

### Mode-0 green route: lower-region geometric special patch

Mode 0 adds a geometric override before its normal entries-5/6 interpolation. The special area is entered only when all three tests hold:
- scan > 156;
- 40 < cross < 79.

Inside that area it calculates:
- g = abs(cross - 62) + 1.45*abs(scan - 166).

When g < 6.8, it does not use the normal green pair for that pixel. Instead:
- g > 5.1: output fixed RGB (54,29,32), packed value 0x00361D20;
- g < 2.2: output fixed RGB (255,237,158), packed value 0x00FFED9E;
- 2.2 <= g <= 5.1: output RGB(row[8]).

The threshold comparisons are strict at 6.8, 5.1 and 2.2 as stated above; equality at 2.2 uses row[8], and equality at 5.1 also uses row[8]. If the outer region condition fails or g >= 6.8, execution falls through to the regular green route.

This is a mode-0-only pixel override, not a general label for a facial feature. P2b still needs native DIB comparison and Act28 time/state correlation.


## CI execution record — 2026-12-29

The workflow was updated to retain manual dispatch and also run on pushes affecting the forensic tools, input executable/portrait corpus, or the workflow itself (commit `b450f979d239c169be36cbe5556cdfe52d0c2be9`).

The resulting push run is `52582142283`:
- workflow conclusion: `failure`;
- job `162701531968`: completed after approximately 6 seconds;
- GitHub job metadata reports `runner_id=0`, empty runner name and `steps=[]`;
- the connector returned no step summaries, logs or artifacts.

Therefore the job failed before an executable runner/step sequence was recorded. No self-test or extraction step result is available, so this run is **not** a code-level test failure and is **not** a CI PASS. The exact platform-side startup reason was not exposed by the available job metadata/log endpoint. Preserve this distinction until a run with actual steps completes.


## Partial executable reference model — 2026-12-29

VBRBC now contains `inputs/tools/face_pixel_reference.py`, a dependency-free Python reference module for the equations whose control/data flow has been recovered:

- centered canonical 144×173 scan/cross coordinates and the mode-dependent transverse warp;
- exact 13-knot per-mode scan scales, principal band, positive extension and intermediate knot scalar;
- the main five-control luminance ramp;
- lower-image route classification, green two-stage interpolation, mode-0 lower-region patch, and both blue spatial outcomes;
- low-24-bit RGB unpacking and the EXE-style positive-channel +0.5/truncate rounding.

The module is intentionally **partial**. It does not claim a complete final-pixel renderer: the remaining shared mode/edge guards and the full composition/ordering of the global knot passes are not yet integrated. It is not yet validated against the helper's native output DIB.

Local validation performed against the authored file:
- `python -m py_compile face_pixel_reference.py` — passed.
- `python face_pixel_reference.py --self-test` — passed, including synthetic coordinate, mode-threshold, contour-boundary, RGB-ramp, green/blue routing and special-patch assertions.

Workflow `.github/workflows/portrait-forensics.yml` now runs both checks. The push-triggered run for workflow-update commit `d2ae4f31399a7c02a25d62d81ee4fd4a05499588` was created as run `52583041438` and was queued at the last status check; no CI result is claimed yet.

**Next gate:** add the remaining common guards without guessing, then expose a single-fingerprint native DIB capture/fixture and compare the reference implementation pixel-for-pixel. Only after that should it be adapted into the runtime renderer. Act28 expression timing remains a separate end-to-end acceptance gate.


### Post-knot high-luminance preserve branch — 2026-12-29

The shared pass has an additional strict bypass before the mode-specific lower-region dispatch. With source channels extracted as R/G/B, it preserves the original pixel when both conditions are true:

- `L = 0.3R + 0.6G + 0.1B > 241`;
- `R - B < 19`.

The branch jumps to the original-pixel write path, where RGB is retained and output alpha is forced to 0xFF. Equality at L=241 or R-B=19 does not trigger this bypass.

The partial reference module now exposes `high_luma_preserve()` and includes strict-boundary tests for both comparisons. This is a confirmed shared guard, not a facial-part label. Other mode/edge filters remain open.


## CI follow-up — run attempts and runner assignment — 2026-12-29

After the partial reference module was added to the workflow, push run `52583041438` was retried once (attempt 2). Both attempt 1 and attempt 2 concluded failure with:
- `runner_id=0`;
- empty `runner_name`;
- `steps=[]`;
- no artifacts, and the available log-download endpoint returned BlobNotFound.

A subsequent push run `52583408783` for the high-luminance guard update also concluded failure with the same runner/steps metadata. Thus none of the GitHub-hosted test steps ran in these attempts. The exact platform-side reason is not available in the returned metadata; do not infer a billing, permission, quota or YAML cause from this evidence. Local `py_compile` and reference self-test remain separate, successful checks. CI PASS is still **not** established.


## Direct-disassembly correction — ordered knot gate and branch context — 2026-12-29

A fresh register/data-flow trace of the exact pixel loop corrects several interim statements in this report and in the partial model. This section supersedes earlier contradictory notes.

### 13-knot loop entry gate

The native branch at VAs `0x142793D78`–`0x142794110` enters the 13-knot table only when all three conditions hold:

- `scan > 21.0`;
- `mode != 1`;
- `cross > 32.0`.

The code constructs the skip flag as NOT(`scan>21 && mode!=1`), ORs it with the `cross<=32` test, and branches around the knot loop when true. The earlier `scan<21` wording was reversed and is incorrect.

The per-pixel default intermediate scalar is `2*scan + 117` (initialized before the 13-entry loop). The loop visits entries in ascending table order, and each accepted knot overwrites that scalar. Therefore the final value is from the **last matching knot**; when none matches, the default survives. The knots are not accumulated or averaged.

### Positive-side knot extension

The one-sided extension is exactly:
- principal upper edge: `d > 4.1*(1-t)`;
- `v2 > 13` (strict);
- `d <= 6.8*(1-t)` (inclusive).

Its intermediate scalar is `165 + 18*(1-t)`. The earlier `13*(1-t)` upper bound is incorrect; 13 is the strict `v2` threshold, while 6.8 is the extension multiplier.

### Mode-0 special geometry/color override

The override is independent of the green-dominant classifier. It is entered only for mode 0, with:
- `scan > 156`;
- `40 < cross < 79` (both strict).

It evaluates `g = abs(cross-62) + 1.45*abs(scan-166)`. If `g <= 6.8`, the result is:
- `g > 5.1`: fixed RGB (54,29,32);
- else `g < 2.2`: fixed RGB (255,237,158);
- otherwise mode-row entry 8.

The earlier cross upper bound 85 was a register/branch misattribution; 85 belongs to a different guard. It is **79**, confirmed by the mode-0 branch at VA `0x142793EFB` comparing the canonical cross coordinate against constant VA `0x142F53438`.

### Blue affine-offset branch context

The blue helper's affine colour stage adds the live value in XMM13 to each channel:
`int(0.41*C7 + channel_offset + XMM13)`, using `CVTTSD2SI` truncation. The affine stage does not clamp the resulting integer to 0..255.

XMM13 is not universally equal to the computed transverse warp:
- the direct edge entry into the helper retains the initialized value 0.5;
- the path which has executed the knot-coordinate setup replaces it with the computed warped transverse coordinate.

The helper therefore has two upstream entry contexts. The partial reference function now takes `affine_offset` explicitly rather than assuming it can always reconstruct XMM13 from (scan,cross,mode). The canonical `cross` remains a separate input for the blue branch's spatial selector.

### Reference implementation update

VBRBC `inputs/tools/face_pixel_reference.py` now:
- uses the corrected `scan>21` knot gate;
- exposes last-match-wins sequence semantics and the default scalar;
- uses the 6.8 extension bound;
- restores the mode-0 patch's verified `40<cross<79` gate and keeps it separate from green dominance;
- takes the blue affine XMM13 value as an explicit input and models the native truncation without a synthetic byte clamp.

The module remains partial. Its file has been updated and its 58 synthetic assertions are authored, but the latest source has not yet been executed locally from the GitHub copy because the available CI runner has repeatedly failed before allocating a runner. Do not treat authored assertion count as a test pass. There is still no pixel-for-pixel native DIB comparison.



### Blue branch final mix orientation and affine conversion

The `s >= 1.9` blue continuation computes `w = clamp((L-9)/23,0,1)` and blends the stage colour **toward** the constant RGB baseline:
`output = stage*(1-w) + (21,15,24)*w`.
Thus low L keeps the entry-7 affine stage; high L approaches (21,15,24). The earlier partial reference draft had this interpolation direction reversed and is now corrected. The `s < 1.9` path remains `0.14*stage + 0.86*row[8]`.

The same helper's affine input is the live XMM13 value, not always a recomputed coordinate. The reference signature now accepts that value explicitly, and the affine channel conversion matches `CVTTSD2SI` truncation without imposing an extra 0..255 clamp.



### Mode-0 patch placement within the green-dominant branch

Control-flow reconstruction of VAs `0x142793EAE`–`0x142793EFB` corrects the placement note above: the mode-0 geometry/color override is **nested inside the green-dominant route**, after the green-vs-red/blue channel comparisons succeed. It is not a free-standing per-pixel override for every channel class.

The green route condition is:
- `(G > R+4 && G > B+3)`, or
- `(mode != 1 && G > R+3 && G >= B-2)`.

Only after this dispatch does the helper load row entries 5/6 and, for mode 0, test `scan>156 && 40<cross<79` and the local metric. The reference model now calls `mode0_green_patch()` from `green_route()`; it no longer exposes this as an independent top-level route.



## Post-knot shared colour gates — direct branch reconstruction — 2026-12-29

The previously open block at VAs `0x142794619`–`0x142794785` is now reduced to explicit predicates. These execute after the separate green/blue dominance routes and after the high-luminance original-pixel check at `0x1427945F0`. They are not facial-part masks.

Let `S=scan`, `X=cross`, and source channels `R,G,B`, with `L=0.3R+0.6G+0.1B`.

### Modes 0, 2, 3, 4 and 5

The initial allow flag is true. The code short-circuits around its conditional B<23 reset when any of these is true:

- `S < 56`;
- `X < 25 && S < 87`;
- `S < 76 && (L < 95 || (B < 37 && G-B >= 19) || (S < 67 && X > 118))`.

If no short-circuit applies, then for `S < 94 && X > 125` the allow flag becomes `B < 23`; otherwise it remains true.

A lower-right rescue ORs the allow flag back to true when all conditions hold:
- `S < 138`;
- `X > 110`;
- `X + 0.22*S > 156`;
- `S < 93`;
- `B < 33`.

There is a separate preserve-original island, evaluated before the final allow test:
- `65 < S < 89`;
- `123 < X < 133`;
- original 24-bit RGB DWORD `>= 0x00470000` (equivalent to R>=71 for a 24-bit RGB word);
- `0.75*R > G`.

If this island matches, the source pixel is copied. Otherwise, a false allow flag copies the source; a true flag continues to the shared RGB-control transform.

### Mode 1

Mode 1 bypasses the previous predicate chain and has its own guard:

1. If `S < 64`, continue to the main luminance-control path.
2. Else, if `S < 85` and either `X < 26` or `X > 108`, continue to the main path.
3. Else, if `S < 85`, `G-B >= 18` and `R-G < (G-B)+12`, continue to the main path.
4. Otherwise, preserve the original pixel when any of these is true:
   - `S >= 135`;
   - `39 <= X <= 111` (inclusive);
   - `R <= G`;
   - `G <= B`;
   - `L >= 105`.
5. Only pixels that survive all five late preserve tests continue to the main luminance-control path.

### Reference coverage

`inputs/tools/face_pixel_reference.py` now exposes:
- `shared_color_branch_passes()` for modes 0/2/3/4/5;
- `mode1_color_branch_passes()` for the separate mode-1 path.

The functions describe the gate only; they do not choose a full image output on their own. Local validation on the synchronized working copy passed `py_compile` and the synthetic self-test with 79 assertions. GitHub Actions run `52587980294` was queued at the last status check, so no CI result is claimed here.

**Still open:** the complete mode-specific coordinate interpolation route before these gates (including the alternate `0x142794790` path), the remainder of the blue-helper output composition, and a native DIB capture/fixture. P2b remains open until a reference renderer matches native output and the Act28 expression transition is verified end-to-end.



## Native DIB capture point for differential validation — 2026-12-29

The pixel loop's output surface can be identified directly from the store sequence, giving a concrete capture target for a Windows debugger or instrumentation hook.

### Surface layout and write formula

- The DIB pixel base is loaded from the render object field at `[object+0x18]` and saved in the current helper stack frame at `[rsp+0x208]` (setup at VA `0x142793B7B`–`0x142793B8F`).
- The outer row index is converted into a byte offset as `row_index * 0x600` (VA `0x142793DD5`–`0x142793DE5`).
- Thus the row pointer is `base + row_index*0x600`.
- Each pixel is written as a 32-bit DWORD at `row_pointer + 4*column_index` (VA `0x142793E00`–`0x142793E06`).
- The high alpha byte is forced to `0xFF` immediately before the store.
- `0x600` bytes is a 384-pixel BGRA32 row pitch. The actual loop column count is held in `ebp`; the outer row count is saved at `[rsp+0x230]`.

The stride is confirmed by the instruction sequence `lea r15,[rcx+2*rcx]` followed by `shl r15,9`, i.e. `row_index*3*512 = row_index*1536 = row_index*0x600`.

### Recommended capture point

Set a breakpoint at the helper's call to `GDI32!SetStretchBltMode(hdc,4)`, VA `0x14279514A` (RVA `0x0279514A`). This call occurs after the nested row/column pixel-writing loops and before the final HALFTONE/StretchBlt transfer. At that breakpoint, in the same helper stack frame, inspect:

- `[rsp+0x208]`: DIB pixel base pointer;
- `[rsp+0x230]`: row count;
- `ebp`: column count (loop bound retained from the helper's column dimension).

Dump `row_count * 0x600` bytes from the base pointer. The valid pixel data in each row occupies the first `column_count * 4` bytes; the remainder is row padding if column_count is less than 384. Interpret each DWORD as `0xFFRRGGBB` (little-endian memory byte order BGRA).

**Validation boundary:** this is a statically derived capture recipe, not a captured fixture. A native Windows run/debugger is still required to obtain the bytes. The dump must be associated with the selected fingerprint/ordinal, mode, source bitmap identity, and the dimensions/counts observed at the breakpoint; do not compare unrelated frames or a final HALFTONE-scaled window capture as if it were the internal DIB.

The first differential test should compare the reference implementation's candidate output against the captured DIB at identical row/column coordinates, reporting exact-match count, per-channel absolute error, maximum error, and first differing pixel. Only then should the remaining route composition be ported.



## Alternate ramp entry and final XMM13 reset — direct disassembly correction — 2026-12-29

A closer instruction trace of `0x142794540`–`0x14279488D` and the XMM13 assignments corrects two important model details. This section supersedes earlier statements about a variable output offset and the mode-1 scan threshold.

### Alternate route at VA 0x142794790

The branch to the alternate ramp is selected when any of these predicates is true:

1. `G < B` (strict unsigned channel comparison);
2. `scan < 16 && L < 40`;
3. `clamp(0.2*(cross-32),0,1) * clamp(0.22*(0.29*scan-scan),0,1) > 0`.

The third expression is preserved as emitted by the SIMD setup. For normal raster coordinates `scan >= 0`, its second factor is `clamp(-0.1562*scan,0,1)=0`; therefore it cannot select this route in the ordinary positive scan domain. In practice the active selectors are `G<B` or `scan<16 && L<40`.

This route does **not** select another color palette. It enters the same five-control luminance ramp at VA `0x142794D09`:
- `L<67`: row 0→1 with `clamp((L-14)*0.01887)`;
- `67<=L<146`: row 1→2 with `clamp((L-67)/79)`;
- `146<=L<209`: row 2→3 with `clamp((L-146)/63)`;
- `L>=209`: row 3→4 with `clamp((L-209)/25)`.

### XMM13 lifecycle: geometry value is reset before RGB output

The earlier interpretation that the warped transverse coordinate survives into final RGB conversion was incorrect. The actual register lifecycle is:

- XMM13 is initialized to 0.5 in the per-pixel setup.
- When the 13-knot path is entered, VA `0x14279410F`–`0x142794130` assigns the computed warped transverse coordinate to XMM13. This value is used by the knot/contour math.
- At VA `0x14279457B`, after the ordered knot loop and before alternate/main color routing, EXE unconditionally reloads XMM13 with the constant 0.5.
- No later assignment to XMM13 occurs before the final RGB-channel blend/store sequence.

Therefore all final output blends use the same fixed conversion:
`channel_out = CVTTSD2SI(channel_a*(1-w) + channel_b*w + 0.5)`.
The 0.41 entry-7 affine stage in the blue branch likewise adds the fixed 0.5, not the warped coordinate. The model's previous per-route affine-offset parameter was removed.

### Mode-1 branch threshold correction

The mode-1 dispatch at VA `0x14279482F` compares scan with 76, not 64:
- `scan < 76` goes directly to the ordinary luminance ramp route.
- At `scan >= 76`, the additional scan<85 / cross<26 or cross>108 / channel-difference exceptions can send the pixel to the ramp.
- Otherwise the later preserve-original tests apply (scan>=135, cross in [39,111], R<=G, G<=B, or L>=105).

The former scan<64 shorthand was a misread and is superseded.

### Reference module

VBRBC `inputs/tools/face_pixel_reference.py` now models:
- the alternate ramp selector and its literal SIMD product term;
- the fixed XMM13=0.5 for all output RGB blends;
- the exact mode-1 scan threshold of 76;
- the same five-control ramp for the alternate path.

Local synchronized-copy validation: `py_compile` and the synthetic self-test pass with 85 assertions. This is still not a native DIB comparison; P2b remains open until the capture recipe above yields a fixture and the reference output matches it pixel-for-pixel.



## Latest workflow attempt — 2026-12-29

The push triggered by the reference update produced run [52589782653](https://github.com/metastigma-translations/VBRBC/actions/runs/52589782653). It ended with workflow conclusion `failure`; job `162727984190` reports `runner_id=0`, empty runner name and `steps=[]`. No test step ran. This is the same pre-runner failure pattern as the earlier attempts, not evidence that the source self-tests failed. The exact platform-side startup reason remains unavailable. Local synchronized-copy `py_compile` and the 85-assertion self-test pass; CI PASS remains unverified.



## Native DIB capture kit — 2026-12-29

The VBRBC repository now contains the Windows capture scripts and raw-DIB exporter:
- deferred WinDbg breakpoint at `VanguardGame+0x279514A` / RVA `0x0279514A`;
- dump command reads `[rsp+0x208]`, DWORD `[rsp+0x230]`, and `ebp`, then writes exactly `rows*0x600` bytes;
- Python exporter verifies row pitch/size and alpha, writes lossless PNG plus JSON/SHA metadata.

Operator instructions: [VBRBC native DIB capture guide](https://github.com/metastigma-translations/VBRBC/blob/main/inputs/reports/face_native_dib_capture_guide_2026-12-29.md). The exporter includes a synthetic self-test in the forensic workflow. The native fixture itself still has to be captured from the Windows game process.



## Capture-kit CI note — 2026-12-29

The workflow was extended to compile and self-test `inputs/tools/face_dib_capture.py`. The push run for the workflow update, [52593243795](https://github.com/metastigma-translations/VBRBC/actions/runs/52593243795), again failed before runner allocation: job 162739904237 reports `runner_id=0`, empty runner name and `steps=[]`. Therefore the exporter CI test did not execute. The equivalent local synthetic capture/export prototype passed `py_compile` and `--self-test`; this remains distinct from GitHub CI PASS and from a real Windows DIB capture.

## 2026-12-29 — Act28 static dispatcher resolves four state lanes

The Act28 handler was disassembled directly from the repository-available executable at VA `0x1426C43D0`, focusing on `0x1426C8550`–`0x1426C8C0C`. No live-process capture was required.

The parser reads four DWORD fields from parallel scratch arrays (`rsp+0x1998`, `+0x199C`, `+0x19A0`, `+0x19A4`) and selects a record family through `[rsp+0x1ADC]`:

- Family `0x140`: `field2-field0 == 0x28`, `field3-field1 == 0x30`, selector in `{0x10,0x14,0x1A,0xB0,0xB2}`. The first three selectors choose lane 0; `0xB0/0xB2` choose lane 1.
- Family `0x200`: `field2-field0 == 0x40`, `field1 == 0xB2`, and `field0` is `0x0C` or `0x1B4`. These choose lane 2 or lane 3 respectively.

The selected lane is a 48-byte record in a thread-local table whose base is resolved as `TEB-slot + 0x113220`; the active record is `base + lane*0x30`. Per-item portrait key selection prefers the item array at `rsp+0x1B10` and falls back to `rsp+0x1B00` when zero. Helper `0x1426C3410` validates that key against the 232-entry image-fingerprint table at `0x142F5D040`. The handler then updates the lane state and emits the per-item packed event at `rsp+0x1B24 + 4*item`.

**Implementation consequence:** Act28 has four independently indexed state lanes. They are not the six compressed Face pack slots. The parser's structural signatures and key-validation namespace can now be implemented as separate stages, while the relationship between each lane/event and FaceNN slot 0–5 remains open. Do not assign facial-part names to lanes based only on these selectors.

**Next static analysis:** trace the producer of the four parallel arrays and the consumers of the 48-byte lane record fields. This is the current next operation from the repository EXE; a WinDbg/native-DIB capture is reserved for later pixel-exact validation and is not being assigned to the user as the next step.


## 2026-12-29 — Act28 rectangle producer and TLS layout correction

A deeper trace of the Act28 producer and consumer supersedes the earlier description of four parallel scratch arrays.

### Producer and input packet

The record appender is VA `0x1426BA320`, called at `0x1426B73B1` and `0x1426B745E`. `RCX` is the destination object and `R8` is the current command packet. The helper decodes signed 16-bit coordinate pairs from packet DWORDs `+0x04` and `+0x1C`:

`{x1,y1,x2,y2} = {sx16([r8+4]), sy16([r8+4]), sx16([r8+1C]), sy16([r8+1C])}`

The common append path accepts only `x2-x1 == 0x28` or `0x40`, `y2-y1 == 0x30`, and packet flag condition `([r8+0x10] & 0x01800000) == 0x00800000`. It rejects appends once the existing count at object `+0x3CC` exceeds 3. Accepted entries increment that count and are written as four contiguous DWORDs at `object+0x538+index*0x10`. This is a maximum of four 16-byte rectangle-coordinate records. Coordinate units and the higher-level semantic meaning of these rectangles are not yet identified.

### Consumer is an array of structures

At `0x1426C8550`, the consumer computes `rsp+0x1998+item*0x10` and loads the four DWORD fields at `+0,+4,+8,+0xC`. The loop advances by one 16-byte record. Therefore the four offsets `rsp+0x1998/+0x199C/+0x19A0/+0x19A4` are not four independently indexed SoA arrays; they are the four fields of each AoS record. The previous “parallel arrays” wording is corrected. The record counter is object `+0x3CC`, distinct from the adjacent counter at `+0x3C8`.

### TLS layout: descriptors are separate from animation lanes

Two TLS blocks are used by this handler:

- `TEB-slot+0x1131F0) holds two 24-byte descriptor entries. The active record family selects one entry. Matching compares DWORD fields at offsets `+0,+4,+8,+0x10`; `+0x0C` can provide the candidate key and `+0x14` supplies a float for interpolation. This is a small per-family descriptor/match cache.
- `TEB-slot+0x113220) starts the distinct four-entry state table. Each state record has a 48-byte stride (`lane*0x30`). In the observed handler, offsets `+0,+4,+8,+0xC` carry clock/baseline/counter values used by the update predicates; `+0x10` stores the validated image key; `+0x18` and `+0x20` are current/target double values updated by interpolation; `+0x28` carries a mode-dependent double/qword used in the packed event output. Offset `+0x14` must not be confused with the descriptor float: the interpolation float described above is read from the separate 24-byte descriptor entry.

The per-item packed event remains at `rsp+0x1B24+4*item`. Its bit/byte fields are assembled from a lookup result, a converted value, a mode-dependent contribution and marker bit `0x01000000`; their semantic labels are not established.

**Status:** producer-side rectangle extraction and the record layout are now confirmed. Remaining static work is to trace the upstream construction/lifetime of the command packet and map the two descriptor entries and four lane-state updates to fingerprint/FaceNN transitions without guessing facial-part semantics. P2b remains open pending native pixel comparison and an end-to-end Act28-to-HD-expression transition.


## 2026-12-29 — Act28 64-byte descriptor producer and filter signatures

The complete bounded-reader body confirms that the Act28 descriptor is 64 bytes, not 32 bytes. Reader `0x1400338E0` copies 16 sequential DWORDs from input offsets `+0x90..+0xCC` into `0x1446A53E0..0x1446A541C`, at four-byte intervals. Initialization code `0x140029C1E..0x140029C36` clears four 16-byte vectors beginning at `0x1446A53E0`, `0x1446A53F0`, `0x1446A5400), and `0x1446A5410`, confirming a 64-byte region.

Resource thunk `0x14230A7C9` enters wrapper `0x140033430`. The wrapper calls GPR1 validator `0x140032A20), which separately calls GSQ1 parser `0x140032E50); it then invokes the bounded reader. The wrapper later calls GSQ1 parser again on a remaining subrange. The 16 copied DWORDs are confirmed as input-stream offsets, but their semantic membership in a GSQ1 structure is not established. Restore routine `0x1400348E0` also invokes the reader over saved bytes at `0x14480C9D0), length `0x14480CBD0`.

The Act28 filter `0x1426AD560` receives the descriptor pointer as `R9=0x1446A53E0`. It has these directly observed raw-field predicates:

- **Family 0x200 / subtype 9, broad form:** `+0x00 == 0x2C808080`; `(+0x10 & 0x01800000) == 0x01000000` and low 16 bits of `+0x10 == 0x40`; WORD `+0x08 == 0`; DWORD `+0x04 <= 0xFFFF`; high 16 bits of `+0x1C == 0x00F0`; signed low word of `+0x1C` minus DWORD `+0x04 == 0x28).
- **Family 0x200 / subtype 9, exact special signature:** DWORDs `+0x00..+0x14` are respectively `2C808080, 00D000D0, 3F39A0A0, 00D0012F, 000EA0FF, 00E000D0`; WORD `+0x18 == B0A0`; DWORD `+0x1C == 00E0012F`; WORD `+0x20 == B0FF`. This predicate reads beyond the first eight DWORDs.
- **Family 0x200 / subtype 5, computed form:** DWORD `+0x00 == 2A101010`, `+0x04 == 0`; `+0x08 < 0x141` and is 16-byte aligned; `+0x0C == 3 * (+0x08 << 14)` (32-bit arithmetic); `+0x10 == (+0x0C | +0x08)`. The branch also requires context field `[context+0x751A8] == 5` and applies time/state guards.
- A related subtype-5 fallback requires top byte `0x2A` in DWORD `+0x00`, `+0x04 == 0`, `+0x08 == 0x140`, `+0x0C == 0x00F00000`, and `+0x10 == 0x00F00140`, followed by further context/time checks.

Two separate handlers (`0x14002EA61` and `0x14002ECB2`) can replace DWORD `+0x00` from `ESI`. Immediately before the main filter call, `0x1400362E0..0x1400362F0` adds the current value at `0x144810C3C` to DWORD `+0x04` and writes back its low 16 bits. These are raw access facts only; semantic field names are not yet proven.

The exact schema of the 16 DWORDs and the relationship between these GPR1 filter signatures and the four 48-byte lane states remain open. The earlier implication that the GPR1 filter calls the rectangle appender and four-lane handler is withdrawn: these are separate call paths. P2b remains open pending native pixel comparison and one end-to-end Act28-driven HD-expression transition.


The exact schema of the 16 DWORDs, the relation between these signatures and the four 48-byte lane states, and the mapping from lanes to FaceNN slots remain open. P2b remains open pending native pixel comparison and one end-to-end Act28-driven HD-expression transition.


## 2026-12-29 — Descriptor dispatch selector, alternate writer, and hash length

The resource dispatch path confirms that GPR1 wrapper `0x140033430` is reached through external selector **7**: dispatcher `0x14230A6A0` decrements the selector, index 6 in table `0x142E577A0` resolves to thunk `0x14230A7BD`, and that thunk rearranges arguments before tail-jumping to the wrapper. This numeric selector is not a semantic animation label.

The same descriptor base `0x1446A53E0` has a second producer path, separate from GPR1:
- Initialization at `0x14002974C` registers callback `0x140029790` through `0x1400472C0`, which stores the callback pointer at `0x144A76E20`.
- Queue/pump routines `0x140048640` and `0x140049280` call this pointer with pending record `0x144A770A8` when its first DWORD is nonzero; the pending marker is then cleared.
- Callback `0x140029790` reads selector at record `+0x00`, count at `+0x04), and payload at `+0x08). It copies `count*4` bytes into `0x1446A53E0`, stores count at `0x1447EC9A8) and `0x1447EC9A4), then dispatches selector values 1..4 through a four-entry jump table. Multiple functions write the pending record; the complete producer schema is still under investigation.

The content-key helper `0x140028A50` uses `0x1447EC9A8` as a DWORD count and hashes exactly `count*4` bytes beginning at `0x1446A53E0`. Its bytewise 64-bit algorithm starts with `0x14650FB0739D0383`; each byte is XORed into the state and followed by multiplication by `0x100000001B3), then the count is XORed and the state multiplied once more. This is an FNV-prime-style custom hash with a non-standard basis, not standard FNV-1a. It probes the cache at `0x1444C1310), stride `0x38), for up to eight slots; count at entry `+0x18) and hash at `+0x20) are part of the match, alongside identity/age/active-state conditions.

The GPR1 reader separately sets count from source offset `+0xD4` into `0x1447EC9A8), while storing preceding source DWORD `+0xD0` at `0x1447EC9A4`. Therefore 64 bytes is the descriptor storage extent, not a guarantee that every hash covers all 64 bytes. Model the prefix length explicitly and keep the GPR1 and pending-callback producers separate. The maximum safe count and full semantics of the count field remain open.


## 2026-12-29 — Pending-record selector flow reaches the shared mode state machine

Callback `0x140029790` copies the pending record payload to descriptor base `0x1446A53E0`, using `record[+4]*4` bytes, and sets both current index `0x1447EC9A4` and target count `0x1447EC9A8` to `record[+4]`. Its selector DWORD at record `+0` dispatches through table `0x142B49598`:

- Selector 1 -> `0x140029808`: top-byte/flag classification and local 72-byte conversion structure; helpers `0x140048A90`, `0x140064360). This path is not semantically identified as portrait-specific.
- Selector 2 -> `0x1400299C6`: counter update from payload byte `+3), then `0x1400358C0(payload,0)`.
- Selector 3 -> `0x1400299A5`: optional descriptor diagnostic through `0x140035760), then `0x1400358C0(payload,1)`.
- Selector 4 -> `0x1400299BB`: passes payload DWORD 0 to shared mode dispatcher `0x14002E830`.

The dispatcher switches on primary mode global `0x1446B1440` (values 1–4, table at `0x142B49A60`). In mode 1, code at `0x14002E863` increments current index `0x1447EC9A4`, writes the input DWORD to descriptor base plus the old index times four, and compares the incremented index to target `0x1447EC9A8`. When the target is reached, mode is cleared and execution jumps through `0x14002EA90` to finalizer `0x140035FC0`. Because the callback sets current index and target to the same record count before selector 4, this particular mode-1 call writes one further DWORD at the next index before the completion branch; its semantic role is unknown.

Finalizer `0x140035FC0` reads descriptor DWORD 0 and the dynamic count, performs class/counter and special-case checks, and on a qualified route calls filter `0x1426AD560` at `0x1400363DF` with descriptor base in R9. The filter result then controls the accepted/common path versus subsequent special handling. This establishes a concrete conditional bridge from pending callback selector 4 through mode-1 accumulation to the Act28 filter, but not a claim that every selector/mode/finalizer call represents a face animation.

A separate caller `0x14002E190` drains a scheduled queue stored as three parallel DWORD streams at `0x1446B1520`, `0x1446B1560`, and `0x1446B15A0`, count at `0x1446B15E0`, and invokes the same mode dispatcher under a temporary guard value of 4. Keep this queue/replay structure distinct from the 16-byte Act28 rectangle records.


## 2026-12-30 — Per-entry fingerprint and rectangle records reach the Face wrapper

The data flow from the common writer helper to the Face renderer is now established.

Writer `0x1426BA320` is called from `0x1426B73B1` and `0x1426B745E`; it receives the per-entry object in `RCX) (caller passes `rbp+4`) and packed command packet in `R8`. For accepted rectangle commands it validates X span `0x28` or `0x40`, Y span `0x30), the packet flag mask `([r8+0x10] & 0x01800000) == 0x00800000), and the four-entry limit at object `+0x3CC).

For current index `i=object[+0x3CC]`, the same helper:
- writes packed descriptor metadata to `+0x690+4*i`;
- computes primary RGB555 fingerprint using `0x1426F90D0(mode=0)` and stores it at `+0x6A0+4*i`;
- stores the alternate-needed flag at `+0x6F8+4*i`, from the comparison `byte[r8+8] > byte[r8+0x10]`;
- computes mode-1/U+1 fingerprint into `+0x6B0+4*i` only when needed; otherwise duplicates the primary key;
- writes `{x1,y1,x2,y2}` as four DWORDs at `+0x538+0x10*i), then increments count `+0x3CC`.

Renderer `0x142768B00` receives the drawing context in `RCX) and this same object in `RDX). Its four direct callers are `0x1427473A2`, `0x14274C7C5`, `0x142755655`, and `0x142759E89`. It iterates the object count at `+0x3CC); for each enabled index it checks the corresponding rectangle row at `+0x538+16*i` against X/Y clip limits and the suppression bit at `render_context+0x12B4). It then calls `0x1427808D0(render_context, object, i)` with the same index.

Face wrapper `0x1427808D0` reads the alternate fingerprint from `+0x6B0+4*i`, primary fingerprint from `+0x6A0+4*i), and alternate-needed flag from `+0x6F8+4*i` (plus metadata at `+0x6C4+4*i)). It first tries loader/override helper `0x14278DD70` with the alternate key; on false, it retries with the primary key. On success it transforms coordinates with `render_context[+0x20]`, calls draw helper `0x14277AFE0`, sets `render_context[+0x2C]=1), and returns success.

This confirms the complete indexed relationship:

`0x1426BA320 writer -> indexed primary/alternate keys + matching rectangle -> 0x142768B00 consumer -> 0x1427808D0 -> 0x14278DD70 Face load/override -> 0x14277AFE0 draw`.

The same index `i` selects both the image fingerprint key and its rectangle. This is a concrete implementation bridge for the per-entry Face rendering path.

### Keep the three paths distinct

The GPR1 descriptor path ends at its filter `0x1426AD560`; no direct call to `0x1426BA320` or `0x1426C43D0` was found. The framebuffer/Act28 path is `0x1425A78F0 -> 0x1426C43D0`; at callsite `0x1425A85A6`, the caller passes framebuffer-derived scalar arguments and a stack output pointer, not the per-entry object pointer consumed by `0x142768B00`. The new Face-wrapper chain is a separate, directly proven branch. A direct runtime bridge from this per-entry draw path to the four-lane state table is still open; do not infer one from shared fingerprints alone.


## 2026-12-30 — Shared CE240 object predicate links Act28 and per-entry rendering

The helper `0x1426CE240` is now confirmed as a common structural predicate used by both the framebuffer/Act28 handler and the indexed per-entry renderer.

### Exact arguments at the callsites

Inside Act28 handler `0x1426C43D0`:
- `0x1426C56A2`: RCX = global working area `0x1432C0494`;
- `0x1426C5A96`: RCX = the same global working area `0x1432C0494`;
- `0x1426C7FBB` and `0x1426C8F47`: RCX = local stack scratch object `rsp+0x1460).

Inside per-entry renderer `0x142768C40`, call `0x142768CBE) passes the actual object from its RDX argument in RCX. Other callers include `0x142747A26` (R15 object), `0x142759EEF` (object from caller stack), and callers `0x1426AC300` / `0x1426F12BB` which pass the global working area. This broad caller set shows CE240 is a general graphics-object validator, not a portrait-only routine.

### Validator contract

CE240 checks that:
- `object[+0x9D0] != 0`;
- global enable byte `0x1694A57B3 != 0), mode byte `0x1694A579C == 1), and global flag `0x200` is clear;
- `object[+0x67C] == 0x140`;
- `object[+0x3C8] == 1` and `object[+0x3CC] == 1);
- bounds at `+0x618/+0x620/+0x61C/+0x624` have spans `0x58` and `0x12`;
- the 16-byte value at `+0x458` matches `0x142F3A5C0);
- DWORD `+0x53C == 0xB3), and `+0x538` is `0x10` or `0x108).

It then validates the 6-byte rows at `+0x790) and 24-byte records at `+0x6510), using temporary stack bitmasks, and returns a Boolean. In the inspected body it does not store through the incoming object pointer. It does not update `+0x6A0/+0x6B0` fingerprint arrays or the 48-byte Act28 lane TLS.

### Caller behavior and evidence boundary

When called from per-entry renderer `0x142768C40`, a true result enables later iteration of the same object's `+0x790` 6-byte rows; each accepted row is passed to geometry helper `0x1427BB820). That renderer received the same per-entry object that carries the indexed fingerprint arrays and rectangle records.

When called from Act28, the arguments are different instances: a handler-managed global working area at `0x1432C0494` or a local scratch object at `rsp+0x1460). Those calls gate per-item state updates or special-record geometry normalization. The handler does not pass the per-entry Face-render object at these sites.

This establishes **shared validator logic and compatible object layout**, not pointer identity or a proven copy from the Act28 object to the per-entry Face object. Because the helper also has non-Act28/non-Face-render callers, it must be treated as a general graphics predicate. The next join is to trace the writers and values of the `+0x790` and `+0x6510` lists in all three instances (global, local scratch, per-entry), then prove or reject an actual data-flow link.


## 2026-12-30 — Act28 previous-object snapshot and normalization fallback

The special family-0x140 Act28 branch contains a confirmed previous-state mechanism around the shared object predicate CE240 and normalizer CE7D0.

At handler VA `0x1426C7F80`–`0x1426C7FE8`, entry requires record fields `[rsp+0x199C] == 0xB3`, `[rsp+0x1998] == 0x108` or `0x10`, and nonzero gate byte `0x1695451F0). This gate byte is not the `VB_ANIME_FACES` flag at `0x1694A57BB`; its precise configuration name remains unknown. The candidate object is local at `rsp+0x1460`.

The handler first calls CE240 on that local object:
- **CE240 true:** imported CRT `memcpy` thunk `0x142B46710` copies `0xA110` bytes from `rsp+0x1460` to global snapshot base `0x16953B0E0`. This refreshes the saved object used by later Act28 passes.
- **CE240 false:** the handler calls CE7D0 `0x1426CE7D0` with the local object.

CE7D0 first checks that the saved global snapshot at `0x16953B0E0` itself passes CE240. It then reads baseline count at `0x16953B4A4` (snapshot offset `+0x13C4`) and baseline coordinate DWORD at `0x16953B6F8` (snapshot offset `+0x618`). Against those baseline values it processes the current local object's 24-byte records at `+0x6510`, selecting tag `+0x0C == 0x0F` and applying coordinate limits. Selected/normalized entries are assembled in temporary TLS scratch at `TEB-slot+0x10F5F0`, then copied back to the local array using imported `memmove` thunk `0x142B46720`.

The same normalizer filters/compacts the local 6-byte rows at `+0x790) in place, updates counts `+0x9D0` and `+0x3C4`, updates auxiliary value `+0x9D8), adjusts local bounds `+0x61C/+0x624` when the required span is met, and finally tail-jumps to CE240 to revalidate the transformed local object.

This confirms a real temporal state mechanism:

`current local object -> CE240`
- `true -> memcpy(0xA110) into saved global baseline`;
- `false -> CE7D0 uses previously validated baseline to filter/compact current records, then CE240 rechecks`.

The exact meaning of the selected record fields, the relationship to the 4-lane TLS state table, and the mapping to FaceNN slots remain open. The gate at `0x1695451F0` must not be mislabeled as `VB_ANIME_FACES`; that separate flag is `0x1694A57BB`. The current evidence proves temporal geometry normalization, not an end-to-end facial-expression transition.


## 2026-12-30 — Act28 Bastion ordinal directly selects the Face sentinel fingerprint

The previously identified global `0x1695451F8` is now joined end-to-end to the Face PNG key lookup.

Act28 handler `0x1426C43D0` keeps the accepted `VB_BASTION_FACE` digit in local `[rsp+0x13C]` (protocol range 0..6). At `0x1426C8C2D`, it compares this candidate against global `0x1695451F8`. It also compares the current local object with the previous Bastion snapshot at `0x169530FC0): current count `[rsp+0x1824]` must match saved count `0x169531384`, then `memcmp` compares from local object base `rsp+0x1460` against snapshot base for `0x6510 + 24*count` bytes. This is the entire object prefix through the current 24-byte record list, not only the list. Other cached state/handle fields also participate in the refresh decision.

On the refresh path at `0x1426C8EFE..0x1426C8F22`, the handler copies the full `0xA110)-byte local object to Bastion snapshot `0x169530FC0), then stores `[rsp+0x13C]` into `0x1695451F8`. This Bastion snapshot is distinct from `0x16953B0E0`, the previous-valid-object baseline used by CE7D0 for geometry normalization.

Face cast helper `0x14278F210` checks whether the incoming fingerprint equals sentinel `0xF2C60660`. On that exact value it reads `N` from `0x1695451F8` and substitutes `DWORD[0x142F5D040 + 4*N]`; the result then follows the ordinary 232-key fingerprint lookup and numbered ink-first/cast-fallback asset path. The first seven table entries independently match the decoded Face corpus:

| N | Fingerprint | Decoded source | Group |
|---:|---|---|---:|
| 0 | `F2C60660` | Face00 slot 0 | 00 |
| 1 | `B773CAF2` | Face00 slot 1 | 00 |
| 2 | `A3222765` | Face00 slot 2 | 00 |
| 3 | `59E732D1` | Face00 slot 3 | 00 |
| 4 | `CDBB4E65` | Face00 slot 4 | 00 |
| 5 | `A9224E20` | Face00 slot 5 | 00 |
| 6 | `39D1AE5A` | Face01 slot 0 | 00 |

All seven keys map to numbered asset group `floor(N/10)=0`; the ordinal is retained for the helper's per-key atlas-region calculations. The per-entry Face wrapper also incorporates the current Bastion ordinal into its cache identity at entry `+0x08), so changing N changes the cached presentation identity.

This is a direct static chain from the Act28 file-driven state into the Face image-content key and then the PNG override lookup. It proves which decoded source slot each ordinal selects. It does not yet prove the exact visual frame order or native pixel-level timing of the transition. No facial-expression names are assigned to ordinals 0..6.


## 2026-12-30 — Per-entry named fallback keys join text tags to the Face fingerprint table

A correction of adjacent function boundaries separates the named-key resolver from the geometry helper. Exact string comparisons and fallback constants belong to function `0x1427BB3C0..0x1427BB813`; the adjacent `0x1427BB820..0x1427BD627` is a different geometry/cache helper.

Parent renderer `0x142768C40..0x14276DBD6` calls the named resolver at `0x142769E71` and `0x14276AC80`. It builds a transient adapter at `rsp+0x380` with:
- `+0x00`: pointer to DWORD key array at `rsp+0x4A0`;
- `+0x08`: pointer to string-metadata records at `rsp+0x260`;
- `+0x10`: render-context/object pointer.

The resolver's `EDX) argument is an array index. It first tries `key_array[index]` through Face load helper `0x14278DD70`; on zero key or load failure, it falls back to the corresponding string record at metadata base + `index*0x18`. That record is 0x18 bytes; the low bit of its first byte selects an inline string at `+0x01) or an external string pointer at `+0x10).

Exact text comparisons and the resulting fingerprint DWORDs:

| Text tag | Fallback DWORD | Ordinal in 232-key table | Confirmed source |
|---|---:|---:|---|
| `Bastion` | `F2C60660` sentinel | dynamic 0..6 | Face00 slots 0..5 and Face01 slot 0 via Act28 ordinal |
| `Kamorge` | `86BBC2B2` | 54 | Face09 slot 0 |
| `Ione` | `E5DBF936` | 119 | Face20 slot 2 |
| `Reyna` | `A670FCF5` | 74 | Face12 slot 2 |
| `Devlin` | `7CA55E9A` | 79 | Face13 slot 1 |
| `Barlow` | `1C7D3C24` | 88 | Face14 slot 4 |

All five fixed DWORDs were checked directly against the 232-entry key table at `0x142F5D040`. A full exact RGB555 FNV-1a scan of all 300 decoded FaceNN slots now maps Kamorge 54 -> Face09 slot0, Reyna 74 -> Face12 slot2, Devlin 79 -> Face13 slot1, Barlow 88 -> Face14 slot4, and Ione 119 -> Face20 slot2.

Bastion's string fallback deliberately emits sentinel `0xF2C60660`; cast helper `0x14278F210` reads current Act28 global `0x1695451F8` and substitutes the selected table key. Thus the literal Bastion fallback connects the text-tag path to the live Act28 ordinal state.

The per-entry parent separately calls `0x1427BB820` at seven sites with `R9D=0..6), plus at `0x14276BB0F`. This is not the named resolver: that helper processes geometry/cache information. The 6-byte object rows at `+0x790` are also separate from the resolver's transient 0x18-stride string-metadata records. This distinction corrects the earlier address attribution; the string comparisons are at `0x1427BB3C0), not `0x1427BB820`.

The exact name-to-key fallback mapping and Bastion's dynamic key path are established. The four unresolved source mappings and the exact frame ordering of the selected key to visible draw remain open.


## 2026-12-30 — Name-fallback keys also resolve to HD atlas profile coordinates

The five fixed fallback keys have exact 232-table ordinals and corresponding transform-table records. For the per-key cast/ink atlas, the same ordinal selects:
`group=floor(N/10)`, `column=N%5`, `row=floor((N%20)/5)`.

| Name | Ordinal | Asset group | Atlas cell | Mode | Special handler |
|---|---:|---:|---:|---:|---|
| Kamorge | 54 | 05 | (4,2) | 0 | `0x142791092` |
| Reyna | 74 | 07 | (4,2) | 1 | shared |
| Devlin | 79 | 07 | (4,3) | 3 | shared |
| Barlow | 88 | 08 | (3,1) | 3 | shared |
| Ione | 119 | 11 | (4,3) | 2 | shared |

“Shared” is the normal transform continuation, not a bypass of the 28-byte/40-byte profile tables. These group/cell coordinates refer to the Remade HD cast/ink atlas; they are not FaceNN source-pack slots. The exact FaceNN source slots are now independently confirmed by the full-corpus RGB555 hash scan: Kamorge Face09/0, Reyna Face12/2, Devlin Face13/1, Barlow Face14/4, Ione Face20/2.


## 2026-12-30 — Complete named fallback fingerprints matched to FaceNN slots

The full original corpus was checked rather than inferring source slots from transform ordinals. All 50 FaceNN packs were fetched from VBRBC, six payloads per pack were decoded using the recovered 0x00078005 codec, and the engine's 32-bit FNV-1a key was recomputed over each exact 36x44 RGB555 crop. All 300 decoded slots were inspected; compressed-block FNV64 hashes were not used.

| Name tag | Fingerprint | Table ordinal | Exact FaceNN source |
|---|---:|---:|---|
| Bastion N0 | `F2C60660` | dynamic 0 | Face00 slot 0 |
| Bastion N1 | `B773CAF2` | dynamic 1 | Face00 slot 1 |
| Bastion N2 | `A3222765` | dynamic 2 | Face00 slot 2 |
| Bastion N3 | `59E732D1` | dynamic 3 | Face00 slot 3 |
| Bastion N4 | `CDBB4E65` | dynamic 4 | Face00 slot 4 |
| Bastion N5 | `A9224E20` | dynamic 5 | Face00 slot 5 |
| Bastion N6 | `39D1AE5A` | dynamic 6 | Face01 slot 0 |
| Kamorge | `86BBC2B2` | 54 | Face09 slot 0 |
| Reyna | `A670FCF5` | 74 | Face12 slot 2 |
| Devlin | `7CA55E9A` | 79 | Face13 slot 1 |
| Barlow | `1C7D3C24` | 88 | Face14 slot 4 |
| Ione | `E5DBF936` | 119 | Face20 slot 2 |

Each fixed name fallback has exactly one source-slot match in the 300 decoded blocks. The seven Bastion matches independently reproduce its previously confirmed slot sequence; Kamorge independently reproduces special-transform ordinal 54 -> Face09 slot0. The source matches therefore close the four remaining name-to-source mappings.

The corresponding HD cast/ink atlas placements remain separate from FaceNN source IDs:
- Kamorge: group05, cell (4,2), mode0;
- Reyna: group07, cell (4,2), mode1;
- Devlin: group07, cell (4,3), mode3;
- Barlow: group08, cell (3,1), mode3;
- Ione: group11, cell (4,3), mode2.

A reproducible tool was added at VBRBC `inputs/tools/face_fingerprint_slot_map.py`; it checks the exact EXE SHA and emits all 232 table-to-source matches as `face_fingerprint_slot_map.json`. Its local syntax/self-test passes. The accompanying GitHub Actions run 23 (ID `52620543270`) failed before runner allocation (`runner_id=0`, empty runner name, `steps=[]`), so no CI artifact was produced in that attempt. The direct full-corpus binary analysis above was completed independently in this session and saved as `inputs/reports/face_named_fallback_source_map_2026-12-30.json`.

These mappings prove pixel-content identity, not semantic expression names. The source slots remain numbered; do not assign blink/lip/emotion labels without further evidence.


## 2026-12-30 — Bastion ordinal is part of the Face cache identity

The per-entry Face wrapper samples the dynamic Bastion ordinal at multiple points:

- At `0x14278E846`, it reads `0x1695451F8` before scanning 0x38-byte cache entries. Each candidate entry's DWORD `+0x08` must match this ordinal in addition to the other key/size/flag comparisons.
- On a cache miss, the wrapper calls `0x14278F210`; sentinel `0xF2C60660` is replaced there using a fresh read of `0x1695451F8`.
- After successful loading, `0x14278E9AF` reads the global ordinal again and writes it to the selected cache entry `+0x08`.
- A subsequent read at `0x14278EA08) is folded into the later 64-bit identity mixing sequence at `0x14278EB01..0x14278EB55).

This establishes cache invalidation/rekey by Bastion ordinal: a Face presentation cached for N cannot be treated as the same entry for a different N. It also confirms that the resolver uses the current global value, not just a filename/asset-group key.

The exact update-to-draw frame timing is still open. Static callsite evidence does not yet establish whether Act28's global write at `0x1426C8F22` precedes the next Face-wrapper invocation in the same frame or is observed in the following frame. The actual wrapper samples the ordinal before cache search, again during sentinel substitution, and after load; this is strong state-coupling evidence but not a native frame-order capture.
