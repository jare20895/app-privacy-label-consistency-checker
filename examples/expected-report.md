# App privacy label consistency

## android

Findings: 2 (high 2, medium 0, low 0).

| Severity | Type | Rule | Message |
| --- | --- | --- | --- |
| high | device_id | tracking-mismatch | label says not used for tracking, but analytics-kit, android-ads-kit tracks it |
| high | usage_data | tracking-mismatch | label says not used for tracking, but analytics-kit tracks it |

## ios

Findings: 2 (high 1, medium 1, low 0).

| Severity | Type | Rule | Message |
| --- | --- | --- | --- |
| high | device_id | undeclared | collected by analytics-kit but not declared on the label |
| medium | precise_location | unsourced | declared on the label but no SDK or data map entry collects it |

This is a review aid. It is not a legal assessment.
