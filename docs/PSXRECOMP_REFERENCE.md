# External PSX recompilation reference — transferable methods

## Reference and scope

A separate public PS1 title project supplied the user-requested comparison target. Its project pins the PSXRecomp framework at revision
`b55dd44151ba76cc5c2d8ba8ee32cec34e527300`.

This is a tooling comparison, not a claim that the external title's executable, addresses, resource tables, or media formats match this binary. The external project is a static-recompilation setup built around generated C and a PS1 runtime; it is not a recovered source-code decompilation.

## Useful framework capabilities

### Static EXE analysis

The pinned framework includes `psxrecomp-analyze`, separate from the code-generation/runtime path. Its documented exports include:

- `analysis.json`: executable metadata and function inventory;
- `edges.json`: direct, jump-table, address-taken and resolved-indirect call edges;
- `indirect.json`: resolved and unresolved indirect transfers;
- `refs.json`: statically resolved memory references;
- `functions.tsv`: diffable function inventory;
- a Ghidra import script and symbol-address exports.

It assigns confidence labels to function boundaries and reports incomplete decoding or unresolved transfers as gaps rather than fabricating targets. This fits the project's existing Confirmed / Inferred / Open evidence model.

Reference: [PSXRecomp function-discovery documentation](https://github.com/Alexbeav/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/docs/FUNCTION_DISCOVERY.md).

### Seeds and symbols

The external sample project uses a first-pass list of direct JAL targets plus the EXE entry as Ghidra seeds. It keeps human labels in `symbols.toml`, separates guessed names from trusted ones, and generates a C header with a symbol-sync script.

Reusable rule: a discovered JAL target is only a seed candidate. It is not automatically a function boundary, a semantic name, or proof that the bytes are code. Keep address discovery, boundary confidence, human naming and native-code promotion as separate fields.

### Runtime overlays

The framework also documents runtime overlay capture: code loaded into PS1 RAM can be captured after load and then compiled/cached. This is distinct from the static analyzer, which does not silently import runtime traces.

That distinction is relevant because this executable loads fixed-base code overlays from a custom resource container. A runtime capture experiment may be useful later, but no compatibility with this loader has been established. If used, captured overlays must be recorded as dynamic evidence and tied to their resource ID and load base.

Reference: [PSXRecomp framework README](https://github.com/Alexbeav/psxrecomp/blob/b55dd44151ba76cc5c2d8ba8ee32cec34e527300/README.md).

## Applicability to the current binary

The supplied boot file is a standard PS-X EXE:

| Header field | Value |
|---|---:|
| Load address | `0x80010000` |
| Entry PC | `0x80042D24` |
| Loaded image size | `0x54000` |
| Stack address | `0x801FFFF0` |

It is structurally suitable for a static PS-X EXE analysis pass. The analyzer has **not** been built or run in this environment, so no PSXRecomp function count, coverage figure, or Ghidra import result is claimed.

The resource overlays are separate inputs loaded at a fixed runtime base (the resource-overlay address mapping documented in the selector manifest uses `0x8006BDB8`). Any static overlay analysis must use the actual load base and must distinguish code from embedded data. Do not treat overlay payload bytes as though they start at `0x80010000`.

## Limits for XA/CD research

PSXRecomp can help independently check boot-image function boundaries, call edges, indirect transfers and memory references. It does not identify:

- the logical meaning of XA selector IDs;
- audio content or track/event names in the XA sidecar;
- decompressed command-record ownership when it is only known at runtime;
- the custom resource-directory and CD-sector semantics by itself.

Generated C is instruction translation, not a reconstruction of gameplay rules or original asset names. The existing binary-derived XA/resource manifest remains authoritative for media semantics.

## Decision

Use PSXRecomp as an independent static-analysis aid for the boot EXE. Consider a separate, true-base overlay analysis or runtime capture only after validating the loader interaction. Do not replace manual CD/XA tracing with framework output, and do not claim that the external project's successful build establishes playability or compatibility for this binary.
