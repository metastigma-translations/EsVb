#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Install custom 22-slot 0x84 punctuation encoding in archived jp_text_tool.py.

JSON translations remain unchanged. The three CP932 text builders emit hidden
0x84 0x9F..0xB4 marker pairs for the 22 characters in the 88-row metrics table.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))
try:
    from patch_noop_insertions import NOOP_MARKER, patch_noop_insertions
except ImportError as exc:
    raise SystemExit("patch_noop_insertions.py is missing from tools/japanese") from exc

TARGET = TOOL_DIR / "jp_text_tool.py"
MARKER = "# EPICA custom CP932 marker slots: keep ordinary punctuation in JSON; emit hidden 0x84 pairs."
ANCHOR = "def sha256(data: bytes) -> str:\n"
RAW_CALLS = (
    'encoded = text.encode(encoding, errors="strict")',
    'encoded = str(value).encode(encoding, errors="strict")',
)
HELPER = '''# EPICA custom CP932 marker slots: keep ordinary punctuation in JSON; emit hidden 0x84 pairs.
CUSTOM_GAME_TEXT_BYTES = {
    " ": bytes.fromhex("84 9F"),
    ",": bytes.fromhex("84 A0"),
    ".": bytes.fromhex("84 A1"),
    "・": bytes.fromhex("84 A2"),
    ":": bytes.fromhex("84 A3"),
    ";": bytes.fromhex("84 A4"),
    "?": bytes.fromhex("84 A5"),
    "!": bytes.fromhex("84 A6"),
    "/": bytes.fromhex("84 A7"),
    "…": bytes.fromhex("84 A8"),
    "(": bytes.fromhex("84 A9"),
    ")": bytes.fromhex("84 AA"),
    "«": bytes.fromhex("84 AB"),
    "»": bytes.fromhex("84 AC"),
    "「": bytes.fromhex("84 AD"),
    "」": bytes.fromhex("84 AE"),
    "『": bytes.fromhex("84 AF"),
    "』": bytes.fromhex("84 B0"),
    "+": bytes.fromhex("84 B1"),
    "-": bytes.fromhex("84 B2"),
    "%": bytes.fromhex("84 B3"),
    "—": bytes.fromhex("84 B4"),
}


def encode_game_text(text: str, encoding: str = "cp932") -> bytes:
    """Encode the 22 custom punctuation slots as raw CP932 0x84 marker pairs."""
    import codecs
    value = str(text)
    if codecs.lookup(encoding).name != "cp932":
        return value.encode(encoding, errors="strict")
    encoded = bytearray()
    plain = []
    for char in value:
        marker = CUSTOM_GAME_TEXT_BYTES.get(char)
        if marker is None:
            plain.append(char)
            continue
        if plain:
            encoded.extend("".join(plain).encode(encoding, errors="strict"))
            plain.clear()
        encoded.extend(marker)
    if plain:
        encoded.extend("".join(plain).encode(encoding, errors="strict"))
    return bytes(encoded)


'''


def validate_patched(source: str) -> None:
    if source.count(MARKER) != 1:
        raise ValueError("ASCII compatibility marker is missing or duplicated")
    if source.count("encoded = encode_game_text(") != 3:
        raise ValueError("expected exactly three patched CP932 builder callsites")
    if any(source.count(raw) for raw in RAW_CALLS):
        raise ValueError("a raw text builder encode call remains")
    if source.count("def encode_game_text(") != 1:
        raise ValueError("encoder helper is missing or duplicated")
    if source.count("CUSTOM_GAME_TEXT_BYTES = {") != 1:
        raise ValueError("custom 22-slot marker table is missing or duplicated")
    if '    "-": bytes.fromhex("84 B2"),' not in source or '    "—": bytes.fromhex("84 B4"),' not in source:
        raise ValueError("custom ASCII hyphen / em dash markers are missing")
    ast.parse(source)


def patch(source: str) -> str:
    if MARKER in source:
        if "def insert_range(workdir: Path, dumpdir: Path, output_workdir: Path," in source:
            source = patch_noop_insertions(source)
        validate_patched(source)
        return source
    if 'VERSION = "0.4.0"' not in source:
        raise ValueError("unexpected jp_text_tool.py version; expected 0.4.0")
    if source.count(ANCHOR) != 1:
        raise ValueError("cannot find the unique SHA helper insertion point")
    if source.count(RAW_CALLS[0]) != 1:
        raise ValueError("expected exactly one BE16 text encoder call")
    if source.count(RAW_CALLS[1]) != 2:
        raise ValueError("expected exactly two event/nested text encoder calls")

    source = source.replace(ANCHOR, HELPER + ANCHOR, 1)
    source = source.replace(RAW_CALLS[0], 'encoded = encode_game_text(text, encoding)', 1)
    source = source.replace(RAW_CALLS[1], 'encoded = encode_game_text(str(value), encoding)')
    if "def insert_range(workdir: Path, dumpdir: Path, output_workdir: Path," in source:
        source = patch_noop_insertions(source)
    validate_patched(source)
    return source


def main() -> int:
    if not TARGET.is_file():
        print(f"ERROR: jp_text_tool.py not found: {TARGET}; run PREPARE_TOOLS.bat first.", file=sys.stderr)
        return 2
    original = TARGET.read_text(encoding="utf-8")
    try:
        patched = patch(original)
        if NOOP_MARKER not in patched:
            raise ValueError("generated JP text source did not receive no-op resource guards")
    except (ValueError, SyntaxError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if patched != original:
        with TARGET.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(patched)
        print("OK: 22 punctuation/spacing characters -> hidden 84 9F..B4 marker pairs (3 builders).")
    else:
        print("OK: custom 22-slot CP932 marker patch already applied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
