from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from carla_env.config import load_config
from carla_env.route_manager import RouteManager, load_routes


DEFAULT_ROUTE_FILES = [
    "routes/town11_train_routes.json",
    "routes/town11_unseen_routes.json",
    "routes/town12_eval_routes.json",
]


def validate_json_only(route_files: list[str]) -> None:
    for route_file in route_files:
        routes = load_routes(route_file)
        print(f"{route_file}: {len(routes)} route(s)")
        for route in routes:
            source = "manual waypoints" if route.waypoints else f"spawn {route.spawn_point_index}"
            print(f"  - {route.route_id}: town={route.town}, source={source}, length_m={route.length_m}")


def validate_with_carla(config_path: str, route_files: list[str]) -> None:
    try:
        import carla
    except ImportError as exc:
        raise SystemExit("CARLA Python API is not importable.") from exc

    base_config = load_config(config_path)
    carla_config = base_config.get("carla", {})
    client = carla.Client(carla_config.get("host", "127.0.0.1"), int(carla_config.get("port", 2000)))
    client.set_timeout(float(carla_config.get("timeout_seconds", 10.0)))

    for route_file in route_files:
        routes = load_routes(route_file)
        for route in routes:
            if not route.town:
                raise SystemExit(f"Route {route.route_id} has no town.")
            world = client.load_world(route.town)
            config = dict(base_config)
            config["route"] = dict(base_config.get("route", {}))
            config["route"]["route_file"] = route_file
            config["route"]["route_id"] = route.route_id
            manager = RouteManager(world, config)
            manager.prepare_route()
            print(
                f"{route.route_id}: town={route.town}, "
                f"generated_waypoints={len(manager.waypoints)}, "
                f"start_spawn={route.spawn_point_index}"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate route JSON files.")
    parser.add_argument("route_files", nargs="*", default=DEFAULT_ROUTE_FILES)
    parser.add_argument("--config", default="configs/env_town11_train.yaml")
    parser.add_argument("--with-carla", action="store_true")
    args = parser.parse_args()

    if args.with_carla:
        validate_with_carla(args.config, args.route_files)
    else:
        validate_json_only(args.route_files)


if __name__ == "__main__":
    main()
