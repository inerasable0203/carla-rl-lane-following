from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from stable_baselines3 import A2C, DDPG, DQN, PPO, TD3

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config

ALGO_MAP = {"PPO": PPO, "DDPG": DDPG, "TD3": TD3, "DQN": DQN, "A2C": A2C}


def corrected_double_capped_pct(value: float) -> float:
    return min(max(value * 2.0, 0.0), 100.0)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate a trained model.")
    parser.add_argument("--model", required=True)
    parser.add_argument("--config", default="configs/eval_seen.yaml")
    parser.add_argument("--episodes", type=int, default=3)
    parser.add_argument("--output", default="results/figures/evaluation.csv")
    parser.add_argument("--algorithm", choices=list(ALGO_MAP.keys()), default="PPO",
                        help="Algorithm class to load (default: PPO)")
    parser.add_argument("--action-mode", choices=["continuous", "discrete"], default=None)
    parser.add_argument("--experiment-id", default=None,
                        help="Experiment identifier written to CSV (e.g. C2_TD3_rgb4_cont)")
    parser.add_argument("--split", default=None,
                        help="Eval split label: seen / unseen_weather / unseen_route / unseen_town")
    args = parser.parse_args()

    config = load_config(args.config)
    if args.action_mode:
        config.setdefault("env", {})["action_mode"] = args.action_mode

    env = CarlaLaneFollowingEnv(config)
    algo_cls = ALGO_MAP[args.algorithm]
    model = algo_cls.load(args.model, env=env)
    rows = []

    try:
        obs_cfg = config.get("observation", {})
        obs_type_label = (
            f"{obs_cfg.get('type', 'rgb')}"
            f"_k{obs_cfg.get('frame_stack', 1)}"
            f"_iv{obs_cfg.get('frame_interval', 1)}"
            f"_fov{config.get('camera', {}).get('fov', 90)}"
        )

        for episode in range(args.episodes):
            obs, info = env.reset()
            episode_start = time.time()
            route_id = info.get("route_id")
            total_reward = 0.0
            lateral_errors = []
            heading_errors = []
            steering_deltas = []
            steer_abs_values = []
            previous_steer = 0.0
            done = False

            while not done:
                action, _ = model.predict(obs, deterministic=True)
                obs, reward, terminated, truncated, info = env.step(action)
                total_reward += reward
                lateral_errors.append(abs(info["lateral_error"]))
                heading_errors.append(abs(info["heading_error"]))
                steering_deltas.append(abs(info["steer"] - previous_steer))
                steer_abs_values.append(abs(info["steer"]))
                previous_steer = info["steer"]
                done = terminated or truncated

            episode_time_sec = time.time() - episode_start
            max_steps = config.get("termination", {}).get(
                "max_steps", config.get("env", {}).get("max_episode_steps", 10000)
            )
            step_completion = info["episode_step"] / max_steps
            step_completion_pct = corrected_double_capped_pct(step_completion * 100.0)
            fps = info["episode_step"] / episode_time_sec if episode_time_sec > 0 else 0.0

            rows.append({
                # Original columns (backward compat)
                "episode": episode,
                "total_reward": total_reward,
                "episode_length": info["episode_step"],
                "episode_steps": info["episode_step"],  # spec alias
                "max_steps": max_steps,
                "max_length_progress": f"{info['episode_step']}/{max_steps}",
                "step_completion": round(step_completion, 4),
                "step_completion_pct": round(step_completion_pct, 2),
                "max_length_progress_pct": round(step_completion_pct, 2),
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
                # Extended columns
                "experiment_id": args.experiment_id,
                "algorithm": args.algorithm,
                "action_space": config.get("env", {}).get("action_mode", "continuous"),
                "split": args.split,
                "route_id": route_id,
                "observation_type": obs_type_label,
                "town": info.get("town"),
                "weather": info.get("weather"),
                "seed": config.get("training", {}).get("seed"),
                "mean_abs_steer": sum(steer_abs_values) / max(len(steer_abs_values), 1),
                "mean_abs_steer_delta": sum(steering_deltas) / max(len(steering_deltas), 1),
                "episode_time_sec": round(episode_time_sec, 2),
                "fps": round(fps, 2),
                "fps_or_iter_speed": round(fps, 2),  # spec alias
            })
    finally:
        env.close()

    if not rows:
        print("No episodes completed.")
        return

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    file_exists = output_path.exists()
    with output_path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
        if not file_exists:
            writer.writeheader()
        writer.writerows(rows)
    print(f"{'Appended' if file_exists else 'Saved'} {len(rows)} episodes → {output_path}")


if __name__ == "__main__":
    main()
