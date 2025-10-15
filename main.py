# main.py
# Space Shooter - simple arcade game using pygame
# Controls:
#   Arrow keys or A/D/W/S to move
#   Space to shoot (hold for continuous fire)
#   Esc to quit
#   Space on GAME OVER to restart

import pygame
import random
import sys
from math import copysign

# --- Config
WIDTH, HEIGHT = 720, 800
FPS = 60

PLAYER_SPEED = 5
PLAYER_SIZE = 40
PLAYER_LIVES = 3
FIRE_RATE_MS = 200  # milliseconds between shots

ENEMY_MIN_SIZE = 28
ENEMY_MAX_SIZE = 48
ENEMY_SPAWN_EVENT = pygame.USEREVENT + 1
ENEMY_SPAWN_INTERVAL_MS = 900  # base spawn interval (decreases with level)
ENEMY_SPEED_BASE = 2.0  # base speed (increases with level)

BULLET_SPEED = -9
BULLET_SIZE = (4, 12)

PARTICLE_LIFETIME = 500  # ms
PARTICLE_PER_EXPLOSION = 18

# --- Initialization
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Shooter")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 30)
big_font = pygame.font.SysFont(None, 64)

# --- Utility
def draw_text(surf, text, x, y, sz=None, color=(255,255,255), center=False):
    fnt = font if sz is None else pygame.font.SysFont(None, sz)
    img = fnt.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    surf.blit(img, rect)

# --- Game objects
class Player:
    def __init__(self):
        self.w = PLAYER_SIZE
        self.h = PLAYER_SIZE
        self.rect = pygame.Rect((WIDTH - self.w)//2, HEIGHT - self.h - 30, self.w, self.h)
        self.speed = PLAYER_SPEED
        self.lives = PLAYER_LIVES
        self.last_shot = 0

    def move(self, dx, dy):
        self.rect.x += dx * self.speed
        self.rect.y += dy * self.speed
        # clamp
        if self.rect.left < 0: self.rect.left = 0
        if self.rect.right > WIDTH: self.rect.right = WIDTH
        if self.rect.top < HEIGHT//2: self.rect.top = HEIGHT//2  # limit up movement
        if self.rect.bottom > HEIGHT: self.rect.bottom = HEIGHT

    def can_shoot(self):
        return pygame.time.get_ticks() - self.last_shot >= FIRE_RATE_MS

    def shoot(self):
        self.last_shot = pygame.time.get_ticks()
        bx = self.rect.centerx
        by = self.rect.top
        return Bullet(bx, by)

    def draw(self, surf):
        # draw a simple ship (triangle)
        x, y = self.rect.centerx, self.rect.centery
        half = self.w//2
        points = [(x, self.rect.top), (self.rect.left, self.rect.bottom), (self.rect.right, self.rect.bottom)]
        pygame.draw.polygon(surf, (60, 200, 80), points)
        # cockpit
        pygame.draw.circle(surf, (30,30,60), (x, y-6), 6)

class Enemy:
    def __init__(self, level=1):
        self.w = random.randint(ENEMY_MIN_SIZE, ENEMY_MAX_SIZE)
        self.h = self.w
        self.x = random.randint(0, WIDTH - self.w)
        self.y = -self.h - random.randint(0, 200)
        # speed scales with level and a random factor
        self.speed = ENEMY_SPEED_BASE + level * 0.5 + random.random() * level * 0.2
        self.rect = pygame.Rect(self.x, self.y, self.w, self.h)
        # visual color, vary by size
        hue = int(200 - (self.w - ENEMY_MIN_SIZE) / (ENEMY_MAX_SIZE - ENEMY_MIN_SIZE + 0.0001) * 120)
        self.color = (hue, 60, 60)

    def update(self):
        self.rect.y += self.speed

    def draw(self, surf):
        # draw a simple enemy (rotated rectangle / diamond)
        pygame.draw.rect(surf, self.color, self.rect)
        # small accent
        pygame.draw.rect(surf, (255,255,255), (self.rect.centerx - 2, self.rect.centery - 2, 4, 4))

class Bullet:
    def __init__(self, x, y):
        self.rect = pygame.Rect(0, 0, BULLET_SIZE[0], BULLET_SIZE[1])
        self.rect.centerx = x
        self.rect.bottom = y
        self.speed = BULLET_SPEED
        self.color = (255, 240, 50)

    def update(self):
        self.rect.y += self.speed

    def draw(self, surf):
        pygame.draw.rect(surf, self.color, self.rect)

class Particle:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        # random velocity
        angle = random.random() * 2 * 3.14159
        speed = random.uniform(1.5, 6.0)
        self.vx = speed * random.uniform(-1,1)
        self.vy = speed * random.uniform(-1,1)
        self.life = PARTICLE_LIFETIME
        self.size = random.randint(2, 5)
        self.color = (255, random.randint(100,255), 30)

    def update(self, dt):
        self.x += self.vx
        self.y += self.vy
        self.life -= dt
        # apply slight drag
        self.vx *= 0.99
        self.vy *= 0.99

    def draw(self, surf):
        if self.life > 0:
            r = max(1, int(self.size * (self.life / PARTICLE_LIFETIME)))
            pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), r)

