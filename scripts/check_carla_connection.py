from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from carla_env.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Check CARLA client-server connectivity.")
    parser.add_argument("--config", default="configs/env_town11_train.yaml")
    parser.add_argument(
        "--check-maps",
        nargs="*",
        default=None,
        help="Optionally load and verify map availability. Defaults to Town11 Town12 when passed without values.",
    )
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
    configured_town = carla_config.get("town")
    world = client.get_world()
    if configured_town and configured_town not in world.get_map().name and args.check_maps is not None:
        world = client.load_world(configured_town)

    print("CARLA connection OK")
    print(f"Server version: {client.get_server_version()}")
    print(f"Client version: {client.get_client_version()}")
    print(f"Map: {world.get_map().name}")
    print(f"Spawn points: {len(world.get_map().get_spawn_points())}")

    if args.check_maps is not None:
        maps = args.check_maps or ["Town11", "Town12"]
        for town in maps:
            try:
                checked_world = client.load_world(town)
            except RuntimeError as exc:
                print(f"{town}: unavailable ({exc})")
            else:
                print(f"{town}: OK ({len(checked_world.get_map().get_spawn_points())} spawn points)")


if __name__ == "__main__":
    main()
