# zipindex

**Codifyre AI** · what is inside a pile of archives, without opening them one by one.

`zipindex` reads every zip and tar under a folder, builds one index of everything
inside them, and answers the questions you actually have: which archive has this
file, which file is duplicated across archives, what is taking up the space, and
does any member name try to escape its directory when extracted.

Pure Python standard library. No dependencies, no network, and nothing is ever
extracted: the archives are read, never written.

## Quickstart

```bash
git clone https://github.com/iamjohnyogesh-bit/codifyre-ai-zipindex.git
cd codifyre-ai-zipindex

python3 examples/make_examples.py
python3 -m zipindex examples/out --find '*.csv' --duplicates
```

Real output:

```
zipindex 0.1.0
root: examples/out
archives: 3 (tar 1, zip 2), files 7, total 14.6 KB

by type
  .csv          4 files    14.5 KB
  .txt          3 files      127 B

duplicates (1)
  exports/claims.csv (102 B) in exports-week-49.zip, exports-week-50.zip

largest (5)
     7.1 KB  archive-2026.tar.gz  backup/long.csv
     7.1 KB  exports-week-50.zip  exports/long.csv
      102 B  exports-week-49.zip  exports/claims.csv
      102 B  exports-week-50.zip  exports/claims.csv
       56 B  archive-2026.tar.gz  backup/notes.txt

find *.csv (4)
  archive-2026.tar.gz  backup/long.csv  7.1 KB
  exports-week-49.zip  exports/claims.csv  102 B
  exports-week-50.zip  exports/claims.csv  102 B
  exports-week-50.zip  exports/long.csv  7.1 KB
```

Add an HTML dashboard:

```bash
python3 -m zipindex examples/out --duplicates --html report.html
```

`report.html` is one file: cards for archives, files, uncompressed size and
duplicates, then the contents by type, the duplicates, the largest members, the
find results, the unreadable archives and any unsafe member names. Light by
default with a dark toggle remembered in `localStorage` inside a `try/catch`.
All CSS and JavaScript is inline; the only external request is the Geist font
from Google Fonts, which falls back to the system sans stack offline.

## What it reads

| Format | How |
| --- | --- |
| `.zip` | `zipfile`, including the compressed size so a compression ratio is available |
| `.tar`, `.tar.gz`, `.tgz`, `.tar.bz2`, `.tbz2`, `.tar.xz`, `.txz` | `tarfile`, reading the member list only |

A broken archive is listed as unreadable with the reason; it never stops the run.

## What it answers

- **`--find PATTERN`** (repeatable): members whose name matches a glob or
  contains the text, case-insensitively, with the archive each one lives in.
- **`--duplicates`**: members with the same name and size in two or more
  different archives, so you can see what you have been archiving twice.
- **`--top N`**: the largest members across every archive, default 5, `0` to skip.
- **By type**: file count and uncompressed size per extension.
- **Unsafe names**: members named `../x`, `/etc/passwd` or `a/../../b`, which
  would write outside the target directory if you extracted the archive blindly.

## Options

| Option | What it does |
| --- | --- |
| `--find PATTERN` | member name glob or substring (repeatable) |
| `--duplicates` | same name and size in two or more archives |
| `--top N` | largest members to show (default `5`, `0` = none) |
| `--format text\|json\|markdown` | report on stdout (default `text`) |
| `--html FILE` | also write the single-file HTML dashboard |
| `--limit N` | rows per section in text (default `0` = all) |
| `--fail-on-missing` | exit `1` when a `--find` pattern matches nothing |
| `--quiet` | print nothing on success |

Exit codes: `0` indexed (with or without matches), `1` a `--find` pattern matched
nothing and `--fail-on-missing` was passed, `2` the path could not be read or an
argument was invalid.

## In CI

```bash
python3 -m zipindex releases --find 'app-*.whl' --fail-on-missing
```

The job fails when the expected artifact is not in the archive, which is exactly
the mistake that otherwise reaches a customer.

## What is checked

- **Reading**: zip and tar member lists, directory entries, a broken zip, a
  non-archive path, `.git` and build directories skipped, a single archive target.
- **The index**: counts, kinds, find by glob and substring (case-insensitive),
  duplicates across archives, sizes by extension, the largest members, unsafe
  member names, an empty folder.
- **Reports**: text, JSON, markdown and HTML, including escaping a member name
  that contains markup.

## Install

```bash
python3 -m pip install -e .
zipindex examples/out --duplicates
```

Python 3.9 or newer.

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

45 tests cover the archive readers, the index queries, the four report formats
and every CLI exit code.

## License

MIT, Copyright (c) 2026 Yogesh Ramasubbu. See [LICENSE](LICENSE).

Built by [Codifyre AI](https://github.com/iamjohnyogesh-bit).
