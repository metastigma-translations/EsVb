# Alternate ENG LZSS resource set — text-bank audit (2026-12-11)

## Scope and input

This checkpoint analyzes the user-supplied `LZSS_FILES.7z` archive, not the Japanese disc archive previously inspected. Do not mix these hashes, compression registrations, or text conclusions with the Japanese EPICA.BIN build.

The archive contains 13 matching compressed/decompressed resource pairs:

`0482, 0492, 0494, 0499, 0500, 0506, 0513, 0514, 0521, 0523, 0525, 0562, 0586`.

The supplied `.dec` files are used as independent byte-for-byte reference outputs. The archive also contains TIM assets and a decompressor executable; those are not needed for the format checks below.

## Confirmed: existing LZSS decoder reproduces all 13 reference outputs

The current EPICA LZSS decoder (LSB-first flags, 1024-byte zero-initialized dictionary, initial write cursor 0x3BE) reproduces every supplied `.dec` file exactly when the output size is read from the decompressed resource header:

- LE32 at decompressed offset 0x00 is 0x28 (the outer directory byte count).
- LE32 at decompressed offset 0x24 is the final outer segment boundary and equals the exact decompressed file size.
- Therefore the additional size rule required by this family is effectively `u32@0x24`; this is not a new LZSS codec.

For IDs 0494 and 0506, one final 0x00 byte remains after decoding the declared output size. Preserve it as a compressed-resource tail rather than feeding it to the LZSS token decoder. The other 11 streams are consumed exactly.

| ID | LZSS bytes | Decoded bytes | LE32 +0x24 | Text records | LZSS SHA-256 | DEC SHA-256 |
|---:|---:|---:|---:|---:|---|---|
| 482 | 173,848 | 202,192 | 0x315D0 | 21 | b4c58b37ceb5e3781b24f5308a4d23494cec50bb554fa7252bcebd408218c0f4 | c3c19b4b097ae183a4c26e6f99572ef00b81af2587f182a79c880aad5ed18df1 |
| 492 | 183,574 | 261,540 | 0x3FDA4 | 29 | 9f1b8e0e0e747970d4401594e00db92c1ce30c5453da311e1235c41660595414 | e6c6efa15073d0095268377830c0e1acbb2929cbd72ace013a1e315a3281f921 |
| 494 | 192,418 | 272,424 | 0x42828 | 40 | 346f1ec6075713a9bde1a554d33df3a01858ac3e402511c613e1126b17c2d071 | 953c000ab93922c22f1e2aff5bd9d30261158e4c66c231aab9d9b5bf1c8da37c |
| 499 | 173,635 | 233,188 | 0x38EE4 | 39 | 09d158a4e0dd5a33f7815ac8c3b333ccf6a619bfc007eaa7485e6b0f329dccf3 | 16632e831b650835eeaa7b3dbf466b0f81cde4a3292d63c79a7c046e8803a53f |
| 500 | 171,479 | 216,096 | 0x34C20 | 19 | 1bdf81733f000887843add77e9ae242621b3328cdb82d9b9890a4d1be7dd9ac9 | 6ac93597ba87fe9523985683397bfe76aacd5e38e8d16007c431f94baeda9242 |
| 506 | 146,883 | 191,420 | 0x2EBBC | 18 | 775c90ab9857238f49902b223f67f587bb7aef35676882a9db4de14e9765857c | e98ab68767387a6d3b5b7e2cfbaaf3161f45ae3c3c24a05b80ec274f792f4db3 |
| 513 | 217,068 | 304,100 | 0x4A3E4 | 48 | c6771caae2d610eafbddf190b7da1ab92f293015bda3129da8d1a12595b770ac | ecc8f1b13521d421e57fb59d2125acaf66c3ea394bcb15c82e6cc5d12c2ea26c |
| 514 | 199,018 | 279,492 | 0x443C4 | 24 | 63b2e415dc716b94d91d2caa275f13628b58a9a35d5b384daf48ea6aa28b8ed0 | a8a0f95294793f5e51c8ce98c077084440bc9804fb3721a2d3f7b012979e4c9c |
| 521 | 165,308 | 207,088 | 0x328F0 | 15 | 45b8bb28e4a1ad27ab8168f3ee46210c45605cdf169a6594f4c07c6b7bf62659 | e7be33937dd018fb27b8049ff8cff22e691ab250ec93b58a70d353fdefa5a727 |
| 523 | 166,680 | 219,152 | 0x35810 | 15 | d570f0889353472fd50e28e27e3c082298eed7f82f3b2b8e5996dd71bc0a61f7 | e4e7ca5bf2ca928a0c467e6ed5079aa0e9b8af527d8fde0b181187572104432e |
| 525 | 148,035 | 203,708 | 0x31BBC | 61 | 49452b90aa6b404d3916f96af3e9281216a015eb9e6905b373b14c83b714cad0 | a5e826f1a03bef081495cd307321f380b873531a0278b5cf80455048b2147ae2 |
| 562 | 180,348 | 279,124 | 0x44254 | 42 | a4de0594df3adc056e47e9a3430b2ee9eab18698cc5e6f784ef42d74c67c6418 | 1bacadbecc0462e4a6c5cdb8e776aafca41a3cbb4ab6ebc0485bd53018200510 |
| 586 | 161,430 | 201,784 | 0x31438 | 17 | 5f9ba79f077828c2e385477dc3e4bd86037971cfd3f62cf00957523f82084959 | 7ae7e445b59327e8218c4b207876f9c929e61e5ccb8d46946907debc45b57db7 |

Total: 3,071,308 decoded bytes and 388 structured text records.

## Confirmed: all 13 decoded resources use the existing nested LE32/LE16 format

Every decoded resource passes the existing `parse_nested_le32_le16_bank()` function:

