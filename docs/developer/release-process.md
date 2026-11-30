# Release process

Back to: [Developer documentation](README.md) · [Documentation home](../README.md)

## Versions and changelog

* Semantic Versioning: `MAJOR.MINOR.PATCH`.
* The version exists once, in `src/scanbench/__init__.py`
  (`__version__ = "X.Y.Z"`); `pyproject.toml` reads it at build time.
* `CHANGELOG.md` follows Keep a Changelog; work in progress collects under
  `## [Unreleased]`.
* A release is an annotated tag `vX.Y.Z` on `main`. The CI job
  `release-check` fails if the tagged commit is not on `main` or the tag does
  not match `__version__`; `install.sh` refuses an installation whose
  reported version differs from the tag.

## Branches (git-flow)

| Branch | Purpose | From | Into |
|---|---|---|---|
| `main` | released states only, each tagged | -- | -- |
| `develop` | integration | `main` | `main` (release) |
| `feature/<name>` | one feature or fix | `develop` | `develop` (rebase, `--no-ff`) |
| `hotfix/<name>` | urgent fix of a release, always a patch | `main` | `main` and `develop` |

There are no release branches any more (until 0.3: `release/X.Y.Z` by
hand); `tools/release.sh` builds a release on `develop` or on the hotfix
branch and changes `main` and `develop` only through its checked push.
Merges keep all commits; squash and rebase merging are disabled on GitHub.

## Feature cycle and release

Done by `tools/release.sh`, described with all commands in
[CONTRIBUTING, Integrating and releasing](../../CONTRIBUTING.md#integrating-and-releasing-toolsreleasesh).
In short: one pull request per published commit runs the required checks
`gates (3.12)` and `gates (3.14)` once; that exact commit is pushed to
`main`/`develop` with the tag; the tag run only checks that the tag is on
`main` and equals `__version__`.

## Patch delivery and `scanbench update`

The assistant works in its own clone, commits with the author's GitHub
noreply identity, runs `tools/check.sh` on Python 3.12, 3.13 and 3.14, and
delivers one archive per branch, built on the current `develop` (feature) or
`main` (hotfix). It never pushes. The archive is built with
`tools/make_patch_archive.py` (normal user, in the repository, on the finished
branch):

~~~bash
python3 tools/make_patch_archive.py develop ~/Downloads --release minor --message "<release message>"
~~~

It writes `scanbench-<kind>-<name>.tar.gz` with the patches
`origin/<base>..HEAD` and `patch.info`:

| Key | Meaning |
|---|---|
| `branch` | `feature/<name>` or `hotfix/<name>`; must match the file name |
| `base` | `develop` or `main` |
| `base_tree` | tree of `origin/<base>` the patches were built on |
| `tree` | tree after the patches; also marks an archive as applied before |
| `release` | `patch`, `minor`, `major`, or `none` (merge only) |
| `message` | release message |
| `blob` (optional, repeatable) | `path before after`: blob hashes of one file, for archives without trees |

`scanbench update` (`application/update_service.py`) follows the two steps of
dev-conventions (chapter "Update command"; reference
`reference/mediatools-apply-release.sh` of the bundle):

| Design point | Implementation |
|---|---|
| step 1 | `GitVersions.released_version(url)` (`git ls-remote`) against the active release; newer: `ReleaseInstaller.install` (`install.sh` of the clone); unreachable: skipped with a note |
| order | `ArchiveFinder.pending`: newest copy per branch, oldest first by modification time; the run ends after the first archive that releases |
| applied before | `GitWorkTree.has_tree_in_history("origin/<base>", tree)`: no question, no guard, moved |
| guards | `fast_forward(base)`, `base_tree` and `blob` before; `tree` and `blob` after; an existing branch stops |
| release | `ReleaseScript.run`: `tools/release.sh <part> -m <message> --yes`, or `--merge-only --yes`; `--resume` and `--abandon` are passed on |
| tidy download folder | `ArchiveFinder.file_away`: used archives, older copies and installed 0.3 archives go to `<release dir>/releases`; an existing name is kept as `<name>.~N~` (like `mv --backup=numbered`) |
| output (work in units, v24) | numbered list before the work, `Archive n/N` before each archive, one line `done:` / `skipped:` / `failed:` with the duration after it, `Result: … done, … applied before, … skipped, … failed - mm:ss total` at the end (`UnitResults`) |
| parallel runs | prevented by an exclusive lock on `~/.local/state/scanbench/update.lock` |
| network | reading `git` calls are retried 5 times, 10 s apart |

Deviations from the reference script, on purpose: the update is part of the
Python package (tested with real repositories in
`tests/unit/test_update_service.py`) instead of a shell script; stale
downloads are moved to the releases folder instead of deleted (owner's rule:
move, never delete); without a clone step 1 names the `install.sh` command
instead of installing with pip, because every release lives in its own venv.

## First publication: `scanbench publish`

Once, on a fresh clone with the first patch series applied: gates, `gh repo
create`, push `main` and `develop`, merge commits only, first CI run on
`develop` (registers the checks `gates (3.12)` and `gates (3.14)`), branch protection, tag on `main`,
installation. Manual equivalent: [CI, branch protection](ci.md#branch-protection).
