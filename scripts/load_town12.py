import argparse
import time

import carla


parser = argparse.ArgumentParser()
parser.add_argument("--spawn", type=int, default=0)
parser.add_argument("--tile-stream-distance", type=float, default=2000.0)
parser.add_argument("--actor-active-distance", type=float, default=2000.0)
parser.add_argument("--timeout", type=float, default=120.0)
args = parser.parse_args()
SPAWN_INDEX = args.spawn

client = carla.Client("127.0.0.1", 2000)
client.set_timeout(args.timeout)

print("Loading Town12 around the evaluation spawn...")

world = client.get_world()
if "Town12" not in world.get_map().name:
    world = client.load_world("Town12")
settings = world.get_settings()
settings.tile_stream_distance = args.tile_stream_distance
settings.actor_active_distance = args.actor_active_distance
world.apply_settings(settings)
print(f"Map loaded: {world.get_map().name}")
print(
    f"Tile streaming distance={settings.tile_stream_distance:.0f}m, "
    f"actor active distance={settings.actor_active_distance:.0f}m"
)

spawn_points = world.get_map().get_spawn_points()
target = spawn_points[SPAWN_INDEX]

tx, ty = target.location.x, target.location.y
nearest_idx, nearest_dist = 0, float('inf')
for i, sp in enumerate(spawn_points):
    if i == SPAWN_INDEX:
        continue
    d = ((sp.location.x - tx)**2 + (sp.location.y - ty)**2) ** 0.5
    if d < nearest_dist:
        nearest_dist = d
        nearest_idx = i

print(f"가장 가까운 스폰 포인트: {nearest_idx} (거리 {nearest_dist:.1f}m)")

existing = [a for a in world.get_actors() if a.attributes.get("role_name") == "hero"]
if existing:
    vehicle = existing[0]
    print(f"Reusing existing hero vehicle (id={vehicle.id})")
else:
    bp = world.get_blueprint_library().find("vehicle.tesla.model3")
    bp.set_attribute("role_name", "hero")

    vehicle = world.try_spawn_actor(bp, spawn_points[nearest_idx])
    if not vehicle:
        print(f"Failed at {nearest_idx}, trying {SPAWN_INDEX} directly...")
        vehicle = world.try_spawn_actor(bp, target)
    if not vehicle:
        print("Failed to spawn vehicle.")
        exit(1)

    print(f"Spawned at index {nearest_idx} (id={vehicle.id})")

carla_map = world.get_map()
wp = carla_map.get_waypoint(target.location, project_to_road=True)
rotation = wp.transform.rotation if wp else target.rotation
if wp:
    print(f"도로 방향으로 회전 보정 완료 (yaw={rotation.yaw:.1f}°)")

vehicle.set_transform(carla.Transform(
    carla.Location(x=target.location.x, y=target.location.y, z=target.location.z + 0.5),
    rotation
))
vehicle.apply_control(carla.VehicleControl(throttle=0.0, brake=1.0, hand_brake=True))

spectator = world.get_spectator()
spectator.set_transform(carla.Transform(
    carla.Location(x=target.location.x, y=target.location.y, z=target.location.z + 20),
    carla.Rotation(pitch=-45)
))

print(f"\n{SPAWN_INDEX}번 도착! x={target.location.x:.1f}, y={target.location.y:.1f}")
print(f"총 스폰 포인트 수: {len(spawn_points)}")
print("Ctrl+C 로 종료")

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    pass

vehicle.destroy()
print("Vehicle destroyed.")
