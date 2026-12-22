"""The play area: a cut-away two-storey house with a rooftop tank and visible plumbing.

Every station is a hotspot inside the picture. The static house is rendered once;
the sky, appliance states, animations, leaks, night lights and weather are live.
All coordinates in SPOTS are local to the house picture (0..W, 0..H).
"""
import math

import pygame

import ui
from settings import WHITE, BLACK, WATER_C, WATER_DARK, WATER_LIGHT, METAL, GOLD

X0, Y0, W, H = 206, 62, 540, 412
RECT = pygame.Rect(X0, Y0, W, H)

UP_FLOOR = 214        # upstairs floor level (local y)
LO_FLOOR = 384        # downstairs floor level
GROUND = 394          # garden ground level

# hot    = clickable area of the fixture
# bubble = top-left of its request speech bubble (hand-placed so bubbles never overlap)
# tail   = point the bubble's tail touches
# leak   = where a leak appears (on the plumbing), floor = where the puddle forms
SPOTS = {
    "shower": {"hot": (18, 92, 80, 122), "bubble": (10, 40), "tail": (58, 100), "leak": (92, 196), "floor": UP_FLOOR},
    "toilet": {"hot": (112, 140, 66, 74), "bubble": (112, 92), "tail": (145, 150), "leak": (182, 196), "floor": UP_FLOOR},
    "washer": {"hot": (214, 132, 82, 82), "bubble": (228, 78), "tail": (255, 140), "leak": (304, 196), "floor": UP_FLOOR},
    "stove": {"hot": (16, 286, 80, 88), "bubble": (6, 230), "tail": (72, 299), "leak": (24, 292), "floor": LO_FLOOR},
    "sink": {"hot": (100, 288, 62, 34), "bubble": (96, 324), "tail": (130, 316), "leak": (158, 300), "floor": LO_FLOOR},
    "rice": {"hot": (164, 280, 56, 40), "bubble": (120, 230), "tail": (192, 284), "leak": (216, 300), "floor": LO_FLOOR},
    "mop": {"hot": (234, 296, 60, 88), "bubble": (236, 302), "tail": (260, 360), "leak": (288, 352), "floor": LO_FLOOR},
    "ac": {"hot": (296, 228, 88, 34), "bubble": (390, 228), "tail": (380, 246), "leak": (374, 300), "floor": LO_FLOOR},
    "garden": {"hot": (402, 332, 132, 62), "bubble": (424, 276), "tail": (458, 338), "leak": (414, 352), "floor": GROUND},
}
BUBBLE_W, BUBBLE_H = 112, 50
AC_BUBBLE_W, AC_BUBBLE_H = 84, 34

LAMPS = [(150, 82), (350, 78), (130, 236), (268, 238)]       # ceiling lights (local)


def hot_rect(st):
    x, y, w, h = SPOTS[st]["hot"]
    return pygame.Rect(X0 + x, Y0 + y, w, h)


def bubble_rect(st):
    x, y = SPOTS[st]["bubble"]
    if st == "ac":
        return pygame.Rect(X0 + x, Y0 + y, AC_BUBBLE_W, AC_BUBBLE_H)
    return pygame.Rect(X0 + x, Y0 + y, BUBBLE_W, BUBBLE_H)


def tail(st):
    x, y = SPOTS[st]["tail"]
    return (X0 + x, Y0 + y)


def leak_pos(st):
    x, y = SPOTS[st]["leak"]
    return (X0 + x, Y0 + y)


def floor_y(st):
    return Y0 + SPOTS[st]["floor"]


# =====================================================================
# static picture
# =====================================================================
def _overlay(img, rect, rgba, radius=0):
    tmp = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
    pygame.draw.rect(tmp, rgba, (0, 0, rect[2], rect[3]), border_radius=radius)
    img.blit(tmp, (rect[0], rect[1]))


def _tiles(img, rect, size, fill, grout):
    x0, y0, w, h = rect
    pygame.draw.rect(img, fill, rect)
    for x in range(x0, x0 + w + 1, size):
        pygame.draw.line(img, grout, (x, y0), (x, y0 + h - 1))
    for y in range(y0, y0 + h + 1, size):
        pygame.draw.line(img, grout, (x0, y), (x0 + w - 1, y))


