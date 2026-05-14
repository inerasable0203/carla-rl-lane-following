from __future__ import annotations

import argparse

from carla_env.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Check CARLA client-server connectivity.")
    parser.add_argument("--config", default="configs/env_default.yaml")
    args = parser.parse_args()
    config = load_config(args.config)

    try:
        import carla
    except ImportError as exc:
        raise SystemExit(
            "CARLA Python API is not importable. Configure PYTHONPATH or install the matching wheel."
        ) from exc

    carla_config = config.get("carla", {})
    client = carla.Client(carla_config.get("host", "127.0.0.1"), int(carla_config.get("port", 2000)))
    client.set_timeout(float(carla_config.get("timeout_seconds", 10.0)))
    world = client.get_world()

    print("CARLA connection OK")
    print(f"Server version: {client.get_server_version()}")
    print(f"Client version: {client.get_client_version()}")
    print(f"Map: {world.get_map().name}")
    print(f"Spawn points: {len(world.get_map().get_spawn_points())}")


if __name__ == "__main__":
    main()

