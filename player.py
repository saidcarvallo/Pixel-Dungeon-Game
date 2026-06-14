import os
import pygame
from settings import TITLESIZE
from spritesheet import load_frames_from_sheet


class Player(pygame.sprite.Sprite):
    def __init__(self, x=300, y=200, scale=2):
        super().__init__()
        self.x = x
        self.y = y
        self.speed = 5
        self.max_hp = 3
        self.hp = self.max_hp
        self.scale = scale
        self.invulnerable = False
        self.invuln_time = 0
        self.invuln_duration = 120  # frames (2 seconds at 60fps)

        # directions: 'up', 'down', 'side'
        self.frames = {
            'idle': {'up': [], 'down': [], 'side': []},
            'walk': {'up': [], 'down': [], 'side': []},
        }

        base = os.path.join('assets', 'sprites', 'player')

        def load_action_frames(directory):
            result = {'up': [], 'down': [], 'side': []}
            if not os.path.isdir(directory):
                return result
            for fname in sorted(os.listdir(directory)):
                if not fname.lower().endswith('.png'):
                    continue
                name = fname.lower()
                if 'up' in name or 'top' in name:
                    key = 'up'
                elif 'down' in name:
                    key = 'down'
                else:
                    key = 'side'
                path = os.path.join(directory, fname)
                result[key].extend(load_frames_from_sheet(path, TITLESIZE, TITLESIZE))
            for k in result:
                result[k] = [pygame.transform.scale(f, (TITLESIZE * self.scale, TITLESIZE * self.scale)) for f in result[k]]
            return result

        self.frames['idle'] = load_action_frames(os.path.join(base, 'Idle'))
        self.frames['walk'] = load_action_frames(os.path.join(base, 'walk'))
        self.frames['attack'] = load_action_frames(os.path.join(base, 'pierce'))

        # fallback single surface if no frames found
        default_surf = pygame.Surface((TITLESIZE * self.scale, TITLESIZE * self.scale), pygame.SRCALPHA)
        for action in ('idle', 'walk', 'attack'):
            for d in ('up', 'down', 'side'):
                if not self.frames[action][d]:
                    self.frames[action][d] = [default_surf]

        self.image = self.frames['idle']['down'][0]
        self.frame_index = 0
        # use x and y for precise position, rect for collision and drawing
        self.rect = self.image.get_rect(center=(self.x, self.y))
        self.last_dir = 'down'
        self.facing_left = False
        # attack state
        self.attacking = False
        self.attack_index = 0
        self.attack_speed = 0.25
        self.space_was_down = False
        # maximum distance of the sword tip (in pixels)
        self.attack_range = 10

    def move(self, world_rect):
        keys = pygame.key.get_pressed()
        moving = False
        dx = dy = 0
        if keys[pygame.K_w]:
            dy = -self.speed
            moving = True
        if keys[pygame.K_s]:
            dy = self.speed
            moving = True
        if keys[pygame.K_a]:
            dx = -self.speed
            moving = True
        if keys[pygame.K_d]:
            dx = self.speed
            moving = True

        # start attack on space (edge-trigger)
        if keys[pygame.K_SPACE] and not self.space_was_down and not self.attacking:
            self.attacking = True
            self.attack_index = 0

        self.space_was_down = keys[pygame.K_SPACE]

        # If attacking, optionally block movement
        if not self.attacking:
            self.x += dx
            self.y += dy
            self.rect.center = (self.x, self.y)
            self.rect.clamp_ip(world_rect)
            self.x, self.y = self.rect.center

        # Decide direction priority: horizontal first, then vertical
        direction = self.last_dir
        flip = False
        if dx != 0:
            direction = 'side'
            self.facing_left = dx < 0
            flip = self.facing_left
        elif dy < 0:
            direction = 'up'
            self.facing_left = False
        elif dy > 0:
            direction = 'down'
            self.facing_left = False

        # If attacking, play attack animation with priority
        if self.attacking:
            direction = self.last_dir
            if dx != 0:
                direction = 'side'
            elif dy < 0:
                direction = 'up'
            elif dy > 0:
                direction = 'down'

            frames = self.frames['attack'].get(direction) or self.frames['attack']['side']
            self.attack_index += self.attack_speed
            if self.attack_index >= len(frames):
                # attack finished
                self.attacking = False
                self.attack_index = 0
            else:
                img = frames[int(self.attack_index)]
                if direction == 'side' and self.facing_left:
                    img = pygame.transform.flip(img, True, False)
                # keep the center consistent when changing images to prevent jitter
                center = self.rect.center
                self.image = img
                self.rect = self.image.get_rect(center=center)
            # do not process walk/idle while attacking
            return

        if moving:
            frames = self.frames['walk'].get(direction) or self.frames['walk']['side']
            self.frame_index += 0.15
            if self.frame_index >= len(frames):
                self.frame_index = 0
            img = frames[int(self.frame_index)]
            if direction == 'side' and flip:
                img = pygame.transform.flip(img, True, False)
            center = self.rect.center
            self.image = img
            self.rect = self.image.get_rect(center=center)
            self.last_dir = direction
        else:
            frames = self.frames['idle'].get(self.last_dir) or self.frames['idle']['down']
            img = frames[0]
            if self.last_dir == 'side' and self.facing_left:
                img = pygame.transform.flip(img, True, False)
            center = self.rect.center
            self.image = img
            self.rect = self.image.get_rect(center=center)

    def draw(self, screen):
        screen.blit(self.image, (self.x, self.y))

    def take_damage(self, amount):
        if self.invulnerable:
            return False
        self.hp -= amount
        self.invulnerable = True
        self.invuln_time = self.invuln_duration
        return self.hp <= 0

    def update_invulnerability(self):
        if self.invulnerable:
            self.invuln_time -= 1
            if self.invuln_time <= 0:
                self.invulnerable = False

    def get_attack_hitbox(self):
        if not self.attacking:
            return None

        # Only enable hitbox during the middle frames of the attack animation
        frames = self.frames['attack'].get(self.last_dir) or self.frames['attack']['side']
        total = max(1, len(frames))
        current = int(self.attack_index)
        # Activate only in middle 30%-70% of animation
        start = int(total * 0.3)
        end = max(start + 1, int(total * 0.7))
        if current < start or current > end:
            return None

        # Smaller hitbox located at the sword tip
        tip_length = int(self.attack_range)
        tip_thickness = max(8, int(self.rect.height * 0.25))

        if self.last_dir == 'side':
            if self.facing_left:
                x = self.rect.left - tip_length
            else:
                x = self.rect.right
            y = self.rect.centery - tip_thickness // 2
            return pygame.Rect(int(x), int(y), tip_length, tip_thickness)
        elif self.last_dir == 'up':
            w2 = max(8, int(self.rect.width * 0.25))
            x = self.rect.centerx - w2 // 2
            y = self.rect.top - tip_length
            return pygame.Rect(int(x), int(y), w2, tip_length)
        else:  # down
            w2 = max(8, int(self.rect.width * 0.25))
            x = self.rect.centerx - w2 // 2
            y = self.rect.bottom
            return pygame.Rect(int(x), int(y), w2, tip_length)