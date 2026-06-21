# CARLA RL Lane Following

CARLA 0.9.14 기반 차선 추종 강화학습 프로젝트입니다. 이 저장소는 학습 코드, 환경 설정, 평가 split, route, 문서만 관리합니다. 모델 checkpoint, CSV, 이미지, 영상 같은 실험 산출물은 로컬 결과물로 취급하며 GitHub에는 올리지 않습니다.

이 README는 새 사용자가 같은 실험 구성을 따라 학습, 평가, 시각화, 녹화까지 진행할 수 있도록 정리한 학습 가이드입니다.

전체 흐름은 단순합니다. 먼저 CARLA 서버를 켠 뒤, `configs/experiments/` 아래의 실험 config 하나를 선택해 학습합니다. 학습이 끝난 모델은 평가와 녹화에서 공통으로 쓰기 위해 `results/completed/required_models/<model name>/` 아래로 모읍니다. 이후 같은 모델 목록을 대상으로 seen route, unseen weather, unseen route, unseen town 평가를 실행하고, 생성된 CSV에서 그래프와 heatmap을 만듭니다.

## Quick Start

처음 실행할 때는 CARLA 서버용 터미널과 Python 실행용 터미널을 분리해서 사용합니다. CARLA는 simulator server로 계속 켜두고, 학습/평가 스크립트는 Python 쪽 터미널에서 CARLA에 접속하는 방식입니다.

터미널 1에서 CARLA 서버를 실행합니다.

```bash
cd /path/to/CARLA_0.9.14
./CarlaUE4.sh -quality-level=Low -RenderOffScreen -carla-rpc-port=2000
```

터미널 2에서 Python 환경을 준비하고 CARLA 연결을 확인합니다.

```bash
cd /home/idp0/carla-rl-following
python3.8 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

python scripts/check_carla_connection.py --config configs/env_town11_train.yaml
```

학습 예시:

```bash
python train/train_ppo_continuous.py --config configs/experiments/O2_PPO_rgb4_cont.yaml
```

평가용 모델 폴더를 표준 위치로 모은 뒤 batch 평가를 실행합니다.

```bash
python scripts/collect_required_models.py --overwrite

python eval/evaluate_all_models.py \
  --output-dir results/evaluations/required_models_batch \
  --continue-on-error
```

## Requirements

- Ubuntu 20.04 또는 22.04
- Python 3.8 (`.python-version`: `3.8.18`)
- CARLA simulator 0.9.14
- CARLA Python API 0.9.14
- Stable-Baselines3 2.3.2
- Gymnasium 0.29.1
- PyTorch 2.2.2

CARLA 0.9.14 Python wheel은 Python 버전에 민감합니다. 다른 Python 버전을 사용할 때는 CARLA client/server 호환을 먼저 확인해야 합니다.

## Project Layout

이 프로젝트는 환경 구현, 실험 config, 학습 스크립트, 평가 스크립트를 분리해서 관리합니다. 실험을 새로 만들 때는 보통 환경 코드를 직접 수정하기보다 `configs/experiments/` 아래에 YAML을 추가하거나 기존 config를 include해서 일부 값만 바꿉니다.

```text
carla_env/
  env.py                 Gymnasium 환경, CARLA 연결, reset/step, sensor 관리
  route_manager.py       route waypoint, lateral/heading error, route completion 계산
  reward.py              step reward와 terminal reward 계산
  termination.py         success, lane departure, wrong heading, timeout, stuck 판정
  sensors.py             RGB camera, collision sensor
  config.py              YAML include 로더

configs/
  env_default.yaml       공통 환경, reward, termination, vehicle, camera 설정
  env_town11_train.yaml  Town11 학습 기본 설정
  eval_seen.yaml         Town11 seen route 평가
  eval_unseen_weather.yaml
  eval_unseen_route.yaml
  eval_unseen_town.yaml  Town12 평가
  experiments/           학습 실험별 설정
  eval_town12/           Town12 모델별 평가 설정

routes/
  town11_train_routes.json
  town11_unseen_routes.json
  town12_eval_routes.json

train/
  train_ppo_continuous.py
  train_ppo_discrete.py
  train_ddpg.py
  train_td3.py
  train_dqn.py
  train_a2c_discrete.py

eval/
  evaluate.py            단일 모델 평가
  evaluate_all_models.py 12개 required model의 split별 batch 평가
  evaluate_checkpoints.py
  plot_results.py        평가 CSV 기반 시각화

visualization/
  plot_learning_curves.py
  record_late.py
  record_required_model_videos.py
```

