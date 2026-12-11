# Russian uppercase battle atlas draft — EPICA resource 7 — 2026-12-12

## Result

A separate **uppercase-only** Resource-7 atlas draft has been generated from the verified original ID7 payload. It contains exactly 20 Russian glyphs required by the current proposed translation:

`А В Г Д Е Ж З И К Л М Н О П Р С Т У Щ Я`

No lowercase letters and no Ё are used by this draft. This is a glyph subset for the Resource-1 ASCII sprite renderer at runtime VA `0x80081060`, not the separate SCSFONT / W_FONT text renderers.

The generated binary is `resource7_ru_uppercase_draft.bin` (26,400 bytes), SHA-256:

`35f6e496c37218c1a7a27058e6281454acc3fb85ca5d2fd5b54c0c059ae656bf`

Original decoded Resource 7:
- Size: 26,400 bytes.
- SHA-256: `f32cdcb9d0a7fe5a26557741f66faad4327255a44bfc146f2106eb4e597a2241`.

## Full text inventory boundary

The Resource-1 overlay contains 52 aligned direct MIPS JAL calls to `0x80081060`. A scan of all 703 unpacked resource payloads found those 52 call instructions only in `0001.bin`; no additional matching direct JAL or literal function-pointer word was found elsewhere.

The callsite table is maintained at `tools/font/BATTLE_ASCII_RENDERER_CALLS.csv`. The string inventory and draft replacements are in `tools/font/BATTLE_RU_TRANSLATION_DRAFT.csv`.

Confirmed dynamic inputs:
- `%s` calls at `0x8007A064` and `0x8007B97C` select from six stat-label pointers at VA `0x8009763C`: BAS, POW, DEX, AGL, DEF, WEP.
- The indirect loop at `0x8007C5E0` iterates exactly AP, TP, HP from the three-pointer array at `0x80097738`.
- Renderer `%%` emits one literal percent. The existing ID7 percent tile at codepoint `0x25` / UV `(40,184)` is preserved.
- `NOW LOADING` is a static string using this renderer. Its relationship to the battle state is not confirmed, so it remains marked as a shared/loading label rather than a battle-only caption.

All formatter tokens remain intact. Numbers are rendered at runtime, so digits 0–9 are reserved. Original visible ASCII retained in-place includes space, slash, colon, percent, digits 0–9, and Latin `ABCDEFGHIKLMNOPRSTVWXY`.

## Translation basis and unresolved wording

The Russian draft chooses the six stat abbreviations `ОСН / МОЩ / УМН / ЛВК / ЗАЩ / ОРЖ` from a Russian-language Vanguard Bandits overview. It uses `ЗОНА` for RANGE, also attested in a Russian fan guide.

Manual evidence:
- The terrain panel's `H` denotes altitude/height (shown as e.g. `4H`).
- `ST` in the character status panel means the character's stone, not Spirit.
- On the attack panel, RANGE is the distance an attack can reach and HIT is its success percentage. On the skill panel, RANGE is the area affected by the skill and ABILITY is the skill description.

Proposed wording remains unapproved:
- AP → `ОД`; HP → `ОЖ`; TP → `ТП` (retains the Japanese source acronym rather than substituting the US-release FP terminology).
- `ST:` → `КАМ:`; `LV:` / `LV` → `УР:` / `УР`.
- HIT → `ПОП`; ATTACK → `АТАКА`; RANGE → `ЗОНА`; TYPE → `ТИП`; ABILITY → `УМЕНИЕ`.
- `%2dH` → `%2dВ`, using a one-letter В suffix for height to preserve the original field width.
- NOW LOADING → `ЗАГРУЗКА`.

This is a technical translation draft, not a claim that every short form matches an approved project glossary. The translation CSV keeps each proposed wording and its evidence status separate.

## Custom one-byte map

The renderer computes UV directly from the incoming byte, so CP1251 bytes C0–FF cannot be inserted directly: they would index outside the existing two ID7 ASCII rows.

Instead, each Russian letter uses one of 20 currently unused printable ASCII IDs within `0x20–0x5F`. The map is in `tools/font/BATTLE_RU_GLYPH_MAP.csv`. It also records the CP1251 byte for editor convenience, but the game-text byte is the one-byte alias in `game_text_byte`.

20 glyphs consume 20 of the 28 unused codepoints. Eight unused slots remain: `0x51, 0x55, 0x5A–0x5F`. None of the active original ASCII characters, the `%` formatter escape, digits, slash, colon, or space is assigned to Cyrillic.

## Atlas integrity

- Exactly 20 8×8 tile cells are the write target (640-byte packed 4bpp footprint).
- 423 Resource-7 byte values differ; some 4bpp nibbles within the target cells already matched their newly drawn value.
- 718 individual 4bpp pixel nibbles differ.
- A per-pixel verification confirmed that **every nibble outside the 20 target cells is byte-identical to the source**.
- Original palette/CLUT, headers, other texture cells, the source EXE and EPICA container are not changed.
- The selected CLUT values are reused; no palette replacement is included.
- The builder is `tools/font/build_battle_ru_atlas.py`. It refuses inputs whose SHA-256 differs from the verified original decoded ID7.

The atlas has **not** been repacked into EPICA.BIN and the text bytes / renderer code have **not** been patched. This package prepares the artwork and exact single-byte map for subsequent translation integration and emulator width/appearance checks.

## Reproduction

```powershell
python tools/font/build_battle_ru_atlas.py EPICA_work/resources/0007.bin --outdir build\battle_ru_atlas
```

The builder requires Pillow and leaves the input resource untouched.

## External references

- [Vanguard Bandits USA manual](https://www.videogamemanual.com/ps1/Vanguard%20Bandits%20%28USA%29.pdf), pp. 26–27 and 36: terrain altitude, status panel stone, and attack/skill detail labels.
- [Russian Vanguard Bandits guide](https://front-mission.ru/publ/vanguard_bandits/osnovy/1-1-0-1): BAS/POW/DEX/AGL/DEF/WEP gloss and Range → «зона».
- [Russian Vanguard Bandits overview](https://dtf.ru/weaboo/793801-vanguard-bandits): localized stat abbreviations ОСН/МОЩ/УМН/ЛВК/ЗАЩ/ОРЖ and battle UI concepts.
