from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from stable_baselines3 import PPO

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate a trained PPO model.")
    parser.add_argument("--model", required=True)
    parser.add_argument("--config", default="configs/eval_seen.yaml")
    parser.add_argument("--episodes", type=int, default=3)
    parser.add_argument("--output", default="results/figures/evaluation.csv")
    parser.add_argument("--action-mode", choices=["continuous", "discrete"], default=None)
    args = parser.parse_args()

    config = load_config(args.config)
    if args.action_mode:
        config.setdefault("env", {})["action_mode"] = args.action_mode
    env = CarlaLaneFollowingEnv(config)
    model = PPO.load(args.model, env=env)
    rows = []

    try:
        for episode in range(args.episodes):
            obs, info = env.reset()
            total_reward = 0.0
            lateral_errors = []
            heading_errors = []
            steering_deltas = []
            previous_steer = 0.0
            done = False
            while not done:
                action, _ = model.predict(obs, deterministic=True)
                obs, reward, terminated, truncated, info = env.step(action)
                total_reward += reward
                lateral_errors.append(abs(info["lateral_error"]))
                heading_errors.append(abs(info["heading_error"]))
                steering_deltas.append(abs(info["steer"] - previous_steer))
                previous_steer = info["steer"]
                done = terminated or truncated
            rows.append(
                {
                    "episode": episode,
                    "total_reward": total_reward,
                    "episode_length": info["episode_step"],
                    "success": info["success"],
                    "route_completion": info["route_completion"],
                    "mean_lateral_error": sum(lateral_errors) / max(len(lateral_errors), 1),
                    "max_lateral_error": max(lateral_errors) if lateral_errors else 0.0,
                    "mean_heading_error": sum(heading_errors) / max(len(heading_errors), 1),
                    "steering_smoothness": sum(steering_deltas) / max(len(steering_deltas), 1),
                    "collision": info["collision"],
                    "lane_departure": info["lane_departure"],
                    "timeout": info["timeout"],
                    "termination_reason": info["termination_reason"],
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
