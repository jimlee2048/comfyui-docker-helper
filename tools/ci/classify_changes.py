"""Select the CI scope for a GitHub event using only Git and the standard library."""

from __future__ import annotations

import os
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Literal

DOCUMENTATION_FILES = frozenset(
    {b"README.md", b"README.zh-CN.md", b"AGENTS.md", b"tests/README.md"}
)


def is_documentation_path(path: bytes) -> bool:
    return path in DOCUMENTATION_FILES or (
        path.startswith(b"docs/") and path.endswith(b".md")
    )


def _comparison(event: Mapping[str, str]) -> tuple[str, ...]:
    name = event.get("GITHUB_EVENT_NAME")
    if name == "pull_request" and event.get("PR_BASE") and event.get("PR_HEAD"):
        return "--merge-base", event["PR_BASE"], event["PR_HEAD"]
    if name == "push" and event.get("BEFORE") and event.get("GITHUB_SHA"):
        return event["BEFORE"], event["GITHUB_SHA"]
    return ()


def classify_changes(
    event: Mapping[str, str], project_root: Path
) -> Literal["docs", "full"]:
    revisions = _comparison(event)
    if not revisions:
        print("Full CI selected. No comparison requested or revisions missing.")
        return "full"

    # Inspect both sides of moves and preserve arbitrary filenames as raw bytes.
    diff = subprocess.run(
        [
            "git",
            "diff",
            "--no-renames",
            "--ignore-submodules=none",
            "--name-only",
            "-z",
            *revisions,
            "--",
        ],
        cwd=project_root,
        capture_output=True,
        check=False,
    )
    if diff.returncode:
        print("Full CI selected. Git comparison unavailable.")
        return "full"
    if not diff.stdout:
        print("Full CI selected. The comparison is empty.")
        return "full"

    paths = diff.stdout.removesuffix(b"\0").split(b"\0")
    if all(is_documentation_path(path) for path in paths):
        print("Documentation-only CI selected.")
        return "docs"

    print("Full CI selected. Changes include files outside the documentation paths.")
    return "full"


def main() -> None:
    scope = classify_changes(os.environ, Path.cwd())
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        print(f"scope={scope}", file=output)


if __name__ == "__main__":
    main()
