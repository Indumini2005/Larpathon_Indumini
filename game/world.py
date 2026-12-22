"""Pure simulation of one AquaDay day. No drawing here, so it is easy to test.

The scene calls update() every frame and the action methods on clicks.
The world reports what happened through `self.out`, a list of events:
    ("toast", text, color)        message in the bottom bar
    ("float", station, text, color)  floating text above a station
    ("splash", station, color)    water particles
    ("sparkle", station)          gold particles
    ("sound", name)
    ("shake", amount)
    ("hint", key)                 first-time tutorial hint
    ("combo", n, mult)
    ("done", station)             a request was served
    ("twist", key, title, text)   a surprise household twist (Murphy's law)
    ("hack", name, text)          a water-reuse hack was discovered for the first time
    ("streak", seconds)           WATER SAVER STREAK started: reuse points are doubled
"""
import random

from settings import (DAY_START_HOUR, DAY_END_HOUR, HOURS_PER_SECOND, TANK_CAPACITY,
                      REQUEST_DEADLINE_HOURS, MISS_HAPPINESS, DONE_HAPPINESS,
                      LEAK_BASE_RATE, LEAK_GROWTH, LEAK_MAX_RATE, LEAK_CLICKS,
                      QUICK_FIX_SECONDS, AC_READY_HOURS, FLOW_COMBO, FLOW_SECONDS, CATCH_LITRES,
                      TWISTS_PER_DAY, WHITE, GOOD, WARN, BAD, MUTED, GOLD, WATER_LIGHT)
from data import (TASKS, DAYS, WINDOWS, STATION_KEYS, STATION_NAMES, FAMILY, WATER,
                  combo_mult, reject_message, HACK_BY_PAIR, LEAK_KINDS, TOOL_REJECTS)

# Surprise twists: (title, text). Effects live in World._twist().
TWISTS = {
    "mains_cut": ("WATER BOARD SMS", "Mains cut in 8 seconds - FILL UP the tank!"),   # or a short burst
    "guests": ("RELATIVES ARRIVED EARLY", "2 urgent showers, back to back!"),
    "tap_running": ("WHO LEFT THAT ON?", "The kitchen tap is running - find it and shut it!"),
    "power_cut": ("POWER CUT!", "The AC stopped - no drip water for a while."),
    "muddy_paws": ("MUDDY PAWS!", "The dog ran through the house - emergency mop!"),
    "surprise_rain": ("SURPRISE DRIZZLE", "A passing cloud filled a bucket with clear water!"),
}
URGENT_HOURS = 1.8      # deadline for twist requests (normal ones get REQUEST_DEADLINE_HOURS)
CUT_SECONDS = 8.0       # mains-cut countdown in real seconds
BURST_LITRES = 50.0     # outside supply hours the SMS brings a short burst of this much water


class Request:
    __slots__ = ("task", "station", "age", "deadline", "who")

    def __init__(self, task, deadline, who):
        self.task = task
        self.station = TASKS[task]["station"]
        self.age = 0.0
        self.deadline = deadline
        self.who = who

    @property
    def frac(self):
        """1.0 = just requested, 0.0 = out of time."""
        return max(0.0, 1.0 - self.age / self.deadline)


class Leak:
    __slots__ = ("station", "kind", "age", "real_age", "clicks", "max_clicks", "lost", "caught")

    def __init__(self, station, clicks, kind="spray"):
        self.station = station
        self.kind = kind        # "spray" (wrench) | "drip" (tape) | "tap" (anything)
        self.caught = None      # litres in a catch bucket under it, or None
        self.age = 0.0          # game hours
        self.real_age = 0.0     # real seconds (for "quick fix")
        self.clicks = clicks
        self.max_clicks = clicks
        self.lost = 0.0


