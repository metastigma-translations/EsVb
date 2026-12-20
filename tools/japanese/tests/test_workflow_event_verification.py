import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TOOL_DIR = ROOT / "tools" / "japanese"
for path in (str(ROOT), str(TOOL_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

import jp_text_tool as jp
import workflow_two_bat as workflow


class FinalEventVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.work = self.root / "work"
        self.dumps = self.root / "B_EVENT_BE16"
        (self.work / "resources").mkdir(parents=True)
        self.dumps.mkdir()

        block0 = b"\x01\x02\x03" + "日本語".encode("cp932") + b"\x00"
        table_size = 2
        raw = struct.pack(">HHH", 0x0004, 4, table_size) + block0
        self.original = raw
        self.dump = jp.initialize_translation_fields(jp.parse_event_be16_bank(raw))
        self.dump["resource_id"] = 120
        self.dump["header_prefix_hex"] = raw[:self.dump["table_base"]].hex()
        self.dump["records"][0]["translation"] = "Русский текст"

    def tearDown(self):
        self.temp.cleanup()

    def write_dump(self):
        (self.dumps / "0120.json").write_text(
            json.dumps(self.dump, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def test_verifies_translated_event_record_in_final_workdir(self):
        final_resource = jp.build_event_be16_bank(self.dump)
        (self.work / "resources" / "0120.bin").write_bytes(final_resource)
        self.write_dump()

        report = workflow.verify_event_translations(self.work, self.dumps, 120, 120)
        self.assertEqual(report["resources_checked"], 1)
        self.assertEqual(report["translated_records_verified"], 1)
        self.assertEqual(report["translated_resource_ids"], [120])

    def test_fails_when_final_resource_dropped_the_translation(self):
        (self.work / "resources" / "0120.bin").write_bytes(self.original)
        self.write_dump()
        with self.assertRaisesRegex(RuntimeError, "final EPICA text differs"):
            workflow.verify_event_translations(self.work, self.dumps, 120, 120)


if __name__ == "__main__":
    unittest.main()
