# CI on GitHub Actions

Back to: [Developer documentation](README.md) · [Documentation home](../README.md)

Workflow file: [`.github/workflows/quality-gates.yml`](../../.github/workflows/quality-gates.yml),
workflow name `quality-gates`.

## What runs when

Every tree is gated once (dev-conventions v23/v24, `templates/ci.yml`):

~~~mermaid
flowchart LR
  F[feature branch] -->|pre-push hook| L[tools/check.sh, local]
  L --> PR[pull request into develop or main]
  PR --> G["jobs gates (3.12), gates (3.14): one step per gate"]
  G -->|green and up to date| P[tools/release.sh pushes exactly this commit]
  P --> T[tag vX.Y.Z on main]
  T --> RC["job release-check: tag on main, tag = version"]
~~~

| Event | Jobs | Purpose |
|---|---|---|
| pull request into `main` or `develop` | `gates (3.12)`, `gates (3.14)` | required checks |
| push of a tag `v*` | `release-check` | tag on `main`, tag = `__version__`; the tagged commit has the tree its pull request already tested |
| push of a branch | none | covered by its pull request |
| manual start | `gates (3.12)`, `gates (3.14)` | branch without a pull request: `gh workflow run quality-gates --ref BRANCH` |

Both the oldest (3.12) and the newest (3.14) supported version run on every
pull request; the jobs run in parallel, so a run takes about as long as the
slower job. Python 3.13 is supported but tested locally only (`tools/check.sh`
in a 3.13 environment), by decision of 2026-11-19. Until 0.3 a pull request
ran one job `gates` on 3.12 and a tag ran the matrix again.

## Stages on the run page

Each job has one step per gate, `gate: privacy` to `gate: tests`
(`tools/check.sh --only <gate>`), so the run page and the watcher of
`tools/release.sh` show which gate runs or failed. The tests use all threads
of the runner (pytest-xdist).

Two gates behave differently in CI by design: `privacy` is skipped with a
notice, because the private deny list exists only on the developer's machine
(GitHub Actions sets `CI=true`); it runs locally in the pre-push hook. The
check cache of `tools/check.sh` is off in CI. `shell` needs ShellCheck,
installed in the same apt step as the Qt libraries, SANE utilities and
Ghostscript.

## Branch protection

Classic branch protection of `main` and `develop`, set by `scanbench publish`
(`PROTECTION` in `src/scanbench/infrastructure/github_cli.py`) or by the
repository owner (normal user; `gh` acts with the owner's GitHub token, no
local privilege involved):

~~~bash
for branch in develop main; do
gh api -X PUT "repos/peddanet/scanbench/branches/$branch/protection" --input - <<'JSON'
{
  "required_status_checks": {
    "strict": true,
    "checks": [
      { "context": "gates (3.12)", "app_id": 15368 },
      { "context": "gates (3.14)", "app_id": 15368 }
    ]
  },
  "enforce_admins": true,
  "required_linear_history": false,
  "required_pull_request_reviews": null,
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false
}
JSON
done
~~~

| Field | Effect |
|---|---|
| `checks` | both pull-request jobs must be green; `app_id` 15368 is GitHub Actions - with any source, anybody with write access could set the status by hand |
| `strict` | the branch must contain the newest commit of its base ("Update branch") |
| `enforce_admins` | the rules apply to the owner too; never merge with `--admin` |
| `required_linear_history: false` | merge commits are allowed; the conventions write one per feature and release (a linear history forbids them and blocked a release of another project twice) |
| `required_pull_request_reviews: null` | no pull request required: `tools/release.sh` opens one to run the checks and then pushes exactly that commit; GitHub accepts the push only with green checks |
| no force push, no deletion | history and branches stay |

Merge methods of the repository (settings, section "Pull Requests"), set by
`scanbench publish` or by hand (normal user):

~~~bash
gh repo edit peddanet/scanbench --enable-merge-commit --enable-squash-merge=false --enable-rebase-merge=false
~~~

"Allow merge commits" on, "Allow squash merging" and "Allow rebase merging"
off: squash and rebase write no merge commit, squash also replaces the
commits of a feature by one (dev-conventions v24, chapter 11).
