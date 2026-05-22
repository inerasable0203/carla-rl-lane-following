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
    lane_departure_penalty: float = -50.0
    success_bonus: float = 10.0


@dataclass(frozen=True)
class RewardBreakdown:
    total: float
    reward_lane: float
    reward_heading: float
    reward_smooth: float
    reward_terminal: float


def build_reward_weights(config: dict) -> RewardWeights:
    r = config.get("reward", {})
    return RewardWeights(
        base_reward=float(r.get("base_reward", 1.0)),
        alpha_lateral=float(r.get("alpha_lateral", 1.0)),
        beta_heading=float(r.get("beta_heading", 0.5)),
        gamma_smooth=float(r.get("gamma_smooth", 0.1)),
        heading_norm=float(r.get("heading_norm", math.pi / 2.0)),
        fail_penalty=float(r.get("fail_penalty", -10.0)),
        lane_departure_penalty=float(r.get("lane_departure_penalty", -50.0)),
        success_bonus=float(r.get("success_bonus", 10.0)),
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

    # lateral penalty: 정규화된 횡방향 오차에 alpha 가중 (명세: -alpha * |e_lat| / (W/2))
    lateral_penalty = min(abs(lateral_error) / lane_norm, 1.0)
    reward_lane = -weights.alpha_lateral * lateral_penalty  # 0.0(중앙) ~ -alpha(차선 끝)

    reward_heading = -weights.beta_heading * min(abs(heading_error) / heading_norm, 1.0)

    reward_smooth = -weights.gamma_smooth * abs(steer - previous_steer)

    reward_terminal = 0.0
    if collision or wrong_heading:
        reward_terminal += weights.fail_penalty
    if lane_departure:
        reward_terminal += weights.lane_departure_penalty
    if success:
        reward_terminal += weights.success_bonus

    # 명세 식: base + reward_lane + reward_heading + reward_smooth + reward_terminal
    total = weights.base_reward + reward_lane + reward_heading + reward_smooth + reward_terminal

    return RewardBreakdown(
        total=float(total),
        reward_lane=float(reward_lane),
        reward_heading=float(reward_heading),
        reward_smooth=float(reward_smooth),
        reward_terminal=float(reward_terminal),
    )
