"""All screens of AquaDay: menu, briefing, play, summary, shop, help, leaderboard..."""
import math

import pygame

import art
import daily
import house
import ui
import save as savemod
from settings import (WIDTH, HEIGHT, WHITE, MUTED, DIM, ACCENT, PANEL, PANEL_LIGHT, PANEL_DARK,
                      WATER_C, WATER_DARK, WATER_LIGHT, GOOD, WARN, BAD, GOLD, METAL, BLACK,
                      DAY_START_HOUR, DAY_END_HOUR, TANK_CAPACITY, HOURS_PER_SECOND, FLOW_SECONDS)
from data import (DAYS, TASKS, STATIONS, STATION_NAMES, ROOM_COLORS, WATER, UPGRADES,
                  ACHIEVEMENTS, HACKS, HACK_CLUES, TOOLS, TOOL_BY_ID, LEAK_KINDS, unlocked_tools, combo_mult)
from settings import CATCH_LITRES
from world import World


def fmt_hour(h):
    hh = int(h)
    mm = int(round((h - hh) * 60))
    if mm == 60:
        hh, mm = hh + 1, 0
    return "%d:%02d" % (hh, mm)


def fmt_mult(m):
    return ("%.1f" % m).rstrip("0").rstrip(".")


HACK_COLOR = (190, 160, 255)
DAILY_COLOR = (214, 112, 44)


def arrow(surf, a, b, color, t, width=6, gap=22):
    """Animated dashed arrow from a to b (dashes flow towards b)."""
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    dist = math.hypot(dx, dy)
    if dist < 30:
        return
    ux, uy = dx / dist, dy / dist
    end = dist - gap
    seg = 20
    for ink, wd in (((14, 18, 28), width + 4), (color, width)):
        d = (t * 70) % seg
        while d < end - 18:
            e = min(d + 11, end - 18)
            pygame.draw.line(surf, ink, (ax + ux * d, ay + uy * d), (ax + ux * e, ay + uy * e), wd)
            d += seg
        tip = (ax + ux * end, ay + uy * end)
        base = (tip[0] - ux * 20, tip[1] - uy * 20)
        px, py = -uy, ux
        grow = 2 if ink != color else 0
        pygame.draw.polygon(surf, ink, [(tip[0] + ux * grow, tip[1] + uy * grow),
                                        (base[0] + px * (11 + grow), base[1] + py * (11 + grow)),
                                        (base[0] - px * (11 + grow), base[1] - py * (11 + grow))])


def tool_icon(surf, tid, cx, cy, s=26, bg=PANEL_LIGHT):
    """Wrench, plumber's tape roll or catch bucket, drawn in code."""
    cx, cy = int(cx), int(cy)
    if tid == "wrench":
        steel, dark = (196, 206, 220), (70, 80, 96)
        a, b = (cx - s * 0.42, cy + s * 0.42), (cx + s * 0.18, cy - s * 0.18)
        pygame.draw.line(surf, dark, a, b, max(3, int(s * 0.3)))
        pygame.draw.line(surf, steel, a, b, max(2, int(s * 0.2)))
        jx, jy = int(cx + s * 0.26), int(cy - s * 0.26)
        pygame.draw.circle(surf, dark, (jx, jy), int(s * 0.3))
        pygame.draw.circle(surf, steel, (jx, jy), int(s * 0.25))
        pygame.draw.circle(surf, bg, (int(jx + s * 0.13), int(jy - s * 0.13)), int(s * 0.14))
        pygame.draw.circle(surf, dark, (int(a[0]), int(a[1])), max(2, int(s * 0.12)))
    elif tid == "tape":
        pygame.draw.polygon(surf, (236, 240, 246), [(cx + s * 0.1, cy + s * 0.34), (cx + s * 0.5, cy + s * 0.46),
                                                  (cx + s * 0.5, cy + s * 0.3), (cx + s * 0.2, cy + s * 0.18)])
        pygame.draw.circle(surf, (120, 130, 150), (cx, cy), int(s * 0.44))
        pygame.draw.circle(surf, (240, 244, 250), (cx, cy), int(s * 0.4))
        pygame.draw.circle(surf, (210, 216, 228), (cx, cy), int(s * 0.3), 1)
        pygame.draw.circle(surf, (150, 110, 70), (cx, cy), int(s * 0.2))
        pygame.draw.circle(surf, bg, (cx, cy), int(s * 0.12))
    else:
        ui.bucket(surf, cx, cy + int(s * 0.12), int(s * 1.05), WATER["clear"]["color"])


def padlock(surf, cx, cy, col):
    pygame.draw.arc(surf, col, (cx - 6, cy - 12, 12, 14), 0, math.pi, 2)
    pygame.draw.rect(surf, col, (cx - 8, cy - 4, 16, 12), border_radius=3)
    pygame.draw.circle(surf, (20, 28, 40), (cx, cy + 2), 2)


def log_icon(surf, ch, cx, cy, r=9):
    """Small icon for one event of a run (share-card timeline)."""
    cx, cy = int(cx), int(cy)
    if ch == "s":
        ui.star(surf, cx, cy, r + 2, GOLD)
        return
    if ch == "c":
        ui.bucket(surf, cx, cy + 2, 18, WATER["clear"]["color"])
        return
    col = {"r": GOOD, "f": WATER_C, "x": GOLD, "m": BAD, "h": HACK_COLOR}.get(ch, MUTED)
    pygame.draw.circle(surf, ui.mix(col, BLACK, 0.45), (cx, cy), r + 1)
    pygame.draw.circle(surf, col, (cx, cy), r)
    ink = (16, 22, 34)
    if ch == "r":                       # two chasing arrows
        pygame.draw.arc(surf, ink, (cx - 5, cy - 5, 10, 10), 0.3, 2.9, 2)
        pygame.draw.arc(surf, ink, (cx - 5, cy - 5, 10, 10), 3.4, 6.0, 2)
    elif ch == "f":
        ui.drop(surf, cx, cy + 3, 3, WHITE)
    elif ch == "x":
        pygame.draw.line(surf, ink, (cx - 4, cy + 4), (cx + 3, cy - 3), 3)
        pygame.draw.circle(surf, ink, (cx + 3, cy - 3), 3, 1)
    elif ch == "m":
        pygame.draw.line(surf, WHITE, (cx - 4, cy - 4), (cx + 4, cy + 4), 2)
        pygame.draw.line(surf, WHITE, (cx + 4, cy - 4), (cx - 4, cy + 4), 2)
    elif ch == "h":
        pygame.draw.circle(surf, (255, 250, 210), (cx, cy - 1), 4)
        pygame.draw.line(surf, ink, (cx - 2, cy + 5), (cx + 2, cy + 5), 2)


class Scene:
    text_input = False

    def __init__(self, app):
        self.app = app
        self.buttons = []
        self.t = 0.0

    def handle(self, e):
        for b in list(self.buttons):
            if b.handle(e):
                self.app.audio.play("click")
                return True
        return False

    def update(self, dt):
        self.t += dt

    def draw(self, surf):
        pass

    def draw_buttons(self, surf):
        for b in self.buttons:
            b.draw(surf)


def credits_chip(surf, app, right, y):
    txt = str(app.save["credits"])
    w = ui.font(24, True).size(txt)[0] + 44
    r = pygame.Rect(0, 0, w, 32)
    r.topright = (right, y)
    ui.panel(surf, r, PANEL_DARK, 16, GOLD, 2)
    ui.drop(surf, r.x + 18, r.centery + 4, 7, GOLD)
    ui.text(surf, txt, (r.x + 32, r.centery), 24, GOLD, "midleft", bold=True)


