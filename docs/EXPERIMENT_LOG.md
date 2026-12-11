# Experiment Log

## 기록 원칙

실패한 실행과 불리한 결과를 삭제하거나 기존 결과에 덮어쓰지 않는다. `results/test/`와 `results/preliminary_seed_0/`를 분리해 보존하며, 이후 실험은 별도 디렉터리에 저장한다.

실행일은 현재 작업 환경의 날짜인 **2026-12-11 (Asia/Seoul)**로 기록한다. 과거 결과 파일에는 별도 timestamp field가 없으므로, 파일에 기록되지 않은 정확한 시각은 추정하지 않는다.

## Experiment 1 — Short test

- 구분: Short test
- 실행일: 2026-12-11 (환경 기준)
- 설정: seed 0, initial samples 10, total query budget 20
- 목적: 구현·Oracle·중복 query·budget 검증
- 결과 디렉터리: [results/test/](../results/test/)

| 지표 | Bayesian Optimization | Random Search |
|---|---:|---:|
| 실제 알고리즘 시간 (s) | 0.134650 | 0.000072 |
| 최종 best objective | -0.24 | -0.22 |
| 최적 Band gap (eV) | 1.64 | 1.62 |
| 1.4 eV 최초 도달 | 미도달 | 미도달 |
| 1.1–1.7 eV 최초 도달 | query 3 | query 3 |
| 1.1–1.7 eV 소재 수 | 3 | 2 |

두 방법 모두 20개 query, 중복 없음, budget 초과 없음, 동일 초기 샘플 사용 검증을 통과했다. 이 결과는 구현 점검용이며 seed 0 본실험의 성능 결과와 혼동하지 않는다.

## Experiment 2 — Preliminary full-budget run

- 구분: Seed 0 preliminary experiment
- 실행일: 2026-12-11 (환경 기준)
- 설정: seed 0, initial samples 10, total query budget 150
- 전체 조건: [config.yaml](../config.yaml)의 experiment 설정
- 결과 디렉터리: [results/preliminary_seed_0/](../results/preliminary_seed_0/)

| 지표 | Bayesian Optimization | Random Search |
|---|---:|---:|
| 실제 알고리즘 시간 (s) | 4.795836 | 0.000289 |
| 최종 best objective | 0.0 | 0.0 |
| 최초 최적 소재 | `Tl2Cu2SnS4` (query 69) | `KTeP2` (query 42) |
| 최초 최적 Band gap (eV) | 1.4 | 1.4 |
| 1.4 eV 최초 도달 | query 69 | query 42 |
| 1.1–1.7 eV 최초 도달 | query 3 | query 3 |
| 1.1–1.7 eV 소재 수 | 52 | 13 |

동일한 최적 objective를 가진 추가 후보도 확인됐다.

- BO: `AgBi(PSe3)2`, query 90, 1.4 eV
- Random Search: `In0.8Ga0.2As0.2P0.8`, query 133, 1.4 eV

### 검증 결과

두 방법 모두 다음을 통과했다.

- 150개 row와 query 1–150 연속성
- Candidate ID 중복 없음
- Query budget 초과 없음
- 동일 초기 10개 후보
- 모든 후보 ID가 원본 후보 집합에 포함
- 유한 objective 값
- monotonic `best_so_far`
- Feature scaling과 Feature column에 target 미사용

### 저장된 산출물

- [BO query log](../results/preliminary_seed_0/bayesian_optimization_seed_0.csv)
- [Random Search query log](../results/preliminary_seed_0/random_search_seed_0.csv)
- [Experiment summary](../results/preliminary_seed_0/summary.json)
- [Best-so-far curve](../results/preliminary_seed_0/best_so_far_curve.png)
- 발표용 고해상도 그래프는 [results/figures/](../results/figures/)에 저장한다.

## 오류와 개선 과정

