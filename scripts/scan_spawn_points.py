import time
import carla

START = 1700
END = 1732
WAIT = 3.0  # 각 스폰 포인트당 대기 시간 (초)

client = carla.Client("127.0.0.1", 2000)
client.set_timeout(60.0)
world = client.get_world()
carla_map = world.get_map()
spawn_points = carla_map.get_spawn_points()
spectator = world.get_spectator()

vehicle = None
bp = world.get_blueprint_library().find("vehicle.tesla.model3")
bp.set_attribute("role_name", "hero1")

for idx in range(START, END + 1):
    sp = spawn_points[idx]
    wp = carla_map.get_waypoint(sp.location, project_to_road=True)
    rotation = wp.transform.rotation if wp else sp.rotation

    if vehicle:
        vehicle.set_transform(carla.Transform(
            carla.Location(x=sp.location.x, y=sp.location.y, z=sp.location.z + 0.5),
            rotation
        ))
    else:
        vehicle = world.try_spawn_actor(bp, carla.Transform(
            carla.Location(x=sp.location.x, y=sp.location.y, z=sp.location.z + 0.5),
            rotation
        ))

    spectator.set_transform(carla.Transform(
        carla.Location(x=sp.location.x, y=sp.location.y, z=sp.location.z + 15),
        carla.Rotation(pitch=-60)
    ))

    print(f"[{idx}] x={sp.location.x:.1f}, y={sp.location.y:.1f}, yaw={rotation.yaw:.1f}°")
    time.sleep(WAIT)

if vehicle:
    vehicle.destroy()
print("완료")
