# 최종발표 수정본1 재수정용 Claude 프롬프트

이 프롬프트는 `최종발표 수정본1.pptx`를 Claude Design에 다시 넣고, 사용자의 세부 피드백을 반영해 재수정할 때 사용한다.

## 메인 프롬프트

```text
첨부한 `최종발표 수정본1.pptx`를 다시 수정해 주세요.

가장 중요한 방향:
- 꼭 15페이지를 지킬 필요는 없습니다.
- 가독성을 위해 필요한 경우 16~20페이지 정도로 늘려도 됩니다.
- 한 장에 너무 많은 표와 텍스트를 넣지 말고, 설명이 복잡한 부분은 2장 이상으로 나눠 주세요.
- 기존 중간발표/수정본의 흰 배경, 파란 강조색, 섹션 번호, 학술 발표 톤은 유지해 주세요.
- 결과 수치와 그래프는 아직 최종 입력 전이므로 TBD/placeholder를 유지하되, 나중에 실제 결과를 넣기 쉬운 구조로 만들어 주세요.

이번 수정의 핵심 피드백:
1. 4페이지의 MDP 문제 정의가 너무 보기 힘듭니다. 2개의 페이지로 분리해 주세요.
2. 5페이지의 긴 박스 4개는 유지하되, 각 박스 아래에 해당 요소가 하는 일을 짧게 설명해 주세요.
3. 7페이지 학습 루틴 전에, random spawn point와 hero anchor mapping을 설명하는 별도 슬라이드를 추가해 주세요.
4. 11페이지 학습 결과 슬라이드에는 CARLA 종료/재시작과 checkpoint resume 관련 시행착오를 설명할 공간을 추가해 주세요.
5. 하이퍼파라미터는 모든 조합을 돌린 것이 아니라, 기본값 중심으로 비교하고 학습이 너무 안 될 때만 원인 분석 후 조정했다는 설명을 넣어 주세요.
6. 시행착오를 나중에 채울 수 있는 문단/박스 공간을 추가해 주세요.
7. 15페이지의 "최종 분석 예정" 표현은 최종 발표가 완성된 상태에서는 어색하므로, 완료형 표현으로 바꿔 주세요.

표현 톤:
- 결과가 아직 없는 부분은 "입력 예정"으로 두어도 됩니다.
- 하지만 최종 결론 슬라이드는 실제 발표 완성 시점에 맞게 "분석 예정"이 아니라 "분석 결과 정리", "최종 비교 분석", "실험을 통해 확인한 점"처럼 교체 가능한 완료형 문장으로 만들어 주세요.
```

## 슬라이드별 상세 수정 지시

