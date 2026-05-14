from __future__ import annotations

from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from carla_env.reward import RewardBreakdown, build_reward_weights, compute_lane_following_reward
from carla_env.route_manager import RouteManager, RouteMetrics
from carla_env.sensors import CameraSensor, CollisionSensor
from carla_env.termination import TerminationResult, check_termination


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
        self.route_manager: RouteManager | None = None
        self.route_definition = None
        self.episode_step = 0
        self.stationary_steps = 0
        self.previous_steer = 0.0
        self.last_observation = None
        self._spectator_initialized = False
        self._camera_fallback_count = 0
        self.reward_weights = build_reward_weights(config)

        observation_config = config.get("observation", {})
        frame_stack = int(observation_config.get("frame_stack", 1))
        frame_interval = int(observation_config.get("frame_interval", 1))
        if frame_stack != 1 or frame_interval != 1:
            raise NotImplementedError("Frame stack and interval observations are planned but not implemented yet.")

        camera_config = config.get("camera", {})
        image_height = int(camera_config.get("image_height", 84))
        image_width = int(camera_config.get("image_width", 84))
        self.observation_space = spaces.Box(
            low=0,
            high=255,
            shape=(image_height, image_width, 3),
            dtype=np.uint8,
        )

        vehicle_config = config.get("vehicle", {})
        self.max_steer = float(vehicle_config.get("max_steer", 0.5))
        self.discrete_steers = [float(value) for value in config.get("discrete_steers", [-0.5, -0.25, 0.0, 0.25, 0.5])]

        action_mode = config.get("env", {}).get("action_mode", "continuous")
        self.action_mode = action_mode
        if action_mode == "continuous":
            self.action_space = spaces.Box(
                low=np.array([-self.max_steer], dtype=np.float32),
                high=np.array([self.max_steer], dtype=np.float32),
                dtype=np.float32,
            )
        elif action_mode == "discrete":
            self.action_space = spaces.Discrete(len(self.discrete_steers))
        else:
            raise ValueError(f"Unsupported action_mode: {action_mode}")

    def reset(self, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        self.close()
        self._connect()
        self._spawn_vehicle_and_sensors()
        self.episode_step = 0
        self.stationary_steps = 0
        self.previous_steer = 0.0
        if self.collision_sensor:
            self.collision_sensor.reset()
        if self.camera:
            self.camera.clear()

        self._tick()
        self.camera.clear()
        self._tick()

        if not self._spectator_initialized:
            spectator = self.world.get_spectator()
            transform = self.vehicle.get_transform()
            transform.location.z += 10
            transform.rotation.pitch = -45
            spectator.set_transform(transform)
            self._spectator_initialized = True

        observation = self._read_observation()
        metrics = self.route_manager.metrics(self.vehicle)
        info = self._build_info(
            metrics=metrics,
            termination=None,
            reward_breakdown=None,
            steer=0.0,
            speed=self._speed_mps(),
            collision=False,
        )
        return observation, info

    def step(self, action):
        if self.vehicle is None:
            raise RuntimeError("Call reset() before step().")

        steer = self._action_to_steer(action)
        self._apply_vehicle_control(steer)
        self._tick()
        self.episode_step += 1

        observation = self._read_observation()
        metrics = self.route_manager.metrics(self.vehicle)
        collision = bool(self.collision_sensor and self.collision_sensor.has_collision)
        speed = self._speed_mps()
        self._update_stationary_steps(speed)

        termination = check_termination(
            lateral_error=metrics.lateral_error,
            heading_error=metrics.heading_error,
            lane_width=metrics.lane_width,
            route_completion=metrics.route_completion,
            collision=collision,
            episode_step=self.episode_step,
            stationary_steps=self.stationary_steps,
            config=self.config,
        )
        reward_breakdown = compute_lane_following_reward(
            lateral_error=metrics.lateral_error,
            heading_error=metrics.heading_error,
            lane_width=metrics.lane_width,
            steer=steer,
            previous_steer=self.previous_steer,
            collision=collision,
            lane_departure=termination.lane_departure,
            wrong_heading=termination.wrong_heading,
            success=termination.success,
            weights=self.reward_weights,
        )
        self.previous_steer = steer

        info = self._build_info(
            metrics=metrics,
            termination=termination,
            reward_breakdown=reward_breakdown,
            steer=steer,
            speed=speed,
            collision=collision,
        )
        return observation, reward_breakdown.total, termination.terminated, termination.truncated, info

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
        self.route_definition = None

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
        if not town:
            raise ValueError("Config must define carla.town; this project uses Town11/Town12 splits.")
        current_map = self.client.get_world().get_map().name
        if town not in current_map:
            self.world = self.client.load_world(town)
        else:
            self.world = self.client.get_world()
        self.original_settings = self.world.get_settings()

        weather_name = carla_config.get("weather")
        if weather_name:
            weather = getattr(carla.WeatherParameters, weather_name)
            self.world.set_weather(weather)

        if bool(carla_config.get("synchronous_mode", True)):
            settings = self.world.get_settings()
            settings.synchronous_mode = True
            settings.fixed_delta_seconds = float(carla_config.get("fixed_delta_seconds", 0.1))
            self.world.apply_settings(settings)

        self.route_manager = RouteManager(self.world, self.config)

    def _spawn_vehicle_and_sensors(self) -> None:
        blueprint_library = self.world.get_blueprint_library()
        vehicle_config = self.config.get("vehicle", {})
        blueprints = blueprint_library.filter(vehicle_config.get("blueprint_filter", "vehicle.tesla.model3"))
        if not blueprints:
            raise RuntimeError("No vehicle blueprint matched the configured filter.")
        vehicle_blueprint = blueprints[0]
        role_name = vehicle_config.get("role_name")
        if role_name:
            vehicle_blueprint.set_attribute("role_name", str(role_name))

        self.route_definition = self.route_manager.prepare_route()
        spawn_transform = self.route_manager.start_transform()
        self.vehicle = self.world.try_spawn_actor(vehicle_blueprint, spawn_transform)
        if self.vehicle is None:
            raise RuntimeError(
                f"Could not spawn ego vehicle for route '{self.route_definition.route_id}'. "
                "Verify the route spawn transform or clear existing actors."
            )

        self.camera = CameraSensor(self.world, self.vehicle, self.config)
        self.camera.spawn()
        self.collision_sensor = CollisionSensor(self.world, self.vehicle)
        self.collision_sensor.spawn()

    def _apply_vehicle_control(self, steer: float) -> None:
        import carla

        vehicle_config = self.config.get("vehicle", {})
        control = carla.VehicleControl(
            throttle=float(vehicle_config.get("fixed_throttle", 0.30)),
            steer=float(steer),
            brake=float(vehicle_config.get("brake", 0.0)),
        )
        self.vehicle.apply_control(control)

    def _tick(self) -> None:
        if bool(self.config.get("carla", {}).get("synchronous_mode", True)):
            self.world.tick()
        else:
            self.world.wait_for_tick()

    def _read_observation(self) -> np.ndarray:
        from queue import Empty
        try:
            observation = self.camera.get_observation(timeout=2.0)
            self.last_observation = observation
            self._camera_fallback_count = 0
        except Empty:
            if self.last_observation is None:
                raise
            self._camera_fallback_count += 1
        return self.last_observation

    def _action_to_steer(self, action) -> float:
        if self.action_mode == "continuous":
            steer = float(np.asarray(action, dtype=np.float32).reshape(-1)[0])
            return float(np.clip(steer, -self.max_steer, self.max_steer))

        action_index = int(action)
        if action_index < 0 or action_index >= len(self.discrete_steers):
            raise ValueError(f"Discrete action {action_index} is out of range.")
        return self.discrete_steers[action_index]

    def _speed_mps(self) -> float:
        velocity = self.vehicle.get_velocity()
        return float(np.sqrt(velocity.x**2 + velocity.y**2 + velocity.z**2))

    def _update_stationary_steps(self, speed: float) -> None:
        env_config = self.config.get("env", {})
        if speed < float(env_config.get("min_speed_mps", 0.1)):
            self.stationary_steps += 1
        else:
            self.stationary_steps = 0

    def _build_info(
        self,
        metrics: RouteMetrics,
        termination: TerminationResult | None,
        reward_breakdown: RewardBreakdown | None,
        steer: float,
        speed: float,
        collision: bool,
    ) -> dict[str, Any]:
        termination = termination or TerminationResult(
            terminated=False,
            truncated=False,
            success=False,
            lane_departure=False,
            wrong_heading=False,
            timeout=False,
            stuck=False,
            reason=None,
        )
        reward_breakdown = reward_breakdown or RewardBreakdown(
            total=0.0,
            reward_lane=0.0,
            reward_heading=0.0,
            reward_smooth=0.0,
            reward_terminal=0.0,
        )
        return {
            "route_id": self.route_definition.route_id if self.route_definition else None,
            "town": self.config.get("carla", {}).get("town"),
            "weather": self.config.get("carla", {}).get("weather"),
            "lateral_error": float(metrics.lateral_error),
            "heading_error": float(metrics.heading_error),
            "steer": float(steer),
            "speed": float(speed),
            "speed_mps": float(speed),
            "route_completion": float(metrics.route_completion),
            "closest_wp_index": int(metrics.closest_wp_index),
            "lane_width": float(metrics.lane_width),
            "collision": bool(collision),
            "lane_departure": bool(termination.lane_departure),
            "wrong_heading": bool(termination.wrong_heading),
            "success": bool(termination.success),
            "timeout": bool(termination.timeout),
            "stuck": bool(termination.stuck),
            "termination_reason": termination.reason,
            "reward_lane": float(reward_breakdown.reward_lane),
            "reward_heading": float(reward_breakdown.reward_heading),
            "reward_smooth": float(reward_breakdown.reward_smooth),
            "reward_terminal": float(reward_breakdown.reward_terminal),
            "episode_step": int(self.episode_step),
            # Backward-compatible aliases for earlier scripts/docs.
            "cross_track_error": float(metrics.lateral_error),
            "offroad": bool(termination.lane_departure),
        }
