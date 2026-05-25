from __future__ import annotations

from queue import Empty, Queue
from typing import Any

import numpy as np


class CameraSensor:
    def __init__(self, world: Any, vehicle: Any, config: dict):
        self.world = world
        self.vehicle = vehicle
        self.config = config
        self.actor = None
        self._queue: Queue[np.ndarray] = Queue(maxsize=2)

    def spawn(self) -> None:
        import carla

        camera_config = self.config.get("camera", {})
        blueprint = self.world.get_blueprint_library().find("sensor.camera.rgb")
        blueprint.set_attribute("image_size_x", str(camera_config.get("image_width", 160)))
        blueprint.set_attribute("image_size_y", str(camera_config.get("image_height", 80)))
        blueprint.set_attribute("fov", str(camera_config.get("fov", 90)))
        fixed_delta = self.config.get("carla", {}).get("fixed_delta_seconds")
        if fixed_delta is not None:
            blueprint.set_attribute("sensor_tick", str(fixed_delta))

        transform_config = camera_config.get("transform", {})
        transform = carla.Transform(
            carla.Location(
                x=float(transform_config.get("x", 1.6)),
                y=float(transform_config.get("y", 0.0)),
                z=float(transform_config.get("z", 1.7)),
            ),
            carla.Rotation(
                pitch=float(transform_config.get("pitch", 0.0)),
                yaw=float(transform_config.get("yaw", 0.0)),
                roll=float(transform_config.get("roll", 0.0)),
            ),
        )

        self.actor = self.world.spawn_actor(blueprint, transform, attach_to=self.vehicle)
        self.actor.listen(self._on_image)

    def _on_image(self, image: Any) -> None:
        array = np.frombuffer(image.raw_data, dtype=np.uint8)
        array = array.reshape((image.height, image.width, 4))[:, :, :3]
        array = array[:, :, ::-1].copy()

        if self._queue.full():
            try:
                self._queue.get_nowait()
            except Empty:
                pass
        self._queue.put_nowait(array)

    def get_observation(self, timeout: float = 2.0) -> np.ndarray:
        return self._queue.get(timeout=timeout)

    def clear(self) -> None:
        while True:
            try:
                self._queue.get_nowait()
            except Empty:
                break

    def destroy(self) -> None:
        if self.actor is not None:
            try:
                if self.actor.is_alive:
                    self.actor.stop()
                    self.actor.destroy()
            except Exception:
                pass
            self.actor = None


class CollisionSensor:
    def __init__(self, world: Any, vehicle: Any):
        self.world = world
        self.vehicle = vehicle
        self.actor = None
        self.has_collision = False

    def spawn(self) -> None:
        import carla

        blueprint = self.world.get_blueprint_library().find("sensor.other.collision")
        self.actor = self.world.spawn_actor(blueprint, carla.Transform(), attach_to=self.vehicle)
        self.actor.listen(self._on_collision)

    def _on_collision(self, event: Any) -> None:
        self.has_collision = True

    def reset(self) -> None:
        self.has_collision = False

    def destroy(self) -> None:
        if self.actor is not None:
            try:
                if self.actor.is_alive:
                    self.actor.stop()
                    self.actor.destroy()
            except Exception:
                pass
            self.actor = None
