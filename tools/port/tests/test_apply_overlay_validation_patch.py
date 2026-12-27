import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tools.port.apply_overlay_validation_patch import (
    EXPECTED_EXTERNAL_FMV_PATCH_SHA256,
    EXPECTED_PREVIOUS_EXTERNAL_FMV_PATCH_SHA256,
    PREVIOUS_EXTERNAL_FMV_PATCH_RELATIVE,
    EXPECTED_PATCH_SHA256,
    EXTERNAL_FMV_PATCH_RELATIVE,
    PATCH_ARCHIVE_RELATIVE,
    PatchError,
    apply_patch_bytes,
    decode_patch_archive,
    patch_paths,
    normalize_patch_bytes,
    _patch_subset,
    _external_fmv_indexless_markers_present,
    _overlay_and_fmv_cosim_hooks_present,
    _external_fmv_layer_is_applied,
)

PATCH = b"""diff --git a/runtime.c b/runtime.c
index 1111111..2222222 100644
--- a/runtime.c
+++ b/runtime.c
@@ -1 +1 @@
-int value = 1;
+int value = 2;
"""


class OverlayPatchApplicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "EsVb patch tests")
        self.git("config", "user.email", "test@example.invalid")
        (self.repo / "runtime.c").write_text("int value = 1;\n", encoding="utf-8")
        self.git("add", "runtime.c")
        self.git("commit", "-q", "-m", "base")
        self.base = self.git("rev-parse", "HEAD")
        self.digest = hashlib.sha256(PATCH).hexdigest()

    def tearDown(self):
        self.temp.cleanup()

    def git(self, *args, input_bytes=None):
        result = subprocess.run(["git", "-C", str(self.repo), *args], input=input_bytes,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        return result.stdout.decode("utf-8").strip()

    def test_apply_and_repeat_is_idempotent(self):
        self.assertEqual(apply_patch_bytes(self.repo, PATCH, expected_commit=self.base,
            expected_patch_sha256=self.digest), "applied")
        self.assertEqual((self.repo / "runtime.c").read_text(encoding="utf-8"), "int value = 2;\n")
        self.assertEqual(apply_patch_bytes(self.repo, PATCH, expected_commit=self.base,
            expected_patch_sha256=self.digest), "already applied")

    def test_wrong_commit_is_rejected(self):
        with self.assertRaisesRegex(PatchError, "revision mismatch"):
            apply_patch_bytes(self.repo, PATCH, expected_commit="0" * 40,
                expected_patch_sha256=self.digest)

    def test_wrong_patch_hash_is_rejected(self):
        with self.assertRaisesRegex(PatchError, "patch SHA-256 mismatch"):
            apply_patch_bytes(self.repo, PATCH, expected_commit=self.base,
                expected_patch_sha256="0" * 64)

    def test_overlapping_local_modification_is_rejected(self):
        (self.repo / "runtime.c").write_text("int value = 7;\n", encoding="utf-8")
        with self.assertRaisesRegex(PatchError, "local changes"):
            apply_patch_bytes(self.repo, PATCH, expected_commit=self.base,
                expected_patch_sha256=self.digest)

    def test_decode_archived_production_patch(self):
        archive = Path(__file__).resolve().parents[3] / PATCH_ARCHIVE_RELATIVE
        patch = decode_patch_archive(archive)
        self.assertEqual(hashlib.sha256(patch).hexdigest(), EXPECTED_PATCH_SHA256)
        self.assertGreater(len(patch), 20000)

    def test_external_fmv_patch_digest_matches_pinned_patch(self):
        patch = Path(__file__).resolve().parents[3] / EXTERNAL_FMV_PATCH_RELATIVE
        raw = patch.read_bytes()
        canonical = normalize_patch_bytes(raw)
        self.assertEqual(
            hashlib.sha256(canonical).hexdigest(),
            EXPECTED_EXTERNAL_FMV_PATCH_SHA256,
        )
        self.assertEqual(
            hashlib.sha256(normalize_patch_bytes(canonical.replace(b"\n", b"\r\n"))).hexdigest(),
            EXPECTED_EXTERNAL_FMV_PATCH_SHA256,
        )

    def test_patch_paths_are_reported(self):
        self.assertEqual(patch_paths(PATCH), {"runtime.c"})

    def test_patch_path_helpers_accept_windows_crlf(self):
        windows_patch = PATCH.replace(b"\n", b"\r\n")
        self.assertEqual(patch_paths(windows_patch), {"runtime.c"})
        subset = _patch_subset(windows_patch, {"runtime.c"})
        self.assertTrue(subset)
        self.assertEqual(normalize_patch_bytes(windows_patch), PATCH)

    def test_patch_path_traversal_is_rejected(self):
        bad = PATCH.replace(b"runtime.c", b"../runtime.c")
        with self.assertRaisesRegex(PatchError, "unsafe repository path"):
            patch_paths(bad)



    def test_previous_external_fmv_patch_archive_digest_matches_pin(self):
        archive = Path(__file__).resolve().parents[3] / PREVIOUS_EXTERNAL_FMV_PATCH_RELATIVE
        raw = normalize_patch_bytes(archive.read_bytes())
        self.assertEqual(hashlib.sha256(raw).hexdigest(), EXPECTED_PREVIOUS_EXTERNAL_FMV_PATCH_SHA256)


    def test_indexless_fmv_recognizer_requires_all_three_stream_markers(self):
        gpu = (
            "if (setloc_lba == starts[i] || setloc_lba == starts[i] - 1)\n"
            "static const int32_t starts[] = { 55409, 69209, 83009 };\n"
            "int gpu_fmv_hd_get_stella_source_frame(\n"
            "gpu_fmv_hd_get_stella_source_frame(\n"
        )
        gpu_test = (
            "gpu_fmv_hd_get_stella_source_frame(55409, 55409, 55418, &source_frame)\n"
            "gpu_fmv_hd_get_stella_source_frame(69209, 69209, 69218, &source_frame)\n"
            "gpu_fmv_hd_get_stella_source_frame(83009, 88839, 88847, &source_frame)\n"
            "gpu_fmv_hd_get_stella_source_frame(55409, 55410, 55418, &source_frame)\n"
            "SetLoc 55408 pre-roll selects external MP4 frame zero without index.bin\n"
        )
        self.assertTrue(_external_fmv_indexless_markers_present(gpu, gpu_test))
        self.assertFalse(_external_fmv_indexless_markers_present(
            gpu.replace("starts[i] - 1", "starts[i] - 2"), gpu_test
        ))
        self.assertFalse(_external_fmv_indexless_markers_present(
            gpu, gpu_test.replace("SetLoc 55408 pre-roll", "SetLoc mismatch")
        ))

    def test_cosim_layer_recognition_requires_exactly_one_of_both_hooks(self):
        overlay_hook = "psx_overlay_ram_write_notify((uint32_t)s_inj_ram_phys, 1u);"
        fmv_hook = "psx_fmv_provenance_invalidate_physical_range((uint32_t)s_inj_ram_phys, 1u);"
        self.assertTrue(_overlay_and_fmv_cosim_hooks_present(overlay_hook + "\n" + fmv_hook))
        self.assertFalse(_overlay_and_fmv_cosim_hooks_present(fmv_hook))
        self.assertFalse(_overlay_and_fmv_cosim_hooks_present(
            overlay_hook + "\n" + overlay_hook + "\n" + fmv_hook
        ))

    def test_layered_external_fmv_is_recognized_after_indexless_files_evolve(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            framework = workspace / "psxrecomp"
            (framework / "runtime" / "src").mkdir(parents=True)
            (framework / "runtime" / "tests").mkdir(parents=True)

            archive_target = workspace / PATCH_ARCHIVE_RELATIVE
            archive_target.parent.mkdir(parents=True, exist_ok=True)
            archive_target.write_bytes((ROOT / PATCH_ARCHIVE_RELATIVE).read_bytes())
            external_target = workspace / EXTERNAL_FMV_PATCH_RELATIVE
            external_target.parent.mkdir(parents=True, exist_ok=True)
            external_target.write_bytes((ROOT / EXTERNAL_FMV_PATCH_RELATIVE).read_bytes())

            gpu = (
                "if (setloc_lba == starts[i] || setloc_lba == starts[i] - 1)\n"
                "static const int32_t starts[] = { 55409, 69209, 83009 };\n"
                "int gpu_fmv_hd_get_stella_source_frame(\n"
                "gpu_fmv_hd_get_stella_source_frame(\n"
            )
            gpu_test = (
                "gpu_fmv_hd_get_stella_source_frame(55409, 55409, 55418, &source_frame)\n"
                "gpu_fmv_hd_get_stella_source_frame(69209, 69209, 69218, &source_frame)\n"
                "gpu_fmv_hd_get_stella_source_frame(83009, 88839, 88847, &source_frame)\n"
                "gpu_fmv_hd_get_stella_source_frame(55409, 55410, 55418, &source_frame)\n"
                "SetLoc 55408 pre-roll selects external MP4 frame zero without index.bin\n"
            )
            (framework / "runtime/src/gpu_fmv_hd.c").write_text(gpu, encoding="utf-8")
            (framework / "runtime/tests/test_gpu_fmv_hd.cpp").write_text(gpu_test, encoding="utf-8")
            (framework / "runtime/CMakeLists.txt").write_text(
                "xa_external_audio_cadence_test\n", encoding="utf-8"
            )
            overlay_hook = "psx_overlay_ram_write_notify((uint32_t)s_inj_ram_phys, 1u);"
            fmv_hook = "psx_fmv_provenance_invalidate_physical_range((uint32_t)s_inj_ram_phys, 1u);"
            cosim_path = framework / "runtime/src/cosim_state.c"
            cosim_path.write_text(overlay_hook + "\n" + fmv_hook + "\n", encoding="utf-8")

            overlay_paths = patch_paths(decode_patch_archive(archive_target))
            completed = subprocess.CompletedProcess([], 0, b"", b"")
            with mock.patch.object(MODULE, "_git", return_value=completed):
                self.assertTrue(_external_fmv_layer_is_applied(framework, overlay_paths))
                cosim_path.write_text(fmv_hook + "\n", encoding="utf-8")
                self.assertFalse(_external_fmv_layer_is_applied(framework, overlay_paths))


if __name__ == "__main__":
    unittest.main()
