# MDP definition draft

## State

The true simulator state includes vehicle pose, velocity, map geometry, lane
metadata, weather, and sensor state. The agent receives only camera pixels, so
the practical problem is partially observable.

## Observation

- Front RGB camera image.
- Default size: `160x80`.
- Default shape: `(80, 160, 3)`, `uint8`.

## Action

Two action modes are compared under the same observation, reward, and terminal
conditions.

- Continuous: steering value in `[-1.0, 1.0]`.
- Discrete: left, straight, right mapped to `[-0.3, 0.0, 0.3]`.

Throttle is fixed and brake is zero in the first version.

## Reward

```text
reward = alive_bonus
       - cross_track_weight * abs(cross_track_error)
       - heading_weight * abs(heading_error)
       - collision_penalty if collision
       - offroad_penalty if offroad
```

Speed reward is intentionally excluded in the first version to avoid reward
hacking while throttle is fixed.

## Termination

- Collision.
- Off-road or excessive lane center error.
- Maximum episode steps.
- Vehicle stationary for too many steps.

