# CARLA Lane Following RL 프로젝트 구현 명세서

## 0. 문서 목적

이 문서는 `단순 자율주행 강화학습의 MDP 문제 정의 및 강화학습 알고리즘에 따른 비교` 프로젝트를 실제 코드로 구현하기 위한 상세 명세서이다.

이 프로젝트는 `Learning to Drive in a Day`를 메인 레퍼런스로 삼는다. 원 논문은 단일 전방 카메라 기반 lane following에 DDPG를 적용하여 단순 자율주행 강화학습의 가능성을 보였다. 본 프로젝트는 이를 CARLA 시뮬레이션 환경에서 재구성하되, 다음 항목을 체계적으로 비교한다.

- Observation 정의: RGB single frame, RGB frame stack, interval frame stack, camera FOV
- Action space 정의: continuous steering, discrete steering
- 강화학습 알고리즘: continuous는 DDPG / TD3 / PPO, discrete는 DQN / A2C / PPO
- 평가 환경: seen weather, unseen weather, unseen route, unseen town
- 평가 지표: success rate, total reward, route completion, lane departure, lateral error, heading error, steering smoothness, 학습/수렴 속도

이 문서는 다른 구현 에이전트가 바로 코드를 작성할 수 있도록 환경 구조, route sampling, reset/step 로직, reward/termination, weather 설정, 실험 ID, config 예시, 평가 로그 포맷까지 구체적으로 정의한다.

---

## 1. 프로젝트 핵심 요약

### 1.1 Task

왕복 2차선 도로에서 ego vehicle이 우측 차선 중앙을 따라 주행하는 단순 Lane Following task이다.

포함하지 않는 요소:

- 교차로 통과
- 신호등 판단
- 차선 변경
- 보행자/차량 회피
- 경로 계획
- throttle/speed 제어

### 1.2 기본 환경

| 항목 | 설정 |
|---|---|
| Simulator | CARLA |
| Train town | Town11 |
| Unseen town eval | Town12 |
| 주행 task | 우측 차선 중앙 lane following |
| 입력 | 전방 RGB camera image |
| policy input에 포함하지 않는 것 | speed, current steering, vehicle pose, waypoint, lateral error, heading error |
| action | steering only |
| throttle | fixed |
| reward | target route waypoint 기준 dense lane following reward |
| train weather | ClearNoon-like + CloudyNoon-like random pool |
| unseen weather eval | WetNoon / SoftRainNoon / ClearSunset 등 |
| continuous algorithms | DDPG, TD3, PPO |
| discrete algorithms | DQN, A2C, PPO |

---

## 2. 레퍼런스 논문과 본 프로젝트의 차이

### 2.1 메인 레퍼런스

메인 레퍼런스는 `Learning to Drive in a Day`이다.

원 논문의 핵심 설정:

- Task: 단순 lane following
- Observation: monocular camera image 중심, 일부 차량 상태값 사용
- Action: steering angle + speed setpoint
- Algorithm: DDPG
- Reward: safety driver가 개입하기 전까지의 주행 거리 또는 forward speed
- Termination: safety driver intervention, traffic infraction, 속도 제한 초과 등

### 2.2 본 프로젝트에서 달라지는 점

본 프로젝트는 원 논문의 전체 MDP를 그대로 재현하지 않는다. 핵심 아이디어인 `camera-based lane following + RL`을 CARLA 환경에서 재구성한다.

차이점:

| 요소 | 원 논문 | 본 프로젝트 |
|---|---|---|
| 환경 | 실제 차량 중심 | CARLA 시뮬레이션 |
| 입력 | monocular image + 일부 차량 상태 | RGB camera image만 policy input으로 사용 |
| action | steering + speed setpoint | steering only |
| throttle/speed | speed setpoint 출력 | throttle fixed |
| reward | forward speed / 개입 전 이동 거리 | target route 기준 lateral error + heading error |
| algorithm | DDPG | DDPG, TD3, PPO, DQN, A2C |
| evaluation | 가능성 검증, representation ablation 중심 | seen/unseen weather/route/town 일반화 평가 |

### 2.3 reward를 바꾼 이유

원 논문은 실제 차량 환경에서 차선 중심 ground-truth를 직접 사용할 수 없고, lane following에 특화된 hand-crafted reward를 피하기 위해 safety driver 개입 전까지의 주행 거리 또는 forward speed를 reward로 사용했다.

본 프로젝트는 CARLA 시뮬레이션 기반이므로 각 spawn point에 대해 target route waypoint list를 생성할 수 있다. 또한 throttle은 고정하고 steering만 제어하므로 speed reward는 agent가 직접 제어하는 행동과 연결성이 약하다.

따라서 본 프로젝트에서는 speed reward를 사용하지 않고, Lane Following task의 목적을 직접 반영하는 reward를 사용한다.

- target lane center와 차량 간 lateral error
- target lane heading과 차량 heading 간 heading error
- steering 변화량
- lane departure / collision 등 실패 penalty

---

## 3. MDP / POMDP 문제 정의

이 문제는 엄밀히는 POMDP이다. CARLA 내부 state에는 차량 위치, heading, 속도, waypoint, 지도, 날씨 등이 포함되지만, policy는 전방 RGB camera image만 관측한다.

구현에서는 observation-based MDP approximation으로 정의한다.

\[
\mathcal{M} = (\mathcal{S}, \mathcal{O}, \mathcal{A}, P, R, \gamma, \rho_0, \mathcal{T})
\]

### 3.1 True state \(S\)

CARLA 내부 true state는 다음을 포함한다.

- ego vehicle 위치: \(x_t, y_t, z_t\)
- ego vehicle heading/yaw: \(\psi_t\)
- ego vehicle speed: \(v_t\)
- 이전 steering: \(\delta_{t-1}\)
- CARLA world state
- map/town
- weather
- target route waypoint list
- 현재 route index
- collision/lane status

단, true state는 policy input으로 사용하지 않는다.

### 3.2 Observation \(O\)

정책이 실제로 관측하는 정보는 전방 RGB camera image이다.

