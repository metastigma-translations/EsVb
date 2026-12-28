#!/usr/bin/env python3
"""Apply Vulkan presentation support for EsVb's external FMV provider."""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

EXPECTED_FRAMEWORK_REVISION = "b55dd44151ba76cc5c2d8ba8ee32cec34e527300"
EXPECTED_PATCH_SHA256 = "8469a31c8f0fb872cc62b5d7fa4788d13449e7c22a1050b3333da676430f0085"
PREVIOUS_PATCH_SHA256 = "895822b007edc54d7600bde999989e2c19ee3c546617960dcee519a3ad9e211e"
PREVIOUS_PATCH_FILENAME = "psxrecomp-external-fmv-vulkan-previous.patch"
ALLOWED_PATHS = {
    "runtime/include/gpu_vk_renderer.h",
    "runtime/src/gpu_vk_renderer.c",
    "runtime/src/main.cpp",
}
LAYERED_MAIN_MARKERS = (
    "gpu_fmv_hd_capture_native_frame(",
    "mdec_get_last_color_decode_source(",
    "SDL_JOYSTICK_HIDAPI_FLYDIGI",
    "gamepad_candidates",
    "Player %d source kind=",
)


def run_git(repo: Path, *args: str, input_text: str | None = None,
            check: bool = True) -> subprocess.CompletedProcess[str]:
    # Git patches are byte streams, not text input. On Windows, text=True
    # translates LF to CRLF on stdin and makes valid LF patch context fail.
    # Encode explicitly and decode captured output only for diagnostics.
    input_bytes = input_text.encode("utf-8") if input_text is not None else None
    raw = subprocess.run(
        ["git", "-C", str(repo), *args],
        input=input_bytes,
        text=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    result = subprocess.CompletedProcess(
        raw.args,
        raw.returncode,
        raw.stdout.decode("utf-8", errors="replace"),
        raw.stderr.decode("utf-8", errors="replace"),
    )
    if check and result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"git {' '.join(args)} failed ({result.returncode}): {detail}")
    return result


def patch_paths(patch: str) -> set[str]:
    paths: set[str] = set()
    for line in patch.replace("\r\n", "\n").replace("\r", "\n").splitlines():
        if not line.startswith("diff --git "):
            continue
        parts = line.split()
        if (len(parts) != 4 or not parts[2].startswith("a/")
                or not parts[3].startswith("b/")):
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



def _restore_previous_layer(
    framework: Path, previous_patch: str, current_patch: str, *,
    current_may_be_applied: bool,
) -> None:
    """Restore the known previous layer if a guarded upgrade cannot complete."""
    if current_may_be_applied:
        current_reverse = run_git(
            framework, "apply", "--reverse", "--check", "-",
            input_text=current_patch, check=False,
        )
        if current_reverse.returncode == 0:
            run_git(framework, "apply", "--reverse", "-",
                    input_text=current_patch)
    previous_check = run_git(
        framework, "apply", "--check", "-", input_text=previous_patch,
        check=False,
    )
    if previous_check.returncode:
        detail = (previous_check.stderr or previous_check.stdout).strip()
        raise RuntimeError(
            "Cannot restore the verified previous Vulkan-FMV layer after "
            f"upgrade failure: {detail}"
        )
    run_git(framework, "apply", "-", input_text=previous_patch)
    restored = run_git(
        framework, "apply", "--reverse", "--check", "-",
        input_text=previous_patch, check=False,
    )
    if restored.returncode:
        detail = (restored.stderr or restored.stdout).strip()
        raise RuntimeError(
            "Previous Vulkan-FMV layer restoration could not be verified: "
            f"{detail}"
        )


def _matches_head_text(framework: Path, relative_path: str) -> bool:
    """Compare with HEAD while allowing only CR-at-EOL checkout differences."""
    exact = run_git(
        framework, "diff", "--quiet", "HEAD", "--", relative_path,
        check=False,
    )
    if exact.returncode == 0:
        return True
    if exact.returncode != 1:
        return False
    normalized = run_git(
        framework, "diff", "--ignore-cr-at-eol", "--quiet", "HEAD", "--",
        relative_path, check=False,
    )
    return normalized.returncode == 0


def upgrade_previous_layer(
    framework: Path, previous_patch: str, current_patch: str,
) -> bool:
    """Upgrade only the exact archived patch; preserve any other local edits."""
    previous_reverse = run_git(
        framework, "apply", "--reverse", "--check", "-",
        input_text=previous_patch, check=False,
    )
    if previous_reverse.returncode:
        return False

    # Remove only the exact archived version. The two renderer files must then
    # be pristine; main.cpp must still contain the independently applied FMV
    # and Controller layers. This rejects unrelated edits in any target file.
    run_git(framework, "apply", "--reverse", "-", input_text=previous_patch)
    renderer_residuals = [
        path for path in (
            "runtime/include/gpu_vk_renderer.h",
            "runtime/src/gpu_vk_renderer.c",
        )
        if not _matches_head_text(framework, path)
    ]
    main_text = (framework / "runtime/src/main.cpp").read_text(encoding="utf-8")
    if renderer_residuals or not all(
        marker in main_text for marker in LAYERED_MAIN_MARKERS
    ):
        _restore_previous_layer(
            framework, previous_patch, current_patch,
            current_may_be_applied=False,
        )
        return False

    checked = run_git(
        framework, "apply", "--check", "-", input_text=current_patch,
        check=False,
    )
    if checked.returncode:
        _restore_previous_layer(
            framework, previous_patch, current_patch,
            current_may_be_applied=False,
        )
        return False

    applied = run_git(
        framework, "apply", "-", input_text=current_patch, check=False,
    )
    if applied.returncode:
        _restore_previous_layer(
            framework, previous_patch, current_patch,
            current_may_be_applied=True,
        )
        detail = (applied.stderr or applied.stdout).strip()
        raise RuntimeError(
            "Vulkan-FMV upgrade failed; the verified previous layer was "
            f"restored: {detail}"
        )

    verified = run_git(
        framework, "apply", "--reverse", "--check", "-",
        input_text=current_patch, check=False,
    )
    if verified.returncode:
        _restore_previous_layer(
            framework, previous_patch, current_patch,
            current_may_be_applied=True,
        )
        detail = (verified.stderr or verified.stdout).strip()
        raise RuntimeError(
            "Vulkan-FMV upgrade verification failed; the verified previous "
            f"layer was restored: {detail}"
        )
    run_git(framework, "diff", "--check")
    return True


