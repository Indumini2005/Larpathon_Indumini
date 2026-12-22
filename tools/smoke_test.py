"""Headless smoke test: drives every screen with fake input and saves screenshots.

    python tools/smoke_test.py [output_dir]

Exits non-zero on any exception. Uses a temporary save file, never your real one.
"""
import os
import sys
import tempfile

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game")
sys.path.insert(0, GAME)

import pygame  # noqa: E402

import save as savemod  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="aquaday_shots_")
os.makedirs(OUT, exist_ok=True)
savemod.LOCAL_PATH = os.path.join(OUT, "test_save.json")
if os.path.exists(savemod.LOCAL_PATH):
    os.remove(savemod.LOCAL_PATH)

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()
screen = pygame.display.set_mode((960, 540))

import scenes  # noqa: E402
from engine import App  # noqa: E402

app = App(screen)
DT = 1 / 60


def frames(n):
    for _ in range(n):
        app.update(DT)
        app.draw()


def click(pos, up=True):
    app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    frames(1)
    if up:
        app.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=pos))
        frames(1)


def key(k, uni=""):
    app.handle(pygame.event.Event(pygame.KEYDOWN, key=k, unicode=uni, mod=0, scancode=0))
    frames(1)


def shot(name):
    app.draw()
    path = os.path.join(OUT, name + ".png")
    pygame.image.save(screen, path)
    print("saved", path)


def scene_name():
    return type(app.scene).__name__


# ---- intro: drop -> splash -> flood -> title -> name card
assert scene_name() == "IntroScene", scene_name()
frames(30)
shot("00a_intro_drop")
frames(45)
shot("00b_intro_splash")
frames(60)
shot("00c_intro_flood")
frames(110)
shot("00d_intro_name")
for ch in "Tester":
    key(pygame.K_a, ch)
app.handle(pygame.event.Event(pygame.TEXTINPUT, text="r"))   # duplicate of last KEYDOWN -> ignored
frames(10)
assert app.scene.field.text == "Tester", app.scene.field.text
shot("00e_intro_typed")
key(pygame.K_RETURN)
assert scene_name() == "MenuScene", scene_name()
assert app.save["name"] == "Tester" and app.save["name_set"]

# skip path: any key jumps straight to the name card, and that key is not typed
import intro  # noqa: E402
app.change(intro.IntroScene(app))
frames(5)
key(pygame.K_x, "x")
app.handle(pygame.event.Event(pygame.TEXTINPUT, text="x"))
frames(40)
assert app.scene.t >= intro.T_PANEL and app.scene.field.text == "Tester", app.scene.field.text
key(pygame.K_RETURN)
assert scene_name() == "MenuScene"

frames(30)
shot("01_menu")
app.change(scenes.HowToScene(app, then_day=0))
frames(10)
shot("02_howto")
click((480, 505))                       # GOT IT
assert scene_name() == "BriefingScene", scene_name()
shot("03_briefing")
app.change(scenes.MenuScene(app))
frames(5)
click((480, 232))                       # PLAY -> a brand-new player goes straight into Monday
assert scene_name() == "PlayScene", scene_name()

play = app.scene
w = play.world
# first-time coach: the first request gets a "click the speech bubble" callout with an arrow
for _ in range(60 * 12):
    frames(1)
    if play.coach and play.coach_target():
        break
assert play.coach and play.coach["key"] in ("task", "leak"), play.coach
frames(20)
shot("03b_coach_first")
# layout sanity: bubbles inside the house, never overlapping; every target reaches its own station
import house
bubs = {st: house.bubble_rect(st) for st in house.SPOTS}
for st, r in bubs.items():
    assert house.RECT.contains(r), st
    for st2, r2 in bubs.items():
        assert st == st2 or not r.colliderect(r2), (st, st2)
for st in house.SPOTS:
    w.requests[st] = type("R", (), {"frac": 1.0})()
w.ac_ready = True
for st in house.SPOTS:
    assert play.station_at(bubs[st].center) == st, st
    assert play.station_at(play.rects[st].center) == st, ("hot", st)
w.requests.clear()
w.ac_ready = False
for st in house.SPOTS:
    lx, ly = house.leak_pos(st)
    assert house.RECT.collidepoint(lx, ly), st
    for st2 in house.SPOTS:
        if st != st2:
            mx, my = house.leak_pos(st2)
            assert ((lx - mx) ** 2 + (ly - my) ** 2) ** 0.5 > 44, ("leaks too close", st, st2)
