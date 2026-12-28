#!/usr/bin/env python3
"""Apply EsVb's pinned PSXRecomp overlay-validation correction safely."""
from __future__ import annotations
import argparse
import base64
import gzip
import hashlib
import re
import subprocess
import sys
import zlib
from pathlib import Path
from typing import Iterable, Optional, Set

EXPECTED_FRAMEWORK_COMMIT = "b55dd44151ba76cc5c2d8ba8ee32cec34e527300"
EXPECTED_PATCH_SHA256 = "1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5"
PATCH_ARCHIVE_RELATIVE = Path("patches/upstream/psxrecomp-overlay-validation-fix.patch.gz.b64")
EXTERNAL_FMV_PATCH_RELATIVE = Path("patches/upstream/psxrecomp-external-fmv.patch")
EXPECTED_EXTERNAL_FMV_PATCH_SHA256 = "043e19c0ec029447040a74add7f494ab8b92dff106fe6a27c8a2b8da22cfe090"
PREVIOUS_EXTERNAL_FMV_PATCH_RELATIVE = Path(
    "patches/upstream/psxrecomp-external-fmv-previous-32d1c4.patch"
)
EXPECTED_PREVIOUS_EXTERNAL_FMV_PATCH_SHA256 = "32d1c4ecc0eabef3d7ad4d13aa5a191c7f1acd15fdc74180f8fd7f6b3ce3ff5a"
LEGACY_EXTERNAL_FMV_CHANGED_PATHS = {
    "runtime/src/gpu_fmv_hd.c",
    "runtime/tests/test_gpu_fmv_hd.cpp",
    "runtime/src/mdec.c",
    "runtime/tests/test_mdec_mono_packing.c",
}
EXTERNAL_FMV_HELPER_OWNED_PATHS = {
    "runtime/src/cosim_state.c",
}
INDEXLESS_FMV_SEMANTIC_PATHS = {
    "runtime/src/gpu_fmv_hd.c",
    "runtime/tests/test_gpu_fmv_hd.cpp",
}


class PatchError(RuntimeError):
    """Raised when patch prerequisites or safe-application checks fail."""


