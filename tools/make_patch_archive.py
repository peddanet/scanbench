#!/usr/bin/env python3
"""Build a patch archive ``scanbench-<kind>-<name>.tar.gz`` for ``scanbench update``.

Usage (normal user, in the repository, on the finished branch)::

    python3 tools/make_patch_archive.py BASE OUT_DIR --release PART --message TEXT

The archive holds the patches ``origin/BASE..HEAD`` (``git format-patch``) in a
folder ``scanbench-<kind>-<name>/`` together with ``patch.info``: branch (the
current branch), base, ``base_tree`` (tree of ``origin/BASE``), ``tree`` (tree
of ``HEAD``), release part and message (dev-conventions, patch archives).
"""

import argparse
import subprocess  # nosec B404 - runs git with fixed arguments
import sys
import tarfile
import tempfile
from pathlib import Path

PARTS = ("patch", "minor", "major", "none")
"""Values of ``release=``."""


def _git(*args: str) -> str:
    """Run git and return its output without the final newline.

    Args:
        *args: Git arguments.

    Returns:
        Standard output.
    """
    return subprocess.run(["git", *args], check=True, capture_output=True,  # nosec B603 B607
                          text=True).stdout.strip()


def build(base: str, out_dir: Path, release: str, message: str) -> Path:
    """Write the archive.

    Args:
        base: Branch the patches are built on, ``develop`` or ``main``.
        out_dir: Target folder.
        release: ``patch``, ``minor``, ``major`` or ``none``.
        message: Release message.

    Returns:
        The archive path.

    Raises:
        ValueError: If the current branch is no ``feature/`` or ``hotfix/`` branch.
    """
    branch = _git("branch", "--show-current")
    kind, _, name = branch.partition("/")
    if kind not in ("feature", "hotfix") or not name or "/" in name:
        raise ValueError(f"current branch {branch!r} is no feature/<name> or hotfix/<name>")
    folder_name = f"scanbench-{kind}-{name}"
    info = {"branch": branch, "base": base, "base_tree": _git("rev-parse", f"origin/{base}^{{tree}}"),
            "tree": _git("rev-parse", "HEAD^{tree}"), "release": release, "message": message}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / folder_name
        folder.mkdir()
        _git("format-patch", "-q", f"origin/{base}..HEAD", "-o", str(folder))
        (folder / "patch.info").write_text("".join(f"{k}={v}\n" for k, v in info.items()), encoding="utf-8")
        target = out_dir / f"{folder_name}.tar.gz"
        with tarfile.open(target, "w:gz") as tar:
            tar.add(folder, arcname=folder_name)
    return target


def main(argv: list[str] | None = None) -> int:
    """Parse the arguments and build the archive.

    Args:
        argv: Arguments without the program name; default ``sys.argv[1:]``.

    Returns:
        Exit status.
    """
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("base", choices=("develop", "main"), help="branch the patches are built on")
    parser.add_argument("out_dir", type=Path, help="folder for the archive")
    parser.add_argument("--release", choices=PARTS, required=True, help="version part to release, or none")
    parser.add_argument("--message", required=True, help="release message")
    args = parser.parse_args(argv)
    try:
        print(build(args.base, args.out_dir, args.release, args.message))
    except ValueError as exc:
        print(f"make_patch_archive: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