# =====================================================================
# MENU
# =====================================================================
class MenuScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        s = app.save
        self.next_day = min(s["unlocked"], len(DAYS)) - 1
        d = DAYS[self.next_day]
        self.daily = daily.info()
        ds = daily.state(s)
        if daily.played_today(s, self.daily):
            dsub = "Played! Best {:,}".format(ds["best"]) + ("  -  %d-day streak" % ds["streak"] if ds["streak"] > 1 else "")
        else:
            dsub = "Same crisis for everyone today"
        self.buttons = [
            ui.Button((330, 190, 300, 64), "PLAY", self.play, GOOD, 34,
                      sub="Day %d: %s" % (self.next_day + 1, d["title"])),
            ui.Button((330, 262, 300, 52), "TODAY'S CRISIS #%d" % self.daily["num"], self.play_daily, DAILY_COLOR, 26, sub=dsub),
            ui.Button((330, 322, 146, 44), "UPGRADE SHOP", lambda: app.change(ShopScene(app)), WATER_DARK, 20),
            ui.Button((484, 322, 146, 44), "HOW TO PLAY", lambda: app.change(HowToScene(app)), WATER_DARK, 20),
            ui.Button((330, 374, 146, 44), "LEADERBOARD", lambda: app.change(LeaderboardScene(app)), (96, 82, 156), 20),
            ui.Button((484, 374, 146, 44), "ACHIEVEMENTS", lambda: app.change(AchievementsScene(app)), (96, 82, 156), 20),
        ]
        self.community = None              # litres saved by every player (from the leaderboard)
        self.comm_disp = 0.0
        self.board_t = 0.0
        savemod.request_leaderboard()
        self.read_board()
        self.name_rect = pygame.Rect(14, 12, 250, 34)
        self.badges = []
        for i in range(len(DAYS)):
            r = pygame.Rect(0, 0, 50, 50)
            r.center = (480 + (i - 3) * 68, 466)
            self.badges.append(r)

    def play(self):
        if not self.app.save["hints"]:
            self.app.change(PlayScene(self.app, self.next_day))     # brand new: learn by playing
        else:
            self.app.change(BriefingScene(self.app, self.next_day))

    def play_daily(self):
        self.app.change(PlayScene(self.app, self.daily["base"], daily_info=self.daily))

    def read_board(self):
        b = savemod.read_leaderboard()
        if b and b.get("community_litres") is not None:
            self.community = int(b["community_litres"])

    def update(self, dt):
        super().update(dt)
        self.board_t += dt
        if self.board_t >= 1.0 and self.t < 15:
            self.board_t = 0.0
            self.read_board()
        if self.community is not None and self.comm_disp < self.community:
            self.comm_disp = min(float(self.community), self.comm_disp + max(60.0, self.community) * dt * 0.7)

    def draw_community(self, surf):
        if not self.community:
            return
        txt = "COMMUNITY WATER SAVED: {:,} L".format(int(self.comm_disp))
        pr = pygame.Rect(0, 0, ui.font(21, True).size(txt)[0] + 58, 34)
        pr.midtop = (480, 10)
        pulse = (math.sin(self.t * 2.4) + 1) / 2
        g = ui.glow(pr.w, pr.h, WATER_LIGHT, 17, 12)
        g.set_alpha(int(110 + 110 * pulse))
        surf.blit(g, (pr.x - 12, pr.y - 12))
        ui.panel(surf, pr, PANEL_DARK, 17, ui.mix(WATER_LIGHT, WHITE, pulse * 0.5), 2)
        ui.drop(surf, pr.x + 21, pr.centery + 5, 7, WATER_C)
        ui.text_outline(surf, txt, (pr.x + 38, pr.centery), 21, WHITE, "midleft")

    def handle(self, e):
        if super().handle(e):
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.name_rect.collidepoint(e.pos):
                self.app.audio.play("click")
                self.app.change(NameScene(self.app))
                return True
            for i, r in enumerate(self.badges):
                if r.collidepoint(e.pos) and i < self.app.save["unlocked"]:
                    self.app.audio.play("click")
                    self.app.change(BriefingScene(self.app, i))
                    return True
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.play()
            return True
        return False

    def draw(self, surf):
        ui.background(surf, self.t)
        art.menu_scene(surf, self.t)
        s = self.app.save
        bob = math.sin(self.t * 2) * 4
        title = ui.render_gradient("AquaDay", 112, (214, 244, 255), (40, 140, 255))
        ui.drop(surf, 494 - title.get_width() // 2, 108 + bob, 24, WATER_C, outline=ui.OUTLINE)
        ui.text_gradient(surf, "AquaDay", (510, 92 + bob), 112, (214, 244, 255), (40, 140, 255))
        ui.text_outline(surf, "One tank. One family. Make every drop count.", (480, 160), 28, WATER_LIGHT, "center", bold=False)
        self.draw_buttons(surf)
        self.draw_community(surf)

        # player name chip
        hover = self.name_rect.collidepoint(pygame.mouse.get_pos())
        ui.panel(surf, self.name_rect, PANEL_LIGHT if hover else PANEL_DARK, 16, WATER_DARK, 2)
        ui.text(surf, "Player: " + s["name"], (self.name_rect.x + 14, self.name_rect.centery), 20, WHITE, "midleft")
        ui.text(surf, "edit", (self.name_rect.right - 12, self.name_rect.centery), 16, MUTED, "midright")
        credits_chip(surf, self.app, WIDTH - 14, 12)
        ui.text(surf, "Water reused so far: %d L" % s["totals"]["saved"], (WIDTH - 14, 52), 18, MUTED, "topright")
        ui.text(surf, "Water hacks found: %d / %d" % (len(s["hacks"]), len(HACKS)), (WIDTH - 14, 72), 18,
                HACK_COLOR if s["hacks"] else MUTED, "topright")

        # week badges
        ui.text(surf, "THE WEEK", (480, 433), 16, MUTED, "center", bold=True)
        for i, r in enumerate(self.badges):
            unlocked = i < s["unlocked"]
            col = WATER_DARK if unlocked else (40, 50, 64)
            if i == self.next_day:
                col = GOOD
            hover = unlocked and r.collidepoint(pygame.mouse.get_pos())
            pygame.draw.circle(surf, ui.brighten(col, 25) if hover else col, r.center, 22)
            pygame.draw.circle(surf, WHITE if unlocked else DIM, r.center, 22, 2)
            ui.text(surf, DAYS[i]["name"][:3].upper(), r.center, 17, WHITE if unlocked else DIM, "center", bold=True)
            for k in range(3):
                ui.star(surf, r.centerx - 12 + k * 12, r.bottom + 6, 5, GOLD if k < s["stars"][i] else (50, 62, 78))
        ui.text(surf, "M: mute   Esc: pause", (14, HEIGHT - 22), 16, DIM)


# =====================================================================
# NAME ENTRY
# =====================================================================
class NameScene(Scene):
    text_input = True

    def __init__(self, app):
        super().__init__(app)
        self.field = ui.TextField(app.save["name"], 14)
        self.buttons = [
            ui.Button((380, 330, 200, 50), "SAVE", self.confirm, GOOD, 26),
        ]

    def confirm(self):
        name = self.field.text.strip()[:14] or "Player"
        self.app.save["name"] = name
        self.app.save["name_set"] = True
        self.app.persist()
        if savemod.campaign_score(self.app.save) > 0:
            savemod.submit_score(self.app.save)
        self.app.change(MenuScene(self.app))

    def handle(self, e):
        if super().handle(e):
            return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.change(MenuScene(self.app))
            return True
        result = self.field.handle(e)
        if result == "submit":
            self.confirm()
        return bool(result)

    def draw(self, surf):
        ui.background(surf, self.t)
        ui.text_outline(surf, "What's your name?", (480, 170), 48, WHITE, "center")
        ui.text(surf, "It appears on the leaderboard.", (480, 212), 22, MUTED, "center")
        box = pygame.Rect(280, 248, 400, 60)
        ui.panel(surf, box, PANEL_DARK, 12, WATER_C, 3)
        caret = "|" if int(self.t * 2) % 2 == 0 else " "
        ui.text_outline(surf, self.field.text + caret, (box.x + 20, box.centery), 36, WHITE, "midleft")
        self.draw_buttons(surf)


# =====================================================================
# HOW TO PLAY
# =====================================================================
HOWTO = [
    ("TASKS", "shower", "Family members ask for water in speech bubbles. Click the bubble before its timer runs out. "
                        "Missed tasks upset the family - at 0% mood the day is over."),
    ("THE TANK", "tank", "One tank for the whole day. Mains water only flows at set hours: keep the valve "
                         "open to fill up, but close it (Space) before it overflows."),
    ("REUSE WATER", "bucket", "Washing rice, laundry and bucket baths give used water. Drag a bucket onto a "
                              "bubble that accepts it: rice water -> plants, grey water -> mop or toilet."),
    ("LEAKS & SURPRISES", "leak", "Match the tool to the leak: WRENCH for a spraying joint, TAPE for a dripping "
                                  "washer. Earn points to unlock tools. Watch for surprise SMS!"),
    ("COMBOS & STREAKS", "star", "Reuse in a row for up to x3 points. 4 in a row starts a WATER SAVER STREAK: "
                                 "double points for 10 seconds!"),
    ("HACKS & DAILY", "garden", "Each new bucket + task combo is a Water Hack to discover. Play TODAY'S CRISIS: "
                                "the same day for everyone, then share it!"),
]


def mini_icon(surf, kind, cx, cy, t, s=1.0):
    """Small picture for help cards and shop medallions (s scales the bigger ones)."""
    if kind == "tank":
        r = pygame.Rect(0, 0, int(30 * s), int(40 * s))
        r.center = (cx, cy)
        pygame.draw.rect(surf, (16, 30, 46), r, border_radius=5)
        pygame.draw.rect(surf, WATER_C, (r.x, r.y + int(14 * s), r.w, r.h - int(14 * s)), border_radius=5)
        pygame.draw.rect(surf, METAL, r, 2, border_radius=5)
    elif kind == "bucket":
        ui.bucket(surf, cx, cy + 4, 40, WATER["rice"]["color"])
    elif kind == "leak":
        pygame.draw.circle(surf, BAD, (cx, cy), 16)
        ui.text(surf, "!", (cx, cy), 28, WHITE, "center", bold=True)
    elif kind == "star":
        ui.star(surf, cx, cy, 20, GOLD)
    elif kind == "drop":
        ui.drop(surf, cx, cy + 6, 12, WATER_C)
    elif kind == "valve":
        pygame.draw.circle(surf, METAL, (cx, cy), 16, 4)
        pygame.draw.line(surf, METAL, (cx - 16, cy), (cx + 16, cy), 4)
        pygame.draw.line(surf, METAL, (cx, cy - 16), (cx, cy + 16), 4)
    elif kind == "sensor":
        pygame.draw.circle(surf, (60, 70, 90), (cx, cy), 16)
        pygame.draw.circle(surf, GOOD if int(t * 2) % 2 else BAD, (cx, cy), 7)
    elif kind == "barrel":
        ui.station_icon(surf, "garden", cx, cy + 3, int(44 * s), t, extra=True)
    elif kind == "bucket2":
        ui.bucket(surf, cx - int(9 * s), cy + 4, int(28 * s), WATER["grey"]["color"])
        ui.bucket(surf, cx + int(11 * s), cy + 6, int(28 * s), WATER["clear"]["color"])
    else:
        ui.station_icon(surf, kind, cx, cy, int(44 * s), t, active=True, extra=(kind == "garden"))


class HowToScene(Scene):
    def __init__(self, app, then_day=None):
        super().__init__(app)
        self.then_day = then_day
        if then_day is not None:
            self.buttons = [ui.Button((360, 482, 240, 46), "GOT IT - LET'S GO", self.go, GOOD, 24)]
        else:
            self.buttons = [ui.Button((380, 482, 200, 46), "BACK", lambda: app.change(MenuScene(app)), WATER_DARK, 24)]

    def go(self):
        self.app.change(BriefingScene(self.app, self.then_day))

    def draw(self, surf):
        ui.background(surf, self.t, waves=False)
        ui.text_outline(surf, "HOW TO PLAY", (480, 40), 46, WHITE, "center")
        for i, (title, icon, body) in enumerate(HOWTO):
            c, r = i % 3, i // 3
            card = pygame.Rect(25 + c * 310, 80 + r * 188, 290, 176)
            ui.panel(surf, card, PANEL, 14, PANEL_LIGHT, 2)
            mini_icon(surf, icon, card.x + 32, card.y + 30, self.t)
            ui.text(surf, title, (card.x + 62, card.y + 22), 24, GOLD, bold=True)
            ui.text_block(surf, body, card.x + 14, card.y + 58, card.w - 28, 18, WHITE, 3)
        ui.text(surf, "Mouse: click / drag    1-4: pick bucket    Space: valve    R: retry    Esc: pause    M: mute",
                (480, 462), 18, MUTED, "center")
        self.draw_buttons(surf)


# =====================================================================
# BRIEFING
# =====================================================================
class BriefingScene(Scene):
    def __init__(self, app, day):
        super().__init__(app)
        self.day = day
        self.cfg = DAYS[day]
        self.buttons = [
            ui.Button((600, 474, 240, 52), "START DAY", self.start, GOOD, 30),
            ui.Button((420, 474, 160, 52), "SHOP", lambda: app.change(ShopScene(app, back=lambda: BriefingScene(app, day))), WATER_DARK, 24),
            ui.Button((120, 474, 150, 52), "BACK", lambda: app.change(MenuScene(app)), (84, 96, 118), 24),
        ]

    def start(self):
        self.app.change(PlayScene(self.app, self.day))

    def handle(self, e):
        if super().handle(e):
            return True
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.start()
            return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.change(MenuScene(self.app))
            return True
        return False

    def draw(self, surf):
        ui.background(surf, self.t)
        c = self.cfg
        p = pygame.Rect(80, 20, 800, 440)
        ui.panel(surf, p, PANEL, 18, PANEL_LIGHT, 2)
        ui.text(surf, "DAY %d  -  %s" % (self.day + 1, c["name"].upper()), (110, 40), 22, ACCENT, bold=True)
        ui.text_outline(surf, c["title"], (108, 62), 56, WHITE)
        credits_chip(surf, self.app, p.right - 24, 38)
        ui.text_block(surf, c["story"], 110, 112, 740, 22, MUTED)

        # left column - conditions
        ui.text(surf, "TODAY", (110, 170), 20, GOLD, bold=True)
        supply = ", ".join("%s-%s" % (fmt_hour(a), fmt_hour(b)) for a, b, _ in c["supply"]) or "none"
        lk = sum(c["leaks"]) / 2
        leak_txt = "very frequent" if lk < 1.8 else ("frequent" if lk < 2.6 else "occasional")
        rows = [
            ("tank", "Tank starts at %d / %d L" % (c["start"], TANK_CAPACITY)),
            ("valve", "Mains water: " + supply),
            ("leak", "Leaks: " + leak_txt),
        ]
        if c.get("ac"):
            rows.append(("drop", "AC drips clean water %s-%s" % (fmt_hour(c["ac"][0]), fmt_hour(c["ac"][1]))))
        if c.get("rain"):
            rows.append(("drop", "Rain! A bucket outside collects clean water"))
        y = 198
        for icon, txt in rows:
            if icon in ("drop", "tank"):
                ui.drop(surf, 122, y + 12, 6, WATER_C)
            elif icon == "leak":
                pygame.draw.circle(surf, BAD, (122, y + 8), 7)
            elif icon == "valve":
                pygame.draw.circle(surf, METAL, (122, y + 8), 7, 2)
            ui.text(surf, txt, (140, y), 20, WHITE)
            y += 28
        ups = [u["name"] for u in UPGRADES if u["id"] in self.app.save["upgrades"]]
        ui.text(surf, "UPGRADES", (110, y + 8), 16, MUTED, bold=True)
        ui.text_block(surf, ", ".join(ups) if ups else "None yet - visit the shop!", 110, y + 28, 360, 18, WHITE if ups else DIM)

        # right column - star goals
        ui.text(surf, "STAR GOALS", (500, 170), 20, GOLD, bold=True)
        goals = [
            "Keep the family happy until 22:00",
            "Waste at most %d L (leaks + overflow)" % c["waste_goal"],
            "Reuse water at least %d times" % c["reuse_goal"],
        ]
        for i, g in enumerate(goals):
            ui.star(surf, 514, 210 + i * 34, 10, GOLD)
            ui.text(surf, g, (532, 200 + i * 34), 20, WHITE)
        best = self.app.save["stars"][self.day]
        ui.text(surf, "Best:", (500, 306), 18, MUTED)
        for k in range(3):
            ui.star(surf, 560 + k * 22, 314, 9, GOLD if k < best else (60, 72, 90))

        lines = ui.wrap(c["tip"], 21, 740 - 96)          # card fits its text, text centred
        lh = ui.font(21).get_height() + 4
        th = len(lines) * lh - 4
        tip = pygame.Rect(110, 0, 740, max(50, th + 26))
        tip.centery = 408
        ui.panel(surf, tip, PANEL_DARK, 12, GOLD, 2)
        pill = pygame.Rect(tip.x + 14, 0, 50, 26)
        pill.centery = tip.centery
        pygame.draw.rect(surf, GOLD, pill, border_radius=13)
        ui.text(surf, "TIP", pill.center, 19, BLACK, "center", bold=True)
        y = tip.centery - th // 2
        for line in lines:
            ui.text(surf, line, (tip.x + 78, y), 21, WARN)
            y += lh
        self.draw_buttons(surf)


# =====================================================================
# PLAY
# =====================================================================
HUD_H = 58
TANK_PANEL = pygame.Rect(10, 66, 186, 406)
RIGHT_PANEL = pygame.Rect(756, 66, 194, 406)
BOTTOM_BAR = pygame.Rect(10, 480, 940, 52)
BUBBLE_INK = (30, 40, 62)

HINTS = {
    "task": "Someone needs water! Click their speech bubble (or the glowing spot) before the timer runs out.",
    "bucket": "Used water went into a bucket (right). Drag it onto a speech bubble that accepts it.",
    "reuse": "This task accepts reusable water! Use a bucket instead of tank water to save litres and build combos.",
    "leak": "LEAK! A spraying joint needs the WRENCH: drag it from the TOOLS tray onto the leak (tapping 5x works, slowly).",
    "drip": "DRIP! A worn washer needs PLUMBER'S TAPE - a wrench won't fix it.",
    "tools": "Tools fix a leak in one go and score more than tapping. Drag one from the TOOLS tray (keys 5-7).",
    "supply": "Mains water is filling the tank. Keep the valve open - but close it (Space) before it overflows!",
    "overflow": "Overflowing water is wasted. Close the valve when the tank is full, then reopen it later.",
    "ac": "The AC is dripping clean water into its bucket. Click COLLECT for a free bucket of clear water.",
}
COACH_KEYS = ("task", "bucket", "leak", "drip")  # first-time callouts with an arrow
LEAK_COLORS = {"spray": BAD, "drip": (52, 132, 232), "tap": (230, 170, 40)}
TOOL_KEYS = (pygame.K_5, pygame.K_6, pygame.K_7)
PLACE = {"plants": "plants", "mop": "floor", "flush": "toilet"}


class PlayScene(Scene):
    def __init__(self, app, day, daily_info=None):
        super().__init__(app)
        self.day = day
        self.daily = daily_info
        self.cfg = DAYS[day]
        self.points = savemod.campaign_score(app.save)
        if daily_info:      # same seed for everyone today, no upgrades, every tool, one extra twist
            self.world = World(day, (), seed=daily_info["seed"], known_hacks=app.save["hacks"], twists=daily.TWISTS,
                               tools=[t["id"] for t in TOOLS])
        else:
            self.world = World(day, app.save["upgrades"], known_hacks=app.save["hacks"],
                               tools=unlocked_tools(self.points))
        self.rects = {key: house.hot_rect(key) for key, label, room, c, r in STATIONS}
        self.anims = {}                 # station -> seconds left of its "in use" animation
        n = len(self.world.buckets)
        self.compact = n > 3                        # 4 buckets: shorter cards to fit the tool tray
        top, gap, hgt = (166, 50, 44) if self.compact else (170, 60, 52)
        self.slot_rects = [pygame.Rect(766, top + i * gap, 174, hgt) for i in range(n)]
        self.tool_rects = [pygame.Rect(766 + i * 60, 394, 54, 44) for i in range(len(TOOLS))]
        self.tool = None                # selected leak tool id
        self.tool_drag = None
        self.tool_was_selected = False
        self.valve_rect = pygame.Rect(TANK_PANEL.x + 12, TANK_PANEL.y + 306, TANK_PANEL.w - 24, 36)
        self.pause_rect = pygame.Rect(604, 14, 30, 30)

        self.drag = None
        self.drag_start = (0, 0)
        self.drag_moved = False
        self.drag_was_selected = False

        self.paused = False
        self.toasts = []
        self.hint = None
        self.hint_t = 0.0
        self.hint_queue = []
        self.combo_flash = 0.0
        self.end_t = None
        self.low_warned = False
        self.score_disp = 0.0
        self.score_pop = 0.0
        self.last_score = 0
        self.streak_flash = 0.0
        self.twist_card = None          # [key, title, text, age, until]
        self.coach = None               # first-time callout being shown
        self.coach_queue = []

        fr = house.RECT.inflate(12, 12)            # rounded frame that hides the picture's corners
        self.house_frame = pygame.Surface(fr.size, pygame.SRCALPHA)
        self.house_frame.fill(PANEL_DARK)
        pygame.draw.rect(self.house_frame, (0, 0, 0, 0), (6, 6, house.W, house.H), border_radius=10)
        pygame.draw.rect(self.house_frame, (58, 86, 120), (5, 5, house.W + 2, house.H + 2), 2, border_radius=11)
        self.strip_dark = pygame.Surface((220, 8), pygame.SRCALPHA)
        self.strip_dark.fill((4, 8, 18, 150))
        self.valve_angle = 0.0
        self.overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.overlay.fill((5, 10, 20, 195))
        self.pause_buttons = [
            ui.Button((380, 220, 200, 50), "RESUME", self.resume, GOOD, 26),
            ui.Button((380, 284, 200, 50), "RESTART (R)", self.restart, WATER_DARK, 24),
            ui.Button((380, 348, 200, 50), "QUIT TO MENU", self.quit, (120, 80, 90), 24),
        ]
        if daily_info:
            self.toast("DAILY CRISIS #%d - same leaks and surprises for everyone today!" % daily_info["num"], DAILY_COLOR)
        else:
            self.toast("Day %d: %s - make the tank last until 22:00!" % (day + 1, self.cfg["title"]), WATER_LIGHT)

    # ---------------------------------------------------------------- helpers
    def resume(self):
        self.paused = False

    def restart(self):
        self.app.change(PlayScene(self.app, self.day, self.daily))

    def quit(self):
        self.app.persist()
        self.app.change(MenuScene(self.app))

    def toast(self, text, color=WHITE):
        if self.toasts and self.toasts[0][0] == text:
            self.toasts[0][2] = 4.5
            return
        self.toasts.insert(0, [text, color, 4.5])
        del self.toasts[3:]

    def queue_hint(self, key):
        seen = self.app.save["hints"]
        if key in seen or key not in HINTS:
            return
        seen.append(key)
        self.hint_queue.append(key)

    def leak_pos(self, st):
        return house.leak_pos(st)

    def bubbles(self):
        """Stations currently showing a speech bubble, with its rect."""
        w = self.world
        out = [(st, house.bubble_rect(st)) for st in w.requests]
        if w.ac_ready:
            out.append(("ac", house.bubble_rect("ac")))
        return out

    def station_at(self, pos):
        for st, r in self.bubbles():          # bubbles sit on top of the picture
            if r.collidepoint(pos):
                return st
        for key, r in self.rects.items():
            if r.collidepoint(pos):
                return key
        return None

    def leak_at(self, pos, radius=22):
        for st in self.world.leaks:
            lx, ly = house.leak_pos(st)
            if math.hypot(pos[0] - lx, pos[1] - ly) <= radius:
                return st
        return None

    def pick_tool(self, i, toggle=True):
        tl = TOOLS[i]
        if tl["id"] not in self.world.tools:
            self.toast("%s unlocks at {:,} campaign points - you have {:,}.".format(tl["unlock"], self.points) % tl["name"], MUTED)
            self.app.audio.play("error")
            return False
        self.tool = None if (toggle and self.tool == tl["id"]) else tl["id"]
        self.world.select(None)
        self.app.audio.play("click")
        return True

    def apply_tool(self, st):
        if self.world.use_tool(st, self.tool):
            self.tool = None

    def target(self, st):
        """Best point to click for a station (its bubble if shown)."""
        for key, r in self.bubbles():
            if key == st:
                return r.center
        return self.rects[st].center

    def selected_water(self):
        w = self.world
        i = self.drag if self.drag is not None else w.selected
        if i is None or i >= len(w.buckets):
            return None
        return w.buckets[i]

    # ---------------------------------------------------------------- input
    def handle(self, e):
        if self.end_t is not None:
            return
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_ESCAPE, pygame.K_p):
                self.paused = not self.paused
                return
            if e.key == pygame.K_r:            # instant retry
                self.restart()
                return
            if self.paused:
                return
            keys = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4]
            if e.key in keys:
                i = keys.index(e.key)
                w = self.world
                w.select(None if w.selected == i else i)
                self.tool = None
                self.app.audio.play("click")
            elif e.key in TOOL_KEYS:
                self.pick_tool(TOOL_KEYS.index(e.key))
            elif e.key in (pygame.K_SPACE, pygame.K_v):
                self.world.toggle_valve()
            return
        if self.paused:
            for b in self.pause_buttons:
                if b.handle(e):
                    self.app.audio.play("click")
                    return
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.mouse_down(e.pos)
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.mouse_up(e.pos)
        elif e.type == pygame.MOUSEMOTION and (self.drag is not None or self.tool_drag is not None):
            if math.hypot(e.pos[0] - self.drag_start[0], e.pos[1] - self.drag_start[1]) > 8:
                self.drag_moved = True

    def mouse_down(self, pos):
        w = self.world
        if self.pause_rect.collidepoint(pos):
            self.paused = True
            return
        if self.valve_rect.collidepoint(pos):
            w.toggle_valve()
            return
        for i, r in enumerate(self.tool_rects):
            if r.collidepoint(pos):
                was = self.tool == TOOLS[i]["id"]
                if self.pick_tool(i, toggle=False):
                    self.tool_was_selected = was
                    self.tool_drag = self.tool
                    self.drag_start = pos
                    self.drag_moved = False
                return
        for i, r in enumerate(self.slot_rects):
            if r.collidepoint(pos):
                self.tool = None
                if w.buckets[i] is None:
                    w.select(None)
                    return
                self.drag_was_selected = (w.selected == i)
                w.select(i)
                self.drag = i
                self.drag_start = pos
                self.drag_moved = False
                self.app.audio.play("click")
                return
        leak = self.leak_at(pos)
        if leak:
            if self.tool:
                self.apply_tool(leak)
            else:
                w.fix_leak(leak)
            return
        st = self.station_at(pos)
        if st:
            self.click_station(st, pos)
            return
        w.select(None)
        self.tool = None

    def click_station(self, st, pos):
        w = self.world
        lk = w.leaks.get(st)
        if st == "ac" and (w.ac_ready or not lk):
            w.collect_ac()
            return
        if st in w.requests:
            if w.selected is not None:
                w.use_bucket(st, w.selected)
            else:
                w.do_fresh(st)
        elif lk:                    # forgiving: clicking an idle fixture works on its leak
            if self.tool:
                self.apply_tool(st)
            else:
                w.fix_leak(st)
        elif w.selected is not None:
            self.toast("Nothing needs water there right now.", MUTED)

    def mouse_up(self, pos):
        if self.tool_drag is not None:
            self.tool_drag = None
            if self.drag_moved:
                st = self.leak_at(pos, 34)
                if st is None:
                    hit = self.station_at(pos)
                    st = hit if hit in self.world.leaks else None
                if st:
                    self.apply_tool(st)
                else:
                    self.tool = None
            elif self.tool_was_selected:
                self.tool = None
            return
        if self.drag is None:
            return
        i = self.drag
        self.drag = None
        w = self.world
        if self.drag_moved:
            st = self.station_at(pos)
            if st and st in w.requests:
                w.use_bucket(st, i)
            elif st:
                self.toast("Nothing needs water there right now.", MUTED)
                w.select(None)
            else:
                w.select(None)
        elif self.drag_was_selected:
            w.select(None)

    # ---------------------------------------------------------------- update
    def update(self, dt):
        super().update(dt)
        if self.paused:
            return
        w = self.world
        w.update(dt)
        for ev in w.drain_events():
            self.on_event(ev)
        for tst in self.toasts:
            tst[2] -= dt
        self.toasts = [tst for tst in self.toasts if tst[2] > 0]
        if self.hint:
            self.hint_t -= dt
            if self.hint_t <= 0:
                self.hint = None
        if not self.hint and self.hint_queue:
            self.hint = self.hint_queue.pop(0)
            self.hint_t = 7.0
        self.combo_flash = max(0.0, self.combo_flash - dt * 2.5)
        self.streak_flash = max(0.0, self.streak_flash - dt * 1.5)
        if w.score > self.last_score:                     # bounce the score counter
            self.score_pop = 1.0
        self.last_score = w.score
        self.score_pop = max(0.0, self.score_pop - dt * 3.5)
        diff = w.score - self.score_disp
        self.score_disp = float(w.score) if abs(diff) < 1 else self.score_disp + diff * min(1.0, dt * 10)
        if self.twist_card:
            c = self.twist_card
            c[3] += dt
            if c[3] <= dt and self.app.fx.banners:
                c[3] = 0.0                                # wait until the banner up top is gone
            if c[0] == "mains_cut" and w.cut_at is not None:
                c[4] = max(c[4], c[3] + 0.5)              # stay up for the whole countdown
            if c[3] >= c[4]:
                self.twist_card = None
        self.update_coach(dt)
        for st in list(self.anims):
            self.anims[st] -= dt
            if self.anims[st] <= 0:
                del self.anims[st]
        if not self.low_warned and w.tank < 25 and w.hour < DAY_END_HOUR - 1:
            self.low_warned = True
            self.toast("Tank almost empty! Reuse water wherever you can.", BAD)
            self.app.audio.play("alert")
        if w.finished:
            if self.end_t is None:
                self.end_t = 0.0
                self.app.audio.play("lose" if w.failed else "win")
                self.drag = None
                self.tool_drag = None
                self.tool = None
            else:
                self.end_t += dt
                if self.end_t > 2.4:
                    self.app.change(SummaryScene(self.app, self.day, w.results(), self.daily))

    def on_event(self, ev):
        kind = ev[0]
        fx = self.app.fx
        if kind == "toast":
            self.toast(ev[1], ev[2])
        elif kind == "float":
            r = self.rects[ev[1]]
            fx.float_text(r.centerx, r.y + 6, ev[2], ev[3], 22)
        elif kind == "splash":
            r = self.rects[ev[1]]
            fx.splash(r.centerx, r.centery, ev[2])
        elif kind == "done":
            self.anims[ev[1]] = 1.8
        elif kind == "sparkle":
            x, y = self.leak_pos(ev[1])
            fx.sparkle(x, y)
        elif kind == "sound":
            self.app.audio.play(ev[1])
        elif kind == "shake":
            fx.add_shake(ev[1])
        elif kind == "hint":
            key = ev[1]
            if key in COACH_KEYS and key not in self.app.save["hints"]:
                if key in ("leak", "drip"):               # urgent: show it first
                    if self.coach and self.coach["key"] not in ("leak", "drip"):
                        self.coach_queue.insert(0, self.coach["key"])
                        self.coach = None
                    self.coach_queue.insert(0, key)
                else:
                    self.coach_queue.append(key)
            self.queue_hint(key)
        elif kind == "combo":
            self.combo_flash = 1.0
            fx.float_text(house.RECT.centerx, house.RECT.y + 190, "COMBO x" + fmt_mult(ev[2]) + "!", GOLD, 48, 1.4)
        elif kind == "streak":
            self.streak_flash = 1.0
            fx.float_text(house.RECT.centerx, house.RECT.y + 140, "WATER SAVER STREAK!", GOLD, 46, 1.8)
            self.toast("WATER SAVER STREAK! Reuse points and credits x2 for %d seconds!" % ev[1], GOLD)
            fx.add_shake(4)
        elif kind == "twist":
            self.twist_card = [ev[1], ev[2], ev[3], 0.0, 4.5]
            self.toast(ev[2].capitalize() + ": " + ev[3], WARN)
        elif kind == "hack":
            got = self.app.save["hacks"]
            if ev[1] not in got:
                got.append(ev[1])
            fx.banner("NEW HACK DISCOVERED!  %d/%d" % (len(got), len(HACKS)), ev[1] + "  (+50!)", HACK_COLOR)
            self.app.audio.play("hack")
            self.toast("Water hack: " + ev[2], HACK_COLOR)

    # ---------------------------------------------------------------- coach
    def update_coach(self, dt):
        w = self.world
        if self.coach is None:
            if not self.coach_queue or w.finished:
                return
            self.coach = {"key": self.coach_queue.pop(0), "age": 0.0, "live": 0.0,
                          "reuse": w.reuse_count, "done": w.tasks_done}
        c = self.coach
        c["age"] += dt
        tgt = self.coach_target()
        if tgt and tgt[3]:
            c["live"] += dt
        key = c["key"]
        if (w.finished or c["age"] > 40
                or (key == "task" and (w.tasks_done > c["done"] or c["live"] > 9))
                or (key == "bucket" and (w.reuse_count > c["reuse"] or c["live"] > 14 or not any(w.buckets)))
                or (key in ("leak", "drip") and (not self.coach_leak(key) or c["live"] > 9))):
            self.coach = None

    def bubble_of(self, st):
        for key, r in self.bubbles():
            if key == st:
                return r
        return None

    def coach_leak(self, key):
        kind = "spray" if key == "leak" else "drip"
        for st, lk in self.world.leaks.items():
            if lk.kind == kind:
                return st
        return None

    def coach_target(self):
        """(text, point, drag_from, counts, highlight_rect) for the callout being shown, or None."""
        w, key = self.world, self.coach["key"]
        if key == "task":
            if not w.requests:
                return None
            rq = min(w.requests.values(), key=lambda r: r.frac)
            return ("Click the speech bubble!", self.target(rq.station), None, True, self.bubble_of(rq.station))
        if key in ("leak", "drip"):
            st = self.coach_leak(key)
            if not st:
                return None
            tid = LEAK_KINDS[w.leaks[st].kind]["tool"]
            if tid in w.tools:
                i = [t["id"] for t in TOOLS].index(tid)
                text = "%s Drag the %s onto it!" % (LEAK_KINDS[w.leaks[st].kind]["symptom"], TOOL_BY_ID[tid]["short"].upper())
                return (text, house.leak_pos(st), self.tool_rects[i].center, True, None)
            return ("Tap the leak %dx fast!" % w.leaks[st].clicks, house.leak_pos(st), None, True, None)
        for i, water in enumerate(w.buckets):
            if not water:
                continue
            for st, rq in w.requests.items():
                if w.accepts(rq.task, water):
                    return ("Drag %s to the %s to save %d L!" % (WATER[water]["name"].lower(), PLACE.get(rq.task, "task"),
                                                                 w.task_cost(rq.task)),
                            self.target(st), self.slot_rects[i].midleft, True, self.bubble_of(st))
        for i, water in enumerate(w.buckets):
            if water:
                return ("Saved! Keep it for a task that takes %s." % WATER[water]["name"].lower(),
                        self.slot_rects[i].midleft, None, False, self.slot_rects[i])
        return None

    def draw_coach(self, surf):
        if not self.coach:
            return
        tgt = self.coach_target()
        if not tgt:
            return
        text, (px, py), src, _, hl = tgt
        t = self.t
        pulse = (math.sin(t * 7) + 1) / 2
        bob = math.sin(t * 6) * 4
        k = min(1.0, self.coach["age"] / 0.25)
        f = ui.font(23, True)
        box = pygame.Rect(0, 0, f.size(text)[0] + 40, 42)
        area = house.RECT.inflate(-12, -12)
        on_right = px > house.RECT.right            # pointing at a bucket slot
        if on_right:
            box.midright = (px - 70, py)
            box.clamp_ip(house.RECT.inflate(40, 0))
        else:
            # first spot that hides no speech bubble, leak or the target itself
            avoid = [r.inflate(8, 8) for _, r in self.bubbles()]
            avoid += [pygame.Rect(0, 0, 44, 60).move(lx - 22, ly - 22) for lx, ly in map(house.leak_pos, self.world.leaks)]
            avoid.append(pygame.Rect(px - 30, py - 30, 60, 60))
            spots = [("midbottom", (px, py - 52)), ("midtop", (px, py + 52)),
                     ("midtop", (area.centerx, area.top + 4)), ("midbottom", (area.centerx, area.bottom - 4)),
                     ("center", (area.centerx, area.centery))]
            first = None
            for anchor, at in spots:
                cand = box.copy()
                setattr(cand, anchor, at)
                cand.clamp_ip(area)
                first = first or cand
                if cand.collidelist(avoid) < 0:
                    break
            else:
                cand = first
            box = cand.move(0, int(bob))
        if src:                                      # drag: arrow from the bucket to the task
            a, wd = src, 7
        else:
            a = (box.centerx, box.bottom) if box.centery < py else (box.centerx, box.top)
            wd = 5
            if on_right:
                a = box.midright
        gap = 26
        if hl:                                       # stop the arrow at the highlight's edge
            dx, dy = a[0] - px, a[1] - py
            dist = math.hypot(dx, dy) or 1
            ux, uy = abs(dx) / dist, abs(dy) / dist
            hw, hh = hl.w / 2 + 12, hl.h / 2 + 12
            gap = min(hw / ux if ux > 1e-3 else 1e9, hh / uy if uy > 1e-3 else 1e9) + 4
        arrow(surf, a, (px, py), GOLD, t, wd, gap)
        col = ui.mix(GOLD, WHITE, pulse * 0.6)
        if hl:
            g = int(6 + 4 * pulse)
            ring = hl.inflate(g * 2, g * 2)
            pygame.draw.rect(surf, (14, 18, 28), ring.inflate(4, 4), 5, border_radius=16)
            pygame.draw.rect(surf, col, ring, 3, border_radius=14)
        else:
            ring = int((26 + 6 * pulse) * k)
            if ring > 2:
                pygame.draw.circle(surf, (14, 18, 28), (int(px), int(py)), ring + 2, 5)
                pygame.draw.circle(surf, col, (int(px), int(py)), ring, 3)
        g = ui.glow(box.w, box.h, GOLD, 21, 12)
        g.set_alpha(int((120 + 100 * pulse) * k))
        surf.blit(g, (box.x - 12, box.y - 12))
        ui.panel(surf, box, (40, 34, 14), 21, GOLD, 3, shadow=False)
        ui.text_outline(surf, text, box.center, 23, (255, 240, 190), "center")

    # ---------------------------------------------------------------- twists + streak
    def draw_twist(self, surf):
        c = self.twist_card
        if not c:
            return
        w = self.world
        key, title, text, age, until = c
        k = min(1.0, age / 0.25, max(0.0, (until - age) / 0.3))
        k = 1 - (1 - k) ** 3
        top = 6
        r = pygame.Rect(0, 0, 500, 66)
        r.midtop = (480, int(-76 + (top + 76) * k))
        if key == "mains_cut" and w.cut_at is not None:
            secs = max(0, math.ceil((w.cut_at - w.hour) / HOURS_PER_SECOND))
            text = ("Water ON for %ds only - FILL UP!" if w.cut_burst else "Mains cut in %ds - FILL UP!") % secs
            if not w.valve_open:
                text += "  Open the valve!"
        good = key == "surprise_rain"
        ui.soft_shadow(surf, r.centerx, r.bottom + 4, r.w - 30, 16, 120)
        pygame.draw.rect(surf, (238, 243, 250), r, border_radius=16)
        pygame.draw.rect(surf, GOOD if good else BAD, r, 3, border_radius=16)
        ic = (r.x + 36, r.centery)
        pygame.draw.circle(surf, GOOD if good else BAD, ic, 22)
        if key in ("mains_cut", "surprise_rain"):
            ui.drop(surf, ic[0], ic[1] + 7, 9, WHITE)
        else:
            pygame.draw.rect(surf, WHITE, (ic[0] - 3, ic[1] - 13, 6, 17), border_radius=3)
            pygame.draw.circle(surf, WHITE, (ic[0], ic[1] + 10), 3)
        ui.text(surf, title, (r.x + 70, r.y + 9), 23, (24, 32, 52), bold=True)
        ui.text(surf, "now", (r.right - 16, r.y + 12), 15, (120, 130, 150), "topright")
        ui.text(surf, text, (r.x + 70, r.y + 38), 20, BAD if key == "mains_cut" else (54, 64, 86))

    def draw_streak(self, surf):
        w = self.world
        if w.streak <= 0:
            return
        pulse = (math.sin(self.t * 10) + 1) / 2
        fr = house.RECT.inflate(8, 8)
        g = ui.glow(fr.w, fr.h, GOLD, 12, 10)
        g.set_alpha(int(120 + 120 * pulse))
        surf.blit(g, (fr.x - 10, fr.y - 10))
        pygame.draw.rect(surf, ui.mix(GOLD, WHITE, pulse * 0.5), fr, 4, border_radius=12)
        pill = pygame.Rect(0, 0, 316, 34)
        pill.midtop = (house.RECT.centerx, house.RECT.y + 6)
        ui.panel(surf, pill, (96, 66, 8), 17, GOLD, 2, shadow=False)
        ui.text_outline(surf, "WATER SAVER STREAK  x2", (pill.centerx, pill.y + 14), 21, (255, 236, 140), "center")
        bar = pygame.Rect(pill.x + 18, pill.bottom - 7, int((pill.w - 36) * w.streak / FLOW_SECONDS), 3)
        pygame.draw.rect(surf, WHITE, bar, border_radius=2)

    # ---------------------------------------------------------------- draw
    def draw(self, surf):
        ui.background(surf, self.t, waves=False, bubbles_on=False)
        self.draw_hud(surf)
        self.draw_tank(surf)
        self.draw_house(surf)
        self.draw_streak(surf)
        self.draw_right(surf)
        self.draw_bottom(surf)
        self.draw_coach(surf)
        self.draw_twist(surf)
        w = self.world
        if self.drag is not None and self.drag_moved and w.buckets[self.drag]:
            mx, my = pygame.mouse.get_pos()
            ui.soft_shadow(surf, mx + 6, my + 26, 44, 12, 90)
            ui.bucket(surf, mx, my, 46, WATER[w.buckets[self.drag]]["color"], True)
        if self.tool_drag is not None and self.drag_moved:
            mx, my = pygame.mouse.get_pos()
            ui.soft_shadow(surf, mx + 4, my + 22, 40, 10, 90)
            tool_icon(surf, self.tool_drag, mx, my, 40, PANEL_DARK)
        if self.paused:
            surf.blit(self.overlay, (0, 0))
            ui.text_outline(surf, "PAUSED", (480, 160), 64, WHITE, "center")
            for b in self.pause_buttons:
                b.draw(surf)
        if self.end_t is not None:
            self.draw_end(surf)

    def draw_hud(self, surf):
        w, c = self.world, self.cfg
        sky_top, _ = ui.sky_colors(w.hour)
        surf.blit(ui.vgradient(WIDTH, HUD_H, ui.mix(PANEL_DARK, sky_top, 0.22), PANEL_DARK), (0, 0))
        pygame.draw.line(surf, ui.mix((40, 70, 100), sky_top, 0.35), (0, HUD_H), (WIDTH, HUD_H), 2)
        if self.daily:
            ui.text_outline(surf, "DAILY CRISIS #%d" % self.daily["num"], (14, 5), 18, DAILY_COLOR)
        else:
            ui.text_outline(surf, "DAY %d" % (self.day + 1), (14, 5), 18, ACCENT)
        ui.text_outline(surf, "%s - %s" % (c["name"], c["title"]), (14, 25), 25, WHITE)

        h = w.hour
        hh = int(h)
        mm = int((h - hh) * 60) // 5 * 5
        late = h > DAY_END_HOUR - 1.5
        ui.text_outline(surf, "%02d:%02d" % (hh, mm), (480, 1), 40, WARN if late else WHITE, "midtop")
        bar = pygame.Rect(370, 44, 220, 8)
        pygame.draw.rect(surf, (6, 12, 22), bar.inflate(4, 4), border_radius=6)
        surf.blit(art.day_strip(bar.w, bar.h), bar.topleft)
        frac = (h - DAY_START_HOUR) / (DAY_END_HOUR - DAY_START_HOUR)
        done = int(bar.w * frac)
        if done < bar.w:
            surf.blit(self.strip_dark, (bar.x + done, bar.y), pygame.Rect(done, 0, bar.w - done, bar.h))
        art.sun_or_moon(surf, bar.x + done, bar.centery, h)
        ui.text(surf, "6:00", (bar.x - 8, bar.centery), 14, DIM, "midright")
        ui.text(surf, "22:00", (bar.right + 8, bar.centery), 14, DIM, "midleft")

        hover = self.pause_rect.collidepoint(pygame.mouse.get_pos())
        ui.panel(surf, self.pause_rect, PANEL_LIGHT if hover else PANEL, 8, shadow=False)
        pygame.draw.rect(surf, WHITE, (self.pause_rect.x + 9, self.pause_rect.y + 8, 4, 14), border_radius=2)
        pygame.draw.rect(surf, WHITE, (self.pause_rect.x + 17, self.pause_rect.y + 8, 4, 14), border_radius=2)

        reuse_ok = w.reuse_count >= c["reuse_goal"]
        waste_bad = w.waste > c["waste_goal"]
        ui.star(surf, 652, 19, 7, GOLD if reuse_ok else DIM)
        ui.text(surf, "Reuse %d/%d" % (w.reuse_count, c["reuse_goal"]), (664, 10), 18, GOOD if reuse_ok else WHITE)
        ui.star(surf, 652, 41, 7, DIM if waste_bad else GOLD)
        ui.text(surf, "Waste %d/%d L" % (round(w.waste), c["waste_goal"]), (664, 32), 18, BAD if waste_bad else WHITE)

        streak = w.streak > 0
        ui.text(surf, "SCORE x2" if streak else "SCORE", (946, 4), 15, GOLD if streak else MUTED, "topright", bold=True)
        pop = self.score_pop * self.score_pop
        size = 36 + 2 * int(8 * pop)
        col = ui.mix(GOLD, WHITE, 0.55) if pop > 0.25 else GOLD
        ui.text_outline(surf, str(int(self.score_disp)), (948, 36), size, col, "midright")

    def draw_tank(self, surf):
        w, t, P = self.world, self.t, TANK_PANEL
        ui.panel(surf, P, PANEL)
        ui.text_outline(surf, "WATER TANK", (P.centerx, P.y + 7), 19, MUTED, "midtop")
        body = pygame.Rect(P.x + 40, P.y + 44, 106, 216)
        pipe_y = P.y + 34
        for col, wd in (((70, 84, 100), 9), (METAL, 5)):
            pygame.draw.line(surf, col, (P.x + 2, pipe_y), (body.centerx, pipe_y), wd)
            pygame.draw.line(surf, col, (body.centerx, pipe_y - 3), (body.centerx, body.top + 4), wd)
        pygame.draw.circle(surf, (70, 84, 100), (body.centerx, pipe_y), 6)
        level = w.tank / w.capacity
        low = level < 0.15
        blink = low and int(t * 3) % 2 == 0
        art.tank(surf, body, level, t, blink, w.inflowing)
        for v in (50, 100, 150):
            y = body.bottom - body.h * v / w.capacity
            pygame.draw.line(surf, (200, 214, 230), (body.right - 12, y), (body.right - 2, y), 2)
            ui.text(surf, str(v), (body.right + 5, y), 14, MUTED, "midleft")
        pygame.draw.rect(surf, BAD if blink else METAL, body, 3, border_radius=12)
        for (rx, ry) in ((body.x + 6, body.y + 6), (body.right - 7, body.y + 6),
                         (body.x + 6, body.bottom - 7), (body.right - 7, body.bottom - 7)):
            pygame.draw.circle(surf, (150, 164, 182), (rx, ry), 2)
        if w.overflowing:
            for k in range(4):
                yy = body.top + ((t * 220 + k * 30) % 120)
                pygame.draw.line(surf, WATER_LIGHT, (body.left - 5, yy), (body.left - 5, yy + 10), 3)
                pygame.draw.line(surf, WATER_LIGHT, (body.right + 5, yy), (body.right + 5, yy + 10), 3)
            if int(t * 4) % 2 == 0:
                ui.text_outline(surf, "OVERFLOW!", (body.centerx, body.top + 40), 26, BAD, "center")
        ui.text_outline(surf, "%d L" % round(w.tank), (P.centerx, body.bottom + 5), 36, BAD if low else WHITE, "midtop")

        vr = self.valve_rect
        hover = vr.collidepoint(pygame.mouse.get_pos())
        col = GOOD if w.valve_open else (112, 122, 138)
        if hover:
            col = ui.brighten(col, 16)
        r = vr.move(0, -2) if hover else vr
        surf.blit(ui._button_img(r.w, r.h, col, True), r.topleft)
        target = 0.0 if w.valve_open else math.pi / 2
        self.valve_angle += (target - self.valve_angle) * 0.25
        wx, wy = r.x + 20, r.centery
        pygame.draw.circle(surf, (40, 48, 60), (wx, wy), 11)
        pygame.draw.circle(surf, (230, 236, 244), (wx, wy), 11, 3)
        for k in range(3):
            a = self.valve_angle + k * math.pi / 3
            pygame.draw.line(surf, (230, 236, 244), (wx - math.cos(a) * 10, wy - math.sin(a) * 10),
                             (wx + math.cos(a) * 10, wy + math.sin(a) * 10), 2)
        ui.text_outline(surf, "VALVE OPEN" if w.valve_open else "VALVE CLOSED", (r.centerx + 12, r.centery),
                        21, WHITE, "center", outline=ui.mix(col, BLACK, 0.6))

        win = w.supply_window()
        if win:
            l1, c1 = "MAINS ON", GOOD
            l2 = "until " + fmt_hour(win[1]) if w.valve_open else "valve is closed!"
        else:
            nxt = w.next_supply()
            if nxt:
                l1, c1, l2 = "MAINS OFF", WARN, "next at " + fmt_hour(nxt[0])
            else:
                l1, c1, l2 = "MAINS OFF", BAD, "no more today"
        ui.text_outline(surf, l1, (P.centerx, P.y + 351), 21, c1, "midtop")
        ui.text(surf, l2, (P.centerx, P.y + 376), 17, MUTED, "midtop")

    def draw_house(self, surf):
        w, t = self.world, self.t
        ui.panel(surf, house.RECT.inflate(12, 12), PANEL_DARK, 14)
        house.draw(surf, w, t, self.cfg, self.anims)
        surf.blit(self.house_frame, (house.RECT.x - 6, house.RECT.y - 6))

        sel = self.selected_water()
        mouse = pygame.mouse.get_pos()
        over_leak = self.leak_at(mouse)
        hover = None if over_leak else self.station_at(mouse)
        for st, rq in w.requests.items():
            self.draw_hot_glow(surf, st, rq, sel, hover == st)
        if w.ac_ready:
            self.draw_hot_glow(surf, "ac", None, sel, hover == "ac")
        elif hover and hover not in w.requests and self.drag is None:
            r = self.rects[hover]
            g = ui.glow(r.w, r.h, WHITE, 10, 6)
            g.set_alpha(150)
            surf.blit(g, (r.x - 6, r.y - 6))
            self.draw_label(surf, hover)
        for st, rq in w.requests.items():
            self.draw_bubble(surf, st, rq, sel, hover == st)
        if w.ac_ready:
            self.draw_ac_bubble(surf, hover == "ac")
        for st, lk in w.leaks.items():
            self.draw_leak(surf, st, lk, over_leak == st)

    def draw_hot_glow(self, surf, st, rq, sel, hovered):
        r, t = self.rects[st], self.t
        if rq is None:                                   # the AC is ready to collect
            col, speed, base = WATER_LIGHT, 5, 90
        elif sel and self.world.accepts(rq.task, sel):
            col, speed, base = GOOD, 8, 140
        elif rq.frac > 0.25:
            col, speed, base = WARN, 5, 60
        else:
            col, speed, base = BAD, 13, 90
        pulse = (math.sin(t * speed) + 1) / 2
        g = ui.glow(r.w, r.h, col, 10, 10)
        g.set_alpha(min(255, int(base + (255 - base) * pulse) + (40 if hovered else 0)))
        surf.blit(g, (r.x - 10, r.y - 10))

    def _tail(self, surf, b, tip, fill, edge):
        """Speech-bubble tail from the nearest edge of b to tip (drawn under the body)."""
        tx, ty = tip
        if ty >= b.bottom:
            bx = max(b.x + 16, min(b.right - 16, tx))
            outer = [(bx - 8, b.bottom - 3), (bx + 8, b.bottom - 3), (tx, ty)]
            inner = [(bx - 6, b.bottom - 3), (bx + 6, b.bottom - 3), (tx, ty - 3)]
        elif ty <= b.top:
            bx = max(b.x + 16, min(b.right - 16, tx))
            outer = [(bx - 8, b.top + 3), (bx + 8, b.top + 3), (tx, ty)]
            inner = [(bx - 6, b.top + 3), (bx + 6, b.top + 3), (tx, ty + 3)]
        else:
            by = max(b.y + 10, min(b.bottom - 10, ty))
            ex = b.x + 3 if tx < b.x else b.right - 3
            d = -3 if tx < b.x else 3
            outer = [(ex, by - 7), (ex, by + 7), (tx, ty)]
            inner = [(ex, by - 5), (ex, by + 5), (tx - d, ty)]
        return outer, inner

    def _bubble_body(self, surf, b, tip, edge, width):
        outer, inner = self._tail(surf, b, tip, WHITE, edge)
        shadow = ui.tint(b.w, b.h, (0, 0, 0), 12)
        shadow.set_alpha(80)
        surf.blit(shadow, (b.x + 2, b.y + 4))
        pygame.draw.polygon(surf, edge, outer)
        pygame.draw.rect(surf, edge, b, border_radius=12)
        pygame.draw.polygon(surf, (250, 251, 253), inner)
        pygame.draw.rect(surf, (250, 251, 253), b.inflate(-2 * width, -2 * width), border_radius=12 - width)

    def draw_bubble(self, surf, st, rq, sel, hovered):
        w, t = self.world, self.t
        b = house.bubble_rect(st)
        frac = rq.frac
        ok = sel is not None and w.accepts(rq.task, sel)
        if frac < 0.25:                                  # urgent: shake a little
            b = b.move(int(math.sin(t * 34) * 1.5), 0)
        if ok:
            edge, width = GOOD, 3
            pulse = (math.sin(t * 8) + 1) / 2
            g = ui.glow(b.w, b.h, GOOD, 12, 10)
            g.set_alpha(int(150 + 105 * pulse))
            surf.blit(g, (b.x - 10, b.y - 10))
        elif frac < 0.25:
            edge, width = BAD, 3
        elif frac < 0.5:
            edge, width = WARN, 2
        else:
            edge, width = (96, 132, 176), 2
        if hovered and not ok:
            edge, width = ui.brighten(edge, 40), 3
        self._bubble_body(surf, b, house.tail(st), edge, width)

        task = TASKS[rq.task]
        art.avatar(surf, rq.who, b.x + 16, b.y + 15, 10, frac)
        ui.text(surf, task["name"], (b.x + 30, b.y + 15), 18, BUBBLE_INK, "midleft", bold=True)
        cy = b.y + 33
        ui.drop(surf, b.x + 12, cy, 5, WATER_C, outline=BUBBLE_INK)
        ui.text(surf, "%d L" % w.task_cost(rq.task), (b.x + 20, cy), 16, (24, 96, 176), "midleft", bold=True)
        acc = task["accepts"]
        if acc:
            x = b.right - 11
            for wt in reversed(acc):
                ui.drop(surf, x, cy, 5, WATER[wt]["color"], outline=BUBBLE_INK)
                x -= 12
            ui.text(surf, "or", (x + 3, cy), 14, (110, 120, 140), "midright")
        else:
            ui.text(surf, "tap only", (b.right - 8, cy), 14, (110, 120, 140), "midright")
        bar = pygame.Rect(b.x + 8, b.bottom - 8, b.w - 16, 4)
        pygame.draw.rect(surf, (214, 220, 230), bar, border_radius=2)
        fill = bar.copy()
        fill.w = max(0, int(bar.w * frac))
        if fill.w > 0:
            pygame.draw.rect(surf, GOOD if frac > 0.5 else (WARN if frac > 0.25 else BAD), fill, border_radius=2)

        if sel is not None and not ok:                   # selected bucket can't be used here
            dim = ui.tint(b.w, b.h, (10, 16, 30), 12)
            dim.set_alpha(150)
            surf.blit(dim, b.topleft)

    def draw_ac_bubble(self, surf, hovered):
        b = house.bubble_rect("ac").move(0, int(math.sin(self.t * 4) * 2))
        edge = ui.brighten(WATER_LIGHT, 30) if hovered else WATER_LIGHT
        self._bubble_body(surf, b, house.tail("ac"), edge, 3 if hovered else 2)
        ui.drop(surf, b.x + 14, b.centery, 7, WATER["clear"]["color"], outline=BUBBLE_INK)
        ui.text(surf, "COLLECT", (b.x + 25, b.y + 12), 17, BUBBLE_INK, "midleft", bold=True)
        ui.text(surf, "free water", (b.x + 25, b.y + 25), 13, (90, 110, 140), "midleft")

    def draw_label(self, surf, st):
        """Small name tag for an idle fixture under the mouse."""
        w = self.world
        label = STATION_NAMES[st]
        if st == "ac":
            ac = self.cfg.get("ac")
            label += (" - drips %s-%s" % (fmt_hour(ac[0]), fmt_hour(ac[1]))) if ac else " - dry today"
        elif st == "garden" and self.cfg.get("rain"):
            label += " - raining!"
        elif st in w.leaks:
            label += " - fix the leak!"
        img = ui.render(label, 15, WHITE, True)
        r = img.get_rect()
        tx, ty = house.tail(st)
        box = pygame.Rect(0, 0, r.w + 16, r.h + 8)
        box.midbottom = (tx, ty - 4)
        box.clamp_ip(house.RECT.inflate(-4, -4))
        pygame.draw.rect(surf, (10, 16, 30), box, border_radius=8)
        pygame.draw.rect(surf, (90, 120, 160), box, 1, border_radius=8)
        surf.blit(img, img.get_rect(center=box.center))

    def draw_leak(self, surf, st, lk, hovered):
        lx, ly = house.leak_pos(st)
        t = self.t
        pulse = (math.sin(t * 10) + 1) / 2
        rad = int(11 + pulse * 3) + (2 if hovered else 0)
        col = LEAK_COLORS[lk.kind]
        if lk.caught is not None:                     # a catch bucket under it, filling up
            fy = house.floor_y(st)
            ui.bucket(surf, lx, fy - 9, 22, WATER["clear"]["color"] if lk.caught > 2 else None)
            bar = pygame.Rect(lx - 12, fy + 2, 24, 4)
            pygame.draw.rect(surf, (8, 12, 22), bar.inflate(2, 2), border_radius=2)
            pygame.draw.rect(surf, WATER_LIGHT, (bar.x, bar.y, int(bar.w * min(1, lk.caught / CATCH_LITRES)), bar.h), border_radius=2)
        if self.tool or (self.tool_drag and self.drag_moved):   # holding a tool: leaks are targets
            pygame.draw.circle(surf, ui.mix(WHITE, col, pulse * 0.5), (lx, ly), rad + 7, 2)
        g = ui.glow(2 * rad, 2 * rad, col, rad, 8)
        surf.blit(g, (lx - rad - 8, ly - rad - 8))
        pygame.draw.circle(surf, ui.mix(col, BLACK, 0.5), (lx, ly + 2), rad)
        pygame.draw.circle(surf, col, (lx, ly), rad)
        pygame.draw.circle(surf, WHITE, (lx, ly), rad, 2)
        if lk.kind == "spray":                        # a jet fanning out
            pygame.draw.circle(surf, WHITE, (lx - 5, ly), 2)
            for dy in (-6, 0, 6):
                pygame.draw.line(surf, WHITE, (lx - 3, ly), (lx + 6, ly + dy), 2)
        elif lk.kind == "drip":
            ui.drop(surf, lx, ly + 4, 5, WHITE)
        else:
            ui.text_outline(surf, "!", (lx, ly + 1), 22, WHITE, "center", px=1)
        tag = {"spray": "SPRAY", "drip": "DRIP", "tap": "TAP"}[lk.kind]
        img = ui.render(tag, 13, WHITE, True)
        pill = pygame.Rect(0, 0, img.get_width() + 10, img.get_height() + 2)
        pill.midtop = (lx, ly + rad + 3)
        pygame.draw.rect(surf, ui.mix(col, BLACK, 0.45), pill, border_radius=6)
        surf.blit(img, img.get_rect(center=pill.center))
        if lk.clicks < lk.max_clicks:                 # tapping by hand: show progress
            n = lk.max_clicks
            for i in range(n):
                dx = lx - (n - 1) * 5 + i * 10
                pygame.draw.circle(surf, (8, 12, 22), (dx, pill.bottom + 6), 4)
                pygame.draw.circle(surf, WHITE if i < lk.clicks else DIM, (dx, pill.bottom + 6), 2)
        if hovered:
            tid = LEAK_KINDS[lk.kind]["tool"]
            tip = LEAK_KINDS[lk.kind]["symptom"] + ("  Use the %s." % TOOL_BY_ID[tid]["name"].lower() if tid
                                                    else "  Tap to shut it.")
            img = ui.render(tip, 15, WHITE, True)
            box = pygame.Rect(0, 0, img.get_width() + 16, img.get_height() + 8)
            box.midbottom = (lx, ly - rad - 6)
            box.clamp_ip(house.RECT.inflate(-4, -4))
            pygame.draw.rect(surf, (10, 16, 30), box, border_radius=8)
            pygame.draw.rect(surf, col, box, 1, border_radius=8)
            surf.blit(img, img.get_rect(center=box.center))

    def draw_right(self, surf):
        w, t, P = self.world, self.t, RIGHT_PANEL
        ui.panel(surf, P, PANEL)
        hcol = GOOD if w.happiness > 60 else (WARN if w.happiness > 30 else BAD)
        ui.text_outline(surf, "FAMILY MOOD", (P.x + 12, P.y + 7), 18, MUTED)
        ui.text_outline(surf, "%d%%" % int(w.happiness), (P.right - 12, P.y + 7), 18, hcol, "topright")
        mood = w.happiness / 100.0
        for i, who in enumerate(("Grandma", "Dad", "Mom", "Sis", "Bro")):
            bob = math.sin(t * 3 + i) * (1.5 if mood > 0.6 else 0)
            art.avatar(surf, who, P.x + 27 + i * 35, P.y + 47 + bob, 12, mood)
        bar = pygame.Rect(P.x + 12, P.y + 68, P.w - 24, 10)
        pygame.draw.rect(surf, (8, 12, 22), bar.inflate(4, 4), border_radius=7)
        fill = bar.copy()
        fill.w = int(bar.w * w.happiness / 100)
        if fill.w > 0:
            pygame.draw.rect(surf, hcol, fill, border_radius=5)
            if fill.w > 8:
                pygame.draw.line(surf, ui.brighten(hcol, 70), (fill.x + 4, fill.y + 2), (fill.right - 4, fill.y + 2), 1)

        ui.text_outline(surf, "BUCKETS", (P.x + 12, P.y + 85), 18, MUTED)
        ui.text(surf, "drag to a task", (P.right - 10, P.y + 89), 14, DIM, "topright")
        mouse = pygame.mouse.get_pos()
        task_st = None if self.leak_at(mouse) else self.station_at(mouse)
        hover_rq = w.requests.get(task_st) if task_st else None      # task under the mouse
        for i, r in enumerate(self.slot_rects):
            water = w.buckets[i]
            selected = (w.selected == i)
            if water:
                hover = r.collidepoint(mouse)
                fits = hover_rq is not None and w.accepts(hover_rq.task, water)
                if fits:                                             # this bucket works for that task
                    pulse = (math.sin(t * 9) + 1) / 2
                    g = ui.glow(r.w, r.h, GOOD, 10, 9)
                    g.set_alpha(int(140 + 115 * pulse))
                    surf.blit(g, (r.x - 9, r.y - 9))
                bcol = WHITE if selected else (GOOD if fits else (GOLD if hover else ui.mix(WATER[water]["color"], PANEL, 0.35)))
                ui.panel(surf, r, ui.mix(PANEL_LIGHT, WATER[water]["color"], 0.2), 10, bcol,
                         3 if (selected or hover or fits) else 2, shadow=False)
                lifted = self.drag == i and self.drag_moved
                ui.bucket(surf, r.x + 26, r.centery + 4, 30 if self.compact else 32,
                          None if lifted else WATER[water]["color"], selected)
                ui.text(surf, WATER[water]["name"], (r.x + 50, r.y + (4 if self.compact else 8)), 19, WHITE, bold=True)
                ui.text(surf, WATER[water]["uses"], (r.x + 50, r.y + (24 if self.compact else 30)), 15, MUTED)
            else:
                ui.panel(surf, r, PANEL_DARK, 10, (44, 64, 90), 2, shadow=False)
                ui.bucket(surf, r.x + 26, r.centery + 4, 32, None)
                ui.text(surf, "empty", (r.x + 50, r.centery), 17, DIM, "midleft")
            ui.text(surf, str(i + 1), (r.right - 8, r.y + 6), 15, DIM, "topright")

        # leak tools
        ui.text_outline(surf, "TOOLS", (P.x + 12, 371), 18, MUTED)
        ui.text(surf, "drag to a leak", (P.right - 10, 375), 14, DIM, "topright")
        for i, (tl, r) in enumerate(zip(TOOLS, self.tool_rects)):
            have = tl["id"] in w.tools
            sel = self.tool == tl["id"]
            hover = r.collidepoint(mouse)
            if have:
                if sel:
                    g = ui.glow(r.w, r.h, WHITE, 10, 8)
                    g.set_alpha(int(120 + 100 * (math.sin(t * 8) + 1) / 2))
                    surf.blit(g, (r.x - 8, r.y - 8))
                bcol = WHITE if sel else (GOLD if hover else (74, 100, 136))
                ui.panel(surf, r, PANEL_LIGHT, 10, bcol, 3 if (sel or hover) else 2, shadow=False)
                if not (self.tool_drag == tl["id"] and self.drag_moved):
                    tool_icon(surf, tl["id"], r.centerx - 3, r.y + 18, 22, PANEL_LIGHT)
                ui.text(surf, tl["short"], (r.centerx, r.bottom - 8), 13, WHITE, "center", bold=True)
                ui.text(surf, str(5 + i), (r.right - 3, r.y + 1), 12, DIM, "topright")
            else:
                ui.panel(surf, r, PANEL_DARK, 10, (44, 64, 90), 2, shadow=False)
                padlock(surf, r.centerx, r.y + 19, DIM)
                ui.text(surf, ("%gk pts" % (tl["unlock"] / 1000.0)), (r.centerx, r.bottom - 8), 13, DIM, "center")

        # combo (compact row)
        cy = P.bottom - 17
        ui.text_outline(surf, "COMBO", (P.x + 12, cy), 16, MUTED, "midleft")
        for i in range(5):
            on = i < w.combo
            x = P.x + 78 + i * 14
            if on:
                g = ui.glow(8, 8, GOLD, 4, 4)
                surf.blit(g, (x - 8, cy - 8))
            pygame.draw.circle(surf, GOLD if on else (40, 56, 78), (x, cy), 5)
            if on:
                pygame.draw.circle(surf, (255, 246, 200), (x - 1, cy - 2), 1)
        if w.combo >= 2:
            size = int(26 + self.combo_flash * 16)
            ui.text_outline(surf, "x" + fmt_mult(combo_mult(w.combo)), (P.right - 10, cy), size, GOLD, "midright")

    def draw_bottom(self, surf):
        P = BOTTOM_BAR
        ui.panel(surf, P, PANEL_DARK, 10)
        lines = []
        if self.hint:
            lines.append(("hint", HINTS[self.hint], WARN))
        for txt, col, ttl in self.toasts:
            if len(lines) >= 2:
                break
            lines.append(("toast", txt, col))
        for j, (kind, txt, col) in enumerate(lines):
            y = P.y + 6 + j * 22
            x = P.x + 12
            if kind == "hint":
                pill = pygame.Rect(x, y + 1, 42, 18)
                pygame.draw.rect(surf, GOLD, pill, border_radius=9)
                ui.text(surf, "TIP", pill.center, 16, BLACK, "center", bold=True)
                x += 52
            size = 20 if j == 0 else 18
            if j > 0 and kind == "toast":
                col = ui.mix(col, MUTED, 0.35)
            ui.text(surf, txt, (x, y), size, col)

    def draw_end(self, surf):
        w = self.world
        k = min(1.0, self.end_t / 0.4)
        r = pygame.Rect(0, 0, 580, 136)
        r.center = (480, 250)
        ui.panel(surf, r, PANEL_DARK, 18, BAD if w.failed else GOOD, 4)
        if w.failed:
            ui.text_outline(surf, "THE FAMILY HAS HAD ENOUGH", (480, 226), 42, BAD, "center")
            ui.text(surf, "Too many needs went unmet. Try again!", (480, 274), 24, MUTED, "center")
        else:
            ui.text_gradient(surf, "DAY COMPLETE!", (480, 226), int(30 + 26 * k), (210, 255, 220), GOOD)
            ui.text(surf, "You made it to 22:00 with %d L left." % round(w.tank), (480, 276), 24, WHITE, "center")


