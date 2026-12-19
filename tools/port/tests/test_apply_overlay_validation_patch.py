import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.port.apply_overlay_validation_patch import PatchError, apply_patch_bytes, patch_paths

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

    def test_patch_paths_are_reported(self):
        self.assertEqual(patch_paths(PATCH), {"runtime.c"})

    def test_patch_path_traversal_is_rejected(self):
        bad = PATCH.replace(b"runtime.c", b"../runtime.c")
        with self.assertRaisesRegex(PatchError, "unsafe repository path"):
            patch_paths(bad)


if __name__ == "__main__":
    unittest.main()
