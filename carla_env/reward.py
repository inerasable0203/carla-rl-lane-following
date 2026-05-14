from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class RewardWeights:
    base_reward: float = 1.0
    alpha_lateral: float = 1.0
    beta_heading: float = 0.5
    gamma_smooth: float = 0.1
    heading_norm: float = math.pi / 2.0
    fail_penalty: float = -10.0
    success_bonus: float = 10.0


@dataclass(frozen=True)
class RewardBreakdown:
    total: float
    reward_lane: float
    reward_heading: float
    reward_smooth: float
    reward_terminal: float


def build_reward_weights(config: dict) -> RewardWeights:
    reward_config = config.get("reward", {})
    return RewardWeights(
        base_reward=float(reward_config.get("base_reward", 1.0)),
        alpha_lateral=float(reward_config.get("alpha_lateral", 1.0)),
        beta_heading=float(reward_config.get("beta_heading", 0.5)),
        gamma_smooth=float(reward_config.get("gamma_smooth", 0.1)),
        heading_norm=float(reward_config.get("heading_norm", math.pi / 2.0)),
        fail_penalty=float(reward_config.get("fail_penalty", -10.0)),
        success_bonus=float(reward_config.get("success_bonus", 10.0)),
    )


def compute_lane_following_reward(
    lateral_error: float,
    heading_error: float,
    lane_width: float,
    steer: float,
    previous_steer: float,
    collision: bool,
    lane_departure: bool,
    wrong_heading: bool,
    success: bool,
    weights: RewardWeights,
) -> RewardBreakdown:
    lane_norm = max(lane_width / 2.0, 1e-6)
    heading_norm = max(weights.heading_norm, 1e-6)

    reward_lane = -weights.alpha_lateral * min(abs(lateral_error) / lane_norm, 1.0)
    reward_heading = -weights.beta_heading * min(abs(heading_error) / heading_norm, 1.0)
    reward_smooth = -weights.gamma_smooth * abs(steer - previous_steer)

    reward_terminal = 0.0
    if collision or lane_departure or wrong_heading:
        reward_terminal += weights.fail_penalty
    if success:
        reward_terminal += weights.success_bonus

    total = weights.base_reward + reward_lane + reward_heading + reward_smooth + reward_terminal
    return RewardBreakdown(
        total=float(total),
        reward_lane=float(reward_lane),
        reward_heading=float(reward_heading),
        reward_smooth=float(reward_smooth),
        reward_terminal=float(reward_terminal),
    )
