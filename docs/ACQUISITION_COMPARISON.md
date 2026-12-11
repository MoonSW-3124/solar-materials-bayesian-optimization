# Acquisition Function Comparison

## 실험 범위

기존 `matbench_expt_gap` 본실험의 seed 0–29, 초기 10개 후보, query budget 150을 재사용한 acquisition function 비교다. 기존 EI와 Random Search 결과는 [results/full_seed_0_29/](../results/full_seed_0_29/)에서 읽었고, 신규 PI/UCB 결과만 [results/acquisition_comparison_30_seed/](../results/acquisition_comparison_30_seed/)에 저장했다. 따라서 이는 독립적인 외부 검증이 아니라 동일 후보군·동일 seed를 재사용한 paired comparison이다.

PI와 UCB는 본실험 전에 각각 seed 0, query 20 smoke test를 수행했다. PI는 0.0828초, UCB는 0.0741초였으며 수식, `sigma=0` 처리, 초기 샘플, 중복 query, budget, monotonicity 검증을 통과했다. 기존 EI/Random Search short test는 [results/test/](../results/test/)에 보존되어 있다.

## Acquisition function과 hyperparameter

기존 EI의 설정은 `xi=0.0`이다. GP surrogate, Matern kernel, StandardScaler, objective, Oracle은 네 방법에서 동일하게 유지했다.

### Expected Improvement (EI)

\[
EI(x)=(\mu(x)-f_{best}-\xi)\Phi(z)+\sigma(x)\phi(z),
\quad z=\frac{\mu(x)-f_{best}-\xi}{\sigma(x)}
\]

`xi=0.0`이며 exploitation과 uncertainty를 함께 반영한다.

### Probability of Improvement (PI)

\[
PI(x)=\Phi\left(\frac{\mu(x)-f_{best}-\xi}{\sigma(x)}\right)
\]

PI의 `xi=0.0`은 기존 EI와 동일하게 맞췄다. 현재 best를 넘을 확률에 집중한다.

### Upper Confidence Bound (UCB)

\[
UCB(x)=\mu(x)+\kappa\sigma(x)
\]

UCB의 `kappa=2.0`은 uncertainty 탐색 항을 유지하는 고정 비교값이다. 결과를 확인한 뒤 hyperparameter를 변경하지 않았다.

PI와 EI는 `sigma > 0`인 후보만 표준화해 계산하고 `sigma=0`이면 acquisition을 0으로 처리한다. UCB는 `mu + kappa*sigma`를 직접 계산한다. 이미 query한 후보는 후보 집합에서 제거하고 실제 label은 `Oracle.query()`에서 선택 후보에 대해서만 반환한다.

## 30-seed 성능

| Metric | EI | PI | UCB | Random Search |
|---|---:|---:|---:|---:|
| Final best objective mean ± std | -0.00300 ± 0.00535 | -0.00333 ± 0.00547 | -0.00333 ± 0.00606 | -0.01833 ± 0.02394 |
| Exact 1.4 eV attainment | 22/30 (73.3%) | 21/30 (70.0%) | 22/30 (73.3%) | 14/30 (46.7%) |
| First target query mean ± std | 81.53 ± 55.05 | 87.73 ± 55.69 | 84.93 ± 54.90 | 110.50 ± 52.23 |
| Suitable count mean ± std | 46.00 ± 10.19 | **47.13 ± 10.69** | 46.47 ± 9.87 | 12.20 ± 3.20 |
| Suitable discovery rate | 30.67% | **31.42%** | 30.98% | 8.13% |
| Total algorithm time (s) | 143.532 | 143.723 | 141.869 | 0.01098 |

Suitable range는 `1.1 ≤ Eg ≤ 1.7 eV`이며, 미도달 first-target query는 151(`budget+1`)로 censoring 표시했다.

미도달 seed는 EI `6, 8, 9, 10, 16, 20, 21, 25`, PI `5, 6, 8, 9, 10, 16, 20, 21, 25`, UCB `6, 8, 9, 10, 16, 20, 21, 25`, Random Search `1, 2, 3, 5, 6, 10, 12, 15, 16, 18, 19, 20, 21, 22, 24, 28`이다.

## Paired statistical tests

각 seed를 paired data로 사용해 모든 method pair에 대해 final objective와 suitable count에 Wilcoxon signed-rank test, exact target attainment에 exact McNemar test를 수행했다. 총 18개 검정에 Holm step-down correction을 적용했다.

