# CARLA 강화학습 프로젝트 Codex 시작 프롬프트

아래 내용을 기준으로 VS Code 상의 Codex가 프로젝트 구현을 도와야 한다.  
이 프로젝트는 강화학습개론 수업 프로젝트이며, 목표는 CARLA 시뮬레이터에서 단순 Lane Following Task를 강화학습으로 구현하고, MDP 정의 및 알고리즘 선택에 따른 성능 차이를 비교하는 것이다.

---

## 1. 프로젝트 개요

### 프로젝트 제목

단순 자율주행 강화학습의 MDP 문제 정의 및 강화학습 알고리즘에 따른 비교

### 핵심 목적

CARLA 시뮬레이터에서 간단한 Lane Following Task를 구성하고, 다음 요소들이 학습 성능과 주행 성능에 어떤 영향을 주는지 비교한다.

1. Action Space 차이
   - 연속 steering 값
   - 이산 steering command

2. 강화학습 알고리즘 차이
   - 중간 발표까지는 PPO 연속/이산 각각 1개를 우선 구현
   - 최종 발표까지 가능하면 SAC, DQN 등 1~2개 추가

3. MDP 정의 차이
   - observation 구성
   - reward 구성
   - termination 조건
   - FOV 또는 frame stack 여부는 선택 실험으로 고려

### 프로젝트의 현실적 목표

중간 발표까지 완전히 수렴한 결과를 만드는 것이 아니라, 다음을 달성하는 것을 목표로 한다.

- CARLA 환경을 Gym/Gymnasium 스타일로 구성
- `reset()`, `step()`이 안정적으로 동작
- random action rollout 가능
- PPO continuous와 PPO discrete가 모두 학습 실행 가능
- 초기 학습 그래프와 평가 영상 확보

최종 발표까지는 PPO continuous와 PPO discrete 비교를 중심으로 정식 평가 결과를 정리한다.

---

## 2. 현재 일정 조건

현재 시점은 11주차이다.

- 중간 발표: 13주차
- 최종 발표: 16주차

따라서 일정상 가장 중요한 것은 다음 순서이다.

1. CARLA 환경 안정화
2. Gym/Gymnasium wrapper 완성
3. PPO continuous/discrete 연결
4. reward/termination 검증
5. 평가 자동화
6. 추가 알고리즘 또는 ablation 실험
7. GitHub Pages 및 문서 정리

주의: GitHub Pages를 예쁘게 꾸미는 작업은 우선순위가 낮다.  
중간 발표 전에는 README, 실행 방법, 결과 로그 저장 구조가 더 중요하다.

---

## 3. 구현 원칙

Codex는 다음 원칙을 반드시 지켜야 한다.

### 3.1 직접 구현할 것과 라이브러리를 사용할 것

직접 구현할 것:

- CARLA 환경 wrapper
- observation 처리
- action 변환
- reward function
- termination condition
- route/spawn 관리
- evaluation script
- logging/result 저장 구조

라이브러리를 사용할 것:

- PPO, SAC, DQN 등 강화학습 알고리즘은 직접 구현하지 말고 Stable-Baselines3 사용
- 직접 PPO 알고리즘을 처음부터 구현하지 않는다
- 학습 안정성과 일정 준수를 우선한다

### 3.2 코드 변경 방식

- 한 번에 너무 많은 구조 변경을 하지 않는다.
- 먼저 최소 동작 버전을 만든다.
- 새로운 기능을 추가할 때는 기존 실행 흐름이 깨지지 않도록 한다.
- 실행 가능한 작은 단위로 commit 가능한 형태를 유지한다.
- 오류가 발생하면 전체 구조를 갈아엎기보다 원인을 좁혀서 수정한다.

### 3.3 실험 설계 원칙

모든 조합을 실험하려고 하지 않는다.  
최종 발표에 필요한 핵심 비교만 우선한다.

우선순위는 다음과 같다.

1. PPO continuous vs PPO discrete
2. 가능하면 SAC continuous 또는 DQN discrete 중 하나 추가
3. 가능하면 FOV 또는 frame stack ablation 하나 추가

---

## 4. 권장 프로젝트 구조

다음과 같은 구조를 기본으로 한다.

