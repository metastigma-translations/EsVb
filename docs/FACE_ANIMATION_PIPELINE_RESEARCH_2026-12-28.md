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
