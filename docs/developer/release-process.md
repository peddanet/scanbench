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
noreply identity, runs `tools/check.sh`, and delivers `git format-patch`
output as `scanbench-X.Y.Z-patch-N.tar.gz`, always based on the newest
release; N counts the deliveries of one version (1, 2, …), so a corrected
delivery has its own name. (Up to 0.2.4 the name had no N; the update of
0.2.3 and older does not recognise N.) It never pushes.

From 0.3.0 on the archive is built with `tools/make_patch_archive.py`
(normal user, in the repository):

~~~bash
python3 tools/make_patch_archive.py <commit of the previous delivery> <out dir> --build 1
~~~

It writes the patches of `<base>..HEAD` and a file `BASE` with the version of
the base commit. A cumulative delivery (for a user who skipped one) is the
same command with an older base.

The maintainer turns delivered archives into releases with
`scanbench update` (terminal) or the menu **scanbench > Update ...**. The
steps per version are listed in the user documentation,
[user guide, section 8.3](../user/README.md#83-maintainer-release-delivered-patches).
Deliveries go through the hotfix path even for small additions; strictly by
Semantic Versioning some of them are minor increments. This is a deliberate
simplification for a single maintainer.

| Design point | Implementation |
|---|---|
| order | archives are applied strictly in ascending version order; the list is printed first |
| chain | `ArchiveFinder.base` reads `BASE`; `UpdateService._check_chain` requires every archive to follow its named base (the released version or the archive before it) and stops before any change otherwise; archives without `BASE` are not checked |
| choice per version | highest delivery number N, then newest browser copy (`ArchiveFinder.newest_per_version`) |
| corrected delivery | the SHA-256 of the applied archive is stored in the clone's git configuration (`scanbench.hotfix-X-Y-Z`); a local `hotfix/X.Y.Z` built from another archive is deleted and rebuilt, one already on `origin` stops the update |
| tidy download folder | `ArchiveFinder.obsolete`: archives of released versions and older deliveries or copies go to the archive store at the start and the end of each run |
| local gates | run in `<clone>/.venv`, created and refreshed by the update; the push afterwards skips the pre-push hook because the same commit was just checked |
| resumable | each step checks the state first (version on `origin/main`, existing tag, open pull request, merged state) |
| network | reading `git` and `gh` calls are retried 5 times, 10 s apart |
| parallel runs | prevented by an exclusive lock on `~/.local/state/scanbench/update.lock` |
| after the update | newest release installed into its own venv, link switched, archives moved to `<release dir>/releases` |

The patch delivery described here is the flow of 0.3 (`BASE`, hotfix per delivery). It is replaced by the
two-step update of dev-conventions v23 (`patch.info`, `tools/release.sh`, `--resume`/`--abandon`) in a following change.

## First publication: `scanbench publish`

Once, on a fresh clone with the first patch series applied: gates, `gh repo
create`, push `main` and `develop`, merge commits only, first CI run on
`develop` (registers the checks `gates (3.12)` and `gates (3.14)`), branch protection, tag on `main`,
installation. Manual equivalent: [CI, branch protection](ci.md#branch-protection).
