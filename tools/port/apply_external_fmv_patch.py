#!/usr/bin/env python3
"""Apply the pinned external-FMV runtime patch to the PSXRecomp submodule."""
from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import re
import subprocess
import sys
from pathlib import Path

EXPECTED_FRAMEWORK_REVISION = "b55dd44151ba76cc5c2d8ba8ee32cec34e527300"
OVERLAY_PATCH_ARCHIVE = Path("patches/upstream/psxrecomp-overlay-validation-fix.patch.gz.b64")
EXPECTED_OVERLAY_PATCH_SHA256 = "1c359a849c7acb1b4de6767e1e2e70453a82a0973d021cce6dd590ad3bfda0a5"
EXPECTED_EXTERNAL_FMV_PATCH_SHA256 = "043e19c0ec029447040a74add7f494ab8b92dff106fe6a27c8a2b8da22cfe090"
GIT_APPLY_TIMEOUT_SECONDS = 30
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
OVERLAY_SHARED_FMV_PATHS = {
    "runtime/src/memory.c",
    "runtime/src/overlay_loader.c",
    "runtime/tests/test_psx_ram_runtime_map.c",
}
FMV_MAIN_MARKERS = (
    "gpu_fmv_hd_capture_native_frame(",
    "mdec_get_last_color_decode_source(",
)
CONTROLLER_ONLY_MAIN_MARKERS = (
    "SDL_JOYSTICK_HIDAPI_FLYDIGI",
    "gamepad_candidates",
    "no SDL GameController for slot",
    "SDL_GameControllerOpen failed for slot",
    "Player %d source kind=",
)
CONTROLLER_LAYERED_MAIN_MARKERS = FMV_MAIN_MARKERS + CONTROLLER_ONLY_MAIN_MARKERS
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
    "runtime/src/dma.c",
    "runtime/include/cdrom.h",
    "runtime/tests/test_cdrom_sector_fifo.c",
    "runtime/tests/test_cdrom_explicit_seek.c",
    "runtime/tests/test_cdrom_getlocl.c",
    "runtime/tests/test_cdrom_subq_position.c",
    "runtime/tests/test_cdrom_getlocl_no_header.c",
    "runtime/tests/test_ps1b109_seekp_head.c",
    "runtime/tests/test_cdrom_boot_model.c",
    "runtime/tests/test_cdrom_source_explicit_timing.c",
    "runtime/tests/test_cdrom_implicit_seek.c",
    "runtime/tests/test_cdrom_exception_hold.c",
    "runtime/tests/test_cdrom_busysts.c",
    "runtime/tests/test_cdrom_implicit_seek_origin.c",
    "runtime/tests/test_cdrom_c_fixture_replay.c",
    "runtime/include/psx_memory.h",
    "runtime/src/memory.c",
    "runtime/src/boot_state.c",
    "runtime/src/render_pass.c",
    "runtime/src/overlay_loader.c",
    "runtime/src/text_xlate.cpp",
    "runtime/tests/test_psx_ram_runtime_map.c",
}


def normalize_patch_bytes(patch: bytes) -> bytes:
    """Canonicalize Windows and legacy line endings before hashing/applying."""
    return patch.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def normalize_patch_text(patch: str) -> str:
    return patch.replace("\r\n", "\n").replace("\r", "\n")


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
    patch_text = normalize_patch_text(patch_text)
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


def _patch_subset(patch_text: str, selected_paths: set[str]) -> str:
    """Keep complete unified-diff sections for the selected repository paths."""
    patch_text = normalize_patch_text(patch_text)
    chunks = re.split(r"(?=^diff --git )", patch_text, flags=re.MULTILINE)
    selected: list[str] = []
    for chunk in chunks:
        match = re.search(r"^diff --git a/(.+?) b/(.+?)$", chunk, flags=re.MULTILINE)
        if not match:
            continue
        old_path, new_path = match.groups()
        if old_path == new_path and new_path in selected_paths:
            selected.append(chunk)
    return "".join(selected)


def _indexless_fmv_layer_markers_present(gpu_text: str, gpu_test_text: str) -> bool:
    """Require the current three-stream indexless mapper before skipping its diff sections."""
    gpu_markers = (
        "if (setloc_lba == starts[i] || setloc_lba == starts[i] - 1)",
        "static const int32_t starts[] = { 55409, 69209, 83009 };",
        "int gpu_fmv_hd_get_stella_source_frame(",
    )
    test_markers = (
        "gpu_fmv_hd_get_stella_source_frame(",
        "83009",
    )
    legacy_preroll_test = (
        "SetLoc 55408 pre-roll selects external MP4 frame zero without index.bin"
        in gpu_test_text
    )
    explicit_preroll_test = all(marker in gpu_test_text for marker in (
        "gpu_fmv_hd_get_stella_stream_start_from_setloc(55408, &source_start_from_setloc)",
        "source_start_from_setloc == 55409",
        "first game SetLoc pre-roll maps to the first STELLA A/V sector",
    ))
    return (
        all(marker in gpu_text for marker in gpu_markers)
        and gpu_text.count("gpu_fmv_hd_get_stella_source_frame(") >= 2
        and all(marker in gpu_test_text for marker in test_markers)
        and gpu_test_text.count("gpu_fmv_hd_get_stella_source_frame(") >= 4
        and (legacy_preroll_test or explicit_preroll_test)
    )


def _overlay_and_fmv_cosim_hooks_present(cosim_text: str) -> bool:
    overlay_hook = "psx_overlay_ram_write_notify((uint32_t)s_inj_ram_phys, 1u);"
    fmv_hook = (
        "psx_fmv_provenance_invalidate_physical_range("
        "(uint32_t)s_inj_ram_phys, 1u);"
    )
    return cosim_text.count(overlay_hook) == 1 and cosim_text.count(fmv_hook) == 1


def _overlay_cosim_layer_is_safe_for_fmv_apply(cosim_text: str) -> bool:
    """Accept the overlay hook with zero or one later FMV hook, never duplicates."""
    overlay_hook = "psx_overlay_ram_write_notify((uint32_t)s_inj_ram_phys, 1u);"
    fmv_hook = (
        "psx_fmv_provenance_invalidate_physical_range("
        "(uint32_t)s_inj_ram_phys, 1u);"
    )
    return cosim_text.count(overlay_hook) == 1 and cosim_text.count(fmv_hook) <= 1



