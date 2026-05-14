import random
import time
import carla

client = carla.Client("127.0.0.1", 2000)
client.set_timeout(60.0)

print("Loading Town11...")
world = client.load_world("Town11")
print(f"Map loaded: {world.get_map().name}")

spawn_points = world.get_map().get_spawn_points()
bp = random.choice(world.get_blueprint_library().filter("vehicle"))
bp.set_attribute("role_name", "hero")
spawn_point = random.choice(spawn_points)
vehicle = world.try_spawn_actor(bp, spawn_point)

if vehicle:
    print(f"Vehicle spawned: {vehicle.id}")

    spectator = world.get_spectator()
    transform = vehicle.get_transform()
    transform.location.z += 10
    transform.rotation.pitch = -45
    spectator.set_transform(transform)

    print("Ctrl+C 로 종료")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass

    vehicle.destroy()
    print("Vehicle destroyed.")
else:
    print("Failed to spawn vehicle.")
