from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RewardWeights:
    cross_track_weight: float = 1.0
    heading_weight: float = 0.5
    alive_bonus: float = 0.05
    collision_penalty: float = 25.0
    offroad_penalty: float = 10.0


def build_reward_weights(config: dict) -> RewardWeights:
    reward_config = config.get("reward", {})
    return RewardWeights(
        cross_track_weight=float(reward_config.get("cross_track_weight", 1.0)),
        heading_weight=float(reward_config.get("heading_weight", 0.5)),
        alive_bonus=float(reward_config.get("alive_bonus", 0.05)),
        collision_penalty=float(reward_config.get("collision_penalty", 25.0)),
        offroad_penalty=float(reward_config.get("offroad_penalty", 10.0)),
    )


def compute_lane_following_reward(
    cross_track_error: float,
    heading_error: float,
    collision: bool,
    offroad: bool,
    weights: RewardWeights,
) -> float:
    reward = weights.alive_bonus
    reward -= weights.cross_track_weight * abs(cross_track_error)
    reward -= weights.heading_weight * abs(heading_error)

    if collision:
        reward -= weights.collision_penalty
    if offroad:
        reward -= weights.offroad_penalty

    return float(reward)

