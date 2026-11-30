"""Tests of the progress read from the update output."""

from scanbench.ui.update_progress import UpdateProgress

OUTPUT = """==== scanbench update ====
-- [1] read release state from GitHub
       released: 0.2.4; active here: 0.2.4
       pending: 0.2.5
-- [2] 0.2.5: branch hotfix/0.2.5 from main, apply patches
-- [3] 0.2.5: quality gates (local)
\x1b[1m\x1b[36m══ Quality gates ═══════\x1b[0m

▶ [1/7] privacy tools/privacy_scan.py · files, paths, history
  ✔ PASS  privacy scan: 3 term(s), 0 finding(s)      0 s

▶ [2/7] shell shellcheck
  ✔ PASS  6 scripts, no finding                      0 s

▶ [3/7] format pycodestyle · max line 120
  \x1b[33m\x1b[1m– SKIP\x1b[0m  format                passed before for this tree
  ✔ PASS  stray result without a stage"""


def test_steps_gates_and_percent() -> None:
    """Steps, pending archives and gate lines move the progress."""
    progress = UpdateProgress()
    assert progress.percent() == 0 and progress.text() == "Step 0 of 2: starting"
    changed = [progress.feed(line) for line in OUTPUT.splitlines()]
    assert changed.count(True) == 8
    assert progress.total == 7 and progress.step == 3 and progress.gates == 3
    assert progress.text() == "Step 3 of 7: 0.2.5: quality gates (local) - 3 of 7 gates"
    assert progress.percent() == 35
    progress.feed("       pending: none")
    progress.feed("-- [9] install v0.2.5 into a new venv and switch to it")
    assert progress.total == 9 and progress.percent() == 89