print("OK - house hotspots, bubbles and leaks are laid out cleanly")
# fast-forward until a few requests exist, serving some via real clicks
served_fresh = served_reuse = fixed = 0
took_mid = took_drag = False
took_coach_bucket = False
for step in range(60 * 160):
    frames(1)
    if w.finished:
        break
    if not took_coach_bucket and play.coach and play.coach["key"] == "bucket" and play.coach_target()[2]:
        took_coach_bucket = True
        shot("04b_coach_bucket")
    if step % 20 == 0:
        # fix leaks by clicking them
        for st in list(w.leaks):
            click(play.leak_pos(st))
            fixed += 1
        # reuse buckets via drag-and-drop when possible
        for st, rq in list(w.requests.items()):
            if play.world.requests.get(st) is not rq:
                continue
            slot = next((i for i, b in enumerate(w.buckets) if b and w.accepts(rq.task, b)), None)
            if slot is not None and rq.age > 0.3:
                src = play.slot_rects[slot].center
                dst = play.target(st)
                app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=src))
                app.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=dst, rel=(0, 0), buttons=(1, 0, 0)))
                pygame.mouse.set_pos(dst)
                frames(1)
                if not took_drag:
                    took_drag = True
                    shot("05_play_dragging")
                app.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=dst))
                frames(1)
                served_reuse += 1
            elif rq.age > 0.9 and not w.task_output(rq.task)[0] is None or rq.age > 1.2:
                # alternate between the speech bubble and the fixture itself
                click(play.target(st) if served_fresh % 2 else play.rects[st].center)
                served_fresh += 1
        if w.ac_ready:
            click(play.target("ac"))
        win = w.supply_window()
        if win and w.valve_open and w.tank > 195:
            key(pygame.K_SPACE)
    if not took_mid and w.hour > 8.2 and w.requests:
        took_mid = True
        shot("04_play_mid")

print("fresh", served_fresh, "reuse", served_reuse, "leak clicks", fixed, "finished", w.finished)
assert w.finished
frames(60 * 3)
assert scene_name() == "SummaryScene", scene_name()
frames(60 * 3)
shot("06_summary")

app.change(scenes.ShopScene(app))
app.save["credits"] = 200
frames(5)
click(app.scene.cards[0][0].center)     # buy aerator
frames(20)
shot("07_shop")
assert "aerator" in app.save["upgrades"]

app.change(scenes.LeaderboardScene(app))
frames(5)
shot("08_leaderboard")
app.change(scenes.AchievementsScene(app))
frames(5)
shot("09_achievements")
app.change(scenes.NameScene(app))
for ch in "Ana":
    key(pygame.K_a, ch)
frames(5)
shot("10_name")
key(pygame.K_RETURN)
assert scene_name() == "MenuScene"

# every day + pause overlay + failure path
for d in range(7):
    app.change(scenes.BriefingScene(app, d))
    frames(2)
    if d == 2:
        shot("11_briefing_day3")
    app.change(scenes.PlayScene(app, d))
    frames(60 * 4)
    if d == 6:
        key(pygame.K_ESCAPE)
        shot("12_paused")
        key(pygame.K_ESCAPE)
# let the last day run unattended -> should fail or finish
for _ in range(60 * 160):
    frames(1)
    if scene_name() == "SummaryScene":
        break
frames(60 * 3)
shot("13_summary_unattended")
print("OK - all scenes ran. Screenshots in", OUT)

# ---- addictive extras: twists, streak, hacks, daily crisis, share card
import daily  # noqa: E402
from world import World  # noqa: E402
a, b = World(3, (), seed=20261222, twists=3), World(3, (), seed=20261222, twists=3)
assert a.pending == b.pending and a.twists == b.twists and len(a.twists) == 3, "daily seed must be deterministic"
app.change(scenes.PlayScene(app, 2))
play = app.scene
w = play.world
frames(60 * 5)
w.hour = 12.0                                 # outside supply hours: a surprise burst
w.twists = [(w.hour, "mains_cut")]
frames(20)
assert w.cut_at is not None and w.cut_burst and play.twist_card, "mains SMS should start a countdown card"
shot("14_twist_mains_cut")
for k in ("guests", "tap_running", "muddy_paws", "surprise_rain"):
    assert w._twist(k) or k == "surprise_rain", k
assert "sink" in w.leaks and w.leaks["sink"].clicks == 1
w.streak = 7.0
w.score += 300
play.on_event(("hack", "Soapy Scrub", "Laundry rinse water is already soapy - perfect for floors."))
frames(12)
shot("15_streak_and_hack")
assert "Soapy Scrub" in app.save["hacks"]
# a real reuse discovers a hack once, then never again
w2 = World(0, (), seed=1)
w2.requests.clear()
w2._spawn_request("mop")
w2.buckets[0] = "grey"
assert w2.use_bucket("mop", 0) and w2.new_hacks == ["Soapy Scrub"]
w2._spawn_request("mop")
w2.buckets[0] = "grey"
w2.use_bucket("mop", 0)
assert w2.new_hacks == ["Soapy Scrub"], w2.new_hacks
from data import reject_message  # noqa: E402
assert "RIP" in reject_message("plants", "grey")
# ---- leak tools: right tool fixes at once, wrong tool is rejected, catch bucket makes clear water
from world import Leak  # noqa: E402
w3 = World(1, (), seed=5, tools=["wrench", "tape", "catch"])
w3.leaks["sink"] = Leak("sink", 5, "spray")
assert not w3.use_tool("sink", "tape") and "sink" in w3.leaks
score0 = w3.score
assert w3.use_tool("sink", "wrench") and "sink" not in w3.leaks and w3.score >= score0 + 50
w3.leaks["toilet"] = Leak("toilet", 5, "drip")
assert not w3.use_tool("toilet", "wrench") and w3.use_tool("toilet", "tape")
w3.leaks["mop"] = Leak("mop", 5, "spray")
w3.leaks["stove"] = Leak("stove", 5, "drip")
assert w3.use_tool("mop", "catch") and not w3.use_tool("stove", "catch"), "only one catch bucket"
w3.buckets = [None, None, None]
w3.tank = 200
waste0 = w3.leak_lost
for _ in range(60 * 30):
    w3.update(1 / 60)
    if "clear" in w3.buckets:
        break
