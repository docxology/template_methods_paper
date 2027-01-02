"""Standalone hydration, local links and citation checks with real files."""

import json
import shutil
from pathlib import Path

import pytest
import yaml

from scripts._docxology_standard.manuscript import (
    render_manuscript,
    validate_manuscript,
)
from scripts._docxology_standard.snapshots import broken_links, rebase_links
from scripts._docxology_standard.versioning import check_versioning
from scripts.z_generate_manuscript_variables import hydrate

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def manuscript(tmp_path: Path) -> Path:
    base = Path("docs/manuscript")
    shutil.copytree(ROOT / base, tmp_path / base)
    for name in ("data/compiled_plans.json", "data/manuscript_variables.json",
                 "figures/step_counts.png", "reports/gate_report.json", "reports/trust_chain_report.json"):
        target = tmp_path / "output" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "output" / name, target)
    return tmp_path


def _failures(root: Path) -> set[str]:
    return {item["check"] for item in validate_manuscript(root) if item["status"] == "fail"}


def test_fresh_snapshot_matches_every_committed_section(manuscript: Path) -> None:
    directory = manuscript / "docs/manuscript/resolved"
    expected = {p.name: p.read_bytes() for p in directory.glob("*.md")}
    shutil.rmtree(directory)
    hydrate(manuscript, snapshot_only=True)
    assert expected and {p.name: p.read_bytes() for p in directory.glob("*.md")} == expected
    assert not _failures(manuscript)


def test_render_follows_edited_template(manuscript: Path) -> None:
    section = manuscript / "docs/manuscript/03_results.md"
    section.write_text(section.read_text() + "\nRevised count {{PBS_STEP_COUNT}}.\n")
    assert "manuscript.hydration" in _failures(manuscript)
    hydrate(manuscript)
    saved = json.loads((manuscript / "output/data/manuscript_variables.json").read_text())
    expected = f"Revised count {saved['PBS_STEP_COUNT']}."
    for directory in ("docs/manuscript/resolved", "output/manuscript"):
        assert expected in (manuscript / directory / section.name).read_text()

    output = manuscript / "output/manuscript"
    render_manuscript(manuscript, formats=("md",))
    combined = (output / "_combined_manuscript.md").read_text()
    assert expected in combined
    assert "](../figures/step_counts.png){#fig:step_counts}" in combined
    assert "](../../docs/manuscript/references.bib)" in combined
    assert "](../../../output/figures/step_counts.png)" in (section.parent / "resolved" / section.name).read_text()


def test_draft_only_updates_the_output_tree(manuscript: Path) -> None:
    directory = manuscript / "docs/manuscript/resolved"
    originals = {path.name: path.read_bytes() for path in directory.glob("*.md")}
    (manuscript / "output/data/compiled_plans.json").unlink()
    hydrate(manuscript, allow_draft=True)
    assert "N/A" in (manuscript / "output/manuscript/03_results.md").read_text(encoding="utf-8")
    assert originals and {path.name: path.read_bytes() for path in directory.glob("*.md")} == originals
    assert "manuscript.hydration" in _failures(manuscript)


def test_analysis_only_change_requires_full_hydration(manuscript: Path) -> None:
    hydrate(manuscript, snapshot_only=True)
    assert not _failures(manuscript)
    report = manuscript / "output/reports/gate_report.json"
    data = json.loads(report.read_text(encoding="utf-8"))
    data["total_gates_passed"] -= 1
    report.write_text(json.dumps(data), encoding="utf-8")

    assert "manuscript.hydration" in _failures(manuscript)
    with pytest.raises(ValueError, match="TOTAL_GATES_PASSED"):
        hydrate(manuscript, snapshot_only=True)
    hydrate(manuscript)
    assert not _failures(manuscript)
    expected = f"{data['total_gates_passed']} of {data['total_gates_run']} staged-gate evaluations"
    for directory in ("docs/manuscript/resolved", "output/manuscript"):
        assert expected in (manuscript / directory / "03_results.md").read_text(encoding="utf-8")
    render_manuscript(manuscript, formats=("md",))
    assert expected in (manuscript / "output/manuscript/_combined_manuscript.md").read_text(encoding="utf-8")


