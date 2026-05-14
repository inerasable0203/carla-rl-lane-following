# CARLA RL Lane Following

CARLA simulator lane-following project for comparing MDP choices and RL
algorithms. The first target is a small, reproducible Gymnasium-style
environment that can run random rollouts and train PPO with continuous and
discrete steering actions.

## Target runtime

- Ubuntu with Python 3.8
- CARLA simulator 0.9.14
- CARLA Python API package `carla==0.9.14`
- Stable-Baselines3 PPO for continuous and discrete steering experiments

## Goals

- Connect to a running CARLA server.
- Spawn an ego vehicle with a front RGB camera and collision sensor.
- Expose `reset()` and `step()` through a Gymnasium environment.
- Run random steering rollouts and save logs or videos.
- Train PPO continuous and PPO discrete with Stable-Baselines3.
- Compare reward, lane center error, heading error, collision, off-road, and
  episode length.

## Project structure

```text
configs/              YAML configs for env and training
carla_env/            Gymnasium CARLA lane-following environment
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
git clone <your-repo-url>
cd carla_rl_ws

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

## Quick checks

Check client-server connectivity:

```bash
python scripts/check_carla_connection.py --config configs/env_default.yaml
```

Run a short random rollout:

```bash
python scripts/random_rollout.py --config configs/env_default.yaml --steps 100
```

Save a rollout video:

```bash
python scripts/random_rollout.py --config configs/env_default.yaml --steps 200 --save-video results/videos/random_rollout.mp4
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
python eval/evaluate.py --model results/checkpoints/ppo_continuous.zip --config configs/env_default.yaml
python eval/record_video.py --model results/checkpoints/ppo_continuous.zip --config configs/env_default.yaml
```

## References

Reference repositories are cloned outside this repository at:

```text
C:\Users\ljh\Desktop\carla_rl_references\
```

See `docs/references.md` for what each reference is used for. The references are
used for design guidance only; this repository keeps its own minimal
implementation.
