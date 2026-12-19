"""Tests for harchiver.core. Run: python -m unittest discover -s tests -v"""
import tempfile, unittest, zipfile
from pathlib import Path
from harchiver import core


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.old_trash, core.TRASH = core.TRASH, self.root / "trash"
        self.work = self.root / "work"
        self.work.mkdir()

    def tearDown(self):
        core.TRASH = self.old_trash
        self.tmp.cleanup()

    def write(self, name, text="data"):
        path = self.work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def make_zip(self, name, files):
        path = self.root / name
        with zipfile.ZipFile(path, "w") as z:
            for member, text in files.items():
                z.writestr(member, text)
        return path

    def test_human_sizes(self):
        self.assertEqual(core.human(10), "10 B")
        self.assertEqual(core.human(1536), "1.5 KB")

    def test_unique_never_overwrites(self):
        a = self.write("a.txt")
        self.assertEqual(core.unique(a), self.work / "a (1).txt")

    def test_copy_keeps_original_and_undo_removes_copy(self):
        a, dest, log = self.write("a.txt"), self.root / "dest", []
        dest.mkdir()
        core.transfer(a, dest, False, log)
        self.assertTrue(a.exists() and (dest / "a.txt").exists())
        core.undo_steps(log)
        self.assertFalse((dest / "a.txt").exists())

    def test_move_and_undo(self):
        a, dest, log = self.write("a.txt"), self.root / "dest", []
        dest.mkdir()
        core.transfer(a, dest, True, log)
        self.assertFalse(a.exists())
        self.assertTrue((dest / "a.txt").exists())
        core.undo_steps(log)
        self.assertTrue(a.exists())

    def test_delete_goes_to_trash_and_undo_restores(self):
        a, log = self.write("a.txt", "keep me"), []
        core.trash(a, log)
        self.assertFalse(a.exists())
        core.undo_steps(log)
        self.assertEqual(a.read_text(), "keep me")

    def test_folder_cannot_go_inside_itself(self):
        folder = self.work / "f"
        folder.mkdir()
        with self.assertRaises(ValueError):
            core.transfer(folder, folder, False, [])

    def test_zip_round_trip(self):
        self.write("sub/a.txt", "hello")
        out, dest = self.root / "out.zip", self.root / "x"
        dest.mkdir()
        core.compress([self.work / "sub"], out, [])
        core.extract(out, dest, [])
        self.assertEqual((dest / "out" / "sub" / "a.txt").read_text(), "hello")

    def test_extract_keeps_files_inside_destination(self):
        evil = self.make_zip("evil.zip", {"../evil.txt": "x"})
        core.extract(evil, self.work, [])
        self.assertFalse((self.root / "evil.txt").exists())

    def test_unsafe_archive_paths_are_refused(self):
        evil = self.make_zip("evil.zip", {"../evil.txt": "x", "ok.txt": "y"})
        with self.assertRaises(ValueError):
            core.extract_some(evil, [], self.work, [])
        self.assertFalse((self.root / "evil.txt").exists())

    def test_extract_only_chosen_members(self):
        z = self.make_zip("p.zip", {"a/b.txt": "1", "c.txt": "2"})
        core.extract_some(z, ["a"], self.work, [])
        self.assertTrue((self.work / "p" / "a" / "b.txt").exists())
        self.assertFalse((self.work / "p" / "c.txt").exists())

    def test_list_archive_cleans_names(self):
        z = self.make_zip("p.zip", {"d/": "", "d/f.txt": "1"})
        self.assertEqual([n for n, _, _ in core.list_archive(z)], ["d", "d/f.txt"])

    def test_bulk_names(self):
        a, b = self.write("a.txt"), self.write("b.txt")
        names = core.bulk_names([a, b], "pic_{n}")
        self.assertEqual([p.name for p in names], ["pic_1.txt", "pic_2.txt"])
        with self.assertRaises(ValueError):
            core.bulk_names([a, b], "same")
        with self.assertRaises(ValueError):
            core.bulk_names([a, b], "{oops}")

    def test_find_duplicates(self):
        self.write("one.txt", "same")
        self.write("two/copy.txt", "same")
        self.write("other.txt", "different")
        found = {p.name for p in core.find_duplicates(self.work)}
        self.assertEqual(found, {"one.txt", "copy.txt"})


if __name__ == "__main__":
    unittest.main()
