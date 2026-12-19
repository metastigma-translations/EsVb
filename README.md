# EsVb

Native PlayStation binary analysis and static-recompilation workspace.

This repository tracks technical research, reproducible findings, and implementation progress. Original disc and firmware inputs are supplied separately and are not stored in this repository.

## Mandatory working rule

<blockquote>
**Analyze → save the first confirmed fact → commit → verify → continue.**

A commit is a checkpoint, **not** a stopping point. After every verified commit, continue the next analysis step automatically. Do not wait for approval or for the user to say “ok”.
</blockquote>

1. Start by reading the current handoff/status, checking `main`, and resuming from the next recorded action.
2. The moment the **first independently confirmed fact** is found, document it immediately in the relevant technical document, update `docs/RESEARCH_STATUS.md` and `docs/HANDOFF.md`, then commit. Do not collect several findings before saving.
3. Verify the commit SHA and that `main` points to it. Record the SHA and next action.
4. **Immediately continue analysis after verification.** Repeat the same cycle for each new confirmed fact. Never stop just because a commit was made; never ask whether to continue.
5. Stop only when a real user decision/question or missing input is required, a genuine technical/access/tool blocker prevents further proof, or the user explicitly says to stop. Save confirmed work before raising a blocker.
6. Label evidence **Confirmed / Inferred / Open** and preserve exact addresses, bytes, offsets, call chains, sources, negative results, and corrections. Never present an inference as proof.
7. Keep the handoff and progress percentage current. The percentage measures documented research only unless explicitly stated otherwise; it is not a playability measure.

**This workflow is mandatory for every analysis session.**

## Research notes

- [Binary research status](docs/RESEARCH_STATUS.md)
- [Current handoff](docs/HANDOFF.md)
- [XA selector and resource manifest](docs/XA_SELECTOR_MANIFEST.md)
- [SEQ selector table tail and resource validation](docs/SEQ_SELECTOR_TABLE_TAIL_2026-12-10.md)
## Japanese resource-level LZSS and dialogue dump

- [Corrected inner-LZSS format and recovered dialogue for IDs481–487](docs/JP_RESOURCE_LZSS_481_487_2026-12-11.md)
- [Japanese text format research](docs/JAPANESE_TEXT_RESEARCH.md)
- [Inner resource LZSS decoder](tools/epica/unpack_resource_lzss.py)
- [Post-decompression Japanese dialogue dumper (diagnostics)](tools/japanese/dump_lzss_dialogue.py)
- [Editable LE32/LE16 insertion for all 192 inner-LZSS resources](tools/japanese/lzss_nested_text.py)
- [Inner-LZSS edit, pointer rebuild and repack workflow](tools/epica/README_RESOURCE_LZSS_RU.md)

## Runtime UI and built-in enhancements

The runtime uses the pinned `psxrecomp` and `recomp-ui` submodules. Clone with
recursive submodules (or run `git submodule update --init --recursive`) so the
shared launcher, Mods page, and the nested rewind backend are present.

The framework stages its built-in packages and this repository's
`mods/preloaded/packages` into the executable's `mods/bundled` directory.
The launcher exposes their features and options. PGXP instrumentation is
compiled into the EsVb runtime; PGXP remains an opt-in feature in the Mods page.
Internal Resolution is enabled by its framework manifest at 4x on a fresh
profile.
