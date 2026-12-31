"""Check that documentation references resolve: links, anchors, Make targets, and translations."""

import re
import sys
from pathlib import Path

FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`([^`]+)`")
LINK = re.compile(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEADING = re.compile(r"^#{1,6}\s+(?P<title>.+?)(?:\s+\{\s*#(?P<id>[\w-]+)\s*\})?\s*$")
EXTERNAL = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)
MAKE_TARGET = re.compile(r"^([a-zA-Z_-]+):(?!=)", re.MULTILINE)
SHELL_SEPARATOR = re.compile(r"&&|[;|#]")

Problem = tuple[int, str]


def split_code(text: str) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    """Return numbered prose lines and numbered code snippets (fenced lines and inline spans)."""
    prose: list[tuple[int, str]] = []
    code: list[tuple[int, str]] = []
    fenced = False
    for number, line in enumerate(text.splitlines(), start=1):
        if FENCE.match(line):
            fenced = not fenced
        elif fenced:
            code.append((number, line))
        else:
            code.extend((number, span) for span in INLINE_CODE.findall(line))
            prose.append((number, line))
    return prose, code


def headings(text: str) -> list[re.Match[str]]:
    """Return the headings outside code blocks in document order."""
    return [match for _, line in split_code(text)[0] if (match := HEADING.match(line))]


def explicit_ids(text: str) -> list[str]:
    """Return explicit heading IDs in document order."""
    return [match["id"] for match in headings(text) if match["id"]]


def anchors(text: str) -> set[str]:
    """Return every anchor a page offers; an explicit ID replaces the generated one."""
    return {
        match["id"] or re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", match["title"].lower()).strip())
        for match in headings(text)
    }


def check_links(page: Path, text: str) -> list[Problem]:
    """Report relative links whose file or anchor does not exist."""
    problems: list[Problem] = []
    for number, line in split_code(text)[0]:
        for target in LINK.findall(INLINE_CODE.sub("", line)):
            if EXTERNAL.match(target):
                continue
            path, _, anchor = target.partition("#")
            destination = page.parent / path if path else page
            if not destination.exists():
                problems.append((number, f"link target does not exist: {target}"))
            elif anchor and anchor not in anchors(destination.read_text(encoding="utf-8")):
                problems.append((number, f"anchor does not exist: {target}"))
    return problems


def check_make_targets(text: str, targets: set[str]) -> list[Problem]:
    """Report ``make <target>`` commands that the Makefile does not define."""
    problems: list[Problem] = []
    for number, snippet in split_code(text)[1]:
        for command in SHELL_SEPARATOR.split(snippet):
            words = command.split()
            if not words or words[0] != "make":
                continue
            problems.extend(
                (number, f"Make target does not exist: {word}")
                for word in words[1:]
                if re.fullmatch(r"[a-zA-Z_][a-zA-Z_-]*", word) and word not in targets
            )
    return problems


def check_translation(page: Path, text: str) -> list[Problem]:
    """Report a missing translation or explicit heading IDs that differ between languages."""
    if page.name.endswith(".ja.md"):
        english = page.with_name(page.name.removesuffix(".ja.md") + ".md")
        return [] if english.exists() else [(1, f"translation does not exist: {english.name}")]
    japanese = page.with_name(f"{page.stem}.ja.md")
    if not japanese.exists():
        return [(1, f"translation does not exist: {japanese.name}")]
    if explicit_ids(text) != explicit_ids(japanese.read_text(encoding="utf-8")):
        return [(1, f"heading IDs differ from {japanese.name}")]
    return []


def check(root: Path) -> list[str]:
    """Return every problem found under ``root`` as ``path:line: message``."""
    docs = sorted((root / "docs").rglob("*.md"))
    pages = [*sorted(root.glob("*.md")), *sorted((root / ".github").rglob("*.md")), *docs]
    targets = set(MAKE_TARGET.findall((root / "Makefile").read_text(encoding="utf-8")))
    problems: list[str] = []
    for page in pages:
        text = page.read_text(encoding="utf-8")
        found = check_links(page, text) + check_make_targets(text, targets)
        if page in docs:
            found += check_translation(page, text)
        problems.extend(f"{page.relative_to(root)}:{number}: {message}" for number, message in sorted(found))
    return problems


def main() -> int:
    """Check this repository and return the process exit code."""
    problems = check(Path(__file__).resolve().parent.parent)
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
