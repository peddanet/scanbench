# Quality gates

Back to: [Developer documentation](README.md) · [Documentation home](../README.md)

`tools/check.sh` is the only definition of the gates. The pre-push hook and
the CI call the same script, so a green local run predicts a green CI run.
The script is `templates/check.sh` of the dev-conventions bundle v23 with the
project parts filled in; the console look comes from the shared library
`tools/output.sh`, the same in every project of the author.

## The seven gates

| Stage | Gate | Tool | Pass condition | Configured in |
|---|---|---|---|---|
| 1 | privacy | `tools/privacy_scan.py` (rules as in mediatools) | no deny-list term (whole words) in tracked files, paths, PDF text, commit messages, tag annotations, identities; every author, committer and tagger uses a no-reply address or is allow-listed | local deny and allow list (below) |
| 2 | shell | shellcheck | no finding in `install.sh`, `tools/*.sh`, `.githooks/pre-push` | per-line `# shellcheck disable=SCxxxx  # <reason>` only |
| 3 | format | pycodestyle | PEP 8, 120 columns | `tools/check.sh` (pycodestyle reads no `pyproject.toml`) |
| 4 | lint | pylint + docparams + mccabe | score 10.00/10 for `src`, `tests`, `tools`, 120 columns; the byte-identical bundle files are not linted here | `[tool.pylint.*]` |
| 5 | types | mypy | `--strict`, no error | `[tool.mypy]` |
| 6 | security | bandit | no finding (B404, B603 skipped: argument lists, no shell) | `[tool.bandit]` |
| 7 | tests | pytest + pytest-cov + pytest-qt | all pass; branch coverage >= 90 %, precision 2; `ResourceWarning` is an error; parallel with pytest-xdist | `[tool.pytest.ini_options]`, `[tool.coverage.*]` |

shellcheck is a system package (`sudo` because apt writes below `/usr`):

~~~bash
sudo apt install shellcheck
~~~

## Tests never touch the real desktop

`tests/conftest.py` isolates every test run before the first test starts:

* Qt renders with the `offscreen` platform (forced, not only a default), so
  neither a display nor Xvfb is needed.
* `WAYLAND_DISPLAY` names a socket that does not exist; `DISPLAY` and
  `DBUS_SESSION_BUS_ADDRESS` are removed. Nothing can reach the running
  desktop or session bus.
* `HOME`, `XDG_CONFIG_HOME`, `XDG_DATA_HOME`, `XDG_STATE_HOME`,
  `XDG_CACHE_HOME`, `XDG_DOWNLOAD_DIR` and `XDG_RUNTIME_DIR` point into one
  temporary folder, removed when the run ends. Settings, logs, launcher
  entries and `~/Downloads` of the developer stay untouched.
* The developer's own `SCANBENCH_*` variables are removed.

Every wait for a child process has a time limit: `tests/child_wait.py`
(`finish`) kills a child that does not end in time and fails the test with
the child's last output; `subprocess.run` calls pass `timeout`; Qt waits
(`qtbot.waitSignal`, `waitUntil`) pass `timeout`. `tests/unit/test_isolation.py`
checks the isolation itself.

## Running

~~~bash
tools/check.sh                    # all gates
tools/check.sh --fast             # skip the tests while editing
tools/check.sh --only lint        # one gate (never cached)
CHECK_FULL=1 tools/check.sh       # run every gate, ignore the cache
TEST_WORKERS=1 tools/check.sh     # tests serial
NO_COLOR=1 tools/check.sh         # plain text
~~~

Normal user. The script activates the project's `.venv` itself if no venv is
active (and says so); instructions therefore do not start with
`source .venv/bin/activate`. It writes only `.git/checked-gates` below the
repository. A failing gate shows the last 30 lines of its output; there is no
log folder and no JSON report any more (`--full`, `--json` and `.gates/` of
0.3 are gone).

## Each gate once per tree

