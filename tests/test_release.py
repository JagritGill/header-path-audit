from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

from scripts.check_release import verify


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tree = Path(folder.name) / "release"
        root = Path(__file__).resolve().parents[1]
        shutil.copytree(root, self.tree, ignore=shutil.ignore_patterns(".git", "__pycache__"))

    def test_exact_inventory_rejects_extra_or_missing_files(self):
        n, links, syntax = verify(self.tree)
        self.assertEqual((n, syntax), (17, 7))
        self.assertGreater(links, 12)
        extra = self.tree / "layout.local"
        extra.write_text("unlisted\n")
        with self.assertRaisesRegex(ValueError, "unexpected path"):
            verify(self.tree)
        extra.unlink()
        (self.tree / ".gitignore").unlink()
        with self.assertRaisesRegex(ValueError, "missing paths"):
            verify(self.tree)

    def test_bad_links_obvious_secrets_and_symlink(self):
        p = self.tree / "README.md"
        original = p.read_text()
        for text in ("gh" + "p_" + "z" * 35, "/" + "Users/example/files"):
            p.write_text(original + "\n" + text + "\n")
            with self.assertRaisesRegex(ValueError, "possible secret or local path"):
                verify(self.tree)
        p.write_text(original + "\n[bad](unlisted.md)\n")
        with self.assertRaisesRegex(ValueError, "broken local link"):
            verify(self.tree)
        p.unlink()
        p.symlink_to(self.tree / "NOTICE.md")
        with self.assertRaisesRegex(ValueError, "file type or mode"):
            verify(self.tree)
