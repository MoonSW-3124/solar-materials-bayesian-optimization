#!/usr/bin/env python3
"""Analyze EI, PI, UCB, and Random Search without rerunning experiments."""

from __future__ import annotations

import itertools
import json
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from scipy.stats import binomtest, rankdata, wilcoxon


BASE_EXISTING = Path("results/full_seed_0_29")
BASE_NEW = Path("results/acquisition_comparison_30_seed")
OUTPUT = Path("results/acquisition_comparison_analysis_30_seed")
FIGURES = Path("results/figures")
FEATURES = Path("data/processed/matbench_expt_gap_magpie_features.csv")
METHODS = ["EI", "PI", "UCB", "Random Search"]
QUERY_POINTS = [10, 25, 50, 75, 100, 125, 150]
TARGET = 1.4
SUITABLE_LOW = 1.1
SUITABLE_HIGH = 1.7
QUERY_BUDGET = 150
INITIAL_SAMPLES = 10
UNREACHED_SENTINEL = 151
BOOTSTRAP_REPLICATES = 10_000
BOOTSTRAP_SEED = 20261211


def bootstrap_ci(values: np.ndarray, rng: np.random.Generator) -> tuple[float, float, float]:
    indices = rng.integers(0, len(values), size=(BOOTSTRAP_REPLICATES, len(values)))
    means = values[indices].mean(axis=1)
    lower, upper = np.percentile(means, [2.5, 97.5])
    return float(values.mean()), float(lower), float(upper)


def rank_biserial(values: np.ndarray) -> tuple[float, int]:
    nonzero = values[values != 0]
    ranks = rankdata(np.abs(nonzero), method="average")
    positive = ranks[nonzero > 0].sum()
    negative = ranks[nonzero < 0].sum()
    return float((positive - negative) / (positive + negative)), len(nonzero)


def exact_mcnemar(a: np.ndarray, b: np.ndarray) -> tuple[float, float, int, int]:
    a_only = int((a & ~b).sum())
    b_only = int((~a & b).sum())
    discordant = a_only + b_only
    p_value = 1.0 if discordant == 0 else min(
        1.0, float(binomtest(min(a_only, b_only), discordant, 0.5).pvalue)
    )
    odds_ratio = (
        float("inf") if b_only == 0 and a_only > 0 else a_only / b_only
        if b_only > 0
        else float("nan")
    )
    return p_value, odds_ratio, a_only, b_only


def holm_adjust(p_values: list[float]) -> list[float]:
    order = np.argsort(p_values)
    adjusted = np.empty(len(p_values), dtype=float)
    running_max = 0.0
    for rank, index in enumerate(order):
        value = min(1.0, p_values[index] * (len(p_values) - rank))
        running_max = max(running_max, value)
        adjusted[index] = running_max
    return adjusted.tolist()


def metrics_from_log(result: pd.DataFrame, elapsed: float, method: str, seed: int) -> dict:
    target_hit = result["gap expt"].sub(TARGET).abs() <= 1e-12
    suitable = result["gap expt"].between(SUITABLE_LOW, SUITABLE_HIGH, inclusive="both")
    best_index = result["best_so_far"].idxmax()
    return {
        "method": method,
        "seed": seed,
        "final_best_objective": float(result["best_so_far"].iloc[-1]),
        "best_candidate_id": result.loc[best_index, "candidate_id"],
        "best_composition": result.loc[best_index, "composition"],
        "best_band_gap_eV": float(result.loc[best_index, "gap expt"]),
        "best_query": int(result.loc[best_index, "query_number"]),
        "target_reached": bool(target_hit.any()),
        "first_target_query": int(result.loc[target_hit, "query_number"].iloc[0])
        if target_hit.any()
        else UNREACHED_SENTINEL,
        "first_suitable_query": int(result.loc[suitable, "query_number"].iloc[0])
        if suitable.any()
        else UNREACHED_SENTINEL,
        "suitable_count": int(suitable.sum()),
        "suitable_rate": float(suitable.mean()),
        "elapsed_seconds": elapsed,
    }


