"""Run ``tools/release.sh`` of the clone (dev-conventions bundle, GitHub variant)."""

from pathlib import Path

from scanbench.domain.update_error import UpdateError
from scanbench.infrastructure.shell import Shell

SCRIPT = Path("tools") / "release.sh"
"""Release script below the clone root."""


class ReleaseScript:
    """Start the release script with its output on our standard output."""

    def __init__(self, shell: Shell) -> None:
        """Store the shell that runs in the clone.

        Args:
            shell: Shell whose working directory is the clone.
        """
        self._shell = shell

    def exists(self) -> bool:
        """Whether the clone has the release script.

        Returns:
            True if ``tools/release.sh`` exists.
        """
        return (self._shell.cwd / SCRIPT).is_file()

    def run(self, *args: str) -> None:
        """Run the script; it asks nothing when ``--yes`` is among the arguments.

        Args:
            *args: Arguments, e.g. ``minor``, ``-m``, message, ``--yes``.

        Raises:
            UpdateError: If the script fails.
        """
        status = self._shell.live("bash", str(SCRIPT), *args)
        if status != 0:
            raise UpdateError(f"tools/release.sh {' '.join(args[:1])} failed (exit status {status})")
