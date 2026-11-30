"""Test of tools/make_patch_archive.py together with ``scanbench update`` (fixture: update_setup)."""

import make_patch_archive
import pytest
from update_setup import Setup

from scanbench.domain.patch_archive import PatchArchive
from scanbench.infrastructure.archive_finder import ArchiveFinder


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
