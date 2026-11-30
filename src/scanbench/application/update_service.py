"""Use case ``scanbench update``: newer release first, then delivered patch archives.

Two steps, as in dev-conventions (chapter "Update command"):

1. Everyone: compare the installed release with the newest tag ``vX.Y.Z``
   of the repository (``git ls-remote``) and install a newer one.
2. Developer (needs the clone): for each archive in the download folder,
   oldest first, one question; then guard the base, ``git am`` on a new
   branch, guard the result and hand over to ``tools/release.sh``. The run
   ends after the first archive that releases, because the next one is built
   on its result.
"""

import tempfile
import time
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass, field
from pathlib import Path

from scanbench.application.release_context import ReleaseContext
from scanbench.domain.patch_archive import PatchArchive
from scanbench.domain.patch_info import PatchInfo
from scanbench.domain.update_error import UpdateError
from scanbench.domain.version import Version
from scanbench.infrastructure.archive_finder import ArchiveFinder
from scanbench.infrastructure.release_script import ReleaseScript

DEFAULT_URL = "https://github.com/peddanet/scanbench.git"
"""Repository of the releases when there is no clone (as in ``install.sh``)."""

Confirm = Callable[[str], bool]
"""Asks a yes/no question and returns the answer."""


@dataclass(frozen=True)
class UpdateOptions:
    """What the user asked for.

    Attributes:
        yes: Apply every archive without a question.
        list_only: Only show the state, change nothing.
        release_state: ``--resume`` or ``--abandon`` for an interrupted release, else empty.
    """

    yes: bool = False
    list_only: bool = False
    release_state: str = ""


@dataclass(frozen=True)
class UpdateTools:
    """Collaborators of the update besides the release context.

    Attributes:
        finder: Finder of archives in the download folder.
        script: ``tools/release.sh`` of the clone.
        confirm: The question per archive.
        lock: Lock held for the whole update.
        own_version: Version of the running program (fallback for the installed one).
        repo_url: Repository URL that replaces the clone's ``origin`` (``SCANBENCH_REPO``,
            as in ``install.sh``); empty for none.
    """

    finder: ArchiveFinder
    script: ReleaseScript
    confirm: Confirm
    lock: AbstractContextManager[object]
    own_version: Version
    repo_url: str = ""
    clock: Callable[[], float] = time.monotonic


@dataclass
class UnitResults:
    """Outcome of every archive of a run (dev-conventions rule 12, work in units).

    Attributes:
        done: Branches applied and released or merged.
        applied_before: Branches whose result was already on ``origin``.
        skipped: Branches the user did not want.
        failed: Branches whose run stopped.
        started: Clock value at the start of the run.
    """

    done: list[str] = field(default_factory=list)
    applied_before: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    started: float = 0.0

    def line(self, now: float) -> str:
        """Return the result line of the run.

        Args:
            now: Current clock value.

        Returns:
            E.g. ``Result: 1 done, 1 applied before, 0 skipped, 0 failed - 05:12 total``.
        """
        return (f"Result: {len(self.done)} done, {len(self.applied_before)} applied before, "
                f"{len(self.skipped)} skipped, {len(self.failed)} failed - {minutes(now - self.started)} total")


def minutes(seconds: float) -> str:
    """Format a duration as ``mm:ss``.

    Args:
        seconds: Duration.

    Returns:
        E.g. ``05:12``.
    """
    whole = int(seconds)
    return f"{whole // 60:02d}:{whole % 60:02d}"