def query_from_log(result: pd.DataFrame, method: str, seed: int) -> pd.DataFrame:
    suitable = result["gap expt"].between(SUITABLE_LOW, SUITABLE_HIGH, inclusive="both")
    target = result["gap expt"].sub(TARGET).abs() <= 1e-12
    return pd.DataFrame(
        {
            "method": method,
            "seed": seed,
            "query_number": result["query_number"],
            "best_so_far": result["best_so_far"],
            "suitable_cumulative_count": suitable.cumsum(),
            "target_reached_by_query": target.cumsum().astype(bool),
        }
    )


def load_all_results() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    metrics: list[dict] = []
    query_logs: list[pd.DataFrame] = []
    validations: list[dict] = []
    existing_summary = json.loads((BASE_EXISTING / "summary.json").read_text())
    existing_by_key = {
        (item["strategy"], int(item["seed"])): item for item in existing_summary["runs"]
    }
    feature_frame = pd.read_csv(FEATURES)
    all_candidate_ids = set(feature_frame["candidate_id"])
    target_not_in_features = "gap expt" not in feature_frame.columns
    for source_name, method, source_dir, file_prefix in [
        ("existing", "EI", BASE_EXISTING, "bayesian_optimization_seed_"),
        ("existing", "Random Search", BASE_EXISTING, "random_search_seed_"),
        ("new", "PI", BASE_NEW, "pi_seed_"),
        ("new", "UCB", BASE_NEW, "ucb_seed_"),
    ]:
        for seed in range(30):
            result = pd.read_csv(source_dir / f"{file_prefix}{seed}.csv")
            if source_name == "existing":
                elapsed = float(existing_by_key[("bayesian_optimization" if method == "EI" else "random_search", seed)]["elapsed_seconds"])
            else:
                new_summary = json.loads((BASE_NEW / "summary.json").read_text())
                new_by_key = {(item["function"], int(item["seed"])): item for item in new_summary["runs"]}
                elapsed = float(new_by_key[(method, seed)]["elapsed_seconds"])
            reference = pd.read_csv(BASE_EXISTING / f"bayesian_optimization_seed_{seed}.csv")
            expected_initial = set(reference.loc[reference["query_number"] <= INITIAL_SAMPLES, "candidate_id"])
            actual_initial = set(result.loc[result["query_number"] <= INITIAL_SAMPLES, "candidate_id"])
            metrics.append(metrics_from_log(result, elapsed, method, seed))
            query_logs.append(query_from_log(result, method, seed))
            validations.append(
                {
                    "method": method,
                    "seed": seed,
                    "row_count_equals_budget": len(result) == QUERY_BUDGET,
                    "query_numbers_contiguous": result["query_number"].tolist()
                    == list(range(1, QUERY_BUDGET + 1)),
                    "candidate_ids_unique": bool(result["candidate_id"].is_unique),
                    "same_initial_samples": actual_initial == expected_initial,
                    "budget_not_exceeded": len(result) <= QUERY_BUDGET,
                    "all_candidates_exist": set(result["candidate_id"]).issubset(all_candidate_ids),
                    "best_so_far_monotonic": bool(result["best_so_far"].is_monotonic_increasing),
                    "finite_objectives": bool(np.isfinite(result["objective_value"]).all()),
                    "target_not_in_feature_file": target_not_in_features,
                }
            )
    return pd.DataFrame(metrics), pd.concat(query_logs, ignore_index=True), {"validations": validations}


def save_figure(fig: plt.Figure, stem: str, data: pd.DataFrame) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    data.to_csv(FIGURES / f"{stem}.csv", index=False)
    fig.tight_layout()
    fig.savefig(FIGURES / f"{stem}.png", dpi=300)
    fig.savefig(FIGURES / f"{stem}.svg")
    plt.close(fig)