1. Short test에서 summary JSON 저장 시 NumPy boolean 직렬화 오류가 발생했다. 검증 boolean을 Python `bool`로 변환하도록 수정했다.
2. Feature 생성 초기 실행에서 `candidate_id` 검증 순서 오류가 발생했다. ID 생성 후 uniqueness를 검사하도록 수정했다.
3. 위 오류들은 산출물 생성 전후의 구현 검증 오류이며, 삭제하지 않고 연구 과정에 기록한다. 수정 후 short test와 seed 0 preliminary run은 모두 성공했다.

## Experiment 3 — Full 30-seed experiment

- 구분: Main experiment
- 실행일: 2026-12-11 (환경 기준)
- 설정: seeds 0–29, initial samples 10, total query budget 150
- 알고리즘: 기존 GaussianProcessRegressor + Matern(`nu=2.5`) + EI와 기존 Random Search
- 결과 디렉터리: [results/full_seed_0_29/](../results/full_seed_0_29/)
- 예비실험 결과 [results/preliminary_seed_0/](../results/preliminary_seed_0/)는 덮어쓰지 않았다.
- 전체 실행 wall-clock: **145.522초** (실험 프로세스 기준)

### Aggregate results

| 지표 | Bayesian Optimization | Random Search |
|---|---:|---:|
| 최종 best objective 평균 ± 표준편차 | -0.0030 ± 0.00535 | -0.01833 ± 0.02394 |
| 최종 objective 최솟값–최댓값 | -0.020–0.000 | -0.070–0.000 |
| 1.4 eV 도달 seed | 22/30 (73.3%) | 14/30 (46.7%) |
| 최초 1.4 eV query 평균 ± 표준편차 | 81.53 ± 55.05 | 110.50 ± 52.23 |
| 최초 suitable query 평균 ± 표준편차 | 11.03 ± 21.48 | 10.07 ± 10.76 |
| 1.4 eV 미도달 seed | 6, 8, 9, 10, 16, 20, 21, 25 | 1, 2, 3, 5, 6, 10, 12, 15, 16, 18, 19, 20, 21, 22, 24, 28 |
| 최종 suitable 소재 수 평균 ± 표준편차 | 46.0 ± 10.19 | 12.2 ± 3.20 |
| Suitable 비율 평균 | 30.67% | 8.13% |
| BO가 더 좋은 final objective인 seed | 14 | — |
| Random Search가 더 좋은 seed | — | 3 |
| 동일 final objective seed | 13 | 13 |
| 알고리즘 시간 합계 (s) | 143.532 | 0.01098 |

`1.4 eV 미도달 seed`는 통계에서 제거하지 않았다. query별 target success rate와 first-target query의 미도달 값은 `151` sentinel로 표시해 budget 밖 미도달 상태를 보존했다. 전체 per-seed 결과는 [per_seed_metrics.csv](../results/full_seed_0_29/per_seed_metrics.csv)에 있다.

### Query별 결과

| Query | BO best-so-far 평균 ± 표준편차 | Random Search best-so-far 평균 ± 표준편차 | BO suitable 누적 평균 | Random suitable 누적 평균 | BO target success | Random target success |
|---:|---:|---:|---:|---:|---:|---:|
| 20 | -0.1103 ± 0.1356 | -0.1643 ± 0.1431 | 4.5 | 1.8 | 16.7% | 6.7% |
| 50 | -0.0413 ± 0.1077 | -0.0700 ± 0.0806 | 13.7 | 4.4 | 36.7% | 23.3% |
| 100 | -0.0260 ± 0.1087 | -0.0313 ± 0.0377 | 30.1 | 8.5 | 60.0% | 36.7% |
| 150 | -0.0030 ± 0.00535 | -0.0183 ± 0.02394 | 46.0 | 12.2 | 73.3% | 46.7% |

### Seed별 성능 차이