#### Baseline observation

```text
o_t = I_t
I_t ∈ R^{H × W × 3}
```

예시 해상도:

```text
84×84×3 또는 128×128×3
```

초기 구현에서는 84×84 또는 128×128 중 하나로 고정한다. GPU/메모리 여유가 부족하면 84×84를 우선한다.

#### Frame stack observation

```text
o_t = [I_{t-k+1}, ..., I_t]
```

4-frame RGB stack이면:

```text
o_t ∈ R^{H × W × 12}
```

#### Interval frame stack

연속 프레임이 아니라 일정 간격을 둔 프레임을 사용한다.

예시:

```text
o_t = [I_{t-9}, I_{t-6}, I_{t-3}, I_t]
```

CARLA step rate가 10Hz라면 약 0.3초 간격의 4-frame stack이 된다.

#### Policy input에서 제외할 정보

다음 정보는 policy observation에 넣지 않는다.

- 현재 speed
- 현재 steering
- 이전 steering
- vehicle pose
- waypoint
- lateral error
- heading error
- lane width

다만 speed와 steering은 로그, reward smoothness 계산, 평가 지표 계산에는 사용할 수 있다.

### 3.3 Action space \(A\)

Throttle은 고정한다. Agent는 steering만 출력한다.

#### Continuous steering

```text
A_continuous = [-0.5, 0.5]
```

CARLA steering의 전체 범위는 일반적으로 [-1, 1]이지만, Lane Following에서는 급조향이 필요하지 않으므로 안정성을 위해 [-0.5, 0.5]로 제한한다.

적용 알고리즘:

- DDPG
- TD3
- PPO-continuous

#### Discrete steering

기본 discrete action은 11-bin 균일 간격을 사용한다.

```text
A_discrete_11 = {-0.5, -0.4, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5}
```

action index 매핑:

| index | steering |
|---:|---:|
| 0 | -0.5 |
| 1 | -0.25 |
| 2 | 0.0 |
| 3 | 0.25 |
| 4 | 0.5 |

적용 알고리즘:

- DQN
- A2C-discrete
- PPO-discrete

3-command action도 가능하지만, 메인 알고리즘 비교에서는 사용하지 않는다. 3-command는 별도 action-space ablation으로만 둔다.

```text
A_discrete_3 = {-0.4, 0.0, 0.4}
```

### 3.4 Transition \(P\)

Transition은 직접 모델링하지 않는다.

```text
s_{t+1} = f_CARLA(s_t, steering_t, fixed_throttle)
```

본 프로젝트는 model-free RL이다. CARLA physics engine이 차량 동역학과 rendering update를 담당한다.

### 3.5 Reward \(R\)

모든 메인 실험에서 reward는 동일하게 유지한다.

#### Target route waypoint list

각 episode마다 target route waypoint list를 가진다.

```text
R = [w_0, w_1, ..., w_N]
```

각 waypoint는 다음 정보를 포함한다.

- 위치: \(x_i, y_i, z_i\)
- yaw/heading: \(\psi_i\)
- lane width
- road_id / lane_id
- junction 여부

#### Nearest target waypoint

현재 차량 위치 \(p_t = (x_t, y_t)\)와 target route waypoint 중 가까운 waypoint를 찾는다.

단, 매 timestep 전체 route를 탐색하지 말고 현재 route index 주변만 탐색한다.

```text
search range = [route_index - 5, route_index + 30]
```

route_index는 단조 증가하도록 관리한다.

#### Lateral error

단순 Euclidean distance가 아니라 target waypoint 기준 횡방향 오차를 사용한다.

\[
e_y = (p_t - p_{wp})^T n_{wp}
\]

여기서 \(n_{wp}\)는 target waypoint의 오른쪽 방향 단위 벡터이다.

#### Heading error

\[
e_\psi = wrap(\psi_{vehicle} - \psi_{wp})
\]

wrap 함수는 각도를 \([-\pi, \pi]\) 범위로 정규화한다.

#### 기본 reward 식

\[
r_t =
1.0
- \alpha \frac{|e_y|}{w_{lane}/2}
- \beta \frac{|e_\psi|}{\pi}
- \gamma_s |\delta_t - \delta_{t-1}|
\]

권장 초기값:

```yaml
reward:
  alpha_lateral: 1.0
  beta_heading: 0.5
  gamma_smooth: 0.1
  success_reward: 10.0
  failure_penalty: -10.0
```

주의:

- 여기서 \(\gamma_s\)는 reward의 steering smoothness weight이다.
- discount factor \(\gamma\)와 혼동하지 말 것.

### 3.6 Discount factor

권장값:

```yaml
discount_factor: 0.99
```

대안:

```yaml
discount_factor: 0.95
```

baseline은 0.99로 둔다.

### 3.7 Termination condition \(T\)

Episode는 다음 조건에서 종료한다.

| 조건 | 설명 | 처리 |
|---|---|---|
| route completion | route의 95% 이상 도달 | success |
| lane departure | lateral error가 lane boundary 초과 | failure |
| collision | collision sensor 감지 | failure |
| wrong heading | heading error가 90도 초과 | failure |
| timeout | max_steps 초과 | truncated 또는 failure |
| no progress | 일정 step 동안 route_index 증가 없음 | failure |

#### Lane departure

기본 조건:

```text
abs(lateral_error) > lane_width / 2
```

학습 초기에 너무 어렵다면 완화 가능:

```text
abs(lateral_error) > 0.6 * lane_width
```

단, 최종 평가에서는 lane_width / 2 기준을 우선한다.

#### Wrong heading

```text
abs(heading_error) > 90 deg
```

#### Success

```text
route_completion >= 0.95
```

---

## 4. CARLA 환경 구성

### 4.1 Synchronous mode

학습 안정성을 위해 CARLA는 synchronous mode로 실행한다.

권장 설정:

```python
settings = world.get_settings()
settings.synchronous_mode = True
settings.fixed_delta_seconds = 0.1  # 10 Hz
world.apply_settings(settings)
```

