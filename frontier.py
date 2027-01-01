"""Optional exploration, migration, tools and local production.

All targets are bound at the start of a shift. The general settlement lottery
also settles races for land, housing, construction supplies and production
slots. No research, migration or production happens simply by waiting.
"""
from collections import Counter

import progress
import survival

ACTIONS = {"housing", "craft", "survey", "found", "develop", "migrate", "tend"}
# biome, local specialty, output per worker, survey points needed
LANDS = {
    "Alderfall": ("River", "food", 6, 0),
    "Sunreach": ("Plains", "food", 9, 8),
    "Pinewatch": ("Forest", "wood", 8, 10),
    "Stonecross": ("Mountains", "stone", 8, 12),
    "Cinder Bay": ("Volcano", "metal", 4, 16),
    "Frostmere": ("Snow", "food", 8, 14),
    "Highwater": ("Coast", "food", 9, 10),
    "Orbit": ("Orbit", "parts", 6, 20),
}
# bonus, uses, recipe. A kit travels with its owner between settlements.
TOOLS = {
    "Stone kit": (1, 5, {"wood": 1, "stone": 1}),
    "Bronze kit": (2, 8, {"wood": 2, "stone": 2}),
    "Steel kit": (2, 12, {"wood": 1, "metal": 2}),
    "Power kit": (3, 15, {"parts": 2, "metal": 1, "power": 3}),
}
MAX_LEVEL = 6
LABOR = {"harvest", "fish", "log", "mine", "build", "develop"}
LAND_COST = {"wood": 12, "stone": 8}
ORBIT_COST = {"pads": 16, "power": 8, "parts": 4, "metal": 4}
PASSAGE = {"power": 2, "parts": 1}


def begin(w, people):
    if "lands" in w:
        return
    w["lands"] = {}
    for key, (biome, resource, output, goal) in LANDS.items():
        home = key == "Alderfall"
        w["lands"][key] = dict(
            biome=biome, resource=resource, output=output,
            founded=0 if home else None, founder=None,
            level=int(home), capacity=100 if home else 0,
            survey=0, goal=goal, work=0, required=8,
            last_tended=None, jobs=0,
        )
    for p in people:
        p.update(town="Alderfall", tool=None)


def tool_bonus(p, action):
    return p["tool"]["bonus"] if p.get("tool") and action in LABOR else 0


def wear(p, action):
    if not p.get("tool") or action not in LABOR | {"survey"}:
        return ""
    tool = p["tool"]
    tool["durability"] -= 1
    if not tool["durability"]:
        p["tool"] = None
        return f" {tool['name']} wore out."
    return f" {tool['name']} has {tool['durability']} uses left."


def rest_bonus(w, p):
    return 2 * w["lands"][p["town"]]["level"] if "lands" in w else 0


def context(w, p):
    town, tool = p["town"], p["tool"]
    site = w["lands"][town]
    inventory = f"{tool['name']} ({tool['durability']} uses)" if tool else "no tools"
    return (f"Home: {town}, level {site['level']} ({site['biome']}, local {site['resource']}). "
            f"You carry {inventory}. Towns share supplies. Frontier work and travel cost 15 energy.")


def _craft(w):
    c = w.get("civ", {"known": {}, "era": 0})
    tiers = (True, "bronze" in c["known"], c["era"] >= 3, c["era"] >= 5)
    for name, enabled in reversed(list(zip(TOOLS, tiers, strict=True))):
        if enabled and progress.can(w, TOOLS[name][2]):
            return name


def _reachable(w, name):
    c = w.get("civ", {"era": 0})
    if name == "Orbit":
        return c["era"] == 6 and c["flights"] > 0 and {"satellite", "rocket", "habitat"} <= c["known"].keys()
    if name == "Cinder Bay":
        return c["era"] >= 3
    return True


def _price(bill):
    return progress.price(bill).replace("pads", "ship sections")


def _bill(action, target):
    if action == "housing":
        return {"wood": 8, "stone": 8}
    if action == "craft":
        return TOOLS[target][2]
    if action == "found":
        return ORBIT_COST if target == "Orbit" else LAND_COST
    if action == "develop":
        return {"metal": 2, "parts": 1} if target == "Orbit" else {"wood": 2, "stone": 2}
    if action == "migrate" and target == "Orbit":
        return PASSAGE
    if action == "tend" and target == "Orbit":
        return {"metal": 1, "power": 1}
    return {}


def _beds(name):
    return 4 if name == "Orbit" else 8


def _work(p):
    return 1 + int(p["role"] in {"Mason", "Carpenter"}) + tool_bonus(p, "develop")


def _jobs(w, site):
    return site["jobs"] if site["last_tended"] == w["tick"] + 1 else 0