def _fmv_main_layer_is_applied(
    framework: Path, patch_text: str, main_text: str, *, allow_controller_layer: bool = True
) -> bool:
    """Verify the FMV main.cpp hunk before Controller, or recognize its later overlay."""
    if not all(marker in main_text for marker in FMV_MAIN_MARKERS):
        return False

    main_patch = _patch_subset(patch_text, {"runtime/src/main.cpp"})
    if not main_patch:
        return False
    reverse = _git_apply_patch(framework, main_patch, reverse=True, check=True)
    if reverse.returncode == 0:
        # Exact FMV hunk is still present. This is the normal CMake state before
        # ApplyControllerInputPatch.cmake edits the same main.cpp file.
        return True
    if not allow_controller_layer:
        return False
    # After Controller Input modifies main.cpp, the exact FMV hunk no longer
    # reverse-checks. Accept only the complete known later-layer marker set.
    return all(marker in main_text for marker in CONTROLLER_ONLY_MAIN_MARKERS)


def _fmv_patch_is_applied_without_controller(framework: Path, patch_text: str) -> bool:
    """Recognize the current indexless FMV patch before Controller Input is layered."""
    if hashlib.sha256(patch_text.encode("utf-8")).hexdigest() != EXPECTED_EXTERNAL_FMV_PATCH_SHA256:
        return False
    try:
        main_text = (framework / "runtime/src/main.cpp").read_text(encoding="utf-8")
        gpu_text = (framework / "runtime/src/gpu_fmv_hd.c").read_text(encoding="utf-8")
        gpu_test_text = (framework / "runtime/tests/test_gpu_fmv_hd.cpp").read_text(encoding="utf-8")
    except OSError:
        return False
    if not _fmv_main_layer_is_applied(
        framework, patch_text, main_text, allow_controller_layer=False
    ):
        return False
    if not _indexless_fmv_layer_markers_present(gpu_text, gpu_test_text):
        return False

    paths = patch_paths(patch_text)
    non_semantic_patch = _patch_subset(
        patch_text,
        paths - {
            "runtime/src/main.cpp",
            "runtime/src/gpu_fmv_hd.c",
            "runtime/tests/test_gpu_fmv_hd.cpp",
        },
    )
    if not non_semantic_patch:
        return False
    result = _git_apply_patch(
        framework, non_semantic_patch, reverse=True, check=True
    )
    return result.returncode == 0

def _fmv_patch_is_applied_with_controller(framework: Path, patch_text: str) -> bool:
    """Recognize FMV + controller after exact checks of the evolved indexless files."""
    if hashlib.sha256(patch_text.encode("utf-8")).hexdigest() != EXPECTED_EXTERNAL_FMV_PATCH_SHA256:
        return False
    try:
        main_text = (framework / "runtime" / "src" / "main.cpp").read_text(encoding="utf-8")
        gpu_text = (framework / "runtime" / "src" / "gpu_fmv_hd.c").read_text(encoding="utf-8")
        gpu_test_text = (framework / "runtime" / "tests" / "test_gpu_fmv_hd.cpp").read_text(encoding="utf-8")
    except OSError:
        return False
    if not all(marker in main_text for marker in CONTROLLER_LAYERED_MAIN_MARKERS):
        return False
    if not _indexless_fmv_layer_markers_present(gpu_text, gpu_test_text):
        return False

    paths = patch_paths(patch_text)
    # The two semantic files carry a later, explicitly verified indexless
    # revision. main.cpp is owned by the later controller layer. Check every
    # remaining FMV patch section byte-for-byte before accepting the stack.
    non_controller_patch = _patch_subset(
        patch_text,
        paths - {"runtime/src/main.cpp"} - {
            "runtime/src/gpu_fmv_hd.c",
            "runtime/tests/test_gpu_fmv_hd.cpp",
        }
    )
    if not non_controller_patch:
        return False
    result = _git_apply_patch(
        framework, non_controller_patch, reverse=True, check=True
    )
    return result.returncode == 0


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




def ensure_cosim_fmv_provenance_hook(framework: Path) -> bool:
    """Add the gate-4 raw-writer invalidation on pristine and overlay sources.

    Linux applies EsVb's pinned overlay patch before this patch; Windows checks
    the FMV patch against the pristine pin. The overlay adds a notification
    before this write on Linux, so this exact post-write anchor avoids a
    platform-specific unified-diff hunk and preserves the overlay notification.
    """
    source = framework / "runtime" / "src" / "cosim_state.c"
    if not source.is_file():
        raise RuntimeError("Pinned cosim_state.c is missing.")

    content = source.read_text(encoding="utf-8")
    raw_writer = re.compile(
        r"(?m)^(?P<indent>[ \t]*)ram\[s_inj_ram_phys\]\s*\^=\s*s_inj_ram_xor;"
        r"[ \t]*(?:\r?\n[ \t]*)?"
        r"cosim_note_ram_write\(\(uint32_t\)s_inj_ram_phys,\s*1\);[ \t]*\r?\n"
    )
    matches = list(raw_writer.finditer(content))
    hook = (
        "        psx_fmv_provenance_invalidate_physical_range("
        "(uint32_t)s_inj_ram_phys, 1u);\n"
    )
    if len(matches) != 1:
        raise RuntimeError(
            "Could not uniquely locate the pinned cosim raw RAM writer."
        )
    anchor = matches[0].group(0)

    if hook in content:
        if content.count(hook) != 1 or content.count(anchor + hook) != 1:
            raise RuntimeError(
                "Existing cosim provenance hook is duplicated or misplaced."
            )
        return False

    # A dirty cosim file is valid only when the exact EsVb overlay patch is
    # present. This rejects unrelated local edits before the helper writes it.
    if (framework / ".git").exists():
        dirty = run_git(
            framework, "status", "--porcelain=v1", "--",
            "runtime/src/cosim_state.c"
        ).stdout.strip()
        if dirty and not _verified_overlay_overlap(
            framework, {"runtime/src/cosim_state.c"}
        ):
            raise RuntimeError(
                "Refusing to add cosim provenance hook over unverified changes: "
                + dirty
            )

    updated = content.replace(anchor, anchor + hook, 1)
    temporary = source.with_name(source.name + ".external-fmv.tmp")
    temporary.write_text(updated, encoding="utf-8")
    temporary.replace(source)
    return True


