from __future__ import annotations

from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from carla_env.reward import build_reward_weights, compute_lane_following_reward
from carla_env.route_manager import RouteManager
from carla_env.sensors import CameraSensor, CollisionSensor


class CarlaLaneFollowingEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, config: dict[str, Any]):
        super().__init__()
        self.config = config
        self.client = None
        self.world = None
        self.original_settings = None
        self.vehicle = None
        self.camera = None
        self.collision_sensor = None
        self.route_manager = None
        self.episode_step = 0
        self.stationary_steps = 0
        self.last_observation = None
        self.reward_weights = build_reward_weights(config)

        camera_config = config.get("camera", {})
        image_height = int(camera_config.get("image_height", 80))
        image_width = int(camera_config.get("image_width", 160))
        self.observation_space = spaces.Box(
            low=0,
            high=255,
            shape=(image_height, image_width, 3),
            dtype=np.uint8,
        )

        action_mode = config.get("env", {}).get("action_mode", "continuous")
        self.action_mode = action_mode
        if action_mode == "continuous":
            self.action_space = spaces.Box(low=-1.0, high=1.0, shape=(1,), dtype=np.float32)
        elif action_mode == "discrete":
            self.action_space = spaces.Discrete(len(config.get("discrete_actions", {0: 0, 1: 0, 2: 0})))
        else:
            raise ValueError(f"Unsupported action_mode: {action_mode}")

    def reset(self, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        self.close()
        self._connect()
        self._spawn_vehicle_and_sensors()
        self.episode_step = 0
        self.stationary_steps = 0
        if self.collision_sensor:
            self.collision_sensor.reset()

        self._tick()
        observation = self._read_observation()
        info = self._build_info(0.0, 0.0, collision=False, offroad=False)
        return observation, info

    def step(self, action):
        if self.vehicle is None:
            raise RuntimeError("Call reset() before step().")

        steer = self._action_to_steer(action)
        vehicle_config = self.config.get("vehicle", {})

        import carla

        control = carla.VehicleControl(
            throttle=float(vehicle_config.get("fixed_throttle", 0.35)),
            steer=float(steer),
            brake=float(vehicle_config.get("brake", 0.0)),
        )
        self.vehicle.apply_control(control)
        self._tick()
        self.episode_step += 1

        observation = self._read_observation()
        cross_track_error, heading_error, offroad = self.route_manager.lane_errors(self.vehicle)
        collision = bool(self.collision_sensor and self.collision_sensor.has_collision)
        speed = self._speed_mps()

        env_config = self.config.get("env", {})
        if speed < float(env_config.get("min_speed_mps", 0.1)):
            self.stationary_steps += 1
        else:
            self.stationary_steps = 0

        max_cte = float(env_config.get("max_cross_track_error", 2.5))
        offroad = offroad or cross_track_error > max_cte
        terminated = collision or offroad
        truncated = (
            self.episode_step >= int(env_config.get("max_episode_steps", 500))
            or self.stationary_steps >= int(env_config.get("max_stationary_steps", 80))
        )

        reward = compute_lane_following_reward(
            cross_track_error=cross_track_error,
            heading_error=heading_error,
            collision=collision,
            offroad=offroad,
            weights=self.reward_weights,
        )
        info = self._build_info(cross_track_error, heading_error, collision, offroad)
        info["speed_mps"] = speed
        info["stationary_steps"] = self.stationary_steps
        return observation, reward, terminated, truncated, info

    def close(self) -> None:
        for actor in (self.camera, self.collision_sensor):
            if actor is not None:
                actor.destroy()
        self.camera = None
        self.collision_sensor = None

        if self.vehicle is not None:
            self.vehicle.destroy()
            self.vehicle = None

        if self.world is not None and self.original_settings is not None:
            self.world.apply_settings(self.original_settings)
            self.original_settings = None
        self.world = None
        self.client = None
        self.route_manager = None

    def _connect(self) -> None:
        if self.world is not None:
            return

        try:
            import carla
        except ImportError as exc:
            raise ImportError(
                "CARLA Python API is not importable. Add the CARLA PythonAPI egg/wheel "
                "to PYTHONPATH or install the matching carla package."
            ) from exc

        carla_config = self.config.get("carla", {})
        self.client = carla.Client(
            carla_config.get("host", "127.0.0.1"),
            int(carla_config.get("port", 2000)),
        )
        self.client.set_timeout(float(carla_config.get("timeout_seconds", 10.0)))

        town = carla_config.get("town")
        self.world = self.client.load_world(town) if town else self.client.get_world()
        self.original_settings = self.world.get_settings()

        if bool(carla_config.get("synchronous_mode", True)):
            settings = self.world.get_settings()
            settings.synchronous_mode = True
            settings.fixed_delta_seconds = float(carla_config.get("fixed_delta_seconds", 0.05))
            self.world.apply_settings(settings)

        self.route_manager = RouteManager(self.world)

    def _spawn_vehicle_and_sensors(self) -> None:
        blueprint_library = self.world.get_blueprint_library()
        vehicle_config = self.config.get("vehicle", {})
        blueprints = blueprint_library.filter(vehicle_config.get("blueprint_filter", "vehicle.tesla.model3"))
        if not blueprints:
            raise RuntimeError("No vehicle blueprint matched the configured filter.")

        spawn_points = self.world.get_map().get_spawn_points()
        if not spawn_points:
            raise RuntimeError("Current CARLA map has no spawn points.")

        spawn_index = int(vehicle_config.get("spawn_point_index", 0)) % len(spawn_points)
        for offset in range(len(spawn_points)):
            transform = spawn_points[(spawn_index + offset) % len(spawn_points)]
            self.vehicle = self.world.try_spawn_actor(blueprints[0], transform)
            if self.vehicle is not None:
                break
        if self.vehicle is None:
            raise RuntimeError("Could not spawn ego vehicle at any map spawn point.")

        self.camera = CameraSensor(self.world, self.vehicle, self.config)
        self.camera.spawn()
        self.collision_sensor = CollisionSensor(self.world, self.vehicle)
        self.collision_sensor.spawn()

    def _tick(self) -> None:
        if bool(self.config.get("carla", {}).get("synchronous_mode", True)):
            self.world.tick()
        else:
            self.world.wait_for_tick()

    def _read_observation(self) -> np.ndarray:
        observation = self.camera.get_observation(timeout=2.0)
        self.last_observation = observation
        return observation

    def _action_to_steer(self, action) -> float:
        if self.action_mode == "continuous":
            return float(np.asarray(action, dtype=np.float32).reshape(-1)[0])

        action_index = int(action)
        mapping = self.config.get("discrete_actions", {0: -0.3, 1: 0.0, 2: 0.3})
        return float(mapping.get(action_index, mapping.get(str(action_index), 0.0)))

    def _speed_mps(self) -> float:
        velocity = self.vehicle.get_velocity()
        return float(np.sqrt(velocity.x**2 + velocity.y**2 + velocity.z**2))

    def _build_info(
        self,
        cross_track_error: float,
        heading_error: float,
        collision: bool,
        offroad: bool,
    ) -> dict[str, Any]:
        return {
            "cross_track_error": float(cross_track_error),
            "heading_error": float(heading_error),
            "collision": bool(collision),
            "offroad": bool(offroad),
            "episode_step": int(self.episode_step),
        }
