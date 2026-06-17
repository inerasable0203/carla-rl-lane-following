# 최종발표 초안 수정용 Claude 프롬프트

이 프롬프트는 `최종발표 초안.pptx`를 Claude Design에 다시 넣고 수정 요청할 때 사용한다.
목표는 "현재 결과가 있는 실험만 보여주는 발표"가 아니라, 레포에 계획 및 구현된 전체 실험 설계를 PPT에 반영하고, 결과 수치는 나중에 넣을 수 있게 만드는 것이다.

## 메인 수정 프롬프트

```text
첨부한 `최종발표 초안.pptx`를 수정해 주세요.

중요한 방향:
- 결과 수치와 그래프는 아직 최종 확정 전입니다.
- 따라서 결과가 있는 일부 실험만 남기지 말고, 레포에 계획 및 구현된 전체 실험 설계를 PPT에 반영해 주세요.
- 결과 슬라이드는 나중에 수치, 그래프, 표를 넣을 수 있도록 placeholder를 유지해 주세요.
- 발표 흐름은 "전체 실험 계획 -> 구현된 학습/평가 파이프라인 -> 결과 입력 예정 영역"이 분명해야 합니다.
- 중간발표 양식처럼 흰 배경, 파란 강조색, 섹션 번호, 표 중심의 학술 발표 톤을 유지해 주세요.
- 새 디자인을 만들지 말고, 현재 초안의 디자인 톤을 유지하면서 내용 구조를 고쳐 주세요.

현재 초안의 가장 큰 문제:
- 계획된 실험은 13개 config 수준인데, 결과 슬라이드가 몇 개 실험만 있는 것처럼 보입니다.
- DDPG, TD3, DQN, A2C가 계획 및 구현에 포함되어 있는데 발표에서는 거의 빠져 있습니다.
- D0_PPO_rgb1_disc11도 중요한 discrete baseline인데 초안 표에서 빠져 있습니다.
- 결과는 나중에 넣을 것이므로, 지금은 모든 계획 실험을 넣고 결과 칸은 TBD 또는 placeholder로 둬야 합니다.

반드시 반영할 계획 실험:

| ID | Algorithm | Action | Observation | FOV | 목적 |
|---|---|---|---|---|---|
| O1_PPO_rgb1_cont | PPO | continuous | RGB1 | 90 | continuous PPO baseline |
| O2_PPO_rgb4_cont | PPO | continuous | RGB4 | 90 | frame stack 영향 |
| O3_PPO_rgb4int_cont | PPO | continuous | RGB4 interval=3 | 90 | interval frame stack 영향 |
| O4_PPO_rgb4_cont_fov70 | PPO | continuous | RGB4 | 70 | 좁은 FOV 영향 |
| O5_PPO_rgb4_cont_fov110 | PPO | continuous | RGB4 | 110 | 넓은 FOV 영향 |
| B0_DDPG_rgb1_cont | DDPG | continuous | RGB1 | 90 | DDPG baseline |
| C1_DDPG_rgb4_cont | DDPG | continuous | RGB4 | 90 | DDPG + RGB4 |
| C2_TD3_rgb4_cont | TD3 | continuous | RGB4 | 90 | TD3 비교 |
| C3_PPO_rgb4_cont | PPO | continuous | RGB4 | 90 | PPO RGB4 algorithm 비교 기준 |
| D0_PPO_rgb1_disc11 | PPO | discrete 11-bin | RGB1 | 90 | discrete PPO baseline |
| D1_DQN_rgb4_disc11 | DQN | discrete 11-bin | RGB4 | 90 | DQN 비교 |
| D2_A2C_rgb4_disc11 | A2C | discrete 11-bin | RGB4 | 90 | A2C 비교 |
| D3_PPO_rgb4_disc11 | PPO | discrete 11-bin | RGB4 | 90 | discrete PPO RGB4 |

주의:
- O2_PPO_rgb4_cont와 C3_PPO_rgb4_cont는 조건이 사실상 같지만, 실험 분류상 O2는 observation ablation, C3는 algorithm comparison의 PPO 기준선으로 설명해 주세요.
- 결과가 아직 없는 실험도 삭제하지 마세요.
- 결과 표에는 `TBD`, `결과 입력 예정`, `graph placeholder`를 넣어 주세요.
- 최종 결론에서 "성능을 확인했다"처럼 확정적인 문장을 쓰지 말고, "비교 가능한 실험 파이프라인을 구축했고, 결과 입력 후 분석 예정"처럼 표현해 주세요.
```