Every passed gate is noted in `.git/checked-gates` with a key: the tree of
the working copy (uncommitted and untracked files included, `.gitignore`
honoured), the Python version, a hash of the installed packages and the gate.
The next run skips a gate whose key is known:

~~~text
  – SKIP  format  passed before for this tree
~~~

So a stopped or failed run continues at the first gate not passed; any change
of the code is a new tree and runs all gates again. `privacy` and `shell`
always run (the privacy scan also reads commit messages and tags, which
change without the tree). `CHECK_FULL=1` runs all gates; CI (`CI=true`) and
`--only` never use the cache. Until 0.3 a whole tree was cached in
`.git/checked-trees`; that file is no longer read and can be deleted.

## Parallel tests

The tests run with pytest-xdist (`-n N --dist loadscope`, one module per
worker). The number of workers comes from `TEST_WORKERS` (also
`CHECK_WORKERS`), else from the answer files below, else `free`:

| Value | Workers |
|---|---|
| `free` (default) | threads of the machine minus the rounded 1-minute load, at least 1 - other work keeps its share |
| `all` | all threads |
| a number | that many; `1` = serial |
| `ask` | ask in a terminal |

CI uses all threads of the runner. Without pytest-xdist the tests run serial
with a note. Tests that wait for the GUI or a child process wait for a
condition with a time limit, never for a fixed time; `tests/gui_helpers.idle`
waits until the background jobs and their result callbacks are done.

## Answers given in advance

`tools/answers.sh` reads the answers of `tools/check.sh` and
`tools/release.sh` from `~/.config/dev-conventions/release.conf`, then
`~/.config/scanbench/release.conf` (sample `examples/release.conf.sample`;
keys `RELEASE_NOW`, `MERGE_ONLY`, `PUBLISH`, `INSTALL`, `TEST_WORKERS`). The
files are read, never executed; a wrong key or value stops with exit status 2
and names file and line. Every run prints the answers it uses at its start.

## Shared files of the dev-conventions bundle

`tools/output.sh`, `tools/answers.sh`, `tools/same-code.sh`,
`tools/review.sh`, `tools/release.sh`, `tools/pytest_progress.py`,
`tools/bundle_tests.py`, `tests/test_release_tools.py`, `tests/test_review.py`
and `examples/release.conf.sample` are byte-identical copies of bundle v23 (unchanged in v24) and
are never edited here. `tools/bundle.sha256` lists them; while all match, the
plugin `bundle_tests` skips their tests (`CHECK_BUNDLE_TESTS=1` runs them).
Check by hand:

~~~bash
sha256sum -c tools/bundle.sha256
~~~

Review a branch with `tools/review.sh develop feature/<name>` (Beyond Compare
on real files instead of `git difftool`).

## Output

One block per run: a numbered stage per gate, one result line with a fact
and the duration, a progress bar for the tests, and a result block. Real
output of a run on Python 3.13 (coverage table shortened):

~~~text
══ Quality gates ═══════════════════════════════════════════════════════

▶ [1/7] privacy tools/privacy_scan.py · files, paths, history
  ✔ PASS  privacy scan: 6 term(s), 0 allowed phrase(s) 0 s

▶ [2/7] shell shellcheck
  ✔ PASS  8 scripts, no finding                        2 s

▶ [3/7] format pycodestyle · max line 120
  ✔ PASS  no finding                                   1 s

