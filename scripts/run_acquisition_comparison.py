#!/usr/bin/env python3
"""Run PI and UCB using the existing GP/Oracle pipeline.

Existing EI and Random Search outputs are reused by the analysis stage; this
runner only creates new PI/UCB outputs in separate directories.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import norm

from run_bayesian_optimization import (
    CandidatePool,
    Oracle,
    expected_improvement,
    initial_order,
    load_config,
    load_pool,
    make_gp,
    record_query,
)


FUNCTIONS = ("PI", "UCB")
TARGET_COLUMN = "gap expt"


def probability_of_improvement(
    mean: np.ndarray, std: np.ndarray, best_observed: float, xi: float
) -> np.ndarray:
    improvement = mean - best_observed - xi
    result = np.zeros_like(mean, dtype=float)
    positive_std = std > 0
    result[positive_std] = norm.cdf(improvement[positive_std] / std[positive_std])
    return result


def upper_confidence_bound(mean: np.ndarray, std: np.ndarray, kappa: float) -> np.ndarray:
    return mean + kappa * std


def validate_acquisition_formulas() -> dict[str, bool]:
    mean = np.array([1.0, 1.0])
    std = np.array([1.0, 0.0])
    pi_values = probability_of_improvement(mean, std, best_observed=0.0, xi=0.0)
    ucb_values = upper_confidence_bound(mean, std, kappa=2.0)
    return {
        "pi_positive_sigma_matches_normal_cdf": bool(np.isclose(pi_values[0], norm.cdf(1.0))),
        "pi_zero_sigma_is_zero": bool(pi_values[1] == 0.0),
        "ucb_formula_matches_mu_plus_kappa_sigma": bool(np.allclose(ucb_values, [3.0, 1.0])),
    }


def acquisition_values(
    function_name: str,
    gp: Any,
    features: np.ndarray,
    best_observed: float,
    config: dict[str, Any],
) -> np.ndarray:
    if function_name == "EI":
        xi = float(config["acquisition_comparison"]["functions"]["EI"]["xi"])
        return expected_improvement(gp, features, best_observed, xi)
    mean, std = gp.predict(features, return_std=True)
    function_config = config["acquisition_comparison"]["functions"][function_name]
    if function_name == "PI":
        return probability_of_improvement(
            mean, std, best_observed, float(function_config["xi"])
        )
    if function_name == "UCB":
        return upper_confidence_bound(mean, std, float(function_config["kappa"]))
    raise ValueError(f"Unknown acquisition function: {function_name}")


def run_one(
    pool: CandidatePool,
    config: dict[str, Any],
    function_name: str,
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
        record["acquisition_function"] = function_name
        records.append(record)
        observed_indices.append(int(index))
        observed_objectives.append(float(record["objective_value"]))

    while len(records) < query_budget:
        gp = make_gp(config, seed)
        gp.fit(pool.features[observed_indices], np.asarray(observed_objectives))
        unselected = np.array(
            [index for index in range(len(pool.candidate_ids)) if index not in oracle.queried_indices],
            dtype=int,
        )
        values = acquisition_values(
            function_name,
            gp,
            pool.features[unselected],
            max(observed_objectives),
            config,
        )
        selected_position = int(np.argmax(values))
        selected_index = int(unselected[selected_position])
        record, best = record_query(
            oracle,
            selected_index,
            len(records) + 1,
            best,
            float(values[selected_position]),
        )
        record["acquisition_function"] = function_name
        records.append(record)
        observed_indices.append(selected_index)
        observed_objectives.append(float(record["objective_value"]))

    return pd.DataFrame(records), time.perf_counter() - started


def validate_run(
    result: pd.DataFrame,
    pool: CandidatePool,
    seed: int,
    initial_samples: int,
    query_budget: int,
) -> dict[str, bool]:
    expected_initial = set(
        pool.candidate_ids[initial_order(len(pool.candidate_ids), seed)[:initial_samples]]
    )
    actual_initial = set(result.loc[result["query_number"] <= initial_samples, "candidate_id"])
    checks = {
        "row_count_equals_budget": len(result) == query_budget,
        "query_numbers_contiguous": result["query_number"].tolist()
        == list(range(1, query_budget + 1)),
        "candidate_ids_unique": bool(result["candidate_id"].is_unique),
        "same_initial_samples": actual_initial == expected_initial,
        "budget_not_exceeded": len(result) <= query_budget,
        "all_candidates_exist": set(result["candidate_id"]).issubset(set(pool.candidate_ids)),
        "best_so_far_monotonic": bool(result["best_so_far"].is_monotonic_increasing),
        "finite_objectives": bool(np.isfinite(result["objective_value"]).all()),
    }
    if not all(checks.values()):
        raise AssertionError(f"Validation failed: {checks}")
    return checks


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    parser.add_argument("--mode", choices=["smoke", "full"], required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    config = load_config(args.config)
    comparison = config["acquisition_comparison"]
    section = comparison["smoke_test"] if args.mode == "smoke" else comparison
    seeds = [int(seed) for seed in section["seeds"]]
    initial_samples = int(section["initial_samples"])
    query_budget = int(section["query_budget"])
    pool, data_checks = load_pool(
        Path("data/processed/matbench_expt_gap_magpie_features.csv"),
        Path("data/processed/matbench_expt_gap_labels.csv"),
    )
    formula_checks = validate_acquisition_formulas()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {
        "mode": args.mode,
        "functions": list(FUNCTIONS),
        "seeds": seeds,
        "initial_samples": initial_samples,
        "query_budget": query_budget,
        "data_checks": data_checks,
        "formula_checks": formula_checks,
        "runs": [],
    }

    for function_name in FUNCTIONS:
        for seed in seeds:
            result, elapsed = run_one(
                pool, config, function_name, seed, initial_samples, query_budget
            )
            validation = validate_run(
                result, pool, seed, initial_samples, query_budget
            )
            result_path = args.output_dir / f"{function_name.lower()}_seed_{seed}.csv"
            result.to_csv(result_path, index=False)
            summary["runs"].append(
                {
                    "function": function_name,
                    "seed": seed,
                    "elapsed_seconds": elapsed,
                    "result_path": str(result_path),
                    "final_best_objective": float(result["best_so_far"].iloc[-1]),
                    "validation": validation,
                }
            )
    (args.output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
