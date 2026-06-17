# 최종발표 1-13쪽 발표 대본과 제스처

기준 파일: `강화학습개론 최종발표_이지훈_최지욱_영상삭제.pptx`

목표 톤: 대학생이 교수님께 설명하는 수준. 전문용어를 숨기지는 않되, 처음 나올 때는 “이 프로젝트에서 무슨 뜻인지”를 짧게 풀어 말한다. 너무 논문 발표처럼 딱딱하게 읽기보다, “왜 이렇게 설계했는지”를 자연스럽게 설명한다.

## 공통 발표 팁

- 한 슬라이드에서 모든 텍스트를 읽지 말고, 핵심 문장 1개를 먼저 말한 뒤 표나 구조도를 짚는다.
- 교수님이 강화학습/CARLA를 완전히 잘 안다고 가정하지 않는다. `MDP`, `POMDP`, `reward`, `termination`, `hero anchor`는 처음 나올 때 한 문장으로 풀어준다.
- 실험 개수 질문이 나오면: “PPT에서는 결과 비교에 사용한 대표 조건을 중심으로 정리했고, 실제 레포에는 확장 config까지 포함해 13개가 있습니다”라고 답한다.
- 보상 가중치 질문이 나오면: “슬라이드의 핵심은 수식 구조이고, 실제 값은 config에서 조정 가능하게 구현했습니다”라고 답한다.

## 1쪽. 제목

**핵심 메시지:** CARLA에서 RGB 이미지 기반 lane following을 강화학습으로 구현하고, MDP 정의와 알고리즘 선택이 성능에 주는 영향을 비교했다.

**발표 대본**

안녕하세요. 강화학습개론 최종발표를 맡은 이지훈, 최지욱입니다.

저희 프로젝트 주제는 `CARLA 기반 Lane Following 강화학습`입니다. 전체 자율주행을 모두 다루기보다는, 전방 카메라 이미지만 보고 차선 중앙을 따라가는 lane following 문제로 범위를 좁혔습니다.

이번 발표에서는 단순히 “차가 잘 갔는가”만 보는 것이 아니라, observation을 어떻게 정의했는지, action space를 continuous로 둘지 discrete로 둘지, 그리고 PPO, DDPG, TD3, DQN, A2C 같은 알고리즘 선택이 학습 안정성과 일반화 성능에 어떤 영향을 주는지 설명드리겠습니다.

**제스처 / 포인터**

- 시작할 때 제목 중앙을 짚는다.
- “전방 카메라 이미지만”이라고 말할 때 손으로 눈앞/카메라 방향을 가볍게 가리킨다.
- “비교”라고 말할 때 부제의 `MDP`, `알고리즘`, `일반화` 부분을 순서대로 짚는다.

**전환 멘트**

먼저 전체 발표 흐름을 간단히 보여드리겠습니다.

## 2쪽. 목차

**핵심 메시지:** 문제 정의, 구현 구조, 학습/평가 루틴, 실험 설계, 결과 분석 순서로 발표한다.

**발표 대본**

발표는 크게 일곱 부분으로 구성했습니다.

먼저 프로젝트 목적과 연구 질문을 설명하고, 그다음 이 문제를 강화학습의 MDP 관점에서 어떻게 정의했는지 말씀드리겠습니다.

이후에는 CARLA 시뮬레이터를 Gymnasium 환경으로 감싸고 Stable-Baselines3 알고리즘을 연결한 구현 구조를 설명하겠습니다. 그리고 학습과 평가 루틴, 실험 설계, 결과 및 실험 운영 내용을 차례로 설명한 뒤 결론으로 마무리하겠습니다.

**제스처 / 포인터**

- 목차 번호를 위에서 아래로 천천히 훑는다.
- `MDP 문제 정의`, `구현 구조`, `전체 실험 설계` 세 항목에서 잠깐 멈춰 강조한다.
- 너무 오래 머무르지 말고 20-30초 안에 넘긴다.

**전환 멘트**

먼저 왜 전체 자율주행이 아니라 lane following으로 문제를 제한했는지부터 설명드리겠습니다.

## 3쪽. 프로젝트 목표

**핵심 메시지:** 최고 성능 하나를 찾는 것이 아니라, observation/action/algorithm/generalization의 영향을 비교 가능한 형태로 만드는 것이 목표이다.

**발표 대본**

자율주행 전체 task는 신호등, 보행자, 다른 차량, 경로 계획까지 포함되어서 수업 프로젝트 범위에서는 너무 복잡합니다. 그래서 저희는 문제를 lane following으로 제한했습니다.

