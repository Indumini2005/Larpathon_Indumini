# AquaDay: One Tank, One Day

**LARPATHON 2026: Turn your real problem into a playable game.**

When the water supply gets cut, our household has to make one tank last the whole day, and every leaky tap, long shower or overflowing tank hurts.
AquaDay turns that daily scramble into a strategy game: you plan tasks, fix leaks, catch the mains supply without overflowing, and chain used water the way we do at home (rice water goes to the plants, laundry water goes to the mop and the toilet).

▶ **Play in the browser:** https://larpathonindumini-production.up.railway.app

---

## How the real problem becomes game mechanics

| Game element | The problem | How you solve it |
|---|---|---|
| **The tank** | One 200 L tank for a whole family's day | Plan usage and keep a reserve for the evening |
| **Mains supply & valve** | Water only flows at set hours, and a full tank overflows and wastes it | Keep the valve open to fill up, and close it before overflow |
| **Task requests** | Showers, cooking, dishes, laundry, plants, mopping, all on deadlines | Prioritise; skipping a task upsets the family |
| **Reuse buckets ★** | Fresh water gets wasted on low-value jobs | Drag used water to the next task: rice water → plants, grey water → mop/toilet |
| **Leaks** | Dripping taps silently drain the tank and get worse over time | Read the symptom and pick the right fix: a **wrench** for a spraying joint, **plumber's tape** for a dripping washer, or a **catch bucket** that turns the drips into reusable clear water |
| **Family mood** | Saving water can't mean nobody showers | Balance saving water against keeping people happy; 0% ends the day |
| **Surprise water cut** | "Evening supply cancelled" notices | Reuse early so you still have water at night |
| **Murphy's-law SMS twists** | "Mains cut in 8 seconds!", relatives arriving early, a tap left running, a power cut, muddy paws | React fast: fill up, serve urgent showers, find the running tap, mop up |

### Gamification
- **Learn by playing**: new players go straight into Monday; three live callouts with arrows teach clicking a bubble, dragging used water to a task and fixing a leak
- **90-second days** with instant retry (`R`, or one click on TRY AGAIN)
- **Combos** up to ×3 with a chime that rises in pitch for every reuse in a row; 4 in a row starts a 10-second golden **Water Saver Streak** (double points and credits)
- **Pick the right fix**: leaks show a symptom (SPRAY or DRIP). Drag the matching tool from the tool tray under the buckets and it's fixed in one go (the wrong tool gets a funny rejection; tapping 5 times still works, slowly). Tools unlock with campaign points: Wrench from the start, Plumber's Tape at 1,500, Catch Bucket at 4,000. Today's Crisis gives everyone all three
- **Surprise twists** (2–3 per day) arrive as phone-style SMS cards
- **Water Hacks**: 7 reuse combos to discover (Starchy Plant Boost, Soapy Scrub, Zero-Fresh Flush...), each worth +50 the first time, with funny rejections for wrong ones ("Soapy water on the plants? RIP hibiscus!")
- **Today's Crisis**: a daily seeded day (the date is the seed), so everyone gets the same leaks, chores and twists; then **SHARE RESULT** copies an emoji card with stars, litres reused, leaks fixed, a timeline of your run and your daily streak. It runs entirely in the browser and costs the server nothing
- **Community counter** on the menu: litres saved by all players together
- **7-day campaign** that gets harder: laundry day, water cut, old pipes, guests, monsoon, heatwave
- **3 stars per day**: survive, waste little, reuse often
- **Upgrade shop**: reused litres become credits for a tap aerator, bucket bath, dual-flush toilet, rain barrel, float valve, leak sensor and extra bucket. These are real water-saving fixes.
- **Achievements**, a **global leaderboard**, and real-world impact stats ("you reused 40 L = 160 glasses of water")

### Controls
Mouse: the house is a cut-away view. When someone needs water, a speech bubble pops up over the fixture: click it to use tank water, or drag a bucket onto it to reuse water. Drag a tool onto a leak to fix it.
`1-4` select bucket · `5-7` select tool · `Space` valve · `R` retry · `Esc` pause · `M` mute · `F11` fullscreen (desktop)

