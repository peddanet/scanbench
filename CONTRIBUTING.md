# Contributing to scanbench

Back to: [README](README.md) · [Developer documentation](docs/developer/README.md)

1. **Branches:** git-flow without release branches. Work on `feature/<name>`
   from `develop`, urgent fixes on `hotfix/<name>` from `main`; `main` and
   `develop` change only through `tools/release.sh` (section below).
   Details: [release process](docs/developer/release-process.md).
2. **Gates:** activate the pre-push hook once per clone and keep all seven
   gates green: [quality gates](docs/developer/quality-gates.md).
3. **Code:** follow the [coding standard](docs/developer/coding-standard.md):
   one class per module, Google-style docstrings, type hints, limits enforced
   by pylint.
4. **Documentation:** every change that users or developers notice updates the
   documentation in the same pull request, following the
   [documentation guide](docs/developer/documentation-guide.md).
5. **Changelog:** add a line under `## [Unreleased]` in `CHANGELOG.md`.
6. **Privacy:** no real device addresses, host names, user names or album
   names in code, documentation or commit messages; such values live in local
   configuration files.

## Local files of a developer

A fresh clone is enough to develop, test, release and install scanbench.
Files that hold private or machine-specific data live outside the clone and
never in the repository; each has a sample with invented content in
[`examples/`](examples/). Where the folders `.config`, `.local/state`,
`.local/share` and `.cache` come from (XDG layout):
[user guide, sections 2.3 and 3](docs/user/README.md#23-where-the-installation-goes).

| Path on the machine | Written by | Sample in the repository | Needed for |
|---|---|---|---|
| `~/.config/scanbench/privacy/denylist.txt` | you (mode 600) | `examples/privacy/denylist.sample.txt` | gate `privacy`: terms that must never appear |
| `~/.config/scanbench/privacy/allowlist.txt` | you (mode 600) | `examples/privacy/allowlist.sample.txt` | gate `privacy`: allowed phrases, accepted non-no-reply addresses |
| `~/.config/scanbench/settings.toml` | scanbench (Settings, "Save as default") | `examples/settings.toml.sample` | saved defaults of all options |
| `~/.config/scanbench/presets/<tab>-<name>.toml` | scanbench ("Save as preset") | `examples/presets/photos-album-600-dpi-png.toml.sample` | named presets per tab |
| `~/.cache/scanbench/devices.json` | scanbench | none (rebuilt on the next start) | scanners and their options |
| `~/.local/state/scanbench/logs/` | scanbench | none (log files) | troubleshooting |
| `~/.local/state/scanbench/update.lock` | `scanbench update` | none (empty lock file) | no two updates at the same time |
| `~/.local/share/scanbench/` | `install.sh`, `scanbench update` | none (installed releases, sessions, patch archives) | running the installed release |
| `~/.config/dev-conventions/release.conf`, `~/.config/scanbench/release.conf` | you (optional) | `examples/release.conf.sample` | answers given in advance to `tools/check.sh` and `tools/release.sh` |
| `.venv/` in the clone | you | none (ignored by git) | development venv |
| `.git/checked-gates`, `.git/release-state` in the clone | `tools/check.sh`, `tools/release.sh` | none (inside `.git`) | gate cache per tree; state of an interrupted release (`--resume`) |

The single-root layout of older releases (`SCANBENCH_HOME`) is gone; a new
release moves its files once (user guide, section 2.3). The privacy scan
still reads the older name `~/.config/scanbench/privacy/deny.txt`, with a
hint to rename it.

**Deviation from dev-conventions (v8 to v24), on purpose:** the conventions
install into one venv,
`~/.local/share/<tool>/venv/`. scanbench keeps one venv per release,
`~/.local/share/scanbench/venvs/X.Y.Z`, with `venv` as a link to the active
one. Reason: the GUI loads parts of its code only when needed; replacing the
files of the running release could mix two releases in one process. A new
release is installed next to the running one, the link is switched, and the
running GUI keeps its own files until it ends; the active and the previous
release are kept. Commands and the menu entry use the stable path
`~/.local/share/scanbench/venv/bin/scanbench`, so they work as the conventions expect.

Create the privacy lists once per machine (normal user; `cp --update=none`
never overwrites an existing list - unlike `cp -n` it neither warns nor fails
with coreutils 9.2 and later; `chmod 600` makes them readable for you only),
then replace the invented entries by your own:

~~~bash
mkdir -p ~/.config/scanbench/privacy && \
cp --update=none examples/privacy/denylist.sample.txt ~/.config/scanbench/privacy/denylist.txt && \
cp --update=none examples/privacy/allowlist.sample.txt ~/.config/scanbench/privacy/allowlist.txt && \
chmod 600 ~/.config/scanbench/privacy/denylist.txt ~/.config/scanbench/privacy/allowlist.txt
~~~

Images: the program icon is `src/scanbench/data/scanbench.svg` (package
data, installed by `scanbench install-desktop`); the GitHub social preview is
`docs/images/social-preview.png`, rendered from `social-preview.svg` with
`python3 tools/social_preview.py` and uploaded under the repository's
Settings > Social preview.

## Integrating and releasing (`tools/release.sh`)

All steps run as a normal user; `gh` acts with your GitHub login
(`gh auth login` once). `tools/release.sh` (GitHub variant of the
dev-conventions bundle, unchanged since v23) looks at the current branch and does what fits
it; the quality gates always run before anything is pushed, and nothing is
pushed or installed without a question.

| Current branch | What the script does |
|---|---|
| `feature/<name>` | rebase onto `develop`, then asks "Build the release now?": `y` merges into `develop` and releases at once, `n` runs the gates and offers to merge into `develop` only |
| `develop` | release of the collected features: asks the part (default minor) and the release message |
| `hotfix/<name>` | patch release into `main` and back into `develop` |
| `main` | refused |

A release computes the version from the newest tag on `main` and the part
(`patch` 1.1.2 -> 1.1.3, `minor` -> 1.2.0, `major` -> 2.0.0; never edit
`__version__` by hand), sets the CHANGELOG heading, runs the gates and
builds locally: merge into `main` with the message
`scanbench X.Y.Z: <release message>`, tag `vX.Y.Z` with the same annotation,
`develop` on the same commit. After one question it pushes that commit as a
branch, lets its pull request run the required checks once and pushes
exactly that commit to `main` and `develop` together with the tag
(`git push --atomic`, never forced); `tools/same-code.sh` confirms that
`main`, `develop` and the tag are bit-identical. Then it asks before
`./install.sh vX.Y.Z`.

### Branches and their transitions (dev-conventions v24)

| Transition | Method | Who |
|---|---|---|
| `feature/<name>` -> `develop` | rebase onto `develop`, then a merge commit (`--no-ff`) | the owner of the branch, through `tools/release.sh` |
| `develop` -> `main` (release) | merge commit with the subject `scanbench X.Y.Z: <message>`, tag on it | `tools/release.sh` |
| `main` -> `develop` after a release | fast-forward | `tools/release.sh` |
| `hotfix/<name>` -> `main` | merge commit | `tools/release.sh` |
| `main` -> `develop` after a hotfix | fast-forward if `develop` holds nothing new, else a merge commit | `tools/release.sh` |

- **One owner per feature branch.** A rebase rewrites the branch; two people
  on one feature branch would pull the ground from under each other.
- **Keep it current by rebase, never by merge:**
  `git fetch origin && git rebase origin/develop` while working and once more
  before the pull request. `develop` is never merged into a feature branch,
  also not with GitHub's "Update branch" button (only "Update with rebase").
- After a rebase push **your own feature branch** with
  `git push --force-with-lease` (it overwrites the branch on the server only
  if nobody else changed it meanwhile). `main` and `develop` are never pushed
  with force; the branch protection refuses it.
- `main` and `develop` are only fast-forwarded locally:
  `git switch develop && git pull --ff-only`. A `git pull` that merges, after
  a commit made by hand on `develop`, produces a **foxtrot merge**: the
  first-parent line of `develop` then runs through the local commit and
  `git log --first-parent`, `git revert -m 1` and `git bisect --first-parent`
  see a different history. Hence: no commits by hand on `main` or `develop`.

### Feature (normal case)

~~~bash
cd ~/Projects/scanbench
git switch develop && git pull --ff-only && git switch -c feature/<short-name>
# ... change code and tests, add a CHANGELOG line under [Unreleased] ...
tools/check.sh && git add -A && git commit -m "<what and why>"
tools/release.sh
~~~

Answer `n` to "Build the release now?" to collect further features on
`develop`; answer `y` to release at once. To release the collected features
later:

~~~bash
git switch develop && tools/release.sh
~~~

### Hotfix

A hotfix starts from `main`, so that it never ships unreleased features of
`develop`; the script refuses a hotfix branch that contains them.

~~~bash
git switch main && git pull --ff-only && git switch -c hotfix/<short-name>
# ... fix, test, CHANGELOG line under [Unreleased] ...
tools/check.sh && git add -A && git commit -m "Fix: <what>"
tools/release.sh -m "<release message>"
~~~

### Interrupted release

After the local build each step is noted in `.git/release-state`. If a step
fails (network, a red check that is not caused by the code), local `main`,
`develop` and the tag stay, and the script prints the two ways on:

~~~bash
tools/release.sh --resume     # continue at the failed step, same commit, no new CI run
tools/release.sh --abandon    # undo the local build (before publishing) or forget the state
~~~

`--resume` refuses when `origin` or the local branches moved. Red checks
because of the code: `--abandon`, fix, new run.

### Without questions

~~~bash
tools/release.sh minor -m "<release message>" --yes
~~~

`--yes` answers every question with yes (release, push, install) and needs
`-m`. Single answers can be given as options (`--publish=no`,
`--test-workers=all`, ...) or in an answer file (`examples/release.conf.sample`);
`tools/release.sh --help` lists all options.

### Which part?

| Part | The change ... |
|---|---|
| `patch` | corrects wrong behaviour; only tests, scripts or documentation |
| `minor` | adds something usable; everything that worked before still works |
| `major` | makes something that worked before stop working or behave differently |

The effect decides, not the place of the change; several rows: the highest.

### Review and comparison

`tools/review.sh <base> <branch>` shows a branch against its base in
Beyond Compare before it is released: both sides as real copies in folders
named after ref and commit. `tools/same-code.sh A B [C ...]` answers YES or
NO for any branches, tags or commits: equal tree hashes mean identical files,
even though the commit hashes of merges differ.

### Patches from outside

Patch archives delivered by Claude are applied with `scanbench update`; see
the [release process](docs/developer/release-process.md#patch-delivery-and-scanbench-update).
