from __future__ import annotations

import json
import time
from collections import deque
from pathlib import Path

import numpy as np
from stable_baselines3.common.callbacks import BaseCallback


class CarlaProgressCallback(BaseCallback):
    """에피소드 종료마다 학습 경과를 출력하는 콜백."""

    def __init__(
        self,
        print_every_n_episodes: int = 1,
        show_camera: bool = False,
        verbose: int = 0,
        episode_offset: int = 0,
        state_file: str | Path | None = None,
    ):
        super().__init__(verbose)
        self.print_every = print_every_n_episodes
        self.show_camera = show_camera
        self.episode_count = episode_offset
        self._state_file = Path(state_file) if state_file else None
        self.episode_rewards: deque[float] = deque(maxlen=10)
        self.episode_lengths: deque[int] = deque(maxlen=10)
        self.episode_completions: deque[float] = deque(maxlen=10)
        self._ep_reward = 0.0
        self._ep_len = 0
        self._start_time = time.time()

    def _on_step(self) -> bool:
        if self.show_camera:
            import cv2
            obs = self.locals.get("new_obs")
            if obs is not None:
                frame = obs[0]  # VecTransposeImage로 인해 (3, H, W)
                if frame.shape[0] == 3:
                    frame = np.transpose(frame, (1, 2, 0))  # (H, W, 3)
                frame_bgr = frame[:, :, ::-1].copy()
                frame_display = cv2.resize(frame_bgr, (420, 420), interpolation=cv2.INTER_NEAREST)
                cv2.imshow("Agent Camera", frame_display)
                cv2.waitKey(1)

        reward = self.locals["rewards"][0]
        done = self.locals["dones"][0]
        info = self.locals["infos"][0]

        self._ep_reward += float(reward)
        self._ep_len += 1

        if done:
            self.episode_count += 1
            self.episode_rewards.append(self._ep_reward)
            self.episode_lengths.append(self._ep_len)
            self.episode_completions.append(float(info.get("route_completion", 0.0)))

            if self.episode_count % self.print_every == 0:
                elapsed = time.time() - self._start_time
                mean_reward = float(np.mean(self.episode_rewards))
                mean_len = float(np.mean(self.episode_lengths))
                mean_completion = float(np.mean(self.episode_completions)) * 100.0

                reason = info.get("termination_reason") or "?"
                lateral = info.get("lateral_error", float("nan"))
                heading = float(np.degrees(info.get("heading_error", 0.0)))
                speed = info.get("speed_mps", 0.0)
                collision = info.get("collision", False)

                print(
                    f"\n[Ep {self.episode_count:>4d} | Step {self.num_timesteps:>7d} | {elapsed/60:.1f}min]"
                    f"  reward={self._ep_reward:+.1f} (avg10={mean_reward:+.1f})"
                    f"  len={self._ep_len} (avg10={mean_len:.0f})"
                    f"  completion={self.episode_completions[-1]*100:.1f}% (avg10={mean_completion:.1f}%)"
                    f"\n    reason={reason:<18s}"
                    f"  lateral={lateral:.2f}m"
                    f"  heading={heading:.1f}°"
                    f"  speed={speed:.1f}m/s"
                    f"  collision={collision}"
                )

            self._ep_reward = 0.0
            self._ep_len = 0

            if self._state_file is not None:
                self._state_file.write_text(
                    json.dumps({"episode_count": self.episode_count, "timesteps": self.num_timesteps})
                )

        return True
