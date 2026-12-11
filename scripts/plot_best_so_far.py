#!/usr/bin/env python3
"""Plot best-so-far curves from one BO/Random Search result directory."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("result_dir", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    bo = pd.read_csv(args.result_dir / "bayesian_optimization_seed_0.csv")
    random_search = pd.read_csv(args.result_dir / "random_search_seed_0.csv")
    output = args.output or args.result_dir / "best_so_far_curve.png"

    figure, axis = plt.subplots(figsize=(8, 5))
    axis.plot(
        bo["query_number"],
        bo["best_so_far"],
        label="Bayesian Optimization",
        linewidth=2,
    )
    axis.plot(
        random_search["query_number"],
        random_search["best_so_far"],
        label="Random Search",
        linewidth=2,
    )
    axis.axhline(0.0, color="black", linestyle="--", linewidth=1, label="Target Eg = 1.4 eV")
    axis.set_xlabel("Query number")
    axis.set_ylabel("Best-so-far objective: -abs(Eg - 1.4)")
    axis.set_title("matbench_expt_gap — seed 0 preliminary experiment")
    axis.grid(True, alpha=0.3)
    axis.legend()
    figure.tight_layout()
    figure.savefig(output, dpi=160)
    plt.close(figure)
    print(output)


if __name__ == "__main__":
    main()
