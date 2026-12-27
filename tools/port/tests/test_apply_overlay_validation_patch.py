import hashlib
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "tools/port/apply_overlay_validation_patch.py"
SPEC = importlib.util.spec_from_file_location("apply_overlay_validation_patch", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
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
    _overlay_layer_is_applied,
    _external_fmv_main_layer_is_applied,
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

    def test_previous_fmv_main_hunk_is_recognized_before_controller_layer(self):
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            (repo / "runtime/src").mkdir(parents=True)
            OverlayPatchApplicationTests._git_repo(repo)
            main = repo / "runtime/src/main.cpp"
            main.write_text(
                "void main_entry(void) {\n"
                "    before();\n"
                "    after();\n"
                "}\n",
                encoding="utf-8",
            )
            OverlayPatchApplicationTests._git(repo, "add", ".")
            OverlayPatchApplicationTests._git(repo, "commit", "-qm", "pinned base")

            patch = (
                "diff --git a/runtime/src/main.cpp b/runtime/src/main.cpp\n"
                "--- a/runtime/src/main.cpp\n"
                "+++ b/runtime/src/main.cpp\n"
                "@@ -1,4 +1,6 @@\n"
                " void main_entry(void) {\n"
                "     before();\n"
                "+    gpu_fmv_hd_capture_native_frame();\n"
                "+    mdec_get_last_color_decode_source();\n"
                "     after();\n"
                " }\n"
            ).encode("utf-8")
            OverlayPatchApplicationTests._git_apply(repo, patch)
            self.assertTrue(MODULE._external_fmv_main_layer_is_applied(
                repo, patch, main.read_text(encoding="utf-8")
            ))

            # Controller Input is a later CMake layer. Its additions change
            # this same hunk, so the exact FMV reverse-check no longer matches;
            # the full controller marker set must then be present.
            main.write_text(
                "void main_entry(void) {\n"
                "    before();\n"
                "    gpu_fmv_hd_capture_native_frame();\n"
                "    mdec_get_last_color_decode_source();\n"
                "    // SDL_JOYSTICK_HIDAPI_FLYDIGI\n"
                "    // gamepad_candidates\n"
                "    // no SDL GameController for slot\n"
                "    // SDL_GameControllerOpen failed for slot\n"
                "    // Player %d source kind=\n"
                "    after();\n"
                "}\n",
                encoding="utf-8",
            )
            self.assertTrue(MODULE._external_fmv_main_layer_is_applied(
                repo, patch, main.read_text(encoding="utf-8")
            ))

            broken = main.read_text(encoding="utf-8").replace(
                "mdec_get_last_color_decode_source();\n", ""
            )
            self.assertFalse(MODULE._external_fmv_main_layer_is_applied(
                repo, patch, broken
            ))

    def test_overlay_layer_is_recognized_with_real_git_reverse_check(self):
        with tempfile.TemporaryDirectory() as temporary:
            workspace = Path(temporary)
            framework = workspace / "psxrecomp"
            (framework / "runtime" / "src").mkdir(parents=True)
            self._git_repo(framework)

            fixture = framework / "runtime/src/overlay_fixture.c"
            fixture.write_bytes(b"int overlay_fixture = 0;\n")
            cosim = framework / "runtime/src/cosim_state.c"
            cosim.write_bytes(b"void raw_write(void) {\n}\n")
            self._git(framework, "add", ".")
            self._git(framework, "commit", "-qm", "pinned base")
            base = self._git(framework, "rev-parse", "HEAD")

            overlay_hook = "psx_overlay_ram_write_notify((uint32_t)s_inj_ram_phys, 1u);"
            fmv_hook = (
                "psx_fmv_provenance_invalidate_physical_range("
                "(uint32_t)s_inj_ram_phys, 1u);"
            )
            overlay_patch = (
                "diff --git a/runtime/src/overlay_fixture.c b/runtime/src/overlay_fixture.c\n"
                "--- a/runtime/src/overlay_fixture.c\n"
                "+++ b/runtime/src/overlay_fixture.c\n"
                "@@ -1 +1 @@\n"
                "-int overlay_fixture = 0;\n"
                "+int overlay_fixture = 1;\n"
                "diff --git a/runtime/src/cosim_state.c b/runtime/src/cosim_state.c\n"
                "--- a/runtime/src/cosim_state.c\n"
                "+++ b/runtime/src/cosim_state.c\n"
                "@@ -1,2 +1,3 @@\n"
                " void raw_write(void) {\n"
                "+    psx_overlay_ram_write_notify((uint32_t)s_inj_ram_phys, 1u);\n"
                " }\n"
            ).encode("utf-8")
            archive = workspace / PATCH_ARCHIVE_RELATIVE
            archive.parent.mkdir(parents=True, exist_ok=True)
            archive.write_bytes(b"synthetic archive; decoder is stubbed for this unit test")

            self._git_apply(framework, overlay_patch)
            cosim.write_bytes((
                "void raw_write(void) {\n"
                + "    " + overlay_hook + "\n"
                + "    " + fmv_hook + "\n"
                + "}\n"
            ).encode("utf-8"))
            overlay_paths = patch_paths(overlay_patch)
            digest = hashlib.sha256(overlay_patch).hexdigest()

            with mock.patch.object(MODULE, "decode_patch_archive", return_value=overlay_patch):
                self.assertTrue(MODULE._overlay_layer_is_applied(framework, overlay_paths))
                self.assertEqual(
                    MODULE.apply_patch_bytes(
                        framework, overlay_patch,
                        expected_commit=base,
                        expected_patch_sha256=digest,
                    ),
                    "already applied (overlay layer; FMV patcher may resume)",
                )

                # The overlay hook is mandatory, and neither a duplicate FMV
                # hook nor an edited overlay-owned file may be accepted.
                cosim.write_bytes((
                    "void raw_write(void) {\n"
                    + "    " + overlay_hook + "\n"
                    + "    " + fmv_hook + "\n"
                    + "    " + fmv_hook + "\n"
                    + "}\n"
                ).encode("utf-8"))
                self.assertFalse(MODULE._overlay_layer_is_applied(framework, overlay_paths))

                cosim.write_bytes((
                    "void raw_write(void) {\n"
                    + "    " + overlay_hook + "\n"
                    + "    " + fmv_hook + "\n"
                    + "}\n"
                ).encode("utf-8"))
                fixture.write_bytes(b"int overlay_fixture = 7;\n")
                self.assertFalse(MODULE._overlay_layer_is_applied(framework, overlay_paths))
                with self.assertRaisesRegex(PatchError, "local changes"):
                    MODULE.apply_patch_bytes(
                        framework, overlay_patch,
                        expected_commit=base,
                        expected_patch_sha256=digest,
                    )

    @staticmethod
    def _git(framework, *args):
        result = subprocess.run(
            ["git", "-C", str(framework), *args],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if result.returncode:
            raise AssertionError(result.stderr.decode("utf-8", "replace"))
        return result.stdout.decode("utf-8").strip()

    @staticmethod
    def _git_repo(framework):
        for args in (
            ("init", "-q"),
            ("config", "user.name", "EsVb patch tests"),
            ("config", "user.email", "test@example.invalid"),
            # Isolate this temporary fixture from the machine-wide Git
            # autocrlf setting. The fixture files below are written as LF bytes.
            ("config", "core.autocrlf", "false"),
            ("config", "core.eol", "lf"),
        ):
            OverlayPatchApplicationTests._git(framework, *args)

    @staticmethod
    def _git_apply(framework, patch):
        result = subprocess.run(
            ["git", "-C", str(framework), "apply", "-"],
            input=patch, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if result.returncode:
            raise AssertionError(result.stderr.decode("utf-8", "replace"))


if __name__ == "__main__":
    unittest.main()
