"""Developer Certificate of Origin: every commit of a pull request is signed off.

The commit range is read from the environment (the workflow copies it from the
event payload), both values are validated as 40-character hex SHAs before they
are used, and git runs with an argument list: the event payload is data, never a
shell command.

A commit passes when its trailer block has a ``Signed-off-by`` line whose e-mail
equals the author's e-mail. Merge commits are skipped.

Environment:

    DCO_BASE_SHA, DCO_HEAD_SHA  the range to check (required)
    DCO_REPOSITORY              directory of the checkout (default: current directory)

Exit status: 0 when every commit is signed off, 1 when one is not, 2 on invalid
input or when git fails.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

SHA = re.compile(r"^[0-9a-f]{40}$")
TRAILER = re.compile(r"^[A-Za-z][A-Za-z-]*: \S.*$")
EMAIL = re.compile(r"<([^<>]+)>\s*$")
GIT_TIMEOUT = 120
# sha, parents, author name, author e-mail, message; records separated by \x1e
FIELDS = "%H%x00%P%x00%an%x00%ae%x00%B%x1e"


def trailers(message: str) -> list:
    """The trailer block of a commit message: its last paragraph, but only when
    every line of that paragraph has the ``Key: value`` form."""
    paragraphs = message.strip("\n").split("\n\n")
    if len(paragraphs) < 2:
        return []
    last = paragraphs[-1].splitlines()
    return last if all(TRAILER.match(line) for line in last) else []


def evaluate(commits) -> list:
    """One problem line per commit that is not properly signed off."""
    problems = []
    for commit in commits:
        parents = commit["parents"]
        parent_count = len(parents.split()) if isinstance(parents, str) else len(parents)
        if parent_count > 1:
            # A merge commit carries no change of its own — but an "evil merge"
            # could. This repository merges by squash only and the owner reads
            # every diff, so merge commits are not expected on a pull request at
            # all; one that appears is reviewed as a whole.
            continue
        signoffs = [line.split(":", 1)[1].strip() for line in trailers(commit["message"]) if line.split(":", 1)[0].lower() == "signed-off-by"]
        emails = [match.group(1).lower() for match in (EMAIL.search(signoff) for signoff in signoffs) if match]
        if not signoffs:
            problems.append(f"{commit['sha']}: no Signed-off-by trailer (author {commit['author_name']} <{commit['author_email']}>)")
        elif commit["author_email"].lower() not in emails:
            problems.append(
                f"{commit['sha']}: Signed-off-by does not match the author {commit['author_email']}: {'; '.join(signoffs)}"
            )
    return problems


def collect(base, head, repo=None) -> list:
    """The commits in ``base..head``, oldest first. ``ValueError`` when a SHA is malformed."""
    for name, value in (("DCO_BASE_SHA", base), ("DCO_HEAD_SHA", head)):
        if not isinstance(value, str) or not SHA.match(value):
            raise ValueError(f"{name} must be a 40-character hex commit SHA, got {value!r}")
    command = ["git", *(["-C", repo] if repo else []), "--no-pager", "log", "--reverse", f"--format={FIELDS}", f"{base}..{head}"]
    try:
        proc = subprocess.run(command, capture_output=True, text=True, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"git log failed: {exc}") from exc
    if proc.returncode != 0:
        raise RuntimeError(f"git log failed: {proc.stderr.strip()}")
    commits = []
    for record in proc.stdout.split("\x1e"):
        record = record.strip("\n")
        if record:
            sha, parents, name, email, message = record.split("\x00", 4)
            commits.append({"sha": sha, "parents": parents, "author_name": name, "author_email": email, "message": message})
    return commits


def main() -> int:
    base, head = os.environ.get("DCO_BASE_SHA"), os.environ.get("DCO_HEAD_SHA")
    try:
        commits = collect(base, head, repo=os.environ.get("DCO_REPOSITORY") or None)
    except (ValueError, RuntimeError) as exc:
        print(f"DCO check: {exc}", file=sys.stderr)
        return 2
    problems = evaluate(commits)
    print(f"{len(commits)} commits checked in {base}..{head}")
    for problem in problems:
        print(f"DCO ERROR: {problem}")
    if problems:
        print(
            "Every commit needs a Signed-off-by trailer of its own author: "
            "`git rebase --exec 'git commit --amend --no-edit --signoff' <base>` on your branch.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
