"""Tests for src/template_methods_paper/manuscript_variables — {{TOKEN}} generation, no mocks.

Builds real ``docs/manuscript/config.yaml`` / output/data / output/reports
fixtures under ``tmp_path`` rather than mocking file I/O.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest
import yaml

from template_methods_paper.manuscript_variables import (
    CONFIG_HASH_LENGTH,
    PLAN_HASH_TRUNCATION,
    generate_variables,
    save_variables,
)
from template_methods_paper.methods_dsl import (
    GATE_COUNT,
    Dimension,
    ProvenanceTier,
    StepKind,
    Target,
    append_record,
    demo_chain_report,
    target_accepts,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _write_config(project_root) -> None:
    manuscript_dir = project_root / "docs" / "manuscript"
    manuscript_dir.mkdir(parents=True, exist_ok=True)
    config = {
        "paper": {"version": "1.0"},
        "authors": [{"name": "Test Author"}],
        "keywords": ["methods", "controlled systems"],
    }
    (manuscript_dir / "config.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")


def test_generate_variables_draft_mode_without_outputs(tmp_path):
    _write_config(tmp_path)
    variables = generate_variables(tmp_path, require_analysis_outputs=False)
    assert variables["CONFIG_VERSION"] == "1.0"
    assert variables["CONFIG_FIRST_AUTHOR"] == "Test Author"
    assert variables["PBS_STEP_COUNT"] == "N/A"
    assert variables["TOTAL_GATES_RUN"] == "N/A"
    # DSL constants and the live determinism check never depend on output/.
    assert variables["DETERMINISM_CHECK"] == "Yes"
    assert variables["EXAMPLE_METHOD_COUNT"] == "2"
    assert int(variables["DSL_UNIT_COUNT"]) > 0


def test_generate_variables_raises_when_required_outputs_missing(tmp_path):
    _write_config(tmp_path)
    with pytest.raises(FileNotFoundError, match="compiled_plans.json"):
        generate_variables(tmp_path, require_analysis_outputs=True)


def test_generate_variables_reads_compiled_plans_and_reports(tmp_path):
    _write_config(tmp_path)
    data_dir = tmp_path / "output" / "data"
    reports_dir = tmp_path / "output" / "reports"
    data_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    plans = [
        {
            "method_name": "PBSPreparation",
            "method_version": "1.0",
            "target": "human",
            "plan_hash": "a" * 64,
            "step_count": 5,
        },
        {
            "method_name": "SensorCalibrationSweep",
            "method_version": "1.0",
            "target": "automated",
            "plan_hash": "b" * 64,
            "step_count": 4,
        },
    ]
    (data_dir / "compiled_plans.json").write_text(json.dumps(plans), encoding="utf-8")
    (reports_dir / "gate_report.json").write_text(
        json.dumps({"total_gates_run": 8, "total_gates_passed": 8}), encoding="utf-8"
    )
    (reports_dir / "trust_chain_report.json").write_text(
        json.dumps({"chain_length": 3, "verified": True}), encoding="utf-8"
    )

    variables = generate_variables(tmp_path, require_analysis_outputs=True)
    assert variables["PBS_STEP_COUNT"] == "5"
    assert variables["PBS_PLAN_HASH"] == "a" * 12
    assert variables["CALIBRATION_STEP_COUNT"] == "4"
    assert variables["TOTAL_GATES_RUN"] == "8"
    assert variables["TOTAL_GATES_PASSED"] == "8"
    assert variables["TRUST_CHAIN_LENGTH"] == "3"
    assert variables["TRUST_CHAIN_VERIFIED"] == "Yes"


def test_save_variables_writes_json(tmp_path):
    out_path = tmp_path / "nested" / "vars.json"
    result = save_variables({"KEY": "value"}, out_path)
    assert result == out_path
    assert json.loads(out_path.read_text(encoding="utf-8")) == {"KEY": "value"}


def test_generate_variables_missing_config_uses_defaults(tmp_path):
    variables = generate_variables(tmp_path, require_analysis_outputs=False)
    assert variables["CONFIG_VERSION"] == "1.0"
    assert variables["CONFIG_FIRST_AUTHOR"] == "Unknown"


def test_config_lookup_prefers_docs_manuscript_and_falls_back_to_legacy(tmp_path):
    _write_config(tmp_path)
    legacy_dir = tmp_path / "manuscript"
    legacy_dir.mkdir(parents=True, exist_ok=True)
    (legacy_dir / "config.yaml").write_text(
        yaml.safe_dump({"paper": {"version": "0.1"}, "authors": [{"name": "Legacy Author"}]}),
        encoding="utf-8",
    )

    variables = generate_variables(tmp_path, require_analysis_outputs=False)
    assert variables["CONFIG_VERSION"] == "1.0"
    assert variables["CONFIG_FIRST_AUTHOR"] == "Test Author"

    # A legacy-only layout still works for projects that have not migrated.
    (tmp_path / "docs" / "manuscript" / "config.yaml").unlink()
    legacy_variables = generate_variables(tmp_path, require_analysis_outputs=False)
    assert legacy_variables["CONFIG_VERSION"] == "0.1"
    assert legacy_variables["CONFIG_FIRST_AUTHOR"] == "Legacy Author"


def test_generate_variables_reads_repository_manuscript_config():
    variables = generate_variables(PROJECT_ROOT, require_analysis_outputs=False)
    assert variables["CONFIG_VERSION"] == "2.0.0"
    assert variables["CONFIG_FIRST_AUTHOR"] == "Daniel Ari Friedman"
    assert "controlled methods" in variables["CONFIG_KEYWORDS"]
    assert variables["CONFIG_HASH"] != "N/A"


def test_committed_manuscript_variables_match_current_config_and_plans():
    config_path = PROJECT_ROOT / "docs" / "manuscript" / "config.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    committed = json.loads((PROJECT_ROOT / "output" / "data" / "manuscript_variables.json").read_text(encoding="utf-8"))
    plans = json.loads((PROJECT_ROOT / "output" / "data" / "compiled_plans.json").read_text(encoding="utf-8"))
    by_name = {plan["method_name"]: plan for plan in plans}

    assert committed["CONFIG_VERSION"] == config["paper"]["version"]
    assert committed["CONFIG_HASH"] == hashlib.sha256(config_path.read_bytes()).hexdigest()[:CONFIG_HASH_LENGTH]
    assert committed["PBS_PLAN_HASH"] == by_name["PBSPreparation"]["plan_hash"][:PLAN_HASH_TRUNCATION]
    assert committed["CALIBRATION_PLAN_HASH"] == by_name["SensorCalibrationSweep"]["plan_hash"][:PLAN_HASH_TRUNCATION]


def test_committed_resolved_manuscript_matches_committed_variables(tmp_path):
    from infrastructure.rendering.manuscript_injection import (
        write_resolved_manuscript_tree,
    )

    shutil.copytree(PROJECT_ROOT / "docs" / "manuscript", tmp_path / "docs" / "manuscript")
    variables = json.loads((PROJECT_ROOT / "output" / "data" / "manuscript_variables.json").read_text(encoding="utf-8"))
    write_resolved_manuscript_tree(tmp_path, variables)

    committed_dir = PROJECT_ROOT / "output" / "manuscript"
    generated_dir = tmp_path / "output" / "manuscript"
    for committed in sorted(committed_dir.iterdir()):
        if committed.suffix not in {".md", ".yaml", ".bib"}:
            continue
        generated = generated_dir / committed.name
        assert generated.is_file(), f"fresh hydration produced no {committed.name}"
        assert generated.read_text(encoding="utf-8") == committed.read_text(encoding="utf-8"), (
            f"committed manuscript copy drifted from variables: {committed.name}"
        )


def test_claim_ledger_constants_match_live_source() -> None:
    payload = yaml.safe_load((PROJECT_ROOT / "data" / "claim_ledger.yaml").read_text(encoding="utf-8"))
    claims = {claim["claim_id"]: claim["value"] for claim in payload["claims"]}

    assert claims["validation-gate-count"] == GATE_COUNT
    assert claims["plan-hash-truncation-length"] == PLAN_HASH_TRUNCATION
    assert claims["genesis-hash-length"] == len(append_record((), "k", "v", ProvenanceTier.DECLARED)[0].prev_hash)
    assert claims["automated-only-step-kind-count"] == sum(
        1 for kind in StepKind if not target_accepts(Target.HUMAN, kind)
    )
    assert claims["demo-trust-chain-length"] == demo_chain_report()["chain_length"]
    assert claims["controlled-dimension-count"] == len(Dimension)
    assert claims["config-hash-prefix-length"] == CONFIG_HASH_LENGTH
