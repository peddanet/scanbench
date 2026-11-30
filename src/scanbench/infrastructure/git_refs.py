"""Queries on the branches of the maintainer's clone."""

from scanbench.infrastructure.shell import Shell


class GitRefs:
    """Branch existence in the clone (part of ``GitRepo``)."""

    def __init__(self, shell: Shell) -> None:
        """Store the command runner.

        Args:
            shell: Runner whose working directory is the clone.
        """
        self._shell = shell

    def has_branch(self, branch: str) -> bool:
        """Whether a local branch exists.

        Args:
            branch: Branch name.

        Returns:
            True if ``refs/heads/BRANCH`` exists.
        """
        return self._shell.run("git", "rev-parse", "--verify", "-q",
                               f"refs/heads/{branch}", check=False).ok
