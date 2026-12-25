"""Tests for src.methods_dsl.export — worklist/CSV/Mermaid/JSON exporters."""

from __future__ import annotations

import hashlib
import json

from template_methods_paper.methods_dsl.compiler import compile_method
from template_methods_paper.methods_dsl.export import (
    EXPORT_RECEIPT_SCHEMA,
    export_receipt,
    to_csv_rows,
    to_json,
    to_mermaid,
    to_worklist_markdown,
    write_all_exports,
    write_csv,
    write_json,
    write_json_report,
)


def test_to_worklist_markdown_numbers_steps_in_order(linear_method):
    plan = compile_method(linear_method)
    text = to_worklist_markdown(plan)
    assert "1. **Add water**" in text
    assert "2. **Mix**" in text
    assert "3. **Validate**" in text


def test_to_csv_rows_header_and_row_count(linear_method):
    plan = compile_method(linear_method)
    rows = to_csv_rows(plan)
    assert rows[0] == "order,step_id,name,kind,target"
    assert len(rows) == 1 + len(plan.steps)


def test_to_csv_rows_escapes_embedded_quotes():
    from template_methods_paper.methods_dsl.model import Method, Step
    from template_methods_paper.methods_dsl.vocabulary import StepKind, Target

    method = Method(
        name="QuoteTest",
        version="1.0",
        target=Target.HUMAN,
        steps=(Step(step_id=1, name='Say "hello"', kind=StepKind.ANNOTATE, target=Target.HUMAN),),
    )
    plan = compile_method(method)
    rows = to_csv_rows(plan)
    assert '""hello""' in rows[1]


def test_write_csv_writes_file(linear_method, tmp_path):
    plan = compile_method(linear_method)
    path = write_csv(plan, tmp_path / "nested" / "plan.csv")
    assert path.exists()
    assert path.read_text(encoding="utf-8").splitlines()[0] == "order,step_id,name,kind,target"


def test_to_mermaid_contains_actual_dependency_edges(diamond_method):
    plan = compile_method(diamond_method)
    text = to_mermaid(plan)
    assert text.startswith("flowchart TD")
    for step in plan.steps:
        assert f"S{step.step_id}[" in text
    assert "    S1 --> S2" in text
    assert "    S1 --> S3" in text
    assert "    S2 --> S4" in text
    assert "    S3 --> S4" in text
    assert "    S2 --> S3" not in text
    assert text.count("-->") == 4


def test_to_mermaid_omits_edges_between_independent_steps():
    from template_methods_paper.methods_dsl.model import Method, Step
    from template_methods_paper.methods_dsl.vocabulary import StepKind, Target

    method = Method(
        name="Independent",
        version="1.0",
        target=Target.HUMAN,
        steps=(
            Step(step_id=1, name="First", kind=StepKind.ADD, target=Target.HUMAN),
            Step(step_id=2, name="Second", kind=StepKind.MIX, target=Target.HUMAN),
        ),
    )
    text = to_mermaid(compile_method(method))
    assert "S1[" in text
    assert "S2[" in text
    assert "-->" not in text


def test_to_json_round_trips_and_matches_plan_hash_input(linear_method):
    plan = compile_method(linear_method)
    payload = json.loads(to_json(plan))
    assert payload == plan.to_canonical_dict()
    assert hashlib.sha256(to_json(plan).encode("utf-8")).hexdigest() == plan.plan_hash


def test_export_receipt_pins_exact_schema_and_surface(linear_method):
    plan = compile_method(linear_method)
    assert export_receipt(plan) == {
        "schema": EXPORT_RECEIPT_SCHEMA,
        "method_name": "LinearDemo",
        "method_version": "1.0",
        "plan_hash": plan.plan_hash,
        "step_count": 3,
        "formats": ["markdown", "csv", "mermaid", "json"],
    }


def test_write_json_writes_file(linear_method, tmp_path):
    plan = compile_method(linear_method)
    path = write_json(plan, tmp_path / "out" / "plan.json")
    assert path.exists()
    assert json.loads(path.read_text(encoding="utf-8")) == plan.to_canonical_dict()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == plan.plan_hash


def test_write_all_exports_sanitizes_unsafe_method_names(tmp_path):
    from template_methods_paper.methods_dsl.model import Method, Step
    from template_methods_paper.methods_dsl.vocabulary import StepKind, Target

    method = Method(
        name="../../escape with spaces\\and..dots",
        version="1.0",
        target=Target.HUMAN,
        steps=(Step(step_id=1, name="Go", kind=StepKind.ADD, target=Target.HUMAN),),
    )
    plan = compile_method(method)
    data_dir = tmp_path / "data"
    paths = write_all_exports(plan, data_dir)

    assert len(paths) == 4
    assert all(path.exists() for path in paths)
    assert all(path.resolve().is_relative_to(data_dir.resolve()) for path in paths)
    assert all(path.parent == data_dir for path in paths)


def test_write_all_exports_writes_four_files_in_order(linear_method, tmp_path):
    plan = compile_method(linear_method)
    paths = write_all_exports(plan, tmp_path / "data")
    assert len(paths) == 4
    assert all(p.exists() for p in paths)
    names = [p.name for p in paths]
    assert names == ["lineardemo_worklist.md", "lineardemo_plan.csv", "lineardemo_graph.mmd", "lineardemo_plan.json"]


def test_write_json_report_writes_dict_payload(tmp_path):
    path = write_json_report({"total_gates_run": 8, "total_gates_passed": 8}, tmp_path / "reports" / "gate_report.json")
    assert path.exists()
    assert json.loads(path.read_text(encoding="utf-8")) == {"total_gates_run": 8, "total_gates_passed": 8}


def test_write_json_report_writes_list_payload(tmp_path):
    payload = [{"method_name": "A", "step_count": 1}]
    path = write_json_report(payload, tmp_path / "data" / "compiled_plans.json")
    assert json.loads(path.read_text(encoding="utf-8")) == payload