def _overlay_patch_paths(patch: bytes) -> set[str]:
    paths: set[str] = set()
    for line in patch.decode("utf-8").splitlines():
        if not line.startswith("diff --git "):
            continue
        parts = line.split()
        if len(parts) != 4 or not parts[2].startswith("a/") or not parts[3].startswith("b/"):
            raise RuntimeError(f"Malformed pinned overlay patch header: {line}")
        old_path, new_path = parts[2][2:], parts[3][2:]
        if old_path != new_path:
            raise RuntimeError(f"Rename/delete in pinned overlay patch is not permitted: {line}")
        paths.add(new_path)
    return paths


def _verified_overlay_overlap(framework: Path, overlap: set[str]) -> bool:
    """Verify the pinned overlay layer while allowing only its known FMV hook in cosim."""
    if not overlap:
        return True
    archive = framework.parent / OVERLAY_PATCH_ARCHIVE
    if not archive.is_file():
        return False
    try:
        encoded = archive.read_bytes().strip()
        patch = gzip.decompress(base64.b64decode(encoded, validate=True))
    except Exception:
        return False
    if hashlib.sha256(patch).hexdigest() != EXPECTED_OVERLAY_PATCH_SHA256:
        return False
    overlay_paths = _overlay_patch_paths(patch)
    if not overlap.issubset(overlay_paths):
        return False

    try:
        cosim_text = (framework / "runtime" / "src" / "cosim_state.c").read_text(encoding="utf-8")
    except OSError:
        return False
    if not _overlay_cosim_layer_is_safe_for_fmv_apply(cosim_text):
        return False

    # The FMV patcher may append its provenance hook after the overlay's
    # notification. Exclude only the shared cosim file and reverse-check every
    # other exact overlay hunk, including runtime/CMakeLists.txt.
    overlay_without_cosim = _patch_subset(
        patch.decode("utf-8", errors="strict"),
        overlay_paths - {"runtime/src/cosim_state.c"},
    )
    if not overlay_without_cosim:
        return False
    reverse = _git_apply_patch(
        framework, overlay_without_cosim, reverse=True, check=True
    )
    return reverse.returncode == 0


def _patch_added_lines_present(
    framework: Path, patch_text: str, selected_paths: set[str]
) -> bool:
    """Verify all nonblank added FMV lines in files shared with Overlay."""
    sections = _patch_sections_by_path(patch_text)
    for path in selected_paths:
        section = sections.get(path)
        target = framework / path
        if not section or not target.is_file():
            return False
        expected = [
            line[1:]
            for line in section.splitlines()
            if line.startswith("+") and not line.startswith("+++") and line[1:].strip()
        ]
        actual_lines = target.read_text(encoding="utf-8").splitlines()
        actual_counts: dict[str, int] = {}
        for line in actual_lines:
            actual_counts[line] = actual_counts.get(line, 0) + 1
        expected_counts: dict[str, int] = {}
        for line in expected:
            expected_counts[line] = expected_counts.get(line, 0) + 1
        if any(actual_counts.get(line, 0) < count
               for line, count in expected_counts.items()):
            return False
    return True


