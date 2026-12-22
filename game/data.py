"""Game content: water types, tasks, stations, the 7-day week, upgrades, achievements."""

# ---- reusable water ---------------------------------------------------
WATER = {
    "grey": {"name": "Grey water", "short": "Grey", "color": (168, 170, 188),
             "from": "Laundry / bucket bath", "uses": "Mop, Toilet"},
    "rice": {"name": "Rice water", "short": "Rice", "color": (242, 232, 198),
             "from": "Washing rice", "uses": "Plants, Toilet"},
    "clear": {"name": "Clear water", "short": "Clear", "color": (120, 212, 255),
              "from": "AC drip / rain", "uses": "Plants, Mop, Toilet"},
}

# ---- stations: the 3x3 house grid --------------------------------------
# key, label, room, col, row
STATIONS = [
    ("shower", "Shower", "Bathroom", 0, 0),
    ("toilet", "Toilet", "Bathroom", 1, 0),
    ("washer", "Washing machine", "Laundry", 2, 0),
    ("rice", "Rice pot", "Kitchen", 0, 1),
    ("stove", "Stove", "Kitchen", 1, 1),
    ("sink", "Kitchen sink", "Kitchen", 2, 1),
    ("mop", "Floor", "Living room", 0, 2),
    ("ac", "Air conditioner", "Living room", 1, 2),
    ("garden", "Garden", "Garden", 2, 2),
]
STATION_KEYS = [s[0] for s in STATIONS]
STATION_NAMES = {s[0]: s[1] for s in STATIONS}

ROOM_COLORS = {
    "Bathroom": (34, 72, 104),
    "Laundry": (54, 58, 102),
    "Kitchen": (86, 64, 50),
    "Living room": (66, 54, 88),
    "Garden": (36, 82, 56),
}

# ---- tasks --------------------------------------------------------------
# fresh   = litres of tank water used if done with fresh water
# accepts = reusable water types that can replace fresh water
# out     = reusable water produced (goes into a free bucket)
TASKS = {
    "shower":  {"name": "Shower", "station": "shower", "fresh": 40, "accepts": [], "out": None, "out_n": 0},
    "flush":   {"name": "Flush toilet", "station": "toilet", "fresh": 9, "accepts": ["grey", "rice", "clear"], "out": None, "out_n": 0},
    "laundry": {"name": "Laundry", "station": "washer", "fresh": 50, "accepts": [], "out": "grey", "out_n": 2},
    "rice":    {"name": "Wash rice", "station": "rice", "fresh": 5, "accepts": [], "out": "rice", "out_n": 1},
    "cook":    {"name": "Cook meal", "station": "stove", "fresh": 8, "accepts": [], "out": None, "out_n": 0},
    "dishes":  {"name": "Wash dishes", "station": "sink", "fresh": 20, "accepts": [], "out": None, "out_n": 0},
    "mop":     {"name": "Mop floor", "station": "mop", "fresh": 10, "accepts": ["grey", "clear"], "out": None, "out_n": 0},
    "plants":  {"name": "Water plants", "station": "garden", "fresh": 15, "accepts": ["rice", "clear"], "out": None, "out_n": 0},
}

# when during the day each task tends to be requested (game hours)
WINDOWS = {
    "shower": [(6.1, 8.5), (18.0, 20.8)],
    "flush": [(6.3, 10.0), (10.0, 15.0), (15.0, 20.5)],
    "laundry": [(8.0, 10.5), (13.5, 15.5)],
    "rice": [(10.3, 11.3), (17.3, 18.3)],
    "cook": [(11.4, 12.4), (18.4, 19.4)],
    "dishes": [(8.3, 9.3), (13.0, 14.0), (19.8, 20.6)],
    "mop": [(9.0, 12.5), (14.0, 17.0), (12.5, 14.0)],
    "plants": [(6.4, 8.8), (16.0, 18.0), (11.0, 13.0)],
}

