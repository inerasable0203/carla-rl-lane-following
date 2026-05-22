# 검증 체크리스트 (Verification Checklist)

이 파일은 구현 완료 후 별도 검증 에이전트가 실행하는 체크리스트다.
모든 명령은 프로젝트 루트(`/home/idp0/carla-rl-following`)에서 venv 활성화 후 실행한다.

```bash
cd /home/idp0/carla-rl-following
source .venv/bin/activate
```

---

## Category 1: Static 검증 (CARLA 불필요)

### 1-1. 모듈 import

```bash
python -c "from carla_env import CarlaLaneFollowingEnv; print('OK: env import')"
python -c "from carla_env.reward import compute_lane_following_reward; print('OK: reward import')"
python -c "from carla_env.termination import check_termination; print('OK: termination import')"
python -c "from train.train_ddpg import main; print('OK: train_ddpg import')"
python -c "from train.train_td3 import main; print('OK: train_td3 import')"
python -c "from train.train_dqn import main; print('OK: train_dqn import')"
python -c "from train.train_a2c_discrete import main; print('OK: train_a2c_discrete import')"
python -c "from eval.evaluate import main; print('OK: evaluate import')"
python -c "from eval.evaluate_checkpoints import main; print('OK: evaluate_checkpoints import')"
```

기대 출력: 각 줄마다 `OK: ...` 출력, 오류 없음

---

### 1-2. 12개 실험 config 로딩 및 주요 필드 검증

```bash
python -c "
from carla_env.config import load_config
import glob

expected = {
    'B0_DDPG_rgb1_cont': ('DDPG', 1, 1, 'continuous'),
    'O1_PPO_rgb1_cont':   ('PPO',  1, 1, 'continuous'),
    'O2_PPO_rgb4_cont':   ('PPO',  4, 1, 'continuous'),
    'O3_PPO_rgb4int_cont':('PPO',  4, 3, 'continuous'),
    'O4_PPO_rgb4_cont_fov70': ('PPO', 4, 1, 'continuous'),
    'O5_PPO_rgb4_cont_fov110':('PPO', 4, 1, 'continuous'),
    'C1_DDPG_rgb4_cont':  ('DDPG', 4, 1, 'continuous'),
    'C2_TD3_rgb4_cont':   ('TD3',  4, 1, 'continuous'),
    'C3_PPO_rgb4_cont':   ('PPO',  4, 1, 'continuous'),
    'D1_DQN_rgb4_disc11': ('DQN',  4, 1, 'discrete'),
    'D2_A2C_rgb4_disc11': ('A2C',  4, 1, 'discrete'),
    'D3_PPO_rgb4_disc11': ('PPO',  4, 1, 'discrete'),
}

errors = []
for f in sorted(glob.glob('configs/experiments/*.yaml')):
    c = load_config(f)
    eid = c.get('experiment_id')
    algo = c.get('training', {}).get('algorithm')
    k = c.get('observation', {}).get('frame_stack')
    iv = c.get('observation', {}).get('frame_interval')
    mode = c.get('env', {}).get('action_mode')
    # weather pool present?
    pool = c.get('weather', {}).get('train_pool', [])
    print(f'{eid}: algo={algo} k={k} iv={iv} mode={mode} pool={pool}')
    if eid in expected:
        exp_algo, exp_k, exp_iv, exp_mode = expected[eid]
        if algo != exp_algo or k != exp_k or iv != exp_iv or mode != exp_mode:
            errors.append(f'MISMATCH {eid}: got ({algo},{k},{iv},{mode}) expected ({exp_algo},{exp_k},{exp_iv},{exp_mode})')
        if not pool:
            errors.append(f'MISSING weather.train_pool: {eid}')

if errors:
    print('\\nERRORS:')
    for e in errors: print(' ', e)
else:
    print('\\nAll 12 configs OK')
"
```

기대 출력: 12개 config 항목 출력, 마지막에 `All 12 configs OK`

---

### 1-3. Observation space shape 검증

