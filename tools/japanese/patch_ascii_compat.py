#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Install and verify bidirectional CP932 marker handling and 4-byte alignment.

The 22 visible punctuation characters stay readable in JSON and are encoded as
0x84 0x9F..0xB4 in game resources. The inverse decoder is used by all readers.
The nested LE32 segment directory is 4-byte aligned before and after rebuilds.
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

TARGET = Path(__file__).resolve().with_name("jp_text_tool.py")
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
    """Encode custom punctuation as raw 0x84 0x9F..0xB4 CP932 marker pairs."""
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


def decode_game_text(data: bytes, encoding: str = "cp932") -> str:
    """Decode game bytes and restore ordinary punctuation from private CP932 slots."""
    import codecs
    if codecs.lookup(encoding).name != "cp932":
        return data.decode(encoding, errors="strict")
    reverse = {
        marker.decode(encoding, errors="strict"): char
        for char, marker in CUSTOM_GAME_TEXT_BYTES.items()
    }
    decoded = data.decode(encoding, errors="strict")
    return "".join(reverse.get(char, char) for char in decoded)


'''
DECODER = '''

def decode_game_text(data: bytes, encoding: str = "cp932") -> str:
    """Decode game bytes and restore ordinary punctuation from private CP932 slots."""
    import codecs
    if codecs.lookup(encoding).name != "cp932":
        return data.decode(encoding, errors="strict")
    reverse = {
        marker.decode(encoding, errors="strict"): char
        for char, marker in CUSTOM_GAME_TEXT_BYTES.items()
    }
    decoded = data.decode(encoding, errors="strict")
    return "".join(reverse.get(char, char) for char in decoded)
'''


def _once(source: str, old: str, new: str, label: str) -> str:
    if new in source:
        return source
    count = source.count(old)
    if count != 1:
        raise ValueError(f"cannot safely restore {label}: expected one anchor, found {count}")
    return source.replace(old, new, 1)


def patch(source: str) -> str:
    # First support a pristine upstream 0.4.0 source, then repair partial marker-only installs.
    if MARKER not in source:
        if 'VERSION = "0.4.0"' not in source:
            raise ValueError("unexpected jp_text_tool.py version; expected clean 0.4.0 or a marker-enabled tool")
        if source.count(ANCHOR) != 1:
            raise ValueError("cannot find the unique SHA helper insertion point")
        if source.count(RAW_CALLS[0]) != 1 or source.count(RAW_CALLS[1]) != 2:
            raise ValueError("expected one BE16 and two event/nested text encoder callsites")
        source = source.replace(ANCHOR, HELPER + ANCHOR, 1)
        source = source.replace(RAW_CALLS[0], 'encoded = encode_game_text(text, encoding)', 1)
        source = source.replace(RAW_CALLS[1], 'encoded = encode_game_text(str(value), encoding)')
    elif "def decode_game_text(" not in source:
        # Encoder-only regression package: insert the exact inverse near the codec helpers.
        source = _once(source, ANCHOR, DECODER + "\n" + ANCHOR, "reverse marker decoder")

    # Restore marker decoding in scanner output and each editable structured parser.
    decode_calls = (
        ('text = raw.decode(encoding, errors="strict")', 'text = decode_game_text(raw, encoding)'),
        ('text = raw_text.decode(encoding, errors="strict")', 'text = decode_game_text(raw_text, encoding)'),
        ('text_value = raw_text.decode(encoding, errors="strict")', 'text_value = decode_game_text(raw_text, encoding)'),
        ('text_value = raw[:nul].decode(encoding, errors="strict")', 'text_value = decode_game_text(raw[:nul], encoding)'),
    )
    for old, new in decode_calls:
        if new not in source:
            source = _once(source, old, new, "reverse marker decode callsite")

    # Restore the four-byte invariant in the parser, including the final EOF boundary.
    parser_old = '''    if offsets != sorted(offsets) or len(set(offsets)) != len(offsets):
        raise ValueError("outer segment boundaries are not strictly increasing")
    if any(v > len(data) for v in offsets):
'''
    parser_new = '''    if offsets != sorted(offsets) or len(set(offsets)) != len(offsets):
        raise ValueError("outer segment boundaries are not strictly increasing")
    if any(v & 3 for v in offsets):
        raise ValueError("outer segment boundaries are not 4-byte aligned")
    if any(v > len(data) for v in offsets):
'''
    source = _once(source, parser_old, parser_new, "nested parser alignment validation")

    builder_old = '''    offsets = parsed["outer_offsets"]
    directory_bytes = parsed["directory_bytes"]
    segments = [original[offsets[i]:offsets[i + 1]] for i in range(len(offsets) - 1)]
