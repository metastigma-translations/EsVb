#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild the P2-aware EPICA texture tool and its golden test fixture."""
from __future__ import annotations

import base64
import binascii
import hashlib
import sys
import zipfile
from io import BytesIO
from pathlib import Path

HERE = Path(__file__).resolve().parent
PYZ_PARTS = [*(HERE / "p2_payload" / f"part{i:02d}.b64" for i in range(8)), HERE / "p2_payload" / "part08_09.b64"]
PYZ_SIZE = 17_718
PYZ_SHA256 = "9b061dc0ae2c02faae7a19877c5dad9aa5aae268277e16133fd7639944439b18"
TESTS = HERE / "tests"
FIXTURE_PARTS = [TESTS / "fixture_b64" / f"part{i:02d}.b64" for i in range(5)]
FIXTURE_SIZE = 8_548
FIXTURE_SHA256 = "6607ffc6467afa0bf9661f74e3658146c95cd321555dc74ee5b91157b00ed2ab"


def decode_parts(paths: list[Path], label: str) -> bytes:
    missing = [str(path) for path in paths if not path.is_file()]
    if missing:
        raise FileNotFoundError(f"{label}: missing Base64 part(s): {', '.join(missing)}")
    encoded = "".join(path.read_text(encoding="ascii").strip() for path in paths)
    try:
        return base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError(f"{label}: invalid Base64 fragment sequence") from exc


def verify(data: bytes, size: int, digest: str, label: str) -> None:
    actual = hashlib.sha256(data).hexdigest()
    if len(data) != size or actual != digest:
        raise ValueError(f"{label}: integrity mismatch; size={len(data)} (expected {size}), sha256={actual} (expected {digest})")


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(data)
    temp.replace(path)


def main() -> int:
    try:
        pyz = decode_parts(PYZ_PARTS, "EPICA texture tool ZIP")
        verify(pyz, PYZ_SIZE, PYZ_SHA256, "EPICA texture tool ZIP")
        with zipfile.ZipFile(BytesIO(pyz), "r") as archive:
            bad = archive.testzip()
            if bad:
                raise ValueError(f"ZIP CRC failure in {bad}")
            members = set(archive.namelist())
            required = {"epica_texture_tool.py", "__main__.py"}
            if not required.issubset(members):
                raise ValueError(f"ZIP members missing: {sorted(required - members)}")
            source = archive.read("epica_texture_tool.py")
        compile(source, str(HERE / "epica_texture_tool.py"), "exec")
        atomic_write(HERE / "epica_texture_tool.pyz", pyz)
        atomic_write(HERE / "epica_texture_tool.py", source)

        fixture = decode_parts(FIXTURE_PARTS, "Resource176 golden fixture")
        verify(fixture, FIXTURE_SIZE, FIXTURE_SHA256, "Resource176 golden fixture")
        atomic_write(TESTS / "fixtures" / "id176_decoded.bin", fixture)

        print(f"Built epica_texture_tool.pyz ({len(pyz):,} bytes; SHA-256 verified)")
        print("Extracted epica_texture_tool.py source from the verified ZIP")
        print(f"Restored Resource176 golden fixture ({len(fixture):,} bytes; SHA-256 verified)")
        return 0
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