구체적으로는 agent가 전방 RGB 카메라 이미지만 입력으로 받고, 차량의 steering만 제어합니다. throttle은 0.35로 고정했습니다. 이렇게 하면 속도 제어 문제를 분리하고, 조향 정책이 차선을 얼마나 잘 따라가는지에 집중할 수 있습니다.

저희 목표는 단순히 가장 높은 점수를 얻는 모델 하나를 찾는 것이 아니라, 네 가지 질문을 비교하는 것입니다. 첫째, RGB 한 장과 여러 장의 frame stack이 학습에 어떤 차이를 만드는가. 둘째, continuous action과 discrete action은 어떤 차이가 있는가. 셋째, PPO, DDPG, TD3, DQN, A2C 알고리즘은 같은 환경에서 어떻게 다르게 학습되는가. 마지막으로 학습한 route와 다른 날씨, 다른 route, 다른 town에서도 일반화가 되는가입니다.

**제스처 / 포인터**

- 왼쪽의 프로젝트 목표 영역을 먼저 짚고, 오른쪽 연구 질문 Q1-Q4로 시선을 이동한다.
- “RGB 이미지만”에서는 카메라 입력을, “steering만”에서는 핸들을 돌리는 손동작을 작게 한다.
- Q1-Q4는 손가락 네 개로 세면서 말하면 교수님이 구조를 따라오기 쉽다.

**질문 대비**

- 왜 throttle을 고정했냐고 물으면: “속도 제어까지 넣으면 action space가 커지기 때문에, 이번에는 steering 기반 차선 유지 비교에 집중했습니다.”

**전환 멘트**

이제 이 lane following 문제를 강화학습 문제로 어떻게 정의했는지 보겠습니다.

## 4쪽. MDP 문제 정의 1/2: State, Observation, Action

**핵심 메시지:** CARLA 내부 state는 완전하지만 policy는 RGB 이미지만 보기 때문에 POMDP에 가깝다.

**발표 대본**

강화학습에서는 문제를 state, observation, action, reward, transition, termination으로 정리할 수 있습니다.

여기서 중요한 점은 CARLA 내부에는 차량 위치, 속도, 지도, route, 날씨 같은 완전한 state가 존재하지만, 저희 policy가 그 정보를 직접 받지는 않는다는 것입니다. Policy가 실제로 받는 observation은 전방 RGB 이미지입니다.

그래서 엄밀히 말하면 이 문제는 전체 state를 다 보는 MDP라기보다, 일부 관측만 보고 판단하는 POMDP에 가깝습니다. 다만 구현과 발표에서는 observation-based MDP로 근사해서 설명했습니다.

Action은 steering만 사용했습니다. Continuous action에서는 `-0.5`부터 `0.5`까지의 연속 조향값을 내고, discrete action에서는 슬라이드 아래처럼 11개의 조향 후보 중 하나를 선택합니다. RGB4는 최근 이미지 4장을 쌓아서, 단일 이미지보다 시간 정보를 조금 더 주기 위한 설정입니다.

**제스처 / 포인터**

- `State` 박스를 짚으며 “CARLA 내부에는 존재”라고 말한다.
- `Observation`으로 이동하며 “하지만 policy가 보는 것은 이것뿐”이라고 강조한다.
- `Action`과 11-bin 배열을 짚으며 continuous/discrete 차이를 손으로 넓은 범위와 칸 나누기처럼 표현한다.

**질문 대비**

- lateral error를 policy가 보냐고 물으면: “보지 않습니다. lateral error는 reward와 metric 계산에만 쓰고, policy input은 RGB image only입니다.”

**전환 멘트**

그럼 agent가 어떤 행동을 좋은 행동으로 배우는지, reward와 종료 조건을 보겠습니다.

## 5쪽. MDP 문제 정의 2/2: Reward, Termination, Transition

**핵심 메시지:** reward는 차선 중앙, 진행 방향, 부드러운 조향, 성공/실패 종료를 반영한다.

**발표 대본**

Reward는 lane following의 목표를 직접 반영하도록 구성했습니다.

기본적으로 매 step마다 base reward를 주고, 차선 중앙에서 옆으로 벗어나는 lateral error가 커지면 penalty를 줍니다. 또 차량 방향이 목표 route 방향과 달라지는 heading error에도 penalty를 줍니다. 마지막으로 steering이 갑자기 크게 바뀌면 smoothness penalty를 줘서 조향이 너무 흔들리지 않도록 했습니다.