```text
아래 지시에 따라 슬라이드 구성을 수정해 주세요.
기존 15장 구조에 억지로 맞추지 말고, 필요한 경우 페이지를 늘려 주세요.

1. 제목
- 기존 유지.

2. 목차
- 페이지 수가 늘어나면 목차도 자연스럽게 수정.
- "MDP 문제 정의"가 2장으로 나뉘고, "Spawn/hero anchor 구성" 슬라이드가 새로 추가된다는 점을 반영.

3. 프로젝트 목표
- 기존 유지.
- 단, 텍스트가 많으면 핵심 연구 질문 4개를 더 읽기 쉽게 정렬.

4. MDP 문제 정의 1: State / Observation / Action
- 기존 4페이지를 둘로 나누는 첫 번째 슬라이드.
- 이 슬라이드는 State, Observation, Action만 다룬다.
- 표는 3행만 사용해서 크게 보여준다.
- 강조 메시지:
  "CARLA 내부 상태는 완전하지만 policy는 RGB image만 관측한다."
- 포함할 내용:
  State: pose, velocity, map, route, weather 등 CARLA 내부 상태
  Observation: front RGB image, 84x84, RGB1/RGB4/frame stack
  Action: steering only, throttle fixed 0.35, continuous [-0.5, 0.5] 또는 discrete 11-bin
- discrete 11-bin은 작은 보조 박스로 표시:
  [-0.5, -0.4, ..., 0.5]

5. MDP 문제 정의 2: Reward / Termination / Transition
- 기존 4페이지를 둘로 나누는 두 번째 슬라이드.
- Reward, Termination, Transition만 다룬다.
- reward 식을 간단한 구조로 보여준다:
  base reward
  - lateral error penalty
  - heading error penalty
  - steering smoothness penalty
  + terminal bonus/penalty
- termination 조건은 icon/bullet 형태로:
  collision, lane departure, wrong heading, route completion, timeout, stuck
- 강조 메시지:
  "lateral error와 heading error는 policy input이 아니라 reward/termination/metric 계산에만 사용한다."

6. 전체 구현 구조
- 기존 5페이지의 4개 긴 박스 구조는 유지:
  CARLA Simulator
  Gymnasium Env
  Stable-Baselines3 Agent
  Outputs
- 각 긴 박스 밑에 짧은 설명문을 추가:
  CARLA Simulator: 물리, 센서, 날씨, route waypoint를 제공하는 시뮬레이션 환경
  Gymnasium Env: CARLA 상태를 reset/step API와 obs/reward/done/info로 변환
  Stable-Baselines3 Agent: PPO, DDPG, TD3, DQN, A2C 정책 학습 수행
  Outputs: checkpoint, TensorBoard log, evaluation CSV, learning curve, video 저장
- 설명문은 박스 안에 넣지 말고, 각 박스 아래에 작게 배치해서 구조가 답답하지 않게 해 주세요.

7. 환경 내부 동작 구조
- 기존 6페이지 유지.
- 너무 복잡하면 INPUT / ENV MODULES / OUTPUT 세 영역만 남기고, 세부 파일명은 작은 라벨로 처리.

8. Spawn point와 Hero Anchor 구성
- 기존 7페이지 학습 루틴 앞에 새 슬라이드로 추가.
- 핵심 메시지:
  "공정한 학습을 위해 매 에피소드 random spawn point를 사용했고, CARLA map streaming 문제를 해결하기 위해 spawn point별 hero anchor를 매핑했다."
- 시각 자료는 다음 흐름도로 구성:
  spawn_config.json 생성
  -> valid spawn point 목록
  -> spawn point별 hero anchor 매핑
  -> episode마다 random spawn 선택
  -> 해당 spawn에 대응하는 hero 위치로 Town tile 로드 유지
  -> 안정적인 reset과 학습 수행
- 설명 bullet:
  - CARLA는 멀리 떨어진 타일이 로드되지 않으면 spawn/sensor 동작이 불안정할 수 있음
  - hero vehicle을 streaming anchor로 유지해 학습 구간을 안정적으로 로드
  - random spawn을 유지하면서도 각 spawn point에 대응 가능한 map loading 구조를 구현
  - 이 구현 덕분에 특정 시작 위치에 과적합되는 것을 줄이고, 다양한 route에서 학습 가능
- 이 슬라이드는 프로젝트 구현의 기여점처럼 보여야 합니다.

9. 학습 루틴
- 기존 7페이지를 새 번호에 맞춰 이동.
- 학습 루틴은 spawn/hero anchor 설명 다음에 나오도록 배치.
- CARLA Server -> Town load/hero anchor -> config 선택 -> train script -> env.reset -> SB3 learn loop -> checkpoint/final 저장 흐름 유지.

10. 평가 루틴
- 기존 8페이지 유지.
- 가능하면 evaluate.py / evaluate_checkpoints.py / plot_results.py / plot_learning_curves.py를 너무 빽빽하지 않게 2열 구조로 정리.

11. 전체 실험 설계
- 기존 9페이지는 중요한데 너무 빽빽합니다.
- 13개 실험 config를 모두 보여주되, 표를 읽기 쉽게 유지해 주세요.
- 필요하면 이 내용을 2장으로 나눠도 됩니다:
  11-A Observation/FOV ablation: O1-O5
  11-B Algorithm/action comparison: B0, C1-C3, D0-D3
- O2와 C3는 동일 조건이지만 다른 비교 축에서 기준선으로 쓰인다는 설명을 유지.

12. 실험 그룹별 목적
- 기존 10페이지 유지.
- "왜 13개 실험이 필요한가"가 잘 보이게 해 주세요.

13. 학습 결과 입력 예정 + 재시작/Resume 이슈
- 기존 11페이지를 확장.
- graph placeholder는 유지.
- 그래프 옆 또는 아래에 "학습 운영상 시행착오" 박스를 추가.
- 반드시 포함할 내용:
  - CARLA 자체 종료, simulator crash, connection issue 등으로 학습이 중간에 끊기는 일이 빈번했음
  - 중간 종료 시 마지막 checkpoint에서 resume하여 이어서 학습
  - resume 시 학습에 영향을 덜 주기 위해 checkpoint 저장 시 config, timestep, episode count 등 관련 상태를 함께 유지
  - checkpoint_XXXXX_steps.zip, final.zip, config.yaml, training_state.json 같은 산출물을 기준으로 재개 가능하게 구성
- 이 내용은 결과 해석 전에 "실험을 안정적으로 수행하기 위한 운영 장치"로 설명해 주세요.

14. 하이퍼파라미터 조정 원칙 / 시행착오 기록 공간
- 새 슬라이드로 추가해도 됩니다.
- 핵심 메시지:
  "모든 hyperparameter 조합을 grid search하면 실험 규모가 폭발하므로, 기본값 중심의 공정 비교를 우선하고, 학습이 명백히 불안정할 때만 원인 분석 후 제한적으로 조정했다."
- 구성:
  왼쪽: 원칙
  - 기본값 또는 SB3 권장값 중심
  - 실험 축은 observation/action/algorithm/generalization에 집중
  - hyperparameter grid search는 범위 밖으로 둠
  - 실패가 명확한 경우에만 원인 분석 후 최소 조정
  오른쪽: 시행착오 메모 placeholder
  - 예: ent_coef 조정
  - 예: target_kl 추가
  - 예: learning_rate/n_steps 조정
  - 예: continuous action collapse 분석
  - 예: resume 학습 안정화
- 이 슬라이드는 나중에 실제 학습이 끝나면 내용을 채울 수 있게 빈 공간을 충분히 남겨 주세요.

15. 전체 실험 결과 표 입력 예정
- 기존 12페이지가 너무 빽빽하면 2장으로 나눠 주세요.
- 13개 실험을 모두 유지.
- 결과 값은 TBD로 두되, 나중에 채우기 쉽게 표 구조 유지.
- 너무 작은 글씨가 되면 그룹별 표로 분리:
  Observation/FOV 결과표
  Algorithm/action 결과표

16. 일반화 평가 입력 예정
- 기존 13페이지가 너무 빽빽합니다.
- heatmap placeholder는 좋지만, 13행 x 4열 표가 작아 보이면 크게 단순화.
- 방법:
  왼쪽에는 4개 split 설명
  오른쪽에는 heatmap placeholder만 크게 배치
  실제 13행 TBD 표는 별도 appendix/backup slide로 보내도 됩니다.

17. 정성 분석 / 주행 영상
- 기존 14페이지 유지.
- early vs trained model 비교 구조는 좋습니다.
- good case/failure case도 나중에 넣을 수 있게 placeholder 유지.

18. 결론
- 기존 15페이지의 "결과 그래프 · 평가 CSV · 주행 영상 입력 후 최종 분석 예정" 문장을 수정.
- 최종 발표 완성 시점에 어울리는 완료형 문장으로 바꿔 주세요.
- 예시:
  1. CARLA-Gymnasium-SB3 기반 lane following 실험 파이프라인을 구축
  2. Observation, action space, algorithm, generalization을 비교하는 13개 실험을 설계 및 수행
  3. 학습 곡선, 평가 CSV, 주행 영상을 바탕으로 각 선택이 성능과 안정성에 미치는 영향을 분석
- 단, 아직 결과 값은 placeholder이므로 결과 수치를 임의로 만들지 마세요.
- 마지막은 "감사합니다" 유지.
```

## 추가 피드백 반영 요청

```text
추가로 아래 가독성 피드백도 반영해 주세요.

- 12페이지와 13페이지처럼 표가 지나치게 빽빽한 슬라이드는 한 장에 우겨넣지 말고 분리해 주세요.
- experiment ID는 너무 축약하지 말고, 처음 등장할 때는 full ID를 보여주세요. 이후 슬라이드에서는 O1, O2, D0처럼 줄여도 됩니다.
- 결과 placeholder에는 어떤 파일이나 지표가 들어갈지 명확히 표시해 주세요.
- "결과 입력 예정"이라는 말은 결과 슬라이드에는 남겨도 되지만, 결론 슬라이드에는 남기지 마세요.
- 전체 페이지 번호가 바뀌면 footer/page number도 자동으로 맞춰 주세요.
```

## Claude가 다시 15장에 맞추려고 하면

```text
15장에 맞추려고 내용을 압축하지 마세요.
이번 수정에서는 가독성이 더 중요합니다.
필요하면 18장 내외로 늘려도 됩니다.
특히 MDP 문제 정의, 전체 실험 설계, 결과표, 일반화 평가표는 페이지를 나눠 주세요.
```

