# 최종발표 용어 설명 정리

이 문서는 `강화학습개론 최종발표_이지훈_최지욱_영상삭제.pptx` 전체 내용과 현재 레포 구현을 기준으로, 발표 중 설명이 필요한 용어를 짧게 정리한 자료이다. 교수님이 이 분야를 완전히 잘 아는 상황이 아니라는 전제로, 어려운 수식보다 “이 프로젝트에서 어떤 의미로 쓰였는가”를 먼저 설명한다.

## 먼저 확인할 표기

| 항목 | 설명 |
|---|---|
| PPT 슬라이드 수 | 지정 PPTX는 총 23장이다. 발표 대본은 요청 범위에 맞춰 1-13쪽까지만 별도 문서에 정리했다. |
| 실제 experiment config | 현재 레포의 `configs/experiments/`에는 13개 config가 있다: `O1-O5`, `B0`, `C1-C3`, `D0-D3`. |
| PPT의 실험 개수 표기 | 일부 슬라이드는 결과 비교용 대표 실험을 중심으로 `10개 실험`처럼 표현되어 있다. 질문이 나오면 “발표 표는 대표 비교축이고, 실제 레포에는 interval/FOV/baseline까지 포함한 13개 config가 있습니다”라고 설명한다. |
| PPT의 ID 표기 | PPT에는 `O0`, `C0`처럼 보이는 축약 표기가 일부 있다. 실제 파일명 기준은 `O1_PPO_rgb1_cont`, `O2_PPO_rgb4_cont`, `B0_DDPG_rgb1_cont` 등이다. |
| 보상 가중치 | PPT 5쪽의 수치는 설명용이다. 실제 기본 config는 `base_reward=1.0`, `alpha_lateral=1.0`, `beta_heading=0.5`, `gamma_smooth=1.0`이다. 핵심은 값 자체보다 lateral/heading/smoothness/terminal 항으로 보상이 구성된다는 점이다. |
| 학습 step | PPT 일부에는 200K 기준 문구가 있지만, 현재 experiment config는 대부분 `300000` timesteps 기준이다. |

## 발표 주제 관련 용어

| 용어 | 간단한 설명 |
|---|---|
| CARLA | 자율주행 연구용 시뮬레이터이다. 실제 차량 대신 가상 도시, 도로, 날씨, 센서, 차량 물리를 제공한다. |
| Lane Following | 차선 변경이나 신호 판단 없이, 현재 차선 중앙을 따라 계속 주행하는 과제이다. 전체 자율주행보다 단순하고 통제 가능한 task이다. |
| 자율주행 task 범위 제한 | 보행자 회피, 신호등, 경로 계획까지 다루면 너무 복잡하므로, 이번 프로젝트는 steering 기반 차선 유지에 집중했다는 의미이다. |
| Ego vehicle | 강화학습 agent가 직접 제어하는 차량이다. 코드에서는 주로 `hero1` 역할 차량으로 생성된다. |
| Policy | 관측을 보고 행동을 출력하는 학습된 의사결정 함수이다. 여기서는 RGB 이미지를 보고 steering 값을 낸다. |
| Policy input | 정책 신경망에 실제로 들어가는 입력이다. 본 프로젝트에서는 전방 RGB 이미지뿐이다. |
| Privileged state | 차량 위치, waypoint, lateral error처럼 시뮬레이터 내부에서만 정확히 알 수 있는 정보이다. 정책 입력에는 넣지 않고 보상/평가지표 계산에만 쓴다. |
| RGB camera image only | agent가 전방 카메라 이미지 외의 속도, 위치, waypoint를 직접 보지 않는다는 뜻이다. |
| Steering only | agent가 조향만 제어한다는 뜻이다. throttle은 고정값으로 둔다. |
| Fixed throttle | 가속 페달 값을 고정하는 방식이다. 현재 기본값은 `0.35`이다. |
| Generalization | 학습한 조건이 아닌 새 날씨, 새 route, 새 town에서도 잘 주행하는지 보는 것이다. |
| Seen condition | 학습 때 본 조건과 같은 route/weather에서 평가하는 조건이다. |
| Unseen condition | 학습 때 보지 않은 날씨, route, town에서 평가하는 조건이다. |

