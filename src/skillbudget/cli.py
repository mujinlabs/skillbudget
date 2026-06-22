"""Command-line interface for skillbudget."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import DEFAULT_BUDGET, scan
from .tokens import method


def _utf8():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def render(report) -> str:
    out: list[str] = []
    out.append(f"always-on context budget: {report.budget:,} tokens   "
               f"[{method()}]")
    out.append("")
    for i in sorted(report.always_on, key=lambda x: -x.tokens):
        out.append(f"  {i.tokens:>7,}  {i.label}")
    out.append(f"  {'-' * 7}")
    status = "OVER" if report.over else "ok"
    out.append(f"  {report.total:>7,}  TOTAL always-on  ({report.total:,}/{report.budget:,}  {status})")

    if report.on_invocation:
        out.append("")
        out.append("  on-invocation (not counted — loads only when triggered):")
        for i in sorted(report.on_invocation, key=lambda x: -x.tokens):
            out.append(f"  {i.tokens:>7,}  {i.label}")

    sugg = report.suggestions()
    if sugg:
        out.append("")
        out.append("  suggestions:")
        for s in sugg:
            out.append(f"  - {s}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    _utf8()
    parser = argparse.ArgumentParser(
        prog="skillbudget",
        description="Budget the always-loaded token cost of your agent context "
                    "(CLAUDE.md, skill descriptions, always-apply Cursor rules).")
    parser.add_argument("--version", action="version", version=f"skillbudget {__version__}")
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("scan", help="measure always-on context tokens against a budget")
    p.add_argument("path", nargs="?", default=".", help="project root (default: .)")
    p.add_argument("--budget", type=int, default=DEFAULT_BUDGET,
                   help=f"always-on token budget (default: {DEFAULT_BUDGET})")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--no-fail", action="store_true",
                   help="always exit 0 (report only; don't gate CI on over-budget)")

    args = parser.parse_args(argv)
    if args.command != "scan":
        parser.print_help()
        return 0

    root = Path(args.path).expanduser()
    if not root.exists():
        print(f"error: path not found: {args.path}", file=sys.stderr)
        return 2

    report = scan(root, args.budget)

    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(render(report))

    if args.no_fail:
        return 0
    return 1 if report.over else 0


if __name__ == "__main__":
    sys.exit(main())
