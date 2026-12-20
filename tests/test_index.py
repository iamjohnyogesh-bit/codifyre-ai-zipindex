"""Tests for the index and the questions it answers."""

import io
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from zipindex.archives import ArchiveError
from zipindex.index import build_index, human_bytes


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "archives"
        self.root.mkdir()
        with zipfile.ZipFile(self.root / "week-50.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("exports/claims.csv", "a,b\n1,2\n")
            archive.writestr("exports/notes.txt", "notes")
            archive.writestr("exports/long.csv", "x" * 5000)
        with zipfile.ZipFile(self.root / "week-49.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("exports/claims.csv", "a,b\n1,2\n")
            archive.writestr("exports/readme.txt", "readme")
        with tarfile.open(self.root / "backup.tar.gz", "w:gz") as archive:
            data = b"notes"
            info = tarfile.TarInfo("backup/notes.txt")
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
        (self.root / "broken.zip").write_bytes(b"not a zip")
        self.index = build_index(str(self.root))

    def test_counts(self):
        self.assertEqual(len(self.index.archives), 4)
        self.assertEqual(len(self.index.readable), 3)
        self.assertEqual(len(self.index.broken), 1)
        self.assertEqual(len(self.index.members), 6)
        self.assertGreater(self.index.total_size, 5000)

    def test_kinds(self):
        self.assertEqual(self.index.kinds(), {"zip": 3, "tar": 1})

    def test_find_glob_and_substring(self):
        self.assertEqual(len(self.index.find(["*.csv"])), 3)
        self.assertEqual(len(self.index.find(["claims"])), 2)
        self.assertEqual(self.index.find(["nothing-here"]), [])

    def test_find_is_case_insensitive(self):
        self.assertEqual(len(self.index.find(["*.CSV"])), 3)

    def test_duplicates(self):
        groups = self.index.duplicates()
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0].name, "exports/claims.csv")
        self.assertEqual(len(groups[0].archives), 2)
        self.assertTrue(all("claims.csv" not in archive for archive in groups[0].archives))

    def test_by_extension(self):
        rows = dict((suffix, (count, size)) for suffix, count, size in self.index.by_extension())
        self.assertEqual(rows[".csv"][0], 3)
        self.assertEqual(rows[".txt"][0], 3)

    def test_biggest(self):
        biggest = self.index.biggest(2)
        self.assertEqual(len(biggest), 2)
        self.assertEqual(biggest[0].size, 5000)
        self.assertEqual(len(self.index.biggest(0)), 6)

    def test_unsafe_members(self):
        with zipfile.ZipFile(self.root / "evil.zip", "w") as archive:
            archive.writestr("../escape.txt", "x")
        index = build_index(str(self.root))
        self.assertEqual(len(index.unsafe()), 1)
        self.assertEqual(index.unsafe()[0].name, "../escape.txt")

    def test_to_dict(self):
        payload = self.index.to_dict(find=["*.csv"], duplicates=True, top=3)
        self.assertEqual(payload["files"], 6)
        self.assertEqual(payload["kinds"]["zip"], 3)
        self.assertEqual(len(payload["duplicates"]), 1)
        self.assertEqual(len(payload["find"]["matches"]), 3)
        self.assertEqual(len(payload["largest"]), 3)

    def test_missing_root(self):
        with self.assertRaises(ArchiveError):
            build_index(str(Path(self.tmp.name) / "nope"))

    def test_empty_directory(self):
        empty = Path(self.tmp.name) / "empty"
        empty.mkdir()
        index = build_index(str(empty))
        self.assertEqual(len(index.archives), 0)
        self.assertEqual(index.members, [])
        self.assertEqual(index.duplicates(), [])

    def test_human_bytes(self):
        self.assertEqual(human_bytes(0), "0 B")
        self.assertEqual(human_bytes(2048), "2.0 KB")
        self.assertEqual(human_bytes(5 * 1024 ** 2), "5.0 MB")


if __name__ == "__main__":
    unittest.main()
