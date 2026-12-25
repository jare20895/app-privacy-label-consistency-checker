"""Cross-check app store privacy labels against an SDK inventory and data map, per platform."""

from .core import SEVERITIES, PlanError, lint, parse_input
from .report import render_json, render_markdown

__all__ = ["SEVERITIES", "PlanError", "lint", "parse_input", "render_json", "render_markdown"]
__version__ = "0.1.0"
