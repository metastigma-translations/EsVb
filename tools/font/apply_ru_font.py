#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Patch proportional CP932 Cyrillic advances in original EPICA ID5 + SLPS_014.65."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import struct
import subprocess
import sys
from pathlib import Path

EPICA_SHA = "cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e"
ID5_SHA = "2be5c49f3f1be533aa1739197365db0f6ac1f4ee0798b9e4636cf808f4ad072d"
EXE_SHA = "c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a"
EXE_SIZE = 346112

INDICES = list(range(564, 597)) + list(range(612, 645))
GLYPH_IDS = list(range(1470, 1536))
SHEET_W, SHEET_H = 176, 160
GLYPH_W, GLYPH_H = 12, 13

OLD_ID5_HEADER = (0x18, 0x3818, 0xCD64, 0xCE7C, 0xD27C, 0xE6B4)
NEW_ID5_HEADER = (0x18, 0x3818, 0xD418, 0xD708, 0xDB08, 0xEF40)
OLD_METRICS_START, OLD_SECONDARY = 0xCD64, 0xCE7C
NEW_METRICS_START, NEW_SECONDARY = 0xD418, 0xD708
METRIC_COUNT, DEFAULT_ADVANCE = 752, 12

EXE_PATCH_OFFSET = 0xF82C
EXE_OLD = bytes.fromhex("18 01 62 29")  # slti $v0,$t3,0x118
EXE_NEW = bytes.fromhex("F0 02 62 29")  # slti $v0,$t3,0x2F0
EXE_UPPER_OFFSET = 0xF824
EXE_UPPER_EXPECTED = bytes.fromhex("F0 02 62 29")  # already checks index < 752

# ASCII '-' (0x2D) uses entry 5 in the single-byte CP932 remap table.
# Redirect it from full-width CP932 81 7C to custom marker 84 B2 (lookup 677).
EXE_ASCII_HYPHEN_OFFSET = 0x4B0D2
EXE_ASCII_HYPHEN_OLD = bytes.fromhex("81 7C")
EXE_ASCII_HYPHEN_NEW = bytes.fromhex("84 B2")

# Resource-1 battle-map text uses the shared ID5 descriptor at global+0x142C.
# In 0x8001942C, $a2 is loaded with 1 at 0x80019474 and used to enable
# the generated shadow at 0x800194A0. Reuse it for descriptor+0x2A so
# the next glyph starts after the one-pixel shadow, matching Resource 0.
EXE_BATTLE_TEXT_ADVANCE_BIAS_LOAD_OFFSET = 0x9C74
EXE_BATTLE_TEXT_ADVANCE_BIAS_LOAD_EXPECTED = bytes.fromhex("01 00 06 24")  # addiu $a2,$zero,1
EXE_BATTLE_TEXT_SHADOW_STORE_OFFSET = 0x9CA0
EXE_BATTLE_TEXT_SHADOW_STORE_EXPECTED = bytes.fromhex("1E 00 86 A4")  # sh $a2,0x1E($a0)
EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET = 0x9CB0  # VA 0x800194B0
EXE_BATTLE_TEXT_ADVANCE_BIAS_OLD = bytes.fromhex("2A 00 80 A4")  # sh $zero,0x2A($a0)
EXE_BATTLE_TEXT_ADVANCE_BIAS_NEW = bytes.fromhex("2A 00 86 A4")  # sh $a2,0x2A($a0)

MARKER_SLOT_START = 658
MARKER_SLOT_CHARS = (" ", ",", ".", "・", ":", ";", "?", "!", "/", "…",
                     "(", ")", "«", "»", "「", "」", "『", "』", "+", "-", "%", "—")
