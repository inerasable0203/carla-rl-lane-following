from __future__ import annotations

import argparse
import csv
from pathlib import Path

from stable_baselines3 import PPO

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate a trained PPO model.")
    parser.add_argument("--model", required=True)
    parser.add_argument("--config", default="configs/env_default.yaml")
    parser.add_argument("--episodes", type=int, default=3)
    parser.add_argument("--output", default="results/figures/evaluation.csv")
    args = parser.parse_args()

    config = load_config(args.config)
    env = CarlaLaneFollowingEnv(config)
    model = PPO.load(args.model, env=env)
    rows = []

    try:
        for episode in range(args.episodes):
            obs, info = env.reset()
            total_reward = 0.0
            done = False
            while not done:
                action, _ = model.predict(obs, deterministic=True)
                obs, reward, terminated, truncated, info = env.step(action)
                total_reward += reward
                done = terminated or truncated
            rows.append(
                {
                    "episode": episode,
                    "total_reward": total_reward,
                    "episode_length": info["episode_step"],
                    "collision": info["collision"],
                    "offroad": info["offroad"],
                    "last_cross_track_error": info["cross_track_error"],
                    "last_heading_error": info["heading_error"],
                }
            )
    finally:
        env.close()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()) if rows else [])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved evaluation results to {output_path}")


if __name__ == "__main__":
    main()

