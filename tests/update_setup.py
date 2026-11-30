"""Fixture ``setup`` for the tests of ``scanbench update``: a remote, a clone and folders.

The clone has a stand-in ``tools/release.sh`` that records its arguments; git,
the archives and the releases folder are real. Loaded by ``tests/conftest.py``.
"""

import itertools
import tarfile
from contextlib import nullcontext
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from workflow_fakes import FakeDev, FakeGitHub, FakeInstaller

from scanbench.application.progress import Progress
from scanbench.application.release_context import ReleaseContext
from scanbench.application.update_service import UpdateOptions, UpdateService, UpdateTools
from scanbench.domain.version import Version
from scanbench.infrastructure.app_paths import AppPaths
from scanbench.infrastructure.archive_finder import ArchiveFinder
from scanbench.infrastructure.git_repo import GitRepo
from scanbench.infrastructure.git_versions import GitVersions
from scanbench.infrastructure.release_script import ReleaseScript
from scanbench.infrastructure.shell import Shell

FAKE_RELEASE = '#!/usr/bin/env bash\nprintf \'%s\\n\' "$*" >> "$RELEASE_RECORD"\nexit "${RELEASE_EXIT:-0}"\n'
"""Stand-in for tools/release.sh: records the arguments, exits with $RELEASE_EXIT."""


@dataclass
class Setup:
    """A remote, a clone and the folders of one test.

    Attributes:
        root: Temporary directory of the test.
        clone: The maintainer's clone.
        downloads: Download folder.
        record: File with one line per call of the release script.
        out: Output lines of the last run.
        answers: Answers to the questions, in order.
    """

    root: Path
    clone: Path
    downloads: Path
    record: Path
    out: list[str] = field(default_factory=list)
    answers: list[bool] = field(default_factory=list)

    @property
    def git(self) -> Shell:
        """Shell in the clone.

        Returns:
            The shell.
        """
        return Shell(self.clone)

    @property
    def store(self) -> Path:
        """Releases folder of the installation.

        Returns:
            The folder.
        """
        return self.root / "data" / "scanbench" / "releases"

    def calls(self) -> list[str]:
        """Return the recorded calls of the release script.

        Returns:
            One argument line per call.
        """
        return self.record.read_text(encoding="utf-8").splitlines() if self.record.exists() else []

    def update(self, options: UpdateOptions = UpdateOptions(yes=True), active: Version | None = None,
               repo_url: str = "") -> int:
        """Run the update once.

        Args:
            options: Command line options.
            active: Installed release (the venv link); None = the running version 0.3.3.
            repo_url: Replacement of the repository URL (``SCANBENCH_REPO``).

        Returns:
            Exit status.
        """
        self.out.clear()
        shell = Shell(self.clone, sleep=lambda _seconds: None)   # no pause between retries
        versions = GitVersions(shell)
        paths = AppPaths({"XDG_DATA_HOME": str(self.root / "data")}, self.root)
        log: list[str] = []
        ctx = ReleaseContext(paths, GitRepo(shell, versions), versions, FakeGitHub(log), FakeDev(log),
                             FakeInstaller(log, paths, active), Progress(self.out.append))
        tools = UpdateTools(ArchiveFinder(self.downloads), ReleaseScript(shell),
                            lambda _question: self.answers.pop(0), nullcontext(), Version(0, 3, 3), repo_url,
                            itertools.count(0, 30).__next__)   # every reading of the clock: +30 s
        status = UpdateService(ctx, tools, options).run()
        self.out.extend(log)
        return status


@pytest.fixture(name="setup")
def fixture_setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Setup:
    """Create a remote with release v0.3.3 on main and develop and a clone of it.

    Args:
        tmp_path: Temporary directory of the test.
        monkeypatch: Sets a git identity and the record file.

    Returns:
        The setup.
    """
    for key in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(key, "Test")
    for key in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(key, "test@example.org")
    setup = Setup(tmp_path, tmp_path / "clone", tmp_path / "Downloads", tmp_path / "record.txt")
    monkeypatch.setenv("RELEASE_RECORD", str(setup.record))
    monkeypatch.delenv("RELEASE_EXIT", raising=False)
    setup.downloads.mkdir()
    Shell(tmp_path).run("git", "init", "-q", "--bare", "-b", "main", str(tmp_path / "remote.git"))
    Shell(tmp_path).run("git", "init", "-q", "-b", "main", str(setup.clone))
    (setup.clone / "src" / "scanbench").mkdir(parents=True)
    (setup.clone / "src" / "scanbench" / "__init__.py").write_text('__version__ = "0.3.3"\n', encoding="utf-8")
    (setup.clone / "tools").mkdir()
    (setup.clone / "tools" / "release.sh").write_text(FAKE_RELEASE, encoding="utf-8")
    (setup.clone / "notes.txt").write_text("one\n", encoding="utf-8")
    git = setup.git
    git.run("git", "add", "-A")
    git.run("git", "commit", "-q", "-m", "Release 0.3.3")
    git.run("git", "remote", "add", "origin", str(tmp_path / "remote.git"))
    git.run("git", "tag", "-a", "v0.3.3", "-m", "scanbench 0.3.3")
    git.run("git", "push", "-q", "-u", "origin", "main", "v0.3.3")
    git.run("git", "switch", "-q", "-c", "develop")
    git.run("git", "push", "-q", "-u", "origin", "develop")
    return setup


def deliver(setup: Setup, branch: str, release: str, text: str, **overrides: str) -> Path:
    """Build a patch archive on develop like Claude does and put it into the downloads.

    Args:
        setup: The setup.
        branch: ``feature/<name>`` or ``hotfix/<name>``.
        release: Value of ``release=``.
        text: New content of notes.txt.
        **overrides: Replaced or extra keys of patch.info (``base_tree``, ``tree``, ``blob``).

    Returns:
        The archive.
    """
    git, work = setup.git, setup.root / "work"
    base = "main" if branch.startswith("hotfix/") else "develop"
    git.run("git", "switch", "-q", "-c", "build", f"origin/{base}")
    (setup.clone / "notes.txt").write_text(text, encoding="utf-8")
    git.run("git", "commit", "-q", "-am", f"Change for {branch}")
    patch_dir = work / branch.replace("/", "-")
    git.run("git", "format-patch", "-q", "-1", "-o", str(patch_dir))
    keys = {"branch": branch, "base": base, "base_tree": git.run("git", "rev-parse", "HEAD~1^{tree}").stdout.strip(),
            "tree": git.run("git", "rev-parse", "HEAD^{tree}").stdout.strip(), "release": release,
            "message": f"Message of {branch}"}
    keys.update(overrides)
    (patch_dir / "patch.info").write_text("".join(f"{k}={v}\n" for k, v in keys.items()), encoding="utf-8")
    git.run("git", "switch", "-q", "develop")
    git.run("git", "branch", "-q", "-D", "build")
    kind, name = branch.split("/", 1)
    archive = setup.downloads / f"scanbench-{kind}-{name}.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(patch_dir, arcname=patch_dir.name)
    return archive
