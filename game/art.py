"""Illustrations drawn in code: room interiors, family avatars, sky, tank, weather, menu scene.
Static art is rendered once and cached; only small animated parts are drawn every frame."""
import math
import random

import pygame

import menuhouse
import ui
from settings import WHITE, BLACK, WATER_C, WATER_DARK, WATER_LIGHT, METAL, BAD, GOLD, GOOD

_cache = {}


def _get(key, maker):
    img = _cache.get(key)
    if img is None:
        img = maker()
        _cache[key] = img
    return img


# =====================================================================
# Room interiors (one cached surface per station tile)
# =====================================================================
def _checker(img, rect, size, c1, c2):
    x0, y0, w, h = rect
    for j, y in enumerate(range(y0, y0 + h, size)):
        for i, x in enumerate(range(x0, x0 + w, size)):
            pygame.draw.rect(img, c1 if (i + j) % 2 == 0 else c2, (x, y, size, size))


def _tiles(img, rect, size, fill, grout):
    x0, y0, w, h = rect
    pygame.draw.rect(img, fill, rect)
    for x in range(x0, x0 + w + 1, size):
        pygame.draw.line(img, grout, (x, y0), (x, y0 + h))
    for y in range(y0, y0 + h + 1, size):
        pygame.draw.line(img, grout, (x0, y), (x0 + w, y))


def _planks(img, rect, base, line, rng):
    x0, y0, w, h = rect
    pygame.draw.rect(img, base, rect)
    for k, y in enumerate(range(y0, y0 + h, 8)):
        pygame.draw.line(img, line, (x0, y), (x0 + w, y))
        off = (k * 37) % 60
        for x in range(x0 + off, x0 + w, 60):
            pygame.draw.line(img, line, (x, y), (x, y + 8))
        for _ in range(3):
            gx = rng.randint(x0, x0 + w)
            pygame.draw.line(img, ui.brighten(base, 10), (gx, y + 3), (gx + rng.randint(6, 16), y + 3))


def _bathroom(img, w, h, key, rng):
    fy = h - 30
    _tiles(img, (0, 0, w, fy), 16, (60, 112, 148), (78, 132, 168))
    for y in range(0, fy, 16):          # subtle tile shine
        for x in range(0, w, 16):
            pygame.draw.line(img, (74, 128, 164), (x + 3, y + 3), (x + 7, y + 3))
    _checker(img, (0, fy, w, h - fy), 13, (44, 76, 104), (52, 88, 118))
    pygame.draw.line(img, (32, 56, 80), (0, fy), (w, fy), 3)
    if key == "shower":
        pygame.draw.line(img, METAL, (2, 36), (24, 36), 3)
        for i in range(5):
            x = 3 + i * 4
            pygame.draw.line(img, (206, 228, 240) if i % 2 else (180, 210, 228), (x, 38), (x + (i % 2), fy - 2), 4)
    else:
        mirror = pygame.Rect(w - 44, 38, 30, 22)
        pygame.draw.rect(img, (190, 220, 236), mirror, border_radius=8)
        pygame.draw.rect(img, (150, 170, 190), mirror, 2, border_radius=8)
        pygame.draw.line(img, (230, 244, 252), (mirror.x + 6, mirror.y + 14), (mirror.x + 14, mirror.y + 5), 2)


def _laundry(img, w, h, key, rng):
    fy = h - 30
    pygame.draw.rect(img, (76, 78, 132), (0, 0, w, fy))
    for x in range(0, w, 24):
        pygame.draw.rect(img, (82, 84, 140), (x, 0, 12, fy))
    _checker(img, (0, fy, w, h - fy), 13, (58, 60, 90), (66, 68, 100))
    pygame.draw.line(img, (44, 44, 70), (0, fy), (w, fy), 3)
    pygame.draw.rect(img, (120, 92, 70), (w - 62, 40, 52, 5))          # shelf
    for i, c in enumerate(((90, 180, 230), (240, 140, 160), (250, 210, 90))):
        pygame.draw.rect(img, c, (w - 58 + i * 16, 28, 11, 12), border_radius=3)