```text
carla-rl-lane-following/
├── README.md
├── requirements.txt
├── configs/
│   ├── env_default.yaml
│   ├── ppo_continuous.yaml
│   └── ppo_discrete.yaml
├── carla_env/
│   ├── __init__.py
│   ├── env.py
│   ├── reward.py
│   ├── sensors.py
│   ├── route_manager.py
│   └── wrappers.py
├── train/
│   ├── train_ppo_continuous.py
│   └── train_ppo_discrete.py
├── eval/
│   ├── evaluate.py
│   └── record_video.py
├── results/
│   ├── logs/
│   ├── figures/
│   ├── videos/
│   └── checkpoints/
└── docs/
    └── index.md
```

필요하면 구조를 약간 조정할 수 있지만, 프로젝트 목적에 맞게 단순하게 유지한다.

---

## 5. 핵심 MDP 정의

### 5.1 State

실제 상태는 차량 위치, 속도, heading, 도로 구조, 주변 환경 등을 포함하지만, agent가 모든 state를 직접 알 수 없으므로 POMDP로 본다.

### 5.2 Observation

기본 observation은 전방 RGB camera image이다.

우선순위:

1. Single RGB image
2. 필요하면 grayscale resize
3. 선택적으로 frame stack
4. 선택적으로 FOV 변경

중간 발표 전에는 single RGB image를 우선한다.

예시:

- RGB image
- resize: 84x84, 128x128, 또는 160x80 중 하나
- channel order는 Stable-Baselines3의 policy 입력 형식에 맞게 정리

### 5.3 Action

두 가지 action space를 비교한다.

#### Continuous action

```text
steering ∈ [-1.0, 1.0]
throttle = fixed
brake = 0
```

Gym space 예시:

```python
spaces.Box(low=-1.0, high=1.0, shape=(1,), dtype=np.float32)
```

#### Discrete action

예시:

```text
0: left
1: straight
2: right
```

action mapping 예시:

```python
{
    0: -0.3,
    1:  0.0,
    2:  0.3,
}
```

Gym space 예시:

```python
spaces.Discrete(3)
```

중간 발표에서는 PPO continuous와 PPO discrete를 같은 reward, 같은 observation 조건에서 비교한다.

### 5.4 Reward

Lane Following Task에 맞게 dense reward를 사용한다.

기본 구성:

```text
reward = lane_center_reward + heading_reward + alive_reward + failure_penalty
```

권장 예시:

```text
lane_center_reward = -w_cte * abs(cross_track_error)
heading_reward = -w_heading * abs(heading_error)
alive_reward = small positive constant
failure_penalty = large negative value when off-road/collision
```

주의:

- speed reward는 우선 사용하지 않는다.
- throttle은 고정한다.
- speed를 높일수록 보상이 증가하는 구조는 reward hacking 가능성이 있으므로 피한다.
- reward scale이 너무 크거나 작으면 PPO 학습이 불안정해질 수 있으므로 로그를 보고 조정한다.

### 5.5 Termination condition

기본 종료 조건:

- 차선 또는 도로 이탈
- collision 발생
- 일정 step 이상 진행
- 차량이 너무 오래 정지하거나 진행하지 못하는 경우
- route 완료 또는 일정 거리 이상 주행 성공

중간 발표 전에는 다음 세 가지를 우선 구현한다.

1. off-road 또는 lane departure
2. collision
3. max episode steps

### 5.6 Discount factor

기본값:

```text
gamma = 0.95 ~ 0.99
```

PPO 기본 설정에서 시작하고, 필요할 때만 수정한다.

---

## 6. CARLA 환경 구현 목표

CARLA 환경은 다음 인터페이스를 가져야 한다.

```python
class CarlaLaneFollowingEnv(gym.Env):
    def __init__(self, config):
        ...

    def reset(self, seed=None, options=None):
        ...
        return observation, info

    def step(self, action):
        ...
        return observation, reward, terminated, truncated, info

    def close(self):
        ...
```

Gymnasium API를 우선 사용한다.  
Stable-Baselines3 호환성을 확인해야 한다.

### 6.1 `reset()`에서 해야 할 일

- 이전 actor/sensor 정리
- ego vehicle spawn
- camera sensor attach
- collision sensor attach
- route 또는 target waypoint 초기화
- 초기 observation 수신 대기
- episode 변수 초기화
- observation, info 반환

### 6.2 `step()`에서 해야 할 일