# =====================================================================
# SUMMARY
# =====================================================================
class SummaryScene(Scene):
    def __init__(self, app, day, res, daily_info=None):
        super().__init__(app)
        self.day, self.res, self.daily = day, res, daily_info
        s = app.save
        tools_before = unlocked_tools(savemod.campaign_score(s))
        if daily_info:                      # the daily crisis has its own best + streak
            prev = daily.state(s)["best"] if daily.played_today(s, daily_info) else None
            self.first_try = daily.record(s, daily_info, res)
            self.new_best = prev is not None and res["score"] > prev
        else:
            self.new_best = res["score"] > s["best"][day]
            if self.new_best:
                s["best"][day] = res["score"]
            s["stars"][day] = max(s["stars"][day], res["stars"])
        if res["survived"]:
            if not daily_info:
                s["unlocked"] = max(s["unlocked"], min(len(DAYS), day + 2))
            s["totals"]["days"] += 1
        s["credits"] += res["credits"]
        s["totals"]["saved"] = round(s["totals"]["saved"] + res["reused"], 1)
        s["totals"]["leaks"] += res["leaks_fixed"]
        s["totals"]["rice"] += res["rice_on_plants"]
        checks = [
            ("first_drop", res["reuse_count"] > 0),
            ("rice_whisperer", s["totals"]["rice"] >= 10),
            ("plumber", s["totals"]["leaks"] >= 25),
            ("quick_hands", res["quick_fixes"] > 0),
            ("chain_master", res["max_combo"] >= 4),
            ("zero_drop", res["survived"] and res["waste"] < 5),
            ("perfectionist", res["stars"] == 3),
            ("water_saver", s["totals"]["saved"] >= 100),
            ("week_survivor", all(x > 0 for x in s["stars"])),
        ]
        self.new_ach = [a for a, ok in checks if ok and a not in s["achievements"]]
        self.new_tools = [t for t in unlocked_tools(savemod.campaign_score(s)) if t not in tools_before]
        s["achievements"].extend(self.new_ach)
        self.ach_shown = False
        app.persist()
        savemod.submit_score(s)

        self.week_done = res["survived"] and day == len(DAYS) - 1 and not daily_info
        self.revealed = 0
        self.score_disp = 0.0

        has_next = res["survived"] and day < len(DAYS) - 1 and not daily_info
        nxt = day + 1 if has_next else None
        if daily_info:
            self.next_day = None
            specs = [
                (140, "MENU", lambda: app.change(MenuScene(app)), (84, 96, 118), 24),
                (180, "TRY AGAIN (R)", self.retry, WATER_DARK, 24),
                (250, "SHARE RESULT", self.share, DAILY_COLOR, 28),
            ]
            self.layout(specs)
            return
        specs = [
            (140, "MENU", lambda: app.change(MenuScene(app)), (84, 96, 118), 24),
            (160, "SHOP", lambda: app.change(ShopScene(
                app, after=(lambda: BriefingScene(app, nxt)) if nxt is not None else None,
                after_label="NEXT DAY")), (96, 82, 156), 24),
        ]
        if has_next:
            specs.append((160, "RETRY (R)", self.retry, WATER_DARK, 24))
            specs.append((220, "NEXT DAY", lambda: app.change(BriefingScene(app, nxt)), GOOD, 26))
        elif self.week_done:
            specs.append((160, "RETRY (R)", self.retry, WATER_DARK, 24))
            specs.append((220, "LEADERBOARD", lambda: app.change(LeaderboardScene(app)), GOOD, 24))
        else:
            specs.append((220, "TRY AGAIN (R)", self.retry, GOOD, 26))
        self.layout(specs)
        self.next_day = nxt

    def layout(self, specs):
        total = sum(sp[0] for sp in specs) + 16 * (len(specs) - 1)
        x = (WIDTH - total) // 2
        for wdt, label, action, col, size in specs:
            self.buttons.append(ui.Button((x, 476, wdt, 48), label, action, col, size))
            x += wdt + 16

    def retry(self):
        self.app.change(PlayScene(self.app, self.day, self.daily))

    def share(self):
        text = daily.share_text(self.daily, self.res, daily.state(self.app.save)["streak"])
        if daily.copy(text):
            self.app.fx.banner("COPIED!", "Paste your result anywhere and challenge friends.", GOOD)
            self.app.audio.play("buy")
        else:
            self.app.fx.banner("COULDN'T COPY", "The browser blocked the clipboard - try again.", BAD)
            self.app.audio.play("error")

    def handle(self, e):
        if super().handle(e):
            return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_r:
            self.retry()
            return True
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.daily:
                self.share()
            elif self.next_day is not None:
                self.app.change(BriefingScene(self.app, self.next_day))
            else:
                self.app.change(PlayScene(self.app, self.day))
            return True
        return False

    def update(self, dt):
        super().update(dt)
        r = self.res
        while self.revealed < 3 and self.t > 0.6 + self.revealed * 0.45:
            i = self.revealed
            self.revealed += 1
            if r["flags"][i]:
                self.app.audio.play("star")
                self.app.fx.sparkle(400 + i * 80, 96, GOLD, 22)
        if self.t > 0.5:
            self.score_disp = min(float(r["score"]), self.score_disp + max(30.0, r["score"]) * dt * 0.9)
        if not self.ach_shown and self.t > 2.2:
            self.ach_shown = True
            for a in self.new_ach:
                title = [x for x in ACHIEVEMENTS if x[0] == a][0]
                self.app.fx.banner("ACHIEVEMENT: " + title[1], title[2])
            for tid in self.new_tools:
                tl = TOOL_BY_ID[tid]
                self.app.fx.banner("NEW TOOL: " + tl["name"].upper(), tl["tag"], GOOD)
            if self.new_ach or self.new_tools:
                self.app.audio.play("achieve")
        if self.week_done and int(self.t * 3) != int((self.t - dt) * 3):
            import random
            self.app.fx.sparkle(random.randint(100, 860), random.randint(60, 200), random.choice([GOLD, WATER_LIGHT, GOOD]), 16)

    def draw(self, surf):
        ui.background(surf, self.t)
        r, c = self.res, DAYS[self.day]
        if self.daily:
            title = "CRISIS #%d %s" % (self.daily["num"], "SURVIVED!" if r["survived"] else "FAILED")
            tcol = DAILY_COLOR if r["survived"] else BAD
        elif self.week_done:
            title, tcol = "WEEK COMPLETE!", GOLD
        elif r["survived"]:
            title, tcol = "DAY %d COMPLETE" % (self.day + 1), GOOD
        else:
            title, tcol = "DAY %d FAILED" % (self.day + 1), BAD
        ui.text_gradient(surf, title, (480, 38), 56, ui.brighten(tcol, 70), tcol)
        credits_chip(surf, self.app, WIDTH - 14, 12)

        labels = ["Survived", "Waste <= %d L" % c["waste_goal"], "Reuse x%d" % c["reuse_goal"]]
        for i in range(3):
            sx = 400 + i * 80
            on = i < self.revealed and r["flags"][i]
            if i < self.revealed:
                age = self.t - (0.6 + i * 0.45)
                pop = 1.0 + max(0.0, 0.5 - age) * 0.8 if on else 1.0
                ui.star(surf, sx, 96, 28 * pop, GOLD if on else (60, 72, 92))
            else:
                ui.star(surf, sx, 96, 28, (40, 50, 66))
            ui.text(surf, labels[i], (sx, 134), 15, WHITE if on else DIM, "center")

        # stats
        L = pygame.Rect(40, 160, 430, 300)
        ui.panel(surf, L, PANEL, 14, PANEL_LIGHT, 2)
        ui.text(surf, "TODAY'S WATER", (L.x + 18, L.y + 14), 20, GOLD, bold=True)
        rows = [
            ("Tasks completed", "%d" % r["tasks_done"] + ("  (%d missed)" % r["tasks_missed"] if r["tasks_missed"] else ""), WHITE),
            ("Tank water used", "%d L" % round(r["fresh_used"]), WHITE),
            ("Water reused", "%d L  (%dx)" % (round(r["reused"]), r["reuse_count"]), GOOD),
            ("Water wasted", "%.1f L" % r["waste"], BAD if r["waste"] > c["waste_goal"] else WHITE),
            ("Water hacks found", "%d / %d" % (len(self.app.save["hacks"]), len(HACKS))
             + ("  NEW!" if r.get("new_hacks") else ""), HACK_COLOR),
            ("Leaks fixed", "%d  (%d quick)" % (r["leaks_fixed"], r["quick_fixes"]), WHITE),
            ("Best combo", "x" + fmt_mult(combo_mult(r["max_combo"])) if r["max_combo"] >= 2 else "-", GOLD),
            ("Left in tank", "%d L" % round(r["tank_left"]), WATER_LIGHT),
            ("Family mood", "%d%%" % r["happiness"], WHITE),
        ]
        for i, (k, v, col) in enumerate(rows):
            y = L.y + 48 + i * 27
            ui.text(surf, k, (L.x + 18, y), 20, MUTED)
            ui.text(surf, v, (L.right - 18, y), 20, col, "topright", bold=True)

        R = pygame.Rect(490, 160, 430, 300)
        ui.panel(surf, R, PANEL, 14, PANEL_LIGHT, 2)
        if self.daily:
            ds = daily.state(self.app.save)
            ui.text(surf, "YOUR SHARE CARD", (R.x + 18, R.y + 14), 20, DAILY_COLOR, bold=True)
            info = "Daily #%d  -  %s" % (self.daily["num"], self.daily["label"])
            if ds["streak"] > 1:
                info += "  -  %d-day streak" % ds["streak"]
            ui.text(surf, info, (R.x + 18, R.y + 42), 19, WHITE)
            events = daily.timeline(r.get("log", ""))
            for i, ch in enumerate(events):
                log_icon(surf, ch, R.x + 30 + i * 24, R.y + 82)
            if not events:
                ui.text(surf, "(no actions this time)", (R.x + 18, R.y + 72), 18, DIM)
            ui.text(surf, "Same crisis for everyone today. Copy it and challenge friends!",
                    (R.x + 18, R.y + 104), 17, MUTED)
            ui.text(surf, "Best today: {:,}   Tries: {}".format(ds["best"], ds["tries"]), (R.x + 18, R.y + 126), 17, GOLD)
            y = R.y + 140
        elif r["survived"]:
            ui.text(surf, "REAL-WORLD IMPACT", (R.x + 18, R.y + 14), 20, GOLD, bold=True)
            y = ui.text_block(surf, "You reused %d L of water that would have gone down the drain. That's:" % round(r["reused"]),
                              R.x + 18, R.y + 44, R.w - 36, 19, WHITE)
            for txt in ("%d glasses of drinking water" % (r["reused"] / 0.25),
                        "%.1f minutes of a running shower" % (r["reused"] / 9.0)):
                ui.drop(surf, R.x + 28, y + 12, 5, WATER_C)
                ui.text(surf, txt, (R.x + 42, y + 2), 19, WATER_LIGHT)
                y += 24
        else:
            ui.text(surf, "WHAT WENT WRONG?", (R.x + 18, R.y + 14), 20, GOLD, bold=True)
            y = ui.text_block(surf, "The family ran out of patience. Reuse more water, fix leaks faster, "
                                    "close the valve before overflow - or buy upgrades in the shop.",
                              R.x + 18, R.y + 44, R.w - 36, 19, WHITE)
        y = max(y + 10, R.y + 158)
        pygame.draw.line(surf, PANEL_LIGHT, (R.x + 18, y), (R.right - 18, y), 2)
        y += 10
        for k, v in (("Task score", r["base_score"]), ("Tank bonus", r["tank_bonus"]), ("Star bonus", r["star_bonus"])):
            ui.text(surf, k, (R.x + 18, y), 19, MUTED)
            ui.text(surf, ("+%d" % v) if k != "Task score" else str(v), (R.right - 18, y), 19, WHITE, "topright")
            y += 22
        ui.text(surf, "TOTAL", (R.x + 18, y + 6), 26, WHITE, bold=True)
        ui.text_outline(surf, str(int(self.score_disp)), (R.right - 16, y), 38, GOLD, "topright")
        if self.new_best and self.score_disp >= r["score"] and r["score"] > 0:
            ui.text(surf, "NEW BEST!", (R.centerx, y + 16), 20, GOOD if int(self.t * 3) % 2 else WHITE, "center", bold=True)
        ui.drop(surf, R.x + 24, R.bottom - 14, 5, GOLD)
        ui.text(surf, "+%d credits for the shop" % r["credits"], (R.x + 36, R.bottom - 24), 19, GOLD)
        self.draw_buttons(surf)


