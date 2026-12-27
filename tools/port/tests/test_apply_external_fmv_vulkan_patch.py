from __future__ import annotations

import hashlib
import importlib.util
import re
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


if __name__ == "__main__":
    unittest.main()
