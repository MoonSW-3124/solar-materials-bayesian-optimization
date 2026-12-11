# Statistical Analysis

## 분석 범위와 재현성

이 분석은 기존 [30-seed per-seed 결과](../results/full_seed_0_29/per_seed_metrics.csv)와 [query별 결과](../results/full_seed_0_29/query_metrics_long.csv)만 읽었다. BO 또는 Random Search를 재실행하지 않았고, 기존 예비실험·본실험 결과를 덮어쓰지 않았다.

- Paired unit: 같은 random seed의 BO와 Random Search
- Pair 수: 30
- Bootstrap replicates: 10,000
- Bootstrap RNG seed: 20261211
- 분석 실행 시간: 약 0.615초
- Suitable metric: 1.1 ≤ `gap expt` ≤ 1.7 eV
- Target metric: `abs(gap expt - 1.4)` ≤ 1e-12
- 미도달 first-target query: 151 (`query budget + 1`)로 censoring 표시

Suitable-material discovery count는 pilot experiment 이후 연구 목적에 맞춰 추가한 exploratory metric이다. 따라서 이 metric은 본실험의 사전 확정 primary endpoint가 아니라, 목표 주변 영역을 얼마나 폭넓게 탐색했는지 보기 위한 보조 지표로 해석한다.

## Paired statistical tests

모든 paired difference는 `BO - Random Search`로 계산했다. Objective는 클수록 좋고, suitable count도 클수록 좋다.

| Metric | BO mean | Random Search mean | Paired difference mean | Bootstrap 95% CI | Wilcoxon W | p-value | Rank-biserial effect |
|---|---:|---:|---:|---:|---:|---:|---:|
| Final best objective | -0.00300 | -0.01833 | **0.01533** | [0.00733, 0.02400] | 9.0 | **0.001329** | **0.882** |
| Suitable materials discovered | 46.00 | 12.20 | **33.80** | [29.8667, 36.7667] | 1.0 | **0.000001904** | **0.996** |

Wilcoxon signed-rank test는 양측 검정이며, objective의 0 difference 13개는 `zero_method="wilcox"`로 제외되어 nonzero pair 17개가 사용됐다. Suitable count에는 nonzero pair 30개가 사용됐다. Bootstrap CI는 paired seed vector를 함께 resample한 percentile 95% CI다.

### Exact McNemar test for exact 1.4 eV attainment

| Paired outcome | Count |
|---|---:|
| BO success / Random Search failure | 11 |
| BO failure / Random Search success | 3 |
| Discordant pairs | 14 |
| BO-over-Random matched-pairs odds ratio | 3.667 |
| Exact two-sided p-value | 0.057373 |

McNemar 검정에서는 각 seed를 binary outcome으로 두고, 150 query 안에 정확한 1.4 eV를 찾았는지를 비교했다. BO의 성공률은 22/30, Random Search는 14/30이다. 효과 방향은 BO에 유리하지만, exact two-sided p-value는 0.05보다 커 conventional 5% 수준에서 통계적으로 유의하다고 단정하지 않는다.

## Query budget analysis

아래 값은 추가 실행 없이 기존 query log에서 추출했다. 평균과 표준편차는 30개 seed 모두를 포함한다.

| Query | BO best objective mean ± std | Random best objective mean ± std | BO target success | Random target success | BO suitable cumulative mean ± std | Random suitable cumulative mean ± std |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | -0.2330 ± 0.2243 | -0.2330 ± 0.2243 | 6.7% | 6.7% | 1.07 ± 0.94 | 1.07 ± 0.94 |
| 25 | -0.0830 ± 0.1223 | -0.1403 ± 0.1021 | 26.7% | 6.7% | 6.17 ± 3.77 | 2.13 ± 1.53 |
| 50 | -0.0413 ± 0.1077 | -0.0700 ± 0.0806 | 36.7% | 23.3% | 13.70 ± 5.84 | 4.37 ± 1.97 |
| 75 | -0.0307 ± 0.1085 | -0.0460 ± 0.0534 | 50.0% | 30.0% | 21.63 ± 6.94 | 6.27 ± 2.23 |
| 100 | -0.0260 ± 0.1087 | -0.0313 ± 0.0377 | 60.0% | 36.7% | 30.10 ± 8.00 | 8.53 ± 2.43 |
| 125 | -0.0040 ± 0.00675 | -0.0207 ± 0.0241 | 70.0% | 40.0% | 38.40 ± 9.10 | 10.47 ± 2.81 |
| 150 | -0.0030 ± 0.00535 | -0.0183 ± 0.0239 | 73.3% | 46.7% | 46.00 ± 10.19 | 12.20 ± 3.20 |

