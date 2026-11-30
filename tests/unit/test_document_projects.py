"""Tests for saving and opening document projects."""

import json
from pathlib import Path

import pytest

from scan_fakes import page, write_png
from scanbench.application.document_projects import STATE_FILE, DocumentProjects, folder_name
from scanbench.application.document_session import Page
from scanbench.domain.scan_error import ScanError


def _pages(folder: Path, count: int) -> list[Page]:
    """Write raw page files.

    Args:
        folder: Work directory.
        count: Number of pages.

    Returns:
        Pages with turns 0, 1, 2 ... and batches 1, 1, 2, 2 ...
    """
    folder.mkdir(parents=True, exist_ok=True)
    pages = []
    for number in range(count):
        path = write_png(folder / f"scan-{number:03d}.png", page(10 * number + 10), 300)
        pages.append(Page(path, 300, number % 4, number // 2 + 1))
    return pages


def test_save_list_and_open(tmp_path: Path) -> None:
    """Raw pages, order, rotation, resolution and runs survive saving and opening.

    Args:
        tmp_path: Temporary directory of the test.
    """
    projects = DocumentProjects(tmp_path / "projects")
    assert projects.saved() == [] and not projects.exists("Tax 2025")
    pages = _pages(tmp_path / "work", 3)
    folder = projects.save("Tax 2025", pages)
    assert folder == tmp_path / "projects" / "Tax 2025" and projects.exists("Tax 2025")
    state = json.loads((folder / STATE_FILE).read_text(encoding="utf-8"))
    assert state["schema"] == 1 and [p["file"] for p in state["pages"]] == \
        ["page-001.png", "page-002.png", "page-003.png"]
    [info] = projects.saved()
    assert info.name == "Tax 2025" and info.pages == 3 and "3 pages, saved" in info.label
    (tmp_path / "next").mkdir()
    opened = projects.open("Tax 2025", tmp_path / "next")
    assert [(p.dpi, p.quarter_turns, p.batch) for p in opened] == [(300, 0, 1), (300, 1, 1), (300, 2, 2)]
    assert all(p.path.parent == tmp_path / "next" for p in opened)
    assert opened[2].path.read_bytes() == pages[2].path.read_bytes()


def test_replace_keeps_one_version_and_names(tmp_path: Path) -> None:
    """Saving again under the same name replaces the project; names follow D12.

    Args:
        tmp_path: Temporary directory of the test.
    """
    projects = DocumentProjects(tmp_path / "projects")
    projects.save("Akte Müller/2025", _pages(tmp_path / "a", 3))
    projects.save("Akte Müller/2025", _pages(tmp_path / "b", 1))
    assert [p.pages for p in projects.saved()] == [1]
    assert sorted(p.name for p in (tmp_path / "projects").iterdir()) == ["Akte Müller-2025"]
    assert folder_name(" Brief\t1 ") == "Brief-1"
    with pytest.raises(ScanError, match="cannot be used"):
        folder_name(" .. ")
    with pytest.raises(ScanError, match="no pages"):
        projects.save("empty", [])


def test_broken_and_newer_projects(tmp_path: Path) -> None:
    """Unreadable folders are not listed; opening them or newer formats fails clearly.

    Args:
        tmp_path: Temporary directory of the test.
    """
    projects = DocumentProjects(tmp_path / "projects")
    folder = projects.save("ok", _pages(tmp_path / "work", 1))
    broken = tmp_path / "projects" / "broken"
    broken.mkdir()
    (broken / STATE_FILE).write_text("{", encoding="utf-8")
    assert [p.name for p in projects.saved()] == ["ok"]
    with pytest.raises(ScanError, match="'broken' cannot be opened"):
        projects.open("broken", tmp_path)
    state = json.loads((folder / STATE_FILE).read_text(encoding="utf-8"))
    state["schema"] = 99
    (folder / STATE_FILE).write_text(json.dumps(state), encoding="utf-8")
    with pytest.raises(ScanError, match="newer scanbench"):
        projects.open("ok", tmp_path)
