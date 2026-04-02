from circleshape import CircleShape
import pygame
from constants import LINE_WIDTH, ASTEROID_MIN_RADIUS
from logger import log_event
import random

class Asteroid(CircleShape):
    def __init__(self, x, y, radius):
        super().__init__(x, y, radius)

    def draw(self, screen):
        pygame.draw.circle(screen, "white", self.position, self.radius, LINE_WIDTH)
    
    def update(self, dt):
        self.position += (self.velocity * dt)

    def split(self):
        old_position = self.position
        old_radius = self.radius
        self.kill()
        if self.radius < ASTEROID_MIN_RADIUS:
            return
        else:
            log_event("asteroid_split")
            random_angle = random.uniform(20, 50)
            velocity1 = self.velocity.rotate(random_angle)
            velocity2 = self.velocity.rotate(-random_angle)
            new_radius = old_radius - ASTEROID_MIN_RADIUS
            asteroid1 = Asteroid(old_position[0], old_position[1], new_radius)
            asteroid1.velocity = velocity1 * 1.2
            asteroid1.velocity.rotate(random_angle)
            asteroid2 = Asteroid(old_position[0], old_position[1], new_radius)
            asteroid2.velocity = velocity2 * 1.2
            asteroid2.velocity.rotate(-random_angle)