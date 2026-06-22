"""Collect the always-loaded context surface and budget its token cost.

"Always-on" = what an agent loads every turn before the user speaks:
  - the root instructions file (CLAUDE.md, else AGENTS.md),
  - each Claude Code skill's frontmatter (name + description — the body is lazy),
  - Cursor rules with `alwaysApply: true`.
Skill *bodies* and non-always Cursor rules are reported as "on-invocation" — real
cost, but only when triggered, so they don't count against the always-on budget.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .tokens import count

DEFAULT_BUDGET = 8000


@dataclass(frozen=True)
class Item:
    label: str
    path: str
    tokens: int
    always_on: bool


def split_frontmatter(text: str) -> tuple[str, str]:
    """Return (frontmatter_including_fences, body). ('', text) if no frontmatter."""
    if text.startswith("---"):
        lines = text.splitlines(keepends=True)
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return "".join(lines[: i + 1]), "".join(lines[i + 1:])
    return "", text


def _always_apply(mdc_text: str) -> bool:
    fm, _ = split_frontmatter(mdc_text)
    return "alwaysapply:true" in fm.lower().replace(" ", "")


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def collect(root: Path) -> list[Item]:
    items: list[Item] = []

    # 1. Root instructions file (pick one — CLAUDE.md wins).
    for name in ("CLAUDE.md", "AGENTS.md"):
        p = root / name
        if p.exists():
            items.append(Item(name, name, count(_read(p)), True))
            break

    # 2. Cursor rules.
    rules_dir = root / ".cursor" / "rules"
    if rules_dir.is_dir():
        for p in sorted(rules_dir.rglob("*.mdc")):
            text = _read(p)
            rel = str(p.relative_to(root))
            always = _always_apply(text)
            tag = "always-apply" if always else "on-glob"
            items.append(Item(f"cursor rule {p.name} ({tag})", rel, count(text), always))

    # 3. Claude Code skills.
    skills_dir = root / ".claude" / "skills"
    if skills_dir.is_dir():
        for sk in sorted(skills_dir.glob("*/SKILL.md")):
            text = _read(sk)
            fm, body = split_frontmatter(text)
            rel = str(sk.relative_to(root))
            name = sk.parent.name
            if fm:
                items.append(Item(f"skill {name} · frontmatter", rel, count(fm), True))
                if body.strip():
                    items.append(Item(f"skill {name} · body", rel, count(body), False))
            else:
                # No frontmatter → not a valid auto-loaded skill; treat as on-invocation.
                items.append(Item(f"skill {name} · body", rel, count(text), False))

    return items


@dataclass
class Report:
    items: list[Item]
    budget: int = DEFAULT_BUDGET

    @property
    def always_on(self) -> list[Item]:
        return [i for i in self.items if i.always_on]

    @property
    def on_invocation(self) -> list[Item]:
        return [i for i in self.items if not i.always_on]

    @property
    def total(self) -> int:
        return sum(i.tokens for i in self.always_on)

    @property
    def over(self) -> bool:
        return self.total > self.budget

    def suggestions(self) -> list[str]:
        out: list[str] = []
        if not self.always_on:
            return out
        biggest = max(self.always_on, key=lambda i: i.tokens)
        if biggest.label in ("CLAUDE.md", "AGENTS.md") and biggest.tokens > self.budget * 0.5:
            out.append(
                f"{biggest.label} is {biggest.tokens:,} tokens — move rarely-needed "
                f"guidance into on-demand skills (.claude/skills/), which load only when invoked.")
        for i in self.always_on:
            if "frontmatter" in i.label and i.tokens > 200:
                out.append(f"{i.label} ({i.path}) is {i.tokens:,} tokens — keep skill "
                           f"descriptions short; the body loads on demand, the description doesn't.")
        if self.over:
            out.append(f"over budget by {self.total - self.budget:,} tokens "
                       f"({self.total:,} / {self.budget:,}).")
        return out

    def to_dict(self) -> dict:
        return {
            "budget": self.budget,
            "always_on_total": self.total,
            "over_budget": self.over,
            "items": [i.__dict__ for i in self.items],
            "suggestions": self.suggestions(),
        }


def scan(root: Path, budget: int = DEFAULT_BUDGET) -> Report:
    return Report(collect(root), budget)
