from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from stable_baselines3 import A2C, DDPG, DQN, PPO, TD3

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config

ALGO_MAP = {"PPO": PPO, "DDPG": DDPG, "TD3": TD3, "DQN": DQN, "A2C": A2C}


def evaluate_model(model, env, episodes: int) -> dict:
    rewards, lengths, completions, smoothness_list = [], [], [], []
    success_count, departure_count = 0, 0

    for _ in range(episodes):
        obs, _ = env.reset()
        total_reward = 0.0
        lateral_errors, steering_deltas = [], []
        prev_steer = 0.0
        done = False

        while not done:
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, info = env.step(action)
            total_reward += reward
            lateral_errors.append(abs(info["lateral_error"]))
            steering_deltas.append(abs(info["steer"] - prev_steer))
            prev_steer = info["steer"]
            done = terminated or truncated

        rewards.append(total_reward)
        lengths.append(info["episode_step"])
        completions.append(info["route_completion"])
        if info["success"]:
            success_count += 1
        if info["lane_departure"]:
            departure_count += 1
        smoothness_list.append(sum(steering_deltas) / max(len(steering_deltas), 1))

    n = len(rewards)
    return {
        "mean_reward": sum(rewards) / n,
        "mean_length": sum(lengths) / n,
        "mean_completion": sum(completions) / n,
        "success_rate": success_count / n,
        "departure_rate": departure_count / n,
        "mean_smoothness": sum(smoothness_list) / n,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate all checkpoints in a run directory.")
    parser.add_argument("--run-dir", required=True, help="e.g. results/checkpoints/continuous/20260521_143022")
    parser.add_argument("--episodes", type=int, default=3)
    parser.add_argument("--output", default=None)
    parser.add_argument("--algorithm", choices=list(ALGO_MAP.keys()), default="PPO",
                        help="Algorithm class to load (default: PPO)")
    parser.add_argument("--action-mode", choices=["continuous", "discrete"], default=None)
    args = parser.parse_args()

    run_dir = Path(args.run_dir)
    config_path = run_dir / "config.yaml"
    if not config_path.exists():
        raise FileNotFoundError(f"config.yaml not found in {run_dir}")

    config = load_config(config_path)
    if args.action_mode:
        config.setdefault("env", {})["action_mode"] = args.action_mode

    # 체크포인트 목록 수집 (스텝 순 정렬)
    checkpoints = sorted(run_dir.glob("checkpoint_*_steps.zip"), key=lambda p: int(p.stem.split("_")[1]))
    final = run_dir / "final.zip"
    if final.exists():
        checkpoints.append(final)

    if not checkpoints:
        raise FileNotFoundError(f"No checkpoints found in {run_dir}")

    print(f"Found {len(checkpoints)} checkpoints")

    output_path = Path(args.output) if args.output else run_dir / "checkpoint_eval.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    algo_cls = ALGO_MAP[args.algorithm]
    env = CarlaLaneFollowingEnv(config)
    rows = []

    try:
        for ckpt in checkpoints:
            # checkpoint_XXXXX_steps.zip → steps=XXXXX; final.zip → steps=999999
            stem = ckpt.stem
            if "steps" in stem:
                step = int(stem.split("_")[1])
            else:
                step = 999999
            label = stem
            print(f"\nEvaluating {label} ...")

            model = algo_cls.load(str(ckpt).replace(".zip", ""), env=env)
            metrics = evaluate_model(model, env, args.episodes)

            row = {"steps": step, "checkpoint": label, **metrics}
            rows.append(row)
            print(f"  steps={step}  reward={metrics['mean_reward']:.1f}  "
                  f"completion={metrics['mean_completion']*100:.1f}%  "
                  f"success={metrics['success_rate']*100:.0f}%  "
                  f"smoothness={metrics['mean_smoothness']:.3f}")
    finally:
        env.close()

    if not rows:
        print("No checkpoints evaluated.")
        return

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nSaved: {output_path}")


if __name__ == "__main__":
    main()