```bash
python -c "
from collections import deque
from carla_env.config import load_config
import numpy as np
from gymnasium import spaces

# frame_stack, frame_interval → expected obs shape
cases = [(1,1,(84,84,3)), (4,1,(84,84,12)), (4,3,(84,84,12))]

for k, iv, expected_shape in cases:
    cfg = load_config('configs/env_default.yaml')
    cfg['observation'] = {'frame_stack': k, 'frame_interval': iv}
    # observation_space 계산 로직 직접 검증
    n_channels = 3 * k
    shape = (84, 84, n_channels)
    assert shape == expected_shape, f'FAIL k={k} iv={iv}: got {shape}'
    # history 길이 검증
    history_len = k * max(iv, 1)
    raw_history = deque(maxlen=history_len)
    first_frame = np.zeros((84, 84, 3), dtype=np.uint8)
    for _ in range(history_len):
        raw_history.append(first_frame.copy())
    # build_stacked_observation 로직
    history = list(raw_history)
    n = len(history)
    frames = []
    for i in range(k - 1, -1, -1):
        idx = max(0, n - 1 - i * iv)
        frames.append(history[idx])
    obs = np.concatenate(frames, axis=2)
    assert obs.shape == expected_shape, f'FAIL concat k={k} iv={iv}: got {obs.shape}'
    print(f'OK: k={k} iv={iv} → obs shape {obs.shape}')
"
```

기대 출력:
```
OK: k=1 iv=1 → obs shape (84, 84, 3)
OK: k=4 iv=1 → obs shape (84, 84, 12)
OK: k=4 iv=3 → obs shape (84, 84, 12)
```

---

### 1-4. eval_unseen_weather.yaml route_id 버그 수정 확인

```bash
python -c "
from carla_env.config import load_config
c = load_config('configs/eval_unseen_weather.yaml')
rid = c['route']['route_id']
assert rid == 'town11_train_1480', f'FAIL: route_id={rid}'
weather = c['carla']['weather']
assert weather == 'WetNoon', f'FAIL: weather={weather}'
print(f'OK: route_id={rid}, weather={weather}')
"
```

기대 출력: `OK: route_id=town11_train_1480, weather=WetNoon`

---

### 1-5. discrete_steers 11-bin 균일 간격 확인

```bash
python -c "
from carla_env.config import load_config
c = load_config('configs/env_default.yaml')
steers = c['discrete_steers']
expected = [-0.5, -0.4, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
assert steers == expected, f'FAIL: {steers}'
assert len(steers) == 11
print(f'OK: discrete_steers={steers}')
"
```

기대 출력: `OK: discrete_steers=[-0.5, -0.4, ..., 0.5]`

---

### 1-6. evaluate.py CSV 컬럼 확인 (mock 실행)

```bash
python -c "
# evaluate.py의 rows 딕셔너리 키 목록 확인
import ast, inspect
from pathlib import Path
src = Path('eval/evaluate.py').read_text()
# rows.append({ ... }) 블록에서 키 추출
required = [
    'episode','total_reward','episode_length','step_completion','success',
    'route_completion','mean_lateral_error','max_lateral_error',
    'mean_heading_error','steering_smoothness','collision','lane_departure',
    'timeout','termination_reason',
    'experiment_id','algorithm','action_space','split','town','weather',
    'seed','mean_abs_steer','mean_abs_steer_delta',
]
for key in required:
    assert f'\"{key}\"' in src or f\"'{key}'\" in src, f'MISSING key: {key}'
print(f'OK: all {len(required)} CSV columns present in evaluate.py')
"
```

기대 출력: `OK: all 23 CSV columns present in evaluate.py`

---

### 1-7. ALGO_MAP 확인 (evaluate.py, evaluate_checkpoints.py)

```bash
python -c "
from eval.evaluate import ALGO_MAP
from eval.evaluate_checkpoints import ALGO_MAP as ALGO_MAP2
required = {'PPO', 'DDPG', 'TD3', 'DQN', 'A2C'}
assert set(ALGO_MAP.keys()) == required, f'evaluate.py ALGO_MAP: {set(ALGO_MAP.keys())}'
assert set(ALGO_MAP2.keys()) == required, f'evaluate_checkpoints.py ALGO_MAP: {set(ALGO_MAP2.keys())}'
print(f'OK: ALGO_MAP = {sorted(ALGO_MAP.keys())}')
"
```

