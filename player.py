"""Player-controlled ship."""

from __future__ import annotations

import pygame

from bomb import Bomb
from circleshape import CircleShape
from constants import (
    BOMB_EXPLOSION_RADIUS,
    BOMB_MAX_COUNT,
    LASER_COOLDOWN,
    LASER_DURATION,
    LINE_WIDTH,
    PLAYER_ACCELERATION,
    PLAYER_FRICTION,
    PLAYER_INVINCIBLE_DURATION,
    PLAYER_MAX_SPEED,
    PLAYER_RADIUS,
    PLAYER_SHOOT_COOLDOWN_SECONDS,
    PLAYER_SHOOT_SPEED,
    PLAYER_TURN_SPEED,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SHIELD_DURATION,
    SHOT_SPREAD_ANGLE,
    SPEED_BOOST_DURATION,
    SPEED_BOOST_MULTIPLIER,
)
from shot import Shot

_WEAPON_TYPES = ["single", "spread", "laser"]
_SHIELD_COLOR = (80, 160, 255)
_SPEED_COLOR = (255, 220, 50)


class Player(CircleShape):
    """The triangular ship the user controls."""

    def __init__(self, x: float, y: float) -> None:
        super().__init__(x, y, PLAYER_RADIUS)
        self.rotation: float = 0.0
        self.shot_cooldown_timer: float = 0.0

        self._weapon_index: int = 0
        self._weapon_key_held: bool = False

        self._shield_timer: float = 0.0
        self._speed_timer: float = 0.0

        self._laser_display_timer: float = 0.0
        self._laser_end: pygame.Vector2 | None = None

        self._invincible_timer: float = 0.0

        # Bombs reference: set externally by main.py via set_bomb_group()
        self._bombs_group: pygame.sprite.Group | None = None

    def set_bomb_group(self, group: pygame.sprite.Group) -> None:
        self._bombs_group = group

    def set_invincible(self, duration: float) -> None:
        self._invincible_timer = duration

    # ------------------------------------------------------------------
    # Power-ups
    # ------------------------------------------------------------------

    def activate_shield(self) -> None:
        self._shield_timer = SHIELD_DURATION

    def activate_speed_boost(self) -> None:
        self._speed_timer = SPEED_BOOST_DURATION

    @property
    def is_shielded(self) -> bool:
        return self._shield_timer > 0

    @property
    def is_invincible(self) -> bool:
        return self._invincible_timer > 0

    # ------------------------------------------------------------------
    # Collision override: use triangle hitbox
    # ------------------------------------------------------------------

    def collides_with(self, other: "CircleShape") -> bool:  # type: ignore[override]
        if self._shield_timer > 0 or self._invincible_timer > 0:
            return False

        # Test whether the other object's center falls inside our triangle,
        # OR any triangle edge is closer than other.radius (circle-edge test).
        verts = self.triangle()
        a, b, c = verts[0], verts[1], verts[2]
        p = other.position
        r = other.radius

        if _point_in_triangle(p, a, b, c):
            return True

        # Check minimum distance from point to each edge
        for v1, v2 in ((a, b), (b, c), (c, a)):
            if _point_segment_distance(p, v1, v2) <= r:
                return True

        return False

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def triangle(self) -> list[pygame.Vector2]:
        """Return the three vertices that form the ship's body."""
        forward = pygame.Vector2(0, 1).rotate(self.rotation)
        right = pygame.Vector2(0, 1).rotate(self.rotation + 90) * self.radius / 1.5
        a = self.position + forward * self.radius
        b = self.position - forward * self.radius - right
        c = self.position - forward * self.radius + right
        return [a, b, c]

    def draw(self, screen: pygame.Surface) -> None:
        # Invincibility blink
        if self._invincible_timer > 0:
            if int(self._invincible_timer * 8) % 2 == 0:
                return  # blink by skipping draw

        pygame.draw.polygon(screen, "white", self.triangle(), LINE_WIDTH)

        # Shield ring
        if self._shield_timer > 0:
            pygame.draw.circle(screen, _SHIELD_COLOR, (int(self.position.x), int(self.position.y)),
                               int(self.radius * 1.6), LINE_WIDTH)

        # Speed boost ring
        if self._speed_timer > 0:
            pygame.draw.circle(screen, _SPEED_COLOR, (int(self.position.x), int(self.position.y)),
                               int(self.radius * 1.3), LINE_WIDTH)

        # Laser beam display
        if self._laser_display_timer > 0 and self._laser_end is not None:
            pygame.draw.line(screen, (255, 80, 80), (int(self.position.x), int(self.position.y)),
                             (int(self._laser_end.x), int(self._laser_end.y)), 2)

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, dt: float) -> None:
        self.shot_cooldown_timer -= dt
        self._shield_timer = max(0.0, self._shield_timer - dt)
        self._speed_timer = max(0.0, self._speed_timer - dt)
        self._invincible_timer = max(0.0, self._invincible_timer - dt)
        self._laser_display_timer = max(0.0, self._laser_display_timer - dt)

        keys = pygame.key.get_pressed()

        if keys[pygame.K_a]:
            self._rotate(-dt)
        if keys[pygame.K_d]:
            self._rotate(dt)
        if keys[pygame.K_w]:
            self._accelerate(dt)
        if keys[pygame.K_s]:
            self._accelerate(-dt)
        if keys[pygame.K_SPACE]:
            self._shoot()

        # Weapon cycle with Tab (fire only on press, not hold)
        if keys[pygame.K_TAB]:
            if not self._weapon_key_held:
                self._weapon_index = (self._weapon_index + 1) % len(_WEAPON_TYPES)
                self._weapon_key_held = True
        else:
            self._weapon_key_held = False

        # Friction / drag
        self.velocity *= PLAYER_FRICTION

        # Cap speed
        max_spd = PLAYER_MAX_SPEED * (SPEED_BOOST_MULTIPLIER if self._speed_timer > 0 else 1.0)
        if self.velocity.length() > max_spd:
            self.velocity.scale_to_length(max_spd)

        self.position += self.velocity * dt
        self.wrap(SCREEN_WIDTH, SCREEN_HEIGHT)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _rotate(self, dt: float) -> None:
        self.rotation += PLAYER_TURN_SPEED * dt

    def _accelerate(self, dt: float) -> None:
        forward = pygame.Vector2(0, 1).rotate(self.rotation)
        accel = PLAYER_ACCELERATION * (SPEED_BOOST_MULTIPLIER if self._speed_timer > 0 else 1.0)
        self.velocity += forward * accel * dt

    def _shoot(self) -> None:
        weapon = _WEAPON_TYPES[self._weapon_index]
        if weapon == "single":
            self._shoot_single()
        elif weapon == "spread":
            self._shoot_spread()
        elif weapon == "laser":
            self._shoot_laser()

    def _shoot_single(self) -> None:
        if self.shot_cooldown_timer > 0:
            return
        self.shot_cooldown_timer = PLAYER_SHOOT_COOLDOWN_SECONDS
        shot = Shot(self.position.x, self.position.y)
        shot.velocity = pygame.Vector2(0, 1).rotate(self.rotation) * PLAYER_SHOOT_SPEED

    def _shoot_spread(self) -> None:
        if self.shot_cooldown_timer > 0:
            return
        self.shot_cooldown_timer = PLAYER_SHOOT_COOLDOWN_SECONDS
        for angle_offset in (-SHOT_SPREAD_ANGLE, 0.0, SHOT_SPREAD_ANGLE):
            shot = Shot(self.position.x, self.position.y)
            shot.velocity = pygame.Vector2(0, 1).rotate(self.rotation + angle_offset) * PLAYER_SHOOT_SPEED

    def _shoot_laser(self) -> None:
        if self.shot_cooldown_timer > 0:
            return
        self.shot_cooldown_timer = LASER_COOLDOWN
        self._laser_display_timer = LASER_DURATION
        # Laser end defaults to screen edge; main.py resolves actual hit via check_laser_hit()
        forward = pygame.Vector2(0, 1).rotate(self.rotation)
        self._laser_end = self.position + forward * max(SCREEN_WIDTH, SCREEN_HEIGHT)
        # Clamp to screen bounds
        self._laser_end = _clamp_to_screen(self.position, self._laser_end)

    def get_laser_segment(self) -> tuple[pygame.Vector2, pygame.Vector2] | None:
        """Return the current laser beam endpoints if the laser is active."""
        if self._laser_display_timer > 0 and self._laser_end is not None:
            return (pygame.Vector2(self.position), pygame.Vector2(self._laser_end))
        return None

    def set_laser_end(self, end: pygame.Vector2) -> None:
        self._laser_end = end

    @property
    def weapon_type(self) -> str:
        return _WEAPON_TYPES[self._weapon_index]

    def drop_bomb(self) -> bool:
        """Attempt to drop a bomb. Returns True if a bomb was dropped."""
        if self._bombs_group is None:
            return False
        if len(self._bombs_group) >= BOMB_MAX_COUNT:
            return False

        forward = pygame.Vector2(0, 1).rotate(self.rotation)
        bomb = Bomb(self.position.x, self.position.y)
        bomb.velocity = forward * 60  # slow forward nudge
        return True