그리고 episode가 끝날 때 성공이면 bonus, 충돌이나 차선 이탈 같은 실패면 penalty를 줍니다. 슬라이드에 있는 가중치는 구조를 이해하기 위한 값이고, 실제 구현에서는 config에서 조정할 수 있게 되어 있습니다.

중요한 점은 lateral error와 heading error가 policy input은 아니라는 점입니다. Agent는 RGB 이미지만 보고 행동하고, 이 오차들은 CARLA와 route waypoint를 이용해 reward, termination, metric 계산에만 사용합니다.

종료 조건은 collision, lane departure, wrong heading, route completion, timeout, stuck입니다. Transition은 저희가 직접 모델링하지 않고, CARLA simulator dynamics가 차량 물리와 다음 화면을 계산합니다.

**제스처 / 포인터**

- reward 수식의 각 줄을 위에서 아래로 짚는다.
- “policy input이 아니라” 문장을 말할 때 슬라이드 중앙의 강조 문장을 손으로 가리킨다.
- termination 조건은 원형 bullet을 왼쪽에서 오른쪽으로 빠르게 훑는다.

**질문 대비**

- reward에 speed가 없냐고 물으면: “throttle을 고정했기 때문에 speed reward를 주면 agent가 직접 제어하지 못하는 요소가 섞일 수 있어 제외했습니다.”

**전환 멘트**

이제 이 MDP 정의를 실제 코드 구조로 어떻게 연결했는지 설명드리겠습니다.

## 6쪽. 전체 구현 구조

**핵심 메시지:** CARLA를 Gymnasium 환경으로 감싸서 SB3 알고리즘이 표준 RL loop로 학습할 수 있게 했다.

**발표 대본**

전체 구현 구조는 네 부분으로 볼 수 있습니다.

가장 왼쪽은 CARLA Simulator입니다. 여기서 차량 물리, 카메라 센서, 충돌 센서, 날씨, route waypoint가 제공됩니다.

중앙의 `Gymnasium Env`, 즉 `CarlaLaneFollowingEnv`가 핵심 adapter 역할을 합니다. CARLA의 복잡한 상태를 강화학습에서 쓰는 `reset`, `step` API로 바꾸고, observation, reward, done, info를 만들어줍니다.

오른쪽은 Stable-Baselines3 agent입니다. 같은 환경에 PPO, DDPG, TD3, DQN, A2C를 연결해서 알고리즘별로 학습했습니다.

마지막으로 결과는 checkpoint, log, evaluation CSV, learning curve, video 형태로 저장되도록 구성했습니다. 이 구조 덕분에 알고리즘만 바꾸어도 동일한 환경과 동일한 평가 기준으로 비교할 수 있습니다.

**제스처 / 포인터**

- 왼쪽 CARLA 박스에서 중앙 Gymnasium 박스, 오른쪽 SB3 Agent, 아래 Outputs 순서로 화살표를 따라간다.
- “adapter 역할”이라고 할 때 중앙 박스를 두 번 가볍게 짚는다.
- 알고리즘 이름은 다 읽되 빠르게 지나가고, “같은 환경에 연결”을 강조한다.

**질문 대비**

- 왜 Gymnasium으로 감쌌냐고 물으면: “SB3가 Gymnasium 형식의 환경을 기대하기 때문에, CARLA를 표준 강화학습 인터페이스로 변환했습니다.”

**전환 멘트**

다음은 이 Gymnasium 환경 내부가 실제로 어떤 모듈로 움직이는지입니다.

## 7쪽. 환경 내부 동작 구조

**핵심 메시지:** `CarlaLaneFollowingEnv`는 config와 CARLA world를 받아 observation/reward/done/info를 만드는 중심 모듈이다.

**발표 대본**

환경 내부를 조금 더 자세히 보면, 입력으로는 config 파일, route JSON, spawn config, CARLA world가 들어옵니다.

중앙의 `CarlaLaneFollowingEnv` 안에서는 여러 모듈이 역할을 나눕니다. `RouteManager`는 목표 route waypoint를 기준으로 lateral error, heading error, route completion을 계산합니다. `CameraSensor`는 전방 RGB 이미지를 받아 observation을 만들고, `CollisionSensor`는 충돌 여부를 감지합니다.

