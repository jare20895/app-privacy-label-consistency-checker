"""Command-line entry point.

  app-privacy-label-consistency-checker INPUT.yaml [--format md|json] [--out FILE]
                                        [--fail-on high|medium|low]

Exit 0 when no finding is at or above --fail-on, 1 when one is, 2 for invalid input.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import SEVERITIES, PlanError, lint, parse_text
from .report import render_json, render_markdown


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="app-privacy-label-consistency-checker",
        description="Cross-check app store privacy labels against an SDK inventory and a data map.",
    )
    parser.add_argument(
        "input", type=Path, help="one YAML or JSON file with labels, sdks, and data_map sections"
    )
    parser.add_argument("--format", choices=["md", "json"], default="md")
    parser.add_argument("--out", type=Path, help="write the report here instead of stdout")
    parser.add_argument(
        "--fail-on",
        choices=SEVERITIES,
        default="high",
        help="exit 1 at or above this severity (default high)",
    )
    args = parser.parse_args(argv)
    try:
        text = args.input.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error: cannot read {args.input}: {exc.strerror}", file=sys.stderr)
        return 2
    try:
        data = parse_text(text)
    except PlanError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    platforms = sorted(data.labels)
    findings = lint(data)
    output = (
        render_json(findings, platforms)
        if args.format == "json"
        else render_markdown(findings, platforms)
    )
    if args.out:
        args.out.write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)
    threshold = SEVERITIES.index(args.fail_on)
    return 1 if any(SEVERITIES.index(f.severity) <= threshold for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