# ------------------------------------------------------------------
# Geometry helpers (module-level, no self needed)
# ------------------------------------------------------------------

def _sign(val: float) -> float:
    return 1.0 if val >= 0 else -1.0


def _cross2d(o: pygame.Vector2, a: pygame.Vector2, b: pygame.Vector2) -> float:
    return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x)


def _point_in_triangle(p: pygame.Vector2, a: pygame.Vector2,
                       b: pygame.Vector2, c: pygame.Vector2) -> bool:
    d1 = _cross2d(p, a, b)
    d2 = _cross2d(p, b, c)
    d3 = _cross2d(p, c, a)
    has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
    has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
    return not (has_neg and has_pos)


def _point_segment_distance(p: pygame.Vector2, a: pygame.Vector2, b: pygame.Vector2) -> float:
    ab = b - a
    ab_len_sq = ab.length_squared()
    if ab_len_sq == 0:
        return p.distance_to(a)
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab_len_sq))
    closest = a + ab * t
    return p.distance_to(closest)


def _clamp_to_screen(origin: pygame.Vector2, end: pygame.Vector2) -> pygame.Vector2:
    """Shorten ``end`` so the segment stays within the screen rectangle."""
    dx = end.x - origin.x
    dy = end.y - origin.y
    t = 1.0

    if dx != 0:
        if dx > 0:
            t = min(t, (SCREEN_WIDTH - origin.x) / dx)
        else:
            t = min(t, -origin.x / dx)
    if dy != 0:
        if dy > 0:
            t = min(t, (SCREEN_HEIGHT - origin.y) / dy)
        else:
            t = min(t, -origin.y / dy)

    return pygame.Vector2(origin.x + dx * t, origin.y + dy * t)
