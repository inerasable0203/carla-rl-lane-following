__all__ = ["CarlaLaneFollowingEnv"]


def __getattr__(name: str):
    if name == "CarlaLaneFollowingEnv":
        from carla_env.env import CarlaLaneFollowingEnv

        return CarlaLaneFollowingEnv
    raise AttributeError(name)