def _patch_sections_by_path(patch_text: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    for chunk in re.split(r"(?=^diff --git )", normalize_patch_text(patch_text), flags=re.MULTILINE):
        match = re.search(r"^diff --git a/(.+?) b/(.+?)$", chunk, flags=re.MULTILINE)
        if match:
            sections[match.group(1)] = chunk
    return sections


def _git_apply_patch(
    framework: Path, patch_text: str, *, reverse: bool = False, check: bool = False
) -> subprocess.CompletedProcess[str]:
    args = ["git", "-C", str(framework), "apply"]
    if reverse:
        args.append("--reverse")
    if check:
        args.append("--check")
    args.append("-")
    operation = (
        "reverse-check" if reverse and check
        else "reverse-apply" if reverse
        else "check" if check
        else "apply"
    )
    targets = [
        fields[2][2:]
        for line in patch_text.splitlines()
        if line.startswith("diff --git ")
        for fields in [line.split()]
        if len(fields) == 4 and fields[2].startswith("a/")
    ]
    print(
        "[EsVb external FMV] git apply {}: {} (timeout {}s)".format(
            operation, ", ".join(sorted(set(targets))) or "<unknown target>",
            GIT_APPLY_TIMEOUT_SECONDS,
        ),
        flush=True,
    )
    try:
        return subprocess.run(
            args,
            input=patch_text,
            text=True,
            encoding="utf-8",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=GIT_APPLY_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        targets = []
        for line in patch_text.splitlines():
            if line.startswith("diff --git "):
                fields = line.split()
                if len(fields) == 4 and fields[2].startswith("a/"):
                    targets.append(fields[2][2:])
        target_text = ", ".join(sorted(set(targets))) or "<unknown target>"
        raise RuntimeError(
            f"git apply {operation} exceeded {GIT_APPLY_TIMEOUT_SECONDS} seconds "
            f"for: {target_text}"
        ) from exc


def _classify_patch_section_revision(
    framework: Path, previous_patch_text: str, current_patch_text: str, path: str
) -> str | None:
    """Return previous/current only when that exact file section reverse-checks uniquely."""
    previous_section = _patch_subset(previous_patch_text, {path})
    current_section = _patch_subset(current_patch_text, {path})
    if not previous_section or not current_section:
        return None
    previous_match = _git_apply_patch(
        framework, previous_section, reverse=True, check=True
    ).returncode == 0
    current_match = _git_apply_patch(
        framework, current_section, reverse=True, check=True
    ).returncode == 0
    if previous_match == current_match:
        # Both true is ambiguous; both false means an unknown/local modification.
        return None
    return "previous" if previous_match else "current"


def _patch_section_hunks(section_text: str) -> tuple[str, list[str]]:
    """Split one unified-diff file section into its header and ordered hunks."""
    lines = normalize_patch_text(section_text).splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.startswith("@@ ")]
    if not starts:
        return "".join(lines), []
    preamble = "".join(lines[:starts[0]])
    hunks = [
        "".join(lines[start:starts[index + 1] if index + 1 < len(starts) else len(lines)])
        for index, start in enumerate(starts)
    ]
    return preamble, hunks


def _patch_subset_hunks(
    patch_text: str, selected_hunks: dict[str, set[int]]
) -> str:
    """Build a patch containing only the selected hunks from each named file."""
    sections = _patch_sections_by_path(normalize_patch_text(patch_text))
    selected: list[str] = []
    for path in sorted(selected_hunks):
        indices = selected_hunks[path]
        if not indices:
            continue
        section = sections.get(path)
        if section is None:
            return ""
        preamble, hunks = _patch_section_hunks(section)
        if any(index < 0 or index >= len(hunks) for index in indices):
            return ""
        selected.append(preamble + "".join(hunks[index] for index in sorted(indices)))
    return "".join(selected)


def _patch_hybrid_subset_hunks(
    previous_patch_text: str,
    current_patch_text: str,
    selected_hunks: dict[str, tuple[set[int], set[int]]],
) -> str:
    """Build changed-hunk patches for a known old/current mixture.

    Hunk bodies are selected independently, while output line positions are
    recalculated from the selected revision of every preceding hunk. Unchanged
    hunks contribute their shared line delta but are not included in the patch,
    so unrelated edits in those regions are not overwritten.
    """
    previous_sections = _patch_sections_by_path(previous_patch_text)
    current_sections = _patch_sections_by_path(current_patch_text)
    selected: list[str] = []

    for path in sorted(selected_hunks):
        previous_indices, current_indices = selected_hunks[path]
        if previous_indices & current_indices:
            return ""
        if not previous_indices and not current_indices:
            continue
        previous_section = previous_sections.get(path)
        current_section = current_sections.get(path)
        if previous_section is None or current_section is None:
            return ""
        previous_preamble, previous_file_hunks = _patch_section_hunks(previous_section)
        current_preamble, current_file_hunks = _patch_section_hunks(current_section)
        if (
            previous_preamble != current_preamble
            or not previous_file_hunks
            or len(previous_file_hunks) != len(current_file_hunks)
        ):
            return ""

        changed_indices = previous_indices | current_indices
        if any(index < 0 or index >= len(previous_file_hunks) for index in changed_indices):
            return ""

        rebuilt_hunks: list[str] = []
        line_delta_before = 0
        for index, (previous_hunk, current_hunk) in enumerate(
            zip(previous_file_hunks, current_file_hunks)
        ):
            previous_lines = previous_hunk.splitlines(keepends=True)
            current_lines = current_hunk.splitlines(keepends=True)
            if not previous_lines or not current_lines:
                return ""

            previous_header = re.match(
                r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*?)(?:\r?\n)?$",
                previous_lines[0],
            )
            current_header = re.match(
                r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*?)(?:\r?\n)?$",
                current_lines[0],
            )
            if not previous_header or not current_header:
                return ""

            old_start = int(previous_header.group(1))
            previous_old_count = int(previous_header.group(2) or "1")
            current_old_start = int(current_header.group(1))
            current_old_count = int(current_header.group(2) or "1")
            if old_start != current_old_start or previous_old_count != current_old_count:
                return ""

            previous_body = previous_lines[1:]
            current_body = current_lines[1:]
            previous_old_side = [
                line for line in previous_body
                if line.startswith((" ", "-"))
            ]
            current_old_side = [
                line for line in current_body
                if line.startswith((" ", "-"))
            ]
            if previous_old_side != current_old_side:
                return ""

            if index in previous_indices:
                chosen_lines = previous_lines
            elif index in current_indices:
                chosen_lines = current_lines
            else:
                if previous_body != current_body:
                    return ""
                chosen_lines = previous_lines

            chosen_body = chosen_lines[1:]
            old_count = sum(line.startswith((" ", "-")) for line in chosen_body)
            new_count = sum(line.startswith((" ", "+")) for line in chosen_body)
            if old_count != previous_old_count:
                return ""

            if index in changed_indices:
                # Keep the source patch's original coordinates. Git apply
                # resolves offsets using the actual context; synthesizing a
                # cumulative new_start breaks archived sections whose later
                # hunk coordinates were intentionally retained across revisions.
                rebuilt_hunks.append("".join(chosen_lines))

        if not rebuilt_hunks:
            return ""
        selected.append(previous_preamble + "".join(rebuilt_hunks))

    return "".join(selected)


def _classify_patch_section_hunks(
    framework: Path, previous_patch_text: str, current_patch_text: str, path: str
) -> tuple[set[int], set[int]] | None:
    """Classify changed hunks using one exact combined probe per old/current mixture."""
    previous_section = _patch_subset(previous_patch_text, {path})
    current_section = _patch_subset(current_patch_text, {path})
    if not previous_section or not current_section:
        return None
    previous_preamble, previous_hunks = _patch_section_hunks(previous_section)
    current_preamble, current_hunks = _patch_section_hunks(current_section)
    if (
        previous_preamble != current_preamble
        or not previous_hunks
        or len(previous_hunks) != len(current_hunks)
    ):
        return None

    changed_hunks = {
        index
        for index, (previous_hunk, current_hunk) in enumerate(
            zip(previous_hunks, current_hunks)
        )
        if "\n".join(previous_hunk.splitlines()[1:])
        != "\n".join(current_hunk.splitlines()[1:])
    }
    if not changed_hunks:
        return set(), set()

    # With one changed hunk, check only its two exact revisions. Unchanged
    # regions are deliberately left to the transaction's final whole-patch
    # verification, which will roll back if those regions have local drift.
    # This preserves the two-probe path and does not weaken the final guard.
    if len(changed_hunks) == 1:
        index = next(iter(changed_hunks))
        matches: list[tuple[set[int], set[int]]] = []
        for previous_indices, current_indices in (
            ({index}, set()),
            (set(), {index}),
        ):
            candidate = _patch_hybrid_subset_hunks(
                previous_patch_text,
                current_patch_text,
                {path: (previous_indices, current_indices)},
            )
            if not candidate:
                return None
            if _git_apply_patch(
                framework, candidate, reverse=True, check=True
            ).returncode == 0:
                matches.append((previous_indices, current_indices))
        return matches[0] if len(matches) == 1 else None

    # Fast-path complete legacy/current file states. Besides avoiding needless
    # combinatorial probes, this ensures ordinary migrations keep the exact
    # two-check behavior and stable sections remain part of the proof.
    previous_complete = _git_apply_patch(
        framework, previous_section, reverse=True, check=True
    ).returncode == 0
    current_complete = _git_apply_patch(
        framework, current_section, reverse=True, check=True
    ).returncode == 0
    if previous_complete != current_complete:
        return (
            (changed_hunks, set())
            if previous_complete
            else (set(), changed_hunks)
        )
    if previous_complete and current_complete:
        return None

    # Current reviewed migrations change at most two hunks per semantic file.
    # Fail closed rather than launching an unbounded combinatorial probe if a
    # future patch revision unexpectedly expands that surface.
    if len(changed_hunks) > 6:
        return None

    ordered = sorted(changed_hunks)
    matches: list[tuple[set[int], set[int]]] = []
    for mask in range(1 << len(ordered)):
        previous_indices = {
            index for bit, index in enumerate(ordered) if not (mask & (1 << bit))
        }
        current_indices = changed_hunks - previous_indices
        candidate = _patch_hybrid_subset_hunks(
            previous_patch_text,
            current_patch_text,
            {path: (previous_indices, current_indices)},
        )
        if not candidate:
            return None
        reverse = _git_apply_patch(
            framework, candidate, reverse=True, check=True
        )
        if reverse.returncode == 0:
            matches.append((previous_indices, current_indices))
            if len(matches) > 1:
                return None

    return matches[0] if len(matches) == 1 else None