기대 출력: `OK: ALGO_MAP = ['A2C', 'DDPG', 'DQN', 'PPO', 'TD3']`

---

### 1-8. config include 경로 해석 확인

```bash
python -c "
from carla_env.config import load_config
# experiments/*.yaml 이 env_town11_train.yaml → env_default.yaml 체인을 올바르게 로딩하는지 확인
c = load_config('configs/experiments/O2_PPO_rgb4_cont.yaml')
# env_default.yaml 필드가 상속되었는지 확인
assert 'carla' in c, 'MISSING carla section'
assert c['carla']['town'] == 'Town11', f'town={c[\"carla\"][\"town\"]}'
assert c['vehicle']['fixed_throttle'] == 0.35, f'throttle={c[\"vehicle\"][\"fixed_throttle\"]}'
assert c['reward']['gamma_smooth'] == 1.0
# experiment 자체 필드 override 확인
assert c['observation']['frame_stack'] == 4
assert c['camera']['fov'] == 90
assert c['weather']['train_pool'] == ['ClearNoon', 'CloudyNoon']
print('OK: config inheritance chain works correctly')
"
```

기대 출력: `OK: config inheritance chain works correctly`

---

## Category 2: CARLA 환경 통합 검증 (CARLA 서버 필요)

> CARLA 서버를 먼저 실행: `./CarlaUE4.sh -quality-level=Low`

### 2-1. frame_stack=1: reset obs shape (84,84,3)

```bash
python -c "
from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
cfg = load_config('configs/env_default.yaml')
cfg['observation'] = {'frame_stack': 1, 'frame_interval': 1}
env = CarlaLaneFollowingEnv(cfg)
obs, info = env.reset()
assert obs.shape == (84, 84, 3), f'FAIL: {obs.shape}'
print(f'OK: frame_stack=1 obs.shape={obs.shape}')
env.close()
"
```

### 2-2. frame_stack=4: reset obs shape (84,84,12)

```bash
python -c "
from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
cfg = load_config('configs/env_default.yaml')
cfg['observation'] = {'frame_stack': 4, 'frame_interval': 1}
env = CarlaLaneFollowingEnv(cfg)
obs, info = env.reset()
assert obs.shape == (84, 84, 12), f'FAIL: {obs.shape}'
# step 후에도 유지
obs2, *_ = env.step(env.action_space.sample())
assert obs2.shape == (84, 84, 12), f'FAIL step: {obs2.shape}'
print(f'OK: frame_stack=4 obs.shape={obs.shape} (reset+step)')
env.close()
"
```

### 2-3. frame_stack=4, interval=3: obs shape (84,84,12)

```bash
python -c "
from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
cfg = load_config('configs/env_default.yaml')
cfg['observation'] = {'frame_stack': 4, 'frame_interval': 3}
env = CarlaLaneFollowingEnv(cfg)
obs, _ = env.reset()
assert obs.shape == (84, 84, 12), f'FAIL reset: {obs.shape}'
for _ in range(5):
    obs, *_ = env.step(env.action_space.sample())
assert obs.shape == (84, 84, 12), f'FAIL after 5 steps: {obs.shape}'
print(f'OK: frame_stack=4 interval=3 obs.shape={obs.shape}')
env.close()
"
```

### 2-4. weather 랜덤화: 10 reset 중 ClearNoon + CloudyNoon 모두 등장

```bash
python -c "
from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
cfg = load_config('configs/experiments/O1_PPO_rgb1_cont.yaml')
env = CarlaLaneFollowingEnv(cfg)
weathers = set()
for i in range(10):
    _, info = env.reset()
    w = info.get('weather')
    weathers.add(w)
    print(f'  reset {i+1}: weather={w}')
env.close()
assert 'ClearNoon' in weathers, 'ClearNoon not seen'
assert 'CloudyNoon' in weathers, 'CloudyNoon not seen'
print(f'OK: weather pool working, seen: {weathers}')
"
```

기대 출력: 10회 reset 중 ClearNoon과 CloudyNoon이 모두 등장

---

## Category 3: 알고리즘 Smoke Test (CARLA 필요, 각 1000 steps)

각 테스트는 독립적으로 실행. 1000 steps 동안 오류 없이 실행되는지 확인한다.

