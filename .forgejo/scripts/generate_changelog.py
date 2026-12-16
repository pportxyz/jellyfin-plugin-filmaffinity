#!/usr/bin/env python3
"""Generate a Markdown release changelog from Conventional Commits between git tags."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

CONVENTIONAL_RE = re.compile(
    r"^(?P<type>[a-zA-Z]+)(?:\((?P<scope>[^)]+)\))?(?P<breaking>!)?:\s*(?P<desc>.+)$"
)
IGNORED_RE = re.compile(
    r"^(?:chore\(release\):|merge (?:pull request|branch)\b)",
    re.IGNORECASE,
)

SECTION_ORDER = [
    "Features",
    "Bug Fixes",
    "Performance",
    "Refactoring",
    "Documentation",
    "Tests",
    "Maintenance",
    "Other Changes",
]

TYPE_TO_SECTION = {
    "feat": "Features",
    "fix": "Bug Fixes",
    "perf": "Performance",
    "refactor": "Refactoring",
    "docs": "Documentation",
    "test": "Tests",
    "ci": "Maintenance",
    "build": "Maintenance",
    "chore": "Maintenance",
    "style": "Maintenance",
}


def run_git(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def find_previous_tag(tag: str, cwd: Path | None = None) -> str | None:
    result = run_git(["describe", "--tags", "--abbrev=0", "--match", "v*", f"{tag}^"], cwd=cwd)
    if result.returncode != 0:
        return None
    prev = result.stdout.strip()
    return prev or None


def get_commit_subjects(tag: str, prev_tag: str | None, cwd: Path | None = None) -> list[str]:
    rev_range = f"{prev_tag}..{tag}" if prev_tag else tag
    result = run_git(["log", "--no-merges", "--format=%s", rev_range], cwd=cwd)
    if result.returncode != 0:
        raise RuntimeError(f"git log failed for {rev_range}: {result.stderr.strip()}")
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def format_bullet(subject: str) -> tuple[str, str]:
    match = CONVENTIONAL_RE.match(subject)
    if not match:
        desc = subject[0].upper() + subject[1:] if subject else subject
        return "Other Changes", f"- {desc}"

    commit_type = match.group("type").lower()
    scope = (match.group("scope") or "").strip()
    breaking = bool(match.group("breaking"))
    desc = match.group("desc").strip()
    if desc:
        desc = desc[0].upper() + desc[1:]

    section = TYPE_TO_SECTION.get(commit_type, "Other Changes")
    if breaking and scope:
        bullet = f"- **Breaking ({scope}):** {desc}"
    elif breaking:
        bullet = f"- **Breaking:** {desc}"
    elif scope:
        bullet = f"- **{scope}:** {desc}"
    else:
        bullet = f"- {desc}"

    return section, bullet


def generate_changelog(tag: str, prev_tag: str | None = None, cwd: Path | None = None) -> str:
    resolved_prev = prev_tag if prev_tag is not None else find_previous_tag(tag, cwd=cwd)
    subjects = get_commit_subjects(tag, resolved_prev, cwd=cwd)

    sections: OrderedDict[str, list[str]] = OrderedDict((name, []) for name in SECTION_ORDER)
    for subject in subjects:
        if IGNORED_RE.match(subject):
            continue
        section, bullet = format_bullet(subject)
        sections[section].append(bullet)

    blocks: list[str] = []
    for name, items in sections.items():
        if items:
            blocks.append(f"### {name}\n" + "\n".join(items))

    if not blocks:
        return f"Release {tag}"

    return "\n\n".join(blocks)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a release changelog from git commits.")
    parser.add_argument("--tag", required=True, help="Target git tag or ref (e.g. v1.2.2).")
    parser.add_argument("--from-tag", default=None, help="Optional previous git tag to diff from.")
    parser.add_argument("--output", default=None, help="Optional file path to write the changelog to.")
    args = parser.parse_args()

    changelog = generate_changelog(args.tag, prev_tag=args.from_tag)

    if args.output:
        Path(args.output).write_text(changelog + "\n", encoding="utf-8")
    else:
        sys.stdout.write(changelog + "\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
