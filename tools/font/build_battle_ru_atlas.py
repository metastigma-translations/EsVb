#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a draft uppercase Cyrillic tile set for EPICA resource 7.

The game text bytes are aliases from unused printable ASCII codepoints.
They are NOT CP1251 bytes. This script never modifies its input.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SOURCE_SHA256 = "f32cdcb9d0a7fe5a26557741f66faad4327255a44bfc146f2106eb4e597a2241"
RESOURCE_SIZE = 26400

# Only the 20 uppercase letters needed by the current translation draft.
PATTERNS = {
    "А": ["011110", "110011", "110011", "111111", "110011", "110011", "110011"],
    "В": ["111110", "110011", "110011", "111110", "110011", "110011", "111110"],
    "Г": ["111111", "110000", "110000", "110000", "110000", "110000", "110000"],
    "Д": ["001111", "001101", "011001", "110001", "111111", "110011", "110011"],
    "Е": ["111111", "110000", "110000", "111110", "110000", "110000", "111111"],
    "Ж": ["110011", "110011", "011110", "001100", "011110", "110011", "110011"],
    "З": ["111110", "000011", "000110", "001100", "000110", "000011", "111110"],
    "И": ["110011", "111011", "110111", "110011", "110011", "110011", "110011"],
    "К": ["110011", "110110", "111100", "111000", "111100", "110110", "110011"],
    "Л": ["001111", "001100", "001100", "011000", "011000", "110000", "110000"],
    "М": ["110011", "111111", "111111", "110011", "110011", "110011", "110011"],
    "Н": ["110011", "110011", "111111", "110011", "110011", "110011", "110011"],
    "О": ["011110", "110011", "110011", "110011", "110011", "110011", "011110"],
    "П": ["111111", "110011", "110011", "110011", "110011", "110011", "110011"],
    "Р": ["111110", "110011", "110011", "111110", "110000", "110000", "110000"],
    "С": ["011111", "110000", "110000", "110000", "110000", "110000", "011111"],
    "Т": ["111111", "001100", "001100", "001100", "001100", "001100", "001100"],
    "У": ["110011", "110011", "110011", "011110", "001100", "011000", "110000"],
    "Щ": ["110011", "110011", "110011", "110011", "110011", "111111", "000011"],
    "Я": ["011111", "110011", "110011", "011111", "001100", "011010", "110011"],
}

# Explicit, reviewed custom byte IDs; see BATTLE_RU_GLYPH_MAP.csv.
GAME_CODES = {
    "А": 0x21, "В": 0x22, "Г": 0x23, "Д": 0x24, "Е": 0x26,
    "Ж": 0x27, "З": 0x28, "И": 0x29, "К": 0x2A, "Л": 0x2B,
    "М": 0x2C, "Н": 0x2D, "О": 0x2E, "П": 0x3B, "Р": 0x3C,
    "С": 0x3D, "Т": 0x3E, "У": 0x3F, "Щ": 0x40, "Я": 0x4A,
}

# Original direct/dynamic ASCII output still in use by the 52 audited calls.
USED_ASCII = set(" %/0123456789:ABCDEFGHIKLMNOPRSTVWXY")
CODE_LIMIT = range(0x20, 0x60)


def make_tile(rows: list[str]) -> list[list[int]]:
    if len(rows) != 7 or any(len(row) != 6 or set(row) - {"0", "1"} for row in rows):
        raise ValueError("Every glyph must be a 6x7 bitmap.")
    mask = [[cell == "1" for cell in row] for row in rows]
    pix = [[0] * 8 for _ in range(8)]
    # Directional down/right shadow using an existing dark CLUT entry.
    for y in range(6):
        for x in range(5):
            if mask[y][x] and not mask[y + 1][x + 1]:
                pix[y + 1][x + 1] = 7
    # Foreground bevel/highlight values already present in ID7's selected CLUT.
    for y in range(7):
        for x in range(6):
            if not mask[y][x]:
                continue
            up = y == 0 or not mask[y - 1][x]
            left = x == 0 or not mask[y][x - 1]
            right = x == 5 or not mask[y][x + 1]
            down = y == 6 or not mask[y + 1][x]
            pix[y][x] = 9 if (up or left) else (10 if (right or down) else 8)
    return pix


