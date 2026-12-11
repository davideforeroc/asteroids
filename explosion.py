"""Particle explosion effect spawned when an asteroid is destroyed."""

from __future__ import annotations

import math
import random

import pygame

from constants import EXPLOSION_DURATION, EXPLOSION_PARTICLE_COUNT, EXPLOSION_PARTICLE_SPEED


class Explosion(pygame.sprite.Sprite):
    """A burst of short-lived particles radiating from a point."""

    def __init__(self, position: pygame.Vector2, radius: float) -> None:
        if hasattr(self, "containers"):
            super().__init__(self.containers)
        else:
            super().__init__()

        # Scale particle count a little by asteroid size
        count = max(EXPLOSION_PARTICLE_COUNT, int(radius * 0.6))
        self._particles: list[list] = []  # [pos, vel, lifetime]

        for i in range(count):
            angle = math.radians(i * 360 / count + random.uniform(-15, 15))
            speed = EXPLOSION_PARTICLE_SPEED * random.uniform(0.5, 1.5)
            vel = pygame.Vector2(math.cos(angle) * speed, math.sin(angle) * speed)
            lifetime = EXPLOSION_DURATION * random.uniform(0.5, 1.0)
            self._particles.append([pygame.Vector2(position), vel, lifetime])

    def update(self, dt: float) -> None:
        for p in self._particles:
            p[0] += p[1] * dt
            p[2] -= dt

        self._particles = [p for p in self._particles if p[2] > 0]

        if not self._particles:
            self.kill()

    def draw(self, screen: pygame.Surface) -> None:
        for pos, _vel, lifetime in self._particles:
            alpha = max(0, min(255, int(255 * (lifetime / EXPLOSION_DURATION))))
            color = (alpha, alpha, alpha)
            pygame.draw.circle(screen, color, (int(pos.x), int(pos.y)), 2)