def local_room(w, town, item):
    c = w.get('community', {})
    if c.get('version', 0) < 2 or town not in c['towns']:
        return 0
    reserved = sum(s['amount'] for s in c['freight'] if s['dest']==town and s['item']==item)
    return max(0, 100 - c['towns'][town]['stock'][item] - reserved)


def _yield(w, site, town):
    resource = site["resource"]
    limit = dict(food=w["pantry_capacity"], wood=1000, stone=1000).get(resource, 500)
    stock = w[resource] if resource in w else w["civ"][resource]
    return min(site["output"], max(0, limit - stock) + local_room(w, town, resource))


def job_counts():
    return dict(applications=0, filled=0, jobs=0, storage=0, supplies=0)


def production_block(w, town):
    """First constraint that prevents this prebound application at its work rank."""
    site = w["lands"][town]
    jobs = _jobs(w, site)
    if jobs >= site["level"]:
        return "jobs", f"{town}: all {jobs}/{site['level']} jobs taken."
    if not _yield(w, site, town):
        return "storage", f"{town}: {site['resource']} storage full."
    bill = _bill("tend", town)
    if not progress.can(w, bill):
        missing = {k: n - w["civ"][k] for k, n in bill.items() if w["civ"][k] < n}
        return "supplies", f"{town}: short of {_price(missing)} for production."
    return "", ""


def employment_report(w):
    """Only the previous settled shift is public while residents choose."""
    lines = []
    for town, s in w.get("employment", {}).items():
        causes = [f"{s[key]} {reason}" for key, reason in (
            ("jobs", "no jobs"), ("storage", "full storage"), ("supplies", "missing inputs")
        ) if s[key]]
        line = (f"{town} ({w['lands'][town]['resource']}): {s['applications']} applied, "
                f"{s['filled']}/{s['capacity']} jobs filled")
        lines.append(line + (", rejected: " + ", ".join(causes) if causes else "") + ".")
    return " Last shift's production: " + " ".join(lines) if lines else ""


def housing_needed(w, town):
    limit = w.get('growth_limit', w.get('life',{}).get('target',survival.TARGET))
    return (town != 'Orbit' and w['lands'][town]['level'] >= MAX_LEVEL
            and limit > survival.TARGET
            and sum(site['capacity'] for site in w['lands'].values()) < min(limit, survival.MAX_POPULATION))


def options(w, people, p):
    """Rotate destinations by resident and tick, independent of storage order."""
    if p["energy"] < 15:
        return {}
    town, lands = p["town"], w["lands"]
    choices = {}
    site = lands[town]
    if not p["tool"] and (kit := _craft(w)):
        bonus, uses, bill = TOOLS[kit]
        choices["craft"] = (f"Make {kit} for {_price(bill)}: +{bonus} gathering/building for {uses} uses", kit)
    if housing_needed(w,town) and progress.can(w,_bill("housing",town)):
        choices["housing"] = ("Add 8 beds for 8 wood, 8 stone and 15 energy",town)
    bill = _bill("develop", town)
    if site["level"] < MAX_LEVEL and progress.can(w, bill):
        wear_note = " and 1 tool charge" if p["tool"] else ""
        choices["develop"] = (
            f"Build +{_work(p)} at {town} {site['work']}/{site['required']} for {_price(bill)}{wear_note}. "
            f"Next level adds {_beds(town)} beds, 1 job, +2 rest", town)
    bill = _bill("tend", town)
    gain = _yield(w, site, town)
    if gain and _jobs(w, site) < site["level"] and progress.can(w, bill):
        cost = f" with {_price(bill)}" if bill else ""
        if local_room(w, town, site['resource']):
            cost += ", overflow to town reserve"
        choices["tend"] = (f"Produce up to {gain} public {site['resource']} at {town}{cost} "
                           f"({site['level']} jobs per shift)", town)

    occupancy = Counter(q["town"] for q in people)
    survey, found, migrate = [], [], []
    for key in LANDS:
        dest = lands[key]
        if dest["founded"] is not None:
            if (key != town and occupancy[key] < dest["capacity"]
                    and progress.can(w, _bill("migrate", key))):
                migrate.append(key)
        elif town != "Orbit" and _reachable(w, key):
            if dest["survey"] < dest["goal"]:
                if p["tool"] or {"script", "bronze"} & w.get("civ", {}).get("known", {}).keys() or key == "Orbit":
                    survey.append(key)
            elif progress.can(w, _bill("found", key)):
                found.append(key)

    index = p["id"] + w["tick"]
    if survey:
        key = survey[index % len(survey)]
        dest = lands[key]
        cost = " using 1 tool charge" if p["tool"] else ""
        choices["survey"] = (f"Map {key} ({dest['biome']}, {dest['resource']}) "
                             f"{dest['survey']}/{dest['goal']}{cost}", key)
    if found:
        key = found[index % len(found)]
        choices["found"] = (f"Found and move to {key} (local {lands[key]['resource']}) "
                            f"for {_price(_bill('found', key))}", key)
    if migrate:
        key = migrate[index % len(migrate)]
        dest = lands[key]
        cost = f" for {_price(PASSAGE)}" if key == "Orbit" else ""
        choices["migrate"] = (f"Move to {key}{cost} ({occupancy[key]}/{dest['capacity']} residents, "
                              f"local {dest['resource']})", key)
    return choices


