#!/usr/bin/env python3
"""Run Bayesian Optimization and Random Search on the processed dataset.

Only candidates selected through Oracle.query() reveal their labels. Feature
scaling and surrogate fitting never use the target column.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from ruamel.yaml import YAML
from scipy.stats import norm
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import Matern
from sklearn.preprocessing import StandardScaler


DATASET_NAME = "matbench_expt_gap"
ID_COLUMN = "candidate_id"
COMPOSITION_COLUMN = "composition"
TARGET_COLUMN = "gap expt"


def load_config(path: Path) -> dict[str, Any]:
    yaml = YAML(typ="safe")
    with path.open(encoding="utf-8") as handle:
        return yaml.load(handle)


def objective(band_gap_eV: float, target_band_gap_eV: float) -> float:
    return -abs(float(band_gap_eV) - target_band_gap_eV)


@dataclass(frozen=True)
class CandidatePool:
    candidate_ids: np.ndarray
    compositions: np.ndarray
    features: np.ndarray
    labels: np.ndarray


class Oracle:
    """Reveal a label only when the algorithm queries a candidate index."""

    def __init__(self, pool: CandidatePool, target_band_gap_eV: float) -> None:
        self._pool = pool
        self._target = target_band_gap_eV
        self._queried: set[int] = set()

    @property
    def queried_indices(self) -> set[int]:
        return set(self._queried)

    def query(self, index: int) -> dict[str, Any]:
        if index in self._queried:
            raise ValueError(f"Candidate already queried: {index}")
        if not 0 <= index < len(self._pool.candidate_ids):
            raise IndexError(f"Candidate index out of range: {index}")
        self._queried.add(index)
        band_gap = float(self._pool.labels[index])
        return {
            ID_COLUMN: str(self._pool.candidate_ids[index]),
            COMPOSITION_COLUMN: str(self._pool.compositions[index]),
            TARGET_COLUMN: band_gap,
            "objective_value": objective(band_gap, self._target),
        }


def load_pool(features_path: Path, labels_path: Path) -> tuple[CandidatePool, dict[str, Any]]:
    features_df = pd.read_csv(features_path)
    labels_df = pd.read_csv(labels_path)
    if ID_COLUMN not in features_df or ID_COLUMN not in labels_df:
        raise ValueError("Both files must contain candidate_id")
    if not features_df[ID_COLUMN].equals(labels_df[ID_COLUMN]):
        raise ValueError("Feature and label candidate IDs are not aligned")
    feature_columns = [column for column in features_df.columns if column != ID_COLUMN]
    if TARGET_COLUMN in feature_columns:
        raise ValueError("Target leakage: target column is present in features")
    if features_df[feature_columns].isna().any().any():
        raise ValueError("Features contain missing values")
    feature_values = features_df[feature_columns].to_numpy(dtype=float)
    if not np.isfinite(feature_values).all():
        raise ValueError("Features contain non-finite values")
    scaler = StandardScaler()
    scaled_features = scaler.fit_transform(feature_values)
    if not np.isfinite(scaled_features).all():
        raise ValueError("Standardized features contain non-finite values")
    pool = CandidatePool(
        candidate_ids=features_df[ID_COLUMN].to_numpy(dtype=str),
        compositions=labels_df[COMPOSITION_COLUMN].to_numpy(dtype=str),
        features=scaled_features,
        labels=labels_df[TARGET_COLUMN].to_numpy(dtype=float),
    )
    return pool, {
        "candidate_count": len(pool.candidate_ids),
        "feature_count": len(feature_columns),
        "scaling": "StandardScaler fit on feature matrix only",
        "target_used_in_scaling": False,
        "target_used_in_feature_columns": False,
    }


def initial_order(candidate_count: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).permutation(candidate_count)


def make_gp(config: dict[str, Any], seed: int) -> GaussianProcessRegressor:
    kernel_config = config["experiment"]["kernel"]
    gp_config = config["experiment"]["gp"]
    kernel = Matern(
        length_scale=float(kernel_config["length_scale"]),
        nu=float(kernel_config["nu"]),
    )
    optimizer = "fmin_l_bfgs_b" if gp_config["optimize_kernel"] else None
    return GaussianProcessRegressor(
        kernel=kernel,
        alpha=float(gp_config["alpha"]),
        normalize_y=bool(gp_config["normalize_y"]),
        optimizer=optimizer,
        random_state=seed,
    )


def expected_improvement(
    gp: GaussianProcessRegressor,
    candidate_features: np.ndarray,
    best_observed: float,
    xi: float,
) -> np.ndarray:
    mean, std = gp.predict(candidate_features, return_std=True)
    improvement = mean - best_observed - xi
    ei = np.zeros_like(mean, dtype=float)
    positive_std = std > 0
    z = np.zeros_like(mean, dtype=float)
    z[positive_std] = improvement[positive_std] / std[positive_std]
    ei[positive_std] = (
        improvement[positive_std] * norm.cdf(z[positive_std])
        + std[positive_std] * norm.pdf(z[positive_std])
    )
    return ei


def record_query(
    oracle: Oracle,
    index: int,
    query_number: int,
    best_so_far: float | None,
    acquisition_value: float | None = None,
) -> tuple[dict[str, Any], float]:
    result = oracle.query(index)
    current_best = (
        result["objective_value"]
        if best_so_far is None
        else max(best_so_far, result["objective_value"])
    )
    result.update(
        {
            "query_number": query_number,
            "best_so_far": current_best,
            "acquisition_value": acquisition_value,
        }
    )
    return result, current_best


def run_random_search(
    pool: CandidatePool,
    config: dict[str, Any],
    seed: int,
    initial_samples: int,
    query_budget: int,
) -> tuple[pd.DataFrame, float]:
    target = float(config["experiment"]["target_band_gap_ev"])
    oracle = Oracle(pool, target)
    order = initial_order(len(pool.candidate_ids), seed)
    records: list[dict[str, Any]] = []
    best: float | None = None
    started = time.perf_counter()
    for query_number, index in enumerate(order[:query_budget], start=1):
        acquisition = None
        record, best = record_query(oracle, int(index), query_number, best, acquisition)
        records.append(record)
    elapsed = time.perf_counter() - started
    return pd.DataFrame(records), elapsed


def run_bayesian_optimization(
    pool: CandidatePool,
    config: dict[str, Any],
    seed: int,
    initial_samples: int,
    query_budget: int,
) -> tuple[pd.DataFrame, float]:
    target = float(config["experiment"]["target_band_gap_ev"])
    oracle = Oracle(pool, target)
    order = initial_order(len(pool.candidate_ids), seed)
    records: list[dict[str, Any]] = []
    observed_indices: list[int] = []
    observed_objectives: list[float] = []
    best: float | None = None
    started = time.perf_counter()

    for query_number, index in enumerate(order[:initial_samples], start=1):
        record, best = record_query(oracle, int(index), query_number, best)
        records.append(record)
        observed_indices.append(int(index))
        observed_objectives.append(float(record["objective_value"]))

    xi = float(config["experiment"]["acquisition"]["xi"])
    while len(records) < query_budget:
        gp = make_gp(config, seed)
        gp.fit(pool.features[observed_indices], np.asarray(observed_objectives))
        unselected = np.array(
            [index for index in range(len(pool.candidate_ids)) if index not in oracle.queried_indices],
            dtype=int,
        )
        ei = expected_improvement(
            gp,
            pool.features[unselected],
            max(observed_objectives),
            xi,
        )
        selected_position = int(np.argmax(ei))
        selected_index = int(unselected[selected_position])
        record, best = record_query(
            oracle,
            selected_index,
            len(records) + 1,
            best,
            float(ei[selected_position]),
        )
        records.append(record)
        observed_indices.append(selected_index)
        observed_objectives.append(float(record["objective_value"]))

    elapsed = time.perf_counter() - started
    return pd.DataFrame(records), elapsed


def validate_run(
    result: pd.DataFrame,
    pool: CandidatePool,
    initial_samples: int,
    query_budget: int,
    seed: int,
    strategy: str,
) -> dict[str, Any]:
    expected_initial = set(pool.candidate_ids[initial_order(len(pool.candidate_ids), seed)[:initial_samples]])
    actual_initial = set(result.loc[result["query_number"] <= initial_samples, ID_COLUMN])
    checks = {
        "row_count_equals_budget": bool(len(result) == query_budget),
        "query_numbers_contiguous": bool(
            result["query_number"].tolist() == list(range(1, query_budget + 1))
        ),
        "candidate_ids_unique": bool(result[ID_COLUMN].is_unique),
        "no_duplicate_queries": bool(
            len(result[ID_COLUMN]) == len(set(result[ID_COLUMN]))
        ),
        "budget_not_exceeded": bool(len(result) <= query_budget),
        "same_initial_samples_expected": bool(actual_initial == expected_initial),
        "all_candidates_exist": bool(
            set(result[ID_COLUMN]).issubset(set(pool.candidate_ids))
        ),
        "finite_objectives": bool(
            np.isfinite(result["objective_value"].to_numpy()).all()
        ),
        "best_so_far_monotonic": bool(result["best_so_far"].is_monotonic_increasing),
        "strategy": strategy,
    }
    if not all(value for key, value in checks.items() if key != "strategy"):
        raise AssertionError(f"Validation failed: {checks}")
    return checks


def run_experiments(
    config: dict[str, Any],
    use_test_config: bool,
    output_dir_override: Path | None = None,
    seeds_override: list[int] | None = None,
) -> dict[str, Any]:
    section = config["test"] if use_test_config else config["experiment"]
    initial_samples = int(section["initial_samples"])
    query_budget = int(section["query_budget"])
    seeds = [int(seed) for seed in (seeds_override or section["seeds"])]
    features_path = Path("data/processed/matbench_expt_gap_magpie_features.csv")
    labels_path = Path("data/processed/matbench_expt_gap_labels.csv")
    pool, data_checks = load_pool(features_path, labels_path)
    if query_budget < initial_samples or query_budget > len(pool.candidate_ids):
        raise ValueError("Invalid query budget")

    output_dir = output_dir_override or Path("results/test" if use_test_config else "results/full")
    output_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {
        "mode": "test" if use_test_config else "full",
        "initial_samples": initial_samples,
        "query_budget": query_budget,
        "seeds": seeds,
        "data_checks": data_checks,
        "runs": [],
    }
    for seed in seeds:
        for strategy, runner in (
            ("bayesian_optimization", run_bayesian_optimization),
            ("random_search", run_random_search),
        ):
            result, elapsed = runner(pool, config, seed, initial_samples, query_budget)
            validation = validate_run(
                result, pool, initial_samples, query_budget, seed, strategy
            )
            result_path = output_dir / f"{strategy}_seed_{seed}.csv"
            result.to_csv(result_path, index=False)
            run_summary = {
                "strategy": strategy,
                "seed": seed,
                "elapsed_seconds": elapsed,
                "result_path": str(result_path),
                "best_objective": float(result["best_so_far"].iloc[-1]),
                "best_band_gap_eV": float(
                    result.loc[result["best_so_far"].idxmax(), TARGET_COLUMN]
                ),
                "validation": validation,
            }
            summary["runs"].append(run_summary)
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    parser.add_argument(
        "--full",
        action="store_true",
        help="Run the full configured experiment; default runs only the short test.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        help="Run only this seed while keeping the selected config section unchanged.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Override the result directory without changing the experiment config.",
    )
    args = parser.parse_args()
    summary = run_experiments(
        load_config(args.config),
        use_test_config=not args.full,
        output_dir_override=args.output_dir,
        seeds_override=[args.seed] if args.seed is not None else None,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