def _replace_patch_hunk_layer(
    framework: Path,
    previous_patch_text: str,
    current_patch_text: str,
    replace_hunks: dict[str, set[int]],
    *,
    post_verify_patch: str | None = None,
) -> bool:
    """Transactionally replace verified legacy hunks while preserving other edits."""
    hybrid_parts: list[str] = []
    current_parts: list[str] = []

    for path, expected_previous_hunks in sorted(replace_hunks.items()):
        classification = _classify_patch_section_hunks(
            framework, previous_patch_text, current_patch_text, path
        )
        if classification is None:
            return False
        previous_indices, current_indices = classification
        if previous_indices != expected_previous_hunks:
            return False

        changed_indices = previous_indices | current_indices
        if not changed_indices:
            return False
        hybrid = _patch_hybrid_subset_hunks(
            previous_patch_text,
            current_patch_text,
            {path: (previous_indices, current_indices)},
        )
        current = _patch_hybrid_subset_hunks(
            previous_patch_text,
            current_patch_text,
            {path: (set(), changed_indices)},
        )
        if not hybrid or not current:
            return False
        hybrid_parts.append(hybrid)
        current_parts.append(current)

    hybrid_subset = "".join(hybrid_parts)
    current_subset = "".join(current_parts)
    if not hybrid_subset or not current_subset:
        return False

    hybrid_reverse_check = _git_apply_patch(
        framework, hybrid_subset, reverse=True, check=True
    )
    if hybrid_reverse_check.returncode != 0:
        return False

    reversed_hybrid = _git_apply_patch(framework, hybrid_subset, reverse=True)
    if reversed_hybrid.returncode != 0:
        detail = (reversed_hybrid.stderr or reversed_hybrid.stdout).strip()
        raise RuntimeError("Could not remove the verified mixed FMV hunks: " + detail)

    def restore_hybrid() -> None:
        restored = _git_apply_patch(framework, hybrid_subset)
        if restored.returncode != 0:
            detail = (restored.stderr or restored.stdout).strip()
            raise RuntimeError(
                "FMV hunk upgrade failed and the verified mixed hunks could not be restored: "
                + detail
            )

    current_check = _git_apply_patch(framework, current_subset, check=True)
    if current_check.returncode != 0:
        detail = (current_check.stderr or current_check.stdout).strip()
        restore_hybrid()
        raise RuntimeError(
            "Current FMV hunks do not apply after removing the verified mixed hunks; "
            "the previous mixed hunks were restored: " + detail
        )

    current_apply = _git_apply_patch(framework, current_subset)
    if current_apply.returncode != 0:
        detail = (current_apply.stderr or current_apply.stdout).strip()
        restore_hybrid()
        raise RuntimeError(
            "Current FMV hunk application failed; the previous mixed hunks were restored: "
            + detail
        )

    def rollback_current_and_restore() -> None:
        rollback_current = _git_apply_patch(
            framework, current_subset, reverse=True
        )
        if rollback_current.returncode != 0:
            detail = (rollback_current.stderr or rollback_current.stdout).strip()
            raise RuntimeError(
                "Current FMV hunk post-check failed and current-hunk rollback failed: "
                + detail
            )
        restore_hybrid()

    current_reverse = _git_apply_patch(
        framework, current_subset, reverse=True, check=True
    )
    if current_reverse.returncode != 0:
        rollback_current_and_restore()
        detail = (current_reverse.stderr or current_reverse.stdout).strip()
        raise RuntimeError(
            "Current FMV hunk post-check failed; the previous mixed hunks were restored: "
            + detail
        )

    if post_verify_patch is not None:
        full_reverse = _git_apply_patch(
            framework, post_verify_patch, reverse=True, check=True
        )
        if full_reverse.returncode != 0:
            rollback_current_and_restore()
            return False
    return True