FAMILY = ["Mom", "Dad", "Sis", "Bro", "Grandma"]


REJECTS = {
    ("plants", "grey"): "Soapy water on the plants? RIP hibiscus!",
    ("mop", "rice"): "Rice water on the floor? Sticky socks for a week!",
    ("shower", "rice"): "A rice-water shower? Now Dad smells like lunch!",
    ("shower", "grey"): "Shower in used laundry water? Nobody is that brave.",
    ("shower", "clear"): "One bucket won't cover a whole shower - use the tank.",
    ("laundry", None): "Washing clothes in used water just makes dirty clothes!",
    ("rice", None): "Washing rice in used water? Grandma is horrified!",
    ("cook", None): "Cooking with used water? Mom says absolutely not!",
    ("dishes", None): "Used water on clean plates? That's not how washing works!",
}


def reject_message(task, water):
    """Explain - with a laugh - why a bucket can't be used for a task (it teaches the rules)."""
    return (REJECTS.get((task, water)) or REJECTS.get((task, None))
            or TASKS[task]["name"] + " needs clean tap water.")


# ---- leak tools: match the tool to the symptom ----
# Each leak has a kind. The right tool fixes it at once; tapping works too, slowly.
LEAK_KINDS = {
    "spray": {"symptom": "Loose joint spraying!", "tool": "wrench"},
    "drip": {"symptom": "Worn washer dripping!", "tool": "tape"},
    "tap": {"symptom": "Tap left running!", "tool": None},       # any tool or one tap shuts it
}
# unlock = campaign points (sum of best day scores, the leaderboard number)
TOOLS = [
    {"id": "wrench", "name": "Wrench", "short": "Wrench", "unlock": 0,
     "desc": "Tightens a loose pipe joint that is spraying.", "tag": "Fixes spraying joints in one go."},
    {"id": "tape", "name": "Plumber's tape", "short": "Tape", "unlock": 1500,
     "desc": "Seals a worn tap washer that is dripping.", "tag": "Fixes dripping washers in one go."},
    {"id": "catch", "name": "Catch bucket", "short": "Catch", "unlock": 4000,
     "desc": "Put it under any leak: the drips become a free bucket of clear water.",
     "tag": "Turns any leak's drips into clear water."},
]
TOOL_BY_ID = {t["id"]: t for t in TOOLS}
TOOL_REJECTS = {
    ("tape", "spray"): "Tape on a spraying joint? It just sprays harder! Use the wrench.",
    ("wrench", "drip"): "Cranking it tighter won't fix a worn washer - tape it!",
}


def unlocked_tools(points):
    return [t["id"] for t in TOOLS if points >= t["unlock"]]


# ---- water hacks: every reuse combo is a discovery (Little Alchemy style) ----
# (water, task, name, what it teaches)
HACKS = [
    ("rice", "plants", "Starchy Plant Boost", "Rice water feeds the soil with leftover starch."),
    ("grey", "mop", "Soapy Scrub", "Laundry rinse water is already soapy - perfect for floors."),
    ("grey", "flush", "Zero-Fresh Flush", "A toilet doesn't need drinking water. Grey water flushes fine."),
    ("clear", "plants", "Condensate Rescue", "AC drip and rain water are clean and soft - plants love them."),
    ("rice", "flush", "Rice Rinse Flush", "Even the water you washed rice in can flush the toilet."),
    ("clear", "mop", "Rain-Drop Mop", "Clean rain or AC water leaves a streak-free floor."),
    ("clear", "flush", "Sky Flush", "Flush with water that fell from the sky - for free."),
]
HACK_BY_PAIR = {(h[0], h[1]): h for h in HACKS}
# riddles shown on a hack's card before it is discovered
HACK_CLUES = {
    "Starchy Plant Boost": "Clue: rice water + something green and thirsty...",
    "Soapy Scrub": "Clue: laundry water is already soapy. What needs a scrub?",
    "Zero-Fresh Flush": "Clue: does the toilet really need clean water?",
    "Condensate Rescue": "Clue: AC or rain water + something growing outside.",
    "Rice Rinse Flush": "Clue: rice water isn't only good for plants...",
    "Rain-Drop Mop": "Clue: clean water from the sky, for a dirty floor.",
    "Sky Flush": "Clue: flush with water that fell from the sky.",
}


