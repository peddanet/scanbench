"""Tests for the two-step ``scanbench update`` against real local repositories.

The clone has a stand-in ``tools/release.sh`` that records its arguments; git,
the archives and the releases folder are real.
"""

import io
import os
import tarfile
from contextlib import nullcontext
from dataclasses import dataclass, field
from pathlib import Path

import make_patch_archive
import pytest
from workflow_fakes import FakeDev, FakeGitHub, FakeInstaller

from scanbench.application.progress import Progress
from scanbench.application.release_context import ReleaseContext
from scanbench.application.update_service import UpdateOptions, UpdateService, UpdateTools
from scanbench.domain.patch_archive import PatchArchive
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
                            lambda _question: self.answers.pop(0), nullcontext(), Version(0, 3, 3), repo_url)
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


def test_feature_is_applied_and_released(setup: Setup) -> None:
    """The archive becomes a branch with the expected tree and goes to tools/release.sh.

    Args:
        setup: The setup.
    """
    archive = deliver(setup, "feature/notes", "minor", "two\n")
    tree = archive.name
    assert setup.update() == 0
    assert setup.calls() == ["minor -m Message of feature/notes --yes"]
    assert setup.git.run("git", "branch", "--show-current").stdout.strip() == "feature/notes"
    assert (setup.clone / "notes.txt").read_text(encoding="utf-8") == "two\n"
    assert not archive.exists() and (setup.store / tree).exists()
    assert any("pending: feature/notes" in line for line in setup.out)
    assert setup.out[-1].startswith("==== DONE: applied: feature/notes")


def test_run_ends_after_the_first_release(setup: Setup) -> None:
    """release=none archives are merged one after the other; a release ends the run.

    Args:
        setup: The setup.
    """
    first = deliver(setup, "feature/a", "none", "a\n")
    second = deliver(setup, "hotfix/b", "patch", "b\n")
    third = deliver(setup, "feature/c", "minor", "c\n")
    for number, path in enumerate((first, second, third)):
        os.utime(path, (100 + number, 100 + number))
    assert setup.update() == 0
    assert setup.calls() == ["--merge-only --yes", "patch -m Message of hotfix/b --yes"]
    assert third.exists() and not first.exists() and not second.exists()
    assert any("further archives: run 'scanbench update' again" in line for line in setup.out)


def test_applied_before_needs_no_question(setup: Setup) -> None:
    """An archive whose tree is already on origin is filed away without a question.

    Args:
        setup: The setup.
    """
    archive = deliver(setup, "feature/notes", "minor", "two\n")
    setup.git.run("git", "switch", "-q", "-c", "feature/notes")
    (setup.clone / "notes.txt").write_text("two\n", encoding="utf-8")
    setup.git.run("git", "commit", "-q", "-am", "by hand")
    setup.git.run("git", "push", "-q", "origin", "feature/notes:develop")
    setup.git.run("git", "switch", "-q", "develop")
    (setup.store / archive.name).parent.mkdir(parents=True)
    (setup.store / archive.name).write_bytes(b"older delivery")
    assert setup.update(UpdateOptions()) == 0
    assert setup.calls() == [] and not archive.exists()
    assert (setup.store / f"{archive.name}.~1~").read_bytes() == b"older delivery"
    assert any("already applied: feature/notes" in line for line in setup.out)
    assert "applied before: feature/notes" in setup.out[-1]


def test_question_no_skips(setup: Setup) -> None:
    """Without --yes every archive is asked for; a no leaves it in the downloads.

    Args:
        setup: The setup.
    """
    archive = deliver(setup, "feature/notes", "none", "two\n")
    setup.answers = [False]
    assert setup.update(UpdateOptions()) == 0
    assert archive.exists() and setup.calls() == []
    assert any("skipped: feature/notes" in line for line in setup.out)
    setup.answers = [True]
    assert setup.update(UpdateOptions()) == 0
    assert setup.calls() == ["--merge-only --yes"]


