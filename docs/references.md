# Reference repositories

Reference repositories are cloned outside this project at:

```text
C:\Users\ljh\Desktop\carla_rl_references\
```

They are used for design guidance only. Code should not be copied into this
repository without checking the license and clearly documenting the source.

## cjy1992/gym-carla

- URL: https://github.com/cjy1992/gym-carla
- Useful for: Gym-style CARLA environment structure, route planner, observation
  dictionary design, reward and terminal condition placement.
- Project decision: keep our first environment narrower: one RGB front camera,
  fixed throttle, steering-only action, and lane-following metrics.

## bitsauce/Carla-ppo

- URL: https://github.com/bitsauce/Carla-ppo
- Useful for: PPO experiment workflow, lap/route environment split, reward
  experimentation, evaluation utilities, and training pipeline documentation.
- Project decision: use Stable-Baselines3 instead of maintaining a custom PPO
  implementation.

## janwithb/carla-gym-wrapper

- URL: https://github.com/janwithb/carla-gym-wrapper
- Useful for: compact CARLA Gym wrapper layout, pixel/state observation choices,
  synchronous stepping, and data collection wrappers.
- Project decision: start with pixel observation `(H, W, 3)` and add wrappers only
  when training needs them.

## DLR-RM/stable-baselines3

- URL: https://github.com/DLR-RM/stable-baselines3
- Useful for: PPO/SAC/DQN API usage, custom Gymnasium environment checks,
  TensorBoard logging, model saving/loading, and algorithm/action-space
  compatibility.
- Project decision: PPO continuous and PPO discrete are the first required
  experiments. SAC or DQN can be added after the CARLA environment is stable.

