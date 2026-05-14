# CARLA 기반 단순 자율주행 강화학습 프로젝트 구현 명세서

## 0. 문서 목적

이 문서는 `단순 자율주행 강화학습의 MDP 문제 정의 및 강화학습 알고리즘에 따른 비교` 프로젝트를 실제 코드로 구현하기 위한 상세 명세서이다. 다른 구현 에이전트가 이 문서만 보고도 CARLA 환경 구성, MDP 정의, reward 계산, 학습 알고리즘 적용, 평가 실험, 결과 정리까지 진행할 수 있도록 작성한다.

본 프로젝트는 최신 복잡한 도심 자율주행 전체를 해결하는 것이 아니라, `Learning to Drive in a Day`의 단순 camera-based lane following 강화학습 접근을 CARLA 환경에서 재구성하고, 문제 정의와 알고리즘 선택이 학습 및 일반화 성능에 미치는 영향을 분석하는 것을 목표로 한다.

---

## 1. 프로젝트 핵심 요약

### 1.1 주제

**단순 자율주행 강화학습의 MDP 문제 정의 및 강화학습 알고리즘에 따른 비교**

### 1.2 핵심 목표

CARLA Town11의 왕복 2차선 도로에서, 전방 RGB 카메라 입력만으로 우측 차선 중앙을 따라가는 Lane Following 강화학습 환경을 구축한다. 이후 다음 요소를 비교한다.

1. Observation 구성
   - RGB single frame
   - RGB frame sequence
   - RGB interval frame sequence
   - Camera FOV 변화

2. Action space 구성
   - Continuous steering
   - Discrete steering bins
   - 3-command steering: left / straight / right

3. 강화학습 알고리즘
   - Continuous action: DDPG, TD3, SAC, PPO-continuous
   - Discrete action: DQN, A2C-discrete, PPO-discrete

4. 평가 환경
   - Seen condition
   - Unseen weather
   - Unseen route
   - Unseen town

### 1.3 구현상 가장 중요한 원칙

1. **Policy input은 전방 RGB 이미지로 제한한다.**
   - 차량 위치, heading, speed, 현재 steering, waypoint, lateral error는 policy input에 넣지 않는다.
   - 이 정보들은 reward 계산, termination 판단, 평가 metric, 로그 분석에만 사용한다.

2. **Throttle은 고정한다.**
   - Agent는 steering만 제어한다.
   - Speed reward는 사용하지 않는다.

3. **Reward는 모든 실험에서 동일하게 유지한다.**
   - target route waypoint 기반 lateral error
   - heading error
   - steering smoothness
   - failure penalty

4. **모든 조합을 완전 factorial로 학습하지 않는다.**
   - 실험량이 지나치게 많아지므로, baseline → observation 비교 → action/algorithm 비교 순서로 단계화한다.

5. **평가 조건은 일반화 요인을 하나씩 분리한다.**
   - Unseen weather는 route를 고정하고 weather만 변경한다.
   - Unseen route는 weather를 고정하고 route만 변경한다.
   - Unseen town은 Town12의 별도 2차선 route에서 평가한다.

---

## 2. 연구 배경 및 구현 방향

### 2.1 메인 레퍼런스

메인 레퍼런스는 `Learning to Drive in a Day`이다.

해당 논문은 단일 전방 monocular camera image를 중심으로 lane following을 강화학습으로 수행한 대표적인 연구이다. 실제 차량에서 DDPG를 사용했고, safety driver 개입 전까지의 이동 거리 또는 forward speed를 reward로 사용하였다.

### 2.2 원 논문과 본 프로젝트의 차이

| 항목 | Learning to Drive in a Day | 본 프로젝트 |
|---|---|---|
| 환경 | 실제 차량 중심 | CARLA 시뮬레이션 |
| Task | Lane following | 왕복 2차선 우측 차선 Lane Following |
| Observation | 전방 camera image + 일부 차량 상태값 | 전방 RGB image only |
| Action | steering + speed setpoint | steering only |
| Speed control | speed setpoint 출력 | throttle 고정 |
| Reward | forward speed / 개입 전 이동 거리 | target route 기준 lateral error + heading error |
| Algorithm | DDPG | DDPG baseline + 여러 RL 알고리즘 비교 |
| 평가 | 실차 가능성 및 representation 비교 중심 | seen/unseen weather/route/town 일반화 평가 |

### 2.3 Reward를 원 논문과 다르게 설계하는 이유

원 논문은 실제 차량에서 학습했기 때문에 차선 중심과의 정확한 ground-truth 오차를 reward로 사용하기 어렵다. 따라서 safety driver 개입 전까지의 이동 거리 또는 forward speed를 reward로 사용하였다.

본 프로젝트는 CARLA 시뮬레이션 기반이므로, 각 spawn point에 대해 target route waypoint list를 생성할 수 있다. 따라서 차선 중심과의 횡방향 오차와 heading 오차를 직접 계산할 수 있다. 또한 본 프로젝트는 throttle을 고정하고 steering만 제어하므로 speed reward는 agent가 직접 제어하는 행동과 연결성이 약하다. 따라서 reward는 speed가 아니라 lane following 품질을 직접 반영하도록 설계한다.

---

## 3. 구현 환경 가정

### 3.1 권장 소프트웨어

