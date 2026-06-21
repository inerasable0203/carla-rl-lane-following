from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TerminationResult:
    terminated: bool
    truncated: bool
    success: bool
    lane_departure: bool
    wrong_heading: bool
    timeout: bool
    stuck: bool
    reason: str | None


def check_termination(
    lateral_error: float,
    heading_error: float,
    lane_width: float,
    route_completion: float,
    collision: bool,
    episode_step: int,
    stationary_steps: int,
    config: dict,
) -> TerminationResult:
    termination_config = config.get("termination", {})
    lane_departure_ratio = float(termination_config.get("lane_departure_ratio", 0.5))
    lane_departure_grace_steps = int(termination_config.get("lane_departure_grace_steps", 0))
    max_heading_error = float(termination_config.get("max_heading_error", 1.57079632679))
    max_steps = int(termination_config.get("max_steps", config.get("env", {}).get("max_episode_steps", 1000)))
    success_completion = float(termination_config.get("success_completion", 0.95))
    stuck_steps = int(termination_config.get("stuck_steps", config.get("env", {}).get("max_stationary_steps", 80)))

    lane_departure_detected = abs(lateral_error) > lane_departure_ratio * lane_width
    lane_departure = lane_departure_detected and episode_step > lane_departure_grace_steps
    wrong_heading = abs(heading_error) > max_heading_error
    success = route_completion >= success_completion
    timeout = episode_step >= max_steps
    stuck = stationary_steps >= stuck_steps

    reason = None
    if collision:
        reason = "collision"
    elif lane_departure:
        reason = "lane_departure"
    elif wrong_heading:
        reason = "wrong_heading"
    elif success:
        reason = "success"
    elif timeout:
        reason = "timeout"
    elif stuck:
        reason = "stuck"

    terminated = bool(collision or lane_departure or wrong_heading or success)
    truncated = bool(timeout or stuck)
    return TerminationResult(
        terminated=terminated,
        truncated=truncated,
        success=success,
        lane_departure=lane_departure,
        wrong_heading=wrong_heading,
        timeout=timeout,
        stuck=stuck,
        reason=reason,
    )
