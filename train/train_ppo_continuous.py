from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from stable_baselines3 import PPO
from stable_baselines3.common.env_checker import check_env

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Train PPO with continuous steering.")
    parser.add_argument("--config", default="configs/ppo_continuous.yaml")
    parser.add_argument("--check-env", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config)
    config.setdefault("env", {})["action_mode"] = "continuous"
    training = config.get("training", {})
    env = CarlaLaneFollowingEnv(config)

    try:
        if args.check_env:
            check_env(env, warn=True)

        model = PPO(
            training.get("policy", "CnnPolicy"),
            env,
            learning_rate=float(training.get("learning_rate", 0.0003)),
            n_steps=int(training.get("n_steps", 512)),
            batch_size=int(training.get("batch_size", 64)),
            gamma=float(training.get("gamma", 0.99)),
            gae_lambda=float(training.get("gae_lambda", 0.95)),
            clip_range=float(training.get("clip_range", 0.2)),
            ent_coef=float(training.get("ent_coef", 0.0)),
            seed=int(training.get("seed", 0)),
            verbose=1,
            tensorboard_log=training.get("tensorboard_log", "results/logs/ppo_continuous"),
        )
        model.learn(total_timesteps=int(training.get("total_timesteps", 10000)))
        model.save(training.get("checkpoint_path", "results/checkpoints/ppo_continuous"))
    finally:
        env.close()


if __name__ == "__main__":
    main()