- OS: Ubuntu 20.04 또는 Ubuntu 22.04 권장
- CARLA: 0.9.14 또는 0.9.15 권장
  - Town11, Town12 사용 가능 여부를 반드시 확인할 것
  - Town12가 없으면 동일 버전의 AdditionalMaps 패키지 설치 필요
- Python: CARLA Python API와 호환되는 버전 사용
- RL library: Stable-Baselines3 권장
- Gym API: Gymnasium 또는 Gym wrapper 사용
- Deep learning backend: PyTorch

### 3.2 핵심 Python 패키지

예시:

```bash
pip install stable-baselines3
pip install gymnasium
pip install numpy opencv-python matplotlib pandas tensorboard
```

CARLA Python egg 또는 wheel은 사용하는 CARLA 버전에 맞게 설치해야 한다.

예시:

```bash
# 예시 경로. 실제 CARLA 설치 경로에 맞게 수정
export PYTHONPATH=$PYTHONPATH:/path/to/CARLA_0.9.14/PythonAPI/carla/dist/carla-0.9.14-py3.x-linux-x86_64.egg
export PYTHONPATH=$PYTHONPATH:/path/to/CARLA_0.9.14/PythonAPI/carla
```

---

## 4. 권장 프로젝트 디렉토리 구조

```text
carla_lane_following_rl/
├── README.md
├── requirements.txt
├── configs/
│   ├── env_town11_train.yaml
│   ├── eval_seen.yaml
│   ├── eval_unseen_weather.yaml
│   ├── eval_unseen_route.yaml
│   ├── eval_unseen_town.yaml
│   ├── alg_ddpg.yaml
│   ├── alg_td3.yaml
│   ├── alg_sac.yaml
│   ├── alg_ppo_cont.yaml
│   ├── alg_dqn.yaml
│   ├── alg_a2c_disc.yaml
│   └── obs_configs.yaml
├── src/
│   ├── envs/
│   │   ├── carla_lane_env.py
│   │   ├── carla_sync.py
│   │   ├── sensors.py
│   │   ├── route_manager.py
│   │   ├── reward.py
│   │   ├── termination.py
│   │   └── wrappers.py
│   ├── agents/
│   │   ├── make_agent.py
│   │   └── callbacks.py
│   ├── utils/
│   │   ├── geometry.py
│   │   ├── logging_utils.py
│   │   ├── seed.py
│   │   └── video.py
│   ├── train.py
│   ├── evaluate.py
│   └── plot_results.py
├── routes/
│   ├── town11_train_routes.json
│   ├── town11_unseen_routes.json
│   └── town12_eval_routes.json
├── logs/
├── results/
│   ├── csv/
│   ├── tensorboard/
│   ├── models/
│   ├── videos/
│   └── figures/
└── scripts/
    ├── run_carla.sh
    ├── train_baseline.sh
    ├── train_all_algorithms.sh
    └── evaluate_all.sh
```

---

## 5. CARLA 환경 구성

### 5.1 CARLA 실행

CARLA 서버는 별도 터미널에서 실행한다.

```bash
cd /path/to/CARLA_0.9.14
./CarlaUE4.sh -quality-level=Low
```

GPU 메모리나 렌더링 속도가 부족하면 다음 옵션을 고려한다.

```bash
./CarlaUE4.sh -quality-level=Low -RenderOffScreen
```

### 5.2 Synchronous mode 사용

강화학습 환경에서는 반드시 synchronous mode 사용을 권장한다. 카메라 센서와 world tick을 동기화하지 않으면 observation-action-reward 순서가 꼬일 수 있다.

환경 초기화 시:

```python
settings = world.get_settings()
settings.synchronous_mode = True
settings.fixed_delta_seconds = 0.05  # 20 Hz, 또는 0.1 for 10 Hz
world.apply_settings(settings)
```

권장 설정:

| 항목 | 값 |
|---|---|
| fixed_delta_seconds | 0.05 또는 0.1 |
| control frequency | 10 Hz 또는 20 Hz |
| camera sensor_tick | fixed_delta_seconds와 동일 |
| traffic | 기본 실험에서는 없음 |
| pedestrians | 기본 실험에서는 없음 |

학습 속도를 고려하면 10 Hz부터 시작하는 것을 추천한다.

---

## 6. Task 정의

### 6.1 Task 설명

왕복 2차선 도로에서 ego vehicle이 우측 차선의 중심을 따라 주행하는 Lane Following task이다.

### 6.2 포함하지 않는 요소

다음은 기본 실험에서 제외한다.

- 교차로 통과
- 신호등 인식
- 차선 변경
- 보행자 회피
- 주변 차량과의 상호작용
- overtaking
- navigation command

### 6.3 학습 및 평가 맵

| 목적 | 맵 |
|---|---|
| 학습 | Town11 |
| seen / unseen weather / unseen route 평가 | Town11 |
| unseen town 평가 | Town12 |

Town12는 차선이 명확하지 않은 구간이 있을 수 있으므로, 평가 route를 수동으로 선별해야 한다.

---

## 7. MDP / POMDP 문제 정의

엄밀히는 차량의 전체 상태를 알지 못하고 전방 RGB 이미지만 관측하므로 POMDP에 가깝다. 구현에서는 observation-based MDP approximation으로 다룬다.


a_t = π(o_t)

또는 frame sequence 사용 시:

a_t = π(o_{t-k+1:t})

### 7.1 True state S

