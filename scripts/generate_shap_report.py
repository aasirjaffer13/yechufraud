"""Generate global SHAP summary plots from the final artifact and validation split."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import shap

from src.explainability import ShapExplainer
from src.models.artifacts import load_model_bundle
from src.preprocessing import (
    load_creditcard_dataset,
    remove_exact_duplicates,
    stratified_train_validation_test_split,
)


def main() -> None:
    root = PROJECT_ROOT
    model, metadata, _ = load_model_bundle(root / "models" / "v1.0.0")
    raw = load_creditcard_dataset(root / "data" / "raw" / "creditcard.csv")
    deduplicated, _ = remove_exact_duplicates(raw)
    splits = stratified_train_validation_test_split(deduplicated, random_state=42)
    fraud = splits.X_validation.loc[splits.y_validation == 1]
    legitimate = splits.X_validation.loc[splits.y_validation == 0].sample(
        n=1_000, random_state=42
    )
    sample = pd.concat([fraud, legitimate], axis=0)
    result = ShapExplainer(model).explain_frame(sample)

    destination = root / "reports" / "figures"
    destination.mkdir(parents=True, exist_ok=True)
    shap.summary_plot(
        result["shap_values"],
        sample,
        max_display=15,
        show=False,
    )
    plt.title(
        f"SHAP summary — model v{metadata['model_version']} "
        f"({len(sample)} validation rows)"
    )
    plt.tight_layout()
    plt.savefig(destination / "shap_summary_beeswarm.png", dpi=160, bbox_inches="tight")
    plt.close()

    shap.summary_plot(
        result["shap_values"],
        sample,
        plot_type="bar",
        max_display=15,
        show=False,
    )
    plt.title("Global mean absolute SHAP importance")
    plt.tight_layout()
    plt.savefig(destination / "shap_summary_bar.png", dpi=160, bbox_inches="tight")
    plt.close()
    print(
        f"Wrote SHAP summary plots using {len(fraud)} fraud and "
        f"{len(legitimate)} sampled legitimate validation rows."
    )


if __name__ == "__main__":
    main()