10Hz 기준으로 한 step마다 action을 적용하고 카메라 프레임을 수집한다.

### 4.2 Sensor 동기화

CARLA camera sensor는 callback 기반으로 동작하므로 queue를 사용한다.

구현 원칙:

```text
1. action 적용
2. world.tick()
3. camera_queue에서 frame_id가 현재 tick에 해당하는 image 획득
4. image preprocess
5. frame buffer 업데이트
```

pseudocode:

```python
image_queue = queue.Queue()

def camera_callback(image):
    image_queue.put(image)

camera.listen(camera_callback)

def get_camera_image(expected_frame, timeout=2.0):
    while True:
        image = image_queue.get(timeout=timeout)
        if image.frame == expected_frame:
            return image
```

### 4.3 Actor cleanup

reset 전후로 모든 actor를 확실히 제거해야 한다.

관리할 actor:

- ego vehicle
- camera sensor
- collision sensor
- 기타 추가 센서

pseudocode:

```python
def destroy_actors(self):
    for actor in self.actors:
        if actor is not None and actor.is_alive:
            actor.destroy()
    self.actors = []
```

---

## 5. Route Pool과 Random Spawn 로직

### 5.1 핵심 원칙

CARLA 전체 spawn point를 무작위로 사용하지 않는다.

이유:

- 교차로 spawn point가 섞일 수 있음
- 다차선/고속도로/차선 불명확 구간이 섞일 수 있음
- 반대 방향 lane이 선택될 수 있음
- route가 너무 짧거나 중간에 junction이 포함될 수 있음
- 프로젝트 task인 왕복 2차선 우측 lane following과 맞지 않음

따라서 random spawn은 다음 의미로 정의한다.

```text
검증된 route pool에서 route_id를 랜덤 선택하고,
그 route의 초반 waypoint 중 하나를 시작점으로 랜덤 선택한다.
```

### 5.2 Route pool 생성 방식

초기에는 자동 탐색보다 수동 검증 방식을 권장한다.

1. Town11의 spawn points를 시각화한다.
2. 왕복 2차선 도로 구간을 사람이 확인한다.
3. 교차로가 포함되지 않는 구간을 고른다.
4. route_length_m 이상 waypoint가 생성되는지 확인한다.
5. YAML에 등록한다.

예시 파일:

```text
configs/routes/town11_routes.yaml
configs/routes/town12_routes.yaml
```

### 5.3 Route YAML 예시

```yaml
train_routes:
  - route_id: "town11_train_01"
    town: "Town11"
    start_spawn_index: 12
    route_length_m: 80.0
    waypoint_interval_m: 1.0
    description: "straight two-lane road"

  - route_id: "town11_train_02"
    town: "Town11"
    start_spawn_index: 25
    route_length_m: 100.0
    waypoint_interval_m: 1.0
    description: "mild curve two-lane road"

eval_routes:
  seen:
    - route_id: "town11_train_01"
      town: "Town11"
      start_spawn_index: 12
      route_length_m: 80.0
      waypoint_interval_m: 1.0

  unseen_route:
    - route_id: "town11_eval_01"
      town: "Town11"
      start_spawn_index: 43
      route_length_m: 80.0
      waypoint_interval_m: 1.0

  unseen_town:
    - route_id: "town12_eval_01"
      town: "Town12"
      start_spawn_index: 18
      route_length_m: 80.0
      waypoint_interval_m: 1.0
```

### 5.4 Route 생성 로직

```python
def build_target_route(carla_map, start_transform, route_length_m=80.0, interval_m=1.0):
    start_wp = carla_map.get_waypoint(
        start_transform.location,
        project_to_road=True,
        lane_type=carla.LaneType.Driving
    )

    route = [start_wp]
    current_wp = start_wp
    total_dist = 0.0

    while total_dist < route_length_m:
        next_candidates = current_wp.next(interval_m)

        if len(next_candidates) == 0:
            break

        valid_candidates = [wp for wp in next_candidates if not wp.is_junction]

        if len(valid_candidates) == 0:
            break

        next_wp = min(
            valid_candidates,
            key=lambda wp: abs(normalize_angle_deg(
                wp.transform.rotation.yaw - current_wp.transform.rotation.yaw
            ))
        )

        route.append(next_wp)
        current_wp = next_wp
        total_dist += interval_m

    return route
```

### 5.5 Route 유효성 검사

```python
def is_valid_route(route, min_route_length_m=50.0, interval_m=1.0):
    if route is None:
        return False

    min_num_wp = int(min_route_length_m / interval_m)
    if len(route) < min_num_wp:
        return False

    for wp in route:
        if wp.is_junction:
            return False
        if wp.lane_type != carla.LaneType.Driving:
            return False
        if wp.lane_width < 2.5:
            return False

    return True
```

### 5.6 Train random spawn

학습 reset에서는 다음을 랜덤화한다.

- route_id
- route 시작 offset
- lateral noise
- yaw noise
- train weather pool

#### start offset

```python
def sample_start_index(route, rng, max_start_offset_m=10):
    max_idx = min(max_start_offset_m, len(route) - 20)
    return int(rng.integers(0, max_idx + 1))
```

#### spawn noise

```python
def apply_spawn_noise(transform, rng, lateral_noise_m=0.15, yaw_noise_deg=3.0):
    yaw_rad = math.radians(transform.rotation.yaw)

    right_x = math.sin(yaw_rad)
    right_y = -math.cos(yaw_rad)

    lateral = rng.uniform(-lateral_noise_m, lateral_noise_m)
    yaw_noise = rng.uniform(-yaw_noise_deg, yaw_noise_deg)

    transform.location.x += lateral * right_x
    transform.location.y += lateral * right_y
    transform.rotation.yaw += yaw_noise

    return transform
```

권장값:

```yaml
spawn_randomization:
  max_start_offset_m: 10
  lateral_noise_m: 0.15
  yaw_noise_deg: 3.0
```

### 5.7 Evaluation spawn

평가에서는 random noise를 넣지 않는다.

