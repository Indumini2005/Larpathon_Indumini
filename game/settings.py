"""Global constants for AquaDay. Tweak balance numbers here."""

WIDTH, HEIGHT = 960, 540
FPS = 60
TITLE = "AquaDay - One Tank, One Day"

# ---- time -------------------------------------------------------------
DAY_START_HOUR = 6.0
DAY_END_HOUR = 22.0
DAY_LENGTH_SECONDS = 90.0           # real seconds for one in-game day (snappy: one more try!)
HOURS_PER_SECOND = (DAY_END_HOUR - DAY_START_HOUR) / DAY_LENGTH_SECONDS

# ---- balance ----------------------------------------------------------
TANK_CAPACITY = 200.0
REQUEST_DEADLINE_HOURS = 3.0        # ~17 real seconds to serve a request
MISS_HAPPINESS = 18                 # happiness lost per missed task
DONE_HAPPINESS = 3                  # happiness gained per finished task
LEAK_BASE_RATE = 5.0                # litres / game hour when a leak starts
LEAK_GROWTH = 5.0                   # extra litres / hour for every hour ignored
LEAK_MAX_RATE = 22.0   # (rates tuned for 90-second days)
LEAK_CLICKS = 5                     # taps to fix a leak by hand (the slow way; tools fix it at once)
CATCH_LITRES = 10.0                 # a catch bucket under a leak fills up after this much
QUICK_FIX_SECONDS = 3.0
AC_READY_HOURS = 2.0                # AC drip water waits this long, then dries up
FLOW_COMBO = 4                      # a reuse chain this long starts ECO FLOW...
FLOW_SECONDS = 10.0                 # ...which doubles reuse points and credits for this long
TWISTS_PER_DAY = 2                  # surprise household twists (days can override)

# ---- colours ----------------------------------------------------------
BG = (12, 26, 44)
BG_TOP = (18, 44, 74)
PANEL = (22, 42, 66)
PANEL_LIGHT = (34, 62, 94)
PANEL_DARK = (14, 30, 48)
WHITE = (240, 246, 252)
MUTED = (140, 164, 190)
DIM = (90, 110, 135)
WATER_C = (64, 164, 255)
WATER_DARK = (28, 106, 196)
WATER_LIGHT = (150, 210, 255)
GOOD = (88, 214, 141)
WARN = (255, 196, 61)
BAD = (255, 94, 94)
ACCENT = (255, 140, 66)
GOLD = (255, 210, 80)
METAL = (190, 200, 212)
BLACK = (0, 0, 0)
