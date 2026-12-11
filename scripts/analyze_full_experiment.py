#!/usr/bin/env python3
"""Summarize the completed 30-seed experiment and create presentation figures."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch


BASE = Path("results/full_seed_0_29")
FIGURES = Path("results/figures")
LABELS = Path("data/processed/matbench_expt_gap_labels.csv")
FEATURES = Path("data/processed/matbench_expt_gap_magpie_features.csv")
STRATEGIES = ["bayesian_optimization", "random_search"]
TARGET = 1.4
LOWER = 1.1
UPPER = 1.7
QUERY_BUDGET = 150
INITIAL_SAMPLES = 10
UNREACHED_SENTINEL = QUERY_BUDGET + 1


def load_summary() -> dict:
    return json.loads((BASE / "summary.json").read_text(encoding="utf-8"))


def plot_and_save(figure: plt.Figure, stem: str, data: pd.DataFrame) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    data.to_csv(FIGURES / f"{stem}.csv", index=False)
    figure.tight_layout()
    figure.savefig(FIGURES / f"{stem}.png", dpi=300)
    figure.savefig(FIGURES / f"{stem}.svg")
    plt.close(figure)


def main() -> None:
    summary = load_summary()
    labels = pd.read_csv(LABELS)
    features = pd.read_csv(FEATURES)
    all_candidate_ids = set(features["candidate_id"])
    summary_by_key = {
        (item["strategy"], int(item["seed"])): item for item in summary["runs"]
    }

    per_seed_records: list[dict] = []
    query_records: list[pd.DataFrame] = []
    validation_failures: list[dict] = []

    for strategy in STRATEGIES:
        for seed in range(30):
            path = BASE / f"{strategy}_seed_{seed}.csv"
            result = pd.read_csv(path)
            expected_initial = set(
                features["candidate_id"]
                .to_numpy()[np.random.default_rng(seed).permutation(len(features))[:INITIAL_SAMPLES]]
            )
            actual_initial = set(result.loc[result["query_number"] <= INITIAL_SAMPLES, "candidate_id"])
            target_hits = result["gap expt"].sub(TARGET).abs() <= 1e-12
            suitable = result["gap expt"].between(LOWER, UPPER, inclusive="both")
            first_target = (
                int(result.loc[target_hits, "query_number"].iloc[0])
                if target_hits.any()
                else UNREACHED_SENTINEL
            )
            first_suitable = (
                int(result.loc[suitable, "query_number"].iloc[0])
                if suitable.any()
                else UNREACHED_SENTINEL
            )
            run_summary = summary_by_key[(strategy, seed)]
            checks = {
                "row_count_equals_budget": len(result) == QUERY_BUDGET,
                "query_numbers_contiguous": result["query_number"].tolist()
                == list(range(1, QUERY_BUDGET + 1)),
                "candidate_ids_unique": result["candidate_id"].is_unique,
                "no_duplicate_queries": len(result) == result["candidate_id"].nunique(),
                "budget_not_exceeded": len(result) <= QUERY_BUDGET,
                "same_initial_samples": actual_initial == expected_initial,
                "all_candidates_exist": set(result["candidate_id"]).issubset(all_candidate_ids),
                "feature_target_leakage": TARGET_COLUMN not in features.columns
                if (TARGET_COLUMN := "gap expt")
                else False,
                "summary_validation": all(
                    value
                    for key, value in run_summary["validation"].items()
                    if key != "strategy"
                ),
            }
            if not all(checks.values()):
                validation_failures.append({"strategy": strategy, "seed": seed, **checks})

            best_index = result["best_so_far"].idxmax()
            per_seed_records.append(
                {
                    "strategy": strategy,
                    "seed": seed,
                    "final_best_objective": float(result["best_so_far"].iloc[-1]),
                    "best_candidate_id": result.loc[best_index, "candidate_id"],
                    "best_composition": result.loc[best_index, "composition"],
                    "best_band_gap_eV": float(result.loc[best_index, "gap expt"]),
                    "best_query": int(result.loc[best_index, "query_number"]),
                    "target_reached": bool(target_hits.any()),
                    "first_target_query": first_target,
                    "first_suitable_query": first_suitable,
                    "suitable_count": int(suitable.sum()),
                    "suitable_rate": float(suitable.mean()),
                    "elapsed_seconds": float(run_summary["elapsed_seconds"]),
                    **checks,
                }
            )
            query_records.append(
                pd.DataFrame(
                    {
                        "strategy": strategy,
                        "seed": seed,
                        "query_number": result["query_number"],
                        "best_so_far": result["best_so_far"],
                        "suitable_cumulative_count": suitable.cumsum(),
                        "target_reached_by_query": target_hits.cumsum().astype(bool),
                    }
                )
            )

    per_seed = pd.DataFrame(per_seed_records)
    query_long = pd.concat(query_records, ignore_index=True)
    per_seed.to_csv(BASE / "per_seed_metrics.csv", index=False)
    query_long.to_csv(BASE / "query_metrics_long.csv", index=False)

    query_metrics = (
        query_long.groupby(["strategy", "query_number"], as_index=False)
        .agg(
            best_so_far_mean=("best_so_far", "mean"),
            best_so_far_std=("best_so_far", "std"),
            suitable_cumulative_mean=("suitable_cumulative_count", "mean"),
            suitable_cumulative_std=("suitable_cumulative_count", "std"),
            target_reach_rate=("target_reached_by_query", "mean"),
        )
        .fillna(0.0)
    )
    query_metrics.to_csv(BASE / "query_metrics.csv", index=False)

    validation = {
        "seed_count": 30,
        "strategies": STRATEGIES,
        "query_budget": QUERY_BUDGET,
        "initial_samples": INITIAL_SAMPLES,
        "feature_count": len(features.columns) - 1,
        "candidate_count": len(features),
        "target_column_in_features": "gap expt" in features.columns,
        "validation_failure_count": len(validation_failures),
        "validation_failures": validation_failures,
        "all_validations_passed": not validation_failures,
    }
    (BASE / "aggregate_validation.json").write_text(
        json.dumps(validation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # 1. Full dataset Band gap distribution.
    bins = np.arange(0.0, 12.5, 0.5)
    counts, edges = np.histogram(labels["gap expt"], bins=bins)
    distribution = pd.DataFrame(
        {
            "band_gap_lower_eV": edges[:-1],
            "band_gap_upper_eV": edges[1:],
            "candidate_count": counts,
        }
    )
    fig, ax = plt.subplots(figsize=(8, 5))
    centers = (edges[:-1] + edges[1:]) / 2
    ax.bar(centers, counts, width=0.46, label="Candidates")
    ax.set_title("Experimental Band Gap Distribution")
    ax.set_xlabel("Experimental Band gap (eV)")
    ax.set_ylabel("Number of candidates")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plot_and_save(fig, "full_experiment_band_gap_distribution", distribution)

    # 2. Mean best-so-far curve with standard deviation.
    curve = query_metrics[
        ["strategy", "query_number", "best_so_far_mean", "best_so_far_std"]
    ].copy()
    fig, ax = plt.subplots(figsize=(8, 5))
    for strategy, label, color in [
        ("bayesian_optimization", "Bayesian Optimization", "tab:blue"),
        ("random_search", "Random Search", "tab:orange"),
    ]:
        part = curve[curve["strategy"] == strategy]
        ax.plot(part["query_number"], part["best_so_far_mean"], label=label, color=color)
        ax.fill_between(
            part["query_number"],
            part["best_so_far_mean"] - part["best_so_far_std"],
            part["best_so_far_mean"] + part["best_so_far_std"],
            color=color,
            alpha=0.2,
        )
    ax.axhline(0.0, color="black", linestyle="--", linewidth=1, label="Optimal objective")
    ax.set_title("Mean Best-so-far Objective Across 30 Seeds")
    ax.set_xlabel("Query number")
    ax.set_ylabel("Mean best-so-far objective, -abs(Eg - 1.4)")
    ax.legend()
    ax.grid(alpha=0.3)
    plot_and_save(fig, "full_experiment_mean_best_so_far", curve)

    # 3. Cumulative suitable-material count.
    suitable_curve = query_metrics[
        [
            "strategy",
            "query_number",
            "suitable_cumulative_mean",
            "suitable_cumulative_std",
        ]
    ].copy()
    fig, ax = plt.subplots(figsize=(8, 5))
    for strategy, label, color in [
        ("bayesian_optimization", "Bayesian Optimization", "tab:blue"),
        ("random_search", "Random Search", "tab:orange"),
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
    ax.set_title("Cumulative Suitable-material Discovery")
    ax.set_xlabel("Query number")
    ax.set_ylabel("Cumulative suitable materials (1.1–1.7 eV)")
    ax.legend()
    ax.grid(alpha=0.3)
    plot_and_save(fig, "full_experiment_cumulative_suitable_materials", suitable_curve)

    # 4. Per-seed suitable-material count box plot.
    box_data = per_seed[["strategy", "seed", "suitable_count", "suitable_rate"]].copy()
    fig, ax = plt.subplots(figsize=(7, 5))
    bo_counts = box_data.loc[box_data["strategy"] == "bayesian_optimization", "suitable_count"]
    rs_counts = box_data.loc[box_data["strategy"] == "random_search", "suitable_count"]
    ax.boxplot(
        [bo_counts, rs_counts],
        tick_labels=["Bayesian Optimization", "Random Search"],
        patch_artist=True,
    )
    ax.set_title("Suitable-material Count Across Seeds")
    ax.set_xlabel("Method")
    ax.set_ylabel("Suitable materials (1.1–1.7 eV)")
    ax.legend(handles=[Patch(facecolor="white", edgecolor="black", label="30 seeds")])
    ax.grid(axis="y", alpha=0.3)
    plot_and_save(fig, "full_experiment_suitable_materials_boxplot", box_data)

    # 5. Query-wise target-reaching success rate.
    target_curve = query_metrics[["strategy", "query_number", "target_reach_rate"]].copy()
    target_curve["target_reach_rate_percent"] = target_curve["target_reach_rate"] * 100.0
    fig, ax = plt.subplots(figsize=(8, 5))
    for strategy, label, color in [
        ("bayesian_optimization", "Bayesian Optimization", "tab:blue"),
        ("random_search", "Random Search", "tab:orange"),
    ]:
        part = target_curve[target_curve["strategy"] == strategy]
        ax.plot(
            part["query_number"],
            part["target_reach_rate_percent"],
            label=label,
            color=color,
        )
    ax.set_title("Target Band-gap Discovery Success Rate")
    ax.set_xlabel("Query number")
    ax.set_ylabel("Seeds reaching Eg = 1.4 eV (%)")
    ax.set_ylim(0, 105)
    ax.legend()
    ax.grid(alpha=0.3)
    plot_and_save(fig, "full_experiment_target_reach_success_rate", target_curve)

    print(json.dumps(validation, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