## CARLA Setup

CARLA 서버는 학습, 평가, 녹화 전에 먼저 켜져 있어야 합니다.

학습은 CARLA synchronous mode와 고정 tick 간격을 기준으로 진행됩니다. 서버가 중간에 멈추거나 port가 맞지 않으면 Python 스크립트가 timeout으로 종료될 수 있으므로, 학습을 시작하기 전에 connection check를 먼저 통과시키는 것을 권장합니다.

```bash
cd /path/to/CARLA_0.9.14
./CarlaUE4.sh -quality-level=Low -RenderOffScreen -carla-rpc-port=2000
```

연결 확인:

```bash
source .venv/bin/activate
python scripts/check_carla_connection.py --config configs/env_town11_train.yaml
```

Town11 타일 로딩과 spawn anchor를 확인할 때:

```bash
python scripts/load_town11.py --spawn 1480
```

Town12 평가는 CARLA AdditionalMaps가 설치되어 있어야 합니다.

## Training Workflow

학습의 기본 단위는 experiment config입니다. 각 config에는 observation frame stack, camera FOV, action mode, reward/termination override, 알고리즘 hyperparameter가 함께 들어 있습니다. 따라서 같은 알고리즘이라도 config가 다르면 별도 실험으로 봅니다.

1. CARLA 서버를 실행합니다.
2. `.venv`를 활성화합니다.
3. 사용할 실험 config를 고릅니다.
4. 알고리즘에 맞는 학습 스크립트를 실행합니다.
5. 학습 산출물은 `results/checkpoints/...` 또는 실험별 완료 디렉토리에 저장됩니다.
6. 평가/녹화 전에 required model을 `results/completed/required_models/<model name>/` 형태로 모읍니다.

대표 학습 명령:

```bash
source .venv/bin/activate

python train/train_ppo_continuous.py --config configs/experiments/O1_PPO_rgb1_cont.yaml
python train/train_ppo_continuous.py --config configs/experiments/O2_PPO_rgb4_cont.yaml
python train/train_ppo_continuous.py --config configs/experiments/O3_PPO_rgb4_cont_fov70.yaml
python train/train_ppo_continuous.py --config configs/experiments/O4_PPO_rgb4_cont_fov110.yaml
python train/train_ppo_continuous.py --config configs/experiments/C0_PPO_rgb1_cont.yaml
python train/train_ddpg.py           --config configs/experiments/C1_DDPG_rgb4_cont.yaml
python train/train_td3.py            --config configs/experiments/C2_TD3_rgb4_cont.yaml
python train/train_ppo_continuous.py --config configs/experiments/C3_PPO_rgb4_cont.yaml
python train/train_ppo_discrete.py   --config configs/experiments/D0_PPO_rgb1_disc11.yaml
python train/train_dqn.py            --config configs/experiments/D1_DQN_rgb4_disc11.yaml
python train/train_a2c_discrete.py   --config configs/experiments/D2_A2C_rgb4_disc11.yaml
python train/train_ppo_discrete.py   --config configs/experiments/D3_PPO_rgb4_disc11.yaml
```

PPO continuous 학습을 checkpoint에서 이어서 실행할 때:

```bash
python train/train_ppo_continuous.py \
  --config configs/experiments/O2_PPO_rgb4_cont.yaml \
  --resume results/completed/required_models/O2_PPO_rgb4_cont/checkpoint_220000_steps.zip \
  --extra-steps 80000
```

## Required Models

평가와 녹화는 날짜 기반 checkpoint 디렉토리를 직접 사용하지 않습니다. 아래 표의 `trained model folder`처럼 모델명과 같은 표준 폴더를 사용합니다.

