"""Daily Crisis: one seeded day that is the same for every player today, plus a share card.

The date (YYYYMMDD) is the random seed, so everyone gets the same leaks, chores and
surprise twists. Nothing is stored on the server - it costs nothing to run.
"""
import datetime
import random
import sys

EPOCH = datetime.date(2026, 12, 22)      # Daily Crisis #1
BASE_DAYS = (1, 2, 3, 4, 5)              # which week day's rules the crisis uses (Tue..Sat)
TWISTS = 3                               # one more surprise than a normal day
MAX_TIMELINE = 16

# share-card symbols (our own water theme)
DROP, EMPTY = "\U0001F4A7", "⚪"     # earned / missed star
RECYCLE, WRENCH, SPLASH, BUCKET, FIRE = "♻️", "\U0001F527", "\U0001F4A6", "\U0001FAA3", "\U0001F525"
HOUSE = "\U0001F3E0"
TIMELINE = {"r": RECYCLE, "f": "\U0001F6B0", "x": WRENCH, "m": "❌", "s": FIRE, "h": "\U0001F4A1", "c": BUCKET}


def info(day=None):
    d = day or datetime.date.today()
    seed = int(d.strftime("%Y%m%d"))
    return {
        "date": d.isoformat(),
        "seed": seed,
        "num": max(1, (d - EPOCH).days + 1),
        "base": random.Random(seed).choice(BASE_DAYS),
        "label": "%s %d" % (d.strftime("%b"), d.day),
    }


def state(save):
    d = save.get("daily")
    if not isinstance(d, dict):
        d = save["daily"] = {}
    for k, v in (("last", ""), ("streak", 0), ("best", 0), ("tries", 0)):
        d.setdefault(k, v)
    return d


def played_today(save, inf):
    return state(save)["last"] == inf["date"]


def record(save, inf, res):
    """Store today's result. Returns True if this was today's first try."""
    d = state(save)
    first = d["last"] != inf["date"]
    if first:
        yesterday = (datetime.date.fromisoformat(inf["date"]) - datetime.timedelta(days=1)).isoformat()
        d["streak"] = d["streak"] + 1 if d["last"] == yesterday else 1
        d["last"] = inf["date"]
        d["best"] = res["score"]
        d["tries"] = 1
    else:
        d["best"] = max(d["best"], res["score"])
        d["tries"] += 1
    return first


def timeline(log):
    """The run as a short list of event letters (r f x m s h c), at most MAX_TIMELINE long."""
    if len(log) <= MAX_TIMELINE:
        return list(log)
    n = len(log)
    picks = [log[int(i * n / MAX_TIMELINE)] for i in range(MAX_TIMELINE)]
    for special in "smh":            # never drop the dramatic moments
        if special in log and special not in picks:
            picks[-1 - "smh".index(special)] = special
    return picks


def page_url():
    if sys.platform != "emscripten":
        return ""
    try:
        import platform
        return str(platform.window.location.origin)
    except Exception:
        return ""


def share_text(inf, res, streak):
    stars = DROP * res["stars"] + EMPTY * (3 - res["stars"])
    lines = [
        "AquaDay Daily Crisis #%d (%s)" % (inf["num"], inf["label"]),
        "%s %s | %d L left" % (stars, "survived!" if res["survived"] else "family gave up", round(res["tank_left"])),
        "%s %d L reused | %s %d leaks fixed | %s %d L wasted" % (
            RECYCLE, round(res["reused"]), WRENCH, res["leaks_fixed"], SPLASH, round(res["waste"])),
        HOUSE + "".join(TIMELINE.get(c, "") for c in timeline(res.get("log", ""))),
        "Score: {:,}".format(res["score"]) + (" | %s %d-day streak" % (FIRE, streak) if streak > 1 else ""),
    ]
    url = page_url()
    if url:
        lines.append(url)
    return "\n".join(lines)


def copy(text):
    """Put text on the clipboard. True if it (probably) worked."""
    if sys.platform == "emscripten":
        try:
            import platform
            w = platform.window
            try:
                w.aquadayCopy(text)          # helper from server/bridge.js (has a fallback)
                return True
            except Exception:
                w.navigator.clipboard.writeText(text)
                return True
        except Exception:
            return False
    try:
        import pygame
        if not pygame.scrap.get_init():
            pygame.scrap.init()
        pygame.scrap.put_text(text)
        return True
    except Exception:
        return False