def _kitchen(img, w, h, key, rng):
    cy = h - 34
    pygame.draw.rect(img, (112, 84, 64), (0, 0, w, cy))
    _tiles(img, (0, 34, w, cy - 34), 12, (130, 100, 76), (104, 78, 58))
    pygame.draw.rect(img, (86, 60, 44), (0, cy, w, h - cy))                 # cabinets
    for x in (w // 3, 2 * w // 3):
        pygame.draw.line(img, (66, 46, 32), (x, cy + 6), (x, h))
    for x in (w // 6, w // 2, 5 * w // 6):
        pygame.draw.circle(img, (210, 178, 120), (x, cy + 14), 2)
    pygame.draw.rect(img, (170, 130, 90), (0, cy - 4, w, 8))                # counter top
    pygame.draw.line(img, (204, 164, 118), (0, cy - 4), (w, cy - 4), 2)


def _living(img, w, h, key, rng):
    fy = h - 30
    pygame.draw.rect(img, (88, 72, 118), (0, 0, w, fy))
    for y in range(8, fy, 16):
        for x in range(8 + (y // 16 % 2) * 8, w, 16):
            pygame.draw.polygon(img, (98, 82, 130), [(x, y - 3), (x + 3, y), (x, y + 3), (x - 3, y)])
    _planks(img, (0, fy, w, h - fy), (114, 82, 60), (96, 68, 48), rng)
    pygame.draw.rect(img, (70, 52, 40), (0, fy - 3, w, 5))
    if key == "mop":
        rug = pygame.Rect(8, fy + 6, 92, h - fy - 10)
        pygame.draw.rect(img, (150, 66, 76), rug, border_radius=8)
        pygame.draw.rect(img, (186, 104, 104), rug.inflate(-8, -6), 2, border_radius=6)


def _garden_overlay(img, w, h, key, rng):
    # sky stays transparent (drawn live with the time of day)
    pts = [(0, 76)]
    for x in range(0, w + 8, 8):
        pts.append((x, 66 + math.sin(x * 0.05) * 5))
    pts += [(w, 76), (w, h), (0, h)]
    pygame.draw.polygon(img, (66, 128, 82), pts)
    for i, x in enumerate(range(4, w, 15)):                              # fence
        pygame.draw.polygon(img, (222, 200, 160), [(x, 94), (x, 62), (x + 5, 56), (x + 10, 62), (x + 10, 94)])
        pygame.draw.line(img, (190, 168, 128), (x + 10, 62), (x + 10, 94), 1)
    pygame.draw.rect(img, (206, 182, 140), (0, 68, w, 4))
    pygame.draw.rect(img, (206, 182, 140), (0, 84, w, 4))
    for y in range(90, h):                                                # lawn
        pygame.draw.line(img, ui.mix((84, 168, 76), (52, 120, 56), (y - 90) / (h - 90)), (0, y), (w, y))
    for _ in range(70):
        x = rng.randint(0, w)
        y = rng.randint(92, h - 2)
        pygame.draw.line(img, (110, 196, 96), (x, y), (x + rng.randint(-2, 2), y - rng.randint(3, 6)))
    for _ in range(6):
        x, y = rng.randint(100, w - 6), rng.randint(96, h - 20)
        pygame.draw.circle(img, rng.choice([(255, 220, 90), (255, 150, 180), (255, 255, 255)]), (x, y), 2)


ROOM_PAINTERS = {"Bathroom": _bathroom, "Laundry": _laundry, "Kitchen": _kitchen,
                 "Living room": _living, "Garden": _garden_overlay}


def room_background(key, room, w, h):
    def make():
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        ROOM_PAINTERS[room](img, w, h, key, random.Random(sum(map(ord, key))))
        img.blit(ui.rounded_mask(w, h, 12), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        pygame.draw.rect(img, (255, 255, 255, 28), (0, 0, w, h), 1, border_radius=12)
        return img
    return _get(("room", key, w, h), make)


def garden_sky(surf, rect, hour, t, rain=False):
    top, bot = ui.sky_colors(hour)
    if rain:
        top, bot = ui.mix(top, (70, 80, 96), 0.75), ui.mix(bot, (110, 120, 136), 0.7)
    sky = pygame.Rect(rect.x, rect.y, rect.w, 80)
    for i in range(0, 80, 5):
        pygame.draw.rect(surf, ui.mix(top, bot, i / 80), (sky.x, sky.y + i, sky.w, 5),
                         border_top_left_radius=12 if i == 0 else 0, border_top_right_radius=12 if i == 0 else 0)
    old = surf.get_clip()
    surf.set_clip(sky)
    frac = (hour - 6) / 13.0
    if not rain and frac <= 1.0:
        sx = rect.x + 16 + frac * (rect.w - 32)
        sy = rect.y + 58 - math.sin(frac * math.pi) * 30
        pygame.draw.circle(surf, (255, 236, 150), (int(sx), int(sy)), 11)
        pygame.draw.circle(surf, (255, 214, 90), (int(sx), int(sy)), 8)
    elif not rain:
        mx, my = rect.x + rect.w - 30, rect.y + 44
        pygame.draw.circle(surf, (236, 236, 214), (mx, my), 9)
        pygame.draw.circle(surf, top, (mx + 4, my - 3), 8)
        for i in range(5):
            pygame.draw.circle(surf, (230, 230, 255), (rect.x + 20 + i * 31, rect.y + 40 + (i * 13) % 20), 1)
    cloud = (236, 242, 250) if not rain else (150, 158, 172)
    for i in range(2 if not rain else 4):
        cx = rect.x - 30 + ((t * 7 + i * 97) % (rect.w + 60))
        cy = rect.y + 42 + i * 9
        for dx, dy, r in ((0, 0, 9), (10, -4, 11), (22, 0, 8)):
            pygame.draw.circle(surf, cloud, (int(cx + dx), int(cy + dy)), r)
    surf.set_clip(old)


# =====================================================================
# Family avatars
# =====================================================================
LOOKS = {
    "Mom": {"skin": (240, 194, 152), "hair": (78, 44, 30), "style": "long"},
    "Dad": {"skin": (212, 158, 118), "hair": (40, 30, 26), "style": "short", "mustache": True},
    "Sis": {"skin": (236, 186, 148), "hair": (130, 66, 34), "style": "pigtails"},
    "Bro": {"skin": (198, 146, 108), "hair": (28, 24, 22), "style": "spiky"},
    "Grandma": {"skin": (232, 192, 162), "hair": (222, 222, 230), "style": "bun", "glasses": True},
}


def _arc_poly(cx, cy, r, a0, a1, n=12):
    return [(cx + math.cos(a0 + (a1 - a0) * i / n) * r, cy + math.sin(a0 + (a1 - a0) * i / n) * r) for i in range(n + 1)]


def avatar(surf, who, cx, cy, r, mood=1.0):
    """Cartoon head. mood: 1 = happy, 0.5 = worried, 0 = angry."""
    ink = (36, 30, 34)
    if who == "Plants":
        col = ui.mix((176, 140, 70), (96, 190, 96), mood)
        pygame.draw.ellipse(surf, ui.mix(col, BLACK, 0.2), (cx - r * 0.2, cy - r * 1.6, r * 0.9, r * 0.7))
        pygame.draw.ellipse(surf, col, (cx - r * 0.9, cy - r * 1.5, r * 0.9, r * 0.7))
        pygame.draw.circle(surf, col, (int(cx), int(cy)), int(r))
        pygame.draw.circle(surf, ui.mix(col, BLACK, 0.35), (int(cx), int(cy)), int(r), 1)
    else:
        L = LOOKS.get(who, LOOKS["Mom"])
        skin, hair, style = L["skin"], L["hair"], L["style"]
        if style == "long":
            pygame.draw.ellipse(surf, hair, (cx - r * 1.1, cy - r * 1.05, r * 2.2, r * 2.3))
        elif style == "pigtails":
            pygame.draw.circle(surf, hair, (int(cx - r * 1.05), int(cy + r * 0.15)), int(r * 0.5))
            pygame.draw.circle(surf, hair, (int(cx + r * 1.05), int(cy + r * 0.15)), int(r * 0.5))
        elif style == "bun":
            pygame.draw.circle(surf, hair, (int(cx), int(cy - r * 1.05)), int(r * 0.48))
        pygame.draw.circle(surf, skin, (int(cx), int(cy)), int(r))
        pygame.draw.circle(surf, ui.mix(skin, BLACK, 0.35), (int(cx), int(cy)), int(r), 1)
        if style == "spiky":
            cap = _arc_poly(cx, cy, r * 1.04, math.pi * 1.08, math.pi * 1.92)
            pygame.draw.polygon(surf, hair, cap)
            for i in range(5):
                a = math.pi * (1.15 + i * 0.175)
                bx, by = cx + math.cos(a) * r, cy + math.sin(a) * r
                tx, ty = cx + math.cos(a) * r * 1.45, cy + math.sin(a) * r * 1.45
                pygame.draw.polygon(surf, hair, [(bx - 3, by + 2), (tx, ty), (bx + 3, by + 2)])
        else:
            a0, a1 = (math.pi * 1.12, math.pi * 1.88) if style == "short" else (math.pi * 1.02, math.pi * 1.98)
            pygame.draw.polygon(surf, hair, _arc_poly(cx, cy, r * 1.05, a0, a1))
    # face
    ex, ey = r * 0.36, cy + r * 0.02
    er = max(1, int(r * 0.13))
    pygame.draw.circle(surf, ink, (int(cx - ex), int(ey)), er)
    pygame.draw.circle(surf, ink, (int(cx + ex), int(ey)), er)
    if mood < 0.3:
        pygame.draw.line(surf, ink, (cx - ex - r * 0.2, ey - r * 0.32), (cx - ex + r * 0.15, ey - r * 0.18), 2)
        pygame.draw.line(surf, ink, (cx + ex + r * 0.2, ey - r * 0.32), (cx + ex - r * 0.15, ey - r * 0.18), 2)
        pygame.draw.circle(surf, (240, 120, 120), (int(cx - r * 0.6), int(cy + r * 0.35)), max(1, int(r * 0.16)))
        pygame.draw.circle(surf, (240, 120, 120), (int(cx + r * 0.6), int(cy + r * 0.35)), max(1, int(r * 0.16)))
    mw = r * 0.8
    if mood > 0.6:
        rect = pygame.Rect(0, 0, mw, r * 0.6)
        rect.center = (cx, cy + r * 0.28)
        pygame.draw.arc(surf, ink, rect, math.pi * 1.1, math.pi * 1.9, 2)
    elif mood > 0.3:
        pygame.draw.line(surf, ink, (cx - mw * 0.3, cy + r * 0.48), (cx + mw * 0.3, cy + r * 0.48), 2)
        ui.drop(surf, cx + r * 0.95, cy - r * 0.2, max(2, r * 0.18), WATER_LIGHT)   # sweat
    else:
        rect = pygame.Rect(0, 0, mw, r * 0.5)
        rect.center = (cx, cy + r * 0.66)
        pygame.draw.arc(surf, ink, rect, math.pi * 0.15, math.pi * 0.85, 2)
    L = LOOKS.get(who, {})
    if L.get("mustache"):
        pygame.draw.ellipse(surf, L["hair"], (cx - r * 0.38, cy + r * 0.22, r * 0.76, r * 0.2))
    if L.get("glasses"):
        for sx in (-1, 1):
            pygame.draw.circle(surf, ink, (int(cx + sx * ex), int(ey)), max(2, int(r * 0.26)), 1)
        pygame.draw.line(surf, ink, (cx - ex + r * 0.26, ey), (cx + ex - r * 0.26, ey), 1)


# =====================================================================
# Water tank
# =====================================================================
def tank(surf, body, level, t, low=False, inflowing=False):
    """Glass tank with gradient water, a wavy surface and rising bubbles."""
    pygame.draw.rect(surf, (12, 22, 36), body, border_radius=12)
    top = body.bottom - body.h * level
    if level > 0.003:
        old = surf.get_clip()
        surf.set_clip(body)
        deep = (16, 70, 160) if not low else (120, 40, 70)
        shallow = (90, 190, 255) if not low else (230, 110, 120)
        surf.blit(ui.rounded_gradient(body.w, body.h, shallow, deep, 12), body.topleft)
        air = [(body.left, body.top - 2), (body.right, body.top - 2)]
        wave = []
        for i in range(0, body.w + 1, 5):
            wave.append((body.left + i, top + math.sin(i * 0.11 + t * 3) * 2.4 + math.sin(i * 0.05 - t * 1.7) * 1.4))
        pygame.draw.polygon(surf, (12, 22, 36), air + wave[::-1])
        back = [(x, y - 2 + math.sin(x * 0.08 + t * 2.2) * 1.5) for x, y in wave]
        pygame.draw.lines(surf, ui.mix(shallow, WHITE, 0.2), False, back, 1)
        pygame.draw.lines(surf, WHITE, False, wave, 2)
        water_h = body.bottom - top
        if water_h > 14:
            for i in range(7):
                bx = body.x + 10 + (i * 37) % (body.w - 20) + math.sin(t * 2 + i) * 3
                by = body.bottom - 6 - ((t * (18 + i * 5) + i * 29) % max(1, water_h - 10))
                pygame.draw.circle(surf, (200, 235, 255), (int(bx), int(by)), 2 + i % 2, 1)
        surf.set_clip(old)
    if inflowing:
        for k in range(3):
            pygame.draw.line(surf, WATER_LIGHT, (body.centerx - 1 + k, body.top + 2), (body.centerx - 1 + k, top), 1)
        for k in range(5):
            yy = body.top + ((t * 260 + k * 37) % max(1, top - body.top))
            pygame.draw.circle(surf, WHITE, (body.centerx, int(yy)), 2)
        pygame.draw.ellipse(surf, (220, 244, 255), (body.centerx - 10, top - 3, 20, 6), 1)
    surf.blit(_glass(body.w, body.h), body.topleft)


def _glass(w, h):
    def make():
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(img, (255, 255, 255, 36), (8, 10, 9, h - 20), border_radius=5)
        pygame.draw.rect(img, (255, 255, 255, 20), (21, 14, 4, h - 28), border_radius=2)
        pygame.draw.rect(img, (255, 255, 255, 16), (w - 12, 14, 4, h - 28), border_radius=2)
        for y in (h // 3, 2 * h // 3):
            pygame.draw.line(img, (0, 0, 0, 60), (2, y), (w - 2, y), 3)
            pygame.draw.line(img, (255, 255, 255, 40), (2, y - 2), (w - 2, y - 2), 1)
        return img
    return _get(("glass", w, h), make)


# =====================================================================
# Weather overlays over the house
# =====================================================================
def rain(surf, rect, t, n=70):
    for i in range(n):
        x = rect.x + ((i * 53 + t * 90) % (rect.w + 40)) - 20
        y = rect.y + ((i * 97 + t * 520) % rect.h)
        pygame.draw.line(surf, (170, 200, 235), (x, y), (x - 4, y + 11), 1)


def heat(surf, rect, t):
    img = ui.tint(rect.w, rect.h, (255, 140, 40), 14)
    img.set_alpha(int(22 + 8 * math.sin(t * 1.5)))
    surf.blit(img, rect.topleft)


# =====================================================================
# HUD day strip: the whole day's sky as a progress bar
# =====================================================================
def day_strip(w, h):
    def make():
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        for x in range(w):
            top, bot = ui.sky_colors(6 + 16 * x / max(1, w - 1))
            pygame.draw.line(img, ui.mix(top, bot, 0.4), (x, 0), (x, h))
        img.blit(ui.rounded_mask(w, h, h // 2), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return img
    return _get(("strip", w, h), make)


def sun_or_moon(surf, cx, cy, hour, r=7):
    if hour < 19.3:
        pygame.draw.circle(surf, (255, 236, 150), (int(cx), int(cy)), r + 2)
        pygame.draw.circle(surf, (255, 200, 70), (int(cx), int(cy)), r)
    else:
        pygame.draw.circle(surf, (236, 236, 214), (int(cx), int(cy)), r + 1)
        pygame.draw.circle(surf, (28, 34, 70), (int(cx + 4), int(cy - 3)), r)


# =====================================================================
# Menu illustration
# =====================================================================
def menu_scene(surf, t):
    # --- water tower (left): steel tank on a lattice tower, live water in its sight glass
    lvl = 0.62 + math.sin(t * 0.9) * 0.05
    menuhouse.draw_tower(surf, 40, 138, t, lambda r: tank(surf, r, lvl, t))

    # --- house (right): detailed two-storey home with a rooftop tank
    menuhouse.draw(surf, 668, 146, t)