CARLA 내부 state는 다음 정보를 포함한다고 볼 수 있다.

- ego vehicle position: x, y, z
- ego vehicle heading/yaw
- ego vehicle velocity
- previous steering
- map name
- weather
- target route waypoint list
- current closest route waypoint index
- collision state
- simulation time

중요: 이 정보는 policy input으로 사용하지 않는다.

### 7.2 Observation O

Policy가 받는 observation은 전방 RGB 카메라 이미지이다.

기본 형태:

```text
I_t ∈ R^{H × W × 3}
```

권장 해상도:

- 빠른 실험: 84 × 84 × 3
- 조금 더 시각 정보 유지: 128 × 128 × 3

Stable-Baselines3 사용 시 image observation은 `uint8`, 범위 `[0, 255]`를 유지하는 것을 권장한다.

#### Observation option

| 이름 | 정의 | 설명 |
|---|---|---|
| Obs-B0 | RGB 1-frame, default FOV | baseline |
| Obs-1 | RGB 4-frame stack, default FOV | 시간 정보 추가 |
| Obs-2 | RGB 4-frame interval stack, default FOV | 긴 시간 간격 정보 |
| Obs-3 | RGB 4-frame stack, narrow FOV | 좁은 시야각 |
| Obs-4 | RGB 4-frame stack, wide FOV | 넓은 시야각 |

예시:

```text
single frame: [I_t]
4-frame stack: [I_{t-3}, I_{t-2}, I_{t-1}, I_t]
4-frame interval stack: [I_{t-9}, I_{t-6}, I_{t-3}, I_t]
```

4-frame RGB stack의 channel 수는 12이다.

```text
shape = H × W × 12
```

구현 시 SB3의 `VecFrameStack`을 쓰거나, 환경 내부에서 frame buffer를 직접 구현할 수 있다. Interval frame stack은 일반 `VecFrameStack`으로 구현하기 어려우므로 환경 내부 buffer 구현을 권장한다.

### 7.3 Camera FOV

ROI crop을 하는 것이 아니라 카메라 blueprint의 FOV를 변경한다.

권장 후보:

| 설정 | FOV |
|---|---:|
| narrow | 70 |
| default | 90 |
| wide | 110 |

중요:

- camera location 고정
- camera pitch 고정
- image resolution 고정
- FOV만 변경

예시 camera transform:

```python
camera_transform = carla.Transform(
    carla.Location(x=1.5, z=2.0),
    carla.Rotation(pitch=-5.0)
)
```

FOV별 비교에서 camera pitch까지 바꾸면 결과 해석이 어려우므로 피한다.

### 7.4 Action A

Agent는 steering만 제어한다. Throttle은 고정한다.

#### Continuous action

```text
A_cont = Box(low=-0.5, high=0.5, shape=(1,))
```

CARLA control:

```python
control = carla.VehicleControl(
    throttle=fixed_throttle,
    steer=float(action[0]),
    brake=0.0
)
```

권장 fixed throttle:

```text
0.25 ~ 0.40 사이에서 환경별로 튜닝
```

처음에는 0.30 정도를 권장한다.

#### Discrete action: 5-bin steering

```text
A_disc_5 = {-0.5, -0.25, 0.0, 0.25, 0.5}
```

#### Discrete action: 3-command steering

```text
A_disc_3 = {-0.35, 0.0, 0.35}
```

3-command는 발표에서 언급한 Left/Straight/Right 설정이다. 단, 3개 action은 곡선 도로에서 너무 거칠 수 있으므로 5-bin을 기본 discrete setting으로 두고, 3-command는 추가 비교로 둔다.

### 7.5 Transition P

Transition은 CARLA simulator dynamics가 담당한다.

```text
s_{t+1} = f_CARLA(s_t, steering_t, fixed_throttle)
```

Model-free RL이므로 transition model을 학습하지 않는다.

### 7.6 Reward R

Reward는 target route waypoint 기반으로 계산한다. 모든 알고리즘과 observation/action 비교에서 동일하게 유지한다.

#### Target route waypoint list

각 spawn point마다 target route waypoint list를 생성한다.

```text
R = [w_0, w_1, ..., w_N]
```

각 waypoint는 다음을 가진다.

- x, y 위치
- yaw / heading
- lane_width
- road_id, lane_id 등 optional metadata

route 생성 방법:

1. 시작 spawn point를 CARLA map waypoint로 변환한다.
2. 해당 waypoint가 junction이 아닌지 확인한다.
3. `waypoint.next(step_distance)`를 반복 호출하여 route를 생성한다.
4. junction 진입 전까지 또는 지정 거리까지 waypoint list를 만든다.
5. route가 왕복 2차선 우측 차선 중심인지 수동 또는 script로 확인한다.

권장 step distance:

```text
1.0 m 또는 2.0 m
```

#### Closest waypoint 선택

단순히 모든 waypoint 중 최소 거리로 찾으면 차량이 뒤쪽 waypoint로 튈 수 있다. 구현 시 현재 index 주변 window만 검색하는 방식을 권장한다.

예시:

```python
search_start = max(prev_index - 5, 0)
search_end = min(prev_index + 30, len(route))
closest_index = argmin_distance(vehicle_xy, route[search_start:search_end])
```

초기 reset 직후에는 전체 route 또는 앞쪽 일정 구간에서 탐색한다.

#### Lateral error

