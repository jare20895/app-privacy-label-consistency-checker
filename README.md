# app-privacy-label-consistency-checker

App store privacy labels are answered once, by hand. SDKs and data flows change with every release. `app-privacy-label-consistency-checker` compares the label answers for each platform with an SDK inventory and the app's data map, and reports where they disagree: a type that an SDK collects but the label does not declare; a type the label declares that nothing collects; a tracking answer that a tracking SDK contradicts; a declared purpose that no source supports.

It is a review aid. It works from the files you give it, not from the app, the store, or the network. A finding is a question for a person to answer. It is not a legal assessment, and a clean report does not mean the labels are accurate.

## Input

One YAML or JSON file with three sections:

```yaml
labels:
  ios:
    declared:
      - category: Device ID            # the platform's own category name
        tracking: false
        purposes: [analytics]
  android:
    declared:
      - category: Device or other IDs
        tracking: false
        purposes: [analytics]
sdks:
  - name: analytics-kit
    collects: [device_id, usage_data] # shared vocabulary, below
    purposes: [analytics]
    tracking: true
  - name: android-ads-kit
    collects: [device_id]
    purposes: [advertising]
    tracking: true
    platforms: [android]              # optional; default is every platform in labels
data_map:
  - type: email_address
    purposes: [app_functionality]
    tracking: false
```

- `labels` is required. Each platform is `ios` or `android`, with a `declared` list. A category name must be one the platform's mapping knows (see `CATEGORY_MAP` in `src/app_privacy_label_consistency_checker/core.py`); each category may appear once.
- `sdks` and `data_map` are optional. Every type they name must be in the shared vocabulary: `email_address`, `phone_number`, `name`, `physical_address`, `device_id`, `usage_data`, `precise_location`, `coarse_location`, `contacts`.
- `tracking` and `purposes` default to `false` and an empty list.

Input problems are reported by name and field, with exit 2.

## Rules

Each platform is checked on its own.

| Rule | Severity | Fires when |
| --- | --- | --- |
| `undeclared` | high | an SDK or the data map collects a type the label does not declare |
| `tracking-mismatch` | high | the label says not used for tracking, but a tracking SDK collects the type |
| `unsourced` | medium | the label declares a type that no SDK or data map entry collects |
| `purpose-unsupported` | medium | a declared purpose appears on no source for that type |
| `tracking-unsupported` | low | the label says used for tracking, but no tracking SDK collects the type |

Findings are ordered by severity, then platform, then type, so reports diff cleanly.

## Usage

```bash
app-privacy-label-consistency-checker INPUT.yaml [--format md|json] [--out FILE] [--fail-on high|medium|low]
```

Or, from the project folder without installing:

```bash
PYTHONPATH=src python3 -m app_privacy_label_consistency_checker examples/sample-input.yaml
```

- Markdown is the default. It has one section per platform. `--format json` gives a summary and the findings for each platform.
- `--fail-on` sets the lowest severity that fails the run. The default is `high`.
- Exit 0 when no finding is at or above `--fail-on`; 1 when one is; 2 for invalid input or a file that cannot be read.

## Examples

- `examples/sample-input.yaml`: an analytics SDK collecting device IDs that iOS does not declare; a tracking SDK on Android against labels that say no tracking; an ads SDK that runs only on Android. `examples/expected-report.md` and `examples/expected-report.json` are its output.
- `examples/edge-case-input.yaml`: an empty iOS declaration, a contacts SDK that iOS does not declare, a purpose with no source, and a type declared with no source.
- `examples/invalid-input.yaml`: an SDK that collects a type outside the vocabulary; exit 2.

## Non-goals

- No legal advice and no jurisdiction-specific compliance decisions.
- No reading of the app, the store listing, or any live service.
- No real personal data. The examples are synthetic.

## Limits

- The checks compare the answers you give. They do not verify that an SDK's own declaration is accurate.
- Category maps cover the common categories only. An unmapped category is refused, so a new store category needs a mapping before it can be checked.
- Matching is by vocabulary type. Two SDKs that describe the same data differently are compared only if both map to the same type.

## Tests and checks

```bash
pip install ".[dev]"   # or: pip install . pytest ruff
PYTHONPATH=src python3 -m pytest -q
ruff check src tests
```

## License

MIT. See `LICENSE`.
