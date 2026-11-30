"""State of the maintainer's clone: origin, working tree, trees and blobs."""

from scanbench.infrastructure.shell import Shell


class GitWorkTree:
    """Queries the update guards need (part of ``GitRepo``)."""

    def __init__(self, shell: Shell) -> None:
        """Store the command runner.

        Args:
            shell: Runner whose working directory is the clone.
        """
        self._shell = shell

    def remote_url(self) -> str:
        """Return the URL of ``origin``.

        Returns:
            The URL, or an empty string if there is no ``origin``.
        """
        result = self._shell.run("git", "remote", "get-url", "origin", check=False)
        return result.stdout.strip() if result.ok else ""

    def is_clean(self) -> bool:
        """Whether the working tree has no uncommitted or untracked change.

        Returns:
            True if ``git status --porcelain`` is empty.
        """
        return not self._shell.run("git", "status", "--porcelain").stdout.strip()

    def abort_am(self) -> None:
        """End a ``git am`` left over by an interrupted earlier run, if any."""
        self._shell.run("git", "am", "--abort", check=False)

    def tree(self, ref: str) -> str:
        """Return the tree hash of a commit.

        Args:
            ref: Branch, tag or commit.

        Returns:
            The tree hash.
        """
        return self._shell.run("git", "rev-parse", f"{ref}^{{tree}}").stdout.strip()

    def blob(self, ref: str, path: str) -> str:
        """Return the blob hash of a file on a commit.

        Args:
            ref: Branch, tag or commit.
            path: File path in the repository.

        Returns:
            The blob hash, or an empty string if the file does not exist there.
        """
        result = self._shell.run("git", "rev-parse", f"{ref}:{path}", check=False)
        return result.stdout.strip() if result.ok else ""

    def has_tree_in_history(self, ref: str, tree: str) -> bool:
        """Whether a commit with the given tree is in the history of a ref.

        Args:
            ref: E.g. ``origin/develop``.
            tree: Tree hash to look for.

        Returns:
            True if one commit of the history has exactly this tree.
        """
        trees = self._shell.run("git", "log", "--format=%T", ref, check=False).stdout.split()
        return tree in trees
