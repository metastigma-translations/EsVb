#!/usr/bin/env python3
"""Apply the pinned external-FMV runtime patch to the PSXRecomp submodule."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

EXPECTED_FRAMEWORK_REVISION = "b55dd44151ba76cc5c2d8ba8ee32cec34e527300"
ALLOWED_PATHS = {
    "runtime/include/gpu_fmv_hd.h",
    "runtime/src/gpu_fmv_hd.c",
    "runtime/src/cdrom.c",
    "runtime/tests/test_gpu_fmv_hd.cpp",
    "runtime/tests/test_ps1b109_xa_eof_model.c",
    "runtime/tests/test_mdec_mono_packing.c",
    "runtime/src/main.cpp",
    "runtime/include/mdec.h",
    "runtime/src/mdec.c",
    "runtime/include/cdrom.h",
    "runtime/tests/test_cdrom_sector_fifo.c",
    "runtime/include/psx_memory.h",
    "runtime/src/memory.c",
    "runtime/src/boot_state.c",
    "runtime/src/render_pass.c",
    "runtime/src/overlay_loader.c",
    "runtime/src/text_xlate.cpp",
    "runtime/src/cosim_state.c",
    "runtime/tests/test_psx_ram_runtime_map.c",
    "runtime/tests/test_raw_ram_writers.py",
}


def run_git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if check and result.returncode:
        raise RuntimeError(
            f"git {' '.join(args)} failed ({result.returncode}): "
            f"{(result.stderr or result.stdout).strip()}"
        )
    return result


def patch_paths(patch_text: str) -> set[str]:
    paths: set[str] = set()
    for line in patch_text.splitlines():
        if not line.startswith("diff --git "):
            continue
        parts = line.split()
        if len(parts) != 4 or not parts[2].startswith("a/") or not parts[3].startswith("b/"):
            raise RuntimeError(f"Malformed diff header: {line}")
        old_path, new_path = parts[2][2:], parts[3][2:]
        if old_path != new_path:
            raise RuntimeError(f"Rename/delete patches are not permitted: {line}")
        paths.add(new_path)
    if not paths:
        raise RuntimeError("Patch contains no file diffs.")
    unexpected = paths - ALLOWED_PATHS
    if unexpected:
        raise RuntimeError(f"Patch touches paths outside the reviewed allow-list: {sorted(unexpected)}")
    return paths


def ensure_xa_external_test_target(framework: Path) -> bool:
    """Add the focused XA cadence test after the runtime's existing FMV test.

    The overlay-validation patch also edits runtime/CMakeLists.txt, so this
    target is inserted idempotently instead of making CMakeLists a second
    git-apply target in the external-FMV patch.
    """
    cmake_file = framework / "runtime" / "CMakeLists.txt"
    if not cmake_file.is_file():
        raise RuntimeError("Pinned runtime CMakeLists.txt is missing.")
    content = cmake_file.read_text(encoding="utf-8")
    target = (
        "    add_executable(xa_external_audio_cadence_test "
        "tests/test_ps1b109_xa_eof_model.c src/psx_sha256.c)\n"
        "    target_include_directories(xa_external_audio_cadence_test PRIVATE include)\n"
        "    add_test(NAME xa_external_audio_cadence_test "
        "COMMAND xa_external_audio_cadence_test)\n"
    )
    if target in content:
        return False
    if "xa_external_audio_cadence_test" in content:
        raise RuntimeError("XA cadence test target exists but does not match the expected definition.")
    anchor = "    set_tests_properties(gpu_fmv_hd_test PROPERTIES TIMEOUT 20)\n"
    if content.count(anchor) != 1:
        raise RuntimeError("Could not uniquely locate the gpu_fmv_hd_test CMake anchor.")
    updated = content.replace(anchor, anchor + target, 1)
    temporary = cmake_file.with_name(cmake_file.name + ".external-fmv.tmp")
    temporary.write_text(updated, encoding="utf-8")
    temporary.replace(cmake_file)
    return True


def apply_patch(framework: Path, patch_file: Path) -> str:
    framework = framework.resolve()
    patch_file = patch_file.resolve()
    if not framework.is_dir() or not patch_file.is_file():
        raise RuntimeError("Framework directory or external-FMV patch is missing.")
    revision = run_git(framework, "rev-parse", "HEAD").stdout.strip()
    if revision != EXPECTED_FRAMEWORK_REVISION:
        raise RuntimeError(
            f"Wrong PSXRecomp revision: expected {EXPECTED_FRAMEWORK_REVISION}, got {revision}"
        )
    patch_text = patch_file.read_text(encoding="utf-8")
    paths = patch_paths(patch_text)

    reverse = run_git(framework, "apply", "--reverse", "--check", str(patch_file), check=False)
    if reverse.returncode == 0:
        ensure_xa_external_test_target(framework)
        run_git(framework, "diff", "--check")
        return "already applied"

    dirty = run_git(framework, "status", "--porcelain=v1", "--", *sorted(paths)).stdout.strip()
    if dirty:
        raise RuntimeError(
            "Refusing to overwrite local changes in patch targets: " + dirty
        )
    run_git(framework, "apply", "--check", str(patch_file))
    run_git(framework, "apply", str(patch_file))
    run_git(framework, "apply", "--reverse", "--check", str(patch_file))
    ensure_xa_external_test_target(framework)
    run_git(framework, "diff", "--check")
    return "applied"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--framework", type=Path, required=True,
                        help="Path to the pinned PSXRecomp checkout")
    parser.add_argument("--patch", type=Path,
                        help="Patch file (defaults to patches/upstream/psxrecomp-external-fmv.patch)")
    args = parser.parse_args()
    patch = args.patch or Path(__file__).resolve().parents[2] / "patches/upstream/psxrecomp-external-fmv.patch"
    result = apply_patch(args.framework, patch)
    print(f"external FMV runtime patch: {result}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
