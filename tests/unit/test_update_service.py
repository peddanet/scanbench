"""Tests for the two-step ``scanbench update`` against real local repositories (fixture: update_setup)."""

import io
import os
import tarfile

import pytest
from update_setup import Setup, deliver

from scanbench.application.update_service import UpdateOptions
from scanbench.domain.version import Version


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
    assert setup.out[-1].startswith("==== DONE: Result: 1 done, 0 applied before, 0 skipped, 0 failed - ")
    assert "; applied: feature/notes" in setup.out[-1]
    assert "       done: feature/notes released as minor - 00:30" in setup.out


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
    assert any("Applying 3 patch archive(s) from " in line for line in setup.out)
    assert "-- [2] Archive 1/3  feature/a from develop, release: none" in setup.out
    assert "-- [4] Archive 2/3  hotfix/b from main, release: patch" in setup.out
    assert any(line.strip().startswith("done: feature/a merged into develop - ") for line in setup.out)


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
    assert any("skipped: feature/notes (answered no; the archive stays)" in line for line in setup.out)
    assert "0 done, 0 applied before, 1 skipped, 0 failed" in setup.out[-1]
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
    assert "0 done, 0 applied before, 0 skipped, 1 failed" in setup.out[-2]
    assert any(line.strip().startswith("failed: feature/notes: tools/release.sh minor failed") for line in setup.out)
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
