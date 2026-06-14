import os
import sys
import math
import pygame
from settings import WIDTH, HEIGHT, FPS
from player import Player
from enemy import Enemy

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Proyecto - Player Animations")
clock = pygame.time.Clock()

# Load Map Background
data_path = os.path.join('assets', 'maps', 'dungeon4.png')
if not os.path.exists(data_path):
    raise FileNotFoundError(f"No se encontró el mapa de mazmorra: {data_path}")
background = pygame.image.load(data_path).convert_alpha()
map_width, map_height = background.get_size()

#Scale the background to fit the screen while maintaining aspect ratio
scale = min(WIDTH / map_width, HEIGHT / map_height)
scale = max(scale, 1.0)  
target_w = int(map_width * scale)
target_h = int(map_height * scale)
background = pygame.transform.scale(background, (target_w, target_h))
bg_x = (WIDTH - target_w) // 2
bg_y = (HEIGHT - target_h) // 2

# Load HUD assets
heart_size = 32
heart_full_img = pygame.image.load(os.path.join('assets', 'HUD', 'corazonlleno.png')).convert_alpha()
heart_empty_img = pygame.image.load(os.path.join('assets', 'HUD', 'corazonvacio.png')).convert_alpha()
heart_full_img = pygame.transform.smoothscale(heart_full_img, (heart_size, heart_size))
heart_empty_img = pygame.transform.smoothscale(heart_empty_img, (heart_size, heart_size))

def draw_player_hearts(player, x=10, y=10, spacing=6):
    current_hp = max(0, min(player.hp, player.max_hp))
    for i in range(player.max_hp):
        img = heart_full_img if i < current_hp else heart_empty_img
        screen.blit(img, (x + i * (heart_size + spacing), y))

world_rect = pygame.Rect(bg_x, bg_y, target_w, target_h)

difficulties = [
    {
        'name': 'Easy',
        'player_hp': 5,
        'player_speed': 5,
        'enemy_speed_mult': 0.85,
        'enemy_health': 2,
        'count_mult': 0.75,
    },
    {
        'name': 'Normal',
        'player_hp': 3,
        'player_speed': 5,
        'enemy_speed_mult': 1.0,
        'enemy_health': 3,
        'count_mult': 1.0,
    },
    {
        'name': 'Hard',
        'player_hp': 2,
        'player_speed': 4.5,
        'enemy_speed_mult': 1.25,
        'enemy_health': 4,
        'count_mult': 1.2,
    },
]


def show_difficulty_menu():
    menu_font = pygame.font.Font(None, 44)
    title_font = pygame.font.Font(None, 64)
    selected = 1
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % len(difficulties)
                if event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(difficulties)
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    return difficulties[selected]

        screen.fill((18, 22, 30))

        title_text = title_font.render("Select Difficulty", True, (240, 240, 240))
        title_rect = title_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 140))
        screen.blit(title_text, title_rect)

        info_text = menu_font.render("Use w/s and Enter to continue", True, (180, 180, 180))
        info_rect = info_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 90))
        screen.blit(info_text, info_rect)

        for i, diff in enumerate(difficulties):
            color = (255, 255, 255) if i == selected else (160, 160, 160)
            bg_color = (60, 80, 110) if i == selected else (30, 40, 55)
            option_rect = pygame.Rect(0, 0, 420, 56)
            option_rect.center = (WIDTH // 2, HEIGHT // 2 - 20 + i * 70)
            pygame.draw.rect(screen, bg_color, option_rect, border_radius=14)
            option_text = menu_font.render(diff['name'], True, color)
            text_rect = option_text.get_rect(center=option_rect.center)
            screen.blit(option_text, text_rect)

        desc = [
            "Easy: more health, fewer enemies and slower enemies",
            "Normal: standard balance",
            "Hard: less health, more enemies and faster enemies",
        ]
        desc_text = menu_font.render(desc[selected], True, (200, 200, 200))
        desc_rect = desc_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 170))
        screen.blit(desc_text, desc_rect)

        pygame.display.flip()
        clock.tick(FPS)

# Wave management
enemies = pygame.sprite.Group()
waves = list(range(1, 9))
wave_index = 0
spawn_center_x = bg_x + target_w // 2
spawn_center_y = bg_y + target_h // 2

difficulty_config = show_difficulty_menu()

def create_player():
    player = Player(spawn_center_x, spawn_center_y, scale=3)
    player.max_hp = difficulty_config['player_hp']
    player.hp = difficulty_config['player_hp']
    player.speed = difficulty_config['player_speed']
    return player