```text
eval reset:
- route_id 고정 또는 eval route list 순회
- start_index = 0
- lateral noise = 0
- yaw noise = 0
- weather preset 고정
```

---

## 6. Weather 설정

### 6.1 최종 결정

Weather randomization을 별도 ablation 실험으로 분리하지 않는다.

대신 모든 메인 학습 실험에서 동일한 train weather pool을 사용한다.

학습 weather pool:

- ClearNoon-like
- CloudyNoon-like

비/젖은 노면/석양 계열은 학습에 포함하지 않고 unseen weather 평가에 사용한다.

### 6.2 Train weather pool

학습 reset마다 다음 중 하나를 샘플링한다.

```text
clear_noon_like: p = 0.5
cloudy_noon_like: p = 0.5
```

예시 구현:

```python
def sample_train_weather(rng):
    weather_type = rng.choice(["clear_noon", "cloudy_noon"], p=[0.5, 0.5])

    if weather_type == "clear_noon":
        return carla.WeatherParameters(
            cloudiness=float(rng.uniform(0, 20)),
            precipitation=0.0,
            precipitation_deposits=0.0,
            wetness=0.0,
            fog_density=0.0,
            sun_altitude_angle=float(rng.uniform(60, 80)),
            sun_azimuth_angle=float(rng.uniform(0, 360))
        ), "clear_noon_like"

    return carla.WeatherParameters(
        cloudiness=float(rng.uniform(40, 80)),
        precipitation=0.0,
        precipitation_deposits=0.0,
        wetness=0.0,
        fog_density=0.0,
        sun_altitude_angle=float(rng.uniform(50, 75)),
        sun_azimuth_angle=float(rng.uniform(0, 360))
    ), "cloudy_noon_like"
```

### 6.3 Evaluation weather

평가에서는 랜덤 샘플링하지 않고 고정 preset을 사용한다.

```yaml
eval_weather:
  seen_clear:
    preset: ClearNoon

  seen_cloudy:
    preset: CloudyNoon

  unseen_wet:
    preset: WetNoon

  unseen_soft_rain:
    preset: SoftRainNoon

  unseen_sunset:
    preset: ClearSunset
```

### 6.4 해석 기준

- ClearNoon-like, CloudyNoon-like는 train distribution
- WetNoon, SoftRainNoon, ClearSunset은 unseen weather

따라서 `CloudyNoon`은 unseen weather로 부르지 않는다.

---

## 7. reset() 상세 로직

```python
def reset(self, eval_mode=False, eval_split="seen"):
    self.destroy_actors()

    # 1. route config 선택
    if eval_mode:
        route_cfg = self.get_eval_route(eval_split)
        add_spawn_noise = False
    else:
        route_cfg = self.sample_train_route()
        add_spawn_noise = True

    # 2. town load
    if self.current_town != route_cfg["town"]:
        self.world = self.client.load_world(route_cfg["town"])
        self.current_town = route_cfg["town"]
        self.setup_world_settings()

    carla_map = self.world.get_map()

    # 3. weather 설정
    if eval_mode:
        weather = self.get_eval_weather(eval_split)
        weather_name = self.get_eval_weather_name(eval_split)
    else:
        weather, weather_name = sample_train_weather(self.rng)

    self.world.set_weather(weather)
    self.current_weather_name = weather_name

    # 4. base spawn transform
    spawn_points = carla_map.get_spawn_points()
    base_transform = spawn_points[route_cfg["start_spawn_index"]]

    # 5. full target route 생성
    full_route = build_target_route(
        carla_map=carla_map,
        start_transform=base_transform,
        route_length_m=route_cfg["route_length_m"],
        interval_m=route_cfg.get("waypoint_interval_m", 1.0)
    )

    if not is_valid_route(full_route):
        if eval_mode:
            raise RuntimeError(f"Invalid eval route: {route_cfg['route_id']}")
        else:
            return self.reset(eval_mode=False)

    # 6. train에서만 route 시작 offset 랜덤화
    if eval_mode:
        start_idx = 0
    else:
        start_idx = sample_start_index(full_route, self.rng, max_start_offset_m=10)

    self.target_route = full_route[start_idx:]
    start_wp = self.target_route[0]

    # 7. spawn transform 생성
    spawn_transform = make_spawn_transform_from_waypoint(start_wp)

    if add_spawn_noise:
        spawn_transform = apply_spawn_noise(spawn_transform, self.rng)

    # 8. ego vehicle spawn
    self.vehicle = self.world.try_spawn_actor(self.vehicle_bp, spawn_transform)
    if self.vehicle is None:
        if eval_mode:
            raise RuntimeError("Failed to spawn eval vehicle")
        else:
            return self.reset(eval_mode=False)

    self.actors.append(self.vehicle)

    # 9. sensors attach
    self.camera = self.spawn_camera(self.vehicle, fov=self.camera_fov)
    self.collision_sensor = self.spawn_collision_sensor(self.vehicle)

    # 10. episode variables 초기화
    self.prev_steer = 0.0
    self.step_count = 0
    self.route_index = 0
    self.no_progress_counter = 0
    self.collision_occurred = False
    self.frame_buffer.clear()

    # 11. warmup ticks
    for _ in range(self.warmup_ticks):
        self.vehicle.apply_control(carla.VehicleControl(
            throttle=self.fixed_throttle,
            steer=0.0,
            brake=0.0
        ))
        frame_id = self.world.tick()
        image = self.get_camera_image(frame_id)
        self.update_frame_buffer(image)

    obs = self.get_observation()

    info = {
        "route_id": route_cfg["route_id"],
        "town": route_cfg["town"],
        "weather": self.current_weather_name,
        "eval_mode": eval_mode,
        "eval_split": eval_split
    }

    return obs, info
```

---

## 8. step() 상세 로직

