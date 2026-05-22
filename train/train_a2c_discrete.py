from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from stable_baselines3 import A2C
from stable_baselines3.common.callbacks import CallbackList, CheckpointCallback
from stable_baselines3.common.env_checker import check_env

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
from train.callbacks import CarlaProgressCallback


def main() -> None:
    parser = argparse.ArgumentParser(description="Train A2C with discrete steering.")
    parser.add_argument("--config", default="configs/experiments/D2_A2C_rgb4_disc11.yaml")
    parser.add_argument("--check-env", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config)
    config.setdefault("env", {})["action_mode"] = "discrete"
    training = config.get("training", {})
    env = CarlaLaneFollowingEnv(config)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = Path("results/checkpoints/discrete") / timestamp
    run_dir.mkdir(parents=True, exist_ok=True)

    with open(run_dir / "config.yaml", "w") as f:
        yaml.dump(config, f, allow_unicode=True)
    print(f"Run directory: {run_dir}")

    try:
        if args.check_env:
            check_env(env, warn=True)

        model = A2C(
            training.get("policy", "CnnPolicy"),
            env,
            learning_rate=float(training.get("learning_rate", 7e-4)),
            n_steps=int(training.get("n_steps", 5)),
            gamma=float(training.get("gamma", 0.99)),
            gae_lambda=float(training.get("gae_lambda", 1.0)),
            ent_coef=float(training.get("ent_coef", 0.01)),
            vf_coef=float(training.get("vf_coef", 0.5)),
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
