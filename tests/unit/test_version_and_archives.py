"""Tests for Version, PatchInfo, PatchArchive and ArchiveFinder."""

import io
import os
import tarfile
from pathlib import Path

import pytest

from scanbench.domain.patch_archive import LegacyArchive, PatchArchive
from scanbench.domain.patch_info import BlobGuard, PatchInfo
from scanbench.domain.update_error import UpdateError
from scanbench.domain.version import Version
from scanbench.infrastructure.archive_finder import ArchiveFinder


def test_version_parse_order_and_tag() -> None:
    """Versions parse with or without v, sort numerically and print as X.Y.Z."""
    assert Version.parse("v0.10.0") > Version.parse("0.9.9")
    assert str(Version.parse(" 1.2.3 ")) == "1.2.3"
    assert Version(1, 2, 3).tag == "v1.2.3"
    with pytest.raises(ValueError):
        Version.parse("1.2")


def test_archive_names() -> None:
    """Archives of the current format, browser copies and old versioned archives."""
    copy = PatchArchive.from_path(Path("scanbench-feature-update-two-step (2).tar.gz"))
    assert copy is not None and (copy.kind, copy.name, copy.copy) == ("feature", "update-two-step", 2)
    assert copy.branch == "feature/update-two-step"
    assert copy.stored_name == "scanbench-feature-update-two-step.tar.gz"
    hotfix = PatchArchive.from_path(Path("scanbench-hotfix-paper-white.tar.gz"))
    assert hotfix is not None and hotfix.branch == "hotfix/paper-white" and hotfix.copy == 0
    assert PatchArchive.from_path(Path("scanbench-0.2.0-patch.tar.gz")) is None
    assert PatchArchive.from_path(Path("other-feature-x.tar.gz")) is None
    legacy = LegacyArchive.from_path(Path("scanbench-0.3.3-patch-2(1).tar.gz"))
    assert legacy is not None and legacy.version == Version(0, 3, 3)
    assert LegacyArchive.from_path(Path("scanbench-feature-x.tar.gz")) is None


def test_patch_info() -> None:
    """Keys, blob lines, defaults and errors of patch.info."""
    info = PatchInfo.parse("branch=feature/x\nbase=develop\nbase_tree=a\ntree=b\nrelease=minor\n"
                           "message=Add x\nblob=src/a.py 11 22\nno line\nrelease=major\n")
    assert (info.branch, info.base, info.base_tree, info.tree, info.release) == \
        ("feature/x", "develop", "a", "b", "minor")
    assert info.message == "Add x" and info.releases
    assert info.blobs == (BlobGuard("src/a.py", "11", "22"),)
    plain = PatchInfo.parse("branch=hotfix/y\nbase=main\nrelease=none\n")
    assert not plain.releases and plain.tree == "" and not plain.blobs
    with pytest.raises(UpdateError, match="'base=' is missing"):
        PatchInfo.parse("branch=feature/x\nrelease=minor\n")
    with pytest.raises(UpdateError, match="release=huge"):
        PatchInfo.parse("branch=feature/x\nbase=develop\nrelease=huge\n")
    with pytest.raises(UpdateError, match="blob line"):
        PatchInfo.parse("branch=feature/x\nbase=develop\nrelease=none\nblob=a b\n")


def _touch(folder: Path, name: str, mtime: int) -> Path:
    """Create an empty download with a given modification time.

    Args:
        folder: Download folder.
        name: File name.
        mtime: Modification time.

    Returns:
        The file.
    """
    path = folder / name
    path.write_bytes(name.encode())
    os.utime(path, (mtime, mtime))
    return path


def test_finder_pending_stale_refused(tmp_path: Path) -> None:
    """Newest copy per branch, oldest first; old copies and installed old archives are stale.

    Args:
        tmp_path: Temporary directory of the test.
    """
    for name, mtime in [("scanbench-feature-b.tar.gz", 100), ("scanbench-feature-b (1).tar.gz", 300),
                        ("scanbench-hotfix-a.tar.gz", 200), ("scanbench-0.3.2-patch-1.tar.gz", 50),
                        ("scanbench-0.4.0-patch.tar.gz", 60), ("scanbench-notes.tar.gz", 70)]:
        _touch(tmp_path, name, mtime)
    finder = ArchiveFinder(tmp_path)
    assert [a.path.name for a in finder.pending()] == ["scanbench-hotfix-a.tar.gz", "scanbench-feature-b (1).tar.gz"]
    assert [p.name for p in finder.stale(Version(0, 3, 3))] == \
        ["scanbench-feature-b.tar.gz", "scanbench-0.3.2-patch-1.tar.gz"]
    assert [p.name for p in finder.refused(Version(0, 3, 3))] == ["scanbench-0.4.0-patch.tar.gz"]
    assert len(finder.refused(None)) == 2 and len(finder.stale(None)) == 1
    assert not ArchiveFinder(tmp_path / "missing").pending()


def _tar(path: Path, files: dict[str, bytes]) -> PatchArchive:
    """Write an archive with the given members.

    Args:
        path: Archive path.
        files: Member name to content.

    Returns:
        The archive.
    """
    with tarfile.open(path, "w:gz") as tar:
        for name, data in files.items():
            member = tarfile.TarInfo(name)
            member.size = len(data)
            tar.addfile(member, io.BytesIO(data))
    archive = PatchArchive.from_path(path)
    assert archive is not None
    return archive


def test_unpack(tmp_path: Path) -> None:
    """patch.info and patches are read; broken or wrong archives are refused.

    Args:
        tmp_path: Temporary directory of the test.
    """
    info = b"branch=feature/x\nbase=develop\nrelease=none\n"
    good = _tar(tmp_path / "scanbench-feature-x.tar.gz",
                {"d/patch.info": info, "d/0002-b.patch": b"2", "d/0001-a.patch": b"1"})
    parsed, patches = ArchiveFinder.unpack(good, tmp_path / "u1")
    assert parsed.branch == "feature/x" and [p.name for p in patches] == ["0001-a.patch", "0002-b.patch"]
    cases = [({"d/0001-a.patch": b"1"}, "no patch.info"), ({"d/patch.info": info}, "no patch"),
             ({"d/patch.info": info.replace(b"feature/x", b"feature/y"), "d/1.patch": b"1"}, "names feature/y")]
    for number, (files, message) in enumerate(cases):
        archive = _tar(tmp_path / "scanbench-feature-x.tar.gz", files)
        with pytest.raises(UpdateError, match=message):
            ArchiveFinder.unpack(archive, tmp_path / f"u{number + 2}")
    (tmp_path / "scanbench-feature-x.tar.gz").write_bytes(b"not gzip")
    with pytest.raises(UpdateError, match="cannot be unpacked"):
        ArchiveFinder.unpack(good, tmp_path / "u9")


def test_file_away_keeps_older_deliveries(tmp_path: Path) -> None:
    """A file of the same name in the store is kept as name.~N~, never overwritten.

    Args:
        tmp_path: Temporary directory of the test.
    """
    store = tmp_path / "releases"
    for number in range(3):
        download = _touch(tmp_path, "scanbench-feature-x (1).tar.gz", number)
        ArchiveFinder.file_away(download, store, "scanbench-feature-x.tar.gz")
    assert sorted(p.name for p in store.iterdir()) == \
        ["scanbench-feature-x.tar.gz", "scanbench-feature-x.tar.gz.~1~", "scanbench-feature-x.tar.gz.~2~"]
    assert not list(tmp_path.glob("*.tar.gz"))
