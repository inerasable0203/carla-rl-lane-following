import argparse
import carla
import matplotlib.pyplot as plt

parser = argparse.ArgumentParser()
parser.add_argument("--cx", type=float, default=None, help="중심 x")
parser.add_argument("--cy", type=float, default=None, help="중심 y")
parser.add_argument("--radius", type=float, default=None, help="반경 (m)")
parser.add_argument("--spawn", type=int, default=None, help="기준 스폰 포인트 인덱스")
args = parser.parse_args()

client = carla.Client("127.0.0.1", 2000)
client.set_timeout(60.0)
world = client.get_world()
carla_map = world.get_map()
spawn_points = carla_map.get_spawn_points()

# 기준 스폰 포인트로 중심 설정
if args.spawn is not None:
    sp = spawn_points[args.spawn]
    cx, cy = sp.location.x, -sp.location.y
    radius = args.radius or 1000
elif args.cx is not None and args.cy is not None:
    cx, cy = args.cx, -args.cy
    radius = args.radius or 1000
else:
    all_x = [sp.location.x for sp in spawn_points]
    all_y = [-sp.location.y for sp in spawn_points]
    cx, cy = (max(all_x)+min(all_x))/2, (max(all_y)+min(all_y))/2
    radius = None

def in_range(x, y):
    if radius is None:
        return True
    return (x - cx)**2 + (y - cy)**2 <= radius**2

# 도로 샘플링
print("도로 샘플링 중...")
waypoints = carla_map.generate_waypoints(3.0)
road_x, road_y = [], []
for wp in waypoints:
    x, y = wp.transform.location.x, -wp.transform.location.y
    if in_range(x, y):
        road_x.append(x)
        road_y.append(y)

# 스폰 포인트 필터
filtered = [(i, sp) for i, sp in enumerate(spawn_points)
            if in_range(sp.location.x, -sp.location.y)]

print(f"스폰 포인트: {len(filtered)}개 표시")

xs = [sp.location.x for _, sp in filtered]
ys = [-sp.location.y for _, sp in filtered]
idxs = [i for i, _ in filtered]

fig, ax = plt.subplots(figsize=(14, 14))
ax.plot(road_x, road_y, '.', color='lightgray', markersize=1.5, alpha=0.6)
ax.scatter(xs, ys, s=20, color='red', zorder=3)

offset = radius * 0.01 if radius else 50
for i, x, y in zip(idxs, xs, ys):
    ax.annotate(str(i), (x, y + offset), fontsize=7, color='black',
                ha='center', va='bottom', zorder=5,
                bbox=dict(boxstyle='round,pad=0.1', fc='white', ec='none', alpha=0.7))

title = f"Town11 스폰 포인트" + (f" (spawn {args.spawn} 기준 {radius:.0f}m)" if args.spawn else "")
ax.set_title(title)
ax.set_aspect('equal')

out = f"results/spawn_points_near_{args.spawn or 'all'}.png"
plt.tight_layout()
plt.savefig(out, dpi=150)
print(f"저장 완료: {out}")
plt.show()
