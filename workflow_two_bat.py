#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Two-BAT workflow. All work is orchestrated here; no nested BAT files."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable
EPICA = ROOT / "EPICA.BIN"
EXE = ROOT / "SLPS_014.65"
EPICA_TOOL = ROOT / "tools/epica/epica_tool.py"
TEXTURE_TOOL = ROOT / "tools/epica/epica_texture_tool.pyz"
BUILD = ROOT / "BUILD"
DUMPS = ROOT / "DUMPS"
TEXTURES = ROOT / "TEXTURES"

EXPECTED_EPICA_SHA256 = "cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e"
EXPECTED_EXE_SHA256 = "c36a188db515e05cbd86a70b61e787276edfdbcc234e5783dffb7795ba24782a"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def require_file(path: Path) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"Required file is missing: {path.relative_to(ROOT)}")


def require_dir(path: Path) -> None:
    if not path.is_dir():
        raise FileNotFoundError(f"Required directory is missing: {path.relative_to(ROOT)}")


def run(*args: str | Path) -> None:
    command = [PY, *(str(x) for x in args)]
    print("\n> " + subprocess.list2cmdline(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)




def stage_text_dumps_for_build(staging_root: Path) -> dict[str, Path]:
    """Stage A/B/C/D dumps and import seed translations into the copy only.

    This runs on every BUILD invocation, so seeds added after the initial dump
    are picked up without re-running 01_UNPACK_AND_DUMP.bat. User DUMPS and
    seed files are never edited by the importer.
    """
    names = ("A_BE16", "B_EVENT_BE16", "C_NESTED", "D_LZSS_NESTED")
    staged_root = staging_root / "TEXT_DUMPS"
    staged_root.mkdir(parents=True, exist_ok=False)
    staged: dict[str, Path] = {}
    for name in names:
        source = DUMPS / name
        require_dir(source)
        target = staged_root / name
        shutil.copytree(source, target)
        staged[name] = target

    report_path = DUMPS / "SEED_IMPORT_REPORT_RU.json"
    run(
        "tools/japanese/migrate_legacy_dumps.py",
        "--target-dirs", *(staged[name] for name in names),
        "--legacy-dir", DUMPS / "INNER_LZSS",
        "--seed-dir", ROOT / "seed",
        "--report", report_path,
    )
    if not report_path.is_file():
        raise RuntimeError("Seed importer completed without writing DUMPS/SEED_IMPORT_REPORT_RU.json")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    print(
        f"[SEED] JSON: {report.get('seed_json_files_found', 0)}; "
        f"imported files: {report.get('seed_files_used', 0)}; "
        f"records copied: {report.get('records_copied', 0)}"
    )
    return staged


def check_runtime() -> None:
    if sys.version_info < (3, 10):
        raise RuntimeError("Python 3.10 or newer is required.")
    try:
        import PIL  # noqa: F401
    except ImportError as exc:
        raise RuntimeError("Pillow is required. Install with: py -3 -m pip install Pillow") from exc


def check_originals() -> None:
    require_file(EPICA)
    require_file(EXE)
    if sha(EPICA) != EXPECTED_EPICA_SHA256:
        raise ValueError(f"EPICA.BIN SHA-256 mismatch: {sha(EPICA)}")
    if sha(EXE) != EXPECTED_EXE_SHA256:
        raise ValueError(f"SLPS_014.65 SHA-256 mismatch: {sha(EXE)}")


def ensure_python_tools() -> None:
    jp_tool = ROOT / "tools/japanese/jp_text_tool.py"
    if not jp_tool.is_file():
        run("tools/japanese/extract_jp_text_tool.py")
    run("tools/epica/build_epica_texture_tool.py")
    run("tools/japanese/patch_ascii_compat.py")


def unpack() -> None:
    check_runtime()
    check_originals()
    ensure_python_tools()

    outputs = [ROOT / "EPICA_work", DUMPS, TEXTURES]
    conflicts = [p for p in outputs if p.exists()]
    if conflicts:
        raise FileExistsError(
            "Existing unpack outputs were preserved. Rename these before unpacking again: "
            + ", ".join(str(p.relative_to(ROOT)) for p in conflicts)
        )

    print("\n=== Check EPICA codec and unpack all resources ===", flush=True)
    run(EPICA_TOOL, "selftest", EPICA)
    run(EPICA_TOOL, "unpack", EPICA, "-o", "EPICA_work")
    run("tools/epica/unpack_resource_lzss.py",
        "--workdir", "EPICA_work", "--epica-tool", EPICA_TOOL)

    print("\n=== Prepare and export textures / custom graphics ===", flush=True)
    run(TEXTURE_TOOL, "prepare", "--workdir", "EPICA_work", "--epica-tool", EPICA_TOOL)
    run(TEXTURE_TOOL, "export", "--workdir", "EPICA_work", "--outdir", "TEXTURES/TIM")
    run(TEXTURE_TOOL, "graphics-export", "--workdir", "EPICA_work",
        "--outdir", "TEXTURES/GRAPHICS")

    print("\n=== Validate and dump editable text ===", flush=True)
    run("tools/japanese/jp_text_tool.py", "scan", "--workdir", "EPICA_work",
        "--out", "DUMPS/INVENTORY")
    run("tools/japanese/jp_text_tool.py", "validate-be16", "--workdir", "EPICA_work",
        "--start", "357", "--end", "408")
    run("tools/japanese/jp_text_tool.py", "validate-event-be16", "--workdir", "EPICA_work",
        "--start", "120", "--end", "175")
    run("tools/japanese/jp_text_tool.py", "validate-nested-le16", "--workdir", "EPICA_work")
    run("tools/japanese/jp_text_tool.py", "dump-be16-range", "--workdir", "EPICA_work",
        "--output-dir", "DUMPS/A_BE16", "--start", "357", "--end", "408")
    run("tools/japanese/jp_text_tool.py", "dump-event-be16-range", "--workdir", "EPICA_work",
        "--output-dir", "DUMPS/B_EVENT_BE16", "--start", "120", "--end", "175")
    run("tools/japanese/jp_text_tool.py", "dump-nested-le16-range", "--workdir", "EPICA_work",
        "--output-dir", "DUMPS/C_NESTED")
    run("tools/japanese/dump_lzss_dialogue.py", "--workdir", "EPICA_work",
        "--output-dir", "DUMPS/D_DIALOGUE_DIAGNOSTIC", "--all-resource-lzss", "--context-bytes", "12")
    run("tools/japanese/lzss_nested_text.py", "dump", "--workdir", "EPICA_work",
        "--output-dir", "DUMPS/D_LZSS_NESTED")

    expected = {"A_BE16": 52, "B_EVENT_BE16": 56, "C_NESTED": 26, "D_LZSS_NESTED": 192}
    actual = {
        name: len(list((DUMPS / name).glob("[0-9][0-9][0-9][0-9].json")))
        for name in expected
    }
    if actual != expected:
        raise RuntimeError(f"Unexpected editable dump counts: {actual}; expected {expected}")
    (DUMPS / "README_RU.txt").write_text(
        "Edit only the translation field in A_BE16, B_EVENT_BE16, C_NESTED and D_LZSS_NESTED.\n"
        "D_DIALOGUE_DIAGNOSTIC is read-only diagnostic output.\n",
        encoding="utf-8",
    )
    print("\n[OK] Unpack, text dumps, 213 TIM and custom graphics exports completed.", flush=True)


def build() -> None:
    check_runtime()
    check_originals()
    ensure_python_tools()
    require_file(ROOT / "EPICA_work/manifest.json")
    for path in (DUMPS / "A_BE16", DUMPS / "B_EVENT_BE16", DUMPS / "C_NESTED",
                 DUMPS / "D_LZSS_NESTED/summary.json", TEXTURES / "TIM",
                 TEXTURES / "GRAPHICS"):
        require_dir(path) if path.is_dir() else require_file(path)

    BUILD.mkdir(exist_ok=True)
    output_bin = BUILD / "EPICA_TRANSLATED.BIN"
    output_exe = BUILD / "SLPS_014.65_RU"
    if output_bin.exists() or output_exe.exists():
        raise FileExistsError("A previous BUILD result exists; it was preserved. Move it before rebuilding.")

    with tempfile.TemporaryDirectory(prefix=".two_bat_", dir=BUILD) as temp_name:
        temp = Path(temp_name)
        build_dumps = stage_text_dumps_for_build(temp)
        tim_work = temp / "TIM_WORK"
        graphics_work = temp / "GRAPHICS_WORK"
        texture_base = temp / "TEXTURE_BASE"
        work_a, work_ab, work_abc, final_work = (
            temp / "TEXT_A", temp / "TEXT_AB", temp / "TEXT_ABC", temp / "FINAL_WORK"
        )
        font_work = temp / "FONT_OVERLAY"
        check_dir = temp / "CHECK"

        print("\n=== Import edited TIM and P0/P1/P2 graphics ===", flush=True)
        run(TEXTURE_TOOL, "import", "--workdir", "EPICA_work", "--texture-dir", "TEXTURES/TIM",
            "--output-workdir", tim_work)
        run(TEXTURE_TOOL, "graphics-import", "--workdir", "EPICA_work",
            "--graphics-dir", "TEXTURES/GRAPHICS", "--output-workdir", graphics_work)

        merge_args: list[str | Path] = [
            "tools/epica/merge_texture_workdirs.py",
            "--base-workdir", "EPICA_work", "--base-epica", EPICA,
            "--tim-workdir", tim_work, "--graphics-workdir", graphics_work,
            "--output-workdir", texture_base,
        ]
        for name in ("A_BE16", "B_EVENT_BE16", "C_NESTED", "D_LZSS_NESTED"):
            merge_args += ["--text-dump-dir", build_dumps[name]]
        run(*merge_args)

        print("\n=== Insert translated text A/B/C/D ===", flush=True)
        run("tools/japanese/jp_text_tool.py", "insert-be16-range", "--workdir", texture_base,
            "--dump-dir", build_dumps["A_BE16"], "--output-workdir", work_a, "--start", "357", "--end", "408")
        run("tools/japanese/jp_text_tool.py", "insert-event-be16-range", "--workdir", work_a,
            "--dump-dir", build_dumps["B_EVENT_BE16"], "--output-workdir", work_ab, "--start", "120", "--end", "175")
        run("tools/japanese/jp_text_tool.py", "insert-nested-le16-range", "--workdir", work_ab,
            "--dump-dir", build_dumps["C_NESTED"], "--output-workdir", work_abc)
        run("tools/japanese/lzss_nested_text.py", "insert", "--workdir", work_abc,
            "--dump-dir", build_dumps["D_LZSS_NESTED"], "--output-workdir", final_work)

        print("\n=== Build Russian ID5 overlay and patched EXE ===", flush=True)
        run("tools/font/apply_ru_font.py", "--workdir", "EPICA_work", "--base", EPICA,
            "--exe", EXE, "--sheet", "tools/font/RU_88_GLYPHS_EDITED.bmp",
            "--metrics", "tools/font/RU_CP932_88_metrics.csv", "--epica-tool", EPICA_TOOL,
            "--map", "tools/font/RU_CP932_66_insert_map.csv",
            "--punctuation-map", "tools/font/RU_CP932_punctuation_map.csv",
            "--outdir", font_work, "--out-exe", output_exe, "--overlay-only")
        run("tools/font/merge_ru_font.py", "merge", "--base", EPICA,
            "--original-workdir", "EPICA_work", "--translated-workdir", final_work,
            "--font-workdir", font_work, "--patched-exe", output_exe)

        print("\n=== Pack and apply the Event120 upper-line cleanup patch ===", flush=True)
        run(EPICA_TOOL, "pack", final_work, "-o", output_bin,
            "--base", EPICA, "--event120-atomic-scroll")
        run(EPICA_TOOL, "verify-event120-scroll", output_bin)
        run(EPICA_TOOL, "selftest", output_bin)

        print("\n=== Re-unpack and verify all 702 resources ===", flush=True)
        run(EPICA_TOOL, "unpack", output_bin, "-o", check_dir)
        run("tools/epica/unpack_resource_lzss.py", "--workdir", check_dir,
            "--epica-tool", EPICA_TOOL)
        run("tools/font/merge_ru_font.py", "verify-packed", "--workdir", final_work,
            "--checkdir", check_dir, "--container", output_bin, "--event120-atomic-scroll")
        run(EPICA_TOOL, "verify-event120-scroll", output_bin)
        run("tools/japanese/jp_text_tool.py", "validate-be16", "--workdir", check_dir,
            "--start", "357", "--end", "408")
        run("tools/japanese/jp_text_tool.py", "validate-event-be16", "--workdir", check_dir,
            "--start", "120", "--end", "175")
        run("tools/japanese/jp_text_tool.py", "validate-nested-le16", "--workdir", check_dir)
        run("tools/japanese/lzss_nested_text.py", "verify", "--workdir", check_dir,
            "--dump-dir", build_dumps["D_LZSS_NESTED"])

        report = {
            "status": "PASS",
            "source_epica_sha256": sha(EPICA),
            "output_epica_sha256": sha(output_bin),
            "output_exe_sha256": sha(output_exe),
            "verified_resources": 702,
            "event120_atomic_scroll": {
                "step_resource_offset": "0x26A70",
                "step_instruction": "0x24120010",
                "count_resource_offset": "0x26A80",
                "count_instruction": "0x24150001",
            },
        }
        (BUILD / "BUILD_REPORT_RU.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (BUILD / "SHA256SUMS.txt").write_text(
            f"{report['output_epica_sha256']}  EPICA_TRANSLATED.BIN\n"
            f"{report['output_exe_sha256']}  SLPS_014.65_RU\n", encoding="ascii"
        )
    print("\n[OK] Build complete. Event120 patch verified; 702-resource round-trip passed.", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("unpack", "build"))
    args = parser.parse_args()
    try:
        unpack() if args.mode == "unpack" else build()
    except subprocess.CalledProcessError as exc:
        print(f"\n[ERROR] Tool failed with exit code {exc.returncode}.", file=sys.stderr)
        return exc.returncode or 1
    except Exception as exc:
        print(f"\n[ERROR] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
