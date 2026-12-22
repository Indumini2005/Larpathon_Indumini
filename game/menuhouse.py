"""A detailed two-storey house for the main menu.

The building is rendered once into a cached surface (oblique view: front wall, side
wall and flat roof). The palm tree, washing on the roof, window lights, porch lamp and
AC drips are animated live on top. Coordinates below are local to the picture.
"""
import math
import random

import pygame

import ui

W, H = 284, 292
GY = 282                    # ground line
FX0, FX1 = 58, 238          # front wall x-range
DX, DY = 24, 12             # depth offset of the side wall and roof
TOP = 88                    # top of the front parapet

WALL_TOP, WALL_BOT = (250, 242, 226), (230, 216, 190)
SIDE_A, SIDE_B = (214, 198, 172), (184, 168, 144)
TRIM = (240, 232, 216)
FRAME = (248, 248, 244)
GRILLE = (46, 50, 58)
WOOD_A, WOOD_B = (152, 100, 64), (112, 70, 44)
GLASS_TOP, GLASS_BOT = (176, 212, 236), (66, 100, 142)

# glass that glows warm at dusk (x, y, w, h)
LIT = [(FX0 + 17, 121, 13, 36), (FX0 + 35, 121, 13, 36),        # balcony doors
       (FX0 + 106, 124, 56, 30),                                # upstairs window
       (FX0 + 86, 216, 72, 32)]                                 # downstairs window
PORCH_LAMP = (FX0 + 62, 220)
DRAIN_END = (FX0 + 168, 238)
BUCKET_POS = (FX0 + 168, GY - 9)


# ---------------------------------------------------------------- helpers
def _vgrad(img, rect, top, bottom):
    x, y, w, h = rect
    for i in range(h):
        pygame.draw.line(img, ui.mix(top, bottom, i / max(1, h - 1)), (x, y + i), (x + w - 1, y + i))


def _alpha_rect(img, rect, rgba):
    tmp = pygame.Surface((max(1, rect[2]), max(1, rect[3])), pygame.SRCALPHA)
    tmp.fill(rgba)
    img.blit(tmp, (rect[0], rect[1]))


def _alpha_poly(img, pts, rgba):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, y0 = int(min(xs)), int(min(ys))
    tmp = pygame.Surface((int(max(xs)) - x0 + 2, int(max(ys)) - y0 + 2), pygame.SRCALPHA)
    pygame.draw.polygon(tmp, rgba, [(px - x0, py - y0) for px, py in pts])
    img.blit(tmp, (x0, y0))


def _ledge_shadow(img, x, y, w, h, alpha=90):
    """Soft shadow fading downward under a ledge."""
    tmp = pygame.Surface((w, h), pygame.SRCALPHA)
    for i in range(h):
        a = int(alpha * (1 - i / h) ** 1.6)
        pygame.draw.line(tmp, (60, 40, 20, a), (0, i), (w - 1, i))
    img.blit(tmp, (x, y))


def _chajja(img, x, y, w):
    """Concrete sunshade over a window."""
    pygame.draw.rect(img, (236, 228, 212), (x, y, w, 5))
    pygame.draw.line(img, (252, 250, 244), (x, y), (x + w - 1, y))
    pygame.draw.rect(img, (184, 172, 152), (x, y + 5, w, 2))
    _ledge_shadow(img, x + 3, y + 7, w - 6, 11, 100)


def _glass(img, x, y, w, h):
    _vgrad(img, (x, y, w, h), GLASS_TOP, GLASS_BOT)
    _alpha_poly(img, [(x + w * 0.1, y + h), (x + w * 0.38, y + h), (x + w * 0.9, y), (x + w * 0.62, y)],
                (255, 255, 255, 40))


