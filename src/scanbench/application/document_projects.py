"""Save the raw pages of a document as a named project and open it again.

A project is a folder below the sessions directory
(``~/.local/share/scanbench/sessions/documents/<name>/``) with the raw scans
as delivered by the scanner and ``project.json``: order, rotation, resolution
and scan run of every page. Nothing is rendered; an opened project can be
edited and saved as PDF like a fresh scan. This is the document part of the
sessions of the concept (chapter 5) without autosave and lock.
"""

import json
import re
import shutil
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from scanbench.application.document_session import Page
from scanbench.domain.scan_error import ScanError

STATE_FILE = "project.json"
"""State file in a project folder."""

SCHEMA = 1
"""Version of the format of ``project.json``."""

_FORBIDDEN = re.compile(r"[/\x00-\x1f\x7f]")
"""Characters that cannot be part of a folder name (concept D12)."""


def folder_name(name: str) -> str:
    """Turn a project name into a folder name.

    Letters (umlauts included), digits, spaces, ``-`` and ``_`` stay; ``/`` and
    control characters become ``-`` (concept, decision D12).

    Args:
        name: Name as typed.

    Returns:
        The folder name.

    Raises:
        ScanError: If nothing usable is left.
    """
    cleaned = _FORBIDDEN.sub("-", name).strip().strip(".")
    if not cleaned:
        raise ScanError(f"'{name}' cannot be used as a project name")
    return cleaned


@dataclass(frozen=True)
class ProjectInfo:
    """One saved project as listed for opening.

    Attributes:
        name: Folder name.
        pages: Number of pages.
        saved: Time of saving, ``YYYY-MM-DD HH:MM``.
    """

    name: str
    pages: int
    saved: str

    @property
    def label(self) -> str:
        """Text in the list of projects.

        Returns:
            E.g. ``Tax 2025  (12 pages, saved 2026-11-30 15:20)``.
        """
        return f"{self.name}  ({self.pages} pages, saved {self.saved})"


class DocumentProjects:
    """Folder of saved document projects (Repository)."""

    def __init__(self, root: Path) -> None:
        """Store the folder.

        Args:
            root: E.g. ``~/.local/share/scanbench/sessions/documents``.
        """
        self.root = root

    def exists(self, name: str) -> bool:
        """Whether a project of this name was saved.

        Args:
            name: Project name.

        Returns:
            True if its folder holds a state file.
        """
        return (self.root / folder_name(name) / STATE_FILE).is_file()

    def saved(self) -> list[ProjectInfo]:
        """Return the saved projects, newest first.

        Returns:
            The projects; unreadable folders are left out.
        """
        found = []
        for state in self.root.glob(f"*/{STATE_FILE}") if self.root.is_dir() else []:
            try:
                data = json.loads(state.read_text(encoding="utf-8"))
                found.append(ProjectInfo(state.parent.name, len(data["pages"]), str(data["saved"])))
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return sorted(found, key=lambda p: (p.saved, p.name), reverse=True)

    def save(self, name: str, pages: list[Page]) -> Path:
        """Copy the raw pages and write the state; replace a project of the same name.

        The project is written into a new folder first and only then put in
        place, so a failed save never damages the previous version.

        Args:
            name: Project name.
            pages: Pages in order.

        Returns:
            The project folder.

        Raises:
            ScanError: If there is no page or the name is unusable.
        """
        if not pages:
            raise ScanError("there are no pages to save")
        target = self.root / folder_name(name)
        self.root.mkdir(parents=True, exist_ok=True)
        new = Path(tempfile.mkdtemp(prefix=".saving-", dir=self.root))
        entries = []
        for number, page in enumerate(pages, 1):
            file = f"page-{number:03d}{page.path.suffix}"
            shutil.copy2(page.path, new / file)
            entries.append({"file": file, "dpi": page.dpi, "quarter_turns": page.quarter_turns,
                            "batch": page.batch})
        state = {"schema": SCHEMA, "kind": "document", "name": name,
                 "saved": time.strftime("%Y-%m-%d %H:%M"), "pages": entries}
        (new / STATE_FILE).write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
        old = self.root / f".replaced-{target.name}"
        if target.exists():
            shutil.rmtree(old, ignore_errors=True)
            target.rename(old)
        new.rename(target)
        shutil.rmtree(old, ignore_errors=True)
        return target

    def open(self, name: str, work_dir: Path) -> list[Page]:
        """Copy the raw pages of a project into a work directory.

        Args:
            name: Project name.
            work_dir: Existing work directory of the document session.

        Returns:
            The pages in order; their files are the copies.

        Raises:
            ScanError: If the project is missing or cannot be read.
        """
        folder = self.root / folder_name(name)
        try:
            state = json.loads((folder / STATE_FILE).read_text(encoding="utf-8"))
            if int(state["schema"]) > SCHEMA:
                raise ScanError(f"project '{name}' was saved by a newer scanbench")
            stamp = time.strftime("%Y%m%d-%H%M%S")
            pages = []
            for number, entry in enumerate(state["pages"], 1):
                copy = work_dir / f"project-{stamp}-{number:03d}{Path(entry['file']).suffix}"
                shutil.copy2(folder / entry["file"], copy)
                pages.append(Page(copy, int(entry["dpi"]), int(entry["quarter_turns"]) % 4,
                                  int(entry["batch"])))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise ScanError(f"project '{name}' cannot be opened: {exc}") from exc
        return pages