## MDP / POMDP 용어

| 용어 | 간단한 설명 |
|---|---|
| MDP | Markov Decision Process. 현재 상태에서 행동을 선택하면 다음 상태와 보상이 정해지는 강화학습 문제 틀이다. |
| POMDP | Partially Observable MDP. 실제 상태 전체를 다 보지 못하고 일부 관측만 보는 문제이다. 본 프로젝트는 RGB 이미지만 보기 때문에 POMDP에 가깝다. |
| State | 시뮬레이터 내부의 실제 상태이다. 차량 위치, 속도, yaw, map, route, weather 등이 포함된다. |
| Observation | agent가 실제로 받는 관측값이다. 구현상 `84x84` RGB 이미지 또는 RGB frame stack이다. |
| Action | agent가 선택하는 제어값이다. 여기서는 steering 값이다. |
| Reward | 행동이 얼마나 좋았는지를 알려주는 숫자이다. 차선 중앙에 가까울수록, 방향이 맞을수록, 조향이 부드러울수록 좋게 준다. |
| Termination | episode를 끝내는 조건이다. 충돌, 차선 이탈, 역방향, 경로 완료, timeout, stuck 등이 있다. |
| Transition | 현재 상태에서 action을 적용했을 때 다음 상태로 바뀌는 과정이다. 이 프로젝트에서는 CARLA 물리 엔진이 담당한다. |
| Model-free RL | 전이 모델을 직접 학습하지 않고, simulator와 상호작용하며 policy/value를 학습하는 방식이다. |
| Episode | reset부터 종료 조건이 발생할 때까지의 한 번의 주행 시도이다. |
| Step | 한 action을 적용하고 CARLA tick을 한 번 진행한 단위이다. |
| Discount factor, gamma | 미래 보상을 현재 가치로 얼마나 반영할지 정하는 값이다. 학습 알고리즘의 `gamma`와 reward의 `gamma_smooth`는 다른 의미이다. |

## Observation / Action 용어

| 용어 | 간단한 설명 |
|---|---|
| `84x84` image | 입력 이미지를 작게 줄인 해상도이다. 학습 속도와 메모리를 고려한 설정이다. |
| RGB1 | 한 시점의 RGB 이미지 1장을 policy input으로 쓰는 설정이다. shape은 `(84, 84, 3)`이다. |
| RGB4 | 최근 RGB 이미지 4장을 채널 방향으로 붙이는 frame stack 설정이다. shape은 `(84, 84, 12)`이다. |
| Frame stack | 여러 장의 최근 이미지를 같이 넣어 시간 정보를 일부 제공하는 방법이다. |
| Frame interval | stack할 프레임 사이의 간격이다. `interval=3`이면 연속 4장이 아니라 3 step 간격의 4장을 사용한다. |
| FOV | Field of View, 카메라 시야각이다. 좁으면 앞쪽을 자세히 보지만 주변 맥락이 줄고, 넓으면 도로 곡률을 더 빨리 볼 수 있다. |
| Continuous action | steering을 연속값으로 출력하는 방식이다. 현재 범위는 `[-0.5, 0.5]`이다. |
| Discrete action | 미리 정한 몇 개의 steering 후보 중 하나를 고르는 방식이다. |
| Discrete 11-bin | `[-0.5, -0.4, ..., 0.5]`의 11개 steering 값을 사용하는 이산 action space이다. |
| Action scaling | 알고리즘 출력값을 실제 차량 제어 범위에 맞게 변환하는 과정이다. |
| Action clipping | steering이 허용 범위를 넘지 않게 자르는 과정이다. 코드에서는 `np.clip`으로 `[-max_steer, max_steer]` 안에 둔다. |
| Steering smoothness | 조향값이 step마다 얼마나 급격히 바뀌는지 나타내는 지표이다. 급격한 변화는 penalty를 준다. |

## Reward / Metric 용어

