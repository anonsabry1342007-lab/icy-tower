import random
import sys

import pygame

W, H = 480, 640
WALL = 40
GAP = 90                 # المسافة بين الأدوار
PLAT_H = 14
GROUND_SCREEN_Y = 520

pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Icy Tower")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 30)
small = pygame.font.SysFont(None, 22)
big = pygame.font.SysFont(None, 64)

BG = [(25, 30, 70), (20, 60, 90), (60, 30, 90), (90, 40, 50), (20, 80, 60)]


def make_sprite(face):
    s = pygame.Surface((24, 34), pygame.SRCALPHA)
    pygame.draw.rect(s, (40, 40, 60), (5, 24, 6, 10), border_radius=2)      # رجلين
    pygame.draw.rect(s, (40, 40, 60), (13, 24, 6, 10), border_radius=2)
    pygame.draw.rect(s, (60, 140, 230), (3, 12, 18, 14), border_radius=4)   # جسم
    pygame.draw.circle(s, (255, 215, 180), (12, 9), 7)                       # راس
    pygame.draw.rect(s, (220, 60, 60), (4, 0, 16, 6), border_radius=3)      # طاقية
    pygame.draw.circle(s, (255, 255, 255), (12, 0), 3)
    pygame.draw.circle(s, (0, 0, 0), (15, 9), 1)
    pygame.draw.circle(s, (0, 0, 0), (9, 9), 1)
    return s if face > 0 else pygame.transform.flip(s, True, False)


SPR = {1: make_sprite(1), -1: make_sprite(-1)}


class Plat:
    def __init__(self, n, w=None):
        self.n = n
        self.y = -n * GAP
        if n == 0:
            self.x, self.w = WALL, W - 2 * WALL
        else:
            self.w = w or random.randint(70, max(90, int(220 - n * 1.2)))
            self.x = random.randint(WALL, W - WALL - self.w)