학습 스크립트는 실행 시각 기반 폴더에 결과를 저장할 수 있습니다. 그대로 두면 평가 스크립트가 어떤 날짜 폴더가 최종 모델인지 알기 어렵기 때문에, required model은 모델명 기준의 폴더로 한 번 정리합니다. 이 표의 폴더명이 batch 평가, 영상 녹화, README 설명에서 모두 같은 기준입니다.

| model name | algorithm | action space | config | trained model folder |
| --- | --- | --- | --- | --- |
| `O1_PPO_rgb1_cont` | PPO | continuous | `configs/experiments/O1_PPO_rgb1_cont.yaml` | `results/completed/required_models/O1_PPO_rgb1_cont/` |
| `O2_PPO_rgb4_cont` | PPO | continuous | `configs/experiments/O2_PPO_rgb4_cont.yaml` | `results/completed/required_models/O2_PPO_rgb4_cont/` |
| `O3_PPO_rgb4_cont_fov70` | PPO | continuous | `configs/experiments/O3_PPO_rgb4_cont_fov70.yaml` | `results/completed/required_models/O3_PPO_rgb4_cont_fov70/` |
| `O4_PPO_rgb4_cont_fov110` | PPO | continuous | `configs/experiments/O4_PPO_rgb4_cont_fov110.yaml` | `results/completed/required_models/O4_PPO_rgb4_cont_fov110/` |
| `C0_PPO_rgb1_cont` | PPO | continuous | `configs/experiments/C0_PPO_rgb1_cont.yaml` | `results/completed/required_models/C0_PPO_rgb1_cont/` |
| `C1_DDPG_rgb4_cont` | DDPG | continuous | `configs/experiments/C1_DDPG_rgb4_cont.yaml` | `results/completed/required_models/C1_DDPG_rgb4_cont/` |
| `C2_TD3_rgb4_cont` | TD3 | continuous | `configs/experiments/C2_TD3_rgb4_cont.yaml` | `results/completed/required_models/C2_TD3_rgb4_cont/` |
| `C3_PPO_rgb4_cont` | PPO | continuous | `configs/experiments/C3_PPO_rgb4_cont.yaml` | `results/completed/required_models/C3_PPO_rgb4_cont/` |
| `D0_PPO_rgb1_disc11` | PPO | discrete | `configs/experiments/D0_PPO_rgb1_disc11.yaml` | `results/completed/required_models/D0_PPO_rgb1_disc11/` |
| `D1_DQN_rgb4_disc11` | DQN | discrete | `configs/experiments/D1_DQN_rgb4_disc11.yaml` | `results/completed/required_models/D1_DQN_rgb4_disc11/` |
| `D2_A2C_rgb4_disc11` | A2C | discrete | `configs/experiments/D2_A2C_rgb4_disc11.yaml` | `results/completed/required_models/D2_A2C_rgb4_disc11/` |
| `D3_PPO_rgb4_disc11` | PPO | discrete | `configs/experiments/D3_PPO_rgb4_disc11.yaml` | `results/completed/required_models/D3_PPO_rgb4_disc11/` |

로컬에 있는 학습 산출물을 표준 위치로 모으려면 다음 명령을 실행합니다.

```bash
python scripts/collect_required_models.py --overwrite
```

이 명령은 모델 zip/checkpoint를 중복 복사하지 않고 링크로 모으며, 각 폴더의 `config.yaml`은 해당 모델명으로 정규화합니다.

`O1/C0`, `O2/C3`처럼 같은 학습 산출물을 병용하는 모델도 표준 폴더에서는 서로 다른 모델명으로 유지합니다. 이렇게 해야 평가 CSV의 `model_id`와 그림/영상 파일명이 실험 표기와 일관되게 남습니다.

## Evaluation Guide

평가 split은 다음 네 가지입니다.

`seen`은 학습 route와 같은 Town11 route에서의 성능을 확인합니다. `unseen_weather`는 같은 route를 WetNoon 날씨로 바꿔 weather generalization을 확인합니다. `unseen_route`는 Town11 안에서 다른 route를 사용하고, `unseen_town`은 Town12 route를 사용해 town transfer를 확인합니다.