def act(w, people, p, action, target, events):
    """Resolve a preflighted intent. Reject lost races before charging any costs."""
    site = w["lands"].get(target)
    bill = _bill(action, target)
    if p["energy"] < 15 or not progress.can(w, bill):
        return f"Could not {action} at {target}. Insufficient energy or supplies. Nothing spent."
    if action == "craft":
        bonus, uses, _ = TOOLS[target]
        p["tool"] = dict(name=target, durability=uses, bonus=bonus)
        result = f"Made {target} (+{bonus} gathering or construction, {uses} uses)."
    elif action == "survey":
        remaining = site["goal"] - site["survey"]
        if not remaining:
            return f"Others already mapped {target}. Kept tools and energy."
        gain = min(remaining, 1 + int(bool(p["tool"])) + int("rail" in w.get("civ", {}).get("known", {})))
        site["survey"] += gain
        result = f"Mapped {gain} points of {target} ({site['survey']}/{site['goal']})." + wear(p, action)
        if gain == remaining:
            events.append(f"{p['name']} finished surveying {target}. Settlement is possible.")
    elif action == "found":
        if site["founded"] is not None or site["survey"] != site["goal"]:
            return f"Could not found {target}. No open surveyed site remains."
        site.update(founded=w["tick"] + 1, founder=p["id"], level=1, capacity=_beds(target))
        p.update(town=target, place="Commons")
        result = f"Founded {target} and moved there. Space for {site['capacity']} residents."
        events.append(f"{p['name']} founded {target}, a new {site['biome'].lower()} settlement.")
    elif action == "migrate":
        held=w.get('foreign',{}).get('travel',{}).get('held',{})
        if sum(q["town"] == target for q in people)+list(held.values()).count(target) >= site["capacity"]:
            return f"{target} filled up. Stayed in {p['town']} without spending resources."
        result = f"Moved from {p['town']} to {target}."
        p.update(town=target, place="Commons")
    elif action == "housing":
        if not housing_needed(w,target):
            return "Housing demand already met. Nothing spent."
        site["capacity"] += 8
        result = f"{p['name']} added 8 beds in {target}, now {site['capacity']} beds."
        events.append(result)
    elif action == "develop":
        if site["level"] >= MAX_LEVEL:
            return f"{target} reached its final building level before work began."
        gain = min(site["required"] - site["work"], _work(p))
        site["work"] += gain
        result = f"Contributed {gain} building work in {target}." + wear(p, action)
        if site["work"] == site["required"]:
            site["level"] += 1
            site["work"] = 0
            site["required"] = site["required"] + 4 if site["level"] < MAX_LEVEL else 0
            site["capacity"] += _beds(target)
            result += f" Reached level {site['level']}, now {site['capacity']} beds."
            events.append(f"{p['name']} completed level {site['level']} of {target}, adding {_beds(target)} beds.")
    elif action == "tend":
        gain, jobs = _yield(w, site, target), _jobs(w, site)
        if not gain or jobs >= site["level"]:
            return f"{target} has no remaining jobs or storage space. No energy spent."
        site.update(last_tended=w["tick"] + 1, jobs=jobs + 1)
        item = site["resource"]
        pool = w if item in w else w["civ"]
        cap = dict(food=w["pantry_capacity"], wood=1000, stone=1000).get(item, 500)
        shared = min(gain, max(0, cap - pool[item]))
        pool[item] += shared
        result = f"Produced {shared} public {item} in {target}."
        if shared < gain:
            w['community']['towns'][target]['stock'][item] += gain - shared
            result += f" Stored {gain - shared} {item} locally."
    else:
        raise ValueError(f"Unknown frontier action: {action}")
    progress.pay(w, bill)
    p["energy"] -= 15
    cost = f" and {_price(bill)}" if bill else ""
    return result + f" Spent 15 energy{cost}."


def ledger(w, p):
    tool = p["tool"] or {}
    out = {f"{p['name']} · town": p["town"], f"{p['name']} · tool": tool.get("name"),
           f"{p['name']} · durability": tool.get("durability", 0),
           f"{p['name']} · tool bonus": tool.get("bonus", 0)}
    for name, site in w["lands"].items():
        for key in ("founded", "founder", "level", "capacity", "survey", "work", "required"):
            out[f"{name} · {key}"] = site[key]
        out[f"{name} · local jobs filled"] = _jobs(w, site)
    return out
