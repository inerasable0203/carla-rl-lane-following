# 최종발표 Claude Design 프롬프트

이 문서는 `강화학습개론 중간발표_이지훈_최지욱_최종본.pptx` 하나를 Claude Design에 첨부한 뒤 그대로 붙여넣기 위한 프롬프트 초안이다.

## 사용 방법

1. Claude Design에 중간발표 PPTX 파일 하나를 업로드한다.
2. 아래 `메인 프롬프트`를 먼저 붙여넣는다.
3. Claude가 구성안을 만들면, `슬라이드별 상세 지시`를 이어서 붙여넣고 PPT 제작을 요청한다.
4. 결과 그래프나 주행 GIF가 아직 없으면, 해당 자리는 placeholder로 만들게 하고 나중에 PowerPoint에서 교체한다.

## 중간발표 PPT에서 참고할 부분

Claude에게 PPT 전체를 "디자인 레퍼런스"로 보게 하되, 특히 아래 슬라이드를 명시해서 참고시킨다.

- 슬라이드 1: 제목 슬라이드의 중앙 정렬, 큰 제목, 날짜/팀원 정보 배치.
- 슬라이드 2: 목차 슬라이드의 간결한 항목 구성.
- 슬라이드 3-4: 프로젝트 배경/구상 설명 방식. 흰 배경, 본문 중심, 필요한 이미지만 오른쪽에 배치하는 스타일.
- 슬라이드 5-9: 구현 설명 슬라이드의 섹션 라벨 `2. 프로젝트 구현`, 큰 본문 영역, 코드/API 용어를 섞어 설명하는 스타일.
- 슬라이드 10: 실험 조건 표 스타일. 행/열이 많은 정보를 깔끔하게 보여주는 레이아웃.
- 슬라이드 11-13: 학습 결과, 그래프, 주행 GIF를 배치하는 결과 분석 슬라이드 스타일.
- 슬라이드 15: 마지막 `감사합니다` 슬라이드 스타일.

주의: 디자인만 참고하고, 중간발표의 텍스트를 그대로 반복하지 않는다. 최종발표 내용으로 재작성한다.

## 메인 프롬프트

```text
첨부한 PPTX는 강화학습개론 중간발표 자료입니다.
이 파일을 디자인 레퍼런스로 사용해서 "최종발표" PPT를 만들어 주세요.

중요한 지시:
- 새 디자인을 만들지 말고, 첨부 PPT의 디자인 양식을 유지해 주세요.
- 16:9 와이드 비율을 유지해 주세요.
- 흰 배경, 진한 회색 본문 텍스트, 파란색 강조색을 유지해 주세요.
- Noto Sans KR / 나눔스퀘어 계열 느낌의 한글 발표체를 사용해 주세요.
- 왼쪽 상단에 `1. 프로젝트 목적`, `2. 구현 구조`, `3. 실험 및 평가`처럼 섹션 번호와 섹션명을 반복해서 넣어 주세요.
- 표, 그래프, 흐름도, 구조도를 중심으로 학술 발표처럼 깔끔하게 구성해 주세요.
- 과한 그라디언트, 카드형 UI, 어두운 테마, 장식적인 아이콘 남발은 피해주세요.
- 내용은 최종발표용으로 더 명확하고 결과 중심으로 정리해 주세요.

특히 참고할 슬라이드:
- 1번 슬라이드: 제목 슬라이드 양식
- 2번 슬라이드: 목차 양식
- 5-9번 슬라이드: 구현 설명 양식
- 10번 슬라이드: 실험 조건 표 양식
- 11-13번 슬라이드: 그래프/GIF 결과 분석 양식
- 15번 슬라이드: 마무리 슬라이드 양식

발표 주제:
CARLA 시뮬레이터 기반 Lane Following 강화학습 프로젝트입니다.
전방 RGB 카메라 관측만으로 조향 steering을 제어하며, MDP 문제 정의와 강화학습 알고리즘 선택이 학습 성능 및 일반화 성능에 미치는 영향을 비교합니다.

핵심 구현:
- CARLA Simulator
- Gymnasium 환경 wrapper
- Stable-Baselines3 Agent
- PPO, DDPG, TD3, DQN, A2C
- Town11 학습
- seen / unseen weather / unseen route / unseen town 평가
- RGB1, RGB4, FOV 70/90/110, continuous/discrete steering 비교

먼저 최종발표용 15장 슬라이드를 만들어 주세요.
각 슬라이드는 제목, 핵심 메시지, 시각자료 영역, 발표자가 말할 포인트가 명확해야 합니다.
구현 구조, 학습 루틴, 평가 루틴은 텍스트만 나열하지 말고 도형과 화살표 중심의 시각 자료로 만들어 주세요.
```