| 용어 | 간단한 설명 |
|---|---|
| Base reward | 매 step 기본으로 주는 보상이다. 차선을 따라 오래 주행하도록 유도한다. |
| Lateral error | 목표 차선 중심선에서 차량이 옆으로 얼마나 벗어났는지 나타내는 횡방향 오차이다. |
| Heading error | 차량이 목표 waypoint 방향과 얼마나 다른 방향을 향하는지 나타내는 각도 오차이다. |
| `|Δsteering|` | 현재 steering과 이전 steering의 차이 절댓값이다. 조향이 급격히 바뀌면 커진다. |
| Terminal bonus / penalty | episode가 성공 또는 실패로 끝났을 때 추가로 주는 보상/벌점이다. |
| Success bonus | route completion이 기준 이상이면 주는 성공 보상이다. 기본값은 `+10`이다. |
| Failure penalty | 충돌이나 잘못된 heading 등에 주는 실패 벌점이다. 기본값은 `-10`이다. |
| Lane departure penalty | 차선 이탈에 주는 큰 벌점이다. 기본값은 `-50`이다. |
| Route waypoint | 목표 경로를 구성하는 점들의 목록이다. 차량은 이 waypoint들을 따라가야 한다. |
| Lane width | 차선 폭이다. lateral error를 차선 폭 기준으로 정규화할 때 쓴다. |
| Route completion | 목표 route 중 얼마나 진행했는지를 `0-1` 사이 값으로 나타낸다. |
| Success rate | 여러 episode 중 성공한 비율이다. |
| Mean lateral error | episode 동안 lateral error의 평균이다. 차선 중앙 유지 정도를 보여준다. |
| Mean heading error | episode 동안 heading error의 평균이다. 방향 유지 정도를 보여준다. |
| Steering smoothness metric | `mean_abs_steer_delta`처럼 조향 변화량 평균으로 계산한다. |
| Termination reason | episode가 왜 끝났는지 기록한 값이다. 예: `success`, `lane_departure`, `collision`, `timeout`. |

## Termination 용어

| 용어 | 간단한 설명 |
|---|---|
| Collision | 충돌 센서가 충돌을 감지한 상황이다. |
| Lane departure | 차량이 목표 차선 중심에서 허용 범위 이상 벗어난 상황이다. 실제 기본 기준은 `abs(lateral_error) > 0.3 * lane_width`이다. |
| Wrong heading | 차량 heading이 목표 route 방향과 90도 이상 다르게 향한 상황이다. |
| Route completion | route의 95% 이상을 따라가면 성공으로 종료한다. |
| Timeout | 최대 step 수를 넘겨 episode를 종료하는 조건이다. |
| Stuck | 차량 속도가 너무 낮은 상태가 오래 지속될 때 종료하는 조건이다. |
| Terminated | 성공/실패처럼 MDP상 자연 종료된 경우이다. |
| Truncated | timeout/stuck처럼 시간 제한 또는 운영상 잘라낸 종료이다. |

## 구현 구조 용어

| 용어 | 간단한 설명 |
|---|---|
| Gymnasium Env | 강화학습 환경 표준 인터페이스이다. `reset()`과 `step(action)`을 제공한다. |
| `CarlaLaneFollowingEnv` | CARLA를 Gymnasium 방식으로 감싼 핵심 환경 클래스이다. 위치: `carla_env/env.py`. |
| `reset()` | episode를 새로 시작한다. 차량/센서 생성, 날씨 적용, route 준비, 첫 observation 구성을 한다. |
| `step(action)` | action을 steering으로 바꾸고 CARLA를 한 tick 진행한 뒤 observation, reward, done, info를 반환한다. |
| `close()` | 환경을 닫고 actor를 정리한다. |
| `info` | 학습 입력은 아니지만 로그와 평가를 위해 반환하는 부가 정보이다. lateral error, heading error, success 등이 들어간다. |
| Actor cleanup | reset 전 이전 차량과 센서를 삭제해 중복 actor 문제를 막는 과정이다. |
| Synchronous mode | CARLA simulation을 고정 step으로 진행하는 모드이다. 학습 데이터와 센서 프레임을 안정적으로 맞추기 위해 사용한다. |
| `fixed_delta_seconds` | CARLA 한 tick의 시뮬레이션 시간이다. 기본값은 `0.1`초로 10Hz에 해당한다. |
| `RenderOffScreen` | 화면 창을 띄우지 않고 렌더링하는 실행 옵션이다. 서버/학습 환경에서 사용하기 좋다. |