@pytest.mark.parametrize(("overrides", "message"), [
    ({"base_tree": "0" * 40}, "develop differs from the base of the patch"),
    ({"tree": "0" * 40}, "result differs from the patch"),
    ({"blob": "notes.txt 1111 2222"}, "notes.txt on develop differs"),
])
def test_guards_stop(setup: Setup, overrides: dict[str, str], message: str) -> None:
    """A base, result or file that differs from patch.info stops before tools/release.sh.

    Args:
        setup: The setup.
        overrides: Wrong values in patch.info.
        message: Expected reason.
    """
    archive = deliver(setup, "feature/notes", "minor", "two\n", **overrides)
    assert setup.update() == 1
    assert message in setup.out[-1] and archive.exists() and setup.calls() == []


def test_blob_guards_pass_and_check_the_result(setup: Setup) -> None:
    """Blob lines guard the files before and after the patch.

    Args:
        setup: The setup.
    """
    before = setup.git.run("git", "rev-parse", "develop:notes.txt").stdout.strip()
    after = setup.git.run("git", "hash-object", "--stdin", stdin="two\n").stdout.strip()
    deliver(setup, "feature/notes", "none", "two\n", tree="", blob=f"notes.txt {before} {after}")
    assert setup.update() == 0 and setup.calls() == ["--merge-only --yes"]
    setup.git.run("git", "switch", "-q", "develop")
    setup.git.run("git", "branch", "-q", "-D", "feature/notes")
    deliver(setup, "feature/notes", "none", "two\n", tree="", blob=f"notes.txt {before} {before}")
    assert setup.update() == 1 and "notes.txt after the patch differs" in setup.out[-1]


def test_existing_branch_and_broken_patch_stop(setup: Setup) -> None:
    """An existing branch stops; a patch that does not apply leaves nothing behind.

    Args:
        setup: The setup.
    """
    deliver(setup, "feature/notes", "minor", "two\n", base_tree="")
    setup.git.run("git", "branch", "feature/notes")
    assert setup.update() == 1 and "git branch -D feature/notes" in setup.out[-1]
    setup.git.run("git", "branch", "-D", "feature/notes")
    (setup.clone / "notes.txt").write_text("changed on develop\n", encoding="utf-8")
    setup.git.run("git", "commit", "-q", "-am", "conflict")
    setup.git.run("git", "push", "-q", "origin", "develop")
    assert setup.update() == 1 and "do not apply onto develop; nothing changed" in setup.out[-1]
    assert setup.git.run("git", "branch", "--list", "feature/notes").stdout == ""


def test_failed_release_resume_and_abandon(setup: Setup, monkeypatch: pytest.MonkeyPatch) -> None:
    """A failing tools/release.sh keeps the archive; --resume and --abandon are passed on.

    Args:
        setup: The setup.
        monkeypatch: Makes the release script fail.
    """
    archive = deliver(setup, "feature/notes", "minor", "two\n")
    monkeypatch.setenv("RELEASE_EXIT", "3")
    assert setup.update() == 1
    assert archive.exists() and "exit status 3" in setup.out[-2]
    assert "scanbench update --resume" in setup.out[-1]
    monkeypatch.setenv("RELEASE_EXIT", "0")
    assert setup.update(UpdateOptions(release_state="--abandon")) == 0
    assert setup.out[-1].startswith("==== DONE: interrupted release abandoned")
    setup.git.run("git", "push", "-q", "origin", "feature/notes:develop")
    assert setup.update(UpdateOptions(release_state="--resume")) == 0
    assert setup.calls()[-2:] == ["--abandon", "--resume"]
    assert not archive.exists() and "applied before: feature/notes" in setup.out[-1]


