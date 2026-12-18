"""Seed a local API with genuine dataset-row predictions for UI verification.

This utility is only for local dashboard/screenshot review. It sends real dataset
rows to the public API; labels are not sent and raw features are not persisted by
the API. Use it only against a local development database.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import httpx
import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument("--legitimate", type=int, default=12)
    parser.add_argument("--fraud", type=int, default=4)
    arguments = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    frame = pd.read_csv(root / "data" / "raw" / "creditcard.csv")
    legitimate = frame.loc[frame["Class"] == 0].head(arguments.legitimate)
    fraudulent = frame.loc[frame["Class"] == 1].head(arguments.fraud)
    selected = pd.concat([legitimate, fraudulent], ignore_index=True)

    transactions = []
    for _, row in selected.iterrows():
        transactions.append(
            {
                "time": float(row["Time"]),
                "amount": float(row["Amount"]),
                **{f"v{index}": float(row[f"V{index}"]) for index in range(1, 29)},
            }
        )

    with httpx.Client(timeout=120.0) as client:
        response = client.post(
            f"{arguments.api_url.rstrip('/')}/predict/batch",
            json={"transactions": transactions},
        )
        response.raise_for_status()
        payload = response.json()

    for prediction in payload["predictions"]:
        print(
            f"id={prediction['id']} score={prediction['fraud_probability']:.5f} "
            f"risk={prediction['risk_category']} flagged={prediction['prediction']}"
        )
    print(f"Seeded {payload['count']} real dataset rows into the local prediction history.")


if __name__ == "__main__":
    main()