## CARLA / Route / Spawn 용어

| 용어 | 간단한 설명 |
|---|---|
| Town11 | 학습에 사용하는 CARLA map이다. |
| Town12 | 새로운 map 일반화 평가에 사용하는 CARLA map이다. |
| Weather | CARLA의 날씨 preset이다. 예: `ClearNoon`, `CloudyNoon`, `WetNoon`. |
| Train weather pool | 학습 때 reset마다 샘플링하는 날씨 후보이다. 현재는 `ClearNoon`, `CloudyNoon` 중심이다. |
| Eval split | 평가 조건 묶음이다. `seen`, `unseen_weather`, `unseen_route`, `unseen_town`으로 나눈다. |
| Spawn point | CARLA map에서 차량을 생성할 수 있는 위치이다. |
| Valid spawn point | 이 프로젝트 task에 맞는 도로 구간으로 검증된 spawn point이다. |
| Random spawn | 매 episode 시작 위치를 무작위로 바꿔 특정 위치 과적합을 줄이는 방법이다. |
| Hero anchor | 큰 map에서 원하는 구역이 로드되도록 유지하는 anchor 차량이다. |
| Map streaming | CARLA large map에서 차량 주변 타일만 메모리에 로드하는 방식이다. |
| Town tile | large map을 나눈 지형 조각이다. hero anchor 주변 tile이 로드된다. |
| `spawn_config.json` | valid spawn, hero anchor mapping, episode length 등을 저장한 설정 파일이다. |
| `anchor_switch_every` | 몇 episode마다 hero anchor 위치를 바꿀지 정하는 설정이다. |

## 알고리즘 용어

| 용어 | 간단한 설명 |
|---|---|
| Stable-Baselines3, SB3 | PPO, DQN, TD3 같은 강화학습 알고리즘 구현을 제공하는 Python 라이브러리이다. |
| `CnnPolicy` | 이미지 입력을 CNN으로 처리하는 SB3 policy이다. |
| PPO | 안정적인 policy gradient 계열 알고리즘이다. continuous/discrete action 모두 사용할 수 있다. |
| DDPG | continuous action을 위한 off-policy actor-critic 알고리즘이다. 원 논문 baseline과 연결된다. |
| TD3 | DDPG를 개선한 continuous control 알고리즘이다. 과대평가를 줄이기 위해 twin critic 등을 사용한다. |
| DQN | discrete action을 위한 value-based 알고리즘이다. 각 action의 Q-value를 학습한다. |
| A2C | actor-critic 계열 알고리즘이다. policy와 value를 함께 학습한다. |
| On-policy | 현재 policy로 수집한 데이터를 주로 사용해 학습하는 방식이다. PPO, A2C가 대표적이다. |
| Off-policy | 예전 policy로 수집한 데이터도 replay buffer에서 다시 사용하는 방식이다. DQN, DDPG, TD3가 대표적이다. |
| Replay buffer | 과거 경험을 저장해두고 재사용하는 저장소이다. DDPG/TD3/DQN에서 중요하다. |
| Actor | 행동을 출력하는 policy network이다. |
| Critic | 현재 상태/행동의 가치를 평가하는 network이다. |
| Q-function | 어떤 상태에서 어떤 행동을 했을 때 기대되는 누적 보상을 예측하는 함수이다. |
| Exploration noise | continuous action에서 탐험을 위해 action에 더하는 노이즈이다. |
| ε-greedy | DQN에서 일정 확률로 랜덤 action을 선택해 탐험하는 방법이다. |
| Entropy coefficient, `ent_coef` | policy가 너무 빨리 한 행동에 고정되지 않도록 탐험성을 유지시키는 계수이다. 너무 크면 불안정할 수 있다. |
| `target_kl` | PPO에서 policy가 한 번에 너무 크게 바뀌지 않도록 제한하는 기준이다. |
| `learning_rate` | 신경망 파라미터를 업데이트하는 보폭이다. |
| `n_steps` | PPO/A2C에서 한 번 업데이트 전에 모으는 rollout step 수이다. |
| `batch_size` | 한 번 학습 업데이트에 사용하는 데이터 묶음 크기이다. |
| `buffer_size` | replay buffer에 저장할 수 있는 경험 수이다. RGB4는 메모리를 많이 사용한다. |
| Regularization | 모델이나 정책이 너무 극단적으로 학습되는 것을 완화하는 장치이다. 발표에서는 discrete action이 행동 후보를 제한해 암묵적 regularization처럼 작동할 수 있다고 설명한다. |
| Implicit regularization | 별도의 penalty를 추가하지 않아도 구조 자체가 학습을 안정화하는 효과이다. 11-bin action은 선택지를 줄여 탐색을 안정화할 수 있다. |
| Vicious cycle | 나쁜 경험이 buffer에 많이 쌓이고, 그 데이터로 더 나쁜 정책을 학습하는 악순환을 뜻한다. DDPG/TD3 실패 분석에서 사용한다. |

