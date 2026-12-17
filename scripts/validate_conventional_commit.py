#!/usr/bin/env python3
"""Validate commit messages and PR titles against Conventional Commits v1.0.0."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ALLOWED_TYPES = (
    "feat",
    "fix",
    "docs",
    "style",
    "refactor",
    "perf",
    "test",
    "build",
    "ci",
    "chore",
    "revert",
)

HEADER_RE = re.compile(
    rf"^({'|'.join(ALLOWED_TYPES)})(?:\([a-z0-9][a-z0-9._/-]*\))?!?: [^\s].*$"
)
MERGE_RE = re.compile(
    r"^Merge (?:branch|pull request|remote-tracking branch|tag) "
)
SCISSORS_MARKER = "# ------------------------ >8 ------------------------"


def clean_commit_message(raw: str, strip_comments: bool = False) -> str:
    lines = raw.replace("\r\n", "\n").split("\n")
    if strip_comments:
        cleaned: list[str] = []
        for line in lines:
            if line == SCISSORS_MARKER:
                break
            if line.startswith("#"):
                continue
            cleaned.append(line)
        lines = cleaned
    while lines and lines[-1].strip() == "":
        lines.pop()
    return "\n".join(lines)


def validate_message(
    raw: str, *, allow_merge: bool = False, strip_comments: bool = False
) -> tuple[bool, str]:
    msg = clean_commit_message(raw, strip_comments=strip_comments)
    if not msg:
        return False, "Commit message is empty."

    lines = msg.split("\n")
    header = lines[0]

    if allow_merge and MERGE_RE.match(header):
        return True, ""

    if not HEADER_RE.match(header):
        return (
            False,
            "Header does not follow Conventional Commits: "
            "<type>[(<scope>)][!]: <description>\n"
            f"  Allowed types: {', '.join(ALLOWED_TYPES)}\n"
            f"  Got: {header!r}\n"
            "  Examples:\n"
            "    feat: add local memory index\n"
            "    fix(gemma4): prevent cross-sphere leak in prompt template\n"
            "    feat!: drop legacy config format",
        )

    if len(lines) > 1 and lines[1].strip() != "":
        return (
            False,
            "Expected a blank line between the commit header and body/footer.\n"
            f"  Line 2 was: {lines[1]!r}",
        )

    return True, ""


def validate_range(rev_range: str) -> int:
    rev_list = subprocess.run(
        ["git", "rev-list", "--no-merges", rev_range],
        check=True,
        capture_output=True,
        text=True,
    )
    shas = [s.strip() for s in rev_list.stdout.splitlines() if s.strip()]
    if not shas:
        print(f"No non-merge commits found in range {rev_range}.")
        return 0

    failures: list[tuple[str, str, str]] = []
    for sha in shas:
        body = subprocess.run(
            ["git", "show", "-s", "--format=%B", sha],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        first_line = body.splitlines()[0] if body.splitlines() else ""
        ok, err = validate_message(body, allow_merge=False, strip_comments=False)
        if ok:
            print(f"[PASS] {sha[:7]} {first_line}")
        else:
            print(f"[FAIL] {sha[:7]} {first_line}", file=sys.stderr)
            failures.append((sha[:7], first_line, err))

    if failures:
        print(
            f"\n{len(failures)} commit(s) failed Conventional Commits validation:",
            file=sys.stderr,
        )
        for short_sha, subj, err in failures:
            print(f"\n--- {short_sha}: {subj} ---\n{err}", file=sys.stderr)
        return 1

    print(f"\nAll {len(shas)} non-merge commit(s) passed Conventional Commits validation.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Conventional Commits messages.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--file", type=Path, help="Path to commit message file (git commit-msg hook).")
    group.add_argument("--message", type=str, help="Single commit message or PR title string.")
    group.add_argument("--range", dest="rev_range", type=str, help="Git revision range (<base>..<head>).")
    args = parser.parse_args()

    if args.rev_range:
        return validate_range(args.rev_range)

    if args.file:
        raw = args.file.read_text(encoding="utf-8")
        ok, err = validate_message(raw, allow_merge=True, strip_comments=True)
    else:
        ok, err = validate_message(args.message, allow_merge=False, strip_comments=False)

    if not ok:
        print(f"Conventional Commit check failed:\n{err}", file=sys.stderr)
        return 1

    print("Conventional Commit check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
