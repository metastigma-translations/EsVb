import importlib.util
import sys
import unittest
from pathlib import Path

TOOL_PATH = Path(__file__).resolve().parents[1] / "apply_ru_char_map.py"
spec = importlib.util.spec_from_file_location("apply_ru_char_map", TOOL_PATH)
tool = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = tool
spec.loader.exec_module(tool)


class RussianGlyphMapTests(unittest.TestCase):
    def setUp(self):
        map_path = Path(__file__).resolve().parents[1] / "ru_char_map_inferred.json"
        self.mapping, self.meta = tool.load_map(map_path)

    def test_decodes_long_known_phrase(self):
        raw = "Bz dolghz octahobits ^tix >olobope&ob noka ohi he hatbopili <olsve <ed!"
        decoded, unmapped = tool.apply_map(raw, self.mapping)
        self.assertEqual(decoded, "Вы должны остановить этих головорезов пока они не натворили больше бед!")
        self.assertEqual(dict(unmapped), {})

    def test_decodes_name_and_title(self):
        decoded, unmapped = tool.apply_map("Hakoheu-to, Bave Beli_ectbo...", self.mapping)
        self.assertEqual(decoded, "Наконец-то, Ваше Величество...")
        self.assertEqual(dict(unmapped), {})

    def test_preserves_unmapped_control_punctuation(self):
        decoded, unmapped = tool.apply_map("[actioh: (Bz!)", self.mapping)
        self.assertEqual(decoded, "[астион: (Вы!)")
        self.assertEqual(dict(unmapped), {})

    def test_reports_unmapped_ascii_alphanumeric_without_destroying_it(self):
        decoded, unmapped = tool.apply_map("A?~B C9", {"A": "А", "B": "В"})
        self.assertEqual(decoded, "А?~В C9")
        self.assertEqual(dict(unmapped), {"C": 1, "9": 1})


if __name__ == "__main__":
    unittest.main()