## 실험 운영 / 파일 용어

| 용어 | 간단한 설명 |
|---|---|
| Hyperparameter | 알고리즘이 학습으로 직접 찾는 값이 아니라 사람이 설정하는 값이다. 예: learning rate, batch size, ent_coef. |
| Grid search | 여러 hyperparameter 조합을 격자로 모두 돌려보는 방식이다. 이번 프로젝트에서는 실험 규모가 너무 커져서 범위 밖으로 두었다. |
| Resume | 학습이 중간에 끊겼을 때 마지막 checkpoint에서 이어서 학습하는 것이다. CARLA crash나 connection issue 대응에 필요했다. |
| Checkpoint | 학습 중간에 저장한 모델 파일이다. `checkpoint_XXXXX_steps.zip` 형태로 저장된다. |
| `checkpoint_XXXXX_steps.zip` | 특정 timestep까지 학습된 중간 모델이다. 실패 분석이나 resume에 사용한다. |
| `final.zip` | 해당 run의 마지막 모델 파일이다. 평가할 때 주로 사용한다. |
| `config.yaml` | 해당 run에 사용한 환경/알고리즘 설정을 저장한 파일이다. 재현성과 resume에 중요하다. |
| `training_state.json` | episode count, timestep 같은 학습 진행 상태를 저장하는 파일이다. resume 시 로그와 episode 번호를 이어가기 위해 사용한다. |
| `TIMESTAMP` | run directory 이름에 붙는 시간 기반 식별자이다. 여러 실험 결과가 덮어써지지 않게 한다. |
| TensorBoard log | SB3 학습 로그를 시각화하기 위한 로그 파일이다. reward, loss, episode length 등을 볼 수 있다. |
| Evaluation CSV | 평가 결과를 표 형태로 저장한 파일이다. 이후 plot이나 표 분석에 사용한다. |
| Collapse | 학습 중 reward나 episode length가 갑자기 떨어지는 현상이다. continuous action 분석에서 중요하다. |
| Action saturation | steering 출력이 `-0.5` 또는 `0.5` 같은 경계 근처에 자주 붙는 현상이다. 차선 이탈을 유발할 수 있다. |
| Connection issue | CARLA server와 Python client 연결이 끊기는 문제이다. 긴 학습에서 종종 발생할 수 있다. |
| Simulator crash | CARLA 자체가 종료되거나 멈추는 문제이다. 긴 run에서 checkpoint 저장이 필요한 이유이다. |

## 실험 ID 설명

### 실제 레포 기준 13개 config

