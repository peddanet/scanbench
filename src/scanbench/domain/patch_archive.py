"""Delivered patch archives in the download folder, recognised by their names."""

import re
from dataclasses import dataclass
from pathlib import Path

from scanbench.domain.version import Version

_NAME = re.compile(r"^scanbench-(feature|hotfix)-([A-Za-z0-9][A-Za-z0-9._-]*?)(?: \((\d+)\))?\.tar\.gz$")
"""``scanbench-<kind>-<name>.tar.gz``; a browser copy adds `` (N)``."""

_LEGACY = re.compile(r"^scanbench-(\d+\.\d+\.\d+)-patch(?:-\d+)?(?: ?\(\d+\))?\.tar\.gz$")
"""Versioned archives of scanbench 0.3 and older: ``scanbench-X.Y.Z-patch-N.tar.gz``."""


@dataclass(frozen=True)
class PatchArchive:
    """One archive in the current format.

    Attributes:
        kind: ``feature`` or ``hotfix``.
        name: Branch name without the kind.
        path: Location of the archive.
        copy: Browser copy number; 0 for the original name.
    """

    kind: str
    name: str
    path: Path
    copy: int = 0

    @property
    def branch(self) -> str:
        """Branch the archive creates.

        Returns:
            ``<kind>/<name>``.
        """
        return f"{self.kind}/{self.name}"

    @property
    def stored_name(self) -> str:
        """File name in the releases folder, without a browser copy number.

        Returns:
            ``scanbench-<kind>-<name>.tar.gz``.
        """
        return f"scanbench-{self.kind}-{self.name}.tar.gz"

    @classmethod
    def from_path(cls, path: Path) -> "PatchArchive | None":
        """Recognise an archive by its file name.

        Args:
            path: Candidate file.

        Returns:
            The archive, or None if the name does not match.
        """
        match = _NAME.match(path.name)
        if match is None:
            return None
        return cls(match[1], match[2], path, int(match[3] or 0))


@dataclass(frozen=True)
class LegacyArchive:
    """A versioned archive of the update flow of scanbench 0.3 and older.

    Attributes:
        version: Release the archive produced.
        path: Location of the archive.
    """

    version: Version
    path: Path

    @classmethod
    def from_path(cls, path: Path) -> "LegacyArchive | None":
        """Recognise an old archive by its file name.

        Args:
            path: Candidate file.

        Returns:
            The archive, or None if the name does not match.
        """
        match = _LEGACY.match(path.name)
        return cls(Version.parse(match[1]), path) if match else None
