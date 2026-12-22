"""Opening sequence: a drop falls and splashes, the screen floods with water, the title
bounces in, the family pops up out of the water - then the name card springs up."""
import math

import pygame

import art
import save as savemod
import ui
from settings import WIDTH, HEIGHT, WHITE, MUTED, DIM, PANEL, GOOD, GOLD, WATER_C, WATER_LIGHT

T_IMPACT = 1.0      # drop hits the water
T_RISE = 1.15       # water starts flooding up
T_TITLE = 2.0       # title drops in
T_PANEL = 3.0       # name card appears
SURFACE_Y = 196     # final water line

FAMILY_SPOTS = [(58, "Grandma"), (150, "Dad"), (242, "Bro"), (718, "Plants"), (810, "Mom"), (902, "Sis")]


def ease_out_back(k, s=1.70158):
    k = max(0.0, min(1.0, k)) - 1
    return k * k * ((s + 1) * k + s) + 1


def ease_out_cubic(k):
    k = max(0.0, min(1.0, k))
    return 1 - (1 - k) ** 3


def ease_out_bounce(k):
    k = max(0.0, min(1.0, k))
    n1, d1 = 7.5625, 2.75
    if k < 1 / d1:
        return n1 * k * k
    if k < 2 / d1:
        k -= 1.5 / d1
        return n1 * k * k + 0.75
    if k < 2.5 / d1:
        k -= 2.25 / d1
        return n1 * k * k + 0.9375
    k -= 2.625 / d1
    return n1 * k * k + 0.984375