| ID | 의미 |
|---|---|
| `O1_PPO_rgb1_cont` | PPO, continuous steering, RGB1, FOV 90 기준선 |
| `O2_PPO_rgb4_cont` | PPO, continuous steering, RGB4 frame stack, FOV 90 |
| `O3_PPO_rgb4int_cont` | PPO, continuous steering, RGB4 interval stack, FOV 90 |
| `O4_PPO_rgb4_cont_fov70` | PPO, continuous steering, RGB4, FOV 70 |
| `O5_PPO_rgb4_cont_fov110` | PPO, continuous steering, RGB4, FOV 110 |
| `B0_DDPG_rgb1_cont` | DDPG, continuous steering, RGB1 기준선 |
| `C1_DDPG_rgb4_cont` | DDPG, continuous steering, RGB4 |
| `C2_TD3_rgb4_cont` | TD3, continuous steering, RGB4 |
| `C3_PPO_rgb4_cont` | PPO, continuous steering, RGB4. 알고리즘 비교의 PPO 기준선 |
| `D0_PPO_rgb1_disc11` | PPO, discrete 11-bin, RGB1 |
| `D1_DQN_rgb4_disc11` | DQN, discrete 11-bin, RGB4 |
| `D2_A2C_rgb4_disc11` | A2C, discrete 11-bin, RGB4 |
| `D3_PPO_rgb4_disc11` | PPO, discrete 11-bin, RGB4 |

### 실험 그룹 용어

| 용어 | 설명 |
|---|---|
| Observation/FOV ablation | 알고리즘과 action은 고정하고 RGB1/RGB4/interval/FOV 변화만 비교하는 실험이다. |
| Algorithm comparison | observation과 action 조건을 맞추고 PPO/DDPG/TD3/DQN/A2C 차이를 보는 실험이다. |
| Action comparison | PPO 같은 공통 알고리즘을 기준으로 continuous와 discrete action 차이를 보는 실험이다. |
| Generalization evaluation | 학습 조건 밖에서도 성능이 유지되는지 보는 평가이다. |
| Ablation | 하나의 요소만 바꾸고 나머지는 고정해 그 요소의 영향을 분리해서 보는 실험 방식이다. |

## 결과 및 분석 용어

| 용어 | 간단한 설명 |
|---|---|
| Learning curve | 학습 step에 따라 reward나 episode length가 어떻게 변하는지 보여주는 그래프이다. |
| Train reward | 학습 중 episode에서 얻은 누적 보상이다. |
| Episode length | episode가 몇 step 동안 지속되었는지이다. 차선을 오래 유지하면 보통 길어진다. |
| Reward collapse | 학습 중 잘 되던 reward가 갑자기 떨어지는 현상이다. 보통 lane departure가 반복될 때 나타난다. |
| Evaluation CSV | 평가 episode별 결과를 저장한 CSV 파일이다. success, route completion, lateral error 등이 들어간다. |
| Heatmap | 실험 ID와 eval split을 행/열로 놓고 route completion이나 success rate를 색으로 표현하는 표이다. |
| Qualitative analysis | 숫자 지표가 아니라 주행 영상으로 좋고 나쁜 행동을 확인하는 분석이다. |
| Early training | 학습 초반 모델이다. steering이 흔들리거나 차선 이탈이 잦다. |
| Trained model | 학습이 어느 정도 진행된 모델이다. 차선 중앙 유지와 smooth steering을 기대한다. |
| Good case | lane center를 유지하고 안정적으로 경로를 따라가는 사례이다. |
| Failure case | lane departure, wrong heading, oscillation처럼 실패한 사례이다. |
| Oscillation | 차량이 차선 안에서 좌우로 크게 흔들리는 현상이다. |
| Smooth steering | 조향이 급격히 바뀌지 않고 부드럽게 이어지는 상태이다. |

## 실제 구현 클래스와 함수

### `carla_env/env.py`

