"""Tests of the progress read from the update output."""

from scanbench.ui.update_progress import UpdateProgress

OUTPUT = """==== scanbench update ====
-- [1] newer release?
       installed release: 0.3.3   (repository: https://github.com/peddanet/scanbench.git)
       pending: feature/update-two-step
-- [2] feature/update-two-step from develop, release: minor
-- [3] feature/update-two-step: tools/release.sh minor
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
    assert progress.total == 4 and progress.step == 3 and progress.gates == 3
    assert progress.text() == "Step 3 of 4: feature/update-two-step: tools/release.sh minor - 3 of 7 gates"
    assert progress.percent() == 61
    progress.feed("       pending: none")
    progress.feed("-- [5] install v1.0.0")
    assert progress.total == 5 and progress.percent() == 80
