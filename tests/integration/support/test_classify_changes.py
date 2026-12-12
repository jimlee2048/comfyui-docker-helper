"""Exercise CI selection against real Git history."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from tools.ci.classify_changes import classify_changes


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, check=True, text=True, timeout=30
    ).stdout.strip()


def _commit(repo: Path, path: str) -> str:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("sample\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "change")
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "--initial-branch=main")
    _git(tmp_path, "config", "user.name", "CI Test")
    _git(tmp_path, "config", "user.email", "ci@example.invalid")
    _commit(tmp_path, "src/resource.md")
    return tmp_path


def test_pr_ignores_base_only_changes_but_push_compares_both_tips(repo: Path) -> None:
    base = _commit(repo, "app.py")
    _git(repo, "switch", "-c", "topic", "HEAD^")
    head = _commit(repo, "docs/user/guide.md")

    pr = {"GITHUB_EVENT_NAME": "pull_request", "PR_BASE": base, "PR_HEAD": head}
    push = {"GITHUB_EVENT_NAME": "push", "BEFORE": base, "GITHUB_SHA": head}
    assert classify_changes(pr, repo) == "docs"
    assert classify_changes(push, repo) == "full"


@pytest.mark.parametrize("path", ["src/new.md", "examples/full.toml", "app.py"])
def test_final_readme_edit_does_not_hide_earlier_changes(repo: Path, path: str) -> None:
    base = _git(repo, "rev-parse", "HEAD")
    first = _commit(repo, path)
    head = _commit(repo, "README.md")

    pr = {"GITHUB_EVENT_NAME": "pull_request", "PR_BASE": base, "PR_HEAD": head}
    push = {"GITHUB_EVENT_NAME": "push", "BEFORE": first, "GITHUB_SHA": head}
    assert classify_changes(pr, repo) == "full"
    assert classify_changes(push, repo) == "docs"


def test_move_into_docs_still_counts_the_original_path(repo: Path) -> None:
    base = _git(repo, "rev-parse", "HEAD")
    _git(repo, "mv", "src/resource.md", "README.zh-CN.md")
    _git(repo, "commit", "-m", "move resource")
    head = _git(repo, "rev-parse", "HEAD")

    push = {"GITHUB_EVENT_NAME": "push", "BEFORE": base, "GITHUB_SHA": head}
    assert classify_changes(push, repo) == "full"


def test_full_ci_without_a_usable_comparison(repo: Path) -> None:
    head = _commit(repo, "AGENTS.md")
    manual = {
        "GITHUB_EVENT_NAME": "workflow_dispatch",
        "BEFORE": "HEAD^",
        "GITHUB_SHA": head,
    }
    assert classify_changes(manual, repo) == "full"
    for before in (head, "0" * 40):
        push = {"GITHUB_EVENT_NAME": "push", "BEFORE": before, "GITHUB_SHA": head}
        assert classify_changes(push, repo) == "full"