| 이름 | 설명 |
|---|---|
| `CarlaLaneFollowingEnv` | CARLA lane following을 Gymnasium 환경으로 제공하는 메인 클래스이다. |
| `__init__` | config를 읽고 observation/action space, frame stack, reward weights 등을 초기화한다. |
| `reset` | episode를 시작한다. actor 정리, CARLA 연결, 날씨 적용, 차량/센서 spawn, 첫 observation 생성까지 수행한다. |
| `step` | action을 steering으로 변환하고 CARLA tick을 진행한 뒤 reward/termination/info를 계산한다. |
| `_cleanup_actors` | 이전 episode의 차량과 센서를 삭제한다. |
| `_ensure_connected`, `_connect` | CARLA server/world에 연결하고 Town과 synchronous mode를 설정한다. |
| `_apply_weather` | config의 weather pool 또는 weather preset을 CARLA world에 적용한다. |
| `_spawn_hero_anchor` | map streaming을 위해 hero anchor 차량을 생성하거나 기존 hero를 사용한다. |
| `_maybe_rotate_hero_anchor` | random spawn 모드에서 일정 episode마다 hero anchor 위치를 바꾼다. |
| `_load_spawn_config` | `configs/spawn_config.json`을 읽는다. |
| `_use_random_spawn` | 현재 config에서 random spawn 모드를 사용할 수 있는지 판단한다. |
| `_sample_training_spawn` | 현재 hero anchor가 커버하는 valid spawn 중 하나를 선택한다. |
| `_spawn_vehicle_and_sensors` | ego vehicle, RGB camera, collision sensor를 생성한다. |
| `_build_stacked_observation` | frame history에서 RGB1/RGB4 observation을 만든다. |
| `_action_to_steer` | continuous 또는 discrete action을 실제 steering float 값으로 바꾼다. |
| `_apply_vehicle_control` | fixed throttle과 steering을 CARLA `VehicleControl`로 적용한다. |
| `_read_observation` | camera queue에서 이미지를 읽고 frame history를 업데이트한다. |
| `_speed_mps` | 차량 속도를 m/s로 계산한다. |
| `_update_stationary_steps` | stuck 판정을 위해 저속 지속 step 수를 갱신한다. |
| `_build_info` | route, reward, termination, steering, speed 정보를 `info` 딕셔너리로 정리한다. |

### `carla_env/route_manager.py`

| 이름 | 설명 |
|---|---|
| `normalize_angle` | 각도를 `[-pi, pi]` 범위로 정규화한다. heading error 계산에 필요하다. |
| `TargetWaypoint` | 목표 route waypoint 하나의 위치, yaw, lane width를 담는 dataclass이다. |
| `RouteDefinition` | route ID, town, spawn, waypoint list 등 route 전체 정의를 담는다. |
| `RouteMetrics` | lateral error, heading error, route completion 등을 담는다. |
| `load_routes` | route JSON을 읽어 `RouteDefinition` 목록으로 변환한다. |
| `RouteManager` | route 선택, waypoint 생성, route metric 계산을 담당한다. |
| `select_route` | config의 route_id가 있으면 고정 route를, 없으면 route 목록에서 random 선택한다. |
| `prepare_route` | 고정 route 파일 기반으로 waypoint list를 준비한다. |
| `prepare_dynamic_route` | random spawn index에서 episode 길이만큼 waypoint를 동적으로 생성한다. |
| `start_transform` | ego vehicle을 spawn할 시작 위치를 반환한다. |
| `metrics` | 현재 차량 위치와 target waypoint를 비교해 lateral/heading error와 route completion을 계산한다. |
| `compute_route_completion` | 현재 closest waypoint index를 기준으로 route 진행률을 계산한다. |

### `carla_env/reward.py`

| 이름 | 설명 |
|---|---|
| `RewardWeights` | reward 가중치와 terminal reward 값을 담는 dataclass이다. |
| `RewardBreakdown` | total, lane, heading, smooth, terminal reward를 분리해서 담는다. |
| `build_reward_weights` | config의 `reward` 섹션을 읽어 `RewardWeights`를 만든다. |
| `compute_lane_following_reward` | lateral/heading/smoothness/terminal 항을 합쳐 한 step reward를 계산한다. |

### `carla_env/termination.py`

| 이름 | 설명 |
|---|---|
| `TerminationResult` | terminated, truncated, success, lane_departure, reason 등을 담는다. |
| `check_termination` | collision, lane departure, wrong heading, success, timeout, stuck 여부를 판단한다. |

### `carla_env/sensors.py`