# =====================================================================
# SHOP
# =====================================================================
UPGRADE_ICONS = {
    "aerator": "sink", "bucket_bath": "shower", "dual_flush": "toilet", "extra_bucket": "bucket2",
    "float_valve": "tank", "leak_sensor": "sensor", "rain_barrel": "barrel",
}


class ShopScene(Scene):
    def __init__(self, app, back=None, after=None, after_label="CONTINUE"):
        super().__init__(app)
        self.back = back or (lambda: MenuScene(app))
        self.cards = []
        for i, u in enumerate(UPGRADES):
            if i < 4:
                x = 36 + i * 226
                y = 96
            else:
                x = 149 + (i - 4) * 226
                y = 268
            self.cards.append((pygame.Rect(x, y, 210, 156), u))
        self.flash = {}
        self.buttons = [ui.Button((40, 474, 160, 48), "BACK", lambda: app.change(self.back()), (84, 96, 118), 24)]
        if after:
            self.buttons.append(ui.Button((720, 474, 200, 48), after_label, lambda: app.change(after()), GOOD, 26))

    def handle(self, e):
        if super().handle(e):
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for r, u in self.cards:
                if r.collidepoint(e.pos):
                    self.buy(u, r)
                    return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.change(self.back())
            return True
        return False

    def buy(self, u, rect):
        s = self.app.save
        if u["id"] in s["upgrades"]:
            return
        if s["credits"] < u["cost"]:
            self.flash[u["id"]] = 0.6
            self.app.audio.play("error")
            return
        s["credits"] -= u["cost"]
        s["upgrades"].append(u["id"])
        self.app.persist()
        self.app.audio.play("buy")
        self.app.fx.sparkle(rect.centerx, rect.centery, GOLD, 30)
        self.app.fx.float_text(rect.centerx, rect.y + 20, "INSTALLED!", GOOD, 26)

    def update(self, dt):
        super().update(dt)
        for k in list(self.flash):
            self.flash[k] -= dt
            if self.flash[k] <= 0:
                del self.flash[k]

    def draw(self, surf):
        ui.background(surf, self.t)
        s = self.app.save
        ui.text_outline(surf, "UPGRADE SHOP", (40, 24), 46, WHITE)
        ui.text(surf, "Every litre you reuse earns credits. Spend them on real water-saving fixes.", (42, 66), 20, MUTED)
        credits_chip(surf, self.app, WIDTH - 36, 30)
        mouse = pygame.mouse.get_pos()
        for r, u in self.cards:
            owned = u["id"] in s["upgrades"]
            afford = s["credits"] >= u["cost"]
            hover = r.collidepoint(mouse) and not owned
            border = GOOD if owned else (BAD if u["id"] in self.flash else (GOLD if hover and afford else PANEL_LIGHT))
            rr = r.move(0, -3) if hover else r
            ui.panel(surf, rr, PANEL, 14, border, 3 if owned or hover else 2)
            bx, by = rr.x + 32, rr.y + 34                                # round icon badge
            pygame.draw.circle(surf, (14, 26, 46), (bx, by + 2), 25)
            pygame.draw.circle(surf, (24, 44, 72), (bx, by), 24)
            pygame.draw.circle(surf, GOOD if owned else (64, 96, 136), (bx, by), 24, 2)
            mini_icon(surf, UPGRADE_ICONS[u["id"]], bx, by, self.t, 0.78)     # sits inside the medallion
            size = 20 if ui.font(20, True).size(u["name"])[0] <= rr.w - 76 else 17
            ui.text(surf, u["name"], (rr.x + 64, rr.y + 24), size, WHITE, bold=True)
            ui.text_block(surf, u["desc"], rr.x + 14, rr.y + 62, rr.w - 28, 18, MUTED, 2)
            pill = pygame.Rect(rr.x + 14, rr.bottom - 36, rr.w - 28, 26)
            if owned:
                pygame.draw.rect(surf, ui.mix(GOOD, BLACK, 0.5), pill, border_radius=13)
                ui.text(surf, "INSTALLED", pill.center, 19, GOOD, "center", bold=True)
            else:
                if afford:
                    pygame.draw.rect(surf, ui.mix(GOLD, BLACK, 0.35), pill, border_radius=13)
                    ui.drop(surf, pill.x + 18, pill.centery + 4, 5, GOLD)
                    ui.text(surf, "%d   BUY" % u["cost"], pill.center, 20, WHITE, "center", bold=True)
                else:                                                    # crisp slate "locked" pill
                    pygame.draw.rect(surf, (44, 60, 88), pill, border_radius=13)
                    pygame.draw.rect(surf, (74, 96, 130), pill, 1, border_radius=13)
                    ui.drop(surf, pill.x + 18, pill.centery + 4, 5, (150, 172, 204))
                    ui.text(surf, "%d   NEED %d MORE" % (u["cost"], u["cost"] - s["credits"]), pill.center, 18,
                            (190, 204, 226), "center", bold=True)
        self.draw_buttons(surf)


