import unittest

from Modules import ui


class UiTests(unittest.TestCase):
    def test_final_frame_is_the_logo(self):
        final = ui.grow_frames()[-1]
        for row, pixels in enumerate(ui.LOGO):
            expected = "".join("\u2588\u2588" if p == "#" else "  " for p in pixels)
            self.assertEqual(final[row], expected)

    def test_first_frame_has_no_logo_yet(self):
        first = ui.grow_frames()[0]
        for line in first:
            self.assertEqual(line.strip(), "")

    def test_everything_is_code_page_437(self):
        for frame in ui.grow_frames():
            for line in frame:
                line.encode("cp437")
        for head in range(13):
            ui.dots_line(head).encode("cp437")
        for number in (1, 2, 9):
            for selected in (True, False):
                for line in ui.sector_rack(number, selected):
                    line.encode("cp437")
        for level in range(1, ui.LEVELS + 1):
            for line in ui.level_rack(level):
                line.encode("cp437")

    def test_sector_racks_have_equal_size(self):
        plain = lambda line: line.replace(ui.REVERSE, "").replace(ui.RESET, "")
        for selected in (True, False):
            rack = ui.sector_rack(3, selected)
            self.assertEqual(len(rack), 9)
            self.assertEqual({len(plain(line)) for line in rack}, {12})


if __name__ == "__main__":
    unittest.main()