def apply_patch(framework: Path, patch_file: Path) -> str:
    framework = framework.resolve()
    patch_file = patch_file.resolve()
    if not framework.is_dir() or not patch_file.is_file():
        raise RuntimeError("Framework directory or Vulkan-FMV patch is missing.")

    revision = run_git(framework, "rev-parse", "HEAD").stdout.strip()
    if revision != EXPECTED_FRAMEWORK_REVISION:
        raise RuntimeError(
            f"Wrong PSXRecomp revision: expected {EXPECTED_FRAMEWORK_REVISION}, got {revision}"
        )

    patch_bytes = patch_file.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    actual_sha = hashlib.sha256(patch_bytes).hexdigest()
    if actual_sha != EXPECTED_PATCH_SHA256:
        raise RuntimeError(
            f"Vulkan-FMV patch SHA-256 mismatch: expected {EXPECTED_PATCH_SHA256}, got {actual_sha}"
        )
    patch = patch_bytes.decode("utf-8", errors="strict")
    paths = patch_paths(patch)
    if paths != ALLOWED_PATHS:
        raise RuntimeError(f"Patch path set is incomplete: {sorted(paths)}")

    reverse = run_git(framework, "apply", "--reverse", "--check", "-",
                      input_text=patch, check=False)
    if reverse.returncode == 0:
        run_git(framework, "diff", "--check")
        return "already applied"

    dirty_output = run_git(
        framework, "status", "--porcelain=v1", "--untracked-files=no", "--",
        *sorted(paths)
    ).stdout
    dirty_paths = {
        line[3:].strip() for line in dirty_output.splitlines()
        if len(line) >= 4 and line.strip()
    }
    # CMake may encounter a Vulkan layer installed by the immediately
    # previous EsVb patch revision. Upgrade only if that complete archived
    # patch reverse-checks, then verify its removal leaves the renderer files
    # pristine and the independent FMV/Controller markers intact.
    if dirty_paths == ALLOWED_PATHS:
        previous_file = patch_file.with_name(PREVIOUS_PATCH_FILENAME)
        if previous_file.is_file():
            previous_bytes = previous_file.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
            previous_sha = hashlib.sha256(previous_bytes).hexdigest()
            if previous_sha == PREVIOUS_PATCH_SHA256:
                previous_patch = previous_bytes.decode("utf-8", errors="strict")
                if patch_paths(previous_patch) == ALLOWED_PATHS and upgrade_previous_layer(
                    framework, previous_patch, patch
                ):
                    return "upgraded previous version"

    # The base FMV and controller patches intentionally modify main.cpp before
    # this layer. Accept only that exact layered state; the Vulkan files must
    # still be clean, and git apply must independently prove every hunk.
    if dirty_paths:
        if dirty_paths != {"runtime/src/main.cpp"}:
            raise RuntimeError(
                "Refusing to overwrite unverified Vulkan-FMV target changes: "
                + dirty_output.strip()
            )
        main_path = framework / "runtime/src/main.cpp"
        main_text = main_path.read_text(encoding="utf-8")
        if not all(marker in main_text for marker in LAYERED_MAIN_MARKERS):
            raise RuntimeError(
                "main.cpp is modified, but the exact FMV + controller patch layers "
                "could not be verified; refusing to layer Vulkan presentation."
            )

    checked = run_git(framework, "apply", "--check", "-", input_text=patch, check=False)
    if checked.returncode:
        detail = (checked.stderr or checked.stdout).strip()
        raise RuntimeError("Vulkan-FMV patch does not apply to the pinned layered runtime: " + detail)

    run_git(framework, "apply", "-", input_text=patch)
    verified = run_git(framework, "apply", "--reverse", "--check", "-",
                       input_text=patch, check=False)
    if verified.returncode:
        detail = (verified.stderr or verified.stdout).strip()
        raise RuntimeError("Vulkan-FMV post-apply reverse-check failed: " + detail)
    run_git(framework, "diff", "--check")
    return "applied"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--framework", type=Path, required=True,
                        help="Path to the pinned PSXRecomp checkout")
    parser.add_argument("--patch", type=Path,
                        help="Patch file (defaults to patches/upstream/psxrecomp-external-fmv-vulkan.patch)")
    args = parser.parse_args()
    default_patch = Path(__file__).resolve().parents[2] / "patches/upstream/psxrecomp-external-fmv-vulkan.patch"
    result = apply_patch(args.framework, args.patch or default_patch)
    print(f"external FMV Vulkan presentation patch: {result}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
