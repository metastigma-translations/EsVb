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
    "runtime/CMakeLists.txt",
    "runtime/tests/test_ps1b109_xa_eof_model.c",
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
