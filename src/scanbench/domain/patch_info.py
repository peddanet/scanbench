"""Contents of ``patch.info``: what a delivered patch archive is and where it fits."""

from dataclasses import dataclass

from scanbench.domain.update_error import UpdateError

PARTS = ("patch", "minor", "major", "none")
"""Values of ``release=``: the version part to release, or ``none`` (merge only)."""


@dataclass(frozen=True)
class BlobGuard:
    """One ``blob=`` line: a file and its blob hash before and after the patch.

    Attributes:
        path: File path in the repository.
        before: Blob hash on the base branch.
        after: Blob hash after the patches.
    """

    path: str
    before: str
    after: str


@dataclass(frozen=True)
class PatchInfo:
    """The keys of ``patch.info`` (dev-conventions, patch archives).

    Attributes:
        branch: Branch to create, ``feature/<name>`` or ``hotfix/<name>``.
        base: Branch the patches are built on, ``develop`` or ``main``.
        base_tree: Expected tree hash of the base branch; empty if not given.
        tree: Tree hash after the patches; empty if not given.
        release: ``patch``, ``minor``, ``major`` or ``none``.
        message: Release message.
        blobs: Per-file guards instead of (or in addition to) the trees.
    """

    branch: str
    base: str
    base_tree: str
    tree: str
    release: str
    message: str
    blobs: tuple[BlobGuard, ...] = ()

    @classmethod
    def parse(cls, text: str) -> "PatchInfo":
        """Read ``key=value`` lines; the first value of a key counts.

        Args:
            text: Contents of ``patch.info``.

        Returns:
            The parsed information.

        Raises:
            UpdateError: If a required key is missing or ``release`` is unknown.
        """
        values: dict[str, str] = {}
        blobs: list[BlobGuard] = []
        for line in text.splitlines():
            key, sep, value = line.partition("=")
            if not sep:
                continue
            if key == "blob":
                parts = value.split()
                if len(parts) != 3:
                    raise UpdateError(f"patch.info: blob line needs path, before, after: {line}")
                blobs.append(BlobGuard(*parts))
            else:
                values.setdefault(key, value.strip())
        for key in ("branch", "base", "release"):
            if not values.get(key):
                raise UpdateError(f"patch.info: '{key}=' is missing")
        if values["release"] not in PARTS:
            raise UpdateError(f"patch.info: release={values['release']} is not one of {', '.join(PARTS)}")
        return cls(values["branch"], values["base"], values.get("base_tree", ""),
                   values.get("tree", ""), values["release"], values.get("message", ""), tuple(blobs))

    @property
    def releases(self) -> bool:
        """Whether applying the archive ends in a release.

        Returns:
            False for ``release=none``.
        """
        return self.release != "none"
