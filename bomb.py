"""Droppable bomb that explodes after a fuse timer, destroying nearby asteroids."""

from __future__ import annotations

import pygame

from circleshape import CircleShape
from constants import BOMB_FUSE_TIME, BOMB_RADIUS, LINE_WIDTH

_FLASH_THRESHOLD = 0.5   # seconds remaining when the bomb starts flashing
_FLASH_RATE = 8.0        # flashes per second


class Bomb(CircleShape):
    """A slow-moving bomb that detonates after ``BOMB_FUSE_TIME`` seconds."""

    def __init__(self, x: float, y: float) -> None:
        super().__init__(x, y, BOMB_RADIUS)
        self.fuse_timer: float = BOMB_FUSE_TIME
        self.exploding: bool = False
        self._time: float = 0.0

    def update(self, dt: float) -> None:
        self._time += dt
        self.position += self.velocity * dt
        self.fuse_timer -= dt

        if self.fuse_timer <= 0:
            self.exploding = True

    def draw(self, screen: pygame.Surface) -> None:
        # Flash white when fuse is nearly done
        if self.fuse_timer < _FLASH_THRESHOLD:
            flashing = int(self._time * _FLASH_RATE) % 2 == 0
            color = "white" if flashing else (200, 80, 80)
        else:
            color = (200, 80, 80)

        pygame.draw.circle(screen, color, (int(self.position.x), int(self.position.y)), self.radius)
        pygame.draw.circle(screen, "white", (int(self.position.x), int(self.position.y)), self.radius, LINE_WIDTH)