def combo_mult(combo):
    if combo <= 1:
        return 1.0
    return min(3.0, 1.0 + 0.5 * (combo - 1))


# ---- the week -----------------------------------------------------------
# supply: (start_hour, end_hour, litres_per_game_hour) when mains water flows
# leaks:  (min, max) game hours between new leaks
# ac:     (start, end, every_hours) when the AC drips clean water, or None
# events: (hour, kind, text)  kind = "cancel" (cancel later supply) | "info"
# twists: how many surprise household twists happen (default 2); twist_pool limits which
DAYS = [
    {
        "name": "Monday", "title": "Getting started",
        "story": "A normal day. Mains water flows early in the morning - fill up, then make the tank last.",
        "start": 120, "supply": [(6.0, 7.5, 70)],
        "tasks": {"shower": 2, "flush": 3, "rice": 2, "cook": 2, "dishes": 1, "plants": 1, "mop": 1},
        "leaks": (2.6, 3.6), "ac": None, "rain": False, "events": [],
        "twists": 1, "twist_pool": ["muddy_paws", "surprise_rain"],
        "reuse_goal": 2, "waste_goal": 15,
        "tip": "Wash the rice first, then pour the rice water on the plants!",
    },
    {
        "name": "Tuesday", "title": "Laundry day",
        "story": "A full load of laundry today. Its rinse water is too useful to pour down the drain.",
        "start": 130, "supply": [(6.0, 8.0, 60)],
        "tasks": {"shower": 2, "flush": 4, "laundry": 1, "rice": 2, "cook": 2, "dishes": 2, "plants": 1, "mop": 1},
        "leaks": (2.2, 3.2), "ac": (12.0, 17.0, 2.0), "rain": False, "events": [],
        "reuse_goal": 4, "waste_goal": 15,
        "tip": "Laundry gives two buckets of grey water: perfect for mopping and flushing.",
    },
    {
        "name": "Wednesday", "title": "Water cut",
        "story": "The council is repairing pipes. The evening supply might not come at all...",
        "start": 190, "supply": [(6.0, 6.75, 50), (18.0, 19.0, 60)],
        "tasks": {"shower": 3, "flush": 4, "laundry": 1, "rice": 2, "cook": 2, "dishes": 2, "plants": 1, "mop": 1},
        "leaks": (2.0, 3.0), "ac": (12.0, 18.0, 1.8), "rain": False,
        "events": [(11.0, "cancel", "NOTICE: Evening water supply cancelled for repairs!")],
        "reuse_goal": 5, "waste_goal": 15,
        "tip": "Plan for no evening water. Every litre you reuse now is a litre you will have tonight.",
    },
    {
        "name": "Thursday", "title": "Old pipes",
        "story": "The pipes in this house are old. Leaks will pop up everywhere - stay sharp.",
        "start": 150, "supply": [(6.0, 8.0, 70)],
        "tasks": {"shower": 3, "flush": 4, "rice": 2, "cook": 2, "dishes": 2, "plants": 2, "mop": 2},
        "leaks": (1.0, 1.6), "ac": (12.0, 18.0, 2.0), "rain": False, "events": [],
        "reuse_goal": 4, "waste_goal": 25,
        "tip": "Leaks get worse the longer you ignore them. Fix them fast!",
    },
    {
        "name": "Friday", "title": "Guests are coming",
        "story": "Relatives are staying over. More showers, more dishes, more everything.",
        "start": 170, "supply": [(6.0, 7.5, 70), (18.0, 19.0, 70)],
        "tasks": {"shower": 5, "flush": 6, "laundry": 1, "rice": 2, "cook": 2, "dishes": 3, "plants": 1, "mop": 2},
        "leaks": (2.0, 2.8), "ac": (12.0, 18.0, 2.0), "rain": False,
        "events": [(14.0, "info", "The guests have arrived! Expect more requests.")],
        "reuse_goal": 6, "waste_goal": 20,
        "tip": "Two supply windows today. Keep the valve open - but watch for overflow!",
    },
    {
        "name": "Saturday", "title": "Monsoon rain",
        "story": "It's pouring outside. No need to water the plants, but muddy feet mean lots of mopping.",
        "start": 150, "supply": [(6.0, 7.5, 60)],
        "tasks": {"shower": 3, "flush": 5, "laundry": 2, "rice": 2, "cook": 2, "dishes": 2, "mop": 3},
        "leaks": (1.8, 2.6), "ac": None, "rain": True, "events": [],
        "reuse_goal": 6, "waste_goal": 20,
        "tip": "A bucket outside collects rain water. Free clear water - use it!",
    },
    {
        "name": "Sunday", "title": "Heatwave",
        "story": "38 degrees. Plants wilt fast, everyone wants a shower, and the tank is already low.",
        "start": 170, "supply": [(6.0, 7.0, 60)],
        "tasks": {"shower": 4, "flush": 4, "laundry": 1, "rice": 2, "cook": 2, "dishes": 2, "plants": 3, "mop": 1},
        "leaks": (1.6, 2.4), "ac": (10.0, 19.0, 1.2), "rain": False, "events": [],
        "plants_deadline": 2.0, "heat": True,
        "reuse_goal": 7, "waste_goal": 20,
        "tip": "The AC drips a lot in the heat. Collect it for the thirsty plants.",
    },
]

