"""Asteroid entity and its splitting behaviour."""

from __future__ import annotations

import math
import random

import pygame

from circleshape import CircleShape
from constants import (
    ASTEROID_LUMP_COUNT,
    ASTEROID_LUMP_VARIANCE,
    ASTEROID_MIN_RADIUS,
    LINE_WIDTH,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from logger import log_event

_SPLIT_SPEED_BOOST = 1.2
_SPLIT_ANGLE_MIN = 20
_SPLIT_ANGLE_MAX = 50


class Asteroid(CircleShape):
    """A floating asteroid that splits into two smaller ones when shot."""

    def __init__(self, x: float, y: float, radius: float) -> None:
        super().__init__(x, y, radius)
        self._lump_radii: list[float] = self._generate_lump_radii()

    def _generate_lump_radii(self) -> list[float]:
        return [
            self.radius * random.uniform(1 - ASTEROID_LUMP_VARIANCE, 1 + ASTEROID_LUMP_VARIANCE)
            for _ in range(ASTEROID_LUMP_COUNT)
        ]

    def draw(self, screen: pygame.Surface) -> None:
        points: list[tuple[float, float]] = []
        for i, r in enumerate(self._lump_radii):
            angle = math.radians(i * 360 / ASTEROID_LUMP_COUNT)
            px = self.position.x + math.cos(angle) * r
            py = self.position.y + math.sin(angle) * r
            points.append((px, py))
        pygame.draw.polygon(screen, "white", points, LINE_WIDTH)

    def update(self, dt: float) -> None:
        self.position += self.velocity * dt
        self.wrap(SCREEN_WIDTH, SCREEN_HEIGHT)

    def split(self) -> None:
        """Destroy this asteroid, spawning two smaller ones if big enough."""
        self.kill()

        if self.radius < ASTEROID_MIN_RADIUS:
            return

        log_event("asteroid_split")

        random_angle = random.uniform(_SPLIT_ANGLE_MIN, _SPLIT_ANGLE_MAX)
        new_radius = self.radius - ASTEROID_MIN_RADIUS

        for angle in (random_angle, -random_angle):
            child = Asteroid(self.position.x, self.position.y, new_radius)
            child.velocity = self.velocity.rotate(angle) * _SPLIT_SPEED_BOOST