```python
def step(self, action):
    # 1. action을 steering 값으로 변환
    steer = self.action_to_steer(action)

    # 2. control 적용
    control = carla.VehicleControl(
        throttle=self.fixed_throttle,
        steer=float(steer),
        brake=0.0
    )
    self.vehicle.apply_control(control)

    # 3. simulator tick
    frame_id = self.world.tick()
    self.step_count += 1

    # 4. camera frame 획득 및 observation 생성
    image = self.get_camera_image(frame_id)
    self.update_frame_buffer(image)
    obs = self.get_observation()

    # 5. route 기준 error 계산
    errors = self.compute_route_errors()
    lateral_error = errors["lateral_error"]
    heading_error = errors["heading_error"]
    lane_width = errors["lane_width"]
    self.current_lane_width = lane_width

    # 6. reward 계산
    reward = self.compute_reward(
        lateral_error=lateral_error,
        heading_error=heading_error,
        steer=steer,
        prev_steer=self.prev_steer,
        lane_width=lane_width
    )

    # 7. termination 체크
    terminated, reason = self.check_termination(
        lateral_error=lateral_error,
        heading_error=heading_error,
        lane_width=lane_width
    )

    # 8. timeout
    truncated = self.step_count >= self.max_steps
    if truncated and not terminated:
        reason = "timeout"

    # 9. success
    route_completion = self.route_index / max(1, len(self.target_route) - 1)
    success = route_completion >= self.success_completion_threshold

    if success:
        terminated = True
        reason = "success"
        reward += self.success_reward

    # 10. failure penalty
    if terminated and reason not in ["success"]:
        reward += self.failure_penalty

    # 11. info
    info = {
        "route_index": self.route_index,
        "route_completion": route_completion,
        "lateral_error": float(lateral_error),
        "heading_error": float(heading_error),
        "steer": float(steer),
        "steer_delta": float(abs(steer - self.prev_steer)),
        "success": bool(success),
        "termination_reason": reason,
        "collision": bool(self.collision_occurred),
        "weather": self.current_weather_name,
    }

    self.prev_steer = steer

    return obs, reward, terminated, truncated, info
```

---

## 9. Error 계산 로직

### 9.1 normalize angle

```python
def normalize_angle_rad(angle):
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle
```

### 9.2 nearest route index

```python
def find_nearest_route_index(self, vehicle_location, search_ahead=30):
    start = max(0, self.route_index - 5)
    end = min(len(self.target_route), self.route_index + search_ahead)

    best_idx = self.route_index
    best_dist = float("inf")

    for i in range(start, end):
        wp_loc = self.target_route[i].transform.location
        dx = vehicle_location.x - wp_loc.x
        dy = vehicle_location.y - wp_loc.y
        dist = dx * dx + dy * dy

        if dist < best_dist:
            best_dist = dist
            best_idx = i

    old_index = self.route_index
    self.route_index = max(self.route_index, best_idx)

    if self.route_index <= old_index:
        self.no_progress_counter += 1
    else:
        self.no_progress_counter = 0

    return self.route_index
```

### 9.3 route errors

```python
def compute_route_errors(self):
    vehicle_tf = self.vehicle.get_transform()
    vehicle_loc = vehicle_tf.location
    vehicle_yaw = math.radians(vehicle_tf.rotation.yaw)

    idx = self.find_nearest_route_index(vehicle_loc)
    target_wp = self.target_route[idx]
    target_tf = target_wp.transform
    target_loc = target_tf.location
    target_yaw = math.radians(target_tf.rotation.yaw)

    dx = vehicle_loc.x - target_loc.x
    dy = vehicle_loc.y - target_loc.y

    right_x = math.sin(target_yaw)
    right_y = -math.cos(target_yaw)

    lateral_error = dx * right_x + dy * right_y
    heading_error = normalize_angle_rad(vehicle_yaw - target_yaw)

    return {
        "route_index": idx,
        "lateral_error": lateral_error,
        "heading_error": heading_error,
        "lane_width": target_wp.lane_width
    }
```

---

## 10. Reward와 termination 구현

### 10.1 reward

```python
def compute_reward(self, lateral_error, heading_error, steer, prev_steer, lane_width):
    lane_half_width = lane_width / 2.0

    lateral_term = abs(lateral_error) / max(lane_half_width, 1e-6)
    heading_term = abs(heading_error) / math.pi
    smooth_term = abs(steer - prev_steer)

    reward = 1.0
    reward -= self.alpha_lateral * lateral_term
    reward -= self.beta_heading * heading_term
    reward -= self.gamma_smooth * smooth_term

    return float(reward)
```

### 10.2 termination

```python
def check_termination(self, lateral_error, heading_error, lane_width):
    lane_half_width = lane_width / 2.0

    if self.collision_occurred:
        return True, "collision"

    if abs(lateral_error) > lane_half_width:
        return True, "lane_departure"

    if abs(heading_error) > math.radians(90):
        return True, "wrong_heading"

    if self.no_progress_counter > self.no_progress_timeout:
        return True, "no_progress"

    return False, None
```

---

## 11. Observation preprocessing

### 11.1 RGB image 변환

CARLA image는 BGRA raw buffer 형태로 들어온다.

```python
def carla_image_to_rgb(image):
    array = np.frombuffer(image.raw_data, dtype=np.uint8)
    array = array.reshape((image.height, image.width, 4))
    rgb = array[:, :, :3][:, :, ::-1]  # BGRA -> RGB
    return rgb
```

### 11.2 resize / normalize

Stable-Baselines3 `CnnPolicy`를 쓸 경우 uint8 image를 그대로 사용하고 `normalize_images=True`를 쓰는 방식이 일반적이다.

권장:

```text
observation dtype: uint8
pixel range: 0~255
shape: channel-first 또는 channel-last는 wrapper에서 통일
```

Gymnasium/SB3에서는 일반적으로 channel-first `(C, H, W)`가 안전하다.

```python
obs = np.transpose(obs, (2, 0, 1))  # HWC -> CHW
```

### 11.3 frame buffer

frame stack을 사용할 경우 deque 사용.

```python
self.frame_buffer = deque(maxlen=self.frame_stack)
```

reset 직후 buffer가 충분히 차지 않았으면 첫 frame을 반복해서 채운다.

```python
while len(self.frame_buffer) < self.frame_stack:
    self.frame_buffer.append(first_frame)
```

