"""Base sprite class for any circular game object."""

from __future__ import annotations

import pygame


class CircleShape(pygame.sprite.Sprite):
    """A pygame sprite with a circular hitbox defined by a radius.

    Subclasses must override :meth:`draw` and :meth:`update`.
    """

    def __init__(self, x: float, y: float, radius: float) -> None:
        if hasattr(self, "containers"):
            super().__init__(self.containers)
        else:
            super().__init__()

        self.position: pygame.Vector2 = pygame.Vector2(x, y)
        self.velocity: pygame.Vector2 = pygame.Vector2(0, 0)
        self.radius: float = radius

    def draw(self, screen: pygame.Surface) -> None:
        """Render the shape onto ``screen``. Must be overridden."""
        raise NotImplementedError

    def update(self, dt: float) -> None:
        """Advance the shape's state by ``dt`` seconds. Must be overridden."""
        raise NotImplementedError

    def collides_with(self, other: "CircleShape") -> bool:
        """Return ``True`` if this shape overlaps with ``other``."""
        return self.position.distance_to(other.position) <= (self.radius + other.radius)

    def wrap(self, screen_width: int, screen_height: int) -> None:
        """Teleport the object to the opposite edge when it leaves the screen."""
        if self.position.x < -self.radius:
            self.position.x = screen_width + self.radius
        elif self.position.x > screen_width + self.radius:
            self.position.x = -self.radius

        if self.position.y < -self.radius:
            self.position.y = screen_height + self.radius
        elif self.position.y > screen_height + self.radius:
            self.position.y = -self.radius
