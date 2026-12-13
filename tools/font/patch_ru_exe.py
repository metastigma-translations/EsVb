#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Patch only the original EXE; never opens EPICA or any bitmap."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from apply_ru_font import patch_exe, sha


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", required=True, help="Original, unpatched SLPS_014.65.")
    parser.add_argument("--output", required=True, help="New output executable; must not already exist.")
    args = parser.parse_args()
    source = Path(args.exe).resolve()
    output = Path(args.output).resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Original EXE not found: {source}")
    if source == output:
        raise ValueError("Input and output EXE paths must be different.")
    if output.exists():
        raise FileExistsError(f"Output already exists; refusing to overwrite: {output}")
    patched = patch_exe(source.read_bytes())
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(patched)
    print(f"Output: {output}")
    print(f"Size: {len(patched):,} bytes")
    print(f"SHA-256: {sha(patched)}")
    print("Changed only: metric threshold at 0xF82C; ASCII '-' remap at 0x4B0D2; battle-map ID5 advance bias at VA 0x800194B0 (0 -> 1).")
    print("No EPICA, text bank or BMP was opened.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
