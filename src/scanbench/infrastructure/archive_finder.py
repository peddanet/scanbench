"""Find delivered patch archives in the download folder and read them."""

import shutil
import tarfile
from pathlib import Path

from scanbench.domain.patch_archive import LegacyArchive, PatchArchive
from scanbench.domain.patch_info import PatchInfo
from scanbench.domain.update_error import UpdateError
from scanbench.domain.version import Version


class ArchiveFinder:
    """Select, unpack and file away the archives of an update."""

    def __init__(self, folder: Path) -> None:
        """Store the folder to search.

        Args:
            folder: Usually ``~/Downloads``.
        """
        self._folder = folder

    def _files(self) -> list[Path]:
        """Return the candidate files, oldest first.

        Returns:
            Files named ``scanbench-*.tar.gz``, by modification time.
        """
        if not self._folder.is_dir():
            return []
        found = [p for p in self._folder.glob("scanbench-*.tar.gz") if p.is_file()]
        return sorted(found, key=lambda p: (p.stat().st_mtime, p.name))

    def _archives(self) -> list[PatchArchive]:
        """Return every archive of the current format, oldest first.

        Returns:
            All archives with all browser copies.
        """
        return [a for a in map(PatchArchive.from_path, self._files()) if a is not None]

    def pending(self) -> list[PatchArchive]:
        """Return the newest copy of every archive, oldest first.

        Returns:
            One archive per branch, in the order they are applied.
        """
        newest: dict[str, PatchArchive] = {}
        for archive in self._archives():
            newest[archive.branch] = archive      # oldest first: the last one is the newest
        return sorted(newest.values(), key=lambda a: (a.path.stat().st_mtime, a.path.name))

    def stale(self, installed: Version | None) -> list[Path]:
        """Return downloads that are no longer needed.

        These are older copies of a pending archive and versioned archives of
        scanbench 0.3 and older whose version is installed already.

        Args:
            installed: Installed release, or None.

        Returns:
            Files to move into the releases folder.
        """
        keep = {a.path for a in self.pending()}
        old = [a.path for a in self._archives() if a.path not in keep]
        return old + [a.path for a in self._legacy() if installed is not None and a.version <= installed]

    def refused(self, installed: Version | None) -> list[Path]:
        """Return versioned archives of the old format for a release not installed yet.

        Args:
            installed: Installed release, or None.

        Returns:
            Files the update does not apply (old format).
        """
        return [a.path for a in self._legacy() if installed is None or a.version > installed]

    def _legacy(self) -> list[LegacyArchive]:
        """Return the versioned archives of scanbench 0.3 and older.

        Returns:
            Old archives, oldest first.
        """
        return [a for a in map(LegacyArchive.from_path, self._files()) if a is not None]

    @staticmethod
    def unpack(archive: PatchArchive, target: Path) -> tuple[PatchInfo, list[Path]]:
        """Unpack an archive and read its ``patch.info`` and patches.

        Args:
            archive: The archive.
            target: Empty directory to unpack into.

        Returns:
            The information and the patch files in order.

        Raises:
            UpdateError: If the archive is broken, has no ``patch.info`` or no patch,
                or names another branch than its file name.
        """
        try:
            with tarfile.open(archive.path, "r:gz") as tar:
                tar.extractall(target, filter="data")
        except (OSError, tarfile.TarError) as exc:
            raise UpdateError(f"{archive.path.name} cannot be unpacked: {exc}") from exc
        infos = sorted(target.rglob("patch.info"))
        if not infos:
            raise UpdateError(f"{archive.path.name} contains no patch.info")
        info = PatchInfo.parse(infos[0].read_text(encoding="utf-8"))
        if info.branch != archive.branch:
            raise UpdateError(f"patch.info names {info.branch}, the archive {archive.branch}")
        patches = sorted(infos[0].parent.glob("*.patch"))
        if not patches:
            raise UpdateError(f"{archive.path.name} contains no patch")
        return info, patches

    @staticmethod
    def file_away(path: Path, store: Path, name: str | None = None) -> Path:
        """Move a download into the releases folder; never overwrite, never delete.

        An older file of the same name is kept as ``<name>.~N~`` (like
        ``mv --backup=numbered``).

        Args:
            path: The download.
            store: The releases folder.
            name: File name in the store; default the name of ``path``.

        Returns:
            The new location.
        """
        store.mkdir(parents=True, exist_ok=True)
        target = store / (name or path.name)
        if target.exists():
            number = 1
            while (store / f"{target.name}.~{number}~").exists():
                number += 1
            target.rename(store / f"{target.name}.~{number}~")
        shutil.move(str(path), str(target))
        return target
