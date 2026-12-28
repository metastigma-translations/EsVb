from __future__ import annotations

import hashlib
import importlib.util
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[3]
PATCH_PATH = ROOT / "patches/upstream/psxrecomp-external-fmv-vulkan.patch"
SCRIPT = ROOT / "tools/port/apply_external_fmv_vulkan_patch.py"
SPEC = importlib.util.spec_from_file_location("apply_external_fmv_vulkan_patch", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def parse_hunks(patch: str):
    hunks = []
    current = None
    for line in patch.replace("\r\n", "\n").replace("\r", "\n").splitlines():
        if line.startswith("diff --git "):
            current = None
            continue
        if line.startswith("@@ "):
            match = re.match(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
            if not match:
                raise AssertionError(f"Malformed hunk header: {line}")
            current = {
                "header": line,
                "old_expected": int(match.group(2) or 1),
                "new_expected": int(match.group(4) or 1),
                "old_actual": 0,
                "new_actual": 0,
            }
            hunks.append(current)
            continue
        if current is None:
            continue
        if line.startswith((" ", "-")):
            current["old_actual"] += 1
        if line.startswith((" ", "+")):
            current["new_actual"] += 1
    return hunks


class ExternalFmvVulkanPatchTests(unittest.TestCase):
    def test_run_git_passes_patch_as_utf8_bytes_without_text_translation(self):
        patch_text = "diff --git a/runtime/é.cpp b/runtime/é.cpp\n+日本語\n"
        completed = subprocess.CompletedProcess(
            ["git", "apply", "-"], 0, b"applied\n", b""
        )
        with mock.patch.object(MODULE.subprocess, "run", return_value=completed) as run:
            result = MODULE.run_git(Path("."), "apply", "-", input_text=patch_text)
        self.assertEqual(run.call_args.kwargs["input"], patch_text.encode("utf-8"))
        self.assertIs(run.call_args.kwargs["text"], False)
        self.assertEqual(result.stdout, "applied\n")
        self.assertEqual(result.stderr, "")

    def test_framework_revision_is_pinned(self):
        self.assertEqual(
            MODULE.EXPECTED_FRAMEWORK_REVISION,
            "b55dd44151ba76cc5c2d8ba8ee32cec34e527300",
        )

    def test_archived_previous_patch_digest(self):
        previous_path = PATCH_PATH.with_name(
            "psxrecomp-external-fmv-vulkan-previous.patch"
        )
        raw = previous_path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        self.assertEqual(
            hashlib.sha256(raw).hexdigest(),
            MODULE.PREVIOUS_PATCH_SHA256,
        )
        self.assertEqual(
            MODULE.patch_paths(raw.decode("utf-8")),
            MODULE.ALLOWED_PATHS,
        )

    def test_patch_digest_and_allow_list(self):
        raw = PATCH_PATH.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         MODULE.EXPECTED_PATCH_SHA256)
        self.assertEqual(
            MODULE.patch_paths(raw.decode("utf-8")),
            {
                "runtime/include/gpu_vk_renderer.h",
                "runtime/src/gpu_vk_renderer.c",
                "runtime/src/main.cpp",
            },
        )

    def test_all_unified_hunk_counts_are_exact(self):
        patch = PATCH_PATH.read_text(encoding="utf-8")
        hunks = parse_hunks(patch)
        self.assertGreaterEqual(len(hunks), 8)
        for hunk in hunks:
            with self.subTest(header=hunk["header"]):
                self.assertEqual(hunk["old_expected"], hunk["old_actual"])
                self.assertEqual(hunk["new_expected"], hunk["new_actual"])

    def test_only_vulkan_fmv_presenter_uses_the_shared_lookup(self):
        patch = PATCH_PATH.read_text(encoding="utf-8")
        main_section = patch.split(
            "diff --git a/runtime/src/main.cpp b/runtime/src/main.cpp", 1
        )[1]
        self.assertIn("gpu_fmv_hd_lookup(sdl_pixel_buf", main_section)
        self.assertIn("mdec_get_color_decode_count()", main_section)
        self.assertIn("cdrom_get_stream_generation()", main_section)
        self.assertIn("cdrom_get_stream_start_lba()", main_section)
        self.assertIn("cdrom_get_delivered_lba()", main_section)
        self.assertIn("gpu_fmv_hd_reset_tracking()", main_section)

    def test_vulkan_fmv_publishes_mdec_source_before_lookup(self):
        patch = PATCH_PATH.read_text(encoding="utf-8")
        main_section = patch.split(
            "diff --git a/runtime/src/main.cpp b/runtime/src/main.cpp", 1
        )[1]
        publish = main_section.index("gpu_fmv_hd_capture_native_frame(sdl_pixel_buf")
        lookup = main_section.index("gpu_fmv_hd_lookup(sdl_pixel_buf")
        self.assertLess(
            publish, lookup,
            "Vulkan must publish the latest MDEC provenance before shared FMV lookup",
        )
        self.assertIn(
            "mdec_get_last_color_decode_source(&decoded_source)", main_section
        )
        self.assertIn(
            "capture.source_valid = (uint8_t)(source_available && decoded_source.valid)",
            main_section,
        )
        self.assertIn(
            "capture.decode_serial = mdec_get_color_decode_count()", main_section
        )

    def test_rgba_is_converted_for_vulkan_cpu_present_and_keeps_source_aspect(self):
        patch = PATCH_PATH.read_text(encoding="utf-8")
        vk_section = patch.split(
            "diff --git a/runtime/src/gpu_vk_renderer.c b/runtime/src/gpu_vk_renderer.c", 1
        )[1]
        self.assertIn("const unsigned char *rgba", vk_section)
        self.assertIn("((uint32_t)src[3] << 24)", vk_section)
        self.assertIn("((uint32_t)src[0] << 16)", vk_section)
        self.assertIn("vk_renderer_present_cpu(s_fmvhd_argb, width, height, 1, -1)", vk_section)
        self.assertIn("force_4_3 < 0 ? src_w : s_aspect_num", vk_section)
        self.assertIn("force_4_3 < 0 ? src_h : s_aspect_den", vk_section)
        self.assertIn("force_4_3 >= 0 && src_h > 0 && src_h < 240", vk_section)

    def test_vulkan_shutdown_releases_fmv_worker_and_staging(self):
        patch = PATCH_PATH.read_text(encoding="utf-8")
        vk_section = patch.split(
            "diff --git a/runtime/src/gpu_vk_renderer.c b/runtime/src/gpu_vk_renderer.c", 1
        )[1]
        self.assertIn("gpu_fmv_hd_shutdown();", vk_section)
        self.assertIn("free(s_fmvhd_argb);", vk_section)

    def test_patch_does_not_change_base_mfm_mp4_or_opengl_sources(self):
        patch = PATCH_PATH.read_text(encoding="utf-8")
        self.assertNotIn("gpu_gl_renderer.c", patch)
        self.assertNotIn("external_fmv_media_foundation.cpp", patch)
        self.assertNotIn("runtime/src/cdrom.c", patch)

    def test_patch_applies_to_pinned_runtime_after_fmv_and_controller_layers(self):
        framework = ROOT / "psxrecomp"
        if not framework.is_dir() or not (framework / ".git").exists():
            self.skipTest("recursive PSXRecomp submodule is not present in this lightweight checkout")
        pin = MODULE.EXPECTED_FRAMEWORK_REVISION
        revision = subprocess.run(
            ["git", "-C", str(framework), "rev-parse", "HEAD"],
            text=True, capture_output=True, check=True,
        ).stdout.strip()
        self.assertEqual(revision, pin)
        cmake = shutil.which("cmake")
        self.assertIsNotNone(cmake, "CMake is required for the controller-layer fixture")

        target_paths = (
            "runtime/include/gpu_vk_renderer.h",
            "runtime/src/gpu_vk_renderer.c",
            "runtime/src/main.cpp",
        )
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            for relative in target_paths:
                source = subprocess.run(
                    ["git", "-C", str(framework), "show", f"{pin}:{relative}"],
                    text=True, encoding="utf-8", capture_output=True, check=True,
                ).stdout
                destination = repo / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(source, encoding="utf-8", newline="")

            def git(*args: str, input_text: str | None = None):
                # Exercise the exact production Git wrapper used by CMake.
                try:
                    return MODULE.run_git(repo, *args, input_text=input_text)
                except RuntimeError as exc:
                    self.fail(str(exc))

            git("init", "-q")
            git("config", "user.name", "EsVb Vulkan patch regression")
            git("config", "user.email", "esvb-vulkan-test@example.invalid")
            git("add", "runtime")
            git("commit", "-qm", "pinned PSXRecomp source fixtures")

            # Reproduce the exact CMake order for main.cpp: FMV first, then
            # the title-local Controller layer, then Vulkan presentation.
            fmv_patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(
                encoding="utf-8"
            )
            main_start = fmv_patch.index(
                "diff --git a/runtime/src/main.cpp b/runtime/src/main.cpp"
            )
            main_end = fmv_patch.find("\ndiff --git ", main_start + 1)
            main_section = fmv_patch[main_start:] if main_end < 0 else fmv_patch[main_start:main_end + 1]
            git("apply", "-", input_text=main_section)

            controller = subprocess.run(
                [
                    cmake, f"-DPSXRECOMP_ROOT={repo}", "-P",
                    str(ROOT / "cmake/ApplyControllerInputPatch.cmake"),
                ],
                text=True, encoding="utf-8", capture_output=True, check=False,
            )
            self.assertEqual(
                controller.returncode, 0,
                f"Controller CMake layer failed:\n{controller.stderr}\n{controller.stdout}",
            )

            previous_patch_path = PATCH_PATH.with_name(
                "psxrecomp-external-fmv-vulkan-previous.patch"
            )
            previous_patch = previous_patch_path.read_text(encoding="utf-8")
            git("apply", "--check", "-", input_text=previous_patch)
            git("apply", "-", input_text=previous_patch)
            git("apply", "--reverse", "--check", "-", input_text=previous_patch)

            # An unrelated edit in a renderer target must block upgrade and
            # survive rollback of the archived layer byte-for-byte.
            vk_source = repo / "runtime/src/gpu_vk_renderer.c"
            pristine_vk_source = vk_source.read_bytes()
            local_edit = b"\n/* unverified local Vulkan edit */\n"
            vk_source.write_bytes(pristine_vk_source + local_edit)

            real_run_git = MODULE.run_git

            def pinned_run_git(framework_path, *args, input_text=None, check=True):
                if args == ("rev-parse", "HEAD"):
                    return subprocess.CompletedProcess(
                        ["git", "rev-parse", "HEAD"], 0, pin + "\n", ""
                    )
                return real_run_git(
                    framework_path, *args, input_text=input_text, check=check
                )

            with mock.patch.object(MODULE, "run_git", side_effect=pinned_run_git):
                with self.assertRaisesRegex(
                    RuntimeError, "Refusing to overwrite unverified Vulkan-FMV target changes"
                ):
                    MODULE.apply_patch(repo, PATCH_PATH)
            normalize_newlines = lambda data: data.replace(bytes((13, 10)), bytes((10,)))
            self.assertEqual(
                normalize_newlines(vk_source.read_bytes()),
                normalize_newlines(pristine_vk_source + local_edit),
            )
            self.assertEqual(
                git("apply", "--reverse", "--check", "-", input_text=previous_patch).returncode,
                0,
            )

            # With only the exact archived layer present, the production
            # patcher must replace it with the current source-publication fix.
            vk_source.write_bytes(pristine_vk_source)
            with mock.patch.object(MODULE, "run_git", side_effect=pinned_run_git):
                result = MODULE.apply_patch(repo, PATCH_PATH)
            self.assertEqual(result, "upgraded previous version")
            vulkan_patch = PATCH_PATH.read_text(encoding="utf-8")
            self.assertEqual(
                git("apply", "--reverse", "--check", "-", input_text=vulkan_patch).returncode,
                0,
            )
            previous_reverse = MODULE.run_git(
                repo, "apply", "--reverse", "--check", "-",
                input_text=previous_patch, check=False,
            )
            self.assertNotEqual(previous_reverse.returncode, 0)


if __name__ == "__main__":
    unittest.main()
