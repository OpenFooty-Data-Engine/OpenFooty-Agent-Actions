"""Dependency-free, fail-closed immutable PR handoff validation."""
from __future__ import annotations
import json
import os
import re
import sys

ALLOWED_REPOSITORIES = {
    "OpenFooty-Data-Engine/football-prediction-app",
    "OpenFooty-Data-Engine/OpenFooty-Data-Engine",
}
SHA = re.compile(r"^[0-9a-f]{40}$")


def main() -> int:
    repository = os.environ.get("INPUT_REPOSITORY", "")
    raw_pr = os.environ.get("INPUT_PULL_REQUEST", "")
    head_sha = os.environ.get("INPUT_HEAD_SHA", "")
    current_sha = os.environ.get("INPUT_CURRENT_HEAD_SHA", "")
    raw_files = os.environ.get("INPUT_CHANGED_FILES", "")
    try:
        if repository not in ALLOWED_REPOSITORIES:
            raise ValueError("Repository is outside the approved project scope")
        number = int(raw_pr)
        if number < 1:
            raise ValueError("Pull request number must be positive")
        if not SHA.fullmatch(head_sha):
            raise ValueError("A full lowercase 40-character commit SHA is required")
        files = json.loads(raw_files)
        if not isinstance(files, list) or not files:
            raise ValueError("Changed-file manifest must be a non-empty JSON array")
        if any(not isinstance(path, str) or not path.strip() for path in files):
            raise ValueError("Changed-file manifest contains an invalid path")
        if len(files) != len(set(files)):
            raise ValueError("Changed-file manifest contains duplicates")
        if not SHA.fullmatch(current_sha) or current_sha != head_sha:
            raise ValueError("Current PR head differs from the immutable handoff SHA")
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        print(f"Agent handoff validation failed closed: {exc}", file=sys.stderr)
        return 1

    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"validated=true\nhead_sha={head_sha}\n")
    print(f"Validated handoff for {repository} PR #{number} at {head_sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