Final objective를 BO − Random Search로 비교하면 BO가 더 좋은 seed는 **14개**(1, 2, 3, 5, 10, 12, 15, 16, 18, 19, 20, 22, 24, 28), Random Search가 더 좋은 seed는 **3개**(8, 9, 25), 동일한 seed는 **13개**다. 따라서 BO가 모든 seed에서 우월하다고 보고하지 않으며, seed 8·9·25의 불리한 결과를 보존한다.

### 검증 결과

30개 seed × 2개 방법, 총 60개 run 모두 다음을 통과했다.

- 4,604개 후보와 132개 Feature 확인
- 각 run 150 query 및 query 번호 1–150 연속성
- Candidate ID 중복 없음
- Query budget 초과 없음
- 동일 seed에서 BO/Random Search의 초기 10개 동일
- 모든 query 후보가 원본 후보 집합에 존재
- Feature에 target column 미포함
- summary validation 및 best-so-far monotonicity 통과

독립 검증 결과는 [aggregate_validation.json](../results/full_seed_0_29/aggregate_validation.json)에 저장했으며 validation failure count는 0이다.

### 본실험 산출물

- Seed별 query log: [results/full_seed_0_29/](../results/full_seed_0_29/)
- Seed별 지표: [per_seed_metrics.csv](../results/full_seed_0_29/per_seed_metrics.csv)
- Query별 long-format 기록: [query_metrics_long.csv](../results/full_seed_0_29/query_metrics_long.csv)
- Query별 평균·표준편차: [query_metrics.csv](../results/full_seed_0_29/query_metrics.csv)
- 발표용 그래프: [results/figures/](../results/figures/)

그래프는 전체 Band gap 분포, 평균 best-so-far와 표준편차, suitable 소재 누적 발견, seed별 suitable 소재 box plot, query별 1.4 eV 도달 성공률을 각각 English title/axes/units/legend로 PNG(300 dpi), SVG, CSV 형태로 저장했다.

향후 seed 또는 설정을 추가 실행할 때도 기존 예비실험과 본실험 결과를 덮어쓰지 않고 별도 디렉터리에 저장한다.

## Experiment 4 — Paired statistical analysis

- 구분: Post-hoc statistical analysis
- 실행일: 2026-12-11 (환경 기준)
- 입력: 기존 [per_seed_metrics.csv](../results/full_seed_0_29/per_seed_metrics.csv), [query_metrics_long.csv](../results/full_seed_0_29/query_metrics_long.csv)
- 추가 BO/Random Search 실행: 없음
- 추가 패키지 설치: 없음
- 분석 시간: **약 0.615초**
- 결과 디렉터리: [results/statistical_analysis_30_seed/](../results/statistical_analysis_30_seed/)

### 주요 결과

- Final best objective Wilcoxon signed-rank: `p=0.001329`, rank-biserial effect `0.882`, paired difference mean `0.01533`, bootstrap 95% CI `[0.00733, 0.02400]`
- Suitable-material count Wilcoxon signed-rank: `p=0.000001904`, rank-biserial effect `0.996`, paired difference mean `33.8`, bootstrap 95% CI `[29.8667, 36.7667]`
- Exact McNemar test for 1.4 eV attainment: BO-only 11, Random-only 3, odds ratio 3.667, `p=0.057373`
- Query budget points: 10, 25, 50, 75, 100, 125, 150
- Suitable-material count는 pilot 이후 선정된 exploratory metric으로 기록했으며, primary endpoint로 사후 변경하지 않는다.

미도달 seed를 query 통계에서 제외하지 않았고, first-target query의 151은 censoring sentinel로 사용했다. McNemar 검정과 Wilcoxon 검정의 가정·multiple-comparison 미보정·seed 일반화 한계는 [STATISTICAL_ANALYSIS.md](STATISTICAL_ANALYSIS.md)에 기록했다. BO에 유리한 결과뿐 아니라 exact McNemar의 비유의 결과, 미도달 seed, seed 2의 suitable-count 패배도 보존했다.

## Experiment 5 — Acquisition function comparison