| split | config | route/weather |
| --- | --- | --- |
| `seen` | `configs/eval_seen.yaml` | Town11, `town11_train_1480`, `ClearNoon` |
| `unseen_weather` | `configs/eval_unseen_weather.yaml` | Town11, `town11_train_1480`, `WetNoon` |
| `unseen_route` | `configs/eval_unseen_route.yaml` | Town11, `town11_unseen_spawn_10` |
| `unseen_town` | `configs/eval_unseen_town.yaml` | Town12, `town12_eval_spawn_0`, `ClearNoon` |

12개 required model 전체 평가:

```bash
python eval/evaluate_all_models.py \
  --output-dir results/evaluations/required_models_batch \
  --continue-on-error
```

일부 split/model만 평가:

```bash
python eval/evaluate_all_models.py \
  --splits seen unseen_weather \
  --models O2_PPO_rgb4_cont D3_PPO_rgb4_disc11 \
  --continue-on-error
```

단일 모델 평가:

```bash
python eval/evaluate.py \
  --model results/completed/required_models/C2_TD3_rgb4_cont/final.zip \
  --config configs/eval_seen.yaml \
  --algorithm TD3 \
  --action-mode continuous \
  --experiment-id C2_TD3_rgb4_cont \
  --split seen \
  --episodes 5
```

평가 CSV 주요 컬럼:

```text
model_id, display_name, algorithm, action_space, split,
episode_steps, max_steps, route_completion, success,
termination_reason, mean_lateral_error, mean_heading_error,
mean_abs_steer, steering_smoothness, route_id, town, weather,
episode_time_sec, fps
```

평가 결과에서 `route_completion`은 실제 route 진행률이고, `episode_steps`와 `max_steps`는 episode가 얼마나 오래 유지됐는지 확인하는 데 사용합니다. `termination_reason`은 실패 원인을 직접 해석할 때 가장 먼저 보는 컬럼입니다.

## Visualization Guide

학습 curve는 실험 CSV에서 생성합니다.

그래프는 로컬 실험/평가 CSV에서만 생성합니다. 발표용으로 임의 조정된 CSV나 `visualization/output/` 아래 결과물을 다시 입력으로 쓰지 않도록 막아두었습니다. 최종 그림은 실험 로그와 평가 CSV에서 재현 가능한 값만 사용해야 합니다.

```bash
python visualization/plot_learning_curves.py \
  --input results/figures/learning_curves_full.csv \
  --save
```

기본값은 raw curve입니다. 이동 평균이 필요할 때만 `--smooth`를 명시합니다.

```bash
python visualization/plot_learning_curves.py \
  --input results/figures/learning_curves_full.csv \
  --smooth 15 \
  --save
```

평가 결과 heatmap:

```bash
python eval/plot_results.py \
  --input results/evaluations/required_models_batch/episodes_all.csv \
  --save \
  --out-dir results/figures
```

시각화 스크립트는 `visualization/output/**` 아래의 후처리 산출물이나 `edited`, `custom`, `manual`, `highlight`, `latest_a2c` 등이 포함된 CSV를 입력으로 받지 않도록 막아두었습니다.

## Recording Guide

12개 required model의 주행 영상을 녹화합니다.

녹화도 평가와 같은 required model 폴더와 evaluation config builder를 사용합니다. 따라서 영상은 평가 때와 같은 모델, 같은 split 환경을 기준으로 촬영됩니다. 기본값은 200k step에 가장 가까운 checkpoint를 고릅니다.

```bash
python visualization/record_required_model_videos.py \
  --checkpoint-step 200000 \
  --split seen \
  --output-dir results/videos/required_models_ckpt200k_seen
```

기본 동작:

- checkpoint는 `200000` step 근처를 고릅니다.
- 모델별로 한 episode를 녹화합니다.
- 이미 저장된 최종 mp4가 있으면 다시 녹화하지 않습니다.
- 60초를 넘기지 못하는 모델은 최대 시도 중 가장 긴 영상을 저장합니다.
- 영상, zip, 임시 녹화 파일은 Git에 올라가지 않습니다.

## Environment Details

기본 환경은 `configs/env_default.yaml`입니다.

