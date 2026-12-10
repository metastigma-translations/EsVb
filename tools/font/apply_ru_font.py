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
SHEET_W, SHEET_H = 176, 120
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


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_bmp24(path: Path):
    data = path.read_bytes()
    if data[:2] != b"BM" or len(data) < 54:
        raise ValueError("Expected uncompressed 24-bit BMP.")
    pixel_off = struct.unpack_from("<I", data, 10)[0]
    dib_size = struct.unpack_from("<I", data, 14)[0]
    if dib_size < 40:
        raise ValueError("Unsupported BMP DIB header.")
    width, signed_height = struct.unpack_from("<ii", data, 18)
    planes, bpp = struct.unpack_from("<HH", data, 26)
    compression = struct.unpack_from("<I", data, 30)[0]
    if (width, abs(signed_height)) != (SHEET_W, SHEET_H):
        raise ValueError(f"Expected {SHEET_W}x{SHEET_H} BMP, got {width}x{abs(signed_height)}.")
    if planes != 1 or bpp != 24 or compression != 0:
        raise ValueError("Expected BI_RGB, 24 bits per pixel.")
    stride = ((width * 3 + 3) // 4) * 4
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
    for n, row in enumerate(rows):
        if int(row["new_glyph_id"]) != GLYPH_IDS[n] or int(row["original_glyph_id"]) != 0:
            raise ValueError("Glyph IDs/blank target entries differ from the verified original map.")
    if [int(r["lookup_index"]) for r in rows] != INDICES:
        raise ValueError("CP932 lookup indices differ from the verified 66-slot map.")
    return rows


def load_advances(path: Path, glyph_map):
    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 66:
        raise ValueError(f"Expected 66 advance rows, got {len(rows)}.")
    by_char = {r["char"]: r for r in rows}
    if len(by_char) != 66 or set(by_char) != {r["char"] for r in glyph_map}:
        raise ValueError("Advance CSV must contain each of the 66 mapped characters exactly once.")
    result = {}
    for g in glyph_map:
        metric = by_char[g["char"]]
        index = int(metric["lookup_index"])
        if index != int(g["lookup_index"]):
            raise ValueError(f"Lookup index mismatch for {g['char']}.")
        raw = metric.get("advance_px", "").strip()
        if not raw:
            raise ValueError(f"advance_px is blank for {g['char']}; enter all 66 values.")
        value = int(raw, 10)
        if not 1 <= value <= 12:
            raise ValueError(f"advance_px for {g['char']} must be 1..12, got {value}.")
        result[index] = value
    return result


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
    patched = bytearray(original)
    patched[EXE_PATCH_OFFSET:EXE_PATCH_OFFSET + 4] = EXE_NEW
    result = bytes(patched)
    if sum(a != b for a, b in zip(original, result)) != 2:
        raise AssertionError("Expected exactly two changed EXE bytes.")
    return result


def verify_resources(patched_dir: Path, check_dir: Path):
    expected = json.loads((patched_dir / "manifest.json").read_text(encoding="utf-8"))["entries"]
    actual = json.loads((check_dir / "manifest.json").read_text(encoding="utf-8"))["entries"]
    if len(expected) != 702 or len(actual) != 702:
        raise RuntimeError("The repacked container does not expose all 702 active resources.")
    for entry in expected:
        rel = Path(entry["file"])
        if (patched_dir / rel).read_bytes() != (check_dir / rel).read_bytes():
            raise RuntimeError(f"Resource round-trip mismatch: {rel}.")
        tail = entry.get("tail_file")
        if tail and (patched_dir / tail).read_bytes() != (check_dir / tail).read_bytes():
            raise RuntimeError(f"Resource-tail round-trip mismatch: {tail}.")
    return len(expected)


def main():
    ap = argparse.ArgumentParser(description="Build proportional Russian ID5 font and patched PS-X EXE.")
    ap.add_argument("--workdir", required=True, help="Unpacked original EPICA work directory.")
    ap.add_argument("--base", required=True, help="Original EPICA.BIN.")
    ap.add_argument("--exe", required=True, help="Original SLPS_014.65.")
    ap.add_argument("--sheet", required=True, help="Edited 176x120 24-bit BMP.")
    ap.add_argument("--metrics", required=True, help="CSV with 66 explicit advance_px values.")
    ap.add_argument("--epica-tool", required=True, help="Path to epica_tool.py.")
    ap.add_argument("--map", default=None, help="Optional glyph-map CSV.")
    ap.add_argument("--outdir", default="EPICA_work_RU")
    ap.add_argument("--output", default="EPICA_RU.BIN")
    ap.add_argument("--checkdir", default="EPICA_RU_check")
    ap.add_argument("--out-exe", default="SLPS_014.65_RU")
    a = ap.parse_args()

    workdir, base, exe = Path(a.workdir).resolve(), Path(a.base).resolve(), Path(a.exe).resolve()
    sheet, metrics_file, epica_tool = Path(a.sheet).resolve(), Path(a.metrics).resolve(), Path(a.epica_tool).resolve()
    outdir, output, checkdir, out_exe = map(lambda x: Path(x).resolve(),
                                             (a.outdir, a.output, a.checkdir, a.out_exe))
    map_file = Path(a.map).resolve() if a.map else Path(__file__).with_name("RU_CP932_66_insert_map.csv")
    for p in (workdir / "manifest.json", workdir / "resources/0005.bin", base, exe,
              sheet, metrics_file, epica_tool, map_file):
        if not p.is_file():
            raise FileNotFoundError(p)
    if any(p.exists() for p in (outdir, output, checkdir, out_exe)):
        raise FileExistsError("An output path exists; choose new names. Originals are never overwritten.")
    manifest = json.loads((workdir / "manifest.json").read_text(encoding="utf-8"))
    base_bytes = base.read_bytes()
    if manifest.get("source_sha256") != EPICA_SHA or sha(base_bytes) != EPICA_SHA:
        raise ValueError("EPICA.BIN is not the researched original.")
    exe_bytes = patch_exe(exe.read_bytes())
    glyph_map = load_map(map_file)
    advances = load_advances(metrics_file, glyph_map)
    pixels = read_bmp24(sheet)
    original_id5 = (workdir / "resources/0005.bin").read_bytes()
    patched_id5 = patch_id5(original_id5, pixels, glyph_map, advances)

    print(f"ID5 {len(original_id5):#x} -> {len(patched_id5):#x}; 752 advances at 0xD418.")
    print("Original Latin metrics preserved; untouched indices 280..751 default to 12.")
    print("EXE 0xF82C: 0x0118 -> 0x02F0; only two instruction bytes change.")
    shutil.copytree(workdir, outdir)
    (outdir / "resources/0005.bin").write_bytes(patched_id5)
    subprocess.run([sys.executable, str(epica_tool), "pack", str(outdir),
                    "-o", str(output), "--base", str(base)], check=True)
    subprocess.run([sys.executable, str(epica_tool), "unpack", str(output),
                    "-o", str(checkdir)], check=True)
    if (checkdir / "resources/0005.bin").read_bytes() != patched_id5:
        raise RuntimeError("Re-unpacked ID5 is not byte-identical to the patch.")
    count = verify_resources(outdir, checkdir)
    out_exe.write_bytes(exe_bytes)
    print(f"SUCCESS: EPICA and EXE outputs created; {count}/702 resources verified.")
    print(f"ID5 SHA-256: {sha(patched_id5)}")
    print(f"EXE SHA-256: {sha(exe_bytes)}")
    print("Original EPICA, EXE and unpacked work directory were not modified.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