# ASCII space deliberately reuses GID 437; its bitmap is cleared from the marked BMP cell.
# Keep the marker aliases consistent with the normal punctuation table: ! -> 9 and ) -> 21.
MARKER_SPACE_GLYPH_ID = 437
MARKER_SLOT_GLYPHS = (437, 3, 4, 5, 6, 7, 8, 9, 15, 18, 20, 21,
                      26, 27, 28, 29, 30, 31, 34, 35, 43, 14)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_bmp24(path: Path):
    data = path.read_bytes()
    if data[:2] != b"BM" or len(data) < 54:
        raise ValueError("Expected uncompressed 24-bit BMP.")
    pixel_off = struct.unpack_from("<I", data, 10)[0]
    dib_size = struct.unpack_from("<I", data, 14)[0]
    if dib_size < 40 or 14 + dib_size > len(data):
        raise ValueError("Unsupported or truncated BMP DIB header.")
    width, signed_height = struct.unpack_from("<ii", data, 18)
    planes, bpp = struct.unpack_from("<HH", data, 26)
    compression = struct.unpack_from("<I", data, 30)[0]
    if (width, abs(signed_height)) != (SHEET_W, SHEET_H) or signed_height == 0:
        raise ValueError(f"Expected {SHEET_W}x{SHEET_H} BMP, got {width}x{abs(signed_height)}.")
    if planes != 1 or bpp != 24 or compression != 0:
        raise ValueError("Expected BMP BI_RGB, 24 bits per pixel.")
    if pixel_off < 14 + dib_size:
        raise ValueError("BMP pixel array overlaps its DIB header.")
    stride = ((width * 3 + 3) // 4) * 4
    if pixel_off + stride * SHEET_H > len(data):
        raise ValueError("BMP pixel array is truncated.")
    rows = []
    for y in range(SHEET_H):
        sy = y if signed_height < 0 else SHEET_H - 1 - y
        off = pixel_off + sy * stride
        row = []
        for x in range(SHEET_W):
            b, g, r = data[off + x * 3:off + x * 3 + 3]
            row.append((r, g, b))
        rows.append(row)
    return rows


def load_map(path: Path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 66:
        raise ValueError(f"Expected 66 glyph-map rows, got {len(rows)}.")
    rows.sort(key=lambda r: int(r["new_glyph_id"]))
    seen_chars = set()
    for n, row in enumerate(rows):
        if int(row["new_glyph_id"]) != GLYPH_IDS[n] or int(row["original_glyph_id"]) != 0:
            raise ValueError("Glyph IDs/blank target entries differ from the verified original map.")
        char = row["char"]
        if char in seen_chars:
            raise ValueError(f"Duplicate character in glyph map: {char!r}.")
        seen_chars.add(char)
        try:
            encoded = char.encode("cp932")
            declared = bytes.fromhex(row["cp932_hex"])
        except (UnicodeEncodeError, ValueError, KeyError) as exc:
            raise ValueError(f"Invalid CP932 mapping for {char!r}.") from exc
        if encoded != declared or len(encoded) != 2 or encoded[0] != 0x84:
            raise ValueError(f"CP932 bytes for {char!r} do not match the canonical 0x84xx mapping.")
        trail = encoded[1] - (1 if encoded[1] >= 0x80 else 0)
        computed_index = (encoded[0] - 0x81) * 188 + trail - 0x40
        if computed_index != int(row["lookup_index"]) or computed_index != INDICES[n]:
            raise ValueError(f"CP932 lookup index mismatch for {char!r}.")
        expected_row, expected_col = divmod(n, 11)
        expected_x, expected_y = expected_col * 16 + 2, expected_row * 20 + 2
        if (int(row["sheet_row"]), int(row["sheet_col"]), int(row["sheet_x"]), int(row["sheet_y"])) != (
            expected_row, expected_col, expected_x, expected_y
        ):
            raise ValueError(f"Destination sheet cell mismatch for {char!r}.")
    if len(seen_chars) != 66:
        raise ValueError("Glyph map does not contain 66 distinct Cyrillic characters.")
    if [int(r["lookup_index"]) for r in rows] != INDICES:
        raise ValueError("CP932 lookup indices differ from the verified 66-slot map.")
    return rows


def load_metrics_rows(path: Path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 88:
        raise ValueError(f"Expected the exact 88-row metrics table, got {len(rows)}.")
    required = {"char", "lookup_index", "advance_px", "group", "target_glyph_id"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("88-row metrics CSV is missing required columns.")
    return rows


def load_advances(path: Path, glyph_map):
    rows = load_metrics_rows(path)
    cyrillic_rows = [r for r in rows if r["group"].strip() == "cyrillic"]
    by_char = {r["char"]: r for r in cyrillic_rows}
    if len(by_char) != 66 or set(by_char) != {r["char"] for r in glyph_map}:
        raise ValueError("88-row metrics CSV must contain each of the 66 mapped Cyrillic characters exactly once.")
    result = {}
    for g in glyph_map:
        metric = by_char[g["char"]]
        index = int(metric["lookup_index"])
        if index != int(g["lookup_index"]) or int(metric["target_glyph_id"]) != int(g["new_glyph_id"]):
            raise ValueError(f"Lookup/glyph ID mismatch for {g['char']}.")
        raw = metric.get("advance_px", "").strip()
        if not raw:
            raise ValueError(f"advance_px is blank for {g['char']}; enter all 88 values.")
        value = int(raw, 10)
        if not 1 <= value <= 255:
            raise ValueError(f"advance_px for {g['char']} must fit an unsigned byte (1..255), got {value}.")
        result[index] = value
    return result


def load_marker_slots(path: Path):
    rows = load_metrics_rows(path)
    markers = [r for r in rows if r["group"].strip() != "cyrillic"]
    markers.sort(key=lambda r: int(r["lookup_index"]))
    if len(markers) != 22:
        raise ValueError(f"Expected 22 custom punctuation marker rows, got {len(markers)}.")
    for n, row in enumerate(markers):
        index = int(row["lookup_index"])
        glyph_id = int(row["target_glyph_id"])
        if (row["char"] != MARKER_SLOT_CHARS[n]
                or index != MARKER_SLOT_START + n
                or glyph_id != MARKER_SLOT_GLYPHS[n]):
            raise ValueError(f"Custom marker map mismatch at slot {MARKER_SLOT_START + n}.")
        advance = int(row["advance_px"])
        if not 1 <= advance <= 255:
            raise ValueError(f"advance_px for custom marker {row['char']!r} must be 1..255.")
    return markers


def blank_glyph_bytes(pixels, row) -> bytes:
    """Return a zeroed 12x13 record only when the BMP's designated space cell is empty."""
    x0 = int(row["sheet_col"]) * 16 + 2
    y0 = int(row["sheet_row"]) * 20 + 2
    for y in range(GLYPH_H):
        for x in range(GLYPH_W):
            if max(pixels[y0 + y][x0 + x]) >= 128:
                raise ValueError(
                    f"Designated blank space cell at BMP row {row['sheet_row']}, "
                    f"column {row['sheet_col']} is not empty."
                )
    return bytes(GLYPH_H * 2)


def patch_marker_slots(font: bytes, rows, pixels, punctuation_rows):
    """Install custom marker lookups and copy the BMP's marked blank cell into GID 437."""
    if struct.unpack_from("<6I", font) != NEW_ID5_HEADER or len(font) != 0xEF40:
        raise ValueError("Custom marker patch requires the verified extended ID5 resource.")

    space_markers = [row for row in rows if row["char"] == " "]
    space_sources = [row for row in punctuation_rows if row["char"] == "　"]
    if len(space_markers) != 1 or len(space_sources) != 1:
        raise ValueError("Expected one ASCII-space marker and one designated U+3000 blank BMP cell.")
    space_marker = space_markers[0]
    space_source = space_sources[0]
    if (int(space_marker["lookup_index"]), int(space_marker["target_glyph_id"])) != (
            MARKER_SLOT_START, MARKER_SPACE_GLYPH_ID
    ):
        raise ValueError("ASCII space must map lookup 658 to GID 437.")
    # Keep advance_px entirely data-driven: load_marker_slots() validates its
    # byte range, and the marker write below copies the configured CSV value.
    if (int(space_source["lookup_index"]), int(space_source["target_glyph_id"]),
            int(space_source["sheet_row"]), int(space_source["sheet_col"])) != (0, 0, 6, 0):
        raise ValueError("ASCII space must use the marked empty BMP cell at row 6 / column 0.")

    # Ensure custom ! and ) aliases share the same bitmap IDs as the regular punctuation map.
    for marker_char, source_char, expected_gid in (("!", "！", 9), (")", "）", 21)):
        marker = [row for row in rows if row["char"] == marker_char]
        source = [row for row in punctuation_rows if row["char"] == source_char]
        if (len(marker) != 1 or len(source) != 1
                or int(marker[0]["target_glyph_id"]) != expected_gid
                or int(source[0]["target_glyph_id"]) != expected_gid):
            raise ValueError(f"Custom {marker_char!r} alias does not match the standard punctuation GID.")

    # The cell is intentionally blank. Write its all-zero bitmap to the existing
    # reserved alias GID 437; do not redirect the alias to GID 0 (which is artwork).
    blank_record = blank_glyph_bytes(pixels, space_source)
    patched = bytearray(font)
    changed_lookup = 0
    glyph_start = 0x3818 + MARKER_SPACE_GLYPH_ID * 26
    original_glyph_bank = bytes(patched[0x3818:NEW_METRICS_START])
    patched[glyph_start:glyph_start + 26] = blank_record

    for row in rows:
        index = int(row["lookup_index"])
        glyph_id = int(row["target_glyph_id"])
        current = struct.unpack_from("<H", patched, 0x18 + 2 * index)[0]
        if current not in (0, glyph_id):
            raise ValueError(
                f"ID5 custom marker lookup {index} is occupied by unexpected glyph {current}; refusing overwrite."
            )
        if current != glyph_id:
            struct.pack_into("<H", patched, 0x18 + 2 * index, glyph_id)
            changed_lookup += 1
        patched[NEW_METRICS_START + index] = int(row["advance_px"])

    for row in rows:
        index = int(row["lookup_index"])
        glyph_id = int(row["target_glyph_id"])
        if struct.unpack_from("<H", patched, 0x18 + 2 * index)[0] != glyph_id:
            raise AssertionError(f"Custom marker lookup {index} was not written.")
        if patched[NEW_METRICS_START + index] != int(row["advance_px"]):
            raise AssertionError(f"Custom marker advance {index} was not written.")

    expected_bank = bytearray(original_glyph_bank)
    bank_offset = MARKER_SPACE_GLYPH_ID * 26
    expected_bank[bank_offset:bank_offset + 26] = blank_record
    if patched[0x3818:NEW_METRICS_START] != bytes(expected_bank):
        raise AssertionError("Marker patch changed a glyph bitmap outside the reserved GID 437 space slot.")
    if patched[glyph_start:glyph_start + 26] != bytes(26):
        raise AssertionError("GID 437 does not contain the blank bitmap from the designated BMP cell.")
    if len(patched) != len(font) or struct.unpack_from("<6I", patched) != NEW_ID5_HEADER:
        raise AssertionError("Marker patch unexpectedly changed the ID5 layout or resource size.")
    return bytes(patched), changed_lookup


def glyph_bytes(pixels, row):
    x0 = int(row["sheet_col"]) * 16 + 2
    y0 = int(row["sheet_row"]) * 20 + 2
    packed = []
    ink = 0
    for y in range(GLYPH_H):
        word = 0
        for x in range(GLYPH_W):
            if max(pixels[y0 + y][x0 + x]) >= 128:
                word |= 1 << x
                ink += 1
        packed.append(struct.pack("<H", word))
    if not ink:
        raise ValueError(f"Glyph {row['char']} is blank.")
    return b"".join(packed)


def load_punctuation_map(path: Path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 22:
        raise ValueError(f"Expected 22 punctuation/spacing rows, got {len(rows)}.")
    seen_chars, seen_indices, seen_glyphs = set(), set(), set()
    for n, row in enumerate(rows):
        char = row["char"]
        if char in seen_chars:
            raise ValueError(f"Duplicate punctuation character: {char!r}.")
        seen_chars.add(char)
        try:
            encoded = char.encode("cp932")
            declared = bytes.fromhex(row["cp932_hex"])
        except (UnicodeEncodeError, ValueError, KeyError) as exc:
            raise ValueError(f"Invalid CP932 punctuation mapping for {char!r}.") from exc
        if encoded != declared or len(encoded) != 2:
            raise ValueError(f"CP932 bytes for {char!r} do not match the declared mapping.")
        lead, trail = encoded
        index = (lead - 0x81) * 188 + (trail - 0x40 - (1 if trail >= 0x80 else 0))
        if index != int(row["lookup_index"]) or not 0 <= index < 280:
            raise ValueError(f"CP932 lookup index mismatch/out of punctuation range for {char!r}.")
        if index in seen_indices:
            raise ValueError(f"Duplicate punctuation lookup index: {index}.")
        seen_indices.add(index)
        expected_row, expected_col = 6 + n // 11, n % 11
        expected_x, expected_y = expected_col * 16 + 2, expected_row * 20 + 2
        if (int(row["sheet_row"]), int(row["sheet_col"]), int(row["sheet_x"]), int(row["sheet_y"])) != (
            expected_row, expected_col, expected_x, expected_y
        ):
            raise ValueError(f"Punctuation sheet cell mismatch for {char!r}.")
        original_gid = int(row["original_glyph_id"])
        target_gid = int(row["target_glyph_id"])
        if not 0 <= original_gid < 1470 or not 0 <= target_gid < 1470:
            raise ValueError(f"Punctuation glyph ID is outside the original glyph bank for {char!r}.")
        if target_gid:
            if target_gid in seen_glyphs:
                raise ValueError(f"Duplicate target glyph ID: {target_gid}.")
            seen_glyphs.add(target_gid)
        advance = int(row["advance_px"])
        if not 1 <= advance <= 12:
            raise ValueError(f"advance_px for {char!r} must be 1..12, got {advance}.")
        if int(row["original_advance_px"]) != 12:
            raise ValueError(f"Unexpected source advance for {char!r}; expected the original 12px width.")
        if char == "　":
            if index != 0 or original_gid != 0 or target_gid != 0:
                raise ValueError("The U+3000 space must use the blank glyph ID 0 at lookup index 0.")
        elif original_gid == 0:
            if char != "―" or target_gid != 14:
                raise ValueError(f"Unexpected blank source slot for {char!r}.")
    if "　" not in seen_chars:
        raise ValueError("The punctuation map must include an explicit U+3000 space glyph.")
    if len(seen_glyphs) != 21:
        raise ValueError("Expected 21 distinct drawable punctuation glyph IDs plus blank space.")
    return rows


def patch_punctuation(font: bytes, pixels, rows):
    if struct.unpack_from("<6I", font) != NEW_ID5_HEADER or len(font) != 0xEF40:
        raise ValueError("Punctuation patch requires the verified 66-Cyrillic ID5 resource.")
    patched = bytearray(font)
    changed_glyphs, changed_metrics, changed_lookup = {}, {}, {}
    for row in rows:
        char = row["char"]
        index = int(row["lookup_index"])
        original_gid = int(row["original_glyph_id"])
        target_gid = int(row["target_glyph_id"])
        current_gid = struct.unpack_from("<H", patched, 0x18 + 2 * index)[0]
        if current_gid != original_gid:
            raise ValueError(f"ID5 lookup {index} for {char!r} changed: expected {original_gid}, found {current_gid}.")
        if current_gid != target_gid:
            if current_gid != 0 or char != "―" or target_gid != 14:
                raise ValueError(f"Refusing unexpected glyph remap for {char!r}: {current_gid} -> {target_gid}.")
            struct.pack_into("<H", patched, 0x18 + 2 * index, target_gid)
            changed_lookup[index] = target_gid
        if target_gid == 0:
            x0 = int(row["sheet_col"]) * 16 + 2
            y0 = int(row["sheet_row"]) * 20 + 2
            if any(max(pixels[y0 + y][x0 + x]) >= 128 for y in range(GLYPH_H) for x in range(GLYPH_W)):
                raise ValueError("The U+3000 space cell must remain completely blank.")
        else:
            if char == "―" and (target_gid != 14 or current_gid != 0):
                raise ValueError("The short dash cell must populate GID 14 from blank lookup index 28.")
            record = glyph_bytes(pixels, row)
            if target_gid in changed_glyphs and changed_glyphs[target_gid] != record:
                raise ValueError(f"Shared glyph ID {target_gid} has conflicting bitmap cells.")
            changed_glyphs[target_gid] = record
            off = 0x3818 + target_gid * 26
            patched[off:off + 26] = record
        advance = int(row["advance_px"])
        if index in changed_metrics:
            raise ValueError(f"Duplicate advance index {index}.")
        patched[NEW_METRICS_START + index] = advance
        changed_metrics[index] = advance

    for row in rows:
        index = int(row["lookup_index"])
        if patched[NEW_METRICS_START + index] != int(row["advance_px"]):
            raise AssertionError(f"Punctuation advance was not written for {row['char']!r}.")
        glyph_id = int(row["target_glyph_id"])
        if glyph_id:
            start = 0x3818 + glyph_id * 26
            if patched[start:start + 26] != changed_glyphs[glyph_id]:
                raise AssertionError(f"Punctuation bitmap was not written for {row['char']!r}.")
    if len(patched) != len(font):
        raise AssertionError("Punctuation patch unexpectedly changed the ID5 resource size.")
    return bytes(patched), len(changed_glyphs), len(changed_metrics), len(changed_lookup)


def patch_dash_bitmap(font: bytes, pixels, punctuation_rows):
    """Replace only GID 14 artwork with the supplied short-dash cell (row 7, col 10)."""
    if struct.unpack_from("<6I", font) != NEW_ID5_HEADER or len(font) != 0xEF40:
        raise ValueError("Dash bitmap patch requires the verified extended ID5 resource.")
    matches = [
        row for row in punctuation_rows
        if row["char"] == "―" and int(row["target_glyph_id"]) == 14
    ]
    if len(matches) != 1:
        raise ValueError("Punctuation map must contain exactly one U+2015 dash entry targeting GID 14.")
    row = matches[0]
    if (int(row["lookup_index"]), int(row["sheet_row"]), int(row["sheet_col"])) != (28, 7, 10):
        raise ValueError("GID 14 dash artwork must come from the verified BMP cell at row 7, column 10.")

    record = glyph_bytes(pixels, row)
    start = 0x3818 + 14 * 26
    patched = bytearray(font)
    changed = patched[start:start + 26] != record
    patched[start:start + 26] = record
    if patched[:start] != font[:start] or patched[start + 26:] != font[start + 26:]:
        raise AssertionError("Dash bitmap repair changed bytes outside GID 14.")
    if patched[start:start + 26] != record:
        raise AssertionError("GID 14 does not contain the supplied BMP dash cell.")
    return bytes(patched), changed


def patch_id5(original: bytes, pixels, glyph_map, advances):
    if sha(original) != ID5_SHA or len(original) != 0xE6B4:
        raise ValueError("ID5 is not the researched original resource.")
    if struct.unpack_from("<6I", original) != OLD_ID5_HEADER:
        raise ValueError("Unexpected original ID5 header.")
    if set(advances) != set(INDICES):
        raise ValueError("Exactly 66 Russian advances are required.")
    for row in glyph_map:
        old = struct.unpack_from("<H", original, 0x18 + 2 * int(row["lookup_index"]))[0]
        if old != 0:
            raise ValueError(f"ID5 index {row['lookup_index']} is not blank; refusing overwrite.")

    records = b"".join(glyph_bytes(pixels, row) for row in glyph_map)
    metrics = bytearray([DEFAULT_ADVANCE] * METRIC_COUNT)
    metrics[:280] = original[OLD_METRICS_START:OLD_SECONDARY]
    for index, value in advances.items():
        metrics[index] = value

    patched = bytearray(original[:OLD_METRICS_START] + records + bytes(metrics) + original[OLD_SECONDARY:])
    for row in glyph_map:
        struct.pack_into("<H", patched, 0x18 + 2 * int(row["lookup_index"]), int(row["new_glyph_id"]))
    for off, value in ((0x08, NEW_METRICS_START), (0x0C, NEW_SECONDARY),
                       (0x10, 0xDB08), (0x14, 0xEF40)):
        struct.pack_into("<I", patched, off, value)

    if len(patched) != 0xEF40 or len(patched) > 0xF000:
        raise ValueError("Patched ID5 exceeds the original 0xF000-byte allocation.")
    if struct.unpack_from("<6I", patched) != NEW_ID5_HEADER:
        raise AssertionError("New ID5 header mismatch.")
    if patched[NEW_SECONDARY:] != original[OLD_SECONDARY:]:
        raise AssertionError("Secondary ID5 data changed during relocation.")
    if patched[NEW_METRICS_START:NEW_METRICS_START + 280] != original[OLD_METRICS_START:OLD_SECONDARY]:
        raise AssertionError("Original 280 Latin metrics were not preserved.")
    for index, value in advances.items():
        if patched[NEW_METRICS_START + index] != value:
            raise AssertionError(f"Advance metric {index} was not written.")
    for row in glyph_map:
        index = int(row["lookup_index"])
        gid = struct.unpack_from("<H", patched, 0x18 + 2 * index)[0]
        if gid != int(row["new_glyph_id"]):
            raise AssertionError(f"Glyph map write failed at index {index}.")
    return bytes(patched)


def patch_exe(original: bytes):
    if len(original) != EXE_SIZE or sha(original) != EXE_SHA:
        raise ValueError("SLPS_014.65 is not the researched original executable.")
    if original[EXE_PATCH_OFFSET:EXE_PATCH_OFFSET + 4] != EXE_OLD:
        raise ValueError("Unexpected original metric-threshold instruction.")
    if original[EXE_UPPER_OFFSET:EXE_UPPER_OFFSET + 4] != EXE_UPPER_EXPECTED:
        raise ValueError("Existing upper-bound check at 0xF824 is not index < 752.")
    if original[EXE_ASCII_HYPHEN_OFFSET:EXE_ASCII_HYPHEN_OFFSET + 2] != EXE_ASCII_HYPHEN_OLD:
        raise ValueError("Unexpected ASCII '-' remap pair at 0x4B0D2; refusing to patch a different table.")
    if original[EXE_BATTLE_TEXT_ADVANCE_BIAS_LOAD_OFFSET:EXE_BATTLE_TEXT_ADVANCE_BIAS_LOAD_OFFSET + 4] != EXE_BATTLE_TEXT_ADVANCE_BIAS_LOAD_EXPECTED:
        raise ValueError("Unexpected $a2=1 initializer at VA 0x80019474; refusing to change battle text advance.")
    if original[EXE_BATTLE_TEXT_SHADOW_STORE_OFFSET:EXE_BATTLE_TEXT_SHADOW_STORE_OFFSET + 4] != EXE_BATTLE_TEXT_SHADOW_STORE_EXPECTED:
        raise ValueError("Unexpected shadow-flag store at VA 0x800194A0; refusing to reuse $a2.")
    if original[EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET:EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET + 4] != EXE_BATTLE_TEXT_ADVANCE_BIAS_OLD:
        raise ValueError("Unexpected battle text advance-bias store at VA 0x800194B0.")
    patched = bytearray(original)
    patched[EXE_PATCH_OFFSET:EXE_PATCH_OFFSET + 4] = EXE_NEW
    patched[EXE_ASCII_HYPHEN_OFFSET:EXE_ASCII_HYPHEN_OFFSET + 2] = EXE_ASCII_HYPHEN_NEW
    patched[EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET:EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET + 4] = EXE_BATTLE_TEXT_ADVANCE_BIAS_NEW
    result = bytes(patched)
    if sum(a != b for a, b in zip(original, result)) != 5:
        raise AssertionError("Expected five changed EXE bytes across metric threshold, ASCII '-' mapping and battle descriptor bias.")
    changed_ranges = sorted(((EXE_PATCH_OFFSET, 4), (EXE_ASCII_HYPHEN_OFFSET, 2), (EXE_BATTLE_TEXT_ADVANCE_BIAS_OFFSET, 4)))
    cursor = 0
    for offset, size in changed_ranges:
        if result[cursor:offset] != original[cursor:offset]:
            raise AssertionError(f"Unexpected EXE change before offset {offset:#x}.")
        cursor = offset + size
    if result[cursor:] != original[cursor:]:
        raise AssertionError("EXE bytes outside the three verified patch ranges changed.")
    return result


def safe_manifest_path(root: Path, relative: str, description: str) -> Path:
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"{description} escapes the work directory: {relative!r}.")
    return path


def validate_original_workdir(workdir: Path, manifest: dict, base_bytes: bytes):
    """Prove the source directory is an unchanged extraction of this exact EPICA."""
    if manifest.get("format") != "EPICA.BIN resource directory":
        raise ValueError("Unsupported EPICA work-directory manifest.")
    if manifest.get("source_sha256") != EPICA_SHA or manifest.get("source_size") != len(base_bytes):
        raise ValueError("Work-directory manifest does not describe the supplied original EPICA.")
    if manifest.get("directory_slots") != 768 or manifest.get("directory_size") != 6144:
        raise ValueError("EPICA directory geometry differs from the verified original.")
    if manifest.get("active_resource_count") != 702 or manifest.get("eof_marker_id") != 702:
        raise ValueError("Expected exactly 702 active resources and EOF marker 702.")
    entries = manifest.get("entries")
    if not isinstance(entries, list) or len(entries) != 702:
        raise ValueError("Original EPICA manifest must contain exactly 702 resources.")
    ids = [int(entry["id"]) for entry in entries]
    if ids != list(range(702)):
        raise ValueError("Original EPICA resource IDs are missing, duplicated or out of order.")

    prefix_name = manifest.get("prefix_file", "container_prefix.bin")
    prefix_path = safe_manifest_path(workdir, prefix_name, "Container prefix")
    prefix = prefix_path.read_bytes()
    directory_size = int(manifest["directory_size"])
    if len(prefix) != directory_size or prefix != base_bytes[:directory_size]:
        raise ValueError("Unpacked container prefix differs from the supplied original EPICA.")

    for entry in entries:
        rid = int(entry["id"])
        offset, stored_size = int(entry["offset"]), int(entry["stored_size"])
        if offset < directory_size or stored_size < 0 or offset + stored_size > len(base_bytes):
            raise ValueError(f"Resource {rid}: invalid source offset/size.")
        stored = base_bytes[offset:offset + stored_size]
        if sha(stored) != entry.get("stored_sha256"):
            raise ValueError(f"Resource {rid}: stored bytes do not match original EPICA.")
        resource_path = safe_manifest_path(workdir, entry["file"], f"Resource {rid}")
        decoded = resource_path.read_bytes()
        if len(decoded) != int(entry["decoded_size"]) or sha(decoded) != entry.get("decoded_sha256"):
            raise ValueError(f"Resource {rid}: unpacked bytes do not match the source manifest.")

        consumed = int(entry.get("decoder_consumed", stored_size))
        if not 0 <= consumed <= stored_size:
            raise ValueError(f"Resource {rid}: invalid decoder-consumed byte count.")
        tail_bytes = stored[consumed:]
        tail_name = entry.get("tail_file")
        tail_size = int(entry.get("tail_size", 0))
        if tail_bytes:
            if not tail_name or len(tail_bytes) != tail_size:
                raise ValueError(f"Resource {rid}: unrecorded or incorrectly sized stored tail.")
            tail_path = safe_manifest_path(workdir, tail_name, f"Resource {rid} tail")
            if tail_path.read_bytes() != tail_bytes:
                raise ValueError(f"Resource {rid}: unpacked sidecar tail differs from original EPICA.")
        elif tail_name or tail_size:
            raise ValueError(f"Resource {rid}: manifest declares a tail that is not present in the source.")

    original_id5 = safe_manifest_path(workdir, "resources/0005.bin", "ID5")
    if sha(original_id5.read_bytes()) != ID5_SHA:
        raise ValueError("Unpacked ID5 is not the researched original resource.")


def verify_resources(patched_dir: Path, check_dir: Path, output_container: Path):
    expected_manifest = json.loads((patched_dir / "manifest.json").read_text(encoding="utf-8"))
    actual_manifest = json.loads((check_dir / "manifest.json").read_text(encoding="utf-8"))
    expected = expected_manifest.get("entries", [])
    actual = actual_manifest.get("entries", [])
    if len(expected) != 702 or len(actual) != 702:
        raise RuntimeError("The repacked container does not expose all 702 active resources.")
    expected_ids = [int(entry["id"]) for entry in expected]
    actual_ids = [int(entry["id"]) for entry in actual]
    if expected_ids != list(range(702)) or actual_ids != expected_ids:
        raise RuntimeError("Repacked resource directory IDs differ from the expected 0..701 sequence.")

    prefix_name = expected_manifest.get("prefix_file", "container_prefix.bin")
    actual_prefix_name = actual_manifest.get("prefix_file", "container_prefix.bin")
    if prefix_name != actual_prefix_name:
        raise RuntimeError("Repacked container prefix filename changed unexpectedly.")
    expected_prefix = output_container.read_bytes()[:6144]
    actual_prefix = (check_dir / actual_prefix_name).read_bytes()
    if len(expected_prefix) != 6144 or actual_prefix != expected_prefix:
        raise RuntimeError("Unpacked directory prefix differs from the rebuilt EPICA container.")

    actual_by_id = {int(entry["id"]): entry for entry in actual}
    for entry in expected:
        rid = int(entry["id"])
        other = actual_by_id[rid]
        rel = Path(entry["file"])
        if entry["file"] != other["file"]:
            raise RuntimeError(f"Resource {rid}: file mapping changed during repack.")
        if (patched_dir / rel).read_bytes() != (check_dir / rel).read_bytes():
            raise RuntimeError(f"Resource round-trip mismatch: {rel}.")
        tail = entry.get("tail_file")
        other_tail = other.get("tail_file")
        if tail != other_tail:
            raise RuntimeError(f"Resource {rid}: tail sidecar mapping changed during repack.")
        if tail and (patched_dir / tail).read_bytes() != (check_dir / tail).read_bytes():
            raise RuntimeError(f"Resource-tail round-trip mismatch: {tail}.")
    return len(expected)


def main():
    ap = argparse.ArgumentParser(description="Build proportional Russian ID5 font and patched PS-X EXE.")
    ap.add_argument("--workdir", required=True, help="Unpacked original EPICA work directory.")
    ap.add_argument("--base", required=True, help="Original EPICA.BIN.")
    ap.add_argument("--exe", required=True, help="Original SLPS_014.65.")
    ap.add_argument("--sheet", required=True, help="Edited 176x160 24-bit BMP with Cyrillic and punctuation rows.")
    ap.add_argument("--metrics", required=True, help="The checked 88-row metrics CSV (66 Cyrillic + 22 custom marker slots).")
    ap.add_argument("--epica-tool", required=True, help="Path to epica_tool.py.")
    ap.add_argument("--map", default=None, help="Optional glyph-map CSV.")
    ap.add_argument("--punctuation-map", default=None, help="CP932 punctuation/space map with proportional advances.")
    ap.add_argument("--outdir", default="EPICA_work_RU")
    ap.add_argument("--output", default="EPICA_RU.BIN")
    ap.add_argument("--checkdir", default="EPICA_RU_check")
    ap.add_argument("--out-exe", default="SLPS_014.65_RU")
    ap.add_argument("--overlay-only", action="store_true", help="prepare the patched ID5 and EXE for parallel merge by 05_INSERT_ALL_AND_PACK.bat; defer EPICA packing")
    a = ap.parse_args()

    workdir, base, exe = Path(a.workdir).resolve(), Path(a.base).resolve(), Path(a.exe).resolve()
    sheet, metrics_file, epica_tool = Path(a.sheet).resolve(), Path(a.metrics).resolve(), Path(a.epica_tool).resolve()
    outdir, output, checkdir, out_exe = map(lambda x: Path(x).resolve(),
                                             (a.outdir, a.output, a.checkdir, a.out_exe))
    map_file = Path(a.map).resolve() if a.map else Path(__file__).with_name("RU_CP932_66_insert_map.csv")
    punctuation_map_file = (Path(a.punctuation_map).resolve() if a.punctuation_map
                            else Path(__file__).with_name("RU_CP932_punctuation_map.csv"))
    for p in (workdir / "manifest.json", workdir / "resources/0005.bin", base, exe,
              sheet, metrics_file, epica_tool, map_file, punctuation_map_file):
        if not p.is_file():
            raise FileNotFoundError(p)
    output_paths = (outdir, out_exe) if a.overlay_only else (outdir, output, checkdir, out_exe)
    if any(p.exists() for p in output_paths):
        raise FileExistsError("An output path exists; choose new names. Originals are never overwritten.")
    manifest = json.loads((workdir / "manifest.json").read_text(encoding="utf-8"))
    base_bytes = base.read_bytes()
    if sha(base_bytes) != EPICA_SHA:
        raise ValueError("EPICA.BIN is not the researched original.")
    validate_original_workdir(workdir, manifest, base_bytes)

    # Prevent recursive copying and accidental overwrites of any source path.
    outputs = [outdir, output, checkdir, out_exe]
    for i, left in enumerate(outputs):
        if left == workdir or left.is_relative_to(workdir):
            raise ValueError("Output paths must not be inside the original unpacked work directory.")
        for right in outputs[i + 1:]:
            if left == right or left.is_relative_to(right) or right.is_relative_to(left):
                raise ValueError("Output paths must be distinct and must not contain one another.")
    input_files = [base, exe, sheet, metrics_file, epica_tool, map_file, punctuation_map_file]
    if any(out in input_files for out in outputs):
        raise ValueError("An output path aliases an input file.")
    exe_bytes = patch_exe(exe.read_bytes())
    glyph_map = load_map(map_file)
    advances = load_advances(metrics_file, glyph_map)
    marker_slots = load_marker_slots(metrics_file)
    punctuation_map = load_punctuation_map(punctuation_map_file)
    pixels = read_bmp24(sheet)
    original_id5 = (workdir / "resources/0005.bin").read_bytes()
    patched_id5 = patch_id5(original_id5, pixels, glyph_map, advances)
    patched_id5, punctuation_glyph_count, punctuation_metric_count, lookup_remap_count = patch_punctuation(
        patched_id5, pixels, punctuation_map
    )
    patched_id5, marker_lookup_count = patch_marker_slots(
        patched_id5, marker_slots, pixels, punctuation_map
    )

    marker_widths = {row["char"]: int(row["advance_px"]) for row in marker_slots}
    print(f"ID5 {len(original_id5):#x} -> {len(patched_id5):#x}; 752 width metrics at 0xD418.")
    print(f"Added 66 Cyrillic glyphs + {punctuation_glyph_count} standard punctuation bitmaps, "
          f"{punctuation_metric_count} standard punctuation/space advances.")
    print(f"Added {len(marker_slots)} custom 0x84 marker aliases; {marker_lookup_count} lookup entries remapped.")
    print(f"ASCII space: lookup 658 -> GID 437; configured width {marker_widths[' ']} px; blank bitmap copied from BMP row 6 / column 0.")
    print(f"Custom ASCII '-' uses lookup 677 -> GID 35 (configured width {marker_widths['-']} px); em dash uses 679 -> GID 14 (configured width {marker_widths['—']} px).")
    print("Original Latin metrics preserved; untouched indices 280..751 default to 12.")
    print("EXE: metric threshold 280 -> 752; ASCII '-' remap 81 7C -> 84 B2; battle-map ID5 descriptor +0x2A set to 1 (one extra X pixel).")
    try:
        shutil.copytree(workdir, outdir)
        (outdir / "resources/0005.bin").write_bytes(patched_id5)
        if a.overlay_only:
            # This marker is written last. The text inserter waits for it before
            # merging ID5, so it can never consume a partially-written overlay.
            out_exe.write_bytes(exe_bytes)
            overlay_manifest = {
                "format": "EsVb Russian font overlay",
                "version": 1,
                "resource_id": 5,
                "source_epica_sha256": sha(base_bytes),
                "source_id5_sha256": ID5_SHA,
                "patched_id5_sha256": sha(patched_id5),
                "patched_exe_sha256": sha(exe_bytes),
                "sheet_path": str(sheet),
                "metrics_path": str(metrics_file),
                "glyph_map_path": str(map_file),
                "punctuation_map_path": str(punctuation_map_file),
                "sheet_sha256": sha(sheet.read_bytes()),
                "metrics_sha256": sha(metrics_file.read_bytes()),
                "glyph_map_sha256": sha(map_file.read_bytes()),
                "punctuation_map_sha256": sha(punctuation_map_file.read_bytes()),
            }
            (outdir / "ru_font_patch.json").write_text(
                json.dumps(overlay_manifest, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            print("SUCCESS: Russian ID5 overlay and patched EXE are ready.")
            print(f"Overlay: {outdir / 'resources/0005.bin'}")
            print(f"Ready marker: {outdir / 'ru_font_patch.json'}")
            print("EPICA packing is deferred; 05_INSERT_ALL_AND_PACK.bat merges this ID5 into the translated resource tree.")
            print(f"ID5 SHA-256: {sha(patched_id5)}")
            print(f"EXE SHA-256: {sha(exe_bytes)}")
            print("Original EPICA, EXE and source work directory were not modified.")
            return

        subprocess.run([sys.executable, str(epica_tool), "pack", str(outdir),
                        "-o", str(output), "--base", str(base)], check=True)
        subprocess.run([sys.executable, str(epica_tool), "unpack", str(output),
                        "-o", str(checkdir)], check=True)
        if (checkdir / "resources/0005.bin").read_bytes() != patched_id5:
            raise RuntimeError("Re-unpacked ID5 is not byte-identical to the patch.")
        count = verify_resources(outdir, checkdir, output)
        out_exe.write_bytes(exe_bytes)
    except Exception:
        # All output paths were proven absent above, so cleanup cannot remove user data.
        if outdir.exists():
            shutil.rmtree(outdir)
        if not a.overlay_only and checkdir.exists():
            shutil.rmtree(checkdir)
        for partial in ((out_exe,) if a.overlay_only else (output, out_exe)):
            if partial.exists():
                partial.unlink()
        raise

    print(f"SUCCESS: EPICA and EXE outputs created; {count}/702 resources verified.")
    print(f"ID5 SHA-256: {sha(patched_id5)}")
    print(f"EXE SHA-256: {sha(exe_bytes)}")
    print("Original EPICA, EXE and source work directory were not modified.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