def _window(img, x, y, w, h, panes=2, grille=True):
    pygame.draw.rect(img, (150, 132, 108), (x - 3, y - 3, w + 6, h + 6))       # wall reveal
    _glass(img, x, y, w, h)
    if grille:
        for gx in range(x + 6, x + w - 2, 6):
            pygame.draw.line(img, GRILLE, (gx, y + 2), (gx, y + h - 3), 1)
        for gy in (y + h // 3, y + 2 * h // 3):
            pygame.draw.line(img, GRILLE, (x + 2, gy), (x + w - 3, gy), 1)
    pygame.draw.rect(img, FRAME, (x, y, w, h), 3)
    for i in range(1, panes):
        px = x + w * i // panes
        pygame.draw.line(img, FRAME, (px, y), (px, y + h - 1), 2)
    pygame.draw.rect(img, (222, 212, 194), (x - 5, y + h + 2, w + 10, 4))     # sill
    pygame.draw.line(img, (250, 246, 238), (x - 5, y + h + 2), (x + w + 4, y + h + 2))
    _ledge_shadow(img, x - 4, y + h + 6, w + 8, 6, 80)


# ---------------------------------------------------------------- static picture
def build():
    rng = random.Random(11)
    img = pygame.Surface((W, H), pygame.SRCALPHA)

    # ---- lawn (seen at an angle) and contact shadow
    lawn = [(0, GY + 10), (W, GY + 10), (W, GY - DY - 4), (DX, GY - DY - 4)]
    pygame.draw.polygon(img, (84, 140, 74), lawn)
    for i in range(70):
        gx = rng.randint(2, W - 3)
        gy = rng.randint(GY - DY, GY + 8)
        pygame.draw.line(img, rng.choice(((70, 124, 62), (104, 162, 88))), (gx, gy), (gx + rng.randint(-1, 1), gy - 3))
    _alpha_poly(img, [(FX0 - 6, GY + 4), (FX1, GY + 4), (FX1 + DX + 8, GY - DY + 2), (FX1 + DX, GY - DY - 3),
                      (FX1, GY - 2), (FX0 - 6, GY - 2)], (20, 30, 20, 90))

    # ---- flat roof (top surface + parapets)
    pygame.draw.polygon(img, (158, 152, 144), [(FX0, TOP), (FX1, TOP), (FX1 + DX, TOP - DY), (FX0 + DX, TOP - DY)])
    pygame.draw.line(img, (226, 220, 208), (FX0 + DX, TOP - DY), (FX1 + DX, TOP - DY), 3)          # back parapet
    pygame.draw.line(img, (206, 198, 186), (FX0, TOP), (FX0 + DX, TOP - DY), 3)                    # left parapet
    # clothesline poles and a small satellite dish
    for px in (FX0 + 12, FX0 + 76):
        pygame.draw.line(img, (96, 100, 108), (px, TOP - 4), (px, 52), 2)
        pygame.draw.line(img, (96, 100, 108), (px - 3, 53), (px + 3, 53), 2)
    pygame.draw.line(img, (120, 124, 132), (FX0 + 96, TOP - 6), (FX0 + 96, 70), 2)
    pygame.draw.ellipse(img, (214, 218, 224), (FX0 + 85, 58, 18, 14))
    pygame.draw.ellipse(img, (170, 176, 186), (FX0 + 85, 58, 18, 14), 1)
    pygame.draw.line(img, (120, 124, 132), (FX0 + 94, 65), (FX0 + 102, 61), 1)

    # ---- rooftop water tank on its stand
    tx, tw = FX0 + 118, 46
    pygame.draw.rect(img, (70, 74, 82), (tx - 2, 68, tw + 4, 4))
    for lx in (tx + 2, tx + tw - 5):
        pygame.draw.line(img, (70, 74, 82), (lx, 72), (lx - 2, TOP - 3), 3)
    pygame.draw.line(img, (70, 74, 82), (tx + 3, 80), (tx + tw - 6, 76), 2)
    body = pygame.Rect(tx, 28, tw, 40)
    for i in range(tw):                                       # rounded cylinder shading
        f = i / (tw - 1)
        k = 0.55 + 0.45 * math.sin(f * math.pi * 0.95 + 0.25)
        col = (int(30 + 36 * k * (1 - f * 0.6)), int(34 + 38 * k * (1 - f * 0.6)), int(42 + 44 * k * (1 - f * 0.6)))
        pygame.draw.line(img, col, (tx + i, 30), (tx + i, 67))
    for ry in (36, 45, 54, 62):                               # moulded ribs
        pygame.draw.line(img, (74, 80, 92), (tx + 1, ry), (tx + tw - 2, ry), 2)
        pygame.draw.line(img, (20, 22, 28), (tx + 1, ry + 2), (tx + tw - 2, ry + 2), 1)
    pygame.draw.ellipse(img, (48, 52, 62), (tx, 20, tw, 18))
    pygame.draw.ellipse(img, (70, 76, 88), (tx + 6, 22, tw - 12, 10))
    pygame.draw.rect(img, (40, 44, 52), (tx + tw // 2 - 8, 16, 16, 8), border_radius=3)
    pygame.draw.line(img, (100, 108, 122), (tx + tw // 2 - 6, 17), (tx + tw // 2 + 5, 17))
    pygame.draw.line(img, (110, 118, 132), (tx + 6, 30), (tx + 6, 66), 2)          # highlight
    # pipes: tank -> down into the house, overflow -> side wall
    for col, wd in (((90, 96, 106), 5), ((196, 202, 212), 3)):
        pygame.draw.line(img, col, (tx + 14, 68), (tx + 14, TOP - 2), wd)
        pygame.draw.lines(img, col, False, [(tx + tw, 40), (FX1 + DX - 5, 40), (FX1 + DX - 5, GY - DY - 2)], wd)

    # ---- side wall
    for i in range(DX + 1):
        x = FX1 + i
        off = DY * i / DX
        pygame.draw.line(img, ui.mix(SIDE_A, SIDE_B, i / DX), (x, TOP - off), (x, GY - off))
        pygame.draw.line(img, ui.mix((176, 164, 146), (150, 140, 124), i / DX), (x, GY - 10 - off), (x, GY - off))
    for y in (TOP, TOP + 14, 184, GY - 10):
        pygame.draw.line(img, (166, 152, 130), (FX1, y), (FX1 + DX, y - DY))
    pygame.draw.polygon(img, (124, 112, 94), [(FX1 + 7, 128), (FX1 + 17, 123), (FX1 + 17, 147), (FX1 + 7, 152)])
    pygame.draw.polygon(img, (90, 120, 156), [(FX1 + 9, 129), (FX1 + 15, 126), (FX1 + 15, 145), (FX1 + 9, 148)])
    for col, wd in (((90, 96, 106), 5), ((196, 202, 212), 3)):                      # re-draw the side pipe
        pygame.draw.line(img, col, (FX1 + DX - 5, 40), (FX1 + DX - 5, GY - DY - 2), wd)

    # ---- front wall: gradient plaster with a little texture
    _vgrad(img, (FX0, TOP, FX1 - FX0, GY - TOP), WALL_TOP, WALL_BOT)
    for _ in range(650):
        px = rng.randint(FX0 + 1, FX1 - 2)
        py = rng.randint(TOP + 1, GY - 2)
        base = img.get_at((px, py))
        d = rng.choice((-10, -6, 6))
        img.set_at((px, py), (max(0, min(255, base[0] + d)), max(0, min(255, base[1] + d)), max(0, min(255, base[2] + d)), 255))
    _alpha_rect(img, (FX1 - 10, TOP, 10, GY - TOP), (90, 60, 30, 26))               # corner shading
    # parapet coping and roof slab band
    pygame.draw.rect(img, (252, 248, 240), (FX0 - 3, TOP - 3, FX1 - FX0 + 6, 5))
    pygame.draw.polygon(img, (236, 230, 218), [(FX1 + 3, TOP - 3), (FX1 + DX + 3, TOP - DY - 3), (FX1 + DX + 3, TOP - DY + 2), (FX1 + 3, TOP + 2)])
    _ledge_shadow(img, FX0, TOP + 2, FX1 - FX0, 5, 60)
    pygame.draw.rect(img, TRIM, (FX0 - 2, TOP + 12, FX1 - FX0 + 4, 5))
    _ledge_shadow(img, FX0, TOP + 17, FX1 - FX0, 7, 70)

    # ---- upper floor
    # balcony doors (behind the railing)
    dx0 = FX0 + 14
    pygame.draw.rect(img, (140, 122, 98), (dx0 - 3, 113, 42, 70))
    for k in range(2):
        lx = dx0 + k * 18
        pygame.draw.rect(img, WOOD_A, (lx, 116, 18, 64))
        _glass(img, lx + 3, 121, 13, 36)
        pygame.draw.rect(img, WOOD_B, (lx + 3, 161, 12, 16))
        pygame.draw.rect(img, WOOD_B, (lx, 116, 18, 64), 1)
    _alpha_rect(img, (dx0 + 3, 121, 5, 36), (200, 70, 80, 150))                      # curtains
    _alpha_rect(img, (dx0 + 28, 121, 5, 36), (200, 70, 80, 150))
    _chajja(img, dx0 - 8, 106, 52)
    # upstairs window + sunshade
    _window(img, FX0 + 106, 124, 56, 30, panes=3)
    _chajja(img, FX0 + 99, 113, 70)
    # outdoor AC unit on brackets
    ax, ay = FX0 + 116, 163
    pygame.draw.line(img, (110, 114, 122), (ax + 3, ay + 15), (ax + 3, ay + 19), 2)
    pygame.draw.line(img, (110, 114, 122), (ax + 30, ay + 15), (ax + 30, ay + 19), 2)
    pygame.draw.rect(img, (236, 238, 242), (ax, ay, 34, 16), border_radius=2)
    pygame.draw.rect(img, (176, 182, 192), (ax, ay, 34, 16), 1, border_radius=2)
    pygame.draw.circle(img, (70, 76, 88), (ax + 10, ay + 8), 6)
    pygame.draw.circle(img, (150, 156, 168), (ax + 10, ay + 8), 6, 1)
    for k in range(4):
        pygame.draw.line(img, (190, 196, 206), (ax + 20, ay + 3 + k * 3), (ax + 31, ay + 3 + k * 3))
    pygame.draw.lines(img, (230, 232, 236), False, [(ax + 33, ay + 13), (DRAIN_END[0], ay + 13), DRAIN_END], 2)
    # floor slab band; the left part projects as the balcony
    pygame.draw.rect(img, TRIM, (FX0 - 2, 182, FX1 - FX0 + 4, 5))
    _ledge_shadow(img, FX0, 187, FX1 - FX0, 8, 80)
    pygame.draw.rect(img, (238, 230, 214), (FX0 - 10, 180, 108, 8))
    pygame.draw.line(img, (252, 250, 244), (FX0 - 10, 180), (FX0 + 97, 180))
    pygame.draw.rect(img, (190, 178, 158), (FX0 - 10, 188, 108, 2))
    _ledge_shadow(img, FX0, 190, 98, 12, 110)
    # potted plant then railing in front of it
    pygame.draw.polygon(img, (176, 96, 64), [(FX0 + 70, 168), (FX0 + 84, 168), (FX0 + 82, 180), (FX0 + 72, 180)])
    for (lx, ly, r) in ((FX0 + 72, 160, 6), (FX0 + 81, 158, 7), (FX0 + 77, 152, 6), (FX0 + 85, 164, 5)):
        pygame.draw.circle(img, (70, 146, 76), (lx, ly), r)
        pygame.draw.circle(img, (98, 172, 92), (lx - 2, ly - 2), r // 2)
    pygame.draw.circle(img, (236, 80, 110), (FX0 + 79, 154), 2)
    rail = (238, 240, 244)
    for bx in range(FX0 - 7, FX0 + 96, 6):
        pygame.draw.line(img, (205, 208, 214), (bx, 160), (bx, 179), 1)
    pygame.draw.rect(img, rail, (FX0 - 9, 156, 106, 4), border_radius=1)
    pygame.draw.line(img, (170, 174, 182), (FX0 - 9, 160), (FX0 + 96, 160))
    pygame.draw.line(img, rail, (FX0 - 9, 175), (FX0 + 96, 175), 2)
    for px in (FX0 - 9, FX0 + 95):
        pygame.draw.rect(img, rail, (px, 156, 3, 24))

    # ---- ground floor
    door = pygame.Rect(FX0 + 22, 212, 32, 60)
    pygame.draw.rect(img, (140, 122, 98), door.inflate(8, 6).move(0, -3))
    _vgrad(img, door, WOOD_A, WOOD_B)
    for (px, py, pw, ph) in ((4, 5, 10, 22), (18, 5, 10, 22), (4, 32, 10, 22), (18, 32, 10, 22)):
        pygame.draw.rect(img, (124, 80, 50), (door.x + px, door.y + py, pw, ph), 1)
        pygame.draw.line(img, (176, 124, 84), (door.x + px + 1, door.y + py + ph), (door.x + px + pw, door.y + py + ph))
    pygame.draw.circle(img, (236, 196, 100), (door.right - 6, door.y + 32), 2)
    _chajja(img, door.x - 8, 202, door.w + 16)
    # porch lamp fixture
    lx, ly = PORCH_LAMP
    pygame.draw.line(img, (50, 52, 58), (lx - 4, ly - 4), (lx, ly - 4), 2)
    pygame.draw.rect(img, (50, 52, 58), (lx - 3, ly - 6, 7, 10), 1)
    pygame.draw.rect(img, (255, 236, 180), (lx - 2, ly - 5, 5, 8))
    # big window + sunshade
    _window(img, FX0 + 86, 216, 72, 32, panes=3)
    _chajja(img, FX0 + 79, 205, 86)
    # plinth and steps
    pygame.draw.rect(img, (178, 168, 152), (FX0, GY - 10, FX1 - FX0, 10))
    pygame.draw.line(img, (206, 198, 186), (FX0, GY - 10), (FX1 - 1, GY - 10), 2)
    for (sx, sy, sw) in ((door.x - 6, GY - 10, door.w + 12), (door.x - 12, GY - 5, door.w + 24)):
        pygame.draw.rect(img, (206, 202, 194), (sx, sy, sw, 5))
        pygame.draw.line(img, (236, 234, 228), (sx, sy), (sx + sw - 1, sy))
        pygame.draw.line(img, (150, 146, 140), (sx, sy + 4), (sx + sw - 1, sy + 4))

    # ---- rainwater downpipe into a rain barrel, AC drip bucket
    for col, wd in (((96, 102, 112), 6), ((206, 210, 218), 3)):
        pygame.draw.lines(img, col, False, [(FX1 - 4, TOP + 4), (FX1 - 4, GY - 40), (FX1 + 13, GY - 40), (FX1 + 13, GY - 33)], wd)
    bx0, bw = FX1 + 2, 22
    _vgrad(img, (bx0, GY - 32, bw, 32), (74, 140, 210), (40, 92, 160))
    for k in (GY - 24, GY - 10):
        pygame.draw.line(img, (30, 70, 130), (bx0, k), (bx0 + bw - 1, k), 2)
    pygame.draw.ellipse(img, (96, 160, 226), (bx0 - 1, GY - 36, bw + 2, 8))
    pygame.draw.line(img, (150, 200, 240), (bx0 + 4, GY - 28), (bx0 + 4, GY - 4), 2)
    ui.bucket(img, BUCKET_POS[0], BUCKET_POS[1], 17, (150, 210, 255))

    # ---- front boundary wall with gate pillars, a hibiscus bush behind it
    for (cx, cy, r) in ((20, GY - 24, 12), (36, GY - 28, 13), (50, GY - 22, 10), (150, GY - 22, 10), (170, GY - 26, 12)):
        pygame.draw.circle(img, (58, 126, 66), (cx, cy), r)
        pygame.draw.circle(img, (82, 150, 80), (cx - 3, cy - 3), r // 2)
    for (cx, cy) in ((24, GY - 30), (40, GY - 34), (166, GY - 32)):
        pygame.draw.circle(img, (226, 54, 72), (cx, cy), 3)
    for (x0, x1) in ((4, 58), (138, 210)):
        _vgrad(img, (x0, GY - 20, x1 - x0, 20), (240, 230, 210), (214, 200, 176))
        pygame.draw.rect(img, (250, 246, 236), (x0 - 1, GY - 23, x1 - x0 + 2, 4))
        pygame.draw.line(img, (196, 184, 162), (x0, GY - 19), (x1 - 1, GY - 19))
    for px in (58, 128):
        _vgrad(img, (px, GY - 32, 10, 32), (244, 236, 220), (210, 196, 172))
        pygame.draw.rect(img, (252, 248, 240), (px - 2, GY - 36, 14, 5))
        pygame.draw.line(img, (190, 178, 156), (px - 2, GY - 31), (px + 11, GY - 31))
    pygame.draw.rect(img, (255, 236, 180), (130, GY - 42, 6, 6), border_radius=2)          # pillar lamp
    # grass in front
    pygame.draw.rect(img, (76, 132, 68), (0, GY, W, H - GY))
    for i in range(0, W, 5):
        pygame.draw.line(img, (98, 156, 84), (i, GY + 1), (i + 1, GY - 3), 1)

    img.fill((226, 230, 246), special_flags=pygame.BLEND_RGB_MULT)                       # dusk light
    return img


_static = None
_lights = {}


def static():
    global _static
    if _static is None:
        img = build()
        try:
            img = img.convert_alpha()
        except pygame.error:
            pass
        _static = img
    return _static


def _light(r, color):
    key = (r, color)
    img = _lights.get(key)
    if img is None:
        img = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        for i in range(r, 0, -2):
            a = int(110 * (1 - i / r) ** 2)
            pygame.draw.circle(img, (color[0], color[1], color[2], a), (r, r), i)
        _lights[key] = img
    return img


# ---------------------------------------------------------------- live parts
def _palm(surf, bx, by, t):
    sway = math.sin(t * 0.9) * 2.0
    top = (bx + 14 + sway, by - 226)
    pts = []
    for i in range(13):
        f = i / 12
        pts.append((bx + (top[0] - bx) * f - math.sin(f * math.pi) * 10, by + (top[1] - by) * f))
    for i in range(12):
        wd = 9 - i * 0.4
        pygame.draw.line(surf, (118, 92, 66), pts[i], pts[i + 1], int(wd))
        pygame.draw.line(surf, (92, 70, 50), (pts[i][0] - wd / 2, pts[i][1]), (pts[i][0] + wd / 2, pts[i][1]), 1)
    fronds = ((-3.0, 56), (-2.55, 62), (-2.1, 54), (-1.7, 46), (-1.3, 52), (-0.85, 60), (-0.4, 58),
              (-0.05, 50), (2.75, 44), (0.4, 42))
    for k, (ang, ln) in enumerate(fronds):
        a = ang + math.sin(t * 1.5 + k * 0.9) * 0.05
        dark = (40, 104, 50) if k % 2 else (48, 116, 54)
        light = (72, 148, 70) if k % 2 else (84, 160, 76)
        prev = top
        for j in range(1, 11):
            f = j / 10
            x = top[0] + math.cos(a) * ln * f
            y = top[1] + math.sin(a) * ln * f + ln * 0.8 * f * f          # fronds arch and droop
            ddx, ddy = x - prev[0], y - prev[1]
            d = math.hypot(ddx, ddy) or 1
            ux, uy = ddx / d, ddy / d
            leaf = 14 * (1 - f * 0.55)
            for s, col in ((-1, dark), (1, light)):
                vx = -uy * s * 0.7 - ux * 0.35                              # swept back...
                vy = ux * s * 0.7 - uy * 0.35 + 0.65                        # ...and hanging down
                pygame.draw.line(surf, col, (x, y), (x + vx * leaf, y + vy * leaf), 2)
            pygame.draw.line(surf, (98, 136, 58), prev, (x, y), 2)
            prev = (x, y)
    for k in range(3):
        pygame.draw.circle(surf, (110, 120, 50), (int(top[0] - 4 + k * 4), int(top[1] + 5 + (k % 2) * 2)), 4)


def _washing(surf, x, y, t):
    p1, p2 = (x + FX0 + 12, y + 54), (x + FX0 + 76, y + 54)
    line = [(p1[0] + (p2[0] - p1[0]) * f, p1[1] + 28 * f * (1 - f)) for f in (i / 10 for i in range(11))]
    pygame.draw.lines(surf, (200, 204, 212), False, line, 1)
    wind = math.sin(t * 1.7) * 2.5
    for k, (f, col, kind) in enumerate(((0.22, (222, 72, 84), "shirt"), (0.5, (246, 246, 250), "towel"),
                                         (0.78, (66, 116, 196), "pants"))):
        hx = p1[0] + (p2[0] - p1[0]) * f
        hy = p1[1] + 28 * f * (1 - f)
        s = wind + math.sin(t * 3.1 + k * 1.4) * 1.2
        if kind == "shirt":
            poly = [(hx - 6, hy), (hx + 6, hy), (hx + 10 + s * 0.4, hy + 5), (hx + 7 + s * 0.4, hy + 7),
                    (hx + 5 + s, hy + 17), (hx - 5 + s, hy + 17), (hx - 7 + s * 0.4, hy + 7), (hx - 10 + s * 0.4, hy + 5)]
        elif kind == "towel":
            poly = [(hx - 5, hy), (hx + 5, hy), (hx + 5 + s, hy + 19), (hx - 5 + s, hy + 19)]
        else:
            poly = [(hx - 6, hy), (hx + 6, hy), (hx + 6 + s, hy + 18), (hx + 1 + s, hy + 18),
                    (hx + s * 0.4, hy + 7), (hx - 1 + s, hy + 18), (hx - 6 + s, hy + 18)]
        pygame.draw.polygon(surf, col, poly)
        pygame.draw.polygon(surf, ui.mix(col, (0, 0, 0), 0.35), poly, 1)
        for px in (hx - 4, hx + 4):
            pygame.draw.line(surf, (246, 204, 84), (px, hy - 2), (px, hy + 2), 2)


def draw(surf, x, y, t):
    """Draw the menu house with its picture's top-left at (x, y)."""
    _palm(surf, x + 28, y + GY - 6, t)
    surf.blit(static(), (x, y))
    _washing(surf, x, y, t)
    for i, (gx, gy, gw, gh) in enumerate(LIT):                 # warm lights inside
        img = ui.tint(gw, gh, (255, 196, 110), 0)
        img.set_alpha(int(80 + 30 * math.sin(t * 1.2 + i * 1.9)))
        surf.blit(img, (x + gx, y + gy))
    flick = 0.85 + 0.15 * math.sin(t * 7.3) * math.sin(t * 3.1)
    for (lx, ly), r in ((PORCH_LAMP, 30), ((133, GY - 39), 20)):
        g = _light(r, (255, 210, 130))
        g.set_alpha(int(255 * flick))
        surf.blit(g, (x + lx - r, y + ly - r))
    for k in range(2):                                         # AC condensate dripping into the bucket
        ph = (t * 0.9 + k * 0.5) % 1.0
        dy = DRAIN_END[1] + 4 + ph * (BUCKET_POS[1] - DRAIN_END[1] - 12)
        ui.drop(surf, x + DRAIN_END[0], y + dy, 3, (150, 210, 255))


# =====================================================================
# water tower (left side of the menu)
# =====================================================================
TW, TH = 220, 300
TGY = 290                               # ground line
TANK_X0, TANK_X1, TANK_Y0, TANK_Y1 = 62, 158, 58, 152
WINDOW = (92, 76, 36, 64)               # sight glass: live water is drawn behind this hole
TAP = (190, 236)
TBUCKET = (190, TGY - 12)


def _leg(img, top, bottom, dark=False):
    col, hi = ((58, 70, 88), (84, 98, 118)) if dark else ((74, 90, 112), (136, 154, 178))
    pygame.draw.line(img, col, top, bottom, 7)
    pygame.draw.line(img, hi, (top[0] - 2, top[1]), (bottom[0] - 2, bottom[1]), 2)
    fx, fy = bottom
    pygame.draw.rect(img, (170, 164, 154), (fx - 7, fy - 4, 14, 7), border_radius=2)          # footing
    pygame.draw.line(img, (206, 200, 190), (fx - 7, fy - 4), (fx + 6, fy - 4))


def _lerp_pt(a, b, f):
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)


def build_tower():
    rng = random.Random(5)
    img = pygame.Surface((TW, TH), pygame.SRCALPHA)
    # lawn + contact shadow
    pygame.draw.polygon(img, (84, 140, 74), [(6, TGY + 9), (TW - 6, TGY + 9), (TW - 22, TGY - 10), (24, TGY - 10)])
    for _ in range(50):
        gx, gy = rng.randint(14, TW - 16), rng.randint(TGY - 8, TGY + 7)
        pygame.draw.line(img, rng.choice(((70, 124, 62), (104, 162, 88))), (gx, gy), (gx, gy - 3))
    _alpha_poly(img, [(34, TGY + 4), (186, TGY + 4), (176, TGY - 8), (44, TGY - 8)], (20, 30, 20, 90))

    fl, fr = ((70, 156), (40, TGY)), ((150, 156), (180, TGY))          # front legs (top, bottom)
    bl, br = ((86, 150), (72, TGY - 10)), ((134, 150), (148, TGY - 10))  # back legs
    # back legs + their bracing (behind everything)
    _leg(img, *bl, dark=True)
    _leg(img, *br, dark=True)
    for f0, f1 in ((0.25, 0.6), (0.6, 0.95)):
        a0, a1 = _lerp_pt(*bl, f0), _lerp_pt(*br, f0)
        b0, b1 = _lerp_pt(*bl, f1), _lerp_pt(*br, f1)
        for p, q in ((a0, b1), (a1, b0), (a0, a1)):
            pygame.draw.line(img, (56, 66, 82), p, q, 2)
    # rising main: ground -> tank
    for col, wd in (((70, 78, 92), 6), ((150, 160, 176), 3)):
        pygame.draw.lines(img, col, False, [(54, TGY - 2), (54, 132), (TANK_X0 + 2, 132)], wd)

    # ---- tank: painted steel cylinder
    w = TANK_X1 - TANK_X0
    for i in range(w):
        f = i / (w - 1)
        k = 0.5 + 0.5 * math.sin(f * math.pi * 0.95 + 0.3)
        col = ui.mix((64, 94, 130), (182, 208, 230), k * (1 - f * 0.35))
        pygame.draw.line(img, col, (TANK_X0 + i, TANK_Y0), (TANK_X0 + i, TANK_Y1))
    for sy in (82, 106, 130):                                           # riveted seams
        pygame.draw.line(img, (52, 78, 110), (TANK_X0, sy), (TANK_X1 - 1, sy), 2)
        pygame.draw.line(img, (206, 224, 240), (TANK_X0, sy + 2), (TANK_X1 - 1, sy + 2), 1)
        for rx in range(TANK_X0 + 5, TANK_X1 - 3, 7):
            pygame.draw.circle(img, (60, 86, 118), (rx, sy - 3), 1)
    pygame.draw.ellipse(img, (60, 88, 120), (TANK_X0, TANK_Y1 - 6, w, 12))           # rounded bottom
    ui.drop(img, TANK_X0 + 16, 104, 9, (236, 246, 255), outline=(52, 78, 110))       # painted logo
    # cone roof
    apex = ((TANK_X0 + TANK_X1) // 2, 24)
    for i in range(w + 12):
        x = TANK_X0 - 6 + i
        f = i / (w + 11)
        ytop = apex[1] + abs(x - apex[0]) / ((w + 12) / 2) * (TANK_Y0 + 2 - apex[1])
        k = 0.5 + 0.5 * math.sin(f * math.pi * 0.95 + 0.3)
        pygame.draw.line(img, ui.mix((70, 96, 128), (196, 214, 232), k * (1 - f * 0.4)), (x, ytop), (x, TANK_Y0 + 3))
    pygame.draw.ellipse(img, (92, 118, 148), (TANK_X0 - 6, TANK_Y0 - 3, w + 12, 10), 2)
    pygame.draw.rect(img, (92, 104, 122), (apex[0] - 4, apex[1] - 10, 8, 11), border_radius=2)   # vent
    pygame.draw.polygon(img, (70, 80, 96), [(apex[0] - 8, apex[1] - 10), (apex[0] + 8, apex[1] - 10), (apex[0], apex[1] - 17)])
    # sight glass: frame with bolts and a transparent hole for the live water
    wx, wy, ww, wh = WINDOW
    pygame.draw.rect(img, (40, 52, 68), (wx - 6, wy - 6, ww + 12, wh + 12), border_radius=9)
    pygame.draw.rect(img, (150, 166, 186), (wx - 6, wy - 6, ww + 12, wh + 12), 2, border_radius=9)
    for bx, by in ((wx - 2, wy - 2), (wx + ww + 1, wy - 2), (wx - 2, wy + wh + 1), (wx + ww + 1, wy + wh + 1),
                   (wx - 2, wy + wh // 2), (wx + ww + 1, wy + wh // 2)):
        pygame.draw.circle(img, (196, 206, 220), (bx, by), 2)
    pygame.draw.rect(img, (0, 0, 0, 0), WINDOW, border_radius=6)
    for k in range(1, 4):                                               # level marks
        my = wy + wh * k // 4
        pygame.draw.line(img, (220, 230, 240), (wx + ww + 6, my), (wx + ww + 11, my), 2)

    # ---- catwalk around the base with a railing
    pygame.draw.ellipse(img, (54, 62, 74), (TANK_X0 - 14, TANK_Y1 - 4, w + 28, 16))
    pygame.draw.ellipse(img, (96, 106, 122), (TANK_X0 - 14, TANK_Y1 - 4, w + 28, 16), 2)
    for px in range(TANK_X0 - 10, TANK_X1 + 12, 12):
        pygame.draw.line(img, (150, 162, 178), (px, TANK_Y1 + 6), (px, TANK_Y1 - 8), 2)
    pygame.draw.arc(img, (190, 200, 214), (TANK_X0 - 14, TANK_Y1 - 16, w + 28, 16), math.pi, 2 * math.pi, 2)

    # ---- front legs, bracing and ladder
    _leg(img, *fl)
    _leg(img, *fr)
    for f0, f1 in ((0.12, 0.5), (0.5, 0.9)):
        a0, a1 = _lerp_pt(*fl, f0), _lerp_pt(*fr, f0)
        b0, b1 = _lerp_pt(*fl, f1), _lerp_pt(*fr, f1)
        pygame.draw.line(img, (74, 90, 112), a0, a1, 4)
        pygame.draw.line(img, (120, 138, 160), a0, a1, 1)
        for p, q in ((a0, b1), (a1, b0)):
            pygame.draw.line(img, (82, 98, 120), p, q, 2)
    lt = TANK_Y1 + 8
    for lx in (124, 134):
        pygame.draw.line(img, (170, 180, 194), (lx, lt), (lx + 4, TGY - 2), 2)
    for ry in range(lt + 8, TGY - 4, 9):
        f = (ry - lt) / (TGY - 2 - lt)
        pygame.draw.line(img, (150, 160, 176), (124 + 4 * f, ry), (134 + 4 * f, ry), 1)

    # ---- outlet pipe down to a tap
    for col, wd in (((70, 78, 92), 7), ((176, 186, 200), 4)):
        pygame.draw.lines(img, col, False, [(100, TANK_Y1 + 4), (100, TAP[1]), (TAP[0], TAP[1]), (TAP[0], TAP[1] + 8)], wd)
    pygame.draw.rect(img, (200, 60, 60), (TAP[0] - 12, TAP[1] - 7, 8, 4), border_radius=2)           # tap handle
    ui.bucket(img, TBUCKET[0], TBUCKET[1], 30, (120, 200, 255))

    img.fill((226, 230, 246), special_flags=pygame.BLEND_RGB_MULT)          # dusk light, like the house
    return img


_tower = None


def draw_tower(surf, x, y, t, draw_water):
    """Water tower with its picture's top-left at (x, y). draw_water(rect) paints the
    live water level into the sight glass (drawn first, the frame sits on top)."""
    global _tower
    if _tower is None:
        img = build_tower()
        try:
            img = img.convert_alpha()
        except pygame.error:
            pass
        _tower = img
    wx, wy, ww, wh = WINDOW
    draw_water(pygame.Rect(x + wx, y + wy, ww, wh))
    surf.blit(_tower, (x, y))
    for k in range(2):                                     # tap dripping into the bucket
        ph = (t * 1.1 + k * 0.5) % 1.0
        dy = TAP[1] + 12 + ph * (TBUCKET[1] - TAP[1] - 22)
        ui.drop(surf, x + TAP[0], y + dy, 3, (150, 210, 255))
