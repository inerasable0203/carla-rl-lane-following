from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import datetime
from pathlib import Path

import json
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import CallbackList, CheckpointCallback
from stable_baselines3.common.env_checker import check_env

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
from train.callbacks import CarlaProgressCallback


def merge_tensorboard_to_csv(run_dirs: list[Path], experiment_id: str) -> None:
    """Merge tensorboard logs from multiple runs and update learning_curves_full.csv."""
    try:
        from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
    except ImportError:
        print("tensorboard not installed, skipping CSV merge.")
        return

    merged: dict[int, tuple[float, float]] = {}
    for run_dir in run_dirs:
        for tb_dir in sorted(run_dir.glob("PPO_*")):
            ea = EventAccumulator(str(tb_dir))
            ea.Reload()
            tags = ea.Tags().get("scalars", [])
            if "rollout/ep_rew_mean" not in tags:
                continue
            rew = {e.step: e.value for e in ea.Scalars("rollout/ep_rew_mean")}
            elen = {e.step: e.value for e in ea.Scalars("rollout/ep_len_mean")}
            for step in rew:
                if step in elen and step not in merged:
                    merged[step] = (rew[step], elen[step])

    if not merged:
        print("No tensorboard data found, skipping CSV merge.")
        return

    new_rows = [
        {"experiment": experiment_id, "step": s, "ep_rew_mean": v[0], "ep_len_mean": v[1]}
        for s, v in sorted(merged.items())
    ]

    csv_path = PROJECT_ROOT / "results/figures/learning_curves_full.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    existing = []
    if csv_path.exists():
        with open(csv_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["experiment"] != experiment_id:
                    existing.append(row)

    all_rows = existing + new_rows
    all_rows.sort(key=lambda r: (r["experiment"], int(r["step"])))

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["experiment", "step", "ep_rew_mean", "ep_len_mean"])
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"Updated {csv_path}: {len(new_rows)} rows for '{experiment_id}' "
          f"(step {new_rows[0]['step']}~{new_rows[-1]['step']})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Train PPO with discrete steering commands.")
    parser.add_argument("--config", default="configs/ppo_discrete.yaml")
    parser.add_argument("--check-env", action="store_true")
    parser.add_argument("--resume", default=None,
                        help="체크포인트 경로에서 학습 재개 (예: results/.../checkpoint_277504_steps)")
    parser.add_argument("--extra-steps", type=int, default=None,
                        help="추가 학습 스텝 수. --resume과 함께 사용 시 해당 스텝만큼 추가 학습")
    args = parser.parse_args()

    config = load_config(args.config)
    config.setdefault("env", {})["action_mode"] = "discrete"
    training = config.get("training", {})
    experiment_id = config.get("experiment_id", "unknown")
    env = CarlaLaneFollowingEnv(config)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = Path("results/checkpoints/discrete") / timestamp
    run_dir.mkdir(parents=True, exist_ok=True)

    with open(run_dir / "config.yaml", "w") as f:
        yaml.dump(config, f, allow_unicode=True)
    print(f"Run directory: {run_dir}")

    orig_run_dir: Path | None = None

    try:
        if args.check_env:
            check_env(env, warn=True)

        total_timesteps = int(training.get("total_timesteps", 200000))
        save_freq = int(training.get("checkpoint_freq", max(10000, int(training.get("n_steps", 256)) * 4)))

        state_file = run_dir / "training_state.json"

        if args.resume:
            resume_path = Path(args.resume)
            orig_run_dir = resume_path.parent
            orig_state = orig_run_dir / "training_state.json"
            episode_offset = 0
            if orig_state.exists():
                episode_offset = json.loads(orig_state.read_text()).get("episode_count", 0)

            model = PPO.load(args.resume, env=env, verbose=1, tensorboard_log=str(run_dir))
            if "target_kl" in training:
                model.target_kl = float(training["target_kl"])
            match = re.search(r"(\d+)_steps", resume_path.name)
            done_steps = int(match.group(1)) if match else 0
            if args.extra_steps:
                learn_steps = args.extra_steps
                print(f"Resume from ep={episode_offset} step={done_steps} → extra {learn_steps} steps")
            else:
                learn_steps = max(total_timesteps - done_steps, 0)
                print(f"Resume from ep={episode_offset} step={done_steps} → remaining {learn_steps} steps")
            callbacks = CallbackList([
                CarlaProgressCallback(print_every_n_episodes=1, episode_offset=episode_offset, state_file=state_file),
                CheckpointCallback(save_freq=save_freq, save_path=str(run_dir), name_prefix="checkpoint"),
            ])
            model.learn(total_timesteps=learn_steps, callback=callbacks, reset_num_timesteps=False)
        else:
            model = PPO(
                training.get("policy", "CnnPolicy"),
                env,
                learning_rate=float(training.get("learning_rate", 0.0003)),
                n_steps=int(training.get("n_steps", 256)),
                batch_size=int(training.get("batch_size", 64)),
                gamma=float(training.get("gamma", 0.99)),
                gae_lambda=float(training.get("gae_lambda", 0.95)),
                clip_range=float(training.get("clip_range", 0.2)),
                ent_coef=float(training.get("ent_coef", 0.0)),
                target_kl=float(training["target_kl"]) if "target_kl" in training else None,
                seed=int(training.get("seed", 0)),
                verbose=1,
                tensorboard_log=str(run_dir),
            )
            callbacks = CallbackList([
                CarlaProgressCallback(print_every_n_episodes=1, state_file=state_file),
                CheckpointCallback(save_freq=save_freq, save_path=str(run_dir), name_prefix="checkpoint"),
            ])
            model.learn(total_timesteps=total_timesteps, callback=callbacks)

        model.save(run_dir / "final")
        print(f"Final model saved: {run_dir / 'final'}.zip")

    finally:
        env.close()

    # Auto-merge tensorboard data → learning_curves_full.csv
    dirs = []
    if orig_run_dir is not None:
        dirs.append(orig_run_dir)
    dirs.append(run_dir)
    merge_tensorboard_to_csv(dirs, experiment_id)


if __name__ == "__main__":
    main()
