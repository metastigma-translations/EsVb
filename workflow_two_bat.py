#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Two-BAT workflow. All work is orchestrated here; no nested BAT files."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
import subprocess
from datetime import datetime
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




def load_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return value


def validate_user_font_bmp() -> str:
    """Validate BMP geometry, but accept the user's current edited artwork."""
    path = ROOT / "tools/font/RU_88_GLYPHS_EDITED.bmp"
    require_file(path)
    raw = path.read_bytes()
    if len(raw) < 54 or raw[:2] != b"BM":
        raise ValueError(f"Invalid BMP header: {path}")
    dib_size, width, height, planes, bpp, compression = struct.unpack_from("<IiiHHI", raw, 14)
    if (dib_size < 40 or width != 176 or abs(height) != 160 or planes != 1
            or bpp != 24 or compression != 0):
        raise ValueError(
            "RU_88_GLYPHS_EDITED.bmp must remain an uncompressed 176x160x24 BMP; "
            "its pixels and SHA are user-editable."
        )
    pixel_offset = struct.unpack_from("<I", raw, 10)[0]
    row_bytes = ((width * 3 + 3) // 4) * 4
    if pixel_offset < 54 or pixel_offset + row_bytes * abs(height) > len(raw):
        raise ValueError("RU_88_GLYPHS_EDITED.bmp pixel array is truncated.")
    return sha(path)


def ensure_build_preconditions() -> str:
    check_runtime()
    check_originals()
    require_file(ROOT / "EPICA_work/manifest.json")
    for path in (
        DUMPS / "A_BE16", DUMPS / "B_EVENT_BE16", DUMPS / "C_NESTED",
        DUMPS / "D_LZSS_NESTED/summary.json", TEXTURES / "TIM", TEXTURES / "GRAPHICS",
    ):
        require_dir(path) if path.is_dir() else require_file(path)
    expected = {"A_BE16": 52, "B_EVENT_BE16": 56, "C_NESTED": 26, "D_LZSS_NESTED": 192}
    for name, count in expected.items():
        actual = len(list((DUMPS / name).glob("[0-9][0-9][0-9][0-9].json")))
        if actual != count:
            raise ValueError(f"DUMPS/{name}: expected {count} JSON files, found {actual}")
    if (BUILD / ".BUILD_TMP").exists():
        raise FileExistsError("BUILD/.BUILD_TMP exists; previous diagnostic files were preserved.")
    bmp_sha = validate_user_font_bmp()
    print(f"[FONT] Current user BMP accepted; SHA-256={bmp_sha}")
    return bmp_sha


def archive_previous_build_outputs() -> Path | None:
    """Keep earlier successful output so a changed seed can be built again."""
    names = ("EPICA_TRANSLATED.BIN", "SLPS_014.65_RU", "BUILD_REPORT_RU.json", "SHA256SUMS.txt")
    existing = [BUILD / name for name in names if (BUILD / name).is_file()]
    replacements = BUILD / "TEXTURE_REPLACEMENTS"
    if replacements.is_dir():
        existing.append(replacements)
    if not existing:
        return None
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    archive = BUILD / "PREVIOUS_BUILDS" / stamp
    archive.mkdir(parents=True, exist_ok=False)
    for path in existing:
        shutil.move(str(path), str(archive / path.name))
    print(f"[BUILD] Previous output preserved in {archive.relative_to(ROOT)}")
    return archive


def texture_edit_state(workdir: Path) -> tuple[bool, bool, list[int], list[int], dict[int, dict]]:
    """Detect edits only in supported raw blocks. preview.png is display-only."""
    tim_catalog = load_json(workdir / "catalog/texture_catalog.json")
    graphics_catalog = load_json(workdir / "catalog/graphics_catalog.json")
    manifest = load_json(workdir / "manifest.json")
    entries = {int(row["id"]): row for row in manifest.get("entries", [])}
    changes: dict[int, dict] = {}

    def record(rid: int) -> dict:
        if rid not in entries:
            raise ValueError(f"Resource ID{rid:03d} is absent from EPICA manifest.")
        if rid not in changes:
            changes[rid] = {
                "resource_id": rid,
                "resource_file": entries[rid]["file"],
                "changed_tim_textures": [],
                "changed_graphics_blocks": [],
            }
        return changes[rid]

    changed_tim: set[int] = set()
    for tim in tim_catalog.get("textures", []):
        rid = int(tim["resource_id"])
        folder = TEXTURES / "TIM" / tim["folder"]
        require_dir(folder)
        metadata = load_json(folder / "metadata.json")
        if metadata.get("resource_sha256") != tim.get("resource_sha256") or metadata.get("offset") != tim.get("offset"):
            raise ValueError(f"TIM metadata identity changed: {folder}")
        changed_parts = []
        image_path = folder / "image_data.bin"
        require_file(image_path)
        if sha(image_path) != metadata.get("image_data_sha256"):
            changed_parts.append("image_data.bin")
        if tim.get("clut"):
            clut_path = folder / "clut_data.bin"
            require_file(clut_path)
            if sha(clut_path) != metadata.get("clut_data_sha256"):
                changed_parts.append("clut_data.bin")
        if changed_parts:
            changed_tim.add(rid)
            record(rid)["changed_tim_textures"].append({
                "texture_id": tim.get("texture_id"),
                "offset": tim.get("offset"),
                "header_bpp": tim.get("tim_header_bpp", tim.get("bpp")),
                "runtime_bpp": tim.get("bpp"),
                "runtime_dimensions": [tim.get("pixel_width"), tim.get("height")],
                "changed_parts": changed_parts,
            })

    changed_graphics: set[int] = set()
    raw_fields = {
        "root_clut": ("clut_data.bin", "data_sha256"),
        "root_tile": ("image_data.bin", "data_sha256"),
        "p2_tile": ("decoded_data.bin", "decoded_data_sha256"),
    }
    for graphic in graphics_catalog.get("graphics", []):
        rid = int(graphic["resource_id"])
        kind = graphic["graphic_type"]
        if kind not in raw_fields:
            raise ValueError(f"Unknown custom graphics type: {kind}")
        filename, hash_field = raw_fields[kind]
        folder = TEXTURES / "GRAPHICS" / graphic["folder"]
        require_dir(folder)
        metadata = load_json(folder / "metadata.json")
        for field in ("graphic_id", "resource_id", "resource_sha256", "graphic_type", "resource_offset"):
            if metadata.get(field) != graphic.get(field):
                raise ValueError(f"{folder}: metadata field {field} differs from catalog")
        raw_path = folder / filename
        require_file(raw_path)
        if sha(raw_path) != metadata.get(hash_field):
            changed_graphics.add(rid)
            record(rid)["changed_graphics_blocks"].append({
                "graphic_id": graphic.get("graphic_id"),
                "graphic_type": kind,
                "index": graphic.get("index"),
                "resource_offset": graphic.get("resource_offset"),
                "decoded_size": graphic.get("decoded_size", graphic.get("data_size")),
                "changed_parts": [filename],
            })

    return bool(changed_tim), bool(changed_graphics), sorted(changed_tim), sorted(changed_graphics), changes


def export_build_texture_replacements(final_work: Path, changes: dict[int, dict]) -> str | None:
    """Export only changed decoded resource payloads using original relative paths."""
    if not changes:
        print("[TEXTURE] No edited raw blocks; BUILD/TEXTURE_REPLACEMENTS was not created.")
        return None
    target = BUILD / "TEXTURE_REPLACEMENTS"
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite {target}")
    target.mkdir(parents=True)
    rows = []
    for rid in sorted(changes):
        row = changes[rid]
        relative = Path(row["resource_file"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Unsafe resource path in EPICA manifest: {relative}")
        source = final_work / relative
        require_file(source)
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        rows.append({
            **row,
            "size": destination.stat().st_size,
            "sha256": sha(destination),
            "build_relative_path": (Path("TEXTURE_REPLACEMENTS") / relative).as_posix(),
        })
    manifest = {
        "status": "PASS",
        "policy": "Only decoded resource files containing edited TIM/graphics raw blocks are exported.",
        "resource_file_count": len(rows),
        "changed_tim_texture_count": sum(len(row["changed_tim_textures"]) for row in rows),
        "changed_graphics_block_count": sum(len(row["changed_graphics_blocks"]) for row in rows),
        "resources": rows,
    }
    (target / "TEXTURE_REPLACEMENTS_RU.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[TEXTURE] Exported {len(rows)} changed decoded resources to BUILD/TEXTURE_REPLACEMENTS.")
    return "BUILD/TEXTURE_REPLACEMENTS"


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
    bmp_sha_at_preflight = ensure_build_preconditions()

    BUILD.mkdir(exist_ok=True)
    output_bin = BUILD / "EPICA_TRANSLATED.BIN"
    output_exe = BUILD / "SLPS_014.65_RU"

    with tempfile.TemporaryDirectory(prefix=".two_bat_", dir=BUILD) as temp_name:
        temp = Path(temp_name)
        build_dumps = stage_text_dumps_for_build(temp)
        # Seed validation must finish before moving aside the previous successful build.
        archive_previous_build_outputs()
        has_tim, has_graphics, changed_tim_ids, changed_graphics_ids, texture_changes = texture_edit_state(ROOT / "EPICA_work")
        tim_work = temp / "TIM_WORK"
        graphics_work = temp / "GRAPHICS_WORK"
        texture_base = temp / "TEXTURE_BASE"
        work_a, work_ab, work_abc, final_work = (
            temp / "TEXT_A", temp / "TEXT_AB", temp / "TEXT_ABC", temp / "FINAL_WORK"
        )
        font_work = temp / "FONT_OVERLAY"
        check_dir = temp / "CHECK"

        print(f"[TEXTURE] Edited TIM resources: {changed_tim_ids or '(none)'}")
        print(f"[TEXTURE] Edited custom graphics resources: {changed_graphics_ids or '(none)'}")
        if has_tim:
            run(TEXTURE_TOOL, "import", "--workdir", "EPICA_work", "--texture-dir", "TEXTURES/TIM",
                "--output-workdir", tim_work)
        else:
            print("[TEXTURE] No TIM raw-block edits; original TIM resources remain unchanged.")
        if has_graphics:
            run(TEXTURE_TOOL, "graphics-import", "--workdir", "EPICA_work",
                "--graphics-dir", "TEXTURES/GRAPHICS", "--output-workdir", graphics_work)
        else:
            print("[TEXTURE] No P0/P1/P2 raw-block edits; original custom graphics remain unchanged.")

        if has_tim or has_graphics:
            merge_args: list[str | Path] = [
                "tools/epica/merge_texture_workdirs.py",
                "--base-workdir", "EPICA_work", "--base-epica", EPICA,
            ]
            if has_tim:
                merge_args += ["--tim-workdir", tim_work]
            if has_graphics:
                merge_args += ["--graphics-workdir", graphics_work]
            merge_args += ["--output-workdir", texture_base]
            for name in ("A_BE16", "B_EVENT_BE16", "C_NESTED", "D_LZSS_NESTED"):
                merge_args += ["--text-dump-dir", build_dumps[name]]
            run(*merge_args)
        else:
            texture_base = ROOT / "EPICA_work"
            print("[TEXTURE] No texture merge required; using original EPICA_work.")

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
        font_manifest = load_json(font_work / "ru_font_patch.json")
        bmp_sha_used = font_manifest.get("sheet_sha256")
        if bmp_sha_used != bmp_sha_at_preflight:
            raise RuntimeError(
                "RU_88_GLYPHS_EDITED.bmp changed during the build; the current artwork "
                "was not modified. Re-run 02_BUILD_PATCH_REPACK.bat."
            )
        run("tools/font/merge_ru_font.py", "merge", "--base", EPICA,
            "--original-workdir", "EPICA_work", "--translated-workdir", final_work,
            "--font-workdir", font_work, "--patched-exe", output_exe)

        print("\n=== Apply Resource0 story-renderer 72-slot configuration ===", flush=True)
        run("tools/epica/resource0_text_ring.py", "patch", "--workdir", final_work)

        print("\n=== Apply Resource120 battle-renderer 72-slot configuration ===", flush=True)
        run("tools/epica/resource120_battle_ring.py", "patch", "--workdir", final_work)

        print("\n=== Pack translated EPICA container ===", flush=True)
        run(EPICA_TOOL, "pack", final_work, "-o", output_bin, "--base", EPICA)
        run(EPICA_TOOL, "selftest", output_bin)

        print("\n=== Re-unpack and verify all 702 resources ===", flush=True)
        run(EPICA_TOOL, "unpack", output_bin, "-o", check_dir)
        run("tools/epica/unpack_resource_lzss.py", "--workdir", check_dir,
            "--epica-tool", EPICA_TOOL)
        run("tools/epica/resource0_text_ring.py", "verify", "--workdir", check_dir)
        run("tools/epica/resource120_battle_ring.py", "verify", "--workdir", check_dir)
        run("tools/font/merge_ru_font.py", "verify-packed", "--workdir", final_work,
            "--checkdir", check_dir, "--container", output_bin)
        run("tools/japanese/jp_text_tool.py", "validate-be16", "--workdir", check_dir,
            "--start", "357", "--end", "408")
        run("tools/japanese/jp_text_tool.py", "validate-event-be16", "--workdir", check_dir,
            "--start", "120", "--end", "175")
        run("tools/japanese/jp_text_tool.py", "validate-nested-le16", "--workdir", check_dir)
        run("tools/japanese/lzss_nested_text.py", "verify", "--workdir", check_dir,
            "--dump-dir", build_dumps["D_LZSS_NESTED"])

        texture_replacements_dir = export_build_texture_replacements(final_work, texture_changes)
        seed_report = load_json(DUMPS / "SEED_IMPORT_REPORT_RU.json")
        insert_report_path = final_work / "inner_lzss_insert_report.json"
        insert_report = load_json(insert_report_path) if insert_report_path.is_file() else {}
        report = {
            "status": "PASS",
            "source_epica_sha256": sha(EPICA),
            "output_epica_sha256": sha(output_bin),
            "output_exe_sha256": sha(output_exe),
            "verified_resources": 702,
            "font_bitmap_sha256": bmp_sha_used,
            "font_bitmap_sha256_policy": "current user-edited BMP; SHA is frozen only for this build, not pinned to shipped artwork",
            "texture_import": {
                "tim_changed_resource_ids": changed_tim_ids,
                "graphics_changed_resource_ids": changed_graphics_ids,
                "changed_resource_count": len(texture_changes),
                "build_replacements_dir": texture_replacements_dir,
                "changed_resources": texture_changes,
                "preview_png_policy": "preview.png is display-only; editable payloads are image_data.bin, clut_data.bin and decoded_data.bin; indices.png is not generated or read",
            },
            "seed_import": {
                "seed_json_files_found": seed_report.get("seed_json_files_found", 0),
                "seed_files_used": seed_report.get("seed_files_used", 0),
                "records_copied": seed_report.get("records_copied", 0),
                "conflicts": seed_report.get("seed_files_conflicting", []),
                "unmatched": seed_report.get("seed_files_not_matched", []),
            },
            "text_insert": {
                "changed_records": insert_report.get("changed_record_count", 0),
                "changed_resources": insert_report.get("changed_resource_count", 0),
            },
            "resource0_text_ring": {
                "status": "PASS",
                "resource_id": 0,
                "original_capacity_per_ring": 54,
                "built_capacity_per_ring": 72,
                "ring_instances_per_constructor": {
                    "path_1": 4,
                    "path_2": 4,
                    "path_3": 2
                },
                "ring_capacity_instruction_sites": [
                    "0x8008085C", "0x8008091C", "0x80086264",
                    "0x80086324", "0x8008C960", "0x8008CA38"
                ],
                "backing_draw_records_by_path": {
                    "path_1": {"original": 217, "built": 289},
                    "path_2": {"original": 217, "built": 289},
                    "path_3": {"original": 109, "built": 145},
                    "record_bytes": 44
                },
                "backing_capacity_instruction_sites": [
                    "0x800807D0", "0x800861D8", "0x8008C910"
                ]
            },
            "resource120_battle_text_ring": {
                "status": "PASS",
                "message_resource_id": 120,
                "patched_overlay_resource_id": 1,
                "message_case": "scenario 0 / text block 2 / event record 0",
                "first_ring_capacity": 72,
                "second_ring_capacity": 70,
                "first_ring_range": [0, 72],
                "second_ring_range": [72, 142],
                "total_reserved_slots": 142,
                "glyph_source_capacity": 160,
                "draw_record_capacity": 288,
                "patched_resource1_offset": "0x26A30",
                "second_capacity_guard_offset": "0x26AD0",
            },
        }
        (BUILD / "BUILD_REPORT_RU.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (BUILD / "SHA256SUMS.txt").write_text(
            f"{report['output_epica_sha256']}  EPICA_TRANSLATED.BIN\n"
            f"{report['output_exe_sha256']}  SLPS_014.65_RU\n", encoding="ascii"
        )
    print("\n[OK] Build complete. Resource0 story rings=72 (pools 289/289/145); Resource120 battle rings=72/70 (142 total); 702-resource round-trip passed.", flush=True)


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