## 슬라이드별 상세 지시

### 1. 제목

제목:
`CARLA 기반 Lane Following 강화학습`

부제:
`MDP 문제 정의와 강화학습 알고리즘 선택에 따른 학습 및 일반화 성능 비교`

하단:
`강화학습개론 최종발표 | 컴퓨터공학부 이지훈 · 최지욱 | 2026. 06. XX.`

디자인 참고:
중간발표 슬라이드 1의 중앙 배치와 큰 제목 스타일.

### 2. 목차

목차:

1. 프로젝트 목표
2. MDP 문제 정의
3. 구현 구조
4. 학습 루틴
5. 평가 루틴
6. 실험 설계
7. 결과 및 분석
8. 결론

디자인 참고:
중간발표 슬라이드 2의 목차 스타일.

### 3. 프로젝트 목표

핵심 메시지:
복잡한 full autonomous driving 대신 Lane Following Task로 범위를 제한하고, observation/action/reward/algorithm 선택이 성능에 주는 영향을 분석한다.

본문 포인트:
- 자율주행 전체 task는 너무 복잡하므로 lane following으로 문제를 제한.
- policy input은 전방 RGB camera image only.
- steering만 제어하고 throttle은 고정.
- 최종 목표는 단순 최고 성능이 아니라, MDP 정의와 알고리즘 선택의 영향 분석.

시각자료:
왼쪽은 연구 질문 3개, 오른쪽은 `Full Autonomous Driving -> Lane Following Task`로 범위를 좁히는 간단한 funnel diagram.

### 4. MDP / POMDP 문제 정의

핵심 메시지:
CARLA 내부 상태는 완전히 존재하지만, agent는 RGB 이미지만 받으므로 observation-based MDP 또는 POMDP에 가깝다.

표 내용:

| 항목 | 정의 |
|---|---|
| State | 차량 pose, velocity, map, route, weather 등 CARLA 내부 상태 |
| Observation | front RGB image, 84x84, RGB1 또는 RGB4 |
| Action | steering only, continuous [-0.5, 0.5] 또는 discrete 11-bin |
| Reward | lateral error, heading error, steering smoothness, terminal bonus/penalty |
| Termination | collision, lane departure, wrong heading, route completion, timeout, stuck |
| Transition | CARLA simulator dynamics |

디자인 참고:
중간발표 슬라이드 7의 Observation/Action/Reward 구성 방식.

### 5. 전체 구현 구조

이 슬라이드는 반드시 시각 자료 중심으로 만든다.

핵심 메시지:
CARLA를 Gymnasium 환경으로 감싸고, Stable-Baselines3 알고리즘이 표준 RL loop로 학습할 수 있게 구성했다.

도형 구조:

```text
CARLA Simulator
- World / Town11, Town12
- Vehicle / Sensor
- Physics / Weather
- Route Waypoints
        ↓
Gymnasium Env: CarlaLaneFollowingEnv
- reset()
- step(action)
- observation stacking
- reward / termination
- info logging
        ↓
Stable-Baselines3 Agent
- PPO
- DDPG / TD3
- DQN / A2C
        ↓
Outputs
- checkpoint
- tensorboard/log
- evaluation CSV
- graph / video
```

디자인:
중간발표 슬라이드 5의 `CARLA Simulator / Gymnasium Environment / Stable-Baselines3 Agent` 3분할 느낌을 유지하되, 더 구조도답게 화살표와 박스로 표현.

### 6. 환경 내부 동작 구조

핵심 메시지:
`CarlaLaneFollowingEnv`가 simulator state를 observation, reward, done, info로 변환하는 핵심 adapter다.

시각자료:
슬라이드 중앙에 큰 박스 `CarlaLaneFollowingEnv`.

왼쪽 입력:
- config.yaml
- route JSON
- spawn_config
- CARLA world

중앙 내부 모듈:
- `RouteManager`
- `CameraSensor`
- `CollisionSensor`
- `reward.py`
- `termination.py`

오른쪽 출력:
- observation: RGB image stack
- reward
- terminated/truncated
- info: lateral error, heading error, route completion, success

하단 작은 설명:
`Speed, waypoint, lateral error, heading error는 policy input으로 주지 않고 reward/termination/metric 계산에만 사용`