▶ [4/7] lint pylint · 10.00/10, max line 120
  ✔ PASS  Your code has been rated at 10.00/10 (previo 25 s

▶ [5/7] types mypy --strict
  ✔ PASS  Success: no issues found in 164 source files 0 s

▶ [6/7] security bandit
  ✔ PASS  no finding                                   1 s

▶ [7/7] tests pytest + coverage · branch ≥ 90 %
  tests: 2 worker(s) - TEST_WORKERS=2 (TEST_WORKERS); 1 of 2 threads free (load 0.62)

  ███████████████░░░░░░░░░░░░░░░  50 %  155/309   11.5 s  tests/unit/test_frame_edit.py
  ██████████████████████████████ 100 %  309/309   19.7 s  tests/unit/test_isolation.py

  Slowest tests:
    3.41 s  tests/gui/test_gui.py::test_run_gui_helper
  ...
TOTAL                                                5208     69    930     58  97.80%
Required test coverage of 90.0% reached. Total coverage: 97.80%
260 passed, 49 skipped in 20.71s
  ✔ PASS  260 passed, 49 skipped in 20.71s             21 s

══ Result ══════════════════════════════════════════════════════════════
  DONE  7 passed, 0 skipped  50 s
~~~

Colours are used in a terminal or with `FORCE_COLOR`, never with `NO_COLOR`.
The update dialog of the GUI reads the stage and result lines to show its
progress.

## Privacy gate: deny list and allow list

The scan follows the same rules as `tools/privacy_scan.py` of mediatools, so
one set of lists serves both projects. Both lists live outside the
repository - a list of the protected terms would itself reveal what it
protects. One entry per line, `#` starts a comment. Samples with invented
content: `examples/privacy/`.

| List | Location, first match wins | Content |
|---|---|---|
| deny list | `$SCANBENCH_PRIVACY_DENY`; `$XDG_CONFIG_HOME/scanbench/privacy/denylist.txt` (default `~/.config/scanbench/privacy/`); still read with a hint to rename: `~/.config/scanbench/privacy/deny.txt` | forbidden terms, at least 3 characters: real name, host names, user names, IP addresses, private e-mail addresses, album and folder names |
| allow list | `$SCANBENCH_PRIVACY_ALLOW`; else `allowlist.txt` next to the deny list | allowed phrases in which a term is permitted (the term `level` inside `sea level`); an e-mail address alone on its line is accepted as identity |

Matching rules:

* Case is ignored; a term matches whole words only (`cat` does not match
  `concatenate`). Terms shorter than 3 characters are ignored.
* Allowed phrases are blanked out before the search. A phrase needs a word
  boundary only where it begins or ends with a letter or digit, so
  `top-level` does not cover `stop-level`, while `key=` may be followed by
  anything.
* Identities: every author, committer and tagger of the whole history must
  use a no-reply address (`*@users.noreply.github.com`, `noreply@github.com`,
  `noreply@anthropic.com`) or stand alone on a line of the allow list.
  Findings name the commit or tag and show the address masked
  (`p***@g***.com`). A no-reply address and a name equal to its login are
  not searched for terms; any other name is.
* Binary files are skipped; PDF text is extracted with `pdftotext` (package
  `poppler-utils`), otherwise the PDF is reported as not scanned.

Create both lists from the samples (normal user; `cp --update=none` never
overwrites an existing list - unlike `cp -n` it neither warns nor fails with
coreutils 9.2 and later; `chmod 600` makes them readable for you only), then
replace the invented entries by your own:

~~~bash
mkdir -p ~/.config/scanbench/privacy && \
cp --update=none examples/privacy/denylist.sample.txt ~/.config/scanbench/privacy/denylist.txt && \
cp --update=none examples/privacy/allowlist.sample.txt ~/.config/scanbench/privacy/allowlist.txt && \
chmod 600 ~/.config/scanbench/privacy/denylist.txt ~/.config/scanbench/privacy/allowlist.txt
~~~

The gate never passes silently: without terms it **fails** with exit status
2. Only in CI (`CI=true`), where no private list exists, it is skipped with a
notice.

## Pre-push hook

Activate once per clone (normal user, writes `.git/config` only):

~~~bash
git config core.hooksPath .githooks
~~~

The hook runs `tools/check.sh` when a branch is pushed; tag-only pushes and
branch deletions run nothing. `git push --no-verify` bypasses it in an
emergency; the CI still enforces the gates.
