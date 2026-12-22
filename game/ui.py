"""Drawing helpers: fonts, cached text, glossy panels/buttons, glows, sky colours and icons.

Everything expensive (gradients, shadows, outlines, glows) is rendered once and cached,
so the browser build stays smooth. No image files are needed - only two fonts:
Lilita One for titles (bold=True) and Varela Round for body text.
"""
import math
import os

import pygame

from settings import (WIDTH, HEIGHT, WHITE, MUTED, DIM, ACCENT, PANEL, PANEL_LIGHT, BG, BG_TOP,
                      WATER_C, WATER_DARK, WATER_LIGHT, GOOD, WARN, BAD, GOLD, METAL, BLACK)

HERE = os.path.dirname(os.path.abspath(__file__))
DISPLAY_FONT_FILES = [os.path.join(HERE, "assets", "LilitaOne-Regular.ttf"),
                      os.path.join("assets", "LilitaOne-Regular.ttf")]
DISPLAY_SCALE = 0.74      # Lilita One is larger than pygame's default font at the same size
BODY_FONT_FILES = [os.path.join(HERE, "assets", "VarelaRound-Regular.ttf"),
                   os.path.join("assets", "VarelaRound-Regular.ttf")]
BODY_SCALE = 0.6          # matches the widths the layouts were designed for
BODY_MIN_PX = 10          # smaller than this gets hard to read
OUTLINE = (8, 14, 28)

_fonts = {}
_text_cache = {}
_paths = {}


# ---------------------------------------------------------------- colour maths
def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return (int(lerp(c1[0], c2[0], t)), int(lerp(c1[1], c2[1], t)), int(lerp(c1[2], c2[2], t)))


def brighten(c, amt=30):
    return (max(0, min(255, c[0] + amt)), max(0, min(255, c[1] + amt)), max(0, min(255, c[2] + amt)))


# ---------------------------------------------------------------- fonts & text
def _find(files):
    key = files[0]
    if key not in _paths:
        _paths[key] = next((p for p in files if os.path.exists(p)), None)
    return _paths[key]


def font(size, bold=False):
    """bold=True: chunky display font. bold=False: rounded body font (synthetic bold for
    weight). Both fall back to pygame's default font if the file is missing."""
    key = (size, bold)
    f = _fonts.get(key)
    if f is None:
        path = _find(DISPLAY_FONT_FILES if bold else BODY_FONT_FILES)
        if path:
            try:
                if bold:
                    f = pygame.font.Font(path, max(8, int(size * DISPLAY_SCALE)))
                else:
                    f = pygame.font.Font(path, max(BODY_MIN_PX, round(size * BODY_SCALE)))
                    f.set_bold(True)
            except Exception:
                f = None
        if f is None:
            f = pygame.font.Font(None, size)
            if bold:
                f.set_bold(True)
        _fonts[key] = f
    return f


def _cache_put(key, img):
    if len(_text_cache) > 900:
        _text_cache.clear()
    _text_cache[key] = img


def render(s, size=22, color=WHITE, bold=False):
    key = (s, size, color, bold)
    img = _text_cache.get(key)
    if img is None:
        img = font(size, bold).render(str(s), True, color)
        _cache_put(key, img)
    return img


def render_outline(s, size, color, bold=True, outline=OUTLINE, px=2):
    """Text with a solid outline and a drop shadow - readable on any background."""
    key = ("o", s, size, color, bold, outline, px)
    img = _text_cache.get(key)
    if img is None:
        f = font(size, bold)
        base = f.render(str(s), True, color)
        edge = f.render(str(s), True, outline)
        w, h = base.get_width() + px * 2, base.get_height() + px * 2 + px
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        img.blit(edge, (px, px * 2))                       # drop shadow
        for dx in (-px, 0, px):
            for dy in (-px, 0, px):
                if dx or dy:
                    img.blit(edge, (px + dx, px + dy))
        img.blit(base, (px, px))
        _cache_put(key, img)
    return img