## 슬라이드별 수정 지시

```text
아래 구조로 15장 PPT를 다시 정리해 주세요.
기존 초안의 디자인 톤은 유지하되, 실험 설계와 결과 placeholder가 더 명확하게 보이도록 수정해 주세요.

1. 제목
- 기존 제목 유지.
- "최종발표"임을 유지.

2. 목차
- 프로젝트 목적
- MDP 문제 정의
- 구현 구조
- 학습 및 평가 루틴
- 전체 실험 설계
- 결과 입력 예정 영역
- 결론 및 향후 분석

3. 프로젝트 목표
- 기존 내용 유지.
- 핵심 질문을 3개가 아니라 4개로 정리:
  Q1. Observation 설계가 학습에 미치는 영향은?
  Q2. Continuous vs discrete action space의 차이는?
  Q3. PPO, DDPG, TD3, DQN, A2C 알고리즘 차이는?
  Q4. Seen/unseen 조건에서 일반화 성능은 어떻게 달라지는가?

4. MDP / POMDP 문제 정의
- 기존 내용 유지.
- discrete action은 반드시 11-bin으로 명시:
  [-0.5, -0.4, ..., 0.5]
- throttle fixed 0.35, steering only를 강조.

5. 전체 구현 구조
- 기존 CARLA Simulator -> Gymnasium Env -> SB3 Agent -> Outputs 구조 유지.
- SB3 Agent 박스에 PPO, DDPG, TD3, DQN, A2C를 모두 표시.
- Outputs에 checkpoint, TensorBoard/log, evaluation CSV, learning curve, video를 넣기.

6. 환경 내부 동작 구조
- 기존 내용 유지.
- RouteManager가 target route waypoint 기준으로 lateral error, heading error, route completion을 계산한다는 점 추가.
- speed, waypoint, lateral error, heading error는 policy input이 아니라 reward/termination/metric 계산용이라고 강조.

7. 학습 루틴
- 학습 루틴은 모든 알고리즘에 공통인 구조로 보여주기.
- train script 예시는 하나만 쓰지 말고 다음처럼 묶어서 표시:
  train_ppo_continuous.py
  train_ppo_discrete.py
  train_ddpg.py
  train_td3.py
  train_dqn.py
  train_a2c_discrete.py
- 결과 저장은 results/checkpoints/{continuous,discrete}/TIMESTAMP 형태로 표시.

8. 평가 루틴
- evaluate.py: 단일 모델 평가 -> CSV
- evaluate_checkpoints.py: checkpoint별 학습 곡선 평가 -> CSV
- plot_results.py: 평가 CSV 시각화
- plot_learning_curves.py: learning curve 시각화
- 평가 split은 seen, unseen weather, unseen route, unseen town 네 가지를 표시.

9. 전체 실험 설계
- 이 슬라이드는 가장 중요합니다.
- 13개 계획 실험을 모두 들어가게 하세요.
- 표가 너무 크면 3개 그룹으로 나눠서 보여주세요:
  Observation/FOV ablation: O1-O5
  Continuous algorithm comparison: B0, C1, C2, C3
  Discrete algorithm comparison: D0-D3
- 결과가 아직 없는 실험도 절대 삭제하지 마세요.

10. 실험 그룹별 목적
- 3분할 구조로 작성:
  1) Observation/FOV: RGB1, RGB4, interval stack, FOV 70/90/110
  2) Action/Algorithm: continuous 계열 DDPG/TD3/PPO, discrete 계열 DQN/A2C/PPO
  3) Generalization: seen, unseen weather, unseen route, unseen town
- 이 슬라이드는 "왜 13개 실험이 필요한가"를 설명하는 역할.

11. 학습 결과 입력 예정
- 아직 결과 확정 전이므로, 실제 숫자를 만들지 마세요.
- 큰 그래프 placeholder를 넣고 아래 파일명이 들어갈 자리로 표시:
  visualization/output/learning_curves_combined.png
  visualization/output/learning_curves_reward.png
  visualization/output/learning_curves_eplen.png
- 그래프가 들어가면 볼 분석 포인트:
  reward 상승 및 수렴 여부
  episode length 증가 여부
  collapse 발생 여부
  continuous/discrete 차이
  RGB1/RGB4/FOV 차이

12. 전체 실험 결과 표 입력 예정
- 13개 실험 ID를 모두 행으로 넣은 결과 표를 만들어 주세요.
- 열은 다음처럼 구성:
  Experiment ID
  Algorithm
  Action
  Observation
  Train Reward
  Episode Length
  Route Completion
  Success Rate
  Termination Pattern
- 결과 값은 모두 TBD로 둬 주세요.
- 이 표는 나중에 수치를 채우기 쉽게 만들어 주세요.

13. 일반화 평가 입력 예정
- 4개 eval split을 표시:
  Seen: Town11 train route, train weather
  Unseen Weather: Town11 train route, WetNoon
  Unseen Route: Town11 unseen route
  Unseen Town: Town12 eval route
- 13개 실험 전체를 이 네 split에서 평가할 수 있는 구조로 표현해 주세요.
- 표 또는 heatmap placeholder를 넣어 주세요.
- heatmap 축 예시:
  rows = experiment ID
  columns = seen / unseen weather / unseen route / unseen town
  cell = route completion 또는 success rate

14. 정성 분석 입력 예정
- 주행 영상/GIF placeholder를 넣어 주세요.
- early training vs trained model 비교 구조로 만들기.
- good case와 failure case도 넣을 수 있게 구성:
  lane center 유지
  oscillation
  lane departure
  wrong heading
- record_early.py, record_late.py, eval/record_video.py로 영상 생성 가능하다는 작은 메모 추가.

15. 결론 및 향후 분석
- 아직 결과가 확정되지 않았으므로 결론을 과장하지 마세요.
- 다음 메시지로 정리:
  1. CARLA-Gymnasium-SB3 기반 lane following 실험 파이프라인 구축
  2. Observation, action space, algorithm, generalization을 비교할 수 있는 13개 실험 config 구성
  3. 결과 그래프, 평가 CSV, 주행 영상 입력 후 최종 분석 예정
- 마지막은 "감사합니다"로 마무리.
```

