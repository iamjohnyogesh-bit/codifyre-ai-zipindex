"""Tests for the text, JSON, markdown and HTML reports."""

import datetime as dt
import json
import re
import tempfile
import unittest
import zipfile
from pathlib import Path

from zipindex.index import build_index
from zipindex.report import build_html, render_json, render_markdown, render_text


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        with zipfile.ZipFile(root / "a.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("exports/claims.csv", "a,b\n1,2\n")
            archive.writestr("exports/<script>alert(1)</script>.txt", "x")
        with zipfile.ZipFile(root / "b.zip", "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("exports/claims.csv", "a,b\n1,2\n")
        (root / "broken.zip").write_bytes(b"not a zip")
        self.index = build_index(str(root))

    def test_text_report(self):
        text = render_text(self.index, find=["*.csv"], show_duplicates=True, top=2)
        self.assertIn("zipindex", text)
        self.assertIn("archives: 3", text)
        self.assertIn("duplicates (1)", text)
        self.assertIn("find *.csv (2)", text)
        self.assertIn("unreadable (1)", text)

    def test_text_without_duplicates(self):
        text = render_text(self.index)
        self.assertNotIn("duplicates (", text)

    def test_text_limit(self):
        text = render_text(self.index, limit=1)
        self.assertIn("... 1 more", text)

    def test_json_report(self):
        payload = json.loads(render_json(self.index, find=["*.csv"], show_duplicates=True, top=2))
        self.assertEqual(payload["tool"], "zipindex")
        self.assertEqual(payload["archives"], 3)
        self.assertEqual(len(payload["duplicates"]), 1)
        self.assertEqual(len(payload["find"]["matches"]), 2)
        self.assertEqual(payload["broken"][0]["error"][:10], "unreadable")

    def test_markdown_report(self):
        markdown = render_markdown(self.index, find=["*.csv"], show_duplicates=True)
        self.assertIn("# zipindex", markdown)
        self.assertIn("## Duplicates (1)", markdown)
        self.assertIn("| exports/claims.csv |", markdown)

    def test_html_shell(self):
        page = build_html(self.index, find=["*.csv"], show_duplicates=True, generated_at=dt.datetime(2026, 12, 20, 9, 30))
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn("Codifyre AI", page)
        self.assertIn("2026-12-20 09:30", page)
        self.assertIn("MIT licensed", page)
        self.assertIn("Unreadable", page)

    def test_html_escapes_member_names(self):
        page = build_html(self.index, find=["*script*"])
        self.assertNotIn("<script>alert(1)", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)

    def test_html_theme_toggle(self):
        page = build_html(self.index)
        self.assertIn('id="theme-toggle"', page)
        self.assertIn("localStorage", page)
        self.assertIn("classList.toggle", page)
        self.assertNotIn('<body class="dark"', page)

    def test_html_external_assets_are_fonts_only(self):
        page = build_html(self.index)
        self.assertNotIn("@import", page)
        self.assertNotIn('src="http', page)
        for href in re.findall(r'<link[^>]+href="([^"]+)"', page):
            host = href.split("//")[-1].split("/")[0]
            self.assertIn(host, ("fonts.googleapis.com", "fonts.gstatic.com"), href)

    def test_html_without_find(self):
        page = build_html(self.index)
        self.assertNotIn("Matches", page)


if __name__ == "__main__":
    unittest.main()
