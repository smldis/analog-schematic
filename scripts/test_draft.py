import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from example import draw
from draft import Sheet


class Checks(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "test.png"

    def reject(self, s, reason):
        with self.assertRaisesRegex(ValueError, reason):
            s.save(self.out)
        self.assertFalse(self.out.exists())

    def test_short(self):
        s = draw()
        s.wire((385, 80), (385, 405))
        self.reject(s, "short")

    def test_open(self):
        s = draw()
        s.lines.remove(((385, 405), (385, 460)))
        self.reject(s, "open")

    def test_missing(self):
        s = draw()
        self.reject(Sheet(s.path, 870, 630), "missing devices")

    def test_unknown(self):
        src = self.out.with_suffix(".spi")
        src.write_text(".subckt a p n\nR1 p n 1k\n.ends a\n")
        with self.assertRaisesRegex(ValueError, "Unexpected record"):
            Sheet(src, 200, 200)

    def test_endpoint_joins(self):
        s = draw()
        s.wire((255, 80), (180, 80), (180, 405), (255, 405))
        self.reject(s, "short")

    def test_valid(self):
        s = draw()
        s.wire((255, 80), (180, 80), (180, 385), (105, 385), (105, 100), (255, 100))
        s.save(self.out)
        self.assertTrue(self.out.is_file())


if __name__ == "__main__":
    unittest.main()