- action을 CARLA vehicle control로 변환
- throttle 고정
- steering 적용
- world tick 또는 synchronous step 진행
- camera observation 갱신
- 현재 waypoint 기준 lane center error 계산
- heading error 계산
- collision/off-road 여부 확인
- reward 계산
- terminated/truncated 판단
- info dict에 평가용 값 저장

`info`에는 최소한 다음 값을 넣는다.

```python
info = {
    "cross_track_error": ...,
    "heading_error": ...,
    "collision": ...,
    "offroad": ...,
    "episode_step": ...,
    "distance_traveled": ...,
}
```

---

## 7. 학습 코드 목표

학습 코드는 Stable-Baselines3를 사용한다.

### 7.1 PPO continuous

파일 예시:

```text
train/train_ppo_continuous.py
```

목표:

- continuous action env 생성
- PPO with CnnPolicy 연결
- TensorBoard logging
- checkpoint 저장
- 학습 종료 후 모델 저장

예시 흐름:

```python
from stable_baselines3 import PPO

env = CarlaLaneFollowingEnv(config)
model = PPO(
    "CnnPolicy",
    env,
    verbose=1,
    tensorboard_log="results/logs/ppo_continuous"
)
model.learn(total_timesteps=...)
model.save("results/checkpoints/ppo_continuous")
```

### 7.2 PPO discrete

파일 예시:

```text
train/train_ppo_discrete.py
```

목표:

- discrete action env 생성
- PPO with CnnPolicy 연결
- TensorBoard logging
- checkpoint 저장
- 학습 종료 후 모델 저장

중요:

- continuous와 discrete의 차이는 action space와 action mapping만 다르게 한다.
- observation, reward, termination 조건은 동일하게 유지한다.

---

## 8. 평가 코드 목표

평가 스크립트는 학습과 분리한다.

파일 예시:

```text
eval/evaluate.py
```

평가 시 필요한 기능:

- 저장된 model load
- deterministic action 사용
- N episode 반복 평가
- episode reward 기록
- success/failure 기록
- episode length 기록
- mean lane center error 기록
- mean heading error 기록
- collision/off-road count 기록
- CSV 저장

결과 CSV 예시 컬럼:

```text
model_name, action_type, seed, eval_condition, episode, success, total_reward, episode_length, mean_cte, mean_heading_error, collision, offroad, distance_traveled
```

평가 조건:

1. seen route
2. unseen spawn point
3. unseen weather
4. 가능하면 unseen town

중간 발표 전에는 seen route 또는 seen spawn 평가만 있어도 된다.  
최종 발표까지 unseen weather 또는 unseen spawn point 평가를 추가한다.

---

## 9. 주차별 구현 계획

### 11주차

목표: CARLA 환경 뼈대 완성

해야 할 일:

- CARLA RL reference repository 3~5개 조사
- 현재 프로젝트 repository 생성
- README 초안 작성
- CARLA client-server 연결 확인
- ego vehicle spawn 확인
- camera sensor 연결 확인
- Gym/Gymnasium 환경 클래스 생성
- random action rollout 실행
- 결과 영상 또는 로그 저장

산출물:

- `carla_env/env.py`
- `carla_env/sensors.py`
- random rollout script
- README 실행 방법 초안

### 12주차

목표: PPO continuous/discrete 학습 파이프라인 완성

해야 할 일:

- reward function 구현
- termination condition 구현
- continuous action mode 구현
- discrete action mode 구현
- PPO continuous 학습 실행
- PPO discrete 학습 실행
- TensorBoard 로그 저장
- 간단한 evaluation script 작성

산출물:

- `carla_env/reward.py`
- `train/train_ppo_continuous.py`
- `train/train_ppo_discrete.py`
- 초기 학습 그래프
- 초기 평가 결과

### 13주차

목표: 중간 발표

중간 발표에 포함할 내용:

- 프로젝트 목적
- 기존 연구와 차이
- MDP 정의
- CARLA 환경 구성
- Gym/Gymnasium wrapper 구조
- PPO continuous/discrete 학습 파이프라인
- 초기 reward curve
- 실패 사례 또는 주행 영상
- 최종 발표까지의 계획

주의:

- 중간 발표에서 완성된 성능 비교를 주장하지 않는다.
- “초기 결과”와 “구현 현황” 중심으로 발표한다.

### 14주차

목표: 본 학습 및 실험 조건 고정

