"""Save project ... and Open project ... of the documents tab."""

from typing import TYPE_CHECKING

from scanbench.application.document_projects import DocumentProjects
from scanbench.application.document_session import DocumentSession, Page
from scanbench.domain.scan_error import ScanError
from scanbench.ui.dialogs import Dialogs

if TYPE_CHECKING:                       # the tab imports this module
    from scanbench.ui.document_tab import DocumentTab


class ProjectCommands:
    """Save the raw pages under a name and continue a saved project (Command)."""

    def __init__(self, tab: "DocumentTab", dialogs: Dialogs, session: DocumentSession,
                 projects: DocumentProjects) -> None:
        """Store the collaborators.

        Args:
            tab: The documents tab (questions, background jobs, status line).
            dialogs: Modal questions.
            session: Pages of the document.
            projects: Saved document projects.
        """
        self._tab = tab
        self._dialogs = dialogs
        self._session = session
        self._projects = projects

    def save(self) -> None:
        """Ask for a name and save the raw pages as a project in the background."""
        tab = self._tab
        name = self._dialogs.ask_name(tab, "Project name:")
        if name is None:
            return
        try:
            exists = self._projects.exists(name)
        except ScanError as exc:
            tab.message.emit(str(exc))
            return
        if exists and not self._dialogs.confirm(tab, f"Replace the saved project '{name}'?"):
            return
        pages = list(self._session.pages)
        tab.run_job(f"Saving project '{name}' ...", lambda: self._projects.save(name, pages),
                    lambda folder: tab.finish(f"Project '{name}' saved: {len(pages)} page(s) in {folder}"))

    def open(self) -> None:
        """Choose a saved project and continue it in place of the current document."""
        tab = self._tab
        projects = self._projects.saved()
        if not projects:
            tab.message.emit(f"No saved project yet (folder {self._projects.root})")
            return
        if self._tab.pages.dirty and not self._dialogs.confirm(
                tab, f"Replace the {len(self._session.pages)} page(s) of the current document? "
                     "They are not saved."):
            return
        labels = {p.label: p.name for p in projects}
        label = self._dialogs.choose(tab, "Open project:", list(labels))
        if label is None:
            return
        name = labels[label]
        tab.run_job(f"Opening project '{name}' ...",
                    lambda: self._projects.open(name, self._session.work_dir),
                    lambda pages: self._opened(name, pages))

    def _opened(self, name: str, pages: list[Page]) -> None:
        """Show the pages of an opened project.

        Args:
            name: Project name.
            pages: Its pages, copied into the work directory.
        """
        self._session.load(pages)
        self._tab.pages.redraw(len(pages) - 1)
        self._tab.pages.dirty = False
        self._tab.finish(f"Project '{name}' opened: {len(pages)} page(s)")
