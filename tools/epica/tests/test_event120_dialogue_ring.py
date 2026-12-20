from __future__ import annotations

import importlib.util
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "epica_tool_event120_ring_test", ROOT / "tools/epica/epica_tool.py"
)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Cannot load tools/epica/epica_tool.py")
EPICA = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = EPICA
SPEC.loader.exec_module(EPICA)


def make_container() -> bytearray:
    resource_offset = 0x2000
    resource_size = EPICA.EVENT120_DIALOGUE_RING_SECOND_CALL_OFFSET + 4
    data = bytearray(resource_offset + resource_size)
    struct.pack_into("<II", data, EPICA.EVENT120_SCROLL_RESOURCE_ID * 8,
                     resource_offset, resource_size)
    struct.pack_into("<I", data, resource_offset + EPICA.EVENT120_DIALOGUE_RING_FIRST_CAP_OFFSET,
                     0x24040046)
    struct.pack_into("<I", data, resource_offset + EPICA.EVENT120_DIALOGUE_RING_FIRST_CALL_OFFSET,
                     0x0C007FA2)
    struct.pack_into("<I", data, resource_offset + EPICA.EVENT120_DIALOGUE_RING_SECOND_CAP_OFFSET,
                     0x24040046)
    struct.pack_into("<I", data, resource_offset + EPICA.EVENT120_DIALOGUE_RING_SECOND_CALL_OFFSET,
                     0x0C007FA2)
    return data


class Event120DialogueRingPatchTests(unittest.TestCase):
    def test_patch_changes_only_first_capacity_and_keeps_second_row_at_70(self) -> None:
        source = make_container()
        patched, report = EPICA.patch_event120_dialogue_ring_bytes(bytes(source))
        first = report["first_capacity_offset"]
        second = report["second_capacity_offset"]

        changed_bytes = [
            index for index, (old, new) in enumerate(zip(source, patched))
            if old != new
        ]
        self.assertEqual(changed_bytes, [first])
        self.assertEqual(patched[first:first + 4], bytes.fromhex("80000424"))
        self.assertEqual(patched[second:second + 4], bytes.fromhex("46000424"))
        self.assertEqual(report["first_range"], [0, 128])
        self.assertEqual(report["second_range"], [128, 198])
        self.assertEqual(report["combined_capacity"], 198)
        self.assertEqual(report["draw_record_pool_capacity"], 288)
        self.assertEqual(EPICA.verify_event120_dialogue_ring_bytes(patched)["first_capacity"], 128)

    def test_patch_is_idempotent(self) -> None:
        patched, _ = EPICA.patch_event120_dialogue_ring_bytes(bytes(make_container()))
        repeated, report = EPICA.patch_event120_dialogue_ring_bytes(patched)
        self.assertEqual(repeated, patched)
        self.assertEqual(report["changed_offsets"], [])

    def test_unknown_first_capacity_is_rejected(self) -> None:
        source = make_container()
        resource_offset = struct.unpack_from(
            "<I", source, EPICA.EVENT120_SCROLL_RESOURCE_ID * 8
        )[0]
        offset = resource_offset + EPICA.EVENT120_DIALOGUE_RING_FIRST_CAP_OFFSET
        struct.pack_into("<I", source, offset, 0x24040050)
        with self.assertRaisesRegex(ValueError, "first child capacity mismatch"):
            EPICA.patch_event120_dialogue_ring_bytes(bytes(source))

    def test_second_capacity_or_allocator_call_mismatch_is_rejected(self) -> None:
        base_offset = struct.unpack_from(
            "<I", make_container(), EPICA.EVENT120_SCROLL_RESOURCE_ID * 8
        )[0]
        cases = (
            (EPICA.EVENT120_DIALOGUE_RING_FIRST_CALL_OFFSET, 0),
            (EPICA.EVENT120_DIALOGUE_RING_SECOND_CAP_OFFSET, 0x24040080),
            (EPICA.EVENT120_DIALOGUE_RING_SECOND_CALL_OFFSET, 0),
        )
        for relative_offset, value in cases:
            with self.subTest(relative_offset=hex(relative_offset)):
                source = make_container()
                struct.pack_into("<I", source, base_offset + relative_offset, value)
                with self.assertRaises(ValueError):
                    EPICA.patch_event120_dialogue_ring_bytes(bytes(source))

    def test_truncated_resource_is_rejected(self) -> None:
        source = make_container()
        struct.pack_into(
            "<I", source, EPICA.EVENT120_SCROLL_RESOURCE_ID * 8 + 4,
            EPICA.EVENT120_DIALOGUE_RING_SECOND_CALL_OFFSET
        )
        with self.assertRaisesRegex(ValueError, "range is invalid"):
            EPICA.patch_event120_dialogue_ring_bytes(bytes(source))


if __name__ == "__main__":
    unittest.main(verbosity=2)
