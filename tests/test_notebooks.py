"""Notebook and documentation artifact structure checks."""

from __future__ import annotations

from pathlib import Path

import nbformat

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_all_project_notebooks_are_valid_and_executed() -> None:
    notebook_paths = sorted((PROJECT_ROOT / "notebooks").glob("*.ipynb"))
    assert [path.name for path in notebook_paths] == [
        "01_eda.ipynb",
        "02_preprocessing.ipynb",
        "03_baseline_models.ipynb",
        "04_model_optimization.ipynb",
    ]
    for path in notebook_paths:
        notebook = nbformat.read(path, as_version=4)
        nbformat.validate(notebook)
        code_cells = [cell for cell in notebook.cells if cell.cell_type == "code"]
        assert all(cell.get("execution_count") is not None for cell in code_cells), path.name
        errors = [
            output
            for cell in code_cells
            for output in cell.get("outputs", [])
            if output.get("output_type") == "error"
        ]
        assert not errors, f"{path.name} contains executed errors."


def test_required_documentation_exists() -> None:
    for relative_path in (
        "README.md",
        "MODEL_CARD.md",
        "CONTRIBUTING.md",
        "docs/API.md",
        "docs/DEPLOYMENT.md",
        "reports/experiment_log.md",
        "reports/YECHUFRAUD_PROJECT_COMPLETION_REPORT.md",
        "reports/YECHUFRAUD_PROJECT_COMPLETION_CHECKLIST.md",
        "reports/YECHUFRAUD_FINAL_RELEASE_REPORT.md",
    ):
        assert (PROJECT_ROOT / relative_path).is_file(), relative_path