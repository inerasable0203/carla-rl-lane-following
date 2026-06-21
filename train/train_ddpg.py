from __future__ import annotations

import argparse
import math
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from stable_baselines3 import DDPG
from stable_baselines3.common.buffers import ReplayBuffer
from stable_baselines3.common.callbacks import CallbackList, CheckpointCallback
from stable_baselines3.common.env_checker import check_env
from stable_baselines3.common.noise import NormalActionNoise, OrnsteinUhlenbeckActionNoise

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config
from train.callbacks import CarlaProgressCallback


class PositiveRewardReplayBuffer(ReplayBuffer):
    def __init__(
        self,
        *args,
        positive_reward_threshold: float = 0.0,
        positive_sample_fraction: float = 0.3,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.positive_reward_threshold = float(positive_reward_threshold)
        self.positive_sample_fraction = float(np.clip(positive_sample_fraction, 0.0, 1.0))
        self._positive_indices: set[int] = set()

    def add(self, obs, next_obs, action, reward, done, infos) -> None:
        insert_pos = int(self.pos)
        self._positive_indices.discard(insert_pos)
        super().add(obs, next_obs, action, reward, done, infos)

        rewards = np.asarray(reward, dtype=np.float32).reshape(-1)
        if np.any(rewards > self.positive_reward_threshold):
            self._positive_indices.add(insert_pos)

    def sample(self, batch_size: int, env=None):
        upper_bound = self.buffer_size if self.full else self.pos
        if upper_bound <= 0 or self.positive_sample_fraction <= 0.0:
            return super().sample(batch_size=batch_size, env=env)

        positive_indices = np.asarray(
            [idx for idx in self._positive_indices if idx < upper_bound],
            dtype=np.int64,
        )
        if len(positive_indices) == 0:
            return super().sample(batch_size=batch_size, env=env)

        positive_count = min(int(round(batch_size * self.positive_sample_fraction)), batch_size)
        regular_count = batch_size - positive_count
        positive_batch = np.random.choice(
            positive_indices,
            size=positive_count,
            replace=len(positive_indices) < positive_count,
        )
        regular_batch = np.random.randint(0, upper_bound, size=regular_count, dtype=np.int64)
        batch_indices = np.concatenate([positive_batch, regular_batch])
        np.random.shuffle(batch_indices)
        return self._get_samples(batch_indices, env=env)


class GuidedWarmupDDPG(DDPG):
    def __init__(
        self,
        *args,
        expert_warmup_steps: int = 0,
        expert_mix_steps: int = 0,
        expert_mix_probability: float = 0.0,
        expert_lookahead_m: float = 8.0,
        expert_steer_gain: float = 0.8,
        expert_max_abs_steer: float = 0.2,
        expert_noise_sigma: float = 0.0,
        behavior_clone_steps: int = 0,
        behavior_clone_updates: int = 0,
        behavior_clone_grad_clip: float = 1.0,
        expert_seed: int = 0,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.expert_warmup_steps = int(expert_warmup_steps)
        self.expert_mix_steps = int(expert_mix_steps)
        self.expert_mix_probability = float(expert_mix_probability)
        self.expert_lookahead_m = float(expert_lookahead_m)
        self.expert_steer_gain = float(expert_steer_gain)
        self.expert_max_abs_steer = float(expert_max_abs_steer)
        self.expert_noise_sigma = float(expert_noise_sigma)
        self.behavior_clone_steps = int(behavior_clone_steps)
        self.behavior_clone_updates = int(behavior_clone_updates)
        self.behavior_clone_grad_clip = float(behavior_clone_grad_clip)
        self._expert_rng = np.random.default_rng(expert_seed)

    def _sample_action(self, learning_starts: int, action_noise=None, n_envs: int = 1):
        if self._should_use_expert_action():
            try:
                unscaled_action = self._expert_actions(n_envs)
                scaled_action = self.policy.scale_action(unscaled_action)
                self._behavior_clone_actor(scaled_action)
                return self.policy.unscale_action(scaled_action), scaled_action
            except Exception as exc:
                if self.verbose:
                    print(f"Expert warm-up action failed, falling back to policy/random action: {exc}", flush=True)
        return super()._sample_action(learning_starts, action_noise, n_envs)

    def _should_use_expert_action(self) -> bool:
        if self.expert_warmup_steps > 0 and self.num_timesteps < self.expert_warmup_steps:
            return True
        mix_end = self.expert_warmup_steps + self.expert_mix_steps
        if self.expert_mix_steps > 0 and self.num_timesteps < mix_end:
            return bool(self._expert_rng.random() < self.expert_mix_probability)
        return False

    def _expert_actions(self, n_envs: int) -> np.ndarray:
        actions = []
        for env_idx in range(n_envs):
            steer = self._expert_steer(env_idx)
            if self.expert_noise_sigma > 0.0:
                steer += float(self._expert_rng.normal(0.0, self.expert_noise_sigma))
            max_steer = float(self.env.get_attr("max_steer", indices=[env_idx])[0])
            steer = float(np.clip(steer, -max_steer, max_steer))
            actions.append([steer])
        return np.asarray(actions, dtype=np.float32)

    def _expert_steer(self, env_idx: int) -> float:
        route_manager = self.env.get_attr("route_manager", indices=[env_idx])[0]
        vehicle = self.env.get_attr("vehicle", indices=[env_idx])[0]
        if route_manager is None or vehicle is None:
            return 0.0

        metrics = route_manager.metrics(vehicle)
        waypoints = route_manager.waypoints
        if not waypoints:
            return 0.0

        step_distance = 1.0
        if route_manager.route is not None:
            step_distance = max(float(route_manager.route.step_distance), 1e-3)
        lookahead_steps = max(int(round(self.expert_lookahead_m / step_distance)), 1)
        target_index = min(metrics.closest_wp_index + lookahead_steps, len(waypoints) - 1)
        target = waypoints[target_index]

        transform = vehicle.get_transform()
        dx = float(target.x - transform.location.x)
        dy = float(target.y - transform.location.y)
        yaw = math.radians(float(transform.rotation.yaw))
        local_x = math.cos(yaw) * dx + math.sin(yaw) * dy
        local_y = -math.sin(yaw) * dx + math.cos(yaw) * dy

        target_angle = math.atan2(local_y, max(local_x, 1e-3))
        steer = self.expert_steer_gain * target_angle
        return float(np.clip(steer, -self.expert_max_abs_steer, self.expert_max_abs_steer))

    def _behavior_clone_actor(self, scaled_action: np.ndarray) -> None:
        if self.behavior_clone_steps <= 0:
            return
        if self.num_timesteps >= self.behavior_clone_steps:
            return
        if self.behavior_clone_updates <= 0:
            return
        if self._last_obs is None:
            return

        import torch as th
        import torch.nn.functional as F

        obs_tensor, _ = self.policy.obs_to_tensor(self._last_obs)
        target = th.as_tensor(scaled_action, device=self.device, dtype=th.float32)
        self.policy.set_training_mode(True)

        for _ in range(self.behavior_clone_updates):
            predicted = self.actor(obs_tensor)
            loss = F.mse_loss(predicted, target)
            self.actor.optimizer.zero_grad()
            loss.backward()
            if self.behavior_clone_grad_clip > 0.0:
                th.nn.utils.clip_grad_norm_(self.actor.parameters(), self.behavior_clone_grad_clip)
            self.actor.optimizer.step()

        self.actor_target.load_state_dict(self.actor.state_dict())
        self.policy.set_training_mode(False)


def _zero_init_actor_output(model: DDPG) -> bool:
    """Start a deterministic actor near straight steering to avoid one-sided drift."""
    import torch.nn as nn

    last_linear = None
    for module in model.actor.modules():
        if isinstance(module, nn.Linear):
            last_linear = module
    if last_linear is None:
        return False

    nn.init.zeros_(last_linear.weight)
    if last_linear.bias is not None:
        nn.init.zeros_(last_linear.bias)
    model.actor_target.load_state_dict(model.actor.state_dict())
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Train DDPG with continuous steering.")
    parser.add_argument("--config", default="configs/experiments/B0_DDPG_rgb1_cont.yaml")
    parser.add_argument("--check-env", action="store_true")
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
    print(f"Run directory: {run_dir}", flush=True)

    try:
        if args.check_env:
            check_env(env, warn=True)

        noise_sigma = float(training.get("noise_sigma", 0.1))
        noise_type = str(training.get("noise_type", "normal")).lower()
        noise_mean = np.zeros(1, dtype=np.float32)
        noise_scale = noise_sigma * np.ones(1, dtype=np.float32)
        if noise_type in {"ou", "ornstein_uhlenbeck", "ornstein-uhlenbeck"}:
            action_noise = OrnsteinUhlenbeckActionNoise(
                mean=noise_mean,
                sigma=noise_scale,
                theta=float(training.get("noise_theta", 0.15)),
                dt=float(training.get("noise_dt", 1e-2)),
            )
        else:
            action_noise = NormalActionNoise(mean=noise_mean, sigma=noise_scale)
        print(f"Exploration noise: {noise_type} sigma={noise_sigma}", flush=True)

        positive_sample_fraction = float(training.get("positive_sample_fraction", 0.0))
        replay_buffer_class = None
        replay_buffer_kwargs = None
        if positive_sample_fraction > 0.0:
            replay_buffer_class = PositiveRewardReplayBuffer
            replay_buffer_kwargs = {
                "positive_reward_threshold": float(training.get("positive_reward_threshold", 0.0)),
                "positive_sample_fraction": positive_sample_fraction,
            }
            print(
                "Positive reward replay sampling: "
                f"fraction={positive_sample_fraction:.2f}, "
                f"threshold={replay_buffer_kwargs['positive_reward_threshold']:.3f}",
                flush=True,
            )

        model = GuidedWarmupDDPG(
            training.get("policy", "CnnPolicy"),
            env,
            learning_rate=float(training.get("learning_rate", 1e-4)),
            buffer_size=int(training.get("buffer_size", 50000)),
            batch_size=int(training.get("batch_size", 64)),
            gamma=float(training.get("gamma", 0.99)),
            tau=float(training.get("tau", 0.005)),
            learning_starts=int(training.get("learning_starts", 1000)),
            train_freq=int(training.get("train_freq", 1)),
            gradient_steps=int(training.get("gradient_steps", 1)),
            action_noise=action_noise,
            seed=int(training.get("seed", 0)),
            verbose=1,
            tensorboard_log=str(run_dir),
            replay_buffer_class=replay_buffer_class,
            replay_buffer_kwargs=replay_buffer_kwargs,
            expert_warmup_steps=int(training.get("expert_warmup_steps", 0)),
            expert_mix_steps=int(training.get("expert_mix_steps", 0)),
            expert_mix_probability=float(training.get("expert_mix_probability", 0.0)),
            expert_lookahead_m=float(training.get("expert_lookahead_m", 8.0)),
            expert_steer_gain=float(training.get("expert_steer_gain", 0.8)),
            expert_max_abs_steer=float(training.get("expert_max_abs_steer", 0.2)),
            expert_noise_sigma=float(training.get("expert_noise_sigma", 0.0)),
            behavior_clone_steps=int(training.get("behavior_clone_steps", 0)),
            behavior_clone_updates=int(training.get("behavior_clone_updates", 0)),
            behavior_clone_grad_clip=float(training.get("behavior_clone_grad_clip", 1.0)),
            expert_seed=int(training.get("seed", 0)),
        )
        print(
            "Expert warm-up: "
            f"{model.expert_warmup_steps} steps, "
            f"mix {model.expert_mix_probability:.2f} for {model.expert_mix_steps} steps, "
            f"BC {model.behavior_clone_updates} update(s) until {model.behavior_clone_steps} steps",
            flush=True,
        )
        if bool(training.get("zero_init_actor_output", False)):
            initialized = _zero_init_actor_output(model)
            print(f"Zero-init actor output: {initialized}", flush=True)

        total_timesteps = int(training.get("total_timesteps", 300000))
        save_freq = int(training.get("checkpoint_freq", max(10000, total_timesteps // 30)))
        state_file = run_dir / "training_state.json"
        callbacks = CallbackList([
            CarlaProgressCallback(print_every_n_episodes=1, state_file=state_file),
            CheckpointCallback(save_freq=save_freq, save_path=str(run_dir), name_prefix="checkpoint"),
        ])

        print(
            f"Training DDPG for {total_timesteps} steps "
            f"(checkpoint every {save_freq} steps).",
            flush=True,
        )
        model.learn(total_timesteps=total_timesteps, callback=callbacks)
        model.save(run_dir / "final")
        print(f"Final model saved: {run_dir / 'final'}.zip", flush=True)
    finally:
        env.close()


if __name__ == "__main__":
    main()
