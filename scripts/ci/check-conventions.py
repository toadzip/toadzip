#!/usr/bin/env python3
"""Check PR titles, work branches and merge targets; local commit checks only warn."""
import argparse
import re
import subprocess
import sys

TYPES = "feat|fix|docs|style|refactor|test|build|ci|chore"
TITLE = re.compile(rf"(?:{TYPES})(?:\([a-z][a-z0-9-]*\))?: (?P<summary>.+)")
JIRA_KEY = r"[A-Z][A-Z0-9]+-[1-9][0-9]*"
WORK_BRANCH = re.compile(rf"(?:{TYPES})/(?:(?P<issue>{JIRA_KEY})-)?[a-z0-9]+(?:-[a-z0-9]+)*")
JIRA_SUFFIX = re.compile(rf" \[(?P<issue>{JIRA_KEY})\]$")
GIT_GENERATED = re.compile(r'^(?:Merge |Revert "|fixup! |squash! |amend! )')


def title_errors(title):
    match = TITLE.fullmatch(title)
    if not match or not match.group("summary").strip():
        return [f"형식은 '타입(범위): 요약'입니다: {title!r}"]
    return []


def pr_errors(base, head, title):
    if head == "develop":
        if base != "main":
            return [f"develop은 main으로만 병합합니다: {base!r}"]
        return title_errors(title)
    errors = []
    branch = WORK_BRANCH.fullmatch(head)
    if not branch:
        errors.append(f"브랜치 이름은 '타입/영문-설명' 또는 '타입/JIRA키-영문-설명'입니다: {head!r}")
    # Stacked PRs remain supported. After squashing the parent PR, rebase and retarget the child.
    if base != "develop" and not WORK_BRANCH.fullmatch(base):
        errors.append(f"작업 브랜치는 develop이나 다른 작업 브랜치로 병합합니다: {base!r}")
    errors += [f"PR 제목: {error}" for error in title_errors(title)]
    if branch and branch.group("issue"):
        issue = branch.group("issue")
        suffix = JIRA_SUFFIX.search(title)
        if not suffix or suffix.group("issue") != issue:
            errors.append(f"PR 제목 끝에 브랜치와 같은 Jira 키 [{issue}]가 필요합니다.")
    return errors


def commit_warnings(commit_titles):
    return [f"커밋: {error}" for title in commit_titles for error in title_errors(title)]


def commit_titles(revisions):
    result = subprocess.run(
        ["git", "log", "--no-merges", "--format=%s", revisions],
        check=True, capture_output=True, text=True,
    )
    return result.stdout.splitlines()


def commit_message_title(path):
    with open(path, encoding="utf-8") as message:
        for line in message:
            if line.strip() and not line.startswith("#"):
                return line.rstrip("\n")
    return ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    hook = commands.add_parser("commit-msg", help="커밋 제목이 규칙과 다르면 알립니다(커밋은 막지 않음).")
    hook.add_argument("message_file")
    pull = commands.add_parser("pr", help="PR 제목·브랜치·병합 대상·Jira 키를 검사합니다.")
    pull.add_argument("--base", required=True)
    pull.add_argument("--head", required=True)
    pull.add_argument("--title", required=True)
    pull.add_argument("--commits", help="경고할 커밋 범위(예: BASE_SHA..HEAD_SHA)")
    arguments = parser.parse_args()
    if arguments.command == "commit-msg":
        title = commit_message_title(arguments.message_file)
        warnings = [] if GIT_GENERATED.match(title) else title_errors(title)
        for warning in warnings:
            print(f"convention warning: {warning}", file=sys.stderr)
        return 0
    errors = pr_errors(arguments.base, arguments.head, arguments.title)
    if arguments.head != "develop" and arguments.commits:
        for warning in commit_warnings(commit_titles(arguments.commits)):
            print(f"::warning title=Convention Check::{warning}")
    for error in errors:
        print(f"convention check failed: {error}", file=sys.stderr)
    if errors:
        print("규칙: CONTRIBUTING.md의 브랜치·PR 규칙", file=sys.stderr)
        return 1
    print("convention check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
