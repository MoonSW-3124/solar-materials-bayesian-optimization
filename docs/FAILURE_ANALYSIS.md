# Bayesian Optimization Failure and Stagnation Analysis (A8)

## 목적과 범위

이 문서는 A8 평가 기준인 “탐색 loop가 어디에서 정체되거나 실패했는지 figure로 보이고, 근거로 설명”하기 위한 사후 분석이다. 기존 `EI`, `PI`, `UCB`, `Random Search`의 30개 seed × 150-query 로그만 읽었다. 새로운 BO 실행, hyperparameter 변경, 원본 데이터 수정은 수행하지 않았다.

분석 산출물은 [failure_analysis_30_seed](../results/failure_analysis_30_seed/)에 저장했다. 입력 로그는 기존 [full_seed_0_29](../results/full_seed_0_29/)와 [acquisition_comparison_30_seed](../results/acquisition_comparison_30_seed/)이다.

## 판정 기준

- 목표 도달: `abs(Eg - 1.4) <= 1e-12`, 목적함수 `f = -abs(Eg - 1.4)`가 0인 경우
- 적합 소재: `1.1 <= Eg <= 1.7 eV` (양 끝 포함)
- 정체(stagnation): `best_so_far`가 이전 query보다 양의 방향으로 개선되지 않는 연속 query 구간
- 정체 시작 query: 해당 구간의 첫 query
- 정체 지속 기간: 시작·종료 query를 모두 포함한 query 수
- query 1은 초기화 행으로 보며, 이후 개선이 없는 구간의 loop stall로 해석하지 않는다.

## 실패 seed

| 방법 | 1.4 eV 미도달 seed 수 | 미도달 seed |
|---|---:|---|
| EI | 8 | 6, 8, 9, 10, 16, 20, 21, 25 |
| PI | 9 | 5, 6, 8, 9, 10, 16, 20, 21, 25 |
| UCB | 8 | 6, 8, 9, 10, 16, 20, 21, 25 |
| Random Search | 16 | 1, 2, 3, 5, 6, 10, 12, 15, 16, 18, 19, 20, 21, 22, 24, 28 |

미도달 seed는 통계에서 제거하지 않았다. 전체 정체 구간은 [stagnation_intervals.csv](../results/failure_analysis_30_seed/stagnation_intervals.csv), seed별 요약은 [failure_seed_summary.csv](../results/failure_analysis_30_seed/failure_seed_summary.csv)에 있다.

## 대표 사례 1: seed 2에서 Random Search의 적합 소재 우위

| 방법 | 목표 도달 | 최종 best objective | 적합 소재 수 | 최장 정체 구간 |
|---|---|---:|---:|---|
| EI | query 120 | 0.00 | 2 | q9–q119 (111 queries) |
| Random Search | 미도달 | -0.02 | 12 | q32–q150 (119 queries) |

동일한 초기 10개를 사용했으며, 초기 band gap 평균은 0.88 eV (SD 2.514 eV), 초기 objective 평균은 -1.84 (SD 1.691)이고 초기 적합 소재는 0개였다. 이후 query 11–150의 평균 band gap은 EI 0.467 eV, Random Search 1.074 eV였다.

이 사례는 서로 다른 metric이 반대 결론을 낼 수 있음을 보여준다. EI는 exact target을 발견했지만 적합 범위의 소재를 2개만 발견했고, Random Search는 exact target에는 도달하지 못했지만 적합 소재를 12개 발견했다. 따라서 “목표 도달”과 “적합 후보 다양성”을 동일한 성능으로 해석할 수 없다.

### 조성 선택의 관찰

seed 2의 query 11–150에서 EI가 선택한 140개 후보 중 139개(99.3%)가 O를 포함했다. Random Search에서는 O 포함 후보가 43/140(30.7%)였고 Se 19개, Te 15개가 뒤를 이었다. 이는 EI의 선택 경로가 oxide-rich 조성에 강하게 집중된 관찰 결과다. 이 로그만으로 그 집중의 인과적 원인이나 GP 내부의 원인을 확정할 수는 없다.

## 대표 사례 2: seed 6에서 BO의 장기 정체와 목표 실패

| 방법 | 목표 도달 | 최종 best objective | 적합 소재 수 | 최장 정체 구간 |
|---|---|---:|---:|---|
| EI | 미도달 | -0.01 | 43 | q50–q150 (101 queries) |
| Random Search | 미도달 | -0.01 | 10 | q85–q150 (66 queries) |

동일한 초기 10개에서 band gap 평균은 0.928 eV (SD 1.004 eV), objective 평균은 -0.97 (SD 0.459), 초기 적합 소재는 0개였다. EI의 이후 query 평균 band gap은 1.648 eV (SD 0.720)로 1.4 eV보다 높은 쪽에 분포했고, Random Search는 0.998 eV (SD 1.476 eV)였다. EI의 이후 선택 140개 중 120개(85.7%)가 Se를 포함했다.

