# Data Summary

## 데이터 출처와 다운로드

- Dataset: `matbench_expt_gap`
- 공식 Benchmark Info: [Materials Project Matbench v0.1](https://github.com/materialsproject/matbench/blob/main/docs/Benchmark%20Info/matbench_v0.1/index.html)
- 공식 직접 다운로드: <https://ml.materialsproject.org/projects/matbench_expt_gap.json.gz>
- 원본 Expt Gap Data: [Figshare article 7289687](https://figshare.com/articles/dataset/Expt_Gap_Data/7289687)
- Figshare record license: **MIT License**
- 원본 논문: Ya Zhuo, Aria Mansouri Tehrani, and Jakoah Brgoch, “Predicting the Band Gaps of Inorganic Solids by Machine Learning,” *J. Phys. Chem. Lett.* 2018, 9(7), 1668–1673. DOI: [10.1021/acs.jpclett.8b00124](https://doi.org/10.1021/acs.jpclett.8b00124)
- 공식 metadata: [matbench_v0.1_dataset_metadata.json](https://github.com/materialsproject/matbench/blob/main/matbench/matbench_v0.1_dataset_metadata.json)
- 로컬 원본: [matbench_expt_gap.json.gz](../data/raw/matbench_expt_gap.json.gz)
- 원본 SHA-256: `783e7d1461eb83b00b2f2942da4b95fda5e58a0d1ae26b581c24cf8a82ca75b2`

다운로드에는 `curl -fL --retry 3 --output data/raw/matbench_expt_gap.json.gz <official-url>`을 사용했고 `gzip -t`로 압축 무결성을 확인했다. 상세 provenance는 [data/raw/README.md](../data/raw/README.md)에 있다.

## 원본 데이터 구조

| 항목 | 확인 결과 |
|---|---:|
| 전체 데이터 수 | 4,604 |
| 컬럼 수 | 2 |
| 컬럼 | `composition`, `gap expt` |
| 입력 | Chemical composition |
| Label | Experimentally measured band gap |
| Label 단위 | eV |
| 결측값 | 0 |
| 중복 행 | 0 |
| 중복 composition | 0 |
| Band gap 0 eV | 2,450 |
| 음수 Band gap | 0 |

## Band gap 분포 및 기초 통계

`gap expt`의 확인된 통계는 다음과 같다.

| 통계량 | 값 (eV) |
|---|---:|
| Minimum | 0.0 |
| 1st percentile | 0.0 |
| 5th percentile | 0.0 |
| 25th percentile | 0.0 |
| Median | 0.0 |
| Mean | 0.975951 |
| Standard deviation | 1.445034 |
| 75th percentile | 1.8125 |
| 95th percentile | 3.7385 |
| 99th percentile | 5.7 |
| Maximum | 11.7 |

분포는 0 eV에 크게 집중되어 있다. 구간별 개수는 `[lower, upper)` 기준이며, 마지막 구간을 제외하고 upper bound는 포함하지 않는다.

| Band gap 구간 (eV) | 개수 |
|---|---:|
| 0.0–0.5 | 2,710 |
| 0.5–1.0 | 233 |
| 1.0–1.5 | 293 |
| 1.5–2.0 | 322 |
| 2.0–2.5 | 390 |
| 2.5–3.0 | 209 |
| 3.0–3.5 | 150 |
| 3.5–4.0 | 106 |
| 4.0–4.5 | 63 |
| 4.5–5.0 | 48 |
| 5.0–5.5 | 19 |
| 5.5–6.0 | 18 |
| 6.0–11.7 | 43 |

## Feature 생성과 전처리

Feature 생성은 [featurize_matbench_expt_gap.py](../scripts/featurize_matbench_expt_gap.py)에서 수행했다.

- Featurizer: `matminer.featurizers.composition.ElementProperty.from_preset("magpie")`
- 입력: `composition`만 사용
- Label `gap expt`: Feature 생성 과정에 전달하지 않음
- Feature 수: 132개
- Feature 통계 종류: `minimum`, `maximum`, `range`, `mean`, `avg_dev`, `mode`
- Element-property 계열: 22개
- 주요 property 계열: Number, MendeleevNumber, AtomicWeight, MeltingT, Column, Row, CovalentRadius, Electronegativity, valence/unfilled orbital 계열, GSvolume_pa, GSbandgap, GSmagmom, SpaceGroupNumber
- 변환 실패: 0개
- Feature 결측값: 0개
- Feature 무한대 값: 0개
- 상수 Feature 컬럼: 0개
- 원본 데이터 수정: 없음

생성된 파일은 [Feature CSV](../data/processed/matbench_expt_gap_magpie_features.csv), [label CSV](../data/processed/matbench_expt_gap_labels.csv), [metadata](../data/processed/matbench_expt_gap_magpie_metadata.json)이다. 두 CSV는 `candidate_id`로 연결된다. BO 실행 시에는 Feature matrix에만 `StandardScaler`를 fit하며 label은 Oracle query 결과로만 사용한다.
