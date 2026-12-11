# Solar Absorber Band Gap Optimization

Materials Informatics project for searching composition candidates near an experimental band gap of 1.4 eV.

## Research objective

The objective is to maximize:

```text
f(x) = -abs(Eg - 1.4)
```

The candidate pool is the 4,604-row `matbench_expt_gap` composition dataset. Features are generated from composition with Magpie ElementProperty descriptors. The experiment compares:

- Bayesian Optimization with GaussianProcessRegressor, Matern kernel (`nu=2.5`), and Expected Improvement (EI)
- Probability of Improvement (PI, `xi=0.0`)
- Upper Confidence Bound (UCB, `kappa=2.0`)
- Random Search baseline

All methods use the same 10 initial candidates for each seed, query budget 150 including the initial samples, and seeds 0–29. The actual label is exposed only through the oracle after a candidate is selected.

## Environment

- Python 3.12.16
- Project-local `.venv/bin/python`
- Project-local `.uv/bin/uv` for package management
- Pinned packages: [requirements.txt](requirements.txt)

## Reproduction order

Run commands from the project root:

```bash
# Create/activate the project environment according to the local setup.
source .venv/bin/activate

# Install the pinned environment if needed.
.uv/bin/uv pip install --python .venv/bin/python -r requirements.txt

# Recreate processed Magpie features and labels from the retained raw source.
python scripts/featurize_matbench_expt_gap.py

# Run the short BO/Random Search test.
python scripts/run_bayesian_optimization.py

# Run the full EI/Random Search experiment only when a fresh experiment is intended.
python scripts/run_bayesian_optimization.py --full --output-dir results/full_seed_0_29

# Run PI/UCB only when a fresh acquisition comparison is intended.
python scripts/run_acquisition_comparison.py --mode smoke --output-dir results/acquisition_comparison_smoke
python scripts/run_acquisition_comparison.py --mode full --output-dir results/acquisition_comparison_30_seed

# Read existing results for statistical and materials analyses.
python scripts/analyze_full_experiment.py
python scripts/analyze_statistical_results.py
python scripts/analyze_acquisition_comparison.py
python scripts/analyze_materials.py
python scripts/analyze_failure_cases.py
```

The existing submitted results should be treated as immutable evidence. The analysis scripts read existing logs and write separate analysis outputs; they do not rerun BO.

## Main outputs

- Research records: [docs/](docs/)
- Raw provenance: [data/raw/README.md](data/raw/README.md)
- Processed features and labels: [data/processed/](data/processed/)
- Preliminary experiment: [results/preliminary_seed_0/](results/preliminary_seed_0/)
- 30-seed EI/Random Search experiment: [results/full_seed_0_29/](results/full_seed_0_29/)
- 30-seed PI/UCB experiment: [results/acquisition_comparison_30_seed/](results/acquisition_comparison_30_seed/)
- Statistical analysis: [results/acquisition_comparison_analysis_30_seed/](results/acquisition_comparison_analysis_30_seed/)
- Materials analysis: [results/materials_analysis_30_seed/](results/materials_analysis_30_seed/)
- Presentation figures: [results/figures/](results/figures/)
- A8 failure analysis: [docs/FAILURE_ANALYSIS.md](docs/FAILURE_ANALYSIS.md) and [results/failure_analysis_30_seed/](results/failure_analysis_30_seed/)
- B1/B2 reproducibility record: [docs/REPRODUCIBILITY_TEST.md](docs/REPRODUCIBILITY_TEST.md)

## Key full-experiment results

| Method | Final objective mean ± SD | Exact 1.4 eV attainment | Suitable materials mean ± SD |
|---|---:|---:|---:|
| EI | -0.00300 ± 0.00535 | 22/30 (73.3%) | 46.00 ± 10.19 |
| PI | -0.00333 ± 0.00547 | 21/30 (70.0%) | 47.13 ± 10.69 |
| UCB | -0.00333 ± 0.00606 | 22/30 (73.3%) | 46.47 ± 9.87 |
| Random Search | -0.01833 ± 0.02394 | 14/30 (46.7%) | 12.20 ± 3.20 |

Suitable means an experimental band gap in the inclusive range 1.1–1.7 eV. These results are limited to this dataset, feature representation, GP configuration, and fixed acquisition hyperparameters; they do not establish universal superiority.

## Failure analysis and independent reproducibility

The A8 post-hoc analysis uses existing 30-seed logs to show target failures and best-so-far stagnation. It does not rerun BO. The representative cases are seed 2, where Random Search found 12 suitable materials versus EI's 2, and seed 6, where EI stalled from query 50 through 150 below the exact target. See [docs/FAILURE_ANALYSIS.md](docs/FAILURE_ANALYSIS.md) and the English figures under [results/failure_analysis_30_seed/](results/failure_analysis_30_seed/).

The B1/B2 verification used a separate fresh environment and reproduced the headline means, standard deviations, target attainment rates, suitable-material counts, and all per-seed query logs exactly. GitHub clone authentication was unavailable, so the verification used a separate checkout of local commit `beb0c21`; this limitation is recorded in [docs/REPRODUCIBILITY_TEST.md](docs/REPRODUCIBILITY_TEST.md). The failure-analysis script and outputs were created after that commit and are therefore verified separately from the committed baseline.

## Limitations and licensing

Band gap alone does not establish photovoltaic suitability. Toxicity, stability, absorption coefficient, direct/indirect character, carrier transport, defects, abundance, cost, and synthesis feasibility require separate validation.

The raw dataset source and checksum are recorded in [data/raw/README.md](data/raw/README.md). The Matbench repository is MIT licensed; matminer is distributed under a BSD-style license; pymatgen is MIT licensed. Cite the original Matbench dataset and the relevant matminer featurizer/library papers when presenting results. Review the licenses of all transitive dependencies before redistribution.

## Privacy and repository hygiene

Do not commit `.venv/`, `.uv/`, `.uv-python/`, `.env`, Python caches, credentials, or local editor caches. No Git commit, push, or external upload is part of the reproduction workflow.