class UpdateService:
    """Run the two steps and print a result, also on failure."""

    def __init__(self, ctx: ReleaseContext, tools: UpdateTools, options: UpdateOptions) -> None:
        """Store the collaborators.

        Args:
            ctx: Shared release collaborators.
            tools: Finder, release script, question, lock and own version.
            options: Command line options.
        """
        self._ctx = ctx
        self._tools = tools
        self._options = options
        self._in_release = False
        self.results = UnitResults()

    @property
    def _clone(self) -> bool:
        """Whether the maintainer's clone with the release script is there.

        Returns:
            True if step 2 is possible.
        """
        return self._ctx.git.is_clone() and self._tools.script.exists()

    def _step1(self) -> Version:
        """Install a newer release of the repository if there is one.

        Returns:
            The installed release afterwards.
        """
        ctx, progress = self._ctx, self._ctx.progress
        url = self._tools.repo_url or (ctx.git.work.remote_url() if ctx.git.is_clone() else "") or DEFAULT_URL
        progress.step("newer release?")
        installed = ctx.installer.active_version() or self._tools.own_version
        progress.info(f"installed release: {installed}   (repository: {url})")
        try:
            newest = ctx.versions.released_version(url)
        except UpdateError:
            progress.info("newest release:    unknown (repository not reachable) - step 1 skipped")
            return installed
        if newest is None or newest <= installed:
            progress.info(f"newest release:    {newest or 'unknown'} - nothing to install")
            return installed
        progress.info(f"newest release:    {newest} - newer")
        if self._options.list_only:
            return installed
        if not ctx.git.is_clone():
            progress.info(f"install it with: bash install.sh {newest.tag} (install.sh of the repository)")
            return installed
        progress.step(f"install {newest.tag}")
        ctx.installer.install(newest)
        progress.info("running scanbench windows switch at their next idle moment")
        return newest

    def _show(self, pending: list[PatchArchive], installed: Version) -> None:
        """List pending, stale and refused downloads.

        Args:
            pending: Archives to apply, oldest first.
            installed: Installed release.
        """
        progress, finder = self._ctx.progress, self._tools.finder
        # the summary line is read by the progress bar of the update dialog
        progress.info("pending: " + (", ".join(a.branch for a in pending) or "none"))
        if pending:
            progress.info(f"Applying {len(pending)} patch archive(s) from {finder.folder}, oldest first:")
        for number, archive in enumerate(pending, 1):
            progress.info(f"  {number}. {archive.branch:<36} {archive.path.name}")
        for path in finder.stale(installed):
            progress.info(f"  stale    {path.name}")
        for path in finder.refused(installed):
            progress.info(f"  refused  {path.name} (format of scanbench 0.3 - apply it with that release)")

    def _file_away(self, path: Path, name: str | None = None) -> None:
        """Move a download into the releases folder.

        Args:
            path: The download.
            name: Name in the releases folder; default its own.
        """
        target = ArchiveFinder.file_away(path, self._ctx.paths.release.archive_store, name)
        self._ctx.progress.info(f"moved {path.name} -> {target}")

    def _guard_base(self, info: PatchInfo) -> None:
        """Stop unless the base branch is exactly the state the patches were built on.

        Args:
            info: The archive's information.

        Raises:
            UpdateError: If the base or a guarded file differs.
        """
        git = self._ctx.git
        git.fast_forward(info.base)
        if info.base_tree and git.work.tree(info.base) != info.base_tree:
            raise UpdateError(f"STOP: {info.base} differs from the base of the patch (tree {info.base_tree})")
        for guard in info.blobs:
            if git.work.blob(info.base, guard.path) != guard.before:
                raise UpdateError(f"STOP: {guard.path} on {info.base} differs from the base of the patch")
        if git.refs.has_branch(info.branch):
            raise UpdateError(f"STOP: branch {info.branch} exists already - delete it: "
                              f"git branch -D {info.branch}")

    def _apply(self, info: PatchInfo, patches: list[Path]) -> None:
        """Create the branch, apply the patches and check the result.

        Args:
            info: The archive's information.
            patches: Patch files in order.

        Raises:
            UpdateError: If the patches do not apply or the result differs.
        """
        git = self._ctx.git
        git.switch(info.branch, start=info.base)
        try:
            git.apply(patches)
        except UpdateError as exc:
            git.switch(info.base)
            git.delete_branch(info.branch)
            raise UpdateError(f"STOP: the patches do not apply onto {info.base}; nothing changed") from exc
        if info.tree and git.work.tree("HEAD") != info.tree:
            raise UpdateError(f"STOP: result differs from the patch (tree {info.tree}) - check {info.branch}")
        for guard in info.blobs:
            if git.work.blob("HEAD", guard.path) != guard.after:
                raise UpdateError(f"STOP: {guard.path} after the patch differs - check {info.branch}")

    def _release(self, info: PatchInfo) -> None:
        """Hand the applied branch over to ``tools/release.sh``.

        Args:
            info: The archive's information.
        """
        self._in_release = True
        if info.releases:
            self._ctx.progress.step(f"{info.branch}: tools/release.sh {info.release}")
            self._tools.script.run(info.release, "-m", info.message, "--yes")
        else:
            self._ctx.progress.step(f"{info.branch}: tools/release.sh --merge-only")
            self._tools.script.run("--merge-only", "--yes")
        self._in_release = False

    def _one(self, archive: PatchArchive, number: int, total: int) -> bool:
        """Apply and release one archive and end it with one result line.

        Args:
            archive: The archive.
            number: Its number in the run.
            total: Number of archives of the run.

        Returns:
            True if the archive ended in a release (then the run stops).

        Raises:
            UpdateError: If a guard, ``git am`` or ``tools/release.sh`` fails.
        """
        ctx, results, begin = self._ctx, self.results, self._tools.clock()
        try:
            with tempfile.TemporaryDirectory(prefix="scanbench-patch.") as tmp:
                info, patches = ArchiveFinder.unpack(archive, Path(tmp))
                ctx.progress.step(f"Archive {number}/{total}  {archive.branch} from {info.base}, "
                                  f"release: {info.release}")
                ctx.progress.info(info.message)
                ctx.git.fetch()
                if info.tree and ctx.git.work.has_tree_in_history(f"origin/{info.base}", info.tree):
                    self._file_away(archive.path, archive.stored_name)
                    ctx.progress.info(f"done: already applied: {info.branch} (filed away, no question)")
                    results.applied_before.append(info.branch)
                    return False
                question = f"apply and publish as {info.release}" if info.releases else \
                    f"merge into {info.base} (no release)"
                if not self._options.yes and not self._tools.confirm(f"{info.branch} {question}? [y/N] "):
                    ctx.progress.info(f"skipped: {info.branch} (answered no; the archive stays)")
                    results.skipped.append(info.branch)
                    return False
                self._guard_base(info)
                self._apply(info, patches)
            self._release(info)
        except UpdateError as exc:
            ctx.progress.info(f"failed: {archive.branch}: {exc} - {minutes(self._tools.clock() - begin)}")
            results.failed.append(archive.branch)
            raise
        self._file_away(archive.path, archive.stored_name)
        outcome = f"released as {info.release}" if info.releases else f"merged into {info.base}"
        ctx.progress.info(f"done: {info.branch} {outcome} - {minutes(self._tools.clock() - begin)}")
        results.done.append(info.branch)
        return info.releases

    def _step2(self, installed: Version) -> None:
        """Apply the archives of the download folder.

        Args:
            installed: Installed release (decides which old archives are stale).

        Raises:
            UpdateError: If the clone has uncommitted changes.
        """
        ctx, finder = self._ctx, self._tools.finder
        pending = finder.pending()
        self._show(pending, installed)
        if self._options.list_only:
            return
        if pending and not self._clone:
            ctx.progress.info(f"patch archives need the clone with tools/release.sh ({ctx.git.root}, "
                              f"or --clone DIR) - skipped")
            return
        if pending:
            ctx.git.work.abort_am()
            if not ctx.git.work.is_clean():
                raise UpdateError(f"uncommitted changes in {ctx.git.root}")
        for number, archive in enumerate(pending, 1):
            if self._one(archive, number, len(pending)):
                if number < len(pending):
                    ctx.progress.info("further archives: run 'scanbench update' again")
                break
        for path in finder.stale(installed):
            self._file_away(path)

    def _release_state(self) -> None:
        """Continue or undo an interrupted release (``tools/release.sh --resume/--abandon``).

        Raises:
            UpdateError: If there is no clone with the release script.
        """
        option = self._options.release_state
        if not self._clone:
            raise UpdateError(f"{option} needs the clone with tools/release.sh ({self._ctx.git.root})")
        self._ctx.progress.step(f"tools/release.sh {option}")
        self._tools.script.run(option)

    def _result(self) -> str:
        """Return the closing sentence.

        Returns:
            What was applied, applied before, or nothing.
        """
        results = self.results
        parts = [results.line(self._tools.clock())]
        parts.append(f"applied: {', '.join(results.done)}" if results.done else "no patch applied")
        if results.applied_before:
            parts.append(f"applied before: {', '.join(results.applied_before)}")
        return "; ".join(parts)

    def run(self) -> int:
        """Execute the update and print the result, also on failure.

        Returns:
            0 on success, 1 on failure.
        """
        progress = self._ctx.progress
        progress.header("scanbench update")
        self.results.started = self._tools.clock()
        try:
            with self._tools.lock:
                if self._options.release_state:
                    self._release_state()
                    if self._options.release_state == "--abandon":
                        progress.summary("DONE: interrupted release abandoned")
                        return 0
                self._step2(self._step1())
        except UpdateError as exc:
            progress.summary(f"FAILED: {exc}; {self.results.line(self._tools.clock())}")
            if self._in_release:
                progress.info("the archive stays in the download folder; after a fix outside the code: "
                              "scanbench update --resume; to undo the local release: scanbench update --abandon")
            return 1
        progress.summary(f"DONE: {self._result()}")
        return 0