---

## 12. Camera FOV 설정

FOV는 crop 기반 ROI가 아니라 camera sensor attribute로 설정한다.

공통 조건:

```text
camera location fixed
camera pitch fixed
image width/height fixed
FOV only varied
```

예시:

```yaml
camera:
  width: 128
  height: 128
  fov: 90
  location:
    x: 1.5
    y: 0.0
    z: 1.6
  rotation:
    pitch: -5.0
    yaw: 0.0
    roll: 0.0
```

FOV 비교:

| 이름 | FOV |
|---|---:|
| narrow | 70 |
| default | 90 |
| wide | 110 |

---

## 13. 알고리즘 구성

### 13.1 최종 알고리즘 선택

| Action space | Algorithms | 선정 이유 |
|---|---|---|
| Continuous | DDPG | 원 논문 baseline과 연결 |
| Continuous | TD3 | DDPG의 개선형 |
| Continuous | PPO | 안정적인 on-policy 비교군 |
| Discrete | DQN | discrete action 대표 value-based baseline |
| Discrete | A2C | 기본 actor-critic baseline |
| Discrete | PPO | 안정화된 actor-critic 비교군 |

SAC는 제외한다. 이유:

- TD3가 DDPG의 직접적인 개선형이라 baseline 확장 논리상 더 자연스럽다.
- 실험량을 줄이기 위해 continuous 알고리즘을 3개로 제한한다.
- SAC의 entropy regularization 설명까지 추가하면 발표/분석 복잡도가 증가한다.

A3C 대신 A2C를 사용한다. 이유:

- A2C는 A3C의 synchronous variant로 볼 수 있다.
- CARLA에서 A3C의 비동기 multi-worker 구조는 서버/포트/GPU 관리가 복잡하다.
- 수업 프로젝트 범위에서는 A2C가 구현 안정성과 재현성 측면에서 적합하다.

### 13.2 Stable-Baselines3 권장

가능하면 SB3 사용을 권장한다.

- DQN: discrete only
- DDPG: continuous only
- TD3: continuous only
- PPO: continuous/discrete 모두 가능
- A2C: continuous/discrete 모두 가능하지만 본 프로젝트에서는 discrete 비교군으로 사용

---

## 14. 실험 설계

모든 조합을 학습하지 않는다. 실험을 세 축으로 분리한다.

### 14.1 공통 조건

메인 실험 공통 조건:

```yaml
town: Town11
task: lane_following
throttle: fixed
reward: waypoint_dense_reward
train_weather_pool: [clear_noon_like, cloudy_noon_like]
eval_splits: [seen_weather, unseen_weather, unseen_route, unseen_town]
```

### 14.2 Experiment Group A: Baseline

원 논문 아이디어를 CARLA에 맞게 단순화한 baseline.

| ID | Observation | Action | Algorithm | FOV |
|---|---|---|---|---|
| B0 | RGB 1-frame | continuous | DDPG | 90 |

목적:

- `Learning to Drive in a Day`의 핵심 설정인 single RGB image + continuous control + DDPG를 CARLA에서 재구성한다.

### 14.3 Experiment Group B: Observation 비교

알고리즘과 action을 고정하고 observation만 변경한다.

고정:

```text
algorithm = PPO-continuous
action = continuous steering
reward = fixed
```

| ID | Observation | FOV | 목적 |
|---|---|---:|---|
| O1 | RGB 1-frame | 90 | single frame baseline |
| O2 | RGB 4-frame consecutive | 90 | 시간 정보 추가 효과 |
| O3 | RGB 4-frame interval | 90 | 긴 시간 간격 효과 |
| O4 | RGB 4-frame consecutive | 70 | narrow FOV 효과 |
| O5 | RGB 4-frame consecutive | 110 | wide FOV 효과 |

주의:

- FOV 비교 시 frame stack은 동일하게 유지한다.
- frame sequence 비교 시 FOV는 90으로 고정한다.

### 14.4 Experiment Group C: Continuous algorithm 비교

Observation을 고정하고 continuous 알고리즘을 비교한다.

고정:

```text
observation = RGB 4-frame consecutive
FOV = 90
action = continuous steering [-0.5, 0.5]
reward = fixed
```

| ID | Algorithm | 역할 |
|---|---|---|
| C1 | DDPG | 원 논문 계열 baseline |
| C2 | TD3 | DDPG 개선형 |
| C3 | PPO-continuous | on-policy 비교군 |

### 14.5 Experiment Group D: Discrete algorithm 비교

Observation과 discrete action set을 고정한다.

고정:

```text
observation = RGB 4-frame consecutive
FOV = 90
action = discrete 11-bin
reward = fixed
```

| ID | Algorithm | 역할 |
|---|---|---|
| D1 | DQN | value-based baseline |
| D2 | A2C-discrete | actor-critic baseline |
| D3 | PPO-discrete | 안정화된 actor-critic |

### 14.6 Experiment Group E: Action space 비교

PPO를 연결 알고리즘으로 사용해 action space의 영향을 비교한다.

| ID | Algorithm | Action |
|---|---|---|
| E1 | PPO-continuous | continuous steering |
| E2 | PPO-discrete | discrete 11-bin |

고정:

```text
observation = RGB 4-frame consecutive
FOV = 90
reward = fixed
```

### 14.7 Optional: 3-command action ablation

시간이 남을 경우에만 수행한다.

| ID | Algorithm | Action |
|---|---|---|
| X1 | PPO-discrete | 3-command |
| X2 | PPO-discrete | 5-bin |

목적:

- 이산 action의 해상도가 성능에 미치는 영향을 확인한다.

메인 실험에는 포함하지 않는다.

---

## 15. Evaluation split

### 15.1 평가 조건

| Split | Town | Route | Weather | 목적 |
|---|---|---|---|---|
| seen_weather | Town11 | train route | ClearNoon / CloudyNoon | 학습 분포 내 성능 |
| unseen_weather | Town11 | train route | WetNoon / SoftRainNoon / ClearSunset | 날씨 일반화 |
| unseen_route | Town11 | unseen route | ClearNoon | route 일반화 |
| unseen_town | Town12 | unseen route | ClearNoon | town 일반화 |