`reward.py`는 앞에서 설명한 보상 항을 계산하고, `termination.py`는 collision, lane departure, timeout 같은 종료 조건을 판정합니다.

출력은 policy가 실제로 받는 RGB stack observation, reward, terminated/truncated, 그리고 평가용 info입니다. 여기서 다시 강조할 점은 route metric은 policy input이 아니라 reward와 평가 지표 계산에만 쓰인다는 것입니다.

**제스처 / 포인터**

- 왼쪽 INPUT 영역을 손바닥으로 묶어 보여주고, 중앙 모듈들로 이동한다.
- `RouteManager`, `CameraSensor`, `CollisionSensor`를 하나씩 짚는다.
- 마지막 문장에서는 하단 강조 문장을 가리키며 천천히 말한다.

**질문 대비**

- RouteManager가 왜 필요하냐고 물으면: “CARLA의 현재 차선만 보는 것이 아니라, 미리 정한 target route 기준으로 오차와 진행률을 계산하기 위해 필요합니다.”

**전환 멘트**

다음 슬라이드는 구현하면서 가장 중요했던 CARLA large map 문제와 spawn 구조입니다.

## 8쪽. Spawn Point와 Hero Anchor 구성

**핵심 메시지:** random spawn을 유지하면서도 CARLA map streaming 문제를 해결하기 위해 hero anchor mapping을 구현했다.

**발표 대본**

이 부분은 저희 프로젝트에서 구현 기여도가 큰 부분입니다.

학습을 공정하게 하려면 매 episode를 같은 위치에서만 시작하면 안 됩니다. 그래서 random spawn을 사용하고 싶었습니다. 그런데 CARLA의 Town11, Town12처럼 큰 map에서는 전체 map이 항상 다 로드되는 것이 아니라, hero vehicle 주변 tile만 안정적으로 로드되는 문제가 있었습니다.

그래서 먼저 `spawn_config.json`을 만들고, 유효한 spawn point 목록을 확보했습니다. 그다음 각 spawn point가 안정적으로 로드될 수 있도록 대응되는 hero anchor를 매핑했습니다.

학습 episode마다 random spawn을 선택하되, 해당 spawn에 맞는 hero 위치를 유지해서 필요한 Town tile이 로드되도록 했습니다. 이 방식으로 특정 시작 위치 과적합을 줄이면서도 reset과 sensor spawn이 안정적으로 되도록 만들었습니다.

**제스처 / 포인터**

- 중앙의 1-6 흐름을 위에서 아래로 손가락으로 따라간다.
- “큰 맵”이라고 말할 때 슬라이드 오른쪽 bullet의 `Town11,12`를 짚는다.
- “random spawn은 유지, map loading은 안정화”를 말할 때 양손으로 두 목표를 균형 있게 보여준다.

**질문 대비**

- hero anchor가 agent 차량이냐고 물으면: “아닙니다. 실제로 학습하는 ego 차량과 별도로, map streaming을 안정화하기 위한 anchor 역할입니다.”

**전환 멘트**

이제 이 환경을 이용해서 실제 학습이 어떤 순서로 진행되는지 보겠습니다.

## 9쪽. 학습 루틴

**핵심 메시지:** 모든 알고리즘은 같은 CARLA 환경과 같은 학습 흐름을 사용하고, train script만 알고리즘별로 나뉜다.

**발표 대본**

학습 루틴은 모든 알고리즘에서 공통입니다.

먼저 CARLA server를 `RenderOffScreen` 옵션으로 실행합니다. 그다음 Town을 load하고 hero anchor를 유지한 상태에서, 실행할 experiment config를 선택합니다.

알고리즘별 train script를 실행하면 environment reset이 일어나고, vehicle과 sensor가 생성됩니다. 이후 SB3 learn loop에서 policy가 observation을 보고 action을 예측하고, env가 `step(action)`을 수행하면서 reward와 done을 반환합니다.

학습 중에는 callback과 checkpoint를 통해 중간 모델을 저장하고, 마지막에는 `final.zip`을 저장합니다. 결과는 `results/checkpoints/{continuous, discrete}/TIMESTAMP/` 구조로 관리했습니다.

**제스처 / 포인터**

- 1번부터 8번까지 세로 흐름을 천천히 따라간다.
- 오른쪽 train script 목록은 “알고리즘별로 나누어져 있습니다”라고 말하며 한 번만 짚는다.
- 저장 경로는 마지막에 짚어서 재현성/관리 구조를 강조한다.

**질문 대비**