def main() -> None:
    started = time.perf_counter()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    metrics, query_long, validation_data = load_all_results()
    validation_failures = [
        row
        for row in validation_data["validations"]
        if not all(value for key, value in row.items() if key not in {"method", "seed"})
    ]

    rng = np.random.default_rng(BOOTSTRAP_SEED)
    pair_rows: list[dict] = []
    p_values: list[float] = []
    for left, right in itertools.combinations(METHODS, 2):
        left_data = metrics[metrics.method == left].set_index("seed").sort_index()
        right_data = metrics[metrics.method == right].set_index("seed").sort_index()
        for metric, label in [
            ("final_best_objective", "Final best objective"),
            ("suitable_count", "Suitable materials discovered"),
        ]:
            differences = (left_data[metric] - right_data[metric]).to_numpy(dtype=float)
            mean, lower, upper = bootstrap_ci(differences, rng)
            effect, nonzero_n = rank_biserial(differences)
            test = wilcoxon(
                left_data[metric], right_data[metric], zero_method="wilcox", method="approx"
            )
            p_values.append(float(test.pvalue))
            pair_rows.append(
                {
                    "comparison": f"{left} vs {right}",
                    "left_method": left,
                    "right_method": right,
                    "metric": label,
                    "n_pairs": 30,
                    "difference_definition": f"{left} - {right}",
                    "paired_difference_mean": mean,
                    "bootstrap_ci_lower_95": lower,
                    "bootstrap_ci_upper_95": upper,
                    "wilcoxon_statistic": float(test.statistic),
                    "raw_p_value": float(test.pvalue),
                    "rank_biserial_effect_size": effect,
                    "nonzero_pairs": nonzero_n,
                    "test_type": "Wilcoxon signed-rank",
                }
            )
        p_value, odds_ratio, left_only, right_only = exact_mcnemar(
            left_data["target_reached"].to_numpy(bool),
            right_data["target_reached"].to_numpy(bool),
        )
        p_values.append(p_value)
        pair_rows.append(
            {
                "comparison": f"{left} vs {right}",
                "left_method": left,
                "right_method": right,
                "metric": "Exact 1.4 eV attainment",
                "n_pairs": 30,
                "difference_definition": f"{left} - {right}",
                "paired_difference_mean": float(left_data["target_reached"].mean() - right_data["target_reached"].mean()),
                "bootstrap_ci_lower_95": np.nan,
                "bootstrap_ci_upper_95": np.nan,
                "wilcoxon_statistic": np.nan,
                "raw_p_value": p_value,
                "rank_biserial_effect_size": np.nan,
                "nonzero_pairs": left_only + right_only,
                "test_type": "Exact McNemar",
                "left_only_successes": left_only,
                "right_only_successes": right_only,
                "matched_pairs_odds_ratio": odds_ratio,
            }
        )
    pairwise = pd.DataFrame(pair_rows)
    pairwise["holm_adjusted_p_value"] = holm_adjust(p_values)
    pairwise["significant_at_0_05_after_holm"] = pairwise["holm_adjusted_p_value"] < 0.05
    pairwise.to_csv(OUTPUT / "pairwise_statistical_tests.csv", index=False)
    metrics.to_csv(OUTPUT / "per_method_metrics.csv", index=False)

    query_summary = (
        query_long.groupby(["method", "query_number"], as_index=False)
        .agg(
            best_so_far_mean=("best_so_far", "mean"),
            best_so_far_std=("best_so_far", "std"),
            target_success_rate=("target_reached_by_query", "mean"),
            suitable_cumulative_mean=("suitable_cumulative_count", "mean"),
            suitable_cumulative_std=("suitable_cumulative_count", "std"),
            n_seeds_included=("seed", "size"),
        )
        .fillna(0.0)
    )
    query_summary.to_csv(OUTPUT / "query_metrics.csv", index=False)
    query_summary[query_summary.query_number.isin(QUERY_POINTS)].to_csv(
        OUTPUT / "query_budget_comparison.csv", index=False
    )

    # Mean best-so-far objective with standard deviation.
    fig, ax = plt.subplots(figsize=(8, 5))
    for method, color in zip(METHODS, ["tab:blue", "tab:green", "tab:red", "tab:orange"]):
        part = query_summary[query_summary.method == method]
        ax.plot(part.query_number, part.best_so_far_mean, label=method, color=color)
        ax.fill_between(part.query_number, part.best_so_far_mean - part.best_so_far_std, part.best_so_far_mean + part.best_so_far_std, color=color, alpha=0.12)
    ax.set_title("Mean Best-so-far Objective by Acquisition Function")
    ax.set_xlabel("Query number")
    ax.set_ylabel("Mean best-so-far objective, -abs(Eg - 1.4)")
    ax.grid(alpha=0.3)
    ax.legend()
    save_figure(fig, "acquisition_comparison_mean_best_so_far", query_summary[["method", "query_number", "best_so_far_mean", "best_so_far_std"]])

    # Cumulative suitable materials.
    fig, ax = plt.subplots(figsize=(8, 5))
    for method, color in zip(METHODS, ["tab:blue", "tab:green", "tab:red", "tab:orange"]):
        part = query_summary[query_summary.method == method]
        ax.plot(part.query_number, part.suitable_cumulative_mean, label=method, color=color)
        ax.fill_between(part.query_number, part.suitable_cumulative_mean - part.suitable_cumulative_std, part.suitable_cumulative_mean + part.suitable_cumulative_std, color=color, alpha=0.12)
    ax.set_title("Cumulative Suitable Materials by Acquisition Function")
    ax.set_xlabel("Query number")
    ax.set_ylabel("Cumulative suitable materials (1.1–1.7 eV)")
    ax.grid(alpha=0.3)
    ax.legend()
    save_figure(fig, "acquisition_comparison_cumulative_suitable_materials", query_summary[["method", "query_number", "suitable_cumulative_mean", "suitable_cumulative_std"]])

    # Target attainment rate.
    target_plot = query_summary[["method", "query_number", "target_success_rate", "n_seeds_included"]].copy()
    target_plot["target_success_rate_percent"] = target_plot.target_success_rate * 100
    fig, ax = plt.subplots(figsize=(8, 5))
    for method, color in zip(METHODS, ["tab:blue", "tab:green", "tab:red", "tab:orange"]):
        part = target_plot[target_plot.method == method]
        ax.plot(part.query_number, part.target_success_rate_percent, label=method, color=color)
    ax.set_title("Exact Target Attainment Rate by Acquisition Function")
    ax.set_xlabel("Query number")
    ax.set_ylabel("Seeds reaching Eg = 1.4 eV (%)")
    ax.set_ylim(0, 105)
    ax.grid(alpha=0.3)
    ax.legend()
    save_figure(fig, "acquisition_comparison_target_attainment_rate", target_plot)

    # Final objective distribution.
    fig, ax = plt.subplots(figsize=(8, 5))
    data = [metrics.loc[metrics.method == method, "final_best_objective"] for method in METHODS]
    ax.boxplot(data, tick_labels=METHODS, patch_artist=True)
    ax.set_title("Final Best Objective Distribution Across Seeds")
    ax.set_xlabel("Acquisition function")
    ax.set_ylabel("Final best objective, -abs(Eg - 1.4)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(handles=[Patch(facecolor="white", edgecolor="black", label="30 seeds")])
    save_figure(fig, "acquisition_comparison_final_objective_distribution", metrics[["method", "seed", "final_best_objective"]])

    # Suitable-material count distribution.
    fig, ax = plt.subplots(figsize=(8, 5))
    data = [metrics.loc[metrics.method == method, "suitable_count"] for method in METHODS]
    ax.boxplot(data, tick_labels=METHODS, patch_artist=True)
    ax.set_title("Suitable-material Count Distribution Across Seeds")
    ax.set_xlabel("Acquisition function")
    ax.set_ylabel("Suitable materials (1.1–1.7 eV)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(handles=[Patch(facecolor="white", edgecolor="black", label="30 seeds")])
    save_figure(fig, "acquisition_comparison_suitable_count_distribution", metrics[["method", "seed", "suitable_count", "suitable_rate"]])

    metadata = {
        "source_existing_results": str(BASE_EXISTING),
        "source_new_results": str(BASE_NEW),
        "methods": METHODS,
        "seed_count": 30,
        "query_budget": QUERY_BUDGET,
        "initial_samples": INITIAL_SAMPLES,
        "query_points": QUERY_POINTS,
        "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        "bootstrap_seed": BOOTSTRAP_SEED,
        "pairwise_test_count": len(pairwise),
        "holm_correction": "Holm step-down correction across all pairwise metric tests",
        "validation_failure_count": len(validation_failures),
        "validation_failures": validation_failures,
        "analysis_time_seconds": time.perf_counter() - started,
        "additional_experiment_runs": False,
        "existing_results_modified": False,
    }
    (OUTPUT / "analysis_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
