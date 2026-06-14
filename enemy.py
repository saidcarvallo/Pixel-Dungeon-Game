import os
import pygame
import math
from spritesheet import load_frames_from_sheet
from settings import TITLESIZE


class Enemy(pygame.sprite.Sprite):
    def __init__(self, x, y, target, scale=2, speed=1.5, health=3):
        super().__init__()
        self.x = x
        self.y = y
        self.speed = speed
        self.target = target
        self.scale = scale

        base = os.path.join('assets', 'sprites', 'enemy')

        def load_action(name):
            path = os.path.join(base, name)
            frames = []
            if not os.path.exists(path):
                return frames
            sheet = pygame.image.load(path).convert_alpha()
            frame_h = sheet.get_height()
            frame_w = frame_h
            frames = load_frames_from_sheet(path, frame_w, frame_h)
            # scale frames
            return [pygame.transform.scale(f, (frame_w * self.scale, frame_h * self.scale)) for f in frames]

        self.frames = {
            'idle': load_action('Idle-Sheet.png'),
        }

        if not self.frames['idle']:
            surf = pygame.Surface((TITLESIZE * self.scale, TITLESIZE * self.scale), pygame.SRCALPHA)
            pygame.draw.circle(surf, (200, 0, 0), (surf.get_width() // 2, surf.get_height() // 2), surf.get_width() // 2)
            self.frames['idle'] = [surf]

        self.image = self.frames['idle'][0]
        self.rect = self.image.get_rect(center=(self.x, self.y))
        self.rect.inflate_ip(20, 20)  # increase hitbox size for better collision detection
        self.frame_index = 0
        self.anim_speed = 0.12

        self.health = 3
        self.dead = False

    def update(self):
        if self.dead:
            self.kill()
            return

        # move towards target
        dx = self.target.x - self.x
        dy = self.target.y - self.y
        distance = math.hypot(dx, dy)
        if distance > 0:
            dx /= distance
            dy /= distance
            # avoid overshooting the target
            move_dist = min(self.speed, distance)
            self.x += dx * move_dist
            self.y += dy * move_dist
            self.rect.center = (self.x, self.y)

        # idle animation
        frames = self.frames['idle']
        self.frame_index += self.anim_speed
        if self.frame_index >= len(frames):
            self.frame_index = 0
        self.image = frames[int(self.frame_index)]

    def take_damage(self, amount):
        if self.dead:
            return
        self.health -= amount
        if self.health <= 0:
            self.dead = True
            self.kill()

    def get_attack_hitbox(self):
        attack_dist = 40
        return pygame.Rect(
            self.rect.centerx - attack_dist // 2,
            self.rect.centery - attack_dist // 2,
            attack_dist,
            attack_dist
        )

    def should_attack(self, target):
        dist = ((self.x - target.x) ** 2 + (self.y - target.y) ** 2) ** 0.5
        return dist < 60 and not self.dead