# =====================================================================
# LEADERBOARD
# =====================================================================
class LeaderboardScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.board = savemod.read_leaderboard()
        self.poll = 0.0
        self.ask = 0.0
        if savemod.campaign_score(app.save) > 0:
            savemod.submit_score(app.save)      # the bridge refreshes the board after posting
        savemod.request_leaderboard()
        self.buttons = [ui.Button((380, 482, 200, 46), "BACK", lambda: app.change(MenuScene(app)), WATER_DARK, 24)]

    def handle(self, e):
        if super().handle(e):
            return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.change(MenuScene(self.app))
            return True
        return False

    def update(self, dt):
        super().update(dt)
        self.poll += dt
        self.ask += dt
        if self.poll > 1.0:
            self.poll = 0.0
            self.board = savemod.read_leaderboard()
        if self.ask > 20.0:                     # refresh only while this screen is open
            self.ask = 0.0
            savemod.request_leaderboard()

    def draw(self, surf):
        ui.background(surf, self.t)
        ui.text_gradient(surf, "LEADERBOARD", (480, 40), 50, (255, 236, 160), GOLD)
        s = self.app.save
        ui.text(surf, "Your campaign score: %d   (sum of your best day scores)" % savemod.campaign_score(s),
                (480, 78), 20, GOLD, "center")
        P = pygame.Rect(130, 100, 700, 370)
        ui.panel(surf, P, PANEL, 14, PANEL_LIGHT, 2)
        if not savemod.WEB:
            ui.text(surf, "The online leaderboard works in the browser version.", (480, 260), 24, MUTED, "center")
            return self.draw_buttons(surf)
        if not self.board:
            dots = "." * (int(self.t * 3) % 4)
            ui.text(surf, "Connecting to the leaderboard" + dots, (480, 260), 24, MUTED, "center")
            return self.draw_buttons(surf)
        cols = [(P.x + 30, "#"), (P.x + 80, "PLAYER"), (P.x + 380, "SCORE"), (P.x + 490, "REUSED"), (P.x + 610, "DAYS")]
        for x, h in cols:
            ui.text(surf, h, (x, P.y + 16), 17, MUTED, bold=True)
        top = self.board.get("top", [])[:10]
        for i, row in enumerate(top):
            y = P.y + 44 + i * 28
            me = row.get("name") == s["name"]
            if me:
                pygame.draw.rect(surf, PANEL_LIGHT, (P.x + 16, y - 3, P.w - 32, 26), border_radius=6)
            col = GOLD if i == 0 else (WHITE if i < 3 else MUTED)
            ui.text(surf, str(i + 1), (cols[0][0], y), 20, col, bold=True)
            ui.text(surf, str(row.get("name", "?"))[:16], (cols[1][0], y), 20, WHITE if me else col)
            ui.text(surf, str(row.get("score", 0)), (cols[2][0], y), 20, col)
            ui.text(surf, "%d L" % float(row.get("litres_saved", 0)), (cols[3][0], y), 20, WATER_LIGHT)
            ui.text(surf, "%d/7" % int(row.get("days_done", 0)), (cols[4][0], y), 20, col)
        if not top:
            ui.text(surf, "No scores yet - be the first!", (480, 260), 24, MUTED, "center")
        total = self.board.get("community_litres", 0)
        players = self.board.get("players", 0)
        ui.text(surf, "Together, %d players have reused %d L of water." % (players, total),
                (480, P.bottom - 26), 20, GOOD, "center")
        self.draw_buttons(surf)


