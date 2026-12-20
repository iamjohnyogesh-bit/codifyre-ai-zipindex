"""Tests for reading zip and tar archives."""

import io
import os
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from zipindex.archives import (
    archive_kind,
    find_archives,
    is_unsafe_name,
    read_all,
    read_archive,
    read_tar,
    read_zip,
)


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def make_zip(self, name, files):
        path = self.root / name
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
            for member, text in files.items():
                archive.writestr(member, text)
        return path

    def make_tar(self, name, files):
        path = self.root / name
        with tarfile.open(path, "w:gz") as archive:
            for member, text in files.items():
                data = text.encode("utf-8")
                info = tarfile.TarInfo(member)
                info.size = len(data)
                archive.addfile(info, io.BytesIO(data))
        return path

    def test_archive_kind(self):
        self.assertEqual(archive_kind(Path("a.zip")), "zip")
        self.assertEqual(archive_kind(Path("a.tar.gz")), "tar")
        self.assertEqual(archive_kind(Path("a.tgz")), "tar")
        self.assertEqual(archive_kind(Path("a.tar.xz")), "tar")
        self.assertIsNone(archive_kind(Path("a.csv")))

    def test_read_zip_members(self):
        path = self.make_zip("a.zip", {"dir/one.csv": "a,b\n1,2\n", "two.txt": "hello"})
        members = read_zip(path)
        names = sorted(member.name for member in members)
        self.assertEqual(names, ["dir/one.csv", "two.txt"])
        sizes = {member.name: member.size for member in members}
        self.assertEqual(sizes["dir/one.csv"], 8)

    def test_read_tar_members(self):
        path = self.make_tar("a.tar.gz", {"backup/one.csv": "a,b\n"})
        members = read_tar(path)
        self.assertEqual([member.name for member in members], ["backup/one.csv"])

    def test_directory_members_are_flagged(self):
        path = self.root / "d.zip"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("folder/", "")
            archive.writestr("folder/file.txt", "x")
        archive = read_archive(path)
        self.assertEqual([member.directory for member in archive.members], [True, False])
        self.assertEqual(len(archive.files), 1)

    def test_broken_zip_is_reported(self):
        path = self.root / "broken.zip"
        path.write_bytes(b"not a zip at all")
        archive = read_archive(path)
        self.assertIsNotNone(archive.error)
        self.assertIn("unreadable", archive.error)

    def test_non_archive_path(self):
        path = self.root / "notes.txt"
        path.write_text("hi", encoding="utf-8")
        archive = read_archive(path)
        self.assertEqual(archive.error, "not an archive")

    def test_find_archives_skips_vcs_and_other_files(self):
        self.make_zip("a.zip", {"x.txt": "x"})
        (self.root / "notes.txt").write_text("hi", encoding="utf-8")
        (self.root / ".git").mkdir()
        self.make_zip(".git/ignored.zip", {"y.txt": "y"})
        found = [path.name for path in find_archives(self.root)]
        self.assertEqual(found, ["a.zip"])

    def test_find_archives_single_file(self):
        path = self.make_zip("a.zip", {"x.txt": "x"})
        self.assertEqual(find_archives(path), [path])

    def test_read_all(self):
        one = self.make_zip("a.zip", {"x.txt": "x"})
        two = self.make_tar("b.tar.gz", {"y.txt": "y"})
        archives = read_all([one, two])
        self.assertEqual([archive.kind for archive in archives], ["zip", "tar"])

    def test_unsafe_names(self):
        self.assertTrue(is_unsafe_name("../evil.sh"))
        self.assertTrue(is_unsafe_name("/etc/passwd"))
        self.assertTrue(is_unsafe_name("a/../../b"))
        self.assertTrue(is_unsafe_name(".."))
        self.assertFalse(is_unsafe_name("dir/file.txt"))
        self.assertFalse(is_unsafe_name("a..b/c.txt"))


if __name__ == "__main__":
    unittest.main()