| Comparison vs Random Search | Metric | Paired difference mean | Raw p | Holm p | Effect size |
|---|---|---:|---:|---:|---:|
| EI | Final objective | +0.01533 | 0.001329 | **0.019928** | rank-biserial 0.882 |
| PI | Final objective | +0.01500 | 0.001690 | **0.021967** | rank-biserial 0.890 |
| UCB | Final objective | +0.01500 | 0.001329 | **0.019928** | rank-biserial 0.882 |
| EI | Suitable count | +33.80 | 0.000001904 | **0.0000342** | rank-biserial 0.996 |
| PI | Suitable count | +34.93 | 0.000001898 | **0.0000342** | rank-biserial 0.996 |
| UCB | Suitable count | +34.27 | 0.000001901 | **0.0000342** | rank-biserial 0.996 |
| EI | Exact 1.4 eV | +0.2667 | 0.057373 | 0.631104 | matched OR 3.667 |
| PI | Exact 1.4 eV | +0.2333 | 0.092285 | 0.830566 | matched OR 3.333 |
| UCB | Exact 1.4 eV | +0.2667 | 0.057373 | 0.631104 | matched OR 3.667 |

Final objective와 suitable count는 Random Search 대비 Holm 보정 후 유의했지만, exact 1.4 eV attainment 차이는 유의하지 않았다. Wilcoxon은 paired difference의 대칭성과 독립적인 pair를 가정하고, McNemar는 paired binary outcome의 discordant pair 대칭성을 가정한다. Ties와 discrete values가 존재하며 multiple-comparison 보정은 Holm으로 수행했다. Bootstrap과 test 결과는 [pairwise_statistical_tests.csv](../results/acquisition_comparison_analysis_30_seed/pairwise_statistical_tests.csv)에 있다.

## Query budget 분석

기존 query log에서 10, 25, 50, 75, 100, 125, 150 query 시점을 계산했다. 미도달 seed는 target success rate에서 false로 유지했으며, 151은 실제 query가 아니다.

| Query | EI target | PI target | UCB target | RS target | EI suitable | PI suitable | UCB suitable | RS suitable |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 25 | 26.7% | 26.7% | 23.3% | 6.7% | 6.17 | 6.57 | 6.13 | 2.13 |
| 50 | 36.7% | 33.3% | 30.0% | 23.3% | 13.70 | 13.83 | 13.03 | 4.37 |
| 100 | 60.0% | 53.3% | 56.7% | 36.7% | 30.10 | 31.30 | 29.63 | 8.53 |
| 150 | 73.3% | 70.0% | 73.3% | 46.7% | 46.00 | 47.13 | 46.47 | 12.20 |

## 해석과 한계

- PI는 이 고정 설정에서 suitable 소재 평균이 가장 높았지만, exact target attainment는 EI/UCB보다 낮았다.
- UCB는 EI와 같은 target success rate였고 계산 시간은 약간 짧았지만 final objective 표준편차가 더 컸다.
- EI는 PI 또는 UCB에 의해 모든 지표에서 지배되지 않는다.
- Random Search는 훨씬 저렴하고 일부 seed에서 acquisition method와 비슷하거나 우수할 수 있지만 평균 objective와 suitable count는 낮았다.
- 이 결론은 하나의 dataset, Feature 표현, Matern GP, `xi=0.0`, `kappa=2.0`에 한정된다. 특정 acquisition function이 모든 hyperparameter 조건에서 우수하다고 일반화하지 않는다.
- Suitable count는 pilot 이후 추가한 exploratory metric이며 사후 primary endpoint로 변경하지 않았다.

## 산출물

- [Smoke summary](../results/acquisition_comparison_smoke/summary.json)
- [PI/UCB full summary](../results/acquisition_comparison_30_seed/summary.json)
- [Per-method metrics](../results/acquisition_comparison_analysis_30_seed/per_method_metrics.csv)
- [Pairwise tests with Holm correction](../results/acquisition_comparison_analysis_30_seed/pairwise_statistical_tests.csv)
- [Query budget comparison](../results/acquisition_comparison_analysis_30_seed/query_budget_comparison.csv)
- [Analysis metadata](../results/acquisition_comparison_analysis_30_seed/analysis_metadata.json)
