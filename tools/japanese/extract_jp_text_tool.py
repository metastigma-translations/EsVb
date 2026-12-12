#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate the Japanese text-tools ZIP and extract only jp_text_tool.py.

The EPICA unpacker is maintained as source under tools/epica and is not in this ZIP.
"""
from __future__ import annotations

import argparse
import ast
import sys
import zipfile
from pathlib import Path, PurePosixPath


def extract(archive: Path, output: Path) -> Path:
    archive = archive.resolve()
    output = output.resolve()
    if not archive.is_file():
        raise FileNotFoundError(f"Japanese tools archive not found: {archive}")

    with zipfile.ZipFile(archive) as zf:
        bad_member = zf.testzip()
        if bad_member is not None:
            raise ValueError(f"ZIP CRC validation failed at member: {bad_member}")

        matches = []
        for name in zf.namelist():
            normalized = name.replace("\\", "/")
            pure = PurePosixPath(normalized)
            if pure.is_absolute() or ".." in pure.parts:
                raise ValueError(f"Unsafe path inside ZIP: {name!r}")
            if pure.name == "jp_text_tool.py" and not name.endswith("/"):
                matches.append(name)

        if len(matches) != 1:
            raise ValueError(
                "Expected exactly one jp_text_tool.py inside the archive; "
                f"found {len(matches)}: {matches}"
            )
        source_name = matches[0]
        data = zf.read(source_name)

    # Parse before writing: an incomplete/non-Python payload must not replace a tool.
    source = data.decode("utf-8-sig")
    ast.parse(source, filename=source_name)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite an existing inserter: {output}")
    output.write_bytes(data)
    print(f"ZIP CRC OK: {archive.name}")
    print(f"Extracted {source_name} ({len(data):,} bytes) -> {output}")
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", default="tools/Japanese_Text_Tools_0.4.0.zip")
    parser.add_argument("--output", default="tools/japanese/jp_text_tool.py")
    args = parser.parse_args()
    extract(Path(args.archive), Path(args.output))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
