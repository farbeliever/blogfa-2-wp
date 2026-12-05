import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import blogfa2wp  # noqa: E402

SAMPLE = ROOT / "example" / "sample.html"


class ConvertTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.theme_dir, self.zip_path, self.warnings = blogfa2wp.convert(
            SAMPLE, "Green Test", "Tester", out_dir=self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def read(self, name):
        return (self.theme_dir / name).read_text(encoding="utf-8")

    def test_no_warnings(self):
        self.assertEqual(self.warnings, [])

    def test_tags_replaced(self):
        for name in ("header.php", "index.php", "footer.php"):
            text = self.read(name)
            self.assertNotIn("<BlogTitle>", text)
            self.assertNotIn("<PostTitle>", text)
        self.assertIn("the_permalink()", self.read("index.php"))
        self.assertIn("wp_head()", self.read("header.php"))
        self.assertIn("wp_footer()", self.read("footer.php"))

    def test_css_moved(self):
        css = self.read("style.css")
        self.assertIn("Theme Name: Green Test", css)
        self.assertIn(".post", css)
        self.assertNotIn("<style", self.read("header.php"))

    def test_zip_layout(self):
        with zipfile.ZipFile(self.zip_path) as zf:
            names = set(zf.namelist())
        for f in ("style.css", "index.php", "header.php", "footer.php", "functions.php"):
            self.assertIn("green-test/" + f, names)

    def test_missing_posts_block_warns(self):
        p = Path(self.tmp.name) / "plain.html"
        p.write_text("<html><head></head><body>hi</body></html>", encoding="utf-8")
        _, _, warns = blogfa2wp.convert(p, "Plain", out_dir=self.tmp.name)
        self.assertTrue(warns)


if __name__ == "__main__":
    unittest.main()
