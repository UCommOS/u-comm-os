"""Check relative links in Markdown files.

Fails when a relative link points to a file or directory that does not exist.
External URLs, e-mail links, protocol-relative URLs and in-page anchors are
ignored. Fenced code blocks and inline code are skipped, and line numbers are
kept, so a report points at the real line.

Usage:

    python3 scripts/ci/check_links.py README.md MASTER_PLAN.md AGENTS.md \\
        CONTRIBUTING.md GOVERNANCE.md SECURITY.md AI_POLICY.md CLEAN_ROOM.md \\
        LICENSING.md THIRD_PARTY_NOTICES.md docs plans

Exit status: 0 when every relative link resolves, 1 when one is broken,
2 on a usage error.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(`+)[^`]*?\1")
LINK = re.compile(r"!?\[(?:[^\]\\]|\\.)*\]\(\s*<?([^()\s]+)>?(?:\s+[^)]*)?\s*\)")
DEFINITION = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?\s*$")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
SKIP_DIRECTORIES = {".git", "target", "node_modules", ".ucomm-backlog", ".worktrees", "__pycache__"}


def strip_fenced(text: str) -> str:
    """Blank out fenced code blocks (``` or ~~~), keeping every line."""
    lines, fence = [], None
    for line in text.split("\n"):
        match = FENCE.match(line)
        if fence is None:
            if match:  # opening fence
                fence = match.group(1)
                lines.append("")
            else:
                lines.append(line)
            continue
        if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
            fence = None
        lines.append("")
    return "\n".join(lines)


def links_in(text: str) -> list:
    """``(line number, link target)`` for every inline link, image and reference definition."""
    found = []
    for number, line in enumerate(strip_fenced(text).split("\n"), start=1):
        line = INLINE_CODE.sub("", line)
        definition = DEFINITION.match(line)
        if definition:
            found.append((number, definition.group(1)))
        found.extend((number, match.group(1)) for match in LINK.finditer(line))
    return found


def is_external(target: str) -> bool:
    return target.startswith(("#", "//")) or SCHEME.match(target) is not None


def relative_path(target: str) -> str:
    """The path part of a relative link: anchor and query removed, percent-decoded."""
    return unquote(target.split("#", 1)[0].split("?", 1)[0])


def markdown_files(root: Path) -> list:
    if root.is_file():
        return [root]
    files = []
    for path in sorted(root.rglob("*.md")):
        if not any(part in SKIP_DIRECTORIES or (part.startswith(".") and part != ".github") for part in path.relative_to(root).parts[:-1]):
            files.append(path)
    return files


def check(roots) -> list:
    """``(file, line, target, reason)`` for every broken relative link under ``roots``."""
    broken = []
    for root in roots:
        for file in markdown_files(Path(root)):
            for line, target in links_in(file.read_text(encoding="utf-8")):
                if is_external(target):
                    continue
                path = relative_path(target)
                if path and not (file.parent / path).exists():
                    broken.append((file, line, target, "target does not exist"))
    return broken


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="check_links.py", description="Check relative links in Markdown files.")
    parser.add_argument("roots", nargs="+", help="Markdown files or directories to check")
    args = parser.parse_args(argv)
    broken = check(args.roots)
    for file, line, target, reason in broken:
        print(f"{file}:{line}: {reason}: {target}")
    print(f"{len(broken)} broken relative link(s)")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
