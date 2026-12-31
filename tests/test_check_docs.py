from pathlib import Path

import pytest
from check_docs import check


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "Makefile").write_text("VALUE := 1\n\ntest: ## run tests\n\ttrue\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(
        "# Project\n\n[Guide](docs/guide.md#setup) and `make test VALUE=2`. We make changes.\n", encoding="utf-8"
    )
    (tmp_path / "docs/guide.md").write_text("# Guide\n\n## Set up { #setup }\n", encoding="utf-8")
    (tmp_path / "docs/guide.ja.md").write_text("# ガイド\n\n## 準備 { #setup }\n", encoding="utf-8")
    return tmp_path


def test_check_accepts_resolvable_references(repository: Path) -> None:
    assert check(repository) == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("[Gone](docs/gone.md)", "1: link target does not exist: docs/gone.md"),
        ("[Gone](docs/guide.md#set-up)", "1: anchor does not exist: docs/guide.md#set-up"),
        ("[Gone](#nowhere)", "1: anchor does not exist: #nowhere"),
        ("Run `make gone`.", "1: Make target does not exist: gone"),
        ("```shell\nmake test && make gone # comment\n```", "2: Make target does not exist: gone"),
    ],
)
def test_check_reports_broken_reference(repository: Path, text: str, message: str) -> None:
    (repository / "README.md").write_text(text, encoding="utf-8")

    assert check(repository) == [f"README.md:{message}"]


def test_check_ignores_links_inside_code(repository: Path) -> None:
    (repository / "README.md").write_text("`[x](gone.md)`\n\n```\n[x](gone.md)\n```\n", encoding="utf-8")

    assert check(repository) == []


@pytest.mark.parametrize(("removed", "remaining"), [("guide.md", "guide.ja.md"), ("guide.ja.md", "guide.md")])
def test_check_reports_missing_translation(repository: Path, removed: str, remaining: str) -> None:
    (repository / "README.md").unlink()
    (repository / "docs" / removed).unlink()

    assert check(repository) == [f"docs/{remaining}:1: translation does not exist: {removed}"]


def test_check_reports_different_heading_ids(repository: Path) -> None:
    (repository / "README.md").unlink()
    (repository / "docs/guide.ja.md").write_text("# ガイド\n\n## 準備 { #prepare }\n", encoding="utf-8")

    assert check(repository) == ["docs/guide.md:1: heading IDs differ from guide.ja.md"]