### 7. 학습 루틴

이 슬라이드는 발표자가 학습 과정을 한 번에 설명할 수 있도록 flowchart로 만든다.

핵심 메시지:
학습은 CARLA 서버 실행, Town 로드, train script 실행, SB3 learn loop, checkpoint 저장 순서로 진행된다.

도형 구조:

```text
1. CARLA Server 실행
   ./CarlaUE4.sh -quality-level=Low -RenderOffScreen
        ↓
2. Town11 load + hero anchor 유지
   scripts/load_town11.py
        ↓
3. Experiment config 선택
   configs/experiments/*.yaml
        ↓
4. Train script 실행
   train/train_ppo_continuous.py 등
        ↓
5. Env reset()
   vehicle/sensor spawn, weather/random route, first observation
        ↓
6. SB3 learn loop
   policy predicts action -> env.step(action)
        ↓
7. Callback / Checkpoint 저장
   results/checkpoints/.../checkpoint_XXXXX_steps.zip
        ↓
8. final.zip 저장
```

오른쪽 작은 박스:
학습 중 매 step:
`RGB observation -> policy -> steering -> CARLA tick -> route metrics -> reward/done/info`

디자인 참고:
중간발표 슬라이드 8-9의 학습 시작 과정/학습 loop 설명을 더 시각적으로 정리.

### 8. 평가 루틴

핵심 메시지:
평가는 학습과 같은 env를 사용하지만, deterministic policy로 여러 split을 반복 실행하고 CSV/그래프/영상으로 정리한다.

도형 구조:

```text
Trained model
- final.zip
- checkpoint_XXXXX_steps.zip
        +
Eval config
- eval_seen.yaml
- eval_unseen_weather.yaml
- eval_unseen_route.yaml
- eval_unseen_town.yaml
        ↓
eval/evaluate.py
        ↓
Deterministic episodes
- model.predict(obs, deterministic=True)
- env.step(action)
        ↓
Metrics
- total reward
- episode steps
- route completion
- success rate
- mean lateral error
- steering smoothness
- termination reason
        ↓
Artifacts
- evaluation.csv
- learning curve plot
- driving video/GIF
```

하단 메시지:
`학습 성능뿐 아니라 seen/unseen 조건에서 일반화 성능을 비교`

### 9. 실험 설계

핵심 메시지:
모든 조합을 무작정 늘리지 않고, observation/action/algorithm/generalization을 축으로 비교한다.

표 내용:

| 축 | 비교 조건 | 예시 config |
|---|---|---|
| Observation | RGB1, RGB4, RGB4 interval, FOV 70/90/110 | O1-O5 |
| Action Space | continuous steering, discrete 11-bin steering | O*, D* |
| Algorithm | PPO, DDPG, TD3, DQN, A2C | B0, C1-C3, D1-D3 |
| Evaluation Split | seen, unseen weather, unseen route, unseen town | eval_*.yaml |

디자인 참고:
중간발표 슬라이드 10의 실험 조건 표.

### 10. 학습 결과: Learning Curve

핵심 메시지:
reward와 episode length 변화로 학습 안정성 및 성능 개선 여부를 확인한다.

시각자료:
큰 그래프 영역 1개 또는 위아래 2개.

사용 가능한 파일이 있으면:
- `visualization/output/learning_curves_combined.png`
- `visualization/output/learning_curves_reward.png`
- `visualization/output/learning_curves_eplen.png`

그래프가 아직 없으면 placeholder:
`Learning curve plot placeholder: reward / episode length`

설명 박스:
- reward 상승 여부
- episode length 증가 여부
- 중간에 reward collapse가 있었는지
- entropy coefficient 조정 효과

### 11. 알고리즘 비교 결과

핵심 메시지:
같은 CARLA lane-following 환경에서도 알고리즘과 action space에 따라 안정성, smoothness, route completion이 달라진다.

표 또는 bar chart:

| Experiment | Algorithm | Action | Observation | Route Completion | Success Rate | Smoothness |
|---|---|---|---|---|---|---|
| O1 | PPO | continuous | RGB1 | TBD | TBD | TBD |
| C2 | TD3 | continuous | RGB4 | TBD | TBD | TBD |
| D1 | DQN | discrete | RGB4 | TBD | TBD | TBD |
| D2 | A2C | discrete | RGB4 | TBD | TBD | TBD |
| D3 | PPO | discrete | RGB4 | TBD | TBD | TBD |

결과 수치가 없으면 `TBD`로 두고, 나중에 교체 가능하게 표 형태를 유지.

