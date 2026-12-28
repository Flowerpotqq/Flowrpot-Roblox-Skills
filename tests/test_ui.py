"""Exercise the reference inspector with synthetic images. Requires Pillow."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

inspector = Path(__file__).resolve().parents[1] / "skills/flowrpotdevs-ui/scripts/inspect_reference.py"


class ReferenceInspector(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        panel = Image.new("RGBA", (14, 10))
        panel.paste("#FF0000", (0, 0, 2, 10))
        panel.paste("#38BCAA", (7, 4, 11, 6))
        panel.save(self.root / "panel.png")
        with ZipFile(self.root / "pack.zip", "w") as archive:
            archive.write(self.root / "panel.png", "controls/panel.png")
            archive.writestr("__MACOSX/._panel.png", b"metadata")

    def inspect(self, *args, error=None):
        result = subprocess.run([sys.executable, "-B", inspector, *args], cwd=self.root,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 2 if error else 0, result.stderr)
        if error:
            self.assertIn(error, result.stderr)
        return result.stdout

    def test_crop_reports_local_nontransparent_runs(self):
        # The transparent margins are longer than the visible runs on both axes.
        output = self.inspect("panel.png", "--region", "2", "1", "13", "9")
        self.assertIn("Area 11 x 8 px", output)
        self.assertIn("Alpha bounds (5, 3, 9, 5)", output)
        self.assertIn("#38BCAA", output)
        self.assertNotIn("#FF0000", output)
        self.assertIn("columns X [5,9), rows Y [3,5)", output)

    def test_archive_listing_and_member_without_extraction(self):
        listing = self.inspect("pack.zip")
        self.assertIn("controls/*.png", listing)
        self.assertIn("controls/panel.png", listing)
        self.assertNotIn("__MACOSX", listing)
        output = self.inspect("pack.zip", "--member", "controls/panel.png")
        self.assertEqual(output, self.inspect("panel.png"))
        self.assertFalse((self.root / "controls").exists())

    def test_invalid_input(self):
        self.inspect("panel.png", "--region", "0", "0", "15", "5", error="Region must be inside")
        self.inspect("panel.png", "--member", "panel.png", error="--member needs a ZIP")
        self.inspect("pack.zip", "--region", "0", "0", "1", "1", error="choose a --member")
        self.inspect("pack.zip", "--member", "panel.png", error="unique visible member")