- 구분: Acquisition comparison experiment
- 실행일: 2026-12-11 (환경 기준)
- 기존 결과: EI와 Random Search의 30-seed 결과를 재사용
- 신규 결과: PI와 UCB만 별도 실행
- 설정: seeds 0–29, initial samples 10, total query budget 150
- PI: existing EI와 동일한 `xi=0.0`
- UCB: `kappa=2.0`
- Smoke test: PI/UCB 각각 seed 0, 20 queries; 수식·초기 샘플·중복·budget·monotonicity 통과
- 신규 결과: [results/acquisition_comparison_30_seed/](../results/acquisition_comparison_30_seed/)
- PI 계산 시간 합계: **143.723초**
- UCB 계산 시간 합계: **141.869초**
- 통합 분석 시간: **약 1.258초**

Holm correction을 적용한 18개 pairwise test에서 Random Search 대비 세 acquisition function의 final objective와 suitable count 차이는 유의했지만 exact target attainment 차이는 유의하지 않았다. PI/UCB의 미도달 seed와 불리한 결과는 삭제하지 않았다. 상세한 수식·가정·해석은 [ACQUISITION_COMPARISON.md](ACQUISITION_COMPARISON.md)에 기록했다.

## Experiment 6 — Post-hoc materials analysis

- 구분: Materials and composition analysis; 새 실험 아님
- 실행일: 2026-12-11 (환경 기준)
- 입력: 기존 EI, PI, UCB, Random Search 30-seed × 150-query 로그와 `matbench_expt_gap` processed label
- 분석: exact 1.4 eV 후보, 1.1–1.7 eV 후보, 반복 발견 횟수, 고유 소재 수, 조성 분류
- 전체 dataset의 suitable 후보: 361/4,604 (7.841%)
- exact 1.4 eV 고유 후보: 19개
- 네 알고리즘 로그에서 발견된 고유 소재: 3,333개; suitable 고유 소재: 326개
- 분석 시간: 약 1.30초
- 새 BO/Random Search 실행: 없음
- 추가 패키지 설치: 없음
- 기존 결과 수정·삭제: 없음

상세 결과는 [MATERIALS_ANALYSIS.md](MATERIALS_ANALYSIS.md)와 [results/materials_analysis_30_seed/](../results/materials_analysis_30_seed/)에 기록했다. 독성, 안정성, 흡수계수, direct/indirect band gap, carrier mobility, 원소 희소성 등은 현재 dataset에 없어 외부 문헌 또는 별도 검증이 필요한 항목으로 표시했다.

## Experiment 7 — A8 failure and stagnation analysis

- 구분: Post-hoc failure analysis; 신규 BO 실험 아님
- 실행일: 2026-12-12 (환경 기준)
- 입력: 기존 4개 알고리즘의 30-seed × 150-query CSV 로그
- 새 BO/Random Search 실행: 없음
- 분석 시간: 약 2초
- 정체 정의: best-so-far가 개선되지 않는 연속 query; query 1 초기화 행은 stall로 세지 않음
- 주요 사례: seed 2에서 EI는 q120에 exact target을 찾았지만 적합 소재 2개, Random Search는 target 미도달이나 적합 소재 12개; seed 6에서 EI는 q50–q150 동안 best objective가 정체되고 target 미도달
- BO의 최종 objective 열세 seed: 8, 9, 25 (EI/PI/UCB 공통)
- GP predictive mean/std 전체 배열은 기존 로그에 없어 원인을 확정하지 않았으며, 선택 acquisition score와 조성 원소 빈도는 보조적 관찰 근거로만 사용

상세 분석과 발표용 figure는 [FAILURE_ANALYSIS.md](FAILURE_ANALYSIS.md)와 [results/failure_analysis_30_seed/](../results/failure_analysis_30_seed/)에 저장했다. 기존 결과를 덮어쓰지 않았고 commit/push도 수행하지 않았다.
