"""Per-platform Markdown and JSON reports. Both are deterministic."""

from __future__ import annotations

import json

from .core import SEVERITIES, Finding


def _counts(findings: list[Finding]) -> dict[str, int]:
    counts = {s: sum(1 for f in findings if f.severity == s) for s in SEVERITIES}
    counts["total"] = len(findings)
    return counts


def render_markdown(findings: list[Finding], platforms: list[str]) -> str:
    lines = ["# App privacy label consistency", ""]
    for platform in platforms:
        mine = [f for f in findings if f.platform == platform]
        c = _counts(mine)
        lines += [
            f"## {platform}",
            "",
            f"Findings: {c['total']} (high {c['high']}, medium {c['medium']}, low {c['low']}).",
            "",
        ]
        lines += ["| Severity | Type | Rule | Message |", "| --- | --- | --- | --- |"]
        lines += [f"| {f.severity} | {f.type} | {f.rule} | {f.message} |" for f in mine] or [
            "| - | - | - | No findings. |"
        ]
        lines.append("")
    lines += ["This is a review aid. It is not a legal assessment.", ""]
    return "\n".join(lines)


def render_json(findings: list[Finding], platforms: list[str]) -> str:
    payload = {
        "summary": _counts(findings),
        "platforms": {
            p: {
                "summary": _counts([f for f in findings if f.platform == p]),
                "findings": [
                    {"severity": f.severity, "type": f.type, "rule": f.rule, "message": f.message}
                    for f in findings
                    if f.platform == p
                ],
            }
            for p in platforms
        },
    }
    return json.dumps(payload, indent=2) + "\n"
