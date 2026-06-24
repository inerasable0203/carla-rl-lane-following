"""Record late-training video using a trained discrete model.

Usage:
    python visualization/record_late.py --model results/completed/required_models/D0_PPO_rgb1_disc11/final.zip --steps 1320
    python visualization/record_late.py --model results/completed/required_models/D0_PPO_rgb1_disc11/final.zip \
        --config results/completed/required_models/D0_PPO_rgb1_disc11/config.yaml --steps 1320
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

from stable_baselines3 import PPO

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import load_config

ALGO_MAP = {"PPO": PPO}
try:
    from stable_baselines3 import DDPG, TD3, DQN, A2C
    ALGO_MAP.update({"DDPG": DDPG, "TD3": TD3, "DQN": DQN, "A2C": A2C})
except ImportError:
    pass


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


def sync_spectator_chase(world, vehicle):
    """Keep the CARLA spectator near the same third-person chase view."""
    try:
        import carla

        vehicle_tf = vehicle.get_transform()
        forward = vehicle_tf.get_forward_vector()
        location = vehicle_tf.location - 8.0 * forward + carla.Location(z=4.0)
        rotation = carla.Rotation(
            pitch=-12.0,
            yaw=vehicle_tf.rotation.yaw,
            roll=0.0,
        )
        world.get_spectator().set_transform(carla.Transform(location, rotation))
    except Exception:
        pass


def draw_hud(frame: np.ndarray, step: int, speed: float, steer: float,
             reward: float, completion: float, model_name: str) -> np.ndarray:
    frame = frame.copy()
    lines = [
        f"step: {step}   completion: {completion * 100:.1f}%",
        f"speed: {speed * 3.6:.1f} km/h   steer: {steer:+.3f}   reward: {reward:+.1f}",
    ]
    y = 24
    for line in lines:
        cv2.putText(frame, line, (16, y), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(frame, line, (16, y), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 1, cv2.LINE_AA)
        y += 28
    return frame


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="Path to trained model (.zip)")
    parser.add_argument("--config", default="results/completed/required_models/D0_PPO_rgb1_disc11/config.yaml")
    parser.add_argument("--algorithm", choices=list(ALGO_MAP.keys()), default="PPO")
    parser.add_argument("--steps", type=int, default=1320, help="Max steps to record per episode")
    parser.add_argument("--episodes", type=int, default=1, help="Number of episodes to record")
    parser.add_argument("--fps", type=int, default=10)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--out", default="visualization/output/late_training.mp4")
    parser.add_argument("--stop-on-lane-departure", action="store_true",
                        help="Stop recording immediately when lane departure is detected.")
    parser.add_argument("--stop-on-done", action="store_true",
                        help="Stop recording on any episode termination/truncation instead of resetting.")
    args = parser.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    model_name = Path(args.model).parent.name

    config = load_config(args.config)
    env = CarlaLaneFollowingEnv(config)

    algo_cls = ALGO_MAP[args.algorithm]
    model = algo_cls.load(args.model, env=env)

    follow_cam = None
    writer = None

    try:
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(out_path), fourcc, args.fps, (args.width, args.height))

        total_steps = args.steps * args.episodes
        step = 0
        ep = 0
        ep_reward = 0.0
        ep_step = 0

        obs, info = env.reset()
        follow_cam = FollowCamera(env.world, env.vehicle, args.width, args.height)
        follow_cam.spawn()
        for _ in range(5):
            env.world.tick()
            sync_spectator_chase(env.world, env.vehicle)

        print(f"Recording {total_steps} steps total ({args.episodes} episodes × {args.steps} steps) → {out_path}")
        print(f"Duration: {total_steps / args.fps:.0f}s at {args.fps}fps")

        while step < total_steps:
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, terminated, truncated, info = env.step(action)
            sync_spectator_chase(env.world, env.vehicle)
            ep_reward += reward
            step += 1
            ep_step += 1

            speed = float(info.get("speed", 0.0))
            steer = float(info.get("steer", 0.0))
            completion = float(info.get("route_completion", 0.0))

            frame = follow_cam.get_frame(timeout=1.0)
            if frame is not None:
                frame = draw_hud(frame, step, speed, steer, ep_reward, completion, model_name)
                writer.write(frame)

            if terminated or truncated:
                reason = info.get("termination_reason") or "unknown"
                ep += 1
                print(
                    f"  Episode {ep} ended at step {ep_step}  "
                    f"reward={ep_reward:.1f}  total={step}/{total_steps}  reason={reason}"
                )
                if args.stop_on_done or (args.stop_on_lane_departure and info.get("lane_departure", False)):
                    break

                ep_reward = 0.0
                ep_step = 0

                follow_cam.destroy()
                obs, info = env.reset()
                follow_cam = FollowCamera(env.world, env.vehicle, args.width, args.height)
                follow_cam.spawn()
                for _ in range(5):
                    env.world.tick()
                    sync_spectator_chase(env.world, env.vehicle)

        if follow_cam:
            follow_cam.destroy()
            follow_cam = None

        print(f"Saved: {out_path}")

    finally:
        if follow_cam:
            follow_cam.destroy()
        if writer:
            writer.release()
        env.close()


if __name__ == "__main__":
    main()