## 보정 프롬프트

Claude가 결과 없는 실험을 삭제하면 아래를 추가로 보낸다.

```text
결과가 아직 없다는 이유로 계획 실험을 삭제하지 마세요.
이번 수정의 목표는 "최종 결과가 있는 실험만 보여주기"가 아니라,
레포에 계획 및 구현된 전체 실험 설계를 PPT 안에 반영하는 것입니다.

13개 experiment config를 모두 포함해야 합니다:
O1, O2, O3, O4, O5, B0, C1, C2, C3, D0, D1, D2, D3.
결과 값은 모두 TBD로 두면 됩니다.
```

Claude가 확정적인 결론을 쓰면 아래를 보낸다.

```text
아직 결과 수치가 확정되지 않았으므로 성능 결론을 확정적으로 쓰지 마세요.
"성능을 확인했다", "일반화 성능까지 검증했다" 대신
"비교 가능한 실험 파이프라인을 구축했다", "결과 입력 후 분석 예정"으로 바꿔 주세요.
```

Claude가 표를 너무 작게 만들면 아래를 보낸다.

```text
13개 실험 표가 너무 작아 읽기 어렵습니다.
한 장에 무리해서 넣지 말고, 실험 설계는 그룹별로 나누어 보여주세요.
Observation/FOV ablation, continuous algorithm comparison, discrete algorithm comparison의 3개 그룹으로 분리해 주세요.
```