단순 Euclidean distance가 아니라 target waypoint 기준 횡방향 오차를 사용한다.

```text
e_y = dot(vehicle_position - waypoint_position, waypoint_right_vector)
```

CARLA yaw를 radian으로 변환한 뒤:

```python
wp_yaw = radians(waypoint.transform.rotation.yaw)
right_vec = np.array([np.sin(wp_yaw), -np.cos(wp_yaw)])
diff = np.array([vehicle.x - wp.x, vehicle.y - wp.y])
lateral_error = np.dot(diff, right_vec)
```

절댓값이 작을수록 차선 중심에 가깝다.

#### Heading error

```text
e_psi = wrap(vehicle_yaw - waypoint_yaw)
```

`wrap`은 `[-pi, pi]` 범위로 정규화한다.

#### Steering smoothness

```text
steering_smoothness = abs(current_steer - previous_steer)
```

`previous_steer`는 policy input이 아니라 reward 계산 및 로그에만 사용한다.

#### Reward formula

기본 reward:

```text
r_t = 1.0
      - alpha * min(abs(e_y) / (lane_width / 2), 1.0)
      - beta  * min(abs(e_psi) / heading_norm, 1.0)
      - gamma_smooth * abs(delta_t - delta_{t-1})
```

권장 초기값:

```text
alpha = 1.0
beta = 0.5
gamma_smooth = 0.1
heading_norm = pi / 2
```

주의:

- speed reward는 넣지 않는다.
- throttle이 고정되어 있으므로 speed는 직접 제어 대상이 아니다.
- speed는 로그와 분석용으로만 기록한다.

#### Failure reward

```text
collision:       reward += -10, done=True
lane departure: reward += -10, done=True
wrong heading:  reward += -10, done=True
success:        reward += +10, done=True
```

### 7.7 Termination T

Episode 종료 조건은 다음과 같다.

| 조건 | 기준 | 처리 |
|---|---|---|
| Route completion | completion >= 95% | success |
| Lane departure | abs(e_y) > lane_width / 2 또는 0.6 * lane_width | fail |
| Collision | collision sensor event | fail |
| Wrong heading | abs(e_psi) > pi/2 | fail |
| Timeout | step >= max_steps | fail 또는 timeout |
| Stuck optional | 일정 시간 route index 증가 없음 | fail |

Lane departure threshold는 처음에는 약간 완화해도 된다.

권장:

```text
초기 학습: abs(e_y) > 0.6 * lane_width
엄격 평가: abs(e_y) > lane_width / 2
```

단, 학습과 평가 기준이 달라지면 결과 해석이 어려우므로 가능하면 동일 기준을 사용한다.

### 7.8 Discount factor gamma

권장:

```text
gamma = 0.99
```

빠른 반응 중심 실험에서는 0.95도 가능하지만, 모든 알고리즘에서 동일하게 맞춘다.

### 7.9 Initial state distribution rho_0

Training:

```text
Town11
Train Route A set
Train weather = ClearNoon 또는 기본 맑은 날씨
사전에 선정한 왕복 2차선 route의 spawn point pool
초기 차량 heading은 route heading과 정렬
```

Evaluation:

| 평가 조건 | Town | Route | Weather |
|---|---|---|---|
| Seen | Town11 | Train Route A | Train weather |
| Unseen weather | Town11 | Train Route A | New weather |
| Unseen route | Town11 | New Route B | Train weather |
| Unseen town | Town12 | New Route C | Train weather |

---

## 8. Route 구성 방법

### 8.1 Route set 구분

Route는 최소 3종류가 필요하다.

1. `Town11 Train Route A`
   - 학습에 사용
   - seen evaluation에도 사용

2. `Town11 Unseen Route B`
   - 학습에 사용하지 않는 Town11 내 다른 2차선 구간
   - unseen route 평가에 사용

3. `Town12 Eval Route C`
   - Town12 내 차선이 비교적 명확한 2차선 구간
   - unseen town 평가에 사용

### 8.2 Route 선정 기준

- junction 없음
- 왕복 2차선 도로
- 우측 차선 중심을 따라갈 수 있음
- 차선이 시각적으로 확인 가능
- 너무 복잡한 곡률은 초기에는 제외
- 충분한 길이 확보
  - 초기 학습: 50~100 m
  - 확장 학습: 100~300 m

### 8.3 랜덤 spawn point 주의

CARLA의 전체 spawn point를 무작위로 사용하지 말 것. 전체 spawn point에는 교차로, 다차선 도로, 차선이 불명확한 구간, 실험 목적과 맞지 않는 구간이 섞일 수 있다.

반드시 사전에 선정한 route/spawn pool에서만 랜덤 샘플링한다.

---

## 9. Sensor 구성

### 9.1 RGB camera

사용 센서:

```text
sensor.camera.rgb
```

권장 blueprint attributes:

```python
bp.set_attribute('image_size_x', str(width))
bp.set_attribute('image_size_y', str(height))
bp.set_attribute('fov', str(fov))
bp.set_attribute('sensor_tick', str(fixed_delta_seconds))
```

권장 image size:

```text
84 x 84 또는 128 x 128
```

CNN policy 학습 속도를 고려하면 처음에는 84 x 84 권장.

### 9.2 Collision sensor

사용 센서:

```text
sensor.other.collision
```

collision 발생 시 해당 episode terminate.