def get_nibble(data: bytes | bytearray, x: int, y: int) -> int:
    byte = data[0x320 + y * 128 + x // 2]
    return (byte & 0x0F) if x % 2 == 0 else (byte >> 4)


def set_nibble(data: bytearray, x: int, y: int, value: int) -> None:
    off = 0x320 + y * 128 + x // 2
    if x % 2 == 0:
        data[off] = (data[off] & 0xF0) | (value & 0x0F)
    else:
        data[off] = (data[off] & 0x0F) | ((value & 0x0F) << 4)


def put_glyph(resource: bytearray, code: int, glyph: list[list[int]]) -> set[tuple[int, int]]:
    index = code - 0x20
    u = (index % 32) * 8
    v = 184 + (index // 32) * 8
    pixels = set()
    for y in range(8):
        for x in range(8):
            set_nibble(resource, u + x, v + y, glyph[y][x])
            pixels.add((u + x, v + y))
    return pixels


def render_page(resource: bytes | bytearray) -> Image.Image:
    image = Image.new("L", (256, 200))
    pix = image.load()
    for y in range(200):
        for x in range(256):
            pix[x, y] = 17 * get_nibble(resource, x, y)
    return image


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resource7", type=Path, help="decoded original EPICA resource 0007.bin")
    parser.add_argument("--outdir", type=Path, required=True)
    args = parser.parse_args()

    source = args.resource7.read_bytes()
    if len(source) != RESOURCE_SIZE:
        raise ValueError(f"Expected {RESOURCE_SIZE} bytes, got {len(source)}.")
    digest = hashlib.sha256(source).hexdigest()
    if digest != SOURCE_SHA256:
        raise ValueError(f"Input is not the verified original ID7: SHA-256 {digest}")

    if set(PATTERNS) != set(GAME_CODES):
        raise ValueError("Glyph bitmaps and game-byte map differ.")
    for ch, code in GAME_CODES.items():
        if code not in CODE_LIMIT or chr(code) in USED_ASCII:
            raise ValueError(f"Target code 0x{code:02X} is not a free printable source slot.")

    out = bytearray(source)
    target_pixels: set[tuple[int, int]] = set()
    for ch, code in GAME_CODES.items():
        target_pixels |= put_glyph(out, code, make_tile(PATTERNS[ch]))

    # Exact preservation outside the 20 target 8x8 cells.
    for y in range(200):
        for x in range(256):
            if (x, y) not in target_pixels and get_nibble(source, x, y) != get_nibble(out, x, y):
                raise RuntimeError(f"Unexpected change outside target tiles at ({x},{y}).")

    args.outdir.mkdir(parents=True, exist_ok=True)
    binary = args.outdir / "resource7_ru_uppercase_draft.bin"
    binary.write_bytes(out)
    page = render_page(out)
    page.save(args.outdir / "resource7_ru_page_preview.png")
    page.crop((0, 184, 256, 200)).resize((1024, 64), Image.Resampling.NEAREST).save(
        args.outdir / "resource7_ru_font_rows_preview.png"
    )

    columns, cell = 5, 96
    sheet = Image.new("RGB", (columns * cell, 4 * cell), (22, 22, 22))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    for i, ch in enumerate(sorted(PATTERNS, key=ord)):
        code = GAME_CODES[ch]
        idx = code - 0x20
        u, v = (idx % 32) * 8, 184 + (idx // 32) * 8
        tile = page.crop((u, v, u + 8, v + 8)).resize((80, 80), Image.Resampling.NEAREST)
        x, y = (i % columns) * cell + 8, (i // columns) * cell
        sheet.paste(tile.convert("RGB"), (x, y))
        draw.text((x, y + 81), f"{ch} ID {code:02X}", font=font, fill=(245, 245, 245))
    sheet.save(args.outdir / "ru_glyph_sheet.png")

    print(f"Source: {digest}")
    print(f"Output: {hashlib.sha256(out).hexdigest()}")
    print(f"Glyphs: {len(GAME_CODES)}")
    print(f"Changed bytes: {sum(a != b for a, b in zip(source, out))}")
    print(f"Output file: {binary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
