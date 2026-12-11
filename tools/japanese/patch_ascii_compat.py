#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Install ASCII space / ! compatibility into the archived jp_text_tool.py.

JSON translations remain unchanged. The three CP932 text builders encode
ASCII space using the existing U+3000 glyph (81 40) and ! using U+FF01 (81 49).
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

TARGET = Path(__file__).resolve().with_name("jp_text_tool.py")
MARKER = "# EPICA ASCII compatibility: keep ordinary space and ! in JSON, encode supported font slots."
ANCHOR = "def sha256(data: bytes) -> str:\n"
RAW_CALLS = (
    'encoded = text.encode(encoding, errors="strict")',
    'encoded = str(value).encode(encoding, errors="strict")',
)
HELPER = '''# EPICA ASCII compatibility: keep ordinary space and ! in JSON, encode supported font slots.
ASCII_GAME_TEXT_MAP = str.maketrans({" ": "　", "!": "！"})


def encode_game_text(text: str, encoding: str = "cp932") -> bytes:
    """Encode only ASCII space and ! using their existing CP932 font slots."""
    import codecs

    value = str(text)
    if codecs.lookup(encoding).name == "cp932":
        value = value.translate(ASCII_GAME_TEXT_MAP)
    return value.encode(encoding, errors="strict")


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
    ast.parse(source)


def patch(source: str) -> str:
    if MARKER in source:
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
    validate_patched(source)
    return source


def main() -> int:
    if not TARGET.is_file():
        print(f"ERROR: jp_text_tool.py not found: {TARGET}; run PREPARE_TOOLS.bat first.", file=sys.stderr)
        return 2
    original = TARGET.read_text(encoding="utf-8")
    try:
        patched = patch(original)
    except (ValueError, SyntaxError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if patched != original:
        with TARGET.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(patched)
        print("OK: ASCII space -> CP932 8140; ASCII ! -> CP932 8149 (3 builders).")
    else:
        print("OK: ASCII space / ! compatibility patch already applied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