assert "clear" in w3.buckets and w3.catching is None, (w3.buckets, w3.leaks["mop"].caught)
assert not World(0, (), seed=1, tools=["wrench"]).use_tool("x", "tape")
# by hand still works, slowly (5 taps)
w3.leaks["garden"] = Leak("garden", 5, "spray")
for _ in range(5):
    w3.fix_leak("garden")
assert "garden" not in w3.leaks
# in the scene: drag the wrench from the tray onto a spraying leak
app.change(scenes.PlayScene(app, 1, daily_info=daily.info()))
play = app.scene
w = play.world
frames(30)
w.leaks.clear()
w.leaks["washer"] = Leak("washer", 5, "spray")
w.leaks["sink"] = Leak("sink", 5, "drip")
w.leaks["garden"] = Leak("garden", 5, "spray")
w.leaks["garden"].caught = 6.0
w.catching = "garden"
w.leaks["sink"].clicks = 3
src, dst = play.tool_rects[0].center, play.leak_pos("washer")
app.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=src))
app.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=dst, rel=(0, 0), buttons=(1, 0, 0)))
pygame.mouse.set_pos(dst)
frames(2)
shot("19_tool_dragging")
app.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=dst))
frames(2)
assert "washer" not in w.leaks, "dragging the wrench onto a spray should fix it"
key(pygame.K_6)                               # select tape, then click the drip
pygame.mouse.set_pos(play.leak_pos("sink"))
frames(2)
shot("20_tool_selected_hover")
click(play.leak_pos("sink"))
assert "sink" not in w.leaks and play.tool is None
# a brand-new player only has the wrench: locked tools refuse
app.save["best"] = [0] * 7
app.change(scenes.PlayScene(app, 0))
play = app.scene
assert play.world.tools == ["wrench"]
click(play.tool_rects[1].center)
assert play.tool is None
frames(10)
shot("21_tools_locked")
print("OK - leak tools: wrench, tape, catch bucket, drag/drop, keys and unlocks work")

app.change(scenes.PlayScene(app, 2))
play = app.scene
key(pygame.K_r)                               # instant retry
assert scene_name() == "PlayScene" and app.scene is not play
app.change(scenes.AchievementsScene(app, 1))
frames(5)
shot("16_hacks_tab")

info = daily.info()
app.change(scenes.MenuScene(app))
frames(30)
shot("17_menu_daily")
click((480, 288))                             # TODAY'S CRISIS
assert scene_name() == "PlayScene" and app.scene.daily == info, scene_name()
play = app.scene
assert play.world.rng is not None and len(play.world.twists) == daily.TWISTS
for _ in range(60 * 100):
    frames(1)
    if scene_name() == "SummaryScene":
        break
frames(60 * 3)
assert scene_name() == "SummaryScene" and app.scene.daily
assert app.save["daily"]["last"] == info["date"] and app.save["daily"]["tries"] == 1
shot("18_daily_summary")
res = app.scene.res
txt = daily.share_text(info, res, 3)
print(txt.encode("unicode_escape").decode())
assert txt.startswith("AquaDay Daily Crisis #%d" % info["num"]) and "3-day streak" in txt
key(pygame.K_r)                               # retry the same daily crisis
assert scene_name() == "PlayScene" and app.scene.daily == info
print("OK - twists, streak, hacks, daily crisis and share card work")

# ---- wide window (browser fills the window): game centred, ambient sides, mouse shifted
wide = pygame.display.set_mode((1400, 540))
app.set_screen(wide)
assert app.offset_x == (1400 - 960) // 2
app.change(scenes.MenuScene(app))
frames(20)
pygame.image.save(wide, os.path.join(OUT, "30_wide_menu.png"))
# click where PLAY appears on the wide screen -> must reach the briefing/how-to
click((480 + app.offset_x, 232))
assert scene_name() in ("BriefingScene", "PlayScene"), scene_name()
app.change(scenes.PlayScene(app, 0))
frames(60 * 6)
pygame.image.save(wide, os.path.join(OUT, "31_wide_play.png"))
print("OK - wide screen layout and mouse mapping work")
