# Reproducibility Test for B1 and B2

## Scope

이 문서는 교수 평가 기준 B1과 B2 검증 결과를 기록한다.

- 검증은 기존 프로젝트와 분리된 고유한 `mktemp -d` 검증 디렉터리에서 수행했다.
- GitHub private repository clone은 인증 문제로 완료되지 않았다.
- 따라서 현재 로컬 commit `beb0c21`을 `git clone --no-hardlinks --branch main`으로 별도 checkout하여 검증했다. 이는 GitHub 원격 clone과 동일하지 않으므로 이 차이를 명시한다.
- 기존 프로젝트의 `.venv`, 데이터, 실험 결과, commit은 변경하지 않았다.
- 검증용 checkout의 새 `.venv`를 사용했으며 Python 3.12.16과 `requirements.txt`의 45개 pinned package를 설치했다.
- 시스템 Python 변경, sudo, Git push는 수행하지 않았다.

## B1 — README execution test

### 실행 순서

README의 순서대로 다음 작업을 수행했다.

```bash
source .venv/bin/activate
.uv/bin/uv pip install --python .venv/bin/python -r requirements.txt
python scripts/featurize_matbench_expt_gap.py
python scripts/run_bayesian_optimization.py
python scripts/run_bayesian_optimization.py --full --output-dir results/full_seed_0_29
python scripts/run_acquisition_comparison.py --mode smoke --output-dir results/acquisition_comparison_smoke
python scripts/run_acquisition_comparison.py --mode full --output-dir results/acquisition_comparison_30_seed
python scripts/analyze_full_experiment.py
python scripts/analyze_statistical_results.py
python scripts/analyze_acquisition_comparison.py
python scripts/analyze_materials.py
```

README에 명시된 raw download 명령도 새 checkout에서 수행했다.

```bash
mkdir -p data/raw
curl -fL --retry 3 --output data/raw/matbench_expt_gap.json.gz \
  https://ml.materialsproject.org/projects/matbench_expt_gap.json.gz
gzip -t data/raw/matbench_expt_gap.json.gz
```

검증용 원본 SHA-256은 `783e7d1461eb83b00b2f2942da4b95fda5e58a0d1ae26b581c24cf8a82ca75b2`로 기존 provenance와 일치했다.

`uv venv --python 3.12.16`의 standalone Python 다운로드는 검증 환경의 DNS 제한으로 실패했다. 시스템 Python을 변경하지 않고, 프로젝트에 이미 존재하던 Python 3.12.16 standalone interpreter를 입력으로 사용해 **새로운** 검증용 virtual environment를 만들었다. 이후 dependency 설치는 네트워크 승인을 받아 완료했다. 기존 `.venv`는 재사용하지 않았다.

### B1 판정: PASS

README의 코드 실행 순서를 코드 수정 없이 수행했고, feature 생성, short test, full experiments, PI/UCB comparison, statistical analysis, materials analysis와 발표용 출력 생성이 모두 정상 종료했다.

검증 결과:

- raw rows: 4,604
- Magpie feature columns: 132
- feature conversion failures: 0
- missing/non-finite features: 0/0
- short test: 정상
- full EI/Random Search: 60 runs, 각 150 queries
- full PI/UCB: 60 runs, 각 150 queries
- 분석 validation failure count: 0

## B2 — Headline-number reproduction

Fresh checkout에서 재실행한 결과와 기존 결과를 seed별 CSV 단위로 비교했다. 네 방법 모두 exact match였다.

| Method | Final objective mean ± SD | Exact target | Suitable materials mean ± SD | Seed-level CSV match |
|---|---:|---:|---:|---|
| EI | -0.00300 ± 0.00535 | 22/30 (73.3%) | 46.00 ± 10.19 | PASS |
| PI | -0.00333 ± 0.00547 | 21/30 (70.0%) | 47.13 ± 10.69 | PASS |
| UCB | -0.00333 ± 0.00606 | 22/30 (73.3%) | 46.47 ± 9.87 | PASS |
| Random Search | -0.01833 ± 0.02394 | 14/30 (46.7%) | 12.20 ± 3.20 | PASS |

비교 기준은 기존과 동일하다: 30 seeds, 10 initial samples, total budget 150, target 1.4 eV, suitable range 1.1–1.7 eV. 기존과 fresh checkout의 모든 per-seed final objective, target attainment, suitable count가 일치했다.

### B2 판정: PASS

Headline mean, standard deviation, target attainment rate, suitable-material count가 기존 결과와 정확히 일치했다. 따라서 보고된 spread 안에 포함되는 수준을 넘어 seed별 결과 자체가 재현되었다.

## 실행 시간

검증 환경의 측정값이며 하드웨어·파일 cache·dependency 설치 상태에 따라 달라질 수 있다.

| 단계 | 시간 |
|---|---:|
| Feature generation command | 7.15 s wall time (script processing 2.78 s) |
| EI + Random Search full runs | 143.54 s (per-run elapsed sum) |
| PI + UCB full runs | 285.59 s (per-run elapsed sum) |
| README analysis commands | 23.23 s wall time |
| Failure analysis reproduction | 3.93 s |

## Failure analysis reproduction

실패 분석 결과는 local commit `beb0c21`에 아직 포함되지 않았으므로 두 경로를 분리했다.

1. **Existing Git/local-commit reproduction:** local commit checkout에는 `FAILURE_ANALYSIS.md`와 `analyze_failure_cases.py`가 없으므로 commit 자체에서의 재현성은 “미포함”이다. 이는 GitHub 원격에 실패 분석 결과를 아직 업로드하지 않았다는 요청과 일치한다.
2. **Working-tree artifact reproduction:** 현재 working tree의 `analyze_failure_cases.py`만 검증 checkout에 복사하고, fresh checkout에서 생성된 새 4-algorithm logs를 입력으로 실행했다. `stagnation_intervals.csv`, `failure_seed_summary.csv`, `element_concentration.csv`, `bo_worse_than_random_final_objective.csv`가 기존 산출물과 모두 exact match였다. 3개 figure triplet도 생성되었고 PNG는 300 dpi 이상이었다.

따라서 실패 분석 **코드와 분석 절차는 재현 PASS**이나, 해당 코드·문서·결과가 아직 기존 Git commit에 포함되지 않았으므로 **기존 commit 기준 B1 범위에는 포함되지 않는다**.

## 발견된 문제 및 제한

- **GitHub clone:** private repository 인증이 없어 실패했다. 원격 clone 결과가 아니라 로컬 commit checkout을 사용했다.
- **Environment bootstrap:** README는 `.uv`와 Python 3.12.16 interpreter가 이미 준비되어 있다는 전제를 둔다. fresh clone에는 ignored environment가 포함되지 않으므로, 완전한 제3자 재현을 위해서는 Python 3.12.16과 uv를 별도로 준비해야 한다.
- **Network:** sandbox DNS에서 standalone Python과 PyPI 접근이 처음 실패했지만, 승인된 네트워크 접근으로 dependency 설치와 dataset download를 완료했다.
- **No code defect found:** 실행 코드, checksum, validation, headline number에서 재현을 막는 오류는 발견되지 않았다.

## 보존 상태

검증용 디렉터리는 삭제하지 않았다. 기존 프로젝트의 실험 결과·원본/가공 데이터·Git commit은 변경하지 않았으며, 이 문서 작성 외에 기존 소스 수정이나 Git 작업은 수행하지 않았다.