1. Outer LE32 directory size is 0x28.
2. The nine LE32 boundaries are strictly increasing, start at/after 0x28, and the final boundary equals EOF. This defines eight segments.
3. Segment 0 begins with an LE16 pointer table. The first pointer equals its table byte length.
4. The LE16 pointers are strictly increasing and remain within segment 0.
5. Every record has a NUL terminator before the next record boundary.
6. Existing builder `build_nested_le32_le16_bank()` reconstructs each original `.dec` byte-for-byte. Result: **13/13 no-op rebuilds identical**, with all seven later/opaque segment payloads preserved.

ID0482 exact outer boundaries:

`0x270, 0x6F4, 0x23D4, 0x1D4EC, 0x1F10C, 0x240CC, 0x2A4E8, 0x2D450, 0x315D0`.

Its first segment is `0x270..0x6F4`, length 0x484. The initial LE16 value is 0x002A, giving 21 pointers / 21 records. It is not the BE16-prefixed or event-BE16 family.

## Why the current dumper misses the supplied set

There are two separate allowlists and one scanner assumption:

1. The current `epica_tool.py` built-in LZSS table does not register any of these 13 IDs. It therefore preserves their compressed bytes as raw, so the text parser is given LZSS data rather than the decoded nested directory.
2. The current `NESTED_RESOURCE_IDS` list contains IDs 492 and 494 from this set, but omits the other 11: 482, 499, 500, 506, 513, 514, 521, 523, 525, 562 and 586. Even if their decoded files are manually installed in the work directory, the default range command does not visit them.
3. The nested text segment records are all single-byte ASCII (all text characters are below 0x80). The Japanese scanner's CP932 run detector finds zero Japanese runs inside each first text segment. The structured parser can still read the byte strings because CP932 is ASCII-compatible, but it returns the original ASCII glyph-slot/transliteration bytes rather than a Japanese string.

For ID0482 the first record begins with the literal byte sequence `[actioh:\\nDa ladho, 0teu! Npi&hajte, _to`. Other records contain similarly readable single-byte text. These examples resemble a custom single-byte/glyph-slot text mapping; the exact glyph-to-character map has **not** been proven here. Do not automatically convert these bytes to Cyrillic or ordinary English until the font/character mapping is identified.

## Safe implementation boundary

- Add a distinct alternate/ENG resource profile for these compressed IDs, rather than silently changing the Japanese EPICA profile: the earlier Japanese EPICA.BIN input differs and does not establish that these IDs use the same compression there.
- Add a decode-size mode reading the final outer directory boundary at decompressed +0x24. Preserve the single trailing 0x00 byte for IDs 494 and 506 as a resource tail.
- Add the 11 omitted IDs to the alternate profile's nested-text processing list. Keep the existing Japanese default list unchanged unless its own source bytes independently pass validation.
- Dump raw text bytes and a byte-preserving string view. The custom one-byte glyph mapping remains an open task; do not use CP932/CP1251 substitution guesses.
- Keep insertion disabled for this set until the character mapping is understood and per-resource edit/no-op tests verify pointer updates and opaque-segment preservation.

## Next exact actions

1. Implement and test a standalone/alternate LZSS profile using the +0x24 decompressed-size field and optional one-byte 0x00 tail.
2. Wire all 13 resource IDs to the nested LE32/LE16 parser under that profile; generate JSON dumps for the 388 records.
3. Trace the font/glyph mapping used by the text bytes and establish whether the ASCII-range values are transliteration codes or direct glyph slots.
4. Only then enable edited insertion and full-container repacking for this profile.


## Follow-up checkpoint 2026-12-11 — inferred one-byte Russian text view

The 388 strings from the 13 decoded banks are not ordinary English and are not CP932 Japanese. A coherent Russian phrase pattern repeats across independent records/resources. A provisional ASCII-to-Cyrillic mapping was reconstructed from that corpus, without modifying original bytes.

Confirmed corpus-level results:
- The mapping covers every ASCII letter and digit encountered in all 388 records: the generated summary reports **0 unmapped ASCII alphanumeric characters**.
- Example ID482 record:
  - Raw: `Bz dolghz octahobits ^tix >olobope&ob noka ohi he hatbopili <olsve <ed!`
  - Readable view: `Вы должны остановить этих головорезов пока они не натворили больше бед!`
- Additional repeated phrases include `Hakoheu-to, Bave Beli_ectbo` → `Наконец-то, Ваше Величество` and `Npi&hajte, _to bc$ ^to o<y_ehie` → `Признайте, что всё это обучение`.
- All 13 original byte banks remain unmodified. Raw text and per-record hex are retained in the raw JSON dumps; the mapped JSON adds separate `text_raw` / `text_decoded` fields. The TXT output shows both forms side by side.
- The four LZSS/parser tests and four mapping tests pass: **8/8**.

Mapping status: **Inferred — high confidence from repeated Russian lexical/contextual matches; not yet confirmed against the executable's runtime glyph lookup.** The supplied TIM set includes a 168×256 4bpp atlas in `file_0007.tim`, but atlas appearance alone does not establish the byte-to-glyph table or prove every punctuation/control token. Non-mapped punctuation and bracket/control marks are deliberately preserved. This readable text is an analysis overlay, not a byte-decoding or insertion format.

The current Windows flow therefore creates both `ENG_DUMPS_RAW` and mapped `ENG_DUMPS`. Resource insertion/repacking for this profile remains disabled until the provisional mapping is correlated with the actual renderer/font lookup and tested against in-game output.

Next exact action: obtain/locate the matching ENG executable or explicit glyph-index table, correlate representative mapped codes with the glyph bitmaps in `file_0007.tim`, and record which bytes are ordinary glyphs versus control/style commands. Do not patch resource bytes before that validation.