### 9.3 Lane invasion sensor

선택 사항이다. 본 프로젝트의 주된 lane departure 기준은 target route lateral error이므로 lane invasion sensor는 필수는 아니다. 사용한다면 evaluation log용으로만 권장한다.

---

## 10. Gymnasium Environment 인터페이스

`CarlaLaneFollowingEnv`는 Gymnasium Env와 유사한 인터페이스를 제공해야 한다.

### 10.1 생성자 예시

```python
class CarlaLaneFollowingEnv(gym.Env):
    def __init__(
        self,
        host='localhost',
        port=2000,
        town='Town11',
        route_file='routes/town11_train_routes.json',
        weather='ClearNoon',
        image_size=(84, 84),
        fov=90,
        frame_stack=1,
        frame_interval=1,
        action_mode='continuous',
        discrete_steers=(-0.5, -0.25, 0.0, 0.25, 0.5),
        fixed_throttle=0.30,
        max_steps=1000,
        seed=0,
        synchronous=True,
    ):
        ...
```

### 10.2 observation_space

Single RGB frame:

```python
self.observation_space = gym.spaces.Box(
    low=0,
    high=255,
    shape=(height, width, 3),
    dtype=np.uint8
)
```

4-frame RGB stack:

```python
shape=(height, width, 3 * frame_stack)
```

SB3 사용 시 필요하면 `VecTransposeImage` 또는 channel-first wrapper를 적용한다.

### 10.3 action_space

Continuous:

```python
self.action_space = gym.spaces.Box(
    low=np.array([-0.5], dtype=np.float32),
    high=np.array([0.5], dtype=np.float32),
    dtype=np.float32
)
```

Discrete:

```python
self.action_space = gym.spaces.Discrete(len(discrete_steers))
```

### 10.4 reset()

해야 할 일:

1. 기존 actor 정리
2. town과 weather 설정
3. route/spawn 선택
4. ego vehicle spawn
5. camera/collision sensor spawn
6. target route waypoint list load
7. frame buffer 초기화
8. synchronous tick으로 첫 image 확보
9. 초기 observation 반환

주의:

- reset 때 actor cleanup 누락 시 CARLA에 actor가 계속 쌓인다.
- sensor callback queue를 clear해야 이전 episode image가 섞이지 않는다.

### 10.5 step(action)

해야 할 일:

1. action을 steering 값으로 변환
2. fixed throttle과 steering을 vehicle control로 적용
3. world.tick()
4. camera image 수신
5. target route 기준 closest waypoint 계산
6. lateral error, heading error 계산
7. reward 계산
8. termination 조건 판단
9. info dict 구성
10. observation, reward, terminated, truncated, info 반환

`info`에 반드시 포함할 항목:

```python
info = {
    'lateral_error': float,
    'heading_error': float,
    'steer': float,
    'speed': float,
    'route_completion': float,
    'closest_wp_index': int,
    'collision': bool,
    'lane_departure': bool,
    'wrong_heading': bool,
    'success': bool,
    'timeout': bool,
    'reward_lane': float,
    'reward_heading': float,
    'reward_smooth': float,
    'episode_step': int,
}
```

---

## 11. 강화학습 알고리즘 적용

### 11.1 Baseline

Baseline은 `Learning to Drive in a Day`와 가장 가까운 설정으로 둔다.

| 항목 | 값 |
|---|---|
| Observation | RGB 1-frame, default FOV |
| Action | continuous steering |
| Algorithm | DDPG |
| Reward | waypoint dense reward |
| Town | Town11 |
| Route | Train Route A |
| Weather | Train weather |

### 11.2 Continuous action algorithms

대상:

- DDPG
- TD3
- SAC
- PPO-continuous

Action space:

```text
Box([-0.5], [0.5])
```

Observation:

- 알고리즘 비교에서는 `RGB 4-frame stack, default FOV`로 고정하는 것을 권장
- baseline 비교에서는 RGB single frame 사용

### 11.3 Discrete action algorithms

대상:

- DQN
- A2C-discrete
- PPO-discrete

Action space:

```text
Discrete(5) -> {-0.5, -0.25, 0.0, 0.25, 0.5}
```

추가 실험:

```text
Discrete(3) -> {-0.35, 0.0, 0.35}
```

### 11.4 PPO를 연결고리로 사용

PPO는 continuous와 discrete 모두 적용 가능하다.

따라서 action space 영향 분석은 다음 비교가 가장 명확하다.

```text
PPO-continuous vs PPO-discrete
```

---

## 12. 실험 설계

### 12.1 Stage 0: 환경 sanity check

학습 전에 반드시 확인한다.

1. CARLA world tick 정상 작동
2. camera image 정상 수신
3. action에 따라 차량 steering 정상 작동
4. target route waypoint와 차량 위치 시각화
5. lateral error가 차선 중심에서 0에 가까운지 확인
6. 차량이 차선을 벗어나면 lateral error가 증가하는지 확인
7. collision과 lane departure termination 작동 확인
8. random policy가 일정 시간 후 실패하는지 확인

가능하면 route, vehicle, closest waypoint를 bird-eye debug draw로 표시한다.

### 12.2 Stage 1: Baseline 구현

| 항목 | 설정 |
|---|---|
| Observation | RGB single frame |
| FOV | default 90 |
| Action | continuous steering |
| Algorithm | DDPG |
| Reward | waypoint dense reward |
| Evaluation | seen condition |