### 15.2 핵심 규칙

한 평가 split에서는 하나의 요인만 바꾼다.

- unseen_weather: route는 train route로 유지, weather만 변경
- unseen_route: weather는 seen weather로 유지, route만 변경
- unseen_town: town 자체 변경, weather는 ClearNoon으로 고정

### 15.3 Evaluation episode 수

권장:

```yaml
evaluation:
  episodes_per_split: 20
  deterministic_policy: true
  spawn_noise: false
```

시간이 부족하면 split당 10 episode 이상은 유지한다.

### 15.4 평가 지표

episode별로 기록:

| 컬럼 | 의미 |
|---|---|
| experiment_id | 실험 ID |
| algorithm | DDPG/TD3/PPO/DQN/A2C |
| action_space | continuous/discrete |
| observation_type | 1-frame/4-frame/interval/FOV |
| split | seen_weather/unseen_weather/unseen_route/unseen_town |
| town | Town11/Town12 |
| route_id | route identifier |
| weather | weather name |
| seed | random seed |
| success | route completion 성공 여부 |
| total_reward | episode 누적 reward |
| route_completion | 0~1 |
| episode_steps | episode step 수 |
| episode_time_sec | simulation time |
| termination_reason | success/lane_departure/collision/wrong_heading/timeout/no_progress |
| collision | bool |
| lane_departure | bool |
| mean_lateral_error | 평균 lateral error |
| max_lateral_error | 최대 lateral error |
| mean_heading_error | 평균 heading error |
| mean_abs_steer | 평균 절대 steering |
| mean_abs_steer_delta | steering smoothness |
| fps_or_iter_speed | 학습/평가 속도 기록 |

결과 CSV 예시:

```text
results/eval/C1_DDPG_rgb4_cont/eval_summary.csv
results/eval/C1_DDPG_rgb4_cont/episodes.csv
```

---

## 16. Config 스키마 예시

### 16.1 train config 예시

```yaml
experiment_id: "C2_TD3_rgb4_cont"
seed: 0

carla:
  host: "127.0.0.1"
  port: 2000
  town: "Town11"
  sync_mode: true
  fixed_delta_seconds: 0.1

env:
  max_steps: 1000
  fixed_throttle: 0.35
  success_completion_threshold: 0.95
  no_progress_timeout: 50

camera:
  width: 128
  height: 128
  fov: 90
  frame_stack: 4
  frame_interval: 1
  rgb: true
  location: [1.5, 0.0, 1.6]
  rotation: [-5.0, 0.0, 0.0]

action:
  type: "continuous"
  steering_min: -0.5
  steering_max: 0.5

reward:
  alpha_lateral: 1.0
  beta_heading: 0.5
  gamma_smooth: 0.1
  success_reward: 10.0
  failure_penalty: -10.0

routes:
  route_config_path: "configs/routes/town11_routes.yaml"
  train_route_key: "train_routes"

spawn_randomization:
  enabled: true
  max_start_offset_m: 10
  lateral_noise_m: 0.15
  yaw_noise_deg: 3.0

weather:
  train_pool:
    - clear_noon_like
    - cloudy_noon_like

algorithm:
  name: "TD3"
  policy: "CnnPolicy"
  total_timesteps: 200000
  learning_rate: 0.0003
  buffer_size: 50000
  batch_size: 64
  gamma: 0.99

logging:
  run_dir: "runs/C2_TD3_rgb4_cont_seed0"
  save_freq: 10000
  eval_freq: 10000
```

### 16.2 discrete config 예시

```yaml
action:
  type: "discrete"
  steering_bins: [-0.5, -0.25, 0.0, 0.25, 0.5]

algorithm:
  name: "DQN"
  policy: "CnnPolicy"
  total_timesteps: 200000
  learning_rate: 0.0001
  buffer_size: 50000
  batch_size: 32
  gamma: 0.99
```

---

## 17. CLI 예시

### 17.1 route inspection

```bash
python scripts/inspect_spawn_points.py --town Town11 --output outputs/spawn_points_town11
python scripts/inspect_spawn_points.py --town Town12 --output outputs/spawn_points_town12
```

### 17.2 route validation

```bash
python scripts/validate_routes.py --config configs/routes/town11_routes.yaml
python scripts/validate_routes.py --config configs/routes/town12_routes.yaml
```

### 17.3 training

```bash
python scripts/train.py --config configs/experiments/C1_DDPG_rgb4_cont.yaml
python scripts/train.py --config configs/experiments/C2_TD3_rgb4_cont.yaml
python scripts/train.py --config configs/experiments/D1_DQN_rgb4_disc11.yaml
```

### 17.4 evaluation

```bash
python scripts/evaluate.py \
  --config configs/experiments/C2_TD3_rgb4_cont.yaml \
  --model runs/C2_TD3_rgb4_cont_seed0/best_model.zip \
  --splits seen_weather unseen_weather unseen_route unseen_town
```

---

## 18. 프로젝트 디렉토리 권장 구조

```text
carla-lane-rl/
├── configs/
│   ├── routes/
│   │   ├── town11_routes.yaml
│   │   └── town12_routes.yaml
│   ├── experiments/
│   │   ├── C1_DDPG_rgb4_cont.yaml
│   │   ├── O2_PPO_rgb4_cont.yaml
│   │   ├── C2_TD3_rgb4_cont.yaml
│   │   └── D1_DQN_rgb4_disc11.yaml
│   └── eval/
│       └── eval_splits.yaml
├── carla_lane_rl/
│   ├── envs/
│   │   ├── carla_lane_env.py
│   │   ├── route_manager.py
│   │   ├── weather_manager.py
│   │   └── sensors.py
│   ├── utils/
│   │   ├── geometry.py
│   │   ├── image.py
│   │   └── logging.py
│   └── wrappers/
│       └── sb3_wrappers.py
├── scripts/
│   ├── inspect_spawn_points.py
│   ├── validate_routes.py
│   ├── train.py
│   └── evaluate.py
├── runs/
├── results/
└── README.md
```