대부분의 실험 config는 `env_town11_train.yaml`을 include하고 필요한 값만 override합니다. 공통 기본값은 이 섹션을 기준으로 보면 되고, 모델별 차이는 `configs/experiments/<model name>.yaml`에서 확인합니다.

| 항목 | 값 |
| --- | --- |
| CARLA town | `Town11` |
| weather | `ClearNoon` |
| synchronous mode | `true` |
| fixed delta | `0.1` |
| vehicle | `vehicle.tesla.model3` |
| fixed throttle | `0.35` |
| max steer | `0.5` |
| camera image | `84 x 84` |
| default FOV | `90` |
| default observation | RGB, `frame_stack: 1`, `frame_interval: 1` |
| action mode default | `continuous` |
| max episode steps default | `10000` |

학습에서 random spawn 사용 여부와 spawn 파일은 각 실험 config의 `route.spawn_config_file`을 따릅니다. `route.route_id`가 명시된 평가 config에서는 random spawn이 비활성화됩니다.

## Action And Observation

이 프로젝트의 조작은 steering만 학습하고 throttle은 config의 fixed throttle을 사용합니다. Continuous action은 steering 값을 직접 예측하고, discrete action은 11개 steering bin 중 하나를 선택합니다.

Continuous action:

```text
Box([-0.5], [0.5])
```

Discrete 11-bin action:

```text
[-0.5, -0.4, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
```

Observation은 RGB image frame stack입니다. 실험 config에서 `frame_stack`, `frame_interval`, `camera.fov`를 변경합니다.

## Reward And Termination

Reward는 `carla_env/reward.py` 기준입니다.

```text
lane_penalty    = -alpha_lateral * min(abs(lateral_error) / (lane_width / 2), 1)
heading_penalty = -beta_heading  * min(abs(heading_error) / heading_norm, 1)
smooth_penalty  = -gamma_smooth  * abs(current_steer - previous_steer)

step_reward = base_reward + lane_penalty + heading_penalty + smooth_penalty
terminal    = collision/wrong_heading: fail_penalty
              lane_departure: lane_departure_penalty
              success: success_bonus
```

주요 기본값:

| 항목 | 값 |
| --- | --- |
| `base_reward` | `1.0` |
| `alpha_lateral` | `1.0` |
| `beta_heading` | `0.5` |
| `gamma_smooth` | `1.0` |
| `fail_penalty` | `-10.0` |
| `lane_departure_penalty` | `-50.0` |
| `success_bonus` | `10.0` |

Termination은 `carla_env/termination.py` 기준입니다.

| 조건 | 기준 |
| --- | --- |
| lane departure | `abs(lateral_error) > lane_departure_ratio * lane_width` |
| default lane departure ratio | `0.3` |
| wrong heading | `abs(heading_error) > pi / 2` |
| success, training default | `route_completion >= 0.95` |
| success, evaluation configs | `route_completion >= 1.0` |
| timeout, training default | `10000` steps |
| timeout, evaluation configs | `5000` steps |
| stuck | `stationary_steps >= 80` |

## Artifact Policy

GitHub에는 코드, 설정, route, 문서만 올립니다. 다음 산출물은 `.gitignore`로 제외합니다.

- `results/**`
- `logs/`
- `visualization/output/**`
- `*.csv`, `*.png`, `*.jpg`, `*.gif`
- `*.mp4`, `*.avi`, `*.zip`
- `*.pt`, `*.pth`, `*.ckpt`, `*.pkl`, `*.npy`, `*.npz`

`results/checkpoints/.gitkeep`, `results/figures/.gitkeep`, `results/logs/.gitkeep`, `results/videos/.gitkeep`만 디렉토리 보존용으로 추적합니다.

## Troubleshooting

- CARLA server가 멈추면 학습/평가/녹화 스크립트에서 timeout이 발생할 수 있습니다.
- Town12 평가가 실패하면 AdditionalMaps 설치 여부를 먼저 확인합니다.
- 평가/녹화에서 모델 경로가 없다고 나오면 `python scripts/collect_required_models.py --overwrite`를 먼저 실행합니다.
- 실험 결과를 보고서나 발표에 사용할 때는 로컬 `results/` 산출물을 별도로 관리합니다.