이 결과는 EI가 적합 범위의 소재를 많이 발견했음에도 exact 1.4 eV를 개선하지 못한 사례다. 즉 적합 범위 내부에 머무는 것과 objective를 0까지 개선하는 것은 별개다.

## BO가 Random Search보다 최종 objective에서 열세인 seed

세 BO 방법 모두 같은 세 seed에서 Random Search보다 최종 objective가 낮았다.

| seed | EI | PI | UCB | Random Search |
|---:|---:|---:|---:|---:|
| 8 | -0.01 | -0.01 | -0.01 | 0.00 |
| 9 | -0.01 | -0.01 | -0.01 | 0.00 |
| 25 | -0.01 | -0.01 | -0.01 | 0.00 |

전체 행은 [bo_worse_than_random_final_objective.csv](../results/failure_analysis_30_seed/bo_worse_than_random_final_objective.csv)에 보존했다. 이는 BO가 모든 seed 또는 모든 metric에서 우수하다고 일반화할 수 없다는 직접적인 반례다.

## 초기 분포와 선택 경로

각 방법은 동일 seed에서 같은 초기 10개를 사용한다. 초기 분포와 이후 선택 분포는 [failure_seed_summary.csv](../results/failure_analysis_30_seed/failure_seed_summary.csv)에 수치로 저장했다. seed 2와 seed 6에서 공통으로 확인되는 사실은 다음과 같다.

1. 초기 샘플은 목표 주변을 충분히 대표하지 못했다(두 사례 모두 초기 적합 소재 0개).
2. 이후 BO 선택은 seed에 따라 특정 원소를 포함하는 조성에 집중되었다.
3. 그 집중은 discovery path의 편향과 일치하지만, 현재 로그에는 후보 전체의 GP posterior mean/std 또는 acquisition landscape가 저장되어 있지 않아 GP가 왜 그 후보를 선호했는지는 확정할 수 없다.

## Acquisition 로그의 한계와 근거 수준

EI/PI/UCB 로그에는 선택된 후보의 `acquisition_value`는 저장되어 있으나, 각 query에서 모든 미평가 후보에 대한 GP predictive mean, predictive standard deviation, acquisition score 배열은 저장되어 있지 않다. 따라서 본 분석에서는 선택 score의 시계열을 보조 자료로만 취급하고, GP uncertainty가 감소했다거나 acquisition maximum이 특정 원소군으로 이동했다는 주장을 하지 않는다. Random Search에는 acquisition score가 없다.

### 관찰과 가설의 구분

**검증된 관찰:** 동일 초기 샘플, query 1–150, 중복 없는 후보 선택, seed별 최종 성능, 정체 시작·지속 기간, 선택된 조성의 원소 빈도는 기존 CSV에서 직접 계산했다.

**가능한 설명(확정하지 않음):** 초기 샘플의 불균형과 조성 feature 공간에서의 유사성 때문에 GP 기반 acquisition이 특정 조성군으로 exploitation 되었을 가능성이 있다. 그러나 이를 입증하려면 posterior mean/std와 전체 acquisition 배열 또는 추가 진단 실행이 필요하다. 이번 A8 분석에서는 새 진단 실험을 수행하지 않았다.

## 발표용 figures

모든 figure는 English title/axis/legend, PNG 300 dpi, SVG 및 plot 원자료 CSV를 제공한다.

- [Seed 2: Random Search suitable-material advantage PNG](../results/failure_analysis_30_seed/figures/a8_seed2_random_search_suitable_material_advantage.png), [SVG](../results/failure_analysis_30_seed/figures/a8_seed2_random_search_suitable_material_advantage.svg), [CSV](../results/failure_analysis_30_seed/figures/a8_seed2_random_search_suitable_material_advantage.csv)
- [Seed 6: BO target-failure stall PNG](../results/failure_analysis_30_seed/figures/a8_seed6_bo_target_failure_stall.png), [SVG](../results/failure_analysis_30_seed/figures/a8_seed6_bo_target_failure_stall.svg), [CSV](../results/failure_analysis_30_seed/figures/a8_seed6_bo_target_failure_stall.csv)
- [Seed 6: band-gap distribution shift PNG](../results/failure_analysis_30_seed/figures/a8_seed6_band_gap_distribution_shift.png), [SVG](../results/failure_analysis_30_seed/figures/a8_seed6_band_gap_distribution_shift.svg), [CSV](../results/failure_analysis_30_seed/figures/a8_seed6_band_gap_distribution_shift.csv)

## 재현 정보

분석 스크립트는 [analyze_failure_cases.py](../scripts/analyze_failure_cases.py)이며, 기존 로그만 읽어 [failure_analysis_30_seed](../results/failure_analysis_30_seed/)를 재생성한다. 이번 분석의 새 실행 시간은 약 2초였고, 새로운 BO 실험·패키지 설치·commit·push는 수행하지 않았다.