목표:

- 기본 pipeline 완성
- 학습 curve 기록
- evaluation metric 산출

### 12.3 Stage 2: Observation 비교

알고리즘과 action space를 고정한다.

권장:

```text
Algorithm: PPO-continuous 또는 DDPG
Action: continuous steering
Reward: 동일
```

비교:

| 이름 | 설정 |
|---|---|
| B0 | RGB 1-frame, default FOV |
| O1 | RGB 4-frame stack, default FOV |
| O2 | RGB 4-frame interval stack, default FOV |
| O3 | RGB 4-frame stack, narrow FOV |
| O4 | RGB 4-frame stack, wide FOV |

현실적으로 시간이 부족하면 아래 3개만 우선 수행:

1. RGB 1-frame default FOV
2. RGB 4-frame default FOV
3. RGB 4-frame wide FOV

### 12.4 Stage 3: Action space 및 알고리즘 비교

Observation을 고정한다.

권장 고정 observation:

```text
RGB 4-frame stack, default FOV
```

Continuous:

| Algorithm | Action |
|---|---|
| DDPG | continuous steering |
| TD3 | continuous steering |
| SAC | continuous steering |
| PPO | continuous steering |

Discrete:

| Algorithm | Action |
|---|---|
| DQN | 5-bin discrete steering |
| A2C | 5-bin discrete steering |
| PPO | 5-bin discrete steering |

시간이 부족할 경우 우선순위:

1. DDPG baseline
2. PPO-continuous
3. SAC 또는 TD3
4. DQN discrete
5. PPO-discrete
6. A2C, DDPG/TD3 추가

### 12.5 Stage 4: 평가

모든 학습된 model에 대해 동일한 평가 protocol을 적용한다.

평가 시:

- exploration noise 제거
- deterministic action 사용
- policy update 없음
- 각 condition당 N episode 실행
- N은 최소 5, 가능하면 10 이상

---

## 13. 평가 조건

### 13.1 평가 split

| 평가 조건 | Town | Route | Weather | 목적 |
|---|---|---|---|---|
| Seen | Town11 | Train Route A | Train weather | 학습 분포 내 성능 |
| Unseen weather | Town11 | Train Route A | New weather | 날씨 변화 강건성 |
| Unseen route | Town11 | New Route B | Train weather | 경로 변화 일반화 |
| Unseen town | Town12 | New Route C | Train weather | 맵 변화 일반화 |

중요:

- unseen weather에서 route를 바꾸지 말 것
- unseen route에서 weather를 바꾸지 말 것
- unseen town은 town 자체가 바뀌므로 route도 다르다

### 13.2 Weather 후보

Train weather:

```text
ClearNoon
```

Unseen weather 후보:

```text
WetNoon
SoftRainNoon
ClearSunset
CloudyNoon
```

처음에는 1~2개만 사용해도 된다.

### 13.3 Evaluation metrics

반드시 기록할 지표:

| 지표 | 설명 |
|---|---|
| total_reward | episode 누적 reward |
| success_rate | route completion 성공 비율 |
| route_completion | 전체 route 중 진행 비율 |
| mean_lateral_error | 평균 횡방향 오차 |
| max_lateral_error | 최대 횡방향 오차 |
| mean_heading_error | 평균 heading 오차 |
| lane_departure_rate | 차선 이탈 비율 |
| collision_rate | 충돌 비율 |
| timeout_rate | timeout 비율 |
| mean_episode_length | 평균 episode step/time |
| steering_smoothness | 평균 abs(delta_t - delta_{t-1}) |
| wall_clock_time | 학습 소요 시간 |
| steps_per_second | iteration 속도 |
| convergence_step | 일정 reward 도달까지 step 수 |

### 13.4 Result table 예시

```text
Model | Obs | Action | Algorithm | Eval Condition | Success Rate | Total Reward | Route Completion | Lateral Error | Collision Rate
```

---

## 14. 로그 및 시각화

### 14.1 학습 로그

TensorBoard에 다음을 기록한다.

- episode reward
- episode length
- success rate if available
- lateral error 평균
- heading error 평균
- lane departure count
- action 평균/분산
- training fps

### 14.2 CSV 로그

각 episode마다 다음을 CSV로 저장한다.

```text
experiment_id, seed, algorithm, obs_config, action_mode, route_id, weather, eval_condition,
episode_reward, success, route_completion, episode_steps, lateral_error_mean,
heading_error_mean, steering_smoothness, collision, lane_departure, timeout
```

### 14.3 그래프

최종 발표용 그래프:

1. 학습 곡선
   - x축: training steps
   - y축: rolling mean reward

2. 평가 성공률 bar plot
   - seen / unseen weather / unseen route / unseen town

3. 알고리즘별 route completion 비교

4. observation별 성능 비교

5. action space별 steering smoothness 비교

6. evaluation condition별 total reward 비교

### 14.4 영상 저장

각 대표 model에 대해 evaluation episode 영상을 저장한다.

권장 영상:

- baseline DDPG seen condition
- 개선 observation model seen condition
- best model unseen weather
- best model unseen route
- best model unseen town
- 실패 사례 1~2개

영상은 발표에서 매우 중요하다.

---

## 15. 구현상 주의사항

### 15.1 Waypoint reward 관련