player = create_player()
difficulty_name = difficulty_config['name']

def spawn_wave(wave_num):
    base_count = waves[wave_num]
    count = max(1, int(round(base_count * difficulty_config['count_mult'])))
    base_speed = 1.0 * difficulty_config['enemy_speed_mult']
    if wave_num >= 4:  # wave 5 and beyond get faster
        base_speed += (wave_num - 4) * 0.2 * difficulty_config['enemy_speed_mult']

    margin = 40 * 4  # space between spawn points to prevent overlap
    for i in range(count):
        angle = (i / max(1, count)) * 2 * 3.14159
        # increase spawn radius based on wave number to prevent overcrowding near the player
        sx = spawn_center_x + int((i + 1) * 150 * math.cos(angle))
        sy = spawn_center_y + int((i + 1) * 150 * math.sin(angle))
        # clamp to world
        sx = max(world_rect.left + 16, min(sx, world_rect.right - 16))
        sy = max(world_rect.top + 16, min(sy, world_rect.bottom - 16))
        e = Enemy(sx, sy, player, scale=3, speed=base_speed, health=difficulty_config['enemy_health'])
        enemies.add(e)

# spawn first wave
spawn_wave(wave_index)

def draw_background():
    screen.fill((0, 0, 0))
    screen.blit(background, (bg_x, bg_y))

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    player.move(world_rect)
    player.update_invulnerability()
    enemies.update()

    # Detect damage dealt by player to enemies
    attack_hitbox = player.get_attack_hitbox()
    if attack_hitbox:
        for e in enemies:
            if not e.dead and attack_hitbox.colliderect(e.rect):
                e.take_damage(1)

    # detect damage dealt by enemies to player
    for e in enemies:
        if e.should_attack(player) and not player.invulnerable:
            player.take_damage(1)
            if player.hp <= 0:
                print("Game Over!")
                running = False

    # Advance to next wave if no enemies are left
    if len(enemies) == 0 and wave_index + 1 < len(waves):
        wave_index += 1
        spawn_wave(wave_index)
        print(f"Wave {wave_index + 1}: {waves[wave_index]} enemies spawned")\
    
    # Limit the number of enemies drawn to 5
    if len(enemies) > 5:
        enemies = pygame.sprite.Group(list(enemies)[:5])

    draw_background()
    
    # draw enemies below player
    for e in enemies:
        screen.blit(e.image, e.rect)

    # draw player above enemies
    screen.blit(player.image, player.rect)

    # show player health as hearts
    draw_player_hearts(player)

    # Invulnerabilidad
    font = pygame.font.Font(None, 36)
    if player.invulnerable:
        invuln_text = font.render("Invulnerable!", True, (255, 255, 0))
        invuln_rect = invuln_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 100))
        screen.blit(invuln_text, invuln_rect)

    # show wave number
    wave_text = font.render(f"Wave {wave_index + 1}/{len(waves)}", True, (255, 255, 255))
    wave_text_rect = wave_text.get_rect(topright=(WIDTH - 10, 10))
    screen.blit(wave_text, wave_text_rect)

    # show "Game Over" message if the player dies
    if player.hp <= 0:
        game_over_text = font.render("Game Over!", True, (255, 0, 0))
        game_over_rect = game_over_text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
        screen.blit(game_over_text, game_over_rect)
    
    # show "You Win!" message if the player completes all waves
    if wave_index == len(waves) - 1 and len(enemies) == 0:
        win_text = font.render("You Win!", True, (0, 255, 0))
        win_rect = win_text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
        screen.blit(win_text, win_rect)

    # show restart message if game over or win
    if player.hp <= 0 or (wave_index == len(waves) - 1 and len(enemies) == 0):
        restart_text = font.render("Press R to Restart", True, (255, 255, 255))
        restart_rect = restart_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50))
        screen.blit(restart_text, restart_rect)
        waiting_for_restart = True
        while waiting_for_restart:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    waiting_for_restart = False
                    running = False
            keys = pygame.key.get_pressed()
            if keys[pygame.K_r]:
                waiting_for_restart = False
                # restart game state
                player = create_player()
                enemies.empty()
                wave_index = 0
                spawn_wave(wave_index)
            pygame.display.flip()
            clock.tick(FPS)
            if waiting_for_restart:
                running = True
            if not waiting_for_restart:
                break
            
    

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()