### 12. Observation / Action Ablation

핵심 메시지:
RGB frame stack, FOV, continuous/discrete action이 학습 안정성과 주행 품질에 미치는 영향을 비교한다.

시각자료:
2x2 comparison matrix.

축:
- 가로: RGB1 vs RGB4
- 세로: continuous vs discrete

오른쪽 작은 비교:
- FOV 70 / 90 / 110

설명 포인트:
- RGB4는 시간 정보를 일부 제공하지만 입력 차원이 증가.
- continuous action은 세밀한 조향이 가능하지만 학습이 불안정할 수 있음.
- discrete 11-bin은 action space가 단순해지지만 조향이 계단식으로 변할 수 있음.

### 13. 일반화 평가

핵심 메시지:
학습 route/weather에서만 잘하는지, 새로운 조건에서도 lane following이 유지되는지 확인한다.

표 내용:

| Split | Town | Route | Weather | 목적 |
|---|---|---|---|---|
| Seen | Town11 | train route | train weather | 학습 조건 재현 |
| Unseen Weather | Town11 | train route | new weather | 날씨 일반화 |
| Unseen Route | Town11 | unseen route | train/new weather | 경로 일반화 |
| Unseen Town | Town12 | eval route | eval weather | map 일반화 |

시각자료:
왼쪽 표, 오른쪽에 `Seen -> Unseen Weather -> Unseen Route -> Unseen Town` 난이도가 올라가는 계단형 그림.

### 14. 정성 분석: 주행 영상/GIF

핵심 메시지:
정량 지표만으로 보이지 않는 lane departure, oscillation, recovery 여부를 주행 영상으로 확인한다.

시각자료:
큰 GIF 또는 영상 placeholder 2개.

왼쪽:
`Good case: lane center 유지, smooth steering`

오른쪽:
`Failure case: lane departure / wrong heading / oscillation`

디자인 참고:
중간발표 슬라이드 11의 학습 초반/후반 GIF 비교 방식.

### 15. 결론

핵심 메시지:
CARLA-Gymnasium-SB3 파이프라인을 구축했고, MDP 정의와 알고리즘 선택이 lane-following 성능에 주는 영향을 비교할 수 있는 실험 구조를 완성했다.

결론 3줄:
- RGB-only lane following을 위한 CARLA RL 환경을 구현.
- observation/action/reward/algorithm/eval split을 config 기반으로 비교 가능하게 구성.
- seen/unseen 평가를 통해 단순 학습 성능이 아니라 일반화 성능까지 확인.

하단:
`감사합니다`

디자인 참고:
중간발표 슬라이드 15의 간결한 마무리.

## Claude에게 추가로 줄 수 있는 보정 프롬프트

### 구현 구조가 너무 추상적일 때

```text
구현 구조 슬라이드가 너무 추상적입니다.
실제 코드 모듈명이 보이도록 다시 수정해 주세요.

반드시 포함:
- carla_env/env.py: CarlaLaneFollowingEnv
- carla_env/route_manager.py: RouteManager
- carla_env/reward.py
- carla_env/termination.py
- train/*.py
- eval/evaluate.py
- visualization/plot_learning_curves.py

단, 코드 파일명을 너무 많이 나열하지 말고, 구조도 안에 작은 라벨로 넣어 주세요.
```

### 디자인이 중간발표와 달라질 때

```text
디자인이 첨부한 중간발표 PPT와 너무 달라졌습니다.
새로운 스타일을 만들지 말고, 중간발표의 흰 배경, 파란 강조색, 섹션 번호, 표 스타일, 큰 그래프 배치 방식을 유지해 주세요.
특히 5-13번 슬라이드는 중간발표의 구현/평가 슬라이드와 같은 톤으로 다시 맞춰 주세요.
```

### 텍스트가 너무 많을 때

```text
각 슬라이드의 텍스트가 너무 많습니다.
발표자가 말로 설명할 수 있도록 본문은 3-5개 bullet 이하로 줄이고,
구현 구조/학습 루틴/평가 루틴은 텍스트 대신 도형과 화살표 중심으로 다시 구성해 주세요.
```

### 결과 수치가 아직 없을 때

```text
아직 최종 실험 수치가 확정되지 않았습니다.
결과 표와 그래프 영역은 placeholder로 만들고,
나중에 PowerPoint에서 수치를 교체하기 쉽게 표 형태와 그래프 placeholder를 유지해 주세요.
TBD라고 표시해 주세요.
```