class World:
    def __init__(self, day_index, upgrades=(), seed=None, known_hacks=(), twists=None, tools=("wrench",)):
        self.rng = random.Random(seed)
        self.day_index = day_index
        self.cfg = DAYS[day_index]
        self.up = set(upgrades)
        self.known_hacks = set(known_hacks)
        self.new_hacks = []
        self.tools = list(tools)
        self.catching = None        # station where the catch bucket is

        self.hour = DAY_START_HOUR
        self.real_time = 0.0
        self.capacity = TANK_CAPACITY
        self.tank = float(self.cfg["start"])
        self.valve_open = True
        self.supply = [tuple(s) for s in self.cfg["supply"]]
        self.happiness = 100.0

        self.buckets = [None] * (4 if "extra_bucket" in self.up else 3)
        self.selected = None

        self.requests = {}      # station -> Request
        self.leaks = {}         # station -> Leak
        self.pending = self._schedule()
        self.next_leak = DAY_START_HOUR + self.rng.uniform(1.0, 1.8)
        self.day_events = sorted(self.cfg.get("events", []))
        self.twists = self._plan_twists(self.cfg.get("twists", TWISTS_PER_DAY) if twists is None else twists)
        self.twist = None           # (key, title, text) of the latest twist, for the scene
        self.cut_at = None          # game hour when the announced mains cut happens
        self.cut_burst = False      # True: water is ON until cut_at (a surprise burst)
        self.urgent = {}            # task -> how many of its next requests are urgent
        self.power_until = 0.0      # AC is off until this hour (power cut)
        self.streak = 0.0           # WATER SAVER STREAK seconds left
        self.streak_bonus = 0.0     # litres reused during a streak (count double for credits)
        self.log = []               # what happened, in order, for the share card

        self.ac_timer = 0.0
        self.ac_ready = False
        self.ac_ready_age = 0.0

        if self.cfg.get("rain"):
            self.rain_every = 0.9 if "rain_barrel" in self.up else 1.5
        else:
            self.rain_every = 3.0 if "rain_barrel" in self.up else None
        self.rain_timer = 0.0

        self.overflowing = False
        self._overflow_warned = False
        self.inflowing = False

        # scoring / stats
        self.score = 0
        self.combo = 0
        self.max_combo = 0
        self.tasks_done = 0
        self.tasks_missed = 0
        self.fresh_used = 0.0
        self.reused_litres = 0.0
        self.reuse_count = 0
        self.rice_on_plants = 0
        self.leak_lost = 0.0
        self.overflow_lost = 0.0
        self.leaks_fixed = 0
        self.quick_fixes = 0
        self.supply_collected = 0.0
        self.unfinished = 0

        self.finished = False
        self.failed = False
        self.out = []

    # ------------------------------------------------------------------ setup
    def _schedule(self):
        items = []
        for task, n in self.cfg["tasks"].items():
            wins = WINDOWS[task]
            for i in range(n):
                a, b = wins[i % len(wins)]
                items.append((self.rng.uniform(a, b), task))
        items.sort()
        return items

    def _plan_twists(self, n):
        """n twists at seeded random hours, spread over the day, each a different kind."""
        pool = list(self.cfg.get("twist_pool", TWISTS.keys()))
        self.rng.shuffle(pool)
        plan, lo, hi = [], DAY_START_HOUR + 1.5, DAY_END_HOUR - 2.0
        n = min(n, len(pool))
        for i in range(n):
            a = lo + (hi - lo) * i / n
            plan.append((self.rng.uniform(a + 0.3, a + (hi - lo) / n - 0.3), pool[i]))
        self.spare_twists = pool[n:]
        return plan

    # ------------------------------------------------------------------ helpers
    def emit(self, *ev):
        self.out.append(ev)

    def drain_events(self):
        ev, self.out = self.out, []
        return ev

    def task_cost(self, task):
        c = TASKS[task]["fresh"]
        if task in ("dishes", "cook") and "aerator" in self.up:
            c = round(c * 0.6)
        if task == "shower" and "bucket_bath" in self.up:
            c = 20
        if task == "flush" and "dual_flush" in self.up:
            c = 4
        return c

    def task_output(self, task):
        if task == "shower" and "bucket_bath" in self.up:
            return "grey", 1
        t = TASKS[task]
        return t["out"], t["out_n"]

    def accepts(self, task, water):
        return water in TASKS[task]["accepts"]

    def supply_window(self):
        for s, e, r in self.supply:
            if s <= self.hour < e:
                return (s, e, r)
        return None

    def next_supply(self):
        later = [s for s in self.supply if s[0] > self.hour]
        return min(later) if later else None

    def free_slot(self):
        for i, b in enumerate(self.buckets):
            if b is None:
                return i
        return None

    def add_bucket(self, water):
        i = self.free_slot()
        if i is None:
            return False
        self.buckets[i] = water
        return True

    @property
    def waste(self):
        return self.leak_lost + self.overflow_lost

    # ------------------------------------------------------------------ update
    def update(self, dt):
        if self.finished:
            return
        dt = min(dt, 0.1)
        self.real_time += dt
        gh = dt * HOURS_PER_SECOND
        self.hour += gh

        if self.streak > 0:
            self.streak = max(0.0, self.streak - dt)
        self._events_tick()
        self._twist_tick()
        self._supply_tick(gh)
        self._leak_tick(gh, dt)
        self._request_tick(gh)
        self._ac_tick(gh)
        self._rain_tick(gh)

        if self.happiness <= 0:
            self.happiness = 0
            self._finish(failed=True)
        elif self.hour >= DAY_END_HOUR:
            self.hour = DAY_END_HOUR
            self._finish(failed=False)

    def _events_tick(self):
        while self.day_events and self.hour >= self.day_events[0][0]:
            h, kind, text = self.day_events.pop(0)
            if kind == "cancel":
                self.supply = [w for w in self.supply if w[0] < h]
            self.emit("toast", text, WARN)
            self.emit("sound", "alert")
            self.emit("shake", 5)

    def _twist_tick(self):
        if self.cut_at is not None and self.hour >= self.cut_at:
            self.cut_at = None
            self.emit("toast", "Mains water is OFF again. Make the tank last!", WARN)
            self.emit("sound", "valve")
        while self.twists and self.hour >= self.twists[0][0]:
            _, key = self.twists.pop(0)
            if not self._twist(key):
                # this twist makes no sense right now: try a spare one instead
                for k in list(self.spare_twists):
                    if self._twist(k):
                        self.spare_twists.remove(k)
                        key = k
                        break
                else:
                    continue
            title, text = TWISTS[key]
            if key == "mains_cut" and self.cut_burst:
                text = "Water ON for 8 seconds only - FILL UP the tank!"
            self.twist = (key, title, text)
            self.emit("twist", key, title, text)
            self.emit("sound", "sms")
            self.emit("shake", 6)

    def _twist(self, key):
        """Apply a twist. False if it can't happen right now."""
        if key == "mains_cut":
            if self.cut_at is not None:
                return False
            w = self.supply_window()
            cut = self.hour + CUT_SECONDS * HOURS_PER_SECOND
            if w:
                if cut >= w[1]:
                    return False
                # a pressure surge before the cut: double flow for the countdown, then nothing
                self.supply = [(s, cut, r * 2) if (s, e, r) == w else (s, e, r) for s, e, r in self.supply]
                self.cut_burst = False
            else:
                if any(s < cut + 0.2 and e > self.hour for s, e, r in self.supply):
                    return False          # too close to a normal supply window
                # outside supply hours: the water board opens the mains for a few seconds only
                self.supply.append((self.hour, cut, BURST_LITRES / (cut - self.hour)))
                self.supply.sort()
                self.cut_burst = True
            self.cut_at = cut
            return True
        if key == "guests":
            if "shower" in self.urgent:
                return False
            self.urgent["shower"] = 2
            # the guests shower now instead of later: take one later shower off the schedule
            for i, (h, task) in enumerate(self.pending):
                if task == "shower":
                    del self.pending[i]
                    break
            self.pending.insert(0, (self.hour, "shower"))
            self.pending.insert(1, (self.hour, "shower"))
            return True
        if key == "tap_running":
            if self.catching == "sink":
                self.catching = None
            lk = Leak("sink", 1, "tap")
            lk.age = 1.2            # already running fast
            self.leaks["sink"] = lk
            return True
        if key == "power_cut":
            ac = self.cfg.get("ac")
            if not ac or self.hour >= ac[1] - 0.5:
                return False
            self.power_until = self.hour + 2.5
            self.ac_ready = False
            self.ac_timer = 0.0
            return True
        if key == "muddy_paws":
            if "mop" in self.requests:
                rq = self.requests["mop"]
                rq.deadline = min(rq.deadline, rq.age + URGENT_HOURS)
            else:
                self.urgent["mop"] = 1
                self.pending.insert(0, (self.hour, "mop"))
            return True
        if key == "surprise_rain":
            return self.add_bucket("clear")
        return False

    def _supply_tick(self, gh):
        w = self.supply_window()
        self.overflowing = False
        self.inflowing = False
        if not w:
            return
        self.emit("hint", "supply")
        if not self.valve_open:
            return
        inflow = w[2] * gh
        space = self.capacity - self.tank
        self.inflowing = space > 0.01
        if inflow <= space:
            self.tank += inflow
            self.supply_collected += inflow
        else:
            self.tank = self.capacity
            self.supply_collected += max(0.0, space)
            if "float_valve" not in self.up:
                self.overflow_lost += inflow - max(0.0, space)
                self.overflowing = True
                if not self._overflow_warned:
                    self._overflow_warned = True
                    self.emit("toast", "Tank is overflowing! Close the valve (Space)!", BAD)
                    self.emit("sound", "error")
                    self.emit("hint", "overflow")

    def _leak_tick(self, gh, dt):
        if self.hour >= self.next_leak and self.hour < DAY_END_HOUR - 0.6:
            self._spawn_leak()
            a, b = self.cfg["leaks"]
            self.next_leak = self.hour + self.rng.uniform(a, b)
        slow = 0.5 if "leak_sensor" in self.up else 1.0
        for lk in list(self.leaks.values()):
            lk.age += gh
            lk.real_age += dt
            rate = min(LEAK_MAX_RATE, LEAK_BASE_RATE + LEAK_GROWTH * lk.age) * slow
            loss = min(self.tank, rate * gh)
            self.tank -= loss
            if lk.caught is not None:          # caught, not wasted
                lk.caught += loss
                if lk.caught >= CATCH_LITRES:
                    self._catch_full(lk)
                continue
            lk.lost += loss
            self.leak_lost += loss

    def _catch_full(self, lk):
        lk.caught = None
        self.catching = None
        if self.add_bucket("clear"):
            self.emit("toast", "Catch bucket full: +1 bucket of clear water! Now fix that leak.", WATER_LIGHT)
            self.emit("float", lk.station, "+1 clear water", WATER_LIGHT)
            self.emit("sound", "splash")
            self.log.append("c")
        else:
            self.emit("toast", "The catch bucket is full but every bucket slot is taken - it spilled!", WARN)

    def _spawn_leak(self):
        free = [s for s in STATION_KEYS if s not in self.leaks]
        if not free:
            return
        st = self.rng.choice(free)
        kinds = ["spray"] + (["drip"] if "tape" in self.tools else [])
        kind = self.rng.choice(kinds)
        clicks = 3 if "leak_sensor" in self.up else LEAK_CLICKS
        self.leaks[st] = Leak(st, clicks, kind)
        tool = LEAK_KINDS[kind]["tool"]
        self.emit("toast", "%s %s at the %s - use the %s!" % (
            "Leak:" if kind == "spray" else "Drip:", LEAK_KINDS[kind]["symptom"][:-1].lower(),
            STATION_NAMES[st].lower(), "wrench" if tool == "wrench" else "tape"), BAD)
        self.emit("sound", "leak")
        self.emit("hint", "leak" if kind == "spray" else "drip")

    def _request_tick(self, gh):
        still = []
        for h, task in self.pending:
            st = TASKS[task]["station"]
            if h <= self.hour and st not in self.requests:
                self._spawn_request(task)
            else:
                still.append((h, task))
        self.pending = still
        for rq in list(self.requests.values()):
            rq.age += gh
            if rq.age >= rq.deadline:
                self._miss(rq)

    def _spawn_request(self, task):
        deadline = REQUEST_DEADLINE_HOURS
        if task == "plants" and "plants_deadline" in self.cfg:
            deadline = self.cfg["plants_deadline"]
        if self.urgent.get(task):
            self.urgent[task] -= 1
            if not self.urgent[task]:
                del self.urgent[task]
            deadline = URGENT_HOURS
        who = "Plants" if task == "plants" else self.rng.choice(FAMILY)
        rq = Request(task, deadline, who)
        self.requests[rq.station] = rq
        self.emit("sound", "ding")
        self.emit("hint", "task")
        if TASKS[task]["accepts"] and any(self.accepts(task, b) for b in self.buckets if b):
            self.emit("hint", "reuse")

    def _miss(self, rq):
        self.requests.pop(rq.station, None)
        self.tasks_missed += 1
        self.happiness = max(0.0, self.happiness - MISS_HAPPINESS)
        self.score = max(0, self.score - 30)
        self.combo = 0
        self.log.append("m")
        name = TASKS[rq.task]["name"].lower()
        if rq.who == "Plants":
            msg = "The plants wilted - nobody watered them!"
        else:
            msg = rq.who + " is upset - " + name + " never happened!"
        self.emit("toast", msg, BAD)
        self.emit("float", rq.station, "MISSED!", BAD)
        self.emit("sound", "miss")
        self.emit("shake", 8)

    def _ac_tick(self, gh):
        ac = self.cfg.get("ac")
        if self.ac_ready:
            self.ac_ready_age += gh
            if self.ac_ready_age > AC_READY_HOURS:
                self.ac_ready = False
                self.emit("float", "ac", "dried up", MUTED)
            return
        if ac and ac[0] <= self.hour < ac[1] and self.hour >= self.power_until:
            self.ac_timer += gh
            if self.ac_timer >= ac[2]:
                self.ac_timer = 0.0
                self.ac_ready = True
                self.ac_ready_age = 0.0
                self.emit("float", "ac", "Clean drip water!", WATER_LIGHT)
                self.emit("sound", "drip")
                self.emit("hint", "ac")

    def _rain_tick(self, gh):
        if not self.rain_every:
            return
        self.rain_timer += gh
        if self.rain_timer < self.rain_every:
            return
        self.rain_timer = 0.0
        src = "Rain barrel" if "rain_barrel" in self.up else "Rain bucket"
        if self.add_bucket("clear"):
            self.emit("toast", src + ": +1 bucket of clear water!", WATER_LIGHT)
            self.emit("sound", "splash")
        else:
            self.emit("toast", src + " overflowed - no free bucket!", MUTED)

    def _finish(self, failed):
        if self.finished:
            return
        self.finished = True
        self.failed = failed
        self.unfinished = len(self.requests)
        if not failed:
            self.score = max(0, self.score - 20 * self.unfinished)
        self.selected = None

    # ------------------------------------------------------------------ actions
    def select(self, slot):
        if slot is None or slot >= len(self.buckets) or self.buckets[slot] is None:
            self.selected = None
        else:
            self.selected = slot

    def toggle_valve(self):
        self.valve_open = not self.valve_open
        self._overflow_warned = False
        self.emit("sound", "valve")

    def do_fresh(self, st):
        """Serve the request at `st` with tank water."""
        rq = self.requests.get(st)
        if not rq or self.finished:
            return False
        cost = self.task_cost(rq.task)
        if self.tank + 1e-6 < cost:
            self.emit("toast", "Not enough water in the tank! Reuse water or skip this one.", BAD)
            self.emit("float", st, "Need " + str(cost) + " L", BAD)
            self.emit("sound", "error")
            return False
        self.tank -= cost
        self.fresh_used += cost
        if TASKS[rq.task]["accepts"]:
            if self.combo >= 2:
                self.emit("float", st, "combo lost", MUTED)
            self.combo = 0
        self.score += 50
        self.log.append("f")
        self.emit("float", st, "+50   -" + str(cost) + " L", WHITE)
        self.emit("sound", "pour")
        self._complete(rq)
        return True

    def use_bucket(self, st, slot):
        """Serve the request at `st` with the reusable water in bucket `slot`."""
        if self.finished or slot is None or slot >= len(self.buckets):
            return False
        water = self.buckets[slot]
        if water is None:
            return False
        rq = self.requests.get(st)
        if not rq:
            self.emit("toast", "Nothing needs water there right now.", MUTED)
            self.emit("sound", "error")
            return False
        if not self.accepts(rq.task, water):
            self.emit("toast", reject_message(rq.task, water), BAD)
            self.emit("float", st, "Can't use that!", BAD)
            self.emit("sound", "error")
            return False
        self.buckets[slot] = None
        self.selected = None
        saved = self.task_cost(rq.task)
        self.reused_litres += saved
        self.reuse_count += 1
        self.combo += 1
        self.max_combo = max(self.max_combo, self.combo)
        mult = combo_mult(self.combo)
        if self.combo >= FLOW_COMBO and self.combo % FLOW_COMBO == 0:
            self.streak = FLOW_SECONDS
            self.log.append("s")
            self.emit("streak", FLOW_SECONDS)
            self.emit("sound", "streak")
        pts = int(100 * mult)
        if self.streak > 0:
            pts *= 2
            self.streak_bonus += saved
        bonus = 0
        if rq.task == "plants" and water == "rice":
            bonus = 50
            self.rice_on_plants += 1
        self.log.append("r")
        hack = HACK_BY_PAIR.get((water, rq.task))
        discovered = bool(hack) and hack[2] not in self.known_hacks
        if discovered:
            self.known_hacks.add(hack[2])
            self.new_hacks.append(hack[2])
            bonus += 50
            self.log.append("h")
            self.emit("hack", hack[2], hack[3])
        self.score += pts + bonus
        self.emit("splash", st, WATER[water]["color"])
        self.emit("float", st, "+" + str(pts) + "  SAVED " + str(saved) + " L", GOOD)
        if rq.task == "plants" and water == "rice" and not discovered:
            self.emit("toast", "Plants love starchy rice water! +50 bonus", GOOD)
        if self.combo >= 2:
            self.emit("combo", self.combo, mult)
            self.emit("sound", "combo%d" % min(self.combo, 6))
        else:
            self.emit("sound", "splash")
        self._complete(rq)
        return True

    def _complete(self, rq):
        self.requests.pop(rq.station, None)
        self.emit("done", rq.station)
        self.tasks_done += 1
        self.happiness = min(100.0, self.happiness + DONE_HAPPINESS)
        out, n = self.task_output(rq.task)
        if not out:
            return
        got = sum(1 for _ in range(n) if self.add_bucket(out))
        name = WATER[out]["name"].lower()
        if got == n:
            word = "bucket" if n == 1 else "buckets"
            self.emit("toast", "Saved " + str(n) + " " + word + " of " + name + " for reuse!", WATER_LIGHT)
            self.emit("hint", "bucket")
        elif got > 0:
            self.emit("toast", "Saved " + str(got) + " bucket of " + name + " - the rest drained away (no space).", WARN)
            self.emit("hint", "bucket")
        else:
            self.emit("toast", "No free bucket - the " + name + " drained away!", WARN)

    def collect_ac(self):
        if self.finished:
            return False
        if not self.ac_ready:
            self.emit("toast", "The AC only drips water on hot afternoons.", MUTED)
            return False
        if not self.add_bucket("clear"):
            self.emit("toast", "No free bucket! Use one of your buckets first.", WARN)
            self.emit("sound", "error")
            return False
        self.ac_ready = False
        self.emit("float", "ac", "+1 clear water", WATER_LIGHT)
        self.emit("splash", "ac", WATER["clear"]["color"])
        self.emit("sound", "splash")
        return True

    def fix_leak(self, st):
        """Fix by hand: tap it LEAK_CLICKS times (slow, few points). A tool is faster."""
        lk = self.leaks.get(st)
        if not lk or self.finished:
            return False
        lk.clicks -= 1
        if lk.clicks > 0:
            self.emit("sound", "clank")
            if lk.clicks == lk.max_clicks - 1 and lk.kind != "tap":
                self.emit("hint", "tools")
            return True
        self._fixed(st, lk, 40 if lk.kind == "tap" else 10)
        return True

    def use_tool(self, st, tool):
        """Use a leak tool on the leak at `st`. The right tool fixes it at once."""
        lk = self.leaks.get(st)
        if not lk or self.finished or tool not in self.tools:
            return False
        if tool == "catch":
            if lk.caught is not None:
                self.emit("toast", "The catch bucket is already under this leak.", MUTED)
                return False
            if self.catching is not None:
                self.emit("toast", "You only have one catch bucket - it's under another leak.", WARN)
                self.emit("sound", "error")
                return False
            lk.caught = 0.0
            self.catching = st
            self.emit("float", st, "Catching drips!", WATER_LIGHT)
            self.emit("sound", "drip")
            return True
        need = LEAK_KINDS[lk.kind]["tool"]
        if need is not None and need != tool:
            self.emit("toast", TOOL_REJECTS.get((tool, lk.kind), "Wrong tool for this leak!"), BAD)
            self.emit("float", st, "Wrong tool!", BAD)
            self.emit("sound", "error")
            self.emit("shake", 3)
            return False
        self._fixed(st, lk, 50)
        return True

    def _fixed(self, st, lk, pts):
        del self.leaks[st]
        if lk.caught is not None:
            self.catching = None
            if lk.caught >= 3 and self.add_bucket("clear"):   # keep what was caught so far
                self.emit("toast", "You kept the caught water: +1 bucket of clear water!", WATER_LIGHT)
                self.log.append("c")
        self.leaks_fixed += 1
        self.log.append("x")
        if lk.real_age <= QUICK_FIX_SECONDS and pts >= 40:
            pts += 30
            self.quick_fixes += 1
            self.emit("float", st, "QUICK FIX! +" + str(pts), GOLD)
        else:
            self.emit("float", st, "FIXED +" + str(pts), GOLD)
        self.score += pts
        self.emit("sparkle", st)
        self.emit("sound", "fix")

    # ------------------------------------------------------------------ results
    def results(self):
        survived = not self.failed
        waste = self.waste
        flags = [
            survived,
            survived and waste <= self.cfg["waste_goal"],
            survived and self.reuse_count >= self.cfg["reuse_goal"],
        ]
        stars = sum(1 for f in flags if f)
        tank_bonus = int(self.tank * 2) if survived else 0
        star_bonus = stars * 100
        final = max(0, self.score + tank_bonus + star_bonus)
        reused = self.reused_litres + self.streak_bonus   # streak litres count double
        if survived:
            credits = int(reused + self.tank * 0.5 + stars * 10)
        else:
            credits = int(reused * 0.5)
        return {
            "day": self.day_index,
            "survived": survived,
            "flags": flags,
            "stars": stars,
            "score": final,
            "base_score": self.score,
            "tank_bonus": tank_bonus,
            "star_bonus": star_bonus,
            "credits": credits,
            "tank_left": self.tank,
            "fresh_used": self.fresh_used,
            "reused": self.reused_litres,
            "reuse_count": self.reuse_count,
            "rice_on_plants": self.rice_on_plants,
            "leak_lost": self.leak_lost,
            "overflow_lost": self.overflow_lost,
            "waste": waste,
            "leaks_fixed": self.leaks_fixed,
            "quick_fixes": self.quick_fixes,
            "tasks_done": self.tasks_done,
            "tasks_missed": self.tasks_missed,
            "unfinished": self.unfinished,
            "max_combo": self.max_combo,
            "happiness": self.happiness,
            "new_hacks": list(self.new_hacks),
            "log": "".join(self.log),
        }
