from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np


def normalize_angle(angle: float) -> float:
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle


@dataclass(frozen=True)
class TargetWaypoint:
    x: float
    y: float
    z: float
    yaw: float
    lane_width: float


@dataclass(frozen=True)
class RouteDefinition:
    route_id: str
    town: str | None
    weather: str | None
    spawn_point_index: int | None
    spawn_transform: dict[str, float] | None
    length_m: float
    step_distance: float
    stop_at_junction: bool
    waypoints: tuple[TargetWaypoint, ...]


@dataclass(frozen=True)
class RouteMetrics:
    lateral_error: float
    heading_error: float
    route_completion: float
    closest_wp_index: int
    lane_width: float


def _repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _resolve_path(path: str | Path) -> Path:
    route_path = Path(path)
    if route_path.is_absolute():
        return route_path
    return _repo_root() / route_path


def _waypoint_from_dict(data: dict[str, Any]) -> TargetWaypoint:
    return TargetWaypoint(
        x=float(data["x"]),
        y=float(data["y"]),
        z=float(data.get("z", 0.0)),
        yaw=float(data["yaw"]),
        lane_width=float(data.get("lane_width", 3.5)),
    )


def load_routes(path: str | Path) -> list[RouteDefinition]:
    route_path = _resolve_path(path)
    with route_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    routes = []
    for item in data.get("routes", []):
        waypoints = tuple(_waypoint_from_dict(wp) for wp in item.get("waypoints", []))
        routes.append(
            RouteDefinition(
                route_id=str(item["id"]),
                town=item.get("town"),
                weather=item.get("weather"),
                spawn_point_index=item.get("spawn_point_index"),
                spawn_transform=item.get("spawn_transform"),
                length_m=float(item.get("length_m", 120.0)),
                step_distance=float(item.get("step_distance", 1.0)),
                stop_at_junction=bool(item.get("stop_at_junction", True)),
                waypoints=waypoints,
            )
        )

    if not routes:
        raise ValueError(f"No routes found in {route_path}")
    return routes


