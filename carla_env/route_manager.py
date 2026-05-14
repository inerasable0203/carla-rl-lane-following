from __future__ import annotations

import math
from typing import Any


def _normalize_angle(angle: float) -> float:
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle


class RouteManager:
    def __init__(self, world: Any):
        self.world = world
        self.map = world.get_map()

    def lane_errors(self, vehicle: Any) -> tuple[float, float, bool]:
        transform = vehicle.get_transform()
        location = transform.location
        waypoint = self.map.get_waypoint(location, project_to_road=True)
        if waypoint is None:
            return float("inf"), 0.0, True

        lane_location = waypoint.transform.location
        dx = location.x - lane_location.x
        dy = location.y - lane_location.y
        cross_track_error = math.sqrt(dx * dx + dy * dy)

        road_yaw = math.radians(waypoint.transform.rotation.yaw)
        vehicle_yaw = math.radians(transform.rotation.yaw)
        heading_error = _normalize_angle(vehicle_yaw - road_yaw)
        offroad = "Driving" not in str(waypoint.lane_type)

        return cross_track_error, heading_error, offroad
