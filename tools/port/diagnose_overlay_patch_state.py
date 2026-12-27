#!/usr/bin/env python3
"""Read-only diagnosis of EsVb's pinned PSXRecomp overlay/FMV patch state."""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.port.apply_overlay_validation_patch import (
    EXTERNAL_FMV_HELPER_OWNED_PATHS,
    EXTERNAL_FMV_PATCH_RELATIVE,
    EXPECTED_EXTERNAL_FMV_PATCH_SHA256,
    EXPECTED_PREVIOUS_EXTERNAL_FMV_PATCH_SHA256,
    PREVIOUS_EXTERNAL_FMV_PATCH_RELATIVE,
    EXPECTED_FRAMEWORK_COMMIT,
    EXPECTED_PATCH_SHA256,
    PATCH_ARCHIVE_RELATIVE,
    _patch_subset,
    decode_patch_archive,
    patch_paths,
    normalize_patch_bytes,
)


def run_git(repo: Path, *args: str, input_bytes: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", "-C", str(repo), *args], input=input_bytes,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )


def reverse_check(repo: Path, patch: bytes) -> tuple[bool, str]:
    if not patch:
        return False, "empty patch subset"
    result = run_git(repo, "apply", "--reverse", "--check", "-", input_bytes=patch)
    detail = (result.stderr or result.stdout).decode("utf-8", "replace").strip()
    return result.returncode == 0, detail


def show_result(label: str, result: tuple[bool, str]) -> None:
    ok, detail = result
    print(f"{label}: {'PASS' if ok else 'FAIL'}")
    if detail and not ok:
        print("  " + detail.replace("\n", "\n  "))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, type=Path, help="PSXRecomp submodule directory")
    args = parser.parse_args()

    repo = args.target.resolve()
    root = ROOT
    if not (repo / ".git").exists():
        print(f"ERROR: not a Git checkout: {repo}", file=sys.stderr)
        return 2

    overlay_file = root / PATCH_ARCHIVE_RELATIVE
    external_file = root / EXTERNAL_FMV_PATCH_RELATIVE
    previous_external_file = root / PREVIOUS_EXTERNAL_FMV_PATCH_RELATIVE
    try:
        overlay_patch = decode_patch_archive(overlay_file)
        raw_external_patch = external_file.read_bytes()
        external_patch = normalize_patch_bytes(raw_external_patch)
        previous_external_patch = normalize_patch_bytes(previous_external_file.read_bytes())
    except Exception as exc:
        print(f"ERROR: cannot read pinned patch inputs: {exc}", file=sys.stderr)
        return 2

    print(f"PSXRecomp target: {repo}")
    head = run_git(repo, "rev-parse", "HEAD").stdout.decode("ascii", "replace").strip()
    print(f"PSXRecomp HEAD: {head}")
    print(f"Expected PSXRecomp pin: {EXPECTED_FRAMEWORK_COMMIT} ({'MATCH' if head == EXPECTED_FRAMEWORK_COMMIT else 'MISMATCH'})")
    overlay_hash = hashlib.sha256(overlay_patch).hexdigest()
    external_raw_hash = hashlib.sha256(raw_external_patch).hexdigest()
    external_hash = hashlib.sha256(external_patch).hexdigest()
    print(f"Overlay patch SHA-256: {overlay_hash} ({'MATCH' if overlay_hash == EXPECTED_PATCH_SHA256 else 'MISMATCH'})")
    print(f"External FMV patch SHA-256 (normalised): {external_hash} ({'MATCH' if external_hash == EXPECTED_EXTERNAL_FMV_PATCH_SHA256 else 'MISMATCH'})")
    print(f"External FMV patch raw SHA-256: {external_raw_hash}")
    previous_external_hash = hashlib.sha256(previous_external_patch).hexdigest()
    print(
        f"Previous external-FMV patch SHA-256: {previous_external_hash} "
        f"({'MATCH' if previous_external_hash == EXPECTED_PREVIOUS_EXTERNAL_FMV_PATCH_SHA256 else 'MISMATCH'})"
    )

    overlay_paths = patch_paths(overlay_patch)
    external_paths = patch_paths(external_patch)
    overlay_only_paths = overlay_paths - external_paths - EXTERNAL_FMV_HELPER_OWNED_PATHS

    print("\nReverse checks (PASS means that exact patch layer is present):")
    show_result("overlay/full", reverse_check(repo, overlay_patch))
    show_result("external-FMV/full", reverse_check(repo, external_patch))
    previous_paths = patch_paths(previous_external_patch)
    previous_without_main = _patch_subset(
        previous_external_patch, previous_paths - {"runtime/src/main.cpp"}
    )
    show_result("external-FMV/previous-revision", reverse_check(repo, previous_without_main))
    fmv_without_main = _patch_subset(external_patch, external_paths - {"runtime/src/main.cpp"})
    show_result("external-FMV/without-main.cpp", reverse_check(repo, fmv_without_main))
    overlay_only = _patch_subset(overlay_patch, overlay_only_paths)
    show_result("overlay/non-overlapping-FMV-files", reverse_check(repo, overlay_only))

    print("\nPer-file reverse checks:")
    for path in sorted(overlay_paths):
        one = _patch_subset(overlay_patch, {path})
        ok, detail = reverse_check(repo, one)
        print(f"overlay {'PASS' if ok else 'FAIL'} {path}")
        if detail and not ok:
            print("  " + detail.replace("\n", "\n  "))
    for path in sorted(external_paths):
        one = _patch_subset(external_patch, {path})
        ok, detail = reverse_check(repo, one)
        if not ok:
            print(f"FMV FAIL {path}")
            if detail:
                print("  " + detail.replace("\n", "\n  "))

    main_cpp = repo / "runtime/src/main.cpp"
    cmake_file = repo / "runtime/CMakeLists.txt"
    cosim_file = repo / "runtime/src/cosim_state.c"
    try:
        main_text = main_cpp.read_text(encoding="utf-8")
        cmake_text = cmake_file.read_text(encoding="utf-8")
        cosim_text = cosim_file.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"\nMARKER READ ERROR: {exc}")
    else:
        fmv_markers = ("gpu_fmv_hd_capture_native_frame(", "mdec_get_last_color_decode_source(")
        controller_markers = (
            'SDL_JOYSTICK_HIDAPI_FLYDIGI', "gamepad_candidates",
            "no SDL GameController for slot", "SDL_GameControllerOpen failed for slot",
            "Player %d source kind=",
        )
        hook = ("psx_fmv_provenance_invalidate_physical_range("
                "(uint32_t)s_inj_ram_phys, 1u);")
        print("\nLayer markers:")
        print(f"FMV main markers: {sum(m in main_text for m in fmv_markers)}/{len(fmv_markers)}")
        print(f"Controller main markers: {sum(m in main_text for m in controller_markers)}/{len(controller_markers)}")
        print(f"XA cadence CMake target: {'present' if 'xa_external_audio_cadence_test' in cmake_text else 'missing'}")
        print(f"CoSim FMV provenance hook occurrences: {cosim_text.count(hook)}")

    print("\nChanged overlay/FMV target paths:")
    all_targets = sorted(overlay_paths | external_paths)
    status = run_git(repo, "status", "--porcelain=v1", "--untracked-files=all", "--", *all_targets)
    status_text = status.stdout.decode("utf-8", "replace").strip()
    print(status_text if status_text else "<none>")
    print("\nThis diagnostic is read-only; it does not apply/revert patches or alter the build cache.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
