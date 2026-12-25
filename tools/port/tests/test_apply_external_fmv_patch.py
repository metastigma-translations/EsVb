from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "tools/port/apply_external_fmv_patch.py"
SPEC = importlib.util.spec_from_file_location("apply_external_fmv_patch", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ExternalFmvPatchTests(unittest.TestCase):
    def test_framework_revision_is_pinned(self):
        self.assertEqual(
            MODULE.EXPECTED_FRAMEWORK_REVISION,
            "b55dd44151ba76cc5c2d8ba8ee32cec34e527300",
        )

    def test_allow_list_contains_only_fmv_runtime_surfaces(self):
        self.assertEqual(
            MODULE.ALLOWED_PATHS,
            {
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
            },
        )

    def test_real_patch_targets_only_allow_list(self):
        patch = ROOT / "patches/upstream/psxrecomp-external-fmv.patch"
        paths = MODULE.patch_paths(patch.read_text(encoding="utf-8"))
        self.assertEqual(paths, MODULE.ALLOWED_PATHS)

    def test_cmake_target_insertion_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temporary:
            framework = Path(temporary)
            runtime = framework / "runtime"
            runtime.mkdir()
            cmake = runtime / "CMakeLists.txt"
            anchor = "    set_tests_properties(gpu_fmv_hd_test PROPERTIES TIMEOUT 20)\n"
            cmake.write_text("if(BUILD_TESTING)\n" + anchor + "endif()\n", encoding="utf-8")
            self.assertTrue(MODULE.ensure_xa_external_test_target(framework))
            first = cmake.read_text(encoding="utf-8")
            self.assertIn("add_executable(xa_external_audio_cadence_test", first)
            self.assertIn("src/psx_sha256.c", first)
            self.assertFalse(MODULE.ensure_xa_external_test_target(framework))
            self.assertEqual(cmake.read_text(encoding="utf-8"), first)
            self.assertEqual(first.count("xa_external_audio_cadence_test"), 4)

    def test_cmake_target_insertion_refuses_missing_anchor(self):
        with tempfile.TemporaryDirectory() as temporary:
            framework = Path(temporary)
            runtime = framework / "runtime"
            runtime.mkdir()
            (runtime / "CMakeLists.txt").write_text("project(test)\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                MODULE.ensure_xa_external_test_target(framework)

    def test_external_xa_replacement_preserves_stream_cadence(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        self.assertIn("xa_stream_file = file;", patch)
        self.assertIn("xa_stream_channel = channel;", patch)
        self.assertIn("xa_stream_coding = coding;", patch)
        self.assertIn("xa_stream_active = 1;", patch)
        self.assertIn("xa_hist_l[0] = xa_hist_l[1] = 0;", patch)
        self.assertNotIn("+            xa_stream_active = 0;", patch)

    def test_presenter_uses_colour_only_decode_serial(self):
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        self.assertIn("mdec_get_color_decode_count", patch)
        self.assertIn('#include "mdec.h"', patch)
        self.assertIn("g_mdec_color_decode_count++", patch)
        self.assertIn("luma-only 4/8-bit decodes", patch)

    def test_cdrom_fifo_regression_is_selected_and_link_fixture_has_provider_stub(self):
        workflow = (ROOT / ".github/workflows/overlay-validation-patch.yml").read_text(encoding="utf-8")
        patch = (ROOT / "patches/upstream/psxrecomp-external-fmv.patch").read_text(encoding="utf-8")
        self.assertIn("cdrom_sector_fifo_test", workflow)
        self.assertIn("cdrom_sector_fifo_test)$'", workflow)
        self.assertIn("gpu_fmv_hd_decode_external_audio_sector", patch)
        self.assertEqual(workflow.count("- name: Link the standalone PSX runtime"), 1)
        self.assertEqual(workflow.count("- name: Upload CMake configuration and test logs"), 1)

    def test_path_traversal_is_rejected(self):
        bad = (
            "diff --git a/../../CMakeLists.txt b/../../CMakeLists.txt\\n"
            "--- a/../../CMakeLists.txt\\n+++ b/../../CMakeLists.txt\\n"
        )
        with self.assertRaises(RuntimeError):
            MODULE.patch_paths(bad)

    def test_rename_is_rejected(self):
        bad = "diff --git a/runtime/src/a.c b/runtime/src/b.c\n"
        with self.assertRaises(RuntimeError):
            MODULE.patch_paths(bad)

    def test_empty_patch_is_rejected(self):
        with self.assertRaises(RuntimeError):
            MODULE.patch_paths("")

if __name__ == "__main__":
    unittest.main()
", workflow)
        self.assertIn("gpu_fmv_hd_decode_external_audio_sector", fixture)
        self.assertEqual(workflow.count("- name: Link the standalone PSX runtime"), 1)
        self.assertEqual(workflow.count("- name: Upload CMake configuration and test logs"), 1)

    def test_path_traversal_is_rejected(self):
        bad = (
            "diff --git a/../../CMakeLists.txt b/../../CMakeLists.txt\n"
            "--- a/../../CMakeLists.txt\n+++ b/../../CMakeLists.txt\n"
        )
        with self.assertRaises(RuntimeError):
            MODULE.patch_paths(bad)

    def test_rename_is_rejected(self):
        bad = "diff --git a/runtime/src/a.c b/runtime/src/b.c\n"
        with self.assertRaises(RuntimeError):
            MODULE.patch_paths(bad)

    def test_empty_patch_is_rejected(self):
        with self.assertRaises(RuntimeError):
            MODULE.patch_paths("")

if __name__ == "__main__":
    unittest.main()