---

## 19. 구현 우선순위

### Phase 1: CARLA 환경 wrapper

1. Town11 로드
2. synchronous mode 설정
3. ego vehicle spawn
4. RGB camera sensor attach
5. fixed throttle + steering control 적용
6. camera observation 반환
7. collision sensor 구현

### Phase 2: route/reward/termination

1. route YAML 구성
2. target route waypoint list 생성
3. lateral error 계산
4. heading error 계산
5. reward 계산
6. lane departure / route completion termination 구현

### Phase 3: SB3 학습 연결

1. continuous action env
2. discrete action env
3. DDPG baseline
4. PPO continuous/discrete
5. DQN, A2C, TD3

### Phase 4: evaluation

1. seen_weather
2. unseen_weather
3. unseen_route
4. unseen_town
5. CSV logging
6. 결과 plot

---

## 20. 결과 분석 플롯

최종 보고서/발표에 포함할 그래프:

1. 학습 curve
   - timestep vs episode reward
   - timestep vs success rate
   - timestep vs route completion

2. 알고리즘 비교
   - split별 success rate bar plot
   - split별 total reward bar plot
   - split별 route completion bar plot

3. observation 비교
   - 1-frame vs 4-frame vs interval
   - FOV 70/90/110 비교

4. 일반화 성능
   - seen vs unseen_weather vs unseen_route vs unseen_town

5. 조향 안정성
   - mean_abs_steer_delta
   - steering time series example

---

## 21. 구현 시 주의사항

### 21.1 CARLA 전체 random spawn 금지

`world.get_map().get_spawn_points()`에서 그냥 random choice하지 말 것. 반드시 route pool 안에서만 sampling한다.

### 21.2 policy input에 privileged state 넣지 않기

다음 값을 observation에 넣지 않는다.

- speed
- steering
- vehicle pose
- waypoint
- lateral error
- heading error

이 값들은 reward/evaluation/logging에만 사용한다.

### 21.3 reward는 모든 메인 실험에서 고정

알고리즘별 reward를 다르게 하지 않는다. reward가 달라지면 알고리즘 비교가 불공정해진다.

### 21.4 weather 설정은 모든 실험에서 동일

모든 메인 학습 실험은 동일한 train weather pool을 사용한다.

```text
ClearNoon-like + CloudyNoon-like
```

### 21.5 evaluation randomness 제거

평가에서는 spawn noise, random weather sampling을 사용하지 않는다.

### 21.6 DQN/DDPG/TD3 replay buffer 메모리 주의

RGB 4-frame stack은 replay buffer 메모리를 많이 사용한다.

권장:

```yaml
image_size: 84 or 128
buffer_size: 50000 이하부터 시작
```

메모리 문제가 크면 84×84로 낮춘다.

---

## 22. 최종 실험표

### 필수 실험

| Group | ID | Algorithm | Obs | Action | FOV |
|---|---|---|---|---|---:|
| Baseline | B0 | DDPG | RGB 1-frame | continuous | 90 |
| Obs | O1 | PPO | RGB 1-frame | continuous | 90 |
| Obs | O2 | PPO | RGB 4-frame | continuous | 90 |
| Obs | O3 | PPO | RGB 4-frame interval | continuous | 90 |
| Obs | O4 | PPO | RGB 4-frame | continuous | 70 |
| Obs | O5 | PPO | RGB 4-frame | continuous | 110 |
| Continuous | C1 | DDPG | RGB 4-frame | continuous | 90 |
| Continuous | C2 | TD3 | RGB 4-frame | continuous | 90 |
| Continuous | C3 | PPO | RGB 4-frame | continuous | 90 |
| Discrete | D1 | DQN | RGB 4-frame | discrete 11-bin | 90 |
| Discrete | D2 | A2C | RGB 4-frame | discrete 11-bin | 90 |
| Discrete | D3 | PPO | RGB 4-frame | discrete 11-bin | 90 |

### 선택 실험

| ID | Algorithm | Obs | Action | 목적 |
|---|---|---|---|---|
| X1 | PPO | RGB 4-frame | discrete 3-command | 3-command vs 11-bin |
| X2 | PPO | RGB 4-frame | discrete 11-bin | 3-command vs 11-bin |

---

## 23. 최종 목표

이 프로젝트는 Lane Following을 강화학습으로만 해결해야 한다고 주장하지 않는다. 실제 시스템에서 lane following만 안정적으로 수행하려면 classical controller가 더 적합할 수 있다.

본 프로젝트의 목적은 다음이다.

```text
단순하고 통제 가능한 Lane Following task에서
MDP 문제 정의, observation, action space, algorithm 선택이
학습 성능과 일반화 성능에 어떤 영향을 미치는지 실험적으로 확인한다.
```

Classical controller와 직접 비교하지 않는 이유:

- classical controller는 vehicle pose, target waypoint, lateral error, heading error를 직접 입력으로 사용한다.
- 본 프로젝트의 RL policy는 RGB camera image만 입력으로 사용한다.
- waypoint와 pose는 reward/evaluation 계산에만 사용되며 policy input으로는 사용되지 않는다.
- 따라서 입력 정보 조건이 달라 직접 비교는 본 프로젝트의 핵심 범위가 아니다.

---

## 24. 완료 조건

구현이 완료되었다고 판단하는 기준:

1. Town11에서 route pool 기반 reset이 정상 동작한다.
2. RGB image observation이 정상적으로 반환된다.
3. continuous/discrete action이 모두 vehicle control로 적용된다.
4. target route 기준 lateral/heading error가 계산된다.
5. reward/termination이 정상 동작한다.
6. DDPG baseline이 최소한 학습 실행 가능하다.
7. PPO continuous/discrete, DQN, A2C, TD3가 실행 가능하다.
8. seen/unseen weather/route/town 평가가 CSV로 저장된다.
9. 실험별 success rate, total reward, route completion 그래프를 생성할 수 있다.
