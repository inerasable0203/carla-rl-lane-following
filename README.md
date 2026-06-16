# CARLA RL Lane Following

CARLA 시뮬레이터 기반 단순 자율주행 강화학습 프로젝트.
MDP 문제 정의(observation, action space, reward)와 RL 알고리즘 선택이 학습 및 일반화 성능에 미치는 영향을 비교 분석한다.

상세 구현 명세: `carla_lane_following_rl_implementation_spec_final.md`

Continuous action space 학습 불안정성 진단과 안전한 ablation 방법:
`docs/continuous_action_diagnostics.md`

## 환경 요건

- Ubuntu 20.04 또는 22.04
- Python 3.10
- CARLA 0.9.14 (`Town11`, `Town12` 포함)
- Stable-Baselines3, Gymnasium, PyTorch

## 프로젝트 구조

```text
configs/
  env_default.yaml              기본 환경 설정 (보상, 종료 조건, 카메라 등)
  env_town11_train.yaml         Town11 학습용 환경 설정
  spawn_config.json             유효 spawn 목록 + hero anchor (generate_spawn_config.py 실행 후 생성)
  eval_seen.yaml                평가: seen condition
  eval_unseen_weather.yaml      평가: unseen weather
  eval_unseen_route.yaml        평가: unseen route
  eval_unseen_town.yaml         평가: unseen town (Town12)
  experiments/                  12개 실험별 config
    O1_PPO_rgb1_cont.yaml       PPO / rgb 1-frame / continuous
    O2_PPO_rgb4_cont.yaml       PPO / rgb 4-frame / continuous
    O3_PPO_rgb4int_cont.yaml    PPO / rgb 4-frame interval3 / continuous
    O4_PPO_rgb4_cont_fov70.yaml PPO / rgb 4-frame / fov70
    O5_PPO_rgb4_cont_fov110.yaml PPO / rgb 4-frame / fov110
    B0_DDPG_rgb1_cont.yaml      DDPG / rgb 1-frame / continuous
    C1_DDPG_rgb4_cont.yaml      DDPG / rgb 4-frame / continuous
    C2_TD3_rgb4_cont.yaml       TD3 / rgb 4-frame / continuous
    C3_PPO_rgb4_cont.yaml       PPO / rgb 4-frame / continuous
    D1_DQN_rgb4_disc11.yaml     DQN / rgb 4-frame / discrete 11-bin
    D2_A2C_rgb4_disc11.yaml     A2C / rgb 4-frame / discrete 11-bin
    D3_PPO_rgb4_disc11.yaml     PPO / rgb 4-frame / discrete 11-bin

carla_env/
  env.py                        메인 환경 (reset/step/close, frame stack, weather 랜덤화)
  route_manager.py              경로 waypoint 생성 및 completion 계산
  reward.py                     보상 함수
  termination.py                에피소드 종료 조건
  sensors.py                    RGB 카메라, 충돌 센서
  config.py                     YAML 로더 (include 상속 지원)

routes/                         경로 JSON (고정 route fallback용)
train/
  train_ppo_continuous.py       PPO continuous 학습
  train_ppo_discrete.py         PPO discrete 학습
  train_ddpg.py                 DDPG continuous 학습
  train_td3.py                  TD3 continuous 학습
  train_dqn.py                  DQN discrete 학습
  train_a2c_discrete.py         A2C discrete 학습
  callbacks.py                  학습 진행 출력 콜백
eval/
  evaluate.py                   단일 모델 평가 → CSV
  evaluate_checkpoints.py       체크포인트 전체 평가 → CSV
scripts/
  generate_spawn_config.py      유효 spawn 필터링 + hero anchor 산출 (CARLA 필요)
  load_town11.py                Town11 맵 로드 및 hero 차량 소환
  show_spawn_points.py          spawn point 지도 시각화
  scan_spawn_points.py          spawn point 범위 스캔
results/
  checkpoints/
    continuous/TIMESTAMP/       continuous 모델 체크포인트 + config.yaml
    discrete/TIMESTAMP/         discrete 모델 체크포인트 + config.yaml
  figures/                      평가 CSV
```

## 셋업

```bash
git clone <repo-url>
cd carla-rl-following

python3.10 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## 학습 실행 순서

### 1단계 — CARLA 서버 실행 (터미널 1)

```bash
./CarlaUE4.sh -quality-level=Low -RenderOffScreen
```

### 2단계 — Town11 맵 로드 (터미널 2)

```bash
source .venv/bin/activate
python scripts/load_town11.py
# "Ctrl+C 로 종료" 메시지 확인 후 그대로 유지
```

> hero 차량이 타일 스트리밍 앵커 역할을 하므로 학습 중 계속 실행 상태를 유지해야 한다.
> env가 reset 시 이 hero를 감지해 도로 100m 위로 올려 훈련 차량 경로와 충돌하지 않도록 처리한다.

### 3단계 — 학습 (터미널 3)

```bash
source .venv/bin/activate

# PPO continuous (baseline 권장)
python train/train_ppo_continuous.py --config configs/experiments/O1_PPO_rgb1_cont.yaml

# PPO discrete (11-bin)
python train/train_ppo_discrete.py --config configs/experiments/D3_PPO_rgb4_disc11.yaml

