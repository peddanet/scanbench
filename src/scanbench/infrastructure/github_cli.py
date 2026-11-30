"""GitHub operations through the GitHub CLI ``gh``."""

import json
from collections.abc import Callable

from scanbench.domain.update_error import UpdateError
from scanbench.infrastructure.shell import Shell

WORKFLOW = "quality-gates"
"""Name of the CI workflow in ``.github/workflows/quality-gates.yml``."""

GITHUB_ACTIONS_APP = 15368
"""App id of GitHub Actions: a required check must come from it, not from anybody with write access."""

PROTECTION = {
    "required_status_checks": {
        "strict": True,
        "checks": [{"context": f"gates ({python})", "app_id": GITHUB_ACTIONS_APP}
                   for python in ("3.12", "3.14")],
    },
    "enforce_admins": True,
    "required_linear_history": False,
    "required_pull_request_reviews": None,
    "restrictions": None,
    "allow_force_pushes": False,
    "allow_deletions": False,
}
"""Branch protection of ``main`` and ``develop`` (dev-conventions v23, see docs/developer/ci.md).

No pull request is required: ``tools/release.sh`` pushes exactly the commit
whose pull request passed the required checks.
"""


class GitHubCli:
    """Adapter for CI runs and repository settings (first publication).

    ``gh`` acts with the GitHub login of the user; no local privilege is
    involved. Reading calls are retried, writing calls are made idempotent by
    checking the current state first.
    """

    def __init__(self, shell: Shell, sleep: Callable[[float], None]) -> None:
        """Store the shell and the pause function.

        Args:
            shell: Shell whose working directory is the clone.
            sleep: Pause function used while waiting for GitHub.
        """
        self._shell = shell
        self._sleep = sleep

    def wait_run(self, ref: str, event: str) -> str:
        """Wait for the newest workflow run of a ref and event to succeed.

        Args:
            ref: Branch or tag name, e.g. ``v0.2.0``.
            event: Trigger, ``push`` or ``workflow_dispatch``.

        Returns:
            URL of the run.

        Raises:
            UpdateError: If no run appears or the run fails.
        """
        for _ in range(12):
            self._sleep(10)
            listed = self._shell.read("gh", "run", "list", "--workflow", WORKFLOW,
                                      "--branch", ref, "--event", event, "--limit", "1",
                                      "--json", "databaseId,url").stdout
            runs = json.loads(listed or "[]")
            if runs:
                run_id, url = str(runs[0]["databaseId"]), str(runs[0]["url"])
                if not self._shell.run("gh", "run", "watch", run_id, "--exit-status",
                                       check=False).ok:
                    raise UpdateError(f"CI run failed: {url}")
                return url
        raise UpdateError(f"no CI run appeared for {ref} ({event})")

    def dispatch(self, branch: str) -> None:
        """Start the workflow manually on a branch.

        Args:
            branch: Branch to check.
        """
        self._shell.run("gh", "workflow", "run", WORKFLOW, "--ref", branch)

    def create_repo(self, repo: str, description: str) -> None:
        """Create the public repository and register it as ``origin``.

        Args:
            repo: ``OWNER/NAME``.
            description: Short description shown on GitHub.
        """
        self._shell.run("gh", "repo", "create", repo, "--public", "--source=.",
                        "--remote=origin", "--description", description)

    def configure_repo(self, repo: str) -> None:
        """Allow merge commits only and make ``main`` the default branch.

        Args:
            repo: ``OWNER/NAME``.
        """
        self._shell.run("gh", "repo", "edit", repo, "--enable-merge-commit",
                        "--enable-squash-merge=false", "--enable-rebase-merge=false",
                        "--default-branch", "main")

    def protect(self, repo: str, branch: str) -> None:
        """Set the branch protection (idempotent PUT).

        Args:
            repo: ``OWNER/NAME``.
            branch: Branch to protect.
        """
        self._shell.run("gh", "api", "-X", "PUT",
                        f"repos/{repo}/branches/{branch}/protection", "--input", "-",
                        stdin=json.dumps(PROTECTION))
