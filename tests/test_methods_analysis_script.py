"""Tests for scripts/methods_analysis.py — the thin orchestrator."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

_SCRIPT_PATH = Path(__file__).resolve().parent.parent / "scripts" / "methods_analysis.py"
_PROJECT_ROOT = _SCRIPT_PATH.parent.parent
_spec = importlib.util.spec_from_file_location("methods_analysis_script", _SCRIPT_PATH)
assert _spec is not None and _spec.loader is not None
methods_analysis_script = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("methods_analysis_script", methods_analysis_script)
_spec.loader.exec_module(methods_analysis_script)


def test_committed_analysis_outputs_match_fresh_run(tmp_path):
    """Negative control for committed-output drift: regenerate and compare."""
    methods_analysis_script.run_methods_analysis(tmp_path)
    generated_root = tmp_path / "output"
    committed_root = _PROJECT_ROOT / "output"
    relative_paths = [
        "data/compiled_plans.json",
        "data/pbspreparation_worklist.md",
        "data/pbspreparation_plan.csv",
        "data/pbspreparation_graph.mmd",
        "data/pbspreparation_plan.json",
        "data/sensorcalibrationsweep_worklist.md",
        "data/sensorcalibrationsweep_plan.csv",
        "data/sensorcalibrationsweep_graph.mmd",
        "data/sensorcalibrationsweep_plan.json",
        "reports/gate_report.json",
        "reports/trust_chain_report.json",
        "figures/figure_registry.json",
    ]
    for relative in relative_paths:
        committed = committed_root / relative
        generated = generated_root / relative
        assert committed.is_file(), f"missing committed output: {relative}"
        assert committed.read_text(encoding="utf-8") == generated.read_text(encoding="utf-8"), (
            f"committed output drifted from source: {relative}"
        )

    for plan_path in sorted((committed_root / "data").glob("*_plan.json")):
        payload = json.loads(plan_path.read_text(encoding="utf-8"))
        assert "parameters" in payload
        assert payload["resources"]
        assert all("depends_on" in step for step in payload["steps"])


def test_run_methods_analysis_writes_expected_artifacts(tmp_path):
    written = methods_analysis_script.run_methods_analysis(tmp_path)
    assert all(path.exists() for path in written)

    names = {path.name for path in written}
    assert "compiled_plans.json" in names
    assert "gate_report.json" in names
    assert "trust_chain_report.json" in names
    assert "step_counts.png" in names
    assert "figure_registry.json" in names
    assert "pbspreparation_worklist.md" in names
    assert "pbspreparation_plan.csv" in names
    assert "pbspreparation_graph.mmd" in names
    assert "pbspreparation_plan.json" in names


def test_run_methods_analysis_compiled_plans_content(tmp_path):
    methods_analysis_script.run_methods_analysis(tmp_path)
    plans_path = tmp_path / "output" / "data" / "compiled_plans.json"
    plans = json.loads(plans_path.read_text(encoding="utf-8"))
    assert {p["method_name"] for p in plans} == {"PBSPreparation", "SensorCalibrationSweep"}
    for plan in plans:
        assert len(plan["plan_hash"]) == 64


def test_run_methods_analysis_gate_report_all_passed(tmp_path):
    methods_analysis_script.run_methods_analysis(tmp_path)
    gate_report = json.loads((tmp_path / "output" / "reports" / "gate_report.json").read_text(encoding="utf-8"))
    assert gate_report["total_gates_run"] == gate_report["total_gates_passed"]
    assert gate_report["total_gates_run"] == 8  # 2 methods x 4 gates each


def test_run_methods_analysis_trust_chain_verified(tmp_path):
    methods_analysis_script.run_methods_analysis(tmp_path)
    trust_report = json.loads((tmp_path / "output" / "reports" / "trust_chain_report.json").read_text(encoding="utf-8"))
    assert trust_report == {"chain_length": 3, "verified": True}


def test_run_methods_analysis_registry_binds_real_figure(tmp_path):
    written = methods_analysis_script.run_methods_analysis(tmp_path)
    registry = tmp_path / "output" / "figures" / "figure_registry.json"
    payload = json.loads(registry.read_text(encoding="utf-8"))

    assert registry in written
    assert payload["schema_version"] == "template-methods-paper-figure-registry-v1"
    assert payload["figures"] == [
        {
            "caption": "Step counts for each deterministically compiled example method.",
            "filename": "step_counts.png",
            "generated_by": "scripts.methods_analysis.run_methods_analysis",
            "label": "fig:step_counts",
            "metadata": {
                "alt_text": (
                    "Two vertical bars compare the compiled step counts for PBS preparation "
                    "and sensor calibration; the PBS-preparation plan contains the taller bar (5 vs 4 steps)."
                )
            },
        }
    ]
    assert (registry.parent / "step_counts.png").is_file()


def test_missing_step_count_figure_cannot_write_registry(tmp_path):
    registry = tmp_path / "output" / "figures" / "figure_registry.json"

    try:
        methods_analysis_script.write_generated_figure_registry(
            registry,
            methods_analysis_script.METHODS_FIGURE_SPECS,
            [],
            schema_version=methods_analysis_script.FIGURE_REGISTRY_SCHEMA,
        )
    except ValueError as exc:
        assert "missing generated figure file(s): step_counts.png" in str(exc)
    else:
        raise AssertionError("incomplete generated figure set was accepted")

    assert not registry.exists()


def test_deleted_step_count_figure_is_rejected(tmp_path):
    methods_analysis_script.run_methods_analysis(tmp_path)
    figure = tmp_path / "output" / "figures" / "step_counts.png"
    figure.unlink()

    try:
        methods_analysis_script.write_generated_figure_registry(
            tmp_path / "negative" / "figure_registry.json",
            methods_analysis_script.METHODS_FIGURE_SPECS,
            [figure],
            schema_version=methods_analysis_script.FIGURE_REGISTRY_SCHEMA,
        )
    except ValueError as exc:
        assert "generated figure path(s) do not exist: step_counts.png" in str(exc)
    else:
        raise AssertionError("deleted generated figure was accepted")
