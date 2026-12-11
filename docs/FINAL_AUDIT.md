# Final Submission Audit

## Scope

This audit is a read-only review of the completed Materials Informatics project. No BO experiment, acquisition hyperparameter, package installation, Git commit, Git push, or external upload was performed. Existing experiment logs and outputs were not changed.

Audit date: 2026-12-11 (environment date)

## Classification

| Severity | Finding |
|---|---|
| Critical | None found |
| Minor | README and raw-file checksum were missing before this audit; added without changing code or experiment outputs. Scripts use project-root-relative paths, so commands must be run from the project root. |
| None | Scientific validation, result preservation, privacy scan, and repository hygiene checks passed within the available evidence. |

## Scientific validity

### Objective and acquisition functions

- Objective implementation is `-abs(Eg - 1.4)` and is evaluated only after Oracle selection.
- EI uses the configured `xi=0.0` and handles zero predictive standard deviation by returning zero EI for that candidate.
- PI implements `Phi((mu - best - xi) / sigma)` with `xi=0.0`; zero sigma returns zero PI.
- UCB implements `mu + kappa*sigma` with `kappa=2.0`.
- Formula smoke checks for PI and UCB are true in [acquisition_comparison_30_seed/summary.json](../results/acquisition_comparison_30_seed/summary.json).

### Gaussian Process and preprocessing

- Surrogate: `GaussianProcessRegressor`.
- Kernel: Matern, `nu=2.5`, length scale `1.0`.
- GP: `alpha=1e-6`, `normalize_y=true`, kernel optimization disabled.
- StandardScaler is fit on the feature matrix only. The label column is rejected if it appears in the feature file.
- Feature and label candidate IDs are checked for alignment; missing and non-finite features are rejected.

### Oracle, leakage, and query controls

- `Oracle.query()` is the only algorithm-side label access point and rejects repeated candidate indices.
- The feature file does not contain `gap expt`; acquisition comparison validation reports `target_not_in_feature_file=true`.
- All 120 full runs (4 methods × 30 seeds) have 150 rows, contiguous query numbers, unique candidate IDs, valid candidate IDs, finite objectives, and monotonic best-so-far values.
- The same initial 10 candidates are verified for each seed across all four methods.
- Aggregate acquisition comparison validation failure count is 0.

### Statistical analysis

- Same-seed paired data were used for Wilcoxon signed-rank tests and exact McNemar tests.
- Paired bootstrap mean differences use 10,000 replicates and recorded seed `20261211`.
- Holm step-down correction was applied across 18 pairwise metric tests.
- Wilcoxon assumptions and limitations are documented in [ACQUISITION_COMPARISON.md](ACQUISITION_COMPARISON.md).
- Unreached target query is recorded as 151 only as a censoring sentinel; query 151 was not executed.
- Exact target attainment uses `abs(Eg - 1.4) <= 1e-12`; suitable range is inclusive `1.1 <= Eg <= 1.7`.

### Materials analysis denominator audit

- Dataset denominator: 4,604 rows; suitable denominator: 361 rows (7.841%).
- Exact 1.4 eV candidate count: 19 unique candidate IDs.
- Materials analysis distinguishes repeated discovery counts from unique candidate counts.
- Composition class denominator is the number of unique materials in each scope. Motif labels are intentionally multi-label, so motif fractions do not sum to 100%.
- Materials analysis reads existing logs only and records `new_experiment_runs=false` and `existing_results_modified=false`.

## Reproducibility

- Python: 3.12.16.
- uv: 0.13.14, project-local tool.
- Pinned environment: [requirements.txt](../requirements.txt).
- Dataset: `matbench_expt_gap`, target `gap expt` in eV.
- Raw source URL, download command, and SHA-256 are in [data/raw/README.md](../data/raw/README.md).
- Raw checksum: `783e7d1461eb83b00b2f2942da4b95fda5e58a0d1ae26b581c24cf8a82ca75b2`.
- Config: [config.yaml](../config.yaml), including target, GP, acquisition hyperparameters, seeds 0–29, initial samples 10, and budget 150.
- Scripts resolve the project data layout through project-root-relative paths; execution should start from the project root. No hard-coded user-specific absolute paths were found in project code or documentation.
- Existing research records remain in [docs/](./).

## Script I/O summary

| Script | Inputs | Outputs |
|---|---|---|
| `featurize_matbench_expt_gap.py` | `data/raw/matbench_expt_gap.json.gz` | `data/processed/` feature, label, metadata files |
| `run_bayesian_optimization.py` | `config.yaml`, processed feature/label CSVs | EI/Random Search query logs and summaries |
| `run_acquisition_comparison.py` | `config.yaml`, processed feature/label CSVs, shared runner functions | PI/UCB query logs and summaries |
| `analyze_full_experiment.py` | full EI/Random Search logs | full-experiment metrics and figures |
| `analyze_statistical_results.py` | full EI/Random Search metrics/query logs | paired tests, bootstrap CI, query-budget analysis, figures |
| `analyze_acquisition_comparison.py` | EI/Random Search and PI/UCB logs | four-method metrics, Holm tests, figures |
| `analyze_materials.py` | four-method logs, processed labels | exact/suitable material tables, composition summaries, figures |

## Dataset, library, and license notes

- Matbench source, benchmark metadata, and download address are documented in [data/raw/README.md](../data/raw/README.md).
- The Matbench repository identifies an MIT license.
- Official project pages identify pymatgen as MIT licensed and matminer as BSD-style licensed.
- The pinned dependency set includes transitive dependencies. A final redistribution should retain applicable third-party notices and cite Matbench, matminer, pymatgen, scikit-learn, and the relevant feature papers.

## Privacy and Git audit

- Project-file scan found no names, student IDs, emails, credentials, API keys, or tokens.
- No user-specific absolute paths were found in project code, documentation, configuration, or Git-tracked candidate files.
- `.gitignore` excludes `.venv/`, `.uv/`, `.uv-python/`, `.env`, Python caches, build artifacts, and common tool caches.
- Git author configuration is unset in this checkout and there is no commit history to inspect.
- No Git history was rewritten; no commit, push, or upload was performed.

## Submission recommendation

The project is suitable for submission after reviewing the Minor notes above. Run commands from the project root, include the source/provenance and documentation files, and exclude local environments, caches, secrets, and any file not explicitly intended as a deliverable.