def _replace_patch_layer(
    framework: Path,
    previous_patch_text: str,
    current_patch_text: str,
    *,
    excluded_paths: set[str] | None = None,
    expected_changed_paths: set[str] | None = None,
    replace_paths: set[str] | None = None,
) -> bool:
    """Atomically replace a known patch layer while preserving excluded later layers."""
    previous_patch_text = normalize_patch_text(previous_patch_text)
    current_patch_text = normalize_patch_text(current_patch_text)
    previous_sections = _patch_sections_by_path(previous_patch_text)
    current_sections = _patch_sections_by_path(current_patch_text)
    if set(previous_sections) != set(current_sections):
        return False
    changed = {
        path for path in previous_sections
        if previous_sections[path] != current_sections[path]
    }
    if expected_changed_paths is not None and changed != expected_changed_paths:
        return False

    excluded = excluded_paths or set()
    if replace_paths is not None:
        # Hybrid migration replaces only files proved to still carry the old section.
        selected_paths = set(replace_paths)
        if not selected_paths.issubset(changed):
            return False
    elif expected_changed_paths is not None:
        # Default migration replaces every reviewed changed section.
        selected_paths = set(expected_changed_paths)
    else:
        # Preserve the original full-layer behavior for non-hybrid callers.
        selected_paths = set(previous_sections) - excluded
    if not selected_paths.issubset(set(previous_sections) - excluded):
        return False
    previous_subset = _patch_subset(previous_patch_text, selected_paths)
    current_subset = _patch_subset(current_patch_text, selected_paths)
    if not previous_subset or not current_subset:
        return False

    previous_reverse_check = _git_apply_patch(
        framework, previous_subset, reverse=True, check=True
    )
    if previous_reverse_check.returncode != 0:
        return False

    reversed_previous = _git_apply_patch(framework, previous_subset, reverse=True)
    if reversed_previous.returncode != 0:
        detail = (reversed_previous.stderr or reversed_previous.stdout).strip()
        raise RuntimeError("Could not remove the verified previous FMV patch: " + detail)

    def restore_previous() -> None:
        restored = _git_apply_patch(framework, previous_subset)
        if restored.returncode != 0:
            detail = (restored.stderr or restored.stdout).strip()
            raise RuntimeError("FMV patch upgrade failed and previous layer rollback failed: " + detail)

    current_check = _git_apply_patch(framework, current_subset, check=True)
    if current_check.returncode != 0:
        detail = (current_check.stderr or current_check.stdout).strip()
        restore_previous()
        raise RuntimeError(
            "Current FMV patch does not apply after removing the verified previous layer; "
            "previous layer was restored: " + detail
        )

    current_apply = _git_apply_patch(framework, current_subset)
    if current_apply.returncode != 0:
        detail = (current_apply.stderr or current_apply.stdout).strip()
        restore_previous()
        raise RuntimeError(
            "Current FMV patch application failed; previous layer was restored: " + detail
        )

    current_reverse = _git_apply_patch(
        framework, current_subset, reverse=True, check=True
    )
    if current_reverse.returncode != 0:
        rollback_current = _git_apply_patch(framework, current_subset, reverse=True)
        if rollback_current.returncode != 0:
            detail = (rollback_current.stderr or rollback_current.stdout).strip()
            raise RuntimeError(
                "Current FMV post-check failed and current-layer rollback failed: " + detail
            )
        restore_previous()
        detail = (current_reverse.stderr or current_reverse.stdout).strip()
        raise RuntimeError(
            "Current FMV post-check failed; previous layer was restored: " + detail
        )
    return True


def upgrade_previous_external_fmv_patch(
    framework: Path, current_patch_bytes: bytes, *, diagnostics: list[str] | None = None
) -> bool:
    """Upgrade only the exact archived 32d1c4ec FMV layer to the current patch."""
    def reject(reason: str) -> bool:
        if diagnostics is not None:
            diagnostics.append(reason)
        return False

    previous_path = framework.parent / PREVIOUS_EXTERNAL_FMV_PATCH_RELATIVE
    if not previous_path.is_file():
        return False
    previous_patch = normalize_patch_bytes(previous_path.read_bytes())
    previous_text = previous_patch.decode("utf-8", errors="strict")
    previous_sha = hashlib.sha256(previous_patch).hexdigest()
    if previous_sha != EXPECTED_PREVIOUS_EXTERNAL_FMV_PATCH_SHA256:
        raise RuntimeError(
            "Archived previous FMV patch SHA-256 mismatch: expected "
            + EXPECTED_PREVIOUS_EXTERNAL_FMV_PATCH_SHA256 + ", got " + previous_sha
        )

    try:
        main_text = (framework / "runtime/src/main.cpp").read_text(encoding="utf-8")
        cmake_text = (framework / "runtime/CMakeLists.txt").read_text(encoding="utf-8")
        cosim_text = (framework / "runtime/src/cosim_state.c").read_text(encoding="utf-8")
    except OSError as exc:
        return reject("could not read one or more pinned FMV target files: " + str(exc))

    previous_paths = patch_paths(previous_text)
    current_text = normalize_patch_bytes(current_patch_bytes).decode("utf-8", errors="strict")
    current_patch_paths = patch_paths(current_text)
    if previous_paths != current_patch_paths:
        return reject("previous/current FMV patch path sets differ")

    previous_sections = _patch_sections_by_path(previous_text)
    current_sections = _patch_sections_by_path(current_text)
    changed_sections = {
        path for path in previous_sections
        if previous_sections[path] != current_sections.get(path)
    }
    if changed_sections != LEGACY_EXTERNAL_FMV_CHANGED_PATHS:
        return reject("previous/current FMV patch revisions differ outside the reviewed semantic files")

    # A previous interrupted configure may leave different hunks of one file
    # on different pinned revisions. Verify each hunk independently, requiring
    # an exact old or current reverse-check before any file is written.
    legacy_hunks: dict[str, set[int]] = {}
    for path in sorted(LEGACY_EXTERNAL_FMV_CHANGED_PATHS):
        classification = _classify_patch_section_hunks(
            framework, previous_text, current_text, path
        )
        if classification is None:
            return reject(
                path + " contains a hunk that does not exactly match either pinned "
                "legacy or current FMV section"
            )
        old_hunks, _current_hunks = classification
        if old_hunks:
            legacy_hunks[path] = old_hunks

    if not _fmv_main_layer_is_applied(
        framework, previous_text, main_text, allow_controller_layer=True
    ):
        return reject("FMV main.cpp hunk is not verifiable before/after the Controller layer")
    helper_hook = ("psx_fmv_provenance_invalidate_physical_range("
                   "(uint32_t)s_inj_ram_phys, 1u);")
    if "xa_external_audio_cadence_test" not in cmake_text or cosim_text.count(helper_hook) != 1:
        return reject("XA cadence target or unique FMV CoSim provenance hook is missing")

    # Overlay and FMV intentionally share these three files. Verify the pinned
    # Overlay layer, then verify every FMV-added line in those files. Leave the
    # composite files untouched during an FMV-only version upgrade.
    shared_paths = previous_paths & OVERLAY_SHARED_FMV_PATHS
    if shared_paths != OVERLAY_SHARED_FMV_PATHS:
        return reject("shared Overlay/FMV path set differs from the reviewed three-file overlap")
    if not _verified_overlay_overlap(framework, shared_paths):
        return reject("pinned Overlay patch did not reverse-check on the shared files")
    if not _patch_added_lines_present(framework, previous_text, shared_paths):
        return reject("one or more FMV additions are missing from a shared Overlay file")

    # Every unchanged non-overlapping FMV section must still match exactly.
    # The four changed semantic sections are checked/replaced separately.
    stable_paths = (
        previous_paths
        - OVERLAY_SHARED_FMV_PATHS
        - LEGACY_EXTERNAL_FMV_CHANGED_PATHS
        - {"runtime/src/main.cpp"}
    )
    stable_patch = _patch_subset(previous_text, stable_paths)
    if not stable_patch:
        return reject("no unchanged non-overlapping FMV sections were available to verify")
    stable_reverse = _git_apply_patch(
        framework, stable_patch, reverse=True, check=True
    )
    if stable_reverse.returncode != 0:
        detail = (stable_reverse.stderr or stable_reverse.stdout).decode("utf-8", errors="replace").strip()
        return reject("unchanged non-overlapping FMV sections failed reverse-check: " + detail)

    # Build the complete expected non-overlapping patch before changing any
    # hunk. The migrator uses this for a final check and restores legacy hunks
    # if any unchanged context or unrelated section is not exact.
    current_non_shared_paths = stable_paths | LEGACY_EXTERNAL_FMV_CHANGED_PATHS
    current_non_shared_patch = _patch_subset(current_text, current_non_shared_paths)

    # Replace only hunks still on the legacy revision. Hunks already matching
    # the current patch remain untouched; unknown or mixed source edits were
    # rejected before this transactional reverse/apply step.
    if legacy_hunks:
        upgraded = _replace_patch_hunk_layer(
            framework, previous_text, current_text, legacy_hunks,
            post_verify_patch=current_non_shared_patch,
        )
        if not upgraded:
            return reject(
                "legacy FMV hunks did not pass exact reverse/apply migration: "
                + ", ".join(
                    f"{path}[{','.join(map(str, sorted(indices)))}]"
                    for path, indices in sorted(legacy_hunks.items())
                )
            )

    # Check the new layer across every non-overlapping target. Shared files
    # are verified by the pinned Overlay reverse-check plus FMV added lines.
    current_reverse = _git_apply_patch(
        framework, current_non_shared_patch, reverse=True, check=True
    )
    if current_reverse.returncode != 0:
        raise RuntimeError(
            "Current FMV layer post-upgrade verification failed outside the "
            "shared Overlay files and main.cpp."
        )
    if not _patch_added_lines_present(framework, current_text, shared_paths):
        raise RuntimeError(
            "Current FMV additions in shared Overlay files failed verification."
        )
    return True


