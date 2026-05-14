from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import cv2

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a short random-action rollout in CARLA.")
    parser.add_argument("--config", default="configs/env_town11_train.yaml")
    parser.add_argument("--steps", type=int, default=100)
    parser.add_argument("--save-video", default=None)
    parser.add_argument("--action-mode", choices=["continuous", "discrete"], default=None)
    args = parser.parse_args()

    config = load_config(args.config)
    if args.action_mode:
        config.setdefault("env", {})["action_mode"] = args.action_mode
    env = CarlaLaneFollowingEnv(config)
    writer = None

    try:
        observation, info = env.reset()
        if args.save_video:
            output_path = Path(args.save_video)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            height, width = observation.shape[:2]
            writer = cv2.VideoWriter(
                str(output_path),
                cv2.VideoWriter_fourcc(*"mp4v"),
                20.0,
                (width, height),
            )

        for step in range(args.steps):
            action = env.action_space.sample()
            observation, reward, terminated, truncated, info = env.step(action)
            if writer is not None:
                writer.write(cv2.cvtColor(observation, cv2.COLOR_RGB2BGR))
            print(
                f"step={step + 1} reward={reward:.3f} "
                f"lat={info['lateral_error']:.3f} heading={info['heading_error']:.3f} "
                f"completion={info['route_completion']:.3f} "
                f"collision={info['collision']} lane_departure={info['lane_departure']} "
                f"reason={info['termination_reason']}"
            )
            if terminated or truncated:
                print(
                    f"Episode ended: terminated={terminated}, truncated={truncated}, "
                    f"reason={info['termination_reason']}"
                )
                break
    finally:
        if writer is not None:
            writer.release()
        env.close()


if __name__ == "__main__":
    main()
