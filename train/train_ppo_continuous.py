from __future__ import annotations

import argparse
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


def main() -> None:
    parser = argparse.ArgumentParser(description="Train PPO with continuous steering.")
    parser.add_argument("--config", default="configs/ppo_continuous.yaml")
    parser.add_argument("--check-env", action="store_true")
    parser.add_argument("--resume", default=None,
                        help="체크포인트 경로에서 학습 재개 (예: results/.../checkpoint_218112_steps)")
    parser.add_argument("--extra-steps", type=int, default=None,
                        help="추가 학습 스텝 수. --resume과 함께 사용 시 해당 스텝만큼 추가 학습")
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

        total_timesteps = int(training.get("total_timesteps", 200000))
        save_freq = int(training.get("checkpoint_freq", max(10000, int(training.get("n_steps", 256)) * 4)))

        import re
        state_file = run_dir / "training_state.json"
        policy_kwargs = dict(training.get("policy_kwargs", {}) or {})
        if "log_std_init" in training and "log_std_init" not in policy_kwargs:
            policy_kwargs["log_std_init"] = float(training["log_std_init"])

        if args.resume:
            resume_path = Path(args.resume)
            # 원본 run_dir의 state 파일에서 episode_count 복원
            orig_state = resume_path.parent / "training_state.json"
            episode_offset = 0
            if orig_state.exists():
                episode_offset = json.loads(orig_state.read_text()).get("episode_count", 0)

            model = PPO.load(args.resume, env=env, verbose=1, tensorboard_log=str(run_dir))
            if "log_std_init" in training and hasattr(model.policy, "log_std"):
                import torch
                with torch.no_grad():
                    model.policy.log_std.fill_(float(training["log_std_init"]))
            if "target_kl" in training:
                model.target_kl = float(training["target_kl"])
            if "n_epochs" in training:
                model.n_epochs = int(training["n_epochs"])
            if "max_grad_norm" in training:
                model.max_grad_norm = float(training["max_grad_norm"])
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
                n_epochs=int(training.get("n_epochs", 10)),
                clip_range=float(training.get("clip_range", 0.2)),
                ent_coef=float(training.get("ent_coef", 0.0)),
                max_grad_norm=float(training.get("max_grad_norm", 0.5)),
                target_kl=float(training["target_kl"]) if "target_kl" in training else None,
                policy_kwargs=policy_kwargs or None,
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


if __name__ == "__main__":
    main()
