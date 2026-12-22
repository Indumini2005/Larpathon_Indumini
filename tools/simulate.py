"""Balance checker: a bot plays every day many times and prints the outcomes.

    python tools/simulate.py            # average human-ish bot
    python tools/simulate.py --lazy     # bot that never reuses water

Not shipped with the game - it only imports the pure simulation.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game"))

from world import World            # noqa: E402
from data import DAYS, TASKS, UPGRADES, LEAK_KINDS, TOOLS  # noqa: E402
from settings import HOURS_PER_SECOND   # noqa: E402

ALL_UPGRADES = [u["id"] for u in UPGRADES]


def bot_act(w, reuse=True, reaction=1.2):
    # 1. valve management
    win = w.supply_window()
    if win:
        if w.valve_open and w.tank >= w.capacity - 2 and "float_valve" not in w.up:
            w.toggle_valve()
            return 0.4
        if not w.valve_open and w.tank < w.capacity - 15:
            w.toggle_valve()
            return 0.4
    # 2. leaks
    for st, lk in list(w.leaks.items()):
        if lk.real_age >= reaction:
            tool = LEAK_KINDS[lk.kind]["tool"]
            if tool in w.tools:
                w.use_tool(st, tool)
                return 0.7
            w.fix_leak(st)
            return 0.25
    # 3. AC water
    if reuse and w.ac_ready and w.free_slot() is not None:
        w.collect_ac()
        return 0.6
    # 4. requests, most urgent first
    for rq in sorted(w.requests.values(), key=lambda r: r.frac):
        if rq.age / HOURS_PER_SECOND < reaction:      # not noticed yet
            continue
        if reuse:
            for i, b in enumerate(w.buckets):
                if b and w.accepts(rq.task, b):
                    w.use_bucket(rq.station, i)
                    return 0.8
            if TASKS[rq.task]["accepts"] and rq.frac > 0.4:
                continue                 # wait a little for reusable water
        if w.tank >= w.task_cost(rq.task):
            w.do_fresh(rq.station)
            return 0.6
    return 0.0


def play(day, upgrades, seed, reuse=True, tools=None):
    w = World(day, upgrades, seed=seed, tools=tools or [t["id"] for t in TOOLS])
    dt = 1 / 30
    cooldown = 0.0
    while not w.finished:
        w.update(dt)
        w.drain_events()
        cooldown -= dt
        if cooldown <= 0:
            cooldown = bot_act(w, reuse)
    return w.results()


def main():
    reuse = "--lazy" not in sys.argv
    runs = 30
    for label, ups in (("no upgrades", []), ("all upgrades", ALL_UPGRADES)):
        print("\n=== " + label + (" (lazy bot)" if not reuse else "") + " ===")
        print("day        surv  stars  missed  tank   waste  reuse  credits  score")
        for d in range(len(DAYS)):
            rs = [play(d, ups, s, reuse) for s in range(runs)]
            n = float(len(rs))
            print("%-10s %4.0f%%  %4.1f   %5.1f  %5.0f  %5.1f  %5.1f  %6.0f  %6.0f" % (
                DAYS[d]["name"],
                100 * sum(r["survived"] for r in rs) / n,
                sum(r["stars"] for r in rs) / n,
                sum(r["tasks_missed"] for r in rs) / n,
                sum(r["tank_left"] for r in rs) / n,
                sum(r["waste"] for r in rs) / n,
                sum(r["reuse_count"] for r in rs) / n,
                sum(r["credits"] for r in rs) / n,
                sum(r["score"] for r in rs) / n,
            ))


if __name__ == "__main__":
    main()
