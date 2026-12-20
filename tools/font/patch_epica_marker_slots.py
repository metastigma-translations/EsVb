#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Patch custom marker lookups/advances and clear the reserved space bitmap in an existing extended EPICA.

Reads only the designated empty cell from the supplied font BMP; all other existing glyph
bitmap bytes and all other EPICA resources are preserved.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import apply_ru_font as font


def run(cmd: list[str]) -> None:
    print("> " + subprocess.list2cmdline(cmd), flush=True)
    subprocess.run(cmd, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epica", required=True, help="Already assembled EPICA_RU.BIN.")
    parser.add_argument("--metrics", required=True, help="RU_CP932_88_metrics.csv.")
    parser.add_argument(
        "--sheet",
        default=str(Path(__file__).with_name("RU_88_GLYPHS_EDITED.bmp")),
        help="176x160 BMP with the marked blank cell at row 6 / column 0.",
    )
    parser.add_argument(
        "--punctuation-map",
        default=str(Path(__file__).with_name("RU_CP932_punctuation_map.csv")),
        help="Map identifying the U+3000 blank cell in the BMP.",
    )
    parser.add_argument("--epica-tool", required=True, help="Path to epica_tool.py.")
    parser.add_argument("--output", required=True, help="New EPICA output; must not exist.")
    args = parser.parse_args()

    source = Path(args.epica).resolve()
    metrics = Path(args.metrics).resolve()
    sheet = Path(args.sheet).resolve()
    punctuation_map = Path(args.punctuation_map).resolve()
    tool = Path(args.epica_tool).resolve()
    output = Path(args.output).resolve()
    if not all(path.is_file() for path in (source, metrics, sheet, punctuation_map, tool)):
        raise FileNotFoundError("EPICA, metrics CSV, font BMP, punctuation map or epica_tool.py is missing.")
    if source == output:
        raise ValueError("Input and output EPICA paths must be different.")
    if output.exists():
        raise FileExistsError(f"Output already exists; refusing to overwrite: {output}")

    marker_rows = font.load_marker_slots(metrics)
    pixels = font.read_bmp24(sheet)
    punctuation_rows = font.load_punctuation_map(punctuation_map)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="esvb_marker_slots_") as tmp:
        root = Path(tmp)
        work = root / "work"
        check = root / "check"
        run([sys.executable, str(tool), "unpack", str(source), "-o", str(work)])
        id5_path = work / "resources" / "0005.bin"
        if not id5_path.is_file():
            raise FileNotFoundError(f"Expanded resource ID5 not found: {id5_path}")
        original_id5 = id5_path.read_bytes()
        patched_id5, changed = font.patch_marker_slots(
            original_id5, marker_rows, pixels, punctuation_rows
        )
        id5_path.write_bytes(patched_id5)
        run([sys.executable, str(tool), "pack", str(work), "-o", str(output), "--base", str(source)])
        run([sys.executable, str(tool), "unpack", str(output), "-o", str(check)])
        if (check / "resources" / "0005.bin").read_bytes() != patched_id5:
            raise RuntimeError("Re-unpacked ID5 differs from the patched resource.")
        verified = font.verify_resources(work, check, output)
        print(f"Custom lookup entries already correct: {len(marker_rows) - changed}/22")
        print(f"Custom lookup entries written: {changed}/22")
        print(f"Verified EPICA resources: {verified}/702")
        print("ASCII-space GID 437 bitmap cleared from the designated BMP row 6 / column 0 cell.")
        print(f"Output: {output}")
        print(f"SHA-256: {font.sha(output.read_bytes())}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