미도달 seed는 target success rate에서 false로 유지했다. First-target query의 151은 실제 query가 아니라 censoring sentinel이므로, 실제 평균 도달 시간으로 해석하지 않는다.

## 해석

### BO에 유리한 결과

- Final best objective의 paired difference CI가 0보다 높고 Wilcoxon p-value가 0.001329였다.
- Suitable-material count difference의 bootstrap CI가 0보다 높고, 효과크기 0.996으로 매우 컸다.
- BO는 30개 seed 중 29개에서 suitable count가 Random Search보다 높았다.
- Query 25 이후 BO의 평균 objective, target attainment rate, suitable cumulative count가 모두 더 높았다.

### BO에 불리하거나 제한적인 결과

- Exact McNemar p-value는 0.057373으로 5% 기준 유의성에 도달하지 못했다.
- BO는 8개 seed에서 1.4 eV에 도달하지 못했고, Random Search도 16개 seed에서 미도달했다.
- Suitable-material count 기준으로 BO가 진 seed는 29개지만 seed 2에서는 Random Search가 더 많았다.
- BO는 계산 비용이 Random Search보다 훨씬 크다.
- 두 Wilcoxon 검정과 McNemar 검정에 대해 multiple-comparison correction을 적용하지 않았으므로 p-value를 확정적 단일 가설 검정으로 해석하지 않는다.

## 가정과 한계

- Paired analysis는 동일 seed의 두 결과가 직접 대응한다는 점을 사용한다.
- Wilcoxon signed-rank test는 paired differences의 대칭성 및 독립적인 pair를 가정한다. 30개의 seed는 실험적 반복이지만, 실제 재료 공간 전체의 무작위 표본이라고 보장되지는 않는다.
- Objective와 suitable count에는 ties와 discrete values가 존재한다. 특히 objective의 0 difference가 있어 Wilcoxon의 zero handling이 필요했다.
- Exact McNemar test는 binary paired outcome과 discordant pair의 null 대칭성을 검정한다. 성공률 차이의 방향은 BO에 유리하지만 p-value가 경계선에 있다.
- Bootstrap CI는 30개 seed의 empirical distribution을 resample한 것으로, 다른 데이터셋·다른 알고리즘 설정으로의 일반화를 보장하지 않는다.
- 현재 분석은 하나의 후보 데이터셋, 하나의 Feature 표현, 하나의 fixed GP kernel 설정에 한정된다.

## 산출물

- [paired_statistical_tests.csv](../results/statistical_analysis_30_seed/paired_statistical_tests.csv)
- [mcnemar_exact.json](../results/statistical_analysis_30_seed/mcnemar_exact.json)
- [paired_differences.csv](../results/statistical_analysis_30_seed/paired_differences.csv)
- [query_budget_comparison.csv](../results/statistical_analysis_30_seed/query_budget_comparison.csv)
- [analysis_metadata.json](../results/statistical_analysis_30_seed/analysis_metadata.json)
- [Paired difference PNG](../results/figures/statistical_paired_difference.png), [SVG](../results/figures/statistical_paired_difference.svg), [CSV](../results/figures/statistical_paired_difference.csv)
- [Target attainment PNG](../results/figures/statistical_target_attainment_rate_vs_query.png), [SVG](../results/figures/statistical_target_attainment_rate_vs_query.svg), [CSV](../results/figures/statistical_target_attainment_rate_vs_query.csv)
- [Suitable materials PNG](../results/figures/statistical_suitable_materials_vs_query.png), [SVG](../results/figures/statistical_suitable_materials_vs_query.svg), [CSV](../results/figures/statistical_suitable_materials_vs_query.csv)
