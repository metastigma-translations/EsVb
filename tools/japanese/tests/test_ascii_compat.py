from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "patch_ascii_compat.py"
spec = importlib.util.spec_from_file_location("patch_ascii_compat", SCRIPT)
patcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patcher)
namespace = {}
exec(patcher.HELPER, namespace)
encode_game_text = namespace["encode_game_text"]
CUSTOM_GAME_TEXT_BYTES = namespace["CUSTOM_GAME_TEXT_BYTES"]


class CustomASCIICompatibilityTests(unittest.TestCase):
    def test_hyphen_and_em_dash_use_exact_marker_pairs(self):
        self.assertEqual(encode_game_text("-"), bytes.fromhex("84 B2"))
        self.assertEqual(encode_game_text("—"), bytes.fromhex("84 B4"))

    def test_all_22_custom_slots_match_contiguous_lookup_block(self):
        self.assertEqual(len(CUSTOM_GAME_TEXT_BYTES), 22)
        self.assertEqual(
            list(CUSTOM_GAME_TEXT_BYTES.values()),
            [bytes((0x84, trail)) for trail in range(0x9F, 0xB5)],
        )

    def test_plain_translation_stays_readable_but_bytes_are_marked(self):
        self.assertEqual(
            encode_game_text("Тест - and — after"),
            "Тест".encode("cp932")
            + bytes.fromhex("84 9F 84 B2 84 9F")
            + b"and"
            + bytes.fromhex("84 9F 84 B4 84 9F")
            + b"after",
        )

    def test_line_breaks_and_other_text_are_preserved(self):
        self.assertEqual(
            encode_game_text("A-\n—B"),
            b"A" + bytes.fromhex("84 B2") + b"\n" + bytes.fromhex("84 B4") + b"B",
        )

    def test_non_cp932_encoding_is_not_rewritten(self):
        value = " - — "
        self.assertEqual(encode_game_text(value, "utf-8"), value.encode("utf-8"))

    def test_noop_patch_installs_guards_in_legacy_text_inserters(self):
        legacy = r'''def cmd_insert_be16_range(args: argparse.Namespace) -> int:
    import shutil
    source_workdir = Path(args.workdir).resolve()
    return 0

def cmd_verify_be16(args: argparse.Namespace) -> int:
    return 0

def insert_range(workdir: Path, dumpdir: Path, output_workdir: Path,
                 ids: list[int], kind: str, encoding: str) -> int:
    for rid in ids:
        rebuilt = build_event_be16_bank({}, encoding)
        target_path.write_bytes(rebuilt)
    return 0

def cmd_insert_event_be16_range(args: argparse.Namespace) -> int:
    return 0
'''
        from patch_noop_insertions import NOOP_MARKER, patch_noop_insertions
        import ast

        patched = patch_noop_insertions(legacy)
        self.assertIn(NOOP_MARKER, patched)
        self.assertIn("changed_translation_count", patched)
        self.assertIn("resource bytes preserved, rebuild skipped", patched)
        self.assertIn('"be16", args.encoding', patched)
        ast.parse(patched)
        self.assertEqual(patch_noop_insertions(patched), patched)

    def test_noop_patcher_upgrades_already_patched_event_text_validator(self):
        from patch_noop_insertions import (
            EVENT_TEXT_COMPAT_MARKER, NOOP_MARKER, patch_noop_insertions,
        )

        # A previous build kit already carried the no-op marker but still
        # rejected edits to editable Event "text" values. The patcher must
        # upgrade that installed block, not treat the marker as current.
        old_patched = """
# EPICA no-op text insertion: never re-encode a bank without changed translation records.
def validate_unchanged_text_dump(dump, original, kind, encoding):
    if kind == "event":
        record_fields = ("index", "prefix_hex", "text", "raw_text_hex")
    return {}

def changed_translation_count(dump, kind):
    return 0

def insert_range(workdir, dumpdir, output_workdir, ids, kind, encoding):
    print("resource bytes preserved, rebuild skipped")
"""
        self.assertIn(NOOP_MARKER, old_patched)
        upgraded = patch_noop_insertions(old_patched)
        self.assertIn(EVENT_TEXT_COMPAT_MARKER, upgraded)
        self.assertIn("migrated the edited legacy", upgraded)
        self.assertNotIn('("index", "prefix_hex", "text", "raw_text_hex")', upgraded)
        self.assertEqual(patch_noop_insertions(upgraded), upgraded)

    def test_patcher_updates_all_three_text_builders(self):
        source = '''VERSION = "0.4.0"

def sha256(data: bytes) -> str:
    return data

def be16(text, encoding):
    encoded = text.encode(encoding, errors="strict")
    return encoded

def event(value, encoding):
    encoded = str(value).encode(encoding, errors="strict")
    return encoded

def nested(value, encoding):
    encoded = str(value).encode(encoding, errors="strict")
    return encoded
'''
        patched = patcher.patch(source)
        patcher.validate_patched(patched)
        self.assertEqual(patched.count("encoded = encode_game_text("), 3)


if __name__ == "__main__":
    unittest.main()