- resume은 어떻게 하냐고 물으면: “checkpoint zip과 config, training_state를 함께 저장해서 중간 종료 시 마지막 checkpoint부터 이어 학습할 수 있게 했습니다.”

**전환 멘트**

학습된 모델은 같은 환경에서 별도 평가 루틴으로 비교했습니다.

## 10쪽. 평가 루틴

**핵심 메시지:** 학습과 같은 env를 deterministic policy로 실행하고, 여러 eval split에서 CSV와 그래프로 비교한다.

**발표 대본**

평가는 학습과 같은 환경을 사용하지만, 목적은 학습이 아니라 성능 측정입니다.

`evaluate.py`는 학습된 단일 모델을 여러 episode 실행해서 CSV로 저장합니다. `evaluate_checkpoints.py`는 checkpoint별로 평가해서 학습이 진행되며 성능이 어떻게 변했는지 볼 수 있게 합니다. 이후 `plot_results.py`와 `plot_learning_curves.py`로 평가 결과와 learning curve를 시각화합니다.

평가 조건은 네 가지로 나누었습니다. Seen은 학습 조건과 같은 Town11 route/weather입니다. Unseen Weather는 route는 같지만 날씨를 WetNoon처럼 바꾼 조건입니다. Unseen Route는 Town11 안에서 학습하지 않은 route이고, Unseen Town은 Town12로 map 자체를 바꾼 조건입니다.

이렇게 나눈 이유는 모델이 단순히 학습 route를 외운 것인지, 아니면 새로운 조건에서도 lane following 행동을 유지하는지 확인하기 위해서입니다.

**제스처 / 포인터**

- 왼쪽 script 목록을 위에서 아래로 짚는다.
- 오른쪽 split 4개는 난이도가 올라가는 느낌으로 `Seen`에서 `Unseen Town`까지 이동한다.
- “일반화”라는 말에서 오른쪽 split 전체를 크게 묶어 보여준다.

**질문 대비**

- deterministic policy가 뭐냐고 물으면: “평가 때는 랜덤 탐험을 줄이고, 학습된 정책이 가장 선택할 만한 행동을 고르게 하는 방식입니다.”

**전환 멘트**

이제 어떤 실험들을 설계했는지, 먼저 observation과 FOV 비교부터 보겠습니다.

## 11쪽. 전체 실험 설계 1/2: Observation / FOV

**핵심 메시지:** PPO와 continuous action을 고정하고, observation과 camera FOV만 바꿔 영향만 분리해서 본다.

**발표 대본**

첫 번째 실험 축은 observation과 FOV입니다.

여기서는 알고리즘을 PPO로, action을 continuous steering으로 고정했습니다. 이렇게 해야 성능 차이가 알고리즘 때문인지 action space 때문인지 섞이지 않고, observation 설계와 시야각 차이의 영향만 비교할 수 있습니다.

RGB1은 현재 프레임 한 장만 보는 조건이고, RGB4는 최근 네 장을 쌓아서 시간 정보를 일부 제공합니다. FOV는 카메라 시야각으로, 좁은 FOV는 앞쪽을 더 집중해서 보지만 주변 도로 맥락이 줄어들 수 있고, 넓은 FOV는 곡률이나 차선 방향을 더 일찍 볼 수 있습니다.

PPT에는 발표 핵심 조건 중심으로 표를 넣었고, 실제 레포 config 기준으로는 interval frame stack 조건까지 포함해 observation/FOV 비교가 관리됩니다. 중요한 것은 한 번에 모든 것을 바꾸지 않고, 비교 축을 분리했다는 점입니다.

**제스처 / 포인터**

- 표의 `Algorithm`과 `Action` 열을 먼저 짚으며 “고정”이라고 말한다.
- 그다음 `Observation`, `FOV` 열로 이동하며 “여기만 바꿉니다”라고 말한다.
- FOV 설명 때 손으로 좁은 시야와 넓은 시야를 간단히 표현한다.

**질문 대비**

- RGB4가 항상 좋아야 하냐고 물으면: “반드시 그렇지는 않습니다. 시간 정보는 늘지만 입력 차원도 커져서 학습 난도가 올라갈 수 있습니다.”

**전환 멘트**

다음은 observation을 어느 정도 고정하고, 알고리즘과 action space를 비교한 실험입니다.

## 12쪽. 전체 실험 설계 2/2: Algorithm / Action

**핵심 메시지:** continuous 계열과 discrete 계열을 나누고, 알고리즘별 학습 안정성과 주행 품질을 비교한다.

