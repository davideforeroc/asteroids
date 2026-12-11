"""Collectible power-up pickups dropped by asteroids."""

from __future__ import annotations

import math

import pygame

from circleshape import CircleShape
from constants import LINE_WIDTH, POWERUP_RADIUS

_PULSE_SPEED = 3.0  # oscillations per second
_PULSE_AMOUNT = 4   # pixels of radius variation

_COLORS = {
    "shield": (80, 160, 255),   # blue
    "speed": (255, 220, 50),    # yellow
}


class PowerUp(CircleShape):
    """A stationary pickup that grants a temporary effect when collected."""

    def __init__(self, x: float, y: float, kind: str) -> None:
        super().__init__(x, y, POWERUP_RADIUS)
        self.kind: str = kind
        self._time: float = 0.0

    def update(self, dt: float) -> None:
        self._time += dt

    def draw(self, screen: pygame.Surface) -> None:
        pulse_r = self.radius + math.sin(self._time * _PULSE_SPEED * math.tau) * _PULSE_AMOUNT
        color = _COLORS.get(self.kind, "white")
        pygame.draw.circle(screen, color, (int(self.position.x), int(self.position.y)), int(pulse_r), LINE_WIDTH)
        # Inner dot
        pygame.draw.circle(screen, color, (int(self.position.x), int(self.position.y)), max(2, int(pulse_r / 3)))
