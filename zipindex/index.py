"""Turn a list of archives into something you can ask questions of."""

from __future__ import annotations

import os
from collections import defaultdict
from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .archives import Archive, ArchiveError, Member, find_archives, is_unsafe_name, read_all


@dataclass
class DuplicateGroup:
    """The same file name and size sitting in more than one archive."""

    name: str
    size: int
    archives: List[str]


@dataclass
class Index:
    """Everything found under one root."""

    root: str
    archives: List[Archive] = field(default_factory=list)

    @property
    def readable(self) -> List[Archive]:
        return [archive for archive in self.archives if archive.error is None]

    @property
    def broken(self) -> List[Archive]:
        return [archive for archive in self.archives if archive.error is not None]

    @property
    def members(self) -> List[Member]:
        return [member for archive in self.readable for member in archive.files]

    @property
    def total_size(self) -> int:
        return sum(member.size for member in self.members)

    def kinds(self) -> Dict[str, int]:
        tally: Dict[str, int] = {}
        for archive in self.archives:
            tally[archive.kind or "unknown"] = tally.get(archive.kind or "unknown", 0) + 1
        return tally

    def find(self, patterns: Sequence[str]) -> List[Member]:
        """Members whose name matches any pattern, case-insensitively."""

        wanted = [pattern.lower() for pattern in patterns if pattern]
        if not wanted:
            return []
        found = [
            member for member in self.members
            if any(fnmatch(member.name.lower(), pattern) or pattern in member.name.lower() for pattern in wanted)
        ]
        found.sort(key=lambda member: (member.name.lower(), member.archive))
        return found

    def duplicates(self) -> List[DuplicateGroup]:
        """Name and size seen in two or more archives."""

        seen: Dict[Tuple[str, int], List[str]] = defaultdict(list)
        for member in self.members:
            key = (member.name, member.size)
            if member.archive not in seen[key]:
                seen[key].append(member.archive)
        groups = [
            DuplicateGroup(name=name, size=size, archives=sorted(archives))
            for (name, size), archives in seen.items()
            if len(archives) > 1
        ]
        groups.sort(key=lambda group: (-group.size, group.name.lower()))
        return groups

    def by_extension(self) -> List[Tuple[str, int, int]]:
        """(extension, count, bytes) sorted by count then name."""

        counts: Dict[str, int] = defaultdict(int)
        sizes: Dict[str, int] = defaultdict(int)
        for member in self.members:
            suffix = os.path.splitext(member.name)[1].lower() or "(none)"
            counts[suffix] += 1
            sizes[suffix] += member.size
        rows = [(suffix, counts[suffix], sizes[suffix]) for suffix in counts]
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows

    def biggest(self, limit: int = 5) -> List[Member]:
        members = sorted(self.members, key=lambda member: (-member.size, member.name.lower()))
        return members if limit <= 0 else members[:limit]

    def unsafe(self) -> List[Member]:
        """Members whose name would escape the directory if extracted."""

        return [member for member in self.members if is_unsafe_name(member.name)]

    def to_dict(self, find: Sequence[str] = (), duplicates: bool = False, top: int = 5) -> Dict[str, object]:
        payload: Dict[str, object] = {
            "root": self.root,
            "archives": len(self.archives),
            "readable": len(self.readable),
            "broken": [
                {"path": archive.path, "error": archive.error} for archive in self.broken
            ],
            "files": len(self.members),
            "total_size": self.total_size,
            "kinds": self.kinds(),
            "by_extension": [
                {"extension": suffix, "files": count, "bytes": size}
                for suffix, count, size in self.by_extension()
            ],
            "largest": [
                {"archive": member.archive, "name": member.name, "size": member.size}
                for member in self.biggest(top)
            ],
            "unsafe": [
                {"archive": member.archive, "name": member.name} for member in self.unsafe()
            ],
        }
        if find:
            payload["find"] = {
                "patterns": list(find),
                "matches": [
                    {"archive": member.archive, "name": member.name, "size": member.size}
                    for member in self.find(find)
                ],
            }
        if duplicates:
            payload["duplicates"] = [
                {"name": group.name, "size": group.size, "archives": group.archives}
                for group in self.duplicates()
            ]
        return payload


def build_index(target: str) -> Index:
    """Index every archive under a file or directory."""

    root = Path(target)
    if not root.exists():
        raise ArchiveError(f"{target}: no such file or directory")
    paths = find_archives(root)
    return Index(root=str(root), archives=read_all(paths))


def human_bytes(value: float) -> str:
    units = ("B", "KB", "MB", "GB", "TB")
    size = float(value)
    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{int(size)} B" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"  # pragma: no cover
