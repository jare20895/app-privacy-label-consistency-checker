import json
from pathlib import Path

from app_privacy_label_consistency_checker.cli import main

ROOT = Path(__file__).resolve().parent.parent
EX = ROOT / "examples"


def test_markdown_golden(capsys):
    assert main([str(EX / "sample-input.yaml")]) == 1
    assert capsys.readouterr().out == (EX / "expected-report.md").read_text(encoding="utf-8")


def test_json_golden(capsys):
    assert main([str(EX / "sample-input.yaml"), "--format", "json"]) == 1
    assert capsys.readouterr().out == (EX / "expected-report.json").read_text(encoding="utf-8")


def test_out_writes_the_file_only(tmp_path, capsys):
    target = tmp_path / "report.json"
    assert main([str(EX / "sample-input.yaml"), "--format", "json", "--out", str(target)]) == 1
    assert capsys.readouterr().out == ""
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert sorted(payload["platforms"]) == ["android", "ios"]


def test_fail_on_controls_the_exit_code(tmp_path):
    path = tmp_path / "p.yaml"
    path.write_text(
        "labels:\n  ios:\n    declared:\n      - category: Precise Location\n", encoding="utf-8"
    )
    assert main([str(path)]) == 0  # the only finding is medium
    assert main([str(path), "--fail-on", "medium"]) == 1


def test_a_consistent_input_exits_zero(tmp_path, capsys):
    path = tmp_path / "ok.yaml"
    path.write_text("labels:\n  ios:\n    declared: []\nsdks: []\n", encoding="utf-8")
    assert main([str(path)]) == 0
    assert "Findings: 0" in capsys.readouterr().out


def test_invalid_input_exits_two(capsys):
    assert main([str(EX / "invalid-input.yaml")]) == 2
    assert 'unknown value "fingerprint"' in capsys.readouterr().err


def test_a_missing_file_exits_two(tmp_path, capsys):
    assert main([str(tmp_path / "nope.yaml")]) == 2
    assert "cannot read" in capsys.readouterr().err