# =====================================================================
# ACHIEVEMENTS
# =====================================================================
class AchievementsScene(Scene):
    def __init__(self, app, tab=0):
        super().__init__(app)
        self.tab = tab
        self.buttons = [
            ui.Button((380, 482, 200, 46), "BACK", lambda: app.change(MenuScene(app)), WATER_DARK, 24),
            ui.Button((290, 60, 184, 36), "ACHIEVEMENTS", lambda: self.set_tab(0), GOLD if tab == 0 else (60, 72, 92), 20),
            ui.Button((486, 60, 184, 36), "WATER HACKS", lambda: self.set_tab(1), HACK_COLOR if tab == 1 else (60, 72, 92), 20),
        ]

    def set_tab(self, tab):
        self.app.change(AchievementsScene(self.app, tab))

    def handle(self, e):
        if super().handle(e):
            return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.change(MenuScene(self.app))
            return True
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
            self.set_tab(1 - self.tab)
            return True
        return False

    def draw(self, surf):
        ui.background(surf, self.t)
        if self.tab == 1:
            self.draw_hacks(surf)
        else:
            got = self.app.save["achievements"]
            ui.text_gradient(surf, "ACHIEVEMENTS", (480, 30), 46, (255, 236, 160), GOLD)
            ui.text(surf, "%d / %d unlocked" % (len(got), len(ACHIEVEMENTS)), (480, 108), 19, GOLD, "center")
            for i, (aid, name, desc) in enumerate(ACHIEVEMENTS):
                c, r = i % 2, i // 2
                box = pygame.Rect(50 + c * 440, 124 + r * 70, 420, 62)
                on = aid in got
                ui.panel(surf, box, PANEL if on else PANEL_DARK, 12, GOLD if on else (40, 56, 76), 2)
                ui.star(surf, box.x + 34, box.centery, 18, GOLD if on else (50, 62, 80))
                ui.text(surf, name, (box.x + 64, box.y + 10), 22, WHITE if on else DIM, bold=True)
                ui.text(surf, desc, (box.x + 64, box.y + 36), 18, MUTED if on else DIM)
        self.draw_buttons(surf)

    def draw_hacks(self, surf):
        got = self.app.save["hacks"]
        ui.text_gradient(surf, "WATER HACKS", (480, 30), 46, (230, 220, 255), HACK_COLOR)
        ui.text(surf, "%d / %d discovered - use a bucket of used water on a task during a day to reveal one" % (len(got), len(HACKS)),
                (480, 108), 19, HACK_COLOR, "center")
        for i, (water, task, name, desc) in enumerate(HACKS):
            c, r = i % 2, i // 2
            box = pygame.Rect(50 + c * 440, 124 + r * 82, 420, 72)
            if i == len(HACKS) - 1 and len(HACKS) % 2:
                box.x = 270                                   # centre the odd one out
            on = name in got
            ui.panel(surf, box, PANEL if on else PANEL_DARK, 12, HACK_COLOR if on else (40, 56, 76), 2)
            cx, cy = box.x + 36, box.centery
            if on:
                pygame.draw.circle(surf, ui.mix(WATER[water]["color"], BLACK, 0.4), (cx, cy), 24)
                ui.drop(surf, cx, cy + 8, 11, WATER[water]["color"])
                ui.text(surf, name, (box.x + 72, box.y + 10), 22, WHITE, bold=True)
                ui.text(surf, "%s -> %s" % (WATER[water]["name"], TASKS[task]["name"].lower()), (box.x + 72, box.y + 34), 16, HACK_COLOR)
                ui.text(surf, desc, (box.x + 72, box.y + 52), 15, MUTED)
            else:                                  # hidden: show the water's colour and a riddle
                col = WATER[water]["color"]
                pygame.draw.circle(surf, (40, 52, 70), (cx, cy), 24)
                pygame.draw.circle(surf, ui.mix(col, PANEL_DARK, 0.35), (cx, cy), 24, 3)
                ui.text_outline(surf, "?", (cx, cy), 30, ui.mix(col, WHITE, 0.3), "center")
                ui.text(surf, "? ? ?", (box.x + 72, box.y + 10), 22, DIM, bold=True)
                ui.text(surf, WATER[water]["name"] + " hack", (box.x + 72, box.y + 34), 16, ui.mix(col, MUTED, 0.4))
                ui.text(surf, HACK_CLUES.get(name, ""), (box.x + 72, box.y + 52), 15, MUTED)