# ---- shop ---------------------------------------------------------------
UPGRADES = [
    {"id": "aerator", "name": "Tap aerator", "cost": 60,
     "desc": "Dishes and cooking use 40% less water."},
    {"id": "bucket_bath", "name": "Bucket bath", "cost": 80,
     "desc": "Showers use 20 L instead of 40 L - and give grey water."},
    {"id": "dual_flush", "name": "Dual-flush toilet", "cost": 40,
     "desc": "Flushing with tap water uses 4 L instead of 9 L."},
    {"id": "extra_bucket", "name": "Extra bucket", "cost": 70,
     "desc": "Carry 4 buckets of reusable water instead of 3."},
    {"id": "float_valve", "name": "Float valve", "cost": 60,
     "desc": "The tank can never overflow: mains stops when full."},
    {"id": "leak_sensor", "name": "Leak sensor", "cost": 50,
     "desc": "Leaks drip 50% slower and need only 3 taps to fix by hand."},
    {"id": "rain_barrel", "name": "Rain barrel", "cost": 90,
     "desc": "Collects a bucket of clear water every few hours."},
]
UPGRADE_BY_ID = {u["id"]: u for u in UPGRADES}

# ---- achievements -------------------------------------------------------
ACHIEVEMENTS = [
    ("first_drop", "First Drop", "Reuse water for the first time."),
    ("rice_whisperer", "Rice Whisperer", "Water plants with rice water 10 times."),
    ("plumber", "Plumber", "Fix 25 leaks in total."),
    ("quick_hands", "Quick Hands", "Fix a leak within 3 seconds."),
    ("chain_master", "Chain Master", "Reach a 4x reuse combo."),
    ("zero_drop", "Zero Drop", "Finish a day wasting under 5 L."),
    ("perfectionist", "Perfectionist", "Earn 3 stars on a day."),
    ("water_saver", "Water Saver", "Save 100 L in total by reusing."),
    ("week_survivor", "Week Survivor", "Survive all 7 days."),
]
ACH_BY_ID = {a[0]: a for a in ACHIEVEMENTS}
