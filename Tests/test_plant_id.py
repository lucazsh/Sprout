import unittest

from Modules.plant_id import is_valid_id


class PlantIdTests(unittest.TestCase):
    def test_good_id(self):
        self.assertTrue(is_valid_id("PL-A2-3C7"))

    def test_wrong_start(self):
        self.assertFalse(is_valid_id("XX-A2-3C7"))

    def test_too_short(self):
        self.assertFalse(is_valid_id("PL-A2"))

    def test_letters_and_digits_swapped(self):
        self.assertFalse(is_valid_id("PL-2A-C37"))

    def test_sector_inside_the_count(self):
        self.assertTrue(is_valid_id("PL-A2-3C7", 3))

    def test_sector_past_the_count(self):
        self.assertFalse(is_valid_id("PL-A4-3C7", 3))

    def test_sector_zero(self):
        self.assertFalse(is_valid_id("PL-A0-3C7", 3))


if __name__ == "__main__":
    unittest.main()