'''
    builder_new = '''    offsets = parsed["outer_offsets"]
    directory_bytes = parsed["directory_bytes"]
    if any(v & 3 for v in offsets):
        raise ValueError("source outer segment boundaries are not 4-byte aligned")
    segments = [original[offsets[i]:offsets[i + 1]] for i in range(len(offsets) - 1)]
    if any(len(segment) & 3 for segment in segments):
        raise ValueError("source segment lengths are not multiples of four")
'''
    source = _once(source, builder_old, builder_new, "nested builder source alignment validation")

    inner_old = '''    inner = b"".join(struct.pack("<H", v) for v in ptrs) + b"".join(payloads)
    segments[0] = inner
'''
    inner_new = r'''    inner = b"".join(struct.pack("<H", v) for v in ptrs) + b"".join(payloads)
    # The outer LE32 directory stores 4-byte-aligned segment boundaries.
    # Pad only after the final record suffix; never insert bytes between records.
    alignment_pad = (-len(inner)) & 3
    segments[0] = inner + (b"\x00" * alignment_pad)
'''
    if "alignment_pad = (-len(inner)) & 3" not in source:
        source = _once(source, inner_old, inner_new, "nested builder output padding")

    offsets_old = '''    new_offsets.append(cursor_outer)
    if len(new_offsets) != len(offsets):
        raise RuntimeError("outer segment count changed")
    if directory_bytes != 4 + 4 * len(offsets):
'''
    offsets_new = '''    new_offsets.append(cursor_outer)
    if len(new_offsets) != len(offsets):
        raise RuntimeError("outer segment count changed")
    if any(v & 3 for v in new_offsets):
        raise RuntimeError("rebuilt outer segment boundaries are not 4-byte aligned")
    if directory_bytes != 4 + 4 * len(offsets):
'''
    source = _once(source, offsets_old, offsets_new, "rebuilt segment alignment assertion")

    source = source.replace('VERSION = "0.4.0"', 'VERSION = "0.4.1"', 1)
    source = patch_noop_insertions(source)
    validate_patched(source)
    return source


def validate_patched(source: str) -> None:
    if source.count(MARKER) != 1:
        raise ValueError("custom marker table marker is missing or duplicated")
    if source.count("def encode_game_text(") != 1 or source.count("def decode_game_text(") != 1:
        raise ValueError("bidirectional game-text codec is missing or duplicated")
    if source.count("CUSTOM_GAME_TEXT_BYTES = {") != 1:
        raise ValueError("custom 22-slot marker table is missing or duplicated")
    if source.count("encoded = encode_game_text(") != 3:
        raise ValueError("expected exactly three custom text encoder callsites")
    required_decoders = (
        "text = decode_game_text(raw, encoding)",
        "text = decode_game_text(raw_text, encoding)",
        "text_value = decode_game_text(raw_text, encoding)",
        "text_value = decode_game_text(raw[:nul], encoding)",
    )
    for call in required_decoders:
        if source.count(call) != 1:
            raise ValueError(f"missing or duplicated decoder callsite: {call}")
    if any(source.count(raw) for raw in RAW_CALLS):
        raise ValueError("a raw text builder encode call remains")
    if source.count(NOOP_MARKER) != 1 or source.count("def changed_translation_count(") != 1:
        raise ValueError("resource-level no-op text insertion guard is missing or duplicated")
    if '    "-": bytes.fromhex("84 B2"),' not in source or '    "—": bytes.fromhex("84 B4"),' not in source:
        raise ValueError("custom ASCII hyphen / em dash marker mappings are missing")
    required_alignment = (
        'raise ValueError("outer segment boundaries are not 4-byte aligned")',
        'raise ValueError("source outer segment boundaries are not 4-byte aligned")',
        'raise ValueError("source segment lengths are not multiples of four")',
        'alignment_pad = (-len(inner)) & 3',
        'segments[0] = inner + (b"\\x00" * alignment_pad)',
        'raise RuntimeError("rebuilt outer segment boundaries are not 4-byte aligned")',
    )
    for item in required_alignment:
        if source.count(item) != 1:
            raise ValueError(f"nested alignment regression remains or patch duplicated: {item}")
    ast.parse(source)


def main() -> int:
    if not TARGET.is_file():
        print(f"ERROR: jp_text_tool.py not found: {TARGET}; check the complete package extraction.", file=sys.stderr)
        return 2
    original = TARGET.read_text(encoding="utf-8-sig")
    try:
        patched = patch(original)
    except (ValueError, SyntaxError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if patched != original:
        with TARGET.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(patched)
        print("OK: restored bidirectional 22-slot CP932 markers, 4-byte nested alignment and unchanged-resource skips.")
    else:
        print("OK: bidirectional marker codec, 4-byte nested alignment and unchanged-resource skips verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