해야 할 일:

- reward scale 조정
- spawn point 또는 route split 고정
- PPO continuous 정식 학습
- PPO discrete 정식 학습
- seed 반복 가능하면 수행
- 평가 자동화 강화
- 추가 알고리즘 1개 선정

주의:

- 14주차 이후에는 reward와 termination을 크게 바꾸지 않는다.
- 실험 조건이 바뀌면 이전 결과와 비교할 수 없기 때문이다.

### 15주차

목표: 평가 및 ablation

해야 할 일:

- seen route 평가
- unseen spawn point 평가
- unseen weather 평가
- PPO continuous vs PPO discrete 비교 표 작성
- 가능하면 SAC continuous 또는 DQN discrete 추가
- 가능하면 FOV 또는 frame stack ablation 하나 추가
- 결과 그래프 생성

산출물:

- 평가 CSV
- 학습 곡선 그래프
- success rate 표
- 평균 reward 표
- lane center error 그래프
- 실패 사례 영상

### 16주차

목표: 최종 발표 및 GitHub 정리

해야 할 일:

- 최종 발표자료 작성
- GitHub README 정리
- 실행 방법 정리
- 실험 결과 정리
- 영상/GIF 추가
- 한계점 및 향후 개선 방향 정리
- 필요하면 GitHub Pages 정리

---

## 10. 최종 실험 범위

모든 실험 조합을 수행하지 않는다.

필수 실험:

| 실험 | 알고리즘 | Action | 목적 |
|---|---|---|---|
| Exp 1 | PPO | Continuous steering | 기본 연속 제어 |
| Exp 2 | PPO | Discrete steering | action space 단순화 효과 |

선택 실험:

| 실험 | 알고리즘 | Action | 목적 |
|---|---|---|---|
| Exp 3 | SAC | Continuous steering | off-policy 연속 제어 비교 |
| Exp 4 | DQN | Discrete steering | value-based 이산 제어 비교 |
| Exp 5 | PPO | Continuous or Discrete | FOV 또는 frame stack ablation |

최종 발표에서는 다음 질문에 답할 수 있어야 한다.

1. Continuous steering과 discrete steering 중 어떤 방식이 더 안정적으로 학습되었는가?
2. 어떤 방식이 lane center error를 더 잘 줄였는가?
3. 어떤 방식이 unseen condition에서 더 강건했는가?
4. 학습 속도와 수렴 속도는 어떻게 달랐는가?
5. 실패 사례는 어떤 패턴을 보였는가?

---

## 11. 평가 지표

최소 평가 지표:

- success rate
- mean episode reward
- mean episode length
- mean lane center error
- mean heading error
- collision count
- off-road count
- distance traveled

가능하면 추가할 지표:

- training steps per second
- wall-clock training time
- convergence speed
- evaluation video
- route completion rate

---

## 12. README에 포함할 내용

README는 중간 발표 전부터 계속 업데이트한다.

포함할 항목:

1. 프로젝트 소개
2. 환경 요구사항
3. 설치 방법
4. CARLA 서버 실행 방법
5. 학습 실행 방법
6. 평가 실행 방법
7. 결과 저장 위치
8. 실험 조건
9. 현재 진행 상황
10. 최종 결과 표

예시 실행 명령어:

```bash
# CARLA server 실행 후
python train/train_ppo_continuous.py --config configs/ppo_continuous.yaml

python train/train_ppo_discrete.py --config configs/ppo_discrete.yaml

python eval/evaluate.py --model results/checkpoints/ppo_continuous.zip --config configs/env_default.yaml
```

---

## 13. Codex에게 요청하는 작업 방식

Codex는 앞으로 다음 방식으로 작업한다.

1. 현재 파일 구조를 먼저 확인한다.
2. 없는 파일을 만들 때는 목적을 명확히 한다.
3. 기존 코드가 있다면 최대한 유지하면서 필요한 부분만 수정한다.
4. CARLA, Gymnasium, Stable-Baselines3 호환성을 우선 확인한다.
5. 복잡한 기능을 한 번에 만들지 말고 다음 순서로 구현한다.

구현 순서:

```text
1. CARLA 연결 테스트
2. vehicle spawn
3. camera sensor observation
4. random action step
5. reward 계산
6. termination 계산
7. Gym/Gymnasium env 완성
8. PPO continuous 연결
9. PPO discrete 연결
10. evaluation script
11. logging/result 저장
12. 추가 알고리즘 또는 ablation
```

