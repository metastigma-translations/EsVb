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
decode_game_text = namespace["decode_game_text"]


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

    def test_all_22_markers_decode_back_to_visible_characters(self):
        visible = "".join(CUSTOM_GAME_TEXT_BYTES)
        encoded = encode_game_text(visible)
        self.assertEqual(len(encoded), 44)
        self.assertEqual(decode_game_text(encoded), visible)

    def test_cyrillic_and_japanese_survive_around_marker_pairs(self):
        visible = "Ёж: всё готово! ランディ-—「引用」"
        self.assertEqual(decode_game_text(encode_game_text(visible)), visible)

    def test_decoder_does_not_transform_non_cp932_encodings(self):
        visible = "A -— B"
        encoded = encode_game_text(visible, "utf-8")
        self.assertEqual(decode_game_text(encoded, "utf-8"), visible)

    def test_patcher_repairs_encoder_only_regressions_and_is_idempotent(self):
        jp_path = SCRIPT.with_name("jp_text_tool.py")
        fixed = jp_path.read_text(encoding="utf-8")
        regressed = fixed
        start = regressed.index("def decode_game_text(")
        end = regressed.index("\n\ndef sha256(", start)
        regressed = regressed[:start] + regressed[end + 2:]
        regressed = regressed.replace("text = decode_game_text(raw, encoding)",
                                      'text = raw.decode(encoding, errors="strict")')
        regressed = regressed.replace("text = decode_game_text(raw_text, encoding)",
                                      'text = raw_text.decode(encoding, errors="strict")')
        regressed = regressed.replace("text_value = decode_game_text(raw_text, encoding)",
                                      'text_value = raw_text.decode(encoding, errors="strict")')
        regressed = regressed.replace("text_value = decode_game_text(raw[:nul], encoding)",
                                      'text_value = raw[:nul].decode(encoding, errors="strict")')
        regressed = regressed.replace('    if any(v & 3 for v in offsets):\n        raise ValueError("outer segment boundaries are not 4-byte aligned")\n', '')
        regressed = regressed.replace('    if any(v & 3 for v in offsets):\n        raise ValueError("source outer segment boundaries are not 4-byte aligned")\n', '')
        regressed = regressed.replace('    if any(len(segment) & 3 for segment in segments):\n        raise ValueError("source segment lengths are not multiples of four")\n', '')
        regressed = regressed.replace('    # The outer LE32 directory stores 4-byte-aligned segment boundaries.\n    # Pad only after the final record suffix; never insert bytes between records.\n    alignment_pad = (-len(inner)) & 3\n    segments[0] = inner + (b"\\x00" * alignment_pad)\n',
                                      '    segments[0] = inner\n')
        regressed = regressed.replace('    if any(v & 3 for v in new_offsets):\n        raise RuntimeError("rebuilt outer segment boundaries are not 4-byte aligned")\n', '')
        repaired = patcher.patch(regressed)
        patcher.validate_patched(repaired)
        self.assertEqual(patcher.patch(repaired), repaired)



    def test_patcher_installs_noop_guards_for_be16_event_and_nested_ranges(self):
        import ast
        from patch_noop_insertions import NOOP_MARKER, patch_noop_insertions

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
        patched = patch_noop_insertions(legacy)
        self.assertIn(NOOP_MARKER, patched)
        self.assertIn("changed_translation_count", patched)
        self.assertIn("resource bytes preserved, rebuild skipped", patched)
        self.assertIn('"be16", args.encoding', patched)
        ast.parse(patched)
        self.assertEqual(patch_noop_insertions(patched), patched)


if __name__ == "__main__":
    unittest.main()
