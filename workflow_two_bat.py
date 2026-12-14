#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Two-entry-point workflow for the repository's current EPICA tools.

01_UNPACK_AND_DUMP.bat calls unpack; 02_BUILD_PATCH_REPACK.bat calls build.
The Event120 top-line cleanup patch is owned by epica_tool.py and is applied
by 05_INSERT_ALL_AND_PACK.bat during its normal pack operation.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = sys.executable


def run(*args: str | Path) -> None:
    command = [PYTHON, *(str(arg) for arg in args)]
    print("\n> " + subprocess.list2cmdline(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def run_bat(path: str) -> None:
    bat = ROOT / path
    if not bat.is_file():
        raise FileNotFoundError(f"Required workflow step is missing: {path}")
    command = ["cmd.exe", "/d", "/c", str(bat)]
    print("\n> " + subprocess.list2cmdline(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def ensure_japanese_inserter() -> None:
    inserter = ROOT / "tools" / "japanese" / "jp_text_tool.py"
    if not inserter.is_file():
        run("tools/japanese/extract_jp_text_tool.py")


def unpack() -> None:
    ensure_japanese_inserter()
    run_bat("tools/japanese/PREPARE_TOOLS.bat")
    run_bat("tools/epica/02_UNPACK_EPICA.bat")
    run_bat("tools/epica/08_BUILD_TEXTURE_CATALOG.bat")
    run_bat("tools/japanese/04_DUMP_ALL_TEXT.bat")
    print("\n[OK] EPICA resources, text dumps, TIM and custom graphics exports are ready.")


def build() -> None:
    # Create the Russian ID5 overlay first. The insertion BAT then merges
    # edited text/texture branches and applies Event120 in its pack command.
    run_bat("tools/font/APPLY_RU_FONT.bat")

    texture_tool = ROOT / "tools" / "epica" / "epica_texture_tool.pyz"
    epica_tool = ROOT / "tools" / "epica" / "epica_tool.py"
    if not texture_tool.is_file() or not epica_tool.is_file():
        raise FileNotFoundError("EPICA texture tools are missing; run the unpack BAT first.")

    tim_exports = ROOT / "EPICA_TEXTURES"
    if tim_exports.is_dir():
        run(texture_tool, "import", "--workdir", "EPICA_work",
            "--texture-dir", tim_exports, "--output-workdir", "EPICA_work_TEXTURES")

    graphics_exports = ROOT / "EPICA_GRAPHICS"
    if graphics_exports.is_dir():
        run(texture_tool, "graphics-import", "--workdir", "EPICA_work",
            "--graphics-dir", graphics_exports, "--output-workdir", "EPICA_work_GRAPHICS")

    run_bat("tools/epica/05_INSERT_ALL_AND_PACK.bat")
    run_bat("tools/epica/06_VERIFY_TRANSLATED.bat")
    print("\n[OK] Build, Event120 patch verification and 702-resource round-trip verification completed.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("unpack", "build"))
    args = parser.parse_args()
    try:
        if args.mode == "unpack":
            unpack()
        else:
            build()
    except subprocess.CalledProcessError as exc:
        print(f"\n[ERROR] Workflow step failed (exit code {exc.returncode}).", file=sys.stderr)
        return exc.returncode or 1
    except Exception as exc:
        print(f"\n[ERROR] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
