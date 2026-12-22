"""AquaDay server: serves the pygbag browser build and a tiny leaderboard API.

    GET  /               the game (index.html with the leaderboard bridge injected)
    GET  /api/health     health check for Railway
    GET  /api/scores     top 10 + community totals
    POST /api/scores     submit / update a player's campaign score
"""
import json
import os
import re
import sqlite3
import threading
import time
from collections import OrderedDict
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE = Path(__file__).resolve().parent
STATIC = BASE / "static"
BRIDGE = BASE / "bridge.js"


def _db_path():
    """$SCORES_DB, else a Railway volume mounted at /data, else next to this file."""
    if os.environ.get("SCORES_DB"):
        return os.environ["SCORES_DB"]
    if os.path.isdir("/data") and os.access("/data", os.W_OK):
        return "/data/scores.db"
    return str(BASE / "scores.db")


DB_PATH = _db_path()

app = FastAPI(title="AquaDay", docs_url=None, redoc_url=None, openapi_url=None)
_lock = threading.Lock()
_db = None


# ---------------------------------------------------------------- database
def _conn():
    """One shared SQLite connection (the queries take well under a millisecond)."""
    global _db
    if _db is None:
        Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(DB_PATH, timeout=5, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA cache_size = -1024")          # 1 MB page cache is plenty
        conn.execute(
            """CREATE TABLE IF NOT EXISTS scores (
                   player_id    TEXT PRIMARY KEY,
                   name         TEXT NOT NULL,
                   score        INTEGER NOT NULL DEFAULT 0,
                   litres_saved REAL NOT NULL DEFAULT 0,
                   days_done    INTEGER NOT NULL DEFAULT 0,
                   updated      REAL NOT NULL
               )"""
        )
        # keeps the top-10 query instant even with a very big table
        conn.execute("CREATE INDEX IF NOT EXISTS idx_scores_rank ON scores(score DESC, updated ASC)")
        conn.commit()
        _db = conn
    return _db


with _lock:
    _conn()

# ---------------------------------------------------------------- api
class ScoreIn(BaseModel):
    player_id: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=1, max_length=40)
    score: int = Field(ge=0, le=100_000)
    litres_saved: float = Field(ge=0, le=100_000)
    days_done: int = Field(ge=0, le=7)


def clean_name(name):
    name = "".join(ch for ch in name if ch.isprintable())
    name = re.sub(r"\s+", " ", name).strip()[:16]
    return name or "Player"


@app.get("/api/health")
async def health():
    return {"ok": True, "game_built": (STATIC / "index.html").exists()}


BOARD_TTL = 2.0                  # seconds: many players polling share one query
_board = {"at": 0.0, "body": None}


def _board_json():
    now = time.monotonic()
    if _board["body"] is None or now - _board["at"] > BOARD_TTL:
        with _lock:
            conn = _conn()
            top = conn.execute(
                "SELECT name, score, litres_saved, days_done FROM scores "
                "WHERE score > 0 ORDER BY score DESC, updated ASC LIMIT 10"
            ).fetchall()
            agg = conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(litres_saved), 0) AS litres FROM scores").fetchone()
        data = {"top": [dict(r) for r in top], "players": agg["n"], "community_litres": round(agg["litres"])}
        _board.update(at=now, body=json.dumps(data, separators=(",", ":")).encode())
    return _board["body"]


@app.get("/api/scores")
async def get_scores():
    return Response(_board_json(), media_type="application/json")


RATE_LIMIT = 30                  # score posts per IP per minute (a player sends a few per day)
RATE_WINDOW = 60.0
MAX_TRACKED_IPS = 2000
_hits = OrderedDict()            # ip -> (window start, count), oldest first


def _allowed(ip):
    now = time.monotonic()
    start, count = _hits.pop(ip, (now, 0))
    if now - start > RATE_WINDOW:
        start, count = now, 0
    _hits[ip] = (start, count + 1)
    while len(_hits) > MAX_TRACKED_IPS:
        _hits.popitem(last=False)
    return count < RATE_LIMIT


@app.post("/api/scores")
async def post_score(s: ScoreIn, request: Request):
    ip = request.client.host if request.client else "?"
    if not _allowed(ip):
        return Response('{"ok":false,"error":"slow down"}', status_code=429, media_type="application/json",
                        headers={"Retry-After": "60"})
    with _lock:
        conn = _conn()
        conn.execute(
            """INSERT INTO scores (player_id, name, score, litres_saved, days_done, updated)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(player_id) DO UPDATE SET
                   name         = excluded.name,
                   score        = MAX(score, excluded.score),
                   litres_saved = MAX(litres_saved, excluded.litres_saved),
                   days_done    = MAX(days_done, excluded.days_done),
                   updated      = excluded.updated""",
            (s.player_id, clean_name(s.name), s.score, s.litres_saved, s.days_done, time.time()),
        )
        conn.commit()
    _board["body"] = None
    return {"ok": True}


# ---------------------------------------------------------------- game files
NOT_BUILT = """<!doctype html><html><body style="font-family:sans-serif;background:#0c1a2c;color:#eef;
padding:40px"><h1>AquaDay</h1><p>The browser build is missing. Run <code>python build.py</code>
and commit <code>server/static/</code>.</p></body></html>"""


_files = {}


def _file_bytes(path, transform=None):
    """File contents cached in memory until the file changes on disk (so rebuilds show up)."""
    try:
        stamp = path.stat().st_mtime_ns
    except FileNotFoundError:
        return None
    hit = _files.get(path)
    if hit and hit[0] == stamp:
        return hit[1]
    text = path.read_text(encoding="utf-8")
    data = (transform(text) if transform else text).encode("utf-8")
    _files[path] = (stamp, data)
    return data


def _inject_bridge(html):
    tag = '<script src="/bridge.js"></script>\n'
    if "</body>" in html:
        head, tail = html.rsplit("</body>", 1)
        return head + tag + "</body>" + tail
    return html + tag


@app.get("/", include_in_schema=False)
@app.get("/index.html", include_in_schema=False)
async def index():
    page = _file_bytes(STATIC / "index.html", _inject_bridge)
    if page is None:
        return HTMLResponse(NOT_BUILT, status_code=503)
    return Response(page, media_type="text/html; charset=utf-8", headers={"Cache-Control": "no-cache"})


@app.get("/bridge.js", include_in_schema=False)
async def bridge():
    return Response(_file_bytes(BRIDGE), media_type="application/javascript",
                    headers={"Cache-Control": "no-cache"})


@app.get("/cdn/{path:path}", include_in_schema=False)
async def cdn_redirect(path: str):
    # pygbag's runtime assumes any page on http://localhost:8xxx is its own dev server
    # and fetches packages (e.g. the pygame wheel) from /cdn/ on the same host.
    # Send those requests to the real pygbag CDN so local testing works too.
    return RedirectResponse("https://pygame-web.github.io/cdn/" + path, status_code=307)


class NoCacheBundle:
    """Plain ASGI middleware: the game bundle is always revalidated, so a new deploy loads."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].endswith(".apk"):
            await self.app(scope, receive, send)
            return

        async def send_no_cache(message):
            if message["type"] == "http.response.start":
                headers = [(k, v) for k, v in message.get("headers", []) if k.lower() != b"cache-control"]
                headers.append((b"cache-control", b"no-cache"))
                message = dict(message, headers=headers)
            await send(message)

        await self.app(scope, receive, send_no_cache)


app.add_middleware(NoCacheBundle)
app.mount("/", StaticFiles(directory=STATIC, check_dir=False), name="static")