| 이름 | 설명 |
|---|---|
| `CameraSensor` | RGB camera sensor를 생성하고 이미지 queue를 관리한다. |
| `CameraSensor.spawn` | CARLA RGB camera blueprint를 차량에 attach한다. |
| `CameraSensor._on_image` | CARLA raw image를 RGB numpy array로 변환해 queue에 넣는다. |
| `CameraSensor.get_observation` | queue에서 최신 observation을 꺼낸다. |
| `CollisionSensor` | 충돌 센서를 생성하고 충돌 여부를 기록한다. |
| `CollisionSensor.reset` | episode 시작 시 충돌 플래그를 초기화한다. |

### 학습/평가 스크립트

| 이름 | 설명 |
|---|---|
| `train_ppo_continuous.py` | PPO continuous steering 학습 스크립트이다. resume 옵션을 지원한다. |
| `train_ppo_discrete.py` | PPO discrete 11-bin 학습 스크립트이다. |
| `train_ddpg.py` | DDPG continuous 학습 스크립트이다. |
| `train_td3.py` | TD3 continuous 학습 스크립트이다. |
| `train_dqn.py` | DQN discrete 학습 스크립트이다. |
| `train_a2c_discrete.py` | A2C discrete 학습 스크립트이다. |
| `CarlaProgressCallback` | episode 종료마다 reward, length, completion, reason 등을 출력하고 `training_state.json`을 저장한다. |
| `CheckpointCallback` | 일정 step마다 `checkpoint_XXXXX_steps.zip`을 저장하는 SB3 callback이다. |
| `eval/evaluate.py` | 학습된 단일 모델을 deterministic policy로 평가하고 CSV를 저장한다. |
| `eval/evaluate_checkpoints.py` | run directory의 checkpoint들을 순서대로 평가해 학습 곡선용 CSV를 만든다. |
| `eval/plot_results.py` | 평가 CSV를 표/그래프로 요약한다. |
| `visualization/plot_learning_curves.py` | 학습 reward와 episode length curve를 그린다. |
| `eval/record_video.py` | 평가 주행 영상을 저장한다. |
| `visualization/record_early.py`, `record_late.py` | 학습 초반/후반 주행 비교 영상을 만들기 위한 스크립트이다. |

## 교수님 질문 대응용 짧은 답변

| 질문 | 답변 예시 |
|---|---|
| 왜 RGB 이미지만 사용했나요? | 실제 자율주행처럼 센서 관측 기반으로 학습시키기 위해서입니다. 위치나 lateral error는 시뮬레이터 내부 정보라 policy에는 넣지 않고, 보상과 평가에만 사용했습니다. |
| 왜 throttle은 고정했나요? | 속도 제어까지 넣으면 문제가 커지기 때문에, 이번 프로젝트는 steering에 따른 차선 유지 성능 비교에 집중했습니다. |
| 왜 MDP가 아니라 POMDP에 가깝나요? | CARLA 내부 state는 완전하지만 agent는 전방 RGB 이미지만 보기 때문에 실제 상태의 일부만 관측합니다. |
| lateral error를 observation에 넣지 않나요? | 넣지 않습니다. agent는 이미지로만 판단하고, lateral error는 reward와 metric 계산에만 사용합니다. |
| 왜 discrete action이 필요했나요? | continuous steering은 세밀하지만 탐색 공간이 커서 학습이 불안정할 수 있습니다. discrete 11-bin은 선택지를 제한해 더 안정적으로 탐색할 수 있습니다. |
| 왜 DDPG/TD3가 실패할 수 있나요? | 초기 실패 경험이 replay buffer를 많이 차지하면 Q-function이 나쁜 정책을 강화하는 악순환이 생길 수 있습니다. |
| 왜 random spawn을 썼나요? | 특정 시작 위치에만 맞춰지는 과적합을 줄이고, 다양한 route 구간에서 학습하게 하기 위해서입니다. |
| hero anchor는 왜 필요한가요? | CARLA large map은 hero 주변 tile만 안정적으로 로드하는 특성이 있어, 학습 구간이 로드되도록 anchor를 유지했습니다. |
| 결과에서 reward만 보면 되나요? | 아닙니다. reward와 함께 episode length, route completion, success rate, termination reason을 같이 봐야 실제 주행 품질을 알 수 있습니다. |
