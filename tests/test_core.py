"""Tests for skillbudget core."""

from pathlib import Path

from skillbudget.core import scan, collect, split_frontmatter
from skillbudget.tokens import count


def write(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def test_token_count_monotonic():
    assert count("") == 0
    assert count("hello world") > 0
    assert count("a" * 400) > count("a" * 40)


def test_split_frontmatter():
    fm, body = split_frontmatter("---\nname: x\ndescription: y\n---\nbody here\n")
    assert "name: x" in fm
    assert body.strip() == "body here"
    fm2, body2 = split_frontmatter("no frontmatter here")
    assert fm2 == ""
    assert body2 == "no frontmatter here"


def test_claude_md_is_always_on(tmp_path):
    write(tmp_path / "CLAUDE.md", "# Rules\n" + "word " * 100)
    report = scan(tmp_path)
    labels = {i.label for i in report.always_on}
    assert "CLAUDE.md" in labels
    assert report.total > 0


def test_skill_frontmatter_always_on_body_on_invocation(tmp_path):
    write(tmp_path / ".claude/skills/foo/SKILL.md",
          "---\nname: foo\ndescription: does a thing\n---\n" + ("body " * 500))
    report = scan(tmp_path)
    fm_items = [i for i in report.always_on if "frontmatter" in i.label]
    body_items = [i for i in report.on_invocation if "body" in i.label]
    assert len(fm_items) == 1
    assert len(body_items) == 1
    # the big body must NOT count toward the always-on total
    assert body_items[0].tokens > fm_items[0].tokens
    assert report.total == sum(i.tokens for i in report.always_on)


def test_cursor_alwaysapply_counts_but_glob_rule_does_not(tmp_path):
    write(tmp_path / ".cursor/rules/always.mdc",
          "---\ndescription: x\nalwaysApply: true\n---\nalways content\n")
    write(tmp_path / ".cursor/rules/scoped.mdc",
          "---\nglobs: ['*.py']\nalwaysApply: false\n---\nscoped content\n")
    report = scan(tmp_path)
    always_labels = " ".join(i.label for i in report.always_on)
    invoc_labels = " ".join(i.label for i in report.on_invocation)
    assert "always.mdc" in always_labels
    assert "scoped.mdc" in invoc_labels


def test_over_budget_flag_and_suggestions(tmp_path):
    write(tmp_path / "CLAUDE.md", "x " * 5000)         # big
    report = scan(tmp_path, budget=100)
    assert report.over is True
    assert any("over budget" in s for s in report.suggestions())


def test_under_budget_not_over(tmp_path):
    write(tmp_path / "CLAUDE.md", "small\n")
    report = scan(tmp_path, budget=8000)
    assert report.over is False


def test_empty_project(tmp_path):
    report = scan(tmp_path)
    assert report.items == []
    assert report.total == 0
    assert report.over is False
