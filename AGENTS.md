# 프로젝트 작업 원칙

- 현재 프로젝트의 `.venv` 환경만 사용한다.
- 원본 데이터는 `data/raw/`에 보관한다.
- API Key는 `.env`에만 보관한다.
- 실험에서 선택한 후보의 `label`만 공개한다.
- 실험 budget, random seed, 초기 샘플 설정은 `config.yaml`에서 관리한다.
- 데이터 처리 단계마다 데이터 개수와 정상 여부를 확인한다.
- 실제 데이터 확보에 실패해도 임의의 synthetic data를 생성하지 않는다.
- 파일을 삭제하기 전에는 사용자 승인을 받는다.
- 앞으로 모든 실험과 주요 코드 변경 사항은 `docs/RESEARCH_LOG.md`, `docs/DATA_SUMMARY.md`, `docs/METHODOLOGY.md`, `docs/EXPERIMENT_LOG.md`에 지속적으로 기록한다.
- 실패한 실험과 불리한 결과도 삭제하거나 덮어쓰지 않고 기록한다.
- 향후 실험 그래프는 `results/figures/`에 영어 제목·축·단위·범례를 포함한 PNG(300 dpi)와 SVG로 저장하고, 그래프 생성 수치 데이터도 CSV로 보존한다.

## 확정된 연구 주제

- 주제: Solar Absorbers의 Band gap 최적화
- 데이터셋: `matbench_expt_gap`
- 최종 목표: `f(x) = -abs(Eg - 1.4)`를 최대화하는 Bayesian Optimization
- 데이터 입력은 조성(`composition`)이며, 실험 Band gap(`gap expt`)을 사용한다.
