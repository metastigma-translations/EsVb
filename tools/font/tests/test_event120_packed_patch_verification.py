from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FONT_TOOLS = ROOT / "tools/font"
sys.path.insert(0, str(FONT_TOOLS))

import merge_ru_font as MERGE  # noqa: E402


def make_resource() -> bytes:
    data = bytearray(0x26AE8)
    data[0x26A30:0x26A34] = bytes.fromhex("46000424")  # first row capacity 70
    data[0x26A5C:0x26A60] = bytes.fromhex("a27f000c")  # allocator call
    data[0x26A70:0x26A74] = bytes.fromhex("02001224")  # scroll step 2
    data[0x26A80:0x26A84] = bytes.fromhex("08001524")  # scroll count 8
    data[0x26AD0:0x26AD4] = bytes.fromhex("46000424")  # second row stays 70
    data[0x26AE4:0x26AE8] = bytes.fromhex("a27f000c")  # allocator call
    return bytes(data)


class Event120PackedPatchVerificationTests(unittest.TestCase):
    def test_ring_patch_model_changes_only_first_row_capacity(self) -> None:
        source = make_resource()
        patched = MERGE.expected_resource_after_event120_patch(
            1, source, event120_dialogue_ring_128=True
        )
        self.assertEqual(patched[0x26A30:0x26A34], bytes.fromhex("80000424"))
        self.assertEqual(patched[0x26AD0:0x26AD4], bytes.fromhex("46000424"))
        self.assertEqual(patched[0x26A70:0x26A74], bytes.fromhex("02001224"))
        changed = [i for i, (a, b) in enumerate(zip(source, patched)) if a != b]
        self.assertEqual(changed, [0x26A30])

    def test_atomic_scroll_and_ring_patch_model_compose(self) -> None:
        source = make_resource()
        patched = MERGE.expected_resource_after_event120_patch(
            1, source, event120_atomic_scroll=True, event120_dialogue_ring_128=True
        )
        self.assertEqual(patched[0x26A30:0x26A34], bytes.fromhex("80000424"))
        self.assertEqual(patched[0x26A70:0x26A74], bytes.fromhex("10001224"))
        self.assertEqual(patched[0x26A80:0x26A84], bytes.fromhex("01001524"))
        self.assertEqual(patched[0x26AD0:0x26AD4], bytes.fromhex("46000424"))

    def test_ring_patch_model_rejects_changed_second_allocator_shape(self) -> None:
        source = bytearray(make_resource())
        source[0x26AD0:0x26AD4] = bytes.fromhex("80000424")
        with self.assertRaisesRegex(ValueError, "second capacity guard mismatch"):
            MERGE.expected_resource_after_event120_patch(
                1, bytes(source), event120_dialogue_ring_128=True
            )

    def test_other_resources_are_not_modified(self) -> None:
        source = make_resource()
        self.assertEqual(
            MERGE.expected_resource_after_event120_patch(
                5, source, event120_atomic_scroll=True, event120_dialogue_ring_128=True
            ),
            source,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
