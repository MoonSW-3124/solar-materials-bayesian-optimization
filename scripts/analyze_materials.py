#!/usr/bin/env python3
"""Post-hoc materials analysis using existing four-algorithm logs only."""

from __future__ import annotations

import json
import re
import time
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from pymatgen.core import Composition


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "materials_analysis_30_seed"
FIG = OUT / "figures"
DATASET = ROOT / "data" / "processed" / "matbench_expt_gap_labels.csv"
ALGORITHMS = {
    "EI": ROOT / "results" / "full_seed_0_29",
    "PI": ROOT / "results" / "acquisition_comparison_30_seed",
    "UCB": ROOT / "results" / "acquisition_comparison_30_seed",
    "Random Search": ROOT / "results" / "full_seed_0_29",
}


def load_logs() -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for algorithm, directory in ALGORITHMS.items():
        pattern = "bayesian_optimization_seed_*.csv" if algorithm == "EI" else (
            "random_search_seed_*.csv" if algorithm == "Random Search" else f"{algorithm.lower()}_seed_*.csv"
        )
        for path in sorted(directory.glob(pattern)):
            frame = pd.read_csv(path)
            frame["algorithm"] = algorithm
            frame["seed"] = int(path.stem.rsplit("_", 1)[1])
            frames.append(frame)
    result = pd.concat(frames, ignore_index=True)
    expected = 4 * 30 * 150
    if len(result) != expected:
        raise ValueError(f"Expected {expected} log rows, found {len(result)}")
    if result.duplicated(["algorithm", "seed", "query_number"]).any():
        raise ValueError("Duplicate algorithm/seed/query rows")
    return result


def classify(composition: str) -> dict[str, object]:
    comp = Composition(composition)
    elements = sorted(str(el) for el in comp.elements)
    n = len(elements)
    return {
        "elements": elements,
        "element_count": n,
        "element_class": "Binary" if n == 2 else "Ternary" if n == 3 else "Quaternary+" if n >= 4 else "Unary",
        "oxide": "O" in elements,
        "sulfide": "S" in elements,
        "selenide": "Se" in elements,
        "telluride": "Te" in elements,
        "halide": bool(set(elements) & {"F", "Cl", "Br", "I"}),
    }


