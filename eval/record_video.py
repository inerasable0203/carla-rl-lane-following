from __future__ import annotations

import argparse
from pathlib import Path

import cv2
from stable_baselines3 import PPO

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Record one deterministic model rollout.")
    parser.add_argument("--model", required=True)
    parser.add_argument("--config", default="configs/env_default.yaml")
    parser.add_argument("--output", default="results/videos/eval_rollout.mp4")
    parser.add_argument("--steps", type=int, default=500)
    args = parser.parse_args()

    config = load_config(args.config)
    env = CarlaLaneFollowingEnv(config)
    model = PPO.load(args.model, env=env)
    writer = None

    try:
        obs, _ = env.reset()
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        height, width = obs.shape[:2]
        writer = cv2.VideoWriter(str(output_path), cv2.VideoWriter_fourcc(*"mp4v"), 20.0, (width, height))

        for _ in range(args.steps):
            action, _ = model.predict(obs, deterministic=True)
            obs, _, terminated, truncated, _ = env.step(action)
            writer.write(cv2.cvtColor(obs, cv2.COLOR_RGB2BGR))
            if terminated or truncated:
                break
    finally:
        if writer is not None:
            writer.release()
        env.close()


if __name__ == "__main__":
    main()