# DDPG / TD3
python train/train_ddpg.py --config configs/experiments/B0_DDPG_rgb1_cont.yaml
python train/train_td3.py  --config configs/experiments/C2_TD3_rgb4_cont.yaml

# DQN / A2C discrete
python train/train_dqn.py          --config configs/experiments/D1_DQN_rgb4_disc11.yaml
python train/train_a2c_discrete.py --config configs/experiments/D2_A2C_rgb4_disc11.yaml
```

결과는 `results/checkpoints/continuous(or discrete)/TIMESTAMP/`에 저장된다.

| 파일 | 내용 |
|------|------|
| `config.yaml` | 해당 실행의 전체 파라미터 스냅샷 |
| `checkpoint_XXXXX_steps.zip` | 주기적 체크포인트 |
| `final.zip` | 최종 모델 |

## 랜덤 Spawn 설정

학습 시 매 에피소드 다른 위치에서 시작하도록 `spawn_config.json`을 생성한다.  
**CARLA가 실행된 상태에서 한 번만** 실행하면 된다.

```bash
python scripts/generate_spawn_config.py \
    --reference-a 2773 --reference-b 1700 \
    --delta-s 0.1 --speed-mps 5.0 \
    --buffer-m 50 --hero-radius-m 3000 \
    --output configs/spawn_config.json
```

| 파라미터 | 설명 |
|----------|------|
| `--reference-a/b` | 에피소드 길이 기준 spawn 인덱스 (두 지점 거리 - buffer = episode_length_m) |
| `--buffer-m` | junction 진입 전 여유 거리 (기본 50m) |
| `--delta-s` | `env_default.yaml`의 `fixed_delta_seconds`와 일치시킬 것 |
| `--speed-mps` | 고정 스로틀 기준 예상 속도 (max_steps 계산용) |
| `--hero-radius-m` | hero 한 위치가 커버하는 타일 반경 (기본 3000m) |

생성 후 `configs/env_default.yaml`의 아래 줄을 확인한다 (기본 활성화 상태):

```yaml
route:
  spawn_config_file: "configs/spawn_config.json"
```

> **동작 방식**: `route_id`가 명시된 eval config에서는 `spawn_config`가 자동으로 무시된다.
> Town 불일치 시(예: Town12 평가)에도 random spawn이 비활성화된다.

## 평가

단일 모델 평가:

```bash
python eval/evaluate.py \
    --model results/checkpoints/continuous/TIMESTAMP/final \
    --config configs/eval_seen.yaml \
    --algorithm PPO \
    --action-mode continuous \
    --experiment-id O1_PPO_rgb1_cont \
    --split seen \
    --episodes 5
```

체크포인트 전체 학습 곡선 평가:

```bash
python eval/evaluate_checkpoints.py \
    --run-dir results/checkpoints/continuous/TIMESTAMP \
    --algorithm PPO \
    --episodes 3
```

평가 조건:

| 조건 | config |
|------|--------|
| Seen | `eval_seen.yaml` |
| Unseen weather | `eval_unseen_weather.yaml` |
| Unseen route | `eval_unseen_route.yaml` |
| Unseen town (Town12) | `eval_unseen_town.yaml` |

CSV 주요 컬럼: `episode_steps`, `route_completion`, `success`, `mean_lateral_error`, `steering_smoothness`, `route_id`, `observation_type`, `episode_time_sec`, `fps_or_iter_speed`

## 보상 함수

```
reward_lane    = -alpha_lateral × |lateral_error| / (lane_width / 2)   # 0 ~ -alpha
reward_heading = -beta_heading  × |heading_error| / (π/2)              # 0 ~ -beta
reward_smooth  = -gamma_smooth  × |steer - prev_steer|

step_reward = base_reward + reward_lane + reward_heading
total       = step_reward + reward_smooth + terminal
terminal    = 충돌/wrong_heading: -10, 차선이탈: -50, 성공: +10
```

주요 설정 (`configs/env_default.yaml`):

| 항목 | 값 |
|------|----|
| `base_reward` | 1.0 |
| `alpha_lateral` | 1.0 |
| `beta_heading` | 0.5 |
| `gamma_smooth` | 1.0 |
| `lane_departure_penalty` | -50.0 |
| `vehicle.fixed_throttle` | 0.35 |
| `vehicle.max_steer` | 0.5 |

## 에피소드 종료 조건

| 조건 | 기준 |
|------|------|
| 성공 | `route_completion` ≥ 0.95 |
| 차선 이탈 | `\|lateral_error\|` > 0.3 × lane_width |
| 잘못된 heading | `\|heading_error\|` > π/2 |
| 충돌 | collision sensor 감지 |
| timeout | `max_steps` 도달 (spawn_config 기준 2641 steps) |
| stuck | 80 step 이상 속도 < 0.1 m/s |

## Observation

- RGB 카메라 84×84, HWC 포맷
- `frame_stack`: 1~4 프레임 누적 (obs shape: `(84, 84, 3×k)`)
- `frame_interval`: 프레임 샘플링 간격 (O3 실험: interval=3)
- `fov`: 카메라 시야각 (70/90/110, O4·O5 실험)

## Discrete Action Space

11-bin 균일 간격 steering:

```
[-0.5, -0.4, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
```