CARLA의 `map.get_waypoint(vehicle_location)`만 사용하면 차량이 반대 차선으로 넘어갔을 때 반대 차선 waypoint를 기준으로 reward가 계산될 수 있다.

반드시 사전에 만든 `target route waypoint list`를 기준으로 lateral error와 heading error를 계산한다.

### 15.2 Speed와 steering 상태값

현재 speed와 current steering은 policy input에 넣지 않는다.

사용 가능:

- reward의 steering smoothness 계산
- evaluation metric
- log 분석

사용 금지:

- observation vector에 speed 추가
- observation vector에 previous steering 추가
- waypoint/lateral error를 policy input으로 추가

### 15.3 FOV와 ROI 구분

본 프로젝트에서 비교하는 것은 crop ROI가 아니라 camera FOV이다.

하지 말 것:

```text
이미 촬영한 image를 하단만 crop해서 ROI로 사용
```

할 것:

```text
camera blueprint의 fov attribute 변경
```

### 15.4 Town12 large map 주의

Town12는 Large Map이므로 actor spawn 및 rendering이 느릴 수 있다. hero vehicle role name을 설정하는 것이 도움이 될 수 있다.

```python
vehicle_bp.set_attribute('role_name', 'hero')
```

Town12 평가 route는 반드시 사전에 수동 확인한다.

### 15.5 Synchronous sensor queue

sensor callback에서 queue를 사용한다.

```python
image_queue = queue.Queue()
camera.listen(lambda image: image_queue.put(image))
```

step마다:

```python
world.tick()
image = image_queue.get(timeout=2.0)
```

이전 episode image가 섞이지 않도록 reset 시 queue를 clear한다.

### 15.6 Actor cleanup

reset 또는 close 시 반드시 모든 actor를 destroy한다.

대상:

- ego vehicle
- camera sensor
- collision sensor
- optional lane invasion sensor

### 15.7 Action sign 확인

CARLA의 steer sign은 구현 전에 반드시 확인한다.

일반적으로:

```text
negative steer: left
positive steer: right
```

하지만 카메라 방향, 차량 진행 방향, route 방향에 따라 화면에서의 해석이 헷갈릴 수 있으므로 manual test를 수행한다.

### 15.8 Off-policy 알고리즘과 image input

DDPG, TD3, SAC는 image input에서 replay buffer 메모리 사용량이 클 수 있다.

대응:

- image size를 84x84로 시작
- buffer_size를 너무 크게 잡지 않음
- 가능하면 GPU 사용
- frame stack 사용 시 channel 수가 늘어남에 주의

### 15.9 학습 안정성

DDPG는 불안정할 수 있다. baseline으로는 의미가 있지만, 실제 성능 비교에서는 PPO 또는 SAC가 더 안정적으로 나올 가능성이 있다.

따라서 구현 우선순위는 다음을 권장한다.

1. 환경 완성
2. PPO-continuous로 학습 sanity check
3. DDPG baseline 구현
4. SAC/TD3 추가
5. DQN discrete 추가
6. A2C/PPO-discrete 추가

---

## 16. Config 예시

### 16.1 Environment config

```yaml
carla:
  host: localhost
  port: 2000
  town: Town11
  synchronous: true
  fixed_delta_seconds: 0.1

vehicle:
  blueprint_filter: vehicle.tesla.model3
  role_name: hero
  fixed_throttle: 0.30
  max_steer: 0.5

camera:
  width: 84
  height: 84
  fov: 90
  x: 1.5
  z: 2.0
  pitch: -5.0

observation:
  type: rgb
  frame_stack: 1
  frame_interval: 1

route:
  route_file: routes/town11_train_routes.json
  step_distance: 1.0

reward:
  alpha_lateral: 1.0
  beta_heading: 0.5
  gamma_smooth: 0.1
  fail_penalty: -10.0
  success_bonus: 10.0
  heading_norm: 1.57079632679

termination:
  lane_departure_ratio: 0.5
  max_heading_error: 1.57079632679
  max_steps: 1000
  success_completion: 0.95

training:
  seed: 0
```

### 16.2 Algorithm config example: PPO continuous

```yaml
algorithm: PPO
policy: CnnPolicy
total_timesteps: 200000
learning_rate: 0.0003
n_steps: 1024
batch_size: 64
gamma: 0.99
gaE_lambda: 0.95
clip_range: 0.2
ent_coef: 0.01
verbose: 1
```

### 16.3 Algorithm config example: DQN discrete

```yaml
algorithm: DQN
policy: CnnPolicy
total_timesteps: 200000
learning_rate: 0.0001
buffer_size: 50000
learning_starts: 5000
batch_size: 32
gamma: 0.99
target_update_interval: 1000
exploration_fraction: 0.2
exploration_final_eps: 0.05
verbose: 1
```

---

## 17. 구현 파일별 상세 역할

### 17.1 `carla_lane_env.py`

역할:

- Gymnasium Env 본체
- reset / step / close 구현
- CARLA client, world, actor 관리
- observation/action/reward/termination 통합

### 17.2 `route_manager.py`

역할:

- route file load/save
- spawn point 선택
- target route waypoint list 생성
- closest waypoint index 계산
- route completion 계산

필수 함수:

```python
load_routes(path)
select_route(seed=None)
generate_waypoints(start_wp, length_m, step_m)
find_closest_waypoint(vehicle_location, prev_index=None)
compute_route_completion(index)
```