def ensure_external_fmv_ring_buffer(framework: Path) -> bool:
    """Keep the original 32-slot ring and make the single MP4 worker dequeue FIFO jobs."""
    source = framework / "runtime" / "src" / "gpu_fmv_hd.c"
    if not source.is_file():
        raise RuntimeError("FMV GPU source is missing; cannot configure the frame queue.")

    data = source.read_bytes()
    newline = b"\r\n" if b"\r\n" in data else b"\n"
    lines = data.splitlines(keepends=True)

    ring_previous = {
        b"#define FMV_RING         64",
        b"#define FMV_RING         128",
    }
    ring_target = b"#define FMV_RING         32"
    worker_previous = b"#define FMV_WORKERS      6"
    worker_target = b"#define FMV_WORKERS      1"

    ring_old_hits = [
        i for i, line in enumerate(lines)
        if line.rstrip(b"\r\n") in ring_previous
    ]
    ring_target_hits = [
        i for i, line in enumerate(lines)
        if line.rstrip(b"\r\n") == ring_target
    ]
    if len(ring_old_hits) + len(ring_target_hits) != 1:
        raise RuntimeError(
            "Unexpected FMV ring definition; refusing to overwrite the runtime source."
        )

    worker_old_hits = [
        i for i, line in enumerate(lines)
        if line.rstrip(b"\r\n") == worker_previous
    ]
    worker_target_hits = [
        i for i, line in enumerate(lines)
        if line.rstrip(b"\r\n") == worker_target
    ]
    if len(worker_old_hits) + len(worker_target_hits) != 1:
        raise RuntimeError(
            "Unexpected FMV worker definition; refusing to overwrite the runtime source."
        )

    changed = False
    for hits, target in (
        (ring_old_hits, ring_target),
        (worker_old_hits, worker_target),
    ):
        if not hits:
            continue
        index = hits[0]
        line = lines[index]
        ending = (
            b"\r\n" if line.endswith(b"\r\n")
            else b"\n" if line.endswith(b"\n")
            else b""
        )
        lines[index] = target + ending
        changed = True
    data = b"".join(lines)

    def replace_unique(
        current: bytes, old: bytes, new: bytes, label: str
    ) -> tuple[bytes, bool]:
        new_count = current.count(new)
        if new_count == 1:
            remainder = current.replace(new, b"", 1)
            if old not in remainder:
                return current, False
            raise RuntimeError(
                "Unexpected FMV worker queue " + label
                + "; both transformed and legacy source anchors are present."
            )
        old_count = current.count(old)
        if old_count == 1 and new_count == 0:
            return current.replace(old, new, 1), True
        raise RuntimeError(
            "Unexpected FMV worker queue " + label
            + "; refusing to rewrite the runtime source."
        )

    transformations = (
        (
            b"    uint64_t used;" + newline + b"    size_t bytes;",
            b"    uint64_t used;" + newline
            + b"    uint64_t queue_order;" + newline + b"    size_t bytes;",
            "slot metadata",
        ),
        (
            b"static uint64_t s_clock = 0;",
            b"static uint64_t s_clock = 0;" + newline
            + b"static uint64_t s_queue_clock = 0;",
            "queue clock",
        ),
        (
            b"            for (int i = 0; i < FMV_RING; ++i)" + newline
            + b"                if (s_ring[i].state == 1) { job = &s_ring[i]; break; }",
            b"            uint64_t oldest_queue_order = 0;" + newline
            + b"            for (int i = 0; i < FMV_RING; ++i) {" + newline
            + b"                Slot *candidate = &s_ring[i];" + newline
            + b"                if (candidate->state == 1 &&" + newline
            + b"                    (!job || candidate->queue_order < oldest_queue_order)) {" + newline
            + b"                    job = candidate;" + newline
            + b"                    oldest_queue_order = candidate->queue_order;" + newline
            + b"                }" + newline
            + b"            }",
            "FIFO dequeue",
        ),
        (
            b"    s->movie = movie; s->frame = frame; s->state = 1; s->used = ++s_clock;"
            + newline + b"    SDL_CondSignal(s_cond);",
            b"    s->movie = movie; s->frame = frame; s->state = 1; s->used = ++s_clock;"
            + newline + b"    s->queue_order = ++s_queue_clock;"
            + newline + b"    SDL_CondSignal(s_cond);",
            "enqueue sequence",
        ),
        (
            b"    s_cur_since = s_shown_serial = s_clock = 0;",
            b"    s_cur_since = s_shown_serial = s_clock = s_queue_clock = 0;",
            "queue clock reset",
        ),
    )
    for old, new, label in transformations:
        data, was_changed = replace_unique(data, old, new, label)
        changed = changed or was_changed

    if changed:
        source.write_bytes(data)
    return changed

