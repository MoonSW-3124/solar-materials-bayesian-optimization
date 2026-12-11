# Presentation Guide

## Suggested 10-minute structure

1. **Motivation and objective (1 min)**: Solar absorber screening and `f(x) = -abs(Eg - 1.4)`.
2. **Dataset and features (1 min)**: 4,604 experimental compositions, Magpie descriptors, no synthetic data, no target in features.
3. **Method (2 min)**: GP with Matern kernel, EI/PI/UCB, Random Search, shared initial candidates, oracle queries.
4. **Experimental design (1 min)**: 30 seeds, 10 initial samples, 150 total queries, suitable range 1.1–1.7 eV.
5. **Performance results (2 min)**: objective, exact target attainment, suitable-material discovery, paired statistics.
6. **Materials analysis (2 min)**: exact-target candidates, element and composition-class patterns, representative materials.
7. **Limitations and conclusion (1 min)**: dataset and hyperparameter scope; band gap alone is insufficient for device suitability.

## Core numbers to present

| Method | Final objective mean ± SD | Exact target attainment | Suitable materials mean ± SD |
|---|---:|---:|---:|
| EI | -0.00300 ± 0.00535 | 73.3% | 46.00 ± 10.19 |
| PI | -0.00333 ± 0.00547 | 70.0% | 47.13 ± 10.69 |
| UCB | -0.00333 ± 0.00606 | 73.3% | 46.47 ± 9.87 |
| Random Search | -0.01833 ± 0.02394 | 46.7% | 12.20 ± 3.20 |

Additional dataset facts: 4,604 candidates, 361 candidates in the inclusive 1.1–1.7 eV range (7.841%), and 19 candidates at exactly 1.4 eV.

## Recommended graphs

### Primary comparison

- [Mean best-so-far objective](../results/figures/acquisition_comparison_mean_best_so_far.png)
- [Target attainment rate vs. query](../results/figures/acquisition_comparison_target_attainment_rate.png)
- [Cumulative suitable materials](../results/figures/acquisition_comparison_cumulative_suitable_materials.png)

### Distribution and materials

- [Final objective distribution](../results/figures/acquisition_comparison_final_objective_distribution.png)
- [Suitable-material count distribution](../results/figures/acquisition_comparison_suitable_count_distribution.png)
- [Band gap distribution](../results/materials_analysis_30_seed/figures/material_analysis_band_gap_distribution.png)
- [Frequently discovered suitable materials](../results/materials_analysis_30_seed/figures/material_analysis_top_suitable_materials.png)
- [Element frequency](../results/materials_analysis_30_seed/figures/material_analysis_element_frequency.png)

All listed figures have English labels and corresponding SVG and CSV files in the same figure directory.

## Interpretation points

- Acquisition methods substantially outperform Random Search in average final objective and suitable-material count in this fixed paired experiment.
- Exact 1.4 eV attainment differences were not significant after Holm correction.
- PI had the highest mean suitable-material count, while EI and UCB had the highest exact target attainment rate.
- No acquisition function should be claimed universally superior; the comparison is limited to this dataset, feature representation, GP setup, and fixed hyperparameters.

## Materials table

Use [exact_1_4_eV_materials.csv](../results/materials_analysis_30_seed/exact_1_4_eV_materials.csv) for the complete candidate ID, formula, label, algorithm frequency, and first-query table. Suggested representative candidates are AgBi(PSe3)2, Tl2Cu2SnS4, AgAsSe2, CdSb2Se3Br2, and PRuS.

State explicitly that toxicity, stability, absorption coefficient, direct/indirect character, carrier mobility, defect behavior, abundance, cost, and synthesis feasibility were not available in this dataset and require external validation.
