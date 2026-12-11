# Methodology

## 연구 목적

Solar Absorbers 후보의 실험 Band gap `Eg`가 목표값 1.4 eV에 가까워지도록 다음 목적함수를 최대화한다.

\[
f(x) = -|E_g(x) - 1.4|
\]

따라서 최댓값은 0이며, `Eg = 1.4 eV`인 후보가 최적이다. Label의 단위는 eV이다.

## 입력과 전처리

입력 Feature는 `matbench_expt_gap`의 `composition`으로부터 생성된 132개 Magpie Feature다. Feature matrix에 `StandardScaler`를 적용해 평균 0, 표준편차 1 스케일로 변환한다. 이 scaling은 Feature 값만 사용하며, `gap expt` 또는 목적함수 값은 사용하지 않는다.

## Gaussian Process surrogate

Bayesian Optimization은 관측된 objective 값을 이용해 Gaussian Process(GP) surrogate를 업데이트한다.

```text
GaussianProcessRegressor(
    kernel=Matern(length_scale=1.0, nu=2.5),
    alpha=1e-6,
    normalize_y=True,
    optimizer=None,
)
```

Matern kernel의 smoothness parameter는 `nu=2.5`로 설정했다. Kernel hyperparameter optimization은 config에서 `optimize_kernel: false`로 관리되며, 현재 실험에서는 고정 kernel을 사용했다. 이는 기존 알고리즘과 실행 조건을 재현 가능하게 유지하기 위한 설정이다.

## Expected Improvement

현재까지 관측된 최선의 objective를 `f_best`라 하고, 후보 `x`에서 GP predictive mean과 standard deviation을 각각 `μ(x)`, `σ(x)`라 하면, `xi=0`인 Expected Improvement(EI)은 다음과 같다.

\[
EI(x) = (\mu(x)-f_{best}-\xi)\Phi(z) + \sigma(x)\phi(z),
\quad z = \frac{\mu(x)-f_{best}-\xi}{\sigma(x)}
\]

여기서 `Φ`와 `φ`는 각각 표준정규분포의 CDF와 PDF다. 이미 query한 후보는 acquisition 후보 집합에서 제거한 뒤 EI가 가장 큰 후보를 선택한다.

## Random Search baseline

각 seed에서 `numpy.random.default_rng(seed).permutation(4604)`를 생성한다. permutation의 앞 10개 후보를 BO와 Random Search가 공통 초기 샘플로 사용한다. Random Search는 이후 permutation 순서대로 후보를 query한다. 따라서 두 방법은 같은 초기 정보와 query budget을 공유하며, 중복 query가 발생하지 않는다.

## 초기 샘플, budget, seed

| 설정 | 값 |
|---|---:|
| 전체 후보 | 4,604 |
| Initial samples | 10 |
| Total query budget | 150 (initial samples 포함) |
| Configured seeds | 0–29 |
| 예비실험 seed | 0 |
| 예비실험 budget | 150 |
| Target Band gap | 1.4 eV |

설정은 [config.yaml](../config.yaml)에서 관리한다. seed 0–29 본실험은 완료되었으며, 결과는 예비실험과 별도 디렉터리에 저장했다.

## Oracle 구조와 데이터 누출 방지

`Oracle.query(index)`는 선택된 candidate index에 대해서만 `candidate_id`, composition, `gap expt`, objective를 반환한다. 선택 전에는 해당 후보의 label을 acquisition 계산에 전달하지 않는다. 이미 query된 index를 다시 요청하면 오류를 발생시킨다.

검증 항목은 다음과 같다.

- Feature에 `gap expt`가 포함되지 않음
- StandardScaler에 label과 objective를 사용하지 않음
- BO/Random Search가 동일한 초기 10개를 사용함
- Candidate ID 중복 없음
- Query 번호가 1부터 budget까지 연속임
- Query budget 초과 없음
- 모든 query 후보가 4,604개 원본 후보에 포함됨
- `best_so_far`가 감소하지 않음

## 선택 이유와 제한

- GP + Matern: 조성 Feature와 objective 사이의 연속적 관계를 probabilistic surrogate로 모델링하기 위해 선택했다.
- EI: exploitation과 predictive uncertainty에 따른 exploration을 함께 반영하기 위해 선택했다.
- Random Search: model-based acquisition의 비교 baseline으로 사용했다.
- `optimizer=None`: 현재 config의 고정 kernel 조건을 유지하고 반복 GP fitting의 실행 조건을 명확히 하기 위해 선택했다.

30개 seed 결과를 확보했지만, 이는 하나의 dataset split과 고정된 알고리즘 설정에 대한 비교다. 다른 데이터 split이나 kernel hyperparameter 설정으로 일반화된다고 결론내리지는 않는다.
