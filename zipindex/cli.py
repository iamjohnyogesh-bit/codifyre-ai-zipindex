"""Command line entry point for zipindex."""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from . import __version__
from .archives import ArchiveError
from .index import build_index
from .report import build_html, render_json, render_markdown, render_text

PROG = "zipindex"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROG,
        description="Index zip and tar archives and answer: which archive has this file?",
        epilog="Example: zipindex exports --find '*.csv' --duplicates",
    )
    parser.add_argument("--version", action="version", version=f"{PROG} {__version__}")
    parser.add_argument("path", nargs="?", default=".", help="directory or archive to index (default: .)")
    parser.add_argument("--find", action="append", default=[], metavar="PATTERN",
                        help="member name to look for, glob or substring (repeatable)")
    parser.add_argument("--duplicates", action="store_true",
                        help="list members with the same name and size in two or more archives")
    parser.add_argument("--top", type=int, default=5, metavar="N",
                        help="largest members to show (default 5, 0 = none)")
    parser.add_argument("--format", choices=("text", "json", "markdown"), default="text",
                        help="report format on stdout (default text)")
    parser.add_argument("--html", dest="html_path", default=None, metavar="FILE",
                        help="also write a single-file HTML dashboard")
    parser.add_argument("--limit", type=int, default=0, metavar="N",
                        help="rows shown per section in text (default 0 = all)")
    parser.add_argument("--fail-on-missing", action="store_true",
                        help="exit 1 when a --find pattern matches nothing")
    parser.add_argument("--quiet", action="store_true", help="print nothing on success")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))

    if args.top < 0:
        print("error: --top cannot be negative", file=sys.stderr)
        return 2
    if args.limit < 0:
        print("error: --limit cannot be negative", file=sys.stderr)
        return 2

    try:
        index = build_index(args.path)
    except (ArchiveError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not args.quiet:
        if args.format == "json":
            print(render_json(index, find=args.find, show_duplicates=args.duplicates, top=args.top))
        elif args.format == "markdown":
            print(render_markdown(index, find=args.find, show_duplicates=args.duplicates, top=args.top))
        else:
            print(render_text(index, find=args.find, show_duplicates=args.duplicates, top=args.top, limit=args.limit))

    if args.html_path:
        try:
            with open(args.html_path, "w", encoding="utf-8") as handle:
                handle.write(build_html(index, find=args.find, show_duplicates=args.duplicates, top=args.top))
        except OSError as exc:
            print(f"error: cannot write {args.html_path}: {exc}", file=sys.stderr)
            return 2
        print(f"wrote {args.html_path}", file=sys.stderr)

    if args.fail_on_missing:
        for pattern in args.find:
            if not index.find([pattern]):
                print(f"error: no member matches {pattern}", file=sys.stderr)
                return 1
    return 0