class IntroScene:
    text_input = True

    def __init__(self, app):
        self.app = app
        self.t = 0.0
        s = app.save
        self.returning = bool(s.get("name_set"))
        self.field = ui.TextField(s["name"] if self.returning else "", 14)
        self.splashed = self.landed = self.panel_shown = False
        self.ignore_until = 0.0
        self.panel_off = 300.0
        self.start_btn = ui.Button((370, 600, 220, 52), "START", self.confirm, GOOD, 30)

        self.bg = pygame.Surface((WIDTH, HEIGHT)).convert()
        for y in range(HEIGHT):
            pygame.draw.line(self.bg, ui.mix((4, 10, 24), (14, 38, 70), y / HEIGHT), (0, y), (WIDTH, y))
        self.rays = pygame.Surface((WIDTH + 120, HEIGHT), pygame.SRCALPHA)
        for i in range(6):
            x0 = 40 + i * 180
            pygame.draw.polygon(self.rays, (140, 200, 255, 12),
                                [(x0, 0), (x0 + 80, 0), (x0 - 120, HEIGHT), (x0 - 240, HEIGHT)])

    # ---------------------------------------------------------------- actions
    def skip(self):
        if self.t < T_PANEL:
            self.t = T_PANEL
            self.splashed = self.landed = True

    def confirm(self):
        s = self.app.save
        name = self.field.text.strip()[:14]
        if name:
            s["name"] = name
        s["name_set"] = True
        self.app.persist()
        if savemod.campaign_score(s) > 0:
            savemod.submit_score(s)
        self.app.audio.play("win")
        try:
            pygame.key.stop_text_input()
        except Exception:
            pass
        import scenes
        self.app.change(scenes.MenuScene(self.app))

    def handle(self, e):
        if self.t < T_PANEL:
            if e.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                self.skip()
                self.ignore_until = self.t + 0.2   # don't type the key that skipped the intro
                return True
            return False
        if self.start_btn.handle(e):
            self.app.audio.play("click")
            return True
        if e.type == pygame.TEXTINPUT and self.t < self.ignore_until:
            return True
        result = self.field.handle(e)
        if result == "submit":
            self.confirm()
        elif result:
            self.app.audio.play("click")
        return bool(result)

    # ---------------------------------------------------------------- update
    def update(self, dt):
        self.t += dt
        t = self.t
        fx, audio = self.app.fx, self.app.audio
        if not self.splashed and t >= T_IMPACT:
            self.splashed = True
            fx.splash(480, 300, WATER_LIGHT, 46)
            fx.splash(480, 300, WHITE, 18)
            fx.add_shake(5)
            audio.play("splash")
        if not self.landed and t >= T_TITLE + 0.5:
            self.landed = True
            fx.sparkle(480, 100, GOLD, 34)
            audio.play("star")
        if not self.panel_shown and t >= T_PANEL:
            self.panel_shown = True
            audio.play("ding")
        k = (t - T_PANEL) / 0.55
        self.panel_off = (1 - ease_out_back(k)) * 300 if t >= T_PANEL else 300
        self.start_btn.rect.topleft = (370, int(356 + self.panel_off))

    # ---------------------------------------------------------------- draw
    def water_y(self):
        k = (self.t - T_RISE) / 1.3
        if k <= 0:
            return HEIGHT + 40
        return HEIGHT + 40 - ease_out_cubic(k) * (HEIGHT + 40 - SURFACE_Y)

    def wave_y(self, x, base, amp, speed, phase):
        t = self.t
        return base + math.sin(x * 0.012 + t * speed + phase) * amp + math.sin(x * 0.031 - t * speed * 0.7) * amp * 0.35

    def draw_water(self, surf, wy):
        t = self.t
        layers = [((16, 58, 112), 13, 0.9, 0.0, -12), ((20, 82, 150), 10, 1.3, 1.8, -2)]
        for col, amp, spd, ph, dy in layers:
            pts = [(0, HEIGHT)] + [(x, self.wave_y(x, wy + dy, amp, spd, ph)) for x in range(0, WIDTH + 20, 20)] + [(WIDTH, HEIGHT)]
            pygame.draw.polygon(surf, col, pts)
            pygame.draw.lines(surf, ui.brighten(col, 35), False, pts[1:-1], 2)

        # family bobbing at the surface (drawn before the front wave so it hides their chins)
        if t > T_PANEL - 0.4:
            for i, (x, who) in enumerate(FAMILY_SPOTS):
                k = (t - (T_PANEL - 0.4 + i * 0.12)) / 0.5
                if k <= 0:
                    continue
                rise = (1 - ease_out_back(k)) * 46
                y = self.wave_y(x, wy + 10, 7, 1.7, 3.1) - 19 + rise + math.sin(t * 2.2 + i) * 3
                art.avatar(surf, who, x, y, 18, 1.0)

        front = (26, 108, 192)
        pts = [(0, HEIGHT)] + [(x, self.wave_y(x, wy + 10, 7, 1.7, 3.1)) for x in range(0, WIDTH + 20, 20)] + [(WIDTH, HEIGHT)]
        pygame.draw.polygon(surf, front, pts)
        pygame.draw.lines(surf, (160, 220, 255), False, pts[1:-1], 3)

        # caustic light streaks, fish and bubbles inside the water
        for i in range(7):
            x = (i * 151 + t * 22) % (WIDTH + 100) - 50
            y = wy + 40 + (i * 53) % 220
            pygame.draw.line(surf, (60, 150, 225), (x, y), (x + 34, y - 6), 2)
        for i in range(5):
            direction = 1 if i % 2 == 0 else -1
            span = WIDTH + 160
            x = ((t * (34 + i * 9) + i * 211) % span) - 80
            if direction < 0:
                x = WIDTH - x
            y = wy + 70 + i * 52 + math.sin(t * 2 + i) * 6
            if y < HEIGHT - 10:
                self.fish(surf, x, y, 14 + (i % 3) * 4, direction)
        area = pygame.Rect(0, int(wy) + 10, WIDTH, max(1, HEIGHT - int(wy) - 10))
        ui.bubbles(surf, t, 14, area, 1.6)

    def fish(self, surf, x, y, s, d):
        body = (18, 74, 140)
        pygame.draw.ellipse(surf, body, (x - s, y - s * 0.45, s * 2, s * 0.9))
        tail = [(x - d * s * 0.9, y), (x - d * s * 1.6, y - s * 0.5), (x - d * s * 1.6, y + s * 0.5)]
        pygame.draw.polygon(surf, body, tail)
        pygame.draw.circle(surf, (120, 200, 255), (int(x + d * s * 0.55), int(y - s * 0.1)), max(1, int(s * 0.12)))

    def draw(self, surf):
        t = self.t
        surf.blit(self.bg, (0, 0))
        surf.blit(self.rays, (int(math.sin(t * 0.3) * 40 - 60), 0))
        ui.bubbles(surf, t * 0.6, 10)

        if t < T_IMPACT:                                   # falling drop with a trail
            k = t / T_IMPACT
            y = -50 + k * k * 350
            for i in range(4, 0, -1):
                ui.drop(surf, 480, y - i * 20, max(4, 22 - i * 4), ui.mix(WATER_C, (8, 20, 40), i * 0.2))
            ui.drop(surf, 480, y, 24, WATER_C, outline=ui.OUTLINE)

        for i in range(4):                                 # ripples from the impact
            rt = t - T_IMPACT - i * 0.16
            if 0 < rt < 1.5:
                rad = 18 + rt * 280
                col = ui.mix((14, 38, 70), WATER_LIGHT, 1 - rt / 1.5)
                rect = pygame.Rect(0, 0, int(rad * 2), int(rad * 0.55))
                rect.center = (480, 300)
                pygame.draw.ellipse(surf, col, rect, 2)

        wy = self.water_y()
        if wy < HEIGHT + 30:
            self.draw_water(surf, wy)

        if t >= T_TITLE:                                   # bouncing title
            k = (t - T_TITLE) / 0.75
            y = -90 + ease_out_bounce(k) * (98 + 90)
            if k >= 1:
                y += math.sin((t - T_TITLE) * 2) * 4
            title = ui.render_gradient("AquaDay", 112, (214, 244, 255), (40, 140, 255))
            ui.drop(surf, 494 - title.get_width() // 2, y + 16, 24, WATER_C, outline=ui.OUTLINE)
            ui.text_gradient(surf, "AquaDay", (510, y), 112, (214, 244, 255), (40, 140, 255))
            if t > T_TITLE + 0.6:
                a = min(255, (t - T_TITLE - 0.6) * 500)
                ui.text_alpha(surf, "One tank. One family. Make every drop count.", (480, 162), 26, WATER_LIGHT, a, bold=False)

        if t >= T_PANEL:
            self.draw_panel(surf)
        else:
            ui.text(surf, "click to skip", (WIDTH - 14, HEIGHT - 12), 16, DIM, "bottomright")

    def draw_panel(self, surf):
        t = self.t
        P = pygame.Rect(290, int(236 + self.panel_off), 380, 208)
        ui.panel(surf, P, PANEL, 18, WATER_LIGHT, 2)
        title = "WELCOME BACK!" if self.returning else "WHAT'S YOUR NAME?"
        ui.text_outline(surf, title, (480, P.y + 26), 30, GOLD, "center")

        box = pygame.Rect(320, P.y + 50, 320, 56)
        pulse = (math.sin(t * 4) + 1) / 2
        g = ui.glow(box.w, box.h, WATER_LIGHT, 12, 10)
        g.set_alpha(int(90 + 120 * pulse))
        surf.blit(g, (box.x - 10, box.y - 10))
        pygame.draw.rect(surf, (8, 16, 30), box, border_radius=12)
        pygame.draw.rect(surf, WATER_C, box, 3, border_radius=12)
        caret_on = int(t * 2.2) % 2 == 0
        if self.field.text:
            r = ui.text_outline(surf, self.field.text, (box.x + 18, box.centery), 34, WHITE, "midleft")
            cx = r.right + 2
        else:
            ui.text(surf, "Type your name...", (box.x + 20, box.centery), 24, DIM, "midleft")
            cx = box.x + 18
        if caret_on:
            pygame.draw.rect(surf, WATER_LIGHT, (cx, box.centery - 15, 3, 30), border_radius=1)

        self.start_btn.draw(surf)
        ui.text(surf, "Press Enter to start  -  your name goes on the leaderboard",
                (480, P.bottom - 16), 16, MUTED, "center")
