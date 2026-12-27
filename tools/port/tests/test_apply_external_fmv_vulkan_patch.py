from __future__ import annotations

import hashlib
import importlib.util
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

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
    def test_framework_revision_is_pinned(self):
        self.assertEqual(
            MODULE.EXPECTED_FRAMEWORK_REVISION,
            "b55dd44151ba76cc5c2d8ba8ee32cec34e527300",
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
                # Do not use text=True for patch stdin: Windows translates LF
                # to CRLF in TextIOWrapper, while these pinned source fixtures
                # are deliberately written with exact LF bytes. Git then sees
                # carriage returns in the patch context and rejects the hunk.
                patch_input = None
                if input_text is not None:
                    normalized = input_text.replace("\\r\\n", "\\n").replace("\\r", "\\n")
                    patch_input = normalized.encode("utf-8")
                completed = subprocess.run(
                    ["git", "-C", str(repo), *args],
                    input=patch_input, text=False,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                )
                stderr = completed.stderr.decode("utf-8", errors="replace")
                stdout = completed.stdout.decode("utf-8", errors="replace")
                self.assertEqual(
                    completed.returncode, 0,
                    f"git {' '.join(args)} failed:\\n{stderr}\\n{stdout}",
                )
                return completed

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
                f"Controller CMake layer failed:\\n{controller.stderr}\\n{controller.stdout}",
            )

            vulkan_patch = PATCH_PATH.read_text(encoding="utf-8")
            git("apply", "--check", "-", input_text=vulkan_patch)
            git("apply", "-", input_text=vulkan_patch)
            git("apply", "--reverse", "--check", "-", input_text=vulkan_patch)


if __name__ == "__main__":
    unittest.main()
