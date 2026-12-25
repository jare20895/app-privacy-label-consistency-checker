"""Parse the combined input and compare each platform's label answers with the SDKs and data map.

Every data type is first mapped to a shared vocabulary, so a platform's own category names
(for example "Device ID" on iOS and "Device or other IDs" on Android) compare directly.

Rules, applied per platform:
  undeclared          an SDK or the data map collects a type the label does not declare      high
  unsourced           the label declares a type that no SDK or data map entry collects       medium
  tracking-mismatch   the label says "not used for tracking" but a tracking SDK collects it   high
  tracking-unsupported the label says "used for tracking" but no tracking SDK collects it     low
  purpose-unsupported the label declares a purpose that no source for the type has        medium

The output is a set of questions for a person to answer, not a determination.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import yaml

SEVERITIES = ("high", "medium", "low")
RANK = {"high": 0, "medium": 1, "low": 2}

VOCABULARY = (
    "email_address",
    "phone_number",
    "name",
    "physical_address",
    "device_id",
    "usage_data",
    "precise_location",
    "coarse_location",
    "contacts",
)

# Each platform's label category names, mapped to the shared vocabulary.
CATEGORY_MAP: dict[str, dict[str, str]] = {
    "ios": {
        "Email Address": "email_address",
        "Phone Number": "phone_number",
        "Name": "name",
        "Physical Address": "physical_address",
        "Device ID": "device_id",
        "Product Interaction": "usage_data",
        "Precise Location": "precise_location",
        "Coarse Location": "coarse_location",
        "Contacts": "contacts",
    },
    "android": {
        "Email address": "email_address",
        "Phone number": "phone_number",
        "Name": "name",
        "Address": "physical_address",
        "Device or other IDs": "device_id",
        "App activity": "usage_data",
        "Precise location": "precise_location",
        "Approximate location": "coarse_location",
        "Contacts": "contacts",
    },
}


class PlanError(ValueError):
    """Raised for invalid input. The message names the section, entry, or field."""


@dataclass(frozen=True)
class Declared:
    type: str
    category: str
    tracking: bool
    purposes: tuple[str, ...]


@dataclass(frozen=True)
class Sdk:
    name: str
    collects: tuple[str, ...]
    purposes: tuple[str, ...]
    tracking: bool
    platforms: tuple[str, ...]


@dataclass(frozen=True)
class Finding:
    severity: str
    platform: str
    rule: str
    type: str
    message: str


@dataclass
class Input:
    labels: dict[str, list[Declared]] = field(default_factory=dict)
    sdks: list[Sdk] = field(default_factory=list)
    data_map: list[dict[str, Any]] = field(default_factory=list)


def _text(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PlanError(f"{where}: must be a non-empty string")
    return value.strip()


def _flag(value: Any, where: str) -> bool:
    if not isinstance(value, bool):
        raise PlanError(f"{where}: must be true or false")
    return value


def _names(value: Any, where: str, allowed: tuple[str, ...] | None = None) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise PlanError(f"{where}: must be a list")
    out = []
    for item in value:
        name = _text(item, f"{where} entry")
        if allowed is not None and name not in allowed:
            raise PlanError(f'{where}: unknown value "{name}"')
        out.append(name)
    return tuple(out)


def parse_input(data: Any) -> Input:
    if not isinstance(data, dict):
        raise PlanError("input must be a mapping with labels, sdks, and data_map")
    result = Input()

    labels = data.get("labels")
    if not isinstance(labels, dict) or not labels:
        raise PlanError('"labels" must be a mapping of platform to declared answers')
    for platform, body in labels.items():
        if platform not in CATEGORY_MAP:
            raise PlanError(f'labels: unknown platform "{platform}" (expected ios or android)')
        declared = body.get("declared") if isinstance(body, dict) else None
        if not isinstance(declared, list):
            raise PlanError(f'labels.{platform}: "declared" must be a list')
        seen: set[str] = set()
        entries = []
        for i, item in enumerate(declared):
            where = f"labels.{platform} entry {i}"
            if not isinstance(item, dict):
                raise PlanError(f"{where}: must be a mapping")
            category = _text(item.get("category"), f'{where} "category"')
            if category not in CATEGORY_MAP[platform]:
                raise PlanError(f'{where}: unknown {platform} category "{category}"')
            dtype = CATEGORY_MAP[platform][category]
            if dtype in seen:
                raise PlanError(f'{where}: category "{category}" is declared twice')
            seen.add(dtype)
            tracking = _flag(item.get("tracking", False), f'{where} "tracking"')
            purposes = _names(item.get("purposes", []), f'{where} "purposes"')
            entries.append(Declared(dtype, category, tracking, purposes))
        result.labels[platform] = entries

    sdks = data.get("sdks", [])
    if not isinstance(sdks, list):
        raise PlanError('"sdks" must be a list')
    names: set[str] = set()
    for i, item in enumerate(sdks):
        where = f"sdks entry {i}"
        if not isinstance(item, dict):
            raise PlanError(f"{where}: must be a mapping")
        name = _text(item.get("name"), f'{where} "name"')
        if name in names:
            raise PlanError(f'sdks: duplicate name "{name}"')
        names.add(name)
        platforms = _names(item.get("platforms", list(result.labels)), f'sdk "{name}" "platforms"')
        for p in platforms:
            if p not in result.labels:
                raise PlanError(f'sdk "{name}": platform "{p}" has no labels section')
        result.sdks.append(
            Sdk(
                name=name,
                collects=_names(item.get("collects", []), f'sdk "{name}" "collects"', VOCABULARY),
                purposes=_names(item.get("purposes", []), f'sdk "{name}" "purposes"'),
                tracking=_flag(item.get("tracking", False), f'sdk "{name}" "tracking"'),
                platforms=platforms,
            )
        )

    data_map = data.get("data_map", [])
    if not isinstance(data_map, list):
        raise PlanError('"data_map" must be a list')
    for i, item in enumerate(data_map):
        where = f"data_map entry {i}"
        if not isinstance(item, dict):
            raise PlanError(f"{where}: must be a mapping")
        dtype = _text(item.get("type"), f'{where} "type"')
        if dtype not in VOCABULARY:
            raise PlanError(f'{where}: unknown type "{dtype}"')
        result.data_map.append(
            {
                "type": dtype,
                "purposes": _names(item.get("purposes", []), f'{where} "purposes"'),
                "tracking": _flag(item.get("tracking", False), f'{where} "tracking"'),
            }
        )
    return result


def parse_text(text: str) -> Input:
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise PlanError(f"not valid YAML or JSON: {exc}") from exc
    return parse_input(data)


def lint(data: Input) -> list[Finding]:
    findings: list[Finding] = []
    for platform in sorted(data.labels):
        declared = {d.type: d for d in data.labels[platform]}
        sources: dict[str, list[tuple[str, bool, tuple[str, ...]]]] = {}
        for sdk in data.sdks:
            if platform not in sdk.platforms:
                continue
            for dtype in sdk.collects:
                sources.setdefault(dtype, []).append((sdk.name, sdk.tracking, sdk.purposes))
        for entry in data.data_map:
            sources.setdefault(entry["type"], []).append(
                ("data map", entry["tracking"], entry["purposes"])
            )

        for dtype in sorted(sources):
            if dtype not in declared:
                names = ", ".join(sorted({name for name, _, _ in sources[dtype]}))
                findings.append(
                    Finding(
                        "high",
                        platform,
                        "undeclared",
                        dtype,
                        f"collected by {names} but not declared on the label",
                    )
                )
        for dtype in sorted(declared):
            entry = declared[dtype]
            srcs = sources.get(dtype, [])
            if not srcs:
                findings.append(
                    Finding(
                        "medium",
                        platform,
                        "unsourced",
                        dtype,
                        "declared on the label but no SDK or data map entry collects it",
                    )
                )
                continue
            trackers = sorted({name for name, tracks, _ in srcs if tracks})
            if not entry.tracking and trackers:
                findings.append(
                    Finding(
                        "high",
                        platform,
                        "tracking-mismatch",
                        dtype,
                        f"label says not used for tracking, but {', '.join(trackers)} tracks it",
                    )
                )
            if entry.tracking and not trackers:
                findings.append(
                    Finding(
                        "low",
                        platform,
                        "tracking-unsupported",
                        dtype,
                        "label says used for tracking, but no tracking SDK collects it",
                    )
                )
            available = {p for _, _, purposes in srcs for p in purposes}
            missing = sorted(set(entry.purposes) - available)
            if missing:
                findings.append(
                    Finding(
                        "medium",
                        platform,
                        "purpose-unsupported",
                        dtype,
                        f"declared purposes with no source: {', '.join(missing)}",
                    )
                )
    return sorted(findings, key=lambda f: (RANK[f.severity], f.platform, f.type, f.rule))