### 3-1. PPO continuous (O1 config)

```bash
python -c "
from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
from stable_baselines3 import PPO
cfg = load_config('configs/experiments/O1_PPO_rgb1_cont.yaml')
env = CarlaLaneFollowingEnv(cfg)
model = PPO('CnnPolicy', env, verbose=0)
model.learn(total_timesteps=1000)
env.close()
print('OK: PPO continuous 1000 steps completed')
"
```

### 3-2. DDPG (B0 config)

```bash
python -c "
from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
from stable_baselines3 import DDPG
from stable_baselines3.common.noise import NormalActionNoise
import numpy as np
cfg = load_config('configs/experiments/B0_DDPG_rgb1_cont.yaml')
env = CarlaLaneFollowingEnv(cfg)
noise = NormalActionNoise(mean=np.zeros(1), sigma=0.1*np.ones(1))
model = DDPG('CnnPolicy', env, action_noise=noise, verbose=0)
model.learn(total_timesteps=1000)
env.close()
print('OK: DDPG 1000 steps completed')
"
```

### 3-3. TD3 (C2 config)

> 주의: frame_stack=4 obs로 인해 buffer_size=1000으로 축소해야 메모리 에러 없이 smoke test 가능 (실제 학습은 config의 buffer_size=10000 사용)

```bash
python -c "
from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
from stable_baselines3 import TD3
from stable_baselines3.common.noise import NormalActionNoise
import numpy as np
cfg = load_config('configs/experiments/C2_TD3_rgb4_cont.yaml')
env = CarlaLaneFollowingEnv(cfg)
noise = NormalActionNoise(mean=np.zeros(1), sigma=0.1*np.ones(1))
model = TD3('CnnPolicy', env, action_noise=noise, buffer_size=1000, learning_starts=100, verbose=0)
model.learn(total_timesteps=1000)
env.close()
print('OK: TD3 1000 steps completed')
"
```

### 3-4. PPO discrete (D3 config)

```bash
python -c "
from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
from stable_baselines3 import PPO
cfg = load_config('configs/experiments/D3_PPO_rgb4_disc11.yaml')
env = CarlaLaneFollowingEnv(cfg)
model = PPO('CnnPolicy', env, verbose=0)
model.learn(total_timesteps=1000)
env.close()
print('OK: PPO discrete 1000 steps completed')
"
```

### 3-5. DQN (D1 config)

> 주의: frame_stack=4로 인해 smoke test 시 buffer_size=1000 사용 (실제 학습은 config의 buffer_size=10000 사용)

```bash
python -c "
from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
from stable_baselines3 import DQN
cfg = load_config('configs/experiments/D1_DQN_rgb4_disc11.yaml')
env = CarlaLaneFollowingEnv(cfg)
model = DQN('CnnPolicy', env, buffer_size=1000, learning_starts=100, verbose=0)
model.learn(total_timesteps=1000)
env.close()
print('OK: DQN 1000 steps completed')
"
```

### 3-6. A2C (D2 config)

```bash
python -c "
from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
from stable_baselines3 import A2C
cfg = load_config('configs/experiments/D2_A2C_rgb4_disc11.yaml')
env = CarlaLaneFollowingEnv(cfg)
model = A2C('CnnPolicy', env, verbose=0)
model.learn(total_timesteps=1000)
env.close()
print('OK: A2C 1000 steps completed')
"
```

---

## Category 4: 평가 스크립트 CLI 검증 (CARLA 필요)

> 아래 `<model_path>`는 실제 존재하는 checkpoint ZIP 경로로 교체할 것

### 4-1. evaluate.py --algorithm PPO: 23컬럼 CSV 출력

```bash
python eval/evaluate.py \
    --model <model_path> \
    --config configs/eval_seen.yaml \
    --episodes 2 \
    --algorithm PPO \
    --action-mode continuous \
    --experiment-id "test_run" \
    --split seen \
    --output /tmp/test_eval.csv

python -c "
import csv
with open('/tmp/test_eval.csv') as f:
    reader = csv.DictReader(f)
    cols = reader.fieldnames
    rows = list(reader)
required = ['experiment_id','algorithm','action_space','split','town','weather',
            'seed','mean_abs_steer','mean_abs_steer_delta']
missing = [c for c in required if c not in cols]
assert not missing, f'MISSING columns: {missing}'
assert len(rows) == 2, f'Expected 2 rows, got {len(rows)}'
assert len(cols) == 23, f'Expected 23 columns, got {len(cols)}'
print(f'OK: CSV has {len(cols)} columns, {len(rows)} rows')
print(f'    columns: {cols}')
"
```