def candidate_table(labels: pd.DataFrame, logs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for candidate_id, group in logs.groupby("candidate_id", sort=True):
        first = group.sort_values("query_number").iloc[0]
        rows.append({
            "candidate_id": candidate_id,
            "chemical_formula": first["composition"],
            "experimental_band_gap_eV": float(first["gap expt"]),
        })
    table = pd.DataFrame(rows)
    counts = logs.groupby(["candidate_id", "algorithm"]).size().unstack(fill_value=0)
    first_query = logs.groupby(["candidate_id", "algorithm"])["query_number"].min().unstack()
    for algorithm in ALGORITHMS:
        table[f"{algorithm}_discovery_count"] = table["candidate_id"].map(counts.get(algorithm, pd.Series(dtype=int))).fillna(0).astype(int)
        table[f"{algorithm}_first_query"] = table["candidate_id"].map(first_query.get(algorithm, pd.Series(dtype=int))).fillna(pd.NA).astype("Int64")
    table["discovery_count_all_algorithms"] = table[[f"{a}_discovery_count" for a in ALGORITHMS]].sum(axis=1)
    table["unique_algorithm_count"] = (table[[f"{a}_discovery_count" for a in ALGORITHMS]] > 0).sum(axis=1)
    return table.sort_values(["experimental_band_gap_eV", "candidate_id"]).reset_index(drop=True)


def element_summary(materials: pd.DataFrame, dataset_labels: pd.DataFrame, name: str) -> pd.DataFrame:
    counts = Counter()
    for formula in materials["chemical_formula"]:
        counts.update(classify(formula)["elements"])
    total = len(materials)
    rows = [{"scope": name, "element": element, "material_count": count, "material_fraction": count / total if total else 0.0}
            for element, count in counts.most_common()]
    return pd.DataFrame(rows)


def composition_summary(materials: pd.DataFrame, name: str) -> pd.DataFrame:
    rows = []
    for _, row in materials.iterrows():
        info = classify(row["chemical_formula"])
        rows.append({"scope": name, "candidate_id": row["candidate_id"], **info})
    return pd.DataFrame(rows)


def make_figures(dataset: pd.DataFrame, top: pd.DataFrame, element: pd.DataFrame) -> None:
    plt.rcParams.update({"font.size": 10, "figure.dpi": 120})
    # 1. Dataset distribution and suitable range.
    counts, edges = pd.cut(dataset["gap expt"], bins=40, retbins=True, include_lowest=True)
    histogram = dataset.assign(bin=counts).groupby("bin", observed=False).size().reset_index(name="candidate_count")
    histogram["bin_left_eV"] = histogram["bin"].map(lambda x: x.left)
    histogram["bin_right_eV"] = histogram["bin"].map(lambda x: x.right)
    histogram[["bin_left_eV", "bin_right_eV", "candidate_count"]].to_csv(FIG / "material_analysis_band_gap_distribution.csv", index=False)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(dataset["gap expt"], bins=edges, color="#4C78A8", alpha=0.85, edgecolor="white")
    ax.axvspan(1.1, 1.7, color="#F58518", alpha=0.18, label="Suitable range: 1.1–1.7 eV")
    ax.set(title="Matbench Experimental Band Gap Distribution", xlabel="Experimental band gap (eV)", ylabel="Number of candidates")
    ax.legend()
    save_plot(fig, "material_analysis_band_gap_distribution")

    # 2. Most frequently discovered suitable materials.
    order = top.sort_values("all_algorithm_discovery_count", ascending=True).tail(10)
    order[["candidate_id", "chemical_formula", "experimental_band_gap_eV", "all_algorithm_discovery_count"]].to_csv(FIG / "material_analysis_top_suitable_materials.csv", index=False)
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.barh(order["chemical_formula"], order["all_algorithm_discovery_count"], color="#59A14F")
    ax.set(title="Most Frequently Discovered Suitable Materials", xlabel="Discovery count across 4 algorithms and 30 seeds", ylabel="Chemical formula")
    save_plot(fig, "material_analysis_top_suitable_materials")

    # 3. Element frequency by scope.
    pivot = element[element["element"].isin(element.groupby("element")["material_count"].sum().nlargest(12).index)].pivot(index="element", columns="scope", values="material_count").fillna(0)
    pivot = pivot.sort_values(pivot.columns[0], ascending=True)
    pivot.reset_index().to_csv(FIG / "material_analysis_element_frequency.csv", index=False)
    fig, ax = plt.subplots(figsize=(9, 6))
    pivot.plot.barh(ax=ax, color=["#4C78A8", "#F58518", "#E45756", "#72B7B2"])
    ax.set(title="Element Frequency in Dataset and Discovered Materials", xlabel="Number of unique materials", ylabel="Element")
    ax.legend(title="Scope")
    save_plot(fig, "material_analysis_element_frequency")


def save_plot(fig: plt.Figure, stem: str) -> None:
    fig.tight_layout()
    fig.savefig(FIG / f"{stem}.png", dpi=300)
    fig.savefig(FIG / f"{stem}.svg")
    plt.close(fig)


def main() -> None:
    start = time.perf_counter()
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    labels = pd.read_csv(DATASET)
    logs = load_logs()
    all_discovered = candidate_table(labels, logs)
    exact = all_discovered[all_discovered["experimental_band_gap_eV"].eq(1.4)].copy()
    suitable = all_discovered[all_discovered["experimental_band_gap_eV"].between(1.1, 1.7, inclusive="both")].copy()
    dataset_info = labels["gap expt"].describe().to_frame("value")
    dataset_summary = {
        "candidate_count": int(len(labels)),
        "columns": labels.columns.tolist(),
        "missing_values": int(labels.isna().sum().sum()),
        "duplicate_rows": int(labels.duplicated().sum()),
        "band_gap_zero_count": int(labels["gap expt"].eq(0).sum()),
        "band_gap_suitable_count": int(labels["gap expt"].between(1.1, 1.7, inclusive="both").sum()),
        "band_gap_suitable_fraction": float(labels["gap expt"].between(1.1, 1.7, inclusive="both").mean()),
        "band_gap_statistics_eV": {k: float(v) for k, v in dataset_info["value"].to_dict().items()},
    }
    exact.to_csv(OUT / "exact_1_4_eV_materials.csv", index=False)
    suitable.to_csv(OUT / "suitable_materials_all.csv", index=False)

    top_rows = []
    for algorithm in ALGORITHMS:
        subset = suitable[["candidate_id", "chemical_formula", "experimental_band_gap_eV", f"{algorithm}_discovery_count", f"{algorithm}_first_query"]].copy()
        subset = subset.rename(columns={f"{algorithm}_discovery_count": "discovery_count", f"{algorithm}_first_query": "first_query"})
        subset["algorithm"] = algorithm
        top_rows.append(subset.sort_values(["discovery_count", "candidate_id"], ascending=[False, True]).head(10))
    top = pd.concat(top_rows, ignore_index=True)
    top.to_csv(OUT / "top10_suitable_by_algorithm.csv", index=False)

    suitable["all_algorithm_discovery_count"] = suitable[[f"{a}_discovery_count" for a in ALGORITHMS]].sum(axis=1)
    top_all = suitable.sort_values(["all_algorithm_discovery_count", "candidate_id"], ascending=[False, True]).head(10)
    element = pd.concat([
        element_summary(labels.rename(columns={"gap expt": "experimental_band_gap_eV", "composition": "chemical_formula", "candidate_id": "candidate_id"}), labels, "Full dataset"),
        *[element_summary(suitable[suitable[f"{a}_discovery_count"] > 0], labels, a) for a in ALGORITHMS],
    ], ignore_index=True)
    element.to_csv(OUT / "element_frequency.csv", index=False)
    comp = pd.concat([
        composition_summary(labels.rename(columns={"gap expt": "experimental_band_gap_eV", "composition": "chemical_formula", "candidate_id": "candidate_id"}), "Full dataset"),
        *[composition_summary(suitable[suitable[f"{a}_discovery_count"] > 0], a) for a in ALGORITHMS],
    ], ignore_index=True)
    comp.to_csv(OUT / "composition_classification.csv", index=False)

    class_rows = []
    for scope, group in comp.groupby("scope"):
        class_rows.extend({"scope": scope, "classification": "element_class", "category": cat, "unique_material_count": int((group["element_class"] == cat).sum()), "fraction": float((group["element_class"] == cat).mean())} for cat in ["Unary", "Binary", "Ternary", "Quaternary+"])
        for cat in ["oxide", "sulfide", "selenide", "telluride", "halide"]:
            class_rows.append({"scope": scope, "classification": "motif_presence", "category": cat, "unique_material_count": int(group[cat].sum()), "fraction": float(group[cat].mean())})
    pd.DataFrame(class_rows).to_csv(OUT / "composition_class_summary.csv", index=False)

    make_figures(labels, top_all, element)
    elapsed = time.perf_counter() - start
    summary = {"analysis_time_seconds": elapsed, "new_experiment_runs": False, "existing_results_modified": False, "log_rows": int(len(logs)), "unique_discovered_materials_all_algorithms": int(len(all_discovered)), "exact_1_4_eV_unique_materials": int(len(exact)), "suitable_unique_materials_all_algorithms": int(len(suitable)), "dataset": dataset_summary, "classification_is_multi_label_for_motifs": True}
    (OUT / "analysis_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