class Game:
    pw, ph = 24, 34

    def __init__(self, best=0):
        self.plats = [Plat(0)]
        self.top_n = 0
        self.cam = -GROUND_SCREEN_Y
        self.px, self.py = W / 2 - 12, 0.0
        self.vx = self.vy = 0.0
        self.face = 1
        self.on_ground = True
        self.jump_buf = 0
        self.floor = 0
        self.best_floor = 0
        self.score = 0
        self.record = best
        self.last_n = 0
        self.combo_jumps = self.combo_floors = 0
        self.msg, self.msg_t = "", 0
        self.angle = 0
        self.over = False
        self.gen()

    def gen(self):
        while -self.top_n * GAP > self.cam - 200:
            self.top_n += 1
            self.plats.append(Plat(self.top_n))
        self.plats = [p for p in self.plats if p.y - self.cam < H + 80]

    def end_combo(self):
        if self.combo_jumps >= 2:
            bonus = self.combo_floors * self.combo_jumps * 10
            self.score += bonus
            self.msg, self.msg_t = f"COMBO x{self.combo_jumps}!  +{bonus}", 120
        self.combo_jumps = self.combo_floors = 0

    def land(self, p):
        d = p.n - self.last_n
        if d >= 2:
            self.combo_jumps += 1
            self.combo_floors += d
        else:
            self.end_combo()
        self.last_n = p.n
        if p.n > self.best_floor:
            self.score += 10 * (p.n - self.best_floor)
            self.best_floor = p.n

    def update(self, keys):
        left = keys[pygame.K_LEFT] or keys[pygame.K_a]
        right = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        if right - left:
            self.vx += (right - left) * 0.55
            self.face = 1 if right > left else -1
        else:
            self.vx *= 0.93 if self.on_ground else 0.985
        self.vx = max(-8, min(8, self.vx))
        self.px += self.vx
        if self.px < WALL:
            self.px, self.vx = WALL, abs(self.vx) * 0.9
        elif self.px + self.pw > W - WALL:
            self.px, self.vx = W - WALL - self.pw, -abs(self.vx) * 0.9

        self.jump_buf = max(0, self.jump_buf - 1)
        if self.on_ground and self.jump_buf:
            self.vy = -(11.5 + abs(self.vx) * 0.8)
            self.on_ground, self.jump_buf = False, 0

        was_ground = self.on_ground
        self.vy = min(self.vy + 0.55, 16)
        old = self.py
        self.py += self.vy
        self.on_ground = False
        if self.vy > 0:
            for p in self.plats:
                if old <= p.y + 0.01 and self.py >= p.y and self.px + self.pw > p.x and self.px < p.x + p.w:
                    self.py, self.vy, self.on_ground = p.y, 0, True
                    if not was_ground:
                        self.land(p)
                    break
        self.angle = 0 if self.on_ground or not self.combo_jumps else (self.angle + 18) % 360

        if self.msg_t:
            self.msg_t -= 1
        if self.best_floor >= 4:                         # البرج يبدأ يطلع
            self.cam -= min(3.2, 0.5 + self.best_floor * 0.01)
        if self.py - self.cam < H * 0.4:
            self.cam = self.py - H * 0.4
        self.gen()
        if self.py - self.cam > H + 60:
            self.end_combo()
            self.record = max(self.record, self.score)
            self.over = True

    def draw(self):
        screen.fill(BG[(self.best_floor // 25) % len(BG)])
        for y in range(-int(self.cam) % 40 - 40, H, 40):         # الحيطان
            for x0, x1 in ((0, WALL), (W - WALL, W)):
                pygame.draw.rect(screen, (90, 70, 60), (x0, y, WALL, 40))
                pygame.draw.rect(screen, (60, 45, 40), (x0, y, WALL, 40), 2)
        for p in self.plats:
            r = pygame.Rect(p.x, int(p.y - self.cam), p.w, PLAT_H)
            if p.n == 0:
                pygame.draw.rect(screen, (170, 180, 190), r)
            elif p.n % 10 == 0:
                pygame.draw.rect(screen, (240, 200, 70), r, border_radius=4)
                t = small.render(str(p.n), True, (90, 60, 10))
                screen.blit(t, t.get_rect(center=r.center))
            else:
                pygame.draw.rect(screen, (150, 215, 245), r, border_radius=4)
                pygame.draw.rect(screen, (235, 252, 255), (r.x + 2, r.y, r.w - 4, 4), border_radius=2)
        spr = SPR[self.face]
        if self.angle:
            spr = pygame.transform.rotate(spr, self.angle)
        cx, cy = int(self.px) + self.pw // 2, int(self.py - self.cam) - self.ph // 2
        screen.blit(spr, spr.get_rect(center=(cx, cy)))
        screen.blit(font.render(f"Floor {self.best_floor}", True, (255, 255, 255)), (WALL + 6, 8))
        screen.blit(font.render(f"Score {self.score}", True, (255, 255, 255)), (WALL + 6, 34))
        if self.msg_t:
            t = font.render(self.msg, True, (255, 230, 90))
            screen.blit(t, t.get_rect(center=(W // 2, 110)))
        if self.over:
            t = big.render("GAME OVER", True, (255, 90, 90))
            s = font.render(f"Floor {self.best_floor}   Score {self.score}   Best {self.record}", True, (255, 255, 255))
            r = font.render("Press R to restart", True, (255, 255, 255))
            screen.blit(t, t.get_rect(center=(W // 2, H // 2 - 30)))
            screen.blit(s, s.get_rect(center=(W // 2, H // 2 + 15)))
            screen.blit(r, r.get_rect(center=(W // 2, H // 2 + 50)))


game = Game()
while True:
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if e.type == pygame.KEYDOWN:
            if game.over:
                if e.key == pygame.K_r:
                    game = Game(game.record)
                continue
            if e.key in (pygame.K_UP, pygame.K_w, pygame.K_SPACE):
                game.jump_buf = 6
    if not game.over:
        game.update(pygame.key.get_pressed())
    game.draw()
    pygame.display.flip()
    clock.tick(60)
