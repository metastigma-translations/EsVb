from __future__ import annotations

import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "tools/port/apply_live_cmake_output_patch.py"
SPEC = importlib.util.spec_from_file_location("apply_live_cmake_output_patch", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


SAMPLE_SOURCE = (
    MODULE.ROOT_LINE + "\n"
    + "EXIT_OK = 0\n\n"
    + MODULE.ORIGINAL_EMITTER_CONFIGURE + "\n\n"
    + MODULE.ORIGINAL_EMITTER_BUILD + "\n\n"
    + MODULE.ORIGINAL_RUNTIME_CONFIGURE + "\n\n"
    + MODULE.ORIGINAL_RUNTIME_BUILD + "\n"
)


class LiveCmakeOutputPatchTests(unittest.TestCase):
    def test_all_four_cmake_steps_use_one_live_streaming_runner(self):
        patched, changed = MODULE.transform_source(
            SAMPLE_SOURCE, Path("C:/portable/EsVb/psxrecomp")
        )
        self.assertTrue(changed)
        self.assertEqual(patched.count("def _run_streamed_process("), 1)
        self.assertEqual(patched.count("subprocess.Popen("), 1)
        self.assertEqual(patched.count("_run_streamed_process("), 5)
        self.assertNotIn("proc = subprocess.run(", patched)
        self.assertEqual(patched.count("stderr=subprocess.STDOUT"), 1)
        self.assertEqual(patched.count("progress.log(line)"), 1)
        self.assertIn("output_lines: list[str] = []", patched)
        self.assertIn('combined = "\\n".join(output_lines)', patched)
        self.assertIn('"still dirty after" in combined', patched)
        self.assertIn("ROOT = Path(" + repr(str(Path("C:/portable/EsVb/psxrecomp").resolve())) + ")", patched)

    def test_transform_is_idempotent_for_the_same_framework_root(self):
        root = Path("C:/portable/EsVb/psxrecomp")
        patched, changed = MODULE.transform_source(SAMPLE_SOURCE, root)
        self.assertTrue(changed)
        patched_again, changed_again = MODULE.transform_source(patched, root)
        self.assertFalse(changed_again)
        self.assertEqual(patched_again, patched)

    def test_patch_file_writes_a_copy_and_preserves_original_bom_and_crlf(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            framework = root / "source" / "psxrecomp"
            framework.mkdir(parents=True)
            source_cli = framework / "psxrecomp_cli.py"
            output_cli = root / "source" / ".cache" / "streamed" / "psxrecomp_cli.py"
            bom = bytes.fromhex("efbbbf")
            original = bom + SAMPLE_SOURCE.replace("\n", "\r\n").encode("utf-8")
            source_cli.write_bytes(original)

            self.assertTrue(MODULE.patch_file(source_cli, output_cli, framework))
            self.assertEqual(source_cli.read_bytes(), original)
            first = output_cli.read_bytes()
            self.assertTrue(first.startswith(bom))
            self.assertIn(b"\r\n", first)
            self.assertNotIn(b"\n", first.replace(b"\r\n", b""))
            self.assertIn(b"subprocess.Popen(", first)
            self.assertFalse(MODULE.patch_file(source_cli, output_cli, framework))
            self.assertEqual(output_cli.read_bytes(), first)

    def test_unknown_or_partially_patched_source_is_rejected(self):
        partial = SAMPLE_SOURCE.replace(
            MODULE.ORIGINAL_RUNTIME_CONFIGURE,
            MODULE.STREAMED_RUNTIME_CONFIGURE,
            1,
        )
        with self.assertRaisesRegex(RuntimeError, "unknown or partially patched"):
            MODULE.transform_source(partial, Path("C:/portable/EsVb/psxrecomp"))

    def test_output_inside_framework_is_rejected_without_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            framework = Path(temp) / "psxrecomp"
            framework.mkdir()
            source_cli = framework / "psxrecomp_cli.py"
            source_cli.write_text(SAMPLE_SOURCE, encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "outside the pinned"):
                MODULE.patch_file(
                    source_cli,
                    framework / "psxrecomp_cli_streaming.py",
                    framework,
                )

    def test_actual_pinned_submodule_cli_matches_all_four_anchor_blocks(self):
        framework = ROOT / "psxrecomp"
        cli = framework / "psxrecomp_cli.py"
        self.assertTrue(cli.is_file(), f"missing pinned PSXRecomp CLI: {cli}")
        revision = subprocess.run(
            ["git", "-C", str(framework), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        self.assertEqual(revision, MODULE.EXPECTED_FRAMEWORK_REVISION)
        source = cli.read_text(encoding="utf-8")
        patched, changed = MODULE.transform_source(source, framework)
        self.assertTrue(changed)
        self.assertEqual(patched.count("_run_streamed_process("), 5)
        # The pinned CLI already uses Popen for non-CMake workers; this transform
        # adds one shared streaming runner without changing those existing workers.
        self.assertEqual(
            patched.count("subprocess.Popen("),
            source.count("subprocess.Popen(") + 1,
        )
        self.assertIn("ROOT = Path(", patched)
        self.assertEqual(cli.read_text(encoding="utf-8"), source)

    def test_patch_is_tied_to_the_known_framework_revision(self):
        self.assertEqual(
            MODULE.EXPECTED_FRAMEWORK_REVISION,
            "b55dd44151ba76cc5c2d8ba8ee32cec34e527300",
        )


if __name__ == "__main__":
    unittest.main()