def apply_patch(framework: Path, patch_file: Path) -> str:
    framework = framework.resolve()
    patch_file = patch_file.resolve()
    print("[EsVb external FMV] starting patch verification", flush=True)
    if not framework.is_dir() or not patch_file.is_file():
        raise RuntimeError("Framework directory or external-FMV patch is missing.")
    print("[EsVb external FMV] checking pinned PSXRecomp revision", flush=True)
    revision = run_git(framework, "rev-parse", "HEAD").stdout.strip()
    if revision != EXPECTED_FRAMEWORK_REVISION:
        raise RuntimeError(
            f"Wrong PSXRecomp revision: expected {EXPECTED_FRAMEWORK_REVISION}, got {revision}"
        )
    patch_bytes = normalize_patch_bytes(patch_file.read_bytes())
    actual_patch_sha256 = hashlib.sha256(patch_bytes).hexdigest()
    if actual_patch_sha256 != EXPECTED_EXTERNAL_FMV_PATCH_SHA256:
        raise RuntimeError(
            "External-FMV patch SHA-256 mismatch: "
            f"expected {EXPECTED_EXTERNAL_FMV_PATCH_SHA256}, got {actual_patch_sha256}"
        )
    patch_text = patch_bytes.decode("utf-8", errors="strict")
    paths = patch_paths(patch_text)
    print(
        "[EsVb external FMV] validating patch digest and {} target files".format(len(paths)),
        flush=True,
    )

    print("[EsVb external FMV] checking whether the complete current layer is already applied", flush=True)
    reverse = _git_apply_patch(framework, patch_text, reverse=True, check=True)
    if reverse.returncode == 0:
        ensure_external_fmv_ring_buffer(framework)
        ensure_cosim_fmv_provenance_hook(framework)
        ensure_xa_external_test_target(framework)
        run_git(framework, "diff", "--check")
        return "already applied"

    # ApplyControllerInputPatch.cmake is intentionally later in EsVb's root
    # CMake order and edits this same main.cpp. Accept that exact layered state
    # only when every other FMV hunk still reverse-checks and all controller
    # diagnostics plus FMV capture entry points are present.
    print("[EsVb external FMV] checking the FMV + Controller layered state", flush=True)
    if _fmv_patch_is_applied_with_controller(framework, patch_text):
        ensure_external_fmv_ring_buffer(framework)
        ensure_cosim_fmv_provenance_hook(framework)
        ensure_xa_external_test_target(framework)
        run_git(framework, "diff", "--check")
        return "already applied (controller patch layered)"

    print("[EsVb external FMV] checking the indexless FMV state", flush=True)
    if _fmv_patch_is_applied_without_controller(framework, patch_text):
        ensure_external_fmv_ring_buffer(framework)
        ensure_cosim_fmv_provenance_hook(framework)
        ensure_xa_external_test_target(framework)
        run_git(framework, "diff", "--check")
        return "already applied (indexless FMV before controller)"

    print("[EsVb external FMV] checking for a safely migratable previous FMV layer", flush=True)
    migration_diagnostics: list[str] = []
    if upgrade_previous_external_fmv_patch(
        framework, patch_bytes, diagnostics=migration_diagnostics
    ):
        ensure_external_fmv_ring_buffer(framework)
        ensure_cosim_fmv_provenance_hook(framework)
        ensure_xa_external_test_target(framework)
        run_git(framework, "diff", "--check")
        return "upgraded previous external-FMV patch revision"

    dirty_output = run_git(framework, "status", "--porcelain=v1", "--", *sorted(paths)).stdout
    dirty = dirty_output.strip()
    if dirty:
        # Keep porcelain's two leading status columns on the first line too;
        # strip() here would turn " M path" into "M path" and lose one path byte.
        dirty_paths = {
            line[3:].strip() for line in dirty_output.splitlines()
            if len(line) >= 4 and line.strip()
        }
        overlap = dirty_paths & paths
        if dirty_paths != overlap or not _verified_overlay_overlap(framework, overlap):
            message = "Refusing to overwrite local changes in patch targets: " + dirty
            if migration_diagnostics:
                message += "\nPrevious FMV migration rejected: " + " | ".join(migration_diagnostics)
            raise RuntimeError(message)
    # This is the decisive file-level check: even a verified overlay-owned
    # overlap is accepted only when every FMV hunk matches the post-overlay file.
    print("[EsVb external FMV] checking clean patch applicability", flush=True)
    checked = _git_apply_patch(framework, patch_text, check=True)
    if checked.returncode:
        detail = (checked.stderr or checked.stdout).decode("utf-8", errors="replace").strip()
        details = [detail]
        cdrom_source = framework / "runtime" / "src" / "cdrom.c"
        if cdrom_source.is_file():
            source_bytes = cdrom_source.read_bytes()
            source_lines = source_bytes.decode("utf-8", errors="replace").splitlines()
            source_status = run_git(
                framework, "status", "--porcelain=v1", "--", "runtime/src/cdrom.c"
            ).stdout.strip() or "<clean>"
            details.append(
                "cdrom.c diagnostic: "
                f"sha256={hashlib.sha256(source_bytes).hexdigest()} "
                f"lines={len(source_lines)} status={source_status!r}"
            )
            details.extend(
                f"{line_number}: {source_lines[line_number - 1]}"
                for line_number in range(3848, min(len(source_lines), 3880) + 1)
            )
        raise RuntimeError("\\n".join(details))
    print("[EsVb external FMV] applying current pinned runtime patch", flush=True)
    applied = _git_apply_patch(framework, patch_text)
    if applied.returncode:
        detail = (applied.stderr or applied.stdout).decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"git apply failed ({applied.returncode}): {detail}")
    print("[EsVb external FMV] verifying the applied runtime patch", flush=True)
    verified = _git_apply_patch(framework, patch_text, reverse=True, check=True)
    if verified.returncode:
        detail = (verified.stderr or verified.stdout).decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"post-apply reverse-check failed ({verified.returncode}): {detail}")
    ensure_external_fmv_ring_buffer(framework)
    ensure_cosim_fmv_provenance_hook(framework)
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
