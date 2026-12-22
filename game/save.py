"""Save data + leaderboard bridge.

In the browser (pygbag) saves live in localStorage. The leaderboard talks to the
FastAPI server through localStorage too: the game writes `aquaday_submit`, and a
small script injected by the server (server/bridge.js) posts it and stores the
latest board in `aquaday_leaderboard`. The board is only fetched when the game asks
for it (`aquaday_board_request`), so an idle tab makes no requests. This avoids fiddly async
networking from inside WebAssembly.

On desktop, saves go to ~/.aquaday_save.json and the leaderboard is disabled.
"""
import json
import os
import random
import string
import sys

KEY = "aquaday_save_v1"
SUBMIT_KEY = "aquaday_submit"
BOARD_KEY = "aquaday_leaderboard"
WANT_KEY = "aquaday_board_request"
WEB = sys.platform == "emscripten"
LOCAL_PATH = os.path.join(os.path.expanduser("~"), ".aquaday_save.json")
NUM_DAYS = 7


def default_save():
    return {
        "name": "Player" + str(random.randint(100, 999)),
        "player_id": "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(16)),
        "unlocked": 1,                 # number of days unlocked (1..7)
        "best": [0] * NUM_DAYS,        # best score per day
        "stars": [0] * NUM_DAYS,       # best stars per day
        "credits": 0,
        "upgrades": [],
        "achievements": [],
        "hints": [],
        "hacks": [],                   # names of discovered water hacks
        "daily": {"last": "", "streak": 0, "best": 0, "tries": 0},
        "totals": {"saved": 0.0, "leaks": 0, "rice": 0, "days": 0},
        "muted": False,
        "name_set": False,
    }


def _storage():
    import platform  # pygbag's platform module exposes the JS window
    return platform.window.localStorage


def _get(key):
    raw = _storage().getItem(key)
    if raw is None:
        return None
    raw = str(raw)
    if raw in ("", "null", "undefined", "None"):
        return None
    return raw


def load():
    data = None
    try:
        if WEB:
            raw = _get(KEY)
            if raw:
                data = json.loads(raw)
        elif os.path.exists(LOCAL_PATH):
            with open(LOCAL_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
    except Exception:
        data = None
    base = default_save()
    if isinstance(data, dict):
        for k in base:
            if k in data:
                base[k] = data[k]
    for k in ("best", "stars"):
        lst = list(base[k])[:NUM_DAYS]
        base[k] = lst + [0] * (NUM_DAYS - len(lst))
    for k, v in default_save()["totals"].items():
        base["totals"].setdefault(k, v)
    for k, v in default_save()["daily"].items():
        base["daily"].setdefault(k, v)
    return base


def save(data):
    try:
        s = json.dumps(data)
        if WEB:
            _storage().setItem(KEY, s)
        else:
            with open(LOCAL_PATH, "w", encoding="utf-8") as f:
                f.write(s)
    except Exception:
        pass


def campaign_score(data):
    return int(sum(data["best"]))


def submit_score(data):
    """Queue the player's campaign total for the leaderboard (web only)."""
    if not WEB:
        return
    payload = {
        "player_id": data["player_id"],
        "name": data["name"],
        "score": campaign_score(data),
        "litres_saved": round(float(data["totals"]["saved"]), 1),
        "days_done": sum(1 for s in data["stars"] if s > 0),
    }
    try:
        _storage().setItem(SUBMIT_KEY, json.dumps(payload))
    except Exception:
        pass


def request_leaderboard():
    """Ask the bridge script to fetch a fresh board (web only)."""
    if not WEB:
        return
    try:
        _storage().setItem(WANT_KEY, "1")
    except Exception:
        pass


def read_leaderboard():
    """Latest board fetched by the bridge script, or None."""
    if not WEB:
        return None
    try:
        raw = _get(BOARD_KEY)
        return json.loads(raw) if raw else None
    except Exception:
        return None
