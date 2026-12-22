"""Juice: particles, floating text, screen shake and achievement banners."""
import math
import random

import pygame

import ui
from settings import WIDTH, WHITE, GOLD, PANEL_DARK


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "grav")

    def __init__(self, x, y, vx, vy, life, color, size, grav):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.color, self.size, self.grav = color, size, grav


class Floater:
    __slots__ = ("x", "y", "text", "color", "life", "max_life", "size")

    def __init__(self, x, y, text, color, size, life):
        self.x, self.y, self.text, self.color = x, y, text, color
        self.size, self.life, self.max_life = size, life, life


class FX:
    def __init__(self):
        self.particles = []
        self.floaters = []
        self.banners = []       # [title, text, color, time]
        self.shake = 0.0

    def clear(self):
        self.particles.clear()
        self.floaters.clear()
        self.shake = 0.0

    # ---------------------------------------------------------------- spawners
    def splash(self, x, y, color, n=22):
        for _ in range(n):
            a = random.uniform(math.pi * 1.05, math.pi * 1.95)
            sp = random.uniform(80, 260)
            self.particles.append(Particle(x, y, math.cos(a) * sp, math.sin(a) * sp,
                                           random.uniform(0.5, 0.9), color, random.uniform(2, 5), 600))

    def sparkle(self, x, y, color=GOLD, n=18):
        for _ in range(n):
            a = random.uniform(0, math.pi * 2)
            sp = random.uniform(40, 200)
            self.particles.append(Particle(x, y, math.cos(a) * sp, math.sin(a) * sp,
                                           random.uniform(0.4, 0.8), color, random.uniform(2, 4), 0))

    def float_text(self, x, y, text, color=WHITE, size=24, life=1.2):
        # stack floaters that start at the same spot
        for f in self.floaters:
            if abs(f.x - x) < 40 and abs(f.y - y) < 18 and f.life > f.max_life - 0.3:
                y -= 22
        self.floaters.append(Floater(x, y, text, color, size, life))

    def banner(self, title, text, color=GOLD):
        self.banners.append([title, text, color, 0.0])

    def add_shake(self, amount):
        self.shake = max(self.shake, amount)

    def offset(self):
        if self.shake <= 0.2:
            return (0, 0)
        return (random.uniform(-self.shake, self.shake), random.uniform(-self.shake, self.shake))

    # ---------------------------------------------------------------- loop
    def update(self, dt):
        for p in self.particles:
            p.life -= dt
            p.vy += p.grav * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
        self.particles = [p for p in self.particles if p.life > 0]
        for f in self.floaters:
            f.life -= dt
            f.y -= 38 * dt
        self.floaters = [f for f in self.floaters if f.life > 0]
        self.shake = max(0.0, self.shake - 30 * dt)
        if self.banners:
            self.banners[0][3] += dt
            if self.banners[0][3] > 3.0:
                self.banners.pop(0)

    def draw(self, surf):
        for p in self.particles:
            r = max(1, int(p.size * (p.life / p.max_life) + 0.5))
            pygame.draw.circle(surf, p.color, (int(p.x), int(p.y)), r)
        for f in self.floaters:
            k = f.life / f.max_life
            alpha = 255 if k > 0.3 else 255 * k / 0.3
            pop = 1.0 + max(0.0, (f.life - f.max_life + 0.15)) * 3   # quick pop-in
            size = int(f.size * pop)
            ui.text_alpha(surf, f.text, (f.x, f.y), size, f.color, alpha)
        if self.banners:
            title, text, color, t = self.banners[0]
            slide = min(1.0, t / 0.3) if t < 2.6 else max(0.0, (3.0 - t) / 0.4)
            y = -80 + slide * 96
            r = pygame.Rect(0, 0, 420, 70)
            r.midtop = (WIDTH // 2, int(y))
            ui.panel(surf, r, PANEL_DARK, 14, color, 3)
            ui.star(surf, r.left + 36, r.centery, 18, color)
            ui.text_outline(surf, title, (r.left + 66, r.top + 9), 22, color)
            ui.text(surf, text, (r.left + 66, r.top + 38), 20, WHITE)