class RouteManager:
    def __init__(self, world: Any, config: dict[str, Any]):
        self.world = world
        self.map = world.get_map()
        self.config = config
        self.route_config = config.get("route", {})
        self.routes = load_routes(self.route_config.get("route_file", "routes/town11_train_routes.json"))
        self.route: RouteDefinition | None = None
        self.waypoints: list[TargetWaypoint] = []
        self.closest_index = 0
        seed = self.route_config.get("selection_seed")
        self._rng = random.Random(seed)

    def update_world(self, world: Any) -> None:
        """reset 시 새 CARLA world 객체로 갱신한다. RNG 상태는 유지된다."""
        self.world = world
        self.map = world.get_map()

    def select_route(self) -> RouteDefinition:
        route_id = self.route_config.get("route_id")
        if route_id:
            for route in self.routes:
                if route.route_id == route_id:
                    self.route = route
                    return route
            raise ValueError(f"Route id '{route_id}' was not found.")

        self.route = self._rng.choice(self.routes)
        return self.route

    def prepare_route(self) -> RouteDefinition:
        route = self.select_route()
        self._validate_town(route)
        if route.waypoints:
            self.waypoints = list(route.waypoints)
        else:
            self.waypoints = self._generate_waypoints(route)
        if len(self.waypoints) < 2:
            raise RuntimeError(f"Route '{route.route_id}' has fewer than two target waypoints.")
        self.closest_index = 0
        return route

    def start_transform(self):
        if self.route is None:
            raise RuntimeError("Call prepare_route() before requesting the start transform.")

        import carla

        if self.route.spawn_transform:
            data = self.route.spawn_transform
            return carla.Transform(
                carla.Location(
                    x=float(data["x"]),
                    y=float(data["y"]),
                    z=float(data.get("z", 0.5)),
                ),
                carla.Rotation(
                    pitch=float(data.get("pitch", 0.0)),
                    yaw=float(data.get("yaw", 0.0)),
                    roll=float(data.get("roll", 0.0)),
                ),
            )

        if self.route.spawn_point_index is not None:
            spawn_points = self.map.get_spawn_points()
            if not spawn_points:
                raise RuntimeError("Current CARLA map has no spawn points.")
            index = int(self.route.spawn_point_index) % len(spawn_points)
            return spawn_points[index]

        first = self.waypoints[0]
        return carla.Transform(
            carla.Location(x=first.x, y=first.y, z=first.z + 0.5),
            carla.Rotation(yaw=first.yaw),
        )

    def metrics(self, vehicle: Any) -> RouteMetrics:
        transform = vehicle.get_transform()
        location = transform.location
        vehicle_xy = np.array([location.x, location.y], dtype=np.float64)

        search_back = int(self.route_config.get("search_back", 5))
        search_ahead = int(self.route_config.get("search_ahead", 30))
        start = max(self.closest_index - search_back, 0)
        end = min(self.closest_index + search_ahead + 1, len(self.waypoints))
        candidates = self.waypoints[start:end]
        distances = [
            float(np.linalg.norm(vehicle_xy - np.array([wp.x, wp.y], dtype=np.float64)))
            for wp in candidates
        ]
        local_index = int(np.argmin(distances))
        self.closest_index = start + local_index
        target = self.waypoints[self.closest_index]

        waypoint_xy = np.array([target.x, target.y], dtype=np.float64)
        waypoint_yaw = math.radians(target.yaw)
        right_vector = np.array([math.sin(waypoint_yaw), -math.cos(waypoint_yaw)], dtype=np.float64)
        lateral_error = float(np.dot(vehicle_xy - waypoint_xy, right_vector))

        vehicle_yaw = math.radians(transform.rotation.yaw)
        heading_error = normalize_angle(vehicle_yaw - waypoint_yaw)
        route_completion = self.compute_route_completion(self.closest_index)

        return RouteMetrics(
            lateral_error=lateral_error,
            heading_error=heading_error,
            route_completion=route_completion,
            closest_wp_index=self.closest_index,
            lane_width=target.lane_width,
        )

    def compute_route_completion(self, index: int | None = None) -> float:
        if not self.waypoints:
            return 0.0
        current_index = self.closest_index if index is None else index
        denominator = max(len(self.waypoints) - 1, 1)
        return float(min(max(current_index / denominator, 0.0), 1.0))

    def _validate_town(self, route: RouteDefinition) -> None:
        if not route.town:
            return
        map_name = self.map.name
        if not map_name.endswith(route.town):
            raise RuntimeError(
                f"Route '{route.route_id}' expects {route.town}, but current map is {map_name}."
            )

    def prepare_dynamic_route(
        self,
        spawn_index: int,
        episode_length_m: float,
        step_distance: float = 1.0,
    ) -> RouteDefinition:
        """spawn_index에서 출발해 episode_length_m 만큼 waypoint를 동적 생성한다."""
        import carla

        spawn_points = self.map.get_spawn_points()
        sp = spawn_points[spawn_index]
        current = self.map.get_waypoint(
            sp.location,
            project_to_road=True,
            lane_type=carla.LaneType.Driving,
        )
        if current is None:
            raise RuntimeError(f"spawn {spawn_index}에서 도로 waypoint를 얻지 못했습니다.")

        generated: list[TargetWaypoint] = []
        traveled = 0.0
        while traveled <= episode_length_m:
            if generated and current.is_junction:
                break
            generated.append(self._target_from_carla_waypoint(current))
            nexts = current.next(step_distance)
            if not nexts:
                break
            current = nexts[0]
            traveled += step_distance

        if len(generated) < 2:
            raise RuntimeError(f"spawn {spawn_index}에서 충분한 waypoint를 생성할 수 없습니다.")

        route = RouteDefinition(
            route_id=f"dynamic_{spawn_index}",
            town=None,
            weather=None,
            spawn_point_index=spawn_index,
            spawn_transform=None,
            length_m=float(traveled),
            step_distance=step_distance,
            stop_at_junction=True,
            waypoints=tuple(generated),
        )
        self.route = route
        self.waypoints = generated
        self.closest_index = 0
        return route

    def _generate_waypoints(self, route: RouteDefinition) -> list[TargetWaypoint]:
        if route.spawn_point_index is None and not route.spawn_transform:
            raise RuntimeError(
                f"Route '{route.route_id}' must define waypoints, spawn_point_index, or spawn_transform."
            )

        if route.spawn_transform:
            import carla

            data = route.spawn_transform
            start_location = carla.Location(
                x=float(data["x"]),
                y=float(data["y"]),
                z=float(data.get("z", 0.0)),
            )
            current = self.map.get_waypoint(start_location, project_to_road=True)
        else:
            spawn_points = self.map.get_spawn_points()
            if not spawn_points:
                raise RuntimeError("Current CARLA map has no spawn points.")
            index = int(route.spawn_point_index) % len(spawn_points)
            current = self.map.get_waypoint(spawn_points[index].location, project_to_road=True)

        if current is None:
            raise RuntimeError(f"Could not create a map waypoint for route '{route.route_id}'.")

        generated = []
        traveled = 0.0
        while traveled <= route.length_m:
            if route.stop_at_junction and generated and current.is_junction:
                break
            generated.append(self._target_from_carla_waypoint(current))
            next_candidates = current.next(route.step_distance)
            if not next_candidates:
                break
            current = next_candidates[0]
            traveled += route.step_distance

        return generated

    @staticmethod
    def _target_from_carla_waypoint(waypoint: Any) -> TargetWaypoint:
        transform = waypoint.transform
        location = transform.location
        return TargetWaypoint(
            x=float(location.x),
            y=float(location.y),
            z=float(location.z),
            yaw=float(transform.rotation.yaw),
            lane_width=float(getattr(waypoint, "lane_width", 3.5)),
        )
