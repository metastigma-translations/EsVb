import unittest

RUSSIAN_66 = (
    "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
    "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
)

EXPECTED_BYTES = bytes(
    value
    for trail_range in (
        range(0x40, 0x61),
        range(0x70, 0x7F),
        range(0x80, 0x92),
    )
    for trail in trail_range
    for value in (0x84, trail)
)


class CyrillicCP932Tests(unittest.TestCase):
    def test_all_66_russian_letters_have_expected_cp932_bytes(self):
        self.assertEqual(len(RUSSIAN_66), 66)
        self.assertEqual(RUSSIAN_66.encode("cp932"), EXPECTED_BYTES)

    def test_cp932_round_trip_including_yo(self):
        self.assertEqual(EXPECTED_BYTES.decode("cp932"), RUSSIAN_66)

    def test_each_character_is_a_two_byte_pair(self):
        self.assertEqual(len(EXPECTED_BYTES), 132)
        self.assertTrue(
            all(EXPECTED_BYTES[i] == 0x84 for i in range(0, 132, 2))
        )


if __name__ == "__main__":
    unittest.main()