def _git(repo: Path, *args: str, input_bytes: Optional[bytes] = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            ["git", "-C", str(repo), *args],
            input=input_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
    except FileNotFoundError as exc:
        raise PatchError("git executable was not found on PATH") from exc


def _git_text(repo: Path, *args: str) -> str:
    result = _git(repo, *args)
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise PatchError("git {} failed: {}".format(" ".join(args), detail))
    return result.stdout.decode("utf-8", errors="strict").strip()


def decode_patch_archive(archive_path: Path, expected_sha256: str = EXPECTED_PATCH_SHA256) -> bytes:
    try:
        encoded = archive_path.read_bytes().strip()
        patch = normalize_patch_bytes(gzip.decompress(base64.b64decode(encoded, validate=True)))
    except (OSError, ValueError, EOFError, gzip.BadGzipFile, zlib.error) as exc:
        raise PatchError("cannot decode archived overlay-validation patch: {}".format(exc)) from exc
    actual = hashlib.sha256(patch).hexdigest()
    if actual.lower() != expected_sha256.lower():
        raise PatchError("decompressed patch SHA-256 mismatch: expected {}, got {}".format(
            expected_sha256, actual))
    return patch


def normalize_patch_bytes(patch: bytes) -> bytes:
    """Canonicalize Windows and legacy line endings before hashing/applying patches."""
    return patch.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def patch_paths(patch: bytes) -> Set[str]:
    """Return safe repository-relative paths named by unified git diff headers."""
    patch = normalize_patch_bytes(patch)
    paths: Set[str] = set()
    for match in re.finditer(rb"^diff --git a/(.+?) b/(.+?)$", patch, flags=re.MULTILINE):
        for raw in match.groups():
            try:
                value = raw.decode("utf-8", errors="strict")
            except UnicodeDecodeError as exc:
                raise PatchError("patch contains a non-UTF-8 path") from exc
            path = Path(value)
            if path.is_absolute() or ".." in path.parts or not value or "\\" in value:
                raise PatchError("patch contains an unsafe repository path: {!r}".format(value))
            paths.add(path.as_posix())
    if not paths:
        raise PatchError("archived patch contains no git diff file headers")
    return paths


def _patch_subset(patch: bytes, selected_paths: Set[str]) -> bytes:
    """Keep complete file-diff sections whose path is in selected_paths."""
    patch = normalize_patch_bytes(patch)
    chunks = re.split(rb"(?=^diff --git )", patch, flags=re.MULTILINE)
    selected = []
    for chunk in chunks:
        match = re.search(rb"^diff --git a/(.+?) b/(.+?)$", chunk, flags=re.MULTILINE)
        if not match:
            continue
        try:
            old = match.group(1).decode("utf-8", errors="strict")
            new = match.group(2).decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise PatchError("external patch contains a non-UTF-8 path") from exc
        if old == new and new in selected_paths:
            selected.append(chunk)
    return b"".join(selected)



def _external_fmv_indexless_markers_present(gpu_text: str, gpu_test_text: str) -> bool:
    """Verify the current indexless STELLA mapper in the two evolved FMV files."""
    gpu_markers = (
        "if (setloc_lba == starts[i] || setloc_lba == starts[i] - 1)",
        "static const int32_t starts[] = { 55409, 69209, 83009 };",
        "int gpu_fmv_hd_get_stella_source_frame(",
    )
    test_markers = (
        "gpu_fmv_hd_get_stella_source_frame(",
        "SetLoc 55408 pre-roll selects external MP4 frame zero without index.bin",
        "83009",
    )
    return (
        all(marker in gpu_text for marker in gpu_markers)
        and gpu_text.count("gpu_fmv_hd_get_stella_source_frame(") >= 2
        and all(marker in gpu_test_text for marker in test_markers)
        and gpu_test_text.count("gpu_fmv_hd_get_stella_source_frame(") >= 4
    )


def _overlay_and_fmv_cosim_hooks_present(cosim_text: str) -> bool:
    """Require both exact hooks when the overlay and FMV layers share cosim_state.c."""
    overlay_hook = "psx_overlay_ram_write_notify((uint32_t)s_inj_ram_phys, 1u);"
    fmv_hook = (
        "psx_fmv_provenance_invalidate_physical_range("
        "(uint32_t)s_inj_ram_phys, 1u);"
    )
    return cosim_text.count(overlay_hook) == 1 and cosim_text.count(fmv_hook) == 1



def _external_fmv_main_layer_is_applied(repo: Path, patch: bytes, main_text: str) -> bool:
    """Recognize the FMV main.cpp hunk before or after Controller Input is layered."""
    fmv_markers = (
        "gpu_fmv_hd_capture_native_frame(",
        "mdec_get_last_color_decode_source(",
    )
    if not all(marker in main_text for marker in fmv_markers):
        return False

    main_patch = _patch_subset(patch, {"runtime/src/main.cpp"})
    if not main_patch:
        return False
    reverse = _git(
        repo, "apply", "--reverse", "--check", "-",
        input_bytes=main_patch,
    )
    if reverse.returncode == 0:
        # Exact previous-FMV main.cpp hunk is still present; Controller Input
        # has not changed the relevant source region yet.
        return True

    controller_markers = (
        "SDL_JOYSTICK_HIDAPI_FLYDIGI",
        "gamepad_candidates",
        "no SDL GameController for slot",
        "SDL_GameControllerOpen failed for slot",
        "Player %d source kind=",
    )
    return all(marker in main_text for marker in controller_markers)

def _previous_external_fmv_layer_is_applied(repo: Path, overlay_paths: Set[str]) -> bool:
    """Recognize the exact previous FMV patch revision before the CMake upgrade step."""
    previous_path = repo.parent / PREVIOUS_EXTERNAL_FMV_PATCH_RELATIVE
    current_path = repo.parent / EXTERNAL_FMV_PATCH_RELATIVE
    if not previous_path.is_file() or not current_path.is_file():
        return False
    try:
        previous_patch = normalize_patch_bytes(previous_path.read_bytes())
        current_patch = normalize_patch_bytes(current_path.read_bytes())
    except OSError:
        return False
    if hashlib.sha256(previous_patch).hexdigest() != EXPECTED_PREVIOUS_EXTERNAL_FMV_PATCH_SHA256:
        return False
    if hashlib.sha256(current_patch).hexdigest() != EXPECTED_EXTERNAL_FMV_PATCH_SHA256:
        return False

    def sections(patch: bytes) -> dict[str, bytes]:
        result: dict[str, bytes] = {}
        for chunk in re.split(rb"(?=^diff --git )", patch, flags=re.MULTILINE):
            match = re.search(rb"^diff --git a/(.+?) b/(.+?)$", chunk, flags=re.MULTILINE)
            if match:
                name = match.group(1).decode("utf-8", errors="strict")
                result[name] = chunk
        return result

    old_sections = sections(previous_patch)
    new_sections = sections(current_patch)
    if set(old_sections) != set(new_sections):
        return False
    changed = {name for name in old_sections if old_sections[name] != new_sections[name]}
    if changed != LEGACY_EXTERNAL_FMV_CHANGED_PATHS:
        return False

    old_paths = set(old_sections)
    old_without_main = _patch_subset(
        previous_patch, old_paths - {"runtime/src/main.cpp"}
    )
    if not old_without_main:
        return False
    old_reverse = _git(
        repo, "apply", "--reverse", "--check", "-",
        input_bytes=old_without_main
    )
    if old_reverse.returncode != 0:
        return False

    try:
        main_text = (repo / "runtime/src/main.cpp").read_text(encoding="utf-8")
        gpu_text = (repo / "runtime/src/gpu_fmv_hd.c").read_text(encoding="utf-8")
        mdec_text = (repo / "runtime/src/mdec.c").read_text(encoding="utf-8")
        gpu_test = (repo / "runtime/tests/test_gpu_fmv_hd.cpp").read_text(encoding="utf-8")
        mdec_test = (repo / "runtime/tests/test_mdec_mono_packing.c").read_text(encoding="utf-8")
        cmake_text = (repo / "runtime/CMakeLists.txt").read_text(encoding="utf-8")
        cosim_text = (repo / "runtime/src/cosim_state.c").read_text(encoding="utf-8")
    except OSError:
        return False

    if not _external_fmv_main_layer_is_applied(repo, previous_patch, main_text):
        return False
    if "if (setloc_lba == starts[i] - 1)" not in gpu_text:
        return False
    if "setloc_lba == starts[i] ||" in gpu_text:
        return False
    if "mdec.decode_stop_reason != MDEC_STOP_INPUT_END" not in mdec_text:
        return False
    if "test_color_source_terminal_alignment" in mdec_test:
        return False
    if "first SetLoc at the first A/V sector maps directly" in gpu_test:
        return False
    helper_hook = ("psx_fmv_provenance_invalidate_physical_range("
                   "(uint32_t)s_inj_ram_phys, 1u);")
    if ("xa_external_audio_cadence_test" not in cmake_text
            or not _overlay_and_fmv_cosim_hooks_present(cosim_text)):
        return False

    external_paths = set(new_sections)
    overlay_only_paths = overlay_paths - external_paths - EXTERNAL_FMV_HELPER_OWNED_PATHS
    if not overlay_only_paths:
        return False
    overlay_only_patch = _patch_subset(
        decode_patch_archive(repo.parent / PATCH_ARCHIVE_RELATIVE),
        overlay_only_paths
    )
    if not overlay_only_patch:
        return False
    overlay_reverse = _git(
        repo, "apply", "--reverse", "--check", "-",
        input_bytes=overlay_only_patch
    )
    return overlay_reverse.returncode == 0


def _external_fmv_layer_is_applied(repo: Path, overlay_paths: Set[str]) -> bool:
    """Recognize overlay + current indexless FMV layers with exact checks on all other files."""
    external_path = repo.parent / EXTERNAL_FMV_PATCH_RELATIVE
    if not external_path.is_file():
        return False
    try:
        external_patch = normalize_patch_bytes(external_path.read_bytes())
    except OSError:
        return False
    if hashlib.sha256(external_patch).hexdigest() != EXPECTED_EXTERNAL_FMV_PATCH_SHA256:
        return False

    external_paths = patch_paths(external_patch)
    try:
        gpu_text = (repo / "runtime/src/gpu_fmv_hd.c").read_text(encoding="utf-8")
        gpu_test = (repo / "runtime/tests/test_gpu_fmv_hd.cpp").read_text(encoding="utf-8")
    except OSError:
        return False
    if not _external_fmv_indexless_markers_present(gpu_text, gpu_test):
        # Preserve recognition of the exact archived predecessor so the
        # external-FMV patcher can perform its separately guarded upgrade.
        if _previous_external_fmv_layer_is_applied(repo, overlay_paths):
            return True
        return False

    # These two files contain the current indexless SetLoc/frame-map revision.
    # Their semantic markers are checked above; every other FMV file remains
    # protected by an exact reverse-check against the pinned unified diff.
    external_without_indexless = _patch_subset(
        external_patch, external_paths - INDEXLESS_FMV_SEMANTIC_PATHS
    )
    if not external_without_indexless:
        return False
    external_reverse = _git(
        repo, "apply", "--reverse", "--check", "-",
        input_bytes=external_without_indexless
    )
    if external_reverse.returncode != 0:
        # A later title-local controller patch may overlap main.cpp. Accept
        # only that additional known layer, after checking every other FMV
        # hunk and requiring the complete controller marker set.
        external_without_controller = _patch_subset(
            external_patch,
            external_paths - INDEXLESS_FMV_SEMANTIC_PATHS - {"runtime/src/main.cpp"}
        )
        if not external_without_controller:
            return False
        external_reverse = _git(
            repo, "apply", "--reverse", "--check", "-",
            input_bytes=external_without_controller
        )
        if external_reverse.returncode != 0:
            return False
        try:
            main_text = (repo / "runtime" / "src" / "main.cpp").read_text(encoding="utf-8")
        except OSError:
            return False
        layered_main_markers = (
            "gpu_fmv_hd_capture_native_frame(",
            "mdec_get_last_color_decode_source(",
            "SDL_JOYSTICK_HIDAPI_FLYDIGI",
            "gamepad_candidates",
            "no SDL GameController for slot",
            "SDL_GameControllerOpen failed for slot",
            "Player %d source kind=",
        )
        if not all(marker in main_text for marker in layered_main_markers):
            return False

    try:
        cmake_text = (repo / "runtime" / "CMakeLists.txt").read_text(encoding="utf-8")
        cosim_text = (repo / "runtime" / "src" / "cosim_state.c").read_text(encoding="utf-8")
    except OSError:
        return False
    if ("xa_external_audio_cadence_test" not in cmake_text
            or not _overlay_and_fmv_cosim_hooks_present(cosim_text)):
        return False

    # CMakeLists.txt is checked here too: the FMV helper's XA test insertion
    # is outside the pinned overlay hunk and remains reverse-applicable.
    overlay_only_paths = (
        overlay_paths - external_paths - EXTERNAL_FMV_HELPER_OWNED_PATHS
    )
    if not overlay_only_paths:
        return False
    overlay_only_patch = _patch_subset(
        decode_patch_archive(repo.parent / PATCH_ARCHIVE_RELATIVE),
        overlay_only_paths
    )
    if not overlay_only_patch:
        return False
    overlay_reverse = _git(
        repo, "apply", "--reverse", "--check", "-",
        input_bytes=overlay_only_patch
    )
    return overlay_reverse.returncode == 0


def _overlay_layer_is_applied(repo: Path, overlay_paths: Set[str]) -> bool:
    """Recognize the pinned overlay layer independently of FMV patch completion.

    CMake applies Overlay before External FMV. A previous configure may have
    completed the overlay layer and then stopped while the FMV helper was
    installing its separate hook or test target. In that state, rerunning
    Overlay must be idempotent so the FMV patcher can safely resume.
    """
    archive_path = repo.parent / PATCH_ARCHIVE_RELATIVE
    try:
        overlay_patch = decode_patch_archive(archive_path)
        cosim_text = (repo / "runtime/src/cosim_state.c").read_text(encoding="utf-8")
    except (OSError, PatchError):
        return False

    overlay_hook = "psx_overlay_ram_write_notify((uint32_t)s_inj_ram_phys, 1u);"
    fmv_hook = (
        "psx_fmv_provenance_invalidate_physical_range("
        "(uint32_t)s_inj_ram_phys, 1u);"
    )
    # The Overlay notification is mandatory. The FMV hook is a later,
    # independently managed layer and may be absent or present exactly once.
    if cosim_text.count(overlay_hook) != 1 or cosim_text.count(fmv_hook) > 1:
        return False

    paths = patch_paths(overlay_patch)
    if not paths or (overlay_paths and paths != overlay_paths):
        return False
    # FMV owns the additional CoSim hook. Verify every other overlay hunk
    # exactly, including files that are also touched by the FMV patch.
    overlay_without_cosim = _patch_subset(
        overlay_patch, paths - EXTERNAL_FMV_HELPER_OWNED_PATHS
    )
    if not overlay_without_cosim:
        return False
    reverse = _git(
        repo, "apply", "--reverse", "--check", "-",
        input_bytes=overlay_without_cosim
    )
    return reverse.returncode == 0


def _changed_paths(repo: Path) -> Set[str]:
    names: Set[str] = set()
    for args in (("diff", "--name-only"), ("diff", "--cached", "--name-only")):
        output = _git_text(repo, *args)
        if output:
            names.update(line.strip() for line in output.splitlines() if line.strip())
    return names


def apply_patch_bytes(repo: Path, patch: bytes, *,
                      expected_commit: str = EXPECTED_FRAMEWORK_COMMIT,
                      expected_patch_sha256: str = EXPECTED_PATCH_SHA256) -> str:
    """Apply patch exactly once, refusing wrong pins and overlapping local edits."""
    repo = repo.resolve()
    if not (repo / ".git").exists():
        raise PatchError("PSXRecomp target is not a Git checkout: {}".format(repo))
    head = _git_text(repo, "rev-parse", "HEAD")
    if head != expected_commit:
        raise PatchError("PSXRecomp revision mismatch: expected {}, got {}".format(expected_commit, head))
    actual_hash = hashlib.sha256(patch).hexdigest()
    if actual_hash.lower() != expected_patch_sha256.lower():
        raise PatchError("patch SHA-256 mismatch: expected {}, got {}".format(
            expected_patch_sha256, actual_hash))

    touched = patch_paths(patch)
    reverse = _git(repo, "apply", "--reverse", "--check", "-", input_bytes=patch)
    if reverse.returncode == 0:
        return "already applied"
    if _external_fmv_layer_is_applied(repo, touched):
        return "already applied (external FMV layered)"
    if _overlay_layer_is_applied(repo, touched):
        return "already applied (overlay layer; FMV patcher may resume)"

    overlap = touched.intersection(_changed_paths(repo))
    if overlap:
        raise PatchError("refusing to overwrite local changes in patch targets: {}".format(
            ", ".join(sorted(overlap))))

    check = _git(repo, "apply", "--check", "-", input_bytes=patch)
    if check.returncode != 0:
        detail = check.stderr.decode("utf-8", errors="replace").strip()
        raise PatchError("patch does not apply cleanly to the pinned source: {}".format(detail))
    applied = _git(repo, "apply", "-", input_bytes=patch)
    if applied.returncode != 0:
        detail = applied.stderr.decode("utf-8", errors="replace").strip()
        raise PatchError("git apply failed: {}".format(detail))
    verify = _git(repo, "apply", "--reverse", "--check", "-", input_bytes=patch)
    if verify.returncode != 0:
        detail = verify.stderr.decode("utf-8", errors="replace").strip()
        raise PatchError("post-apply reverse-check failed: {}".format(detail))
    return "applied"


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, type=Path, help="pinned PSXRecomp checkout")
    parser.add_argument("--archive", type=Path,
        default=Path(__file__).resolve().parents[2] / PATCH_ARCHIVE_RELATIVE,
        help="optional path to the archived gzip+base64 patch")
    args = parser.parse_args(argv)
    try:
        patch = decode_patch_archive(args.archive)
        result = apply_patch_bytes(args.target, patch)
    except PatchError as exc:
        print("EsVb overlay patch: ERROR: {}".format(exc), file=sys.stderr)
        return 2
    print("EsVb overlay patch: {} (PSXRecomp {}, SHA-256 {})".format(
        result, EXPECTED_FRAMEWORK_COMMIT, EXPECTED_PATCH_SHA256))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
