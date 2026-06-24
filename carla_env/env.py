from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Any

import gymnasium as gym
import numpy as np
from gymnasium import spaces

from carla_env.reward import RewardBreakdown, build_reward_weights, compute_lane_following_reward
from carla_env.route_manager import RouteManager, RouteMetrics
from carla_env.sensors import CameraSensor, CollisionSensor
from carla_env.termination import TerminationResult, check_termination


class CenteredContinuousSteerBox(spaces.Box):
    def __init__(
        self,
        low: np.ndarray,
        high: np.ndarray,
        dtype: np.dtype,
        sample_mean: float = 0.0,
        sample_sigma: float = 0.05,
    ):
        super().__init__(low=low, high=high, dtype=dtype)
        self._sample_mean = float(sample_mean)
        self._sample_sigma = float(sample_sigma)

    def sample(self, mask=None, probability=None):
        if mask is not None or probability is not None:
            return super().sample(mask=mask, probability=probability)
        sample = self.np_random.normal(
            loc=self._sample_mean,
            scale=self._sample_sigma,
            size=self.shape,
        ).astype(self.dtype)
        return np.clip(sample, self.low, self.high).astype(self.dtype)


class CarlaLaneFollowingEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, config: dict[str, Any]):
        super().__init__()
        self.config = config
        self.client = None
        self.world = None
        self.original_settings = None
        self.hero_anchor = None
        self.vehicle = None
        self.camera = None
        self.collision_sensor = None
        self.route_manager: RouteManager | None = None
        self.route_definition = None
        self.episode_step = 0
        self.stationary_steps = 0
        self.previous_steer = 0.0
        self._applied_steer = 0.0
        self.last_observation = None
        self._spectator_initialized = False
        self._camera_fallback_count = 0
        self._current_weather_name: str | None = None
        self.reward_weights = build_reward_weights(config)
        self._spawn_config: dict | None = self._load_spawn_config()
        self._current_hero_anchor_index: int | None = None
        self._anchor_cycle_index: int = 0   # hero_anchors 순환 위치
        self._total_episodes: int = 0        # 누적 에피소드 수
        self._anchor_switch_every: int = int(
            config.get("env", {}).get("anchor_switch_every", 10)
        )
        self._spawn_switch_every_steps: int = int(
            config.get("env", {}).get("spawn_switch_every_steps", 0)
        )
        self._global_step_count: int = 0
        self._last_spawn_switch_step: int = -self._spawn_switch_every_steps
        self._held_spawn_data: dict[str, Any] | None = None
        self._last_spawn_index: int | None = None
        self._last_map_number: int | None = None

        observation_config = config.get("observation", {})
        self._frame_stack = int(observation_config.get("frame_stack", 1))
        self._frame_interval = int(observation_config.get("frame_interval", 1))
        self._history_len = self._frame_stack * max(self._frame_interval, 1)
        self._raw_history: deque[np.ndarray] = deque(maxlen=self._history_len)

        camera_config = config.get("camera", {})
        image_height = int(camera_config.get("image_height", 84))
        image_width = int(camera_config.get("image_width", 84))
        self.observation_space = spaces.Box(
            low=0,
            high=255,
            shape=(image_height, image_width, 3 * self._frame_stack),
            dtype=np.uint8,
        )

        vehicle_config = config.get("vehicle", {})
        self.max_steer = float(vehicle_config.get("max_steer", 0.5))
        self.discrete_steers = [float(value) for value in config.get("discrete_steers", [-0.5, -0.25, 0.0, 0.25, 0.5])]

        action_mode = config.get("env", {}).get("action_mode", "continuous")
        self.action_mode = action_mode
        if action_mode == "continuous":
            low = np.array([-self.max_steer], dtype=np.float32)
            high = np.array([self.max_steer], dtype=np.float32)
            env_config = config.get("env", {})
            random_action_sigma = env_config.get("continuous_random_action_sigma")
            if random_action_sigma is not None and float(random_action_sigma) > 0.0:
                self.action_space = CenteredContinuousSteerBox(
                    low=low,
                    high=high,
                    dtype=np.float32,
                    sample_mean=float(env_config.get("continuous_random_action_mean", 0.0)),
                    sample_sigma=float(random_action_sigma),
                )
            else:
                self.action_space = spaces.Box(low=low, high=high, dtype=np.float32)
        elif action_mode == "discrete":
            self.action_space = spaces.Discrete(len(self.discrete_steers))
        else:
            raise ValueError(f"Unsupported action_mode: {action_mode}")

    def reset(self, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        self._total_episodes += 1
        self._cleanup_actors()
        self._ensure_connected()
        if self._spawn_switch_every_steps <= 0:
            self._maybe_rotate_hero_anchor()
        self._apply_weather()
        self._spawn_vehicle_and_sensors()
        self.episode_step = 0
        self.stationary_steps = 0
        self.previous_steer = 0.0
        self._applied_steer = 0.0
        if self.collision_sensor:
            self.collision_sensor.reset()
        if self.camera:
            self.camera.clear()

        warmup_ticks = int(self.config.get("env", {}).get("spawn_warmup_ticks", 20))
        for _ in range(warmup_ticks):
            self._tick()
        self.camera.clear()

        self._update_spectator()

        # Pre-fill frame history with first frame
        from queue import Empty
        try:
            first_frame = self.camera.get_observation(timeout=2.0)
        except Empty:
            raise RuntimeError("Camera did not produce an image after reset warmup.")
        self.last_observation = first_frame
        self._raw_history.clear()
        for _ in range(self._history_len):
            self._raw_history.append(first_frame.copy())
        observation = self._build_stacked_observation()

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

        target_steer = self._action_to_steer(action)
        steer = self._apply_vehicle_control(target_steer)
        self._tick()
        self.episode_step += 1
        self._global_step_count += 1
        self._update_spectator()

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

    def _cleanup_actors(self) -> None:
        """에피소드 전환 시 vehicle과 sensor만 정리. world/client는 유지."""
        for actor in (self.camera, self.collision_sensor):
            if actor is not None:
                try:
                    actor.destroy()
                except Exception:
                    pass
        self.camera = None
        self.collision_sensor = None

        if self.vehicle is not None:
            try:
                if self.vehicle.is_alive:
                    self.vehicle.destroy()
            except Exception:
                pass
            self.vehicle = None

        self.route_definition = None

    def _ensure_connected(self) -> None:
        """world 연결이 살아있으면 그대로 재사용, 끊어진 경우에만 재연결."""
        if self.world is not None:
            try:
                self.world.get_snapshot()
                return
            except Exception:
                self.world = None
                self.client = None
                self.original_settings = None
        self._connect()

    def close(self) -> None:
        self._cleanup_actors()

        if self.world is not None and self.original_settings is not None:
            try:
                self.world.apply_settings(self.original_settings)
            except Exception:
                pass
            self.original_settings = None
        self.world = None
        self.client = None
        # route_manager는 유지 — RNG 상태 보존으로 매 reset마다 다른 route 선택 가능
        # hero_anchor는 삭제하지 않음 — 타일 스트리밍 유지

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

        if bool(carla_config.get("synchronous_mode", True)):
            settings = self.world.get_settings()
            settings.synchronous_mode = True
            settings.fixed_delta_seconds = float(carla_config.get("fixed_delta_seconds", 0.1))
            self.world.apply_settings(settings)

        settings = self.world.get_settings()
        settings.tile_stream_distance = float(carla_config.get("tile_stream_distance", 2000))
        settings.actor_active_distance = float(carla_config.get("actor_active_distance", 2000))
        self.world.apply_settings(settings)

        self._spawn_hero_anchor()
        if self.route_manager is None:
            self.route_manager = RouteManager(self.world, self.config)
        else:
            self.route_manager.update_world(self.world)

    def _apply_weather(self) -> None:
        """Set fixed evaluation weather, or sample training weather when configured."""
        import carla
        import random as _random

        fixed_weather = self.config.get("carla", {}).get("weather", "ClearNoon")
        is_evaluation = bool(self.config.get("evaluation", {}).get("condition"))
        pool = self.config.get("weather", {}).get("train_pool", [])
        if is_evaluation:
            name = fixed_weather
        elif pool:
            name = _random.choice(pool)
        else:
            name = fixed_weather

        if name:
            self.world.set_weather(getattr(carla.WeatherParameters, name))
            self._current_weather_name = name

    def _use_random_spawn(self) -> bool:
        """spawn_config 기반 랜덤 spawn 사용 여부 결정.

        조건:
          - spawn_config 로드됨
          - route_id 미지정 (eval config 제외)
          - spawn_config.town이 현재 carla.town과 일치
        """
        if not self._spawn_config:
            return False
        if self.config.get("route", {}).get("route_id"):
            return False
        spawn_town = self._spawn_config.get("town", "")
        carla_town = self.config.get("carla", {}).get("town", "")
        return bool(spawn_town) and (spawn_town in carla_town or carla_town in spawn_town)

    def _load_spawn_config(self) -> dict | None:
        import json
        cfg_file = self.config.get("route", {}).get("spawn_config_file")
        if not cfg_file:
            return None
        path = Path(__file__).resolve().parents[1] / cfg_file
        if not path.exists():
            return None
        with path.open(encoding="utf-8") as f:
            return json.load(f)

    def _lift_hero_anchor(self) -> None:
        """hero anchor를 도로 100m 위로 올려 훈련 차량 경로를 막지 않도록 한다.

        CARLA Large Map의 타일 스트리밍은 XY 거리 기준이므로
        Z를 높여도 스트리밍 트리거 효과는 유지된다.
        """
        import carla
        if self.hero_anchor is None:
            return
        self.hero_anchor.set_simulate_physics(False)
        loc = self.hero_anchor.get_location()
        self.hero_anchor.set_location(carla.Location(x=loc.x, y=loc.y, z=loc.z + 100.0))
        self.hero_anchor.set_target_velocity(carla.Vector3D(0.0, 0.0, 0.0))

    def _spawn_hero_anchor(self) -> None:
        existing = [a for a in self.world.get_actors() if a.attributes.get("role_name") == "hero"]
        if existing:
            self.hero_anchor = existing[0]
            if self._current_hero_anchor_index is None and self._use_random_spawn():
                self._current_hero_anchor_index = self._spawn_config["hero_anchors"][0]["index"]
            self._lift_hero_anchor()
            return

        bp = self.world.get_blueprint_library().find("vehicle.tesla.model3")
        bp.set_attribute("role_name", "hero")
        spawn_points = self.world.get_map().get_spawn_points()

        if self._use_random_spawn():
            anchor_index = self._spawn_config["hero_anchors"][0]["index"]
        else:
            anchor_index = int(self.config.get("route", {}).get("anchor_spawn_index", 1480))

        self.hero_anchor = self.world.try_spawn_actor(bp, spawn_points[anchor_index])
        self._current_hero_anchor_index = anchor_index
        self._lift_hero_anchor()

    def _maybe_rotate_hero_anchor(self) -> None:
        """anchor_switch_every 에피소드마다 스폰 그룹을 다음 위치로 이동한다."""
        if not self._use_random_spawn():
            return
        if self.hero_anchor is None:
            return
        anchors = self._spawn_config["hero_anchors"]
        # 첫 에피소드(1)는 이동 없이 초기 anchor 사용, 이후 매 N 에피소드마다 이동
        if self._total_episodes == 1:
            return
        if (self._total_episodes - 1) % self._anchor_switch_every != 0:
            return

        self._anchor_cycle_index = (self._anchor_cycle_index + 1) % len(anchors)
        anchor_data = anchors[self._anchor_cycle_index]
        self._move_spawn_group(anchor_data["index"], f"episode {self._total_episodes}")

    def _move_spawn_group(self, group_index: int, reason: str) -> None:
        if self.hero_anchor is None:
            return
        import carla
        sp = self.world.get_map().get_spawn_points()[int(group_index)]
        self.hero_anchor.set_location(
            carla.Location(x=sp.location.x, y=sp.location.y, z=sp.location.z + 100.0)
        )
        self._current_hero_anchor_index = int(group_index)
        print(f"[Hero] spawn group -> index={group_index} ({reason})")
        for _ in range(60):
            self._tick()

    def _sample_training_spawn(self) -> int:
        """훈련 스폰을 선택한다. step 기반 전환이 켜져 있으면 지정 스텝 동안 같은 스폰을 유지한다."""
        import random as _random

        excluded: set[int] = set()
        route_config = self.config.get("route", {})
        for key in ("exclude_spawn_indices", "removed_slow_spawns", "removed_unstable_spawns"):
            excluded.update(int(v) for v in route_config.get(key, []))
            excluded.update(int(v) for v in self._spawn_config.get(key, []))

        spawns = self._spawn_config["training_spawns"]
        if self._spawn_switch_every_steps > 0:
            held_is_valid = (
                self._held_spawn_data is not None
                and int(self._held_spawn_data["index"]) not in excluded
            )
            steps_since_switch = self._global_step_count - self._last_spawn_switch_step
            if held_is_valid and steps_since_switch < self._spawn_switch_every_steps:
                selected = self._held_spawn_data
            else:
                filtered = [s for s in spawns if int(s["index"]) not in excluded]
                if not filtered:
                    raise RuntimeError("No training spawn remains after applying excluded spawn indices.")
                selected = _random.choice(filtered)
                self._held_spawn_data = selected
                self._last_spawn_switch_step = self._global_step_count
                group_index = int(selected["hero_anchor"])
                if group_index != self._current_hero_anchor_index:
                    self._move_spawn_group(
                        group_index,
                        f"spawn switch at step {self._global_step_count}",
                    )
        else:
            local_spawns = [s for s in spawns if s["hero_anchor"] == self._current_hero_anchor_index]
            if not local_spawns:
                local_spawns = spawns
            filtered = [s for s in local_spawns if int(s["index"]) not in excluded]
            if not filtered:
                filtered = [s for s in spawns if int(s["index"]) not in excluded]
            if not filtered:
                raise RuntimeError("No training spawn remains after applying excluded spawn indices.")
            selected = _random.choice(filtered)

        group_index = int(selected.get("hero_anchor", -1))
        if group_index >= 0:
            self._current_hero_anchor_index = group_index
        self._last_spawn_index = int(selected["index"])
        self._last_map_number = int(selected.get("map_number", -1))
        return self._last_spawn_index

    def _spawn_vehicle_and_sensors(self) -> None:
        blueprint_library = self.world.get_blueprint_library()
        vehicle_config = self.config.get("vehicle", {})
        blueprints = blueprint_library.filter(vehicle_config.get("blueprint_filter", "vehicle.tesla.model3"))
        if not blueprints:
            raise RuntimeError("No vehicle blueprint matched the configured filter.")
        vehicle_blueprint = blueprints[0]
        vehicle_blueprint.set_attribute("role_name", "hero1")

        if self._use_random_spawn():
            # random spawn mode: route_id 미지정 시에만 사용 (eval config 제외)
            spawn_index = self._sample_training_spawn()
            episode_length_m = float(self._spawn_config["episode_length_m"])
            step_distance = float(self._spawn_config.get("step_distance", 1.0))
            self.route_definition = self.route_manager.prepare_dynamic_route(
                spawn_index, episode_length_m, step_distance
            )
            if "max_steps" in self._spawn_config:
                self.config.setdefault("termination", {})["max_steps"] = self._spawn_config["max_steps"]
        else:
            self.route_definition = self.route_manager.prepare_route()
        spawn_transform = self.route_manager.start_transform()
        self.vehicle = self.world.try_spawn_actor(vehicle_blueprint, spawn_transform)

        if self.vehicle is None:
            import carla as _carla
            # hero anchor가 같은 위치를 점유한 경우, 경로 위 앞쪽(5m~)부터 소환 시도
            for wp in self.route_manager.waypoints[5:30]:
                alt = _carla.Transform(
                    _carla.Location(x=wp.x, y=wp.y, z=wp.z + 0.5),
                    _carla.Rotation(yaw=wp.yaw),
                )
                self.vehicle = self.world.try_spawn_actor(vehicle_blueprint, alt)
                if self.vehicle:
                    break

        if self.vehicle is None:
            raise RuntimeError(
                f"Could not spawn ego vehicle for route '{self.route_definition.route_id}'. "
                "Verify the route spawn transform or clear existing actors."
            )

        self.camera = CameraSensor(self.world, self.vehicle, self.config)
        self.camera.spawn()
        self.collision_sensor = CollisionSensor(self.world, self.vehicle)
        self.collision_sensor.spawn()

    def _build_stacked_observation(self) -> np.ndarray:
        """frame_stack개의 프레임을 frame_interval 간격으로 선택해 axis=2로 연결한다."""
        history = list(self._raw_history)  # oldest → newest
        n = len(history)
        frames = []
        for i in range(self._frame_stack - 1, -1, -1):
            idx = max(0, n - 1 - i * self._frame_interval)
            frames.append(history[idx])
        return np.concatenate(frames, axis=2)  # (H, W, 3*frame_stack)

    def _apply_vehicle_control(self, steer: float) -> float:
        import carla

        vehicle_config = self.config.get("vehicle", {})
        max_delta = vehicle_config.get("max_steer_delta_per_step")
        if max_delta is not None:
            max_delta = float(max_delta)
            delta = float(np.clip(steer - self._applied_steer, -max_delta, max_delta))
            steer = self._applied_steer + delta
        self._applied_steer = float(np.clip(steer, -self.max_steer, self.max_steer))
        control = carla.VehicleControl(
            throttle=float(vehicle_config.get("fixed_throttle", 0.30)),
            steer=self._applied_steer,
            brake=float(vehicle_config.get("brake", 0.0)),
        )
        self.vehicle.apply_control(control)
        return self._applied_steer

    def _tick(self) -> None:
        if bool(self.config.get("carla", {}).get("synchronous_mode", True)):
            self.world.tick()
        else:
            self.world.wait_for_tick()

    def _read_observation(self) -> np.ndarray:
        from queue import Empty
        try:
            frame = self.camera.get_observation(timeout=2.0)
            self.last_observation = frame
            self._camera_fallback_count = 0
        except Empty:
            if self.last_observation is None:
                raise
            frame = self.last_observation
            self._camera_fallback_count += 1
        self._raw_history.append(frame)
        return self._build_stacked_observation()

    def _action_to_steer(self, action) -> float:
        if self.action_mode == "continuous":
            steer = float(np.asarray(action, dtype=np.float32).reshape(-1)[0])
            return float(np.clip(steer, -self.max_steer, self.max_steer))

        action_index = int(action)
        if action_index < 0 or action_index >= len(self.discrete_steers):
            raise ValueError(f"Discrete action {action_index} is out of range.")
        return self.discrete_steers[action_index]

    def _update_spectator(self) -> None:
        if not self.config.get("carla", {}).get("update_spectator", False):
            return
        import carla
        import math
        spectator = self.world.get_spectator()
        t = self.vehicle.get_transform()
        yaw_rad = math.radians(t.rotation.yaw)
        back = 20.0
        height = 15.0
        loc = carla.Location(
            x=t.location.x - back * math.cos(yaw_rad),
            y=t.location.y - back * math.sin(yaw_rad),
            z=t.location.z + height,
        )
        spectator.set_transform(carla.Transform(
            loc,
            carla.Rotation(pitch=-25, yaw=t.rotation.yaw),
        ))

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
            "spawn_index": self._last_spawn_index,
            "spawn_group_index": self._current_hero_anchor_index,
            "global_step_count": self._global_step_count,
            "spawn_switch_every_steps": self._spawn_switch_every_steps,
            "map_number": self._last_map_number,
            "town": self.config.get("carla", {}).get("town"),
            "weather": self._current_weather_name,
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