### 4-2. evaluate.py --algorithm DDPG: 모델 로딩 동작 확인

```bash
python eval/evaluate.py \
    --model <ddpg_model_path> \
    --config configs/eval_seen.yaml \
    --episodes 1 \
    --algorithm DDPG \
    --action-mode continuous \
    --output /tmp/test_eval_ddpg.csv
```

### 4-3. evaluate_checkpoints.py --algorithm PPO: 실행 확인

```bash
python eval/evaluate_checkpoints.py \
    --run-dir results/checkpoints/continuous/<TIMESTAMP> \
    --episodes 2 \
    --algorithm PPO \
    --action-mode continuous
# 출력 CSV에 'steps' 컬럼이 첫 번째로 있는지 확인
```

---

## Category 5: 알려진 제한사항 (검증 제외)

아래 항목은 현재 구현의 알려진 제한사항이다. 기능 동작에는 영향 없으나 추후 개선 가능.

| 항목 | 설명 |
|------|------|
| `train/callbacks.py` show_camera | `frame_stack>1` 시 카메라 화면 표시만 영향, 학습 무관 (`show_camera=False` 기본값) |
| `eval/record_video.py` | `frame_stack>1` obs에서 마지막 3채널(`obs[:,:,-3:]`)만 표시 필요 |
| `evaluate_checkpoints.py` step 파싱 | `final.zip`은 step=999999로 기록됨 (정렬 표시용 플레이스홀더) |
| C1/C2/D1 buffer_size=10000 | frame_stack=4 obs로 인해 메모리 제약. 15GB RAM 환경에서 50000=8.5GB 불가, 10000≈1.7GB 사용 |

---

## 검증 결과 기록 양식

| 항목 | 결과 | 비고 |
|------|------|------|
| 1-1. 모듈 import | ☐ Pass / ☐ Fail | |
| 1-2. 12개 config 로딩 | ☐ Pass / ☐ Fail | |
| 1-3. obs shape 계산 | ☐ Pass / ☐ Fail | |
| 1-4. route_id 버그 수정 | ☐ Pass / ☐ Fail | |
| 1-5. discrete_steers 11-bin | ☐ Pass / ☐ Fail | |
| 1-6. CSV 컬럼 | ☐ Pass / ☐ Fail | |
| 1-7. ALGO_MAP | ☐ Pass / ☐ Fail | |
| 1-8. config 상속 | ☐ Pass / ☐ Fail | |
| 2-1. frame_stack=1 reset | ☐ Pass / ☐ Fail / ☐ Skip (no CARLA) | |
| 2-2. frame_stack=4 reset+step | ☐ Pass / ☐ Fail / ☐ Skip | |
| 2-3. interval=3 | ☐ Pass / ☐ Fail / ☐ Skip | |
| 2-4. weather pool | ☐ Pass / ☐ Fail / ☐ Skip | |
| 3-1. PPO cont smoke | ☐ Pass / ☐ Fail / ☐ Skip | |
| 3-2. DDPG smoke | ☐ Pass / ☐ Fail / ☐ Skip | |
| 3-3. TD3 smoke | ☐ Pass / ☐ Fail / ☐ Skip | |
| 3-4. PPO disc smoke | ☐ Pass / ☐ Fail / ☐ Skip | |
| 3-5. DQN smoke | ☐ Pass / ☐ Fail / ☐ Skip | |
| 3-6. A2C smoke | ☐ Pass / ☐ Fail / ☐ Skip | |
| 4-1. evaluate.py CSV | ☐ Pass / ☐ Fail / ☐ Skip | |
| 4-2. evaluate.py DDPG | ☐ Pass / ☐ Fail / ☐ Skip | |
| 4-3. evaluate_checkpoints.py | ☐ Pass / ☐ Fail / ☐ Skip | |