def render_gradient(s, size, top, bottom, outline=OUTLINE, px=3):
    """Big title text with a vertical colour gradient, outline and shadow."""
    key = ("g", s, size, top, bottom, outline, px)
    img = _text_cache.get(key)
    if img is None:
        f = font(size, True)
        base = f.render(str(s), True, (255, 255, 255))
        grad = pygame.Surface(base.get_size())
        h = base.get_height()
        for y in range(h):
            pygame.draw.line(grad, mix(top, bottom, y / max(1, h - 1)), (0, y), (base.get_width(), y))
        tinted = base.copy()
        tinted.blit(grad, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        edge = f.render(str(s), True, outline)
        w, hh = base.get_width() + px * 2, h + px * 4
        img = pygame.Surface((w, hh), pygame.SRCALPHA)
        img.blit(edge, (px, px * 3))
        for dx in (-px, 0, px):
            for dy in (-px, 0, px):
                if dx or dy:
                    img.blit(edge, (px + dx, px + dy))
        img.blit(tinted, (px, px))
        _cache_put(key, img)
    return img


def _place(surf, img, pos, anchor):
    rect = img.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
    surf.blit(img, rect)
    return rect


def text(surf, s, pos, size=22, color=WHITE, anchor="topleft", bold=False, shadow=False):
    img = render(s, size, color, bold)
    rect = img.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
    if shadow:
        surf.blit(render(s, size, BLACK, bold), rect.move(1, 2))
    surf.blit(img, rect)
    return rect


def text_outline(surf, s, pos, size=22, color=WHITE, anchor="topleft", bold=True, outline=OUTLINE, px=2):
    return _place(surf, render_outline(s, size, color, bold, outline, px), pos, anchor)


def text_gradient(surf, s, pos, size, top, bottom, anchor="center", outline=OUTLINE, px=3):
    return _place(surf, render_gradient(s, size, top, bottom, outline, px), pos, anchor)


def text_alpha(surf, s, pos, size, color, alpha, anchor="center", bold=True, outline=True):
    img = (render_outline(s, size, color, bold) if outline else render(s, size, color, bold)).copy()
    img.set_alpha(max(0, min(255, int(alpha))))
    _place(surf, img, pos, anchor)


def wrap(s, size, width, bold=False):
    f = font(size, bold)
    lines, cur = [], ""
    for word in s.split():
        trial = (cur + " " + word).strip()
        if f.size(trial)[0] <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_block(surf, s, x, y, width, size=20, color=WHITE, line_gap=4, bold=False):
    for line in wrap(s, size, width, bold):
        r = text(surf, line, (x, y), size, color, bold=bold)
        y += r.height + line_gap
    return y


# ---------------------------------------------------------------- cached shapes
_shape_cache = {}


def _cached(key, maker):
    img = _shape_cache.get(key)
    if img is None:
        if len(_shape_cache) > 400:
            _shape_cache.clear()
        img = maker()
        _shape_cache[key] = img
    return img


def rounded_mask(w, h, r):
    def make():
        m = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(m, (255, 255, 255, 255), (0, 0, w, h), border_radius=r)
        return m
    return _cached(("mask", w, h, r), make)


def vgradient(w, h, top, bottom):
    def make():
        g = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            pygame.draw.line(g, mix(top, bottom, y / max(1, h - 1)), (0, y), (w, y))
        return g
    return _cached(("vg", w, h, top, bottom), make)


def rounded_gradient(w, h, top, bottom, r):
    def make():
        g = vgradient(w, h, top, bottom).copy()
        g.blit(rounded_mask(w, h, r), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return g
    return _cached(("rg", w, h, top, bottom, r), make)


SHADOW_PAD = 8


def _make_panel(w, h, color, radius, border, width, shadow):
    pad = SHADOW_PAD if shadow else 0
    img = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
    if shadow:
        for g, a in ((7, 16), (5, 26), (3, 40)):
            pygame.draw.rect(img, (0, 0, 0, a), (pad - g, pad - g + 5, w + 2 * g, h + 2 * g), border_radius=radius + g)
    img.blit(rounded_gradient(w, h, brighten(color, 14), mix(color, BLACK, 0.2), radius), (pad, pad))
    pygame.draw.rect(img, (255, 255, 255, 30), (pad + 1, pad + 1, w - 2, h - 2), 1, border_radius=radius)
    if border:
        pygame.draw.rect(img, border, (pad, pad, w, h), width, border_radius=radius)
    return img


def panel(surf, rect, color=PANEL, radius=12, border=None, width=2, shadow=True):
    """Rounded gradient card with a soft drop shadow (cached per size/colour)."""
    rect = pygame.Rect(rect)
    img = _cached(("panel", rect.w, rect.h, color, radius, border, width, shadow),
                  lambda: _make_panel(rect.w, rect.h, color, radius, border, width, shadow))
    pad = SHADOW_PAD if shadow else 0
    surf.blit(img, (rect.x - pad, rect.y - pad))


def glow(w, h, color, radius=14, spread=10):
    """A soft coloured halo around a w x h rounded rect. Blit at (x - spread, y - spread)."""
    def make():
        img = pygame.Surface((w + 2 * spread, h + 2 * spread), pygame.SRCALPHA)
        for i in range(spread, 0, -1):
            a = int(150 * (1 - i / (spread + 1)) ** 2)
            pygame.draw.rect(img, (color[0], color[1], color[2], a),
                             (spread - i, spread - i, w + 2 * i, h + 2 * i), 2, border_radius=radius + i)
        return img
    return _cached(("glow", w, h, color, radius, spread), make)


def soft_shadow(surf, cx, cy, w, h, alpha=70):
    def make():
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        for i in range(4):
            k = 1 - i / 4
            pygame.draw.ellipse(img, (0, 0, 0, int(alpha * (i + 1) / 4)),
                                (w * (1 - k) / 2, h * (1 - k) / 2, w * k, h * k))
        return img
    img = _cached(("shadow", w, h, alpha), make)
    surf.blit(img, (int(cx - w / 2), int(cy - h / 2)))


def tint(w, h, color, radius=12):
    """Solid rounded overlay; call .set_alpha() before blitting."""
    def make():
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(img, (color[0], color[1], color[2], 255), (0, 0, w, h), border_radius=radius)
        return img
    return _cached(("tint", w, h, color, radius), make)


# ---------------------------------------------------------------- background
_gradient = None


def _bubble(r):
    def make():
        img = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        c = (r + 1, r + 1)
        pygame.draw.circle(img, (180, 220, 255, 16), c, r)
        pygame.draw.circle(img, (200, 235, 255, 70), c, r, 1)
        pygame.draw.circle(img, (255, 255, 255, 110), (int(r * 0.6) + 1, int(r * 0.6) + 1), max(1, r // 4))
        return img
    return _cached(("bubble", r), make)


def bubbles(surf, t, n=16, area=None, speed=1.0):
    area = pygame.Rect(area or (0, 0, WIDTH, HEIGHT))
    for i in range(n):
        r = 3 + (i * 7) % 10
        x = area.x + (i * 137.5) % area.w + math.sin(t * 0.8 + i) * 8
        y = area.bottom + 20 - ((t * (12 + (i % 5) * 7) * speed + i * 71) % (area.h + 40))
        surf.blit(_bubble(r), (int(x - r), int(y - r)))


def background(surf, t, waves=True, bubbles_on=True):
    global _gradient
    if _gradient is None:
        _gradient = pygame.Surface((WIDTH, HEIGHT)).convert()
        for y in range(HEIGHT):
            pygame.draw.line(_gradient, mix(BG_TOP, BG, y / HEIGHT), (0, y), (WIDTH, y))
        # faint diagonal light rays
        rays = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for i in range(5):
            x0 = 120 + i * 190
            pygame.draw.polygon(rays, (120, 190, 255, 9), [(x0, 0), (x0 + 70, 0), (x0 - 160, HEIGHT), (x0 - 260, HEIGHT)])
        _gradient.blit(rays, (0, 0))
    surf.blit(_gradient, (0, 0))
    if bubbles_on:
        bubbles(surf, t)
    if waves:
        draw_waves(surf, t, HEIGHT - 70, (20, 60, 104), 14, 0.9, 0)
        draw_waves(surf, t, HEIGHT - 45, (24, 84, 140), 10, 1.3, 2.0)


def draw_waves(surf, t, base_y, color, amp, speed, phase):
    pts = [(0, HEIGHT)]
    for x in range(0, WIDTH + 24, 24):
        y = base_y + math.sin(x * 0.012 + t * speed + phase) * amp + math.sin(x * 0.03 + t * speed * 1.7) * amp * 0.3
        pts.append((x, y))
    pts.append((WIDTH, HEIGHT))
    pygame.draw.polygon(surf, color, pts)
    pygame.draw.lines(surf, brighten(color, 40), False, pts[1:-1], 2)


_vignettes = {}


def vignette(surf):
    """Darken the edges of `surf` (cached per surface size)."""
    size = surf.get_size()
    img = _vignettes.get(size)
    if img is None:
        small = pygame.Surface((64, 36), pygame.SRCALPHA)
        for y in range(36):
            for x in range(64):
                dx, dy = (x - 31.5) / 32, (y - 17.5) / 18
                d = math.sqrt(dx * dx + dy * dy)
                a = max(0.0, min(1.0, (d - 0.7) / 0.6))
                small.set_at((x, y), (0, 0, 10, int(140 * a * a)))
        img = pygame.transform.smoothscale(small, size)
        _vignettes[size] = img
    surf.blit(img, (0, 0))


# ---------------------------------------------------------------- day / night
SKY_KEYS = [
    (6.0, (255, 150, 110), (255, 212, 168)),
    (7.6, (110, 178, 240), (196, 228, 255)),
    (16.5, (96, 168, 236), (182, 222, 252)),
    (18.0, (248, 136, 88), (255, 198, 140)),
    (19.3, (98, 72, 140), (214, 122, 122)),
    (20.5, (28, 34, 74), (56, 62, 112)),
    (22.0, (12, 16, 42), (30, 36, 78)),
]


def sky_colors(hour):
    if hour <= SKY_KEYS[0][0]:
        return SKY_KEYS[0][1], SKY_KEYS[0][2]
    for (h0, t0, b0), (h1, t1, b1) in zip(SKY_KEYS, SKY_KEYS[1:]):
        if h0 <= hour <= h1:
            k = (hour - h0) / (h1 - h0)
            return mix(t0, t1, k), mix(b0, b1, k)
    return SKY_KEYS[-1][1], SKY_KEYS[-1][2]


def night_amount(hour):
    """0 during the day, rising to 1 at 22:00."""
    return max(0.0, min(1.0, (hour - 18.6) / 2.6))


# ---------------------------------------------------------------- button
def _button_img(w, h, col, enabled):
    def make():
        img = pygame.Surface((w, h + 6), pygame.SRCALPHA)
        pygame.draw.rect(img, (0, 0, 0, 80), (2, 6, w - 4, h), border_radius=14)
        pygame.draw.rect(img, mix(col, BLACK, 0.45), (0, 4, w, h), border_radius=14)
        img.blit(rounded_gradient(w, h, brighten(col, 34), mix(col, BLACK, 0.12), 14), (0, 0))
        gloss = pygame.Surface((w - 10, max(4, h // 2 - 4)), pygame.SRCALPHA)
        pygame.draw.rect(gloss, (255, 255, 255, 46 if enabled else 16), gloss.get_rect(), border_radius=10)
        img.blit(gloss, (5, 3))
        pygame.draw.rect(img, (*brighten(col, 60), 160), (0, 0, w, h), 2, border_radius=14)
        return img
    return _cached(("btn", w, h, col, enabled), make)


class Button:
    def __init__(self, rect, label, action, color=ACCENT, size=26, enabled=True, sub=None, text_color=WHITE):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action
        self.color = color
        self.size = size
        self.enabled = enabled
        self.sub = sub
        self.text_color = text_color

    def handle(self, e):
        if (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.enabled
                and self.rect.collidepoint(e.pos)):
            self.action()
            return True
        return False

    def draw(self, surf):
        hover = self.enabled and self.rect.collidepoint(pygame.mouse.get_pos())
        col = self.color if self.enabled else (70, 82, 98)
        if hover:
            col = brighten(col, 16)
        r = self.rect.move(0, -2) if hover else self.rect
        surf.blit(_button_img(r.w, r.h, col, self.enabled), r.topleft)
        tc = self.text_color if self.enabled else (150, 160, 175)
        edge = mix(col, BLACK, 0.6)
        if self.sub:
            text_outline(surf, self.label, (r.centerx, r.centery - 8), self.size, tc, "center", outline=edge)
            text(surf, self.sub, (r.centerx, r.centery + 15), 18, tc, "center")
        else:
            text_outline(surf, self.label, (r.centerx, r.centery), self.size, tc, "center", outline=edge)


# ---------------------------------------------------------------- shapes
def drop(surf, cx, cy, r, color, outline=None):
    """A water drop: a circle with a triangle on top."""
    if outline:
        pygame.draw.circle(surf, outline, (int(cx), int(cy)), int(r) + 1)
        pygame.draw.polygon(surf, outline, [(cx - r - 1, cy - r * 0.3), (cx, cy - r * 2.3), (cx + r + 1, cy - r * 0.3)])
    pygame.draw.circle(surf, color, (int(cx), int(cy)), int(r))
    pts = [(cx - r * 0.92, cy - r * 0.35), (cx, cy - r * 2.1), (cx + r * 0.92, cy - r * 0.35)]
    pygame.draw.polygon(surf, color, pts)
    pygame.draw.circle(surf, brighten(color, 60), (int(cx - r * 0.35), int(cy - r * 0.2)), max(1, int(r * 0.25)))


def _star_pts(cx, cy, r):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    return pts


def star(surf, cx, cy, r, color, filled=True):
    if not filled:
        pygame.draw.polygon(surf, color, _star_pts(cx, cy, r), 2)
        return
    if r >= 7:
        pygame.draw.polygon(surf, mix(color, BLACK, 0.6), _star_pts(cx, cy + max(1, r * 0.1), r * 1.16))
    pygame.draw.polygon(surf, color, _star_pts(cx, cy, r))
    if r >= 10:
        pygame.draw.polygon(surf, brighten(color, 45), _star_pts(cx - r * 0.06, cy - r * 0.1, r * 0.5))


def face(surf, cx, cy, r, happiness):
    h = happiness / 100.0
    col = mix(BAD, WARN, h * 2) if h < 0.5 else mix(WARN, GOOD, (h - 0.5) * 2)
    pygame.draw.circle(surf, col, (int(cx), int(cy)), int(r))
    pygame.draw.circle(surf, mix(col, BLACK, 0.4), (int(cx), int(cy)), int(r), 2)
    ey = cy - r * 0.2
    pygame.draw.circle(surf, (30, 30, 40), (int(cx - r * 0.35), int(ey)), max(2, int(r * 0.12)))
    pygame.draw.circle(surf, (30, 30, 40), (int(cx + r * 0.35), int(ey)), max(2, int(r * 0.12)))
    mw = r * 0.9
    if h > 0.6:
        rect = pygame.Rect(0, 0, mw, r * 0.7)
        rect.center = (cx, cy + r * 0.1)
        pygame.draw.arc(surf, (30, 30, 40), rect, math.pi * 1.1, math.pi * 1.9, 3)
    elif h > 0.3:
        pygame.draw.line(surf, (30, 30, 40), (cx - mw * 0.35, cy + r * 0.4), (cx + mw * 0.35, cy + r * 0.4), 3)
    else:
        rect = pygame.Rect(0, 0, mw, r * 0.6)
        rect.center = (cx, cy + r * 0.65)
        pygame.draw.arc(surf, (30, 30, 40), rect, math.pi * 0.1, math.pi * 0.9, 3)


def bucket(surf, cx, cy, s, water_color=None, highlight=False):
    """Metal bucket seen slightly from above; shows its water surface when full."""
    top_w, bot_w, h = s * 0.92, s * 0.64, s * 0.78
    top = cy - h / 2
    bot = cy + h / 2
    handle = pygame.Rect(0, 0, top_w * 0.84, s * 0.72)
    handle.center = (cx, top)
    pygame.draw.arc(surf, METAL, handle, 0, math.pi, 2)
    body = [(cx - top_w / 2, top), (cx + top_w / 2, top), (cx + bot_w / 2, bot), (cx - bot_w / 2, bot)]
    pygame.draw.polygon(surf, (92, 114, 138), body)
    shine = [(cx - top_w / 2 + 3, top), (cx - top_w / 2 + top_w * 0.3, top),
             (cx - bot_w / 2 + bot_w * 0.3, bot), (cx - bot_w / 2 + 3, bot)]
    pygame.draw.polygon(surf, (128, 152, 176), shine)
    for k in (0.38, 0.72):
        y = top + h * k
        wk = top_w - (top_w - bot_w) * k
        pygame.draw.line(surf, (70, 88, 108), (cx - wk / 2 + 1, y), (cx + wk / 2 - 1, y), 2)
    rim = pygame.Rect(0, 0, top_w, max(4, s * 0.2))
    rim.center = (cx, top)
    pygame.draw.ellipse(surf, (48, 62, 80), rim)
    if water_color:
        wr = rim.inflate(-4, -2)
        pygame.draw.ellipse(surf, water_color, wr)
        pygame.draw.line(surf, brighten(water_color, 50), (wr.x + wr.w * 0.25, wr.centery), (wr.x + wr.w * 0.55, wr.centery), 2)
    pygame.draw.ellipse(surf, WHITE if highlight else (170, 186, 204), rim, 2)
    pygame.draw.polygon(surf, WHITE if highlight else (54, 68, 86), body, 2)


# ---------------------------------------------------------------- station icons
def station_icon(surf, kind, cx, cy, s, t, active=False, extra=False):
    """Simple hand-drawn appliance icons. `extra` = AC ready / rain etc."""
    if kind == "shower":
        pygame.draw.line(surf, METAL, (cx - s * 0.45, cy - s * 0.55), (cx + s * 0.05, cy - s * 0.55), 4)
        pygame.draw.line(surf, METAL, (cx + s * 0.05, cy - s * 0.55), (cx + s * 0.05, cy - s * 0.38), 4)
        pygame.draw.ellipse(surf, METAL, (cx - s * 0.22, cy - s * 0.42, s * 0.54, s * 0.16))
        if active:
            for i in range(5):
                x = cx - s * 0.14 + i * s * 0.095
                y = cy - s * 0.25 + ((t * 70 + i * 17) % (s * 0.7))
                pygame.draw.line(surf, WATER_LIGHT, (x, y), (x, y + 6), 2)
        pygame.draw.ellipse(surf, (220, 230, 240), (cx - s * 0.4, cy + s * 0.38, s * 0.8, s * 0.16), 2)
    elif kind == "toilet":
        pygame.draw.rect(surf, (225, 232, 240), (cx - s * 0.32, cy - s * 0.55, s * 0.5, s * 0.36), border_radius=4)
        pygame.draw.ellipse(surf, (235, 240, 246), (cx - s * 0.42, cy - s * 0.15, s * 0.78, s * 0.34))
        pygame.draw.ellipse(surf, (120, 170, 210), (cx - s * 0.32, cy - s * 0.1, s * 0.58, s * 0.22))
        pygame.draw.rect(surf, (225, 232, 240), (cx - s * 0.2, cy + s * 0.18, s * 0.34, s * 0.32), border_radius=4)
        pygame.draw.circle(surf, METAL, (int(cx + s * 0.08), int(cy - s * 0.44)), 3)
    elif kind == "washer":
        r = pygame.Rect(0, 0, s * 0.9, s * 0.95)
        r.center = (cx, cy)
        pygame.draw.rect(surf, (225, 232, 240), r, border_radius=8)
        pygame.draw.line(surf, (160, 170, 185), (r.left, r.top + s * 0.18), (r.right, r.top + s * 0.18), 2)
        pygame.draw.circle(surf, (60, 70, 90), (int(cx), int(cy + s * 0.07)), int(s * 0.3))
        pygame.draw.circle(surf, (120, 190, 240) if active else (90, 120, 150), (int(cx), int(cy + s * 0.07)), int(s * 0.23))
        if active:
            a = t * 8
            pygame.draw.line(surf, WHITE, (cx, cy + s * 0.07),
                             (cx + math.cos(a) * s * 0.2, cy + s * 0.07 + math.sin(a) * s * 0.2), 2)
        pygame.draw.circle(surf, GOOD if active else DIM, (int(r.right - s * 0.14), int(r.top + s * 0.09)), 3)
    elif kind == "rice":
        pygame.draw.rect(surf, (170, 180, 195), (cx - s * 0.42, cy - s * 0.15, s * 0.84, s * 0.55), border_radius=8)
        pygame.draw.ellipse(surf, (240, 236, 222), (cx - s * 0.38, cy - s * 0.25, s * 0.76, s * 0.2))
        for i in range(6):
            pygame.draw.circle(surf, (255, 255, 250), (int(cx - s * 0.25 + i * s * 0.1), int(cy - s * 0.16 + (i % 2) * 3)), 2)
        pygame.draw.line(surf, (140, 150, 165), (cx - s * 0.55, cy - s * 0.05), (cx - s * 0.42, cy - s * 0.05), 4)
        pygame.draw.line(surf, (140, 150, 165), (cx + s * 0.42, cy - s * 0.05), (cx + s * 0.55, cy - s * 0.05), 4)
    elif kind == "stove":
        pygame.draw.rect(surf, (60, 64, 76), (cx - s * 0.5, cy - s * 0.1, s, s * 0.5), border_radius=6)
        for dx in (-0.25, 0.25):
            pygame.draw.circle(surf, (30, 32, 40), (int(cx + dx * s), int(cy + s * 0.1)), int(s * 0.16))
            if active:
                for k in range(3):
                    fx = cx + dx * s + (k - 1) * s * 0.07
                    fh = s * (0.15 + 0.07 * math.sin(t * 12 + k * 2 + dx * 10))
                    pygame.draw.polygon(surf, ACCENT, [(fx - 4, cy + s * 0.02), (fx + 4, cy + s * 0.02), (fx, cy + s * 0.02 - fh)])
        pygame.draw.rect(surf, (150, 155, 170), (cx - s * 0.32, cy - s * 0.5, s * 0.36, s * 0.3), border_radius=4)
    elif kind == "sink":
        pts = [(cx - s * 0.5, cy), (cx + s * 0.5, cy), (cx + s * 0.35, cy + s * 0.4), (cx - s * 0.35, cy + s * 0.4)]
        pygame.draw.polygon(surf, (200, 210, 222), pts)
        pygame.draw.line(surf, METAL, (cx + s * 0.1, cy), (cx + s * 0.1, cy - s * 0.45), 4)
        pygame.draw.line(surf, METAL, (cx + s * 0.1, cy - s * 0.45), (cx - s * 0.12, cy - s * 0.45), 4)
        pygame.draw.line(surf, METAL, (cx - s * 0.12, cy - s * 0.45), (cx - s * 0.12, cy - s * 0.32), 4)
        for i in range(3):
            pygame.draw.ellipse(surf, (240, 240, 245), (cx - s * 0.3 + i * s * 0.12, cy + s * 0.02 - i * 3, s * 0.26, s * 0.1))
        if active:
            y = cy - s * 0.3 + ((t * 60) % (s * 0.3))
            pygame.draw.line(surf, WATER_LIGHT, (cx - s * 0.12, cy - s * 0.3), (cx - s * 0.12, y), 3)
    elif kind == "mop":
        for i in range(4):
            pygame.draw.line(surf, (110, 96, 130), (cx - s * 0.55 + i * s * 0.3, cy + s * 0.42), (cx - s * 0.45 + i * s * 0.3, cy + s * 0.55), 1)
        pygame.draw.line(surf, (190, 150, 100), (cx + s * 0.3, cy - s * 0.55), (cx - s * 0.05, cy + s * 0.3), 4)
        pygame.draw.rect(surf, (230, 230, 210), (cx - s * 0.3, cy + s * 0.25, s * 0.5, s * 0.16), border_radius=4)
        if active:
            pygame.draw.ellipse(surf, (120, 100, 70), (cx - s * 0.55, cy + s * 0.32, s * 0.4, s * 0.14))
    elif kind == "ac":
        r = pygame.Rect(0, 0, s * 1.1, s * 0.42)
        r.center = (cx, cy - s * 0.25)
        pygame.draw.rect(surf, (225, 232, 240), r, border_radius=8)
        for i in range(3):
            pygame.draw.line(surf, (150, 160, 175), (r.left + 8, r.top + 9 + i * 7), (r.right - 8, r.top + 9 + i * 7), 1)
        pygame.draw.circle(surf, GOOD if extra else DIM, (int(r.right - 9), int(r.top + 7)), 3)
        if extra:
            yy = cy + ((t * 40) % (s * 0.45))
            drop(surf, cx, yy, 4, WATER_LIGHT)
            bucket(surf, cx, cy + s * 0.45, s * 0.35, WATER_LIGHT)
        else:
            bucket(surf, cx, cy + s * 0.45, s * 0.35, None)
    elif kind == "garden":
        if extra:  # rain
            for i in range(8):
                x = cx - s * 0.6 + ((i * 23 + t * 30) % (s * 1.2))
                y = cy - s * 0.6 + ((i * 37 + t * 160) % (s * 1.1))
                pygame.draw.line(surf, WATER_LIGHT, (x, y), (x - 2, y + 7), 1)
        sway = math.sin(t * 2) * 3
        stem_top = (cx + sway, cy - s * 0.25)
        pygame.draw.line(surf, (70, 160, 80), (cx, cy + s * 0.1), stem_top, 3)
        pygame.draw.ellipse(surf, (80, 190, 90), (cx - s * 0.38 + sway, cy - s * 0.25, s * 0.36, s * 0.18))
        pygame.draw.ellipse(surf, (80, 190, 90), (cx + s * 0.02 + sway, cy - s * 0.38, s * 0.36, s * 0.18))
        pygame.draw.circle(surf, (255, 120, 150) if not active else (200, 150, 120), (int(stem_top[0]), int(stem_top[1] - 6)), 7)
        pygame.draw.circle(surf, GOLD, (int(stem_top[0]), int(stem_top[1] - 6)), 3)
        pts = [(cx - s * 0.3, cy + s * 0.1), (cx + s * 0.3, cy + s * 0.1), (cx + s * 0.22, cy + s * 0.5), (cx - s * 0.22, cy + s * 0.5)]
        pygame.draw.polygon(surf, (170, 100, 60), pts)
        pygame.draw.rect(surf, (190, 115, 70), (cx - s * 0.34, cy + s * 0.06, s * 0.68, s * 0.1), border_radius=3)


# ---------------------------------------------------------------- text input
class TextField:
    """Keyboard text entry that works on desktop and in the browser.
    Some platforms send both KEYDOWN.unicode and TEXTINPUT for one key - this de-duplicates."""

    def __init__(self, text="", max_len=14):
        self.text = text
        self.max_len = max_len
        self.last_kd = None
        try:
            pygame.key.start_text_input()
        except Exception:
            pass

    def handle(self, e):
        """Returns "submit" on Enter, True if the event was used, else False."""
        if e.type == pygame.KEYDOWN:
            self.last_kd = None
            if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                return "submit"
            if e.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
                return True
            ch = getattr(e, "unicode", "")
            if ch and ch.isprintable() and len(self.text) < self.max_len:
                self.text += ch
                self.last_kd = ch
                return True
            return False
        if e.type == pygame.TEXTINPUT:
            if self.last_kd is not None and e.text == self.last_kd:
                self.last_kd = None
                return True
            self.text = (self.text + "".join(c for c in e.text if c.isprintable()))[:self.max_len]
            return True
        return False
