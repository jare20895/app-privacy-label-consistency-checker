# Validation

Run from the project folder on Linux with Python 3.12.3 in a fresh virtualenv. Dependencies: PyYAML (runtime, declared in `pyproject.toml`), pytest 9.1.1 and ruff 0.17.2 (checks only). The input is synthetic.

## Commands Run

```bash
python3 -m venv <venv> && <venv>/bin/pip install "PyYAML>=6.0" pytest ruff
PYTHONPATH=src <venv>/bin/python -m pytest -q
<venv>/bin/ruff check src tests
PYTHONPATH=src <venv>/bin/python -m app_privacy_label_consistency_checker examples/sample-input.yaml
PYTHONPATH=src <venv>/bin/python -m app_privacy_label_consistency_checker examples/sample-input.yaml --format json
PYTHONPATH=src <venv>/bin/python -m app_privacy_label_consistency_checker examples/edge-case-input.yaml
PYTHONPATH=src <venv>/bin/python -m app_privacy_label_consistency_checker examples/invalid-input.yaml
python3 -m venv <venv2> && <venv2>/bin/pip install .                                  # fresh virtualenv, non-editable
<venv2>/bin/app-privacy-label-consistency-checker examples/sample-input.yaml --format json   # diffed with the golden
```

## Output Produced

Tests:

```
27 passed in 0.03s
```

Lint:

```
All checks passed!
```

Sample (`examples/sample-input.yaml`), exit status 1. The Markdown report is `examples/expected-report.md`, and the JSON is `examples/expected-report.json`:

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

Edge cases (`examples/edge-case-input.yaml`), exit status 1:

```
# App privacy label consistency

## android

Findings: 2 (high 0, medium 2, low 0).

| Severity | Type | Rule | Message |
| --- | --- | --- | --- |
| medium | contacts | purpose-unsupported | declared purposes with no source: marketing |
| medium | name | unsourced | declared on the label but no SDK or data map entry collects it |

## ios

Findings: 1 (high 1, medium 0, low 0).

| Severity | Type | Rule | Message |
| --- | --- | --- | --- |
| high | contacts | undeclared | collected by contacts-sync-kit but not declared on the label |

This is a review aid. It is not a legal assessment.
```

Invalid input (`examples/invalid-input.yaml`), exit status 2:

```
error: sdk "mystery-kit" "collects": unknown value "fingerprint"
```

Installed command: `pip install .` into a fresh virtualenv succeeded. The installed command produced Markdown and JSON identical to the goldens.

## Why the output is correct

- iOS has no device ID declaration, but `analytics-kit` collects `device_id` on every platform, so iOS gets an `undeclared` finding. Android declares it, so Android does not. The ads SDK runs only on Android, so it does not affect iOS.
- Android declares `device_id` and `usage_data` as not used for tracking, and `analytics-kit` and `android-ads-kit` track, so Android gets two `tracking-mismatch` findings.
- iOS declares precise location, and no source collects it, so the finding is `unsourced`. Email on both platforms is declared and sourced, so it has no finding.
- In the edge case, contacts is declared on Android with the purposes app_functionality and marketing; the SDK supports only app_functionality, so marketing is `purpose-unsupported`. The same SDK is undeclared on iOS.
- The invalid input names the SDK and the value, and exits 2.

## Environment

- Python 3.12.3. The package declares `requires-python >= 3.11`; only this version was run.

## Not Verified

- Real store labels or SDK inventories. The inputs are invented.
- Python versions other than the one above.
- The demo recording. The Markdown sample report is the only demo.
