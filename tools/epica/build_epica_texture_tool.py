#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Developer-only packager for the checked-in EPICA texture tool.

This script is NOT called by 01_UNPACK_AND_DUMP.bat. The user workflow ships
and verifies a prebuilt epica_texture_tool.pyz; it never compiles or rebuilds
that tool while unpacking a game.
"""
from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "epica_texture_tool.py"
OUTPUT = HERE / "epica_texture_tool.pyz"
ENTRYPOINT = b"from epica_texture_tool import main\nraise SystemExit(main())\n"


def main() -> int:
    if not SOURCE.is_file():
        raise FileNotFoundError(f"missing source: {SOURCE}")
    source = SOURCE.read_bytes()
    if not source.startswith(b"#!/usr/bin/env python3"):
        raise ValueError("unexpected texture tool source; refusing to package it")
    temp = OUTPUT.with_suffix(OUTPUT.suffix + ".tmp")
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name, payload in (("epica_texture_tool.py", source), ("__main__.py", ENTRYPOINT)):
                info = zipfile.ZipInfo(name, date_time=(2026, 12, 13, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, payload, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        with zipfile.ZipFile(temp, "r") as archive:
            if set(archive.namelist()) != {"epica_texture_tool.py", "__main__.py"}:
                raise ValueError("generated PYZ has unexpected members")
            if archive.read("epica_texture_tool.py") != source or archive.read("__main__.py") != ENTRYPOINT:
                raise ValueError("generated PYZ does not match the reviewed source")
            bad = archive.testzip()
            if bad:
                raise ValueError(f"generated PYZ CRC failure: {bad}")
        temp.replace(OUTPUT)
    finally:
        temp.unlink(missing_ok=True)
    digest = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    print(f"Developer pack completed: {OUTPUT.name} ({OUTPUT.stat().st_size:,} bytes; SHA-256 {digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
