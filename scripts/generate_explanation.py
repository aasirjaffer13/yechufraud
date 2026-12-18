"""Generate real inference explanations for the README/API verification."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd

from src.models.artifacts import load_model_bundle
from src.explainability import ShapExplainer


def main() -> None:
    """Print and persist a genuine local explanation for one dataset row."""

    root = Path(__file__).resolve().parents[1]
    model, metadata, _ = load_model_bundle(root / "models" / "v1.0.0")
    frame = pd.read_csv(root / "data" / "raw" / "creditcard.csv", nrows=1)
    explainer = ShapExplainer(model)
    explanation = explainer.explain_transaction(frame.drop(columns="Class"))
    payload = {
        "model_version": metadata["model_version"],
        "threshold": metadata["prediction_threshold"],
        "transaction": explanation["rows"][0],
    }
    destination = root / "reports" / "sample_explanation.json"
    destination.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2)[:4000])


if __name__ == "__main__":
    main()