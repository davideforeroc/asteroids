"""Spawner responsible for feeding the world with new asteroids."""

from __future__ import annotations

import random

import pygame

from asteroid import Asteroid
from constants import (
    ASTEROID_KINDS,
    ASTEROID_MAX_RADIUS,
    ASTEROID_MIN_RADIUS,
    ASTEROID_SPAWN_RATE_SECONDS,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)

_MIN_ASTEROID_SPEED = 40
_MAX_ASTEROID_SPEED = 100
_SPAWN_ANGLE_JITTER = 30


class AsteroidField(pygame.sprite.Sprite):
    """Periodically spawns asteroids at the edges of the screen."""

    # (inward-direction, position-generator) for each of the four edges.
    edges = [
        [
            pygame.Vector2(1, 0),
            lambda y: pygame.Vector2(-ASTEROID_MAX_RADIUS, y * SCREEN_HEIGHT),
        ],
        [
            pygame.Vector2(-1, 0),
            lambda y: pygame.Vector2(
                SCREEN_WIDTH + ASTEROID_MAX_RADIUS, y * SCREEN_HEIGHT
            ),
        ],
        [
            pygame.Vector2(0, 1),
            lambda x: pygame.Vector2(x * SCREEN_WIDTH, -ASTEROID_MAX_RADIUS),
        ],
        [
            pygame.Vector2(0, -1),
            lambda x: pygame.Vector2(
                x * SCREEN_WIDTH, SCREEN_HEIGHT + ASTEROID_MAX_RADIUS
            ),
        ],
    ]

    def __init__(self) -> None:
        super().__init__(self.containers)
        self.spawn_timer: float = 0.0

    def spawn(
        self,
        radius: float,
        position: pygame.Vector2,
        velocity: pygame.Vector2,
    ) -> None:
        asteroid = Asteroid(position.x, position.y, radius)
        asteroid.velocity = velocity

    def update(self, dt: float) -> None:
        self.spawn_timer += dt
        if self.spawn_timer <= ASTEROID_SPAWN_RATE_SECONDS:
            return

        self.spawn_timer = 0

        edge = random.choice(self.edges)
        speed = random.randint(_MIN_ASTEROID_SPEED, _MAX_ASTEROID_SPEED)
        velocity = edge[0] * speed
        velocity = velocity.rotate(random.randint(-_SPAWN_ANGLE_JITTER, _SPAWN_ANGLE_JITTER))
        position = edge[1](random.uniform(0, 1))
        kind = random.randint(1, ASTEROID_KINDS)
        self.spawn(ASTEROID_MIN_RADIUS * kind, position, velocity)
