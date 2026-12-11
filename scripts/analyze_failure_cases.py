#!/usr/bin/env python3
"""Analyze failure and stagnation cases from existing 30-seed logs only."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pymatgen.core import Composition


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results" / "failure_analysis_30_seed"
FIGURES = OUTPUT / "figures"
TARGET = 1.4
SUITABLE_LOW = 1.1
SUITABLE_HIGH = 1.7
TOL = 1e-12
SPECS = {
    "EI": (ROOT / "results/full_seed_0_29", "bayesian_optimization_seed_"),
    "PI": (ROOT / "results/acquisition_comparison_30_seed", "pi_seed_"),
    "UCB": (ROOT / "results/acquisition_comparison_30_seed", "ucb_seed_"),
    "Random Search": (ROOT / "results/full_seed_0_29", "random_search_seed_"),
}


def load_run(method: str, seed: int) -> pd.DataFrame:
    directory, prefix = SPECS[method]
    path = directory / f"{prefix}{seed}.csv"
    frame = pd.read_csv(path)
    frame["method"] = method
    frame["seed"] = seed
    frame["is_improvement"] = np.r_[True, np.diff(frame["best_so_far"].to_numpy()) > TOL]
    frame["suitable"] = frame["gap expt"].between(SUITABLE_LOW, SUITABLE_HIGH, inclusive="both")
    frame["target"] = frame["gap expt"].sub(TARGET).abs() <= TOL
    frame["suitable_cumulative"] = frame["suitable"].cumsum()
    return frame


def stagnation_intervals(frame: pd.DataFrame) -> list[dict[str, object]]:
    stagnant = ~frame["is_improvement"].to_numpy(dtype=bool)
    intervals: list[dict[str, object]] = []
    i = 0
    while i < len(stagnant):
        if not stagnant[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(stagnant) and stagnant[j + 1]:
            j += 1
        intervals.append(
            {
                "method": frame["method"].iloc[0],
                "seed": int(frame["seed"].iloc[0]),
                "start_query": i + 1,
                "end_query": j + 1,
                "duration_queries": j - i + 1,
                "plateau_best_so_far": float(frame["best_so_far"].iloc[i]),
                "target_reached": bool(frame["target"].any()),
                "final_best_objective": float(frame["best_so_far"].iloc[-1]),
                "suitable_count": int(frame["suitable"].sum()),
            }
        )
        i = j + 1
    return intervals


def element_counts(frame: pd.DataFrame, window: str) -> pd.DataFrame:
    selected = frame.iloc[:10] if window == "initial_10" else frame.iloc[10:]
    counts: dict[str, int] = {}
    for formula in selected["composition"]:
        for element in Composition(formula).elements:
            symbol = str(element)
            counts[symbol] = counts.get(symbol, 0) + 1
    n = len(selected)
    return pd.DataFrame(
        [
            {
                "method": frame["method"].iloc[0],
                "seed": int(frame["seed"].iloc[0]),
                "window": window,
                "element": element,
                "selected_candidate_count": count,
                "selected_candidate_fraction": count / n,
            }
            for element, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        ]
    )


def save_figure(fig: plt.Figure, stem: str, data: pd.DataFrame) -> None:
    data.to_csv(FIGURES / f"{stem}.csv", index=False)
    fig.tight_layout()
    fig.savefig(FIGURES / f"{stem}.png", dpi=300)
    fig.savefig(FIGURES / f"{stem}.svg")
    plt.close(fig)


def add_stall_shading(ax: plt.Axes, intervals: pd.DataFrame, method: str) -> None:
    for _, row in intervals[intervals["method"] == method].iterrows():
        if int(row["duration_queries"]) >= 10:
            ax.axvspan(row["start_query"], row["end_query"], alpha=0.12, color="tab:red")


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    all_runs: dict[tuple[str, int], pd.DataFrame] = {}
    intervals: list[dict[str, object]] = []
    summaries: list[dict[str, object]] = []
    concentration: list[pd.DataFrame] = []
    query_rows: list[pd.DataFrame] = []

    for method in SPECS:
        for seed in range(30):
            frame = load_run(method, seed)
            all_runs[(method, seed)] = frame
            intervals.extend(stagnation_intervals(frame))
            concentration.extend([element_counts(frame, "initial_10"), element_counts(frame, "later_11_150")])
            query_rows.append(
                frame[["method", "seed", "query_number", "gap expt", "objective_value", "best_so_far", "suitable_cumulative", "target", "acquisition_value"]]
            )
            longest = sorted(stagnation_intervals(frame), key=lambda row: (-int(row["duration_queries"]), int(row["start_query"])))
            initial = frame.iloc[:10]
            later = frame.iloc[10:]
            summaries.append(
                {
                    "method": method,
                    "seed": seed,
                    "target_reached": bool(frame["target"].any()),
                    "final_best_objective": float(frame["best_so_far"].iloc[-1]),
                    "suitable_count": int(frame["suitable"].sum()),
                    "initial_band_gap_mean_eV": float(initial["gap expt"].mean()),
                    "initial_band_gap_std_eV": float(initial["gap expt"].std(ddof=1)),
                    "initial_band_gap_min_eV": float(initial["gap expt"].min()),
                    "initial_band_gap_max_eV": float(initial["gap expt"].max()),
                    "initial_objective_mean": float(initial["objective_value"].mean()),
                    "initial_objective_std": float(initial["objective_value"].std(ddof=1)),
                    "initial_suitable_count": int(initial["suitable"].sum()),
                    "initial_target_count": int(initial["target"].sum()),
                    "later_band_gap_mean_eV": float(later["gap expt"].mean()),
                    "later_band_gap_std_eV": float(later["gap expt"].std(ddof=1)),
                    "later_suitable_count": int(later["suitable"].sum()),
                    "later_target_count": int(later["target"].sum()),
                    "selected_acquisition_first20_median": float(frame["acquisition_value"].dropna().iloc[:20].median()) if frame["acquisition_value"].notna().any() else np.nan,
                    "selected_acquisition_last20_median": float(frame["acquisition_value"].dropna().iloc[-20:].median()) if frame["acquisition_value"].notna().any() else np.nan,
                    "selected_acquisition_min": float(frame["acquisition_value"].min()) if frame["acquisition_value"].notna().any() else np.nan,
                    "selected_acquisition_max": float(frame["acquisition_value"].max()) if frame["acquisition_value"].notna().any() else np.nan,
                    "longest_stall_start_query": int(longest[0]["start_query"]) if longest else np.nan,
                    "longest_stall_end_query": int(longest[0]["end_query"]) if longest else np.nan,
                    "longest_stall_duration_queries": int(longest[0]["duration_queries"]) if longest else 0,
                    "longest_stall_plateau_best_so_far": float(longest[0]["plateau_best_so_far"]) if longest else np.nan,
                }
            )

    intervals_frame = pd.DataFrame(intervals).sort_values(["method", "seed", "start_query"])
    summaries_frame = pd.DataFrame(summaries)
    concentration_frame = pd.concat(concentration, ignore_index=True)
    query_frame = pd.concat(query_rows, ignore_index=True)
    intervals_frame.to_csv(OUTPUT / "stagnation_intervals.csv", index=False)
    summaries_frame.to_csv(OUTPUT / "failure_seed_summary.csv", index=False)
    concentration_frame.to_csv(OUTPUT / "element_concentration.csv", index=False)
    query_frame.to_csv(OUTPUT / "query_level_failure_analysis.csv", index=False)

    failed = summaries_frame[~summaries_frame["target_reached"]].copy()
    bo_worse_rows = []
    for method in ["EI", "PI", "UCB"]:
        method_data = summaries_frame[summaries_frame["method"] == method].set_index("seed")
        rs_data = summaries_frame[summaries_frame["method"] == "Random Search"].set_index("seed")
        for seed in range(30):
            if method_data.loc[seed, "final_best_objective"] < rs_data.loc[seed, "final_best_objective"] - TOL:
                bo_worse_rows.append({"method": method, "seed": seed, "bo_final_objective": method_data.loc[seed, "final_best_objective"], "random_search_final_objective": rs_data.loc[seed, "final_best_objective"]})
    pd.DataFrame(bo_worse_rows).to_csv(OUTPUT / "bo_worse_than_random_final_objective.csv", index=False)

    # Figure 1: seed 2, where Random Search finds more suitable materials.
    seed2 = query_frame[(query_frame["seed"] == 2) & (query_frame["method"].isin(["EI", "Random Search"]))]
    fig, axes = plt.subplots(2, 1, figsize=(9, 8), sharex=True)
    for method, color in [("EI", "tab:blue"), ("Random Search", "tab:orange")]:
        part = seed2[seed2["method"] == method]
        axes[0].plot(part["query_number"], part["best_so_far"], label=method, color=color)
        axes[1].plot(part["query_number"], part["suitable_cumulative"], label=method, color=color)
    add_stall_shading(axes[0], intervals_frame[intervals_frame["seed"] == 2], "EI")
    add_stall_shading(axes[0], intervals_frame[intervals_frame["seed"] == 2], "Random Search")
    axes[0].axhline(0, color="black", linestyle="--", linewidth=1, label="Exact target objective")
    axes[0].set_title("Seed 2: Random Search Finds More Suitable Materials Despite Objective Stagnation")
    axes[0].set_ylabel("Best-so-far objective")
    axes[1].set_xlabel("Query number")
    axes[1].set_ylabel("Cumulative suitable materials")
    for ax in axes:
        ax.grid(alpha=0.3)
        ax.legend()
    save_figure(fig, "a8_seed2_random_search_suitable_material_advantage", seed2)

    # Figure 2: seed 6, a representative BO target failure.
    seed6 = query_frame[(query_frame["seed"] == 6) & (query_frame["method"].isin(["EI", "Random Search"]))]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for method, color in [("EI", "tab:blue"), ("Random Search", "tab:orange")]:
        part = seed6[seed6["method"] == method]
        ax.plot(part["query_number"], part["best_so_far"], label=method, color=color)
    add_stall_shading(ax, intervals_frame[intervals_frame["seed"] == 6], "EI")
    ax.axhline(0, color="black", linestyle="--", linewidth=1, label="Exact target objective")
    ax.set_title("Seed 6: Bayesian Optimization Stalls Below the Exact 1.4 eV Target")
    ax.set_xlabel("Query number")
    ax.set_ylabel("Best-so-far objective")
    ax.grid(alpha=0.3)
    ax.legend()
    save_figure(fig, "a8_seed6_bo_target_failure_stall", seed6)

    # Figure 3: observed band-gap shift in seed 6.
    seed6_dist = []
    for method in ["EI", "Random Search"]:
        frame = all_runs[(method, 6)]
        for window, part in [("Initial queries 1–10", frame.iloc[:10]), ("Later queries 11–150", frame.iloc[10:])]:
            for value in part["gap expt"]:
                seed6_dist.append({"method": method, "window": window, "band_gap_eV": float(value)})
    dist = pd.DataFrame(seed6_dist)
    fig, ax = plt.subplots(figsize=(8, 5.5))
    groups = [("EI", "Initial queries 1–10"), ("EI", "Later queries 11–150"), ("Random Search", "Initial queries 1–10"), ("Random Search", "Later queries 11–150")]
    values = [dist[(dist.method == m) & (dist.window == w)]["band_gap_eV"] for m, w in groups]
    labels = [f"{m}\n{w.replace(' queries', '')}" for m, w in groups]
    ax.boxplot(values, tick_labels=labels, showfliers=False)
    ax.axhspan(1.1, 1.7, color="tab:orange", alpha=0.12, label="Suitable range: 1.1–1.7 eV")
    ax.axhline(1.4, color="black", linestyle="--", linewidth=1, label="Target: 1.4 eV")
    ax.set_title("Seed 6: BO Later Queries Concentrate Above the 1.4 eV Target")
    ax.set_ylabel("Experimental band gap (eV)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend()
    save_figure(fig, "a8_seed6_band_gap_distribution_shift", dist)

    metadata = {
        "source_only_existing_logs": True,
        "new_experiments_run": False,
        "target_definition": "abs(gap - 1.4) <= 1e-12",
        "suitable_definition": "1.1 <= gap <= 1.7 inclusive",
        "stagnation_definition": "consecutive queries with no positive best-so-far improvement; query 1 is initialization and is not counted as a stall",
        "gp_mean_and_std_available_in_logs": False,
        "acquisition_value_available_for": ["EI", "PI", "UCB"],
        "analysis_scope": "30 seeds x 4 algorithms x 150 queries",
        "representative_seed_2": "Random Search has 12 suitable discoveries versus EI's 2; EI reaches exact target at query 120 while Random Search does not",
        "representative_seed_6": "EI does not reach target and has a longest plateau from query 50 through 150",
    }
    (OUTPUT / "analysis_metadata.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
