"""Tests for src.methods_dsl.compiler — deterministic compilation."""

from __future__ import annotations

import pytest

from template_methods_paper.methods_dsl.compiler import (
    CycleError,
    MethodValidationError,
    compile_method,
    topological_order,
)


def test_topological_order_linear(linear_method):
    order = topological_order(linear_method)
    assert [s.step_id for s in order] == [1, 2, 3]


def test_topological_order_diamond_deterministic_tiebreak(diamond_method):
    order = topological_order(diamond_method)
    # Both 2 and 3 become ready simultaneously after 1; the deterministic
    # tie-break (ascending step_id) must always pick 2 before 3.
    assert [s.step_id for s in order] == [1, 2, 3, 4]


def test_topological_order_raises_cycle_error(cyclic_method):
    with pytest.raises(CycleError, match="cyclic dependency"):
        topological_order(cyclic_method)


def test_compile_method_produces_plan_with_correct_step_count(linear_method):
    plan = compile_method(linear_method)
    assert plan.method_name == "LinearDemo"
    assert len(plan.steps) == 3
    assert [s.order for s in plan.steps] == [0, 1, 2]


def test_compile_method_raises_on_invalid_method(cyclic_method):
    with pytest.raises(MethodValidationError, match="failed validation"):
        compile_method(cyclic_method)


def test_compile_method_raises_on_target_mismatch(target_mismatch_method):
    with pytest.raises(MethodValidationError) as exc_info:
        compile_method(target_mismatch_method)
    assert exc_info.value.method_name == "TargetMismatch"
    assert any(not g.passed for g in exc_info.value.gate_results)


def test_compile_method_is_deterministic(linear_method):
    """Negative control for BPL's determinism guarantee: same Method -> same plan_hash, every time."""
    hashes = {compile_method(linear_method).plan_hash for _ in range(5)}
    assert len(hashes) == 1


def test_plan_hash_includes_method_parameters_and_resources(linear_method):
    """Distinct method parameters or resources must not collide on identity."""
    from dataclasses import replace

    from template_methods_paper.methods_dsl.model import Parameter, Resource
    from template_methods_paper.methods_dsl.units import Quantity

    baseline = compile_method(linear_method)
    different_parameter = compile_method(
        replace(
            linear_method,
            parameters=(Parameter("final_volume", Quantity(1.0, "mL"), "Target volume"),),
        )
    )
    different_resource = compile_method(
        replace(
            linear_method,
            resources=(Resource("Flask", kind="container", capacity=Quantity(2.0, "L")),),
        )
    )

    assert baseline.plan_hash != different_parameter.plan_hash
    assert baseline.plan_hash != different_resource.plan_hash
    assert different_parameter.to_canonical_dict()["parameters"] == [
        {
            "name": "final_volume",
            "quantity": {"value": 1.0, "unit": "mL"},
            "description": "Target volume",
        }
    ]
    assert different_resource.to_canonical_dict()["resources"] == [
        {
            "name": "Flask",
            "kind": "container",
            "capacity": {"value": 2.0, "unit": "L"},
        }
    ]


def test_plan_hash_changes_with_step_order_change(linear_method, diamond_method):
    """Different methods must not collide (negative control for the hash itself)."""
    assert compile_method(linear_method).plan_hash != compile_method(diamond_method).plan_hash


def test_plan_to_canonical_dict_matches_hash_inputs(linear_method):
    plan = compile_method(linear_method)
    canonical = plan.to_canonical_dict()
    assert canonical["method_name"] == "LinearDemo"
    assert len(canonical["steps"]) == 3
    assert canonical["steps"][0]["order"] == 0
    # Dependencies are retained so the exported JSON stays the exact hash input.
    assert canonical["steps"][1]["depends_on"] == [1]
    assert plan.steps[1].depends_on == (1,)


def test_plan_hash_includes_step_dependencies():
    """Two DAGs with the same scheduled order but different edges must not collide."""
    from template_methods_paper.methods_dsl.model import Method, Step
    from template_methods_paper.methods_dsl.vocabulary import StepKind, Target

    def method(third_depends_on: int) -> Method:
        return Method(
            name="DependencySensitive",
            version="1.0",
            target=Target.HUMAN,
            steps=(
                Step(step_id=1, name="A", kind=StepKind.ADD, target=Target.HUMAN),
                Step(step_id=2, name="B", kind=StepKind.MIX, target=Target.HUMAN),
                Step(step_id=3, name="C", kind=StepKind.VALIDATE, target=Target.HUMAN, depends_on=(third_depends_on,)),
            ),
        )

    plan_a = compile_method(method(1))
    plan_b = compile_method(method(2))
    assert [s.step_id for s in plan_a.steps] == [s.step_id for s in plan_b.steps]
    assert plan_a.plan_hash != plan_b.plan_hash


def test_plan_json_reencodes_to_plan_hash(linear_method):
    """The canonical JSON export must reproduce the plan hash it documents."""
    import hashlib

    from template_methods_paper.methods_dsl.export import to_json

    plan = compile_method(linear_method)
    assert hashlib.sha256(to_json(plan).encode("utf-8")).hexdigest() == plan.plan_hash