**발표 대본**

두 번째 실험 축은 algorithm과 action space입니다.

Continuous action 쪽에서는 DDPG, TD3, PPO를 비교했습니다. Continuous steering은 미세한 조향이 가능하다는 장점이 있지만, 탐색 공간이 넓어서 학습이 불안정할 수 있습니다.

Discrete action 쪽에서는 DQN, A2C, PPO를 비교했습니다. 여기서는 steering을 11개의 후보로 제한합니다. 조향이 계단식으로 변할 수 있다는 단점은 있지만, agent가 탐색해야 하는 행동 공간이 줄어들기 때문에 학습이 더 안정적일 수 있습니다.

특히 PPO는 continuous와 discrete 양쪽에 모두 적용할 수 있어서, action space 자체의 영향을 비교하는 기준으로도 사용할 수 있습니다. 이 표의 목적은 단순히 알고리즘 이름을 나열하는 것이 아니라, 같은 lane following 환경에서 어떤 방식의 action 정의가 더 안정적으로 학습되는지 확인하는 것입니다.

**제스처 / 포인터**

- 왼쪽 `Continuous` 영역을 먼저 짚고, 오른쪽 `Discrete` 영역으로 넘어간다.
- “연속값”에서는 손을 부드럽게 움직이고, “11개 후보”에서는 손가락으로 칸을 나누는 제스처를 한다.
- 마지막에는 PPO가 양쪽에 있다는 점을 표에서 가리킨다.

**질문 대비**

- DDPG와 TD3는 왜 넣었냐고 물으면: “DDPG는 카메라 기반 lane following 선행 아이디어와 연결되고, TD3는 DDPG 개선형이라 continuous control 비교군으로 적합했습니다.”

**전환 멘트**

이 실험들을 연구 질문과 연결해서 정리하면 다음 세 축으로 볼 수 있습니다.

## 13쪽. 실험 그룹별 목적

**핵심 메시지:** 실험을 무작정 늘린 것이 아니라 Q1-Q4에 대응하는 세 축으로 설계했다.

**발표 대본**

이 슬라이드는 앞의 실험 설계가 왜 필요한지 정리한 것입니다.

첫 번째 축은 observation과 FOV입니다. RGB1과 RGB4, 그리고 FOV 차이를 통해 카메라 입력 설계가 학습에 미치는 영향을 봅니다. 이는 연구 질문 Q1에 해당합니다.

두 번째 축은 action과 algorithm입니다. Continuous에서는 DDPG, TD3, PPO를 보고, discrete에서는 DQN, A2C, PPO를 봅니다. 또한 continuous와 discrete 11-bin을 비교해서 action space 자체가 안정성에 어떤 영향을 주는지도 확인합니다. 이는 Q2와 Q3에 해당합니다.

세 번째 축은 generalization입니다. 같은 조건에서만 잘 달리는지, 아니면 unseen weather, unseen route, unseen town에서도 lane following이 유지되는지 봅니다. 이는 Q4에 해당합니다.

정리하면, 모든 hyperparameter 조합을 grid search한 것이 아니라, observation, action, algorithm, generalization이라는 질문에 맞춰 비교 가능한 실험 구조를 만든 것입니다. PPT에는 대표 결과 비교 중심으로 정리했고, 실제 레포에는 확장 config까지 포함해 관리했습니다.

**제스처 / 포인터**

- 세 개의 큰 축 카드를 왼쪽부터 오른쪽으로 짚는다.
- Q1, Q2/Q3, Q4와 연결될 때 손가락으로 질문 번호를 세듯이 말한다.
- 마지막 문장에서는 슬라이드 전체를 한 번 크게 묶어 보여주며 “비교 가능한 구조”를 강조한다.

**질문 대비**

- 왜 모든 조합을 다 안 했냐고 물으면: “모든 조합을 grid search하면 실험량이 너무 커지고 비교 해석이 어려워져서, 연구 질문에 직접 연결되는 축만 분리했습니다.”
- PPT의 10개/실제 13개 차이를 물으면: “발표 표는 대표 결과 비교 중심이고, 실제 config에는 interval stack과 추가 FOV/baseline 조건까지 포함되어 13개가 있습니다.”

**전환 멘트**

이제 다음 부분부터는 이 실험을 실제로 운영하면서 얻은 학습 결과와, CARLA 학습 중 발생한 resume 및 안정화 이슈를 설명드리겠습니다.