def test_preconditions_of_step_2(setup: Setup) -> None:
    """Uncommitted changes stop; without the clone archives are only listed.

    Args:
        setup: The setup.
    """
    archive = deliver(setup, "feature/notes", "minor", "two\n")
    (setup.clone / "scratch.txt").write_text("x\n", encoding="utf-8")
    assert setup.update() == 1 and "uncommitted changes" in setup.out[-1]
    (setup.clone / "scratch.txt").unlink()
    (setup.clone / "tools" / "release.sh").unlink()
    assert setup.update() == 0 and archive.exists()
    assert any("patch archives need the clone" in line for line in setup.out)
    assert setup.update(UpdateOptions(release_state="--resume")) == 1
    assert "--resume needs the clone" in setup.out[-1]


def test_step_1_installs_a_newer_release(setup: Setup) -> None:
    """A newer tag is installed (with the clone); --list and a missing clone only report.

    Args:
        setup: The setup.
    """
    setup.git.run("git", "tag", "-a", "v0.4.0", "-m", "scanbench 0.4.0")
    setup.git.run("git", "push", "-q", "origin", "v0.4.0")
    assert setup.update(UpdateOptions(list_only=True)) == 0
    assert "install v0.4.0" not in setup.out
    assert setup.update() == 0 and "install v0.4.0" in setup.out
    assert setup.update(active=Version(0, 4, 0)) == 0
    assert any("0.4.0 - nothing to install" in line for line in setup.out)
    (setup.clone / ".git").rename(setup.clone / "git.moved")
    assert setup.update(repo_url=str(setup.root / "remote.git")) == 0
    assert any("install it with: bash install.sh v0.4.0" in line for line in setup.out)
    assert setup.update(repo_url=str(setup.root / "missing.git")) == 0
    assert any("repository not reachable" in line for line in setup.out)


def test_old_archives_are_stale_or_refused(setup: Setup) -> None:
    """Old versioned archives of an installed release are filed away, newer ones refused.

    Args:
        setup: The setup.
    """
    for name in ("scanbench-0.3.2-patch-1.tar.gz", "scanbench-0.4.0-patch.tar.gz"):
        with tarfile.open(setup.downloads / name, "w:gz") as tar:
            tar.addfile(tarfile.TarInfo("x"), io.BytesIO(b""))
    assert setup.update() == 0
    assert (setup.store / "scanbench-0.3.2-patch-1.tar.gz").exists()
    assert (setup.downloads / "scanbench-0.4.0-patch.tar.gz").exists()
    assert any("refused  scanbench-0.4.0-patch.tar.gz" in line for line in setup.out)


def test_make_patch_archive_builds_what_the_update_applies(setup: Setup, monkeypatch: pytest.MonkeyPatch) -> None:
    """tools/make_patch_archive.py writes an archive that the update applies unchanged.

    Args:
        setup: The setup.
        monkeypatch: Runs the tool in the clone.
    """
    git = setup.git
    git.run("git", "switch", "-q", "-c", "feature/tool")
    (setup.clone / "notes.txt").write_text("tool\n", encoding="utf-8")
    git.run("git", "commit", "-q", "-am", "Change by the tool test")
    monkeypatch.chdir(setup.clone)
    assert make_patch_archive.main(["develop", str(setup.downloads), "--release", "minor",
                                    "--message", "Tool test"]) == 0
    archive = setup.downloads / "scanbench-feature-tool.tar.gz"
    info, patches = ArchiveFinder.unpack(PatchArchive("feature", "tool", archive), setup.root / "unpacked")
    assert (info.release, info.message, len(patches)) == ("minor", "Tool test", 1)
    assert info.tree == git.run("git", "rev-parse", "HEAD^{tree}").stdout.strip()
    git.run("git", "switch", "-q", "develop")
    git.run("git", "branch", "-q", "-D", "feature/tool")
    assert setup.update() == 0 and setup.calls() == ["minor -m Tool test --yes"]
    git.run("git", "switch", "-q", "develop")
    assert make_patch_archive.main(["develop", str(setup.downloads), "--release", "none", "--message", "x"]) == 2
