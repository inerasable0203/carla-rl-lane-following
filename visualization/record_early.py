"""Record early-training video (untrained continuous PPO = random behavior).

Usage:
    python visualization/record_early.py --steps 600 --out visualization/output/early_training.mp4
    python visualization/record_early.py --config configs/experiments/O1_PPO_rgb1_cont.yaml --steps 600
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from queue import Empty, Queue

import cv2
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config


class FollowCamera:
    """Third-person chase camera attached to vehicle for recording."""

    def __init__(self, world, vehicle, width=1280, height=720):
        self.world = world
        self.vehicle = vehicle
        self.actor = None
        self._queue: Queue[np.ndarray] = Queue(maxsize=2)
        self.width = width
        self.height = height

    def spawn(self):
        import carla
        bp = self.world.get_blueprint_library().find("sensor.camera.rgb")
        bp.set_attribute("image_size_x", str(self.width))
        bp.set_attribute("image_size_y", str(self.height))
        bp.set_attribute("fov", "90")

        # Behind and above: chase cam
        transform = carla.Transform(
            carla.Location(x=-7.0, y=0.0, z=3.5),
            carla.Rotation(pitch=-10.0),
        )
        self.actor = self.world.spawn_actor(bp, transform, attach_to=self.vehicle)
        self.actor.listen(self._on_image)

    def _on_image(self, image):
        arr = np.frombuffer(image.raw_data, dtype=np.uint8)
        arr = arr.reshape((image.height, image.width, 4))[:, :, :3]
        arr = arr.copy()  # keep BGR for OpenCV
        if self._queue.full():
            try:
                self._queue.get_nowait()
            except Empty:
                pass
        self._queue.put_nowait(arr)

    def get_frame(self, timeout=2.0) -> np.ndarray | None:
        try:
            return self._queue.get(timeout=timeout)
        except Empty:
            return None

    def destroy(self):
        if self.actor is not None:
            try:
                if self.actor.is_alive:
                    self.actor.stop()
                    self.actor.destroy()
            except Exception:
                pass
            self.actor = None


def draw_hud(frame: np.ndarray, step: int, speed: float, steer: float, reward: float) -> np.ndarray:
    frame = frame.copy()
    lines = [
        f"[EARLY TRAINING]  step: {step}",
        f"speed: {speed * 3.6:.1f} km/h   steer: {steer:+.3f}",
        f"reward: {reward:+.1f}",
    ]
    y = 24
    for line in lines:
        cv2.putText(frame, line, (16, y), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(frame, line, (16, y), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 1, cv2.LINE_AA)
        y += 28
    return frame


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/experiments/O1_PPO_rgb1_cont.yaml")
    parser.add_argument("--steps", type=int, default=600, help="Total steps to record")
    parser.add_argument("--fps", type=int, default=10, help="Video FPS (match CARLA tick rate)")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--out", default="visualization/output/early_training.mp4")
    args = parser.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    config = load_config(args.config)
    env = CarlaLaneFollowingEnv(config)

    follow_cam = None
    writer = None

    try:
        obs, info = env.reset()

        # Spawn follow camera after vehicle is created
        follow_cam = FollowCamera(env.world, env.vehicle, args.width, args.height)
        follow_cam.spawn()

        # Tick once to get first follow-cam frame
        for _ in range(5):
            env.world.tick()

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(out_path), fourcc, args.fps, (args.width, args.height))

        step = 0
        cumulative_reward = 0.0
        last_steer = 0.0
        last_speed = 0.0

        print(f"Recording {args.steps} steps → {out_path}")

        while step < args.steps:
            # Random action to simulate early/untrained behavior
            action = env.action_space.sample()

            obs, reward, terminated, truncated, info = env.step(action)
            cumulative_reward += reward
            last_steer = float(info.get("steer", 0.0))
            last_speed = float(info.get("speed", 0.0))
            step += 1

            frame = follow_cam.get_frame(timeout=1.0)
            if frame is not None:
                frame = draw_hud(frame, step, last_speed, last_steer, cumulative_reward)
                writer.write(frame)

            if terminated or truncated:
                print(f"  Episode ended at step {step}, resetting...")
                cumulative_reward = 0.0
                obs, info = env.reset()
                # Re-attach follow cam if vehicle was recreated
                follow_cam.destroy()
                follow_cam = FollowCamera(env.world, env.vehicle, args.width, args.height)
                follow_cam.spawn()
                for _ in range(5):
                    env.world.tick()

        print(f"Saved: {out_path}")

    finally:
        if follow_cam:
            follow_cam.destroy()
        if writer:
            writer.release()
        env.close()


if __name__ == "__main__":
    main()
