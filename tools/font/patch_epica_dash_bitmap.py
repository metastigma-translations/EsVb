#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Repair only the short-dash bitmap in an already assembled EPICA.

Reads one glyph cell from the supplied BMP and replaces GID 14 in ID5.
Does not rebuild Cyrillic glyphs, metrics or other text resources.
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
    parser.add_argument("--epica", required=True, help="Already assembled EPICA with extended ID5.")
    parser.add_argument("--sheet", required=True, help="RU_88_GLYPHS_EDITED.bmp (read-only).")
    parser.add_argument("--punctuation-map", default=str(Path(__file__).with_name("RU_CP932_punctuation_map.csv")))
    parser.add_argument("--epica-tool", required=True, help="Path to epica_tool.py.")
    parser.add_argument("--output", required=True, help="New EPICA output; must not exist.")
    args = parser.parse_args()

    source = Path(args.epica).resolve()
    sheet = Path(args.sheet).resolve()
    punctuation_map = Path(args.punctuation_map).resolve()
    tool = Path(args.epica_tool).resolve()
    output = Path(args.output).resolve()
    for path in (source, sheet, punctuation_map, tool):
        if not path.is_file():
            raise FileNotFoundError(path)
    if source == output:
        raise ValueError("Input and output EPICA paths must be different.")
    if output.exists():
        raise FileExistsError(f"Output already exists; refusing to overwrite: {output}")

    pixels = font.read_bmp24(sheet)
    rows = font.load_punctuation_map(punctuation_map)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="esvb_dash_bitmap_") as tmp:
        root = Path(tmp)
        work = root / "work"
        check = root / "check"
        run([sys.executable, str(tool), "unpack", str(source), "-o", str(work)])
        id5_path = work / "resources" / "0005.bin"
        if not id5_path.is_file():
            raise FileNotFoundError(f"Expanded resource ID5 not found: {id5_path}")
        old_id5 = id5_path.read_bytes()
        new_id5, changed = font.patch_dash_bitmap(old_id5, pixels, rows)
        if not changed:
            print("GID 14 already matches the short dash in BMP cell row 7 / col 10.")
        id5_path.write_bytes(new_id5)
        run([sys.executable, str(tool), "pack", str(work), "-o", str(output), "--base", str(source)])
        run([sys.executable, str(tool), "unpack", str(output), "-o", str(check)])
        if (check / "resources" / "0005.bin").read_bytes() != new_id5:
            raise RuntimeError("Re-unpacked ID5 differs from the repaired resource.")
        verified = font.verify_resources(work, check, output)
        print(f"GID 14 bitmap changed: {changed}")
        print(f"Verified EPICA resources: {verified}/702")
        print("Only ID5 GID 14 artwork was changed. BMP and source EPICA were not modified.")
        print(f"Output: {output}")
        print(f"SHA-256: {font.sha(output.read_bytes())}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
