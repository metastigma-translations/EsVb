#!/usr/bin/env python3
"""Regression tests for the two-BAT export / seed-import separation."""
from __future__ import annotations

import ast
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parents[3]
WORKFLOW_PATH = KIT_ROOT / "workflow_two_bat.py"
spec = importlib.util.spec_from_file_location("workflow_two_bat_test", WORKFLOW_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("cannot load workflow_two_bat.py")
workflow = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = workflow
spec.loader.exec_module(workflow)


class TwoBatSeedFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.dumps = self.root / "DUMPS"
        self.tmp = self.root / ".BUILD_TMP"
        self.seed = self.root / "seed"
        for name in ("A_BE16", "B_EVENT_BE16", "C_NESTED", "D_LZSS_NESTED"):
            (self.dumps / name).mkdir(parents=True)
        (self.root / "tools" / "japanese").mkdir(parents=True)
        shutil.copy2(KIT_ROOT / "tools" / "japanese" / "migrate_legacy_dumps.py",
                     self.root / "tools" / "japanese" / "migrate_legacy_dumps.py")
        self.seed.mkdir()
        self.tmp.mkdir()
        workflow.ROOT = self.root
        workflow.DUMPS = self.dumps
        workflow.TMP = self.tmp
        workflow.PY = sys.executable

    def tearDown(self) -> None:
        self.temp.cleanup()

    @staticmethod
    def payload(translation: str, resource_id: int = 481) -> dict:
        return {
            "format": "nested-le32-le16-text-bank",
            "resource_id": resource_id,
            "source_sha256": "a" * 64,
            "source_size": 16,
            "directory_bytes": 12,
            "outer_offsets": [12, 16],
            "pointer_count": 1,
            "segment_count": 1,
            "pointer_width": 2,
            "pointer_endian": "little",
            "table_size": 2,
            "encoding": "cp932",
            "records": [{
                "index": 0,
                "relative_offset": 2,
                "original_end": 6,
                "text": "日本語",
                "raw_text_hex": "93 fa 96 7b 8c ea",
                "suffix_hex": "00",
                "translation": translation,
            }],
        }

    def write_json(self, path: Path, payload: dict) -> bytes:
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        path.write_bytes(raw)
        return raw

    def test_seed_added_after_export_is_checked_by_build_stage_without_redump(self) -> None:
        # Simulate the output of the one-time first BAT.
        original_target_481 = self.dumps / "D_LZSS_NESTED" / "0481.json"
        original_target_482 = self.dumps / "D_LZSS_NESTED" / "0482.json"
        original_bytes_481 = self.write_json(original_target_481, self.payload("日本語"))
        original_bytes_482 = self.write_json(original_target_482, self.payload("次の日本語", 482))

        # First seed is added after export is already complete.
        seed_file_481 = self.seed / "my_translation_backup.json"
        seed_bytes_481 = self.write_json(seed_file_481, self.payload("Русский перевод"))
        staged = workflow.stage_text_dumps_for_build()
        staged_target_481 = json.loads((staged["D_LZSS_NESTED"] / "0481.json").read_text(encoding="utf-8"))
        self.assertEqual(staged_target_481["records"][0]["translation"], "Русский перевод")

        # Add a new seed file afterwards. Only INSERT/BUILD staging runs again;
        # the already-exported DUMPS folders are not regenerated.
        shutil.rmtree(self.tmp / "TEXT_DUMPS")
        seed_file_482 = self.seed / "nested" / "second_user_seed.json"
        seed_bytes_482 = self.write_json(seed_file_482, self.payload("Второй перевод", 482))
        staged_again = workflow.stage_text_dumps_for_build()
        staged_target_481 = json.loads((staged_again["D_LZSS_NESTED"] / "0481.json").read_text(encoding="utf-8"))
        staged_target_482 = json.loads((staged_again["D_LZSS_NESTED"] / "0482.json").read_text(encoding="utf-8"))

        self.assertEqual(staged_target_481["records"][0]["translation"], "Русский перевод")
        self.assertEqual(staged_target_482["records"][0]["translation"], "Второй перевод")
        self.assertEqual(original_target_481.read_bytes(), original_bytes_481, "exported DUMPS must remain unchanged")
        self.assertEqual(original_target_482.read_bytes(), original_bytes_482, "exported DUMPS must remain unchanged")
        self.assertEqual(seed_file_481.read_bytes(), seed_bytes_481, "user seed must remain unchanged")
        self.assertEqual(seed_file_482.read_bytes(), seed_bytes_482, "user seed must remain unchanged")
        report = json.loads((self.dumps / "SEED_IMPORT_REPORT_RU.json").read_text(encoding="utf-8"))
        self.assertEqual(report["seed_files_used"], 2)
        self.assertEqual(report["records_copied"], 2)

    def test_nested_seed_survives_whole_resource_sha_change_when_every_record_matches(self) -> None:
        target = self.dumps / "D_LZSS_NESTED" / "0481.json"
        target_payload = self.payload("日本語")
        target_payload["source_sha256"] = "b" * 64
        target_bytes = self.write_json(target, target_payload)

        seed = self.seed / "0481.json"
        seed_payload = self.payload("Русский перевод")
        seed_payload["source_sha256"] = "a" * 64
        seed_bytes = self.write_json(seed, seed_payload)

        # Exercise the actual production migrator used by the build staging.
        import subprocess
        result = subprocess.run([
            sys.executable,
            str(self.root / "tools" / "japanese" / "migrate_legacy_dumps.py"),
            "--target-dirs", str(self.dumps / "D_LZSS_NESTED"),
            "--legacy-dir", str(self.root / "missing-old-dumps"),
            "--seed-dir", str(self.seed),
            "--report", str(self.dumps / "SEED_IMPORT_REPORT_RU.json"),
        ], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        imported = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(imported["records"][0]["translation"], "Русский перевод")
        self.assertEqual(target_payload["source_sha256"], "b" * 64)
        report = json.loads((self.dumps / "SEED_IMPORT_REPORT_RU.json").read_text(encoding="utf-8"))
        self.assertEqual(report["records_copied"], 1)
        self.assertEqual(report["seed_files_not_matched"], [])
        self.assertEqual(seed.read_bytes(), seed_bytes, "seed must remain unchanged")

    def test_nested_seed_with_text_decode_difference_imports_by_raw_bytes(self) -> None:
        target = self.dumps / "D_LZSS_NESTED" / "0481.json"
        target_payload = self.payload("日本語")
        target_payload["source_sha256"] = "b" * 64
        self.write_json(target, target_payload)
        seed = self.seed / "0481.json"
        seed_payload = self.payload("Русский перевод")
        seed_payload["source_sha256"] = "a" * 64
        seed_payload["records"][0]["text"] = "ДРУГОЙ ТЕКСТОВЫЙ ДЕКОДЕР"
        self.write_json(seed, seed_payload)

        import subprocess
        result = subprocess.run([
            sys.executable,
            str(self.root / "tools" / "japanese" / "migrate_legacy_dumps.py"),
            "--target-dirs", str(self.dumps / "D_LZSS_NESTED"),
            "--legacy-dir", str(self.root / "missing-old-dumps"),
            "--seed-dir", str(self.seed),
            "--report", str(self.dumps / "SEED_IMPORT_REPORT_RU.json"),
        ], cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads((self.dumps / "SEED_IMPORT_REPORT_RU.json").read_text(encoding="utf-8"))
        imported = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(report["records_copied"], 1)
        self.assertEqual(report["seed_files_not_matched"], [])
        self.assertEqual(imported["records"][0]["translation"], "Русский перевод")
        self.assertEqual(imported["records"][0]["text"], "日本語")

    def test_first_bat_does_not_call_seed_migrator_and_build_does(self) -> None:
        tree = ast.parse(WORKFLOW_PATH.read_text(encoding="utf-8"))
        funcs = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
        unpack_source = ast.get_source_segment(WORKFLOW_PATH.read_text(encoding="utf-8"), funcs["run_unpack"])
        build_source = ast.get_source_segment(WORKFLOW_PATH.read_text(encoding="utf-8"), funcs["run_build"])
        self.assertNotIn("migrate_legacy_dumps.py", unpack_source)
        self.assertIn("stage_text_dumps_for_build()", build_source)
        repair_call = 'run("tools/japanese/patch_ascii_compat.py")'
        first_scan = 'run("tools/japanese/jp_text_tool.py", "scan"'
        self.assertIn(repair_call, unpack_source)
        self.assertLess(unpack_source.index(repair_call), unpack_source.index(first_scan),
                        "marker decoder/alignment repair must run before the first text inventory")


if __name__ == "__main__":
    unittest.main()
