"""Tests for GitHubCli with a scripted shell."""

import json

import pytest
from fakes import FakeShell, failed, ok

from scanbench.domain.update_error import UpdateError
from scanbench.infrastructure.github_cli import PROTECTION, GitHubCli


def _gh(script: dict[tuple[str, ...], list[object]]) -> tuple[GitHubCli, FakeShell]:
    """Create the adapter on a scripted shell.

    Args:
        script: Results per command prefix.

    Returns:
        Adapter and shell.
    """
    shell = FakeShell(script=script)  # type: ignore[arg-type]
    return GitHubCli(shell, lambda _s: None), shell


def test_wait_run() -> None:
    """The newest run is watched; red runs and missing runs fail."""
    run = ok(json.dumps([{"databaseId": 42, "url": "https://run/42"}]))
    gh, shell = _gh({("gh", "run", "list"): [ok("[]"), run]})
    assert gh.wait_run("v1.0.0", "push") == "https://run/42"
    assert shell.calls[-1] == ("gh", "run", "watch", "42", "--exit-status")
    gh, _ = _gh({("gh", "run", "list"): [run], ("gh", "run", "watch"): [failed()]})
    with pytest.raises(UpdateError, match="CI run failed"):
        gh.wait_run("v1.0.0", "push")
    gh, _ = _gh({("gh", "run", "list"): [ok("[]")]})
    with pytest.raises(UpdateError, match="no CI run"):
        gh.wait_run("develop", "workflow_dispatch")


def test_repository_commands() -> None:
    """Create, configure, protect and dispatch send the right calls."""
    gh, shell = _gh({})
    gh.create_repo("o/r", "desc")
    gh.configure_repo("o/r")
    gh.protect("o/r", "main")
    gh.dispatch("develop")
    assert shell.calls[0][:4] == ("gh", "repo", "create", "o/r")
    assert "--enable-squash-merge=false" in shell.calls[1]
    assert shell.calls[2][-3:] == ("repos/o/r/branches/main/protection", "--input", "-")
    assert json.loads(shell.stdin[2] or "{}") == PROTECTION
    assert shell.calls[3] == ("gh", "workflow", "run", "quality-gates", "--ref", "develop")
    checks = json.loads(shell.stdin[2] or "{}")["required_status_checks"]["checks"]
    assert checks == [{"context": "gates (3.12)", "app_id": 15368}, {"context": "gates (3.14)", "app_id": 15368}]
