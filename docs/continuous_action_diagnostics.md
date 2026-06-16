# Continuous action diagnostics and safe ablations

이 문서는 continuous action space 실험에서 reward curve가 불안정하게 보일 때의 현재 가설과, 기존 학습 결과를 망치지 않고 조합을 검증하는 방법을 정리한다.

## Current interpretation

`visualization/output/learning_curves_reward.png`와 `learning_curves_eplen.png`를 함께 보면 continuous 실험은 전부 실패한 것이 아니다. `O1_PPO_rgb1_cont`는 300k 부근까지 높은 reward와 긴 episode length를 유지한다. 반면 `O4_PPO_rgb4_cont_fov70`, `O5_PPO_rgb4_cont_fov110`처럼 일부 continuous RGB4/FOV 조합은 특정 시점 이후 reward와 episode length가 동시에 급락한다.

이 패턴은 reward 함수 자체가 갑자기 바뀐 것보다는, policy가 더 빨리 `lane_departure` 종료 조건에 걸리는 쪽에 가깝다. 실제 로그에서도 붕괴 구간은 `reason=lane_departure`, `len=22` 전후, `lateral_error`가 약 1.08m 수준으로 반복된다.

관련 구현 위치:

- Continuous action은 `vehicle.max_steer` 기준 `[-0.5, 0.5]` Box로 정의되고, step에서 다시 clip된다: `carla_env/env.py`.
- Reward는 lateral, heading, steering smoothness, terminal term으로 계산된다: `carla_env/reward.py`.
- Lane departure는 `abs(lateral_error) > lane_departure_ratio * lane_width`로 판단된다: `carla_env/termination.py`.
- 기본 `lane_departure_ratio`는 `0.3`이다: `configs/env_default.yaml`.

따라서 1순위 가설은 다음과 같다.

```text
continuous PPO policy의 action distribution/std가 커지거나 mean이 치우침
-> 조향이 action boundary 근처로 자주 clip됨
-> lateral error가 빠르게 lane departure threshold를 넘음
-> episode length와 reward가 동시에 급락
```

다만 `O1_PPO_rgb1_cont`는 잘 학습되므로, "continuous action space 자체가 문제"라고 단정하지 않는다. 더 정확한 의심 대상은 continuous RGB4/FOV 설정, PPO action distribution, spawn schedule, 엄격한 lane departure threshold의 조합이다.

## Data sanity check

먼저 그림에 사용한 CSV와 completed run의 TensorBoard 이벤트가 같은 run인지 확인한다. 특히 stitched curve, backup run, resumed run이 섞이면 마지막 reward 값이 서로 달라질 수 있다.

확인할 것:

- `results/figures/learning_curves_full.csv`
- `results/completed/**/PPO_*/events.out.tfevents*`
- `results/completed/**/config.yaml`
- `results/completed/**/training_state.json`

이 단계가 끝나기 전에는 curve의 마지막 점만 보고 결론을 내리지 않는다.

## Safe ablation policy

기존 config와 completed/checkpoint 디렉터리는 수정하지 않는다. 모든 검증은 새 config와 새 output 파일로만 수행한다.

권장 위치:

```text
configs/ablations/
results/figures/ablations_continuous_eval.csv
results/checkpoints/continuous/<new_timestamp>/
```

`configs/ablations/` 아래의 config는 기존 실험 config를 include하고, 바꾸는 값만 override한다. `load_config()` 기준상 이 위치에서는 다음처럼 include한다.

```yaml
include: "experiments/O2_PPO_rgb4_cont.yaml"

experiment_id: "A1_O2_logstd_m2"

training:
  log_std_init: -2.0
```

다른 예시:

```yaml
include: "experiments/O2_PPO_rgb4_cont.yaml"

experiment_id: "A3_O2_maxsteer03"

vehicle:
  max_steer: 0.3
```

## Recommended experiment order

처음에는 한 번에 하나의 요소만 바꾼다. 이렇게 해야 원인이 exploration/std인지, steering range인지, spawn schedule인지 분리할 수 있다.

| ID | 변경점 | 목적 |
|----|--------|------|
| A0 | baseline resume only | resume 자체가 curve를 흔드는지 확인 |
| A1 | `training.log_std_init: -2.0` | 초기 action std 축소 |
| A2 | `training.ent_coef: 0.0` 또는 `0.001` | 과한 exploration 억제 |
| A3 | `vehicle.max_steer: 0.3` | steering boundary saturation 완화 |
| A4 | `env.anchor_switch_every: 10` | spawn schedule 변화 영향 확인 |
| A5 | `log_std_init: -2.0` + `max_steer: 0.3` | 가장 유력한 두 요인 조합 |
| Diagnostic only | `termination.lane_departure_ratio: 0.5` | termination이 너무 엄격한지 확인 |

`lane_departure_ratio` 변경은 최종 비교용보다는 진단용으로만 다룬다. task 정의 자체가 달라지기 때문이다.

## Short resume runs

전체 300k from-scratch 재학습보다, 붕괴 전후 checkpoint에서 10k-25k만 추가 학습하는 것이 안전하고 빠르다.

예시:

```bash
.venv/bin/python train/train_ppo_continuous.py \
  --config configs/ablations/A1_O2_logstd_m2.yaml \
  --resume results/completed/continuous/O2_PPO_rgb4_cont/checkpoint_220000_steps.zip \
  --extra-steps 25000
```

이 명령은 새 `results/checkpoints/continuous/<timestamp>/`를 만들므로 기존 completed run을 덮어쓰지 않는다.

## Evaluation protocol

평가 결과도 기존 CSV에 섞지 말고 ablation 전용 파일에 저장한다.

```bash
.venv/bin/python eval/evaluate.py \
  --model results/checkpoints/continuous/<NEW_RUN>/final.zip \
  --config configs/eval_seen.yaml \
  --episodes 5 \
  --algorithm PPO \
  --action-mode continuous \
  --experiment-id A1_O2_logstd_m2 \
  --output results/figures/ablations_continuous_eval.csv
```

가능하면 checkpoint 단위 평가도 병행한다.

```bash
.venv/bin/python eval/evaluate_checkpoints.py \
  --run-dir results/checkpoints/continuous/<NEW_RUN> \
  --algorithm PPO \
  --action-mode continuous \
  --episodes 3 \
  --output results/figures/ablations_continuous_checkpoints.csv
```

## Metrics to compare

Reward 하나만 보지 않는다. 이번 문제는 reward보다 episode length와 termination reason이 더 직접적인 신호다.

필수 비교 항목:

- `episode_length`
- `route_completion`
- `termination_reason`
- `lane_departure` / lane departure rate
- `mean_lateral_error`
- `max_lateral_error`
- `steering_smoothness`
- `mean_abs_steer`
- `mean_abs_steer_delta`

추가로 action saturation을 직접 확인하려면 평가 루프나 callback에 아래 값을 로깅한다.

```text
steer_mean
steer_std
mean_abs_steer
mean_abs_steer_delta
saturation_ratio = mean(abs(steer) > 0.49)
```

판단 기준:

- `log_std_init` 또는 `ent_coef` 조정으로 lane departure가 줄면 exploration/std 문제가 유력하다.
- `max_steer` 축소로 lane departure가 줄면 action boundary saturation 문제가 유력하다.
- `anchor_switch_every` 조정으로만 좋아지면 spawn schedule 또는 route 난이도 문제가 유력하다.
- `lane_departure_ratio`를 완화해야만 좋아지면 termination threshold가 현재 policy 학습 단계에 비해 너무 엄격한 것이다.