def _checker(img, rect, size, c1, c2):
    x0, y0, w, h = rect
    for j, y in enumerate(range(y0, y0 + h, size)):
        for i, x in enumerate(range(x0, x0 + w, size)):
            pygame.draw.rect(img, c1 if (i + j) % 2 == 0 else c2, (x, y, min(size, x0 + w - x), min(size, y0 + h - y)))


def _window(img, x, y, w, h, curtains=None):
    tmp = pygame.Surface((w, h), pygame.SRCALPHA)          # glass: the live sky shows through
    tmp.fill((0, 0, 0, 0))
    pygame.draw.rect(tmp, (200, 230, 255, 40), (0, 0, w, h))
    pygame.draw.line(tmp, (255, 255, 255, 90), (6, h - 8), (w // 2, 6), 2)
    img.blit(tmp, (x, y), special_flags=0)
    pygame.draw.rect(img, (0, 0, 0, 0), (x + 4, y + 4, w - 8, h - 8))       # cut the pane out...
    img.blit(tmp.subsurface((4, 4, w - 8, h - 8)), (x + 4, y + 4))        # ...and refill it with glass
    frame = (240, 240, 236)
    pygame.draw.rect(img, frame, (x, y, w, h), 4)
    pygame.draw.line(img, frame, (x + w // 2, y), (x + w // 2, y + h), 3)
    pygame.draw.line(img, frame, (x, y + h // 2), (x + w, y + h // 2), 3)
    pygame.draw.rect(img, (210, 206, 198), (x - 4, y + h, w + 8, 4))
    if curtains:
        dark = ui.mix(curtains, BLACK, 0.25)
        for side in (x - 6, x + w - 8):
            pygame.draw.rect(img, curtains, (side, y - 6, 14, h + 14), border_radius=4)
            for k in range(3):
                pygame.draw.line(img, dark, (side + 3 + k * 4, y - 4), (side + 3 + k * 4, y + h + 6))
        pygame.draw.rect(img, (120, 96, 70), (x - 10, y - 8, w + 20, 3))


def _pipe(img, pts):
    pygame.draw.lines(img, (84, 92, 104), False, pts, 7)
    pygame.draw.lines(img, (186, 194, 206), False, pts, 4)
    pygame.draw.lines(img, (230, 236, 244), False, [(x - 1, y - 1) for x, y in pts], 1)
    for p in pts[1:-1]:
        pygame.draw.circle(img, (150, 158, 170), p, 4)


def _lamp(img, x, y):
    pygame.draw.line(img, (60, 60, 64), (x, y - 14), (x, y - 4), 2)
    pygame.draw.polygon(img, (236, 222, 180), [(x - 9, y + 4), (x + 9, y + 4), (x + 5, y - 4), (x - 5, y - 4)])
    pygame.draw.circle(img, (255, 244, 200), (x, y + 5), 3)


def build_static():
    img = pygame.Surface((W, H), pygame.SRCALPHA)

    # ---- garden ground (the house sits on it too)
    pygame.draw.rect(img, (104, 80, 60), (0, GROUND, W, H - GROUND))
    for i in range(0, W, 9):
        pygame.draw.circle(img, (90, 68, 52), (i + (i * 7) % 5, GROUND + 8 + (i * 13) % 9), 2)
    pygame.draw.rect(img, (86, 158, 74), (0, GROUND - 4, W, 7))

    # ---- back walls
    _tiles(img, (14, 62, 182, 152), 14, (204, 228, 238), (172, 202, 216))                 # bathroom
    pygame.draw.rect(img, (214, 208, 198), (204, 62, 182, 152))                           # laundry
    for x in range(208, 386, 6):
        pygame.draw.line(img, (208, 202, 192), (x, 62), (x, 213))
    pygame.draw.rect(img, (238, 222, 190), (14, 222, 208, 162))                           # kitchen
    pygame.draw.rect(img, (192, 212, 186), (230, 222, 156, 162))                          # living room
    pygame.draw.rect(img, (174, 196, 168), (230, 330, 156, 54))
    pygame.draw.line(img, (150, 172, 146), (230, 330), (386, 330), 3)

    # ---- floors (thin visible strip)
    _checker(img, (14, 208, 182, 6), 6, (236, 240, 244), (200, 210, 220))
    pygame.draw.rect(img, (172, 172, 180), (204, 208, 182, 6))
    _checker(img, (14, 378, 208, 6), 6, (232, 232, 232), (70, 70, 80))
    pygame.draw.rect(img, (156, 108, 68), (230, 378, 156, 6))
    for x in range(236, 386, 22):
        pygame.draw.line(img, (126, 86, 54), (x, 378), (x, 383))

    # ---- kitchen backsplash & windows
    _tiles(img, (14, 272, 208, 42), 10, (246, 242, 234), (222, 214, 204))
    _window(img, 318, 86, 58, 50)                                                         # laundry
    _window(img, 104, 236, 52, 46)                                                        # kitchen
    _window(img, 248, 244, 44, 48, curtains=(186, 70, 78))                                # living room

    # ---- plumbing from the rooftop tank
    _pipe(img, [(300, 40), (300, 70)])
    _pipe(img, [(24, 70), (378, 70)])
    _pipe(img, [(70, 70), (70, 98)])
    _pipe(img, [(160, 70), (160, 148)])
    _pipe(img, [(288, 70), (288, 138)])
    _pipe(img, [(200, 70), (200, 228)])
    _pipe(img, [(24, 228), (402, 228), (402, 350), (412, 350)])
    _pipe(img, [(161, 228), (161, 300), (144, 300)])
    _pipe(img, [(238, 228), (238, 328), (246, 328)])

    # ---- bathroom
    pygame.draw.rect(img, (246, 248, 250), (22, 204, 72, 7), border_radius=2)             # shower tray
    pygame.draw.ellipse(img, (160, 170, 180), (52, 205, 12, 4))
    pygame.draw.line(img, METAL, (70, 98), (58, 104), 4)                                  # shower arm
    pygame.draw.ellipse(img, (200, 208, 218), (44, 102, 26, 9))
    pygame.draw.circle(img, METAL, (78, 150), 5)                                          # mixer knob
    _overlay(img, (94, 96, 5, 108), (220, 240, 252, 120))                                 # glass panel
    pygame.draw.line(img, (240, 250, 255), (94, 96), (94, 203), 1)
    pygame.draw.rect(img, (250, 250, 252), (128, 148, 34, 28), border_radius=5)           # cistern
    pygame.draw.rect(img, (200, 206, 214), (128, 148, 34, 28), 1, border_radius=5)
    pygame.draw.circle(img, (190, 196, 206), (145, 153), 3)
    pygame.draw.ellipse(img, (250, 250, 252), (116, 174, 54, 22))                        # bowl
    pygame.draw.ellipse(img, (200, 206, 214), (116, 174, 54, 22), 1)
    pygame.draw.polygon(img, (250, 250, 252), [(132, 190), (156, 190), (152, 212), (136, 212)])
    pygame.draw.rect(img, (170, 176, 186), (176, 124, 16, 3))                             # towel rail
    pygame.draw.rect(img, (96, 170, 140), (178, 127, 12, 30), border_radius=3)

    # ---- laundry
    pygame.draw.rect(img, (148, 108, 72), (212, 110, 96, 5))                              # shelf
    for i, c in enumerate(((80, 170, 230), (236, 120, 150), (250, 206, 80), (130, 200, 120))):
        pygame.draw.rect(img, c, (218 + i * 22, 94, 14, 16), border_radius=3)
        pygame.draw.rect(img, ui.mix(c, WHITE, 0.4), (221 + i * 22, 90, 8, 5), border_radius=2)
    pygame.draw.rect(img, (236, 238, 242), (220, 138, 70, 76), border_radius=6)           # washer
    pygame.draw.rect(img, (184, 190, 200), (220, 138, 70, 76), 2, border_radius=6)
    pygame.draw.rect(img, (214, 218, 226), (222, 140, 66, 13), border_radius=4)
    pygame.draw.circle(img, (150, 158, 172), (278, 146), 4)
    pygame.draw.rect(img, (90, 200, 120), (228, 144, 12, 4), border_radius=2)
    pygame.draw.circle(img, (94, 104, 120), (255, 183), 23)
    pygame.draw.circle(img, (200, 206, 216), (255, 183), 23, 3)
    pygame.draw.circle(img, (120, 168, 206), (255, 183), 16)
    pygame.draw.rect(img, (186, 146, 94), (320, 184, 36, 30), border_radius=4)            # basket
    for y in range(188, 212, 6):
        pygame.draw.line(img, (160, 122, 76), (322, y), (354, y))

    # ---- kitchen
    pygame.draw.rect(img, (176, 182, 190), (48, 228, 20, 22))                             # hood chimney
    pygame.draw.polygon(img, (190, 196, 204), [(22, 268), (92, 268), (78, 250), (36, 250)])
    pygame.draw.line(img, (150, 156, 164), (22, 268), (92, 268), 2)
    pygame.draw.rect(img, (178, 128, 82), (168, 236, 52, 36), border_radius=3)            # wall cabinet
    pygame.draw.line(img, (140, 98, 60), (194, 238), (194, 270), 2)
    pygame.draw.circle(img, (230, 200, 140), (190, 262), 2)
    pygame.draw.circle(img, (230, 200, 140), (198, 262), 2)
    pygame.draw.rect(img, (186, 136, 88), (14, 320, 208, 58))                             # base cabinets
    for x in (96, 160):
        pygame.draw.line(img, (150, 106, 66), (x, 322), (x, 376), 2)
    for x in (128, 190):
        pygame.draw.circle(img, (236, 206, 150), (x, 334), 3)
    pygame.draw.rect(img, (60, 62, 70), (20, 326, 70, 46), border_radius=4)               # oven
    pygame.draw.rect(img, (30, 32, 40), (26, 338, 58, 28), border_radius=3)
    pygame.draw.line(img, (200, 206, 214), (28, 331), (82, 331), 3)
    pygame.draw.rect(img, (74, 76, 84), (12, 314, 212, 7), border_radius=2)               # worktop
    pygame.draw.line(img, (120, 122, 132), (12, 314), (224, 314), 1)
    for bx in (34, 64):                                                                   # hob
        pygame.draw.ellipse(img, (30, 30, 34), (bx - 12, 309, 24, 6))
    pygame.draw.rect(img, (190, 196, 206), (58, 300, 30, 10), border_radius=3)            # pan
    pygame.draw.line(img, (60, 60, 66), (88, 304), (100, 302), 3)
    pygame.draw.rect(img, (52, 56, 64), (104, 313, 52, 4))                                # sink basin
    pygame.draw.arc(img, METAL, (128, 296, 18, 18), 0, math.pi, 3)                        # tap spout
    pygame.draw.rect(img, (246, 246, 248), (172, 290, 40, 24), border_radius=8)           # rice cooker
    pygame.draw.ellipse(img, (226, 228, 232), (172, 282, 40, 14))
    pygame.draw.rect(img, (120, 200, 255), (186, 302, 12, 5), border_radius=2)

    # ---- living room
    pygame.draw.rect(img, (246, 248, 250), (300, 234, 78, 22), border_radius=6)           # AC unit
    for k in range(3):
        pygame.draw.line(img, (190, 198, 208), (306, 248 + k * 3), (372, 248 + k * 3))
    pygame.draw.circle(img, (90, 200, 120), (370, 240), 2)
    pygame.draw.line(img, (170, 176, 186), (374, 256), (374, 360), 2)                     # drain tube
    ui.bucket(img, 372, 372, 22, None)
    pygame.draw.rect(img, (70, 98, 150), (296, 352, 66, 26), border_radius=6)             # sofa
    pygame.draw.rect(img, (86, 116, 170), (300, 338, 58, 20), border_radius=6)
    pygame.draw.rect(img, (62, 88, 136), (292, 346, 10, 32), border_radius=4)
    pygame.draw.rect(img, (62, 88, 136), (356, 346, 10, 32), border_radius=4)
    pygame.draw.rect(img, (240, 200, 90), (306, 342, 14, 12), border_radius=4)
    pygame.draw.ellipse(img, (176, 92, 84), (250, 378, 110, 6))                           # rug
    pygame.draw.polygon(img, (60, 130, 220), [(246, 362), (274, 362), (270, 384), (250, 384)])   # mop bucket
    pygame.draw.line(img, (40, 100, 190), (246, 362), (274, 362), 3)
    pygame.draw.line(img, (196, 156, 104), (262, 364), (284, 300), 3)                     # mop handle

    # ---- structure (cut sections frame the rooms)
    concrete, edge = (156, 152, 150), (110, 106, 104)
    for r in ((6, 62, 8, 322), (386, 62, 8, 322), (196, 62, 8, 152), (222, 222, 8, 162),
              (2, 52, 396, 10), (6, 214, 388, 8), (2, 384, 396, 10)):
        pygame.draw.rect(img, concrete, r)
        pygame.draw.rect(img, edge, r, 1)
    pygame.draw.line(img, (196, 192, 188), (2, 52), (397, 52), 2)
    pygame.draw.rect(img, concrete, (2, 40, 7, 12))                                       # parapet
    pygame.draw.rect(img, concrete, (391, 40, 7, 12))

    # ---- rooftop tank
    pygame.draw.rect(img, (70, 74, 82), (284, 38, 76, 4))
    for lx in (290, 352):
        pygame.draw.rect(img, (70, 74, 82), (lx, 42, 4, 10))
    pygame.draw.rect(img, (40, 44, 52), (288, 6, 66, 33), border_radius=7)
    for y in (14, 22, 30):
        pygame.draw.line(img, (62, 68, 80), (290, y), (351, y), 2)
    pygame.draw.rect(img, (84, 92, 106), (296, 9, 6, 27), border_radius=3)
    pygame.draw.ellipse(img, (62, 68, 80), (304, 1, 34, 9))
    pygame.draw.rect(img, (16, 20, 26), (342, 9, 6, 27), border_radius=2)                # level window

    for x, y in LAMPS:
        _lamp(img, x, y)

    # ---- garden
    for x in range(410, W, 12):                                                           # fence
        pygame.draw.polygon(img, (226, 204, 166), [(x, GROUND), (x, 338), (x + 4, 332), (x + 8, 338), (x + 8, GROUND)])
        pygame.draw.line(img, (196, 174, 136), (x + 8, 338), (x + 8, GROUND), 1)
    for y in (346, 374):
        pygame.draw.rect(img, (206, 184, 146), (406, y, W - 406, 4))
    pygame.draw.rect(img, (98, 70, 48), (512, 290, 10, 104))                              # tree
    for cx, cy, r in ((516, 270, 26), (498, 284, 20), (532, 288, 18), (514, 250, 20)):
        pygame.draw.circle(img, (60, 132, 70), (cx, cy), r)
    for cx, cy, r in ((508, 262, 10), (524, 278, 8)):
        pygame.draw.circle(img, (84, 160, 86), (cx, cy), r)
    pygame.draw.rect(img, (150, 158, 170), (410, 344, 8, 12), border_radius=2)            # garden tap
    pygame.draw.ellipse(img, (60, 150, 80), (412, 386, 34, 8), 3)                         # hose
    pygame.draw.rect(img, (92, 64, 44), (404, 382, 108, 12), border_radius=4)             # flower bed
    return img


_static = None


def static():
    global _static
    if _static is None:
        img = build_static()
        try:
            img = img.convert_alpha()        # faster blits once a display exists
        except pygame.error:
            pass
        _static = img
    return _static


# =====================================================================
# live layers
# =====================================================================
_glows = {}


def _lamp_glow(level):
    img = _glows.get(level)
    if img is None:
        w, h = 150, 120
        img = pygame.Surface((w, h)).convert()
        img.fill((0, 0, 0))
        k = level / 4.0
        for i in range(14, 0, -1):
            f = i / 14.0
            col = (int(120 * k * (1 - f) ** 1.3), int(84 * k * (1 - f) ** 1.3), int(40 * k * (1 - f) ** 1.3))
            pygame.draw.ellipse(img, col, (w / 2 - w / 2 * f, 10 + (h - 10) / 2 - (h - 10) / 2 * f, w * f, (h - 10) * f))
        _glows[level] = img
    return img


def _sky(surf, hour, t, rain):
    top, bot = ui.sky_colors(hour)
    if rain:
        top, bot = ui.mix(top, (70, 80, 96), 0.75), ui.mix(bot, (110, 120, 136), 0.7)
    for y in range(0, H, 12):
        pygame.draw.rect(surf, ui.mix(top, bot, y / H), (X0, Y0 + y, W, 12))
    night = ui.night_amount(hour)
    if night > 0.1 and not rain:
        for i in range(24):
            sx = X0 + (i * 97) % W
            sy = Y0 + (i * 37) % 150
            tw = 0.5 + 0.5 * math.sin(t * 2 + i)
            pygame.draw.circle(surf, ui.mix(top, (255, 255, 240), night * tw), (sx, sy), 1)
    frac = (hour - 6) / 13.0
    if not rain and frac <= 1.0:
        sx = X0 + 20 + frac * (W - 40)
        sy = Y0 + 50 - math.sin(frac * math.pi) * 40
        pygame.draw.circle(surf, (255, 236, 150), (int(sx), int(sy)), 14)
        pygame.draw.circle(surf, (255, 212, 90), (int(sx), int(sy)), 10)
    elif not rain:
        pygame.draw.circle(surf, (236, 236, 214), (X0 + W - 60, Y0 + 30), 11)
        pygame.draw.circle(surf, top, (X0 + W - 55, Y0 + 26), 10)
    cloud = (240, 244, 250) if not rain else (140, 148, 162)
    for i in range(3 if not rain else 6):
        cx = X0 - 40 + ((t * 6 + i * 191) % (W + 80))
        cy = Y0 + 18 + (i * 23) % 60
        for dx, dy, r in ((0, 0, 11), (13, -5, 14), (28, 0, 10), (14, 4, 10)):
            pygame.draw.circle(surf, cloud, (int(cx + dx), int(cy + dy)), r)


def _plants(surf, world, t, rain):
    rq = world.requests.get("garden")
    droop = (1.0 - rq.frac) if rq else 0.0
    base_y = Y0 + 384
    green = ui.mix((76, 176, 84), (170, 150, 70), droop)
    for i, bx in enumerate((420, 446, 474, 498)):
        x0 = X0 + bx
        h = 30 + (i % 2) * 10
        sway = math.sin(t * 2 + i) * 2 * (1 - droop)
        tip = (x0 + sway + droop * 8, base_y - h + droop * 14)
        pygame.draw.line(surf, (70, 140, 70), (x0, base_y), tip, 3)
        for k in range(3):
            ly = base_y - 8 - k * 9 + droop * k * 3
            for side in (-1, 1):
                end = (x0 + side * (10 - k) + sway * 0.5, ly - 4 + droop * 10)
                pygame.draw.line(surf, green, (x0 + sway * 0.3, ly), end, 4)
        petal = ui.mix((255, 120, 160), (170, 120, 90), droop) if i % 2 == 0 else ui.mix((255, 210, 80), (170, 140, 80), droop)
        pygame.draw.circle(surf, petal, (int(tip[0]), int(tip[1])), 6)
        pygame.draw.circle(surf, (255, 240, 200), (int(tip[0]), int(tip[1])), 2)


def _needs(surf, world, t):
    """Show what each waiting request looks like in the room."""
    if "sink" in world.requests:                         # dirty dishes piled up
        for k in range(4):
            pygame.draw.ellipse(surf, (236, 236, 240), (X0 + 108 + k * 3, Y0 + 306 - k * 4, 36, 7))
            pygame.draw.ellipse(surf, (190, 150, 110), (X0 + 118 + k * 3, Y0 + 307 - k * 4, 14, 3))
    if "washer" in world.requests:                       # laundry pile
        for k, c in enumerate(((220, 90, 90), (90, 130, 220), (240, 200, 90), (120, 190, 120))):
            pygame.draw.ellipse(surf, c, (X0 + 318 + k * 7, Y0 + 172 - (k % 2) * 6, 20, 14))
    if "mop" in world.requests:                          # muddy footprints
        for k in range(6):
            fx = X0 + 250 + k * 18
            pygame.draw.ellipse(surf, (110, 80, 50), (fx, Y0 + 378 + (k % 2), 9, 4))
        pygame.draw.ellipse(surf, (120, 88, 56), (X0 + 286, Y0 + 377, 40, 6))
    if "stove" in world.requests:                        # empty pan waiting
        pygame.draw.circle(surf, (255, 140, 60), (X0 + 73, Y0 + 296 + int(math.sin(t * 6) * 1)), 2)
    if "rice" in world.requests and int(t * 3) % 2 == 0:  # cooker light blinks: rice waiting
        pygame.draw.rect(surf, (255, 150, 60), (X0 + 186, Y0 + 302, 12, 5), border_radius=2)


def _anims(surf, anims, t):
    """Short animations after a task is done."""
    for st, left in anims.items():
        k = min(1.0, left / 0.4)
        if st == "shower":
            for i in range(7):
                x = X0 + 48 + i * 3.4
                y = Y0 + 112 + ((t * 260 + i * 23) % 90)
                pygame.draw.line(surf, WATER_LIGHT, (x, y), (x, y + 8), 2)
            for i in range(3):
                pygame.draw.circle(surf, (230, 240, 250), (X0 + 50 + i * 14, int(Y0 + 120 - ((t * 30 + i * 20) % 30))), 8)
        elif st == "toilet":
            rect = pygame.Rect(X0 + 124, Y0 + 178, 38, 12)
            pygame.draw.ellipse(surf, (110, 180, 240), rect)
            a = t * 14
            pygame.draw.arc(surf, WHITE, rect.inflate(-8, -4), a, a + 2.4, 2)
        elif st == "washer":
            for i in range(3):
                a = t * 9 + i * 2.1
                pygame.draw.line(surf, WHITE, (X0 + 255, Y0 + 183),
                                 (X0 + 255 + math.cos(a) * 14, Y0 + 183 + math.sin(a) * 14), 2)
            pygame.draw.circle(surf, (210, 240, 255), (X0 + 250 + int(math.sin(t * 7) * 6), Y0 + 188), 3)
        elif st in ("sink", "rice"):
            y0, y1 = Y0 + 306, Y0 + 314
            pygame.draw.line(surf, WATER_LIGHT, (X0 + 130, y0), (X0 + 130, y1), 3)
            if st == "rice":
                for i in range(3):
                    sy = Y0 + 280 - ((t * 40 + i * 12) % 30)
                    pygame.draw.circle(surf, (236, 240, 246), (X0 + 186 + i * 6, int(sy)), 4)
        elif st == "stove":
            for i in range(4):
                fh = 6 + 3 * math.sin(t * 14 + i)
                fx = X0 + 64 + i * 6
                pygame.draw.polygon(surf, (255, 150, 50), [(fx - 3, Y0 + 310), (fx + 3, Y0 + 310), (fx, Y0 + 310 - fh)])
            for i in range(3):
                pygame.draw.circle(surf, (236, 240, 246), (X0 + 70 + i * 6, int(Y0 + 292 - ((t * 36 + i * 11) % 26))), 4)
        elif st == "mop":
            for i in range(5):
                sx = X0 + 252 + i * 22
                s = 3 * k * (0.5 + 0.5 * math.sin(t * 10 + i))
                pygame.draw.line(surf, WHITE, (sx - s, Y0 + 378), (sx + s, Y0 + 378), 2)
                pygame.draw.line(surf, WHITE, (sx, Y0 + 378 - s), (sx, Y0 + 378 + s), 2)
        elif st == "garden":
            for i in range(10):
                dx = X0 + 418 + (i * 37) % 90
                dy = Y0 + 330 + ((t * 160 + i * 17) % 50)
                pygame.draw.line(surf, WATER_LIGHT, (dx, dy), (dx - 2, dy + 6), 2)


def _leaks(surf, world, t):
    slow = 0.5 if "leak_sensor" in world.up else 1.0
    for st, lk in world.leaks.items():
        lx, ly = leak_pos(st)
        fy = floor_y(st)
        span = max(1, fy - ly - 6)
        kind = getattr(lk, "kind", "spray")
        if kind == "drip":                       # slow single drops
            for i in range(2):
                yy = ly + 10 + ((t * 70 * (0.6 + slow * 0.4) + i * span / 2) % span)
                ui.drop(surf, lx, yy, 3, WATER_LIGHT)
        elif kind == "tap":                      # a steady stream
            pygame.draw.line(surf, WATER_LIGHT, (lx, ly + 8), (lx, fy - 4), 3)
            pygame.draw.line(surf, (220, 240, 255), (lx - 1, ly + 8), (lx - 1, fy - 4), 1)
        else:                                    # spray: a jet fanning out sideways
            for i in range(3):
                yy = ly + 10 + ((t * 110 * (0.6 + slow * 0.4) + i * 23) % span)
                ui.drop(surf, lx + (i - 1) * 4, yy, 3, WATER_LIGHT)
            for j in (0, 1):
                for i in range(6):
                    ph = (t * 2.2 + i * 0.17 + j * 0.08) % 1.0
                    sx = lx + 8 + ph * (30 - j * 8)
                    sy = ly - 2 - math.sin(ph * math.pi) * (16 - j * 8) + ph * 22
                    pygame.draw.circle(surf, (190, 230, 255), (int(sx), int(sy)), 2)
        if getattr(lk, "caught", None) is not None:
            continue                             # the catch bucket takes it: no puddle growing
        pw = min(70, 16 + lk.lost * 3)
        pygame.draw.ellipse(surf, WATER_DARK, (lx - pw / 2, fy - 5, pw, 8))
        pygame.draw.ellipse(surf, WATER_C, (lx - pw / 2 + 4, fy - 4, pw - 8, 4))


def _ac_drip(surf, world, t):
    if world.ac_ready:
        for i in range(2):
            yy = Y0 + 262 + ((t * 90 + i * 50) % 100)
            ui.drop(surf, X0 + 374, yy, 3, WATER_LIGHT)
        pygame.draw.ellipse(surf, WATER_LIGHT, (X0 + 364, Y0 + 364, 16, 5))


def _weather(surf, cfg, t):
    if cfg.get("rain"):
        for i in range(90):
            x = X0 + ((i * 53 + t * 90) % (W + 40)) - 20
            y = Y0 + ((i * 97 + t * 520) % H)
            lx, ly = x - X0, y - Y0
            if 0 < lx < 400 and 36 < ly < GROUND:
                continue                                  # it doesn't rain indoors
            pygame.draw.line(surf, (176, 204, 236), (x, y), (x - 4, y + 11), 1)
    if cfg.get("heat"):
        img = ui.tint(W, H, (255, 140, 40), 0)
        img.set_alpha(int(24 + 8 * math.sin(t * 1.5)))
        surf.blit(img, RECT.topleft)


def draw(surf, world, t, cfg, anims):
    old = surf.get_clip()
    surf.set_clip(RECT)
    rain = bool(cfg.get("rain"))
    _sky(surf, world.hour, t, rain)
    surf.blit(static(), RECT.topleft)
    lvl = max(0.0, min(1.0, world.tank / world.capacity))                 # rooftop tank gauge
    gh = int(25 * lvl)
    if gh > 0:
        pygame.draw.rect(surf, WATER_C, (X0 + 343, Y0 + 10 + 25 - gh, 4, gh))
    _needs(surf, world, t)
    _plants(surf, world, t, rain)
    _anims(surf, anims, t)
    _ac_drip(surf, world, t)
    _leaks(surf, world, t)
    _weather(surf, cfg, t)
    night = ui.night_amount(world.hour)
    if night > 0.02:
        shade = ui.tint(W, H, (6, 10, 34), 0)
        shade.set_alpha(int(night * 120))
        surf.blit(shade, RECT.topleft)
        glow = _lamp_glow(max(1, min(4, int(night * 4 + 0.5))))
        for lx, ly in LAMPS:
            surf.blit(glow, (X0 + lx - 75, Y0 + ly - 6), special_flags=pygame.BLEND_RGB_ADD)
    surf.set_clip(old)
