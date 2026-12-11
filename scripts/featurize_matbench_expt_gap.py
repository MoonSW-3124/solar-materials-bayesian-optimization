#!/usr/bin/env python3
"""Create Magpie composition features for matbench_expt_gap.

The target column is kept separate from feature generation. Input row order is
preserved so candidate IDs provide a stable join key for features and labels.
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import time
from pathlib import Path
from typing import Any

import pandas as pd
from matminer.featurizers.composition import ElementProperty
from pymatgen.core import Composition


DATASET_NAME = "matbench_expt_gap"
COMPOSITION_COLUMN = "composition"
TARGET_COLUMN = "gap expt"
TARGET_UNIT = "eV"


def load_raw_dataset(path: Path) -> pd.DataFrame:
    """Load the official compressed Matbench JSON without changing it."""
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        payload: dict[str, Any] = json.load(handle)
    return pd.DataFrame(
        payload["data"], columns=payload["columns"], index=payload["index"]
    )


def create_magpie_features(
    compositions: pd.Series, featurizer: ElementProperty
) -> tuple[pd.DataFrame, list[dict[str, str]]]:
    """Featurize every composition and return any conversion failures."""
    feature_labels = featurizer.feature_labels()
    rows: list[list[float]] = []
    failures: list[dict[str, str]] = []

    for row_number, formula in enumerate(compositions):
        try:
            values = featurizer.featurize(Composition(str(formula)))
            if len(values) != len(feature_labels):
                raise ValueError(
                    f"expected {len(feature_labels)} values, got {len(values)}"
                )
            rows.append([float(value) for value in values])
        except Exception as error:  # noqa: BLE001 - record every failed row
            failures.append(
                {
                    "row_number": str(row_number),
                    "composition": str(formula),
                    "error": f"{type(error).__name__}: {error}",
                }
            )

    return pd.DataFrame(rows, columns=feature_labels), failures


def validate_and_save(
    raw: pd.DataFrame,
    features: pd.DataFrame,
    labels: pd.DataFrame,
    failures: list[dict[str, str]],
    output_dir: Path,
    elapsed_seconds: float,
) -> dict[str, Any]:
    """Validate alignment and feature quality, then save processed outputs."""
    candidate_ids = [f"{DATASET_NAME}_{i:04d}" for i in range(len(raw))]
    feature_columns = list(features.columns)

    if failures:
        raise RuntimeError(f"Feature conversion failed for {len(failures)} rows")
    if len(raw) != len(features) or len(raw) != len(labels):
        raise RuntimeError("Raw, feature, and label row counts are not aligned")
    if features.isna().any().any():
        raise RuntimeError("Feature matrix contains missing values")
    if not features.map(lambda value: math.isfinite(float(value))).all().all():
        raise RuntimeError("Feature matrix contains non-finite values")
    if TARGET_COLUMN in feature_columns:
        raise RuntimeError("Target leaked into feature columns")
    if len(set(candidate_ids)) != len(candidate_ids):
        raise RuntimeError("Candidate IDs are not unique")

    constant_columns = [
        column for column in feature_columns if features[column].nunique(dropna=False) <= 1
    ]
    feature_output = pd.DataFrame({"candidate_id": candidate_ids})
    feature_output = pd.concat([feature_output, features], axis=1)
    label_output = labels.copy()
    label_output.insert(0, "candidate_id", candidate_ids)

    output_dir.mkdir(parents=True, exist_ok=True)
    feature_path = output_dir / f"{DATASET_NAME}_magpie_features.csv"
    label_path = output_dir / f"{DATASET_NAME}_labels.csv"
    metadata_path = output_dir / f"{DATASET_NAME}_magpie_metadata.json"
    feature_output.to_csv(feature_path, index=False)
    label_output.to_csv(label_path, index=False)

    metadata = {
        "dataset": DATASET_NAME,
        "featurizer": "ElementProperty.from_preset('magpie')",
        "feature_count": len(feature_columns),
        "feature_columns": feature_columns,
        "row_count": len(raw),
        "conversion_failure_count": len(failures),
        "missing_feature_value_count": int(features.isna().sum().sum()),
        "non_finite_feature_value_count": int(
            (~features.map(lambda value: math.isfinite(float(value)))).sum().sum()
        ),
        "constant_feature_count": len(constant_columns),
        "constant_feature_columns": constant_columns,
        "label_column": TARGET_COLUMN,
        "label_unit": TARGET_UNIT,
        "zero_band_gap_count": int((label_output[TARGET_COLUMN] == 0).sum()),
        "feature_target_leakage": TARGET_COLUMN in feature_columns,
        "processing_time_seconds": elapsed_seconds,
        "candidate_id_format": f"{DATASET_NAME}_{{row_number:04d}}",
        "outputs": {
            "features": str(feature_path),
            "labels": str(label_path),
            "metadata": str(metadata_path),
        },
    }
    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/raw/matbench_expt_gap.json.gz"),
    )
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()

    started = time.perf_counter()
    raw = load_raw_dataset(args.input)
    required_columns = {COMPOSITION_COLUMN, TARGET_COLUMN}
    if set(raw.columns) != required_columns:
        raise ValueError(f"Unexpected raw columns: {list(raw.columns)}")

    featurizer = ElementProperty.from_preset("magpie")
    features, failures = create_magpie_features(raw[COMPOSITION_COLUMN], featurizer)
    labels = raw[[COMPOSITION_COLUMN, TARGET_COLUMN]].copy()
    metadata = validate_and_save(
        raw,
        features,
        labels,
        failures,
        args.output_dir,
        time.perf_counter() - started,
    )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
