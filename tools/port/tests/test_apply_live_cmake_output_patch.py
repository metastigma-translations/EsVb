from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "tools/port/apply_live_cmake_output_patch.py"
SPEC = importlib.util.spec_from_file_location("apply_live_cmake_output_patch", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class LiveCmakeOutputPatchTests(unittest.TestCase):
    def test_patch_streams_both_configure_and_build_output(self):
        sample = (
            "# synthetic pinned CLI\n"
            + MODULE.ORIGINAL_CONFIGURE
            + "\n\n"
            + MODULE.ORIGINAL_BUILD
            + "\n"
        )
        patched, changed = MODULE.patch_source_text(sample)
        self.assertTrue(changed)
        self.assertEqual(patched.count("subprocess.Popen("), 2)
        self.assertNotIn("capture_output=True", patched)
        self.assertEqual(patched.count("stderr=subprocess.STDOUT"), 2)
        self.assertEqual(patched.count("for raw in proc.stdout:"), 2)
        self.assertEqual(patched.count("progress.log(line)"), 2)
        self.assertIn('combined = "\\n".join(output_lines)', patched)
        self.assertIn('"still dirty after" in combined', patched)

    def test_patch_is_idempotent(self):
        sample = MODULE.ORIGINAL_CONFIGURE + "\n" + MODULE.ORIGINAL_BUILD
        patched, changed = MODULE.patch_source_text(sample)
        self.assertTrue(changed)
        patched_again, changed_again = MODULE.patch_source_text(patched)
        self.assertFalse(changed_again)
        self.assertEqual(patched_again, patched)

    def test_patch_preserves_crlf_and_utf8_bom(self):
        sample = (
            MODULE.ORIGINAL_CONFIGURE + "\n" + MODULE.ORIGINAL_BUILD
        ).replace("\n", "\r\n")
        source = b"\xef\xbb\xbf" + sample.encode("utf-8")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "psxrecomp_cli.py"
            path.write_bytes(source)
            self.assertTrue(MODULE.patch_file(path))
            result = path.read_bytes()
            self.assertTrue(result.startswith(b"\xef\xbb\xbf"))
            self.assertIn(b"\r\n", result)
            self.assertNotIn(b"\n", result.replace(b"\r\n", b""))
            self.assertFalse(MODULE.patch_file(path))

    def test_partial_or_unknown_state_is_rejected(self):
        partial = MODULE.STREAMED_CONFIGURE + "\n" + MODULE.ORIGINAL_BUILD
        with self.assertRaisesRegex(RuntimeError, "unknown/partial"):
            MODULE.patch_source_text(partial)

    def test_patch_is_tied_to_the_known_framework_revision(self):
        self.assertEqual(
            MODULE.EXPECTED_FRAMEWORK_REVISION,
            "b55dd44151ba76cc5c2d8ba8ee32cec34e527300",
        )


if __name__ == "__main__":
    unittest.main()
