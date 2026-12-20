import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from patch_event120_atomic_scroll import (
    DIRECTORY_SIZE,
    SCROLL_COUNT_NEW,
    SCROLL_COUNT_OLD,
    SCROLL_COUNT_RESOURCE_OFFSET,
    SCROLL_STEP_NEW,
    SCROLL_STEP_OLD,
    SCROLL_STEP_RESOURCE_OFFSET,
    patch_container,
)


class Event120AtomicScrollPatchTests(unittest.TestCase):
    @staticmethod
    def make_container() -> bytes:
        resource1_offset = 0x2000
        resource1_size = 0x27000
        container = bytearray(resource1_offset + resource1_size)
        # Resource 0 is present; Resource 1 is raw and large enough for both sites.
        struct.pack_into("<II", container, 0, DIRECTORY_SIZE, 4)
        struct.pack_into("<II", container, 8, resource1_offset, resource1_size)
        container[DIRECTORY_SIZE:DIRECTORY_SIZE + 4] = b"TEST"
        container[resource1_offset + SCROLL_STEP_RESOURCE_OFFSET:
                  resource1_offset + SCROLL_STEP_RESOURCE_OFFSET + 4] = SCROLL_STEP_OLD
        container[resource1_offset + SCROLL_COUNT_RESOURCE_OFFSET:
                  resource1_offset + SCROLL_COUNT_RESOURCE_OFFSET + 4] = SCROLL_COUNT_OLD
        return bytes(container)

    def test_only_two_immediate_bytes_change(self):
        source = self.make_container()
        patched, report = patch_container(source)
        changes = [i for i, (a, b) in enumerate(zip(source, patched)) if a != b]
        resource1_offset = 0x2000
        self.assertEqual(changes, [
            resource1_offset + SCROLL_STEP_RESOURCE_OFFSET,
            resource1_offset + SCROLL_COUNT_RESOURCE_OFFSET,
        ])
        self.assertEqual(patched[resource1_offset + SCROLL_STEP_RESOURCE_OFFSET:
                                 resource1_offset + SCROLL_STEP_RESOURCE_OFFSET + 4], SCROLL_STEP_NEW)
        self.assertEqual(patched[resource1_offset + SCROLL_COUNT_RESOURCE_OFFSET:
                                 resource1_offset + SCROLL_COUNT_RESOURCE_OFFSET + 4], SCROLL_COUNT_NEW)
        self.assertEqual(report["changed_byte_count"], 2)

    def test_is_idempotent(self):
        source = self.make_container()
        patched, _ = patch_container(source)
        second, report = patch_container(patched)
        self.assertEqual(second, patched)
        self.assertEqual(report["changed_byte_count"], 0)

    def test_rejects_unexpected_instruction_bytes(self):
        source = bytearray(self.make_container())
        source[0x2000 + SCROLL_STEP_RESOURCE_OFFSET] ^= 0x01
        with self.assertRaises(ValueError):
            patch_container(bytes(source))

    def test_rejects_truncated_resource(self):
        source = bytearray(self.make_container())
        struct.pack_into("<I", source, 8 + 4, SCROLL_STEP_RESOURCE_OFFSET + 2)
        with self.assertRaises(ValueError):
            patch_container(bytes(source))


if __name__ == "__main__":
    unittest.main()