### 17.3 `reward.py`

역할:

- lateral error 계산
- heading error 계산
- steering smoothness 계산
- reward component 계산

필수 함수:

```python
compute_lateral_error(vehicle_tf, target_wp)
compute_heading_error(vehicle_tf, target_wp)
compute_reward(errors, steer, prev_steer, config)
```

### 17.4 `termination.py`

역할:

- success/failure/timeout 판단

필수 함수:

```python
check_termination(info, config)
```

### 17.5 `sensors.py`

역할:

- RGB camera 생성
- collision sensor 생성
- image queue 관리
- image preprocessing

### 17.6 `train.py`

역할:

- config load
- env 생성
- SB3 model 생성
- callback/logging 설정
- 학습 실행
- model 저장

예시 CLI:

```bash
python -m src.train \
  --env_config configs/env_town11_train.yaml \
  --alg_config configs/alg_ppo_cont.yaml \
  --experiment_name ppo_cont_rgb4_default
```

### 17.7 `evaluate.py`

역할:

- saved model load
- eval config별 환경 생성
- deterministic rollout
- metric 저장
- optional video 저장

예시 CLI:

```bash
python -m src.evaluate \
  --model_path results/models/ppo_cont_rgb4_default.zip \
  --eval_config configs/eval_unseen_weather.yaml \
  --num_episodes 10 \
  --save_video
```

---

## 18. Acceptance Criteria

구현 완료 기준은 다음과 같다.

### 18.1 환경 레벨

- CARLA Town11에서 reset/step이 안정적으로 작동한다.
- 전방 RGB image가 정상적으로 observation으로 반환된다.
- continuous/discrete action 모두 차량 steering에 반영된다.
- target route waypoint 기준 lateral error와 heading error가 정상 계산된다.
- lane departure/collision/timeout/route completion termination이 작동한다.

### 18.2 학습 레벨

- 최소 1개 continuous 알고리즘이 학습을 수행하고 model을 저장한다.
- 최소 1개 discrete 알고리즘이 학습을 수행하고 model을 저장한다.
- TensorBoard 또는 CSV로 training reward curve가 저장된다.

### 18.3 평가 레벨

- seen condition 평가가 가능하다.
- unseen weather 평가가 가능하다.
- unseen route 평가가 가능하다.
- unseen town 평가가 가능하다.
- 결과가 CSV table로 저장된다.

### 18.4 발표 자료 레벨

- 학습 곡선 그래프 1개 이상
- 알고리즘별 평가 표 1개 이상
- seen/unseen 성능 비교 그래프 1개 이상
- 성공/실패 주행 영상 1개 이상

---

## 19. 실험 우선순위

시간이 부족할 경우 다음 순서로 진행한다.

### 최소 구현

1. Town11 lane following env
2. RGB single frame observation
3. continuous steering
4. PPO-continuous 또는 DDPG 1개 학습
5. seen/unseen weather 평가

### 기본 완성

1. DDPG baseline
2. PPO-continuous
3. DQN discrete
4. RGB 1-frame vs RGB 4-frame 비교
5. seen / unseen weather / unseen route 평가

### 목표 완성

1. DDPG, TD3, SAC, PPO-continuous
2. DQN, A2C, PPO-discrete
3. FOV 비교
4. interval frame 비교
5. Town12 unseen town 평가
6. 결과 그래프 및 영상 정리

---

## 20. 최종 구현자가 반드시 지켜야 할 요약

1. Policy input에는 RGB image만 넣는다.
2. speed, current steering, waypoint, lateral error, heading error는 policy input으로 넣지 않는다.
3. throttle은 고정한다.
4. reward에는 speed term을 넣지 않는다.
5. reward는 target route waypoint 기준 lateral error, heading error, steering smoothness로 구성한다.
6. lane departure는 target route 기준 lateral error로 판단한다.
7. CARLA `get_waypoint()`의 nearest lane 기준 reward를 그대로 쓰지 않는다.
8. Town11에서 학습하고 Town12에서 unseen town 평가한다.
9. unseen weather와 unseen route는 서로 섞지 않는다.
10. 모든 조합을 다 학습하지 말고 조건을 고정해서 단계적으로 비교한다.
11. DDPG는 원 논문과 가까운 baseline이지만, 학습 안정성 sanity check는 PPO-continuous로 먼저 해도 된다.
12. 결과는 total reward만 보지 말고 success rate, route completion, lane departure, lateral error도 함께 평가한다.

---

## 21. 최종 보고/발표에서 강조할 구현 의도

본 프로젝트는 Lane Following이 강화학습으로만 해결 가능한 문제라고 주장하지 않는다. Lane Following은 classical controller로도 해결 가능한 단순 task이다. 하지만 바로 그 단순함 때문에 강화학습의 MDP 정의, observation 구성, action space, 알고리즘 선택이 성능에 미치는 영향을 통제된 환경에서 분석하기 적합하다.

따라서 구현자는 성능만 높이는 것보다, 각 실험 조건을 명확히 분리하고 로그와 평가 지표를 잘 남기는 것을 우선해야 한다. 이 프로젝트의 핵심 결과는 `어떤 알고리즘이 무조건 최고인가`가 아니라, `단순 image-based lane following RL에서 어떤 문제 정의가 어떤 학습 특성과 일반화 성능을 보이는가`이다.
