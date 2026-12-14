
import importlib.util
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("epica_tool_event120_test", ROOT / "epica_tool.py")
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


class Event120AtomicScrollTests(unittest.TestCase):
    def make_container(self):
        base = 0x2000
        size = 0x27000
        data = bytearray(base + size)
        struct.pack_into("<II", data, 0, module.DIR_SIZE, 4)
        struct.pack_into("<II", data, 8, base, size)
        data[module.DIR_SIZE:module.DIR_SIZE + 4] = b"TEST"
        data[base + module.EVENT120_SCROLL_STEP_RESOURCE_OFFSET:base + module.EVENT120_SCROLL_STEP_RESOURCE_OFFSET + 4] = module.EVENT120_SCROLL_STEP_OLD
        data[base + module.EVENT120_SCROLL_COUNT_RESOURCE_OFFSET:base + module.EVENT120_SCROLL_COUNT_RESOURCE_OFFSET + 4] = module.EVENT120_SCROLL_COUNT_OLD
        return bytes(data)

    def test_only_two_immediate_words_change(self):
        source = self.make_container()
        patched, report = module.patch_event120_atomic_scroll_bytes(source)
        changed = [i for i, (a, b) in enumerate(zip(source, patched)) if a != b]
        self.assertEqual(changed, [0x2000 + 0x26A70, 0x2000 + 0x26A80])
        self.assertEqual(report["changed_offsets"], changed)

    def test_patch_is_idempotent(self):
        patched, _ = module.patch_event120_atomic_scroll_bytes(self.make_container())
        second, report = module.patch_event120_atomic_scroll_bytes(patched)
        self.assertEqual(second, patched)
        self.assertEqual(report["changed_offsets"], [])

    def test_verifier_rejects_original_and_accepts_patched(self):
        source = self.make_container()
        with self.assertRaises(ValueError):
            module.verify_event120_atomic_scroll_bytes(source)
        patched, _ = module.patch_event120_atomic_scroll_bytes(source)
        module.verify_event120_atomic_scroll_bytes(patched)

    def test_rejects_unknown_instruction(self):
        source = bytearray(self.make_container())
        source[0x2000 + 0x26A70] ^= 1
        with self.assertRaises(ValueError):
            module.patch_event120_atomic_scroll_bytes(bytes(source))

    def test_rejects_short_resource(self):
        source = bytearray(self.make_container())
        struct.pack_into("<I", source, 12, 0x26A70 + 2)
        with self.assertRaises(ValueError):
            module.patch_event120_atomic_scroll_bytes(bytes(source))
    unittest.main()


class TwoBatEvent120IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo_root = ROOT.parents[1]

    def test_root_bats_route_to_the_two_python_workflow_modes(self):
        unpack_bat = (self.repo_root / "01_UNPACK_AND_DUMP.bat").read_text(encoding="utf-8")
        build_bat = (self.repo_root / "02_BUILD_PATCH_REPACK.bat").read_text(encoding="utf-8")
        self.assertIn("workflow_two_bat.py unpack", unpack_bat)
        self.assertIn("workflow_two_bat.py build", build_bat)
        self.assertIn('set "WORKFLOW_RC=%ERRORLEVEL%"', unpack_bat)
        self.assertIn('set "WORKFLOW_RC=%ERRORLEVEL%"', build_bat)

    def test_build_workflow_applies_and_verifies_event120_scroll_patch(self):
        workflow = (self.repo_root / "workflow_two_bat.py").read_text(encoding="utf-8")
        pack_call = 'run(EPICA_TOOL, "pack", final_work, "-o", output_bin,\n            "--base", EPICA, "--event120-atomic-scroll")'
        self.assertIn(pack_call, workflow)
        self.assertEqual(workflow.count('"verify-event120-scroll"'), 2)
        verify_call = '"--checkdir", check_dir, "--container", output_bin, "--event120-atomic-scroll"'
        self.assertIn(verify_call, workflow)

    def test_epica_tool_exposes_patch_and_verification_commands(self):
        tool = (self.repo_root / "tools" / "epica" / "epica_tool.py").read_text(encoding="utf-8")
        self.assertIn('"--event120-atomic-scroll"', tool)
        self.assertIn('"verify-event120-scroll"', tool)
        self.assertIn("patch_event120_atomic_scroll_bytes", tool)
        self.assertIn("verify_event120_atomic_scroll_bytes", tool)

    def test_packed_resource_verifier_allows_only_the_two_event120_words(self):
        merge = (self.repo_root / "tools" / "font" / "merge_ru_font.py").read_text(encoding="utf-8")
        self.assertIn("expected_resource_after_event120_patch", merge)
        self.assertIn('"--event120-atomic-scroll"', merge)
        self.assertIn("event120_atomic_scroll_verified", merge)


if __name__ == "__main__":
    unittest.main()
