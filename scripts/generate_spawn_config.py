"""CARLA가 실행된 상태에서 한 번만 실행하는 스크립트.

유효한 훈련 spawn point를 필터링하고, 최소 hero anchor 집합을 계산해
configs/spawn_config.json 에 저장한다.

Usage:
    python scripts/generate_spawn_config.py \
        --reference-a 2773 --reference-b 1700 \
        --hero-radius-m 2000 \
        --output configs/spawn_config.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _euclid2d(ax: float, ay: float, bx: float, by: float) -> float:
    return math.sqrt((ax - bx) ** 2 + (ay - by) ** 2)


def _greedy_set_cover(spawns: list[dict], radius_m: float) -> list[dict]:
    """그리디 최소 집합 커버.

    spawns 중 반경 radius_m 내의 spawn을 최대한 커버하는 점들을 선택한다.
    선택된 점(= hero anchor 위치)을 반환한다.
    """
    n = len(spawns)
    covered: set[int] = set()
    anchors: list[dict] = []

    while len(covered) < n:
        best_candidate: int | None = None
        best_new: set[int] = set()

        for i in range(n):
            new_covers: set[int] = set()
            for j in range(n):
                if j in covered:
                    continue
                d = _euclid2d(spawns[i]["x"], spawns[i]["y"], spawns[j]["x"], spawns[j]["y"])
                if d <= radius_m:
                    new_covers.add(j)
            if len(new_covers) > len(best_new):
                best_candidate = i
                best_new = new_covers

        if best_candidate is None or not best_new:
            break

        anchors.append({
            "index": spawns[best_candidate]["index"],
            "x": spawns[best_candidate]["x"],
            "y": spawns[best_candidate]["y"],
            "z": spawns[best_candidate]["z"],
        })
        covered |= best_new

    return anchors


def main() -> None:
    parser = argparse.ArgumentParser(description="Town11 spawn config 생성 (CARLA 실행 필요)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=2000)
    parser.add_argument("--reference-a", type=int, default=2773,
                        help="에피소드 길이 계산용 기준 spawn A")
    parser.add_argument("--reference-b", type=int, default=1700,
                        help="에피소드 길이 계산용 기준 spawn B")
    parser.add_argument("--step-distance", type=float, default=1.0,
                        help="경로 waypoint 간격 (m)")
    parser.add_argument("--hero-radius-m", type=float, default=3000.0,
                        help="hero 한 위치가 커버하는 반경 (m). tile_stream_distance의 절반 권장")
    parser.add_argument("--delta-s", type=float, default=0.1,
                        help="fixed_delta_seconds (env_default.yaml 의 값과 일치시킬 것)")
    parser.add_argument("--speed-mps", type=float, default=5.0,
                        help="고정 스로틀 기준 예상 속도 (m/s)")
    parser.add_argument("--buffer-m", type=float, default=50.0,
                        help="reference 거리에서 제외할 junction 여유 거리 (m). episode_length = ref_dist - buffer")
    parser.add_argument("--output", default="configs/spawn_config.json")
    args = parser.parse_args()

    try:
        import carla
    except ImportError:
        print("ERROR: carla 모듈을 찾을 수 없습니다. CARLA PythonAPI를 PYTHONPATH에 추가하세요.")
        sys.exit(1)

    client = carla.Client(args.host, args.port)
    client.set_timeout(60.0)
    world = client.get_world()
    carla_map = world.get_map()
    spawn_points = carla_map.get_spawn_points()

    print(f"Town: {carla_map.name}")
    print(f"전체 spawn point 수: {len(spawn_points)}")

    # ── 1. 에피소드 길이 계산 ────────────────────────────────────────────────
    sp_a = spawn_points[args.reference_a]
    sp_b = spawn_points[args.reference_b]
    ref_dist = _euclid2d(
        sp_a.location.x, sp_a.location.y,
        sp_b.location.x, sp_b.location.y,
    )
    # 50m 단위로 올림 반올림
    episode_length_m = max(ref_dist - args.buffer_m, 100.0)
    print(f"기준 spawn {args.reference_a} → {args.reference_b}: {ref_dist:.1f}m")
    print(f"junction 여유 제외 (-{args.buffer_m:.0f}m): episode_length_m = {episode_length_m:.1f}m\n")

    # ── 2. 유효 spawn 필터링 ──────────────────────────────────────────────────
    # 조건:
    #   - 도로 위 (project_to_road 성공)
    #   - junction 아님
    #   - Driving 차선 타입
    #   - episode_length_m 만큼 junction 없이 주행 가능
    print(f"유효 spawn 필터링 중 (에피소드 길이 {episode_length_m:.0f}m 기준)...")

    valid_spawns: list[dict] = []
    step = args.step_distance
    target_steps = int(episode_length_m / step)

    for idx, sp in enumerate(spawn_points):
        wp = carla_map.get_waypoint(
            sp.location,
            project_to_road=True,
            lane_type=carla.LaneType.Driving,
        )
        if wp is None or wp.is_junction:
            continue

        # episode_length_m 만큼 junction 없이 waypoint 생성 가능한지 확인
        current = wp
        ok = True
        for _ in range(target_steps):
            nexts = current.next(step)
            if not nexts:
                ok = False
                break
            current = nexts[0]
            if current.is_junction:
                ok = False
                break

        if ok:
            valid_spawns.append({
                "index": idx,
                "x": float(sp.location.x),
                "y": float(sp.location.y),
                "z": float(sp.location.z),
                "hero_anchor": -1,  # 다음 단계에서 채움
            })

        if (idx + 1) % 200 == 0:
            print(f"  진행: {idx + 1}/{len(spawn_points)}, 유효: {len(valid_spawns)}")

    print(f"유효 훈련 spawn 수: {len(valid_spawns)}\n")

    if not valid_spawns:
        print("ERROR: 유효 spawn이 없습니다. 파라미터를 확인하세요.")
        sys.exit(1)

    # ── 3. 최소 hero anchor 집합 (그리디 set cover) ──────────────────────────
    print(f"최소 hero anchor 계산 중 (반경 {args.hero_radius_m:.0f}m)...")
    hero_anchors = _greedy_set_cover(valid_spawns, args.hero_radius_m)
    print(f"필요한 hero anchor 수: {len(hero_anchors)}")
    for a in hero_anchors:
        print(f"  anchor spawn {a['index']}  ({a['x']:.1f}, {a['y']:.1f})")

    # ── 4. 각 spawn에 가장 가까운 hero anchor 배정 ───────────────────────────
    for spawn in valid_spawns:
        closest = min(
            hero_anchors,
            key=lambda a: _euclid2d(a["x"], a["y"], spawn["x"], spawn["y"]),
        )
        spawn["hero_anchor"] = closest["index"]

    # ── 5. max_steps 계산 ────────────────────────────────────────────────────
    meters_per_step = args.speed_mps * args.delta_s
    max_steps = int(episode_length_m / meters_per_step)
    print(f"\nmax_steps 계산: {episode_length_m:.1f}m / {meters_per_step:.2f}m/step = {max_steps} steps")

    # ── 6. JSON 저장 ──────────────────────────────────────────────────────────
    output: dict = {
        "schema_version": 1,
        "town": carla_map.name.split("/")[-1],
        "episode_length_m": float(episode_length_m),
        "step_distance": float(step),
        "hero_cover_radius_m": float(args.hero_radius_m),
        "max_steps": max_steps,
        "hero_anchors": hero_anchors,
        "training_spawns": valid_spawns,
    }

    output_path = PROJECT_ROOT / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\n저장 완료: {output_path}")
    print(f"  episode_length_m  = {episode_length_m}")
    print(f"  training_spawns   = {len(valid_spawns)}")
    print(f"  hero_anchors      = {len(hero_anchors)}")
    print(f"\n다음 단계: configs/env_default.yaml 의 route.spawn_config_file 을")
    print(f"  'configs/spawn_config.json' 으로 설정하세요.")


if __name__ == "__main__":
    main()