def test_rebasing_preserves_examples_and_parentheses(tmp_path: Path) -> None:
    destination = tmp_path / "resolved"
    destination.mkdir()
    asset = tmp_path / "plot(1).png"
    asset.write_bytes(b"linked asset")
    examples = (
        "Inline `[example](missing.md)` and ``[example](also-missing.md)``.\n"
        "```md\n[example](not-a-target.md)\n```\n"
        "~~~\n[example](not-a-target.md)\n~~~\n"
    )
    remote = "[site](https://example.org/a(b)) [section](#title)\n"
    image = '![plot](plot(1).png?size=small#panel "Caption"){#fig:plot}\n'
    text = rebase_links(examples + remote + image, tmp_path, destination)
    assert text == examples + remote + image.replace("plot(1).png", "../plot(1).png")
    document = destination / "test.md"
    document.write_text(text, encoding="utf-8")
    assert broken_links(tmp_path, document) == []
    asset.unlink()
    assert broken_links(tmp_path, document) == ["resolved/test.md -> ../plot(1).png"]


def test_links_must_resolve_inside_the_checkout(manuscript: Path) -> None:
    (manuscript / "output/figures/step_counts.png").unlink()
    assert "manuscript.links" in _failures(manuscript)
    with pytest.raises(ValueError, match="manuscript.links"):
        render_manuscript(manuscript, formats=("md",))


def test_hydration_rejects_write_outside_resolved(manuscript: Path) -> None:
    config = manuscript / "docs/manuscript/config.yaml"
    config.write_text(config.read_text().replace("resolved/03_results.md", "resolved/../03_results.md"))
    source = config.parent / "03_results.md"
    original = source.read_bytes()
    with pytest.raises(ValueError, match="expected resolved"):
        hydrate(manuscript)
    assert source.read_bytes() == original


def test_snapshot_replay_rejects_a_redirected_destination(manuscript: Path) -> None:
    directory = manuscript / "docs/manuscript/resolved"
    saved = manuscript / "saved-sections"
    directory.rename(saved)
    directory.symlink_to(saved, target_is_directory=True)
    original = {p.name: p.read_bytes() for p in saved.glob("*.md")}
    with pytest.raises(ValueError, match="snapshot destination"):
        hydrate(manuscript, snapshot_only=True)
    assert original == {p.name: p.read_bytes() for p in saved.glob("*.md")}


def test_citation_describes_source_without_dating_an_unpublished_release() -> None:
    assert check_versioning(ROOT)["ok"]
    publication = yaml.safe_load((ROOT / "docs/manuscript/config.yaml").read_text())["publication"]
    citation = yaml.safe_load((ROOT / "CITATION.cff").read_text())
    assert citation["doi"] == publication["doi"] != publication["version_doi"]
    assert json.loads((ROOT / "codemeta.json").read_text())["identifier"] == publication["doi"]
    deposits = json.loads((ROOT / ".zenodo.json").read_text())["related_identifiers"]
    assert any(item["relation"] == "isVersionOf" and item["identifier"] == publication["doi"] for item in deposits)
    assert citation["version"] == publication["intended_version"]
    if publication["release_status"] == "unreleased":
        assert "date-released" not in citation


@pytest.mark.parametrize("filename", ["codemeta.json", ".zenodo.json"])
@pytest.mark.parametrize("payload", ['{"version": "0.0.0"}', "[]", "{", None])
def test_versioning_rejects_drift_and_malformed_metadata(tmp_path: Path, filename: str, payload: str | None) -> None:
    for name in ("pyproject.toml", "CITATION.cff", "CHANGELOG.md", "codemeta.json", ".zenodo.json"):
        shutil.copyfile(ROOT / name, tmp_path / name)
    assert check_versioning(tmp_path)["ok"]
    if payload is None:
        (tmp_path / filename).unlink()
    else:
        (tmp_path / filename).write_text(payload, encoding="utf-8")
    result = check_versioning(tmp_path)
    assert not result["ok"]
    assert any(item["status"] == "fail" and filename in item["detail"] for item in result["checks"])
