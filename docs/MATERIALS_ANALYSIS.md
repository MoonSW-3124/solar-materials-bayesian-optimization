# Discovered Materials Analysis

## 분석 범위와 재현성

이 문서는 기존 30-seed 결과를 사후 분석한 것이다. 새로운 Bayesian Optimization 또는 Random Search를 실행하지 않았고, 기존 로그와 `matbench_expt_gap` label만 읽었다. 기존 후보군, query 순서, objective 및 결과 파일은 변경하지 않았다.

- 대상 알고리즘: EI, PI, UCB, Random Search
- Seed: 0–29
- Query budget: seed당 150회, 초기 10개 포함
- 목표: `Eg = 1.4 eV`
- Suitable range: `1.1 ≤ Eg ≤ 1.7 eV`
- 반복 발견 횟수: 30개 seed 로그에서 후보가 선택된 총 횟수
- 고유 소재 수: `candidate_id` 중복 제거 후의 소재 수
- 알고리즘별 최초 발견 query: 해당 알고리즘의 전체 seed 로그에서 해당 후보가 처음 관측된 최소 query 번호

분석 실행 시간은 약 1.30초이며, 새 실험 실행과 기존 결과 수정은 없었다.

## Dataset 확인

| 항목 | 값 |
|---|---:|
| 전체 후보 | 4,604 |
| 컬럼 | `candidate_id`, `composition`, `gap expt` |
| 결측값 | 0 |
| 중복 행 | 0 |
| Band gap 평균 ± 표준편차 | 0.97595 ± 1.44503 eV |
| Band gap 범위 | 0.0–11.7 eV |
| Band gap = 0 | 2,450 |
| 1.1–1.7 eV 후보 | 361 (7.841%) |

분포의 25%, 50% percentile은 0 eV이고 75% percentile은 1.8125 eV였다. 원본 dataset의 전체 분포 그래프는 [material_analysis_band_gap_distribution.png](../results/materials_analysis_30_seed/figures/material_analysis_band_gap_distribution.png)에서 확인할 수 있다.

## Exact 1.4 eV 소재

전체 dataset에서 exact `1.4 eV` 후보는 19개였다. 모든 후보의 candidate ID, 조성, label, 알고리즘별 반복 발견 횟수와 최초 발견 query는 [exact_1_4_eV_materials.csv](../results/materials_analysis_30_seed/exact_1_4_eV_materials.csv)에 보존했다.

반복 발견이 가장 많았던 exact-target 후보는 다음과 같다.

| Candidate ID | Formula | Eg (eV) | EI count / first query | PI count / first query | UCB count / first query | Random Search count / first query |
|---|---|---:|---:|---:|---:|---:|
| `matbench_expt_gap_0027` | AgBi(PSe3)2 | 1.40 | 9 / 60 | 8 / 61 | 9 / 61 | 0 / — |
| `matbench_expt_gap_4007` | Tl2Cu2SnS4 | 1.40 | 9 / 56 | 8 / 57 | 9 / 56 | 0 / — |
| `matbench_expt_gap_0024` | AgAsSe2 | 1.40 | 5 / 22 | 5 / 83 | 6 / 21 | 0 / — |
| `matbench_expt_gap_0721` | CdSb2Se3Br2 | 1.40 | 5 / 24 | 5 / 24 | 5 / 24 | 1 / 62 |
| `matbench_expt_gap_3041` | PRuS | 1.40 | 4 / 43 | 3 / 43 | 4 / 42 | 1 / 85 |

위 표는 반복 발견 상위 5개이며, 전체 exact-target 후보와 최초 발견 query는 CSV를 기준으로 한다.

## Suitable range 상위 소재

1.1–1.7 eV 후보 중 알고리즘별 발견 빈도 상위 10개는 [top10_suitable_by_algorithm.csv](../results/materials_analysis_30_seed/top10_suitable_by_algorithm.csv)에 저장했다. 이 표의 `discovery_count`는 해당 알고리즘의 30개 seed 전체에서 반복 선택된 횟수이며 `first_query`는 최소 query 번호다. EI/PI/UCB에서는 Nb/Se, As/Se, Te 기반 다원소 조성이 상위에 반복적으로 나타났고, Random Search의 상위 목록은 소재별 빈도가 낮고 더 분산되어 있었다. 이 문장은 조성·발견 패턴에 대한 관찰이며 물성 우수성을 의미하지 않는다.

## 조성적 특징

조성은 `pymatgen Composition`으로 원소를 파싱했다.

### Element count 분류

- Binary: 서로 다른 원소 2개
- Ternary: 서로 다른 원소 3개
- Quaternary+: 서로 다른 원소 4개 이상
- Unary도 계산했으나 이 데이터에서는 0개였다.