# --- Game loop
def run_game():
    player = Player()
    bullets = []
    enemies = []
    particles = []

    score = 0
    level = 1
    spawn_interval = max(200, ENEMY_SPAWN_INTERVAL_MS - (level-1)*80)
    pygame.time.set_timer(ENEMY_SPAWN_EVENT, spawn_interval)

    running = True
    game_over = False
    last_time = pygame.time.get_ticks()

    while running:
        dt_ms = clock.tick(FPS)
        now = pygame.time.get_ticks()
        dt = dt_ms

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            if event.type == ENEMY_SPAWN_EVENT and not game_over:
                enemies.append(Enemy(level=level))
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                    break
                if event.key == pygame.K_SPACE and game_over:
                    # restart
                    return True  # signal restart

        keys = pygame.key.get_pressed()
        if not game_over:
            # movement
            dx = dy = 0
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                dx = -1
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                dx = 1
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                dy = -1
            if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                dy = 1
            player.move(dx, dy)

            # shooting (auto-fire while holding space)
            if keys[pygame.K_SPACE] and player.can_shoot():
                bullets.append(player.shoot())

            # update bullets
            for b in bullets:
                b.update()
            bullets = [b for b in bullets if b.rect.bottom >= 0]

            # update enemies
            for e in enemies:
                e.update()

            # collisions: bullets vs enemies
            to_remove_enemies = []
            to_remove_bullets = []
            for i, e in enumerate(enemies):
                for j, b in enumerate(bullets):
                    if e.rect.colliderect(b.rect):
                        score += 10
                        to_remove_enemies.append(i)
                        to_remove_bullets.append(j)
                        # spawn explosion particles
                        for _ in range(PARTICLE_PER_EXPLOSION):
                            particles.append(Particle(e.rect.centerx, e.rect.centery))
                        break

            # remove collided enemies/bullets (safe removals)
            enemies = [e for idx, e in enumerate(enemies) if idx not in to_remove_enemies]
            bullets = [b for idx, b in enumerate(bullets) if idx not in to_remove_bullets]

            # enemies reaching bottom or colliding with player
            for e in enemies[:]:
                if e.rect.top > HEIGHT:
                    # enemy passed - small penalty or ignore; here we just remove
                    enemies.remove(e)
                elif e.rect.colliderect(player.rect):
                    # explosion
                    for _ in range(PARTICLE_PER_EXPLOSION):
                        particles.append(Particle(e.rect.centerx, e.rect.centery))
                    enemies.remove(e)
                    player.lives -= 1
                    if player.lives <= 0:
                        game_over = True
                        break

            # update particles
            for p in particles:
                p.update(dt)
            particles = [p for p in particles if p.life > 0]

            # level up based on score
            new_level = score // 200 + 1
            if new_level > level:
                level = new_level
                # speed up spawn: reset timer with shorter interval
                spawn_interval = max(160, ENEMY_SPAWN_INTERVAL_MS - (level-1)*80)
                pygame.time.set_timer(ENEMY_SPAWN_EVENT, spawn_interval)

        # --- drawing
        screen.fill((10, 10, 20))  # starfield background idea
        # draw stars background (simple)
        for i in range(60):
            sx = (i * 37 + (now//10)) % WIDTH
            sy = (i * 73 + (now//7)) % (HEIGHT//2)
            screen.set_at((sx, sy), (30, 30, 60))

        # draw player and objects
        player.draw(screen)
        for b in bullets: b.draw(screen)
        for e in enemies: e.draw(screen)
        for p in particles: p.draw(screen)

        # HUD
        draw_text(screen, f"Score: {score}", 10, 10)
        draw_text(screen, f"Lives: {player.lives}", WIDTH - 120, 10)
        draw_text(screen, f"Level: {level}", WIDTH//2 - 40, 10)

        if game_over:
            # dim screen
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0,0,0,160))
            screen.blit(overlay, (0,0))
            draw_text(screen, "GAME OVER", WIDTH//2, HEIGHT//2 - 40, sz=64, color=(255,120,120), center=True)
            draw_text(screen, f"Final Score: {score}", WIDTH//2, HEIGHT//2 + 10, sz=36, color=(255,255,255), center=True)
            draw_text(screen, "Press SPACE to Restart or ESC to Quit", WIDTH//2, HEIGHT//2 + 70, color=(200,200,200), center=True)

        pygame.display.flip()

    pygame.quit()
    sys.exit()

# main entry - allow restarting
if __name__ == "__main__":
    while True:
        restart = run_game()
        if not restart:
            break
