"""Read zip, tar, tar.gz, tar.bz2 and tar.xz archives without extracting them."""

from __future__ import annotations

import datetime as dt
import os
import tarfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator, List, Optional, Sequence, Tuple

ZIP_SUFFIXES = (".zip",)
TAR_SUFFIXES = (".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tbz2", ".tar.xz", ".txz")
ARCHIVE_SUFFIXES = ZIP_SUFFIXES + TAR_SUFFIXES

SKIP_DIRECTORIES = {".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}


class ArchiveError(ValueError):
    """The archive could not be read."""


@dataclass
class Member:
    """One file inside an archive."""

    archive: str
    name: str
    size: int
    compressed: Optional[int] = None
    modified: Optional[dt.datetime] = None
    directory: bool = False

    @property
    def ratio(self) -> Optional[float]:
        if not self.compressed or self.compressed <= 0:
            return None
        return self.size / self.compressed


@dataclass
class Archive:
    """One archive and what happened when it was read."""

    path: str
    kind: str = ""
    members: List[Member] = field(default_factory=list)
    error: Optional[str] = None

    @property
    def files(self) -> List[Member]:
        return [member for member in self.members if not member.directory]

    @property
    def total_size(self) -> int:
        return sum(member.size for member in self.files)


def archive_kind(path: Path) -> Optional[str]:
    """'zip', 'tar' or None, decided by the name."""

    name = path.name.lower()
    if name.endswith(ZIP_SUFFIXES):
        return "zip"
    if name.endswith(TAR_SUFFIXES):
        return "tar"
    return None


def find_archives(root: Path) -> List[Path]:
    """Every archive under root, in a stable order."""

    if root.is_file():
        return [root] if archive_kind(root) else []
    found: List[Path] = []
    for current, directories, names in os.walk(root):
        directories[:] = sorted(name for name in directories if name not in SKIP_DIRECTORIES)
        for name in sorted(names):
            path = Path(current) / name
            if archive_kind(path):
                found.append(path)
    return found


def read_zip(path: Path) -> List[Member]:
    members: List[Member] = []
    with zipfile.ZipFile(path) as handle:
        for info in handle.infolist():
            modified: Optional[dt.datetime] = None
            try:
                modified = dt.datetime(*info.date_time)
            except (TypeError, ValueError):
                modified = None
            members.append(
                Member(
                    archive=str(path),
                    name=info.filename,
                    size=info.file_size,
                    compressed=info.compress_size,
                    modified=modified,
                    directory=info.is_dir(),
                )
            )
    return members


def read_tar(path: Path) -> List[Member]:
    members: List[Member] = []
    with tarfile.open(path, "r:*") as handle:
        for info in handle.getmembers():
            modified = None
            try:
                modified = dt.datetime.fromtimestamp(info.mtime)
            except (OverflowError, OSError, ValueError):
                modified = None
            members.append(
                Member(
                    archive=str(path),
                    name=info.name,
                    size=info.size,
                    compressed=None,
                    modified=modified,
                    directory=info.isdir(),
                )
            )
    return members


def read_archive(path: Path) -> Archive:
    """Read one archive; a broken archive is reported, never fatal."""

    kind = archive_kind(path)
    if kind is None:
        return Archive(path=str(path), error="not an archive")
    try:
        members = read_zip(path) if kind == "zip" else read_tar(path)
    except (zipfile.BadZipFile, tarfile.TarError, OSError, EOFError) as exc:
        return Archive(path=str(path), kind=kind, error=f"unreadable: {exc}")
    return Archive(path=str(path), kind=kind, members=members)


def read_all(paths: Iterable[Path]) -> List[Archive]:
    return [read_archive(path) for path in paths]


def is_unsafe_name(name: str) -> bool:
    """A member name that would escape its directory if extracted."""

    normalised = name.replace("\\", "/")
    if normalised.startswith("/") or normalised.startswith("../"):
        return True
    return "/../" in normalised or normalised == ".."
