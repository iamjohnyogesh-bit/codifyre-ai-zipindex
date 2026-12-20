"""Tests for the command line interface."""

import contextlib
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

from zipindex.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        with zipfile.ZipFile(self.root / "a.zip", "w") as archive:
            archive.writestr("exports/claims.csv", "a,b\n")
        with zipfile.ZipFile(self.root / "b.zip", "w") as archive:
            archive.writestr("exports/claims.csv", "a,b\n")

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_text_success(self):
        code, out, err = self.run_cli(str(self.root))
        self.assertEqual(code, 0)
        self.assertIn("archives: 2", out)
        self.assertEqual(err, "")

    def test_find_and_duplicates(self):
        code, out, _ = self.run_cli(str(self.root), "--find", "*.csv", "--duplicates")
        self.assertEqual(code, 0)
        self.assertIn("find *.csv (2)", out)
        self.assertIn("duplicates (1)", out)

    def test_fail_on_missing(self):
        code, _, err = self.run_cli(str(self.root), "--find", "*.pdf", "--fail-on-missing")
        self.assertEqual(code, 1)
        self.assertIn("no member matches *.pdf", err)

    def test_fail_on_missing_when_found(self):
        code, _, _ = self.run_cli(str(self.root), "--find", "*.csv", "--fail-on-missing")
        self.assertEqual(code, 0)

    def test_json_format(self):
        code, out, _ = self.run_cli(str(self.root), "--format", "json", "--duplicates")
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["archives"], 2)
        self.assertEqual(len(payload["duplicates"]), 1)

    def test_markdown_format(self):
        code, out, _ = self.run_cli(str(self.root), "--format", "markdown")
        self.assertEqual(code, 0)
        self.assertIn("# zipindex", out)

    def test_html_output(self):
        target = os.path.join(self.tmp.name, "report.html")
        code, _, err = self.run_cli(str(self.root), "--html", target)
        self.assertEqual(code, 0)
        self.assertIn("wrote", err)
        page = Path(target).read_text(encoding="utf-8")
        self.assertIn("Archive index", page)

    def test_quiet(self):
        code, out, _ = self.run_cli(str(self.root), "--quiet")
        self.assertEqual(code, 0)
        self.assertEqual(out, "")

    def test_missing_path(self):
        code, _, err = self.run_cli(os.path.join(self.tmp.name, "nope"))
        self.assertEqual(code, 2)
        self.assertIn("no such file or directory", err)

    def test_negative_top(self):
        code, _, err = self.run_cli(str(self.root), "--top", "-1")
        self.assertEqual(code, 2)
        self.assertIn("cannot be negative", err)

    def test_negative_limit(self):
        code, _, err = self.run_cli(str(self.root), "--limit", "-1")
        self.assertEqual(code, 2)
        self.assertIn("cannot be negative", err)

    def test_unwritable_html(self):
        code, _, err = self.run_cli(str(self.root), "--html", "/nope/x/report.html")
        self.assertEqual(code, 2)
        self.assertIn("cannot write", err)

    def test_single_archive_target(self):
        code, out, _ = self.run_cli(str(self.root / "a.zip"))
        self.assertEqual(code, 0)
        self.assertIn("archives: 1", out)


if __name__ == "__main__":
    unittest.main()
