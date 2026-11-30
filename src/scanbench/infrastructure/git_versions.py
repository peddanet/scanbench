"""Versions known to git: release tags of a repository, the checked-out version line."""

import re

from scanbench.domain.update_error import UpdateError
from scanbench.domain.version import Version
from scanbench.infrastructure.shell import Shell

_VERSION_LINE = re.compile(r'^__version__ = "(\d+\.\d+\.\d+)"$', re.MULTILINE)


class GitVersions:
    """Read release tags and the ``__version__`` line of the clone."""

    def __init__(self, shell: Shell) -> None:
        """Store the shell that runs in the clone.

        Args:
            shell: Shell whose working directory is the clone.
        """
        self._shell = shell

    def released_version(self, remote: str = "origin") -> Version | None:
        """Return the newest release tag of a repository (``git ls-remote``, no clone needed).

        Args:
            remote: Remote name of the clone or a repository URL.

        Returns:
            The newest ``vX.Y.Z``, or None if there is none.
        """
        out = self._shell.read("git", "ls-remote", "--tags", "--refs", remote, "v*").stdout
        versions = []
        for line in out.splitlines():
            try:
                versions.append(Version.parse(line.rsplit("/", 1)[-1]))
            except ValueError:
                continue
        return max(versions, default=None)

    def version_line(self) -> Version:
        """Return the version of the checked-out ``__init__.py``.

        Returns:
            The version.

        Raises:
            UpdateError: If the version line is missing.
        """
        text = (self._shell.cwd / "src" / "scanbench" / "__init__.py").read_text(encoding="utf-8")
        match = _VERSION_LINE.search(text)
        if match is None:
            raise UpdateError("no version line in src/scanbench/__init__.py")
        return Version.parse(match[1])
