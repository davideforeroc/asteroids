"""Entry point of the Asteroids game."""

from __future__ import annotations

import math
import os
import random
import sys

import pygame

from asteroid import Asteroid
from asteroidfield import AsteroidField
from bomb import Bomb
from constants import (
    ASTEROID_MIN_RADIUS,
    ASTEROID_MAX_RADIUS,
    BOMB_EXPLOSION_RADIUS,
    BOMB_MAX_COUNT,
    FPS,
    PLAYER_INVINCIBLE_DURATION,
    PLAYER_LIVES,
    PLAYER_RESPAWN_DELAY,
    POWERUP_SPAWN_CHANCE,
    SCORE_PER_LARGE,
    SCORE_PER_MEDIUM,
    SCORE_PER_SMALL,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from explosion import Explosion
from logger import log_event, log_state
from player import Player
from powerup import PowerUp
from shot import Shot

_FONT_SIZE = 24
_LIVES_ICON_SCALE = 0.6   # fraction of PLAYER_RADIUS for the HUD icons
_BOMB_ICON_RADIUS = 6
_WEAPON_LABELS = {"single": "SINGLE", "spread": "SPREAD", "laser": "LASER"}
_WEAPON_COLORS = {"single": "white", "spread": (100, 255, 100), "laser": (255, 100, 100)}


def _score_for_asteroid(radius: float) -> int:
    if radius <= ASTEROID_MIN_RADIUS:
        return SCORE_PER_SMALL
    if radius <= ASTEROID_MIN_RADIUS * 2:
        return SCORE_PER_MEDIUM
    return SCORE_PER_LARGE


def _draw_hud(screen: pygame.Surface, font: pygame.font.Font,
              score: int, lives: int, player: Player | None,
              bombs_group: pygame.sprite.Group) -> None:
    # Score – top left
    score_surf = font.render(f"SCORE  {score:06d}", True, "white")
    screen.blit(score_surf, (16, 12))

    # Weapon indicator – top center
    if player is not None:
        wtype = player.weapon_type
        label = _WEAPON_LABELS.get(wtype, wtype.upper())
        color = _WEAPON_COLORS.get(wtype, "white")
        w_surf = font.render(f"WEAPON: {label}", True, color)
        screen.blit(w_surf, (SCREEN_WIDTH // 2 - w_surf.get_width() // 2, 12))

    # Lives icons – top right
    icon_r = int(12 * _LIVES_ICON_SCALE)
    for i in range(lives):
        cx = SCREEN_WIDTH - 20 - i * (icon_r * 3)
        cy = 20
        forward = pygame.Vector2(0, 1)
        right = pygame.Vector2(1, 0) * icon_r / 1.5
        a = (cx + forward.x * icon_r, cy + forward.y * icon_r)
        b = (cx - forward.x * icon_r - right.x, cy - forward.y * icon_r - right.y)
        c = (cx - forward.x * icon_r + right.x, cy - forward.y * icon_r + right.y)
        pygame.draw.polygon(screen, "white", [a, b, c], 1)

    # Bomb icons – bottom left
    bomb_count = BOMB_MAX_COUNT - len(bombs_group)
    bx = 16
    by = SCREEN_HEIGHT - 20
    for i in range(bomb_count):
        pygame.draw.circle(screen, (200, 80, 80), (bx + i * (_BOMB_ICON_RADIUS * 3), by), _BOMB_ICON_RADIUS)
        pygame.draw.circle(screen, "white", (bx + i * (_BOMB_ICON_RADIUS * 3), by), _BOMB_ICON_RADIUS, 1)

    bomb_label = font.render(f"BOMBS: {bomb_count}", True, (200, 80, 80))
    screen.blit(bomb_label, (16, SCREEN_HEIGHT - 44))


def _draw_game_over(screen: pygame.Surface, font: pygame.font.Font, score: int) -> None:
    big_font = pygame.font.SysFont(None, 72)
    over_surf = big_font.render("GAME OVER", True, "white")
    score_surf = font.render(f"Final score: {score}", True, "white")
    restart_surf = font.render("Press R to restart  |  ESC to quit", True, (180, 180, 180))

    cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
    screen.blit(over_surf, (cx - over_surf.get_width() // 2, cy - 60))
    screen.blit(score_surf, (cx - score_surf.get_width() // 2, cy + 10))
    screen.blit(restart_surf, (cx - restart_surf.get_width() // 2, cy + 50))


def _load_background() -> pygame.Surface | None:
    path = os.path.join(os.path.dirname(__file__), "assets", "background.png")
    if not os.path.isfile(path):
        return None
    try:
        img = pygame.image.load(path).convert()
        return pygame.transform.scale(img, (SCREEN_WIDTH, SCREEN_HEIGHT))
    except Exception:
        return None


def _spawn_player(groups: dict) -> Player:
    Player.containers = (groups["updatable"], groups["drawable"])
    p = Player(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
    p.set_bomb_group(groups["bombs"])
    p.set_invincible(PLAYER_INVINCIBLE_DURATION)
    return p


def _check_laser(player: Player, asteroids: pygame.sprite.Group) -> list[Asteroid]:
    """Return asteroids hit by the player's laser this frame."""
    seg = player.get_laser_segment()
    if seg is None:
        return []

    origin, end = seg
    hit: list[Asteroid] = []
    closest_t = 1.0
    closest_asteroid: Asteroid | None = None

    for asteroid in asteroids:
        # Ray–circle intersection
        d = end - origin
        f = origin - asteroid.position
        a_coef = d.dot(d)
        b_coef = 2 * f.dot(d)
        c_coef = f.dot(f) - asteroid.radius ** 2
        discriminant = b_coef * b_coef - 4 * a_coef * c_coef
        if discriminant < 0:
            continue
        disc_sqrt = math.sqrt(discriminant)
        t1 = (-b_coef - disc_sqrt) / (2 * a_coef)
        t2 = (-b_coef + disc_sqrt) / (2 * a_coef)
        if 0 <= t1 <= 1 or 0 <= t2 <= 1:
            t = min(t for t in (t1, t2) if 0 <= t <= 1)
            if t < closest_t:
                closest_t = t
                closest_asteroid = asteroid

    if closest_asteroid is not None:
        hit_point = origin + (end - origin) * closest_t
        player.set_laser_end(hit_point)
        hit.append(closest_asteroid)

    return hit


def main() -> None:
    print(f"Starting Asteroids with pygame version: {pygame.version.ver}")

    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Asteroids")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont(None, _FONT_SIZE)
    background = _load_background()
    dt = 0.0

    def _build_groups() -> dict:
        updatable = pygame.sprite.Group()
        drawable = pygame.sprite.Group()
        asteroids_g = pygame.sprite.Group()
        shots_g = pygame.sprite.Group()
        explosions_g = pygame.sprite.Group()
        powerups_g = pygame.sprite.Group()
        bombs_g = pygame.sprite.Group()

        AsteroidField.containers = (updatable,)
        Asteroid.containers = (asteroids_g, updatable, drawable)
        Shot.containers = (shots_g, updatable, drawable)
        Explosion.containers = (explosions_g, updatable, drawable)
        PowerUp.containers = (powerups_g, updatable, drawable)
        Bomb.containers = (bombs_g, updatable, drawable)

        return {
            "updatable": updatable,
            "drawable": drawable,
            "asteroids": asteroids_g,
            "shots": shots_g,
            "explosions": explosions_g,
            "powerups": powerups_g,
            "bombs": bombs_g,
        }

    # Game state
    score: int = 0
    lives: int = PLAYER_LIVES
    respawn_timer: float = 0.0
    game_over: bool = False
    bomb_key_held: bool = False

    groups = _build_groups()
    AsteroidField()
    player: Player | None = _spawn_player(groups)

    while True:
        log_state()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return
                if game_over and event.key == pygame.K_r:
                    # Restart
                    for g in groups.values():
                        g.empty()
                    score = 0
                    lives = PLAYER_LIVES
                    respawn_timer = 0.0
                    game_over = False
                    groups = _build_groups()
                    AsteroidField()
                    player = _spawn_player(groups)

        if not game_over:
            # Bomb drop (B key, press not hold)
            keys = pygame.key.get_pressed()
            if keys[pygame.K_b]:
                if not bomb_key_held and player is not None:
                    player.drop_bomb()
                bomb_key_held = True
            else:
                bomb_key_held = False

            # Respawn timer
            if player is None:
                respawn_timer -= dt
                if respawn_timer <= 0 and lives > 0:
                    Player.containers = (groups["updatable"], groups["drawable"])
                    player = _spawn_player(groups)

            groups["updatable"].update(dt)

            # --- Collision: player vs asteroids ---
            if player is not None:
                for asteroid in list(groups["asteroids"]):
                    if player.collides_with(asteroid):
                        log_event("player_hit")
                        player.kill()
                        player = None
                        lives -= 1
                        if lives <= 0:
                            game_over = True
                        else:
                            respawn_timer = PLAYER_RESPAWN_DELAY
                        break

            # --- Collision: shots vs asteroids ---
            for asteroid in list(groups["asteroids"]):
                for shot in list(groups["shots"]):
                    if asteroid.collides_with(shot):
                        log_event("asteroid_shot")
                        score += _score_for_asteroid(asteroid.radius)
                        Explosion(pygame.Vector2(asteroid.position), asteroid.radius)
                        _maybe_spawn_powerup(asteroid.position, groups)
                        asteroid.split()
                        shot.kill()
                        break

            # --- Laser hit resolution ---
            if player is not None:
                laser_hits = _check_laser(player, groups["asteroids"])
                for asteroid in laser_hits:
                    log_event("asteroid_shot")
                    score += _score_for_asteroid(asteroid.radius)
                    Explosion(pygame.Vector2(asteroid.position), asteroid.radius)
                    _maybe_spawn_powerup(asteroid.position, groups)
                    asteroid.split()

            # --- Bomb explosions ---
            for bomb in list(groups["bombs"]):
                if bomb.exploding:
                    Explosion(pygame.Vector2(bomb.position), BOMB_EXPLOSION_RADIUS * 0.5)
                    for asteroid in list(groups["asteroids"]):
                        if bomb.position.distance_to(asteroid.position) <= BOMB_EXPLOSION_RADIUS + asteroid.radius:
                            score += _score_for_asteroid(asteroid.radius)
                            Explosion(pygame.Vector2(asteroid.position), asteroid.radius)
                            _maybe_spawn_powerup(asteroid.position, groups)
                            asteroid.split()
                    bomb.kill()

            # --- Power-up collection ---
            if player is not None:
                for powerup in list(groups["powerups"]):
                    if player.position.distance_to(powerup.position) <= player.radius + powerup.radius:
                        if powerup.kind == "shield":
                            player.activate_shield()
                        elif powerup.kind == "speed":
                            player.activate_speed_boost()
                        powerup.kill()

        # --- Render ---
        if background is not None:
            screen.blit(background, (0, 0))
        else:
            screen.fill("black")

        for element in groups["drawable"]:
            element.draw(screen)

        _draw_hud(screen, font, score, lives, player, groups["bombs"])

        if game_over:
            _draw_game_over(screen, font, score)

        pygame.display.flip()
        dt = clock.tick(FPS) / 1000


def _maybe_spawn_powerup(position: pygame.Vector2, groups: dict) -> None:
    if random.random() < POWERUP_SPAWN_CHANCE:
        kind = random.choice(["shield", "speed"])
        PowerUp(position.x, position.y, kind)


if __name__ == "__main__":
    main()