---

## 14. 중요한 주의사항

- speed reward는 기본적으로 사용하지 않는다.
- throttle은 고정한다.
- 초기에는 복잡한 traffic 상황을 넣지 않는다.
- pedestrian, vehicle obstacle은 최종 프로젝트 범위 밖으로 둔다.
- lane following에 집중한다.
- 중간 발표 전에는 Town 변경, 복잡한 weather, traffic 추가를 하지 않는다.
- 학습이 불안정하면 알고리즘을 바꾸기 전에 reward, action scale, termination, observation shape를 먼저 점검한다.
- CARLA actor와 sensor는 episode 종료 시 반드시 destroy한다.
- synchronous mode 사용 여부를 명확히 한다.
- sensor callback과 world tick의 동기화 문제를 주의한다.
- 학습 로그와 평가 로그를 분리한다.
- 학습용 env와 평가용 env의 조건을 명확히 구분한다.

---

## 15. 중간 발표 최소 완료 조건

13주차 중간 발표까지 최소한 다음을 완료해야 한다.

- CARLA에서 ego vehicle이 spawn됨
- 전방 camera image가 observation으로 들어옴
- Gym/Gymnasium `reset()`, `step()`이 동작함
- random policy rollout 가능
- PPO continuous 학습 실행 가능
- PPO discrete 학습 실행 가능
- TensorBoard reward curve 확보
- 짧은 주행 영상 또는 screenshot 확보
- MDP 정의를 발표자료에 명확히 정리

---

## 16. 최종 발표 최소 완료 조건

16주차 최종 발표까지 최소한 다음을 완료해야 한다.

- PPO continuous 정식 학습 결과
- PPO discrete 정식 학습 결과
- 동일 조건 평가 결과
- success rate 비교
- total reward 비교
- episode length 비교
- lane center error 비교
- heading error 비교
- 실패 사례 분석
- GitHub README 정리
- 실행 방법 정리
- 결과 그래프와 표 정리

가능하면 추가:

- SAC continuous 또는 DQN discrete 중 하나
- unseen weather 평가
- unseen spawn point 평가
- FOV 또는 frame stack ablation

---

## 17. 최종 결론에서 답해야 할 질문

최종 발표는 단순 구현 보고가 아니라 분석 중심이어야 한다.

최종적으로 다음 질문에 답할 수 있어야 한다.

1. 이 프로젝트에서 정의한 Lane Following MDP는 무엇인가?
2. 기존 연구와 비교해 reward/action/observation을 어떻게 바꾸었는가?
3. Continuous action과 discrete action은 학습 양상이 어떻게 달랐는가?
4. PPO는 두 action space에서 모두 안정적으로 작동했는가?
5. 어떤 조건에서 실패가 자주 발생했는가?
6. 시뮬레이션 기반 강화학습 환경을 구축하면서 가장 중요한 구현 요소는 무엇이었는가?
7. 향후 연구에서 어떤 알고리즘 또는 MDP 정의를 추가하면 좋은가?

---

## 18. Codex의 첫 번째 작업

이 프롬프트를 받은 Codex는 바로 코드를 작성하기 전에 다음을 먼저 수행한다.

1. 현재 workspace의 파일 목록 확인
2. 이미 존재하는 파일과 없는 파일 구분
3. 사용 중인 Python 버전, CARLA 버전, 설치된 주요 패키지 확인 방법 제안
4. 프로젝트 구조를 위 권장 구조에 맞춰 생성할지 확인
5. 가장 먼저 실행 가능한 `CARLA connection test` 또는 `random rollout`부터 구현

가장 먼저 목표로 할 실행 결과:

```text
CARLA server가 실행된 상태에서
Python script를 실행하면
ego vehicle이 spawn되고
camera image를 받아오며
random steering으로 몇 step 주행한 뒤
actor와 sensor가 정상적으로 destroy된다.
```

이 결과가 나오기 전까지 PPO 학습 코드를 먼저 만들지 않는다.

---

## 19. 작업 우선순위 한 줄 요약

```text
예쁜 GitHub 페이지보다, 안정적으로 돌아가는 CARLA Gym 환경과 PPO continuous/discrete 초기 학습 결과가 먼저다.
```
