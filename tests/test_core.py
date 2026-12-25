import pytest

from app_privacy_label_consistency_checker import PlanError, lint, parse_input
from app_privacy_label_consistency_checker.core import CATEGORY_MAP, parse_text


def build(labels=None, sdks=None, data_map=None):
    return parse_input(
        {
            "labels": labels or {"ios": {"declared": []}},
            "sdks": sdks or [],
            "data_map": data_map or [],
        }
    )


def findings(**kwargs):
    return [(f.platform, f.rule, f.type) for f in lint(build(**kwargs))]


def declared(category, tracking=False, purposes=()):
    return {"category": category, "tracking": tracking, "purposes": list(purposes)}


def test_platform_categories_map_to_the_shared_vocabulary():
    assert CATEGORY_MAP["ios"]["Device ID"] == "device_id"
    assert CATEGORY_MAP["android"]["Device or other IDs"] == "device_id"


def test_undeclared_sdk_type_is_high_on_the_platform_missing_it():
    got = findings(
        labels={
            "ios": {"declared": []},
            "android": {"declared": [declared("Device or other IDs", purposes=["analytics"])]},
        },
        sdks=[{"name": "kit", "collects": ["device_id"], "purposes": ["analytics"]}],
    )
    assert got == [("ios", "undeclared", "device_id")]


def test_declared_type_with_no_source_is_unsourced_medium():
    lint_out = lint(build(labels={"ios": {"declared": [declared("Precise Location")]}}))
    assert [(f.severity, f.rule) for f in lint_out] == [("medium", "unsourced")]


def test_the_data_map_counts_as_a_source():
    got = findings(
        labels={"ios": {"declared": [declared("Email Address", purposes=["app_functionality"])]}},
        data_map=[{"type": "email_address", "purposes": ["app_functionality"]}],
    )
    assert got == []


def test_tracking_declared_false_with_a_tracking_sdk_is_high_and_names_the_sdk():
    lint_out = lint(
        build(
            labels={
                "ios": {"declared": [declared("Device ID", tracking=False, purposes=["analytics"])]}
            },
            sdks=[
                {
                    "name": "ads-kit",
                    "collects": ["device_id"],
                    "purposes": ["analytics"],
                    "tracking": True,
                }
            ],
        )
    )
    mismatch = [f for f in lint_out if f.rule == "tracking-mismatch"]
    assert mismatch and mismatch[0].severity == "high" and "ads-kit" in mismatch[0].message


def test_tracking_declared_true_with_no_tracking_source_is_low():
    got = [
        (f.severity, f.rule)
        for f in lint(
            build(
                labels={
                    "ios": {
                        "declared": [
                            declared("Product Interaction", tracking=True, purposes=["analytics"])
                        ]
                    }
                },
                sdks=[
                    {
                        "name": "kit",
                        "collects": ["usage_data"],
                        "purposes": ["analytics"],
                        "tracking": False,
                    }
                ],
            )
        )
    ]
    assert got == [("low", "tracking-unsupported")]


def test_a_declared_purpose_with_no_source_is_medium():
    got = [
        (f.severity, f.rule, f.message)
        for f in lint(
            build(
                labels={
                    "ios": {
                        "declared": [
                            declared("Contacts", purposes=["app_functionality", "marketing"])
                        ]
                    }
                },
                sdks=[{"name": "kit", "collects": ["contacts"], "purposes": ["app_functionality"]}],
            )
        )
    ]
    assert got == [("medium", "purpose-unsupported", "declared purposes with no source: marketing")]


def test_an_sdk_limited_to_one_platform_does_not_affect_the_other():
    data = build(
        labels={
            "ios": {"declared": []},
            "android": {"declared": [declared("Device or other IDs", purposes=["advertising"])]},
        },
        sdks=[
            {
                "name": "ads",
                "collects": ["device_id"],
                "purposes": ["advertising"],
                "tracking": True,
                "platforms": ["android"],
            }
        ],
    )
    # iOS has no finding: the ads SDK does not run there. Android tracks but declares otherwise.
    assert [(f.platform, f.rule) for f in lint(data)] == [("android", "tracking-mismatch")]


def test_findings_are_ordered_high_first_then_platform_and_type():
    data = build(
        labels={"ios": {"declared": []}, "android": {"declared": [declared("Precise location")]}},
        sdks=[{"name": "kit", "collects": ["device_id", "contacts"], "purposes": []}],
    )
    keys = [(RANK_ORDER[f.severity], f.platform, f.type) for f in lint(data)]
    assert keys == sorted(keys)


RANK_ORDER = {"high": 0, "medium": 1, "low": 2}


@pytest.mark.parametrize(
    "data, message",
    [
        ([], "input must be a mapping"),
        ({"sdks": []}, '"labels" must be a mapping'),
        ({"labels": {"windows": {"declared": []}}}, 'unknown platform "windows"'),
        (
            {"labels": {"ios": {"declared": [{"category": "Vibes"}]}}},
            'unknown ios category "Vibes"',
        ),
        (
            {"labels": {"ios": {"declared": [declared("Device ID"), declared("Device ID")]}}},
            'category "Device ID" is declared twice',
        ),
        (
            {
                "labels": {"ios": {"declared": [declared("Device ID")]}},
                "sdks": [{"name": "k", "collects": ["fingerprint"]}],
            },
            'unknown value "fingerprint"',
        ),
        (
            {
                "labels": {"ios": {"declared": [declared("Device ID")]}},
                "sdks": [{"name": "k"}, {"name": "k"}],
            },
            'duplicate name "k"',
        ),
        (
            {"labels": {"ios": {"declared": [{"category": "Device ID", "tracking": "yes"}]}}},
            '"tracking": must be true or false',
        ),
        (
            {
                "labels": {"ios": {"declared": []}},
                "sdks": [{"name": "k", "platforms": ["android"]}],
            },
            'platform "android" has no labels section',
        ),
        (
            {"labels": {"ios": {"declared": []}}, "data_map": [{"type": "shoe_size"}]},
            'unknown type "shoe_size"',
        ),
    ],
)
def test_invalid_input_is_refused_with_the_problem_named(data, message):
    with pytest.raises(PlanError, match=message):
        parse_input(data)


def test_yaml_syntax_errors_are_reported_as_invalid_input():
    with pytest.raises(PlanError, match="not valid YAML or JSON"):
        parse_text("labels: [unclosed")
