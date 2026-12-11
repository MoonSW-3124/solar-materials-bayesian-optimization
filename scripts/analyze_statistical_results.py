#!/usr/bin/env python3
"""Statistical analysis of the completed paired 30-seed experiment.

This script reads existing result files only. It does not rerun BO or Random
Search and writes all analysis outputs to a separate directory.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import binomtest, rankdata, wilcoxon


RESULTS = Path("results/full_seed_0_29")
FIGURES = Path("results/figures")
OUTPUT = Path("results/statistical_analysis_30_seed")
STRATEGY_BO = "bayesian_optimization"
STRATEGY_RS = "random_search"
TARGET_QUERY = 1.4
SUITABLE_LOW = 1.1
SUITABLE_HIGH = 1.7
QUERY_POINTS = [10, 25, 50, 75, 100, 125, 150]
BOOTSTRAP_REPLICATES = 10_000
BOOTSTRAP_SEED = 20261211
UNREACHED_SENTINEL = 151


def bootstrap_mean_ci(
    differences: np.ndarray, rng: np.random.Generator
) -> tuple[float, float, float]:
    sample_size = len(differences)
    indices = rng.integers(0, sample_size, size=(BOOTSTRAP_REPLICATES, sample_size))
    means = differences[indices].mean(axis=1)
    lower, upper = np.percentile(means, [2.5, 97.5])
    return float(differences.mean()), float(lower), float(upper)


def rank_biserial_effect(differences: np.ndarray) -> tuple[float, int, float, float]:
    nonzero = differences[differences != 0]
    ranks = rankdata(np.abs(nonzero), method="average")
    positive = float(ranks[nonzero > 0].sum())
    negative = float(ranks[nonzero < 0].sum())
    effect = (positive - negative) / (positive + negative)
    return float(effect), len(nonzero), positive, negative


def exact_mcnemar(bo_success: np.ndarray, rs_success: np.ndarray) -> dict:
    bo_only = int((bo_success & ~rs_success).sum())
    rs_only = int((~bo_success & rs_success).sum())
    discordant = bo_only + rs_only
    if discordant == 0:
        p_value = 1.0
    else:
        tail = float(binomtest(min(bo_only, rs_only), discordant, 0.5).pvalue)
        p_value = min(1.0, tail)
    odds_ratio = (
        float("inf")
        if rs_only == 0 and bo_only > 0
        else float("nan")
        if bo_only == 0 and rs_only == 0
        else bo_only / rs_only
    )
    return {
        "bo_success_and_rs_failure": bo_only,
        "bo_failure_and_rs_success": rs_only,
        "discordant_pairs": discordant,
        "exact_two_sided_p_value": p_value,
        "matched_pairs_odds_ratio_bo_over_rs": odds_ratio,
    }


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
    per_seed = pd.read_csv(RESULTS / "per_seed_metrics.csv")
    query_long = pd.read_csv(RESULTS / "query_metrics_long.csv")

    bo = per_seed[per_seed["strategy"] == STRATEGY_BO].set_index("seed").sort_index()
    rs = per_seed[per_seed["strategy"] == STRATEGY_RS].set_index("seed").sort_index()
    if not bo.index.equals(rs.index) or len(bo) != 30:
        raise ValueError("Expected paired results for seeds 0 through 29")

    rng = np.random.default_rng(BOOTSTRAP_SEED)
    paired_rows: list[dict] = []
    for metric, label in [
        ("final_best_objective", "Final best objective"),
        ("suitable_count", "Suitable materials discovered"),
    ]:
        differences = (bo[metric] - rs[metric]).to_numpy(dtype=float)
        mean, lower, upper = bootstrap_mean_ci(differences, rng)
        effect, nonzero_n, w_plus, w_minus = rank_biserial_effect(differences)
        test = wilcoxon(
            bo[metric].to_numpy(dtype=float),
            rs[metric].to_numpy(dtype=float),
            zero_method="wilcox",
            alternative="two-sided",
            method="approx",
        )
        paired_rows.append(
            {
                "metric": label,
                "metric_column": metric,
                "n_pairs": len(differences),
                "bo_mean": float(bo[metric].mean()),
                "random_search_mean": float(rs[metric].mean()),
                "paired_difference_mean_bo_minus_random": mean,
                "bootstrap_ci_lower_95": lower,
                "bootstrap_ci_upper_95": upper,
                "bootstrap_replicates": BOOTSTRAP_REPLICATES,
                "bootstrap_seed": BOOTSTRAP_SEED,
                "wilcoxon_statistic": float(test.statistic),
                "wilcoxon_p_value_two_sided": float(test.pvalue),
                "rank_biserial_effect_size": effect,
                "nonzero_pairs_used_by_wilcoxon": nonzero_n,
                "wilcoxon_w_plus": w_plus,
                "wilcoxon_w_minus": w_minus,
            }
        )
    paired_tests = pd.DataFrame(paired_rows)
    paired_tests.to_csv(OUTPUT / "paired_statistical_tests.csv", index=False)

    bo_success = bo["target_reached"].to_numpy(dtype=bool)
    rs_success = rs["target_reached"].to_numpy(dtype=bool)
    mcnemar = exact_mcnemar(bo_success, rs_success)
    mcnemar["n_pairs"] = len(bo_success)
    mcnemar["target_definition"] = "exactly abs(gap - 1.4) <= 1e-12"
    Path(OUTPUT / "mcnemar_exact.json").write_text(
        json.dumps(mcnemar, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    paired_difference = pd.DataFrame(
        {
            "seed": bo.index,
            "final_best_objective_difference_bo_minus_random": bo["final_best_objective"].to_numpy()
            - rs["final_best_objective"].to_numpy(),
            "suitable_count_difference_bo_minus_random": bo["suitable_count"].to_numpy()
            - rs["suitable_count"].to_numpy(),
            "bo_target_reached": bo["target_reached"].to_numpy(),
            "random_search_target_reached": rs["target_reached"].to_numpy(),
        }
    )
    paired_difference.to_csv(OUTPUT / "paired_differences.csv", index=False)

    budget_rows: list[dict] = []
    for strategy in [STRATEGY_BO, STRATEGY_RS]:
        for query_number in QUERY_POINTS:
            selected = query_long[
                (query_long["strategy"] == strategy)
                & (query_long["query_number"] == query_number)
            ]
            budget_rows.append(
                {
                    "strategy": strategy,
                    "query_number": query_number,
                    "best_so_far_mean": float(selected["best_so_far"].mean()),
                    "best_so_far_std": float(selected["best_so_far"].std(ddof=1)),
                    "target_success_rate": float(selected["target_reached_by_query"].mean()),
                    "target_success_count": int(selected["target_reached_by_query"].sum()),
                    "suitable_cumulative_mean": float(selected["suitable_cumulative_count"].mean()),
                    "suitable_cumulative_std": float(
                        selected["suitable_cumulative_count"].std(ddof=1)
                    ),
                    "n_seeds_included": len(selected),
                }
            )
    budget_comparison = pd.DataFrame(budget_rows)
    budget_comparison.to_csv(OUTPUT / "query_budget_comparison.csv", index=False)

    target_curve = (
        query_long.groupby(["strategy", "query_number"], as_index=False)
        .agg(
            target_success_rate=("target_reached_by_query", "mean"),
            n_seeds_included=("target_reached_by_query", "size"),
        )
    )
    target_curve["target_success_rate_percent"] = target_curve["target_success_rate"] * 100
    fig, ax = plt.subplots(figsize=(8, 5))
    for strategy, label, color in [
        (STRATEGY_BO, "Bayesian Optimization", "tab:blue"),
        (STRATEGY_RS, "Random Search", "tab:orange"),
    ]:
        part = target_curve[target_curve["strategy"] == strategy]
        ax.plot(part["query_number"], part["target_success_rate_percent"], label=label, color=color)
    ax.set_title("Target Attainment Rate vs. Query Budget")
    ax.set_xlabel("Query budget (queries)")
    ax.set_ylabel("Seeds reaching Eg = 1.4 eV (%)")
    ax.set_ylim(0, 105)
    ax.grid(alpha=0.3)
    ax.legend()
    save_figure(fig, "statistical_target_attainment_rate_vs_query", target_curve)

    suitable_curve = (
        query_long.groupby(["strategy", "query_number"], as_index=False)
        .agg(
            suitable_cumulative_mean=("suitable_cumulative_count", "mean"),
            suitable_cumulative_std=("suitable_cumulative_count", "std"),
            n_seeds_included=("suitable_cumulative_count", "size"),
        )
        .fillna(0.0)
    )
    fig, ax = plt.subplots(figsize=(8, 5))
    for strategy, label, color in [
        (STRATEGY_BO, "Bayesian Optimization", "tab:blue"),
        (STRATEGY_RS, "Random Search", "tab:orange"),
    ]:
        part = suitable_curve[suitable_curve["strategy"] == strategy]
        ax.plot(part["query_number"], part["suitable_cumulative_mean"], label=label, color=color)
        ax.fill_between(
            part["query_number"],
            part["suitable_cumulative_mean"] - part["suitable_cumulative_std"],
            part["suitable_cumulative_mean"] + part["suitable_cumulative_std"],
            color=color,
            alpha=0.2,
        )
    ax.set_title("Suitable Materials Discovered vs. Query Budget")
    ax.set_xlabel("Query budget (queries)")
    ax.set_ylabel("Cumulative suitable materials (1.1–1.7 eV)")
    ax.grid(alpha=0.3)
    ax.legend()
    save_figure(fig, "statistical_suitable_materials_vs_query", suitable_curve)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    axes[0].axhline(0, color="black", linestyle="--", linewidth=1)
    axes[0].scatter(paired_difference["seed"], paired_difference["final_best_objective_difference_bo_minus_random"], color="tab:blue")
    axes[0].set_title("Paired Difference: Final Objective")
    axes[0].set_xlabel("Seed")
    axes[0].set_ylabel("BO − Random Search objective")
    axes[0].grid(alpha=0.3)
    axes[1].axhline(0, color="black", linestyle="--", linewidth=1)
    axes[1].scatter(paired_difference["seed"], paired_difference["suitable_count_difference_bo_minus_random"], color="tab:green")
    axes[1].set_title("Paired Difference: Suitable Count")
    axes[1].set_xlabel("Seed")
    axes[1].set_ylabel("BO − Random Search materials")
    axes[1].grid(alpha=0.3)
    save_figure(fig, "statistical_paired_difference", paired_difference)

    validation = {
        "source": str(RESULTS),
        "n_pairs": len(bo),
        "paired_seed_alignment": bool(bo.index.equals(rs.index)),
        "query_points": QUERY_POINTS,
        "unreached_sentinel": UNREACHED_SENTINEL,
        "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        "analysis_time_seconds": time.perf_counter() - started,
        "existing_experiment_files_modified": False,
        "additional_experiment_runs": False,
        "additional_packages_installed": False,
    }
    (OUTPUT / "analysis_metadata.json").write_text(
        json.dumps(validation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"mcnemar": mcnemar, "validation": validation}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
