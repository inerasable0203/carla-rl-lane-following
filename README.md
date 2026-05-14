# CARLA RL Lane Following

CARLA simulator lane-following project for comparing MDP choices and RL
algorithms. The first target is a small, reproducible Gymnasium-style
environment that can run random rollouts and train PPO with continuous and
discrete steering actions.

The detailed implementation spec is tracked in
`carla_lane_following_rl_implementation_spec.md`.

## Target runtime

- Ubuntu with Python 3.8
- CARLA simulator 0.9.14
- CARLA Python API package `carla==0.9.14`
- Stable-Baselines3 PPO for continuous and discrete steering experiments
- Training town: `Town11`
- Unseen-town evaluation: `Town12` (CARLA AdditionalMaps may be required)

## Goals

- Connect to a running CARLA server.
- Spawn an ego vehicle with a front RGB camera and collision sensor.
- Expose `reset()` and `step()` through a Gymnasium environment.
- Use only RGB images as policy input; route/vehicle state is used only for
  reward, termination, metrics, and logging.
- Follow a target route waypoint list instead of nearest-lane reward.
- Run random steering rollouts and save logs or videos.
- Train PPO continuous and PPO discrete with Stable-Baselines3.
- Compare reward, route completion, lateral error, heading error, collision,
  lane departure, and episode length.

## Project structure

```text
configs/              YAML configs for env and training
carla_env/            Gymnasium CARLA lane-following environment
routes/               Town11/Town12 route templates
train/                PPO training entrypoints
eval/                 Evaluation and video recording scripts
scripts/              Connection test and random rollout utilities
results/              Local logs, figures, videos, and checkpoints
docs/                 MDP notes and reference repository notes
```

## Setup

Clone the repository, create a Python 3.8 environment, then install the pinned
dependencies:

```bash
git clone https://github.com/jihun-1891/carla-rl-lane-following.git
cd carla-rl-lane-following

python3.8 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

This installs `carla==0.9.14`, but it does not install the CARLA simulator
itself. Install or unpack the CARLA 0.9.14 simulator separately on the machine
that will run the server.

More Ubuntu-specific notes are in `docs/setup_ubuntu.md`.

## CARLA server

Start the CARLA 0.9.14 simulator before running environment scripts.

On Ubuntu:

```bash
./CarlaUE4.sh -carla-rpc-port=2000
```

On Windows this is usually done from the CARLA install directory:

```bash
CarlaUE4.exe -carla-rpc-port=2000
```

The default config expects CARLA 0.9.14 at `127.0.0.1:2000`. Keep the simulator
version and Python package version matched.

## Quick checks without CARLA

These checks verify the repository structure, Python syntax, config loading, and
route JSON templates. They do not require the CARLA simulator to be running.

```bash
python -m compileall carla_env train eval scripts
python scripts/validate_routes.py
python -c "from carla_env.config import load_config; print(load_config('configs/env_town11_train.yaml')['carla']['town'])"
```

Expected route validation output should list the Town11 training route, Town11
unseen route, and Town12 evaluation route templates.

## Quick checks with CARLA

Check client-server connectivity:

```bash
python scripts/check_carla_connection.py --config configs/env_town11_train.yaml --check-maps
```

Validate that route templates can generate CARLA waypoints:

```bash
python scripts/validate_routes.py --with-carla
```

Run a short random rollout:

```bash
python scripts/random_rollout.py --config configs/env_town11_train.yaml --steps 100
```

Save a rollout video:

```bash
python scripts/random_rollout.py --config configs/env_town11_train.yaml --steps 200 --save-video results/videos/random_rollout.mp4
```

## Training

Continuous steering PPO:

```bash
python train/train_ppo_continuous.py --config configs/ppo_continuous.yaml
```

Discrete steering PPO:

```bash
python train/train_ppo_discrete.py --config configs/ppo_discrete.yaml
```

Training logs are written under `results/logs/`, and checkpoints are written
under `results/checkpoints/`.

## Evaluation

```bash
python eval/evaluate.py --model results/checkpoints/ppo_continuous.zip --config configs/eval_seen.yaml
python eval/evaluate.py --model results/checkpoints/ppo_continuous.zip --config configs/eval_unseen_weather.yaml
python eval/evaluate.py --model results/checkpoints/ppo_continuous.zip --config configs/eval_unseen_route.yaml
python eval/evaluate.py --model results/checkpoints/ppo_continuous.zip --config configs/eval_unseen_town.yaml
python eval/record_video.py --model results/checkpoints/ppo_continuous.zip --config configs/eval_seen.yaml
```

For a discrete-action model, pass `--action-mode discrete` to evaluation or
video scripts.

## References

Reference repositories are cloned outside this repository at:

```text
C:\Users\ljh\Desktop\carla_rl_references\
```

See `docs/references.md` for what each reference is used for. The references are
used for design guidance only; this repository keeps its own minimal
implementation.
