"""
모든 spawn point에서 스텝당 실제 소요 시간을 측정하고 정렬 출력한다.

실행 전 CARLA 서버와 load_town11.py가 실행 중이어야 한다.

Usage:
    python scripts/benchmark_spawns.py
    python scripts/benchmark_spawns.py --steps 20 --host 127.0.0.1 --port 2000
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=15, help="spawn당 측정 스텝 수")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=2000)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument(
        "--spawn-config",
        default="configs/spawn_config.json",
        help="spawn_config.json 경로",
    )
    parser.add_argument("--output", default=None, help="CSV 결과 저장 경로")
    args = parser.parse_args()

    import carla

    spawn_config_path = PROJECT_ROOT / args.spawn_config
    with spawn_config_path.open() as f:
        spawn_cfg = json.load(f)

    spawns = spawn_cfg["training_spawns"]
    anchors = {a["index"]: a for a in spawn_cfg["hero_anchors"]}

    client = carla.Client(args.host, args.port)
    client.set_timeout(args.timeout)
    world = client.get_world()

    settings = world.get_settings()
    original_settings = settings
    settings.synchronous_mode = True
    settings.fixed_delta_seconds = 0.1
    settings.tile_stream_distance = 2000
    settings.actor_active_distance = 2000
    world.apply_settings(settings)

    spawn_points = world.get_map().get_spawn_points()
    blueprint_library = world.get_blueprint_library()

    # hero anchor 준비
    hero_actors = [a for a in world.get_actors() if a.attributes.get("role_name") == "hero"]
    hero = hero_actors[0] if hero_actors else None
    current_anchor_index = None

    results: list[dict] = []

    print(f"총 {len(spawns)}개 spawn 벤치마크 시작 (spawn당 {args.steps} steps)\n")

    try:
        for i, spawn in enumerate(spawns):
            map_num = spawn["map_number"]
            spawn_idx = spawn["index"]
            needed_anchor = spawn["hero_anchor"]

            # hero anchor 이동 필요 시
            if needed_anchor != current_anchor_index and hero is not None:
                anchor_sp = spawn_points[needed_anchor]
                hero.set_simulate_physics(False)
                hero.set_location(
                    carla.Location(
                        x=anchor_sp.location.x,
                        y=anchor_sp.location.y,
                        z=anchor_sp.location.z + 100.0,
                    )
                )
                hero.set_target_velocity(carla.Vector3D(0, 0, 0))
                current_anchor_index = needed_anchor
                for _ in range(60):
                    world.tick()

            # 차량 스폰
            bp = blueprint_library.find("vehicle.tesla.model3")
            bp.set_attribute("role_name", "hero1")
            vehicle = world.try_spawn_actor(bp, spawn_points[spawn_idx])
            if vehicle is None:
                print(f"  spawn {spawn_idx:4d} | map #{map_num:3d}: spawn 실패 (skip)")
                results.append({
                    "map_number": map_num,
                    "spawn_index": spawn_idx,
                    "group_index": needed_anchor,
                    "avg_sec_per_step": -1.0,
                    "avg_ms_per_step": -1.0,
                    "steps_per_sec": 0.0,
                    "status": "spawn_failed",
                })
                continue

            # warmup
            for _ in range(10):
                world.tick()

            # 스텝 시간 측정
            times = []
            for _ in range(args.steps):
                t0 = time.perf_counter()
                world.tick()
                times.append(time.perf_counter() - t0)

            avg_sec = sum(times) / len(times)
            steps_per_sec = 1.0 / avg_sec if avg_sec > 0 else 0.0
            results.append({
                "map_number": map_num,
                "spawn_index": spawn_idx,
                "group_index": needed_anchor,
                "avg_sec_per_step": round(avg_sec, 6),
                "avg_ms_per_step": round(avg_sec * 1000.0, 3),
                "steps_per_sec": round(steps_per_sec, 3),
                "status": "ok",
            })

            vehicle.destroy()
            for _ in range(3):
                world.tick()

            print(
                f"  spawn {spawn_idx:4d} | map #{map_num:3d}: "
                f"{avg_sec*1000:.1f} ms/step  ({steps_per_sec:.2f} steps/s)"
            )

    finally:
        world.apply_settings(original_settings)

    # 정렬 출력 (느린 순)
    ok_results = [r for r in results if r["avg_sec_per_step"] >= 0]
    sorted_results = sorted(ok_results, key=lambda r: r["avg_sec_per_step"], reverse=True)

    print("\n" + "=" * 55)
    print("spawn별 스텝 소요 시간 (느린 순, ms/step)")
    print("=" * 55)
    for row in sorted_results:
        flag = "  <- slow" if row["avg_sec_per_step"] > 0.15 else ""
        print(
            f"  spawn {row['spawn_index']:4d} | map #{row['map_number']:3d}: "
            f"{row['avg_ms_per_step']:.1f} ms/step, {row['steps_per_sec']:.2f} steps/s{flag}"
        )

    # 빠른 순도 출력
    fast_sorted = sorted(ok_results, key=lambda r: r["avg_sec_per_step"])
    print("\n빠른 순 top 20:")
    for row in fast_sorted[:20]:
        print(
            f"  spawn {row['spawn_index']:4d} | map #{row['map_number']:3d}: "
            f"{row['avg_ms_per_step']:.1f} ms/step, {row['steps_per_sec']:.2f} steps/s"
        )

    # 느린 spawn 요약
    slow = [r["spawn_index"] for r in ok_results if r["avg_sec_per_step"] > 0.15]
    print(f"\n0.15초(150ms) 초과 spawn: {slow}")

    if args.output:
        import csv
        output_path = PROJECT_ROOT / args.output
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "map_number",
                    "spawn_index",
                    "group_index",
                    "avg_sec_per_step",
                    "avg_ms_per_step",
                    "steps_per_sec",
                    "status",
                ],
            )
            writer.writeheader()
            writer.writerows(results)
        print(f"\nCSV saved: {output_path}")


if __name__ == "__main__":
    main()
