from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from stable_baselines3 import DDPG
from stable_baselines3.common.callbacks import CallbackList, CheckpointCallback
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.noise import NormalActionNoise

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
from train.callbacks import CarlaProgressCallback


def main() -> None:
    parser = argparse.ArgumentParser(description="Train DDPG with continuous steering.")
    parser.add_argument("--config", default="configs/experiments/B0_DDPG_rgb1_cont.yaml")
    parser.add_argument("--check-env", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config)
    config.setdefault("env", {})["action_mode"] = "continuous"
    training = config.get("training", {})
    env = CarlaLaneFollowingEnv(config)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = Path("results/checkpoints/continuous") / timestamp
    run_dir.mkdir(parents=True, exist_ok=True)

    with open(run_dir / "config.yaml", "w") as f:
        yaml.dump(config, f, allow_unicode=True)
    print(f"Run directory: {run_dir}")

    try:
        if args.check_env:
            check_env(env, warn=True)

        noise_sigma = float(training.get("noise_sigma", 0.1))
        action_noise = NormalActionNoise(
            mean=np.zeros(1, dtype=np.float32),
            sigma=noise_sigma * np.ones(1, dtype=np.float32),
        )

        model = DDPG(
            training.get("policy", "CnnPolicy"),
            env,
            learning_rate=float(training.get("learning_rate", 1e-4)),
            buffer_size=int(training.get("buffer_size", 50000)),
            batch_size=int(training.get("batch_size", 64)),
            gamma=float(training.get("gamma", 0.99)),
            tau=float(training.get("tau", 0.005)),
            learning_starts=int(training.get("learning_starts", 1000)),
            action_noise=action_noise,
            seed=int(training.get("seed", 0)),
            verbose=1,
            tensorboard_log=str(run_dir),
        )

        total_timesteps = int(training.get("total_timesteps", 300000))
        save_freq = max(10000, total_timesteps // 30)
        callbacks = CallbackList([
            CarlaProgressCallback(print_every_n_episodes=1),
            CheckpointCallback(save_freq=save_freq, save_path=str(run_dir), name_prefix="checkpoint"),
        ])

        model.learn(total_timesteps=total_timesteps, callback=callbacks)
        model.save(run_dir / "final")
        print(f"Final model saved: {run_dir / 'final'}.zip")
    finally:
        env.close()


if __name__ == "__main__":
    main()
