# Research Log

## 프로젝트 개요

이 프로젝트는 `matbench_expt_gap`의 실험 Band gap을 사용해 Solar Absorbers 후보 중 목표 Band gap 1.4 eV에 가까운 조성을 탐색하는 Bayesian Optimization(BO) 연구다. 데이터 확보, Magpie Feature 생성, BO/Random Search 구현, seed 0 예비실험, 그리고 seed 0–29 본실험까지 완료했다.

## 진행 과정

1. Git 저장소를 초기화하고 Python 3.12.16 `.venv` 환경을 확인했다.
2. 프로젝트별 VS Code Python 인터프리터를 `.venv/bin/python`으로 설정했다. 실행 환경에서 `code` CLI와 Python 확장 디렉터리를 확인할 수 없어 확장 설치 여부는 확정하지 못했다.
3. 프로젝트 내부 `.uv/bin/uv`를 사용해 과학 계산 라이브러리를 설치하고 import를 검증했다.
4. `matbench_expt_gap` 공식 JSON 원본을 확인하고 `data/raw/`에 저장했다.
5. `ElementProperty.from_preset("magpie")`로 4,604개 조성의 132개 수치 Feature를 생성했다.
6. Feature와 label을 `candidate_id`로 분리하고 결측값·무한대·상수 Feature·변환 실패를 검증했다.
7. GaussianProcessRegressor 기반 BO와 동일 초기 샘플을 사용하는 Random Search를 구현했다.
8. 짧은 테스트(seed 0, initial 10, budget 20)를 실행했다.
9. seed 0 예비 본실험(initial 10, budget 150)을 실행하고 결과 및 best-so-far curve를 저장했다.
10. 연구 기록 문서와 발표용 그래프 산출물의 provenance를 정리했다.
11. 기존 알고리즘과 하이퍼파라미터를 유지한 채 seed 0–29, initial 10, budget 150의 본실험을 별도 디렉터리에 실행했다.
12. 30개 seed의 per-seed/query 통계와 발표용 5종 그래프를 생성하고 검증했다.
13. 기존 본실험 결과를 재실행하지 않고 paired Wilcoxon, exact McNemar, paired bootstrap 및 query-budget 통계 분석을 수행했다.
14. 기존 EI/Random Search를 재사용하고 PI/UCB를 동일 seed·초기 샘플·budget으로 smoke test 후 본실험하여 acquisition function 비교를 완료했다.
15. 네 알고리즘의 기존 30-seed 로그와 원본 label을 변경 없이 사용해 exact 1.4 eV 및 suitable 소재의 조성·발견 빈도 사후 분석을 수행했다.

## 개발 환경 및 사용 라이브러리

모든 Python 실행은 프로젝트의 `.venv`에서 수행했다. 설치 버전은 [requirements.txt](../requirements.txt)에 고정되어 있다.

| 구성 요소 | 버전 또는 설정 |
|---|---|
| Python | 3.12.16 |
| uv | 0.13.14, 프로젝트 내부 `.uv/bin/uv` |
| NumPy | 2.5.5 |
| pandas | 2.3.3 |
| SciPy | 1.18.1 |
| scikit-learn | 1.10.0 |
| matplotlib | 3.11.2 |
| matminer | 0.10.1 |
| pymatgen | 2026.10.24 |
| ruamel.yaml | 0.19.1 |

## 연구 주제와 목표

- 주제: Solar Absorbers의 Band gap 최적화
- 데이터셋: `matbench_expt_gap`
- 후보 표현: chemical composition을 Magpie composition Feature로 변환
- 목표 Band gap: 1.4 eV
- 목적함수: `f(x) = -abs(Eg - 1.4)` 최대화
- 비교: Bayesian Optimization 대 Random Search

## 주요 의사결정과 선택 이유

| 결정 | 이유 |
|---|---|
| 공식 Matbench 직접 다운로드 사용 | 원본 provenance를 유지하고 교수님 자료의 4,604개 구성과 일치시키기 위해서다. |
| `ElementProperty.from_preset("magpie")` 사용 | 조성만으로 재현 가능한 수치 Feature를 만들고 Band gap label을 Feature에서 분리하기 위해서다. |
| 전체 4,604개 후보 유지 | Band gap이 0인 데이터도 연구 대상에서 제외하지 않기 위해서다. |
| `candidate_id`로 Feature와 label 연결 | 선택 후보의 label만 Oracle에서 반환하고 query 이력을 재현하기 위해서다. |
| StandardScaler 적용 | Feature 스케일 차이를 줄여 GP kernel 계산을 안정화하기 위해서다. Scaling에는 target을 사용하지 않았다. |
| Matern kernel(`nu=2.5`)과 EI | 설정된 BO 조건을 그대로 구현하고, 목적함수 최대화를 위한 acquisition을 사용하기 위해서다. |
| Random Search의 공통 초기 샘플 | 같은 seed에서 초기 정보와 query budget을 공정하게 비교하기 위해서다. |

## 발생한 문제와 해결 방법

- 첫 패키지 설치 시 sandbox DNS 제한으로 PyPI 연결이 실패했다. 네트워크 승인을 받아 동일한 `.uv/bin/uv` 명령을 재시도해 설치를 완료했다.
- Feature 생성 스크립트에서 `candidate_id` 검증 순서 오류가 첫 실행에서 발견됐다. ID 생성 후 uniqueness를 검증하도록 수정했고 전체 재실행에서 통과했다.
- BO 실행 결과를 JSON으로 저장할 때 NumPy boolean이 직렬화되지 않았다. 검증 결과를 Python `bool`로 변환하도록 수정했고 이후 summary 저장이 성공했다.
- seed 0–29 본실험은 완료되었으며, 예비실험 결과와 본실험 결과를 별도 디렉터리에 보존했다. seed별 성능 차이는 aggregate CSV와 Experiment Log에 기록했다.

## 현재 상태와 다음 기록 원칙

현재 프로젝트에는 원본 데이터, processed Feature/label, 실행 스크립트, config, short test, seed 0 예비실험, seed 0–29 본실험 결과, paired statistical analysis, PI/UCB acquisition comparison, materials analysis가 있다. 앞으로도 실험 조건·실행 시간·결과·실패와 불리한 결과를 기존 파일을 덮어쓰지 않는 방식으로 문서와 결과 디렉터리에 추가한다.

## A8 실패·탐색 정체 사후 분석

기존 30개 seed × 4개 알고리즘 로그만 사용하여 목표 미도달 seed, best-so-far 정체 구간, seed 2의 Random Search 적합 소재 우위, seed 6의 BO 장기 정체를 분석했다. 정체는 best-so-far가 양의 방향으로 개선되지 않는 연속 query로 정의했다. GP posterior mean/std 전체 배열은 기존 로그에 없어 원인으로 확정하지 않았고, 선택된 acquisition score와 조성 원소 빈도는 관찰 근거로만 사용했다. 결과와 A8 발표용 figure는 [FAILURE_ANALYSIS.md](FAILURE_ANALYSIS.md)와 [failure_analysis_30_seed](../results/failure_analysis_30_seed/)에 저장했다. 새 BO 실행, 패키지 설치, 원본·기존 결과 변경은 하지 않았다.