Suitable 후보 중 고유 소재 기준 분포는 다음과 같다.

| Scope | Unique materials | Binary | Ternary | Quaternary+ |
|---|---:|---:|---:|---:|
| Full dataset | 4,604 | 22.61% | 49.67% | 27.72% |
| EI-discovered suitable | 246 | 8.54% | 44.31% | 47.15% |
| PI-discovered suitable | 255 | 8.63% | 44.71% | 46.67% |
| UCB-discovered suitable | 248 | 9.68% | 43.15% | 47.18% |
| Random Search-discovered suitable | 233 | 13.30% | 47.64% | 39.06% |

### 조성 motif 분류

- Oxide: O 포함
- Sulfide: S 포함
- Selenide: Se 포함
- Telluride: Te 포함
- Halide: F, Cl, Br, I 중 하나 이상 포함

이 motif 분류는 **다중 라벨**이다. 예를 들어 `CdSb2Se3Br2`는 selenide와 halide에 동시에 포함된다. 따라서 motif별 비율의 합은 100%가 되지 않는다. 상세 element 빈도와 분류 결과는 [element_frequency.csv](../results/materials_analysis_30_seed/element_frequency.csv), [composition_class_summary.csv](../results/materials_analysis_30_seed/composition_class_summary.csv), [composition_classification.csv](../results/materials_analysis_30_seed/composition_classification.csv)에 있다.

주요 관찰은 다음과 같다.

- 전체 dataset에서는 O 포함 소재 비율이 23.68%로 가장 높았지만, discovery set에서는 Se 포함 소재가 약 39–40%로 가장 높았다.
- BO discovery set은 전체 dataset보다 Quaternary+ 소재 비중이 높았다.
- Random Search discovery set은 BO discovery set보다 Binary 소재 비중이 높고, Oxide 비중은 6.87%로 BO의 약 1.6%보다 높았다.
- 이는 acquisition이 특정 조성 공간을 더 자주 방문했다는 관찰이며, 해당 조성이 실제 device 성능이 우수하다는 결론은 아니다.

주요 원소 빈도는 [material_analysis_element_frequency.png](../results/materials_analysis_30_seed/figures/material_analysis_element_frequency.png)로 시각화했다. 모든 소재의 원소 출현 횟수와 발견 소재의 고유 소재 기준 통계를 CSV로 보존했다.

## 재료공학적 해석

대표 소재 5개는 exact 1.4 eV이면서 전체 알고리즘 반복 발견 빈도가 높은 후보로 선정했다.

| Candidate ID | Formula | Eg (eV) | 해석 범위 |
|---|---|---:|---|
| `matbench_expt_gap_0027` | AgBi(PSe3)2 | 1.40 | 다원소 selenide 계열 후보라는 조성 관찰 |
| `matbench_expt_gap_4007` | Tl2Cu2SnS4 | 1.40 | 다원소 sulfide 계열 후보라는 조성 관찰 |
| `matbench_expt_gap_0024` | AgAsSe2 | 1.40 | ternary selenide 후보라는 조성 관찰 |
| `matbench_expt_gap_0721` | CdSb2Se3Br2 | 1.40 | selenide–halide 다중 motif 후보라는 조성 관찰 |
| `matbench_expt_gap_3041` | PRuS | 1.40 | ternary sulfide 후보라는 조성 관찰 |

여기서 확인 가능한 사실은 조성, experimental band gap, 그리고 알고리즘별 발견 빈도뿐이다. Band gap만으로 실제 태양전지 소재로서의 적합성을 확정할 수 없다. 다음 항목은 현재 dataset에 없으므로 본 분석에서 추측하지 않았으며 외부 문헌 또는 별도 측정·계산 검증이 필요하다.

- 독성 및 환경·공정 안전성
- 화학적·열적·광 안정성
- 광흡수계수와 실제 흡수층 두께 요구량
- direct/indirect band gap 여부
- carrier mobility, lifetime, recombination 및 defect tolerance
- 원소 희소성, 공급망, 비용 및 대면적 합성 가능성
- 구조 안정성, 상순도, 실제 박막 제조성

## 발표용 그래프

- [Band gap distribution PNG](../results/materials_analysis_30_seed/figures/material_analysis_band_gap_distribution.png)
- [Top suitable materials PNG](../results/materials_analysis_30_seed/figures/material_analysis_top_suitable_materials.png)
- [Element frequency PNG](../results/materials_analysis_30_seed/figures/material_analysis_element_frequency.png)

각 그래프는 영어 제목·축·범례를 포함하고 PNG 300 dpi, SVG, 원본 CSV로 저장했다. 그래프 원본 수치는 [figures 디렉터리](../results/materials_analysis_30_seed/figures/)에 있다.