---

## Tech

100% Python.

```
Browser ── Pygame game compiled to WebAssembly by pygbag
   │          saves in localStorage
   ▼
Railway ── FastAPI (uvicorn)
             GET  /             game page (+ leaderboard bridge script)
             GET  /api/scores   top 10 + community litres reused
             POST /api/scores   submit campaign score
             SQLite
```

The game talks to the leaderboard through `localStorage` plus a tiny injected script (`server/bridge.js`), which avoids async networking inside WebAssembly. The script only contacts the server when the game posts a score, the menu opens (one request, for the community counter) or the Leaderboard screen is open, so an idle tab sends no requests. It also gives the game a clipboard helper for the share button.

```
game/            the Pygame game (pygbag packs this folder)
  main.py        async entry point
  world.py       pure simulation: tank, tasks, leaks, reuse, twists, hacks, scoring
  data.py        tasks, the 7 days, upgrades, achievements, water hacks (tune balance here)
  daily.py       Today's Crisis: date seed, streak, share card, clipboard
  scenes.py      menu, briefing, play, summary, shop, leaderboard...
  ui.py fx.py audio.py save.py engine.py settings.py
server/          FastAPI app + built game in server/static/
tools/           balance simulator and headless smoke test
build.py         pygbag build -> server/static/
```

All graphics are drawn in code: a cut-away house with working fixtures, cartoon family faces that react to the timers, a day-to-night sky, rain and heatwave effects, and a glass tank with bubbles. All sounds are synthesised in code. The only assets are two fonts, both under the SIL Open Font License: [Lilita One](https://fonts.google.com/specimen/Lilita+One) for titles and [Varela Round](https://fonts.google.com/specimen/Varela+Round) for body text (see `game/assets/*-OFL.txt`).

## Run locally

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements-dev.txt

python game/main.py               # play on desktop
python build.py                   # build the browser version into server/static/
python -m server                  # http://localhost:8000
```

Checks:
```bash
python tools/smoke_test.py        # drives every screen headlessly, saves screenshots
python tools/simulate.py          # bot plays each day 30x and prints the balance
```

## Deploy on Railway

1. Run `python build.py` and commit `server/static/`. Railway only runs the server; it doesn't build the game.
2. In Railway, choose New Project → Deploy from GitHub repo.
   `railway.json` sets the start command (`python -m server`) and the health check (`/api/health`).
3. Settings → Networking → **Generate Domain**.
4. Optional, to keep leaderboard scores across redeploys: add a **Volume** mounted at `/data`. The server stores `scores.db` there automatically. Setting `SCORES_DB` overrides the path.

### Works on Railway's free plan
- One service and one small process, against the free plan's limits of 1 vCPU and 0.5 GB RAM per service.
- Load-tested with the server pinned to a single CPU core (10,900 requests: 700 simulated players opening the game and submitting scores, plus leaderboard bursts of 60 at a time and 100 players arriving at once). Results: **0 errors, about 600 requests/s, about 1.5 ms of CPU per request, RAM about 60 MB steady and 75 MB at peak**.
- At Railway's rate of about $10 per GB of RAM per month, 60 MB always on costs about $0.60/month. CPU use is near zero when idle.
- The ~10 MB Python/pygame WebAssembly runtime loads from pygbag's CDN, not from Railway. Each visit downloads only about 175 KB from the server (page, game bundle with its two fonts, and icon), so bandwidth stays tiny.
- Lean server: one worker and one shared SQLite connection; the leaderboard is cached for 2 s and the page is cached in memory; access logs are off. `httptools` and (on Linux) `uvloop` make uvicorn faster, and glibc is limited to 2 memory arenas (the same as `MALLOC_ARENA_MAX=2`, with nothing to configure).
- No polling: an idle or background tab sends no requests. Score posts are limited to 30 per minute per IP, so a stray script can't flood the database.
- Optional: turn on **Serverless** (app sleeping) in the service settings to use even less credit. Because idle tabs send nothing, the service can actually sleep. The first visit after a sleep takes a few seconds longer, so keep it awake on judging day.
