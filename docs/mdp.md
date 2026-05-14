# MDP definition

This project treats CARLA lane following as an observation-based MDP
approximation. The simulator has full vehicle and map state, but the policy
receives only front RGB images.

## Environment split

- Training: `Town11`, selected two-lane route templates.
- Seen evaluation: `Town11`, same route and weather as training.
- Unseen weather: `Town11`, same route with a new weather preset.
- Unseen route: `Town11`, a route template not used for training.
- Unseen town: `Town12`, a separately verified two-lane route.

Town12 may require CARLA AdditionalMaps for CARLA 0.9.14.

## Observation

- Policy input: front RGB camera image only.
- Default size: `84x84`.
- Default shape: `(84, 84, 3)`, `uint8`, range `[0, 255]`.
- Speed, steering, waypoint, lateral error, and heading error are not policy
  inputs. They are used only for reward, termination, metrics, and logging.

Frame stack, interval frame stack, and FOV ablations are planned later. The
current baseline is RGB single frame with FOV `90`.

## Action

The agent controls steering only. Throttle is fixed at `0.30`, and brake is
zero in the baseline.

- Continuous: `Box([-0.5], [0.5])`.
- Discrete baseline: five steering bins `[-0.5, -0.25, 0.0, 0.25, 0.5]`.
- Three-command steering `[-0.35, 0.0, 0.35]` is reserved for later ablation.

## Route Metrics

Reward and termination are based on a preselected target route waypoint list,
not the nearest lane returned by CARLA at the vehicle location. This prevents
reward from silently switching to the opposite lane after lane departure.

For each step:

```text
lateral_error = dot(vehicle_xy - waypoint_xy, waypoint_right_vector)
heading_error = wrap(vehicle_yaw - waypoint_yaw)
route_completion = closest_waypoint_index / (num_waypoints - 1)
```

## Reward

```text
r_t = 1.0
      - alpha_lateral * min(abs(lateral_error) / (lane_width / 2), 1.0)
      - beta_heading * min(abs(heading_error) / heading_norm, 1.0)
      - gamma_smooth * abs(current_steer - previous_steer)
      + terminal_bonus_or_penalty
```

Initial values:

```text
alpha_lateral = 1.0
beta_heading = 0.5
gamma_smooth = 0.1
heading_norm = pi / 2
failure penalty = -10
success bonus = +10
```

Speed reward is intentionally excluded because throttle is fixed.

## Termination

- Collision.
- Lane departure: `abs(lateral_error) > lane_departure_ratio * lane_width`.
- Wrong heading: `abs(heading_error) > pi / 2`.
- Route completion: `route_completion >= 0.95`.
- Timeout: `episode_step >= max_steps`.
- Optional stuck timeout based on low speed for too many steps.
