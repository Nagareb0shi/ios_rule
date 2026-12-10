from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from sync import build, parse

INV = {"Google_ALL": [["Google", "google"], ["YouTube", "yt"]]}
G = ["DOMAIN,alpha.example", "DOMAIN,common.example"]
Y = ["DOMAIN,common.example", "DOMAIN,video.example"]


class PublishTests(unittest.TestCase):
    def test_merge_dedup_no_change_or_comment_commit(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            get = {"google": G, "yt": Y}.__getitem__
            self.assertIn("+3 / -0", build(INV, root, get))
            published = root / "Google_ALL.list"
            self.assertEqual(parse(published.read_bytes()), G + Y[1:])
            original = (root / "CHANGELOG.md").read_bytes()
            self.assertIn("no commit", build(INV, root, get))
            self.assertEqual(original, (root / "CHANGELOG.md").read_bytes())

    def test_reorder_and_changes(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            build(INV, root, {"google": G, "yt": Y}.__getitem__)
            log = build(INV, root, {"google": G[::-1], "yt": Y}.__getitem__)
            self.assertIn("retained rules reordered", log)

    def test_bad_source_and_shrink_never_replace_previous(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            build(INV, root, {"google": G, "yt": Y}.__getitem__)
            original = {x.name: x.read_bytes() for x in root.iterdir()}
            for bad in ([], G[:1]):
                with self.assertRaises(ValueError):
                    build(INV, root, {"google": bad, "yt": Y}.__getitem__)
                self.assertEqual(original, {x.name:x.read_bytes() for x in root.iterdir()})

    def test_parse_skips_metadata_but_rejects_html(self):
        self.assertEqual(parse(b"# header\nDOMAIN,one.example\n"), ["DOMAIN,one.example"])
        with self.assertRaises(ValueError):
            parse(b"<html>404</html>")

    def test_remove_from_inventory_keeps_old_file(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            build(dict(INV, Legacy=[["Legacy", "yt"]]), root,
                  {"google": G, "yt": Y}.__getitem__)
            self.assertIn("no commit", build(INV, root, {"google": G, "yt": Y}.__getitem__))
            self.assertTrue((root / "Legacy.list").exists())
