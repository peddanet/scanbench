"""Tests for FirstPublication with fake adapters."""

from pathlib import Path

from workflow_fakes import (FakeDev, FakeGit, FakeGitHub, FakeInstaller, FakeVersions,
                            GitState, Log)

from scanbench.application.first_publication import FirstPublication
from scanbench.application.progress import Progress
from scanbench.application.release_context import ReleaseContext
from scanbench.domain.update_error import UpdateError
from scanbench.domain.version import Version
from scanbench.infrastructure.app_paths import AppPaths


def _context(tmp_path: Path, released: Version | None, active: Version | None,
             state: GitState | None = None) -> tuple[ReleaseContext, Log, list[str]]:
    """Wire a context of fakes.

    Args:
        tmp_path: Temporary directory.
        released: Released version on GitHub.
        active: Active installed release.
        state: State of the fake clone (branches, origin), or None for a new one.

    Returns:
        Context, call log and output lines.
    """
    log: Log = []
    out: list[str] = []
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True, exist_ok=True)
    paths = AppPaths({"XDG_DATA_HOME": str(tmp_path / "sb")}, tmp_path)
    versions = FakeVersions(released, released or Version(0, 1, 0))
    state = state or GitState()
    git = FakeGit(log, versions, clone, state.remote, state)
    ctx = ReleaseContext(paths, git, versions, FakeGitHub(log), FakeDev(log),
                         FakeInstaller(log, paths, active), Progress(out.append))
    return ctx, log, out


def test_publish_runs_all_steps(tmp_path: Path) -> None:
    """The first publication creates, protects, tags and installs.

    Args:
        tmp_path: Temporary directory of the test.
    """
    ctx, log, out = _context(tmp_path, None, None, state=GitState(remote=False))
    assert FirstPublication(ctx, "o/r").run() == 0
    expected = ["gates", "create o/r", "push main", "push develop", "configure",
                "dispatch develop", "protect main", "tag v0.1.0", "install v0.1.0"]
    positions = [log.index(item) for item in expected]
    assert positions == sorted(positions)
    assert out[-1].startswith("==== DONE: scanbench 0.1.0 published")


def test_publish_reports_failure(tmp_path: Path) -> None:
    """A failing step ends with a FAILED summary.

    Args:
        tmp_path: Temporary directory of the test.
    """
    ctx, _, out = _context(tmp_path, None, Version(0, 1, 0))
    github = ctx.github
    assert isinstance(github, FakeGitHub)

    def broken(ref: str, event: str) -> str:
        """Fail like a red CI run.

        Args:
            ref: Ref.
            event: Event.

        Raises:
            UpdateError: Always.
        """
        raise UpdateError(f"CI run failed for {ref} {event}")

    github.wait_run = broken  # type: ignore[method-assign]
    assert FirstPublication(ctx, "o/r").run() == 1
    assert "CI run failed" in out[-1]


def test_publish_needs_clone(tmp_path: Path) -> None:
    """Without a clone the publication stops with a clear message.

    Args:
        tmp_path: Temporary directory of the test.
    """
    ctx, _, out = _context(tmp_path, None, None, state=GitState(remote=False))
    (ctx.git.root / ".git").rmdir()
    assert FirstPublication(ctx, "o/r").run() == 1
    assert "no git clone" in out[-1]
